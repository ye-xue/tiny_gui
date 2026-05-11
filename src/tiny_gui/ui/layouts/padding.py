"""
Padding 布局组件
"""

from typing import Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Padding(Component):
    """内边距容器（Flutter Padding）

    在子组件周围添加内边距。

    Args:
        child: 子组件
        padding: 内边距，可以是：
            - int: 四边统一边距
            - tuple(left, top, right, bottom): 分别设置四边

    Example:
        Padding(padding=20, child=Text(text="Hello"))

        Padding(padding=(10, 20, 10, 20), child=Button(text="按钮"))
    """

    def __init__(self, padding: Union[int, Tuple[int, int, int, int]] = 0,
                 child: Component = None, key=None):
        super().__init__(key=key)

        if isinstance(padding, int):
            self.padding_left = padding
            self.padding_top = padding
            self.padding_right = padding
            self.padding_bottom = padding
        else:
            self.padding_left, self.padding_top, self.padding_right, self.padding_bottom = padding

        if child:
            self.add_child(child)

    @property
    def padding(self) -> Tuple[int, int, int, int]:
        return (self.padding_left, self.padding_top, self.padding_right, self.padding_bottom)

    @padding.setter
    def padding(self, value: Union[int, Tuple[int, int, int, int]]):
        if isinstance(value, int):
            self.padding_left = value
            self.padding_top = value
            self.padding_right = value
            self.padding_bottom = value
        else:
            self.padding_left, self.padding_top, self.padding_right, self.padding_bottom = value
        self.request_layout()

    @property
    def padding_horizontal(self) -> int:
        return self.padding_left + self.padding_right

    @property
    def padding_vertical(self) -> int:
        return self.padding_top + self.padding_bottom

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._children:
            child_w, child_h = self._children[0].get_preferred_size()
            return (child_w + self.padding_horizontal, child_h + self.padding_vertical)
        return (self.padding_horizontal, self.padding_vertical)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            width = max(constraints.min_width, min(self.padding_horizontal, constraints.max_width))
            height = max(constraints.min_height, min(self.padding_vertical, constraints.max_height))
            return constraints.constrain(width, height)

        child = self._children[0]

        child_constraints = BoxConstraints(
            min_width=max(0, constraints.min_width - self.padding_horizontal),
            max_width=max(0, constraints.max_width - self.padding_horizontal),
            min_height=max(0, constraints.min_height - self.padding_vertical),
            max_height=max(0, constraints.max_height - self.padding_vertical),
        )

        child_width, child_height = child.layout(child_constraints)

        child.set_bounds_internal(
            self.padding_left, self.padding_top, child_width, child_height
        )

        self.width = child_width + self.padding_horizontal
        self.height = child_height + self.padding_vertical

        return constraints.constrain(self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y
