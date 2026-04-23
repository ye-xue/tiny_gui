"""
Switch 开关组件
Element Plus风格，支持主题参数自定义
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ...core.reactive_enhanced import Signal, ReactiveValue


class Switch(Component):
    """开关组件 - Element Plus风格，支持主题参数自定义"""
    
    def __init__(
        self,
        value: Union[Any, ReactiveValue] = False,
        # ✅ 所有主题参数都可以自定义
        width: int = None,
        height: int = None,
        thumb_size: int = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.value = value
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.width = width if width is not None else 50
        self.height = height if height is not None else 24
        self.thumb_size = thumb_size if thumb_size is not None else 20
        
        # 订阅响应式数据
        if isinstance(value, ReactiveValue):
            self.subscribe_reactive(value, lambda v: self._trigger_repaint())
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """开关首选大小（逻辑像素）"""
        return (self.width, self.height)
    
    def _handle_mouse_down(self, event):
        """处理鼠标按下事件 - 切换开关状态"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ event.mouse.x/y 已经是相对于 Switch 的坐标（由 WindowManager 转换）
            rel_x = event.mouse.x
            rel_y = event.mouse.y
            
            if self.contains_point(rel_x, rel_y):
                # 切换状态
                new_value = not self.value
                if isinstance(self.value, ReactiveValue):
                    self.value.value = new_value
                else:
                    self.value = new_value
                self._trigger_repaint()
    
    def register_events(self, window_manager):
        """注册事件处理器"""
        super().register_events(window_manager)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
    
    def render(self, context: IGraphicsContext):
        """渲染开关 - 全部使用逻辑像素，渲染层自动转换"""
        
        # 计算轨道的圆角半径（高度的一半）
        track_radius = self.height // 2
        
        # 根据状态选择颜色
        if self.value:
            # 开启状态 - 主题色
            track_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.primary))
        else:
            # 关闭状态 - 灰色
            track_color_hex = DesignTokens.colors.BORDER_BASE
            track_color = Color.from_tuple(DesignTokens.colors.to_rgb(track_color_hex))
        
        # 绘制轨道背景
        track_rect = Rect(
            self.x,
            self.y,
            self.width,
            self.height
        )
        context.draw_rectangle(
            track_rect,
            fill_color=track_color,
            radius=track_radius
        )
        
        # 计算滑块位置
        padding = 2  # 滑块与轨道边缘的间距
        if self.value:
            # 开启状态 - 滑块在右侧
            thumb_x = self.x + self.width - self.thumb_size - padding
        else:
            # 关闭状态 - 滑块在左侧
            thumb_x = self.x + padding
        
        thumb_y = self.y + (self.height - self.thumb_size) // 2
        
        # 绘制滑块（白色圆形）
        thumb_rect = Rect(
            thumb_x,
            thumb_y,
            self.thumb_size,
            self.thumb_size
        )
        thumb_color = Color.from_tuple((255, 255, 255, 255))
        context.draw_ellipse(thumb_rect, fill_color=thumb_color)

