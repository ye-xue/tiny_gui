"""
Select 下拉选择组件（组合式架构）
支持单选、搜索过滤、禁用状态
"""

from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Tuple, Union

from ...core import Color
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..display import Text
from ..display.icons import Down, Up
from ..enums import ComponentSize, ScrollbarMode, ScrollPhysics, TooltipPosition
from ..layouts import Column, Container, Expanded, ListView, Row, SizedBox

if TYPE_CHECKING:
    from ..feedback.tooltip import Tooltip
    from .input import Input


class SelectOption:
    """下拉选项"""

    def __init__(self, label: str, value: Any = None, disabled: bool = False):
        """
        Args:
            label: 选项显示文本
            value: 选项值（None 时使用 label）
            disabled: 是否禁用
        """
        self.label = label
        self.value = value if value is not None else label
        self.disabled = disabled

    def __repr__(self):
        return f"SelectOption(label={self.label!r}, value={self.value!r})"


class _SelectOverlay(Component):
    """
    下拉覆盖层组件

    作为 z-index 覆盖层注册到 Window，覆盖整个窗口区域。
    内部使用布局组件组合下拉面板内容。

    所有鼠标事件（hover、click）在 overlay 层直接处理，
    通过坐标计算确定鼠标位于哪个选项上，避免子组件事件传播问题。
    浮层未走 Window 布局（overlay_stack 不在 Window._children 中），
    滚动后由 _layout_panel() 手动重布局并回读滚动偏移。

    结构：
    _SelectOverlay (全窗口覆盖)
    └── _dropdown_panel (Container: 下拉面板，绝对定位)
        ├── Input (搜索过滤框, filterable=True 时)
        └── SizedBox (选项视口)
            └── ListView (可滚动选项列表 + 常驻滚动条)
                ├── Container(Text(选项0))
                ├── Container(Text(选项1))
                └── ...
    """

    def __init__(self, select: "Select"):
        super().__init__()
        self._select = select
        self._dropdown_panel: Optional[Container] = None
        self._options_list: Optional[ListView] = None
        self._option_rows: List[Container] = []
        self._option_texts: List[Text] = []
        self._option_values: List[SelectOption] = []
        self._scroll_offset: float = 0.0
        self._last_mouse: Tuple[float, float] = (-1.0, -1.0)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel)

    def _get_option_at(self, mx: float, my: float):
        list_view = self._options_list
        if not self._dropdown_panel or list_view is None:
            return None, -1

        # 选项区坐标映射：窗口坐标 → ListView 局部，再叠加滚动偏移。
        # 注意：list_view.offset_y 相对其 SizedBox 父组件恒为 0，不能当作面板局部
        # 坐标；有过滤框时选项视口下移，必须用 ListView 的绝对位置换算
        lv_x, lv_y = list_view.get_absolute_position()
        rel_x = mx - lv_x
        rel_y = my - lv_y
        if rel_x < 0 or rel_x >= list_view.width or rel_y < 0 or rel_y >= list_view.height:
            return None, -1

        visible_options = self._select._get_visible_options()
        item_height = self._select.effective_item_height
        idx = int((rel_y + list_view.scroll_offset) // item_height)
        if 0 <= idx < len(visible_options):
            return visible_options[idx], idx
        return None, -1

    def _rebuild(self):
        select = self._select
        if not select._dropdown_open:
            self._children.clear()
            self._dropdown_panel = None
            self._options_list = None
            self._option_rows = []
            self._option_texts = []
            self._option_values = []
            return

        root = select.get_root_window()
        if not root:
            return

        abs_x, abs_y = select.get_absolute_position()
        dropdown_offset = select._get_dropdown_offset()
        dropdown_h = select._get_dropdown_height()
        dropdown_w = select.width

        dropdown_x = abs_x
        dropdown_y = abs_y + dropdown_offset

        margin = 4
        max_x = root.width - dropdown_w - margin
        max_y = root.height - dropdown_h - margin
        dropdown_x = max(margin, min(dropdown_x, max_x))
        dropdown_y = max(margin, min(dropdown_y, max_y))

        self.width = root.width
        self.height = root.height

        visible_options = select._get_visible_options()
        option_widgets: List[Component] = []
        self._option_rows = []
        self._option_texts = []
        self._option_values = []
        font_size = select._font_size or theme_manager.current_theme.font_size_base
        item_height = select.effective_item_height

        if select._filterable and select._filter_text and len(visible_options) == 0:
            no_result = Container(
                child=Text(
                    text="无匹配结果",
                    font_size=font_size,
                    type="default",
                    color=theme_manager.current_theme.text_secondary,
                    selectable=False,
                ),
                width=int(dropdown_w),
                height=item_height,
                color=None,
                alignment="center_left",
                padding=10,
            )
            option_widgets.append(no_result)
        else:
            for idx, opt in enumerate(visible_options):
                opt_text = Text(
                    text=opt.label,
                    font_size=font_size,
                    type="default",
                    bold=opt.value == select._value,
                    selectable=False,
                    ellipsis=True,
                    color=theme_manager.current_theme.text_disabled if opt.disabled else None,
                )
                opt_container = Container(
                    child=opt_text,
                    width=int(dropdown_w),
                    height=item_height,
                    color=self._option_bg(idx, opt),
                    alignment="center_left",
                    padding=(10, 0, 10, 0),
                )
                option_widgets.append(opt_container)
                self._option_rows.append(opt_container)
                self._option_texts.append(opt_text)
                self._option_values.append(opt)

        from ..enums import CrossAxisAlignment, MainAxisSize

        options_viewport_h = int(max(0.0, dropdown_h - select._get_filter_height()))
        list_view = ListView(
            children=option_widgets,
            spacing=0,
            padding=0,
            physics=ScrollPhysics.CLAMPING,
            scrollbar_mode=ScrollbarMode.THUMB_ONLY,
        )
        # 重建时保留滚动位置；浮层未挂载且不走 Window 布局，
        # 滚动偏移必须由 _layout_panel() 手动重布局后才作用于子项
        list_view.scroll_offset = self._scroll_offset
        list_view.on(EventType.SCROLL, self._on_options_scroll)
        self._options_list = list_view

        # SizedBox 给 ListView tight 视口约束（Column 主轴会给子组件 inf，ListView 会收缩为内容高度）
        options_area = SizedBox(width=int(dropdown_w), height=options_viewport_h, child=list_view)

        dropdown_children: List[Component] = []
        if select._filterable and select._filter_input:
            dropdown_children.append(select._filter_input)
        dropdown_children.append(options_area)

        if self._dropdown_panel and self._dropdown_panel in self._children:
            # 裸移除旧面板（不 unmount）：过滤框会被复用到新面板，unmount 会
            # 终止其绑定；挂载传播由 add_child 负责（入栈已挂载 → 新面板即挂载）
            self._children.remove(self._dropdown_panel)
            self._dropdown_panel.parent = None

        self._dropdown_panel = Container(
            child=Column(
                children=dropdown_children,
                spacing=0,
                padding=0,
                main_axis_size=MainAxisSize.MIN,
                cross_axis_align=CrossAxisAlignment.STRETCH,
            ),
            width=int(dropdown_w),
            height=int(dropdown_h),
            # antd 语义：浮层用 colorBgElevated
            color=theme_manager.current_theme.bg_elevated,
            border_color=theme_manager.current_theme.border_secondary,
            border_width=1,
            border_radius=theme_manager.current_theme.border_radius_sm,
            alignment="top_left",
        )
        self.add_child(self._dropdown_panel)

        panel_constraints = BoxConstraints.tight(dropdown_w, dropdown_h)
        self._dropdown_panel.layout(panel_constraints)
        self._dropdown_panel.set_bounds_internal(dropdown_x, dropdown_y, dropdown_w, dropdown_h)
        self._dropdown_panel.update_absolute_position()
        # 布局后回读 clamp 后的滚动偏移
        self._scroll_offset = float(list_view.scroll_offset)

    def _option_bg(self, index: int, opt: SelectOption):
        """选项背景色优先级：禁用 > 选中 > hover > 无。"""
        if opt.disabled:
            return None
        if opt.value == self._select._value:
            # EP 语义：选中项 primary_light9 背景
            return theme_manager.current_theme.primary_light9
        if index == self._select._hovered_index:
            # antd 语义：hover 用 colorFillTertiary
            return theme_manager.current_theme.fill_tertiary
        return None

    def _layout_panel(self):
        """重布局下拉面板（滚动后把偏移应用到子项；浮层不走 Window 布局）。"""
        if not self._dropdown_panel:
            return
        panel_w = self._dropdown_panel.width
        panel_h = self._dropdown_panel.height
        self._dropdown_panel.layout(BoxConstraints.tight(panel_w, panel_h))
        self._dropdown_panel.update_absolute_position()
        if self._options_list is not None:
            self._scroll_offset = float(self._options_list.scroll_offset)

    def refresh_hover(self, old_index: int, new_index: int):
        """原地刷新 hover 行背景（避免整体重建导致滚动位置丢失）。"""
        for idx in (old_index, new_index):
            if 0 <= idx < len(self._option_rows):
                opt = self._option_values[idx]
                self._option_rows[idx].bg_color = self._option_bg(idx, opt)
        self._select.request_repaint()

    def ensure_index_visible(self, index: int):
        """键盘导航：滚动使目标行完整可见。"""
        list_view = self._options_list
        if list_view is None or index < 0:
            return
        item_height = self._select.effective_item_height
        row_top = index * item_height
        row_bottom = row_top + item_height
        new_scroll = list_view.scroll_offset
        if row_top < new_scroll:
            new_scroll = row_top
        elif row_bottom > new_scroll + list_view.height:
            new_scroll = row_bottom - list_view.height
        if new_scroll != list_view.scroll_offset:
            list_view.scroll_offset = new_scroll
            self._layout_panel()

    def _on_options_scroll(self, event):
        """ListView 滚动（滚轮/滑块）后：重布局 → 按最后鼠标位置刷新 hover。"""
        if self._options_list is None:
            return
        self._scroll_offset = float(self._options_list.scroll_offset)
        self._layout_panel()
        self._refresh_hover_from_mouse()
        self._select._hide_tooltip()
        self._select.request_repaint()

    def _refresh_hover_from_mouse(self):
        """滚动后鼠标未移动，按最后一次鼠标位置重算 hover 行。"""
        _, idx = self._get_option_at(*self._last_mouse)
        select = self._select
        if idx != select._hovered_index:
            old = select._hovered_index
            select._hovered_index = idx
            self.refresh_hover(old, idx)

    def _update_option_tooltip(self, index: int):
        """hover 到被截断的选项时提示完整文本（未截断/未命中时隐藏）。"""
        select = self._select
        list_view = self._options_list
        panel = self._dropdown_panel
        if (
            list_view is None
            or panel is None
            or index < 0
            or index >= len(self._option_values)
            or not self._option_texts[index].is_truncated
        ):
            select._hide_tooltip()
            return
        item_height = select.effective_item_height
        # 锚定到选项行顶部：用 ListView 绝对 y（过滤框下移时 offset_y 不可用）
        _, list_top = list_view.get_absolute_position()
        row_top = list_top + index * item_height - list_view.scroll_offset
        select._show_tooltip(
            self._option_values[index].label,
            self._last_mouse[0],
            row_top,
            TooltipPosition.TOP,
        )

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        root = self._select.get_root_window()
        if root:
            self.width = root.width
            self.height = root.height
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._select._dropdown_open:
            return
        if self._dropdown_panel:
            self._dropdown_panel.paint(context)

    def find_component_at(self, x: float, y: float):
        if not self._select._dropdown_open:
            return None
        if not self.visible or not self.contains_point(x, y):
            return None

        if self._dropdown_panel:
            panel_x = x - self._dropdown_panel.offset_x
            panel_y = y - self._dropdown_panel.offset_y
            if self._dropdown_panel.contains_point(panel_x, panel_y):
                return self._dropdown_panel.find_component_at(panel_x, panel_y) or self._dropdown_panel

        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self._select._dropdown_open:
            return False
        return True

    def _handle_mouse_move(self, event):
        if not self._select._dropdown_open:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return

        mx, my = event.mouse.x, event.mouse.y
        self._last_mouse = (mx, my)
        opt, idx = self._get_option_at(mx, my)
        select = self._select

        if opt is not None:
            if idx != select._hovered_index:
                old = select._hovered_index
                select._hovered_index = idx
                if opt.disabled:
                    self.set_cursor(CursorType.NO)
                else:
                    self.set_cursor(CursorType.HAND)
                self.refresh_hover(old, idx)
                self._update_option_tooltip(idx)
        else:
            if select._hovered_index != -1:
                old = select._hovered_index
                select._hovered_index = -1
                self.set_cursor(CursorType.ARROW)
                self.refresh_hover(old, -1)
            select._hide_tooltip()

            if self._dropdown_panel and self._dropdown_panel.contains_point(
                mx - self._dropdown_panel.x, my - self._dropdown_panel.y
            ):
                # 过滤框上保留 Input 的 IBEAM 光标，其余面板区域恢复箭头
                filter_input = select._filter_input
                if not (filter_input is not None and filter_input.hit_test(mx, my)):
                    self.set_cursor(CursorType.ARROW)

    def _handle_mouse_enter(self, event):
        pass

    def _handle_mouse_leave(self, event):
        select = self._select
        select._hide_tooltip()
        if select._hovered_index != -1:
            old = select._hovered_index
            select._hovered_index = -1
            self.refresh_hover(old, -1)

    def _handle_mouse_wheel(self, event):
        """滚轮落在面板非选项区域（过滤框/边缘）时转发给 ListView。"""
        if not self._select._dropdown_open or self._options_list is None:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if self._options_list.hit_test(event.mouse.x, event.mouse.y):
            self._options_list._handle_mouse_wheel(event)

    def _handle_mouse_down(self, event):
        self._select._hide_tooltip()
        if not hasattr(event, "mouse") or not event.mouse:
            self._select._close_dropdown()
            return

        mx, my = event.mouse.x, event.mouse.y
        target = getattr(event, "target", None)

        if self._dropdown_panel and self._dropdown_panel.contains_point(
            mx - self._dropdown_panel.x, my - self._dropdown_panel.y
        ):
            opt, idx = self._get_option_at(mx, my)
            if opt is not None:
                if not opt.disabled:
                    self._select._select_option(opt)
                event.stop_propagation()
                return

            select = self._select
            if select._filterable and select._filter_input:
                from .input import Input

                if not isinstance(target, Input):
                    filter_input = select._filter_input
                    filter_input._handle_mouse_down(event)
            event.stop_propagation()
            return
        self._select._close_dropdown()


class Select(Component):
    """
    下拉选择组件

    组合式架构：
    Select
    ├── _trigger (Container: 触发区域)
    │   └── Row
    │       ├── Text(选中文本 / placeholder)
    │       └── Down/Up 箭头图标
    └── _SelectOverlay (通过 z-index 覆盖层渲染下拉面板)
        └── _dropdown_panel (Container: 下拉面板)
            ├── Input (搜索过滤框, filterable=True 时)
            └── SizedBox → ListView (可滚动选项列表 + 常驻滚动条)

    特性：
    - 支持单选
    - 支持禁用选项
    - 支持占位文本
    - 下拉面板通过 Z-index overlay 层叠，不受父容器裁剪和滚动影响
    - 点击外部关闭下拉面板
    - 支持搜索过滤
    - 选项超出 max_visible_items 时可滚动查看（常驻滚动条）

    用法：
        Select(options=["苹果", "香蕉", "橘子"],
               on_change=lambda v: print(f"选中: {v}"))
    """

    DEFAULT_MAX_VISIBLE_ITEMS = 6
    GAP = 4

    # 私有字段类型声明：property 在 __init__ 之前引用这些字段，需类级注解供 mypy 推断
    _options: List[SelectOption]
    _options_source: Optional[List[Union[SelectOption, str, tuple]]]
    _value: Any
    _selected_label: str
    _placeholder: str
    _size: ComponentSize
    _font_size: Optional[int]
    _item_height: Optional[int]
    _max_visible_items: int
    _color: Optional[Color]
    _filterable: bool
    _filter_text: str
    _filter_input: Optional["Input"]
    _trigger: Optional[Container]
    _trigger_text: Optional[Text]
    _dropdown: Optional[Container]
    _option_tooltip: Optional["Tooltip"]
    _hovered_index: int

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。"""
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: {
                "height": t.height_small,
                "font_size": t.font_size_sm,
                "item_height": t.option_height_small,
            },
            ComponentSize.DEFAULT: {
                "height": t.height_default,
                "font_size": t.font_size_base,
                "item_height": t.option_height,
            },
            ComponentSize.LARGE: {
                "height": t.height_large,
                "font_size": t.font_size_lg,
                "item_height": t.option_height_large,
            },
        }

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        # 触发框 Text 的 font_size 是构建时快照，size 变化需重建
        self._rebuild_trigger()

    @property
    def effective_item_height(self) -> int:
        """最终生效的选项高度（用户值优先于 size 档位默认值）。"""
        if self._item_height is not None:
            return int(self._item_height)
        return self._SIZE_CONFIG[self._size]["item_height"]

    @property
    def effective_height(self) -> int:
        """最终生效的触发框高度（用户值优先于 size 档位默认值，对齐 antd controlHeight）。"""
        if self.preferred_height is not None:
            return int(self.preferred_height)
        return self._SIZE_CONFIG[self._size]["height"]

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return self._SIZE_CONFIG[self._size]["font_size"]

    @property
    def value(self) -> Any:
        return self._value

    @value.setter
    def value(self, val: Any):
        if self._value == val:
            return
        self._value = val
        self._resolve_selected_label()
        self._rebuild_trigger()

    def _resolve_selected_label(self):
        """按当前 _value 在 _options 中重查选中项 label（value/options 变化后调用）。"""
        self._selected_label = ""
        for opt in self._options:
            if opt.value == self._value:
                self._selected_label = opt.label
                break

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        if self._enabled == value:
            return
        self._enabled = value
        self._rebuild_trigger()

    @property
    def placeholder(self) -> str:
        return self._placeholder

    @placeholder.setter
    def placeholder(self, val: str):
        if self._placeholder == val:
            return
        self._placeholder = val
        self._rebuild_trigger()

    @property
    def dropdown_open(self) -> bool:
        return self._dropdown_open

    @property
    def options(self) -> List[SelectOption]:
        return self._options

    @options.setter
    def options(self, val: Optional[List[Union[SelectOption, str, tuple]]]):
        # 输入引用短路：同一列表对象重复赋值不触发重建（列表项深比较不可靠）
        if val is self._options_source:
            return
        self._options_source = val
        self._options = self._normalize_options(val) if val is not None else []
        self._resolve_selected_label()
        self._rebuild_trigger()
        if self._dropdown_open:
            self._rebuild_overlay()

    def __init__(
        self,
        options: Optional[List[Union[SelectOption, str, tuple]]] = None,
        value: Any = None,
        placeholder: str = "请选择",
        on_change: Optional[Callable[[Any], None]] = None,
        enabled: bool = True,
        color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        height: Optional[int] = None,
        filterable: bool = False,
        font_size: Optional[int] = None,
        item_height: Optional[int] = None,
        max_visible_items: int = 6,
        **kwargs,
    ):
        """
        Args:
            options: 选项列表，支持 SelectOption 对象、字符串、或 (label, value) 元组
            value: 当前选中值
            placeholder: 占位提示文本
            on_change: 选中值变化回调，参数为选中值
            enabled: 是否启用
            color: 主色（None 时使用主题 primary）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），
                决定触发框高度/字号/选项行高的默认值
            height: 触发框高度（None 使用 size 档位默认值，遵循 §17）
            filterable: 是否可搜索过滤
            font_size: 字体大小（None 使用 size 档位默认值）
            item_height: 选项行高（None 使用 size 档位默认值）
            max_visible_items: 下拉视口最多显示的选项数（超出部分滚动查看，默认 6）
        """
        # setter 依赖的前置字段：value/options/placeholder/enabled setter 调用 _rebuild_trigger，依赖以下子组件引用与状态
        self._dropdown_open = False
        self._selected_label = ""
        self._filter_text = ""
        self._filter_input = None
        self._trigger = None
        self._dropdown = None
        self._option_tooltip = None
        self._arrow_down = None
        self._arrow_up = None
        self._trigger_text = None
        self._options = []
        # 各 setter 有相等性/引用守卫（守卫会先读字段），需前置初始化
        self._value = None
        self._placeholder = ""
        self._size = ComponentSize.DEFAULT
        self._font_size = None
        self._item_height = None
        self._max_visible_items = self.DEFAULT_MAX_VISIBLE_ITEMS
        self._filterable = False
        self._options_source = None

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered = False
        self._pressed = False
        self._hovered_index = -1
        self._on_change = on_change
        # color setter 有相等性守卫，需前置初始化
        self._color = None

        # property 参数走 setter（font_size/placeholder 需在 options/value 之前，_rebuild_trigger 依赖）
        self.font_size = font_size
        self.placeholder = placeholder
        self.enabled = enabled
        self.options = options  # type: ignore[assignment]
        self.value = value
        self.color = color
        self.size = self.convert_enum(size, ComponentSize)
        # 使用基类 preferred_height 统一尺寸管理（避免与 Component.height 实例属性冲突，§17）
        self.preferred_height = height
        self.item_height = item_height
        self.max_visible_items = max_visible_items
        self.filterable = filterable

        if self._filterable:
            from .input import Input

            self._filter_input = Input(
                text="",
                placeholder="输入关键字过滤...",
                borderless=True,
                on_change=self._on_filter_input_change,
            )
            # 过滤框聚焦时仍可 Esc 关闭 / ↑↓ 导航 / Enter 选中（对齐 antd 搜索选择）
            self._filter_input.on(EventType.KEY_DOWN, self._handle_key_down_nav)

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.KEY_DOWN, self._handle_key_down)
        self.on(EventType.KEY_DOWN, self._handle_key_down_nav, capture=True)
        self.on(EventType.FOCUS_OUT, lambda e: self._on_blur_internal())

    @staticmethod
    def _normalize_options(options: List) -> List[SelectOption]:
        result = []
        for opt in options:
            if isinstance(opt, SelectOption):
                result.append(opt)
            elif isinstance(opt, str):
                result.append(SelectOption(opt))
            elif isinstance(opt, (list, tuple)) and len(opt) >= 2:
                result.append(SelectOption(opt[0], opt[1]))
            else:
                result.append(SelectOption(str(opt)))
        return result

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, val: Optional[int]):
        if self._font_size == val:
            return
        self._font_size = val
        self.request_layout()

    @property
    def item_height(self) -> Optional[int]:
        return self._item_height

    @item_height.setter
    def item_height(self, val: Optional[int]):
        if self._item_height == val:
            return
        self._item_height = val
        self.request_layout()

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, val: Optional[Color]):
        if getattr(self, "_color", None) == val:
            return
        self._color = val
        self.request_repaint()

    @property
    def effective_color(self) -> Color:
        """最终生效的主色（用户值优先于主题 primary）。"""
        if self._color is not None:
            return self._color
        return theme_manager.current_theme.primary

    @property
    def filterable(self) -> bool:
        return self._filterable

    @filterable.setter
    def filterable(self, value: bool):
        if self._filterable == value:
            return
        self._filterable = value
        self.request_repaint()

    @property
    def max_visible_items(self) -> int:
        return self._max_visible_items

    @max_visible_items.setter
    def max_visible_items(self, value: int):
        converted = max(1, int(value))
        if self._max_visible_items == converted:
            return
        self._max_visible_items = converted
        self.request_layout()
        if self._dropdown_open:
            self._rebuild_overlay()

    def _get_visible_options(self) -> List[SelectOption]:
        if self._filterable and self._filter_text:
            ft = self._filter_text.lower()
            return [opt for opt in self._options if ft in opt.label.lower()]
        return self._options

    def _get_filter_height(self) -> float:
        if not self._filterable:
            return 0.0
        if self._filter_input:
            _, pref_h = self._filter_input.get_preferred_size()
            return float(pref_h)
        return float(self.effective_item_height)

    def _get_dropdown_height(self) -> float:
        filter_h = self._get_filter_height()
        visible_options = self._get_visible_options()
        visible = min(len(visible_options), self.max_visible_items)
        if self._filterable and self._filter_text and len(visible_options) == 0:
            visible = 1
        return filter_h + visible * self.effective_item_height

    def _get_dropdown_offset(self) -> float:
        root = self.get_root_window()
        abs_x, abs_y = self.get_absolute_position()
        dropdown_h = self._get_dropdown_height()
        if root and abs_y + self.effective_height + self.GAP + dropdown_h > root.height:
            return -dropdown_h - self.GAP
        return self.effective_height + self.GAP

    def _ensure_overlay(self):
        if not hasattr(self, "_overlay"):
            self._overlay = _SelectOverlay(self)

    def _rebuild_overlay(self):
        self._ensure_overlay()
        self._overlay._rebuild()

    def _ensure_tooltip(self) -> "Tooltip":
        """懒创建完整文本提示（手动模式，作为子组件挂载以随 Select 生命周期清理）。"""
        if self._option_tooltip is None:
            from ..feedback.tooltip import Tooltip

            self._option_tooltip = Tooltip(content="", position=TooltipPosition.TOP)
            self.add_child(self._option_tooltip)
        return self._option_tooltip

    def _show_tooltip(self, text: str, x: float, y: float, position: TooltipPosition):
        """显示完整文本提示（长文本被截断时使用）。"""
        tooltip = self._ensure_tooltip()
        tooltip.content = text
        tooltip.position = position
        tooltip.show(x, y)
        self.request_repaint()

    def _hide_tooltip(self):
        if self._option_tooltip is not None:
            self._option_tooltip.hide()
            self.request_repaint()

    def _rebuild_trigger(self):
        # antd 语义：suffix 图标用 colorTextQuaternary
        arrow_color = theme_manager.current_theme.text_quaternary
        arrow = Up(size=12, color=arrow_color) if self._dropdown_open else Down(size=12, color=arrow_color)

        display_text = self._selected_label or self._placeholder
        text_type = "default"
        # antd 语义：禁用时 colorTextDisabled；启用占位符时 colorTextPlaceholder
        text_color = None
        if not self.enabled:
            text_color = theme_manager.current_theme.text_disabled
        elif not self._selected_label:
            text_color = theme_manager.current_theme.text_placeholder

        self._trigger_text = Text(
            text=display_text,
            font_size=self.effective_font_size,
            type=text_type,
            selectable=False,
            ellipsis=True,
            color=text_color,
        )

        trigger_children = [
            SizedBox(width=10),
            Expanded(child=self._trigger_text),
            SizedBox(width=10),
            arrow,
            SizedBox(width=10),
        ]

        if self._trigger and self._trigger in self._children:
            self._children.remove(self._trigger)
            self._trigger.parent = None
        self._trigger = Container(
            child=Row(children=trigger_children, spacing=0, padding=0),
            height=self.effective_height,
            color=theme_manager.current_theme.fill_quaternary if not self.enabled else theme_manager.current_theme.bg_container,
            border_radius=theme_manager.current_theme.border_radius_sm,
            border_width=1,
            border_color=theme_manager.current_theme.border_disabled if not self.enabled else theme_manager.current_theme.border,
        )
        self.add_child(self._trigger)
        self.request_layout()

        if self._dropdown_open:
            self._rebuild_overlay()

    def _on_filter_input_change(self, text: str):
        self._filter_text = text
        self._hovered_index = -1
        if self._dropdown_open:
            self._ensure_overlay()
            self._overlay._scroll_offset = 0.0
            self._rebuild_overlay()
            if self._filterable and self._filter_input:
                self._filter_input.set_focus(True)

    def _handle_mouse_enter(self, event):
        # 必须在 _rebuild_trigger() 前读取（重建会创建未布局的新 Text，is_truncated 未就绪）
        was_truncated = bool(self._trigger_text and self._trigger_text.is_truncated)
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
        else:
            self.set_cursor(CursorType.NO)
        self._rebuild_trigger()
        if was_truncated:
            abs_x, abs_y = self.get_absolute_position()
            display_text = self._selected_label or self._placeholder
            self._show_tooltip(
                display_text,
                abs_x + self.width / 2,
                abs_y + self.effective_height,
                TooltipPosition.BOTTOM,
            )

    def _handle_mouse_leave(self, event):
        self._hide_tooltip()
        self._hovered = False
        self.set_cursor(CursorType.ARROW)
        self._rebuild_trigger()

    def _handle_mouse_down(self, event):
        if not self.enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return

        local_y = event.local_y

        if self._dropdown_open:
            if 0 <= local_y < self.effective_height:
                self._close_dropdown()
        else:
            if 0 <= local_y < self.effective_height:
                self._open_dropdown()

        self._pressed = True
        self.request_repaint()

    def _handle_key_down(self, event):
        if not self.enabled:
            return
        key_data = getattr(event, "key", None)
        if not key_data:
            return
        key = key_data.key_name
        if key in ("ArrowDown", "Down"):
            if not self._dropdown_open:
                self._open_dropdown()
        elif key == "Backspace":
            if self._dropdown_open and self._filterable and self._filter_input:
                self._filter_input._handle_backspace()

    def _handle_key_down_nav(self, event):
        if not self._dropdown_open or not self.enabled:
            return
        key_data = getattr(event, "key", None)
        if not key_data:
            return
        key = key_data.key_name
        if key in ("Escape", "Esc"):
            self._close_dropdown()
            event.stop_propagation()
        elif key in ("ArrowDown", "Down"):
            visible_options = self._get_visible_options()
            if visible_options:
                old = self._hovered_index
                self._hovered_index = min(self._hovered_index + 1, len(visible_options) - 1)
                self._refresh_dropdown_hover(old, self._hovered_index)
            event.stop_propagation()
        elif key in ("ArrowUp", "Up"):
            old = self._hovered_index
            self._hovered_index = max(self._hovered_index - 1, 0)
            self._refresh_dropdown_hover(old, self._hovered_index)
            event.stop_propagation()
        elif key in ("Enter", "Return"):
            visible_options = self._get_visible_options()
            if 0 <= self._hovered_index < len(visible_options):
                opt = visible_options[self._hovered_index]
                if not opt.disabled:
                    self._select_option(opt)
            event.stop_propagation()

    def _refresh_dropdown_hover(self, old_index: int, new_index: int):
        """原地刷新下拉 hover 高亮并确保目标行可见（避免整体重建丢失滚动）。"""
        if not hasattr(self, "_overlay"):
            return
        self._overlay.refresh_hover(old_index, new_index)
        if new_index >= 0:
            self._overlay.ensure_index_visible(new_index)
        self.request_repaint()

    def _select_option(self, opt: SelectOption):
        self._value = opt.value
        self._selected_label = opt.label
        self._close_dropdown()
        if self._on_change:
            self._on_change(opt.value)
        self._rebuild_trigger()

    def _open_dropdown(self):
        self._dropdown_open = True
        self._hovered_index = -1
        self._filter_text = ""
        # 每次打开从顶部开始（不自动定位到选中项）
        self._ensure_overlay()
        self._overlay._scroll_offset = 0.0

        root = self.get_root_window()
        if self._filterable and self._filter_input:
            # 必须在重建前恢复可见：Flex 布局会跳过不可见子组件，
            # 否则选项列表占据过滤框位置（二次打开时布局错位）
            self._filter_input.text = ""
            self._filter_input.cursor_pos = 0
            self._filter_input.selection_start = -1
            self._filter_input.selection_end = -1
            self._filter_input._visible = True
            if root is not None:
                if self._filter_input not in root.focus_manager._focusable_components:
                    root.focus_manager.register(self._filter_input)

        self._rebuild_trigger()
        self._rebuild_overlay()

        if root:
            root.overlay_stack.push(self._overlay, layer_name="dropdown")

        if root is not None:
            # filterable：打开即可输入过滤（antd 行为）；否则焦点留在 Select 以支持键盘导航
            if self._filterable and self._filter_input:
                root.focus_manager.request_focus(self._filter_input)
            else:
                root.focus_manager.request_focus(self)

    def _close_dropdown(self):
        if not self._dropdown_open:
            return
        self._dropdown_open = False
        self._hovered_index = -1
        self._filter_text = ""
        self._hide_tooltip()

        root = self.get_root_window()
        if root and hasattr(self, "_overlay"):
            root.overlay_stack.pop(self._overlay)

        if self._filter_input:
            self._filter_input.set_focus(False)
            self._filter_input._visible = False

        self._rebuild_trigger()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (160, self.effective_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self._trigger:
            trigger_constraints = BoxConstraints.tight(self.width, self.effective_height)
            self._trigger.layout(trigger_constraints)
            self._trigger.set_bounds_internal(0, 0, self.width, self.effective_height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._trigger:
            # _trigger 已通过 set_bounds_internal(0,0,...) 定位
            self._trigger.paint(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None
        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.effective_height

    def _on_blur_internal(self):
        """失去焦点时的内部状态处理（用户 on_blur 回调由基类事件注册分发）"""
        if self._dropdown_open:
            root = self.get_root_window()
            if root:
                focused = root.focus_manager.get_focused_component()
                if focused is self._filter_input:
                    return
            self._close_dropdown()
            self.request_repaint()
