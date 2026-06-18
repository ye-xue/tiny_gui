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


def _sort_key_safe(val) -> str:
    """排序安全包装器，处理 None 和空值"""
    if val is None:
        return '\uffff'  # 最大 unicode 字符，使 None 排最后
    if isinstance(val, (int, float)):
        return str(val).zfill(20)
    return str(val)



class VirtualTableSortMixin:
    """排序 mixin for VirtualTable"""

    @property
    def sort_state(self) -> List[Dict]:
        """获取当前排序状态，返回 [{'field': key, 'order': 'asc'|'desc'}, ...]"""
        result = []
        for key, order in self._sort_states:
            result.append({'field': key, 'order': order})
        return result


    @property
    def on_sort(self) -> Optional[Callable]:
        return self._on_sort


    @property
    def multiple_sort(self) -> bool:
        return self._multiple_sort


    @multiple_sort.setter
    def multiple_sort(self, value: bool):
        if self._multiple_sort != value:
            self._multiple_sort = value
            if not value:
                self._sort_states.clear()
                self._invalidate_sort()
            self.request_repaint()


    def _invalidate_sort(self):
        """数据变更时使排序缓存失效"""
        self._sorted_indices = None
        self._invalidate_row_heights()
        if self._sort_states:
            self._apply_sort()


    def _apply_sort(self):
        """应用当前排序状态，生成排序索引映射"""
        if not self._sort_states:
            self._sorted_indices = None
            return

        # 仅对 data 模式支持内置排序
        if not self._data:
            self._sorted_indices = None
            return

        n = len(self._data)
        self._sorted_indices = list(range(n))

        # 多列排序：从最后一个排序条件开始（优先级最低），逐层排序
        for sort_key, sort_order in reversed(self._sort_states):
            col_def = None
            for c in self._columns:
                if c.key == sort_key:
                    col_def = c
                    break

            reverse = (sort_order == 'desc')

            # 支持自定义排序函数：sortable 为 callable（且非 bool）时用作 sort key
            if col_def and callable(col_def.sortable) and not isinstance(col_def.sortable, bool):
                sort_fn = col_def.sortable
                self._sorted_indices.sort(
                    key=lambda i: _sort_key_safe(sort_fn(self._data[i])),
                    reverse=reverse
                )
            else:
                self._sorted_indices.sort(
                    key=lambda i: _sort_key_safe(self._data[i].get(sort_key, '')),
                    reverse=reverse
                )


    def _toggle_sort(self, col_key: str):
        """切换排序列的排序方向"""
        existing = None
        for i, (k, o) in enumerate(self._sort_states):
            if k == col_key:
                existing = i
                break

        if existing is not None:
            key, order = self._sort_states[existing]
            if order == 'asc':
                self._sort_states[existing] = (key, 'desc')
            else:
                # 三态循环：asc → desc → 取消
                self._sort_states.pop(existing)
        else:
            if not self._multiple_sort:
                self._sort_states.clear()
            self._sort_states.append((col_key, 'asc'))

        self._apply_sort()
        self.scroll_offset = 0
        self.request_layout()
        self.request_repaint()

        if self._on_sort and self._sort_states:
            last_key, last_order = self._sort_states[-1]
            self._on_sort(last_key, last_order)

    # ===== 选择 =====


