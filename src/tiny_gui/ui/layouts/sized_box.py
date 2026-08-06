"""
SizedBox 布局组件
"""

from typing import Tuple

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component


class SizedBox(Component):
    """固定尺寸容器（Flutter SizedBox）

    创建一个具有指定宽度和/或高度的盒子。
    如果未指定宽度或高度，将适应子组件的大小。

    Example:
        # 固定尺寸
        SizedBox(width=100, height=50, child=Button(text="按钮"))

        # 仅固定宽度
        SizedBox(width=200, child=Text(text="文本"))

        # 作为间距使用
        SizedBox(height=20)  # 垂直间距
        SizedBox(width=10)   # 水平间距
    """

    def __init__(self, width: int = None, height: int = None, child: Component = None, key=None):
        """
        Args:
            width: 固定宽度（None 表示自适应）
            height: 固定高度（None 表示自适应）
            child: 子组件
        """
        super().__init__(key=key)
        self.preferred_width = width
        self.preferred_height = height
        if child:
            self.add_child(child)

    def get_preferred_size(self) -> Tuple[int, int]:
        """返回固定尺寸或子组件尺寸"""
        if self._children and self._children[0].visible:
            child_w, child_h = self._children[0].get_preferred_size()
            width = self.preferred_width if self.preferred_width is not None else child_w
            height = self.preferred_height if self.preferred_height is not None else child_h
            return (width, height)
        else:
            # 没有子组件（或子组件隐藏）时，使用固定尺寸或默认值
            return (self.preferred_width or 0, self.preferred_height or 0)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """SizedBox 布局：应用固定尺寸约束"""
        if not self._children or not self._children[0].visible:
            # 子组件隐藏时：保留固定尺寸，未设定维度收缩为 0
            width = self.preferred_width if self.preferred_width is not None else 0
            height = self.preferred_height if self.preferred_height is not None else 0
            self.width, self.height = constraints.constrain(width, height)
            return (self.width, self.height)

        child = self._children[0]

        if self.preferred_width is not None and self.preferred_height is not None:
            child_constraints = BoxConstraints.tight(self.preferred_width, self.preferred_height)
        elif self.preferred_width is not None:
            child_constraints = BoxConstraints(
                min_width=self.preferred_width,
                max_width=self.preferred_width,
                min_height=constraints.min_height,
                max_height=constraints.max_height,
            )
        elif self.preferred_height is not None:
            child_constraints = BoxConstraints(
                min_width=constraints.min_width,
                max_width=constraints.max_width,
                min_height=self.preferred_height,
                max_height=self.preferred_height,
            )
        else:
            child_constraints = constraints

        child_width, child_height = child.layout(child_constraints)

        child.set_bounds_internal(0, 0, child_width, child_height)

        final_width = self.preferred_width if self.preferred_width is not None else child_width
        final_height = self.preferred_height if self.preferred_height is not None else child_height

        self.width, self.height = constraints.constrain(final_width, final_height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        # 局部坐标模型：translate 到自身相对父级的位置，子组件在局部坐标渲染
        context.save()
        context.translate(self.offset_x, self.offset_y)
        for child in self._children:
            if child.visible:
                child.render(context)
        context.restore()
