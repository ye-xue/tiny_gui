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
    - 透明代理：父约束原样下传（效果器不改变子组件布局）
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
        # 父约束原样下传：Align / Container 等填充型子组件需要完整可用空间
        if self._child is None:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)
        child_w, child_h = self._child.layout(constraints)
        self.width, self.height = constraints.constrain(child_w, child_h)
        self._child.set_bounds_internal(0, 0, child_w, child_h)
        return (self.width, self.height)
