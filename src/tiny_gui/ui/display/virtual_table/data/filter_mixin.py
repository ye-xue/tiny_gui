"""VirtualTable 筛选 Mixin

从原 __init__.py 拆分而来。负责：
- 列筛选状态管理（_filter_states）
- 筛选索引映射生成（_filtered_indices）
- 自定义筛选函数支持（col.on_filter）

参考 VTable 的筛选逻辑：筛选不修改原始数据顺序，
而是生成 filtered_indices 映射，渲染时通过映射访问。
"""

from typing import TYPE_CHECKING, Any, List, Optional

from .....core.logger import logger

if TYPE_CHECKING:
    from .._typing import VirtualTableHost


class VirtualTableFilterMixin:
    """筛选 mixin for VirtualTable"""

    _filtered_indices: Optional[List[int]]

    def set_filter(self: "VirtualTableHost", col_key: str, filter_value: Any):
        """设置列筛选条件

        仅 ``None`` / 空字符串表示「清除该列筛选」；``0`` / ``False`` 以及
        其他非字符串值都是**合法筛选值**，会在默认包含匹配中统一转为字符串。
        """
        is_empty = filter_value is None or (isinstance(filter_value, str) and filter_value == "")
        if is_empty:
            self._filter_states.pop(col_key, None)
        else:
            self._filter_states[col_key] = filter_value
        self._apply_filter()
        self.request_layout()
        self.request_repaint()
        self._emit_table_change("filter")

    def clear_filter(self: "VirtualTableHost", col_key: Optional[str] = None):
        """清除筛选条件"""
        if col_key:
            self._filter_states.pop(col_key, None)
        else:
            self._filter_states.clear()
        self._apply_filter()
        self.request_layout()
        self.request_repaint()
        self._emit_table_change("filter")

    def _apply_filter(self: "VirtualTableHost"):
        """重建 ``display -> data`` 单一索引映射（VT1）

        筛选改变显示行集合 / 顺序，AUTO/MAX 列宽采样需重算（VT9）。

        筛选作用于**排序后的顺序**：以 ``_sorted_indices``（未排序时为自然顺序）
        作为基准序列，逐项取出原始数据行做匹配，命中的「原始数据下标」按显示
        顺序存入 ``_filtered_indices``。因此：

        - ``_filtered_indices`` 在有筛选时就是最终映射，``_resolve_row_index``
          只需一次查表，不再级联排序数组；
        - 无筛选时置 ``None``，由 ``_resolve_row_index`` 直接用 ``_sorted_indices``
          或恒等映射；
        - 排序状态变化后 ``_apply_sort`` 会回调本方法重建映射，保证两者始终同源。
        """
        self._invalidate_content_cache()
        if not self._filter_states or not self._data:
            if self._filter_states and self._row_count > 0 and self._row_builder is not None:
                logger.warning("筛选在 row_builder 模式下不可用（数据按需构建，无法预筛选）")
            self._filtered_indices = None
            # 分页切片基于筛选结果，筛选变化后必须重建
            self._rebuild_page_indices()
            # 无筛选态也属于「显示顺序变化」，行高缓存必须失效（VT8）
            self._invalidate_row_heights()
            self._clamp_focused_cell()  # VT12：显示行数变化后钳制焦点
            self._on_viewport_changed()  # VT15：数据/筛选变化关闭旧右键菜单与 tooltip
            return

        # 预构建 col_key -> col_def 映射，避免每行 O(n) 列查找
        col_map = {c.key: c for c in self._columns}

        # 基准序列：排序结果（data 下标）或自然顺序
        base: Any = self._sorted_indices
        if base is None:
            base = range(len(self._data))

        display_indices: List[int] = []
        for data_idx in base:
            if not 0 <= data_idx < len(self._data):
                continue
            row_data = self._data[data_idx]
            match = True
            for col_key, filter_value in self._filter_states.items():
                col = col_map.get(col_key)
                field = col.data_index if col is not None else col_key
                cell_value = row_data.get(field, "")
                if col and col.on_filter:
                    if not col.on_filter(filter_value, row_data):
                        match = False
                        break
                else:
                    # 默认包含匹配：筛选值可为数字 / 布尔 / 枚举等任意类型，
                    # 统一转字符串后再做包含判断；filter_func 分支仍透传原值。
                    if str(filter_value) not in str(cell_value):
                        match = False
                        break
            if match:
                display_indices.append(data_idx)

        self._filtered_indices = display_indices
        # 分页切片基于筛选结果，筛选变化后必须重建
        self._rebuild_page_indices()
        # 显示顺序/行数变化，按显示行计算的行高缓存必须失效
        self._invalidate_row_heights()
        self._clamp_focused_cell()  # VT12：筛选结果变化后钳制焦点
        self._on_viewport_changed()  # VT15：筛选结果变化关闭旧右键菜单与 tooltip

    def get_filter(self: "VirtualTableHost", col_key: str) -> Any:
        """获取列当前筛选值（未筛选返回 None）。"""
        return self._filter_states.get(col_key)

    def get_filtered_count(self: "VirtualTableHost") -> int:
        """获取筛选后的行数"""
        if self._filtered_indices is not None:
            return len(self._filtered_indices)
        return self._get_total_row_count()
