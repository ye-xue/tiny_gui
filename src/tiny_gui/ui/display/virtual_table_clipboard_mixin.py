import logging
from typing import Optional, Callable, List, Tuple, Union, Any, Dict, Set
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import (
    TableColumnAlign, SortOrder, ScrollbarMode,
    TableCellType, TableWidthMode, TableSelectMode, TableColumnWidthMode,
    TooltipPosition,
)
from .table import TableColumn

logger = logging.getLogger('tiny_gui')



class VirtualTableClipboardMixin:
    """剪贴板 + CSV mixin for VirtualTable"""

    def _copy_selection(self):
        """复制选中内容到剪贴板（同步到系统剪贴板）"""
        if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
            rows = self.get_selected_rows()
            if not rows:
                return
            lines = []
            for row_idx in rows:
                row_data = self._get_row_data(row_idx)
                if row_data:
                    line = '\t'.join(str(row_data.get(col.key, '')) for col in self._columns)
                    lines.append(line)
            self._clipboard = '\n'.join(lines)
        elif self._select_mode == TableSelectMode.CELL:
            cells = self.get_selected_cells()
            if not cells:
                return
            lines = []
            current_row = None
            line_parts = []
            for row, col in sorted(cells):
                if current_row is not None and row != current_row:
                    lines.append('\t'.join(line_parts))
                    line_parts = []
                current_row = row
                row_data = self._get_row_data(row)
                if row_data and col < len(self._columns):
                    line_parts.append(str(row_data.get(self._columns[col].key, '')))
            if line_parts:
                lines.append('\t'.join(line_parts))
            self._clipboard = '\n'.join(lines)
        elif self._focused_cell is not None:
            row, col = self._focused_cell
            row_data = self._get_row_data(row)
            if row_data and col < len(self._columns):
                self._clipboard = str(row_data.get(self._columns[col].key, ''))
        # 同步到系统剪贴板
        if self._clipboard:
            wm = self.get_window_manager()
            if wm and hasattr(wm, 'set_clipboard_text'):
                try:
                    wm.set_clipboard_text(self._clipboard)
                except Exception as e:
                    logger.debug(f"系统剪贴板写入失败，使用内部缓存: {e}")


    def _paste_clipboard(self):
        """从剪贴板粘贴（优先读取系统剪贴板，回退到内部缓存）"""
        # 优先尝试系统剪贴板
        wm = self.get_window_manager()
        sys_text = None
        if wm and hasattr(wm, 'get_clipboard_text'):
            try:
                sys_text = wm.get_clipboard_text()
            except Exception as e:
                logger.debug(f"系统剪贴板读取失败: {e}")
        # 系统剪贴板有内容则使用，否则回退到内部缓存
        clipboard_text = sys_text if sys_text else self._clipboard
        if not clipboard_text or self._focused_cell is None:
            return
        row, col = self._focused_cell
        lines = clipboard_text.split('\n')
        for r_offset, line in enumerate(lines):
            target_row = row + r_offset
            if target_row >= self._get_total_row_count():
                break
            row_data = self._get_row_data(target_row)
            if not row_data:
                continue
            cells = line.split('\t')
            for c_offset, cell_value in enumerate(cells):
                target_col = col + c_offset
                if target_col >= len(self._columns):
                    break
                col_def = self._columns[target_col]
                if col_def.editable:
                    data_idx = self._resolve_row_index(target_row)
                    row_key = self._get_row_key(data_idx)
                    old_value = row_data.get(col_def.key)
                    self._edit_history.append({
                        'row_key': row_key,
                        'col_key': col_def.key,
                        'old_value': old_value,
                        'new_value': cell_value,
                    })
                    self._redo_history.clear()
                    row_data[col_def.key] = cell_value
                    if self._on_cell_edit:
                        self._on_cell_edit(row_key, col_def.key, cell_value, old_value, row_data)
        self._invalidate_sort()
        self.request_repaint()

    # ===== 数据导出 =====


    def export_csv(self, include_header: bool = True) -> str:
        """导出为 CSV 字符串"""
        lines = []
        if include_header:
            headers = []
            for col in self._columns:
                if col.visible:
                    headers.append(self._csv_escape(col.title))
            lines.append(','.join(headers))

        for row_idx in range(self._get_total_row_count()):
            row_data = self._get_row_data(row_idx)
            if not row_data:
                continue
            cells = []
            for col in self._columns:
                if col.visible:
                    value = row_data.get(col.key, '')
                    cells.append(self._csv_escape(str(value)))
            lines.append(','.join(cells))
        return '\n'.join(lines)

    @staticmethod

    def _csv_escape(value: str) -> str:
        """CSV 转义"""
        if ',' in value or '"' in value or '\n' in value:
            return '"' + value.replace('"', '""') + '"'
        return value

    # ===== 列显示/隐藏 =====


