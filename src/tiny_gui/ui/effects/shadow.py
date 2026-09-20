"""
Shadow 阴影包装组件

在子组件后方绘制矩形阴影，再渲染子组件。

用法：
    Shadow(offset_x=2, offset_y=2, blur_radius=4, color=Color(0, 0, 0, 60), child=box)
"""


from typing import Optional, Tuple

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import Component
from ._base import _SingleChildEffectBase


class Shadow(_SingleChildEffectBase):
    """
    阴影包装组件

    在子组件矩形位置后方绘制阴影（支持偏移与模糊半径），
    阴影绘制不受组件自身边界裁剪，可超出到外部。

    用法：
        Shadow(color=Color(0, 0, 0, 60), offset_x=2, offset_y=2, blur_radius=4, child=card)

    Args:
        child: 子组件
        color: 阴影颜色（建议半透明黑色）
        offset_x: 阴影水平偏移（默认 0）
        offset_y: 阴影垂直偏移（默认 0）
        blur_radius: 阴影模糊半径（默认 4.0）
    """

    def __init__(
        self,
        child: Optional[Component] = None,
        color: Optional[Color] = None,
        offset_x: float = 0.0,
        offset_y: float = 0.0,
        blur_radius: float = 4.0,
        **kwargs,
    ):
        """
        Args:
            child: 子组件
            color: 阴影颜色（None 时使用主题 shadow_medium_color；支持 Signal/Computed getter）
            offset_x: 阴影水平偏移（支持 Signal/Computed getter）
            offset_y: 阴影垂直偏移（支持 Signal/Computed getter）
            blur_radius: 阴影模糊半径（支持 Signal/Computed getter）
        """
        # property setter 依赖的前置字段
        self._shadow_color = None
        self._shadow_offset_x = 0.0
        self._shadow_offset_y = 0.0
        self._blur_radius = 4.0

        super().__init__(child=child, **kwargs)
        self.shadow_color = color
        self.shadow_offset_x = offset_x
        self.shadow_offset_y = offset_y
        self.blur_radius = blur_radius

    @property
    def shadow_color(self) -> Optional[Color]:
        return self._shadow_color

    @shadow_color.setter
    def shadow_color(self, value: Optional[Color]):
        if self._shadow_color == value:
            return
        self._shadow_color = value
        self.request_repaint()

    _shadow_color: Optional[Color]

    @property
    def effective_shadow_color(self) -> Color:
        """最终生效的阴影颜色（未指定时使用主题 shadow_medium_color）。"""
        if self._shadow_color is not None:
            return self._shadow_color
        return theme_manager.current_theme.shadow_medium_color

    @property
    def shadow_offset_x(self) -> float:
        return self._shadow_offset_x

    @shadow_offset_x.setter
    def shadow_offset_x(self, value: float):
        if self._shadow_offset_x == value:
            return
        self._shadow_offset_x = value
        self.request_repaint()

    @property
    def shadow_offset_y(self) -> float:
        return self._shadow_offset_y

    @shadow_offset_y.setter
    def shadow_offset_y(self, value: float):
        if self._shadow_offset_y == value:
            return
        self._shadow_offset_y = value
        self.request_repaint()

    @property
    def blur_radius(self) -> float:
        return self._blur_radius

    @blur_radius.setter
    def blur_radius(self, value: float):
        if self._blur_radius == value:
            return
        self._blur_radius = value
        self.request_repaint()

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界：布局矩形 ∪ 阴影矩形（offset ± blur），供视口剔除使用。"""
        blur = max(0.0, self.blur_radius)
        ox = self.shadow_offset_x
        oy = self.shadow_offset_y
        x0 = min(0.0, ox - blur)
        y0 = min(0.0, oy - blur)
        x1 = max(self.width, ox + self.width + blur)
        y1 = max(self.height, oy + self.height + blur)
        return (x0, y0, x1 - x0, y1 - y0)

    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return

        shadow_rect = Rect(0, 0, self.width, self.height)
        ctx.draw_shadow(
            shadow_rect,
            self.effective_shadow_color,
            self.shadow_offset_x,
            self.shadow_offset_y,
            self.blur_radius,
        )
        self._child.paint(ctx)
