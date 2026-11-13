"""VirtualTable 数据访问 + key 索引 Mixin

从原 __init__.py 拆分而来。负责：
- records 属性访问与 setter
- row_key 索引懒构建与失效
- 显示行索引 → 数据行索引映射（筛选+排序）

数据调整统一走响应式信号（create_signal），表格通过 bind() 自动订阅更新。

参考 VTable 的 DataSource/CachedDataSource：数据层管理原始数据，
排序/筛选通过索引映射实现，不修改原始数据顺序。

选择态约定（VT13）：``row_key`` 是选择态的编码依据。运行期重排 / 增删行时
**必须提供稳定 ``row_key``**；无 ``row_key`` 时选择按数组下标编码，数据整体
替换会直接清空选择，不会按位置猜测迁移（否则头部插入行会让选择静默漂移）。
"""

from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Tuple

if TYPE_CHECKING:
    from .._typing import VirtualTableHost


class VirtualTableDataMixin:
    """数据访问 + key 索引 mixin for VirtualTable"""

    _columns: List
    _data: List[Dict]
    _key_index_cache: Optional[Dict[Any, int]]
    # 焦点单元格按显示行索引存储；数据/筛选变化后由 _clamp_focused_cell 钳制（VT12）
    _focused_cell: Optional[Tuple[int, int]]
    scroll_offset: float

    @property
    def data_source(self: Any) -> List[Dict]:
        """当前表全部数据（普通 list）。"""
        return list(self._data)

    @data_source.setter
    def data_source(self: Any, value: List[Dict]):
        self._set_data(value)

    @property
    def row_count(self: "VirtualTableHost") -> int:
        return self._row_count

    @row_count.setter
    def row_count(self: "VirtualTableHost", value: int):
        self._row_count = value
        self._invalidate_content_cache()  # VT9/VT18：行数变化影响内容宽采样
        self._prune_selected_state()
        self._invalidate_sort()
        self._invalidate_key_index()
        self._apply_filter()  # VT18：运行时改行数后筛选索引不能残留旧值
        self.scroll_offset = 0.0
        self.request_layout()

    @property
    def row_builder(self: "VirtualTableHost") -> Optional[Callable[[int], Dict]]:
        return self._row_builder

    @row_builder.setter
    def row_builder(self: "VirtualTableHost", value: Optional[Callable[[int], Dict]]):
        self._row_builder = value
        self._invalidate_content_cache()  # VT9/VT18：行构建器变化影响内容
        self._prune_selected_state()
        self._invalidate_sort()
        self._invalidate_key_index()
        self._apply_filter()
        self.request_layout()

    @property
    def columns(self: Any) -> List:
        return list(self._columns)

    @columns.setter
    def columns(self: Any, value):
        self._columns = value or []
        self._invalidate_content_cache()  # VT9：列定义变化必须重采样 AUTO/MAX 宽度
        if hasattr(self, "_clipboard_placeholders"):
            self._clipboard_placeholders.clear()  # VT14：列变化后旧占位坐标失效
        self.request_layout()

    @property
    def row_key(self: "VirtualTableHost") -> Optional[str]:
        return self._row_key

    @row_key.setter
    def row_key(self: "VirtualTableHost", value: Optional[str]):
        new_key = value
        if self._row_key != new_key:
            self._row_key = new_key
            # 选择态以旧 key 编码，换 key 后旧值已无法解析：失效懒索引并清空，
            # 避免 get_select_records() 静默返回空 / 错记录（VT13）。
            self._invalidate_key_index()
            self._selected_keys.clear()
            self._selected_cells.clear()
        self.request_repaint()

    @property
    def empty_tip(self: "VirtualTableHost"):
        return self._empty_tip

    @empty_tip.setter
    def empty_tip(self: "VirtualTableHost", value):
        self._empty_tip = value
        self.request_repaint()

    @property
    def row_height_func(self: "VirtualTableHost") -> Optional[Callable]:
        return self._row_height_func

    @row_height_func.setter
    def row_height_func(self: "VirtualTableHost", value):
        self._row_height_func = value
        self._invalidate_row_heights()
        self.request_layout()

    # ===== 数据访问 =====

    def _set_data(self: "VirtualTableHost", value: List[Dict]):
        """统一的数据设置入口（普通 list / 信号更新）"""
        self._data = value or []
        self._row_count = len(self._data)
        self._row_builder = None
        self._invalidate_content_cache()  # VT9：整体替换 / 行数不变的原地替换
        if not self._row_key:
            # 无稳定 row_key 时选择以数组下标编码，头部插入/删除行会让选择
            # 静默漂移到别的记录；整体替换一律清空（VT13，见模块 docstring）。
            self._selected_keys.clear()
            self._selected_cells.clear()
        self._prune_selected_state()
        self._invalidate_sort()
        self._invalidate_key_index()
        self._apply_filter()
        if self._row_count != getattr(self, "_prev_row_count", 0):
            self._prev_row_count = self._row_count
        # 行数不变的原地替换同样必须重布局：AUTO/MAX 列宽、max_scroll、
        # 动态行高都依赖内容；相关缓存已由 _invalidate_content_cache 失效（VT18）。
        self.request_layout()

    def _prune_selected_state(self: "VirtualTableHost"):
        """修剪已不存在的选中行/单元格（数据源删除行后）"""
        if self._selected_keys:
            if self._row_key:
                self._selected_keys = {
                    key for key in self._selected_keys if self._get_data_index_by_key(key) >= 0
                }
            else:
                self._selected_keys = {key for key in self._selected_keys if 0 <= key < len(self._data)}
        if self._selected_cells:
            if self._row_key:
                self._selected_cells = {
                    (key, col)
                    for key, col in self._selected_cells
                    if self._get_data_index_by_key(key) >= 0
                }
            else:
                self._selected_cells = {
                    (key, col) for key, col in self._selected_cells if 0 <= key < len(self._data)
                }

    def _clamp_focused_cell(self: "VirtualTableHost"):
        """数据 / 筛选 / 排序变化后钳制焦点单元格（VT12）。

        焦点按显示行索引存储，显示行数变小时旧索引会越界；空表时直接清空。
        由 ``_apply_filter`` 统一触发（排序、筛选、数据替换都会经过该入口）。
        """
        if self._focused_cell is None:
            return
        row, col = self._focused_cell
        total = self._get_total_row_count()
        if not (0 <= row < total) or not (0 <= col < len(self._columns)):
            self._focused_cell = None

    def _get_row_key(self: "VirtualTableHost", data_index: int) -> Any:
        """获取指定数据索引对应的行 key"""
        if self._row_key:
            if 0 <= data_index < len(self._data):
                return self._data[data_index].get(self._row_key)
            return None
        return data_index

    def _get_data_index_by_key(self: "VirtualTableHost", key: Any) -> int:
        """通过 key 查找数据索引（O(1) 查询，懒构建索引）"""
        if self._row_key:
            # 懒构建索引
            if self._key_index_cache is None:
                self._rebuild_key_index()
            if self._key_index_cache is None:  # 重建失败兜底（不应发生）
                return -1
            idx = self._key_index_cache.get(key, -1)
            # 防御性校验：索引可能因数据变更而过期
            if 0 <= idx < len(self._data) and self._data[idx].get(self._row_key) == key:
                return idx
            # 索引过期，回退重建（兜底）
            self._rebuild_key_index()
            return self._key_index_cache.get(key, -1)
        else:
            if isinstance(key, int) and 0 <= key < len(self._data):
                return key
            return -1

    def _rebuild_key_index(self: "VirtualTableHost"):
        """重建 row_key -> data_index 索引（仅在 _row_key 有效时构建）"""
        if not self._row_key:
            self._key_index_cache = None
            return
        self._key_index_cache = {}
        for i, row in enumerate(self._data):
            k = row.get(self._row_key)
            if k is not None:
                self._key_index_cache[k] = i

    def _invalidate_key_index(self: "VirtualTableHost"):
        """标记 key 索引失效（下次查询时懒重建）"""
        self._key_index_cache = None

    def _get_row_data(self: "VirtualTableHost", index: int) -> Optional[Dict]:
        """获取指定行的数据（考虑排序/筛选映射）"""
        real_index = self._resolve_row_index(index)
        if self._row_builder is not None:
            return self._row_builder(real_index)
        if 0 <= real_index < len(self._data):
            return self._data[real_index]
        return None

    def _resolve_row_index(self: "VirtualTableHost", display_index: int) -> int:
        """将显示行索引转换为实际数据索引（单一映射，只查一次表）

        映射来源（按优先级）：
        - ``_page_indices``：分页切片（display -> 筛选/排序后位置）；
        - ``_filtered_indices``：有筛选时的最终 ``display -> data`` 映射
          （由 ``_apply_filter`` 在排序后的顺序上生成，已包含排序结果）；
        - ``_sorted_indices``：仅排序时的 ``display -> data`` 映射；
        - 恒等映射：既无筛选也无排序。

        严禁把筛选结果再喂给排序数组做二次查表：两者存的都是原始数据下标，
        级联会把显示行解析到完全无关的记录。
        """
        page = getattr(self, "_page_indices", None)
        if page is not None:
            if not (0 <= display_index < len(page)):
                return -1
            display_index = page[display_index]
        indices = self._filtered_indices
        if indices is None:
            indices = self._sorted_indices
        if indices is None:
            return display_index
        if 0 <= display_index < len(indices):
            return indices[display_index]
        return -1

    def _get_total_row_count(self: "VirtualTableHost") -> int:
        """获取总行数（考虑筛选与分页切片）"""
        page = getattr(self, "_page_indices", None)
        if page is not None:
            return len(page)
        if self._filtered_indices is not None:
            return len(self._filtered_indices)
        return self._row_count

    def get_record_by_key(self: "VirtualTableHost", key: Any) -> Optional[Dict]:
        """获取指定 key 对应的记录"""
        data_idx = self._get_data_index_by_key(key)
        if 0 <= data_idx < len(self._data):
            return self._data[data_idx]
        return None

    def get_select_records(self: "VirtualTableHost") -> List[Dict]:
        """获取选择的记录列表"""
        result = []
        for key in self._selected_keys:
            record = self.get_record_by_key(key)
            if record is not None:
                result.append(record)
        return result

    def get_select_keys(self: "VirtualTableHost") -> List[Any]:
        """获取选择行对应的键列表"""
        return list(self._selected_keys)
