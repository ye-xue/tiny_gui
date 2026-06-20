"""
Notification 通知提醒框组件
在页面右上角显示通知消息
"""

import time
from typing import Optional, Callable, List, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentType, MessageType, NotificationPosition
from ...core.animation import Animatable


class NotificationItem:
    """通知项"""

    def __init__(
        self,
        title: str,
        message: str = "",
        type: Union[MessageType, str] = MessageType.INFO,
        duration: float = 0,
        on_close: Callable = None,
    ):
        self.title = title
        self.message = message
        self._type = Component.convert_enum(type, MessageType)
        self.duration = duration
        self.on_close = on_close
        self.create_time = time.time()
        self.visible = True

    @property
    def type(self) -> MessageType:
        return self._type

    @type.setter
    def type(self, value):
        self._type = Component.convert_enum(value, MessageType)


class Notification(Component, Animatable):
    """
    通知提醒框组件

    特性：
    - 支持多种类型（success/warning/error/info）
    - 支持自动关闭
    - 支持手动关闭
    - 支持堆叠显示
    - 右上角定位

    用法：
        notif = Notification()
        notif.add_item(NotificationItem(title="成功", message="操作完成", type=MessageType.SUCCESS))

    """

    _TYPE_COLOR_MAP = {
        MessageType.SUCCESS: DesignTokens.colors.success,
        MessageType.WARNING: DesignTokens.colors.warning,
        MessageType.ERROR: DesignTokens.colors.danger,
        MessageType.INFO: DesignTokens.colors.primary,
    }

    def __init__(
        self,
        position: Union[NotificationPosition, str] = NotificationPosition.TOP_RIGHT,
        offset: float = 16,
        item_gap: float = 12,
        max_count: int = None,
        **kwargs
    ):
        """
        Args:
            position: 通知出现位置，可选值 TOP_RIGHT/TOP_LEFT/BOTTOM_RIGHT/BOTTOM_LEFT
            offset: 距屏幕边缘的偏移量
            item_gap: 通知项之间的间距
            max_count: 最大显示数量，None 表示不限制
        """
        self._hovered_close = -1
        self._items: List[NotificationItem] = []

        super().__init__(**kwargs)

        self.offset = offset
        self.item_gap = item_gap
        self.max_count = max_count
        self.position = position

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    @property
    def position(self) -> NotificationPosition:
        return self._position

    @position.setter
    def position(self, value):
        self._position = self.convert_enum(value, NotificationPosition)
        self.request_layout()

    @property
    def offset(self):
        return self._offset

    @offset.setter
    def offset(self, value):
        self._offset = value
        self.request_layout()

    @property
    def item_gap(self):
        return self._item_gap

    @item_gap.setter
    def item_gap(self, value):
        self._item_gap = value
        self.request_layout()

    @property
    def max_count(self):
        return self._max_count

    @max_count.setter
    def max_count(self, value):
        self._max_count = value
        self.request_layout()

    def add_item(self, item: NotificationItem):
        self._items.append(item)
        self.request_layout()
        self._ensure_animation_registered()

    def remove_item(self, index: int):
        if 0 <= index < len(self._items):
            item = self._items[index]
            if item.on_close:
                item.on_close()
            self._items.pop(index)
            self.request_layout()
            self._check_animation_unregister()

    def _ensure_animation_registered(self):
        if not self.is_animation_active():
            return
        win = self.get_root_window()
        if win and hasattr(win, 'animation_manager'):
            win.animation_manager.register(self)

    def _check_animation_unregister(self):
        if self.is_animation_active():
            return
        win = self.get_root_window()
        if win and hasattr(win, 'animation_manager'):
            win.animation_manager.unregister(self)

    def _check_auto_close(self):
        now = time.time()
        changed = False
        for item in self._items[:]:
            if item.duration > 0 and now - item.create_time >= item.duration:
                if item.on_close:
                    item.on_close()
                self._items.remove(item)
                changed = True
        if changed:
            self.request_layout()
            self._check_animation_unregister()

    def is_animation_active(self) -> bool:
        return any(item.duration > 0 for item in self._items)

    def on_animation_frame(self, frame):
        self._check_auto_close()

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        y_offset = 0
        found = -1
        for i, item in enumerate(self._items):
            item_h = self._get_item_height(item)
            close_x = self.width - 30
            close_y = y_offset + 10
            if close_x <= local_x <= close_x + 20 and close_y <= local_y <= close_y + 20:
                found = i
                break
            y_offset += item_h + self._item_gap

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
        h = 16 + DesignTokens.typography.FONT_SIZE_BASE + 8
        if item.message:
            h += DesignTokens.typography.FONT_SIZE_SM + 8
        h += 16
        return h

    def get_preferred_size(self) -> Tuple[float, float]:
        w = 320
        total_h = 0
        for i, item in enumerate(self._items):
            total_h += self._get_item_height(item)
            if i < len(self._items) - 1:
                total_h += self._item_gap
        return (w, total_h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        y_offset = 0
        for i, item in enumerate(self._items):
            if not item.visible:
                continue
            self._render_item(context, item, y_offset, i == self._hovered_close)
            y_offset += self._get_item_height(item) + self._item_gap

    def _render_item(self, context: IGraphicsContext, item: NotificationItem, y_offset: float, close_hovered: bool):
        item_h = self._get_item_height(item)
        item_y = self.y + y_offset

        shadow_color = Color.from_rgba(0, 0, 0, 15)
        shadow_rect = Rect(self.x + 2, item_y + 2, self.width, item_h)
        context.draw_rectangle(shadow_rect, fill_color=shadow_color, radius=DesignTokens.border_radius.RADIUS_MD)

        bg_rgb = Color.from_hex(DesignTokens.colors.bg_white).to_rgb()
        msg_type = self.convert_enum(item.type, MessageType)
        color_hex = self._TYPE_COLOR_MAP.get(msg_type, DesignTokens.colors.primary)
        color_rgb = Color.from_hex(color_hex).to_rgb()
        item_rect = Rect(self.x, item_y, self.width, item_h)
        context.draw_rectangle(
            item_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(color_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_MD,
        )
        indicator_rect = Rect(self.x, item_y, 4, item_h)
        context.draw_rectangle(indicator_rect, fill_color=Color.from_tuple(color_rgb),
                               radius=2)

        font_title = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=700)
        title_rgb = Color.from_hex(DesignTokens.colors.text_primary).to_rgb()
        title_rect = Rect(self.x + 16, item_y + 14, self.width - 50, DesignTokens.typography.FONT_SIZE_BASE)
        context.draw_text(item.title, title_rect, font_title, Color.from_tuple(title_rgb))

        if item.message:
            font_msg = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
            msg_rgb = Color.from_hex(DesignTokens.colors.text_regular).to_rgb()
            msg_rect = Rect(self.x + 16, item_y + 14 + DesignTokens.typography.FONT_SIZE_BASE + 4,
                            self.width - 32, DesignTokens.typography.FONT_SIZE_SM)
            context.draw_text(item.message, msg_rect, font_msg, Color.from_tuple(msg_rgb))

        close_x = self.x + self.width - 20
        close_y = item_y + 20
        close_color = Color.from_hex(DesignTokens.colors.text_secondary)
        if close_hovered:
            close_color = Color.from_tuple(title_rgb)
        s = 4
        context.draw_line(close_x - s, close_y - s, close_x + s, close_y + s, close_color, 1.5)
        context.draw_line(close_x + s, close_y - s, close_x - s, close_y + s, close_color, 1.5)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
