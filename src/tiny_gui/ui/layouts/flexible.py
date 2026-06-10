"""
Flexible / Expanded 弹性布局组件（Flutter Flexible / Expanded）

这些组件必须在 Row 或 Column 内部使用。
它们告诉 Row/Column 在主轴方向上按比例分配剩余空间。

Flexible: 子组件可以在分配的空间内保持自身尺寸
Expanded: 子组件必须填满分配的空间（Flexible + fit='fill'）
"""

from typing import Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ..enums import FlexFit


class Flexible(Component):
    """弹性布局组件（Flutter Flexible）

    按 flex 比例占据 Row/Column 主轴方向的剩余空间。
    fit='loose' 时，子组件可以在分配的空间内保持自身尺寸（不强制填满）。
    """

    def __init__(self, child: Component = None,
                 flex: int = 1,
                 fit: Union[FlexFit, str] = FlexFit.LOOSE, key=None):
        """初始化 Flexible。

        Args:
            child: 子组件。
            flex: 弹性比例系数。
            fit: 适配方式，LOOSE 允许子组件保持自身尺寸，FILL 强制填满。
            key: 组件标识键。
        """
        super().__init__(key=key)
        self.flex = flex
        self._fit = self.convert_enum(fit, FlexFit)
        if child:
            self.add_child(child)

    @property
    def flex(self) -> int:
        return self._flex

    @flex.setter
    def flex(self, value: int):
        self._flex = value

    @property
    def fit(self) -> FlexFit:
        return self._fit

    @fit.setter
    def fit(self, value: Union[FlexFit, str]):
        self._fit = self.convert_enum(value, FlexFit)

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._children:
            return self._children[0].get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            result = constraints.constrain(0, 0)
            return result

        child = self._children[0]

        # fit=FILL 时，将约束转为 tight 约束，强制子组件填满分配空间
        if self._fit == FlexFit.FILL:
            # 主轴方向（min==max 时）强制为 tight；交叉轴方向也强制填满 max
            # 无限约束的轴不强制 tight，让子组件使用自身首选尺寸
            if constraints.min_width == constraints.max_width:
                tight_w = constraints.min_width
            elif constraints.max_width != float('inf'):
                tight_w = constraints.max_width
            else:
                tight_w = None  # 不强制

            if constraints.min_height == constraints.max_height:
                tight_h = constraints.min_height
            elif constraints.max_height != float('inf'):
                tight_h = constraints.max_height
            else:
                tight_h = None  # 不强制

            if tight_w is not None and tight_h is not None:
                child_constraints = BoxConstraints(tight_w, tight_w, tight_h, tight_h)
                child.layout(child_constraints)
                child.set_bounds_internal(0, 0, tight_w, tight_h)
                return (tight_w, tight_h)

        child_w, child_h = child.layout(constraints)
        child.set_bounds_internal(0, 0, child_w, child_h)
        return constraints.constrain(child_w, child_h)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.render(context)


class Expanded(Flexible):
    """扩展组件（Flutter Expanded）

    继承自 Flexible，但 fit 固定为 'fill'。
    子组件会被强制拉伸以填满分配的空间。
    """

    def __init__(self, child: Component = None, flex: int = 1, key=None):
        """初始化 Expanded。

        Args:
            child: 子组件。
            flex: 弹性比例系数。
            key: 组件标识键。
        """
        super().__init__(key=key, child=child, flex=flex, fit=FlexFit.FILL)
