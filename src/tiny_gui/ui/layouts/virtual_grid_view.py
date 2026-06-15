"""
VirtualGridView 虚拟滚动网格组件
仅创建和布局可见区域的单元格，适用于大数据量场景

对外接口类似 VTable：
    VirtualGridView(
        row_count=100,
        columns=4,
        row_height=60,
        cell_builder=lambda row, col: Text(f"({row},{col})"),
    )
"""

import logging
from typing import Optional, Tuple, Union, Callable, List
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...platform.events import EventType
from ..enums import ScrollPhysics, ScrollbarMode, CrossAxisAlignment, MainAxisAlignment
from .scrollbar import Scrollbar

logger = logging.getLogger('tiny_gui')


class VirtualGridView(Component):
    """虚拟滚动网格组件

    仅创建和布局可见区域的单元格，适用于大数据量场景。

    对外接口类似 VTable：
        VirtualGridView(
            row_count=1000,
            columns=4,
            row_height=60,
            cell_builder=lambda row, col: Text(f"({row},{col})"),
        )

    支持自适应列数（通过 max_cross_axis_extent）：
        VirtualGridView(
            row_count=1000,
            max_cross_axis_extent=200,
            row_height=60,
            cell_builder=lambda row, col: Text(f"({row},{col})"),
        )
    """

    def __init__(self,
                 row_count: int = 0,
                 columns: int = 3,
                 max_cross_axis_extent: Optional[int] = None,
                 row_height: float = 60,
                 cell_builder: Callable[[int, int], Component] = None,
                 spacing: int = 10,
                 run_spacing: int = 10,
                 main_axis_align: Union[MainAxisAlignment, str] = MainAxisAlignment.START,
                 cross_axis_align: Union[CrossAxisAlignment, str] = CrossAxisAlignment.START,
                 physics: Union[ScrollPhysics, str] = ScrollPhysics.CLAMPING,
                 scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
                 key=None):
        super().__init__(key=key)
        self._row_count = row_count
        self._columns = max(1, columns)
        self._max_cross_axis_extent = max_cross_axis_extent
        self._row_height = row_height
        self._cell_builder = cell_builder
        self._spacing = spacing
        self._run_spacing = run_spacing
        self._main_axis_align = main_axis_align
        self._cross_axis_align = cross_axis_align
        self._physics = self.convert_enum(physics, ScrollPhysics)
        self._scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)

        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_size = 0

        self._visible_cells: dict = {}
        self._buffer_count = 2

        self.scrollbar = None
        if self._scrollbar_mode != ScrollbarMode.NEVER:
            self.scrollbar = Scrollbar(
                orientation='vertical',
                mode=self._scrollbar_mode,
                on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

    # ===== 属性 =====

    @property
    def row_count(self) -> int:
        return self._row_count

    @row_count.setter
    def row_count(self, value: int):
        self._row_count = value
        self._visible_cells.clear()
        self.scroll_offset = 0
        self.request_layout()

    @property
    def columns(self) -> int:
        return self._columns

    @columns.setter
    def columns(self, value: int):
        self._columns = max(1, value)
        self._visible_cells.clear()
        self.request_layout()

    @property
    def max_cross_axis_extent(self) -> Optional[int]:
        return self._max_cross_axis_extent

    @max_cross_axis_extent.setter
    def max_cross_axis_extent(self, value: Optional[int]):
        self._max_cross_axis_extent = value
        self._visible_cells.clear()
        self.request_layout()

    @property
    def row_height(self) -> float:
        return self._row_height

    @row_height.setter
    def row_height(self, value: float):
        self._row_height = value
        self.request_layout()

    @property
    def cell_builder(self) -> Callable:
        return self._cell_builder

    @cell_builder.setter
    def cell_builder(self, value: Callable):
        self._cell_builder = value
        self._visible_cells.clear()
        self.request_layout()

    @property
    def spacing(self) -> int:
        return self._spacing

    @spacing.setter
    def spacing(self, value: int):
        self._spacing = value
        self.request_layout()

    @property
    def run_spacing(self) -> int:
        return self._run_spacing

    @run_spacing.setter
    def run_spacing(self, value: int):
        self._run_spacing = value
        self.request_layout()

    @property
    def main_axis_align(self) -> MainAxisAlignment:
        return self._main_axis_align

    @main_axis_align.setter
    def main_axis_align(self, value: Union[MainAxisAlignment, str]):
        self._main_axis_align = self.convert_enum(value, MainAxisAlignment)
        self.request_layout()

    @property
    def cross_axis_align(self) -> CrossAxisAlignment:
        return self._cross_axis_align

    @cross_axis_align.setter
    def cross_axis_align(self, value: Union[CrossAxisAlignment, str]):
        self._cross_axis_align = self.convert_enum(value, CrossAxisAlignment)
        self.request_layout()

    @property
    def scrollbar_mode(self) -> ScrollbarMode:
        return self._scrollbar_mode

    @scrollbar_mode.setter
    def scrollbar_mode(self, value: Union[ScrollbarMode, str]):
        self._scrollbar_mode = self.convert_enum(value, ScrollbarMode)
        if self.scrollbar:
            self.scrollbar.mode = self._scrollbar_mode

    @property
    def virtual_children(self) -> list:
        return list(self._visible_cells.values())

    # ===== 内部方法 =====

    def _calc_columns(self, available_width: float) -> int:
        if self._max_cross_axis_extent is not None and self._max_cross_axis_extent > 0:
            cols = int((available_width + self._spacing) / (self._max_cross_axis_extent + self._spacing))
            return max(1, cols)
        return self._columns

    def _get_total_rows(self, cols: int) -> int:
        if cols <= 0:
            return 0
        return (self._row_count + cols - 1) // cols

    def _get_visible_row_range(self, total_rows: int, viewport_height: float) -> Tuple[int, int]:
        if total_rows == 0:
            return (0, 0)

        step = self._row_height + self._run_spacing
        start_row = max(0, int(self.scroll_offset / step) - self._buffer_count)
        visible_count = int(viewport_height / step) + 2 * self._buffer_count + 1
        end_row = min(total_rows - 1, start_row + visible_count)
        return (start_row, end_row)

    def _update_visible_cells(self, start_row: int, end_row: int, cols: int):
        new_keys = set()
        for row_idx in range(start_row, end_row + 1):
            for col_idx in range(cols):
                cell_idx = row_idx * cols + col_idx
                if cell_idx < self._row_count:
                    new_keys.add((row_idx, col_idx))

        current_keys = set(self._visible_cells.keys())

        for key in current_keys - new_keys:
            item = self._visible_cells.pop(key)
            if hasattr(item, 'unmount'):
                item.unmount()

        for key in new_keys - current_keys:
            row_idx, col_idx = key
            cell_idx = row_idx * cols + col_idx
            if self._cell_builder and cell_idx < self._row_count:
                item = self._cell_builder(row_idx, col_idx)
                item.parent = self
                if self._is_mounted and hasattr(item, 'mount'):
                    item.mount()
                self._visible_cells[key] = item

    # ===== 布局 =====

    def get_preferred_size(self) -> Tuple[int, int]:
        cols = self._columns
        total_rows = self._get_total_rows(cols)
        h = total_rows * self._row_height + max(0, total_rows - 1) * self._run_spacing
        return (200, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if self._row_count == 0:
            if self.scrollbar:
                self.scrollbar.update_scroll_state(0, 0, 0, 0)
            result = constraints.constrain(0, 0)
            self.width, self.height = result
            return result

        available_width = constraints.max_width
        if available_width == float('inf'):
            available_width = 10000

        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        content_width = available_width - scrollbar_width
        cols = self._calc_columns(content_width)
        total_rows = self._get_total_rows(cols)

        total_spacing_w = self._spacing * (cols - 1) if cols > 1 else 0
        cell_width = max(0, (content_width - total_spacing_w) / cols)

        viewport_height = constraints.max_height if constraints.max_height != float('inf') else 600

        start_row, end_row = self._get_visible_row_range(total_rows, viewport_height)
        self._update_visible_cells(start_row, end_row, cols)

        cell_constraints = BoxConstraints(
            min_width=0,
            max_width=cell_width,
            min_height=0,
            max_height=self._row_height
        )

        for row_idx in range(start_row, end_row + 1):
            y_offset = row_idx * (self._row_height + self._run_spacing) - self.scroll_offset

            for col_idx in range(cols):
                cell_idx = row_idx * cols + col_idx
                if cell_idx >= self._row_count:
                    break

                key = (row_idx, col_idx)
                if key not in self._visible_cells:
                    continue

                item = self._visible_cells[key]
                child_w, child_h = item.layout(cell_constraints)

                if child_w == float('inf'):
                    child_w = int(cell_width)
                if child_h == float('inf'):
                    child_h = int(self._row_height)

                actual_child_w, actual_child_h = child_w, child_h

                if self._cross_axis_align == CrossAxisAlignment.CENTER:
                    child_y = y_offset + (self._row_height - actual_child_h) // 2
                elif self._cross_axis_align == CrossAxisAlignment.END:
                    child_y = y_offset + self._row_height - actual_child_h
                elif self._cross_axis_align == CrossAxisAlignment.STRETCH:
                    child_y = y_offset
                    actual_child_h = self._row_height
                else:
                    child_y = y_offset

                cell_start_x = col_idx * (cell_width + self._spacing)

                if self._main_axis_align == MainAxisAlignment.CENTER:
                    child_x = cell_start_x + (cell_width - actual_child_w) // 2
                elif self._main_axis_align == MainAxisAlignment.END:
                    child_x = cell_start_x + cell_width - actual_child_w
                else:
                    child_x = cell_start_x

                item.set_bounds_internal(int(child_x), int(child_y), int(actual_child_w), int(actual_child_h))

        total_height = total_rows * self._row_height + max(0, total_rows - 1) * self._run_spacing
        self._content_size = total_height
        self.max_scroll = max(0, total_height - viewport_height)

        if self._physics == ScrollPhysics.CLAMPING:
            self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(
                self.scroll_offset, self.max_scroll, viewport_height, total_height)
            self.scrollbar.set_bounds_internal(
                available_width - scrollbar_width, 0, scrollbar_width, viewport_height)

        result = constraints.constrain(available_width, viewport_height)
        self.width, self.height = result
        return result

    # ===== 滚动处理 =====

    def _handle_mouse_wheel(self, event):
        if hasattr(event, 'mouse') and event.mouse:
            delta = event.mouse.wheel_delta if hasattr(event.mouse, 'wheel_delta') else 0
            if delta != 0:
                scroll_distance = int(delta / 120 * 40)
                self.scroll_offset -= scroll_distance

                if self._physics == ScrollPhysics.CLAMPING:
                    self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

                if self.scrollbar:
                    self.scrollbar.update_scroll_state(
                        self.scroll_offset, self.max_scroll, self.height, self._content_size)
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
        self._trigger_repaint()

    def _trigger_repaint(self):
        window = self.get_root_window()
        if window and hasattr(window, 'wm') and window.hwnd:
            window.wm.invalidate_rect(window.hwnd)

    # ===== 渲染 =====

    def render(self, context: IGraphicsContext):
        context.save_clip()
        context.clip_rect(self.x, self.y, self.width, self.height)

        for key in sorted(self._visible_cells.keys()):
            item = self._visible_cells[key]
            if not item.visible:
                continue
            if item.y + item.height < self.y or item.y > self.y + self.height:
                continue
            item.render(context)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.render(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self.scrollbar and self.scrollbar.visible:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        for key in reversed(sorted(self._visible_cells.keys())):
            item = self._visible_cells[key]
            if not item.visible:
                continue
            child_x = x - item.offset_x
            child_y = y - item.offset_y
            result = item.find_component_at(child_x, child_y)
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
