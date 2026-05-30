"""
Slider 滑块组件
数值范围选择，支持拖拽和点击
"""

import math
from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentSize, SliderStyle


class Slider(Component):
    """
    滑块组件

    特性：
    - 支持拖拽和点击调整数值
    - 支持设置最小值/最大值/步长
    - 支持显示当前值
    - 支持禁用状态
    - 支持自定义颜色

    用法：
        slider = Slider(min_val=0, max_val=100, value=50, on_change=lambda v: print(v))
        slider = Slider(min_val=0, max_val=1, step=0.1, value=0.5)
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'height': 20,
            'track_height': 4,
            'thumb_size': 14,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
        },
        ComponentSize.DEFAULT: {
            'height': 28,
            'track_height': 6,
            'thumb_size': 18,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
        },
        ComponentSize.LARGE: {
            'height': 36,
            'track_height': 8,
            'thumb_size': 22,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
        }
    }

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, val: float):
        self._value = self._clamp_value(val)
        self.request_repaint()

    @property
    def min_val(self) -> float:
        return self._min_val

    @min_val.setter
    def min_val(self, val: float):
        self._min_val = val
        self._value = self._clamp_value(self._value)
        self.request_layout()

    @property
    def max_val(self) -> float:
        return self._max_val

    @max_val.setter
    def max_val(self, val: float):
        self._max_val = val
        self._value = self._clamp_value(self._value)
        self.request_layout()

    @property
    def step(self) -> float:
        return self._step

    @step.setter
    def step(self, val: float):
        self._step = val

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, val: ComponentSize):
        self._size = self.convert_enum(val, ComponentSize)

    def __init__(
        self,
        value: float = 0,
        min_val: float = 0,
        max_val: float = 100,
        step: float = 1,
        on_change: Callable[[float], None] = None,
        show_value: bool = False,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        style: Union[SliderStyle, str] = SliderStyle.DEFAULT,
        enabled: bool = True,
        color: str = DesignTokens.colors.primary,
        track_height: int = None,
        thumb_size: int = None,
        font_size: int = None,
        **kwargs
    ):
        self._dragging = False
        self._hovered = False
        self._min_val = min_val
        self._max_val = max_val
        self._step = step
        self._on_change = on_change
        self._show_value = show_value
        self._style = self.convert_enum(style, SliderStyle)
        self._track_height = track_height

        super().__init__(**kwargs)

        self.size = size
        self.enabled = enabled
        self.value = value
        self.color = color
        self.thumb_size = thumb_size
        self.font_size = font_size

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    def _clamp_value(self, val: float) -> float:
        val = max(self._min_val, min(self._max_val, val))
        if self._step > 0:
            val = math.floor(val / self._step) * self._step
        return val

    @property
    def show_value(self) -> bool:
        return self._show_value

    @show_value.setter
    def show_value(self, value: bool):
        self._show_value = value
        self.request_repaint()

    @property
    def style(self) -> SliderStyle:
        return self._style

    @style.setter
    def style(self, value):
        self._style = self.convert_enum(value, SliderStyle)
        self.request_layout()

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, value: str):
        self._color = value
        self.request_repaint()

    @property
    def thumb_size(self) -> Optional[int]:
        return self._thumb_size

    @thumb_size.setter
    def thumb_size(self, val: Optional[int]):
        self._thumb_size = val
        self.request_layout()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, val: Optional[int]):
        self._font_size = val
        self.request_repaint()

    @property
    def effective_track_height(self) -> int:
        if self._track_height is not None:
            return self._track_height
        return self._SIZE_CONFIG[self._size]['track_height']

    @property
    def effective_thumb_size(self) -> int:
        if self._thumb_size is not None:
            return self._thumb_size
        return self._SIZE_CONFIG[self._size]['thumb_size']

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    def _get_track_rect(self) -> Rect:
        padding = self.effective_thumb_size / 2
        track_y = self._absolute_y + (self.height - self.effective_track_height) / 2
        return Rect(self._absolute_x + padding, track_y, self.width - self.effective_thumb_size, self.effective_track_height)

    def _get_thumb_x(self) -> float:
        if self._max_val == self._min_val:
            ratio = 0
        else:
            ratio = (self._value - self._min_val) / (self._max_val - self._min_val)
        padding = self.effective_thumb_size / 2
        return self._absolute_x + padding + ratio * (self.width - self.effective_thumb_size)

    def _value_from_x(self, mouse_x: float) -> float:
        padding = self.effective_thumb_size / 2
        track_width = self.width - self.effective_thumb_size
        if track_width <= 0:
            return self._min_val
        ratio = (mouse_x - self.x - padding) / track_width
        ratio = max(0, min(1, ratio))
        return self._min_val + ratio * (self._max_val - self._min_val)

    def _handle_mouse_enter(self, event):
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        if not self._dragging:
            self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if not self.enabled or not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x

        new_val = self._value_from_x(local_x)
        new_val = self._clamp_value(new_val)

        if new_val != self._value:
            self._value = new_val
            if self._on_change:
                self._on_change(self._value)

        self._dragging = True
        window = self.get_root_window()
        if window and hasattr(window, 'focus_manager'):
            window.focus_manager.request_mouse_capture(self)
        self.request_repaint()

    def _handle_mouse_move(self, event):
        if not self._dragging or not self.enabled:
            return
        if not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x

        new_val = self._value_from_x(local_x)
        new_val = self._clamp_value(new_val)

        if new_val != self._value:
            self._value = new_val
            if self._on_change:
                self._on_change(self._value)
            self.request_repaint()

    def _handle_mouse_up(self, event):
        if self._dragging:
            self._dragging = False
            window = self.get_root_window()
            if window and hasattr(window, 'focus_manager'):
                window.focus_manager.release_mouse_capture(self)
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        config = self._SIZE_CONFIG[self._size]
        h = config['height']
        w = 200
        if self._show_value:
            w += 40
        return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        track_rect = self._get_track_rect()
        thumb_x = self._get_thumb_x()
        thumb_y = self._absolute_y + self.height / 2
        thumb = self.effective_thumb_size

        if not self.enabled:
            track_bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            track_fill_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            thumb_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_base)
        else:
            track_bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
            track_fill_rgb = DesignTokens.colors.to_rgb(self._color)
            if self._hovered or self._dragging:
                thumb_rgb = DesignTokens.colors.to_rgb(self._color)
            else:
                thumb_rgb = (255, 255, 255)

        track_radius = self.effective_track_height / 2

        bg_track = Rect(track_rect.x, track_rect.y, track_rect.width, track_rect.height)
        context.draw_rectangle(
            bg_track,
            fill_color=Color.from_tuple(track_bg_rgb),
            border_color=None,
            radius=track_radius,
        )

        if self._max_val > self._min_val:
            ratio = (self._value - self._min_val) / (self._max_val - self._min_val)
            fill_width = ratio * track_rect.width
            if fill_width > 0:
                context.save_clip()
                try:
                    context.clip_rect(
                        track_rect.x,
                        track_rect.y - 1,
                        fill_width,
                        track_rect.height + 2,
                    )
                    context.draw_rectangle(
                        bg_track,
                        fill_color=Color.from_tuple(track_fill_rgb),
                        border_color=None,
                        radius=track_radius,
                    )
                finally:
                    context.restore_clip()

        thumb_radius = thumb / 2

        thumb_rect = Rect(thumb_x - thumb / 2, thumb_y - thumb / 2, thumb, thumb)
        thumb_fill = Color.from_tuple(thumb_rgb)
        if self.enabled and not self._dragging and not self._hovered:
            context.draw_rectangle(
                thumb_rect,
                fill_color=thumb_fill,
                border_color=Color.from_tuple(DesignTokens.colors.to_rgb(self._color)),
                border_width=2,
                radius=thumb_radius,
            )
        else:
            context.draw_rectangle(
                thumb_rect,
                fill_color=thumb_fill,
                border_color=None,
                radius=thumb_radius,
            )

        if self._show_value:
            val_text = f"{self._value:.0f}" if self._step >= 1 else f"{self._value:.1f}"
            font = Font(size=self.effective_font_size, weight=400)
            text_color_hex = DesignTokens.colors.text_regular
            text_rgb = DesignTokens.colors.to_rgb(text_color_hex)
            text_color = Color.from_tuple(text_rgb)

            val_x = self._absolute_x + self.width + DesignTokens.spacing.SPACING_2
            val_y = self._absolute_y + (self.height - self.effective_font_size) / 2
            val_rect = Rect(val_x, val_y, 40, self.effective_font_size)
            context.draw_text(val_text, val_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled and not self._dragging:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
