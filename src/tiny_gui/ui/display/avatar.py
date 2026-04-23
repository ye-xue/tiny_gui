"""
Avatar 组件
"""

from typing import List, Optional, Tuple, Callable, Any
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens


class Avatar(Component):
    """头像组件 - Element Plus风格，支持主题参数自定义"""
    
    def __init__(
        self,
        text: str = "",
        src: str = "",
        icon: str = "",
        size: int = None,
        shape: str = "circle",  # 'circle' or 'square'
        bg_color: str = None,
        text_color: str = None,
        font_size: int = None,
        border_width: int = None,
        border_color: str = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.text = text
        self.src = src  # 图片路径（暂未实现图片加载）
        self.icon = icon  # 图标（暂未实现图标系统）
        self.shape = shape
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.size = size if size is not None else DesignTokens.size.AVATAR_SIZE_NORMAL
        self.font_size = font_size if font_size is not None else int(self.size * DesignTokens.size.AVATAR_FONT_SIZE_RATIO)
        self.border_width = border_width if border_width is not None else DesignTokens.size.AVATAR_BORDER_WIDTH
        
        # 颜色处理
        self.bg_color = bg_color  # 如果为None，将根据text自动生成
        self.text_color = text_color if text_color is not None else DesignTokens.colors.white
        self.border_color = border_color
        
        # 如果没有指定背景色，根据文本生成
        if not self.bg_color and self.text:
            self.bg_color = self._generate_bg_color(self.text)
        elif not self.bg_color:
            self.bg_color = DesignTokens.colors.info
    
    def _generate_bg_color(self, text: str) -> str:
        """根据文本生成背景色"""
        colors = [
            DesignTokens.colors.primary,
            DesignTokens.colors.success,
            DesignTokens.colors.warning,
            DesignTokens.colors.danger,
            DesignTokens.colors.info,
        ]
        # 根据文本的第一个字符选择颜色
        index = ord(text[0].upper()) % len(colors)
        return colors[index]
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """头像首选大小（逻辑像素）"""
        return (self.size, self.size)
    
    def measure_with_context(self, context: 'IGraphicsContext') -> Tuple[int, int]:
        """精确测量头像大小 - 返回逻辑像素"""
        # 头像大小固定为size
        return (self.size, self.size)
    
    def render(self, context: IGraphicsContext):
        """渲染头像 - 全部使用逻辑像素，渲染层自动转换"""
        # 计算中心点
        center_x = self.x + self.size // 2
        center_y = self.y + self.size // 2
        radius = self.size // 2
        
        # 绘制背景
        bg_rgb = DesignTokens.colors.to_rgb(self.bg_color)
        bg_color_obj = Color.from_tuple(bg_rgb)
        
        if self.shape == "circle":
            # 绘制圆形背景
            circle_rect = Rect(
                self.x,
                self.y,
                self.size,
                self.size
            )
            context.draw_ellipse(circle_rect, fill_color=bg_color_obj)
        else:
            # 绘制方形背景（带圆角）
            square_rect = Rect(
                self.x,
                self.y,
                self.size,
                self.size
            )
            border_radius = self.size // 4  # 圆角为大小的1/4
            context.draw_rectangle(
                square_rect,
                fill_color=bg_color_obj,
                radius=border_radius
            )
        
        # 绘制边框（如果有）
        if self.border_width > 0 and self.border_color:
            border_rgb = DesignTokens.colors.to_rgb(self.border_color)
            border_color_obj = Color.from_tuple(border_rgb)
            
            if self.shape == "circle":
                # 圆形边框：绘制一个稍大的椭圆作为边框
                border_size = self.size + self.border_width * 2
                border_offset = self.border_width
                border_rect = Rect(
                    self.x - border_offset,
                    self.y - border_offset,
                    border_size,
                    border_size
                )
                context.draw_ellipse(border_rect, fill_color=border_color_obj)
                
                # 再绘制内部椭圆覆盖
                inner_rect = Rect(
                    self.x,
                    self.y,
                    self.size,
                    self.size
                )
                context.draw_ellipse(inner_rect, fill_color=bg_color_obj)
            else:
                # 方形边框：绘制一个稍大的圆角矩形作为边框
                border_size = self.size + self.border_width * 2
                border_offset = self.border_width
                border_rect = Rect(
                    self.x - border_offset,
                    self.y - border_offset,
                    border_size,
                    border_size
                )
                border_radius = (self.size + self.border_width * 2) // 4
                context.draw_rectangle(
                    border_rect,
                    fill_color=border_color_obj,
                    radius=border_radius
                )
                
                # 再绘制内部圆角矩形覆盖
                inner_rect = Rect(
                    self.x,
                    self.y,
                    self.size,
                    self.size
                )
                inner_radius = self.size // 4
                context.draw_rectangle(
                    inner_rect,
                    fill_color=bg_color_obj,
                    radius=inner_radius
                )
        
        # 绘制文本或图标
        if self.text:
            # 绘制文本
            text_rgb = DesignTokens.colors.to_rgb(self.text_color)
            text_color_obj = Color.from_tuple(text_rgb)
            font = Font(size=self.font_size, weight=500)
            
            # 测量文本大小以精确居中
            text_width, text_height = context.measure_text(self.text.upper(), font) if hasattr(context, 'measure_text') else (self.font_size * len(self.text), self.font_size)
            
            # 计算居中位置
            text_x = self.x + (self.size - text_width) // 2
            text_y = self.y + (self.size - text_height) // 2
            
            # 创建文本矩形
            text_rect = Rect(
                text_x,
                text_y,
                text_width,
                text_height
            )
            context.draw_text(
                self.text.upper(),  # 大写显示
                text_rect,
                font,
                text_color_obj
            )
        elif self.icon:
            # TODO: 绘制图标（需要图标系统支持）
            pass
        elif self.src:
            # TODO: 绘制图片（需要图片加载支持）
            pass
    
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

