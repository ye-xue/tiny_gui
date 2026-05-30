"""
Checkbox 复选框组件
支持选中/未选中/半选状态，支持自定义标签
"""

from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import CheckState, ComponentSize


class Checkbox(Component):
    """
    复选框组件

    特性：
    - 支持三种状态：未选中/选中/半选
    - 支持自定义标签文本
    - 支持禁用状态
    - 点击切换选中状态
    - 支持自定义颜色

    用法：
        checkbox = Checkbox(label="同意协议", on_change=lambda v: print(v))
        checkbox = Checkbox(checked=True, label="默认选中")
        checkbox = Checkbox(indeterminate=True, label="半选状态")
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'box_size': 14,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
        },
        ComponentSize.DEFAULT: {
            'box_size': 16,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
        },
        ComponentSize.LARGE: {
            'box_size': 18,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
        }
    }

    @property
    def checked(self) -> bool:
        return self._check_state == CheckState.CHECKED

    @checked.setter
    def checked(self, value: bool):
        self._check_state = CheckState.CHECKED if value else CheckState.UNCHECKED
        self.request_repaint()

    @property
    def check_state(self) -> CheckState:
        return self._check_state

    @check_state.setter
    def check_state(self, value: Union[CheckState, str]):
        self._check_state = self.convert_enum(value, CheckState)
        self.request_repaint()

    @property
    def indeterminate(self) -> bool:
        return self._check_state == CheckState.INDETERMINATE

    @indeterminate.setter
    def indeterminate(self, value: bool):
        if value:
            self._check_state = CheckState.INDETERMINATE
        elif self._check_state == CheckState.INDETERMINATE:
            self._check_state = CheckState.UNCHECKED
        self.request_repaint()

    @property
    def label(self) -> str:
        return self._label

    @label.setter
    def label(self, value: str):
        self._label = value
        self.request_layout()

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: ComponentSize):
        self._size = self.convert_enum(value, ComponentSize)
        self.request_layout()

    def __init__(
        self,
        label: str = "",
        checked: bool = False,
        indeterminate: bool = False,
        on_change: Callable[[bool], None] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        enabled: bool = True,
        color: str = DesignTokens.colors.primary,
        box_size: int = None,
        font_size: int = None,
        **kwargs
    ):
        self._hovered = False
        self._pressed = False
        self._label = label
        self._on_change = on_change
        if indeterminate:
            self._check_state = CheckState.INDETERMINATE
        else:
            self._check_state = CheckState.CHECKED if checked else CheckState.UNCHECKED
        self._color = color
        self._custom_box_size = box_size
        self._custom_font_size = font_size

        super().__init__(**kwargs)

        self.size = size
        self.enabled = enabled

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    @property
    def effective_box_size(self) -> int:
        if self._custom_box_size is not None:
            return self._custom_box_size
        return self._SIZE_CONFIG[self._size]['box_size']

    @property
    def effective_font_size(self) -> int:
        if self._custom_font_size is not None:
            return self._custom_font_size
        return self._SIZE_CONFIG[self._size]['font_size']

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
            self._toggle()
            self.request_repaint()

    def _toggle(self):
        if self._check_state == CheckState.UNCHECKED:
            self._check_state = CheckState.CHECKED
        elif self._check_state == CheckState.CHECKED:
            self._check_state = CheckState.UNCHECKED
        elif self._check_state == CheckState.INDETERMINATE:
            self._check_state = CheckState.CHECKED

        if self._on_change:
            self._on_change(self.checked)

    def get_preferred_size(self) -> Tuple[float, float]:
        box = self.effective_box_size
        h = max(box, self.effective_font_size + 4)

        w = box
        if self._label:
            char_count = len(self._label)
            chinese_chars = sum(1 for c in self._label if '\u4e00' <= c <= '\u9fff')
            other_chars = char_count - chinese_chars
            label_width = chinese_chars * self.effective_font_size + other_chars * (self.effective_font_size * 0.6) + 8
            w += DesignTokens.spacing.SPACING_2 + label_width

        return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        box = self.effective_box_size
        box_y = (self.height - box) / 2
        box_rect = Rect(self._absolute_x, self._absolute_y + box_y, box, box)

        border_radius = DesignTokens.border_radius.RADIUS_SMALL if hasattr(DesignTokens.border_radius, 'RADIUS_SMALL') else 2

        if not self.enabled:
            bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
            border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            check_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
        elif self._check_state == CheckState.CHECKED:
            bg_rgb = DesignTokens.colors.to_rgb(self._color)
            border_rgb = DesignTokens.colors.to_rgb(self._color)
            check_rgb = (255, 255, 255)
        elif self._check_state == CheckState.INDETERMINATE:
            bg_rgb = DesignTokens.colors.to_rgb(self._color)
            border_rgb = DesignTokens.colors.to_rgb(self._color)
            check_rgb = (255, 255, 255)
        else:
            if self._hovered:
                border_rgb = DesignTokens.colors.to_rgb(self._color)
            else:
                border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_base)
            bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
            check_rgb = DesignTokens.colors.to_rgb(self._color)

        context.draw_rectangle(
            box_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=border_radius,
        )

        if self._check_state == CheckState.CHECKED:
            self._draw_checkmark(context, box_rect, check_rgb)
        elif self._check_state == CheckState.INDETERMINATE:
            self._draw_indeterminate(context, box_rect, check_rgb)

        if self._label:
            font = Font(size=self.effective_font_size, weight=400)
            _, text_height = context.measure_text(self._label, font)

            label_x = self._absolute_x + box + DesignTokens.spacing.SPACING_2
            label_y = self._absolute_y + (self.height - text_height) / 2

            if not self.enabled:
                text_color_hex = DesignTokens.colors.text_secondary
            else:
                text_color_hex = DesignTokens.colors.text_regular
            text_rgb = DesignTokens.colors.to_rgb(text_color_hex)
            text_color = Color.from_tuple(text_rgb)

            label_rect = Rect(label_x, label_y, self.width - box - DesignTokens.spacing.SPACING_2, text_height)
            context.draw_text(self._label, label_rect, font, text_color)

    def _draw_checkmark(self, context: IGraphicsContext, box_rect: Rect, color_rgb: tuple):
        """绘制勾选标记"""
        cx = box_rect.x + box_rect.width / 2
        cy = box_rect.y + box_rect.height / 2
        s = box_rect.width * 0.25

        x1 = cx - s
        y1 = cy
        x2 = cx - s * 0.3
        y2 = cy + s * 0.8
        x3 = cx + s
        y3 = cy - s * 0.7

        color = Color.from_tuple(color_rgb)
        context.draw_line(x1, y1, x2, y2, color, 2)
        context.draw_line(x2, y2, x3, y3, color, 2)

    def _draw_indeterminate(self, context: IGraphicsContext, box_rect: Rect, color_rgb: tuple):
        """绘制半选标记（横线）"""
        cx = box_rect.x + box_rect.width / 2
        cy = box_rect.y + box_rect.height / 2
        s = box_rect.width * 0.3

        color = Color.from_tuple(color_rgb)
        context.draw_line(cx - s, cy, cx + s, cy, color, 2)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
