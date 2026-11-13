"""VirtualTable 剪贴板 + CSV 导出 Mixin

从原 __init__.py 拆分而来。负责：
- 复制选中内容到剪贴板（行/单元格模式）
- 从剪贴板粘贴（批量填充可编辑单元格）
- CSV 导出（含表头转义）

参考 VTable 的剪贴板交互：复制时按 Tab 分隔列、换行分隔行，
粘贴时解析 Tab/换行还原为行列，仅写入 editable=True 的列。

VT14：TSV 编解码统一走 ``csv`` 模块（QUOTE_MINIMAL），支持字段内的
制表符 / 换行 / 引号与 ``\\r\\n``；复制与粘贴共用同一份「可见列序号序列」，
隐藏列不再让粘贴写错列。``_csv_escape`` / ``export_csv`` 是逗号格式，
与剪贴板 TSV 互不相通，两套格式不混用。
"""

import csv
import io
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Set, Tuple

from .....core.logger import logger
from ....enums import TableSelectMode

if TYPE_CHECKING:
    from .._typing import VirtualTableHost


def _visible_col_indices(columns) -> List[int]:
    """复制 / 粘贴共用的可写列序号序列（VT14，隐藏列不参与）"""
    return [i for i, col in enumerate(columns) if col.visible]


def _tsv_encode(matrix: List[List[str]]) -> str:
    """矩阵 → TSV 文本（字段内 Tab / 换行 / 引号由 csv 规则转义）。

    末尾恰好去掉一个换行：单行单列复制保持与旧实现一致的裸值语义，
    csv.reader 仍能正确还原多行矩阵。
    """
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, delimiter="\t", lineterminator="\n")
    writer.writerows(matrix)
    text = buf.getvalue()
    return text[:-1] if text.endswith("\n") else text


def _tsv_decode(text: str) -> List[List[str]]:
    """TSV 文本 → 矩阵（处理引号包裹、字段内换行与 ``\\r\\n``）"""
    return [list(row) for row in csv.reader(io.StringIO(text, newline=""), delimiter="\t") if row]


class VirtualTableClipboardMixin:
    """剪贴板 + CSV mixin for VirtualTable"""

    _clipboard: Optional[str]
    _clipboard_placeholders: Set[Tuple[int, int]]

    def _copy_selection(self: "VirtualTableHost"):
        """复制选中内容到剪贴板（同步到系统剪贴板）"""
        matrix: List[List[str]] = []
        placeholders: Set[Tuple[int, int]] = set()
        if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
            rows = self.get_selected_rows()
            if not rows:
                return
            cols = _visible_col_indices(self._columns)
            for row_idx in rows:
                row_data = self._get_row_data(row_idx)
                if row_data:
                    matrix.append([str(row_data.get(self._columns[i].data_index, "")) for i in cols])
        elif self._select_mode == TableSelectMode.CELL:
            cells = self.get_selected_cells()
            if not cells:
                return
            selected = set(cells)
            min_col = min(c for _, c in cells)
            max_col = max(c for _, c in cells)
            # 不连续选中的列不再被压成连续列：按可见列序号补齐中间列（空占位），
            # 列号相对关系保留；占位坐标随内部剪贴板一起保存，粘贴时跳过。
            cols = [i for i in _visible_col_indices(self._columns) if min_col <= i <= max_col]
            for row_idx in sorted({r for r, _ in cells}):
                row_data = self._get_row_data(row_idx)
                if not row_data:
                    continue
                line: List[str] = []
                for c_offset, i in enumerate(cols):
                    if (row_idx, i) in selected:
                        line.append(str(row_data.get(self._columns[i].data_index, "")))
                    else:
                        line.append("")
                        placeholders.add((len(matrix), c_offset))
                matrix.append(line)
        elif self._focused_cell is not None:
            row, col = self._focused_cell
            row_data = self._get_row_data(row)
            if row_data and col < len(self._columns):
                matrix = [[str(row_data.get(self._columns[col].data_index, ""))]]
        if not matrix:
            return
        self._clipboard = _tsv_encode(matrix)
        self._clipboard_placeholders = placeholders
        # 同步到系统剪贴板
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
        matrix = _tsv_decode(clipboard_text)
        # 只有内部复制的占位信息可信；外部 TSV 的所有字段都是真实值
        placeholders = self._clipboard_placeholders if clipboard_text == self._clipboard else set()
        # 统一列口径：从焦点列开始的可见列序列（跳过隐藏列），而非 col + c_offset
        visible = _visible_col_indices(self._columns)
        start = next((k for k, i in enumerate(visible) if i >= col), len(visible))
        col_indices = visible[start:]

        # VT18：先按当前映射物化写入计划与历史条目，循环期间不重算筛选。
        # 旧实现每写一格都触发 _apply_filter，筛选态下 display->data 映射会漂移，
        # 结果行数缩短时还会提前 break，导致部分单元格写到错误的记录。
        # VT10：整次粘贴是一个原子撤销动作，只入栈一次 {"batch": [...]}。
        batch_entries: List[Dict] = []
        plan: List[Tuple[int, int, Any]] = []
        for r_offset, line in enumerate(matrix):
            target_row = row + r_offset
            if target_row >= self._get_total_row_count():
                break
            row_data = self._get_row_data(target_row)
            if not row_data:
                continue
            for c_offset, cell_value in enumerate(line):
                if c_offset >= len(col_indices):
                    break
                if (r_offset, c_offset) in placeholders:
                    continue
                target_col = col_indices[c_offset]
                col_def = self._columns[target_col]
                if not col_def.editable:
                    continue
                data_idx = self._resolve_row_index(target_row)
                row_key = self._get_row_key(data_idx)
                old_value = row_data.get(col_def.data_index)
                # 校验 + 类型转换（复用编辑器逻辑）
                ok, converted_value, _err = self._validate_cell_input(col_def, cell_value, row_data, target_row)
                if not ok:
                    continue
                # 收集到本次粘贴的批量条目（不逐格入栈）
                batch_entries.append(
                    {
                        "row_key": row_key,
                        "col_key": col_def.key,
                        "old_value": old_value,
                        "new_value": converted_value,
                    }
                )
                plan.append((target_row, target_col, converted_value))

        # 统一写入：抑制单次重绘与筛选重算，映射在整个写入阶段保持稳定
        for target_row, target_col, converted_value in plan:
            self.set_cell_value(
                target_col, target_row, converted_value, _suppress_repaint=True, _suppress_filter=True
            )
        if batch_entries:
            self._edit_history.append({"batch": batch_entries})
            self._redo_history.clear()
        if plan:
            # 末尾统一重算一次筛选 / 排序 / 缓存 / 布局
            self._apply_filter()
            self._invalidate_sort()
            self._invalidate_row_heights()
            self._invalidate_content_cache()
            self.request_layout()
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
                    value = row_data.get(col.data_index, "")
                    cells.append(self._csv_escape(str(value)))
            lines.append(",".join(cells))
        return "\n".join(lines)

    @staticmethod
    def _csv_escape(value: str) -> str:
        """CSV 转义"""
        if "," in value or '"' in value or "\n" in value:
            return '"' + value.replace('"', '""') + '"'
        return value
