"""
Center 居中布局组件（Flutter Center）
"""

from typing import Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Center(Component):
    """居中布局容器（Flutter Center）

    将子组件在水平和垂直方向同时居中。

    Args:
        child: 子组件
    """

    def __init__(self, child: Component = None, key=None):
        super().__init__(key=key)
        if child:
            self.add_child(child)

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._children:
            return self._children[0].get_preferred_size()
        return (100, 50)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            result = constraints.constrain(0, 0)
            return result

        child = self._children[0]

        child_constraints = BoxConstraints(
            min_width=0,
            max_width=constraints.max_width if constraints.max_width != float('inf') else float('inf'),
            min_height=0,
            max_height=constraints.max_height if constraints.max_height != float('inf') else float('inf')
        )

        child_w, child_h = child.layout(child_constraints)

        if child_w == float('inf'):
            child_w = constraints.max_width if constraints.max_width != float('inf') else 100
        if child_h == float('inf'):
            child_h = constraints.max_height if constraints.max_height != float('inf') else 50

        available_w = constraints.max_width if constraints.max_width != float('inf') else child_w
        available_h = constraints.max_height if constraints.max_height != float('inf') else child_h

        pos_x = max(0, (available_w - child_w) // 2)
        pos_y = max(0, (available_h - child_h) // 2)

        child.set_bounds_internal(pos_x, pos_y, child_w, child_h)

        return constraints.constrain(available_w, available_h)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y
