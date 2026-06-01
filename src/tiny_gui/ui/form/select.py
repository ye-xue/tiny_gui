"""
Select 下拉选择组件（组合式架构）
支持单选、搜索过滤、禁用状态
"""

from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ..layouts import Row, Column, Container, SizedBox
from ..display import Text
from ..display.icons import Down, Up
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentType


class SelectOption:
    """下拉选项"""

    def __init__(self, label: str, value: Any = None, disabled: bool = False):
        self.label = label
        self.value = value if value is not None else label
        self.disabled = disabled

    def __repr__(self):
        return f"SelectOption(label={self.label!r}, value={self.value!r})"


class Select(Component):
    """
    下拉选择组件

    组合式架构：
    Select
    ├── _trigger (Container: 触发区域)
    │   └── Row
    │       ├── Text(选中文本 / placeholder)
    │       └── Down/Up 箭头图标
    └── _dropdown (Container: 下拉面板, z-index层)
        ├── Input (搜索过滤框, filterable=True 时)
        └── Column (选项列表)
            ├── Container(Text(选项0), on_click)
            ├── Container(Text(选项1), on_click)
            └── ...

    特性：
    - 支持单选
    - 支持禁用选项
    - 支持占位文本
    - 下拉面板使用 Z-index 层叠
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
            self._rebuild_dropdown_options()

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
        self._hovered = False
        self._pressed = False
        self._dropdown_open = False
        self._hovered_index = -1
        self._selected_label = ""
        self._on_change = on_change
        self._filterable = filterable
        self._filter_text = ""
        self._filter_input = None
        self._trigger = None
        self._dropdown = None
        self._arrow_down = None
        self._arrow_up = None
        self._trigger_text = None
        self._placeholder = placeholder
        self._value = value
        self._color = color
        self._font_size = font_size
        self._item_height = item_height
        self._options = []

        super().__init__(**kwargs)

        self.enabled = enabled
        self.options = options
        if value is not None:
            self.value = value

        if self._filterable:
            from .input import Input
            self._filter_input = Input(
                text="",
                placeholder="输入关键字过滤...",
                borderless=True,
            )

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.KEY_DOWN, self._handle_key_down)
        self.on(EventType.KEY_DOWN, self._handle_key_down_nav, capture=True)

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
    def max_visible_items(self) -> int:
        return self.DEFAULT_MAX_VISIBLE_ITEMS

    def _get_visible_options(self) -> List[SelectOption]:
        if self._filterable and self._filter_text:
            ft = self._filter_text.lower()
            return [opt for opt in self._options if ft in opt.label.lower()]
        return self._options

    def _rebuild_trigger(self):
        self._arrow_down = Down(size=12, color=DesignTokens.colors.text_secondary)
        self._arrow_up = Up(size=12, color=DesignTokens.colors.text_secondary)

        display_text = self._selected_label or self._placeholder
        text_type = "default"
        if not self._selected_label:
            text_type = "default"

        self._trigger_text = Text(
            text=display_text,
            font_size=self._font_size,
            type=text_type,
        )

        trigger_children = [
            SizedBox(width=10),
            self._trigger_text,
            SizedBox(width=10),
        ]

        arrow_col = Column(
            children=[self._arrow_down, self._arrow_up],
            spacing=0,
            padding=0,
        )
        trigger_children.append(arrow_col)

        self._trigger = Container(
            child=Row(children=trigger_children, spacing=0, padding=0),
            height=self.DEFAULT_HEIGHT,
            color=DesignTokens.colors.bg_white,
            border_radius=DesignTokens.border_radius.RADIUS_SM,
            border_width=1,
            border_color=DesignTokens.colors.border_base,
        )
        self._trigger.parent = self

        if self._dropdown_open:
            self._rebuild_dropdown_options()

    def _rebuild_dropdown_options(self):
        visible_options = self._get_visible_options()
        option_widgets = []

        if self._filterable and self._filter_text and len(visible_options) == 0:
            no_result = Container(
                child=Text(
                    text="无匹配结果",
                    font_size=self._font_size,
                    type="default",
                ),
                height=self._item_height,
                padding=10,
            )
            option_widgets.append(no_result)
        else:
            max_visible = self.max_visible_items
            for i, opt in enumerate(visible_options):
                if i >= max_visible:
                    break

                is_selected = (opt.value == self._value)
                is_hovered = (i == self._hovered_index)

                if opt.disabled:
                    text_type = "default"
                    bg_color = None
                elif is_selected:
                    text_type = "primary"
                    bg_color = None
                elif is_hovered:
                    text_type = "primary"
                    bg_color = DesignTokens.colors.bg_page
                else:
                    text_type = "default"
                    bg_color = None

                opt_text = Text(
                    text=opt.label,
                    font_size=self._font_size,
                    type=text_type,
                    bold=is_selected,
                )
                opt_container = Container(
                    child=opt_text,
                    height=self._item_height,
                    color=bg_color,
                    alignment="center",
                    padding=(10, 0, 10, 0),
                    on_click=lambda o=opt: self._select_option(o),
                )
                option_widgets.append(opt_container)

        self._options_column = Column(
            children=option_widgets,
            spacing=0,
            padding=0,
        )

        dropdown_children = []
        if self._filterable and self._filter_input:
            dropdown_children.append(self._filter_input)
        dropdown_children.append(self._options_column)

        filter_h = self._item_height if self._filterable else 0
        visible = min(len(visible_options), self.max_visible_items)
        if self._filterable and self._filter_text and len(visible_options) == 0:
            visible = 1
        dropdown_h = filter_h + visible * self._item_height

        self._dropdown = Container(
            child=Column(children=dropdown_children, spacing=0, padding=0),
            width=None,
            height=dropdown_h,
            color=DesignTokens.colors.bg_white,
            border_color=DesignTokens.colors.border_lighter,
            border_width=1,
            border_radius=DesignTokens.border_radius.RADIUS_SM,
        )
        self._dropdown.parent = self

    def _on_filter_input_change(self, text: str):
        self._filter_text = text
        self._hovered_index = -1
        if self._dropdown_open:
            self._rebuild_dropdown_options()

    def _handle_mouse_enter(self, event):
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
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
            filter_h = self._item_height if self._filterable else 0
            dropdown_y = self.DEFAULT_HEIGHT
            if local_y >= dropdown_y:
                return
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
                self._rebuild_dropdown_options()
            event.stop_propagation()
        elif key in ('ArrowUp', 'Up'):
            self._hovered_index = max(self._hovered_index - 1, 0)
            self._rebuild_dropdown_options()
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
        self._rebuild_dropdown_options()

        if self._filterable and self._filter_input:
            self._filter_input.text = ""
            self._filter_input.cursor_pos = 0
            self._filter_input.selection_start = -1
            self._filter_input.selection_end = -1
            abs_x, abs_y = self.get_absolute_position()
            self._filter_input.x = abs_x
            self._filter_input.y = abs_y + self.DEFAULT_HEIGHT
            self._filter_input.width = self.width
            self._filter_input.height = self._item_height
            self._filter_input._visible = True
            window = self.get_root_window()
            if window and hasattr(window, 'focus_manager'):
                window.focus_manager.request_focus(self._filter_input)
            self._filter_input.on_focus()
        else:
            window = self.get_root_window()
            if window and hasattr(window, 'focus_manager'):
                window.focus_manager.request_focus(self)

        self.request_repaint()

    def _close_dropdown(self):
        if not self._dropdown_open:
            return
        self._dropdown_open = False
        self._hovered_index = -1
        self._filter_text = ""

        if self._filter_input:
            self._filter_input.on_blur()
            self._filter_input._visible = False
            window = self.get_root_window()
            if window and hasattr(window, 'focus_manager'):
                if window.focus_manager.get_focused() is self._filter_input:
                    window.focus_manager.clear_focus()

        self._rebuild_trigger()
        self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (160, self.DEFAULT_HEIGHT)

    @property
    def children(self):
        result = []
        if self._trigger:
            result.append(self._trigger)
        if self._dropdown and self._dropdown_open:
            result.append(self._dropdown)
        return result

    @children.setter
    def children(self, value):
        pass

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self._trigger:
            trigger_constraints = BoxConstraints.tight(self.width, self.DEFAULT_HEIGHT)
            self._trigger.layout(trigger_constraints)
            self._trigger.set_bounds_internal(0, 0, self.width, self.DEFAULT_HEIGHT)

        if self._dropdown and self._dropdown_open:
            abs_x, abs_y = self.get_absolute_position()
            filter_h = self._item_height if self._filterable else 0
            visible_options = self._get_visible_options()
            visible = min(len(visible_options), self.max_visible_items)
            if self._filterable and self._filter_text and len(visible_options) == 0:
                visible = 1
            dropdown_h = filter_h + visible * self._item_height

            dropdown_constraints = BoxConstraints.tight(self.width, dropdown_h)
            self._dropdown.layout(dropdown_constraints)
            self._dropdown.set_bounds_internal(0, self.DEFAULT_HEIGHT, self.width, dropdown_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._trigger:
            self._trigger.render(context)

        if self._dropdown and self._dropdown_open:
            self._dropdown.render(context)

    def find_component_at(self, x: float, y: float):
        if self._dropdown and self._dropdown_open:
            child_x = x - self._dropdown.offset_x
            child_y = y - self._dropdown.offset_y
            result = self._dropdown.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        if self._dropdown_open:
            filter_h = self._item_height if self._filterable else 0
            visible_options = self._get_visible_options()
            visible = min(len(visible_options), self.max_visible_items)
            if self._filterable and self._filter_text and len(visible_options) == 0:
                visible = 1
            h = self.DEFAULT_HEIGHT + filter_h + visible * self._item_height
        else:
            h = self.DEFAULT_HEIGHT
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + h)

    def on_blur(self):
        if self._dropdown_open:
            self._close_dropdown()
            self.request_repaint()
