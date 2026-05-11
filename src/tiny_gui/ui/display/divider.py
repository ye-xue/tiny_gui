"""
Divider 组件
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ..enums import DividerDirection


class Divider(Component):
    """分割线组件 - Element Plus风格"""
    
    def __init__(
        self, 
        text: str = "", 
        direction: Union[DividerDirection, str] = DividerDirection.HORIZONTAL,
        dashed: bool = False,
        line_width: int = None,
        margin_vertical: int = None,
        margin_horizontal: int = None,
        line_color: str = None,
        **kwargs):
        self.text = text
        self.dashed = dashed
        self._line_width = line_width
        self._margin_vertical = margin_vertical
        self._margin_horizontal = margin_horizontal
        self.custom_line_color = line_color

        super().__init__(**kwargs)

        self.init_props(direction=direction)

    @property
    def direction(self) -> DividerDirection:
        return self._direction

    @direction.setter
    def direction(self, value: Union[DividerDirection, str]):
        self._direction = self.convert_enum(value, DividerDirection)
        self.request_layout()

    @property
    def line_width(self) -> int:
        if self._line_width is not None:
            return self._line_width
        return 1

    @line_width.setter
    def line_width(self, value: int):
        self._line_width = value

    @property
    def margin_vertical(self) -> int:
        if self._margin_vertical is not None:
            return self._margin_vertical
        return DesignTokens.spacing.SPACING_4

    @margin_vertical.setter
    def margin_vertical(self, value: int):
        self._margin_vertical = value

    @property
    def margin_horizontal(self) -> int:
        if self._margin_horizontal is not None:
            return self._margin_horizontal
        return DesignTokens.spacing.SPACING_3

    @margin_horizontal.setter
    def margin_horizontal(self, value: int):
        self._margin_horizontal = value

    def get_preferred_size(self) -> Tuple[int, int]:
        """分割线首选大小（逻辑像素）"""
        if self._direction == DividerDirection.HORIZONTAL:
            # 水平分割线：宽度自适应，高度固定（需要足够空间显示文字）
            # 高度 = 字体大小 + 上下间距
            font_height = DesignTokens.typography.FONT_SIZE_XS
            vertical_padding = DesignTokens.spacing.SPACING_1 * 2
            height = font_height + vertical_padding
            return (200, max(height, 32))  # 最小32px逻辑像素
        else:
            # 垂直分割线：宽度固定，高度自适应
            return (DesignTokens.spacing.PADDING_NORMAL, 100)
    
    def render(self, context: IGraphicsContext):
        """渲染分割线"""
        # ✅ 使用自定义颜色或主题默认颜色
        if self.custom_line_color:
            line_color_rgb = DesignTokens.colors.to_rgb(self.custom_line_color)
        else:
            line_color_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_base)
        line_color = Color.from_tuple(line_color_rgb)
        
        if self._direction == DividerDirection.HORIZONTAL:
            self._render_horizontal(context, line_color)
        else:
            self._render_vertical(context, line_color)
    
    def _render_horizontal(self, context: IGraphicsContext, 
                          line_color: Color):
        """渲染水平分割线 - 全部使用逻辑像素"""
        # ✅ 使用实例属性
        margin = self.margin_vertical
        
        center_y = self.y + self.height // 2
        
        if not self.text:
            # 没有文字，绘制整条线
            if self.dashed:
                self._draw_dashed_line(
                    context,
                    int(self.x),
                    int(center_y),
                    int(self.x + self.width),
                    int(center_y),
                    line_color,
                    self.line_width  # ✅ 使用实例属性
                )
            else:
                rect = Rect(int(self.x), int(center_y - self.line_width // 2), 
                           int(self.width), self.line_width)  # ✅ 使用实例属性
                context.draw_rectangle(rect, fill_color=line_color)
        else:
            # 有文字，分段绘制
            font = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)
            text_width, text_height = context.measure_text(str(self.text), font)
            
            text_gap = DesignTokens.spacing.SPACING_1 * 2
            total_text_width = text_width + text_gap * 2
            
            left_width = (self.width - total_text_width) / 2
            right_width = left_width
            
            # 绘制左侧线条
            if left_width > 0:
                if self.dashed:
                    self._draw_dashed_line(
                        context,
                        int(self.x),
                        int(center_y),
                        int(self.x + left_width),
                        int(center_y),
                        line_color,
                        self.line_width  # ✅ 使用实例属性
                    )
                else:
                    rect = Rect(int(self.x), int(center_y - self.line_width // 2),
                               int(left_width), self.line_width)  # ✅ 使用实例属性
                    context.draw_rectangle(rect, fill_color=line_color)
            
            # ✅ 绘制文字 - 精确居中
            text_color_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
            text_color = Color.from_tuple(text_color_rgb)
            
            # 计算文字居中位置
            text_x = int(self.x + left_width + (total_text_width - text_width) // 2)
            text_y = int(center_y - text_height // 2)
            
            text_rect = Rect(text_x, text_y, int(text_width), int(text_height))
            context.draw_text(
                str(self.text),
                text_rect,
                font,
                text_color
            )
            
            # 绘制右侧线条
            if right_width > 0:
                if self.dashed:
                    self._draw_dashed_line(
                        context,
                        int(self.x + left_width + total_text_width),
                        int(center_y),
                        int(self.x + self.width),
                        int(center_y),
                        line_color,
                        self.line_width  # ✅ 使用实例属性
                    )
                else:
                    rect = Rect(
                        int(self.x + left_width + total_text_width),
                        int(center_y - self.line_width // 2),  # ✅ 使用实例属性
                        int(right_width),
                        self.line_width  # ✅ 使用实例属性
                    )
                    context.draw_rectangle(rect, fill_color=line_color)
    
    def _render_vertical(self, context: IGraphicsContext,
                        line_color: Color):
        """渲染垂直分割线 - 全部使用逻辑像素"""
        # ✅ 使用实例属性
        
        center_x = self.x + self.width // 2
        
        if self.dashed:
            self._draw_dashed_line(
                context,
                int(center_x),
                int(self.y),
                int(center_x),
                int(self.y + self.height),
                line_color,
                self.line_width  # ✅ 使用实例属性
            )
        else:
            rect = Rect(int(center_x - self.line_width // 2), int(self.y),  # ✅ 使用实例属性
                       self.line_width, int(self.height))  # ✅ 使用实例属性
            context.draw_rectangle(rect, fill_color=line_color)
    
    def _draw_dashed_line(self, context: IGraphicsContext,
                         x1: int, y1: int, x2: int, y2: int,
                         color: Color, width: int):
        """绘制虚线 - 全部使用逻辑像素"""
        dash_length = 5
        gap_length = 3
        
        if x1 == x2:
            # 垂直线
            length = abs(y2 - y1)
            steps = int(length / (dash_length + gap_length))
            for i in range(steps):
                start = y1 + i * (dash_length + gap_length)
                end = min(start + dash_length, y2)
                if start < y2:
                    rect = Rect(x1 - width // 2, start, width, end - start)
                    context.draw_rectangle(rect, fill_color=color)
        else:
            # 水平线
            length = abs(x2 - x1)
            steps = int(length / (dash_length + gap_length))
            for i in range(steps):
                start = x1 + i * (dash_length + gap_length)
                end = min(start + dash_length, x2)
                if start < x2:
                    rect = Rect(start, y1 - width // 2, end - start, width)
                    context.draw_rectangle(rect, fill_color=color)

