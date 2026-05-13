"""
Tooltip 文字提示组件
鼠标悬停时显示提示信息
"""

import time
from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ..enums import ComponentSize, TooltipPosition


class Tooltip(Component):
    """
    文字提示组件

    特性：
    - 鼠标悬停延迟显示
    - 支持四个方向弹出
    - 支持自定义内容
    - 自动调整位置避免溢出
    - 支持自定义延迟时间

    用法：
        Tooltip(
            content="这是一段提示文字",
            child=Text(text="悬停查看")
        )
    """

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str):
        self._content = value
        self.request_repaint()

    @property
    def position(self) -> TooltipPosition:
        return self._position

    @position.setter
    def position(self, value):
        self._position = self.convert_enum(value, TooltipPosition)
        self.request_repaint()

    @property
    def delay(self) -> float:
        return self._delay

    @delay.setter
    def delay(self, value: float):
        self._delay = value

    def __init__(
        self,
        content: str = "",
        child: Component = None,
        position: Union[TooltipPosition, str] = TooltipPosition.TOP,
        delay: float = 0.3,
        color: str = None,
        text_color: str = None,
        font_size: int = None,
        padding: int = None,
        **kwargs
    ):
        super().__init__(**kwargs)

        self.init_props(content=content, position=position, delay=delay)
        self._child = child
        self._bg_color = color or '#303133'
        self._text_color = text_color or '#ffffff'
        self._font_size = font_size or DesignTokens.typography.FONT_SIZE_SM
        self._tooltip_padding = padding or 8

        self._visible_tooltip = False
        self._hover_start_time = 0
        self._tooltip_width = 0
        self._tooltip_height = 0
        self._show_timer_id = None

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)

    def _handle_mouse_enter(self, event):
        self._hover_start_time = time.time()
        self._schedule_show()

    def _schedule_show(self):
        if self._visible_tooltip or not self._content:
            return

        window = self.get_root_window()
        if not window or not hasattr(window, 'timer_manager'):
            return

        delay_ms = int(self._delay * 1000)
        self._show_timer_id = window.timer_manager.set_timer(
            self._on_show_timer, delay_ms
        )

    def _on_show_timer(self):
        if self._hover_start_time == 0:
            return
        elapsed = time.time() - self._hover_start_time
        if elapsed >= self._delay and not self._visible_tooltip:
            self._visible_tooltip = True
            self._measure_tooltip()
            self.request_repaint()
        self._show_timer_id = None

    def _cancel_show_timer(self):
        if self._show_timer_id is not None:
            window = self.get_root_window()
            if window and hasattr(window, 'timer_manager'):
                window.timer_manager.kill_timer(self._show_timer_id)
            self._show_timer_id = None

    def _handle_mouse_leave(self, event):
        self._hover_start_time = 0
        self._cancel_show_timer()
        if self._visible_tooltip:
            self._visible_tooltip = False
            self.request_repaint()

    def _measure_tooltip(self):
        char_count = len(self._content)
        chinese_chars = sum(1 for c in self._content if '\u4e00' <= c <= '\u9fff')
        other_chars = char_count - chinese_chars
        self._tooltip_width = chinese_chars * self._font_size + other_chars * (self._font_size * 0.6) + self._tooltip_padding * 2
        self._tooltip_height = self._font_size + self._tooltip_padding * 2

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            child_constraints = BoxConstraints(
                min_width=constraints.min_width,
                max_width=constraints.max_width,
                min_height=constraints.min_height,
                max_height=constraints.max_height,
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
            self.width = child_w
            self.height = child_h
        else:
            self.width = 0
            self.height = 0
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._child and self._child.visible:
            orig_x, orig_y = self._child.x, self._child.y
            self._child.x = self.x + orig_x
            self._child.y = self.y + orig_y
            self._child.render(context)
            self._child.x, self._child.y = orig_x, orig_y

        if self._visible_tooltip and self._content:
            self._render_tooltip(context)

    def _render_tooltip(self, context: IGraphicsContext):
        tw = self._tooltip_width
        th = self._tooltip_height
        gap = 6

        if self._position == TooltipPosition.TOP:
            tx = self.x + (self.width - tw) / 2
            ty = self.y - th - gap
        elif self._position == TooltipPosition.BOTTOM:
            tx = self.x + (self.width - tw) / 2
            ty = self.y + self.height + gap
        elif self._position == TooltipPosition.LEFT:
            tx = self.x - tw - gap
            ty = self.y + (self.height - th) / 2
        else:
            tx = self.x + self.width + gap
            ty = self.y + (self.height - th) / 2

        bg_rgb = DesignTokens.colors.to_rgb(self._bg_color)
        text_rgb = DesignTokens.colors.to_rgb(self._text_color)

        tooltip_rect = Rect(tx, ty, tw, th)
        context.draw_rectangle(
            tooltip_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=None,
            radius=4,
        )

        font = Font(size=self._font_size, weight=400)
        text_rect = Rect(tx + self._tooltip_padding, ty + self._tooltip_padding / 2,
                         tw - self._tooltip_padding * 2, self._font_size)
        context.draw_text(self._content, text_rect, font, Color.from_tuple(text_rgb))

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
