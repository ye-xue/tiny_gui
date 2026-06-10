"""
Select 下拉选择组件（组合式架构）
支持单选、搜索过滤、禁用状态
"""

from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ..layouts import Row, Column, Container, SizedBox, Flexible, Expanded
from ..display import Text
from ..display.icons import Down, Up
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ...theme.tokens import ColorTokens
from ..enums import ComponentType


class SelectOption:
    """下拉选项
    """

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

    结构：
    _SelectOverlay (全窗口覆盖)
    └── _dropdown_panel (Container: 下拉面板，绝对定位)
        ├── Input (搜索过滤框, filterable=True 时)
        └── Column (选项列表)
            ├── Container(Text(选项0))
            ├── Container(Text(选项1))
            └── ...
    """

    def __init__(self, select: 'Select'):
        super().__init__()
        self._select = select
        self._dropdown_panel = None
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)

    def _get_option_at(self, mx: float, my: float):
        if not self._dropdown_panel:
            return None, -1
        panel = self._dropdown_panel
        local_x = mx - panel.x
        local_y = my - panel.y
        if not panel.contains_point(local_x, local_y):
            return None, -1

        select = self._select
        filter_h = select._get_filter_height()
        options_top = filter_h
        rel_y = local_y - options_top
        if rel_y < 0:
            return None, -1

        visible_options = select._get_visible_options()
        max_visible = select.max_visible_items
        idx = int(rel_y // select._item_height)
        if 0 <= idx < min(len(visible_options), max_visible):
            return visible_options[idx], idx
        return None, -1

    def _rebuild(self):
        select = self._select
        if not select._dropdown_open:
            self._children.clear()
            self._dropdown_panel = None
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
        self.x = 0
        self.y = 0
        self.offset_x = 0
        self.offset_y = 0
        self._position_dirty = False

        visible_options = select._get_visible_options()
        option_widgets = []

        if select._filterable and select._filter_text and len(visible_options) == 0:
            no_result = Container(
                child=Text(
                    text="无匹配结果",
                    font_size=select._font_size,
                    type="info",
                    selectable=False,
                ),
                width=dropdown_w,
                height=select._item_height,
                color=None,
                alignment="center_left",
                padding=10,
            )
            option_widgets.append(no_result)
        else:
            max_visible = select.max_visible_items
            for i, opt in enumerate(visible_options):
                if i >= max_visible:
                    break

                is_selected = (opt.value == select._value)
                is_hovered = (i == select._hovered_index)

                if opt.disabled:
                    text_type = "info"
                    bg_color = ColorTokens.FILL_LIGHTER
                elif is_selected:
                    text_type = "primary"
                    bg_color = ColorTokens.BLUE_50
                elif is_hovered:
                    text_type = "primary"
                    bg_color = ColorTokens.FILL_BASE
                else:
                    text_type = "default"
                    bg_color = None

                opt_text = Text(
                    text=opt.label,
                    font_size=select._font_size,
                    type=text_type,
                    bold=is_selected,
                    selectable=False,
                )
                opt_container = Container(
                    child=opt_text,
                    width=dropdown_w,
                    height=select._item_height,
                    color=bg_color,
                    alignment="center_left",
                    padding=(10, 0, 10, 0),
                )
                option_widgets.append(opt_container)

        from ..enums import MainAxisSize, CrossAxisAlignment
        options_column = Column(
            children=option_widgets,
            spacing=0,
            padding=0,
            main_axis_size=MainAxisSize.MIN,
            cross_axis_align=CrossAxisAlignment.STRETCH,
        )

        dropdown_children = []
        if select._filterable and select._filter_input:
            dropdown_children.append(select._filter_input)
        dropdown_children.append(options_column)

        if self._dropdown_panel and self._dropdown_panel in self._children:
            self._children.remove(self._dropdown_panel)

        self._dropdown_panel = Container(
            child=Column(
                children=dropdown_children,
                spacing=0,
                padding=0,
                main_axis_size=MainAxisSize.MIN,
                cross_axis_align=CrossAxisAlignment.STRETCH,
            ),
            width=dropdown_w,
            height=dropdown_h,
            color=DesignTokens.colors.bg_white,
            border_color=DesignTokens.colors.border_lighter if not self._select.enabled else DesignTokens.colors.border_base,
            border_width=1,
            border_radius=DesignTokens.border_radius.RADIUS_SM,
            alignment="top_left",
        )
        self._children.append(self._dropdown_panel)
        self._dropdown_panel.parent = self

        panel_constraints = BoxConstraints.tight(dropdown_w, dropdown_h)
        self._dropdown_panel.layout(panel_constraints)
        self._dropdown_panel.set_bounds_internal(dropdown_x, dropdown_y, dropdown_w, dropdown_h)
        self._dropdown_panel.update_absolute_position()

        if root:
            self._root_window = root
            self._propagate_root_window(self._dropdown_panel, root)

    def _propagate_root_window(self, component, root):
        component._root_window = root
        for child in component.all_children:
            self._propagate_root_window(child, root)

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
            self._dropdown_panel.render(context)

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
        if not hasattr(event, 'mouse') or not event.mouse:
            return

        mx, my = event.mouse.x, event.mouse.y
        opt, idx = self._get_option_at(mx, my)
        select = self._select

        if opt is not None:
            if idx != select._hovered_index:
                select._hovered_index = idx
                if opt.disabled:
                    self.set_cursor(CursorType.NO)
                else:
                    self.set_cursor(CursorType.HAND)
                self._rebuild()
                select.request_repaint()
        else:
            if select._hovered_index != -1:
                select._hovered_index = -1
                self.set_cursor(CursorType.ARROW)
                self._rebuild()
                select.request_repaint()

            if self._dropdown_panel and self._dropdown_panel.contains_point(
                mx - self._dropdown_panel.x, my - self._dropdown_panel.y
            ):
                self.set_cursor(CursorType.ARROW)

    def _handle_mouse_enter(self, event):
        pass

    def _handle_mouse_leave(self, event):
        select = self._select
        if select._hovered_index != -1:
            select._hovered_index = -1
            self._rebuild()
            select.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            self._select._close_dropdown()
            return

        mx, my = event.mouse.x, event.mouse.y
        target = getattr(event, 'target', None)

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
            └── Column (选项列表)

    特性：
    - 支持单选
    - 支持禁用选项
    - 支持占位文本
    - 下拉面板通过 Z-index overlay 层叠，不受父容器裁剪和滚动影响
    - 点击外部关闭下拉面板
    - 支持搜索过滤

    用法：
        Select(options=["苹果", "香蕉", "橘子"],
               on_change=lambda v: print(f"选中: {v}"))
    """

    DEFAULT_HEIGHT = DesignTokens.size.HEIGHT_DEFAULT
    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_BASE
    DEFAULT_ITEM_HEIGHT = 30
    DEFAULT_MAX_VISIBLE_ITEMS = 6
    GAP = 4

    @property
    def value(self) -> Any:
        return self._value

    @value.setter
    def value(self, val: Any):
        self._value = val
        self._selected_label = ""
        for opt in self._options:
            if opt.value == val:
                self._selected_label = opt.label
                break
        self._rebuild_trigger()
        self.request_repaint()

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        if self._enabled == value:
            return
        self._enabled = value
        self._rebuild_trigger()
        self.request_repaint()

    @property
    def placeholder(self) -> str:
        return self._placeholder

    @placeholder.setter
    def placeholder(self, val: str):
        self._placeholder = val
        self._rebuild_trigger()

    @property
    def dropdown_open(self) -> bool:
        return self._dropdown_open

    @property
    def options(self) -> List[SelectOption]:
        return self._options

    @options.setter
    def options(self, val):
        self._options = self._normalize_options(val) if val is not None else []
        self._rebuild_trigger()
        if self._dropdown_open:
            self._rebuild_overlay()

    def __init__(
        self,
        options: List[Union[SelectOption, str, tuple]] = None,
        value: Any = None,
        placeholder: str = "请选择",
        on_change: Callable[[Any], None] = None,
        enabled: bool = True,
        color: str = DesignTokens.colors.primary,
        filterable: bool = False,
        font_size: int = DEFAULT_FONT_SIZE,
        item_height: int = DEFAULT_ITEM_HEIGHT,
        **kwargs
    ):
        """
        Args:
            options: 选项列表，支持 SelectOption 对象、字符串、或 (label, value) 元组
            value: 当前选中值
            placeholder: 占位提示文本
            on_change: 选中值变化回调，参数为选中值
            enabled: 是否启用
            color: 主色
            filterable: 是否可搜索过滤
            font_size: 字体大小
            item_height: 选项行高
        """
        self._hovered = False
        self._pressed = False
        self._dropdown_open = False
        self._hovered_index = -1
        self._selected_label = ""
        self._on_change = on_change
        self._filter_text = ""
        self._filter_input = None
        self._trigger = None
        self._dropdown = None
        self._arrow_down = None
        self._arrow_up = None
        self._trigger_text = None
        self._options = []
        self._placeholder = placeholder
        self._font_size = font_size

        super().__init__(**kwargs)

        self.enabled = enabled
        self.options = options
        self.value = value
        self.placeholder = placeholder
        self.color = color
        self.item_height = item_height
        self.filterable = filterable

        if self._filterable:
            from .input import Input
            self._filter_input = Input(
                text="",
                placeholder="输入关键字过滤...",
                borderless=True,
                on_change=self._on_filter_input_change,
            )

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
        self._font_size = val
        self.request_layout()

    @property
    def item_height(self) -> Optional[int]:
        return self._item_height

    @item_height.setter
    def item_height(self, val: Optional[int]):
        self._item_height = val
        self.request_layout()

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, val: str):
        self._color = val
        self.request_repaint()

    @property
    def filterable(self) -> bool:
        return self._filterable

    @filterable.setter
    def filterable(self, value: bool):
        self._filterable = value

    @property
    def max_visible_items(self) -> int:
        return self.DEFAULT_MAX_VISIBLE_ITEMS

    def _get_visible_options(self) -> List[SelectOption]:
        if self._filterable and self._filter_text:
            ft = self._filter_text.lower()
            return [opt for opt in self._options if ft in opt.label.lower()]
        return self._options

    def _get_filter_height(self) -> float:
        if not self._filterable:
            return 0
        if self._filter_input:
            _, pref_h = self._filter_input.get_preferred_size()
            return pref_h
        return self._item_height

    def _get_dropdown_height(self) -> float:
        filter_h = self._get_filter_height()
        visible_options = self._get_visible_options()
        visible = min(len(visible_options), self.max_visible_items)
        if self._filterable and self._filter_text and len(visible_options) == 0:
            visible = 1
        return filter_h + visible * self._item_height

    def _get_dropdown_offset(self) -> float:
        root = self.get_root_window()
        abs_x, abs_y = self.get_absolute_position()
        dropdown_h = self._get_dropdown_height()
        if root and abs_y + self.DEFAULT_HEIGHT + self.GAP + dropdown_h > root.height:
            return -dropdown_h - self.GAP
        return self.DEFAULT_HEIGHT + self.GAP

    def _ensure_overlay(self):
        if not hasattr(self, '_overlay'):
            self._overlay = _SelectOverlay(self)
        root = self.get_root_window()
        if root:
            self._overlay._root_window = root

    def _rebuild_overlay(self):
        self._ensure_overlay()
        self._overlay._rebuild()

    def _rebuild_trigger(self):
        arrow_color = DesignTokens.colors.text_disabled if not self.enabled else DesignTokens.colors.text_secondary
        arrow = Up(size=12, color=arrow_color) if self._dropdown_open else Down(size=12, color=arrow_color)

        display_text = self._selected_label or self._placeholder
        text_type = "info" if not self.enabled else "default"
        # 禁用时区分 placeholder 和选中值的颜色
        text_color = None
        if not self.enabled and not self._selected_label:
            text_color = DesignTokens.colors.text_placeholder_disabled

        self._trigger_text = Text(
            text=display_text,
            font_size=self._font_size,
            type=text_type,
            selectable=False,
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
        self._trigger = Container(
            child=Row(children=trigger_children, spacing=0, padding=0),
            height=self.DEFAULT_HEIGHT,
            color=DesignTokens.colors.bg_disabled if not self.enabled else DesignTokens.colors.bg_white,
            border_radius=DesignTokens.border_radius.RADIUS_SM,
            border_width=1,
            border_color=DesignTokens.colors.border_disabled if not self.enabled else DesignTokens.colors.border_base,
        )
        self._children.append(self._trigger)
        self._trigger.parent = self

        if self._dropdown_open:
            self._rebuild_overlay()

    def _on_filter_input_change(self, text: str):
        self._filter_text = text
        self._hovered_index = -1
        if self._dropdown_open:
            self._rebuild_overlay()
            if self._filterable and self._filter_input:
                self._filter_input.set_focus(True)

    def _handle_mouse_enter(self, event):
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
        else:
            self.set_cursor(CursorType.NO)
        self._rebuild_trigger()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        self.set_cursor(CursorType.ARROW)
        self._rebuild_trigger()

    def _handle_mouse_down(self, event):
        if not self.enabled:
            return
        if not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        if self._dropdown_open:
            if 0 <= local_y < self.DEFAULT_HEIGHT:
                self._close_dropdown()
        else:
            if 0 <= local_y < self.DEFAULT_HEIGHT:
                self._open_dropdown()

        self._pressed = True
        self.request_repaint()

    def _handle_key_down(self, event):
        if not self.enabled:
            return
        if hasattr(event, 'key_data') and event.key_data:
            key = event.key_data.key if hasattr(event.key_data, 'key') else None
            if key in ('ArrowDown', 'Down'):
                if not self._dropdown_open:
                    self._open_dropdown()
            elif key == 'Backspace':
                if self._dropdown_open and self._filterable and self._filter_input:
                    self._filter_input._handle_backspace()

    def _handle_key_down_nav(self, event):
        if not self._dropdown_open or not self.enabled:
            return
        if not hasattr(event, 'key_data') or not event.key_data:
            return
        key = event.key_data.key if hasattr(event.key_data, 'key') else None
        if key in ('Escape', 'Esc'):
            self._close_dropdown()
            event.stop_propagation()
        elif key in ('ArrowDown', 'Down'):
            visible_options = self._get_visible_options()
            if visible_options:
                self._hovered_index = min(self._hovered_index + 1, len(visible_options) - 1)
                self._rebuild_overlay()
                self.request_repaint()
            event.stop_propagation()
        elif key in ('ArrowUp', 'Up'):
            self._hovered_index = max(self._hovered_index - 1, 0)
            self._rebuild_overlay()
            self.request_repaint()
            event.stop_propagation()
        elif key in ('Enter', 'Return'):
            visible_options = self._get_visible_options()
            if 0 <= self._hovered_index < len(visible_options):
                opt = visible_options[self._hovered_index]
                if not opt.disabled:
                    self._select_option(opt)
            event.stop_propagation()

    def _select_option(self, opt: SelectOption):
        self._value = opt.value
        self._selected_label = opt.label
        self._close_dropdown()
        if self._on_change:
            self._on_change(opt.value)
        self._rebuild_trigger()
        self.request_repaint()

    def _open_dropdown(self):
        self._dropdown_open = True
        self._hovered_index = -1
        self._filter_text = ""
        self._rebuild_trigger()
        self._rebuild_overlay()

        self._ensure_overlay()
        root = self.get_root_window()
        if root:
            root.zindex_manager.register_component(self._overlay, layer_name='dropdown')

        if self._filterable and self._filter_input:
            self._filter_input.text = ""
            self._filter_input.cursor_pos = 0
            self._filter_input.selection_start = -1
            self._filter_input.selection_end = -1
            self._filter_input._visible = True
            if root and hasattr(root, 'focus_manager'):
                if self._filter_input not in root.focus_manager._focusable_components:
                    root.focus_manager.register(self._filter_input)
        if root and hasattr(root, 'focus_manager'):
            root.focus_manager.request_focus(self)

        self.request_repaint()

    def _close_dropdown(self):
        if not self._dropdown_open:
            return
        self._dropdown_open = False
        self._hovered_index = -1
        self._filter_text = ""

        root = self.get_root_window()
        if root and hasattr(self, '_overlay'):
            root.zindex_manager.unregister_component(self._overlay)

        if self._filter_input:
            self._filter_input.set_focus(False)
            self._filter_input._visible = False

        self._rebuild_trigger()
        self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (160, self.DEFAULT_HEIGHT)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self._trigger:
            trigger_constraints = BoxConstraints.tight(self.width, self.DEFAULT_HEIGHT)
            self._trigger.layout(trigger_constraints)
            self._trigger.set_bounds_internal(0, 0, self.width, self.DEFAULT_HEIGHT)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._trigger:
            self._trigger.render(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None
        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.DEFAULT_HEIGHT)

    def _on_blur_internal(self):
        if self._dropdown_open:
            root = self.get_root_window()
            if root:
                focused = root.focus_manager.get_focused_component()
                if focused is self._filter_input:
                    return
            self._close_dropdown()
            self.request_repaint()
        if self.on_blur:
            self.on_blur()
