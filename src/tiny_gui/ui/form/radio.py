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
        """
        Args:
            value: 当前选中的值
            on_change: 选中值变化回调函数
        """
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

    DEFAULT_DOT_SIZE = 16
    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_BASE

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

    def __init__(
        self,
        label: str = "",
        value: str = None,
        checked: bool = False,
        group: RadioGroup = None,
        on_change: Callable[[bool], None] = None,
        enabled: bool = True,
        color: str = DesignTokens.colors.primary,
        dot_size: int = DEFAULT_DOT_SIZE,
        font_size: int = DEFAULT_FONT_SIZE,
        **kwargs
    ):
        """
        Args:
            label: 标签文本
            value: 选项值（None 时使用 label）
            checked: 是否选中
            group: 所属单选组
            on_change: 选中状态变化回调
            enabled: 是否启用
            color: 主色
            dot_size: 圆形指示器尺寸
            font_size: 标签字体大小
        """
        self._hovered = False
        self._pressed = False
        self._on_change = on_change

        super().__init__(enabled=enabled, **kwargs)

        self.value = value or label
        self.checked = checked
        self.label = label
        self.group = group
        self.color = color
        self._dot_size = dot_size
        self.font_size = font_size

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    @property
    def font_size(self) -> int:
        return self._font_size

    @font_size.setter
    def font_size(self, value: int):
        self._font_size = value
        self.request_repaint()

    @property
    def group(self):
        return self._group

    @group.setter
    def group(self, val):
        self._group = val
        if val is not None:
            val.register(self)

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, value: str):
        self._color = value
        self.request_repaint()

    @property
    def dot_size(self) -> int:
        return self._dot_size

    @dot_size.setter
    def dot_size(self, value: int):
        self._dot_size = value
        self.request_layout()



    def _update_from_group(self):
        """由 RadioGroup 调用，同步选中状态"""
        self._checked = (self._group.value == self._value)
        self.request_repaint()

    def _handle_mouse_enter(self, event):
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self.request_repaint()
        else:
            self.set_cursor(CursorType.NO)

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
        dot = self._dot_size
        h = max(dot, self._font_size + 4)

        w = dot
        if self._label:
            char_count = len(self._label)
            chinese_chars = sum(1 for c in self._label if '\u4e00' <= c <= '\u9fff')
            other_chars = char_count - chinese_chars
            label_width = chinese_chars * self._font_size + other_chars * (self._font_size * 0.6) + 8
            w += DesignTokens.spacing.SPACING_2 + label_width

        return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        dot = self._dot_size
        dot_y = (self.height - dot) / 2
        cx = self.x + dot / 2
        cy = self.y + dot_y + dot / 2
        radius = dot / 2

        if not self.enabled:
            border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_disabled)
            fill_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_disabled)
            inner_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_disabled)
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

        outer_rect = Rect(self.x, self.y + dot_y, dot, dot)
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
            label_x = self.x + dot + DesignTokens.spacing.SPACING_2
            font = Font(size=self._font_size, weight=400)

            if hasattr(context, 'measure_text'):
                text_width, text_height = context.measure_text(self._label, font)
            else:
                text_width = self.width - dot - DesignTokens.spacing.SPACING_2
                text_height = self._font_size

            label_y = self.y + (self.height - text_height) / 2

            if not self.enabled:
                text_color_hex = DesignTokens.colors.text_disabled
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
