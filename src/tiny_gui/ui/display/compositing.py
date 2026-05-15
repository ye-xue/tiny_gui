"""
合成层包装器 — 静态渲染修饰组件

这些组件在 GraphicsContext 层对子组件应用视觉效果，
子组件完全不知道 opacity / transform / clip 的存在。

无动画依赖，可独立使用。

用法：
    Opacity(opacity=0.5, child=Button(text="半透明"))
    Transform(dx=10, dy=20, rotation=45, child=Icon(name="arrow"))
    ClipRect(child=long_content)
"""

from typing import Optional
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect


class Opacity(Component):
    """
    静态透明度包装器

    对子组件应用统一的透明度，子组件渲染代码无需任何修改。

    用法：
        Opacity(opacity=0.4, child=Button(text="已禁用"))
    """

    def __init__(self, opacity: float = 1.0, child: Component = None, **kwargs):
        super().__init__(**kwargs)
        self.opacity = max(0.0, min(1.0, opacity))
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
                min_width=0, max_width=self._intrinsic_size[0],
                min_height=0, max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child or self.opacity <= 0:
            return
        if self.opacity >= 1.0:
            orig_x, orig_y = self._child.x, self._child.y
            self._child._absolute_x = self._absolute_x + orig_x
            self._child._absolute_y = self._absolute_y + orig_y
            self._child.x = self._child._absolute_x
            self._child.y = self._child._absolute_y
            self._child.render(ctx, bg_rect)
            self._child.x = orig_x
            self._child.y = orig_y
            return

        orig_x, orig_y = self._child.x, self._child.y
        self._child._absolute_x = self._absolute_x + orig_x
        self._child._absolute_y = self._absolute_y + orig_y
        self._child.x = self._child._absolute_x
        self._child.y = self._child._absolute_y

        ctx.save()
        ctx.set_opacity(self.opacity)
        self._child.render(ctx, bg_rect)
        ctx.restore()

        self._child.x = orig_x
        self._child.y = orig_y


class Transform(Component):
    """
    静态变换包装器

    对子组件应用 translate / rotate / scale 变换。
    变换原点为组件中心。

    用法：
        Transform(dx=10, dy=20, child=box)
        Transform(rotation=45, child=icon)
        Transform(scale_x=1.5, scale_y=1.5, child=image)
    """

    def __init__(
        self,
        child: Component = None,
        dx: float = 0.0,
        dy: float = 0.0,
        rotation: float = 0.0,
        scale_x: float = 1.0,
        scale_y: float = 1.0,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.dx = dx
        self.dy = dy
        self.rotation = rotation
        self.scale_x = scale_x
        self.scale_y = scale_y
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
                min_width=0, max_width=self._intrinsic_size[0],
                min_height=0, max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child:
            return

        orig_x, orig_y = self._child.x, self._child.y
        self._child._absolute_x = self._absolute_x + orig_x
        self._child._absolute_y = self._absolute_y + orig_y
        self._child.x = self._child._absolute_x
        self._child.y = self._child._absolute_y

        ctx.save()

        if self.dx != 0 or self.dy != 0:
            ctx.translate(self.dx, self.dy)

        if self.rotation != 0:
            cx = self._intrinsic_size[0] / 2
            cy = self._intrinsic_size[1] / 2
            ctx.rotate(self.rotation, cx, cy)

        if self.scale_x != 1.0 or self.scale_y != 1.0:
            ctx.scale(self.scale_x, self.scale_y)

        self._child.render(ctx, bg_rect)
        ctx.restore()

        self._child.x = orig_x
        self._child.y = orig_y


class ClipRect(Component):
    """
    静态裁剪包装器

    将子组件的渲染裁剪到自身边界内，超出部分不显示。

    用法：
        ClipRect(child=long_scrollable_content)
    """

    def __init__(self, child: Component = None, **kwargs):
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
                min_width=0, max_width=self._intrinsic_size[0],
                min_height=0, max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child:
            return

        orig_x, orig_y = self._child.x, self._child.y
        self._child._absolute_x = self._absolute_x + orig_x
        self._child._absolute_y = self._absolute_y + orig_y
        self._child.x = self._child._absolute_x
        self._child.y = self._child._absolute_y

        ctx.save_clip()
        ctx.clip_rect(self.x, self.y, self.width, self.height)
        self._child.render(ctx, bg_rect)
        ctx.restore_clip()

        self._child.x = orig_x
        self._child.y = orig_y