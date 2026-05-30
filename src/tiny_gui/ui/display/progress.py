"""
Progress 进度条组件
操作进度反馈，支持线性和环形两种模式
"""

import math
from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens
from ..enums import ComponentType, ComponentSize


class Progress(Component):
    """
    进度条组件

    特性：
    - 支持线性进度条（默认）
    - 支持环形进度条
    - 支持不确定进度（动画）
    - 支持自定义颜色
    - 支持显示百分比文字

    用法：
        progress = Progress(value=60)
        progress = Progress(value=0.8, type="circle")
        progress = Progress(indeterminate=True)
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'bar_height': 6,
            'circle_size': 60,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
        },
        ComponentSize.DEFAULT: {
            'bar_height': 10,
            'circle_size': 80,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
        },
        ComponentSize.LARGE: {
            'bar_height': 14,
            'circle_size': 100,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
        }
    }

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, val: float):
        self._value = max(0, min(100, val))
        self.request_repaint()

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, val: ComponentSize):
        self._size = self.convert_enum(val, ComponentSize)

    def __init__(
        self,
        value: float = 0,
        max_value: float = 100,
        indeterminate: bool = False,
        circle: bool = False,
        show_text: bool = False,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        color: str = DesignTokens.colors.primary,
        track_color: str = DesignTokens.colors.bg_page,
        stroke_width: int = None,
        bar_height: int = None,
        circle_size: int = None,
        font_size: int = None,
        **kwargs
    ):
        super().__init__(**kwargs)

        self.value = value
        self.size = size
        self.indeterminate = indeterminate
        self.circle = circle
        self.show_text = show_text
        self.color = color
        self._max_value = max_value
        self.track_color = track_color
        self.stroke_width = stroke_width
        self.bar_height = bar_height
        self.circle_size = circle_size
        self.font_size = font_size
        self._anim_offset = 0.0
        self._animation_active = False

    @property
    def max_value(self) -> float:
        return self._max_value

    @max_value.setter
    def max_value(self, val: float):
        self._max_value = val
        self.request_repaint()

    @property
    def indeterminate(self) -> bool:
        return self._indeterminate

    @indeterminate.setter
    def indeterminate(self, val: bool):
        self._indeterminate = val
        self.request_repaint()

    @property
    def circle(self) -> bool:
        return self._circle

    @circle.setter
    def circle(self, val: bool):
        self._circle = val
        self.request_layout()

    @property
    def show_text(self) -> bool:
        return self._show_text

    @show_text.setter
    def show_text(self, val: bool):
        self._show_text = val
        self.request_repaint()

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, val: str):
        self._color = val
        self.request_repaint()

    @property
    def track_color(self) -> str:
        return self._track_color

    @track_color.setter
    def track_color(self, val: str):
        self._track_color = val
        self.request_repaint()

    @property
    def stroke_width(self) -> Optional[int]:
        return self._stroke_width

    @stroke_width.setter
    def stroke_width(self, val: Optional[int]):
        self._stroke_width = val
        self.request_repaint()

    @property
    def bar_height(self) -> Optional[int]:
        return self._bar_height

    @bar_height.setter
    def bar_height(self, val: Optional[int]):
        self._bar_height = val
        self.request_repaint()

    @property
    def circle_size(self) -> Optional[int]:
        return self._circle_size

    @circle_size.setter
    def circle_size(self, val: Optional[int]):
        self._circle_size = val
        self.request_repaint()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, val: Optional[int]):
        self._font_size = val
        self.request_repaint()

    @property
    def effective_bar_height(self) -> int:
        if self._bar_height is not None:
            return self._bar_height
        return self._SIZE_CONFIG[self._size]['bar_height']

    @property
    def effective_circle_size(self) -> int:
        if self._circle_size is not None:
            return self._circle_size
        return self._SIZE_CONFIG[self._size]['circle_size']

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    @property
    def effective_color(self) -> str:
        return self._color

    @property
    def percentage(self) -> float:
        if self._max_value <= 0:
            return 0
        return (self._value / self._max_value) * 100

    def mount(self):
        super().mount()
        if self._indeterminate:
            self._start_animation()

    def _start_animation(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            self._animation_active = True
            window.animation_manager.register(self)

    def stop_animation(self):
        if self._animation_active:
            self._animation_active = False
            window = self.get_root_window()
            if window and hasattr(window, 'animation_manager'):
                window.animation_manager.unregister(self)

    def on_animation_frame(self, frame):
        if not self._animation_active:
            return
        self._anim_offset += frame.delta_time * 100
        if self._anim_offset > 200:
            self._anim_offset = -50
        self.request_repaint()

    def is_animation_active(self) -> bool:
        return self._animation_active and self.visible

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._circle:
            s = self.effective_circle_size
            return (s, s)
        else:
            w = 200
            h = self.effective_bar_height
            if self._show_text:
                h = max(h, self.effective_font_size + 4)
            return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._circle:
            self._render_circle(context)
        else:
            self._render_bar(context)

    def _render_bar(self, context: IGraphicsContext):
        bar_h = self.effective_bar_height
        bar_y = self._absolute_y + (self.height - bar_h) / 2

        track_rgb = DesignTokens.colors.to_rgb(self._track_color)
        track_rect = Rect(self._absolute_x, bar_y, self.width, bar_h)
        r = bar_h / 2
        context.draw_rectangle(
            track_rect,
            fill_color=Color.from_tuple(track_rgb),
            border_color=None,
            radius=r,
        )

        if self._indeterminate:
            bar_width = self.width * 0.3
            offset = self._anim_offset % (self.width + bar_width) - bar_width
            fill_rect = Rect(self._absolute_x + offset, bar_y, bar_width, bar_h)
            fill_rgb = DesignTokens.colors.to_rgb(self._color)
            context.draw_rectangle(
                fill_rect,
                fill_color=Color.from_tuple(fill_rgb),
                border_color=None,
                radius=r,
            )
        else:
            pct = self.percentage / 100
            fill_width = max(0, self.width * pct)
            if fill_width > 0:
                fill_rect = Rect(self._absolute_x, bar_y, fill_width, bar_h)
                fill_rgb = DesignTokens.colors.to_rgb(self._color)
                context.draw_rectangle(
                    fill_rect,
                    fill_color=Color.from_tuple(fill_rgb),
                    border_color=None,
                    radius=r,
                )

        if self._show_text and not self._indeterminate:
            pct_text = f"{self.percentage:.0f}%"
            font = Font(size=self.effective_font_size, weight=400)
            text_color_hex = DesignTokens.colors.text_regular
            text_rgb = DesignTokens.colors.to_rgb(text_color_hex)
            text_color = Color.from_tuple(text_rgb)

            tw, th = context.measure_text(pct_text, font) if hasattr(context, 'measure_text') else (len(pct_text) * 8, self.effective_font_size)
            text_x = self._absolute_x + self.width + DesignTokens.spacing.SPACING_2
            text_y = self._absolute_y + (self.height - th) / 2
            text_rect = Rect(text_x, text_y, tw, th)
            context.draw_text(pct_text, text_rect, font, text_color)

    def _render_circle(self, context: IGraphicsContext):
        size = self.effective_circle_size
        stroke = self._stroke_width or max(4, size // 10)
        cx = self._absolute_x + size / 2
        cy = self._absolute_y + size / 2
        radius = (size - stroke) / 2

        track_rgb = DesignTokens.colors.to_rgb(self._track_color)
        track_rect = Rect(self._absolute_x, self._absolute_y, size, size)
        context.draw_ellipse(
            track_rect,
            fill_color=Color.from_tuple(track_rgb),
        )

        if not self._indeterminate:
            pct = self.percentage / 100
            fill_rgb = DesignTokens.colors.to_rgb(self._color)

            start_angle = -90
            sweep_angle = 360 * pct

            arc_rect = Rect(cx - radius, cy - radius, radius * 2, radius * 2)
            context.draw_arc(
                arc_rect,
                start_angle, sweep_angle,
                Color.from_tuple(fill_rgb), stroke,
            )

        if self._show_text and not self._indeterminate:
            pct_text = f"{self.percentage:.0f}%"
            font = Font(size=max(10, size // 5), weight=700)
            text_color_hex = DesignTokens.colors.text_regular
            text_rgb = DesignTokens.colors.to_rgb(text_color_hex)
            text_color = Color.from_tuple(text_rgb)

            tw, th = context.measure_text(pct_text, font) if hasattr(context, 'measure_text') else (len(pct_text) * 8, size // 5)
            text_x = cx - tw / 2
            text_y = cy - th / 2
            text_rect = Rect(text_x, text_y, tw, th)
            context.draw_text(pct_text, text_rect, font, text_color)
