"""
Checkbox 复选框组件
支持选中/未选中/半选状态，支持自定义标签
支持 CheckboxGroup 组管理（值列表、样式级联、全选联动）
"""

from typing import Callable, Dict, List, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import (
    CheckState,
    ComponentSize,
    CrossAxisAlignment,
    MainAxisAlignment,
    MainAxisSize,
)
from ..layouts.column import Column


class CheckboxGroup(Column):
    """
    复选框组容器 - 管理一组 Checkbox 的选中值列表

    用法：
        group = CheckboxGroup(value=["a"], children=[
            Checkbox(label="选项A", value="a"),
            Checkbox(label="选项B", value="b"),
        ])

        # 获取当前选中值列表（按子项顺序）
        group.value  # ["a"]

        # 设置选中值列表
        group.value = ["b"]

    支持向子 Checkbox 级联默认样式：
        CheckboxGroup(size="small", box_size=16, font_size=14, color="primary", children=[...])

    支持全选/半选联动：
        CheckboxGroup(show_select_all=True, children=[...])
        # 自动在首位插入托管"全选"复选框，组自动同步选中/半选/未选三态
        # 也可手动控制：group.check_all = True / group.indeterminate
    """

    _group_value: List[str]
    _group_size: Optional[ComponentSize]
    _group_box_size: Optional[int]
    _group_font_size: Optional[int]
    _group_color: Optional[Color]
    _select_all: Optional["Checkbox"]

    def __init__(
        self,
        value: Optional[List[str]] = None,
        on_change: Optional[Callable[[List[str]], None]] = None,
        size: Optional[Union[ComponentSize, str]] = None,
        box_size: Optional[int] = None,
        font_size: Optional[int] = None,
        color: Optional[Color] = None,
        show_select_all: bool = False,
        select_all_label: str = "全选",
        spacing: int = 8,
        children: Optional[List[Component]] = None,
        main_axis_align: Union[MainAxisAlignment, str] = MainAxisAlignment.START,
        cross_axis_align: Optional[Union[CrossAxisAlignment, str]] = None,
        main_axis_size: Optional[Union[MainAxisSize, str]] = None,
        padding: int = 0,
        key=None,
    ):
        """
        Args:
            value: 选中的值列表（None 视为空列表）
            on_change: 选中值变化回调，参数为当前选中值列表
            size: 组级尺寸档位（None 表示子 Checkbox 各自使用 DEFAULT 档）
            box_size: 组级复选框方框尺寸（None 表示按 size 档位取主题值）
            font_size: 组级标签字体大小（None 表示按 size 档位取主题值）
            color: 组级主色（None 表示使用主题 primary）
            show_select_all: 是否在首位插入托管的"全选"复选框
            select_all_label: 全选复选框标签
        """
        self._group_value = list(value) if value is not None else []
        self._on_change = on_change
        self._group_size = self.convert_enum(size, ComponentSize) if size is not None else None
        self._group_box_size = box_size
        self._group_font_size = font_size
        self._group_color = color
        self._select_all = None

        all_children: List[Component] = list(children) if children else []
        if show_select_all:
            self._select_all = Checkbox(label=select_all_label, on_change=self._on_select_all_change)
            all_children.insert(0, self._select_all)

        super().__init__(
            children=all_children,
            spacing=spacing,
            main_axis_align=main_axis_align,
            cross_axis_align=cross_axis_align,
            main_axis_size=main_axis_size,
            padding=padding,
            key=key,
        )

        self._sync_children()

    @property
    def value(self) -> List[str]:
        """当前选中值列表（按子项顺序）。"""
        return list(self._group_value)

    @value.setter
    def value(self, val: Optional[List[str]]):
        new_value = list(val) if val is not None else []
        if self._group_value == new_value:
            return
        self._group_value = new_value
        self._sync_children()
        if self._on_change is not None:
            self._on_change(list(new_value))

    @property
    def size(self) -> Optional[ComponentSize]:
        """组级 size 档位（None 表示子 Checkbox 各自使用 DEFAULT 档）。"""
        return self._group_size

    @size.setter
    def size(self, val: Optional[Union[ComponentSize, str]]):
        converted = self.convert_enum(val, ComponentSize) if val is not None else None
        if self._group_size == converted:
            return
        self._group_size = converted
        # 子 Checkbox 的首选尺寸随档位变化，整组重新布局
        self.request_layout()

    @property
    def box_size(self) -> Optional[int]:
        """组级复选框方框尺寸（None 表示按 size 档位取主题值）。"""
        return self._group_box_size

    @box_size.setter
    def box_size(self, val: Optional[int]):
        if self._group_box_size == val:
            return
        self._group_box_size = val
        self.request_layout()

    @property
    def font_size(self) -> Optional[int]:
        """组级标签字体大小（None 表示按 size 档位取主题值）。"""
        return self._group_font_size

    @font_size.setter
    def font_size(self, val: Optional[int]):
        if self._group_font_size == val:
            return
        self._group_font_size = val
        self.request_repaint()

    @property
    def color(self) -> Optional[Color]:
        """组级主色（None 表示子 Checkbox 使用主题 primary）。"""
        return self._group_color

    @color.setter
    def color(self, val: Optional[Color]):
        if self._group_color == val:
            return
        self._group_color = val
        self.request_repaint()

    @property
    def select_all_checkbox(self) -> Optional["Checkbox"]:
        """托管的全选复选框实例（show_select_all=False 时为 None）。"""
        return self._select_all

    @property
    def check_all(self) -> bool:
        """是否全部选中（基于当前子 Checkbox 的选中状态）。"""
        total = len(self._value_children())
        return total > 0 and self._checked_count() == total

    @check_all.setter
    def check_all(self, val: bool):
        if val:
            self.value = [c.value for c in self._value_children()]
        else:
            self.value = []

    @property
    def indeterminate(self) -> bool:
        """是否部分选中（有选中项但未全选）。"""
        count = self._checked_count()
        return 0 < count < len(self._value_children())

    def _value_children(self) -> List["Checkbox"]:
        """参与组值管理的直接子 Checkbox（排除托管的全选复选框）。"""
        return [
            c for c in self._children
            if isinstance(c, Checkbox) and c is not self._select_all
        ]

    def _checked_count(self) -> int:
        return sum(1 for c in self._value_children() if c.checked)

    def _sync_children(self):
        """将组值同步到子 Checkbox，并更新全选三态。"""
        selected = set(self._group_value)
        for child in self._value_children():
            child.checked = child.value in selected
        self._sync_select_all_state()

    def _sync_select_all_state(self):
        """按当前选中数量更新托管全选复选框的三态。"""
        if self._select_all is None:
            return
        count = self._checked_count()
        total = len(self._value_children())
        if total > 0 and count == total:
            self._select_all.check_state = CheckState.CHECKED
        elif count > 0:
            self._select_all.check_state = CheckState.INDETERMINATE
        else:
            self._select_all.check_state = CheckState.UNCHECKED

    def _on_checkbox_toggle(self, child: "Checkbox"):
        """由子 Checkbox 点击切换时调用（托管全选复选框由其自身回调处理）。"""
        if child is self._select_all:
            return
        self.value = [c.value for c in self._value_children() if c.checked]

    def _on_select_all_change(self, checked: bool):
        self.check_all = checked

    def add_child(self, child: Component):
        super().add_child(child)
        if isinstance(child, Checkbox) and child is not self._select_all:
            child.checked = child.value in set(self._group_value)
            self._sync_select_all_state()

    def insert_child(self, index: int, child: Component):
        super().insert_child(index, child)
        if isinstance(child, Checkbox) and child is not self._select_all:
            child.checked = child.value in set(self._group_value)
            self._sync_select_all_state()

    def remove_child(self, child: Component):
        super().remove_child(child)
        self._sync_select_all_state()


class Checkbox(Component):
    """
    复选框组件

    特性：
    - 支持三种状态：未选中/选中/半选
    - 支持自定义标签文本
    - 支持禁用状态
    - 点击切换选中状态
    - 支持自定义颜色
    - 作为 CheckboxGroup 直接子组件时，value 参与组值管理，样式可继承组级配置

    用法：
        checkbox = Checkbox(label="同意协议", on_change=lambda v: print(v))
        checkbox = Checkbox(checked=True, label="默认选中")
        checkbox = Checkbox(indeterminate=True, label="半选状态")

        # 配合 CheckboxGroup（推荐）
        CheckboxGroup(value=["a"], children=[
            Checkbox(label="选项A", value="a"),
            Checkbox(label="选项B", value="b"),
        ])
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

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, val: str):
        self._value = val
        self.request_repaint()

    def __init__(
        self,
        label: str = "",
        value: Optional[str] = None,
        checked: bool = False,
        indeterminate: bool = False,
        on_change: Optional[Callable[[bool], None]] = None,
        enabled: bool = True,
        color: Optional[Color] = None,
        size: Optional[Union[ComponentSize, str]] = None,
        box_size: Optional[int] = None,
        font_size: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            label: 标签文本
            value: 选项值（None 时使用 label；作为 CheckboxGroup 子项时用于标识选中项）
            checked: 是否选中
            indeterminate: 是否半选状态
            on_change: 选中状态变化回调，参数为当前是否选中
            enabled: 是否启用
            color: 主色（None 时从 CheckboxGroup 或主题 primary 继承）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large；None 时从 CheckboxGroup 继承或 DEFAULT 档）
            box_size: 复选框方框尺寸（None 时按 size 档位取主题值；组级 box_size 优先于档位）
            font_size: 标签字体大小（None 时按 size 档位取主题值；组级 font_size 优先于档位）
        """
        # size setter 有相等性守卫（守卫会先读字段），需前置初始化（None = 从 CheckboxGroup 继承）
        self._size = None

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
        self.value = value if value is not None else label
        self.label = label
        self.enabled = enabled
        self.color = color
        self.size = self.convert_enum(size, ComponentSize) if size is not None else None
        self.box_size = box_size
        self.font_size = font_size

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    @property
    def size(self) -> Optional[ComponentSize]:
        """自身 size 档位（None 表示从 CheckboxGroup 继承）。"""
        return self._size

    @size.setter
    def size(self, value: Optional[Union[ComponentSize, str]]):
        converted = self.convert_enum(value, ComponentSize) if value is not None else None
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

    def _resolve_size(self) -> ComponentSize:
        """解析生效的 size 档位：自身 size > CheckboxGroup 组级 size > DEFAULT。"""
        if self._size is not None:
            return self._size
        if isinstance(self.parent, CheckboxGroup) and self.parent._group_size is not None:
            return self.parent._group_size
        return ComponentSize.DEFAULT

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self.request_repaint()

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值 > 组值 > size 档位主题值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        if isinstance(self.parent, CheckboxGroup) and self.parent._group_font_size is not None:
            return int(self.parent._group_font_size)
        return self._SIZE_CONFIG[self._resolve_size()]["font_size"]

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
    _size: Optional[ComponentSize]
    _value: str

    @property
    def effective_color(self) -> Color:
        """最终生效的主色（用户值 > 组值 > 主题 primary）。"""
        if self._color is not None:
            return self._color
        if isinstance(self.parent, CheckboxGroup) and self.parent._group_color is not None:
            return self.parent._group_color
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
        """最终生效的方框尺寸（用户值 > 组值 > size 档位主题值）。"""
        if self._box_size is not None:
            return int(self._box_size)
        if isinstance(self.parent, CheckboxGroup) and self.parent._group_box_size is not None:
            return int(self.parent._group_box_size)
        return self._SIZE_CONFIG[self._resolve_size()]["box_size"]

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

        parent = self.parent
        if isinstance(parent, CheckboxGroup):
            parent._on_checkbox_toggle(self)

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
            # 悬停边框：未指定 color（含组级 color）时用 primary（EP input-border-color-hover = 主色）
            group_has_color = (
                isinstance(self.parent, CheckboxGroup) and self.parent._group_color is not None
            )
            hover_border = theme.primary if self._color is None and not group_has_color else theme_color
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
