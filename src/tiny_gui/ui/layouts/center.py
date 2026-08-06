"""
Center 居中布局组件（Flutter Center）
"""

from typing import Tuple

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component


class Center(Component):
    """居中布局容器（Flutter Center）

    将子组件在水平和垂直方向同时居中。
    """

    def __init__(self, child: Component = None, key=None):
        """初始化 Center。

        Args:
            child: 要居中的子组件。
            key: 组件标识键。
        """
        super().__init__(key=key)
        if child:
            self.add_child(child)

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._children and self._children[0].visible:
            return self._children[0].get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children or not self._children[0].visible:
            # 子组件隐藏时收缩为 0 尺寸
            result = constraints.constrain(0, 0)
            return result

        child = self._children[0]

        child_constraints = BoxConstraints(
            min_width=0,
            max_width=constraints.max_width if constraints.max_width != float("inf") else float("inf"),
            min_height=0,
            max_height=constraints.max_height if constraints.max_height != float("inf") else float("inf"),
        )

        child_w, child_h = child.layout(child_constraints)

        if child_w == float("inf"):
            child_w = constraints.max_width if constraints.max_width != float("inf") else 100
        if child_h == float("inf"):
            child_h = constraints.max_height if constraints.max_height != float("inf") else 50

        available_w = constraints.max_width if constraints.max_width != float("inf") else child_w
        available_h = constraints.max_height if constraints.max_height != float("inf") else child_h

        pos_x = max(0, (available_w - child_w) // 2)
        pos_y = max(0, (available_h - child_h) // 2)

        child.set_bounds_internal(pos_x, pos_y, child_w, child_h)

        return constraints.constrain(available_w, available_h)

    def render(self, context: IGraphicsContext):
        # 局部坐标模型：translate 到自身相对父级的位置，子组件在局部坐标渲染
        context.save()
        context.translate(self.offset_x, self.offset_y)
        for child in self._children:
            if child.visible:
                child.render(context)
        context.restore()
