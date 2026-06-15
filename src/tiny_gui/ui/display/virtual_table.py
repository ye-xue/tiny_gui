"""
VirtualTable 虚拟滚动数据表格组件
仅渲染可见行，适用于大数据量场景

对外接口参考 VTable 风格：
    VirtualTable(
        columns=[
            Column(key="name", title="姓名", width=120),
            Column(key="age", title="年龄", width=80, align="center"),
        ],
        data=[{"name": "张三", "age": 25}, ...],
    )

或使用 row_count + row_builder 模式：
    VirtualTable(
        columns=[...],
        row_count=10000,
        row_builder=lambda i: {"name": f"用户{i}", "age": 20 + i % 30},
    )
"""

import logging
from typing import Optional, Callable, List, Tuple, Union, Any, Dict
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import TableColumnAlign, SortOrder, ScrollbarMode
from ..display.table import TableColumn

logger = logging.getLogger('tiny_gui')


class VirtualTable(Component):
    """虚拟滚动数据表格组件

    仅渲染可见行，适用于大数据量场景。

    对外接口参考 VTable 风格：
        VirtualTable(
            columns=[
                Column(key="name", title="姓名", width=120),
                Column(key="age", title="年龄", width=80, align="center"),
            ],
            data=[{"name": "张三", "age": 25}, ...],
        )

    或使用 row_count + row_builder 模式（延迟构建数据）：
        VirtualTable(
            columns=[...],
            row_count=10000,
            row_builder=lambda i: {"name": f"用户{i}", "age": 20 + i % 30},
        )
    """

    @property
    def data(self) -> List[Dict]:
        return self._data

    @data.setter
    def data(self, value: List[Dict]):
        self._data = value or []
        self.scroll_offset = 0
        self.request_layout()

    @property
    def row_count(self) -> int:
        return self._row_count

    @row_count.setter
    def row_count(self, value: int):
        self._row_count = value
        self.scroll_offset = 0
        self.request_layout()

    @property
    def row_builder(self) -> Callable:
        return self._row_builder

    @row_builder.setter
    def row_builder(self, value: Callable):
        self._row_builder = value
        self.request_layout()

    @property
    def stripe(self) -> bool:
        return self._stripe

    @stripe.setter
    def stripe(self, value: bool):
        self._stripe = value
        self.request_repaint()

    @property
    def border(self) -> bool:
        return self._border

    @border.setter
    def border(self, value: bool):
        self._border = value
        self.request_repaint()

    @property
    def scrollbar_mode(self) -> ScrollbarMode:
        return self._scrollbar_mode

    @scrollbar_mode.setter
    def scrollbar_mode(self, value: Union[ScrollbarMode, str]):
        self._scrollbar_mode = self.convert_enum(value, ScrollbarMode)
        if self.scrollbar:
            self.scrollbar.mode = self._scrollbar_mode

    @property
    def columns(self) -> List:
        return self._columns

    @columns.setter
    def columns(self, value):
        self._columns = value or []
        self.request_layout()

    @property
    def row_height(self) -> float:
        return self._row_height

    @row_height.setter
    def row_height(self, value: float):
        self._row_height = value
        self.request_layout()

    @property
    def header_height(self) -> float:
        return self._header_height

    @header_height.setter
    def header_height(self, value: float):
        self._header_height = value
        self.request_layout()

    def __init__(
        self,
        columns: List[TableColumn] = None,
        data: List[Dict] = None,
        row_count: int = None,
        row_builder: Callable[[int], Dict] = None,
        stripe: bool = True,
        border: bool = True,
        row_height: float = 40,
        header_height: float = 44,
        on_row_click: Callable[[int, Dict], None] = None,
        on_sort: Callable[[str, str], None] = None,
        scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        **kwargs
    ):
        """
        Args:
            columns: 列定义列表（TableColumn 列表）
            data: 数据行列表（字典列表），与 row_count/row_builder 二选一
            row_count: 数据行总数，与 data 二选一
            row_builder: 行数据构建器，接收索引返回字典
            stripe: 是否显示斑马纹
            border: 是否显示边框
            row_height: 行高
            header_height: 表头高度
            on_row_click: 行点击回调
            on_sort: 排序回调
            scrollbar_mode: 滚动条模式
        """
        self._hovered_row = -1
        self._sort_key = None
        self._sort_order = 'asc'
        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_size = 0

        super().__init__(**kwargs)

        self._scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)
        self.scrollbar = None
        self.columns = columns or []

        # 两种数据模式：data 列表 或 row_count + row_builder
        if data is not None:
            self._data = data
            self._row_count = len(data)
            self._row_builder = None
        elif row_count is not None:
            self._data = []
            self._row_count = row_count
            self._row_builder = row_builder
        else:
            self._data = []
            self._row_count = 0
            self._row_builder = None

        self.stripe = stripe
        self.border = border
        self.row_height = row_height
        self.header_height = header_height
        self._on_row_click = on_row_click
        self._on_sort = on_sort

        if self._scrollbar_mode != ScrollbarMode.NEVER:
            from ..layouts.scrollbar import Scrollbar
            self.scrollbar = Scrollbar(
                orientation='vertical',
                mode=self._scrollbar_mode,
                on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

    def _get_row_data(self, index: int) -> Optional[Dict]:
        """获取指定行的数据"""
        if self._row_builder is not None:
            return self._row_builder(index)
        if 0 <= index < len(self._data):
            return self._data[index]
        return None

    def _get_total_row_count(self) -> int:
        """获取总行数"""
        return self._row_count

    def _get_col_widths(self, available_width: float) -> List[float]:
        widths = []
        remaining = available_width
        unspecified = 0
        for col in self._columns:
            if col.width is not None:
                widths.append(col.width)
                remaining -= col.width
            else:
                widths.append(None)
                unspecified += 1
        if unspecified > 0:
            avg = max(remaining / unspecified, 60)
            widths = [w if w is not None else avg for w in widths]
        return widths

    def _get_visible_row_range(self) -> Tuple[int, int]:
        total = self._get_total_row_count()
        if total == 0:
            return (0, 0)

        body_height = self.height - self._header_height
        if body_height <= 0:
            return (0, 0)

        start_row = int(self.scroll_offset / self._row_height)
        start_row = max(0, start_row - 2)

        visible_count = int(body_height / self._row_height) + 3
        end_row = min(total - 1, start_row + visible_count)

        return (start_row, end_row)

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y

        if local_y < self._header_height:
            if self._hovered_row != -1:
                self._hovered_row = -1
                self.request_repaint()
            return

        row_idx = int((local_y - self._header_height + self.scroll_offset) / self._row_height)
        total = self._get_total_row_count()
        if 0 <= row_idx < total:
            if self._hovered_row != row_idx:
                self._hovered_row = row_idx
                self.set_cursor(CursorType.HAND)
                self.request_repaint()
        else:
            if self._hovered_row != -1:
                self._hovered_row = -1
                self.set_cursor(CursorType.ARROW)
                self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_row != -1:
            self._hovered_row = -1
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y
        local_x = event.mouse.x - abs_x

        if local_y < self._header_height:
            col_widths = self._get_col_widths(self.width)
            cx = 0
            for i, col in enumerate(self._columns):
                if col.sortable and cx <= local_x < cx + col_widths[i]:
                    if self._sort_key == col.key:
                        self._sort_order = 'desc' if self._sort_order == 'asc' else 'asc'
                    else:
                        self._sort_key = col.key
                        self._sort_order = 'asc'
                    if self._on_sort:
                        self._on_sort(col.key, self._sort_order)
                    self.request_repaint()
                    break
                cx += col_widths[i]
            return

        row_idx = int((local_y - self._header_height + self.scroll_offset) / self._row_height)
        row_data = self._get_row_data(row_idx)
        if row_data is not None and self._on_row_click:
            self._on_row_click(row_idx, row_data)

    def _handle_mouse_wheel(self, event):
        if hasattr(event, 'mouse') and event.mouse:
            delta = event.mouse.wheel_delta if hasattr(event.mouse, 'wheel_delta') else 0
            if delta != 0:
                scroll_distance = int(delta / 120 * 40)
                self.scroll_offset -= scroll_distance
                self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

                if self.scrollbar:
                    viewport_size = self.height - self._header_height
                    self.scrollbar.update_scroll_state(
                        self.scroll_offset, self.max_scroll, viewport_size, self._content_size)
                    self.scrollbar.notify_scroll_active()

                self.request_layout()
                self.request_repaint()
                event.stop_propagation()
                return True
        return False

    def _on_scrollbar_scroll(self, offset: int):
        self.scroll_offset = offset
        if self.scrollbar:
            self.scrollbar.notify_scroll_active()
        self.request_layout()
        self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        total = self._get_total_row_count()
        h = self._header_height + total * self._row_height
        w = sum(c.width or 120 for c in self._columns)
        return (max(w, 200), h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()

        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        total = self._get_total_row_count()
        body_height = total * self._row_height
        self._content_size = body_height
        viewport_body_height = self.height - self._header_height
        self.max_scroll = max(0, body_height - viewport_body_height)
        self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(
                self.scroll_offset, self.max_scroll, viewport_body_height, body_height)
            self.scrollbar.set_bounds_internal(
                self.width - scrollbar_width, self._header_height, scrollbar_width, viewport_body_height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        col_widths = self._get_col_widths(self.width)
        self._render_header(context, col_widths)

        context.save_clip()
        context.clip_rect(
            self.x,
            self.y + self._header_height,
            self.width,
            self.height - self._header_height
        )
        self._render_rows(context, col_widths)
        context.restore_clip()

        if self._border:
            self._render_borders(context, col_widths)

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.render(context)

    def _render_header(self, context: IGraphicsContext, col_widths: List[float]):
        header_bg = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
        header_rect = Rect(self.x, self.y, self.width, self._header_height)
        context.draw_rectangle(header_rect, fill_color=Color.from_tuple(header_bg))

        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=700)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        text_color = Color.from_tuple(text_rgb)

        cx = self.x
        for i, col in enumerate(self._columns):
            cell_rect = Rect(cx + 12, self.y + (self._header_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
                             col_widths[i] - 24, DesignTokens.typography.FONT_SIZE_BASE)
            context.draw_text(col.title, cell_rect, font, text_color)

            if col.sortable and self._sort_key == col.key:
                arrow_x = cx + col_widths[i] - 20
                arrow_y = self.y + self._header_height / 2
                arrow_color = Color.from_tuple(text_rgb)
                s = 3
                if self._sort_order == 'asc':
                    context.draw_line(arrow_x - s, arrow_y + s, arrow_x, arrow_y - s, arrow_color, 1.5)
                    context.draw_line(arrow_x, arrow_y - s, arrow_x + s, arrow_y + s, arrow_color, 1.5)
                else:
                    context.draw_line(arrow_x - s, arrow_y - s, arrow_x, arrow_y + s, arrow_color, 1.5)
                    context.draw_line(arrow_x, arrow_y + s, arrow_x + s, arrow_y - s, arrow_color, 1.5)

            cx += col_widths[i]

    def _render_rows(self, context: IGraphicsContext, col_widths: List[float]):
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        text_color = Color.from_tuple(text_rgb)

        start_row, end_row = self._get_visible_row_range()
        total = self._get_total_row_count()

        for row_idx in range(start_row, end_row + 1):
            if row_idx >= total:
                break
            row_data = self._get_row_data(row_idx)
            if row_data is None:
                continue

            row_y = self.y + self._header_height + row_idx * self._row_height - self.scroll_offset
            row_rect = Rect(self.x, row_y, self.width, self._row_height)

            if row_idx == self._hovered_row:
                hover_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
                hover_color = Color(hover_rgb[0], hover_rgb[1], hover_rgb[2], 15)
                context.draw_rectangle(row_rect, fill_color=hover_color)
            elif self._stripe and row_idx % 2 == 1:
                stripe_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
                context.draw_rectangle(row_rect, fill_color=Color.from_tuple(stripe_rgb))

            cx = self.x
            for i, col in enumerate(self._columns):
                cell_value = str(row_data.get(col.key, ''))
                text_x = cx + 12
                if col.align == TableColumnAlign.CENTER:
                    text_x = cx + (col_widths[i] - 24) / 2 + 12
                elif col.align == TableColumnAlign.RIGHT:
                    text_x = cx + col_widths[i] - 12 - len(cell_value) * 7

                cell_rect = Rect(text_x, row_y + (self._row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
                                 col_widths[i] - 24, DesignTokens.typography.FONT_SIZE_BASE)
                context.draw_text(cell_value, cell_rect, font, text_color)
                cx += col_widths[i]

    def _render_borders(self, context: IGraphicsContext, col_widths: List[float]):
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)

        context.draw_rectangle(
            Rect(self.x, self.y, self.width, self.height),
            fill_color=None,
            border_color=border_color,
            border_width=1,
        )

        context.draw_line(
            self.x, self.y + self._header_height,
            self.x + self.width, self.y + self._header_height,
            border_color, 1,
        )

        cx = self.x
        for i in range(len(col_widths) - 1):
            cx += col_widths[i]
            context.draw_line(cx, self.y, cx, self.y + self.height, border_color, 1)

        start_row, end_row = self._get_visible_row_range()
        total = self._get_total_row_count()
        for row_idx in range(start_row, end_row + 1):
            if row_idx >= total:
                break
            row_y = self.y + self._header_height + (row_idx + 1) * self._row_height - self.scroll_offset
            if row_y > self.y + self.height:
                break
            context.draw_line(self.x, row_y, self.x + self.width, row_y, border_color, 1)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self.scrollbar and self.scrollbar.visible:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _handle_mouse_wheel_event(self, event):
        from ...platform.events import MouseEventType

        if not isinstance(event, MouseEventType):
            return

        mouse_data = event.get_data()
        if not mouse_data:
            return

        if self.hit_test(mouse_data.x, mouse_data.y):
            self._handle_mouse_wheel(event)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
