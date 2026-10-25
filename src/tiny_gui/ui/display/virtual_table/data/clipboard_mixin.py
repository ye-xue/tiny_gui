"""VirtualTable 剪贴板 + CSV 导出 Mixin

从原 __init__.py 拆分而来。负责：
- 复制选中内容到剪贴板（行/单元格模式）
- 从剪贴板粘贴（批量填充可编辑单元格）
- CSV 导出（含表头转义）

参考 VTable 的剪贴板交互：复制时按 Tab 分隔列、换行分隔行，
粘贴时解析 Tab/换行还原为行列，仅写入 editable=True 的列。
"""

from typing import TYPE_CHECKING, List, Optional

from .....core.logger import logger
from ....enums import TableColumnWidthMode, TableSelectMode

if TYPE_CHECKING:
    from .._typing import VirtualTableHost


class VirtualTableClipboardMixin:
    """剪贴板 + CSV mixin for VirtualTable"""

    _clipboard: Optional[str]

    def _copy_selection(self: "VirtualTableHost"):
        """复制选中内容到剪贴板（同步到系统剪贴板）"""
        if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
            rows = self.get_selected_rows()
            if not rows:
                return
            lines = []
            for row_idx in rows:
                row_data = self._get_row_data(row_idx)
                if row_data:
                    line = "\t".join(str(row_data.get(col.key, "")) for col in self._columns if col.visible)
                    lines.append(line)
            self._clipboard = "\n".join(lines)
        elif self._select_mode == TableSelectMode.CELL:
            cells = self.get_selected_cells()
            if not cells:
                return
            lines = []
            current_row: Optional[int] = None
            line_parts: List[str] = []
            for row, col in sorted(cells):
                if current_row is not None and row != current_row:
                    lines.append("\t".join(line_parts))
                    line_parts = []
                current_row = row
                row_data = self._get_row_data(row)
                if row_data and col < len(self._columns):
                    line_parts.append(str(row_data.get(self._columns[col].key, "")))
            if line_parts:
                lines.append("\t".join(line_parts))
            self._clipboard = "\n".join(lines)
        elif self._focused_cell is not None:
            row, col = self._focused_cell
            row_data = self._get_row_data(row)
            if row_data and col < len(self._columns):
                self._clipboard = str(row_data.get(self._columns[col].key, ""))
        # 同步到系统剪贴板
        if self._clipboard:
            from .....platform import get_system

            try:
                get_system().clipboard.set_text(self._clipboard)
            except Exception as e:
                logger.debug(f"系统剪贴板写入失败，使用内部缓存: {e}")

    def _paste_clipboard(self: "VirtualTableHost"):
        """从剪贴板粘贴（优先读取系统剪贴板，回退到内部缓存）"""
        # 优先尝试系统剪贴板
        from .....platform import get_system

        sys_text = None
        try:
            sys_text = get_system().clipboard.get_text()
        except Exception as e:
            logger.debug(f"系统剪贴板读取失败: {e}")
        # 系统剪贴板有内容则使用，否则回退到内部缓存
        clipboard_text = sys_text if sys_text else self._clipboard
        if not clipboard_text or self._focused_cell is None:
            return
        row, col = self._focused_cell
        lines = clipboard_text.split("\n")
        # 批量写入时通过 set_cell_value 走完整路径（类型转换、缓存更新），
        # 校验失败则跳过该单元格。批量操作只请求一次 repaint。
        any_changed = False
        need_col_width_invalidate = False
        for r_offset, line in enumerate(lines):
            target_row = row + r_offset
            if target_row >= self._get_total_row_count():
                break
            row_data = self._get_row_data(target_row)
            if not row_data:
                continue
            cells = line.split("\t")
            for c_offset, cell_value in enumerate(cells):
                target_col = col + c_offset
                if target_col >= len(self._columns):
                    break
                col_def = self._columns[target_col]
                if not col_def.editable:
                    continue
                data_idx = self._resolve_row_index(target_row)
                row_key = self._get_row_key(data_idx)
                old_value = row_data.get(col_def.key)
                # 校验 + 类型转换（复用编辑器逻辑）
                ok, converted_value, _err = self._validate_cell_input(col_def, cell_value, row_data, target_row)
                if not ok:
                    continue
                # 记录撤销历史
                self._edit_history.append(
                    {
                        "row_key": row_key,
                        "col_key": col_def.key,
                        "old_value": old_value,
                        "new_value": converted_value,
                    }
                )
                self._redo_history.clear()
                # 走 set_cell_value 以更新 checkbox 计数缓存、列宽缓存等
                # 批量写入时抑制单次重绘，由外层统一请求一次
                self.set_cell_value(target_col, target_row, converted_value, _suppress_repaint=True)
                any_changed = True
                if col_def.width_mode in (TableColumnWidthMode.AUTO, TableColumnWidthMode.MAX):
                    need_col_width_invalidate = True
        if need_col_width_invalidate:
            self._invalidate_col_widths()
        if any_changed:
            self._invalidate_sort()
            self.request_repaint()

    # ===== 数据导出 =====

    def export_csv(self: "VirtualTableHost", include_header: bool = True) -> str:
        """导出为 CSV 字符串"""
        lines = []
        if include_header:
            headers = []
            for col in self._columns:
                if col.visible:
                    headers.append(self._csv_escape(col.title))
            lines.append(",".join(headers))

        for row_idx in range(self._get_total_row_count()):
            row_data = self._get_row_data(row_idx)
            if not row_data:
                continue
            cells = []
            for col in self._columns:
                if col.visible:
                    value = row_data.get(col.key, "")
                    cells.append(self._csv_escape(str(value)))
            lines.append(",".join(cells))
        return "\n".join(lines)

    @staticmethod
    def _csv_escape(value: str) -> str:
        """CSV 转义"""
        if "," in value or '"' in value or "\n" in value:
            return '"' + value.replace('"', '""') + '"'
        return value
