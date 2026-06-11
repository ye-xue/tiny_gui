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
    """

    _is_horizontal = False
    _default_main_axis_size = MainAxisSize.MAX
    _default_cross_axis_align = CrossAxisAlignment.CENTER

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
