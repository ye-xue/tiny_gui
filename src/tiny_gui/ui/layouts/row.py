"""
Row 布局组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from ..enums import MainAxisAlignment, CrossAxisAlignment, MainAxisSize
from ._flex_container import _FlexContainer


class Row(_FlexContainer):
    """水平布局容器（Flutter Row）

    子组件按水平方向排列，从左到右。

    Args:
        children: 子组件列表
        main_axis_align: 主轴对齐方式
        cross_axis_align: 交叉轴对齐方式
        main_axis_size: 主轴尺寸策略 ('min' - 适应内容, 'max' - 填满父容器)
        spacing: 子组件间距
        padding: 内边距
    """

    _is_horizontal = True
    _default_main_axis_size = MainAxisSize.MAX
    _default_cross_axis_align = CrossAxisAlignment.CENTER

    def get_preferred_size(self) -> Tuple[int, int]:
        if not self._children:
            return (100, 50)

        total_width = 0
        max_height = 0

        for child in self._children:
            w, h = child.get_preferred_size()
            total_width += w + self.spacing
            max_height = max(max_height, h)

        total_width += self.padding * 2 - self.spacing
        return (total_width, max_height + self.padding * 2)
