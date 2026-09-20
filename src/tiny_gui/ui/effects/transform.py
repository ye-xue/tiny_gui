"""
Transform 静态变换包装器

对子组件应用 translate / rotate / scale 变换。
变换原点为组件中心。

用法：
    Transform(dx=10, dy=20, child=box)
    Transform(rotation=45, child=icon)
    Transform(scale_x=1.5, scale_y=1.5, child=image)
"""

import math
from typing import Optional, Tuple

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

    # 子树绘制期应用变换：子组件布局坐标不代表实际绘制位置，禁用子树视口剔除
    _allows_subtree_culling = False

    def __init__(
        self,
        child: Optional[Component] = None,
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
            dx: X 轴偏移量（支持 Signal/Computed getter）
            dy: Y 轴偏移量（支持 Signal/Computed getter）
            rotation: 旋转角度（度，支持 Signal/Computed getter）
            scale_x: X 轴缩放比例（支持 Signal/Computed getter）
            scale_y: Y 轴缩放比例（支持 Signal/Computed getter）
        """
        # property setter 依赖的前置字段
        self._dx = 0.0
        self._dy = 0.0
        self._rotation = 0.0
        self._scale_x = 1.0
        self._scale_y = 1.0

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

    @property
    def dx(self) -> float:
        return self._dx

    @dx.setter
    def dx(self, value: float):
        if self._dx == value:
            return
        self._dx = value
        self.request_repaint()

    @property
    def dy(self) -> float:
        return self._dy

    @dy.setter
    def dy(self, value: float):
        if self._dy == value:
            return
        self._dy = value
        self.request_repaint()

    @property
    def rotation(self) -> float:
        return self._rotation

    @rotation.setter
    def rotation(self, value: float):
        if self._rotation == value:
            return
        self._rotation = value
        self.request_repaint()

    @property
    def scale_x(self) -> float:
        return self._scale_x

    @scale_x.setter
    def scale_x(self, value: float):
        if self._scale_x == value:
            return
        self._scale_x = value
        self.request_repaint()

    @property
    def scale_y(self) -> float:
        return self._scale_y

    @scale_y.setter
    def scale_y(self, value: float):
        if self._scale_y == value:
            return
        self._scale_y = value
        self.request_repaint()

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

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界：纯平移时为精确矩形；含旋转/缩放时返回保守外接圆包围盒。"""
        w, h = self.width, self.height
        if self.rotation == 0 and self.scale_x == 1.0 and self.scale_y == 1.0:
            return (self.dx, self.dy, w, h)
        r = math.hypot(w * abs(self.scale_x) / 2, h * abs(self.scale_y) / 2)
        return (w / 2 + self.dx - r, h / 2 + self.dy - r, 2 * r, 2 * r)

    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return

        # 变换枢轴为组件局部中心 (w/2, h/2)，不依赖绝对窗口坐标。
        w, h = self.width, self.height
        cx = w / 2
        cy = h / 2

        if self.dx != 0 or self.dy != 0:
            ctx.translate(self.dx, self.dy)

        if self.rotation != 0:
            ctx.rotate(self.rotation, cx, cy)

        if self.scale_x != 1.0 or self.scale_y != 1.0:
            # 围绕组件中心缩放：translate(cx,cy) → scale → translate(-cx,-cy)
            ctx.translate(cx, cy)
            ctx.scale(self.scale_x, self.scale_y)
            ctx.translate(-cx, -cy)

        self._child.paint(ctx)

    def find_component_at(self, x: float, y: float) -> Optional[Component]:
        """命中测试考虑渲染变换：把命中点逆变换到子组件局部坐标再递归。

        render 的变换序列为 p' = S(R(T(p)))（平移 → 旋转 → 缩放），
        此处做镜像逆变换 p = T⁻¹(R⁻¹(S⁻¹(p'))) 后再判定子组件，
        保证视觉位置与可点击区域一致。

        Args:
            x: 相对 Transform 的局部 X 坐标
            y: 相对 Transform 的局部 Y 坐标

        Returns:
            命中的子组件；未命中子组件但落在 Transform 范围内时返回自身
        """
        if not self.visible or not self.contains_point(x, y):
            return None
        if not self._child:
            return self

        w, h = self.width, self.height
        cx, cy = w / 2, h / 2

        px, py = x, y

        # 1. 逆缩放（围绕局部中心缩放 1/sx, 1/sy）
        sx, sy = self.scale_x, self.scale_y
        if sx == 0 or sy == 0:
            # 缩放到零：子组件在视觉上不可见，仅 Transform 自身可被命中
            return self
        if sx != 1.0 or sy != 1.0:
            px = cx + (px - cx) / sx
            py = cy + (py - cy) / sy

        # 2. 逆旋转（围绕局部中心旋转 -rotation）
        if self.rotation != 0:
            rad = math.radians(-self.rotation)
            cos_r = math.cos(rad)
            sin_r = math.sin(rad)
            dxp, dyp = px - cx, py - cy
            px = cx + dxp * cos_r - dyp * sin_r
            py = cy + dxp * sin_r + dyp * cos_r

        # 3. 逆平移
        px -= self.dx
        py -= self.dy

        child = self._child
        result = child.find_component_at(px - child.offset_x, py - child.offset_y)
        return result or self
