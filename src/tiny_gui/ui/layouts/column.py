"""
Column 布局组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from ..enums import MainAxisAlignment, CrossAxisAlignment, MainAxisSize
from ._flex_container import _FlexContainer


class Column(_FlexContainer):
    """垂直布局容器（Flutter Column）

    子组件按垂直方向排列，从上到下。

    Args:
        children: 子组件列表
        main_axis_align: 主轴对齐方式
        cross_axis_align: 交叉轴对齐方式
        main_axis_size: 主轴尺寸策略 ('min' - 适应内容, 'max' - 填满父容器)
        spacing: 子组件间距
        padding: 内边距
    """

    _is_horizontal = False
    _default_main_axis_size = MainAxisSize.MIN
    _default_cross_axis_align = CrossAxisAlignment.START

    def get_preferred_size(self) -> Tuple[int, int]:
        if not self._children:
            return (100, 50)

        max_width = 0
        total_height = 0

        for child in self._children:
            w, h = child.get_preferred_size()
            max_width = max(max_width, w)
            total_height += h + self.spacing

        total_height += self.padding * 2 - self.spacing
        return (max_width + self.padding * 2, total_height)
