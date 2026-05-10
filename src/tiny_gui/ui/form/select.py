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
from ..enums import ComponentSize, SelectSize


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

    特性：
    - 支持单选
    - 支持禁用选项
    - 支持占位文本
    - 支持自定义选项渲染
    - 下拉面板使用 Z-index 层叠
    - 点击外部关闭下拉面板

    用法：
        select = Select(
            options=[
                SelectOption("选项A", "a"),
                SelectOption("选项B", "b"),
                SelectOption("选项C", "c"),
            ],
            on_change=lambda v: print(f"选中: {v}")
        )

        # 也可以用简单列表
        select = Select(
            options=["苹果", "香蕉", "橘子"],
            on_change=lambda v: print(f"选中: {v}")
        )
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'height': 28,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
            'item_height': 28,
            'max_visible_items': 6,
        },
        ComponentSize.DEFAULT: {
            'height': 36,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
            'item_height': 34,
            'max_visible_items': 6,
        },
        ComponentSize.LARGE: {
            'height': 44,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
            'item_height': 40,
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
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, val: bool):
        self._enabled = val

    @property
    def dropdown_open(self) -> bool:
        return self._dropdown_open

    @property
    def options(self) -> List[SelectOption]:
        return self._options

    @options.setter
    def options(self, val):
        self._options = self._normalize_options(val)
        self.request_layout()

    def __init__(
        self,
        options: List[Union[SelectOption, str, tuple]] = None,
        value: Any = None,
        placeholder: str = "请选择",
        on_change: Callable[[Any], None] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        enabled: bool = True,
        color: str = None,
        **kwargs
    ):
        self._hovered = False
        self._pressed = False
        self._dropdown_open = False
        self._hovered_index = -1

        super().__init__(**kwargs)

        self._options = self._normalize_options(options or [])
        self._value = value
        self._placeholder = placeholder
        self._on_change = on_change
        self._size = self.convert_enum(size, ComponentSize)
        self._enabled = enabled
        self._color = color or DesignTokens.colors.primary

        self._selected_label = ""
        if value is not None:
            for opt in self._options:
                if opt.value == value:
                    self._selected_label = opt.label
                    break

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.KEY_DOWN, self._handle_key_down)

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
    def select_height(self) -> int:
        return self._SIZE_CONFIG[self._size]['height']

    @property
    def font_size(self) -> int:
        return self._SIZE_CONFIG[self._size]['font_size']

    @property
    def item_height(self) -> int:
        return self._SIZE_CONFIG[self._size]['item_height']

    @property
    def max_visible_items(self) -> int:
        return self._SIZE_CONFIG[self._size]['max_visible_items']

    def _handle_mouse_enter(self, event):
        if self._enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        self._hovered_index = -1
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if not self._enabled:
            return

        if not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        if self._dropdown_open:
            dropdown_y = self.select_height
            if local_y >= dropdown_y:
                item_idx = int((local_y - dropdown_y) / self.item_height)
                if 0 <= item_idx < len(self._options):
                    opt = self._options[item_idx]
                    if not opt.disabled:
                        self._select_option(opt)
                else:
                    self._close_dropdown()
            else:
                self._close_dropdown()
        else:
            if 0 <= local_y < self.select_height:
                self._open_dropdown()

        self._pressed = True
        self.request_repaint()

    def _handle_mouse_up(self, event):
        self._pressed = False
        self.request_repaint()

    def _handle_mouse_move(self, event):
        if not self._dropdown_open or not self._enabled:
            return
        if not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y

        dropdown_y = self.select_height
        if local_y >= dropdown_y:
            item_idx = int((local_y - dropdown_y) / self.item_height)
            if 0 <= item_idx < len(self._options):
                if self._hovered_index != item_idx:
                    self._hovered_index = item_idx
                    self.request_repaint()

    def _handle_key_down(self, event):
        if not self._enabled:
            return

        if hasattr(event, 'key_data') and event.key_data:
            key = event.key_data.key if hasattr(event.key_data, 'key') else None
            if key in ('Escape', 'Esc'):
                if self._dropdown_open:
                    self._close_dropdown()
                    self.request_repaint()
            elif key in ('ArrowDown', 'Down'):
                if not self._dropdown_open:
                    self._open_dropdown()
                else:
                    self._hovered_index = min(self._hovered_index + 1, len(self._options) - 1)
                    self.request_repaint()
            elif key in ('ArrowUp', 'Up'):
                if self._dropdown_open:
                    self._hovered_index = max(self._hovered_index - 1, 0)
                    self.request_repaint()
            elif key in ('Enter', 'Return'):
                if self._dropdown_open and 0 <= self._hovered_index < len(self._options):
                    opt = self._options[self._hovered_index]
                    if not opt.disabled:
                        self._select_option(opt)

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
        window = self.get_root_window()
        if window and hasattr(window, 'focus_manager'):
            window.focus_manager.request_focus(self)

    def _close_dropdown(self):
        self._dropdown_open = False
        self._hovered_index = -1

    def _handle_global_click(self, event):
        if not self._dropdown_open:
            return
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        dropdown_height = self.select_height + len(self._options) * self.item_height
        mx, my = event.mouse.x, event.mouse.y
        if not (abs_x <= mx < abs_x + self.width and abs_y <= my < abs_y + dropdown_height):
            self._close_dropdown()
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        h = self.select_height
        if self._dropdown_open:
            visible = min(len(self._options), self.max_visible_items)
            h += visible * self.item_height
        return (160, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._render_trigger(context)
        if self._dropdown_open:
            self._render_dropdown(context)

    def _render_trigger(self, context: IGraphicsContext):
        h = self.select_height
        trigger_rect = Rect(self.x, self.y, self.width, h)

        if not self._enabled:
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

        font = Font(size=self.font_size, weight=400)
        padding_x = 10

        if self._selected_label:
            display_text = self._selected_label
            text_color = Color.from_tuple(text_rgb)
        else:
            display_text = self._placeholder
            placeholder_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
            text_color = Color.from_tuple(placeholder_rgb)

        text_rect = Rect(self.x + padding_x, self.y + (h - self.font_size) / 2,
                         self.width - padding_x * 2 - 20, self.font_size)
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
        if not self._options:
            return

        dropdown_y = self.y + self.select_height
        visible = min(len(self._options), self.max_visible_items)
        dropdown_height = visible * self.item_height

        dropdown_rect = Rect(self.x, dropdown_y, self.width, dropdown_height)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)

        context.draw_rectangle(
            dropdown_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        font = Font(size=self.font_size, weight=400)
        padding_x = 10

        for i, opt in enumerate(self._options):
            if i >= visible:
                break

            item_y = dropdown_y + i * self.item_height
            item_rect = Rect(self.x + 1, item_y, self.width - 2, self.item_height)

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
            text_rect = Rect(self.x + padding_x, item_y + (self.item_height - self.font_size) / 2,
                             self.width - padding_x * 2, self.font_size)
            context.draw_text(opt.label, text_rect, font, text_color)

            if is_selected:
                check_x = self.x + self.width - 22
                check_y = item_y + self.item_height / 2
                s = 4
                check_color = Color.from_tuple(DesignTokens.colors.to_rgb(self._color))
                context.draw_line(check_x - s, check_y, check_x - s * 0.3, check_y + s * 0.8, check_color, 1.5)
                context.draw_line(check_x - s * 0.3, check_y + s * 0.8, check_x + s, check_y - s * 0.7, check_color, 1.5)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self._enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        test_height = self.height
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + test_height)

    def on_blur(self):
        if self._dropdown_open:
            self._close_dropdown()
            self.request_repaint()
