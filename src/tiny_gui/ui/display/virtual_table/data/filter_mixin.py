"""VirtualTable 筛选 Mixin

从原 __init__.py 拆分而来。负责：
- 列筛选状态管理（_filter_states）
- 筛选索引映射生成（_filtered_indices）
- 自定义筛选函数支持（col.filter_func）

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
        """设置列筛选条件"""
        if filter_value is None or filter_value == "":
            self._filter_states.pop(col_key, None)
        else:
            self._filter_states[col_key] = filter_value
        self._apply_filter()
        self.request_layout()
        self.request_repaint()

    def clear_filter(self: "VirtualTableHost", col_key: Optional[str] = None):
        """清除筛选条件"""
        if col_key:
            self._filter_states.pop(col_key, None)
        else:
            self._filter_states.clear()
        self._apply_filter()
        self.request_layout()
        self.request_repaint()

    def _apply_filter(self: "VirtualTableHost"):
        """应用筛选，生成筛选后的行索引映射"""
        if not self._filter_states or not self._data:
            if self._filter_states and self._row_count > 0 and self._row_builder is not None:
                logger.warning("筛选在 row_builder 模式下不可用（数据按需构建，无法预筛选）")
            self._filtered_indices = None
            return

        # 预构建 col_key -> col_def 映射，避免每行 O(n) 列查找
        col_map = {c.key: c for c in self._columns}

        self._filtered_indices = []
        for i, row_data in enumerate(self._data):
            match = True
            for col_key, filter_value in self._filter_states.items():
                col = col_map.get(col_key)
                cell_value = row_data.get(col_key, "")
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

        # 筛选改变了显示索引→数据索引的映射，行高缓存需失效
        self._invalidate_row_heights()

    def get_filtered_count(self: "VirtualTableHost") -> int:
        """获取筛选后的行数"""
        if self._filtered_indices is not None:
            return len(self._filtered_indices)
        return self._get_total_row_count()
