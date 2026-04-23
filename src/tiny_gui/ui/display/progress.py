"""
Progress 组件
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ...core.reactive_enhanced import Signal, ReactiveValue


class Progress(Component):
    """进度条组件 - Element Plus风格，支持主题参数自定义"""
    
    def __init__(
        self, 
        percentage: Union[Any, ReactiveValue] = 0,
        type: str = "primary",
        striped: bool = False,
        striped_flow: bool = False,
        # ✅ 所有主题参数都可以自定义
        height: int = None,
        border_radius: int = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.percentage = percentage
        self.progress_type = type
        self.striped = striped
        self.striped_flow = striped_flow
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.height = height if height is not None else 10
        self.border_radius = border_radius if border_radius is not None else DesignTokens.border_radius.RADIUS_SM
        
        # 订阅响应式数据
        if isinstance(percentage, ReactiveValue):
            self.subscribe_reactive(percentage, lambda v: self._trigger_repaint())
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """进度条首选大小（逻辑像素）"""
        return (200, self.height)  # 默认宽度200，高度可自定义
    
    def render(self, context: IGraphicsContext):
        """渲染进度条 - 全部使用逻辑像素，渲染层自动转换"""
        
        # 获取百分比值
        pct = self.percentage.value if isinstance(self.percentage, ReactiveValue) else self.percentage
        try:
            pct_value = max(0, min(100, int(pct)))
        except:
            pct_value = 0
        
        # 获取颜色
        color_hex = theme.get_progress_color(self.progress_type)
        color_rgb = DesignTokens.colors.to_rgb(color_hex)
        bg_color_obj = Color.from_tuple(color_rgb)
        
        # 绘制背景轨道
        track_rect = Rect(
            self.x,
            self.y,
            self.width,
            self.height
        )
        track_color_hex = DesignTokens.colors.BORDER_LIGHTER
        track_color = Color.from_tuple(DesignTokens.colors.to_rgb(track_color_hex))
        context.draw_rectangle(
            track_rect,
            fill_color=track_color,
            radius=self.border_radius
        )
        
        # 计算进度条宽度
        progress_width = int(self.width * pct_value / 100)
        
        if progress_width > 0:
            # 绘制进度条
            progress_rect = Rect(
                self.x,
                self.y,
                progress_width,
                self.height
            )
            context.draw_rectangle(
                progress_rect,
                fill_color=bg_color_obj,
                radius=self.border_radius
            )
            
            # 如果有条纹效果
            if self.striped:
                # TODO: 实现条纹效果（需要动画支持）
                pass

