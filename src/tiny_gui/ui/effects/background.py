"""
Background 背景填充包装组件

在子组件后方绘制背景矩形（支持圆角与可选描边），再渲染子组件。

用法：
    Background(color=theme_manager.current_theme.bg_container, radius=4, child=box)
"""


from typing import Optional

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ..core import Component
from ._base import _SingleChildEffectBase


class Background(_SingleChildEffectBase):
    """
    背景填充包装组件

    在子组件矩形位置绘制背景（可同时带描边），子组件覆盖在背景之上。
    相比 Container，语义更纯粹：仅提供装饰层，不参与布局。

    用法：
        Background(color=theme_manager.current_theme.bg_container, radius=4, child=box)

    Args:
        child: 子组件
        color: 背景填充色
        radius: 圆角半径（默认 0）
        border_color: 可选描边颜色
        border_width: 描边宽度（默认 0 不描边）
    """

    def __init__(
        self,
        child: Optional[Component] = None,
        color: Optional[Color] = None,
        radius: float = 0.0,
        border_color: Optional[Color] = None,
        border_width: float = 0.0,
        **kwargs,
    ):
        """
        Args:
            child: 子组件
            color: 背景填充色（支持 Signal/Computed getter）
            radius: 圆角半径（默认 0；支持 Signal/Computed getter）
            border_color: 可选描边颜色（支持 Signal/Computed getter）
            border_width: 描边宽度（默认 0 不描边；支持 Signal/Computed getter）
        """
        # property setter 依赖的前置字段
        self._background_color = None
        self._radius = 0.0
        self._border_color = None
        self._border_width = 0.0

        super().__init__(child=child, **kwargs)
        self.background_color = color
        self.radius = radius
        self.border_color = border_color
        self.border_width = border_width

    @property
    def background_color(self) -> Optional[Color]:
        return self._background_color

    @background_color.setter
    def background_color(self, value: Optional[Color]):
        if self._background_color == value:
            return
        self._background_color = value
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

    def render(self, ctx: IGraphicsContext):
        if self.width > 0 and self.height > 0 and self.background_color is not None:
            ctx.draw_rectangle(
                Rect(0, 0, self.width, self.height),
                fill_color=self.background_color,
                border_color=self.border_color,
                border_width=self.border_width,
                radius=self.radius,
            )
        if self._child:
            self._child.paint(ctx)
