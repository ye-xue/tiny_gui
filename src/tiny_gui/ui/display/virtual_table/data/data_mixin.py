"""VirtualTable 数据访问 + key 索引 Mixin

从原 __init__.py 拆分而来。负责：
- records/data 属性访问与 setter
- 响应式数据源（create_reactive_list）增量同步
- row_key 索引懒构建与失效
- 显示行索引 → 数据行索引映射（筛选+排序）

数据调整统一走响应式数据源（ReactiveList 的 list 兼容接口：
append / remove / 下标赋值 / clear 等），表格不再提供 CRUD 方法。

参考 VTable 的 DataSource/CachedDataSource：数据层管理原始数据，
排序/筛选通过索引映射实现，不修改原始数据顺序。
"""

from typing import Any, Callable, Dict, List, Optional, Union

from .....core.logger import logger
from .....core.reactive import ReactiveList


class VirtualTableDataMixin:
    """数据访问 + key 索引 mixin for VirtualTable"""

    @property
    def records(self) -> List[Dict]:
        """当前表全部数据（普通 list）"""
        return self._data

    @records.setter
    def records(self, value: Union[List[Dict], ReactiveList]):
        self._set_data(value)

    @property
    def data(self) -> List[Dict]:
        """兼容旧版: 等同于 records"""
        return self._data

    @data.setter
    def data(self, value: Union[List[Dict], ReactiveList]):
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
        self._row_key = value or ""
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

    # ===== 响应式数据源（create_reactive_list）=====

    def _handle_reactive_list_bind(self, prop_name: str, value: ReactiveList):
        """组件层 ReactiveList 专用绑定 hook：records/data 走增量数据源"""
        if prop_name in ("records", "data"):
            self._set_data_source(value)

    def _set_data_source(self, source: ReactiveList):
        """设置响应式数据源：注册增量订阅 + 首次同步

        数据调整统一通过 ReactiveList 的 list 兼容接口
        （append / remove / 下标赋值 / clear 等），表格自动增量刷新。
        """
        self._unsubscribe_data_source()
        self._data_source = source
        self._row_builder = None
        if source is not None:
            self._data_source_cleanup = source.on_change(lambda _source: self._sync_from_source())
        self._sync_from_source()

    def _unsubscribe_data_source(self):
        """注销数据源订阅（切换/卸载时调用）"""
        if self._data_source_cleanup is not None:
            self._data_source_cleanup()
            self._data_source_cleanup = None
        self._data_source = None

    def _sync_from_source(self):
        """数据源变更后的增量同步

        - 引用级更新（无列表复制），不重置滚动位置
        - 行数变化触发 relayout（滚动范围更新），否则仅 repaint
        - 列宽缓存依赖签名 (row_count, id(list)) 自愈，无需手动失效
        - 修剪已失效的选中状态
        """
        if self._data_source is None:
            return

        old_count = self._row_count
        self._data = self._data_source()
        self._row_count = len(self._data)
        self._invalidate_key_index()
        self._invalidate_sort()
        self._apply_filter()  # 数据变化后重筛（修复筛选索引漂移）
        self._prune_selected_state()

        if self._row_count != old_count:
            self.request_layout()
        else:
            self.request_repaint()

    def _prune_selected_state(self):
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

    # ===== 数据访问 =====

    def _set_data(self, value: Union[List[Dict], ReactiveList]):
        """统一的数据设置入口（普通 list / 整表替换）"""
        if self._data_source is not None:
            logger.warning(
                "records/data 赋普通 list 会切断响应式数据源订阅，此后数据源的 "
                "append/insert/remove/下标赋值/clear 将不再同步到表格；"
                "如需整表替换且保持响应式，请使用切片赋值：records[:] = new_list"
            )
        self._unsubscribe_data_source()
        self._data = value or []
        self._row_count = len(self._data)
        self._row_builder = None
        self._selected_keys.clear()
        self._selected_cells.clear()
        self._invalidate_sort()
        self._invalidate_col_widths()  # 数据变化可能影响 AUTO/MAX 列宽估算
        self._invalidate_key_index()
        self._apply_filter()  # 数据变化后重筛（修复筛选索引漂移）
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
            if 0 <= idx < len(self._data) and self._data[idx].get(self._row_key) == key:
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
        """获取总行数（考虑筛选）"""
        if self._filtered_indices is not None:
            return len(self._filtered_indices)
        return self._row_count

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
