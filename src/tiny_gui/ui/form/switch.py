"""
Switch 开关组件
布尔值切换控件，比 Checkbox 更直观
"""

import math
from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentSize


class Switch(Component):
    """
    开关组件

    特性：
    - 滑块式布尔切换
    - 平滑的视觉反馈
    - 支持禁用状态
    - 支持自定义颜色和尺寸
    - 支持活跃/非活跃文字标签

    用法：
        switch = Switch(value=True, on_change=lambda v: print(v))
        switch = Switch(label="启用通知", active_text="开", inactive_text="关")
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'width': 36,
            'height': 18,
            'thumb_size': 14,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
        },
        ComponentSize.DEFAULT: {
            'width': 44,
            'height': 22,
            'thumb_size': 18,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
        },
        ComponentSize.LARGE: {
            'width': 52,
            'height': 26,
            'thumb_size': 22,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
        }
    }

    @property
    def value(self) -> bool:
        return self._value

    @value.setter
    def value(self, val: bool):
        self._value = val
        self.request_repaint()

    @property
    def label(self) -> str:
        return self._label

    @label.setter
    def label(self, val: str):
        self._label = val
        self.request_layout()

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, val: ComponentSize):
        self._size = self.convert_enum(val, ComponentSize)

    def __init__(
        self,
        value: bool = False,
        label: str = "",
        active_text: str = "",
        inactive_text: str = "",
        on_change: Callable[[bool], None] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        enabled: bool = True,
        active_color: str = DesignTokens.colors.primary,
        inactive_color: str = DesignTokens.colors.border_base,
        width: int = None,
        height: int = None,
        thumb_size: int = None,
        font_size: int = None,
        **kwargs
    ):
        self._hovered = False
        self._pressed = False
        self._on_change = on_change

        super().__init__(**kwargs)

        self.size = size
        self.enabled = enabled
        self.value = value
        self.label = label
        self.active_text = active_text
        self.inactive_text = inactive_text
        self.active_color = active_color
        self.inactive_color = inactive_color
        self.width = width
        self.height = height
        self.thumb_size = thumb_size
        self.font_size = font_size

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    @property
    def active_text(self) -> str:
        return self._active_text

    @active_text.setter
    def active_text(self, value: str):
        self._active_text = value
        self.request_repaint()

    @property
    def inactive_text(self) -> str:
        return self._inactive_text

    @inactive_text.setter
    def inactive_text(self, value: str):
        self._inactive_text = value
        self.request_repaint()

    @property
    def effective_width(self) -> int:
        if self._width is not None:
            return self._width
        return self._SIZE_CONFIG[self._size]['width']

    @property
    def effective_height(self) -> int:
        if self._height is not None:
            return self._height
        return self._SIZE_CONFIG[self._size]['height']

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

    @property
    def active_color(self) -> str:
        return self._active_color

    @active_color.setter
    def active_color(self, val: str):
        self._active_color = val
        self.request_repaint()

    @property
    def inactive_color(self) -> str:
        return self._inactive_color

    @inactive_color.setter
    def inactive_color(self, val: str):
        self._inactive_color = val
        self.request_repaint()

    @property
    def width(self) -> Optional[int]:
        return self._width

    @width.setter
    def width(self, val: Optional[int]):
        self._width = val
        self.request_layout()

    @property
    def height(self) -> Optional[int]:
        return self._height

    @height.setter
    def height(self, val: Optional[int]):
        self._height = val
        self.request_layout()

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

    def _handle_mouse_enter(self, event):
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        self._pressed = False
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if self.enabled:
            self._pressed = True
            self.request_repaint()

    def _handle_mouse_up(self, event):
        if self.enabled and self._pressed:
            self._pressed = False
            self._value = not self._value
            if self._on_change:
                self._on_change(self._value)
            self.request_repaint()

    def _estimate_text_width(self, text: str, font_size: int) -> float:
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text) - chinese_chars
        return chinese_chars * font_size + other_chars * (font_size * 0.6)

    def _calculate_inner_text_switch_width(self) -> float:
        if not self._active_text and not self._inactive_text:
            return 0

        inner_font_size = max(9, self.effective_font_size - 4)
        max_text = max(self._active_text, self._inactive_text, key=len)
        text_w = self._estimate_text_width(max_text, inner_font_size)

        thumb = self.effective_thumb_size
        sh = self.effective_height
        padding = (sh - thumb) / 2
        min_sw = padding * 2 + thumb + text_w + 8
        return min_sw

    def _get_effective_switch_width(self) -> float:
        sw = self.effective_width
        inner_sw = self._calculate_inner_text_switch_width()
        if inner_sw > sw:
            sw = inner_sw
        return sw

    def get_preferred_size(self) -> Tuple[float, float]:
        sw = self._get_effective_switch_width()
        sh = self.effective_height
        h = max(sh, self.effective_font_size + 4)

        w = sw
        if self._label:
            label_width = self._estimate_text_width(self._label, self.effective_font_size) + 8
            w += DesignTokens.spacing.SPACING_2 + label_width

        return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        sw = self._get_effective_switch_width()
        sh = self.effective_height
        thumb = self.effective_thumb_size
        track_y = self.y + (self.height - sh) / 2

        if not self.enabled:
            if self._value:
                track_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
                track_rgb = tuple(int(c * 0.5) for c in track_rgb)
            else:
                track_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            thumb_rgb = (255, 255, 255)
        elif self._value:
            if self._hovered:
                base_rgb = DesignTokens.colors.to_rgb(self._active_color)
                track_rgb = tuple(min(255, int(c * 1.1)) for c in base_rgb)
            else:
                track_rgb = DesignTokens.colors.to_rgb(self._active_color)
            thumb_rgb = (255, 255, 255)
        else:
            if self._hovered:
                track_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_base)
            else:
                track_rgb = DesignTokens.colors.to_rgb(self._inactive_color)
            thumb_rgb = (255, 255, 255)

        track_rect = Rect(self.x, track_y, sw, sh)
        context.draw_rectangle(
            track_rect,
            fill_color=Color.from_tuple(track_rgb),
            border_color=None,
            radius=sh / 2,
        )

        padding = (sh - thumb) / 2
        if self._value:
            thumb_x = self.x + sw - thumb - padding
        else:
            thumb_x = self.x + padding
        thumb_y = track_y + padding

        thumb_rect = Rect(thumb_x, thumb_y, thumb, thumb)
        context.draw_rectangle(
            thumb_rect,
            fill_color=Color.from_tuple(thumb_rgb),
            border_color=None,
            radius=thumb / 2,
        )

        inner_text = self._active_text if self._value else self._inactive_text
        if inner_text:
            font = Font(size=max(9, self.effective_font_size - 4), weight=400)
            text_rgb = (255, 255, 255)
            text_color = Color.from_tuple(text_rgb)
            tw, th = context.measure_text(inner_text, font) if hasattr(context, 'measure_text') else (len(inner_text) * 6, self.effective_font_size - 4)

            available_width = sw - thumb - padding * 2
            if self._value:
                text_x = self.x + padding + (available_width - tw) / 2
            else:
                text_x = self.x + padding + thumb + (available_width - tw) / 2
            text_y = track_y + (sh - th) / 2
            text_rect = Rect(text_x, text_y, tw, th)
            context.draw_text(inner_text, text_rect, font, text_color)

        if self._label:
            label_x = self.x + sw + DesignTokens.spacing.SPACING_2
            font = Font(size=self.effective_font_size, weight=400)

            if not self.enabled:
                text_color_hex = DesignTokens.colors.text_secondary
            else:
                text_color_hex = DesignTokens.colors.text_regular
            text_rgb = DesignTokens.colors.to_rgb(text_color_hex)
            text_color = Color.from_tuple(text_rgb)

            tw, th = context.measure_text(self._label, font) if hasattr(context, 'measure_text') else (len(self._label) * self.effective_font_size * 0.6, self.effective_font_size)
            label_y = self.y + (self.height - th) / 2
            label_rect = Rect(label_x, label_y, self.width - sw - DesignTokens.spacing.SPACING_2, th)
            context.draw_text(self._label, label_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
