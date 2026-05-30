"""
Select 下拉选择组件
支持单选、搜索过滤、禁用状态
"""

from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentSize


class SelectOption:
    """下拉选项"""

    def __init__(self, label: str, value: Any = None, disabled: bool = False):
        self.label = label
        self.value = value if value is not None else label
        self.disabled = disabled

    def __repr__(self):
        return f"SelectOption(label={self.label!r}, value={self.value!r})"


class _SelectOverlay(Component):
    def __init__(self, select: 'Select'):
        super().__init__()
        self._select = select

    def render(self, context: IGraphicsContext):
        if self._select._dropdown_open:
            self._select._render_dropdown(context)

    def find_component_at(self, x: float, y: float):
        if self._select._dropdown_open:
            fi = self._select._filter_input
            if fi and fi._visible:
                if fi.x <= x < fi.x + fi.width and fi.y <= y < fi.y + fi.height:
                    return fi
            return self._select
        return None

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return False


class Select(Component):
    """
    下拉选择组件

    特性：
    - 支持单选
    - 支持禁用选项
    - 支持占位文本
    - 支持自定义选项渲染
    - 下拉面板使用 Z-index 层叠
    - 点击外部关闭下拉面板
    - 支持响应式选项（传入 Signal/Computed getter，选项变化自动更新）
    - 支持搜索过滤

    用法：
        # 静态选项
        select = Select(
            options=[
                SelectOption("选项A", "a"),
                SelectOption("选项B", "b"),
                SelectOption("选项C", "c"),
            ],
            on_change=lambda v: print(f"选中: {v}")
        )

        # 响应式选项（Signal/Computed getter）
        options, set_options = create_signal([
            SelectOption("苹果", "apple"),
            SelectOption("香蕉", "banana"),
        ])
        select = Select(options=options, on_change=lambda v: print(v))
        # 后续修改 options 信号，Select 自动更新
        set_options([SelectOption("橘子", "orange"), SelectOption("葡萄", "grape")])

        # 也可以用简单列表
        select = Select(
            options=["苹果", "香蕉", "橘子"],
            on_change=lambda v: print(f"选中: {v}")
        )
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'height': DesignTokens.size.HEIGHT_SMALL,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
            'item_height': 24,
            'max_visible_items': 6,
        },
        ComponentSize.DEFAULT: {
            'height': DesignTokens.size.HEIGHT_DEFAULT,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
            'item_height': 30,
            'max_visible_items': 6,
        },
        ComponentSize.LARGE: {
            'height': DesignTokens.size.HEIGHT_LARGE,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
            'item_height': 36,
            'max_visible_items': 6,
        }
    }

    @property
    def value(self) -> Any:
        return self._value

    @value.setter
    def value(self, val: Any):
        self._value = val
        for opt in self._options:
            if opt.value == val:
                self._selected_label = opt.label
                break
        self.request_repaint()

    @property
    def placeholder(self) -> str:
        return self._placeholder

    @placeholder.setter
    def placeholder(self, val: str):
        self._placeholder = val
        self.request_repaint()

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, val: ComponentSize):
        self._size = self.convert_enum(val, ComponentSize)

    @property
    def dropdown_open(self) -> bool:
        return self._dropdown_open

    @property
    def options(self) -> List[SelectOption]:
        return self._options

    @options.setter
    def options(self, val):
        self._options = self._normalize_options(val) if val is not None else []
        self.request_layout()

    def __init__(
        self,
        options: List[Union[SelectOption, str, tuple]] = None,
        value: Any = None,
        placeholder: str = "请选择",
        on_change: Callable[[Any], None] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        enabled: bool = True,
        color: str = DesignTokens.colors.primary,
        filterable: bool = False,
        height: int = None,
        font_size: int = None,
        item_height: int = None,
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

        super().__init__(**kwargs)

        self.size = size
        self.enabled = enabled
        self.options = options
        self.value = value
        self.placeholder = placeholder
        self.color = color
        self.height = height
        self.font_size = font_size
        self.item_height = item_height

        if self._filterable:
            from .input import Input
            self._filter_input = Input(
                text="",
                placeholder="输入关键字过滤...",
                size=self._size,
                borderless=True,
                on_change=self._on_filter_input_change,
            )
            self._filter_input.text = ""
            self._filter_input._visible = False
            self._filter_input.parent = self
            self._filter_input.get_absolute_position = lambda: (
                self._filter_input.x, self._filter_input.y)

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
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
    def effective_height(self) -> int:
        if self._height is not None:
            return self._height
        return self._SIZE_CONFIG[self._size]['height']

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
    def height(self) -> Optional[int]:
        return self._height

    @height.setter
    def height(self, val: Optional[int]):
        self._height = val
        self.request_layout()

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    @property
    def effective_item_height(self) -> int:
        if self._item_height is not None:
            return self._item_height
        return self._SIZE_CONFIG[self._size]['item_height']

    @property
    def max_visible_items(self) -> int:
        return self._SIZE_CONFIG[self._size]['max_visible_items']

    def _get_visible_options(self) -> List[SelectOption]:
        if self._filterable and self._filter_text:
            ft = self._filter_text.lower()
            return [opt for opt in self._options if ft in opt.label.lower()]
        return self._options

    def _on_filter_input_change(self, text: str):
        self._filter_text = text
        self._hovered_index = -1
        self.request_repaint()

    def _ensure_overlay(self):
        if not hasattr(self, '_overlay'):
            self._overlay = _SelectOverlay(self)

    def _handle_mouse_enter(self, event):
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        self._hovered_index = -1
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if not self.enabled:
            return

        if not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        if self._dropdown_open:
            filter_h = self.effective_item_height if self._filterable else 0
            dropdown_y = self.effective_height
            visible_options = self._get_visible_options()
            if local_y >= dropdown_y + filter_h:
                item_idx = int((local_y - dropdown_y - filter_h) / self.effective_item_height)
                if 0 <= item_idx < len(visible_options):
                    opt = visible_options[item_idx]
                    if not opt.disabled:
                        self._select_option(opt)
                else:
                    self._close_dropdown()
            elif local_y >= dropdown_y:
                pass
            else:
                self._close_dropdown()
        else:
            if 0 <= local_y < self.effective_height:
                self._open_dropdown()

        self._pressed = True
        self.request_repaint()

    def _handle_mouse_up(self, event):
        self._pressed = False
        self.request_repaint()

    def _handle_mouse_move(self, event):
        if not self._dropdown_open or not self.enabled:
            return
        if not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y

        filter_h = self.effective_item_height if self._filterable else 0
        dropdown_y = self.effective_height
        visible_options = self._get_visible_options()
        if local_y >= dropdown_y + filter_h:
            item_idx = int((local_y - dropdown_y - filter_h) / self.effective_item_height)
            if 0 <= item_idx < len(visible_options):
                if self._hovered_index != item_idx:
                    self._hovered_index = item_idx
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
            self.request_repaint()
            event.stop_propagation()
        elif key in ('ArrowDown', 'Down'):
            visible_options = self._get_visible_options()
            if visible_options:
                self._hovered_index = min(self._hovered_index + 1, len(visible_options) - 1)
                self.request_repaint()
            event.stop_propagation()
        elif key in ('ArrowUp', 'Up'):
            self._hovered_index = max(self._hovered_index - 1, 0)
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
        self.request_repaint()

    def _open_dropdown(self):
        self._dropdown_open = True
        self._hovered_index = -1
        self._filter_text = ""
        self._ensure_overlay()
        window = self.get_root_window()
        if window:
            window.zindex_manager.register_component(self._overlay, layer_name='popover')
        if self._filterable and self._filter_input:
            self._filter_input.text = ""
            self._filter_input.cursor_pos = 0
            self._filter_input.selection_start = -1
            self._filter_input.selection_end = -1
            abs_x, abs_y = self.get_absolute_position()
            self._filter_input.x = abs_x
            self._filter_input.y = abs_y + self.effective_height
            self._filter_input.width = self.width
            self._filter_input.height = self.effective_item_height
            self._filter_input._visible = True
            if window and hasattr(window, 'focus_manager'):
                window.focus_manager.request_focus(self._filter_input)
            self._filter_input.on_focus()
        elif window and hasattr(window, 'focus_manager'):
            window.focus_manager.request_focus(self)
        self.request_repaint()

    def _close_dropdown(self):
        if self._dropdown_open:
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
            root = self.get_root_window()
            if root and hasattr(self, '_overlay'):
                root.zindex_manager.unregister_component(self._overlay)
            self.request_repaint()

    def _handle_global_click(self, event):
        if not self._dropdown_open:
            return
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        filter_h = self.effective_item_height if self._filterable else 0
        visible_options = self._get_visible_options()
        visible = min(len(visible_options), self.max_visible_items)
        if self._filterable and self._filter_text and len(visible_options) == 0:
            visible = 1
        dropdown_height = self.effective_height + filter_h + visible * self.effective_item_height
        mx, my = event.mouse.x, event.mouse.y
        if not (abs_x <= mx < abs_x + self.width and abs_y <= my < abs_y + dropdown_height):
            self._close_dropdown()
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (160, self.effective_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._render_trigger(context)

    def _render_trigger(self, context: IGraphicsContext):
        h = self.effective_height
        trigger_rect = Rect(self.x, self.y, self.width, h)

        if not self.enabled:
            bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
            border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
        elif self._dropdown_open:
            bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
            border_rgb = DesignTokens.colors.to_rgb(self._color)
            text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        elif self._hovered:
            bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
            border_rgb = DesignTokens.colors.to_rgb(self._color)
            text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        else:
            bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
            border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_base)
            text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)

        context.draw_rectangle(
            trigger_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        font = Font(size=self.effective_font_size, weight=400)
        padding_x = 10

        if self._selected_label:
            display_text = self._selected_label
            text_color = Color.from_tuple(text_rgb)
        else:
            display_text = self._placeholder
            placeholder_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
            text_color = Color.from_tuple(placeholder_rgb)

        text_rect = Rect(self.x + padding_x, self.y + (h - self.effective_font_size) / 2,
                         self.width - padding_x * 2 - 20, self.effective_font_size)
        context.draw_text(display_text, text_rect, font, text_color)

        arrow_x = self.x + self.width - 22
        arrow_y = self.y + h / 2
        arrow_size = 4
        arrow_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary))

        if self._dropdown_open:
            context.draw_line(arrow_x, arrow_y + arrow_size, arrow_x + arrow_size, arrow_y - arrow_size, arrow_color, 1.5)
            context.draw_line(arrow_x + arrow_size * 2, arrow_y + arrow_size, arrow_x + arrow_size, arrow_y - arrow_size, arrow_color, 1.5)
        else:
            context.draw_line(arrow_x, arrow_y - arrow_size, arrow_x + arrow_size, arrow_y + arrow_size, arrow_color, 1.5)
            context.draw_line(arrow_x + arrow_size * 2, arrow_y - arrow_size, arrow_x + arrow_size, arrow_y + arrow_size, arrow_color, 1.5)

    def _render_dropdown(self, context: IGraphicsContext):
        visible_options = self._get_visible_options()
        if not self._options:
            return

        abs_x, abs_y = self.get_absolute_position()
        dropdown_y = abs_y + self.effective_height
        filter_h = self.effective_item_height if self._filterable else 0
        visible = min(len(visible_options), self.max_visible_items)
        no_results = self._filterable and self._filter_text and len(visible_options) == 0
        if no_results:
            visible = 1
        dropdown_height = filter_h + visible * self.effective_item_height

        dropdown_rect = Rect(abs_x, dropdown_y, self.width, dropdown_height)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)

        context.draw_rectangle(
            dropdown_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        if self._filterable and self._filter_input:
            self._filter_input.x = abs_x
            self._filter_input.y = dropdown_y
            self._filter_input.width = self.width
            self._filter_input.height = filter_h
            self._filter_input.render(context)

        font = Font(size=self.effective_font_size, weight=400)
        padding_x = 10

        for i, opt in enumerate(visible_options):
            if i >= visible:
                break

            item_y = dropdown_y + filter_h + i * self.effective_item_height
            item_rect = Rect(abs_x + 1, item_y, self.width - 2, self.effective_item_height)

            is_selected = (opt.value == self._value)
            is_hovered = (i == self._hovered_index)

            if is_selected:
                fill_rgb = DesignTokens.colors.to_rgb(self._color)
                fill_rgb = tuple(max(0, min(255, int(c * 0.1 + 245))) for c in fill_rgb)
                context.draw_rectangle(
                    item_rect,
                    fill_color=Color.from_tuple(fill_rgb),
                    border_color=None,
                )
            elif is_hovered and not opt.disabled:
                hover_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
                context.draw_rectangle(
                    item_rect,
                    fill_color=Color.from_tuple(hover_rgb),
                    border_color=None,
                )

            if opt.disabled:
                text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
            elif is_selected:
                text_rgb = DesignTokens.colors.to_rgb(self._color)
            else:
                text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)

            text_color = Color.from_tuple(text_rgb)
            text_rect = Rect(abs_x + padding_x, item_y + (self.effective_item_height - self.effective_font_size) / 2,
                             self.width - padding_x * 2, self.effective_font_size)
            context.draw_text(opt.label, text_rect, font, text_color)

            if is_selected:
                check_x = abs_x + self.width - 22
                check_y = item_y + self.effective_item_height / 2
                s = 4
                check_color = Color.from_tuple(DesignTokens.colors.to_rgb(self._color))
                context.draw_line(check_x - s, check_y, check_x - s * 0.3, check_y + s * 0.8, check_color, 1.5)
                context.draw_line(check_x - s * 0.3, check_y + s * 0.8, check_x + s, check_y - s * 0.7, check_color, 1.5)

        if self._filterable and self._filter_text and len(visible_options) == 0:
            no_result_y = dropdown_y + filter_h
            no_result_text = "无匹配结果"
            no_result_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
            no_result_rect = Rect(abs_x + 10, no_result_y + (self.effective_item_height - self.effective_font_size) / 2,
                                  self.width - 20, self.effective_font_size)
            context.draw_text(no_result_text, no_result_rect, font, Color.from_tuple(no_result_rgb))

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        if self._dropdown_open:
            filter_h = self.effective_item_height if self._filterable else 0
            visible_options = self._get_visible_options()
            visible = min(len(visible_options), self.max_visible_items)
            if self._filterable and self._filter_text and len(visible_options) == 0:
                visible = 1
            h = self.effective_height + filter_h + visible * self.effective_item_height
        else:
            h = self.effective_height
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + h)

    def on_blur(self):
        if self._dropdown_open:
            self._close_dropdown()
            self.request_repaint()
