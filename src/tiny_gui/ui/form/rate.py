"""
Rate 评分组件
用于评分场景
"""

from typing import Optional, Callable, Tuple, Union
import builtins
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentSize


class Rate(Component):
    """
    评分组件

    特性：
    - 支持半星
    - 支持自定义图标字符
    - 支持最大分值
    - 支持只读模式
    - 支持自定义颜色
    - 支持三种尺寸

    用法：
        Rate(value=3, on_change=lambda v: print(v))
        Rate(value=3.5, allow_half=True, max=10)
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'star_size': 16,
            'gap': 4,
        },
        ComponentSize.DEFAULT: {
            'star_size': 22,
            'gap': 6,
        },
        ComponentSize.LARGE: {
            'star_size': 28,
            'gap': 8,
        }
    }

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, val: float):
        self._value = max(0, min(val, self._max))
        self.request_repaint()

    @property
    def max(self) -> int:
        return self._max

    @max.setter
    def max(self, val: int):
        self._max = builtins.max(1, val)
        self.request_layout()

    @property
    def allow_half(self) -> bool:
        return self._allow_half

    @allow_half.setter
    def allow_half(self, val: bool):
        self._allow_half = val

    @property
    def readonly(self) -> bool:
        return self._readonly

    @readonly.setter
    def readonly(self, val: bool):
        self._readonly = val

    def __init__(
        self,
        value: float = 0,
        max_count: int = 5,
        allow_half: bool = False,
        readonly: bool = False,
        color: str = '#f7ba2a',
        void_color: str = DesignTokens.colors.border_lighter,
        icon: str = "★",
        on_change: Callable[[float], None] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        star_size: int = None,
        gap: int = None,
        **kwargs
    ):
        self._hovered_value = -1
        self._void_color = void_color
        self._icon = icon
        self._on_change = on_change

        self._max = builtins.max(1, max_count)
        self._allow_half = allow_half
        self._readonly = readonly

        super().__init__(**kwargs)

        self._value = builtins.max(0, min(value, self._max))
        self.size = size
        self.color = color
        self.star_size = star_size
        self.gap = gap

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        if not self._readonly:
            self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    @property
    def max_count(self) -> int:
        return self._max

    @max_count.setter
    def max_count(self, value: int):
        self._max = builtins.max(1, value)
        self.request_layout()

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, val):
        self._size = self.convert_enum(val, ComponentSize)
        self.request_layout()

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, val: str):
        self._color = val
        self.request_repaint()

    @property
    def star_size(self) -> Optional[int]:
        return self._star_size

    @star_size.setter
    def star_size(self, val: Optional[int]):
        self._star_size = val
        self.request_layout()

    @property
    def gap(self) -> Optional[int]:
        return self._gap

    @gap.setter
    def gap(self, val: Optional[int]):
        self._gap = val
        self.request_layout()

    @property
    def effective_star_size(self) -> int:
        if self._star_size is not None:
            return self._star_size
        return self._SIZE_CONFIG[self._size]['star_size']

    @property
    def effective_gap(self) -> int:
        if self._gap is not None:
            return self._gap
        return self._SIZE_CONFIG[self._size]['gap']

    def _value_from_x(self, local_x: float) -> float:
        step_w = self.effective_star_size + self.effective_gap
        for i in range(self._max):
            star_x = i * step_w
            if local_x < star_x + step_w:
                if self._allow_half:
                    if local_x < star_x + step_w / 2:
                        return i + 0.5
                    else:
                        return i + 1
                else:
                    return i + 1
        return float(self._max)

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        new_val = self._value_from_x(local_x)
        if new_val != self._hovered_value:
            self._hovered_value = new_val
            if self._readonly:
                self.set_cursor(CursorType.NO)
            else:
                self.set_cursor(CursorType.HAND)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_value != -1:
            self._hovered_value = -1
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        new_val = self._value_from_x(local_x)
        if new_val != self._value:
            self._value = new_val
            if self._on_change:
                self._on_change(new_val)
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        step_w = self.effective_star_size + self.effective_gap
        w = self._max * step_w - self.effective_gap
        return (w, self.effective_star_size)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        active_val = self._value if self._readonly else (self._hovered_value if self._hovered_value >= 0 else self._value)
        step_w = self.effective_star_size + self.effective_gap

        active_rgb = DesignTokens.hex_to_rgb(self._color) if self._color.startswith('#') else DesignTokens.colors.to_rgb(self._color)
        void_rgb = DesignTokens.hex_to_rgb(self._void_color) if self._void_color.startswith('#') else DesignTokens.colors.to_rgb(self._void_color)
        active_color = Color.from_tuple(active_rgb)
        void_color = Color.from_tuple(void_rgb)

        font = Font(size=self.effective_star_size, weight=400)

        for i in range(self._max):
            star_x = self._absolute_x + i * step_w
            star_y = self._absolute_y

            if i < int(active_val):
                star_rect = Rect(star_x, star_y, self.effective_star_size, self.effective_star_size)
                context.draw_text(self._icon, star_rect, font, active_color)
            elif i == int(active_val) and active_val > int(active_val) and self._allow_half:
                half_w = self.effective_star_size / 2
                star_rect = Rect(star_x, star_y, self.effective_star_size, self.effective_star_size)
                context.draw_text(self._icon, star_rect, font, void_color)

                context.save_clip()
                context.clip_rect(star_x, star_y, half_w, self.effective_star_size)
                context.draw_text(self._icon, star_rect, font, active_color)
                context.restore_clip()
            else:
                star_rect = Rect(star_x, star_y, self.effective_star_size, self.effective_star_size)
                context.draw_text(self._icon, star_rect, font, void_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
