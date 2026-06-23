"""
Pagination 分页器组件
用于数据分页导航
"""

import math
from typing import Optional, Callable, List, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..display.icons import Left, Right


class Pagination(Component):
    """
    分页器组件

    特性：
    - 支持页码导航
    - 支持上一页/下一页
    - 支持总条数显示
    - 支持每页条数选择
    - 支持页码省略

    用法：
        Pagination(total=100, page_size=10, on_change=lambda p: print(p))

    """

    DEFAULT_BTN_SIZE = 28
    DEFAULT_GAP = 4
    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_SM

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
    def pager_count(self) -> int:
        return self._pager_count

    @pager_count.setter
    def pager_count(self, value: int):
        self._pager_count = value
        self.request_layout()

    @property
    def btn_size(self) -> int:
        return self._btn_size

    @btn_size.setter
    def btn_size(self, value: int):
        self._btn_size = value
        self.request_layout()

    @property
    def gap(self) -> int:
        return self._gap

    @gap.setter
    def gap(self, value: int):
        self._gap = value
        self.request_layout()

    @property
    def font_size(self) -> int:
        return self._font_size

    @font_size.setter
    def font_size(self, value: int):
        self._font_size = value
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
        btn_size: int = DEFAULT_BTN_SIZE,
        gap: int = DEFAULT_GAP,
        font_size: int = DEFAULT_FONT_SIZE,
        **kwargs,
    ):
        """
        Args:
            total: 数据总条数
            page_size: 每页显示条数
            current: 当前页码
            on_change: 页码变化时的回调，接收当前页码
            show_total: 是否显示总条数文本
            pager_count: 显示的页码按钮数量（含省略号）
            btn_size: 页码按钮尺寸
            gap: 按钮之间的间距
            font_size: 字体大小
            **kwargs: 基类 Component 参数（如 key, id, on_click 等）
        """
        self._hovered_pager = -1
        self._on_change = on_change

        super().__init__(**kwargs)

        self.total = total
        self.page_size = page_size
        self.current = max(1, min(current, self._total_pages))
        self.show_total = show_total
        self.pager_count = pager_count
        self.btn_size = btn_size
        self.gap = gap
        self.font_size = font_size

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
            pagers.append("prev_ellipsis")
        pagers.extend(range(start, end + 1))
        if end < total_pages - 1:
            pagers.append("next_ellipsis")
        if total_pages > 1:
            pagers.append(total_pages)
        return pagers

    def _get_pager_rects(self) -> List[Tuple]:
        """返回按钮的本地坐标矩形列表（相对于组件左上角）"""
        pagers = self._get_pagers()
        btn_size = self._btn_size
        gap = self._gap
        x = 0.0
        y = 0.0

        rects = []
        prev_w = btn_size
        rects.append(("prev", x, y, prev_w, btn_size))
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
        rects.append(("next", x, y, next_w, btn_size))

        return rects

    def _get_total_width(self) -> float:
        btn_size = self._btn_size
        gap = self._gap
        pagers = self._get_pagers()
        total_text_w = self._get_offset_x()

        pager_w = (len(pagers) + 2) * btn_size + (len(pagers) + 1) * gap
        return total_text_w + pager_w

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y
        offset_x = self._get_offset_x()
        rects = self._get_pager_rects()
        found = -1
        for i, (key, rx, ry, rw, rh) in enumerate(rects):
            if offset_x + rx <= local_x < offset_x + rx + rw and ry <= local_y < ry + rh:
                if key == "prev" and self._current > 1:
                    found = i
                elif key == "next" and self._current < self._total_pages:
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
        if not hasattr(event, "mouse") or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y
        offset_x = self._get_offset_x()
        rects = self._get_pager_rects()
        for key, rx, ry, rw, rh in rects:
            if offset_x + rx <= local_x < offset_x + rx + rw and ry <= local_y < ry + rh:
                new_page = self._current
                if key == "prev":
                    new_page = self._current - 1
                elif key == "next":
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
        return (self._get_total_width(), self._btn_size)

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
        font = Font(size=self._font_size, weight=400)
        text_rgb = Color.from_hex(DesignTokens.colors.text_regular).to_rgb()
        text = f"共 {self._total} 条"
        tw = self._measure_text_width(text, self._font_size)
        text_rect = Rect(self.x, self.y + 4, tw, self._font_size)
        context.draw_text(text, text_rect, font, Color.from_tuple(text_rgb))

    def _measure_text(self, text: str, font_size: int, font_weight: int = 400) -> Tuple[float, float]:
        """使用平台渲染器精确测量文本宽高，返回 (width, height)"""
        window = self.get_root_window()
        if window and hasattr(window, "renderer") and window.hwnd:
            try:
                font = Font(size=font_size, weight=font_weight)
                measured_width, measured_height = window.renderer.measure_text(text, font)
                return (measured_width, measured_height)
            except Exception:
                pass
        chinese_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
        other_chars = len(text) - chinese_chars
        width = int(chinese_chars * font_size + other_chars * (font_size * 0.6))
        return (width, font_size)

    def _measure_text_width(self, text: str, font_size: int) -> float:
        """使用平台渲染器精确测量文本宽度"""
        w, _ = self._measure_text(text, font_size)
        return w

    def _get_offset_x(self) -> float:
        """获取总条数文本区域的宽度偏移"""
        if not self._show_total:
            return 0.0
        return self._measure_text_width(f"共 {self._total} 条", self._font_size) + 16

    def _render_pagers(self, context: IGraphicsContext):
        rects = self._get_pager_rects()
        offset_x = self._get_offset_x()
        abs_x = self.x
        abs_y = self.y

        font = Font(size=self._font_size, weight=400)
        active_font = Font(size=self._font_size, weight=700)

        for i, (key, rx, ry, rw, rh) in enumerate(rects):
            rx_abs = abs_x + offset_x + rx
            ry_abs = abs_y + ry
            is_active = isinstance(key, int) and key == self._current
            is_hovered = i == self._hovered_pager
            is_disabled = (key == "prev" and self._current <= 1) or (
                key == "next" and self._current >= self._total_pages
            )

            if is_active:
                bg_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
                bg_color = Color.from_tuple(bg_rgb)
                text_color = Color.from_hex(DesignTokens.colors.white)
                btn_font = active_font
            elif is_hovered and not is_disabled:
                bg_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
                bg_color = Color.from_rgba(bg_rgb[0], bg_rgb[1], bg_rgb[2], 60)
                border_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
                text_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
                text_color = Color.from_tuple(text_rgb)
                btn_font = font
            elif is_disabled:
                bg_color = Color.from_rgba(0, 0, 0, 0)
                text_rgb = Color.from_hex(DesignTokens.colors.text_secondary).to_rgb()
                text_color = Color.from_tuple(text_rgb)
                btn_font = font
            else:
                bg_color = Color.from_rgba(0, 0, 0, 0)
                text_rgb = Color.from_hex(DesignTokens.colors.text_primary).to_rgb()
                text_color = Color.from_tuple(text_rgb)
                btn_font = font

            btn_rect = Rect(rx_abs, ry_abs, rw, rh)

            # 边框颜色：active 优先（无边框），hover 用主色边框，其余用浅色边框
            if is_active:
                border_color = None
                border_width = 1
            elif is_hovered and not is_disabled:
                border_color = Color.from_tuple(border_rgb)
                border_width = 1
            else:
                border_rgb_def = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()
                border_color = Color.from_tuple(border_rgb_def)
                border_width = 1

            context.draw_rectangle(
                btn_rect,
                fill_color=bg_color,
                border_color=border_color,
                border_width=border_width,
                radius=4,
            )

            if key == "prev" or key == "next":
                arrow_s = 12
                arrow_x = offset_x + rx + (rw - arrow_s) / 2
                arrow_y = ry + (rh - arrow_s) / 2
                icon_color = (
                    DesignTokens.colors.bg_white
                    if is_active
                    else (
                        DesignTokens.colors.primary
                        if is_hovered and not is_disabled
                        else (DesignTokens.colors.text_secondary if is_disabled else DesignTokens.colors.text_primary)
                    )
                )
                if key == "prev":
                    icon = Left(size=arrow_s, color=icon_color)
                else:
                    icon = Right(size=arrow_s, color=icon_color)
                icon.parent = self
                icon.layout(BoxConstraints.tight(arrow_s, arrow_s))
                icon.set_bounds_internal(arrow_x, arrow_y, arrow_s, arrow_s)
                icon.update_absolute_position()
                icon.render(context)
            else:
                if isinstance(key, str):
                    label = "..."
                else:
                    label = str(key)

                tw, th = self._measure_text(label, self._font_size)
                text_rect = Rect(rx_abs + (rw - tw) / 2, ry_abs + (rh - th) / 2, tw, th)
                context.draw_text(label, text_rect, btn_font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
