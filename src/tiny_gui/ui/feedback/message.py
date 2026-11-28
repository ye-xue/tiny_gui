"""消息视图；队列、上限与自动关闭策略由 MessageService 管理。"""

from typing import Callable, List, Optional, Tuple, Union

from ...core import Rect
from ...core.events import EventType
from ...theme import theme_manager
from .._metrics import message_metrics
from .._semantic_colors import resolve_type_color
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..display.icons import Close
from ..enums import MessagePosition, MessageType
from ..overlay.component import OverlayComponent
from ._items import MessageItem
from ._notice_motion import NoticeMotion, NoticePose
from ._shadow import paint_elevated_shadow
from ._type_style import icon_for_type


class Message(OverlayComponent):
    """由窗口消息服务驱动的消息视图。"""

    default_layer = "message"
    position = reactive_attr(default=MessagePosition.TOP, invalidates="layout", enum=MessagePosition)
    message_spacing: Optional[float] = reactive_attr(default=None, invalidates="layout")

    def __init__(
        self,
        position: Union[MessagePosition, str] = MessagePosition.TOP,
        spacing: Optional[float] = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._items: List[MessageItem] = []
        self.on_item_removed: Optional[Callable[[MessageItem], None]] = None
        self.on_item_hover_changed: Optional[Callable[[MessageItem, bool], None]] = None
        self._hovered_item: Optional[MessageItem] = None
        self.message_spacing = spacing
        self.position = self.convert_enum(position, MessagePosition)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, lambda event: self._set_hovered_item(None))

    @property
    def hovered_item(self) -> Optional[MessageItem]:
        return self._hovered_item

    def _set_hovered_item(self, item: Optional[MessageItem]) -> None:
        old = self._hovered_item
        if item is old:
            return
        self._hovered_item = item
        callback = self.on_item_hover_changed
        if callback is not None:
            if old is not None:
                callback(old, False)
            if item is not None:
                callback(item, True)

    def _handle_mouse_move(self, event) -> None:
        self._sync_offsets()
        for item in reversed(self._items):
            if not item.closing and self._contains_item(item, event.local_x, event.local_y):
                self._set_hovered_item(item)
                return
        self._set_hovered_item(None)

    def _contains_item(self, item: MessageItem, x: float, y: float) -> bool:
        return (
            (item.motion is None or item.motion.value.opacity > 0)
            and item.msg_offset_x <= x < item.msg_offset_x + item.msg_width
            and item.msg_offset_y <= y < item.msg_offset_y + item.msg_height
        )

    @property
    def effective_message_spacing(self) -> float:
        if self.message_spacing is not None:
            return self.message_spacing
        return float(theme_manager.current_theme.spacing_md)

    @property
    def items(self) -> List[MessageItem]:
        """按创建顺序返回条目，含退出动画中的条目。"""
        return list(self._items)

    def append_item(self, item: MessageItem):
        host = self._ensure_adopted()
        if host is not None:
            host.move_to_front(self)
        self._items.append(item)
        for comp in self._create_message_parts(item):
            self.add_child(comp)
        self.request_layout()

    def remove_item(self, item: MessageItem):
        """立即移除条目，不播放退出动画。"""
        if item not in self._items:
            return
        self._items.remove(item)
        if self._hovered_item is item:
            self._set_hovered_item(None)
        if item.motion is not None:
            item.motion.dispose()
            item.motion = None
        for comp in list(item.parts.values()):
            self.remove_child(comp)
        item.parts = {}
        item.notify_close()
        self.request_layout()

    def clear(self):
        for item in list(self._items):
            self.remove_item(item)

    def update_item(self, item: MessageItem):
        """保留当前运动状态，只替换内容和类型。"""
        if item not in self._items:
            return
        for comp in list(item.parts.values()):
            self.remove_child(comp)
        item.parts = {}
        for comp in self._create_message_parts(item):
            self.add_child(comp)
        self.request_layout()

    def close_item(self, item: MessageItem):
        if item.closing or item not in self._items:
            return
        item.closing = True
        motion = item.motion
        if motion is None or not self._is_mounted:
            self._finish_close_item(item)
            return
        pose = motion.value
        direction = -1 if self.position is MessagePosition.TOP else 1
        motion.move_to(
            pose._replace(y=pose.y + direction * NoticeMotion.DISTANCE, opacity=0.0),
            on_complete=lambda: self._finish_close_item(item),
        )
        self.request_layout()

    def _finish_close_item(self, item: MessageItem):
        if item not in self._items:
            return
        self.remove_item(item)
        callback = self.on_item_removed
        if callback is not None:
            callback(item)

    def on_mount(self):
        super().on_mount()
        for item in list(self._items):
            if item.closing:
                self._finish_close_item(item)

    def on_unmount(self):
        self._hovered_item = None
        for item in self._items:
            if item.motion is not None:
                item.motion.dispose()
                item.motion = None
        super().on_unmount()

    def _handle_close_click(self, item: MessageItem):
        self.close_item(item)

    def _create_message_parts(self, msg: MessageItem) -> List[Component]:
        from ..display import Text

        msg_type = msg.type
        icon: Component
        if msg_type == MessageType.LOADING:
            from .loading import Spin

            icon = Spin(size=theme_manager.current_theme.font_size_xl, color=theme_manager.current_theme.primary)
        else:
            icon_fn = icon_for_type(msg_type)
            assert icon_fn is not None
            icon = icon_fn(
                size=theme_manager.current_theme.font_size_xl,
                color=resolve_type_color(msg_type, default_token="info"),
            )
        parts = {
            "icon": icon,
            "content": Text(text=msg.content, font_size=theme_manager.current_theme.font_size_base, wrap=True),
        }
        if msg.closable:
            parts["close"] = Close(
                size=theme_manager.current_theme.font_size_base,
                color=theme_manager.current_theme.text_tertiary,
                on_click=lambda event, item=msg: self._handle_close_click(item),
            )
        msg.parts = parts
        return list(parts.values())

    def get_preferred_size(self, constraints: Optional[BoxConstraints] = None) -> Tuple[float, float]:
        active = [item for item in self._items if not item.closing]
        width = max((item.msg_width for item in active), default=0.0)
        height = sum(item.msg_height for item in active)
        height += self.effective_message_spacing * max(0, len(active) - 1)
        if active and width == 0:
            pad = theme_manager.current_theme.spacing_xs
            gap = theme_manager.current_theme.spacing_xxs
            sizes = [[part.get_preferred_size() for part in item.parts.values()] for item in active]
            width = max(sum(w for w, _ in parts) + gap * (len(parts) - 1) + pad * 2 for parts in sizes)
            height = sum(max(h for _, h in parts) + pad * 2 for parts in sizes)
            height += self.effective_message_spacing * max(0, len(active) - 1)
        return (width, height)

    def _sync_parts_theme(self, msg: MessageItem) -> None:
        """按当前主题重读条目内图标 / 文本 / 关闭按钮的尺寸与语义色（B3-5）。

        条目 parts 在构造期创建（图标以显式 Color 传入），若不重读，切主题后
        图标色 / 字号会停留在创建瞬间的快照。Message 条目通常短命，但打开态切主题
        仍需即时生效。
        """
        theme = theme_manager.current_theme
        parts = msg.parts
        icon = parts.get("icon")
        if icon is not None:
            # parts 声明为 Dict[str, Component]，具体是 Icon / Spin；用 setattr 收窄类型
            setattr(icon, "size", float(theme.font_size_xl))
            setattr(
                icon,
                "color",
                theme.primary
                if msg.type == MessageType.LOADING
                else resolve_type_color(msg.type, default_token="info"),
            )
        content = parts.get("content")
        if content is not None:
            setattr(content, "font_size", int(theme.font_size_base))
        close = parts.get("close")
        if close is not None:
            setattr(close, "size", float(theme.font_size_base))
            setattr(close, "color", theme.text_tertiary)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._items:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)

        for item in self._items:
            self._sync_parts_theme(item)

        theme = theme_manager.current_theme
        pad = float(theme.spacing_xs)
        gap = float(theme.spacing_xxs)
        edge = float(message_metrics()["top"])
        max_message_width = max(0.0, min(constraints.max_width - theme.spacing_lg * 2, 600))
        for item in self._items:
            parts = item.parts
            icon = parts["icon"]
            icon.layout(BoxConstraints())
            close = parts.get("close")
            if close is not None:
                close.layout(BoxConstraints())
            close_width = close.width + gap if close is not None else 0.0
            text_max = max(0.0, max_message_width - icon.width - gap - close_width - pad * 2)
            content = parts["content"]
            content.layout(BoxConstraints(0, text_max, 0, float("inf")))
            item.msg_width = icon.width + gap + content.width + close_width + pad * 2
            item.msg_height = max(icon.height, content.height, close.height if close else 0.0) + pad * 2
            item.msg_offset_x = (constraints.max_width - item.msg_width) / 2

        offset = edge
        bottom = self.position is MessagePosition.BOTTOM
        for item in reversed(self._items):
            if item.closing:
                continue
            y = constraints.max_height - offset - item.msg_height if bottom else offset
            target = NoticePose(0.0, y)
            if item.motion is None:
                initial = target._replace(y=y + (1 if bottom else -1) * NoticeMotion.DISTANCE, opacity=0.0)
                item.motion = NoticeMotion(self, initial if self._is_mounted else target)
            item.motion.move_to(target)
            offset += item.msg_height + self.effective_message_spacing

        self._sync_offsets()
        width, height = self.get_preferred_size()
        self.width, self.height = constraints.constrain(width, height)
        return (self.width, self.height)

    def _sync_offsets(self) -> None:
        """把当前动画 y 写入子组件 bounds（动画帧只重绘，不整窗布局）。"""
        theme = theme_manager.current_theme
        pad = float(theme.spacing_xs)
        gap = float(theme.spacing_xxs)
        for item in self._items:
            if item.motion is None:
                continue
            item.msg_offset_y = item.motion.value.y
            parts = item.parts
            icon, content = parts["icon"], parts["content"]
            x, y, height = item.msg_offset_x, item.msg_offset_y, item.msg_height
            icon.set_bounds_internal(x + pad, y + (height - icon.height) / 2, icon.width, icon.height)
            content.set_bounds_internal(x + pad + icon.width + gap, y + pad, content.width, content.height)
            close = parts.get("close")
            if close is not None:
                close.set_bounds_internal(
                    content.offset_x + content.width + gap,
                    y + (height - close.height) / 2,
                    close.width,
                    close.height,
                )

    def render(self, context):
        self._sync_offsets()
        theme = theme_manager.current_theme
        for item in self._items:
            opacity = item.motion.value.opacity if item.motion is not None else 1.0
            if opacity <= 0:
                continue
            context.save()
            context.set_opacity(opacity)
            rect = Rect(item.msg_offset_x, item.msg_offset_y, item.msg_width, item.msg_height)
            paint_elevated_shadow(context, rect, radius=theme.border_radius_lg)
            context.draw_rectangle(rect, fill_color=theme.bg_elevated, radius=theme.border_radius_lg)
            for comp in item.parts.values():
                comp.paint(context)
            context.restore()

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        self._sync_offsets()
        boxes = []
        for item in self._items:
            if item.msg_width <= 0 or item.msg_height <= 0:
                continue
            y = item.msg_offset_y
            target_y = item.motion.target.y if item.motion is not None else y
            boxes.append((item.msg_offset_x, min(y, target_y), item.msg_width, item.msg_height + abs(target_y - y)))
        if not boxes:
            return (0.0, 0.0, 0.0, 0.0)
        theme = theme_manager.current_theme
        blur = max(float(theme.shadow_secondary_blur), 0.0)
        dy = float(theme.shadow_secondary_offset_y)
        left = min(x for x, _, _, _ in boxes) - blur - 2
        top = min(y for _, y, _, _ in boxes) - max(0.0, blur - dy) - 2
        right = max(x + w for x, _, w, _ in boxes) + blur + 2
        bottom = max(y + h for _, y, _, h in boxes) + max(0.0, blur + dy) + 2
        return (left, top, right - left, bottom - top)

    def find_component_at(self, x: float, y: float) -> Optional[Component]:
        if not self.visible:
            return None
        self._sync_offsets()
        for item in reversed(self._items):
            if item.closing or (item.motion is not None and item.motion.value.opacity <= 0):
                continue
            for child in reversed(list(item.parts.values())):
                result = child.find_component_at(x - child.offset_x, y - child.offset_y)
                if result is not None:
                    return result
            if self._contains_item(item, x, y):
                return self
        return None

    def hit_test(self, x: float, y: float) -> Optional[Component]:  # type: ignore[override]
        return None
