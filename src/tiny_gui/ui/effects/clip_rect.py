"""
ClipRect 静态裁剪包装器

将子组件的渲染裁剪到自身边界内，超出部分不显示。

用法：
    ClipRect(child=long_scrollable_content)
"""

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component


class ClipRect(Component):
    """
    静态裁剪包装器

    将子组件的渲染裁剪到自身边界内，超出部分不显示。

    用法：
        ClipRect(child=long_scrollable_content)
    """

    def __init__(self, child: Component = None, **kwargs):
        """
        Args:
            child: 子组件
        """
        super().__init__(**kwargs)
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

    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return

        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        ctx.save_clip()
        ctx.clip_rect(0, 0, self.width, self.height)
        self._child.render(ctx)
        ctx.restore_clip()
        ctx.restore()
