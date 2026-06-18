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



class VirtualTableDataMixin:
    """数据 CRUD + key 索引 mixin for VirtualTable"""

    @property
    def records(self) -> List[Dict]:
        """当前表全部数据"""
        return self._data


    @records.setter
    def records(self, value: List[Dict]):
        self._set_data(value)


    @property
    def data(self) -> List[Dict]:
        """兼容旧版: 等同于 records"""
        return self._data


    @data.setter
    def data(self, value: List[Dict]):
        self._set_data(value)


    @property
    def row_count(self) -> int:
        return self._row_count


    @row_count.setter
    def row_count(self, value: int):
        self._row_count = value
        self._invalidate_sort()
        self.scroll_offset = 0
        self.request_layout()


    @property
    def row_builder(self) -> Callable:
        return self._row_builder


    @row_builder.setter
    def row_builder(self, value: Callable):
        self._row_builder = value
        self._invalidate_sort()
        self.request_layout()


    @property
    def columns(self) -> List:
        return self._columns


    @columns.setter
    def columns(self, value):
        self._columns = value or []
        self._invalidate_col_widths()
        self.request_layout()


    @property
    def row_key(self) -> str:
        return self._row_key


    @row_key.setter
    def row_key(self, value: str):
        self._row_key = value or ''
        self.request_repaint()


    @property
    def empty_tip(self):
        return self._empty_tip


    @empty_tip.setter
    def empty_tip(self, value):
        self._empty_tip = value
        self.request_repaint()


    @property
    def row_height_func(self) -> Optional[Callable]:
        return self._row_height_func


    @row_height_func.setter
    def row_height_func(self, value):
        self._row_height_func = value
        self._invalidate_row_heights()
        self.request_layout()


    def set_records(self, records: List[Dict]):
        """设置表格数据（替换全部记录）"""
        self._set_data(records)


    def clear(self):
        """清除所有数据"""
        self._set_data([])
        self._selected_keys.clear()
        self._selected_cells.clear()
        self._sort_states.clear()
        self._sorted_indices = None
        self.scroll_offset = 0
        self.request_layout()
        self.request_repaint()


    def append_records(self, records: Union[Dict, List[Dict]]):
        """追加数据到末尾"""
        if not self._data and self._row_builder is not None:
            logger.warning("append_records 不适用于 row_count + row_builder 模式")
            return
        if isinstance(records, dict):
            records = [records]
        self._data.extend(records)
        self._row_count = len(self._data)
        self._invalidate_sort()
        self._invalidate_key_index()
        self.request_layout()
        self.request_repaint()


    def insert_record(self, index: int, records: Union[Dict, List[Dict]]):
        """在指定位置插入数据"""
        if not self._data and self._row_builder is not None:
            logger.warning("insert_record 不适用于 row_count + row_builder 模式")
            return
        if isinstance(records, dict):
            records = [records]
        index = max(0, min(index, len(self._data)))
        self._data[index:index] = records
        self._row_count = len(self._data)
        self._invalidate_sort()
        self._invalidate_key_index()
        self.request_layout()
        self.request_repaint()


    def delete_records(self, keys: Union[Any, List[Any]]):
        """删除指定 key 对应的记录"""
        if not self._data and self._row_builder is not None:
            logger.warning("delete_records 不适用于 row_count + row_builder 模式")
            return
        if not isinstance(keys, list):
            keys = [keys]
        keys_set = set(keys)

        # 保存当前选中的 key
        selected_keys = set(self.get_select_keys())

        if self._row_key:
            self._data = [row for row in self._data
                          if row.get(self._row_key) not in keys_set]
        else:
            # key 为索引，需要重建
            self._data = [row for i, row in enumerate(self._data)
                          if i not in keys_set]

        self._row_count = len(self._data)
        self._invalidate_key_index()

        # 更新选中状态
        self._selected_keys.clear()
        for key in selected_keys:
            new_idx = self._get_data_index_by_key(key)
            if new_idx >= 0:
                self._selected_keys.add(key)

        self._invalidate_sort()
        self.scroll_offset = 0
        self.request_layout()
        self.request_repaint()


    def update_record(self, key: Any, new_data: Dict):
        """更新指定 key 对应的记录"""
        data_idx = self._get_data_index_by_key(key)
        if 0 <= data_idx < len(self._data):
            self._data[data_idx].update(new_data)
            self._invalidate_sort()
            self._update_single_row_height(data_idx)  # 增量更新行高缓存
            self.request_repaint()
        else:
            logger.warning(f"update_record: 未找到 key={key} 对应的记录")


    def get_record_by_key(self, key: Any) -> Optional[Dict]:
        """获取指定 key 对应的记录"""
        data_idx = self._get_data_index_by_key(key)
        if 0 <= data_idx < len(self._data):
            return self._data[data_idx]
        return None


    def get_select_records(self) -> List[Dict]:
        """获取选择的记录列表"""
        result = []
        for key in self._selected_keys:
            record = self.get_record_by_key(key)
            if record is not None:
                result.append(record)
        return result


    def get_select_keys(self) -> List[Any]:
        """获取选择行对应的键列表"""
        return list(self._selected_keys)

    # ===== 数据访问 =====


    def _set_data(self, value: List[Dict]):
        """统一的数据设置入口"""
        self._data = value or []
        self._row_count = len(self._data)
        self._row_builder = None
        self._selected_keys.clear()
        self._selected_cells.clear()
        self._invalidate_sort()
        self._invalidate_col_widths()  # 数据变化可能影响 AUTO/MAX 列宽估算
        self._invalidate_key_index()
        self.scroll_offset = 0
        self.request_layout()


    def _get_row_key(self, data_index: int) -> Any:
        """获取指定数据索引对应的行 key"""
        if self._row_key:
            if 0 <= data_index < len(self._data):
                return self._data[data_index].get(self._row_key)
            return None
        return data_index


    def _get_data_index_by_key(self, key: Any) -> int:
        """通过 key 查找数据索引（O(1) 查询，懒构建索引）"""
        if self._row_key:
            # 懒构建索引
            if self._key_index_cache is None:
                self._rebuild_key_index()
            idx = self._key_index_cache.get(key, -1)
            # 防御性校验：索引可能因数据变更而过期
            if (0 <= idx < len(self._data)
                    and self._data[idx].get(self._row_key) == key):
                return idx
            # 索引过期，回退重建（兜底）
            self._rebuild_key_index()
            return self._key_index_cache.get(key, -1)
        else:
            if isinstance(key, int) and 0 <= key < len(self._data):
                return key
            return -1


    def _rebuild_key_index(self):
        """重建 row_key -> data_index 索引（仅在 _row_key 有效时构建）"""
        if not self._row_key:
            self._key_index_cache = None
            return
        self._key_index_cache = {}
        for i, row in enumerate(self._data):
            k = row.get(self._row_key)
            if k is not None:
                self._key_index_cache[k] = i


    def _invalidate_key_index(self):
        """标记 key 索引失效（下次查询时懒重建）"""
        self._key_index_cache = None


    def _get_row_data(self, index: int) -> Optional[Dict]:
        """获取指定行的数据（考虑排序/筛选映射）"""
        real_index = self._resolve_row_index(index)
        if self._row_builder is not None:
            return self._row_builder(real_index)
        if 0 <= real_index < len(self._data):
            return self._data[real_index]
        return None


    def _resolve_row_index(self, display_index: int) -> int:
        """将显示行索引转换为实际数据索引（考虑筛选+排序映射）

        映射链: 显示索引 -> 筛选后索引 -> 排序后索引 -> 实际数据索引
        """
        # 先应用筛选映射
        if self._filtered_indices is not None:
            if 0 <= display_index < len(self._filtered_indices):
                data_idx = self._filtered_indices[display_index]
            else:
                return display_index
        else:
            data_idx = display_index

        # 再应用排序映射
        if self._sorted_indices is not None and 0 <= data_idx < len(self._sorted_indices):
            return self._sorted_indices[data_idx]
        return data_idx


    def _get_total_row_count(self) -> int:
        """获取总行数（考虑筛选+分页）"""
        # 筛选后的行数
        if self._filtered_indices is not None:
            count = len(self._filtered_indices)
        else:
            count = self._row_count

        # 分页限制
        if self._pagination is not None:
            total = self._pagination.get('total_count') or count
            per_page = self._pagination['per_page_count']
            page = self._pagination['current_page']
            start = (page - 1) * per_page
            end = min(start + per_page, total)
            return max(0, end - start)
        return count


    def _get_page_offset(self) -> int:
        """获取当前分页的数据偏移量"""
        if self._pagination is not None:
            per_page = self._pagination['per_page_count']
            page = self._pagination['current_page']
            return (page - 1) * per_page
        return 0

    # ===== 列宽计算 =====


