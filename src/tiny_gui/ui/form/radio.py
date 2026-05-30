"""
Radio 单选按钮组件
支持单选组，同一组内只能选中一个
"""

from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentSize


class RadioGroup:
    """
    单选按钮组 - 管理一组 Radio 的互斥选中状态

    用法：
        group = RadioGroup()
        r1 = Radio(label="选项A", value="a", group=group)
        r2 = Radio(label="选项B", value="b", group=group)
        r3 = Radio(label="选项C", value="c", group=group)

        # 获取当前选中值
        group.value  # "a"

        # 设置选中值
        group.value = "b"
    """

    def __init__(self, value=None, on_change: Callable = None):
        self._radios = []
        self._value = value
        self._on_change = on_change

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, val):
        if self._value != val:
            self._value = val
            for radio in self._radios:
                radio._update_from_group()
            if self._on_change:
                self._on_change(val)

    def register(self, radio: 'Radio'):
        self._radios.append(radio)
        if self._value is not None and radio._value == self._value:
            radio._checked = True

    def unregister(self, radio: 'Radio'):
        if radio in self._radios:
            self._radios.remove(radio)

    def select(self, radio: 'Radio'):
        self.value = radio._value


class Radio(Component):
    """
    单选按钮组件

    特性：
    - 圆形指示器，选中时内部填充
    - 通过 RadioGroup 管理互斥选中
    - 支持禁用状态
    - 支持自定义颜色

    用法：
        # 使用 RadioGroup
        group = RadioGroup(value="a")
        r1 = Radio(label="选项A", value="a", group=group)
        r2 = Radio(label="选项B", value="b", group=group)

        # 独立使用（无组）
        radio = Radio(label="独立选项", on_change=lambda v: print(v))
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'dot_size': 14,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
        },
        ComponentSize.DEFAULT: {
            'dot_size': 16,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
        },
        ComponentSize.LARGE: {
            'dot_size': 18,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
        }
    }

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, val: str):
        self._value = val

    @property
    def checked(self) -> bool:
        return self._checked

    @checked.setter
    def checked(self, value: bool):
        self._checked = value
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

    def __init__(
        self,
        label: str = "",
        value: str = None,
        checked: bool = False,
        group: RadioGroup = None,
        on_change: Callable[[bool], None] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        enabled: bool = True,
        color: str = DesignTokens.colors.primary,
        dot_size: int = None,
        font_size: int = None,
        **kwargs
    ):
        self._hovered = False
        self._pressed = False
        self._label = label
        self._value = value or label
        self._checked = checked
        self._group = group
        self._on_change = on_change
        self._color = color
        self._custom_dot_size = dot_size
        self._custom_font_size = font_size

        super().__init__(**kwargs)

        self.size = size
        self.enabled = enabled

        if self._group:
            self._group.register(self)

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    @property
    def effective_dot_size(self) -> int:
        if self._custom_dot_size is not None:
            return self._custom_dot_size
        return self._SIZE_CONFIG[self._size]['dot_size']

    @property
    def effective_font_size(self) -> int:
        if self._custom_font_size is not None:
            return self._custom_font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    def _update_from_group(self):
        """由 RadioGroup 调用，同步选中状态"""
        self._checked = (self._group.value == self._value)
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
            if not self._checked:
                self._checked = True
                if self._group:
                    self._group.select(self)
                if self._on_change:
                    self._on_change(True)
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        dot = self.effective_dot_size
        h = max(dot, self.effective_font_size + 4)

        w = dot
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
        dot = self.effective_dot_size
        dot_y = (self.height - dot) / 2
        cx = self._absolute_x + dot / 2
        cy = self._absolute_y + dot_y + dot / 2
        radius = dot / 2

        if not self.enabled:
            border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            fill_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
            inner_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
        elif self._checked:
            border_rgb = DesignTokens.colors.to_rgb(self._color)
            fill_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
            inner_rgb = DesignTokens.colors.to_rgb(self._color)
        else:
            if self._hovered:
                border_rgb = DesignTokens.colors.to_rgb(self._color)
            else:
                border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_base)
            fill_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
            inner_rgb = DesignTokens.colors.to_rgb(self._color)

        outer_rect = Rect(self._absolute_x, self._absolute_y + dot_y, dot, dot)
        context.draw_rectangle(
            outer_rect,
            fill_color=Color.from_tuple(fill_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=dot / 2,
        )

        if self._checked:
            inner_size = dot * 0.45
            inner_rect = Rect(cx - inner_size / 2, cy - inner_size / 2, inner_size, inner_size)
            context.draw_rectangle(
                inner_rect,
                fill_color=Color.from_tuple(inner_rgb),
                border_color=None,
                radius=inner_size / 2,
            )

        if self._label:
            label_x = self._absolute_x + dot + DesignTokens.spacing.SPACING_2
            font = Font(size=self.effective_font_size, weight=400)

            if hasattr(context, 'measure_text'):
                text_width, text_height = context.measure_text(self._label, font)
            else:
                text_width = self.width - dot - DesignTokens.spacing.SPACING_2
                text_height = self.effective_font_size

            label_y = self._absolute_y + (self.height - text_height) / 2

            if not self.enabled:
                text_color_hex = DesignTokens.colors.text_secondary
            else:
                text_color_hex = DesignTokens.colors.text_regular
            text_rgb = DesignTokens.colors.to_rgb(text_color_hex)
            text_color = Color.from_tuple(text_rgb)

            label_rect = Rect(label_x, label_y, text_width, text_height)
            context.draw_text(self._label, label_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)

    def on_unmount(self):
        if self._group:
            self._group.unregister(self)
        super().on_unmount()
