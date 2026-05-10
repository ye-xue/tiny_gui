"""
Card 卡片组件
将信息聚合在卡片容器中展示
"""

from typing import Optional, Tuple, Union, List
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens
from ..enums import ComponentSize, ContainerAlignment


class Card(Component):
    """
    卡片组件

    特性：
    - 支持标题和副标题
    - 支持卡片头部和内容区域
    - 支持阴影效果
    - 支持自定义内边距
    - 支持圆角

    用法：
        Card(
            header="卡片标题",
            child=Text(text="卡片内容")
        )

        Card(
            header="用户信息",
            sub_header="基本信息",
            children=[Text(text="姓名：张三"), Text(text="年龄：25")]
        )
    """

    @property
    def header(self) -> str:
        return self._header

    @header.setter
    def header(self, value: str):
        self._header = value
        self.request_layout()

    @property
    def sub_header(self) -> str:
        return self._sub_header

    @sub_header.setter
    def sub_header(self, value: str):
        self._sub_header = value
        self.request_layout()

    @property
    def shadow(self) -> bool:
        return self._shadow

    @shadow.setter
    def shadow(self, value: bool):
        self._shadow = value
        self.request_repaint()

    def __init__(
        self,
        header: str = "",
        sub_header: str = "",
        child: Component = None,
        shadow: bool = True,
        padding: int = None,
        header_padding: int = None,
        border_radius: int = None,
        **kwargs
    ):
        super().__init__(**kwargs)

        self._header = header
        self._sub_header = sub_header
        self._shadow = shadow
        self._padding = padding or DesignTokens.spacing.SPACING_4
        self._header_padding = header_padding or DesignTokens.spacing.SPACING_4
        self._border_radius = border_radius or DesignTokens.border_radius.RADIUS_MD

        self._child = child
        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    def _get_header_height(self) -> float:
        if not self._header:
            return 0
        h = DesignTokens.typography.FONT_SIZE_MD + self._header_padding * 2
        if self._sub_header:
            h += DesignTokens.typography.FONT_SIZE_SM + 4
        return h

    def get_preferred_size(self) -> Tuple[float, float]:
        return (300, 200)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        header_h = self._get_header_height()

        if self._child:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width - self._padding * 2,
                min_height=0,
                max_height=constraints.max_height - header_h - self._padding * 2,
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(
                self._padding,
                header_h + self._padding,
                child_w,
                child_h,
            )
            self.width = max(constraints.min_width, min(child_w + self._padding * 2, constraints.max_width))
            self.height = header_h + child_h + self._padding * 2
        else:
            self.width = max(constraints.min_width, min(300, constraints.max_width))
            self.height = header_h + self._padding

        if constraints.min_height > self.height:
            self.height = constraints.min_height
        if constraints.max_height != float('inf') and self.height > constraints.max_height:
            self.height = constraints.max_height

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        card_rect = Rect(self.x, self.y, self.width, self.height)
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)

        if self._shadow:
            shadow_color = Color.from_rgba(0, 0, 0, 20)
            shadow_rect = Rect(self.x + 2, self.y + 2, self.width, self.height)
            context.draw_rectangle(
                shadow_rect,
                fill_color=shadow_color,
                border_color=None,
                radius=self._border_radius,
            )

        context.draw_rectangle(
            card_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=self._border_radius,
        )

        header_h = self._get_header_height()
        if self._header:
            self._render_header(context, header_h)

        if self._child and self._child.visible:
            orig_x, orig_y = self._child.x, self._child.y
            self._child.x = self.x + orig_x
            self._child.y = self.y + orig_y
            self._child.render(context)
            self._child.x, self._child.y = orig_x, orig_y

    def _render_header(self, context: IGraphicsContext, header_h: float):
        if self._sub_header or self._header:
            divider_y = self.y + header_h
            divider_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            context.draw_line(
                self.x + 1, divider_y,
                self.x + self.width - 1, divider_y,
                Color.from_tuple(divider_rgb), 1,
            )

        font = Font(size=DesignTokens.typography.FONT_SIZE_MD, weight=700)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        text_color = Color.from_tuple(text_rgb)

        text_rect = Rect(
            self.x + self._header_padding,
            self.y + self._header_padding,
            self.width - self._header_padding * 2,
            DesignTokens.typography.FONT_SIZE_MD,
        )
        context.draw_text(self._header, text_rect, font, text_color)

        if self._sub_header:
            sub_font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
            sub_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
            sub_color = Color.from_tuple(sub_rgb)

            sub_rect = Rect(
                self.x + self._header_padding,
                self.y + self._header_padding + DesignTokens.typography.FONT_SIZE_MD + 4,
                self.width - self._header_padding * 2,
                DesignTokens.typography.FONT_SIZE_SM,
            )
            context.draw_text(self._sub_header, sub_rect, sub_font, sub_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
