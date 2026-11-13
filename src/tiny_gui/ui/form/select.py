"""
Select 下拉选择组件（组合式架构）
支持单选、搜索过滤、禁用状态
"""

from typing import TYPE_CHECKING, Any, Callable, List, Optional, Tuple, Union

from ...core import Color
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import select_metrics
from .._semantic_colors import resolve_color
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..display import Text
from ..display.icon import Icon
from ..display.icons import Down, Up
from ..enums import ComponentSize, ScrollbarMode, ScrollPhysics, TooltipPosition
from ..layouts import Align, Column, Container, Expanded, ListView, SizedBox
from ..overlay.anchored_panel import AnchoredPanel
from ..overlay.placement import OverlaySide
from ._trigger import ThemeListenerMixin, build_trigger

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


class _SelectOverlay(AnchoredPanel):
    """
    下拉覆盖层组件（锚定面板）

    面板参与正常 layout pass：``OverlayLayer`` 按锚点（Select 触发器）解析位置，
    面板宽度与触发器等宽（``match_anchor_width``），高度由选项内容 + 窗口约束决定。
    窗口 resize / 页面滚动后下一次布局自动重新解析，不再手工量算坐标。

    所有鼠标事件（hover、click）在 overlay 层直接处理，
    通过局部坐标映射确定鼠标位于哪个选项上，避免子组件事件传播问题。

    结构：
    _SelectOverlay (面板尺寸)
    └── _dropdown_panel (Container: 下拉面板，铺满 overlay)
        ├── Input (搜索过滤框, show_search=True 时)
        └── Expanded → ListView (可滚动选项列表 + 常驻滚动条)
            ├── Container(Text(选项0))
            ├── Container(Text(选项1))
            └── ...
    """

    def __init__(self, select: "Select"):
        super().__init__(
            select,
            anchor=select,
            preferred_side=OverlaySide.BOTTOM,
            gap=float(select.GAP),
            match_anchor_width=True,
            dismiss_on_outside_click=True,
        )
        self._select = select
        self._dropdown_panel: Optional[Container] = None
        self._options_list: Optional[ListView] = None
        self._option_rows: List[Container] = []
        self._option_texts: List[Text] = []
        self._option_values: List[SelectOption] = []
        self._scroll_offset: float = 0.0
        self._last_mouse: Tuple[float, float] = (-1.0, -1.0)  # 窗口坐标（tooltip 锚点）
        self._last_local: Tuple[float, float] = (-1.0, -1.0)  # overlay 局部坐标
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel)

    def _to_local(self, component: Component, lx: float, ly: float) -> Tuple[float, float]:
        """overlay 局部坐标 → 指定后代组件的局部坐标（沿父链减 offset）。"""
        x, y = lx, ly
        node: Optional[Component] = component
        while node is not None and node is not self:
            x -= node.offset_x
            y -= node.offset_y
            node = node.parent
        return (x, y)

    def _get_option_at(self, lx: float, ly: float):
        """按 overlay 局部坐标命中选项（返回选项与可见索引）。"""
        list_view = self._options_list
        if not self._dropdown_panel or list_view is None:
            return None, -1

        rel_x, rel_y = self._to_local(list_view, lx, ly)
        if not list_view.contains_point(rel_x, rel_y):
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
            self.clear_children()
            self._dropdown_panel = None
            self._options_list = None
            self._option_rows = []
            self._option_texts = []
            self._option_values = []
            return

        visible_options = select._get_visible_options()
        option_widgets: List[Component] = []
        self._option_rows = []
        self._option_texts = []
        self._option_values = []
        font_size = select.font_size or theme_manager.current_theme.font_size_base
        item_height = select.effective_item_height

        if select.show_search and select._filter_text and len(visible_options) == 0:
            no_result = Container(
                child=Text(text="无匹配结果", font_size=font_size, color=theme_manager.current_theme.text_secondary, selectable=False),
                height=item_height,
                color=None,
                alignment="center_left",
                padding=10,
            )
            option_widgets.append(no_result)
        else:
            for idx, opt in enumerate(visible_options):
                opt_text = Text(text=opt.label, font_size=font_size, strong=opt.value == select._value, selectable=False, ellipsis=True, color=theme_manager.current_theme.text_disabled if opt.disabled else None)
                opt_container = Container(
                    # ListView 给子项 loose 交叉轴约束：行容器保持无 alignment 才能
                    # 铺满面板宽度（hover/选中背景整行），文本居中由内部 Align 负责
                    child=Align(child=opt_text, alignment="center_left"),
                    height=item_height,
                    color=self._option_bg(idx, opt),
                    padding=(10, 0, 10, 0),
                )
                option_widgets.append(opt_container)
                self._option_rows.append(opt_container)
                self._option_texts.append(opt_text)
                self._option_values.append(opt)

        from ..enums import CrossAxisAlignment, MainAxisSize

        list_view = ListView(
            children=option_widgets,
            spacing=0,
            padding=0,
            physics=ScrollPhysics.CLAMPING,
            scrollbar_mode=ScrollbarMode.THUMB_ONLY,
        )
        # 重建时保留滚动位置；下一次 layout pass 会把偏移烤进子项 offset
        list_view.scroll_offset = self._scroll_offset
        list_view.on(EventType.SCROLL, self._on_options_scroll)
        self._options_list = list_view

        dropdown_children: List[Component] = []
        if select.show_search and select._filter_input:
            # 过滤框跨面板复用：先从旧面板树摘除（不卸载，保留文本/焦点/绑定），
            # 避免旧面板整体卸载时把它一起销毁；随后挂到新面板。
            filter_input = select._filter_input
            if filter_input.parent is not None:
                filter_input.parent.detach_child(filter_input)
            dropdown_children.append(filter_input)
        # Column 撑满面板高度（OverlayLayer 传入 tight 高度），Expanded 让
        # ListView 视口随窗口 resize / 面板夹取自动收缩，无需手工算视口高度。
        dropdown_children.append(Expanded(child=list_view))

        old_panel = self._dropdown_panel
        self._dropdown_panel = Container(
            child=Column(
                children=dropdown_children,
                spacing=0,
                padding=0,
                main_axis_size=MainAxisSize.MAX,
                cross_axis_align=CrossAxisAlignment.STRETCH,
            ),
            # antd 语义：浮层用 colorBgElevated
            color=theme_manager.current_theme.bg_elevated,
            border_color=theme_manager.current_theme.border_secondary,
            border_width=1,
            border_radius=theme_manager.current_theme.border_radius_sm,
            alignment="top_left",
        )
        if old_panel is not None and old_panel in self._children:
            # 旧面板其余子树整体卸载；过滤框已在上面转移，不受影响
            self.replace_child(old_panel, self._dropdown_panel)
        else:
            self.add_child(self._dropdown_panel)

        # 面板尺寸由 OverlayLayer 的约束决定；这里只请求下一次 layout pass
        self.request_layout()

    def _option_bg(self, index: int, opt: SelectOption):
        """选项背景色优先级：禁用 > 选中 > hover > 无。"""
        if opt.disabled:
            return None
        if opt.value == self._select._value:
            # 选中面统一走 primary_bg（T10 后 = AntD colorPrimaryBg）
            return theme_manager.current_theme.primary_bg
        if index == self._select._hovered_index:
            # antd 语义：hover 用 colorFillTertiary
            return theme_manager.current_theme.fill_tertiary
        return None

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
            list_view.request_layout()

    def _on_options_scroll(self, event):
        """ListView 滚动（滚轮/滑块）后：请求重布局 → 按最后鼠标位置刷新 hover。"""
        if self._options_list is None:
            return
        self._scroll_offset = float(self._options_list.scroll_offset)
        self.request_layout()
        self._refresh_hover_from_mouse()
        self._select._hide_tooltip()
        self._select.request_repaint()

    def _refresh_hover_from_mouse(self):
        """滚动后鼠标未移动，按最后一次鼠标位置重算 hover 行。"""
        _, idx = self._get_option_at(*self._last_local)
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

    def _desired_width(self) -> float:
        width = float(self._select.width)
        return width if width > 0 else 160.0

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """面板尺寸 = 内容高度 + 约束；宽度由 match_anchor_width 的 tight 约束决定。"""
        width = min(self._desired_width(), constraints.max_width)
        height = self._select._get_dropdown_height()
        self.width, self.height = constraints.constrain(width, height)
        if self._dropdown_panel is not None:
            self._dropdown_panel.layout(BoxConstraints.tight(self.width, self.height))
            self._dropdown_panel.set_bounds_internal(0, 0, self.width, self.height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._select._dropdown_open:
            return
        if self._dropdown_panel:
            self._dropdown_panel.paint(context)

    def _on_overlay_outside_press(self, x: float, y: float):
        """点击面板外：关闭下拉（含过滤框/焦点清理）。"""
        self._select._close_dropdown()

    def _handle_mouse_move(self, event):
        if not self._select._dropdown_open:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return

        mx, my = event.mouse.x, event.mouse.y
        lx, ly = event.local_x, event.local_y
        self._last_mouse = (mx, my)
        self._last_local = (lx, ly)
        opt, idx = self._get_option_at(lx, ly)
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

            # 过滤框上保留 Input 的 IBEAM 光标，其余面板区域恢复箭头
            filter_input = select._filter_input
            if filter_input is not None:
                fx, fy = self._to_local(filter_input, lx, ly)
                inside_filter = filter_input.contains_point(fx, fy)
            else:
                inside_filter = False
            if not inside_filter:
                self.set_cursor(CursorType.ARROW)

    def _handle_mouse_enter(self, event):
        pass

    def _handle_mouse_leave(self, event):
        select = self._select
        select._hide_tooltip()
        self.set_cursor(CursorType.ARROW)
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

        lx, ly = event.local_x, event.local_y
        panel = self._dropdown_panel
        if panel is not None:
            panel_x, panel_y = self._to_local(panel, lx, ly)
            if panel.contains_point(panel_x, panel_y):
                opt, _ = self._get_option_at(lx, ly)
                if opt is not None and not opt.disabled:
                    self._select._select_option(opt)
                # 面板内的按下由面板消费（过滤框自身的按下已在目标阶段处理）
                event.stop_propagation()
                return
        self._select._close_dropdown()


class Select(ThemeListenerMixin):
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
            ├── Input (搜索过滤框, show_search=True 时)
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
               on_change=lambda v, opt: print(f"选中: {v}"))
    """

    DEFAULT_MAX_VISIBLE_ITEMS = 6
    GAP = 4

    # ── 声明式属性（reactive_attr）：相等守卫/失效通知由 descriptor 承担 ──
    font_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    item_height: Optional[int] = reactive_attr(default=None, invalidates="layout")
    color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    # show_search 保留手写 property：setter 负责创建/移除搜索框
    _show_search: bool

    @property
    def show_search(self) -> bool:
        """是否显示搜索过滤框（运行时切换会创建/移除现有搜索框）。"""
        return self._show_search

    @show_search.setter
    def show_search(self, value: bool):
        value = bool(value)
        if self._show_search == value:
            return
        self._show_search = value
        if value:
            self._ensure_filter_input()
        else:
            self._filter_text = ""
            if self._filter_input is not None and self._filter_input.parent is not None:
                # 从下拉面板摘除并卸载；实例保留供再次开启
                parent = self._filter_input.parent
                if hasattr(parent, "remove_child"):
                    parent.remove_child(self._filter_input)
        self.request_layout()
        if self._dropdown_open:
            self._rebuild_overlay()

    def _ensure_filter_input(self) -> None:
        if self._filter_input is not None:
            return
        from .input import Input

        self._filter_input = Input(
            value="",
            placeholder="输入关键字过滤...",
            variant="borderless",
            on_change=self._on_filter_input_change,
        )
        # 过滤框聚焦时仍可 Esc 关闭 / ↑↓ 导航 / Enter 选中（对齐 antd 搜索选择）
        self._filter_input.on(EventType.KEY_DOWN, self._handle_key_down_nav)

    @property
    def on_change(self) -> Optional[Callable[[Any, "SelectOption"], None]]:
        """选中值变化回调（用户选择触发，载荷为 value 与归一化 SelectOption）。"""
        return self._on_change

    @on_change.setter
    def on_change(self, value: Optional[Callable[[Any, "SelectOption"], None]]):
        self._on_change = value

    # 手写 property 依赖的私有字段类型声明（类级注解供 mypy 推断）
    _options: List[SelectOption]
    _options_source: Optional[List[Union[SelectOption, dict]]]
    _value: Any
    _selected_label: str
    _placeholder: str
    _size: ComponentSize
    _max_visible_items: int
    _filter_text: str
    _filter_input: Optional["Input"]
    _trigger: Optional[Container]
    _trigger_text: Optional[Text]
    _dropdown: Optional[Container]
    _option_tooltip: Optional["Tooltip"]
    _hovered_index: int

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
        if self.item_height is not None:
            return int(self.item_height)
        return select_metrics(self._size)["item_height"]

    @property
    def effective_height(self) -> int:
        """最终生效的触发框高度（用户值优先于 size 档位默认值，对齐 antd controlHeight）。"""
        if self.preferred_height is not None:
            return int(self.preferred_height)
        return select_metrics(self._size)["height"]

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self.font_size is not None:
            return int(self.font_size)
        return select_metrics(self._size)["font_size"]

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
    def disabled(self) -> bool:
        return self._disabled

    @disabled.setter
    def disabled(self, value: bool):
        value = bool(value)
        if self._disabled == value:
            return
        self._disabled = value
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
    def options(self, val: Optional[List[Union[SelectOption, dict]]]):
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
        options: Optional[List[Union[SelectOption, dict]]] = None,
        value: Any = None,
        placeholder: str = "请选择",
        on_change: Optional[Callable[[Any, "SelectOption"], None]] = None,
        disabled: bool = False,
        color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        height: Optional[int] = None,
        show_search: bool = False,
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
            on_change: 选中值变化回调，参数为 (value, SelectOption)（仅用户选择触发）
            disabled: 是否禁用
            color: 主色（None 时使用主题 primary）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），
                决定触发框高度/字号/选项行高的默认值
            height: 触发框高度（None 使用 size 档位默认值，遵循 §17）
            show_search: 是否显示搜索过滤框
            font_size: 字体大小（None 使用 size 档位默认值）
            item_height: 选项行高（None 使用 size 档位默认值）
            max_visible_items: 下拉视口最多显示的选项数（超出部分滚动查看，默认 6）
        """
        super().__init__(**kwargs)

        # 手写 property 依赖字段（super 后、第一次 setter 赋值前初始化）：
        # value/options/placeholder/enabled setter 调用 _rebuild_trigger，依赖以下子组件引用与状态
        self._dropdown_open = False
        self._selected_label = ""
        self._filter_text = ""
        self._filter_input = None
        self._overlay: Optional[_SelectOverlay] = None
        self._trigger = None
        self._dropdown = None
        self._option_tooltip = None
        self._trigger_arrow: Optional[Icon] = None
        self._trigger_text = None
        self._options = []
        # 各 setter 有相等性/引用守卫（守卫会先读字段）
        self._value = None
        self._placeholder = ""
        self._size = ComponentSize.MEDIUM
        self._max_visible_items = self.DEFAULT_MAX_VISIBLE_ITEMS
        self._options_source = None

        # 纯内部状态（无 property）
        self._hovered = False
        self._pressed = False
        self._hovered_index = -1
        self._on_change = on_change
        self._show_search = False

        # property 参数走 setter（font_size/placeholder 需在 options/value 之前，_rebuild_trigger 依赖）
        self.font_size = font_size
        self.placeholder = placeholder
        self.disabled = disabled
        self.options = options  # type: ignore[assignment]
        self.value = value
        self.color = color
        self.size = self.convert_enum(size, ComponentSize)
        # 使用基类 preferred_height 统一尺寸管理（避免与 Component.height 实例属性冲突，§17）
        self.preferred_height = height
        self.item_height = item_height
        self.max_visible_items = max_visible_items
        self.show_search = show_search

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.KEY_DOWN, self._handle_key_down)
        self.on(EventType.KEY_DOWN, self._handle_key_down_nav, capture=True)
        self.on(EventType.FOCUS_OUT, lambda e: self._on_blur_internal())

    @staticmethod
    def _normalize_options(options: List[Union[SelectOption, dict]]) -> List[SelectOption]:
        result = []
        for opt in options:
            if isinstance(opt, SelectOption):
                result.append(opt)
            elif isinstance(opt, dict):
                unknown = set(opt) - {"label", "value", "disabled"}
                if unknown:
                    raise ValueError(f"Select options 字典不支持键: {sorted(unknown)}")
                if "label" not in opt:
                    raise ValueError("Select options 字典必须包含 'label'")
                result.append(
                    SelectOption(opt["label"], opt.get("value"), bool(opt.get("disabled", False)))
                )
            else:
                raise TypeError(
                    "Select options 只接受 SelectOption 或 {label, value, disabled} 字典，"
                    f"收到 {type(opt).__name__}"
                )
        return result

    @property
    def effective_color(self) -> Color:
        """最终生效的主色（用户值优先于主题 primary）。"""
        return resolve_color(self.color, default_token="primary")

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
        if self._show_search and self._filter_text:
            ft = self._filter_text.lower()
            return [opt for opt in self._options if ft in opt.label.lower()]
        return self._options

    def _get_filter_height(self) -> float:
        if not self._show_search:
            return 0.0
        if self._filter_input:
            _, pref_h = self._filter_input.get_preferred_size()
            return float(pref_h)
        return float(self.effective_item_height)

    def _get_dropdown_height(self) -> float:
        filter_h = self._get_filter_height()
        visible_options = self._get_visible_options()
        visible = min(len(visible_options), self.max_visible_items)
        if self._show_search and self._filter_text and len(visible_options) == 0:
            visible = 1
        return filter_h + visible * self.effective_item_height

    def _ensure_overlay(self) -> "_SelectOverlay":
        overlay = self._overlay
        if overlay is None:
            overlay = _SelectOverlay(self)
            self._overlay = overlay
        return overlay

    def _rebuild_overlay(self):
        self._ensure_overlay()._rebuild()

    def _ensure_tooltip(self) -> "Tooltip":
        """懒创建完整文本提示（手动模式，作为子组件挂载以随 Select 生命周期清理）。"""
        if self._option_tooltip is None:
            from ..feedback.tooltip import Tooltip

            self._option_tooltip = Tooltip(title="", placement=TooltipPosition.TOP)
            self.add_child(self._option_tooltip)
        return self._option_tooltip

    def _show_tooltip(self, text: str, x: float, y: float, position: TooltipPosition):
        """显示完整文本提示（长文本被截断时使用）。"""
        tooltip = self._ensure_tooltip()
        tooltip.title = text
        tooltip.placement = position
        tooltip.show(x, y)
        self.request_repaint()

    def _hide_tooltip(self):
        if self._option_tooltip is not None:
            self._option_tooltip.hide()
            self.request_repaint()

    def _trigger_colors(self):
        """触发器 (背景色, 边框色)：禁用 / 悬停或展开 / 常规。"""
        t = theme_manager.current_theme
        if not self.enabled:
            return t.fill_quaternary, t.border_disabled
        border = t.primary if (self._hovered or self._dropdown_open) else t.border
        return t.bg_container, border

    def _rebuild_trigger(self):
        # antd 语义：suffix 图标用 colorTextQuaternary
        t = theme_manager.current_theme
        old_trigger = self._trigger
        self._trigger_arrow = (
            Up(size=12, color=t.text_quaternary) if self._dropdown_open else Down(size=12, color=t.text_quaternary)
        )

        display_text = self._selected_label or self._placeholder
        # antd 语义：禁用时 colorTextDisabled；启用占位符时 colorTextPlaceholder
        text_color = None
        if not self.enabled:
            text_color = t.text_disabled
        elif not self._selected_label:
            text_color = t.text_placeholder

        self._trigger_text = Text(text=display_text, font_size=self.effective_font_size, selectable=False, ellipsis=True, color=text_color)

        trigger_bg, trigger_border = self._trigger_colors()
        self._trigger = build_trigger(
            self._trigger_text,
            [SizedBox(width=10), self._trigger_arrow],
            height=self.effective_height,
            padding_x=select_metrics(self.size)["padding_x"],
            bg_color=trigger_bg,
            border_color=trigger_border,
            border_radius=t.border_radius_sm,
        )
        if old_trigger is not None and old_trigger in self._children:
            # 运行期重建：旧 trigger 走卸载，新 trigger 立即挂载
            self.replace_child(old_trigger, self._trigger)
        else:
            self.add_child(self._trigger)
        self.request_layout()

        if self._dropdown_open:
            self._rebuild_overlay()

    def _sync_trigger(self):
        """原地同步触发器文本与颜色（悬停/主题切换不重建整棵子树）。"""
        if self._trigger is None or self._trigger_text is None:
            return
        t = theme_manager.current_theme
        self._trigger_text.text = self._selected_label or self._placeholder
        self._trigger_text.font_size = self.effective_font_size
        if not self.enabled:
            self._trigger_text.color = t.text_disabled
        elif not self._selected_label:
            self._trigger_text.color = t.text_placeholder
        else:
            self._trigger_text.color = None
        if self._trigger_arrow is not None:
            self._trigger_arrow.color = t.text_quaternary
        self._trigger.preferred_height = self.effective_height
        self._trigger.bg_color, self._trigger.border_color = self._trigger_colors()
        self.request_layout()

    def _on_filter_input_change(self, text: str):
        self._filter_text = text
        self._hovered_index = -1
        if self._dropdown_open:
            self._ensure_overlay()._scroll_offset = 0.0
            self._rebuild_overlay()
            if self._show_search and self._filter_input:
                self._filter_input.set_focus(True)

    def _handle_mouse_enter(self, event):
        # 必须在 _sync_trigger() 前读取（新文本布局前 is_truncated 未就绪）
        was_truncated = bool(self._trigger_text and self._trigger_text.is_truncated)
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
        else:
            self.set_cursor(CursorType.NO)
        self._sync_trigger()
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
        self._sync_trigger()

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
            if self._dropdown_open and self._show_search and self._filter_input:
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
        overlay = self._overlay
        if overlay is None:
            return
        overlay.refresh_hover(old_index, new_index)
        if new_index >= 0:
            overlay.ensure_index_visible(new_index)
        self.request_repaint()

    def _select_option(self, opt: SelectOption):
        self._value = opt.value
        self._selected_label = opt.label
        self._close_dropdown()
        if self._on_change:
            self._on_change(opt.value, opt)
        self._sync_trigger()

    def _open_dropdown(self):
        self._dropdown_open = True
        self._hovered_index = -1
        self._filter_text = ""
        overlay = self._ensure_overlay()
        # 每次打开从顶部开始（不自动定位到选中项）
        overlay._scroll_offset = 0.0

        root = self.get_root_window()
        if self._show_search and self._filter_input:
            # 必须在重建前恢复可见：Flex 布局会跳过不可见子组件，
            # 否则选项列表占据过滤框位置（二次打开时布局错位）
            self._filter_input.value = ""
            self._filter_input.cursor_pos = 0
            self._filter_input.selection_start = -1
            self._filter_input.selection_end = -1
            self._filter_input._visible = True
            if root is not None:
                if self._filter_input not in root.focus_manager._focusable_components:
                    root.focus_manager.register(self._filter_input)

        self._rebuild_trigger()
        self._rebuild_overlay()

        overlay.open_panel()

        if root is not None:
            # show_search：打开即可输入过滤（antd 行为）；否则焦点留在 Select 以支持键盘导航
            if self._show_search and self._filter_input:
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

        overlay = getattr(self, "_overlay", None)
        if overlay is not None:
            overlay.close()

        if self._filter_input:
            self._filter_input.set_focus(False)
            self._filter_input._visible = False

        self._rebuild_trigger()

    def _on_theme_changed(self, theme_name: str):
        self._sync_trigger()

    def on_unmount(self):
        """卸载时销毁下拉浮层（stack-only 浮层作为隐藏窗口子组件保留，必须显式移除）。"""
        overlay = getattr(self, "_overlay", None)
        if overlay is not None:
            overlay.dispose_panel()
            self._overlay = None
        self._dropdown_open = False
        super().on_unmount()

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
