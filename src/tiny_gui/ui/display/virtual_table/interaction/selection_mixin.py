"""选择 + checkbox mixin for VirtualTable"""

from typing import TYPE_CHECKING, Callable, Dict, List, Optional, Tuple, Union

from .....core import Rect
from .....platform.rendering import IGraphicsContext
from .....theme import theme_manager
from ...._metrics import checkbox_metrics
from ....enums import ComponentSize, TableSelectMode
from ..column import TableColumn

if TYPE_CHECKING:
    from .._typing import VirtualTableHost


class VirtualTableSelectionMixin:
    """选择 + checkbox mixin for VirtualTable"""

    # 宿主属性类型声明：缓存签名可为 None（尚未计算）
    _checkbox_cache_signature: Optional[Tuple[int, int, int, int]]

    @property
    def frozen_col_count(self: "VirtualTableHost") -> int:
        return self._frozen_col_count

    @frozen_col_count.setter
    def frozen_col_count(self: "VirtualTableHost", value: int):
        self._frozen_col_count = max(0, value)
        self.request_layout()

    @property
    def frozen_row_count(self: "VirtualTableHost") -> int:
        return self._frozen_row_count

    @frozen_row_count.setter
    def frozen_row_count(self: "VirtualTableHost", value: int):
        if value > 0:
            from .....core.logger import logger

            logger.warning("frozen_row_count 暂未实现，已自动置为 0")
            value = 0
        self._frozen_row_count = max(0, value)
        self.request_layout()

    @property
    def select_mode(self: "VirtualTableHost") -> TableSelectMode:
        return self._select_mode

    @select_mode.setter
    def select_mode(self: "VirtualTableHost", value: Union[TableSelectMode, str]):
        self._select_mode = self.convert_enum(value, TableSelectMode)
        self._selected_keys.clear()
        self._selected_cells.clear()
        self.request_repaint()

    @property
    def on_select(self: "VirtualTableHost") -> Optional[Callable]:
        return self._on_select

    def select_cell(self: "VirtualTableHost", row: int, col: int):
        """编程式选中单元格/行（row/col 为显示索引）"""
        if self._select_mode == TableSelectMode.NONE:
            return
        data_idx = self._resolve_row_index(row)
        key = self._get_row_key(data_idx)
        if key is None:
            return
        if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
            self._selected_keys.add(key)
        else:
            self._selected_cells.add((key, col))
        self.request_repaint()
        self._fire_select_event()

    def select_cells(self: "VirtualTableHost", ranges: List[Dict]):
        """编程式范围选中"""
        if self._select_mode == TableSelectMode.NONE:
            return
        for r in ranges:
            sr, er = r["start"]["row"], r["end"]["row"]
            sc, ec = r["start"]["col"], r["end"]["col"]
            for row in range(min(sr, er), max(sr, er) + 1):
                data_idx = self._resolve_row_index(row)
                key = self._get_row_key(data_idx)
                if key is None:
                    continue
                if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
                    self._selected_keys.add(key)
                else:
                    for col in range(min(sc, ec), max(sc, ec) + 1):
                        self._selected_cells.add((key, col))
        self.request_repaint()
        self._fire_select_event()

    def clear_selected(self: "VirtualTableHost"):
        """清除所有选中"""
        self._selected_keys.clear()
        self._selected_cells.clear()
        self.request_repaint()
        self._fire_select_event()

    def get_selected_cells(self: "VirtualTableHost") -> List[Tuple[int, int]]:
        """获取选中的单元格列表（返回显示索引）"""
        result = []
        for display_idx in range(self._get_total_row_count()):
            data_idx = self._resolve_row_index(display_idx)
            key = self._get_row_key(data_idx)
            if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
                if key in self._selected_keys:
                    for col in range(len(self._columns)):
                        result.append((display_idx, col))
            elif self._select_mode == TableSelectMode.CELL:
                for col in range(len(self._columns)):
                    if (key, col) in self._selected_cells:
                        result.append((display_idx, col))
        return result

    def get_selected_rows(self: "VirtualTableHost") -> List[int]:
        """获取选中的行索引列表（返回显示索引）"""
        result = []
        for display_idx in range(self._get_total_row_count()):
            data_idx = self._resolve_row_index(display_idx)
            key = self._get_row_key(data_idx)
            if key in self._selected_keys:
                result.append(display_idx)
        return result

    def _fire_select_event(self: "VirtualTableHost"):
        if self._on_select:
            if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
                self._on_select({"rows": self.get_selected_rows(), "keys": list(self._selected_keys)})
            else:
                self._on_select({"cells": self.get_selected_cells()})

    # ===== 分页 =====

    def _handle_selection(self: "VirtualTableHost", row_idx: int, col_idx: int):
        """处理选择逻辑（基于行 key）"""
        data_idx = self._resolve_row_index(row_idx)
        key = self._get_row_key(data_idx)
        if key is None:
            return

        if self._select_mode == TableSelectMode.CELL:
            self._selected_cells.clear()
            self._selected_cells.add((key, col_idx))
        elif self._select_mode == TableSelectMode.ROW:
            self._selected_keys.clear()
            self._selected_keys.add(key)
        elif self._select_mode == TableSelectMode.MULTI_ROW:
            if key in self._selected_keys:
                self._selected_keys.discard(key)
            else:
                self._selected_keys.add(key)

        self.request_repaint()
        self._fire_select_event()

    # ===== 单元格编辑 =====

    def get_visible_columns(self: "VirtualTableHost") -> List:
        """获取可见列列表"""
        return [col for col in self._columns if col.visible]

    # ===== 密度切换 =====

    def _is_cell_selected(self: "VirtualTableHost", row: int, col: int) -> bool:
        """判断单元格是否被选中"""
        data_idx = self._resolve_row_index(row)
        key = self._get_row_key(data_idx)
        if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
            return key in self._selected_keys
        if self._select_mode == TableSelectMode.CELL:
            return (key, col) in self._selected_cells
        return False

    def _get_checkbox_col_state(self: "VirtualTableHost", col: TableColumn) -> Tuple[int, int]:
        """获取 checkbox 列的选择状态（带缓存，O(1) 命中）

        Returns:
            (checked_count, total_count)
        """
        total = self._get_total_row_count()
        # 签名：数据行数 + 数据对象 id + 排序/筛选状态（任一变化则失效）
        sig = (
            total,
            id(self._data),
            len(self._filtered_indices) if self._filtered_indices is not None else -1,
            len(self._sorted_indices) if self._sorted_indices is not None else -1,
        )
        if self._checkbox_cache_signature != sig or col.key not in self._checkbox_counts_cache:
            # 重算该列
            checked = sum(1 for i in range(total) if (rd := self._get_row_data(i)) is not None and rd.get(col.key))
            # 整体签名变化时清空全部列缓存
            if self._checkbox_cache_signature != sig:
                self._checkbox_counts_cache.clear()
                self._checkbox_cache_signature = sig
            self._checkbox_counts_cache[col.key] = (checked, total)
        return self._checkbox_counts_cache[col.key]

    def _render_header_checkbox(
        self: "VirtualTableHost",
        context: IGraphicsContext,
        col: TableColumn,
        cx: float,
        header_y: float,
        col_width: float,
        row_height: float,
    ):
        """渲染表头全选复选框"""
        checked_count, total = self._get_checkbox_col_state(col)
        box_size = checkbox_metrics(ComponentSize.DEFAULT)["box_size"]
        box_x = cx + (col_width - box_size) / 2
        box_y = header_y + (row_height - box_size) / 2

        border_color = theme_manager.current_theme.border_secondary
        primary_color = theme_manager.current_theme.primary
        white_color = theme_manager.current_theme.white

        if checked_count == total and total > 0:
            # 全选：填充 + 勾选
            context.draw_rectangle(Rect(box_x, box_y, box_size, box_size), fill_color=primary_color, radius=3)
            # 勾选标记（使用线条绘制，与数据单元格保持一致，确保居中）
            s = 3
            mid_x = box_x + box_size / 2
            mid_y = box_y + box_size / 2
            context.draw_line(mid_x - s, mid_y, mid_x - 1, mid_y + s, white_color, 2)
            context.draw_line(mid_x - 1, mid_y + s, mid_x + s, mid_y - s + 1, white_color, 2)
        elif checked_count > 0:
            # 部分选中：填充 + 横线
            context.draw_rectangle(Rect(box_x, box_y, box_size, box_size), fill_color=primary_color, radius=3)
            mid_y = box_y + box_size / 2
            context.draw_line(
                box_x + 4,
                mid_y,
                box_x + box_size - 4,
                mid_y,
                white_color,
                2,
            )
        else:
            # 全未选：边框
            context.draw_rectangle(
                Rect(box_x, box_y, box_size, box_size),
                fill_color=white_color,
                border_color=border_color,
                border_width=1,
                radius=3,
            )

    def _toggle_checkbox_all(self: "VirtualTableHost", col: TableColumn):
        """表头 checkbox 点击：全选或全不选（作为单个原子编辑动作记录）"""
        checked_count, total = self._get_checkbox_col_state(col)
        # 如果全部选中则取消全选，否则全选
        new_val = checked_count < total
        col_idx = self._columns.index(col)  # 循环外预计算，避免 O(n) 重复查找
        batch_entries = []
        for i in range(self._get_total_row_count()):
            row_data = self._get_row_data(i)
            if row_data is not None:
                old_val = row_data.get(col.key, False)
                if old_val != new_val:
                    self.set_cell_value(col_idx, i, new_val, _suppress_repaint=True)
                    data_idx = self._resolve_row_index(i)
                    batch_entries.append(
                        {
                            "row_key": self._get_row_key(data_idx),
                            "col_key": col.key,
                            "old_value": old_val,
                            "new_value": new_val,
                        }
                    )
        if batch_entries:
            self._edit_history.append({"batch": batch_entries})
            self._redo_history.clear()
        self.request_repaint()
