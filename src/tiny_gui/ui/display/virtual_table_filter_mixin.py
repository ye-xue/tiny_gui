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



class VirtualTableFilterMixin:
    """筛选 mixin for VirtualTable"""

    def set_filter(self, col_key: str, filter_value: Any):
        """设置列筛选条件"""
        if filter_value is None or filter_value == '':
            self._filter_states.pop(col_key, None)
        else:
            self._filter_states[col_key] = filter_value
        self._apply_filter()
        self.request_layout()
        self.request_repaint()


    def clear_filter(self, col_key: str = None):
        """清除筛选条件"""
        if col_key:
            self._filter_states.pop(col_key, None)
        else:
            self._filter_states.clear()
        self._apply_filter()
        self.request_layout()
        self.request_repaint()


    def _apply_filter(self):
        """应用筛选，生成筛选后的行索引映射"""
        if not self._filter_states or not self._data:
            self._filtered_indices = None
            return

        self._filtered_indices = []
        for i, row_data in enumerate(self._data):
            match = True
            for col_key, filter_value in self._filter_states.items():
                col = None
                for c in self._columns:
                    if c.key == col_key:
                        col = c
                        break
                cell_value = row_data.get(col_key, '')
                if col and col.filter_func:
                    if not col.filter_func(cell_value, filter_value):
                        match = False
                        break
                else:
                    # 默认包含匹配
                    if filter_value not in str(cell_value):
                        match = False
                        break
            if match:
                self._filtered_indices.append(i)


    def get_filtered_count(self) -> int:
        """获取筛选后的行数"""
        if self._filtered_indices is not None:
            return len(self._filtered_indices)
        return self._get_total_row_count()


