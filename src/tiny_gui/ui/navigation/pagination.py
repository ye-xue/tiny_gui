"""
Pagination 分页器组件
用于数据分页导航
"""

import math
from typing import Optional, Callable, List, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentSize


class Pagination(Component):
    """
    分页器组件

    特性：
    - 支持页码导航
    - 支持上一页/下一页
    - 支持总条数显示
    - 支持每页条数选择
    - 支持页码省略
    - 支持多种尺寸

    用法：
        Pagination(total=100, page_size=10, on_change=lambda p: print(p))
    """

    @property
    def current(self) -> int:
        return self._current

    @current.setter
    def current(self, value: int):
        self._current = max(1, min(value, self._total_pages))
        self.request_repaint()

    @property
    def total(self) -> int:
        return self._total

    @total.setter
    def total(self, value: int):
        self._total = max(0, value)
        self.request_layout()

    @property
    def page_size(self) -> int:
        return self._page_size

    @page_size.setter
    def page_size(self, value: int):
        self._page_size = max(1, value)
        self.request_layout()

    @property
    def show_total(self) -> bool:
        return self._show_total

    @show_total.setter
    def show_total(self, value: bool):
        self._show_total = value
        self.request_repaint()

    @property
    def _total_pages(self) -> int:
        if self._total <= 0:
            return 1
        return math.ceil(self._total / self._page_size)

    def __init__(
        self,
        total: int = 0,
        page_size: int = 10,
        current: int = 1,
        on_change: Callable[[int], None] = None,
        show_total: bool = True,
        pager_count: int = 7,
        **kwargs
    ):
        self._hovered_pager = -1
        self._on_change = on_change
        self._show_total = show_total
        self._pager_count = pager_count

        super().__init__(**kwargs)

        self.init_props(total=total, page_size=page_size)
        self.current = max(1, min(current, self._total_pages))

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _get_pagers(self) -> List:
        total_pages = self._total_pages
        pager_count = self._pager_count
        current = self._current

        if total_pages <= pager_count:
            return list(range(1, total_pages + 1))

        half = pager_count // 2
        start = max(2, current - half + 1)
        end = min(total_pages - 1, start + pager_count - 3)
        start = max(2, end - pager_count + 3)

        pagers = [1]
        if start > 2:
            pagers.append('prev_ellipsis')
        pagers.extend(range(start, end + 1))
        if end < total_pages - 1:
            pagers.append('next_ellipsis')
        if total_pages > 1:
            pagers.append(total_pages)
        return pagers

    def _get_pager_rects(self) -> List[Tuple]:
        pagers = self._get_pagers()
        btn_size = 28
        gap = 4
        x = self.x
        y = self.y

        rects = []
        prev_w = btn_size
        rects.append(('prev', x, y, prev_w, btn_size))
        x += prev_w + gap

        for p in pagers:
            if isinstance(p, str):
                w = btn_size
                rects.append((p, x, y, w, btn_size))
            else:
                w = btn_size
                rects.append((p, x, y, w, btn_size))
            x += w + gap

        next_w = btn_size
        rects.append(('next', x, y, next_w, btn_size))

        return rects

    def _get_total_width(self) -> float:
        btn_size = 28
        gap = 4
        pagers = self._get_pagers()
        total_text_w = 0
        if self._show_total:
            total_text_w = len(f"共 {self._total} 条") * 7 + 16

        pager_w = (len(pagers) + 2) * btn_size + (len(pagers) + 1) * gap
        return total_text_w + pager_w

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y
        rects = self._get_pager_rects()
        found = -1
        for i, (key, rx, ry, rw, rh) in enumerate(rects):
            if rx <= local_x < rx + rw and ry <= local_y < ry + rh:
                if key == 'prev' and self._current > 1:
                    found = i
                elif key == 'next' and self._current < self._total_pages:
                    found = i
                elif isinstance(key, int) and key != self._current:
                    found = i
                break
        if found != self._hovered_pager:
            self._hovered_pager = found
            self.set_cursor(CursorType.HAND if found >= 0 else CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_pager != -1:
            self._hovered_pager = -1
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y
        rects = self._get_pager_rects()
        for key, rx, ry, rw, rh in rects:
            if rx <= local_x < rx + rw and ry <= local_y < ry + rh:
                new_page = self._current
                if key == 'prev':
                    new_page = self._current - 1
                elif key == 'next':
                    new_page = self._current + 1
                elif isinstance(key, int):
                    new_page = key
                if new_page != self._current and 1 <= new_page <= self._total_pages:
                    self._current = new_page
                    if self._on_change:
                        self._on_change(new_page)
                    self.request_repaint()
                break

    def get_preferred_size(self) -> Tuple[float, float]:
        return (self._get_total_width(), 28)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._show_total:
            self._render_total(context)
        self._render_pagers(context)

    def _render_total(self, context: IGraphicsContext):
        font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        text = f"共 {self._total} 条"
        text_rect = Rect(self.x, self.y + 4, len(text) * 7, DesignTokens.typography.FONT_SIZE_SM)
        context.draw_text(text, text_rect, font, Color.from_tuple(text_rgb))

    def _render_pagers(self, context: IGraphicsContext):
        rects = self._get_pager_rects()
        offset_x = 0
        if self._show_total:
            offset_x = len(f"共 {self._total} 条") * 7 + 16

        btn_size = 28
        font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
        active_font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=700)

        for i, (key, rx, ry, rw, rh) in enumerate(rects):
            rx += offset_x
            ry = self.y
            is_active = isinstance(key, int) and key == self._current
            is_hovered = i == self._hovered_pager
            is_disabled = (key == 'prev' and self._current <= 1) or (key == 'next' and self._current >= self._total_pages)

            if is_active:
                bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
                bg_color = Color.from_tuple(bg_rgb)
                text_color = Color.from_rgb(255, 255, 255)
                btn_font = active_font
            elif is_hovered and not is_disabled:
                bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
                bg_color = Color.from_rgba(bg_rgb[0], bg_rgb[1], bg_rgb[2], 30)
                text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
                text_color = Color.from_tuple(text_rgb)
                btn_font = font
            elif is_disabled:
                bg_color = Color.from_rgba(0, 0, 0, 0)
                text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
                text_color = Color.from_tuple(text_rgb)
                btn_font = font
            else:
                bg_color = Color.from_rgba(0, 0, 0, 0)
                text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
                text_color = Color.from_tuple(text_rgb)
                btn_font = font

            btn_rect = Rect(rx, ry, rw, rh)
            border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            context.draw_rectangle(
                btn_rect,
                fill_color=bg_color,
                border_color=Color.from_tuple(border_rgb) if not is_active else None,
                border_width=1,
                radius=4,
            )

            if key == 'prev':
                label = "<"
            elif key == 'next':
                label = ">"
            elif isinstance(key, str):
                label = "..."
            else:
                label = str(key)

            tw = len(label) * 7
            text_rect = Rect(rx + (rw - tw) / 2, ry + (rh - DesignTokens.typography.FONT_SIZE_SM) / 2,
                             tw, DesignTokens.typography.FONT_SIZE_SM)
            context.draw_text(label, text_rect, btn_font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
