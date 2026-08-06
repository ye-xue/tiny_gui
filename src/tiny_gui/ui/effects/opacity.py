"""
Opacity 静态透明度包装器

对子组件应用统一的透明度，子组件渲染代码无需任何修改。

用法：
    Opacity(opacity=0.4, child=Button(text="已禁用"))
"""

from ...core import Rect
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component


class Opacity(Component):
    """
    静态透明度包装器

    对子组件应用统一的透明度，子组件渲染代码无需任何修改。

    用法：
        Opacity(opacity=0.4, child=Button(text="已禁用"))
    """

    @property
    def opacity(self):
        return self._opacity

    @opacity.setter
    def opacity(self, value):
        self._opacity = max(0.0, min(1.0, value))
        self.request_repaint()

    def __init__(self, opacity: float = 1.0, child: Component = None, **kwargs):
        """
        Args:
            opacity: 透明度值（0.0 ~ 1.0）
            child: 子组件
        """
        super().__init__(**kwargs)
        self.opacity = opacity
        self._child = child
        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        pw, ph = self.get_preferred_size()
        self._intrinsic_size = constraints.constrain(pw, ph)
        self.width, self.height = self._intrinsic_size
        if self._child:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=self._intrinsic_size[0],
                min_height=0,
                max_height=self._intrinsic_size[1],
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child or self.opacity <= 0:
            return
        if self.opacity >= 1.0:
            self._child.render(ctx)
            return

        ctx.save()
        ctx.set_opacity(self.opacity)
        self._child.render(ctx)
        ctx.restore()
