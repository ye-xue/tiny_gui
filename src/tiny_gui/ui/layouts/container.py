"""
Container 布局组件
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color
from ..enums import ContainerAlignment


class LinearGradient:
    """线性渐变

    Args:
        colors: 渐变颜色列表，如 ['red', 'blue'] 或 ['#FF0000', '#0000FF']
        horizontal: True 为水平渐变，False 为垂直渐变
    """

    def __init__(self, colors: list = None, horizontal: bool = True):
        self.colors = colors or []
        self.horizontal = horizontal


class RadialGradient:
    """径向渐变

    Args:
        center_color: 中心颜色
        outer_color: 外围颜色
        center_x_ratio: 中心 X 位置比例 (0~1)
        center_y_ratio: 中心 Y 位置比例 (0~1)
    """

    def __init__(
        self,
        center_color: str = None,
        outer_color: str = None,
        center_x_ratio: float = 0.5,
        center_y_ratio: float = 0.5,
    ):
        self.center_color = center_color
        self.outer_color = outer_color
        self.center_x_ratio = center_x_ratio
        self.center_y_ratio = center_y_ratio


class Container(Component):
    """通用容器（Flutter Container）

    最常用的布局容器，整合了绘制、定位和尺寸调整功能。
    支持 constraints 额外约束和 gradient 渐变背景。
    """

    def __init__(
        self,
        child: Component = None,
        width: int = None,
        height: int = None,
        padding: int = 0,
        margin: int = 0,
        color: str = None,
        border_color: str = None,
        border_width: int = 0,
        border_radius: int = 0,
        alignment: Union[ContainerAlignment, str, None] = None,
        constraints: BoxConstraints = None,
        gradient: Union[LinearGradient, RadialGradient] = None,
        key=None,
        **kwargs,
    ):
        """初始化 Container。

        Args:
            child: 子组件。
            width: 固定宽度，为 None 时自适应。
            height: 固定高度，为 None 时自适应。
            padding: 内边距。传入 int 表示四边均匀，传入 tuple (left,top,right,bottom) 分别指定。
            margin: 外边距。传入 int 表示四边均匀，传入 tuple (left,top,right,bottom) 分别指定。
            color: 背景颜色。
            border_color: 边框颜色。
            border_width: 边框宽度。
            border_radius: 边框圆角半径。
            alignment: 子组件对齐方式。
            constraints: 额外的 BoxConstraints，用于限制容器尺寸。
            gradient: 渐变背景，支持 LinearGradient 和 RadialGradient。
            key: 组件标识键。
            **kwargs: 其他基类参数。
        """
        super().__init__(key=key, **kwargs)
        self.fixed_width = width
        self.fixed_height = height
        self.padding = padding
        self.margin = margin
        self.bg_color = color
        self.border_color = border_color
        self.border_width = border_width
        self.border_radius = border_radius
        self.alignment = alignment
        self._extra_constraints = constraints
        self._gradient = gradient

        if child:
            self.add_child(child)

    @property
    def fixed_width(self):
        return self._fixed_width

    @fixed_width.setter
    def fixed_width(self, value):
        self._fixed_width = value
        self.request_layout()

    @property
    def fixed_height(self):
        return self._fixed_height

    @fixed_height.setter
    def fixed_height(self, value):
        self._fixed_height = value
        self.request_layout()

    @property
    def padding(self):
        return (self.padding_left, self.padding_top, self.padding_right, self.padding_bottom)

    @padding.setter
    def padding(self, value):
        if isinstance(value, int):
            self.padding_left = value
            self.padding_top = value
            self.padding_right = value
            self.padding_bottom = value
        else:
            self.padding_left, self.padding_top, self.padding_right, self.padding_bottom = value
        self.request_layout()

    @property
    def margin(self):
        return (self.margin_left, self.margin_top, self.margin_right, self.margin_bottom)

    @margin.setter
    def margin(self, value):
        if isinstance(value, int):
            self.margin_left = value
            self.margin_top = value
            self.margin_right = value
            self.margin_bottom = value
        else:
            self.margin_left, self.margin_top, self.margin_right, self.margin_bottom = value
        self.request_layout()

    @property
    def bg_color(self):
        return self._bg_color

    @bg_color.setter
    def bg_color(self, value):
        self._bg_color = value
        self.request_repaint()

    @property
    def border_color(self):
        return self._border_color

    @border_color.setter
    def border_color(self, value):
        self._border_color = value
        self.request_repaint()

    @property
    def border_width(self):
        return self._border_width

    @border_width.setter
    def border_width(self, value):
        self._border_width = value
        self.request_repaint()

    @property
    def border_radius(self):
        return self._border_radius

    @border_radius.setter
    def border_radius(self, value):
        self._border_radius = value
        self.request_repaint()

    @property
    def alignment(self) -> Optional[ContainerAlignment]:
        return self._alignment

    @alignment.setter
    def alignment(self, value: Union[ContainerAlignment, str, None]):
        if value is None:
            self._alignment = None
        else:
            self._alignment = self.convert_enum(value, ContainerAlignment)
        self.request_layout()

    @property
    def constraints(self) -> Optional[BoxConstraints]:
        return self._extra_constraints

    @constraints.setter
    def constraints(self, value: Optional[BoxConstraints]):
        self._extra_constraints = value
        self.request_layout()

    @property
    def gradient(self) -> Union[LinearGradient, RadialGradient, None]:
        return self._gradient

    @gradient.setter
    def gradient(self, value: Union[LinearGradient, RadialGradient, None]):
        self._gradient = value
        self.request_repaint()

    def _apply_extra_constraints(self, constraints: BoxConstraints) -> BoxConstraints:
        """应用额外约束到传入约束"""
        if self._extra_constraints is None:
            return constraints
        return constraints.enforce(self._extra_constraints)

    def get_preferred_size(self) -> Tuple[int, int]:
        if not self._children:
            width = self.fixed_width or 0
            height = self.fixed_height or 0
            return (
                width + self.padding_left + self.padding_right + self.margin_left + self.margin_right,
                height + self.padding_top + self.padding_bottom + self.margin_top + self.margin_bottom,
            )

        child_w, child_h = self._children[0].get_preferred_size()

        total_width = child_w + self.padding_left + self.padding_right
        total_height = child_h + self.padding_top + self.padding_bottom

        if self.fixed_width is not None:
            total_width = max(total_width, self.fixed_width)
        if self.fixed_height is not None:
            total_height = max(total_height, self.fixed_height)

        total_width += self.margin_left + self.margin_right
        total_height += self.margin_top + self.margin_bottom

        return (total_width, total_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        # 应用额外约束
        constraints = self._apply_extra_constraints(constraints)

        if not self._children:
            width = self.fixed_width if self.fixed_width is not None else constraints.max_width
            height = self.fixed_height if self.fixed_height is not None else constraints.max_height
            if width == float("inf"):
                width = 0
            if height == float("inf"):
                height = 0
            self.width, self.height = constraints.constrain(width, height)
            return (self.width, self.height)

        child = self._children[0]

        available_width = constraints.max_width - self.margin_left - self.margin_right
        available_height = constraints.max_height - self.margin_top - self.margin_bottom

        content_width = available_width - self.padding_left - self.padding_right
        content_height = available_height - self.padding_top - self.padding_bottom

        if self.fixed_width is not None:
            content_width = min(content_width, self.fixed_width - self.padding_left - self.padding_right)
        if self.fixed_height is not None:
            content_height = min(content_height, self.fixed_height - self.padding_top - self.padding_bottom)

        # Flutter: Container 有 alignment 时给子组件 loose 约束（子组件保持自身尺寸，在容器内对齐）
        # 无 alignment 时：固定尺寸维度给 tight 约束（填满），非固定维度给 loose 约束（shrink-wrap）
        if self._alignment is not None:
            child_min_width = 0
            child_min_height = 0
        else:
            child_min_width = content_width if (content_width != float("inf") and self.fixed_width is not None) else 0
            child_min_height = (
                content_height if (content_height != float("inf") and self.fixed_height is not None) else 0
            )

        child_constraints = BoxConstraints(
            min_width=max(0, child_min_width),
            max_width=max(0, content_width),
            min_height=max(0, child_min_height),
            max_height=max(0, content_height),
        )

        child_width, child_height = child.layout(child_constraints)

        # 计算实际内容区域尺寸
        if self._alignment is not None:
            # 有 alignment：内容区域取子组件和容器的较大值
            actual_content_width = max(child_width, content_width if self.fixed_width else child_width)
            actual_content_height = max(child_height, content_height if self.fixed_height else child_height)
        else:
            # 无 alignment：子组件填满内容区域，内容区域尺寸即为容器内容尺寸
            if self.fixed_width is not None:
                actual_content_width = content_width
            else:
                actual_content_width = max(child_width, content_width if content_width != float("inf") else child_width)
            if self.fixed_height is not None:
                actual_content_height = content_height
            else:
                actual_content_height = child_height

        if self._alignment == ContainerAlignment.TOP_LEFT:
            child_x, child_y = 0, 0
        elif self._alignment == ContainerAlignment.TOP_CENTER:
            child_x = (actual_content_width - child_width) // 2
            child_y = 0
        elif self._alignment == ContainerAlignment.TOP_RIGHT:
            child_x = actual_content_width - child_width
            child_y = 0
        elif self._alignment == ContainerAlignment.CENTER_LEFT:
            child_x = 0
            child_y = (actual_content_height - child_height) // 2
        elif self._alignment == ContainerAlignment.CENTER:
            child_x = (actual_content_width - child_width) // 2
            child_y = (actual_content_height - child_height) // 2
        elif self._alignment == ContainerAlignment.CENTER_RIGHT:
            child_x = actual_content_width - child_width
            child_y = (actual_content_height - child_height) // 2
        elif self._alignment == ContainerAlignment.BOTTOM_LEFT:
            child_x = 0
            child_y = actual_content_height - child_height
        elif self._alignment == ContainerAlignment.BOTTOM_CENTER:
            child_x = (actual_content_width - child_width) // 2
            child_y = actual_content_height - child_height
        elif self._alignment == ContainerAlignment.BOTTOM_RIGHT:
            child_x = actual_content_width - child_width
            child_y = actual_content_height - child_height
        else:
            child_x, child_y = 0, 0

        final_child_x = self.padding_left + child_x
        final_child_y = self.padding_top + child_y

        child.set_bounds_internal(final_child_x, final_child_y, child_width, child_height)

        container_width = (
            actual_content_width + self.padding_left + self.padding_right + self.margin_left + self.margin_right
        )
        container_height = (
            actual_content_height + self.padding_top + self.padding_bottom + self.margin_top + self.margin_bottom
        )

        if self.fixed_width is not None:
            container_width = self.fixed_width + self.margin_left + self.margin_right
        if self.fixed_height is not None:
            container_height = self.fixed_height + self.margin_top + self.margin_bottom

        self.width, self.height = constraints.constrain(container_width, container_height)
        return (self.width, self.height)

    def _resolve_color(self, color_str):
        """将颜色字符串解析为 RGB 元组"""
        from ...theme import DesignTokens

        if isinstance(color_str, str):
            return Color.from_hex(color_str).to_rgb()
        return color_str

    def render(self, context: IGraphicsContext):
        render_x = self.x + self.margin_left
        render_y = self.y + self.margin_top
        render_width = self.width - self.margin_left - self.margin_right
        render_height = self.height - self.margin_top - self.margin_bottom

        rect = Rect(render_x, render_y, render_width, render_height)

        # 渐变背景
        if self._gradient is not None:
            if isinstance(self._gradient, LinearGradient):
                colors = self._gradient.colors
                if len(colors) >= 2:
                    start_rgb = self._resolve_color(colors[0])
                    end_rgb = self._resolve_color(colors[-1])
                    start_color = Color.from_tuple(start_rgb)
                    end_color = Color.from_tuple(end_rgb)
                    context.draw_gradient_rect(
                        rect,
                        start_color=start_color,
                        end_color=end_color,
                        horizontal=self._gradient.horizontal,
                        radius=self.border_radius,
                    )
            elif isinstance(self._gradient, RadialGradient):
                if self._gradient.center_color and self._gradient.outer_color:
                    center_rgb = self._resolve_color(self._gradient.center_color)
                    outer_rgb = self._resolve_color(self._gradient.outer_color)
                    center_color = Color.from_tuple(center_rgb)
                    outer_color = Color.from_tuple(outer_rgb)
                    context.draw_radial_gradient(
                        rect,
                        center_color=center_color,
                        outer_color=outer_color,
                        center_x_ratio=self._gradient.center_x_ratio,
                        center_y_ratio=self._gradient.center_y_ratio,
                    )
        elif self.bg_color:
            bg_rgb = self._resolve_color(self.bg_color)
            fill_color = Color.from_tuple(bg_rgb)

            context.draw_rectangle(rect, fill_color=fill_color, border_color=None, radius=self.border_radius)

        if self.border_width > 0 and self.border_color:
            border_rgb = self._resolve_color(self.border_color)
            border_col = Color.from_tuple(border_rgb)

            context.draw_rectangle(
                rect,
                fill_color=None,
                border_color=border_col,
                border_width=self.border_width,
                radius=self.border_radius,
            )

        for child in self._children:
            if child.visible:
                child.render(context)
