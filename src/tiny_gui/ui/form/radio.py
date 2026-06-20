"""
Radio 单选按钮组件
支持单选组，同一组内只能选中一个
"""

from typing import Optional, Callable, Tuple, Union, List
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..layouts.column import Column
from ..enums import MainAxisAlignment, CrossAxisAlignment, MainAxisSize


class RadioGroup(Column):
    """
    单选按钮组容器 - 管理一组 Radio 的互斥选中状态

    用法：
        group = RadioGroup(value="a", children=[
            Radio(label="选项A", value="a"),
            Radio(label="选项B", value="b"),
            Radio(label="选项C", value="c"),
        ])

        # 获取当前选中值
        group.value  # "a"

        # 设置选中值
        group.value = "b"

    支持向子 Radio 级联默认样式：
        RadioGroup(dot_size=16, font_size=14, color="primary", children=[...])
    """

    def __init__(
        self,
        value=None,
        on_change: Callable = None,
        dot_size: int = None,
        font_size: int = None,
        color: str = None,
        spacing: int = 8,
        children: List[Component] = None,
        main_axis_align: Union[MainAxisAlignment, str] = MainAxisAlignment.START,
        cross_axis_align: Union[CrossAxisAlignment, str] = None,
        main_axis_size: Union[MainAxisSize, str] = None,
        padding: int = 0,
        key=None,
    ):
        self._group_value = value
        self._on_change = on_change
        self._group_dot_size = dot_size
        self._group_font_size = font_size
        self._group_color = color

        super().__init__(
            children=children,
            spacing=spacing,
            main_axis_align=main_axis_align,
            cross_axis_align=cross_axis_align,
            main_axis_size=main_axis_size,
            padding=padding,
            key=key,
        )

    @property
    def value(self):
        return self._group_value

    @value.setter
    def value(self, val):
        if self._group_value != val:
            self._group_value = val
            self._sync_children()
            if self._on_change:
                self._on_change(val)

    def _sync_children(self):
        for child in self._children:
            if isinstance(child, Radio):
                child.checked = (child._value == self._group_value)

    def _on_radio_select(self, radio_value):
        """由子 Radio 点击时调用"""
        self.value = radio_value

    def add_child(self, child):
        super().add_child(child)
        if isinstance(child, Radio):
            if self._group_value is not None:
                child.checked = (child._value == self._group_value)

    def insert_child(self, index: int, child):
        super().insert_child(index, child)
        if isinstance(child, Radio):
            if self._group_value is not None:
                child.checked = (child._value == self._group_value)


class Radio(Component):
    """
    单选按钮组件

    特性：
    - 圆形指示器，选中时内部填充
    - 通过 RadioGroup 管理互斥选中（Radio 作为 RadioGroup 的直接子组件）
    - 支持禁用状态
    - 支持自定义颜色
    - 支持自定义指示器大小（dot_size）和字体大小（font_size）
    - 当作为 RadioGroup 子组件时，dot_size/font_size/color 默认继承自 RadioGroup

    用法：
        # 使用 RadioGroup（推荐）
        RadioGroup(value="a", children=[
            Radio(label="选项A", value="a"),
            Radio(label="选项B", value="b"),
        ])

        # 独立使用（无组）
        Radio(label="独立选项", on_change=lambda v: print(v))
    """

    DEFAULT_DOT_SIZE = 16
    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_BASE

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, val: str):
        self._value = val
        self.request_repaint()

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
        on_change: Callable[[bool], None] = None,
        enabled: bool = True,
        color: str = None,
        dot_size: int = None,
        font_size: int = None,
        **kwargs
    ):
        """
        Args:
            label: 标签文本
            value: 选项值（None 时使用 label）
            checked: 是否选中
            on_change: 选中状态变化回调（传入 True）
            enabled: 是否启用
            color: 主色（None 时从 RadioGroup 或默认值继承）
            dot_size: 圆形指示器尺寸（None 时从 RadioGroup 或默认值继承）
            font_size: 标签字体大小（None 时从 RadioGroup 或默认值继承）
        """
        self._hovered = False
        self._pressed = False
        self._on_change = on_change
        self._color = color
        self._dot_size = dot_size
        self._font_size = font_size

        super().__init__(enabled=enabled, **kwargs)

        self.value = value or label
        self.checked = checked
        self.label = label

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    @property
    def effective_dot_size(self) -> int:
        if self._dot_size is not None:
            return self._dot_size
        if isinstance(self.parent, RadioGroup) and self.parent._group_dot_size is not None:
            return self.parent._group_dot_size
        return self.DEFAULT_DOT_SIZE

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        if isinstance(self.parent, RadioGroup) and self.parent._group_font_size is not None:
            return self.parent._group_font_size
        return self.DEFAULT_FONT_SIZE

    @property
    def effective_color(self) -> str:
        if self._color is not None:
            return self._color
        if isinstance(self.parent, RadioGroup) and self.parent._group_color is not None:
            return self.parent._group_color
        return DesignTokens.colors.primary

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self.request_repaint()

    @property
    def dot_size(self) -> Optional[int]:
        return self._dot_size

    @dot_size.setter
    def dot_size(self, value: Optional[int]):
        self._dot_size = value
        self.request_layout()

    @property
    def color(self) -> Optional[str]:
        return self._color

    @color.setter
    def color(self, value: Optional[str]):
        self._color = value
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
                parent = self.parent
                if isinstance(parent, RadioGroup):
                    parent._on_radio_select(self._value)
                if self._on_change:
                    self._on_change(True)
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        dot = self.effective_dot_size
        fs = self.effective_font_size
        h = max(dot, fs + 4)

        w = dot
        if self._label:
            char_count = len(self._label)
            chinese_chars = sum(1 for c in self._label if '\u4e00' <= c <= '\u9fff')
            other_chars = char_count - chinese_chars
            label_width = chinese_chars * fs + other_chars * (fs * 0.6) + 8
            w += DesignTokens.spacing.SPACING_2 + label_width

        return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        dot = self.effective_dot_size
        color_hex = self.effective_color
        fs = self.effective_font_size

        dot_y = (self.height - dot) / 2
        cx = self.x + dot / 2
        cy = self.y + dot_y + dot / 2

        if not self.enabled:
            border_rgb = Color.from_hex(DesignTokens.colors.border_disabled).to_rgb()
            fill_rgb = Color.from_hex(DesignTokens.colors.bg_disabled).to_rgb()
            inner_rgb = Color.from_hex(DesignTokens.colors.text_disabled).to_rgb()
        elif self._checked:
            border_rgb = Color.from_hex(color_hex).to_rgb()
            fill_rgb = Color.from_hex(DesignTokens.colors.bg_white).to_rgb()
            inner_rgb = Color.from_hex(color_hex).to_rgb()
        else:
            if self._hovered:
                border_rgb = Color.from_hex(color_hex).to_rgb()
            else:
                border_rgb = Color.from_hex(DesignTokens.colors.border_base).to_rgb()
            fill_rgb = Color.from_hex(DesignTokens.colors.bg_white).to_rgb()
            inner_rgb = Color.from_hex(color_hex).to_rgb()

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
            font = Font(size=fs, weight=400)

            if hasattr(context, 'measure_text'):
                text_width, text_height = context.measure_text(self._label, font)
            else:
                text_width = self.width - dot - DesignTokens.spacing.SPACING_2
                text_height = fs

            label_y = self.y + (self.height - text_height) / 2

            if not self.enabled:
                text_color_hex = DesignTokens.colors.text_disabled
            else:
                text_color_hex = DesignTokens.colors.text_regular
            text_rgb = Color.from_hex(text_color_hex).to_rgb()
            text_color = Color.from_tuple(text_rgb)

            label_rect = Rect(label_x, label_y, text_width, text_height)
            context.draw_text(self._label, label_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
