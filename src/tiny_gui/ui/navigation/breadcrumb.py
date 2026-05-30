"""
Breadcrumb 面包屑导航组件
显示当前页面的路径层级
"""

from typing import Optional, Callable, List, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens


class BreadcrumbItem:
    """面包屑项"""

    def __init__(self, text: str, path: str = None):
        self.text = text
        self.path = path


class Breadcrumb(Component):
    """
    面包屑导航组件

    特性：
    - 支持自定义分隔符
    - 支持点击导航
    - 支持自定义项目

    用法：
        Breadcrumb(items=[
            BreadcrumbItem("首页", "/home"),
            BreadcrumbItem("用户管理", "/users"),
            BreadcrumbItem("用户详情"),
        ])
    """

    @property
    def items(self) -> List['BreadcrumbItem']:
        return self._items

    @items.setter
    def items(self, value):
        self._items = value or []
        self.request_layout()

    @property
    def separator(self) -> str:
        return self._separator

    @separator.setter
    def separator(self, value: str):
        self._separator = value
        self.request_repaint()

    def __init__(
        self,
        items: List[BreadcrumbItem] = None,
        separator: str = "/",
        on_navigate: Callable[[str], None] = None,
        **kwargs
    ):
        self._hovered_index = -1
        self._on_navigate = on_navigate

        super().__init__(**kwargs)

        self.items = items
        self.separator = separator

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _get_item_rects(self) -> List[Tuple]:
        font_size = DesignTokens.typography.FONT_SIZE_BASE
        gap = 8
        x = self._absolute_x
        y = self._absolute_y
        rects = []

        for i, item in enumerate(self._items):
            char_count = len(item.text)
            chinese_chars = sum(1 for c in item.text if '\u4e00' <= c <= '\u9fff')
            other_chars = char_count - chinese_chars
            text_w = chinese_chars * font_size + other_chars * (font_size * 0.6)
            rects.append((i, x, y, text_w, font_size + 4))
            x += text_w

            if i < len(self._items) - 1:
                sep_w = len(self._separator) * font_size * 0.6 + gap * 2
                x += sep_w

        return rects

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y
        rects = self._get_item_rects()
        found = -1
        for i, rx, ry, rw, rh in rects:
            if rx <= local_x < rx + rw and ry <= local_y < ry + rh:
                if i < len(self._items) - 1 and self._items[i].path:
                    found = i
                break
        if found != self._hovered_index:
            self._hovered_index = found
            self.set_cursor(CursorType.HAND if found >= 0 else CursorType.ARROW)
            self.request_repaint()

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
        rects = self._get_item_rects()
        for i, rx, ry, rw, rh in rects:
            if rx <= local_x < rx + rw and ry <= local_y < ry + rh:
                if i < len(self._items) - 1 and self._items[i].path and self._on_navigate:
                    self._on_navigate(self._items[i].path)
                break

    def get_preferred_size(self) -> Tuple[float, float]:
        font_size = DesignTokens.typography.FONT_SIZE_BASE
        gap = 8
        total_w = 0
        for i, item in enumerate(self._items):
            char_count = len(item.text)
            chinese_chars = sum(1 for c in item.text if '\u4e00' <= c <= '\u9fff')
            other_chars = char_count - chinese_chars
            total_w += chinese_chars * font_size + other_chars * (font_size * 0.6)
            if i < len(self._items) - 1:
                total_w += len(self._separator) * font_size * 0.6 + gap * 2
        return (total_w, font_size + 4)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        font_size = DesignTokens.typography.FONT_SIZE_BASE
        font = Font(size=font_size, weight=400)
        sep_font = Font(size=font_size, weight=400)
        gap = 8

        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        regular_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        sep_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)

        x = self._absolute_x
        y = self._absolute_y + 2

        for i, item in enumerate(self._items):
            is_last = (i == len(self._items) - 1)
            is_hovered = (i == self._hovered_index)

            if is_last:
                text_color = Color.from_tuple(regular_rgb)
            elif is_hovered:
                text_color = Color.from_tuple(primary_rgb)
            else:
                text_color = Color.from_tuple(primary_rgb)

            char_count = len(item.text)
            chinese_chars = sum(1 for c in item.text if '\u4e00' <= c <= '\u9fff')
            other_chars = char_count - chinese_chars
            text_w = chinese_chars * font_size + other_chars * (font_size * 0.6)

            text_rect = Rect(x, y, text_w, font_size)
            context.draw_text(item.text, text_rect, font, text_color)
            x += text_w

            if not is_last:
                sep_w = len(self._separator) * font_size * 0.6
                sep_rect = Rect(x + gap, y, sep_w, font_size)
                context.draw_text(self._separator, sep_rect, sep_font, Color.from_tuple(sep_rgb))
                x += sep_w + gap * 2

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
