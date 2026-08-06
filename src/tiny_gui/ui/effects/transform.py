"""
Transform 静态变换包装器

对子组件应用 translate / rotate / scale 变换。
变换原点为组件中心。

用法：
    Transform(dx=10, dy=20, child=box)
    Transform(rotation=45, child=icon)
    Transform(scale_x=1.5, scale_y=1.5, child=image)
"""

from ...core import Rect
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component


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
        **kwargs,
    ):
        """
        Args:
            child: 子组件
            dx: X 轴偏移量
            dy: Y 轴偏移量
            rotation: 旋转角度（度）
            scale_x: X 轴缩放比例
            scale_y: Y 轴缩放比例
        """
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
                min_width=0,
                max_width=self._intrinsic_size[0],
                min_height=0,
                max_height=self._intrinsic_size[1],
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child:
            return

        ctx.save()

        # 子组件以绝对窗口坐标绘制（self.x / self.y 是绝对坐标，见
        # Component.set_bounds_internal），因此变换中心也必须用窗口坐标，
        # 否则旋转/缩放会以靠近窗口左上角的点为枢轴，而非组件自身中心。
        # 取组件中心在窗口坐标系下的绝对位置作为变换枢轴。
        w, h = self._intrinsic_size
        cx = self.x + w / 2
        cy = self.y + h / 2

        if self.dx != 0 or self.dy != 0:
            ctx.translate(self.dx, self.dy)

        if self.rotation != 0:
            ctx.rotate(self.rotation, cx, cy)

        if self.scale_x != 1.0 or self.scale_y != 1.0:
            # 围绕组件中心缩放：translate(cx,cy) → scale → translate(-cx,-cy)
            ctx.translate(cx, cy)
            ctx.scale(self.scale_x, self.scale_y)
            ctx.translate(-cx, -cy)

        self._child.render(ctx)
        ctx.restore()
