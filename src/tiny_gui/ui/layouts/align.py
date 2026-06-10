"""
Align 对齐布局组件（Flutter Align）
"""

from typing import Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ..enums import ContainerAlignment


class Align(Component):
    """对齐布局容器（Flutter Align）

    将子组件按指定方式对齐到可用空间中。
    """

    def __init__(self, child: Component = None,
                 alignment: Union[ContainerAlignment, str] = ContainerAlignment.CENTER,
                 key=None):
        """初始化 Align。

        Args:
            child: 要定位的子组件。
            alignment: 对齐方式，可以是 ContainerAlignment 枚举或字符串。
            key: 组件标识键。
        """
        super().__init__(key=key)
        self.alignment = alignment
        if child:
            self.add_child(child)

    @property
    def alignment(self) -> ContainerAlignment:
        return self._alignment

    @alignment.setter
    def alignment(self, value: Union[ContainerAlignment, str]):
        self._alignment = self.convert_enum(value, ContainerAlignment)

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._children:
            return self._children[0].get_preferred_size()
        return (0, 0)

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

        if self._alignment == ContainerAlignment.TOP_LEFT:
            pos_x, pos_y = 0, 0
        elif self._alignment == ContainerAlignment.TOP_CENTER:
            pos_x = max(0, (available_w - child_w) // 2)
            pos_y = 0
        elif self._alignment == ContainerAlignment.TOP_RIGHT:
            pos_x = max(0, available_w - child_w)
            pos_y = 0
        elif self._alignment == ContainerAlignment.CENTER_LEFT:
            pos_x = 0
            pos_y = max(0, (available_h - child_h) // 2)
        elif self._alignment == ContainerAlignment.CENTER:
            pos_x = max(0, (available_w - child_w) // 2)
            pos_y = max(0, (available_h - child_h) // 2)
        elif self._alignment == ContainerAlignment.CENTER_RIGHT:
            pos_x = max(0, available_w - child_w)
            pos_y = max(0, (available_h - child_h) // 2)
        elif self._alignment == ContainerAlignment.BOTTOM_LEFT:
            pos_x = 0
            pos_y = max(0, available_h - child_h)
        elif self._alignment == ContainerAlignment.BOTTOM_CENTER:
            pos_x = max(0, (available_w - child_w) // 2)
            pos_y = max(0, available_h - child_h)
        elif self._alignment == ContainerAlignment.BOTTOM_RIGHT:
            pos_x = max(0, available_w - child_w)
            pos_y = max(0, available_h - child_h)
        else:
            pos_x = max(0, (available_w - child_w) // 2)
            pos_y = max(0, (available_h - child_h) // 2)

        child.set_bounds_internal(pos_x, pos_y, child_w, child_h)

        return constraints.constrain(available_w, available_h)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.render(context)
