"""
Slider 滑块组件
Element Plus风格，支持主题参数自定义
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ...core.reactive_enhanced import Signal, ReactiveValue


class Slider(Component):
    """滑块组件 - Element Plus风格，支持主题参数自定义"""
    
    def __init__(
        self,
        value: Union[Any, ReactiveValue] = 0,
        min_value: int = 0,
        max_value: int = 100,
        step: int = 1,
        show_input: bool = False,
        # ✅ 所有主题参数都可以自定义
        track_height: int = None,
        thumb_size: int = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.value = value
        self.min_value = min_value
        self.max_value = max_value
        self.step = step
        self.show_input = show_input
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.track_height = track_height if track_height is not None else 6
        self.thumb_size = thumb_size if thumb_size is not None else 16
        
        # 拖动状态
        self._is_dragging = False
        
        # 订阅响应式数据
        if isinstance(value, ReactiveValue):
            self.subscribe_reactive(value, lambda v: self._trigger_repaint())
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """滑块首选大小（逻辑像素）"""
        return (200, max(self.track_height, self.thumb_size) + 10)
    
    def _get_value_from_x(self, x: int) -> int:
        """根据x坐标计算值"""
        # 计算滑块的可用宽度
        available_width = self.width - self.thumb_size
        if available_width <= 0:
            return self.min_value
        
        # 计算比例
        ratio = (x - self.x) / available_width
        ratio = max(0, min(1, ratio))
        
        # 计算值
        raw_value = self.min_value + ratio * (self.max_value - self.min_value)
        
        # 对齐到步长
        stepped_value = round(raw_value / self.step) * self.step
        stepped_value = max(self.min_value, min(self.max_value, stepped_value))
        
        return int(stepped_value)
    
    def _get_thumb_x(self) -> int:
        """获取滑块的x坐标"""
        if self.max_value == self.min_value:
            return self.x
        
        # 计算比例
        ratio = (self.value - self.min_value) / (self.max_value - self.min_value)
        
        # 计算位置
        available_width = self.width - self.thumb_size
        thumb_x = self.x + int(ratio * available_width)
        
        return thumb_x
    
    def _handle_mouse_down(self, event):
        """处理鼠标按下事件"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ 使用 hit_test 进行命中测试（使用窗口坐标）
            if self.hit_test(event.mouse.x, event.mouse.y):
                self._is_dragging = True
                # 计算相对于 Slider 的坐标（用于后续的值计算）
                rel_x = event.mouse.x - self._absolute_x
                # 更新值
                new_value = self._get_value_from_x(rel_x)
                if isinstance(self.value, ReactiveValue):
                    self.value.value = new_value
                else:
                    self.value = new_value
                self._trigger_repaint()
    
    def _handle_mouse_move(self, event):
        """处理鼠标移动事件"""
        if self._is_dragging and hasattr(event, 'mouse') and event.mouse:
            # ✅ event.mouse.x/y 已经是相对于 Slider 的坐标（由 WindowManager 转换）
            rel_x = event.mouse.x
            
            # 更新值
            new_value = self._get_value_from_x(rel_x)
            if isinstance(self.value, ReactiveValue):
                self.value.value = new_value
            else:
                self.value = new_value
            self._trigger_repaint()
    
    def _handle_mouse_up(self, event):
        """处理鼠标释放事件"""
        self._is_dragging = False
    
    def register_events(self, window_manager):
        """注册事件处理器"""
        super().register_events(window_manager)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
    
    def render(self, context: IGraphicsContext):
        """渲染滑块 - 全部使用逻辑像素，渲染层自动转换"""
        
        # 计算轨道的y坐标（垂直居中）
        track_y = self.y + (self.height - self.track_height) // 2
        
        # 绘制背景轨道
        track_rect = Rect(
            self.x,
            track_y,
            self.width,
            self.track_height
        )
        track_bg_color_hex = DesignTokens.colors.BORDER_BASE
        track_bg_color = Color.from_tuple(DesignTokens.colors.to_rgb(track_bg_color_hex))
        context.draw_rectangle(
            track_rect,
            fill_color=track_bg_color,
            radius=self.track_height // 2
        )
        
        # 计算进度条宽度
        if self.max_value != self.min_value:
            ratio = (self.value - self.min_value) / (self.max_value - self.min_value)
        else:
            ratio = 0
        progress_width = int(self.width * ratio)
        
        # 绘制进度条
        if progress_width > 0:
            progress_rect = Rect(
                self.x,
                track_y,
                progress_width,
                self.track_height
            )
            primary_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.primary))
            context.draw_rectangle(
                progress_rect,
                fill_color=primary_color,
                radius=self.track_height // 2
            )
        
        # 绘制滑块
        thumb_x = self._get_thumb_x()
        thumb_y = self.y + (self.height - self.thumb_size) // 2
        thumb_rect = Rect(
            thumb_x,
            thumb_y,
            self.thumb_size,
            self.thumb_size
        )
        
        # 滑块阴影（稍微大一点的椭圆）
        shadow_size = self.thumb_size + 4
        shadow_rect = Rect(
            thumb_x - 2,
            thumb_y - 2,
            shadow_size,
            shadow_size
        )
        shadow_color = Color.from_tuple((0, 0, 0, 30))  # 半透明黑色
        context.draw_ellipse(shadow_rect, fill_color=shadow_color)
        
        # 滑块主体（白色）
        thumb_color = Color.from_tuple((255, 255, 255, 255))
        context.draw_ellipse(thumb_rect, fill_color=thumb_color)
        
        # 滑块内圈（用稍小的彩色椭圆模拟边框效果）
        inner_size = self.thumb_size - 6
        if inner_size > 0:
            inner_rect = Rect(
                thumb_x + 3,
                thumb_y + 3,
                inner_size,
                inner_size
            )
            inner_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.primary))
            # 使用半透明的主题色作为内圈
            inner_color_with_alpha = Color(
                r=inner_color.r,
                g=inner_color.g,
                b=inner_color.b,
                a=100  # 半透明
            )
            context.draw_ellipse(inner_rect, fill_color=inner_color_with_alpha)

