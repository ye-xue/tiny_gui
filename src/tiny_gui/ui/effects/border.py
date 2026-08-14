"""
Border 描边包装组件

先渲染子组件，再在其矩形边缘绘制描边（支持圆角）。

用法：
    Border(color=DesignTokens.colors.primary, width=1.5, radius=4, child=box)
"""


from typing import Optional

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ..core import Component
from ._base import _SingleChildEffectBase


class Border(_SingleChildEffectBase):
    """
    描边包装组件

    在子组件内容之上绘制矩形描边。适用于需要给任意内容加边框的场景。

    用法：
        Border(color=DesignTokens.colors.border_base, width=1, radius=4, child=box)

    Args:
        child: 子组件
        color: 描边颜色（None 时使用 DesignTokens 语义色，调用方传入）
        border_width: 描边宽度（逻辑像素）
        radius: 圆角半径（默认 0）
    """

    def __init__(
        self,
        child: Optional[Component] = None,
        color: Optional[Color] = None,
        border_width: float = 1.0,
        radius: float = 0.0,
        **kwargs,
    ):
        """
        Args:
            child: 子组件
            color: 描边颜色（支持 Signal/Computed getter）
            border_width: 描边宽度（默认 1.0；支持 Signal/Computed getter）
            radius: 圆角半径（默认 0；支持 Signal/Computed getter）
        """
        # property setter 依赖的前置字段
        self._border_color = None
        self._border_width = 1.0
        self._radius = 0.0

        super().__init__(child=child, **kwargs)
        self.border_color = color
        self.border_width = border_width
        self.radius = radius

    @property
    def border_color(self) -> Optional[Color]:
        return self._border_color

    @border_color.setter
    def border_color(self, value: Optional[Color]):
        if self._border_color == value:
            return
        self._border_color = value
        self.request_repaint()

    @property
    def border_width(self) -> float:
        return self._border_width

    @border_width.setter
    def border_width(self, value: float):
        if self._border_width == value:
            return
        self._border_width = value
        self.request_repaint()

    @property
    def radius(self) -> float:
        return self._radius

    @radius.setter
    def radius(self, value: float):
        if self._radius == value:
            return
        self._radius = value
        self.request_repaint()

    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return

        self._child.paint(ctx)

        if self.width > 0 and self.height > 0 and self.border_color is not None and self.border_width > 0:
            ctx.draw_rectangle(
                Rect(0, 0, self.width, self.height),
                border_color=self.border_color,
                border_width=self.border_width,
                radius=self.radius,
            )
