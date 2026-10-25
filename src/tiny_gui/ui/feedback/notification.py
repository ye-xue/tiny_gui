"""
Notification 通知提醒框组件
在页面右上角显示通知消息

Ant Design 5.x 风格：
- 左侧类型图标（success/warning/error/info）
- 中间标题+内容区域
- 右上角关闭按钮
- 圆角卡片 + 轻阴影
"""

from typing import Callable, List, Optional, Tuple, Union

from ...core import Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..display.icons import CheckCircle, CloseCircle, ExclamationCircle, InfoCircle
from ..enums import MessageType, NotificationPosition
from ._overlay_base import _OverlayComponentBase


class NotificationItem:
    """通知项"""

    def __init__(
        self,
        title: str,
        message: str = "",
        type: Union[MessageType, str] = MessageType.INFO,
        duration: float = 0,
        on_close: Optional[Callable] = None,
    ):
        self.title = title
        self.message = message
        self._type = Component.convert_enum(type, MessageType)
        self.duration = duration
        self.on_close = on_close
        self.visible = True
        # 自动关闭定时器 id（duration > 0 时由 add_item 调度）
        self.timer_id: Optional[int] = None

    @property
    def type(self) -> MessageType:
        return self._type

    @type.setter
    def type(self, value):
        self._type = Component.convert_enum(value, MessageType)


class Notification(_OverlayComponentBase):
    """
    通知提醒框组件

    特性：
    - 支持多种类型（success/warning/error/info/primary）
    - 支持自动关闭
    - 支持手动关闭
    - 支持堆叠显示
    - 支持四个角落定位
    - Ant Design 5.x 风格：左侧图标 + 中间内容 + 右上关闭

    用法：
        notif = Notification()
        notif.add_item(NotificationItem(title="成功", message="操作完成", type=MessageType.SUCCESS))

    """

    # 注册到浮层栈的 notification 层级（由 _OverlayComponentBase 自动管理）
    _overlay_layer_name = "notification"

    # ── 声明式属性（reactive_attr）──
    position = reactive_attr(
        default=NotificationPosition.TOP_RIGHT, invalidates="layout", enum=NotificationPosition
    )
    offset: float = reactive_attr(default=16, invalidates="layout")
    item_gap: float = reactive_attr(default=12, invalidates="layout")
    max_count: Optional[int] = reactive_attr(default=None, invalidates="layout")

    _TYPE_ICON_MAP = {
        MessageType.SUCCESS: CheckCircle,
        MessageType.WARNING: ExclamationCircle,
        MessageType.ERROR: CloseCircle,
        MessageType.INFO: InfoCircle,
    }

    def _get_type_color(self, msg_type: MessageType):
        """按类型从当前主题动态解析图标颜色（主题切换安全）。"""
        color_map = {
            MessageType.SUCCESS: theme_manager.current_theme.success,
            MessageType.WARNING: theme_manager.current_theme.warning,
            MessageType.ERROR: theme_manager.current_theme.error,
            MessageType.INFO: theme_manager.current_theme.info,
        }
        return color_map.get(msg_type, theme_manager.current_theme.info)

    # antd notification 布局常量
    _ICON_SIZE = 24
    _PADDING_TOP = 14
    _PADDING_RIGHT = 26
    _PADDING_BOTTOM = 14
    _PADDING_LEFT = 13
    _CLOSE_SIZE = 16
    _GROUP_MARGIN_LEFT = 13
    _GROUP_MARGIN_RIGHT = 26

    def __init__(
        self,
        position: Union[NotificationPosition, str] = NotificationPosition.TOP_RIGHT,
        offset: float = 16,
        item_gap: float = 12,
        max_count: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            position: 通知出现位置，可选值 TOP_RIGHT/TOP_LEFT/BOTTOM_RIGHT/BOTTOM_LEFT
            offset: 距屏幕边缘的偏移量
            item_gap: 通知项之间的间距
            max_count: 最大显示数量，None 或 0 表示不限制（超出时移除最早的通知）
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_close = -1
        self._items: List[NotificationItem] = []
        # 绘制原点：组件布局框由层定位在 (0, 0)，实际绘制在 position/offset 指定处
        self._origin_x = 0.0
        self._origin_y = 0.0

        # property 参数走 setter
        self.offset = offset
        self.item_gap = item_gap
        self.max_count = max_count
        self.position = self.convert_enum(position, NotificationPosition)

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    @property
    def items(self) -> List[NotificationItem]:
        """当前通知条目（只读副本，自顶向下顺序）。"""
        return list(self._items)

    def add_item(self, item: NotificationItem):
        # 惰性采用（O1.3）：首次添加通知时采用到 "notification" 层
        self._ensure_adopted()
        self._items.append(item)
        # max_count=0 表示不限制（与 Message 一致）；超限时移除最早的通知
        limit = self.max_count
        if limit is not None and limit > 0:
            while len(self._items) > limit:
                self.remove_item(0)
        self.request_layout()
        if item.duration > 0:
            self._schedule_auto_close(item)

    def remove_item(self, index: int):
        if 0 <= index < len(self._items):
            item = self._items[index]
            if item.timer_id is not None:
                window = self.get_root_window()
                timer_manager = getattr(window, "timer_manager", None)
                if timer_manager is not None:
                    timer_manager.kill_timer(item.timer_id)
                item.timer_id = None
            if item.on_close:
                item.on_close()
            self._items.pop(index)
            self.request_layout()

    def _schedule_auto_close(self, item: NotificationItem):
        """自动关闭用一次性 timer 驱动（非动画帧循环，空闲零渲染）。"""
        if item.timer_id is not None:
            return
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            def on_timeout(it=item):
                if it in self._items:
                    self.remove_item(self._items.index(it))
            item.timer_id = timer_manager.set_timer(on_timeout, int(item.duration * 1000))

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        # 事件局部坐标 -> 堆叠坐标（组件布局框在层 (0,0)，绘制原点由 position 决定）
        local_x = event.local_x - self._origin_x
        local_y = event.local_y - self._origin_y

        y_offset = 0.0
        found = -1
        for i, item in enumerate(self._items):
            item_h = self._get_item_height(item)
            # 关闭按钮位置：右上角: 18px, right: 15px
            close_cx = self.width - 15
            close_cy = y_offset + 18
            half = self._CLOSE_SIZE / 2
            if close_cx - half <= local_x <= close_cx + half and close_cy - half <= local_y <= close_cy + half:
                found = i
                break
            y_offset += item_h + self.item_gap

        if found != self._hovered_close:
            self._hovered_close = found
            self.set_cursor(CursorType.HAND if found >= 0 else CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_close != -1:
            self._hovered_close = -1
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if self._hovered_close >= 0:
            self.remove_item(self._hovered_close)
            self._hovered_close = -1

    def _get_item_height(self, item: NotificationItem) -> float:
        # 内边距：上下 14px, icon size 24px
        # Title line height = icon size (24px)
        # Content margin-top 6px, line-height 24px
        h = self._PADDING_TOP + self._ICON_SIZE + self._PADDING_BOTTOM
        if item.message:
            h += 6 + 24  # content margin-top + line-height
        return h

    def get_preferred_size(self) -> Tuple[float, float]:
        # 宽度走主题 notification_width（antd notification 默认宽 384）
        w = theme_manager.current_theme.notification_width
        total_h = 0.0
        for i, item in enumerate(self._items):
            total_h += self._get_item_height(item)
            if i < len(self._items) - 1:
                total_h += self.item_gap
        return (w, total_h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        self._update_origin(constraints.max_width, constraints.max_height)
        return (self.width, self.height)

    def _update_origin(self, viewport_width: float, viewport_height: float):
        """按 position/offset 计算堆叠原点（窗口坐标，层内子组件定位在 (0,0)）。"""
        margin = float(self.offset)
        if self.position in (NotificationPosition.TOP_LEFT, NotificationPosition.BOTTOM_LEFT):
            self._origin_x = margin
        else:
            self._origin_x = max(margin, viewport_width - margin - self.width)

        if self.position in (NotificationPosition.TOP_LEFT, NotificationPosition.TOP_RIGHT):
            self._origin_y = margin
        else:
            self._origin_y = max(margin, viewport_height - margin - self.height)

    def render(self, context: IGraphicsContext):
        if not self._items:
            return
        context.save()
        context.translate(self._origin_x, self._origin_y)
        y_offset = 0.0
        for i, item in enumerate(self._items):
            if not item.visible:
                continue
            self._render_item(context, item, y_offset, i == self._hovered_close)
            y_offset += self._get_item_height(item) + self.item_gap
        context.restore()

    def _render_item(self, context: IGraphicsContext, item: NotificationItem, y_offset: float, close_hovered: bool):
        item_h = self._get_item_height(item)
        item_y = y_offset

        # ✅ antd 语义：通知浮层 = colorBgElevated + boxShadow
        shadow_color = theme_manager.current_theme.shadow_medium_color
        shadow_offset_y = theme_manager.current_theme.shadow_medium_offset_y
        shadow_rect = Rect(1, item_y + shadow_offset_y, self.width, item_h)
        context.draw_rectangle(shadow_rect, fill_color=shadow_color, radius=theme_manager.current_theme.border_radius)

        # 通知容器：bg_elevated + border_secondary
        item_rect = Rect(0, item_y, self.width, item_h)
        context.draw_rectangle(
            item_rect,
            fill_color=theme_manager.current_theme.bg_elevated,
            border_color=theme_manager.current_theme.border_secondary,
            border_width=1,
            radius=theme_manager.current_theme.border_radius,
        )

        # 类型图标（类型色只出现在图标上）
        msg_type = self.convert_enum(item.type, MessageType)
        color_hex = self._get_type_color(msg_type)
        icon_class = self._TYPE_ICON_MAP.get(msg_type, InfoCircle)
        icon_size = self._ICON_SIZE
        icon_x = self._PADDING_LEFT
        icon_y_center = y_offset + self._PADDING_TOP + icon_size / 2
        icon = icon_class(size=icon_size, color=color_hex)
        icon.parent = self
        icon.layout(BoxConstraints.tight(icon_size, icon_size))
        icon.set_bounds_internal(icon_x, icon_y_center - icon_size / 2, icon_size, icon_size)
        icon.update_absolute_position()
        icon.paint(context)

        # 标题与内容组
        group_x = self._PADDING_LEFT + icon_size + self._GROUP_MARGIN_LEFT
        group_right = self._PADDING_RIGHT + self._CLOSE_SIZE
        group_w = self.width - group_x - group_right

        # 标题：加粗 16px colorText
        font_title = Font(size=theme_manager.current_theme.font_size_lg, weight=700)
        title_rect = Rect(group_x, item_y + self._PADDING_TOP, group_w, self._ICON_SIZE)
        context.draw_text(item.title, title_rect, font_title, theme_manager.current_theme.text)

        # 内容：14px colorTextSecondary
        if item.message:
            font_msg = Font(size=theme_manager.current_theme.font_size_base, weight=400)
            msg_y = item_y + self._PADDING_TOP + self._ICON_SIZE + 6
            msg_rect = Rect(group_x, msg_y, group_w, 24)
            context.draw_text(item.message, msg_rect, font_msg, theme_manager.current_theme.text_secondary)

        # 关闭按钮位置：右上角: 18px, right: 15px
        close_cx = self.width - 15
        close_cy = item_y + 18
        # 关闭按钮色：text_placeholder，hover text_tertiary
        if close_hovered:
            close_color = theme_manager.current_theme.text_tertiary
        else:
            close_color = theme_manager.current_theme.text_placeholder
        s = 5
        context.draw_line(close_cx - s, close_cy - s, close_cx + s, close_cy + s, close_color, 1.5)
        context.draw_line(close_cx + s, close_cy - s, close_cx - s, close_cy + s, close_color, 1.5)

    def find_component_at(self, x: float, y: float) -> Optional[Component]:
        """按绘制位置命中（布局框在层 (0,0)，通知实际绘制在 position/offset 原点）。"""
        if not self.visible:
            return None
        if not (
            self._origin_x <= x < self._origin_x + self.width
            and self._origin_y <= y < self._origin_y + self.height
        ):
            return None
        return self

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界（局部坐标）：通知在布局框外按 position/offset 绘制。

        §18 溢出声明：render 以 ``_origin_x/_origin_y`` 为原点绘制（含右侧/下方
        阴影），返回保守边界供视口剔除与分层渲染脏区归因使用。
        """
        shadow_dy = max(float(theme_manager.current_theme.shadow_medium_offset_y), 0.0)
        return (self._origin_x, self._origin_y, self.width + 1.0, self.height + shadow_dy)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        x = abs_x + self._origin_x
        y = abs_y + self._origin_y
        return x <= window_mouse_x < x + self.width and y <= window_mouse_y < y + self.height
