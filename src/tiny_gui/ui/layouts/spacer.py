"""
Spacer 弹性间距组件（Flutter Spacer）

在 Row/Column 中占据弹性空间，用于在组件之间创建可自动调整的间距。
"""

from typing import Tuple

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints
from .flexible import Expanded


class Spacer(Expanded):
    """弹性间距组件（Flutter Spacer）

    在 Row/Column 中，按 flex 比例占据主轴方向的剩余空间。
    继承自 Expanded（fit='fill'），相当于 Expanded(SizedBox()) 的便捷封装。
    """

    @property
    def flex(self) -> int:
        return self._flex

    @flex.setter
    def flex(self, value: int):
        self._flex = value

    @property
    def min_size(self) -> int:
        return self._min_size

    @min_size.setter
    def min_size(self, value: int):
        self._min_size = value

    def __init__(self, flex: int = 1, min_size: int = 0, key=None):
        """初始化 Spacer。

        Args:
            flex: 弹性比例系数。
            min_size: 最小尺寸。
            key: 组件标识键。
        """
        super().__init__(flex=flex, key=key)
        self.min_size = min_size

    def get_preferred_size(self) -> Tuple[float, float]:
        return (0.0, 0.0)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        width = max(0, constraints.min_width if constraints.min_width != float("inf") else 0)
        height = max(0, constraints.min_height if constraints.min_height != float("inf") else 0)
        result = constraints.constrain(width, height)
        return result

    def render(self, context: IGraphicsContext):
        pass
