"""
Tabs 选项卡组件
支持多个标签页切换
"""

from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple, Union

from ...core import Color, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import tabs_metrics
from .._semantic_colors import make_variants, resolve_color
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ComponentSize, TabPosition, TabVariant


@dataclass
class TabItem:
    """选项卡项（``key`` 为显式稳定身份）。"""

    key: str
    label: str
    child: Optional[Component] = None
    disabled: bool = False
    icon: Optional[Component] = None
    closable: bool = False


class _TabTitle(Component):
    """Tab 标题组件 - 直接处理点击事件"""

    def __init__(
        self,
        label: str,
        idx: int,
        tabs_ref: "Tabs",
        disabled: bool = False,
        is_active: bool = False,
        font_size: int = 14,
        icon: Optional[Component] = None,
        closable: bool = False,
        **kwargs,
    ):
        # 注册点击回调
        super().__init__(on_click=self._handle_click, **kwargs)

        # 纯内部状态（无 property）
        self._label = label
        self._idx = idx
        self._tabs_ref = tabs_ref
        self._disabled = disabled
        self._is_active = is_active
        self._font_size = font_size
        self._tab_width: float = 0
        self._hovered = False
        self._icon = icon
        self._closable = closable
        self._close_hovered = False
        if icon is not None:
            self.add_child(icon)

        # 设置光标
        if not disabled:
            self.cursor = "hand"

        # 悬停态跟踪（EP：悬停文字 = 主色）
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)

    def _handle_mouse_enter(self, event):
        if not self._disabled:
            self._hovered = True
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        self._close_hovered = False
        self.request_repaint()

    def _icon_size(self) -> Tuple[float, float]:
        if self._icon is None:
            return (0.0, 0.0)
        raw = getattr(self._icon, "size", None)
        size = float(raw) if isinstance(raw, (int, float)) else float(self._font_size)
        return (size, size)

    def _close_rect(self) -> Optional[Tuple[float, float, float, float]]:
        if not self._closable:
            return None
        size = 14.0
        return (self.width - size - 8, (self.height - size) / 2, size, size)

    def _handle_mouse_move(self, event):
        rect = self._close_rect()
        hovered = False
        if rect is not None and hasattr(event, "mouse") and event.mouse:
            x, y, w, h = rect
            hovered = x <= event.local_x <= x + w and y <= event.local_y <= y + h
        if hovered != self._close_hovered:
            self._close_hovered = hovered
            self.request_repaint()
        if hovered:
            self.set_cursor(CursorType.HAND)

    def _handle_click(self, event=None):
        if self._disabled:
            return
        rect = self._close_rect()
        hit_close = self._close_hovered
        if rect is not None and event is not None:
            x, y, w, h = rect
            local_x = getattr(event, "local_x", -1)
            local_y = getattr(event, "local_y", -1)
            hit_close = hit_close or (x <= local_x <= x + w and y <= local_y <= y + h)
        if hit_close:
            self._tabs_ref._on_tab_close(self._idx)
            return
        self._tabs_ref._on_tab_click(self._idx)

    def _label_width(self) -> float:
        return max(float(self._font_size), estimate_text_width(self._label, self._font_size))

    def get_preferred_size(self) -> Tuple[float, float]:
        # 文字宽度用估算工具（与 Text 非渲染测量口径一致，避免每次构造 Text 组件）
        w = self._label_width()
        icon_w = self._icon_size()[0]
        extra = (icon_w + 6) if icon_w > 0 else 0
        if self._closable:
            extra += 20
        return (max(w + extra, 40), self._font_size + 6)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = constraints.max_width if constraints.max_width != float("inf") else 100
        self.height = constraints.max_height if constraints.max_height != float("inf") else 40
        self._tab_width = self.width
        icon_w, icon_h = self._icon_size()
        close_w = 20.0 if self._closable else 0.0
        composite = icon_w + (6 if icon_w else 0) + self._label_width()
        start = max(4.0, (self.width - close_w - composite) / 2)
        if self._icon is not None:
            icon_y = (self.height - icon_h) / 2
            self._icon.layout(BoxConstraints.tight(icon_w, icon_h))
            self._icon.set_bounds_internal(start, icon_y, icon_w, icon_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        n = len(self._tabs_ref.items)
        if n == 0:
            return

        tab_height = self._tabs_ref.effective_tab_height
        indicator_height = self._tabs_ref.effective_indicator_height
        content_height = tab_height - indicator_height

        t = theme_manager.current_theme
        variant = self._tabs_ref.variant
        if variant is TabVariant.CARD:
            bg = t.bg_container if self._is_active else t.fill_secondary
            context.draw_rectangle(
                Rect(0, 0, self.width, tab_height),
                fill_color=bg,
                border_color=t.border_secondary,
                border_width=1,
                radius=t.border_radius_sm,
            )
        else:
            context.draw_rectangle(Rect(0, 0, self.width, tab_height), fill_color=t.bg_container)

        # 渲染图标 + 文字（整体居中；关闭按钮占右侧）
        if self._disabled:
            color = t.text_disabled
        elif self._is_active:
            color = self._tabs_ref.effective_color
        elif self._hovered:
            color = self._tabs_ref.effective_hover_color
        else:
            color = t.text

        text_w = self._label_width()
        _, text_h = self.get_preferred_size()
        icon_w = 0.0
        close_w = 20.0 if self._closable else 0.0
        composite = text_w
        if self._icon is not None:
            icon_w = self._icon_size()[0]
            composite += icon_w + 6
            self._icon.color = color  # type: ignore[attr-defined]
            self._icon.paint(context)
        start = max(4.0, (self.width - close_w - composite) / 2)
        text_x = start + (icon_w + 6 if icon_w else 0)
        text_y = (content_height - text_h) / 2

        from ...core import Font

        font = Font(size=self._font_size, weight=700 if self._is_active else 400)
        context.draw_text(
            self._label,
            Rect(text_x, text_y, text_w, text_h),
            font,
            color,
        )

        rect = self._close_rect()
        if rect is not None:
            x, y, size, h = rect
            if self._close_hovered:
                context.draw_rectangle(
                    Rect(x - 1, y - 1, size + 2, size + 2), fill_color=t.fill_tertiary, radius=size // 2
                )
            cx, cy = x + size / 2, y + size / 2
            half = size / 2 - 4
            context.draw_line(cx - half, cy - half, cx + half, cy + half, t.text_secondary, 1.2)
            context.draw_line(cx + half, cy - half, cx - half, cy + half, t.text_secondary, 1.2)


class Tabs(Component):
    """
    选项卡组件

    Tabs
    ├── _tab_titles (多个 _TabTitle 子组件，等宽排列)
    └── content children (TabItem.child 子组件)

    """

    # ── 声明式属性（reactive_attr）──
    color: Optional[Color] = reactive_attr(default=None, invalidates="layout")
    tab_height: Optional[int] = reactive_attr(default=None, invalidates="layout")
    indicator_height: Optional[int] = reactive_attr(default=None, invalidates="layout")
    variant = reactive_attr(default=TabVariant.LINE, invalidates="repaint", enum=TabVariant)
    tab_position = reactive_attr(default=TabPosition.TOP, invalidates="layout", enum=TabPosition)

    # active_key/items/size/font_size/closable 保留手写 property：
    # setter 含条件校验、子组件重建（_rebuild_tab_titles）
    _active_key: str
    _global_closable: bool
    _extra: Optional[Component]

    @property
    def closable(self) -> bool:
        return self._global_closable

    @closable.setter
    def closable(self, value: bool):
        value = bool(value)
        if self._global_closable == value:
            return
        self._global_closable = value
        self._rebuild_tab_titles()
        self.request_layout()

    @property
    def active_key(self) -> str:
        """当前激活 key（程序赋值静默；用户切换才触发 on_change）。"""
        return self._active_key

    @active_key.setter
    def active_key(self, key: str):
        if key == self._active_key:
            return
        item = self._item_by_key(key)
        if item is None:
            raise ValueError(f"Tabs.active_key 包含未知 key: {key!r}")
        if item.disabled:
            raise ValueError(f"Tabs 不能选中禁用项: {key!r}")
        self._active_key = key
        self._update_child_visibility()
        self._rebuild_tab_titles()
        self.request_layout()

    @property
    def on_change(self) -> Optional[Callable[[str], None]]:
        return self._on_change

    @on_change.setter
    def on_change(self, value: Optional[Callable[[str], None]]):
        self._on_change = value

    @property
    def on_close(self) -> Optional[Callable[[str], None]]:
        """关闭回调（接收被关闭的 key；条目移除由调用方更新 items）。"""
        return self._on_close

    @on_close.setter
    def on_close(self, value: Optional[Callable[[str], None]]):
        self._on_close = value

    @property
    def extra(self) -> Optional[Component]:
        """选项卡栏右侧（top/bottom）或底部（left/right）的额外内容。"""
        return self._extra

    @extra.setter
    def extra(self, value: Optional[Component]):
        if self._extra is value:
            return
        old = self._extra
        if old is not None:
            self.remove_child(old)
        self._extra = value
        if value is not None:
            self.add_child(value)
        self.request_layout()

    def _item_by_key(self, key: str) -> Optional[TabItem]:
        for item in self._items:
            if item.key == key:
                return item
        return None

    def _active_index_of(self) -> int:
        for index, item in enumerate(self._items):
            if item.key == self._active_key:
                return index
        return -1

    @property
    def items(self) -> List[TabItem]:
        return self._items

    @items.setter
    def items(self, value: List[TabItem]):
        seen = set()
        for item in value or []:
            if not item.key:
                raise ValueError("TabItem 必须提供非空 key")
            if item.key in seen:
                raise ValueError(f"TabItem key 重复: {item.key!r}")
            seen.add(item.key)
        self._items = value or []
        if self._active_key not in seen:
            self._active_key = ""
        self._rebuild_tab_titles()
        for item in self._items:
            if item.child and item.child not in self._children:
                self.add_child(item.child)
        if not self._active_key:
            for item in self._items:
                if not item.disabled:
                    self._active_key = item.key
                    break
        self._update_child_visibility()
        self.request_layout()

    @property
    def effective_color(self) -> Color:
        """最终生效的主色（用户值优先于主题 primary）。"""
        return resolve_color(self.color, default_token="primary")

    @property
    def effective_hover_color(self) -> Color:
        """悬停色：自定义主色按 AntD 色板派生，否则 colorPrimaryHover。"""
        theme = theme_manager.current_theme
        if self.color is not None:
            return make_variants(self.color, theme=theme).hover
        return theme.primary_hover

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return tabs_metrics(self._size)["font_size"]

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self._rebuild_tab_titles()
        self.request_layout()

    _size: ComponentSize

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        # tab 标题组件快照了字号，size 变化需重建
        self._rebuild_tab_titles()
        self.request_layout()

    @property
    def effective_tab_height(self) -> int:
        """最终生效的选项卡高度（用户值优先于 size 档位默认值）。"""
        if self.tab_height is not None:
            return int(self.tab_height)
        return tabs_metrics(self._size)["tab_height"]

    @property
    def effective_indicator_height(self) -> int:
        """最终生效的指示条高度（用户值优先于 metrics 默认值）。"""
        if self.indicator_height is not None:
            return int(self.indicator_height)
        return tabs_metrics(self._size)["indicator_height"]

    def __init__(
        self,
        items: Optional[List[TabItem]] = None,
        active_key: Optional[str] = None,
        on_change: Optional[Callable[[str], None]] = None,
        color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        tab_height: Optional[int] = None,
        font_size: Optional[int] = None,
        indicator_height: Optional[int] = None,
        variant: Union[TabVariant, str] = TabVariant.LINE,
        tab_position: Union[TabPosition, str] = TabPosition.TOP,
        closable: bool = False,
        on_close: Optional[Callable[[str], None]] = None,
        extra: Optional[Component] = None,
        **kwargs,
    ):
        """
        Args:
            items: 选项卡项列表（每项必须有显式唯一 key）
            active_key: 当前激活 key（None 时选择首个可用项）
            on_change: 用户切换回调，接收激活 key
            color: 主题色（指示条颜色）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），决定选项卡高度/字号的默认值
            tab_height: 选项卡高度（None 使用 size 档位默认值）
            font_size: 标题字体大小（None 使用 size 档位默认值）
            indicator_height: 底部指示条高度（None 时使用 metrics 默认值）
            variant: 外观（line / card）
            tab_position: 标签栏位置（top / bottom / left / right）
            closable: 全部标签可关闭（TabItem.closable 可单条开启）
            on_close: 关闭回调（接收 key）
            extra: 标签栏附加内容（Component）
            **kwargs: 基类 Component 参数（如 key, id, on_click 等）
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._on_change = on_change
        self._active_key = ""
        # size setter 有相等性守卫（守卫会先读字段），super 后、setter 前初始化
        self._size = ComponentSize.MEDIUM
        self._items = items or []
        self._tab_titles: List[_TabTitle] = []
        self._title_rects: dict = {}
        self._content_rect: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
        self._on_close = on_close
        self._extra: Optional[Component] = None
        self._global_closable = False

        # property 参数走 setter（color/tab_height/font_size/indicator_height 需在 _rebuild_tab_titles 之前赋值；
        # size setter 会触发 _rebuild_tab_titles，须在其后）
        self.color = color
        self.tab_height = tab_height
        self.font_size = font_size
        self.indicator_height = indicator_height
        self.variant = self.convert_enum(variant, TabVariant)
        self.tab_position = self.convert_enum(tab_position, TabPosition)
        self.closable = closable
        self.size = self.convert_enum(size, ComponentSize)

        self.items = items or []

        if active_key is not None:
            self.active_key = active_key

        for item in self._items:
            if item.child:
                self.add_child(item.child)
        self._update_child_visibility()
        self.extra = extra

    def on_mount(self):
        """挂载时注册主题监听：主题切换时重建 tab 标题（标题组件快照了主题字号）。"""
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        super().on_unmount()

    def _on_theme_changed(self, theme_name: str):
        self._rebuild_tab_titles()
        self.request_layout()

    def _on_tab_close(self, idx: int):
        """关闭按钮：仅回调，不自动移除条目（由调用方更新 items）。"""
        if not 0 <= idx < len(self._items):
            return
        if self._on_close is not None:
            self._on_close(self._items[idx].key)

    def _on_tab_click(self, idx: int):
        item = self._items[idx]
        if item.disabled or item.key == self._active_key:
            return
        self._active_key = item.key
        self._update_child_visibility()
        self._rebuild_tab_titles()
        if self._on_change:
            self._on_change(item.key)
        self.request_layout()

    def _rebuild_tab_titles(self):
        """重建 tab 标题子组件"""
        # 移除旧的 tab titles（运行期重建：走卸载语义）
        for title in self._tab_titles:
            if title in self._children:
                self.remove_child(title)
        self._tab_titles.clear()

        # 创建新的 tab titles：插回子组件列表前部（与内容 child 的树序一致）
        for i, item in enumerate(self._items):
            is_active = item.key == self._active_key
            title = _TabTitle(
                label=item.label,
                idx=i,
                tabs_ref=self,
                disabled=item.disabled,
                is_active=is_active,
                font_size=self.effective_font_size,
                icon=item.icon,
                closable=item.closable or self._global_closable,
            )
            self._tab_titles.append(title)
            self.insert_child(i, title)

    def _update_child_visibility(self):
        for i, item in enumerate(self._items):
            if item.child:
                item.child.visible = item.key == self._active_key

    def get_preferred_size(self) -> Tuple[float, float]:
        return (300, self.effective_tab_height + 100)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = constraints.max_width if constraints.max_width != float("inf") else max(constraints.min_width, 300)
        bar = float(self.effective_tab_height)
        n = len(self._items)
        position = self.tab_position
        horizontal_bar = position in (TabPosition.TOP, TabPosition.BOTTOM)

        extra_w = extra_h = 0.0
        if self._extra is not None:
            if horizontal_bar:
                extra_w, extra_h = self._extra.layout(
                    BoxConstraints.loose(max(60.0, self.width * 0.4), bar)
                )
            else:
                extra_w, extra_h = self._extra.get_preferred_size()

        if horizontal_bar:
            title_w = max(40.0, (self.width - extra_w - (8 if extra_w else 0)) / max(1, n))
            bar_y = 0.0 if position is TabPosition.TOP else None  # 高度确定后再定
            for i, title in enumerate(self._tab_titles):
                title.layout(BoxConstraints.tight(title_w, bar))
                self._title_rects = getattr(self, "_title_rects", {})
                self._title_rects[i] = (i * title_w, bar_y or 0.0, title_w, bar)
            content_max_h = constraints.max_height - bar if constraints.max_height != float("inf") else float("inf")
            content_max_w = self.width
            content_x = 0.0
            content_y = bar
        else:
            bar_w = min(160.0, max(80.0, self.width * 0.3))
            title_h = bar
            for i, title in enumerate(self._tab_titles):
                title.layout(BoxConstraints.tight(bar_w, title_h))
                title_x = 0.0 if position is TabPosition.LEFT else self.width - bar_w
                title.set_bounds_internal(title_x, i * title_h, bar_w, title_h)
                self._title_rects[i] = (title_x, i * title_h, bar_w, title_h)
            content_max_h = constraints.max_height
            content_max_w = self.width - bar_w
            content_x = bar_w if position is TabPosition.LEFT else 0.0
            content_y = 0.0

        # 布局内容区域
        content_height = 0.0
        active_idx = self._active_index_of()
        if 0 <= active_idx < n:
            active_child = self._items[active_idx].child
            if active_child:
                content_constraints = BoxConstraints(
                    min_width=0,
                    max_width=max(0.0, content_max_w),
                    min_height=0,
                    max_height=max(0.0, content_max_h) if content_max_h != float("inf") else float("inf"),
                )
                child_w, child_h = active_child.layout(content_constraints)
                active_child.set_bounds_internal(content_x, content_y, child_w, child_h)
                content_height = child_h

        if horizontal_bar:
            desired_h = bar + max(content_height, 50)
        else:
            desired_h = max(bar * max(1, n) + extra_h, content_height, 80)
        if constraints.max_height != float("inf"):
            desired_h = min(desired_h, constraints.max_height)
        self.height = max(constraints.min_height, desired_h)

        # 位置/额外内容/内容区重新定位（高度确定后）
        if horizontal_bar:
            bar_y = 0.0 if position is TabPosition.TOP else self.height - bar
            for i, title in enumerate(self._tab_titles):
                x, _y, w, h = self._title_rects[i]
                title.set_bounds_internal(x, bar_y, w, h)
                self._title_rects[i] = (x, bar_y, w, h)
            if self._extra is not None:
                ew, eh = self._extra.layout(BoxConstraints.loose(max(60.0, self.width * 0.4), bar))
                self._extra.set_bounds_internal(
                    max(0.0, self.width - ew - 8), bar_y + (bar - eh) / 2, ew, eh
                )
            content_h = max(0.0, self.height - bar)
            self._content_rect = (0.0, bar_y + bar if position is TabPosition.TOP else 0.0, self.width, content_h)
            if position is TabPosition.BOTTOM and 0 <= active_idx < n and self._items[active_idx].child:
                child = self._items[active_idx].child
                assert child is not None
                child.set_bounds_internal(0.0, 0.0, child.width, child.height)
        else:
            if self._extra is not None:
                bar_w_est = self._title_rects[0][2] if self._title_rects else 120.0
                ew, eh = self._extra.layout(BoxConstraints.loose(bar_w_est, 40))
                x = 0.0 if position is TabPosition.LEFT else self.width - bar_w_est
                self._extra.set_bounds_internal(x, n * bar, ew, eh)
            content_w = max(0.0, self.width - (self._title_rects[0][2] if self._title_rects else 120))
            content_x = self._title_rects[0][2] if (self._title_rects and position is TabPosition.LEFT) else 0.0
            self._content_rect = (content_x, 0.0, content_w, self.height)
            if 0 <= active_idx < n and self._items[active_idx].child:
                child = self._items[active_idx].child
                assert child is not None
                child.set_bounds_internal(content_x, 0.0, child.width, child.height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        n = len(self._items)
        if n == 0:
            return
        bar = float(self.effective_tab_height)
        position = self.tab_position
        t = theme_manager.current_theme

        for title in self._tab_titles:
            title.paint(context)

        # 分隔线
        if position in (TabPosition.TOP, TabPosition.BOTTOM):
            line_y = bar if position is TabPosition.TOP else self.height - bar
            context.draw_line(0, line_y, self.width, line_y, t.border_secondary, 1)
        else:
            bar_w = self._title_rects[0][2] if self._title_rects else 120
            line_x = bar_w if position is TabPosition.LEFT else self.width - bar_w
            context.draw_line(line_x, 0, line_x, self.height, t.border_secondary, 1)

        # 指示条（line 外观）
        active_idx = self._active_index_of()
        if self.variant is TabVariant.LINE and 0 <= active_idx < n and active_idx in self._title_rects:
            x, y, w, h = self._title_rects[active_idx]
            ind = float(self.effective_indicator_height)
            if position is TabPosition.TOP:
                rect = Rect(x, y + h - ind, w, ind)
            elif position is TabPosition.BOTTOM:
                rect = Rect(x, y, w, ind)
            elif position is TabPosition.LEFT:
                rect = Rect(x + w - ind, y, ind, h)
            else:
                rect = Rect(x, y, ind, h)
            context.draw_rectangle(rect, fill_color=self.effective_color)

        if self._extra is not None and self._extra.visible:
            self._extra.paint(context)

        if 0 <= active_idx < n:
            active_child = self._items[active_idx].child
            if active_child:
                active_child.paint(context)

    def find_component_at(self, x, y):
        """标题按实际矩形命中；内容区 / extra 递归查找。"""
        if not self.contains_point(x, y):
            return None

        for idx, (tx, ty, tw, th) in getattr(self, "_title_rects", {}).items():
            if tx <= x < tx + tw and ty <= y < ty + th:
                if 0 <= idx < len(self._tab_titles):
                    return self._tab_titles[idx]
        if self._extra is not None and self._extra.visible:
            ex, ey = self._extra.offset_x, self._extra.offset_y
            result = self._extra.find_component_at(x - ex, y - ey)
            if result is not None:
                return result

        active_idx = self._active_index_of()
        if 0 <= active_idx < len(self._items):
            active_child = self._items[active_idx].child
            if active_child and active_child.visible:
                result = active_child.find_component_at(x - active_child.offset_x, y - active_child.offset_y)
                if result:
                    return result
        return self
