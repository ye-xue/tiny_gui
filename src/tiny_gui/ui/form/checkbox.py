"""
Checkbox 复选框组件
支持选中/未选中/半选状态，支持自定义标签
"""

from typing import Callable, Dict, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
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

    def __init__(
        self,
        label: str = "",
        checked: bool = False,
        indeterminate: bool = False,
        on_change: Optional[Callable[[bool], None]] = None,
        enabled: bool = True,
        color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        box_size: Optional[int] = None,
        font_size: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            label: 标签文本
            checked: 是否选中
            indeterminate: 是否半选状态
            on_change: 选中状态变化回调，参数为当前是否选中
            enabled: 是否启用
            color: 主色（None 时使用主题 primary）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），决定方框尺寸/字号的默认值
            box_size: 复选框方框尺寸（None 使用 size 档位默认值）
            font_size: 标签字体大小（None 使用 size 档位默认值）
        """
        # size setter 有相等性守卫（守卫会先读字段），需前置初始化
        self._size = ComponentSize.DEFAULT

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered = False
        self._pressed = False
        self._on_change = on_change
        # color setter 有相等性守卫，需前置初始化
        self._color = None

        # property 参数走 setter
        if indeterminate:
            self.check_state = self.convert_enum("indeterminate", CheckState)
        else:
            self.checked = checked
        self.label = label
        self.enabled = enabled
        self.color = color
        self.size = self.convert_enum(size, ComponentSize)
        self.box_size = box_size
        self.font_size = font_size

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        self.request_layout()

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。"""
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: {"box_size": t.checkbox_size_small, "font_size": t.font_size_sm},
            ComponentSize.DEFAULT: {"box_size": t.checkbox_size, "font_size": t.font_size_base},
            ComponentSize.LARGE: {"box_size": t.checkbox_size_large, "font_size": t.font_size_lg},
        }

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self.request_repaint()

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return self._SIZE_CONFIG[self._size]["font_size"]

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, value: Optional[Color]):
        if getattr(self, "_color", None) == value:
            return
        self._color = value
        self.request_repaint()

    _color: Optional[Color]
    _size: ComponentSize

    @property
    def effective_color(self) -> Color:
        """最终生效的主色（用户值优先于主题 primary）。"""
        if self._color is not None:
            return self._color
        return theme_manager.current_theme.primary

    @property
    def box_size(self) -> Optional[int]:
        return self._box_size

    @box_size.setter
    def box_size(self, value: Optional[int]):
        self._box_size = value
        self.request_layout()

    @property
    def effective_box_size(self) -> int:
        """最终生效的方框尺寸（用户值优先于 size 档位默认值）。"""
        if self._box_size is not None:
            return int(self._box_size)
        return self._SIZE_CONFIG[self._size]["box_size"]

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
            self._toggle()
            self.request_repaint()

    def _toggle(self):
        if self._check_state == CheckState.UNCHECKED:
            self._check_state = CheckState.CHECKED
        elif self._check_state == CheckState.CHECKED:
            self._check_state = CheckState.UNCHECKED
        elif self._check_state == CheckState.INDETERMINATE:
            self._check_state = CheckState.CHECKED

        if self._on_change is not None:
            self._on_change(self.checked)

    def get_preferred_size(self) -> Tuple[float, float]:
        box = self.effective_box_size
        h: float = max(box, self.effective_font_size + 4)

        w: float = box
        if self._label:
            char_count = len(self._label)
            chinese_chars = sum(1 for c in self._label if "\u4e00" <= c <= "\u9fff")
            other_chars = char_count - chinese_chars
            label_width = chinese_chars * self.effective_font_size + other_chars * (self.effective_font_size * 0.6) + 8
            w += 8 + label_width

        return (float(w), float(h))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        box = self.effective_box_size
        box_y = (self.height - box) / 2
        # 局部坐标：方框原点为 (0, box_y)
        box_rect = Rect(0, box_y, box, box)

        # antd 语义：复选框圆角使用 borderRadiusSM
        border_radius = theme_manager.current_theme.border_radius_sm

        # ✅ theme_manager.current_theme.X 已是 Color 实例；self.effective_color 已归一化为 Color
        theme = theme_manager.current_theme
        white = theme.white
        theme_color = self.effective_color
        if not self.enabled:
            bg_color = theme.fill_quaternary
            border_color = theme.border_disabled
            check_color = theme.text_disabled
        elif self._check_state == CheckState.CHECKED:
            bg_color = theme_color
            border_color = theme_color
            check_color = white
        elif self._check_state == CheckState.INDETERMINATE:
            bg_color = theme_color
            border_color = theme_color
            check_color = white
        else:
            # 悬停边框：未指定 color 时用 primary（EP input-border-color-hover = 主色）
            hover_border = theme.primary if self._color is None else theme_color
            border_color = hover_border if self._hovered else theme.border
            bg_color = theme.bg_container
            check_color = theme_color

        context.draw_rectangle(
            box_rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=1,
            radius=border_radius,
        )

        if self._check_state == CheckState.CHECKED:
            self._draw_checkmark(context, box_rect, check_color)
        elif self._check_state == CheckState.INDETERMINATE:
            self._draw_indeterminate(context, box_rect, check_color)

        if self._label:
            font = Font(size=self.effective_font_size, weight=400)
            _, text_height = context.measure_text(self._label, font)

            # 局部坐标：label 起始 x = box + spacing，y 居中
            label_x = box + 8
            label_y = (self.height - text_height) / 2

            if not self.enabled:
                text_color = theme.text_disabled
            else:
                # antd 语义：label 文字使用 colorText
                text_color = theme.text

            label_rect = Rect(label_x, label_y, self.width - box - 8, text_height)
            context.draw_text(self._label, label_rect, font, text_color)

    def _draw_checkmark(self, context: IGraphicsContext, box_rect: Rect, color: Color):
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

        context.draw_line(x1, y1, x2, y2, color, 2)
        context.draw_line(x2, y2, x3, y3, color, 2)

    def _draw_indeterminate(self, context: IGraphicsContext, box_rect: Rect, color: Color):
        """绘制半选标记（横线）"""
        cx = box_rect.x + box_rect.width / 2
        cy = box_rect.y + box_rect.height / 2
        s = box_rect.width * 0.3

        context.draw_line(cx - s, cy, cx + s, cy, color, 2)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
