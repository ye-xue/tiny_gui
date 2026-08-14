"""
绘制型效果器共享基类

提供「单子组件包装器」的公共布局逻辑：尺寸跟随子组件，
子组件定位到局部 (0,0)。渲染与命中测试由子类实现。
"""

from typing import Optional

from ..core import BoxConstraints, Component


class _SingleChildEffectBase(Component):
    """单子组件效果器基类

    布局约定（与 Opacity/ClipRect 一致）：
    - 自身尺寸 = 子组件经约束钳制后的尺寸
    - 子组件通过 set_bounds_internal(0, 0, ...) 定位到局部原点
    """

    def __init__(self, child: Optional[Component] = None, **kwargs):
        super().__init__(**kwargs)
        self._child = child
        if child:
            child.parent = self
            self._children.append(child)

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        pw, ph = self.get_preferred_size()
        self.width, self.height = constraints.constrain(pw, ph)
        if self._child:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=self.width,
                min_height=0,
                max_height=self.height,
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
        return (self.width, self.height)
