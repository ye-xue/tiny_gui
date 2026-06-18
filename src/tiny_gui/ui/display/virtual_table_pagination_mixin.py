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



class VirtualTablePaginationMixin:
    """分页 mixin for VirtualTable"""

    @property
    def pagination(self) -> Optional[Dict]:
        return self._pagination.copy() if self._pagination else None


    @pagination.setter
    def pagination(self, value):
        if value is None:
            self._pagination = None
        else:
            self._pagination = {
                'per_page_count': value.get('per_page_count', 50),
                'current_page': value.get('current_page', 1),
                'total_count': value.get('total_count', None),
            }
        self.scroll_offset = 0
        self.request_layout()

    # ===== 回调（只读 getter）=====

    def update_pagination(self, pagination: Dict):
        """更新分页配置"""
        if self._pagination is None:
            self._pagination = {}
        self._pagination.update(pagination)
        self.scroll_offset = 0
        self.request_layout()
        self.request_repaint()


    def get_page_count(self) -> int:
        """获取总页数"""
        if self._pagination is None:
            return 1
        total = self._pagination.get('total_count') or self._row_count
        per_page = self._pagination['per_page_count']
        return max(1, (total + per_page - 1) // per_page)


    def go_to_page(self, page: int):
        """跳转到指定页"""
        if self._pagination is None:
            return
        page = max(1, min(page, self.get_page_count()))
        self._pagination['current_page'] = page
        self.scroll_offset = 0
        self._selected_keys.clear()
        self._selected_cells.clear()
        self.request_layout()
        self.request_repaint()

    # ===== 单元格值访问 =====


