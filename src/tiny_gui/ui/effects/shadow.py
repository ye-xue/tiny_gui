"""
Shadow 阴影包装组件

在子组件后方绘制矩形阴影，再渲染子组件。

用法：
    Shadow(offset_x=2, offset_y=2, blur_radius=4, child=box)  # 颜色默认取主题 shadow_medium_color
"""


from typing import Optional, Tuple

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import Component
from ._base import _SingleChildEffectBase


class Shadow(_SingleChildEffectBase):
    """
    阴影包装组件

    在子组件矩形位置后方绘制阴影（支持偏移与模糊半径），
    阴影绘制不受组件自身边界裁剪，可超出到外部。

    用法：
        Shadow(offset_x=2, offset_y=2, blur_radius=4, child=card)  # 颜色默认取主题

    Args:
        child: 子组件
        color: 阴影颜色（建议半透明黑色）
        offset_x: 阴影水平偏移（默认 0）
        offset_y: 阴影垂直偏移（默认 0）
        blur_radius: 阴影模糊半径（默认 4.0）
    """

    # ── 声明式属性（reactive_attr）──
    shadow_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    shadow_offset_x: Optional[float] = reactive_attr(default=None, invalidates="repaint")
    shadow_offset_y: Optional[float] = reactive_attr(default=None, invalidates="repaint")
    blur_radius: Optional[float] = reactive_attr(default=None, invalidates="repaint")

    def __init__(
        self,
        child: Optional[Component] = None,
        color: Optional[Color] = None,
        offset_x: Optional[float] = None,
        offset_y: Optional[float] = None,
        blur_radius: Optional[float] = None,
        **kwargs,
    ):
        """
        Args:
            child: 子组件
            color: 阴影颜色（None 时使用主题 shadow_medium_color；支持 Signal/Memo getter）
            offset_x: 阴影水平偏移（支持 Signal/Memo getter）
            offset_y: 阴影垂直偏移（支持 Signal/Memo getter）
            blur_radius: 阴影模糊半径（支持 Signal/Memo getter）
        """
        super().__init__(child=child, **kwargs)
        self.shadow_color = color
        self.shadow_offset_x = offset_x
        self.shadow_offset_y = offset_y
        self.blur_radius = blur_radius

    @property
    def effective_shadow_color(self) -> Color:
        """最终生效的阴影颜色（未指定时使用主题 shadow_medium_color）。"""
        if self.shadow_color is not None:
            return self.shadow_color
        return theme_manager.current_theme.shadow_medium_color

    @property
    def effective_blur_radius(self) -> float:
        """最终模糊半径（未指定时回退主题 ``shadow_light_blur``，B3-12）。"""
        if self.blur_radius is not None:
            return float(self.blur_radius)
        return float(theme_manager.current_theme.shadow_light_blur)

    @property
    def effective_offset_x(self) -> float:
        """最终水平偏移（未指定时 0，主题无横向 offset token）。"""
        return 0.0 if self.shadow_offset_x is None else float(self.shadow_offset_x)

    @property
    def effective_offset_y(self) -> float:
        """最终垂直偏移（未指定时回退主题 ``shadow_light_offset_y``，B3-12）。"""
        if self.shadow_offset_y is not None:
            return float(self.shadow_offset_y)
        return float(theme_manager.current_theme.shadow_light_offset_y)

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界：布局矩形 ∪ 阴影矩形（offset ± blur），供视口剔除使用。"""
        blur = max(0.0, self.effective_blur_radius)
        ox = self.effective_offset_x
        oy = self.effective_offset_y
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
            self.effective_offset_x,
            self.effective_offset_y,
            self.effective_blur_radius,
        )
        self._child.paint(ctx)
