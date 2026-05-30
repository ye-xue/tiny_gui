"""
Tabs 选项卡组件
支持多个标签页切换
"""

from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentSize


class TabItem:
    """选项卡项"""

    def __init__(self, label: str, child: Component = None, disabled: bool = False):
        self.label = label
        self.child = child
        self.disabled = disabled


class Tabs(Component):
    """
    选项卡组件

    特性：
    - 支持多个标签页
    - 支持禁用标签
    - 支持自定义激活颜色
    - 底部指示条动画
    - 内容区域自动切换

    用法：
        tabs = Tabs(
            items=[
                TabItem("首页", child=Text(text="首页内容")),
                TabItem("设置", child=Text(text="设置内容")),
                TabItem("关于", child=Text(text="关于内容")),
            ]
        )
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'tab_height': 32,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
            'indicator_height': 2,
        },
        ComponentSize.DEFAULT: {
            'tab_height': 40,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
            'indicator_height': 3,
        },
        ComponentSize.LARGE: {
            'tab_height': 48,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
            'indicator_height': 3,
        }
    }

    @property
    def active_index(self) -> int:
        return self._active_index

    @active_index.setter
    def active_index(self, idx: int):
        if 0 <= idx < len(self._items) and not self._items[idx].disabled:
            self._active_index = idx
            self.request_repaint()

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, val: ComponentSize):
        self._size = self.convert_enum(val, ComponentSize)

    @property
    def items(self) -> List[TabItem]:
        return self._items

    @items.setter
    def items(self, value: List[TabItem]):
        self._items = value
        self.request_layout()

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, value: str):
        self._color = value
        self.request_repaint()

    @property
    def tab_height(self) -> Optional[int]:
        return self._tab_height

    @tab_height.setter
    def tab_height(self, value: Optional[int]):
        self._tab_height = value
        self.request_layout()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self.request_repaint()

    @property
    def indicator_height(self) -> Optional[int]:
        return self._indicator_height

    @indicator_height.setter
    def indicator_height(self, value: Optional[int]):
        self._indicator_height = value
        self.request_repaint()

    def __init__(
        self,
        items: List[TabItem] = None,
        active_index: int = 0,
        on_change: Callable[[int], None] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        color: str = DesignTokens.colors.primary,
        tab_height: int = None,
        font_size: int = None,
        indicator_height: int = None,
        **kwargs
    ):
        self._hovered_index = -1
        self._on_change = on_change

        super().__init__(**kwargs)

        self.items = items or []
        self.active_index = active_index
        self.size = size
        self.color = color
        self.tab_height = tab_height
        self.font_size = font_size
        self.indicator_height = indicator_height

        for item in self._items:
            if item.child:
                item.child.parent = self

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)

    @property
    def effective_tab_height(self) -> int:
        if self._tab_height is not None:
            return self._tab_height
        return self._SIZE_CONFIG[self._size]['tab_height']

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    @property
    def effective_indicator_height(self) -> int:
        if self._indicator_height is not None:
            return self._indicator_height
        return self._SIZE_CONFIG[self._size]['indicator_height']

    @property
    def items(self) -> List[TabItem]:
        return self._items

    def _handle_mouse_enter(self, event):
        pass

    def _handle_mouse_leave(self, event):
        if self._hovered_index != -1:
            self._hovered_index = -1
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        if local_y < self.effective_tab_height and self._items:
            tab_width = self.width / len(self._items)
            idx = int(local_x / tab_width)
            if 0 <= idx < len(self._items):
                item = self._items[idx]
                if not item.disabled and idx != self._active_index:
                    self._active_index = idx
                    if self._on_change:
                        self._on_change(idx)
                    self.request_layout()

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        if local_y < self.effective_tab_height and self._items:
            tab_width = self.width / len(self._items)
            idx = int(local_x / tab_width)
            if 0 <= idx < len(self._items):
                if not self._items[idx].disabled:
                    self.set_cursor(CursorType.HAND)
                else:
                    self.set_cursor(CursorType.ARROW)
                if self._hovered_index != idx:
                    self._hovered_index = idx
                    self.request_repaint()
        else:
            if self._hovered_index != -1:
                self._hovered_index = -1
                self.set_cursor(CursorType.ARROW)
                self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (300, self.effective_tab_height + 100)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = max(constraints.min_width, min(300, constraints.max_width))

        content_height = 0
        if self._items and 0 <= self._active_index < len(self._items):
            active_child = self._items[self._active_index].child
            if active_child:
                content_constraints = BoxConstraints(
                    min_width=0,
                    max_width=self.width,
                    min_height=0,
                    max_height=constraints.max_height - self.effective_tab_height,
                )
                child_w, child_h = active_child.layout(content_constraints)
                active_child.set_bounds_internal(0, self.effective_tab_height, child_w, child_h)
                content_height = child_h

        self.height = self.effective_tab_height + max(content_height, 50)
        if constraints.max_height != float('inf'):
            self.height = min(self.height, constraints.max_height)
        if constraints.min_height > self.height:
            self.height = constraints.min_height

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._render_tab_bar(context)
        self._render_content(context)

    def _render_tab_bar(self, context: IGraphicsContext):
        if not self._items:
            return

        tab_bar_rect = Rect(self.x, self.y, self.width, self.effective_tab_height)
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
        context.draw_rectangle(
            tab_bar_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=None,
        )

        tab_width = self.width / len(self._items)
        font = Font(size=self.effective_font_size, weight=400)

        for i, item in enumerate(self._items):
            tab_x = self.x + i * tab_width
            tab_rect = Rect(tab_x, self.y, tab_width, self.effective_tab_height)

            is_active = (i == self._active_index)
            is_hovered = (i == self._hovered_index)

            if is_active:
                text_color_hex = self._color
                font = Font(size=self.effective_font_size, weight=700)
            elif item.disabled:
                text_color_hex = DesignTokens.colors.text_secondary
                font = Font(size=self.effective_font_size, weight=400)
            elif is_hovered:
                text_color_hex = DesignTokens.colors.text_regular
                font = Font(size=self.effective_font_size, weight=400)
            else:
                text_color_hex = DesignTokens.colors.text_regular
                font = Font(size=self.effective_font_size, weight=400)

            text_rgb = DesignTokens.colors.to_rgb(text_color_hex)
            text_color = Color.from_tuple(text_rgb)

            tw, th = context.measure_text(item.label, font) if hasattr(context, 'measure_text') else (len(item.label) * self.effective_font_size * 0.6, self.effective_font_size)
            text_x = tab_x + (tab_width - tw) / 2
            text_y = self.y + (self.effective_tab_height - th) / 2
            text_rect = Rect(text_x, text_y, tw, th)
            context.draw_text(item.label, text_rect, font, text_color)

        if 0 <= self._active_index < len(self._items):
            indicator_x = self.x + self._active_index * tab_width
            indicator_y = self.y + self.effective_tab_height - self.effective_indicator_height
            indicator_rgb = DesignTokens.colors.to_rgb(self._color)
            indicator_rect = Rect(indicator_x, indicator_y, tab_width, self.effective_indicator_height)
            context.draw_rectangle(
                indicator_rect,
                fill_color=Color.from_tuple(indicator_rgb),
                border_color=None,
                radius=self.effective_indicator_height,
            )

        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        context.draw_line(self.x, self.y + self.effective_tab_height, self.x + self.width, self.y + self.effective_tab_height,
                          Color.from_tuple(border_rgb), 1)

    def _render_content(self, context: IGraphicsContext):
        if not self._items or not (0 <= self._active_index < len(self._items)):
            return

        active_child = self._items[self._active_index].child
        if active_child and active_child.visible:
            orig_x, orig_y = active_child.x, active_child.y
            active_child.x = self.x + orig_x
            active_child.y = self.y + orig_y
            active_child.render(context)
            active_child.x, active_child.y = orig_x, orig_y

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
