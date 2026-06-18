"""
VirtualTable 虚拟滚动数据表格组件包

合并自以下模块:
  - table.py
  - virtual_table_data_mixin.py
  - virtual_table_sort_mixin.py
  - virtual_table_filter_mixin.py
  - virtual_table_pagination_mixin.py
  - virtual_table_selection_mixin.py
  - virtual_table_edit_mixin.py
  - virtual_table_clipboard_mixin.py
  - virtual_table_events_mixin.py
  - virtual_table_render_mixin.py
  - virtual_table_cells_mixin.py
  - virtual_table.py

设计参考: https://visactor.com/vtable
"""

import logging
from typing import Optional, Callable, List, Tuple, Union, Any, Dict, Set

from ...core import Component, BoxConstraints
from ....platform.rendering import IGraphicsContext, Rect, Color, Font
from ....platform.events import EventType
from ....platform.cursor import CursorType
from ....theme import DesignTokens
from ...enums import (
    TableColumnAlign, SortOrder, ScrollbarMode,
    TableCellType, TableWidthMode, TableSelectMode, TableColumnWidthMode,
    TooltipPosition,
)
from ...layouts._virtual_scroll_container import _VirtualScrollContainer
from ...layouts.scrollbar import Scrollbar

logger = logging.getLogger('tiny_gui')


# ===== TableColumn =====

class TableColumn:
    """表格列定义

    参考 VTable 列配置，支持：
    - 列宽模式 width_mode: fixed/auto/min/max（结合 width/min_width/max_width）
    - 排序 sortable: True/False（三态切换：asc → desc → 取消）
    - 单元格类型 cell_type: text/link/progress/checkbox/radio/sequence/image
    - 内容格式化 field_format: (value, row_data, row_idx) -> str
    - 自定义样式 custom_style: (value, row_data, row_idx) -> dict（颜色/对齐等）
    - 自定义渲染 custom_render: (value, row_data, row_idx) -> Component|str|dict
    - 列宽手动调整 resizeable: True/False
    - 列可见性 visible: True/False（运行时切换）
    - 单元格编辑 editable: True/False + editor: text/number/select/date + validator
    - 列筛选 filterable: True/False + filter_options + filter_func
    - 列拖拽排序 draggable: True/False
    - 条件格式化 conditional_format: 数据条/色阶/图标集
    """

    def __init__(
        self,
        key: str,
        title: str,
        width: float = None,
        width_mode: Union[TableColumnWidthMode, str] = TableColumnWidthMode.FIXED,
        min_width: float = None,
        max_width: float = None,
        align: Union[TableColumnAlign, str] = TableColumnAlign.LEFT,
        sortable: Union[bool, Callable] = False,
        cell_type: Union['TableCellType', str] = None,
        cell_format: Callable[[Any], str] = None,
        field_format: Callable[[Any, Dict, int], str] = None,
        custom_style: Callable[[Any, Dict, int], Dict] = None,
        custom_render: Callable[[Any, Dict, int], 'Component'] = None,
        resizeable: bool = True,
        visible: bool = True,
        editable: bool = False,
        editor: str = 'text',
        validator: Callable[[Any, Dict, int], Union[bool, str]] = None,
        filterable: bool = False,
        filter_options: List = None,
        filter_func: Callable[[Any, Any], bool] = None,
        draggable: bool = False,
        conditional_format: Dict = None,
    ):
        """
        Args:
            key: 字段名
            title: 列标题
            width: 列宽
            width_mode: 列宽模式 fixed/auto/min/max
            min_width: 最小宽度约束
            max_width: 最大宽度约束
            align: 对齐方式 left/center/right
            sortable: 是否可排序
            cell_type: 单元格类型 text/link/progress/checkbox/radio/sequence/image
            cell_format: 单元格内容格式化 (value) -> str
            field_format: 字段格式化 (value, row_data, row_idx) -> str
            custom_style: 自定义样式，返回 dict
            custom_render: 自定义渲染，返回 Component 实例
            resizeable: 是否允许手动调整列宽
            visible: 列是否可见
            editable: 单元格是否可编辑
            editor: 编辑器类型 text/number/select/date
            validator: 校验函数
            filterable: 是否可筛选
            filter_options: 筛选选项列表
            filter_func: 自定义筛选函数
            draggable: 是否允许拖拽列标题
            conditional_format: 条件格式化配置
        """
        self.key = key
        self.title = title
        self.width = width
        self.width_mode = width_mode
        self.min_width = min_width
        self.max_width = max_width
        self.align = align
        self.sortable = sortable
        self.cell_type = cell_type
        self.cell_format = cell_format
        self.field_format = field_format
        self.custom_style = custom_style
        self.custom_render = custom_render
        self.resizeable = resizeable
        self.visible = visible
        self.editable = editable
        self.editor = editor
        self.validator = validator
        self.filterable = filterable
        self.filter_options = filter_options
        self.filter_func = filter_func
        self.draggable = draggable
        self.conditional_format = conditional_format

    @property
    def align(self) -> TableColumnAlign:
        return self._align

    @align.setter
    def align(self, value):
        self._align = Component.convert_enum(value, TableColumnAlign)

    @property
    def width_mode(self) -> TableColumnWidthMode:
        return self._width_mode

    @width_mode.setter
    def width_mode(self, value):
        self._width_mode = Component.convert_enum(value, TableColumnWidthMode)

    @property
    def cell_type(self):
        return self._cell_type

    @cell_type.setter
    def cell_type(self, value):
        if value is None:
            from ...enums import TableCellType
            self._cell_type = TableCellType.TEXT
        else:
            from ...enums import TableCellType
            self._cell_type = Component.convert_enum(value, TableCellType)

    def format_value(self, value: Any, row_data: Dict, row_idx: int) -> str:
        """统一格式化入口：优先 field_format，其次 cell_format，最后 str(value)"""
        if self.field_format is not None:
            try:
                return self.field_format(value, row_data, row_idx)
            except TypeError:
                return self.field_format(value)
        if self.cell_format is not None:
            return self.cell_format(value)
        return '' if value is None else str(value)

# ===== VirtualTableDataMixin =====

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



# ===== Sort Helpers & VirtualTableSortMixin =====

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



# ===== VirtualTableFilterMixin =====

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



# ===== VirtualTablePaginationMixin =====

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



# ===== VirtualTableSelectionMixin =====

class VirtualTableSelectionMixin:
    """选择 + checkbox mixin for VirtualTable"""

    @property
    def frozen_col_count(self) -> int:
        return self._frozen_col_count


    @frozen_col_count.setter
    def frozen_col_count(self, value: int):
        self._frozen_col_count = max(0, value)
        self.request_layout()


    @property
    def frozen_row_count(self) -> int:
        return self._frozen_row_count


    @frozen_row_count.setter
    def frozen_row_count(self, value: int):
        self._frozen_row_count = max(0, value)
        self.request_layout()


    @property
    def select_mode(self) -> TableSelectMode:
        return self._select_mode


    @select_mode.setter
    def select_mode(self, value: Union[TableSelectMode, str]):
        self._select_mode = self.convert_enum(value, TableSelectMode)
        self._selected_keys.clear()
        self._selected_cells.clear()
        self.request_repaint()


    @property
    def on_select(self) -> Optional[Callable]:
        return self._on_select


    def select_cell(self, row: int, col: int):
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


    def select_cells(self, ranges: List[Dict]):
        """编程式范围选中"""
        if self._select_mode == TableSelectMode.NONE:
            return
        for r in ranges:
            sr, er = r['start']['row'], r['end']['row']
            sc, ec = r['start']['col'], r['end']['col']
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


    def clear_selected(self):
        """清除所有选中"""
        self._selected_keys.clear()
        self._selected_cells.clear()
        self.request_repaint()
        self._fire_select_event()


    def get_selected_cells(self) -> List[Tuple[int, int]]:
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


    def get_selected_rows(self) -> List[int]:
        """获取选中的行索引列表（返回显示索引）"""
        result = []
        for display_idx in range(self._get_total_row_count()):
            data_idx = self._resolve_row_index(display_idx)
            key = self._get_row_key(data_idx)
            if key in self._selected_keys:
                result.append(display_idx)
        return result


    def _fire_select_event(self):
        if self._on_select:
            if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
                self._on_select({'rows': self.get_selected_rows(), 'keys': list(self._selected_keys)})
            else:
                self._on_select({'cells': self.get_selected_cells()})

    # ===== 分页 =====


    def _handle_selection(self, row_idx: int, col_idx: int):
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


    def get_visible_columns(self) -> List:
        """获取可见列列表"""
        return [col for col in self._columns if col.visible]

    # ===== 密度切换 =====


    def _is_cell_selected(self, row: int, col: int) -> bool:
        """判断单元格是否被选中"""
        data_idx = self._resolve_row_index(row)
        key = self._get_row_key(data_idx)
        if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
            return key in self._selected_keys
        if self._select_mode == TableSelectMode.CELL:
            return (key, col) in self._selected_cells
        return False


    def _get_checkbox_col_state(self, col: TableColumn) -> Tuple[int, int]:
        """获取 checkbox 列的选择状态（带缓存，O(1) 命中）

        Returns:
            (checked_count, total_count)
        """
        total = self._get_total_row_count()
        # 签名：数据行数 + 数据对象 id + 排序/筛选状态 + 分页偏移（任一变化则失效）
        sig = (total, id(self._data),
               len(self._filtered_indices) if self._filtered_indices is not None else -1,
               len(self._sorted_indices) if self._sorted_indices is not None else -1,
               self._get_page_offset())
        if (self._checkbox_cache_signature != sig
                or col.key not in self._checkbox_counts_cache):
            # 重算该列
            checked = sum(
                1 for i in range(total)
                if (rd := self._get_row_data(i)) is not None and rd.get(col.key)
            )
            # 整体签名变化时清空全部列缓存
            if self._checkbox_cache_signature != sig:
                self._checkbox_counts_cache.clear()
                self._checkbox_cache_signature = sig
            self._checkbox_counts_cache[col.key] = (checked, total)
        return self._checkbox_counts_cache[col.key]


    def _render_header_checkbox(self, context: IGraphicsContext, col: TableColumn,
                                cx: float, header_y: float, col_width: float, row_height: float):
        """渲染表头全选复选框"""
        checked_count, total = self._get_checkbox_col_state(col)
        box_size = self._CHECKBOX_SIZE
        box_x = cx + (col_width - box_size) / 2
        box_y = header_y + (row_height - box_size) / 2

        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)
        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        primary_color = Color.from_tuple(primary_rgb)

        if checked_count == total and total > 0:
            # 全选：填充 + 勾选
            context.draw_rectangle(
                Rect(box_x, box_y, box_size, box_size),
                fill_color=primary_color, radius=3
            )
            # 勾选标记 (✓)
            check_font = Font(size=11, weight=700)
            check_rect = Rect(box_x, box_y, box_size, box_size)
            white = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white))
            context.draw_text('✓', check_rect, check_font, white)
        elif checked_count > 0:
            # 部分选中：填充 + 横线
            context.draw_rectangle(
                Rect(box_x, box_y, box_size, box_size),
                fill_color=primary_color, radius=3
            )
            mid_y = box_y + box_size / 2
            context.draw_line(box_x + 4, mid_y, box_x + box_size - 4, mid_y,
                              Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)), 2)
        else:
            # 全未选：边框
            context.draw_rectangle(
                Rect(box_x, box_y, box_size, box_size),
                fill_color=Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)),
                border_color=border_color, border_width=1, radius=3
            )


    def _toggle_checkbox_all(self, col: TableColumn):
        """表头 checkbox 点击：全选或全不选"""
        checked_count, total = self._get_checkbox_col_state(col)
        # 如果全部选中则取消全选，否则全选
        new_val = checked_count < total
        for i in range(self._get_total_row_count()):
            row_data = self._get_row_data(i)
            if row_data is not None:
                old_val = row_data.get(col.key, False)
                if old_val != new_val:
                    self.set_cell_value(
                        self._columns.index(col), i, new_val
                    )
                    data_idx = self._resolve_row_index(i)
                    self._edit_history.append({
                        'row_key': self._get_row_key(data_idx),
                        'col_key': col.key,
                        'old_value': old_val,
                        'new_value': new_val,
                    })
        self.request_repaint()



# ===== VirtualTableEditMixin =====

class VirtualTableEditMixin:
    """编辑器 + 撤销重做 mixin for VirtualTable"""

    @property
    def on_cell_edit(self) -> Optional[Callable]:
        return self._on_cell_edit

    # ===== 可变配置 =====

    def get_cell_value(self, col: int, row: int) -> Any:
        """获取指定单元格的值"""
        if col < 0 or col >= len(self._columns):
            return None
        row_data = self._get_row_data(row)
        if row_data is None:
            return None
        return row_data.get(self._columns[col].key)


    def set_cell_value(self, col: int, row: int, value: Any):
        """设置指定单元格的值（仅 data 模式）"""
        if not self._data:
            return
        real_index = self._resolve_row_index(row)
        if 0 <= real_index < len(self._data) and 0 <= col < len(self._columns):
            col_key = self._columns[col].key
            old_val = self._data[real_index].get(col_key)
            self._data[real_index][col_key] = value
            self._invalidate_col_widths()
            # 增量更新 checkbox 计数缓存（避免全表重扫）
            if (col_key in self._checkbox_counts_cache
                    and bool(old_val) != bool(value)):
                ck, tt = self._checkbox_counts_cache[col_key]
                self._checkbox_counts_cache[col_key] = (ck + (1 if value else -1), tt)
            self.request_repaint()


    def scroll_to_cell(self, col: int, row: int):
        """滚动到指定单元格位置（支持动态行高）"""
        total = self._get_total_row_count()
        if row < 0 or row >= total:
            return
        # 动态行高：用累积偏移
        if self._row_height_func is not None:
            self._ensure_row_heights_cache(total)
            target_offset = self._get_row_y_position(row)
            row_h = self._get_row_height_at(row)
        else:
            target_offset = row * self._row_height
            row_h = self._row_height

        viewport_body_height = self.height - self._header_height - self._summary_height
        # 确保目标行完整可见
        if target_offset < self.scroll_offset:
            self.scroll_offset = target_offset
        elif target_offset + row_h > self.scroll_offset + viewport_body_height:
            self.scroll_offset = target_offset + row_h - viewport_body_height
        self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))
        self.request_layout()
        self.request_repaint()

    # ===== 事件处理 =====


    def _start_editing(self, row_idx: int, col_idx: int):
        """开始编辑单元格，创建对应的编辑器组件"""
        col = self._columns[col_idx]
        row_data = self._get_row_data(row_idx)
        if row_data is None:
            return
        old_value = row_data.get(col.key, '')
        self._editing_cell = (row_idx, col_idx)
        self._editing_value = '' if old_value is None else str(old_value)
        self._edit_error = None
        self._focused_cell = (row_idx, col_idx)

        # 根据列配置创建编辑器组件
        self._editor_component = self._create_editor_component(col, old_value)
        self.request_repaint()


    def _create_editor_component(self, col: TableColumn, old_value: Any):
        """根据列的 editor 类型创建对应的编辑器组件

        支持的 editor 类型:
        - text: Input 文本输入框（默认）
        - number: Input 文本输入框（数字校验）
        - select: Select 下拉选择（需配合 filter_options）
        - date: Input 文本输入框（日期字符串）
        """
        from ...form.input import Input
        from ...form.select import Select, SelectOption

        editor_type = col.editor or 'text'
        old_str = '' if old_value is None else str(old_value)

        if editor_type == 'select' and col.filter_options:
            # 下拉选择编辑器
            options = []
            for opt in col.filter_options:
                if isinstance(opt, (tuple, list)):
                    options.append(SelectOption(label=str(opt[0]), value=opt[1]))
                elif isinstance(opt, dict):
                    options.append(SelectOption(
                        label=str(opt.get('label', opt.get('value', ''))),
                        value=opt.get('value')
                    ))
                else:
                    options.append(SelectOption(label=str(opt), value=opt))

            def on_select_change(value):
                self._editing_value = '' if value is None else str(value)
                self._commit_edit()

            editor = Select(
                options=options,
                value=old_value,
                on_change=on_select_change,
                borderless=True,
            )
            return editor
        else:
            # 文本/数字/日期编辑器都使用 Input
            def on_input_change(text):
                self._editing_value = text
                self._edit_error = None

            def on_input_submit(text):
                self._editing_value = text
                self._commit_edit()

            editor = Input(
                text=old_str,
                borderless=True,
                on_change=on_input_change,
                on_submit=on_input_submit,
            )
            return editor


    def _commit_edit(self):
        """提交编辑（校验并保存）"""
        if self._editing_cell is None:
            return
        row_idx, col_idx = self._editing_cell
        col = self._columns[col_idx]
        row_data = self._get_row_data(row_idx)
        if row_data is None:
            self._cancel_edit()
            return

        data_idx = self._resolve_row_index(row_idx)
        row_key = self._get_row_key(data_idx)
        old_value = row_data.get(col.key, '')

        # 类型转换
        new_value = self._editing_value
        if col.editor == 'number':
            try:
                new_value = float(new_value) if '.' in new_value else int(new_value)
            except ValueError:
                self._edit_error = '请输入有效数字'
                self.request_repaint()
                return

        # 校验
        if col.validator is not None:
            try:
                result = col.validator(new_value, row_data, row_idx)
                if result is False:
                    self._edit_error = '校验失败'
                    self.request_repaint()
                    return
                elif isinstance(result, str):
                    self._edit_error = result
                    self.request_repaint()
                    return
            except Exception as e:
                self._edit_error = str(e)
                self.request_repaint()
                return

        # 保存到历史栈（用于撤销）
        self._edit_history.append({
            'row_key': row_key,
            'col_key': col.key,
            'old_value': old_value,
            'new_value': new_value,
        })
        self._redo_history.clear()

        # 更新数据
        row_data[col.key] = new_value
        self._editing_cell = None
        self._editing_value = ''
        self._edit_error = None
        self._editor_component = None
        self._invalidate_sort()
        self.request_repaint()

        # 触发回调
        if self._on_cell_edit:
            self._on_cell_edit(row_key, col.key, new_value, old_value, row_data)


    def _cancel_edit(self):
        """取消编辑"""
        self._editing_cell = None
        self._editing_value = ''
        self._edit_error = None
        self._editor_component = None
        self.request_repaint()


    def undo_edit(self):
        """撤销上一次编辑"""
        if not self._edit_history:
            return
        action = self._edit_history.pop()
        row_key = action['row_key']
        col_key = action['col_key']
        old_value = action['old_value']
        new_value = action['new_value']

        data_idx = self._get_data_index_by_key(row_key)
        if 0 <= data_idx < len(self._data):
            current_value = self._data[data_idx].get(col_key)
            self._data[data_idx][col_key] = old_value
            self._redo_history.append({
                'row_key': row_key,
                'col_key': col_key,
                'old_value': old_value,
                'new_value': current_value,
            })
            self._invalidate_sort()
            self.request_repaint()
            if self._on_cell_edit:
                self._on_cell_edit(row_key, col_key, old_value, new_value, self._data[data_idx])


    def redo_edit(self):
        """重做上一次撤销的编辑"""
        if not self._redo_history:
            return
        action = self._redo_history.pop()
        row_key = action['row_key']
        col_key = action['col_key']
        old_value = action['old_value']
        new_value = action['new_value']

        data_idx = self._get_data_index_by_key(row_key)
        if 0 <= data_idx < len(self._data):
            current_value = self._data[data_idx].get(col_key)
            self._data[data_idx][col_key] = new_value
            self._edit_history.append({
                'row_key': row_key,
                'col_key': col_key,
                'old_value': current_value,
                'new_value': new_value,
            })
            self._invalidate_sort()
            self.request_repaint()
            if self._on_cell_edit:
                self._on_cell_edit(row_key, col_key, new_value, old_value, self._data[data_idx])


    def _render_editor(self, context: IGraphicsContext, cx: float, row_y: float,
                       col_width: float, row_height: float):
        """渲染单元格编辑器（使用现有 Input/Select 组件）"""
        if self._editing_cell is None:
            return

        # 编辑框背景
        edit_bg = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white))
        context.draw_rectangle(Rect(cx, row_y, col_width, row_height), fill_color=edit_bg)

        # 编辑框边框（蓝色聚焦）
        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        border_color = Color.from_tuple(primary_rgb)
        context.draw_rectangle(
            Rect(cx, row_y, col_width, row_height),
            fill_color=None, border_color=border_color, border_width=2
        )

        # 使用编辑器组件渲染
        if self._editor_component is not None:
            # 设置位置和尺寸
            self._editor_component.x = cx + 2
            self._editor_component.y = row_y + 2
            try:
                constraints = BoxConstraints(
                    min_width=max(1, col_width - 4),
                    max_width=max(1, col_width - 4),
                    min_height=max(1, row_height - 4),
                    max_height=max(1, row_height - 4),
                )
                self._editor_component.layout(constraints)
            except Exception as e:
                logger.debug(f"editor component layout 失败: {e}")
            # 裁剪区域
            context.save_clip()
            context.clip_rect(cx, row_y, col_width, row_height)
            try:
                self._editor_component.render(context)
            except Exception as e:
                logger.debug(f"editor component render 失败: {e}")
            context.restore_clip()

        # 校验错误提示
        if self._edit_error:
            error_font = Font(size=10)
            error_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.danger))
            error_rect = Rect(cx + 2, row_y + row_height - 12, col_width - 4, 10)
            context.draw_text(self._edit_error, error_rect, error_font, error_color)

    # ===== 键盘导航 =====


    def _render_editor_overlay(self, context: IGraphicsContext, col_widths: List[float],
                               offset_x: float = 0):
        """渲染编辑器覆盖层"""
        if self._editing_cell is None:
            return
        row_idx, col_idx = self._editing_cell
        if col_idx < 0 or col_idx >= len(col_widths):
            return

        cx = self.x + offset_x
        for i in range(col_idx):
            cx += col_widths[i]
        row_y = self.y + self._header_height + self._get_row_y_position(row_idx) - self.scroll_offset

        self._render_editor(context, cx, row_y, col_widths[col_idx], self._row_height)



# ===== VirtualTableClipboardMixin =====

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



# ===== VirtualTableEventsMixin =====

class VirtualTableEventsMixin:
    """事件处理 mixin for VirtualTable"""

    @property
    def on_row_click(self) -> Optional[Callable]:
        return self._on_row_click


    @property
    def on_cell_click(self) -> Optional[Callable]:
        return self._on_cell_click


    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y
        local_x = event.mouse.x - abs_x

        # 处理列宽拖拽调整
        if self._resize_col_idx is not None:
            delta = local_x - self._resize_start_x
            new_width = max(40, self._resize_start_width + delta)
            col_key = self._columns[self._resize_col_idx].key
            self._manual_widths[col_key] = new_width
            self._invalidate_col_widths()
            self.request_layout()
            self.request_repaint()
            return

        old_hovered_row = self._hovered_row
        old_hovered_col = self._hovered_col
        old_divider = self._hovered_divider

        if local_y < self._header_height:
            self._hovered_row = -1
            # 检查表头列悬停和分割线悬停
            col_widths = self._get_col_widths(self.width)
            h_offset = self._get_h_scroll_offset()
            cx = -h_offset  # 使用组件相对坐标（local_x 是组件相对坐标）
            self._hovered_col = -1
            self._hovered_divider = None

            # 优先检查分割线（宽度 6 像素的检测区域）
            for i, w in enumerate(col_widths):
                divider_x = cx + w
                if abs(local_x - divider_x) <= self._RESIZE_HIT_RADIUS and i < len(self._columns):
                    col = self._columns[i]
                    if col.resizeable:
                        self._hovered_divider = i
                        break
                if cx <= local_x < cx + w:
                    self._hovered_col = i
                cx += w

            # 设置光标
            if self._hovered_divider is not None:
                self.set_cursor(CursorType.SIZE_WE)
            elif self._hovered_col >= 0:
                self.set_cursor(CursorType.HAND)
            else:
                self.set_cursor(CursorType.ARROW)
        else:
            self._hovered_col = -1
            self._hovered_divider = None
            row_idx = self._get_row_idx_at_y(local_y)
            total = self._get_total_row_count()
            if 0 <= row_idx < total:
                self._hovered_row = row_idx
                # 检查是否需要显示 tooltip
                self._check_tooltip_needed(row_idx, local_x, local_y)
            else:
                self._hovered_row = -1
                self._hide_tooltip()
            self.set_cursor(CursorType.ARROW)

        if (self._hovered_row != old_hovered_row or
                self._hovered_col != old_hovered_col or
                self._hovered_divider != old_divider):
            self.request_repaint()


    def _handle_mouse_leave(self, event):
        if (self._hovered_row != -1 or self._hovered_col != -1 or
                self._hovered_divider is not None):
            self._hovered_row = -1
            self._hovered_col = -1
            self._hovered_divider = None
            self.set_cursor(CursorType.ARROW)
            self._hide_tooltip()
            self.request_repaint()


    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y
        local_x = event.mouse.x - abs_x

        # 关闭右键菜单（点击任意位置）
        if self._context_menu is not None:
            self.close_context_menu()

        # 检查是否点击在分割线上（开始拖拽调整列宽）
        if local_y < self._header_height and self._hovered_divider is not None:
            col_idx = self._hovered_divider
            col_widths = self._get_col_widths(self.width)
            self._resize_col_idx = col_idx
            self._resize_start_x = local_x
            self._resize_start_width = col_widths[col_idx]
            return

        col_widths = self._get_col_widths(self.width)
        clicked_col = self._hit_test_col(local_x)

        if local_y < self._header_height:
            # 表头点击 - 排序 或 全选复选框
            if clicked_col >= 0 and clicked_col < len(self._columns):
                col = self._columns[clicked_col]
                if col.cell_type == TableCellType.CHECKBOX:
                    self._toggle_checkbox_all(col)
                    return
                if col.sortable:
                    self._toggle_sort(col.key)
            return

        row_idx = self._get_row_idx_at_y(local_y)
        total = self._get_total_row_count()
        if row_idx < 0 or row_idx >= total:
            return

        # 设置焦点单元格
        if clicked_col >= 0:
            self._focused_cell = (row_idx, clicked_col)

        # 选择处理
        if self._select_mode != TableSelectMode.NONE:
            self._handle_selection(row_idx, clicked_col)

        # 单元格点击回调
        if clicked_col >= 0 and self._on_cell_click:
            cell_value = self.get_cell_value(clicked_col, row_idx)
            self._on_cell_click(row_idx, clicked_col, cell_value)

        # 行点击回调
        row_data = self._get_row_data(row_idx)
        if row_data is not None and self._on_row_click:
            self._on_row_click(row_idx, row_data)

        # checkbox/radio 点击切换
        if clicked_col >= 0:
            col = self._columns[clicked_col]
            cell_type = col.cell_type
            if cell_type == TableCellType.CHECKBOX:
                row_data = self._get_row_data(row_idx)
                if row_data is not None:
                    current = row_data.get(col.key, False)
                    new_val = not current if isinstance(current, bool) else True
                    self.set_cell_value(clicked_col, row_idx, new_val)
                    # 添加编辑历史（用于撤销/重做）
                    data_idx = self._resolve_row_index(row_idx)
                    self._edit_history.append({
                        'row_key': self._get_row_key(data_idx),
                        'col_key': col.key,
                        'old_value': current,
                        'new_value': new_val,
                    })
                    self.request_repaint()
            elif cell_type == TableCellType.RADIO:
                row_data = self._get_row_data(row_idx)
                if row_data is not None:
                    # 同一列的 radio 互斥：清除同列其他行的选中
                    for i in range(self._get_total_row_count()):
                        rd = self._get_row_data(i)
                        if rd is not None and rd.get(col.key):
                            rd[col.key] = False
                    self.set_cell_value(clicked_col, row_idx, True)
                    data_idx = self._resolve_row_index(row_idx)
                    self._edit_history.append({
                        'row_key': self._get_row_key(data_idx),
                        'col_key': col.key,
                        'old_value': False,
                        'new_value': True,
                    })
                    self.request_repaint()


    def _handle_mouse_up(self, event):
        if self._resize_col_idx is not None:
            self._resize_col_idx = None
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()


    def _handle_double_click(self, event):
        """双击进入编辑模式"""
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y
        local_x = event.mouse.x - abs_x

        if local_y < self._header_height:
            return

        # 使用统一的列命中方法（考虑水平滚动偏移，相对坐标基准）
        clicked_col = self._hit_test_col(local_x)

        if clicked_col < 0 or clicked_col >= len(self._columns):
            return

        col = self._columns[clicked_col]
        if not col.editable:
            return

        row_idx = self._get_row_idx_at_y(local_y)
        total = self._get_total_row_count()
        if row_idx < 0 or row_idx >= total:
            return

        self._start_editing(row_idx, clicked_col)


    def _handle_key_down(self, event):
        """键盘事件处理：编辑、导航、复制粘贴、撤销重做"""
        if not hasattr(event, 'key') or not event.key:
            return

        key = event.key.lower() if isinstance(event.key, str) else ''
        ctrl = getattr(event, 'ctrl', False) or getattr(event, 'control', False)

        # 编辑模式下的键盘处理
        if self._editing_cell is not None:
            self._handle_edit_key(event, key, ctrl)
            return

        # 全局快捷键
        if ctrl and key == 'z':
            self.undo_edit()
            return
        if ctrl and key in ('y', 'z') and getattr(event, 'shift', False):
            self.redo_edit()
            return
        if ctrl and key == 'c':
            self._copy_selection()
            return
        if ctrl and key == 'v':
            self._paste_clipboard()
            return

        # 键盘导航
        if self._keyboard_navigation_enabled and self._focused_cell is not None:
            self._handle_navigation_key(event, key)


    def _handle_edit_key(self, event, key: str, ctrl: bool):
        """编辑模式下的键盘处理 - 委托给编辑器组件处理"""
        if key == 'enter':
            # 回车提交（Input 的 on_submit 会触发 _commit_edit）
            if self._editor_component is not None and hasattr(self._editor_component, '_on_submit'):
                # 先同步编辑器内的文本到 _editing_value
                if hasattr(self._editor_component, 'text'):
                    self._editing_value = self._editor_component.text
            self._commit_edit()
        elif key == 'escape':
            self._cancel_edit()
        else:
            # 其他键盘事件委托给编辑器组件处理
            if self._editor_component is not None:
                try:
                    # 将事件转发给编辑器组件
                    self._editor_component.handle_event(event)
                    # 同步编辑器内的文本
                    if hasattr(self._editor_component, 'text'):
                        self._editing_value = self._editor_component.text
                except Exception as e:
                    logger.debug(f"editor component key handling 失败: {e}")
            self.request_repaint()


    def _handle_navigation_key(self, event, key: str):
        """键盘导航：方向键移动焦点"""
        row, col = self._focused_cell
        total_rows = self._get_total_row_count()
        total_cols = len(self._columns)

        if key in ('arrowup', 'up'):
            row = max(0, row - 1)
        elif key in ('arrowdown', 'down'):
            row = min(total_rows - 1, row + 1)
        elif key in ('arrowleft', 'left'):
            col = max(0, col - 1)
        elif key in ('arrowright', 'right'):
            col = min(total_cols - 1, col + 1)
        elif key == 'enter':
            # Enter 进入编辑
            if col < total_cols and self._columns[col].editable:
                self._start_editing(row, col)
                return
        elif key == ' ' or key == 'space':
            # Space 切换选择
            if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
                self._handle_selection(row, col)
            return
        elif key == 'f2':
            # F2 进入编辑
            if col < total_cols and self._columns[col].editable:
                self._start_editing(row, col)
            return
        else:
            return

        self._focused_cell = (row, col)

        # 滚动到焦点单元格
        self.scroll_to_cell(col, row)

        # 更新选择
        if self._select_mode == TableSelectMode.ROW:
            self._selected_keys.clear()
            data_idx = self._resolve_row_index(row)
            key_val = self._get_row_key(data_idx)
            if key_val is not None:
                self._selected_keys.add(key_val)
            self._fire_select_event()

        self.request_repaint()

    # ===== 右键菜单 =====


    def _handle_right_click(self, event):
        """右键点击显示上下文菜单"""
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y
        local_x = event.mouse.x - abs_x

        if local_y < self._header_height:
            return

        # 使用统一的列命中方法（考虑水平滚动偏移，相对坐标基准）
        clicked_col = self._hit_test_col(local_x)

        row_idx = self._get_row_idx_at_y(local_y)
        total = self._get_total_row_count()
        if row_idx < 0 or row_idx >= total:
            return

        self._context_menu = {
            'x': local_x,
            'y': local_y,
            'row_idx': row_idx,
            'col_idx': clicked_col,
        }
        self._focused_cell = (row_idx, max(0, clicked_col))
        self.request_repaint()


    def close_context_menu(self):
        """关闭右键菜单"""
        if self._context_menu is not None:
            self._context_menu = None
            self.request_repaint()

    # ===== 复制粘贴 =====


    def _handle_mouse_wheel(self, event):
        if hasattr(event, 'mouse') and event.mouse:
            delta = event.mouse.wheel_delta if hasattr(event.mouse, 'wheel_delta') else 0
            # Shift+滚轮 → 水平滚动
            shift_pressed = hasattr(event, 'keyboard') and event.keyboard and getattr(event.keyboard, 'shift', False)
            if not shift_pressed and hasattr(event, 'modifiers') and event.modifiers:
                shift_pressed = getattr(event.modifiers, 'shift', False)

            if delta != 0:
                scroll_distance = int(delta / 120 * self._WHEEL_STEP)
                if shift_pressed and self._h_max_scroll > 0:
                    # 水平滚动
                    self._h_scroll_offset = max(0, min(self._h_scroll_offset - scroll_distance, self._h_max_scroll))
                else:
                    # 垂直滚动
                    self.scroll_offset -= scroll_distance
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


    def _on_h_scrollbar_scroll(self, offset: int):
        """水平滚动条回调"""
        self._h_scroll_offset = offset
        if self._h_scrollbar:
            self._h_scrollbar.notify_scroll_active()
        self.request_layout()
        self.request_repaint()

    # ===== 布局 =====


    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self.scrollbar and self.scrollbar.visible:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        # 水平滚动条
        if self._h_scrollbar and self._h_scrollbar.visible and self._h_max_scroll > 0:
            child_x = x - self._h_scrollbar.offset_x
            child_y = y - self._h_scrollbar.offset_y
            result = self._h_scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        return self


    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)


# ===== VirtualTableRenderMixin =====

class VirtualTableRenderMixin:
    """渲染入口 + 坐标缓存 + 布局 mixin for VirtualTable"""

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
    def row_height(self) -> float:
        return self._row_height


    @row_height.setter
    def row_height(self, value: float):
        self._row_height = value
        self.request_layout()


    @property
    def effective_row_height_mode(self) -> str:
        """当前生效的行高策略：'fixed' | 'dynamic'"""
        return 'dynamic' if self._row_height_func is not None else 'fixed'


    def effective_row_height_at(self, row_idx: int) -> float:
        """获取指定行的生效行高（统一出口，封装 _get_row_height_at）

        render / layout 代码应使用此方法，不直接访问 _row_height_func。
        """
        if self._row_height_func is not None:
            return self._get_row_height_at(row_idx)
        return self._row_height


    @property
    def header_height(self) -> float:
        return self._header_height


    @header_height.setter
    def header_height(self, value: float):
        self._header_height = value
        self.request_layout()


    @property
    def default_column_width(self) -> float:
        return self._default_column_width


    @default_column_width.setter
    def default_column_width(self, value: float):
        self._default_column_width = value
        self._invalidate_col_widths()
        self.request_layout()


    @property
    def tooltip_enabled(self) -> bool:
        return self._tooltip_enabled


    @tooltip_enabled.setter
    def tooltip_enabled(self, value: bool):
        self._tooltip_enabled = value


    @property
    def width_mode(self) -> TableWidthMode:
        return self._width_mode


    @width_mode.setter
    def width_mode(self, value: Union[TableWidthMode, str]):
        self._width_mode = self.convert_enum(value, TableWidthMode)
        self._invalidate_col_widths()
        self.request_layout()


    @property
    def summary(self):
        return self._summary_config


    @summary.setter
    def summary(self, value):
        self._summary_config = value
        self._summary_height = (value or {}).get('height', self._row_height) if value else 0
        self.request_layout()


    @property
    def header_groups(self):
        return self._header_groups


    @header_groups.setter
    def header_groups(self, value):
        self._header_groups = value
        self._header_levels = self._calc_header_levels(value) if value else 1
        self.request_layout()


    @property
    def ellipsis(self) -> bool:
        return self._ellipsis


    @ellipsis.setter
    def ellipsis(self, value: bool):
        if self._ellipsis != value:
            self._ellipsis = value
            self.request_repaint()


    def _invalidate_col_widths(self):
        """标记列宽缓存失效（仅在影响宽度的输入变化时调用）

        滚动 / 排序 / 筛选 / 分页 不应调用此方法（它们不影响列宽输入）。
        """
        self._col_widths_dirty = True


    def _get_col_widths(self, available_width: float) -> List[float]:
        # 缓存有效：未脏 + 可用宽度未变
        if (self._col_widths_cache is not None
                and not self._col_widths_dirty
                and self._col_widths_input_w == available_width):
            return self._col_widths_cache

        if self._width_mode == TableWidthMode.ADAPTIVE:
            widths = self._compute_adaptive_widths(available_width)
        elif self._width_mode == TableWidthMode.AUTO:
            widths = self._compute_auto_widths(available_width)
        else:
            widths = self._compute_fixed_widths(available_width)

        # 应用手动调整的列宽
        for i, col in enumerate(self._columns):
            if col.key in self._manual_widths:
                widths[i] = self._manual_widths[col.key]

        self._col_widths_cache = widths
        self._col_widths_dirty = False
        self._col_widths_input_w = available_width
        return widths


    def _compute_fixed_widths(self, available_width: float) -> List[float]:
        """固定模式: 按列的 width_mode 计算, 剩余空间分配给 MIN 模式列"""
        widths = []
        remaining = available_width
        flexible_indices = []  # MIN 模式的列, 吸收剩余空间

        for i, col in enumerate(self._columns):
            mode = col.width_mode
            default_w = self._default_column_width

            if mode == TableColumnWidthMode.MIN:
                min_w = col.width if col.width is not None else default_w
                if col.min_width is not None:
                    min_w = max(min_w, col.min_width)
                widths.append(min_w)
                remaining -= min_w
                flexible_indices.append(i)
            elif mode == TableColumnWidthMode.AUTO:
                w = self._estimate_content_width(col)
                if col.min_width is not None:
                    w = max(w, col.min_width)
                if col.max_width is not None:
                    w = min(w, col.max_width)
                widths.append(w)
                remaining -= w
            elif mode == TableColumnWidthMode.MAX:
                w = self._estimate_content_width(col)
                if col.width is not None:
                    w = min(w, col.width)
                if col.min_width is not None:
                    w = max(w, col.min_width)
                widths.append(w)
                remaining -= w
            else:  # FIXED
                w = col.width if col.width is not None else default_w
                widths.append(w)
                remaining -= w

        # 将剩余空间分配给 MIN 模式列
        if flexible_indices and remaining > 0:
            extra = remaining / len(flexible_indices)
            for i in flexible_indices:
                widths[i] += extra
        elif not flexible_indices:
            # 没有弹性列时, 将剩余空间分配给未指定宽度的 FIXED 列
            unspecified = [i for i, col in enumerate(self._columns)
                           if col.width is None and col.width_mode == TableColumnWidthMode.FIXED]
            if unspecified and remaining > 0:
                avg = remaining / len(unspecified)
                for i in unspecified:
                    widths[i] += avg

        return widths


    def _compute_adaptive_widths(self, available_width: float) -> List[float]:
        """自适应模式: 按比例分配容器宽度"""
        total_weight = 0
        weights = []
        for col in self._columns:
            w = col.width or self._default_column_width
            weights.append(w)
            total_weight += w

        if total_weight == 0:
            n = len(self._columns) or 1
            return [available_width / n] * len(self._columns)

        widths = []
        for w in weights:
            widths.append(available_width * w / total_weight)
        return widths


    def _compute_auto_widths(self, available_width: float) -> List[float]:
        """自动模式: 按内容计算宽度"""
        widths = []
        for col in self._columns:
            if col.width is not None and col.width_mode == TableColumnWidthMode.FIXED:
                widths.append(col.width)
                continue
            w = self._estimate_content_width(col)
            if col.min_width is not None:
                w = max(w, col.min_width)
            if col.max_width is not None:
                w = min(w, col.max_width)
            widths.append(w)
        return widths


    def _measure_text(self, text: str) -> float:
        """估算文本像素宽度（区分 ASCII / CJK / 数字）

        优先使用渲染器 measure_text（若可用），否则按字符类型加权。
        render 阶段有 context，但 layout / event 阶段没有，
        因此这里保留估算，render 阶段可选用 context.measure_text。
        """
        if not text:
            return 0.0
        text = str(text)
        width = 0.0
        for ch in text:
            cp = ord(ch)
            if cp < 0x80:  # ASCII
                width += self._ASCII_CHAR_W
            elif 0x4E00 <= cp <= 0x9FFF:  # CJK 统一汉字
                width += self._CJK_CHAR_W
            elif 0x3000 <= cp <= 0x303F or 0xFF00 <= cp <= 0xFFEF:  # 全角标点/符号
                width += self._CJK_CHAR_W
            else:
                # 其他非 ASCII 按 CJK 处理（保守偏大）
                width += self._CJK_CHAR_W
        return width


    def _get_body_font(self) -> Font:
        """获取正文字体（缓存实例，主题变更时通过 _on_theme_change 刷新）"""
        if self._body_font_cache is None:
            self._body_font_cache = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
        return self._body_font_cache


    def _align_text_offset(self, align: 'TableColumnAlign',
                           content_w: float, text_w: float) -> float:
        """计算文本在内容区内的 x 偏移量（按对齐方式）

        Args:
            align: 对齐方式
            content_w: 单元格内容区宽度
            text_w: 文本像素宽度

        Returns:
            文本相对内容区左边缘的 x 偏移
        """
        if align == TableColumnAlign.CENTER:
            return max(0, (content_w - text_w) / 2)
        elif align == TableColumnAlign.RIGHT:
            return max(0, content_w - text_w)
        else:
            return 0.0


    def _get_col_at(self, local_x: float) -> int:
        """根据相对坐标定位列索引（考虑水平滚动偏移）

        Args:
            local_x: 相对组件左上角的 x 坐标
        Returns:
            列索引，未命中返回 -1
        """
        col_widths = self._get_col_widths(self.width)
        h_offset = self._get_h_scroll_offset()
        cx = -h_offset
        for i, w in enumerate(col_widths):
            if cx <= local_x < cx + w:
                return i
            cx += w
        return -1


    def _hit_test_col(self, local_x: float) -> int:
        """根据相对坐标定位列索引（_get_col_at 的语义别名，供事件处理使用）

        Args:
            local_x: 相对组件左上角的 x 坐标（event.mouse.x - abs_x）
        Returns:
            列索引，未命中返回 -1
        """
        return self._get_col_at(local_x)


    def _truncate_to_width(self, text: str, max_width: float, ellipsis: str = '…') -> str:
        """截断文本到指定宽度，超出加省略号"""
        if self._measure_text(text) <= max_width:
            return text
        ellipsis_w = self._measure_text(ellipsis)
        avail = max_width - ellipsis_w
        if avail <= 0:
            return ellipsis
        result = ''
        for ch in text:
            if self._measure_text(result + ch) > avail:
                break
            result += ch
        return result + ellipsis


    def _estimate_content_width(self, col: TableColumn) -> float:
        """估算列内容所需宽度（列级缓存 + 分布式采样 + 真实字符宽度）"""
        # 内容签名：行数 + 数据对象 id + 排序/筛选状态
        sig = (self._row_count, id(self._data),
               len(self._filtered_indices) if self._filtered_indices is not None else -1,
               len(self._sorted_indices) if self._sorted_indices is not None else -1,
               self._get_page_offset())
        if self._col_content_sig == sig and col.key in self._col_content_width_cache:
            return self._col_content_width_cache[col.key]

        max_w = self._measure_text(col.title)
        total = self._row_count
        if total > 0:
            # 分布式采样：均匀分布取 min(total, 40) 个样本，覆盖长尾
            sample_count = min(40, total)
            if total <= sample_count:
                indices = range(total)
            else:
                step = total / sample_count
                indices = (int(i * step) for i in range(sample_count))
            for i in indices:
                rd = self._get_row_data(i)
                if rd:
                    val_w = self._measure_text(str(rd.get(col.key, '')))
                    if val_w > max_w:
                        max_w = val_w

        estimated = max_w + self._CELL_PADDING * 2
        result = max(60, min(300, estimated))

        # 整体签名变化时清空全部列缓存
        if self._col_content_sig != sig:
            self._col_content_width_cache.clear()
            self._col_content_sig = sig
        self._col_content_width_cache[col.key] = result
        return result

    # ===== 可见行范围 =====


    def _get_visible_row_range(self) -> Tuple[int, int]:
        total = self._get_total_row_count()
        if total == 0:
            return (0, 0)

        body_height = self.height - self._header_height - self._summary_height
        if body_height <= 0:
            return (0, 0)

        # 动态行高模式
        if self._row_height_func is not None:
            return self._get_visible_row_range_dynamic(total, body_height)

        # 固定行高模式
        start_row = int(self.scroll_offset / self._row_height)
        start_row = max(0, start_row - self._overscan_count)

        visible_count = int(body_height / self._row_height) + self._overscan_count + 1
        end_row = min(total - 1, start_row + visible_count)

        return (start_row, end_row)


    def _get_visible_row_range_dynamic(self, total: int, body_height: float) -> Tuple[int, int]:
        """动态行高模式下计算可见行范围"""
        self._ensure_row_heights_cache(total)

        # 二分查找起始行
        offsets = self._row_offsets_cache
        heights = self._row_heights_cache

        # 找到第一个 offset >= scroll_offset 的行
        scroll = self.scroll_offset
        start_row = 0
        if offsets:
            lo, hi = 0, len(offsets) - 1
            while lo < hi:
                mid = (lo + hi) // 2
                if offsets[mid] < scroll:
                    lo = mid + 1
                else:
                    hi = mid
            start_row = max(0, lo - 1)

        # 添加 overscan 缓冲区
        start_row = max(0, start_row - self._overscan_count)

        # 找到结束行（累加高度直到超过视口）
        end_row = start_row
        cum_height = 0
        viewport_bottom = scroll + body_height
        for i in range(start_row, total):
            if offsets and i < len(offsets) and offsets[i] >= viewport_bottom:
                end_row = i
                break
            cum_height += heights[i] if heights and i < len(heights) else self._row_height
            end_row = i
            if cum_height > body_height + self._row_height * 2:
                break

        end_row = min(total - 1, end_row + self._overscan_count)
        return (start_row, end_row)


    def _ensure_row_heights_cache(self, total: int):
        """确保行高缓存已计算"""
        if (self._row_heights_cache is not None and
            len(self._row_heights_cache) == total):
            return

        heights = []
        offsets = [0.0]
        cum = 0.0
        for i in range(total):
            row_data = self._get_row_data(i)
            if row_data is not None and self._row_height_func is not None:
                try:
                    h = max(self._row_height * 0.5, float(self._row_height_func(row_data, i)))
                except Exception:
                    h = self._row_height
            else:
                h = self._row_height
            heights.append(h)
            cum += h
            offsets.append(cum)

        self._row_heights_cache = heights
        self._row_offsets_cache = offsets


    def _update_single_row_height(self, data_idx: int):
        """增量更新单行行高缓存（避免全量重建）"""
        if self._row_heights_cache is None or self._row_offsets_cache is None:
            return
        if data_idx < 0 or data_idx >= len(self._row_heights_cache):
            return

        row_data = self._get_row_data(data_idx)
        if row_data is not None and self._row_height_func is not None:
            try:
                h = max(self._row_height * 0.5, float(self._row_height_func(row_data, data_idx)))
            except Exception:
                h = self._row_height
        else:
            h = self._row_height

        old_h = self._row_heights_cache[data_idx]
        if old_h == h:
            return  # 高度未变化，无需重建 offset

        self._row_heights_cache[data_idx] = h
        diff = h - old_h
        # 更新该行之后的所有 offset
        for i in range(data_idx + 1, len(self._row_offsets_cache)):
            self._row_offsets_cache[i] += diff


    def _get_row_height_at(self, row_idx: int) -> float:
        """获取指定行的实际高度"""
        if self._row_height_func is None:
            return self._row_height
        total = self._get_total_row_count()
        self._ensure_row_heights_cache(total)
        if self._row_heights_cache and 0 <= row_idx < len(self._row_heights_cache):
            return self._row_heights_cache[row_idx]
        return self._row_height


    def _get_row_y_position(self, row_idx: int) -> float:
        """获取指定行的 Y 坐标（相对于表格内容顶部）"""
        if self._row_height_func is None:
            return row_idx * self._row_height
        total = self._get_total_row_count()
        self._ensure_row_heights_cache(total)
        if self._row_offsets_cache and 0 <= row_idx < len(self._row_offsets_cache):
            return self._row_offsets_cache[row_idx]
        return row_idx * self._row_height


    def _invalidate_row_heights(self):
        """使行高缓存失效"""
        self._row_heights_cache = None
        self._row_offsets_cache = None


    def _get_row_idx_at_y(self, local_y: float) -> int:
        """根据 Y 坐标（相对于表格左上角）获取行索引，支持动态行高"""
        if local_y < self._header_height:
            return -1
        content_y = local_y - self._header_height + self.scroll_offset
        if self._row_height_func is None:
            return int(content_y / self._row_height)
        total = self._get_total_row_count()
        self._ensure_row_heights_cache(total)
        if not self._row_offsets_cache:
            return int(content_y / self._row_height)
        # 二分查找
        offsets = self._row_offsets_cache
        lo, hi = 0, len(offsets) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if offsets[mid] <= content_y:
                lo = mid
            else:
                hi = mid - 1
        return lo


    def _get_visible_col_range(self, col_widths: List[float]) -> Tuple[int, int]:
        """获取可见列范围（水平虚拟滚动）

        Returns:
            (start_col, end_col) - 包含 overscan 缓冲区的可见列索引范围
        """
        if not col_widths:
            return (0, 0)

        # 如果没有水平滚动需求，返回全部列
        if self._h_max_scroll <= 0:
            return (0, len(col_widths) - 1)

        h_offset = self._h_scroll_offset
        viewport_width = self.width - (self.scrollbar.fixed_size if self.scrollbar else 0)

        # 找到起始列（累加列宽直到超过滚动偏移量）
        start_col = 0
        cum_width = 0
        for i, w in enumerate(col_widths):
            if cum_width + w >= h_offset:
                start_col = i
                break
            cum_width += w
        else:
            start_col = len(col_widths) - 1

        # 添加 overscan 缓冲区
        start_col = max(0, start_col - self._overscan_count)

        # 找到结束列（累加列宽直到超过视口右边界）
        end_col = start_col
        cum_width = 0
        for i in range(start_col, len(col_widths)):
            cum_width += col_widths[i]
            if cum_width > h_offset + viewport_width:
                end_col = i
                break
        else:
            end_col = len(col_widths) - 1

        # 添加 overscan 缓冲区
        end_col = min(len(col_widths) - 1, end_col + self._overscan_count)

        return (start_col, end_col)


    def _get_h_scroll_offset(self) -> float:
        """获取当前水平滚动偏移量"""
        return self._h_scroll_offset if self._h_max_scroll > 0 else 0

    # ===== 排序 =====


    def _check_tooltip_needed(self, row_idx: int, local_x: float, local_y: float):
        """检查单元格内容是否超长需要显示 tooltip（带 per-cell throttle）"""
        if not self._tooltip_enabled:
            return
        # throttle：同一 cell 内不重复检测
        col_idx = self._get_col_at(local_x)
        if self._tooltip_hovered_cell == (row_idx, col_idx):
            return
        # 鼠标移动到新 cell 才计算
        self._do_check_tooltip(row_idx, local_x, local_y, col_idx)


    def _do_check_tooltip(self, row_idx: int, local_x: float, local_y: float,
                          col_idx: Optional[int] = None):
        """实际执行 tooltip 检测"""
        if col_idx is None:
            col_idx = self._get_col_at(local_x)
        if col_idx < 0 or col_idx >= len(self._columns):
            self._hide_tooltip()
            return

        col = self._columns[col_idx]
        row_data = self._get_row_data(row_idx)
        if not row_data:
            self._hide_tooltip()
            return

        value = row_data.get(col.key, '')
        text = col.format_value(value, row_data, row_idx)

        # 使用缓存的字体实例 + 真实字符宽度估算
        text_width = self._measure_text(text)
        col_width = self._get_col_widths(self.width)[col_idx]

        if text_width > col_width - 16:
            self._show_tooltip(text, local_x, local_y)
            self._tooltip_hovered_cell = (row_idx, col_idx)
        else:
            self._hide_tooltip()


    def _show_tooltip(self, text: str, local_x: float, local_y: float):
        """显示 Tooltip"""
        if self._cell_tooltip is None:
            try:
                from ...feedback.tooltip import Tooltip
                self._cell_tooltip = Tooltip(content=text, position=TooltipPosition.TOP)
                if hasattr(self, 'add_child'):
                    self.add_child(self._cell_tooltip)
            except Exception as e:
                logger.debug(f"Tooltip 创建失败: {e}")
                return
        else:
            self._cell_tooltip.content = text

        # 定位 tooltip
        if hasattr(self._cell_tooltip, 'x'):
            self._cell_tooltip.x = local_x - 50
            self._cell_tooltip.y = local_y - 40
        self._cell_tooltip.visible = True
        self.request_repaint()


    def _hide_tooltip(self):
        """隐藏 Tooltip"""
        if self._cell_tooltip is not None:
            self._cell_tooltip.visible = False
            self._tooltip_hovered_cell = None
            self.request_repaint()


    def _render_context_menu(self, context: IGraphicsContext):
        """渲染右键菜单"""
        if self._context_menu is None:
            return

        menu_x = self._context_menu['x']
        menu_y = self._context_menu['y']
        menu_width = self._MENU_WIDTH
        menu_height = 180

        # 菜单背景
        bg_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white))
        border_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter))
        context.draw_rectangle(
            Rect(menu_x, menu_y, menu_width, menu_height),
            fill_color=bg_color, border_color=border_color, border_width=1, radius=4
        )

        # 菜单项
        font = Font(size=12)
        text_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular))
        items = [
            ('复制 (Ctrl+C)', 'copy'),
            ('粘贴 (Ctrl+V)', 'paste'),
            ('编辑 (F2)', 'edit'),
            ('撤销 (Ctrl+Z)', 'undo'),
            ('重做 (Ctrl+Y)', 'redo'),
            ('导出 CSV', 'export'),
        ]
        item_height = self._MENU_ITEM_HEIGHT
        for i, (label, action) in enumerate(items):
            item_y = menu_y + i * item_height
            context.draw_text(label, Rect(menu_x + 12, item_y + 6, menu_width - 24, 16), font, text_color)


    def set_column_visible(self, col_key: str, visible: bool):
        """设置列可见性"""
        for col in self._columns:
            if col.key == col_key:
                col.visible = visible
                self._invalidate_col_widths()
                self.request_layout()
                self.request_repaint()
                return


    def set_density(self, density: str):
        """切换表格密度

        Args:
            density: 'compact' | 'comfortable' | 'spacious'
                - compact: 行高 28, 表头高 32
                - comfortable: 行高 40, 表头高 44（默认）
                - spacious: 行高 56, 表头高 60
        """
        presets = {
            'compact': (28, 32),
            'comfortable': (40, 44),
            'spacious': (56, 60),
        }
        if density not in presets:
            return
        row_h, header_h = presets[density]
        self._row_height = row_h
        self._header_height = header_h
        self._invalidate_row_heights()
        self.request_layout()
        self.request_repaint()

    # ===== 列宽持久化 =====


    def get_column_widths(self) -> Dict[str, float]:
        """获取当前所有列的宽度（用于持久化存储）

        Returns:
            Dict[col_key, width] 包含手动调整后的列宽
        """
        # 始终通过 _get_col_widths 获取（内部处理 dirty 检查）
        widths = self._get_col_widths(self.width)
        result = {}
        for i, col in enumerate(self._columns):
            if i < len(widths):
                result[col.key] = widths[i]
        return result


    def set_column_widths(self, widths: Dict[str, float]):
        """恢复列宽（从持久化存储加载）

        Args:
            widths: Dict[col_key, width]
        """
        self._manual_widths.update(widths)
        self._invalidate_col_widths()
        self.request_layout()
        self.request_repaint()


    def reset_column_widths(self):
        """重置所有手动调整的列宽"""
        self._manual_widths.clear()
        self._invalidate_col_widths()
        self.request_layout()
        self.request_repaint()


    def get_column_order(self) -> List[str]:
        """获取当前列顺序（用于持久化存储）

        Returns:
            List[col_key] 按当前显示顺序的列 key 列表
        """
        return [col.key for col in self._columns]


    def set_column_order(self, order: List[str]):
        """恢复列顺序（从持久化存储加载）

        Args:
            order: List[col_key] 按期望顺序的列 key 列表
        """
        col_map = {col.key: col for col in self._columns}
        new_columns = []
        for key in order:
            if key in col_map:
                new_columns.append(col_map.pop(key))
        # 添加未在 order 中的列
        new_columns.extend(col_map.values())
        self._columns = new_columns
        self._invalidate_col_widths()
        self.request_layout()
        self.request_repaint()

    # ===== 列拖拽排序 =====


    def move_column(self, from_idx: int, to_idx: int):
        """移动列到新位置"""
        if (from_idx < 0 or from_idx >= len(self._columns) or
                to_idx < 0 or to_idx >= len(self._columns) or
                from_idx == to_idx):
            return
        col = self._columns.pop(from_idx)
        self._columns.insert(to_idx, col)
        self._invalidate_col_widths()
        self.request_layout()
        self.request_repaint()

    # ===== 列筛选 =====


    def get_preferred_size(self) -> Tuple[float, float]:
        total = self._get_total_row_count()
        h = self._header_height + total * self._row_height
        w = sum(c.width or self._default_column_width for c in self._columns)
        # ADAPTIVE 模式：希望占满父容器宽度，返回 inf 由约束截断
        if self._width_mode == TableWidthMode.ADAPTIVE:
            return (float('inf'), h)
        return (max(w, 200), h)


    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()

        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        scrollbar_height = 0
        if self._h_scrollbar:
            scrollbar_height = self._h_scrollbar.fixed_size

        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        # 注意：不再无条件清空列宽缓存。
        # 宽度变化由 _get_col_widths 内部的 input_w 比对处理。

        total = self._get_total_row_count()
        # 动态行高模式
        if self._row_height_func is not None:
            self._ensure_row_heights_cache(total)
            body_height = sum(self._row_heights_cache) if self._row_heights_cache else total * self._row_height
        else:
            body_height = total * self._row_height
        self._content_size = body_height
        viewport_body_height = self.height - self._header_height - scrollbar_height - self._summary_height
        self.max_scroll = max(0, body_height - viewport_body_height)
        self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        # 水平滚动计算
        col_widths = self._get_col_widths(self.width)
        total_cols_width = sum(col_widths)
        viewport_width = self.width - scrollbar_width
        # 仅当内容宽度超过视口宽度时启用水平滚动
        self._h_max_scroll = max(0, total_cols_width - viewport_width)
        self._h_scroll_offset = max(0, min(self._h_scroll_offset, self._h_max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(
                self.scroll_offset, self.max_scroll, viewport_body_height, body_height)
            self.scrollbar.set_bounds_internal(
                self.width - scrollbar_width, self._header_height, scrollbar_width, viewport_body_height)

        if self._h_scrollbar:
            self._h_scrollbar.update_scroll_state(
                self._h_scroll_offset, self._h_max_scroll, viewport_width, total_cols_width)
            self._h_scrollbar.set_bounds_internal(
                0, self.height - scrollbar_height, viewport_width, scrollbar_height)

        # 预计算渲染坐标缓存（render 阶段查表，避免每帧累加）
        self._update_render_coord_cache()

        return (self.width, self.height)


    def _update_render_coord_cache(self):
        """预计算渲染坐标缓存（每帧 layout 后调用一次）

        - `_col_abs_x_cache[i]`：第 i 列的绝对 x（已减水平滚动偏移）
        - `_row_abs_y_cache[i]`：第 i 行数据区的绝对 y（已减垂直滚动偏移）
        """
        sig = (self.width, self.height, self.scroll_offset, self._h_scroll_offset,
               self._get_total_row_count(), len(self._columns),
               id(self._data))
        if self._coord_cache_sig == sig:
            return
        self._coord_cache_sig = sig

        # 列 x 缓存
        col_widths = self._get_col_widths(self.width)
        h_offset = self._get_h_scroll_offset()
        self._col_abs_x_cache = []
        cx = self.x - h_offset
        for w in col_widths:
            self._col_abs_x_cache.append(cx)
            cx += w

        # 行 y 缓存
        total = self._get_total_row_count()
        self._row_abs_y_cache = []
        if self._row_height_func is not None:
            self._ensure_row_heights_cache(total)
        ry = self.y + self._header_height - self.scroll_offset
        for i in range(total):
            self._row_abs_y_cache.append(ry)
            ry += self.effective_row_height_at(i)

    # ===== 渲染 =====


    def render(self, context: IGraphicsContext):
        col_widths = self._get_col_widths(self.width)
        h_offset = self._get_h_scroll_offset()
        # 水平虚拟化：仅渲染可见列范围（含 overscan 缓冲）
        vis_start, vis_end = self._get_visible_col_range(col_widths)

        # 1. 渲染冻结列区域（如果有）
        if self._frozen_col_count > 0:
            self._render_frozen_cols(context, col_widths)
        else:
            # 普通表头（应用水平偏移 + 可见列范围）
            context.save_clip()
            context.clip_rect(
                self.x,
                self.y,
                self.width - (self.scrollbar.fixed_size if self.scrollbar else 0),
                self._header_height
            )
            self._render_header(context, col_widths, start_col=vis_start,
                                end_col=vis_end + 1, offset_x=-h_offset)
            context.restore_clip()

            # 普通数据行（应用水平偏移 + 可见列范围）
            context.save_clip()
            context.clip_rect(
                self.x,
                self.y + self._header_height,
                self.width - (self.scrollbar.fixed_size if self.scrollbar else 0),
                self.height - self._header_height - (self._h_scrollbar.fixed_size if self._h_scrollbar else 0)
            )
            self._render_rows(context, col_widths, start_col=vis_start,
                              end_col=vis_end + 1, offset_x=-h_offset)
            # 渲染焦点单元格边框
            self._render_focus_cell(context, col_widths, offset_x=-h_offset)
            # 渲染编辑器
            self._render_editor_overlay(context, col_widths, offset_x=-h_offset)
            context.restore_clip()

        # 2. 空数据提示（仅当无数据时显示）
        if self._get_total_row_count() == 0:
            self._render_empty_tip(context)

        # 3. 表尾汇总行
        if self._summary_config:
            self._render_summary(context, col_widths, offset_x=-h_offset)

        # 4. 边框
        if self._border:
            self._render_borders(context, col_widths)

        # 5. 垂直滚动条
        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.render(context)

        # 6. 水平滚动条
        if self._h_scrollbar and self._h_scrollbar.visible and self._h_max_scroll > 0:
            self._h_scrollbar.render(context)

        # 7. 右键菜单（最上层）
        self._render_context_menu(context)


    def _render_summary(self, context: IGraphicsContext, col_widths: List[float],
                        offset_x: float = 0):
        """渲染表尾汇总行"""
        if not self._summary_config:
            return

        summary_y = self.y + self.height - self._summary_height - (self._h_scrollbar.fixed_size if self._h_scrollbar and self._h_max_scroll > 0 else 0)
        self._render_summary_background(context, summary_y)

        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=700)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        text_color = Color.from_tuple(text_rgb)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)
        cells_config = self._summary_config.get('cells', {})
        auto_sum = self._summary_config.get('auto_sum', False)

        cx = self.x + offset_x
        for i, col in enumerate(self._columns):
            if i >= len(col_widths):
                break
            if not col.visible:
                continue

            cell_config = cells_config.get(col.key, {})
            cell_text = self._get_summary_cell_text(col, cell_config, auto_sum)

            self._render_summary_cell(context, cell_text, cell_config, col.align,
                                      cx, summary_y, col_widths[i], font, text_color, border_color, i)
            cx += col_widths[i]


    def _render_summary_background(self, context: IGraphicsContext, summary_y: float):
        """绘制汇总行背景和顶部边框"""
        summary_rect = Rect(self.x, summary_y, self.width, self._summary_height)
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
        context.draw_rectangle(summary_rect, fill_color=Color.from_tuple(bg_rgb))

        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        context.draw_line(self.x, summary_y, self.x + self.width, summary_y,
                          Color.from_tuple(border_rgb), 1)


    def _get_summary_cell_text(self, col: TableColumn, cell_config: Dict,
                               auto_sum: bool) -> str:
        """获取汇总单元格文本（含自动求和）"""
        text = cell_config.get('text', '')
        if auto_sum and not text:
            try:
                values = []
                for row_data in self._data:
                    v = row_data.get(col.key)
                    if v is not None:
                        values.append(float(v))
                if values:
                    total = sum(values)
                    text = str(int(total)) if total == int(total) else f"{total:.2f}"
            except (ValueError, TypeError):
                pass
        return text


    def _render_summary_cell(self, context: IGraphicsContext, text: str,
                             cell_config: Dict, col_align: 'TableColumnAlign',
                             cx: float, summary_y: float, col_width: float,
                             font: Font, text_color: Color, border_color: Color,
                             col_idx: int):
        """渲染单个汇总单元格"""
        padding = 12
        align = cell_config.get('align', col_align)
        content_w = col_width - padding * 2
        est_text_w = self._measure_text(text)
        text_offset = self._align_text_offset(align, content_w, est_text_w)

        text_x = cx + padding + text_offset
        cell_rect = Rect(
            text_x,
            summary_y + (self._summary_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            max(1, content_w),
            DesignTokens.typography.FONT_SIZE_BASE
        )

        actual_text_color = text_color
        if 'color' in cell_config:
            c = cell_config['color']
            actual_text_color = Color.from_hex(c) if isinstance(c, str) else Color.from_tuple(c)

        context.draw_text(str(text), cell_rect, font, actual_text_color)

        if col_idx > 0 and self._border:
            context.draw_line(cx, summary_y, cx, summary_y + self._summary_height,
                              border_color, 1)


    def _render_focus_cell(self, context: IGraphicsContext, col_widths: List[float],
                           offset_x: float = 0):
        """渲染焦点单元格边框"""
        if self._focused_cell is None or self._editing_cell is not None:
            return
        row_idx, col_idx = self._focused_cell
        if col_idx < 0 or col_idx >= len(col_widths):
            return
        total = self._get_total_row_count()
        if row_idx < 0 or row_idx >= total:
            return

        cx = self.x + offset_x
        for i in range(col_idx):
            cx += col_widths[i]
        row_y = self.y + self._header_height + self._get_row_y_position(row_idx) - self.scroll_offset

        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        focus_color = Color(primary_rgb[0], primary_rgb[1], primary_rgb[2], 180)
        context.draw_rectangle(
            Rect(cx, row_y, col_widths[col_idx], self._row_height),
            fill_color=None, border_color=focus_color, border_width=2
        )


    def _render_frozen_cols(self, context: IGraphicsContext, col_widths: List[float]):
        """渲染带冻结列的表格"""
        frozen_width = sum(col_widths[i] for i in range(min(self._frozen_col_count, len(col_widths))))

        # --- 非冻结区域（可滚动） ---
        context.save_clip()
        context.clip_rect(
            self.x + frozen_width,
            self.y,
            self.width - frozen_width,
            self.height
        )
        # 非冻结表头（offset_x=0，非冻结列从冻结宽度之后开始渲染）
        self._render_header(context, col_widths, start_col=self._frozen_col_count)
        # 非冻结数据行
        context.save_clip()
        context.clip_rect(
            self.x + frozen_width,
            self.y + self._header_height,
            self.width - frozen_width,
            self.height - self._header_height
        )
        self._render_rows(context, col_widths, start_col=self._frozen_col_count)
        context.restore_clip()
        context.restore_clip()

        # --- 冻结区域（不随水平滚动） ---
        context.save_clip()
        context.clip_rect(self.x, self.y, frozen_width, self.height)
        # 冻结列表头
        self._render_header(context, col_widths, end_col=self._frozen_col_count)
        # 冻结列数据行
        context.save_clip()
        context.clip_rect(self.x, self.y + self._header_height, frozen_width, self.height - self._header_height)
        self._render_rows(context, col_widths, end_col=self._frozen_col_count)
        context.restore_clip()
        context.restore_clip()

        # 冻结列右侧分割线
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)
        context.draw_line(
            self.x + frozen_width, self.y,
            self.x + frozen_width, self.y + self.height,
            border_color, 2
        )


    def _calc_header_levels(self, groups: List[Dict]) -> int:
        """计算表头层级数"""
        if not groups:
            return 1
        max_level = 1
        for g in groups:
            if 'groups' in g:
                level = 1 + self._calc_header_levels(g['groups'])
            else:
                level = 1
            max_level = max(max_level, level)
        return max_level


    def _render_header(self, context: IGraphicsContext, col_widths: List[float],
                       start_col: int = 0, end_col: int = None, offset_x: float = 0):
        """渲染表头（支持多级分组和省略号）

        当 self._header_groups 有值时，渲染两级表头：
        - 上层：分组标题
        - 下层：各列标题
        """
        header_bg = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
        header_rect = Rect(self.x + offset_x, self.y, self.width, self._header_height)
        context.draw_rectangle(header_rect, fill_color=Color.from_tuple(header_bg))

        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=700)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        text_color = Color.from_tuple(text_rgb)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)

        if end_col is None:
            end_col = len(self._columns)

        use_groups = bool(self._header_groups)
        if use_groups:
            # 两级表头：分组行 + 列标题行
            level_height = self._header_height / 2
            group_row_y = self.y
            title_row_y = self.y + level_height
            # 构建列 key -> 索引映射
            col_key_to_idx = {col.key: i for i, col in enumerate(self._columns)}

            # 先绘制分组行背景（覆盖整个分组行区域，避免列标题渲染时溢出遮挡）
            context.draw_rectangle(
                Rect(self.x + offset_x, self.y, self.width, level_height),
                fill_color=Color.from_tuple(header_bg), border_width=0
            )

            # 绘制分组标题（仅一次）
            cx = self.x + offset_x
            for group in self._header_groups:
                cols = group.get('cols', [])
                title = group.get('title', '')
                col_indices = [col_key_to_idx.get(k, -1) for k in cols]
                col_indices = [idx for idx in col_indices if idx >= 0]
                if not col_indices:
                    continue
                min_idx = min(col_indices)
                max_idx = max(col_indices)
                span_width = sum(col_widths[i] for i in range(min_idx, max_idx + 1) if i < len(col_widths))
                # 绘制分组标题（居中）
                cell_rect = Rect(
                    cx + 12,
                    group_row_y + (level_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
                    span_width - 24,
                    DesignTokens.typography.FONT_SIZE_BASE
                )
                context.draw_text(title, cell_rect, font, text_color)
                # 分组底部边框
                context.draw_line(cx, group_row_y + level_height,
                                  cx + span_width, group_row_y + level_height, border_color, 1)
                # 分组右侧分割线
                if self._border:
                    context.draw_line(cx + span_width, group_row_y,
                                      cx + span_width, group_row_y + level_height, border_color, 1)
                cx += span_width

            # 下层：各列标题（在分组行之下，不会遮挡分组标题）
            self._render_column_titles(context, col_widths, title_row_y, level_height, offset_x,
                                       font, text_color, border_color, start_col, end_col)
        else:
            # 单层表头
            self._render_column_titles(context, col_widths, self.y, self._header_height, offset_x,
                                       font, text_color, border_color, start_col, end_col)

        # 表头底部横线
        header_bottom = self.y + self._header_height
        context.draw_line(self.x + offset_x, header_bottom,
                          self.x + offset_x + self.width, header_bottom, border_color, 1)


    def _render_column_titles(self, context: IGraphicsContext, col_widths: List[float],
                              header_y: float, row_height: float, offset_x: float, font: Font,
                              text_color: Color, border_color: Color,
                              start_col: int = 0, end_col: int = None):
        """渲染各列标题（支持省略号）"""
        if end_col is None:
            end_col = len(self._columns)
        header_bottom = header_y + row_height

        cx = self.x + offset_x
        for i in range(len(col_widths)):
            if i < start_col:
                cx += col_widths[i]
                continue
            if i >= end_col:
                break

            col = self._columns[i]
            if not col.visible:
                continue

            self._render_single_col_title(context, col, cx, header_y, col_widths[i], row_height,
                                          font, text_color)

            # 列间垂直分割线
            if i > start_col and self._border:
                context.draw_line(cx, header_y, cx, header_bottom, border_color, 1)

            # 排序指示器
            self._render_sort_indicator(context, col, cx, col_widths[i], header_y, row_height)

            cx += col_widths[i]

        # 最右侧分割线
        if self._border and end_col == len(self._columns):
            context.draw_line(cx, header_y, cx, header_bottom, border_color, 1)


    def _get_title_text(self, col: TableColumn, col_width: float) -> str:
        """获取标题文本（如需省略号截断）"""
        title = col.title
        if self._ellipsis:
            max_chars = max(1, int((col_width - self._ELLIPSIS_PADDING) / 8))
            if len(title) > max_chars:
                title = title[:max(1, max_chars - 2)] + '..'
        return title


    def _render_single_col_title(self, context: IGraphicsContext, col: TableColumn,
                                 cx: float, header_y: float, col_width: float, row_height: float,
                                 font: Font, text_color: Color):
        """渲染单个列标题"""
        if col.cell_type == TableCellType.CHECKBOX:
            self._render_header_checkbox(context, col, cx, header_y, col_width, row_height)
            return

        title_text = self._get_title_text(col, col_width)
        cell_rect = Rect(
            cx + 12,
            header_y + (row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            col_width - self._ELLIPSIS_PADDING,
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(title_text, cell_rect, font, text_color)


    def _render_sort_indicator(self, context: IGraphicsContext, col: TableColumn,
                               cx: float, col_width: float, header_y: float, row_height: float):
        """渲染列排序指示箭头"""
        sort_info = None
        for si, (sk, so) in enumerate(self._sort_states):
            if sk == col.key:
                sort_info = (si, so)
                break

        if not col.sortable:
            return

        arrow_x = cx + col_width - 18
        arrow_y = header_y + row_height / 2
        s = 3

        if sort_info is not None:
            arrow_color = Color.from_tuple(
                DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary))
            _, order = sort_info
            if order == 'asc':
                context.draw_line(arrow_x - s, arrow_y + s, arrow_x, arrow_y - s, arrow_color, 1.5)
                context.draw_line(arrow_x, arrow_y - s, arrow_x + s, arrow_y + s, arrow_color, 1.5)
            else:
                context.draw_line(arrow_x - s, arrow_y - s, arrow_x, arrow_y + s, arrow_color, 1.5)
                context.draw_line(arrow_x, arrow_y + s, arrow_x + s, arrow_y - s, arrow_color, 1.5)

            if self._multiple_sort and len(self._sort_states) > 1:
                num_font = Font(size=10, weight=700)
                context.draw_text(
                    str(sort_info[0] + 1),
                    Rect(arrow_x - 8, arrow_y - 10, 10, 10),
                    num_font, arrow_color
                )
        else:
            arrow_color = Color.from_tuple(
                DesignTokens.colors.to_rgb(DesignTokens.colors.text_disabled))
            context.draw_line(arrow_x - s, arrow_y + s, arrow_x, arrow_y - s, arrow_color, 1.0)
            context.draw_line(arrow_x, arrow_y - s, arrow_x + s, arrow_y + s, arrow_color, 1.0)
            context.draw_line(arrow_x - s, arrow_y - s, arrow_x, arrow_y + s, arrow_color, 1.0)
            context.draw_line(arrow_x, arrow_y + s, arrow_x + s, arrow_y - s, arrow_color, 1.0)


    def _render_rows(self, context: IGraphicsContext, col_widths: List[float],
                     start_col: int = 0, end_col: int = None, offset_x: float = 0):
        """渲染数据行"""
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        text_color = Color.from_tuple(text_rgb)

        start_row, end_row = self._get_visible_row_range()
        total = self._get_total_row_count()

        if end_col is None:
            end_col = len(self._columns)

        for row_idx in range(start_row, end_row + 1):
            if row_idx >= total:
                break
            row_data = self._get_row_data(row_idx)
            if row_data is None:
                continue

            row_y = self.y + self._header_height + self._get_row_y_position(row_idx) - self.scroll_offset
            row_h = self._get_row_height_at(row_idx)
            # 行背景宽度覆盖全部列宽（水平滚动时背景应填充所有列）
            total_content_w = sum(col_widths)
            row_rect = Rect(self.x + offset_x, row_y, max(self.width, total_content_w), row_h)

            # 行背景
            self._render_row_background(context, row_idx, row_rect)

            # 渲染每个单元格
            cx = self.x + offset_x
            for i in range(len(col_widths)):
                if i < start_col:
                    cx += col_widths[i]
                    continue
                if i >= end_col:
                    break

                col = self._columns[i]
                if not col.visible:
                    continue

                cell_value = row_data.get(col.key, '')
                cell_width = col_widths[i]
                cell_height = row_h

                # 选中高亮
                is_selected = self._is_cell_selected(row_idx, i)
                if is_selected:
                    sel_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
                    sel_color = Color(sel_rgb[0], sel_rgb[1], sel_rgb[2], 30)
                    cell_rect = Rect(cx, row_y, cell_width, cell_height)
                    context.draw_rectangle(cell_rect, fill_color=sel_color)

                self._render_cell(context, col, cell_value, cx, row_y, cell_width,
                                  font, text_color, row_data, row_idx, cell_height)

                cx += col_widths[i]


    def _render_row_background(self, context: IGraphicsContext, row_idx: int, row_rect: Rect):
        """渲染行背景（悬停、斑马纹、选中）"""
        data_idx = self._resolve_row_index(row_idx)
        key = self._get_row_key(data_idx)

        if row_idx == self._hovered_row:
            hover_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            hover_color = Color(hover_rgb[0], hover_rgb[1], hover_rgb[2], 15)
            context.draw_rectangle(row_rect, fill_color=hover_color)
        elif (self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW)
              and key in self._selected_keys):
            sel_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            sel_color = Color(sel_rgb[0], sel_rgb[1], sel_rgb[2], 20)
            context.draw_rectangle(row_rect, fill_color=sel_color)
        elif self._stripe and row_idx % 2 == 1:
            stripe_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
            context.draw_rectangle(row_rect, fill_color=Color.from_tuple(stripe_rgb))


    def _render_empty_tip(self, context: IGraphicsContext):
        """渲染空数据提示"""
        if self._empty_tip is None:
            return

        # 解析 empty_tip 配置
        if isinstance(self._empty_tip, str):
            text = self._empty_tip
            icon = None
        elif isinstance(self._empty_tip, dict):
            text = self._empty_tip.get('text', '暂无数据')
            icon = self._empty_tip.get('icon', None)
        else:
            text = '暂无数据'
            icon = None

        center_x = self.x + self.width / 2
        center_y = self.y + self.height / 2

        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
        text_color = Color.from_tuple(text_rgb)

        # 渲染图标和文本（整体垂直居中）
        if icon:
            # 图标(24) + 间距(6) + 文本(20) = 50, 各半 25
            icon_font = Font(size=24)
            icon_rect = Rect(center_x - 12, center_y - 25, 24, 24)
            context.draw_text(icon, icon_rect, icon_font, text_color)
            text_font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
            text_rect = Rect(center_x - 100, center_y + 5, 200, 20)
            context.draw_text(text, text_rect, text_font, text_color)
        else:
            text_font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
            text_rect = Rect(center_x - 100, center_y - 10, 200, 20)
            context.draw_text(text, text_rect, text_font, text_color)


    def _render_borders(self, context: IGraphicsContext, col_widths: List[float]):
        """渲染边框"""
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)

        # 外边框
        context.draw_rectangle(
            Rect(self.x, self.y, self.width, self.height),
            fill_color=None,
            border_color=border_color,
            border_width=1,
        )

        # 表头分隔线
        context.draw_line(
            self.x, self.y + self._header_height,
            self.x + self.width, self.y + self._header_height,
            border_color, 1,
        )

        body_top = self.y + self._header_height
        body_bottom = self.y + self.height

        # 数据为空时不绘制列分割线和行分割线
        if self._get_total_row_count() == 0:
            return

        # 列分隔线（应用水平偏移，与表头/行对齐）
        h_offset = self._get_h_scroll_offset()
        cx = self.x - h_offset
        for i in range(len(col_widths) - 1):
            cx += col_widths[i]
            if self._frozen_col_count > 0 and i == self._frozen_col_count - 1:
                continue
            # 裁剪到可视区域
            line_x = cx
            if line_x < self.x:
                continue
            if line_x > self.x + self.width:
                break
            context.draw_line(line_x, body_top, line_x, body_bottom, border_color, 1)

        # 行分隔线（动态行高模式下使用实际行偏移量）
        start_row, end_row = self._get_visible_row_range()
        total = self._get_total_row_count()
        for row_idx in range(start_row, end_row + 1):
            if row_idx >= total:
                break
            next_row_y = body_top + self._get_row_y_position(row_idx + 1) - self.scroll_offset
            if next_row_y <= body_top:
                continue
            if next_row_y > body_bottom:
                break
            context.draw_line(self.x, next_row_y, self.x + self.width, next_row_y, border_color, 1)



# ===== VirtualTableCellsMixin =====

class VirtualTableCellsMixin:
    """单元格类型渲染 mixin for VirtualTable"""

    def _render_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                     cx: float, row_y: float, col_width: float, font: Font, text_color: Color,
                     row_data: Dict = None, row_idx: int = 0, cell_height: float = None):
        """按列类型渲染单元格

        Args:
            cell_height: 单元格高度（合并单元格时使用，默认为行高）
        """
        if cell_height is None:
            cell_height = self._row_height

        # 条件格式化（在自定义渲染和类型渲染之前绘制背景/数据条）
        if col.conditional_format is not None:
            self._render_conditional_format(context, col, cell_value, cx, row_y,
                                            col_width, cell_height)

        # 优先使用自定义渲染
        if col.custom_render is not None:
            try:
                custom_component = col.custom_render(cell_value, row_data or {}, row_idx)
                if custom_component is not None:
                    # 真正布局并渲染返回的 Component
                    self._render_custom_component(context, custom_component,
                                                  cx, row_y, col_width, cell_height)
                    return
            except Exception as e:
                logger.warning(f"custom_render 失败 (row={row_idx}, col={col.key}): {e}", exc_info=True)
                # 降级显示占位
                error_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.danger))
                context.draw_text("[渲染错误]", Rect(cx + 8, row_y, col_width - 16, cell_height), font, error_color)
                return

        cell_type = col.cell_type

        if cell_type == TableCellType.LINK:
            self._render_link_cell(context, col, cell_value, cx, row_y, col_width, font, text_color)
        elif cell_type == TableCellType.PROGRESS:
            self._render_progress_cell(context, col, cell_value, cx, row_y, col_width, cell_height)
        elif cell_type == TableCellType.CHECKBOX:
            self._render_checkbox_cell(context, col, cell_value, cx, row_y, col_width, cell_height)
        elif cell_type == TableCellType.RADIO:
            self._render_radio_cell(context, col, cell_value, cx, row_y, col_width, cell_height)
        elif cell_type == TableCellType.SEQUENCE:
            self._render_sequence_cell(context, col, cell_value, cx, row_y,
                                       col_width, font, text_color, row_idx)
        elif cell_type == TableCellType.IMAGE:
            self._render_image_cell(context, col, cell_value, cx, row_y, col_width, cell_height)
        else:
            self._render_text_cell(context, col, cell_value, cx, row_y,
                                   col_width, font, text_color, row_data, row_idx, cell_height)


    def _render_conditional_format(self, context: IGraphicsContext, col: TableColumn,
                                   cell_value: Any, cx: float, row_y: float,
                                   col_width: float, cell_height: float):
        """渲染条件格式化（数据条/色阶/图标集）"""
        cfg = col.conditional_format
        fmt_type = cfg.get('type', '')

        # 尝试转换为数值
        try:
            num_value = float(cell_value)
        except (ValueError, TypeError):
            return

        if fmt_type == 'data_bar':
            self._render_data_bar(context, num_value, cx, row_y, col_width, cell_height, cfg)
        elif fmt_type == 'color_scale':
            self._render_color_scale(context, num_value, cx, row_y, col_width, cell_height, cfg)
        elif fmt_type == 'icon_set':
            self._render_icon_set(context, num_value, cx, row_y, col_width, cell_height, cfg)


    def _render_data_bar(self, context: IGraphicsContext, value: float,
                         cx: float, row_y: float, col_width: float, cell_height: float,
                         cfg: Dict):
        """数据条：在单元格内绘制比例条"""
        min_val = cfg.get('min', 0)
        max_val = cfg.get('max', 100)
        if max_val <= min_val:
            return

        ratio = max(0, min(1, (value - min_val) / (max_val - min_val)))
        bar_color_str = cfg.get('color', '#4CAF50')
        bg_color_str = cfg.get('bg_color', '#E0E0E0')

        bar_color = Color.from_hex(bar_color_str) if isinstance(bar_color_str, str) else Color.from_tuple(bar_color_str)
        bg_color = Color.from_hex(bg_color_str) if isinstance(bg_color_str, str) else Color.from_tuple(bg_color_str)

        padding = 4
        bar_area = Rect(cx + padding, row_y + padding,
                        col_width - padding * 2, cell_height - padding * 2)
        # 背景
        context.draw_rectangle(bar_area, fill_color=bg_color)
        # 数据条
        bar_w = max(2, bar_area.width * ratio)
        bar_rect = Rect(bar_area.x, bar_area.y, bar_w, bar_area.height)
        context.draw_rectangle(bar_rect, fill_color=bar_color)


    def _render_color_scale(self, context: IGraphicsContext, value: float,
                            cx: float, row_y: float, col_width: float, cell_height: float,
                            cfg: Dict):
        """色阶：根据数值在 min_color 和 max_color 之间插值背景色"""
        min_val = cfg.get('min', 0)
        max_val = cfg.get('max', 100)
        if max_val <= min_val:
            return

        ratio = max(0, min(1, (value - min_val) / (max_val - min_val)))
        min_color_str = cfg.get('min_color', '#FF6B6B')
        max_color_str = cfg.get('max_color', '#4CAF50')

        min_color = Color.from_hex(min_color_str) if isinstance(min_color_str, str) else Color.from_tuple(min_color_str)
        max_color = Color.from_hex(max_color_str) if isinstance(max_color_str, str) else Color.from_tuple(max_color_str)

        # 线性插值
        r = int(min_color.r + (max_color.r - min_color.r) * ratio)
        g = int(min_color.g + (max_color.g - min_color.g) * ratio)
        b = int(min_color.b + (max_color.b - min_color.b) * ratio)
        interpolated = Color(r, g, b, 80)  # 半透明背景

        cell_rect = Rect(cx, row_y, col_width, cell_height)
        context.draw_rectangle(cell_rect, fill_color=interpolated)


    def _render_icon_set(self, context: IGraphicsContext, value: float,
                         cx: float, row_y: float, col_width: float, cell_height: float,
                         cfg: Dict):
        """图标集：根据数值显示对应图标"""
        icons = cfg.get('icons', [])
        colors = cfg.get('colors', [])
        if not icons:
            return

        # 找到匹配的图标（阈值升序，找到最后一个 <= value 的）
        matched_icon = icons[0][1] if icons else ''
        matched_color_idx = 0
        for i, (threshold, icon) in enumerate(icons):
            if value >= threshold:
                matched_icon = icon
                matched_color_idx = i
            else:
                break

        # 绘制图标（在单元格左侧）
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
        icon_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular))
        if matched_color_idx < len(colors):
            c = colors[matched_color_idx]
            icon_color = Color.from_hex(c) if isinstance(c, str) else Color.from_tuple(c)

        padding = 8
        icon_rect = Rect(cx + padding, row_y + (cell_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
                         20, DesignTokens.typography.FONT_SIZE_BASE)
        context.draw_text(matched_icon, icon_rect, font, icon_color)


    def _render_custom_component(self, context: IGraphicsContext, component,
                                 cx: float, row_y: float, col_width: float, row_height: float):
        """布局并渲染 custom_render 返回的 Component"""
        if isinstance(component, str):
            self._render_custom_str(context, component, cx, row_y, col_width, row_height)
        elif isinstance(component, dict):
            self._render_custom_dict(context, component, cx, row_y, col_width, row_height)
        elif hasattr(component, 'layout') and hasattr(component, 'render'):
            self._render_custom_component_obj(context, component, cx, row_y, col_width, row_height)


    def _render_custom_str(self, context: IGraphicsContext, text: str,
                           cx: float, row_y: float, col_width: float, row_height: float):
        """渲染 custom_render 返回的字符串"""
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        padding = 12
        text_rect = Rect(
            cx + padding,
            row_y + (row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            max(1, col_width - padding * 2),
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(text, text_rect, font, Color.from_tuple(text_rgb))


    def _render_custom_dict(self, context: IGraphicsContext, config: Dict,
                            cx: float, row_y: float, col_width: float, row_height: float):
        """渲染 custom_render 返回的字典配置"""
        text = str(config.get('text', ''))
        color = config.get('color')
        bg_color = config.get('bg_color')
        align = config.get('align', 'left')
        padding = 12

        # 背景色
        if bg_color:
            bg = Color.from_hex(bg_color) if isinstance(bg_color, str) else Color.from_tuple(bg_color)
            context.draw_rectangle(Rect(cx, row_y, col_width, row_height), fill_color=bg)

        # 文本
        text_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular))
        if color:
            text_color = Color.from_hex(color) if isinstance(color, str) else Color.from_tuple(color)

        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
        content_w = col_width - padding * 2
        est_w = self._measure_text(text)
        if align == 'center':
            offset = max(0, (content_w - est_w) / 2)
        elif align == 'right':
            offset = max(0, content_w - est_w)
        else:
            offset = 0
        text_rect = Rect(
            cx + padding + offset,
            row_y + (row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            max(1, content_w),
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(text, text_rect, font, text_color)


    def _render_custom_component_obj(self, context: IGraphicsContext, component,
                                     cx: float, row_y: float, col_width: float, row_height: float):
        """布局并渲染 custom_render 返回的 Component 实例"""
        # 设置位置并布局
        component.x = cx
        component.y = row_y
        try:
            constraints = BoxConstraints(
                min_width=col_width, max_width=col_width,
                min_height=row_height, max_height=row_height
            )
            component.layout(constraints)
        except Exception as e:
            logger.warning(f"custom_component layout 失败: {e}")
        # 设置裁剪区域防止单元格内容溢出
        context.save_clip()
        context.clip_rect(cx, row_y, col_width, row_height)
        try:
            component.render(context)
        except Exception as e:
            logger.warning(f"custom_component render 失败: {e}")
        context.restore_clip()


    def _render_text_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                          cx: float, row_y: float, col_width: float, font: Font,
                          text_color: Color, row_data: Dict = None, row_idx: int = 0,
                          cell_height: float = None):
        """渲染文本单元格"""
        if cell_height is None:
            cell_height = self._row_height
        # 使用 format_value 统一处理 field_format/cell_format
        display_value = col.format_value(cell_value, row_data or {}, row_idx)

        # 应用自定义样式
        actual_text_color = text_color
        if col.custom_style is not None:
            try:
                style = col.custom_style(cell_value, row_data or {}, row_idx)
                if style and 'color' in style:
                    c = style['color']
                    if isinstance(c, str):
                        actual_text_color = Color.from_hex(c)
                    elif isinstance(c, (tuple, list)):
                        actual_text_color = Color.from_tuple(c)
            except Exception:
                pass

        padding = 12
        content_w = col_width - padding * 2

        # 省略号处理：内容宽度不足时截断
        truncated = False
        if self._ellipsis:
            max_chars = max(1, int(content_w / 8))
            if len(display_value) > max_chars:
                display_value = display_value[:max(1, max_chars - 2)] + '..'
                truncated = True

        est_text_w = self._measure_text(display_value)

        text_offset = self._align_text_offset(col.align, content_w, est_text_w)

        text_x = cx + padding + text_offset
        # clip rect 不超出列右边界
        clip_w = min(content_w, col_width - (text_x - cx) - padding)
        clip_w = max(clip_w, 1)

        cell_rect = Rect(
            text_x,
            row_y + (cell_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            clip_w,
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.save_clip()
        context.clip_rect(cx + padding, row_y, col_width - padding * 2, cell_height)
        context.draw_text(display_value, cell_rect, font, actual_text_color)
        context.restore_clip()


    def _render_link_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                          cx: float, row_y: float, col_width: float, font: Font, text_color: Color):
        """渲染链接单元格（蓝色下划线文本）"""
        display_value = str(cell_value) if cell_value is not None else ''
        if col.cell_format:
            display_value = col.cell_format(cell_value)

        link_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        link_color = Color.from_tuple(link_rgb)

        padding = 12
        content_w = col_width - padding * 2
        est_text_w = self._measure_text(display_value)

        text_offset = self._align_text_offset(col.align, content_w, est_text_w)

        text_x = cx + padding + text_offset
        clip_w = min(content_w, col_width - (text_x - cx) - padding)
        clip_w = max(clip_w, 1)

        cell_rect = Rect(
            text_x,
            row_y + (self._row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            clip_w,
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(display_value, cell_rect, font, link_color)

        # 下划线
        underline_y = row_y + (self._row_height + DesignTokens.typography.FONT_SIZE_BASE) / 2 + 1
        context.draw_line(text_x, underline_y, text_x + min(est_text_w, clip_w), underline_y, link_color, 1)


    def _render_progress_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                              cx: float, row_y: float, col_width: float, cell_height: float = None):
        """渲染进度条单元格"""
        if cell_height is None:
            cell_height = self._row_height
        # 解析进度值
        try:
            progress = float(cell_value)
            if progress > 1:
                progress = progress / 100.0
            progress = max(0.0, min(1.0, progress))
        except (ValueError, TypeError):
            progress = 0.0

        padding = 12
        bar_height = 8
        bar_y = row_y + (cell_height - bar_height) / 2
        bar_width = col_width - padding * 2

        # 背景条
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
        bg_rect = Rect(cx + padding, bar_y, bar_width, bar_height)
        context.draw_rectangle(bg_rect, fill_color=Color.from_tuple(bg_rgb), radius=4)

        # 进度条
        if progress > 0:
            primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            fill_width = max(4, bar_width * progress)
            fill_rect = Rect(cx + padding, bar_y, fill_width, bar_height)
            context.draw_rectangle(fill_rect, fill_color=Color.from_tuple(primary_rgb), radius=4)

        # 百分比文本
        font = Font(size=10, weight=400)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        text_color = Color.from_tuple(text_rgb)
        pct_text = f"{progress * 100:.0f}%"
        text_rect = Rect(
            cx + padding,
            row_y + (cell_height - 10) / 2 - 2,
            bar_width,
            10
        )
        context.draw_text(pct_text, text_rect, font, text_color)


    def _render_checkbox_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                              cx: float, row_y: float, col_width: float, cell_height: float = None):
        """渲染复选框单元格"""
        if cell_height is None:
            cell_height = self._row_height
        checked = bool(cell_value)
        box_size = self._CHECKBOX_SIZE
        box_x = cx + (col_width - box_size) / 2
        box_y = row_y + (cell_height - box_size) / 2

        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)

        if checked:
            primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            fill_color = Color.from_tuple(primary_rgb)
            context.draw_rectangle(
                Rect(box_x, box_y, box_size, box_size),
                fill_color=fill_color, radius=3
            )
            # 勾选标记（白色：主色背景上的勾选标记）
            white_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white))
            s = 3
            mid_x = box_x + box_size / 2
            mid_y = box_y + box_size / 2
            context.draw_line(mid_x - s, mid_y, mid_x - 1, mid_y + s, white_color, 2)
            context.draw_line(mid_x - 1, mid_y + s, mid_x + s, mid_y - s + 1, white_color, 2)
        else:
            context.draw_rectangle(
                Rect(box_x, box_y, box_size, box_size),
                fill_color=None, border_color=border_color, border_width=1, radius=3
            )


    def _render_radio_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                           cx: float, row_y: float, col_width: float, cell_height: float = None):
        """渲染单选框单元格"""
        if cell_height is None:
            cell_height = self._row_height
        checked = bool(cell_value)
        size = 16
        x = cx + (col_width - size) / 2
        y = row_y + (cell_height - size) / 2

        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)

        # 外圆
        context.draw_rectangle(
            Rect(x, y, size, size),
            fill_color=None, border_color=border_color, border_width=1, radius=size / 2
        )

        if checked:
            primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            inner_size = size - 6
            context.draw_rectangle(
                Rect(x + 3, y + 3, inner_size, inner_size),
                fill_color=Color.from_tuple(primary_rgb), radius=inner_size / 2
            )

    # ===== 表头复选框 + 全选/全不选 =====


    def _render_sequence_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                              cx: float, row_y: float, col_width: float,
                              font: Font, text_color: Color, row_idx: int):
        """渲染序号单元格（显示行号 1-based）"""
        seq = row_idx + 1
        display_value = str(seq)

        padding = 12
        content_w = col_width - padding * 2
        est_text_w = self._measure_text(display_value)

        text_offset = self._align_text_offset(col.align, content_w, est_text_w)

        text_x = cx + padding + text_offset
        cell_rect = Rect(
            text_x,
            row_y + (self._row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            max(1, content_w),
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(display_value, cell_rect, font, text_color)


    def _render_image_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                           cx: float, row_y: float, col_width: float, cell_height: float = None):
        """渲染图片单元格（显示占位符或图片路径首字符）"""
        if cell_height is None:
            cell_height = self._row_height
        img_size = min(col_width - 16, cell_height - 8, 32)
        if img_size < 8:
            return
        img_x = cx + (col_width - img_size) / 2
        img_y = row_y + (cell_height - img_size) / 2

        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)

        # 绘制占位背景
        context.draw_rectangle(
            Rect(img_x, img_y, img_size, img_size),
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=4
        )

        # 如果有值, 显示首字符作为占位
        if cell_value:
            display = str(cell_value)[:2]
            font = Font(size=10, weight=400)
            text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
            text_rect = Rect(img_x, img_y + (img_size - 10) / 2, img_size, 10)
            context.draw_text(display, text_rect, font, Color.from_tuple(text_rgb))



# ===== VirtualTable =====

class VirtualTable(
    VirtualTableDataMixin,
    VirtualTableSortMixin,
    VirtualTableFilterMixin,
    VirtualTablePaginationMixin,
    VirtualTableSelectionMixin,
    VirtualTableEditMixin,
    VirtualTableClipboardMixin,
    VirtualTableEventsMixin,
    VirtualTableRenderMixin,
    VirtualTableCellsMixin,
    _VirtualScrollContainer,
):
    """虚拟滚动数据表格组件 - VTable 风格"""

    # ===== 类级常量：字符宽度估算表（FONT_SIZE_BASE=14 时）=====
    _ASCII_CHAR_W = 7.0   # 等宽字体下 ASCII 平均宽度
    _CJK_CHAR_W = 14.0    # CJK 全角字符宽度
    _DIGIT_CHAR_W = 8.0
    # 单元格水平内边距（与渲染层 padding=12 对齐）
    _CELL_PADDING = 12.0
    # 省略号额外内边距（左右各 12px）
    _ELLIPSIS_PADDING = 24.0
    # ===== 布局常量（可被子类覆盖）=====
    _CHECKBOX_SIZE = 16          # checkbox 边长
    _MENU_ITEM_HEIGHT = 28       # 右键菜单项高度
    _MENU_WIDTH = 160            # 右键菜单宽度
    _WHEEL_STEP = 40             # 滚轮步长
    _RESIZE_HIT_RADIUS = 4       # 列宽拖拽热区半径

    def __init__(
        self,
        columns: List[TableColumn] = None,
        records: List[Dict] = None,
        data: List[Dict] = None,
        row_count: int = None,
        row_builder: Callable[[int], Dict] = None,
        stripe: bool = True,
        border: bool = True,
        row_height: float = 40,
        header_height: float = 44,
        default_column_width: float = 120,
        row_key: str = '',
        empty_tip: Union[str, Dict] = None,
        tooltip_enabled: bool = True,
        on_row_click: Callable[[int, Dict], None] = None,
        on_sort: Callable[[str, str], None] = None,
        on_select: Callable[[Any], None] = None,
        on_cell_click: Callable[[int, int, Any], None] = None,
        scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        frozen_col_count: int = 0,
        frozen_row_count: int = 0,
        width_mode: Union[TableWidthMode, str] = TableWidthMode.FIXED,
        select_mode: Union[TableSelectMode, str] = TableSelectMode.NONE,
        multiple_sort: bool = False,
        pagination: Dict = None,
        summary: Dict = None,
        row_height_func: Callable[[Dict, int], float] = None,
        header_groups: List[Dict] = None,
        ellipsis: bool = True,
        **kwargs
    ):
        """Initialize VirtualTable.

        Args:
            columns: 列定义列表（TableColumn 列表）
            records: 数据行列表（字典列表），VTable 风格参数
            data: 数据行列表，兼容旧版（与 records 等效，records 优先）
            row_count: 数据行总数，与 records/data 二选一（延迟构建模式）
            row_builder: 行数据构建器，接收索引返回字典
            stripe: 是否显示斑马纹
            border: 是否显示边框
            row_height: 行高
            header_height: 表头高度
            default_column_width: 默认列宽（列未指定 width 时使用）
            row_key: 行唯一键字段名，为空则使用索引作为 key
            empty_tip: 空数据提示，可为字符串或 {'text': str, 'icon': str}
            tooltip_enabled: 是否启用单元格超长省略提示
            on_row_click: 行点击回调 (row_idx, row_data)
            on_sort: 排序回调 (field, order)
            on_select: 选择变更回调 (selected_info)
            on_cell_click: 单元格点击回调 (row_idx, col_idx, cell_value)
            scrollbar_mode: 滚动条模式
            frozen_col_count: 冻结列数（左侧固定列数）
            frozen_row_count: 冻结行数（顶部固定数据行数，不含表头）
            width_mode: 容器级列宽模式 fixed/adaptive/auto
            select_mode: 选择模式 none/cell/row/multi_row
            multiple_sort: 是否支持多列排序
            pagination: 分页配置 {'per_page_count': int, 'current_page': int, 'total_count': int|None}
            summary: 表尾汇总配置 {'height': float, 'cells': {col_key: {'text': str, 'align': str, 'bg': str, 'color': str}}}
                     或 {'height': float, 'auto_sum': True} 自动求和数值列
            row_height_func: 动态行高计算函数 (row_data, row_idx) -> height，为 None 则使用固定行高
            header_groups: 列分组表头配置
            ellipsis: 内容超出宽度时显示省略号，鼠标悬停显示 tooltip
        """
        self._hovered_row = -1
        self._hovered_col = -1
        self._sort_states = []  # [(key, 'asc'|'desc'), ...]
        self._selected_keys: Set[Any] = set()
        self._selected_cells: Set[Tuple[Any, int]] = set()
        self._col_widths_cache = None
        self._frozen_col_count = frozen_col_count
        if frozen_row_count > 0:
            logger.warning("frozen_row_count 暂未实现，已自动置为 0")
        self._frozen_row_count = 0  # 强制为 0（暂未实现）
        self._width_mode = self.convert_enum(width_mode, TableWidthMode)
        self._select_mode = self.convert_enum(select_mode, TableSelectMode)
        self._multiple_sort = multiple_sort
        self._pagination = None
        self._sorted_indices = None  # 排序后的行索引映射
        self._summary_config = summary  # 表尾汇总配置
        self._summary_height = (summary or {}).get('height', row_height) if summary else 0
        self._row_height_func = row_height_func  # 动态行高函数
        self._row_heights_cache: Optional[List[float]] = None  # 行高缓存
        self._row_offsets_cache: Optional[List[float]] = None  # 行偏移量缓存
        self._header_groups = header_groups  # 列分组表头配置
        self._header_levels = self._calc_header_levels(header_groups) if header_groups else 1
        self._ellipsis = ellipsis  # 内容超长显示省略号

        # 水平虚拟滚动状态
        self._h_scroll_offset: float = 0  # 水平滚动偏移量
        self._h_max_scroll: float = 0  # 水平最大滚动距离
        self._h_scrollbar = None  # 水平滚动条
        self._enable_h_scroll: bool = True  # 是否启用水平虚拟滚动

        # 渲染缓存
        self._coord_cache_sig = None  # 坐标缓存签名
        self._col_abs_x_cache: List[float] = []  # 列绝对 x 缓存
        self._row_abs_y_cache: List[float] = []  # 行绝对 y 缓存
        self._body_font_cache = None  # 正文字体缓存
        self._col_widths_dirty: bool = True  # 列宽缓存是否脏
        self._col_widths_input_w: float = 0  # 列宽计算时的容器宽度
        self._col_content_sig = None  # 内容宽度缓存签名
        self._col_content_width_cache: Dict[str, float] = {}  # 列内容宽度缓存

        # VTable 新增属性
        self._default_column_width = default_column_width
        self._row_key = row_key or ''
        self._empty_tip = empty_tip
        self._tooltip_enabled = tooltip_enabled
        self._manual_widths: Dict[str, float] = {}  # 手动调整后的列宽 {col_key: width}
        self._resize_col_idx: Optional[int] = None  # 正在拖拽调整的列索引
        self._resize_start_x: float = 0
        self._resize_start_width: float = 0
        self._hovered_divider: Optional[int] = None  # 悬停的分割线对应的列索引

        # Tooltip
        self._cell_tooltip = None
        self._tooltip_hovered_cell: Optional[Tuple[int, int]] = None

        # 单元格编辑状态
        self._editing_cell: Optional[Tuple[int, int]] = None  # (row_idx, col_idx)
        self._editing_value: str = ''
        self._editor_component = None  # 编辑器组件实例（Input/Select）
        self._edit_history: List[Dict] = []  # 撤销栈 [{'row_key', 'col_key', 'old_value', 'new_value'}]
        self._redo_history: List[Dict] = []  # 重做栈
        self._on_cell_edit: Callable = kwargs.pop('on_cell_edit', None)
        self._edit_error: Optional[str] = None  # 当前编辑校验错误信息

        # 键盘导航状态
        self._focused_cell: Optional[Tuple[int, int]] = None  # (row_idx, col_idx)
        self._keyboard_navigation_enabled: bool = True

        # Key 索引缓存
        self._key_index_cache: Dict[Any, int] = {}  # row_key -> data_index

        # Checkbox 状态缓存（用于增量更新优化）
        self._checkbox_counts_cache: Dict = {'checked': 0, 'unchecked': 0, 'indeterminate': False}
        self._checkbox_cache_signature = None

        # 列拖拽排序状态
        self._dragging_col_idx: Optional[int] = None
        self._drag_over_col_idx: Optional[int] = None

        # 筛选状态
        self._filter_states: Dict[str, Any] = {}  # {col_key: filter_value}
        self._filtered_indices: Optional[List[int]] = None  # 筛选后的行索引映射
        self._filter_panel_open: Optional[int] = None  # 打开筛选面板的列索引

        # 右键菜单状态
        self._context_menu: Optional[Dict] = None  # {'x', 'y', 'row_idx', 'col_idx'}

        # 复制粘贴状态
        self._clipboard: Optional[str] = None

        # 从 kwargs 中提取 overscan_count，父类使用默认值 5，我们优先使用自己的默认值
        user_overscan = kwargs.pop('overscan_count', None)
        super().__init__(
            scrollbar_mode=scrollbar_mode,
            scroll_direction='vertical',
            **kwargs
        )
        if user_overscan is not None:
            self._overscan_count = user_overscan
        else:
            self._overscan_count = 2

        # 创建水平滚动条
        if self._enable_h_scroll and self._scrollbar_mode != ScrollbarMode.NEVER:
            self._h_scrollbar = Scrollbar(
                orientation='horizontal',
                mode=self._scrollbar_mode,
                on_scroll=self._on_h_scrollbar_scroll
            )
            self.add_child(self._h_scrollbar)

        self.columns = columns or []

        # 数据初始化: records 优先, 其次 data, 其次 row_count + row_builder
        actual_data = records if records is not None else data
        if actual_data is not None:
            self._data = actual_data
            self._row_count = len(actual_data)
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
        self._on_select = on_select
        self._on_cell_click = on_cell_click

        if pagination is not None:
            self.pagination = pagination

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
        self.on(EventType.MOUSE_DOUBLE_CLICK, self._handle_double_click)
        self.on(EventType.CONTEXT_MENU, self._handle_right_click)
        self.on(EventType.KEY_DOWN, self._handle_key_down)

    # ===== VTable 风格公开接口 =====



