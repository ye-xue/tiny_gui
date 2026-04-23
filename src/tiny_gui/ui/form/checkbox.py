"""
Checkbox 复选框组件
Element Plus风格，支持主题参数自定义
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ...core.reactive_enhanced import Signal, ReactiveValue


class Checkbox(Component):
    """复选框组件 - Element Plus风格，支持主题参数自定义"""
    
    def __init__(
        self,
        value: Union[Any, ReactiveValue] = False,
        label: str = "",
        indeterminate: bool = False,
        # ✅ 所有主题参数都可以自定义
        box_size: int = None,
        border_width: int = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.value = value
        self.label = label
        self.indeterminate = indeterminate
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.box_size = box_size if box_size is not None else 18
        self.border_width = border_width if border_width is not None else 1
        
        # 订阅响应式数据
        if isinstance(value, ReactiveValue):
            self.subscribe_reactive(value, lambda v: self._trigger_repaint())
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """复选框首选大小（逻辑像素）"""
        # 计算总宽度：复选框 + 间距 + 标签文本
        label_width = len(self.label) * 10 if self.label else 0
        total_width = self.box_size + (10 if label_width > 0 else 0) + label_width
        return (total_width, max(self.box_size, 20))
    
    def _handle_mouse_down(self, event):
        """处理鼠标按下事件 - 切换复选框状态"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ event.mouse.x/y 已经是相对于 Checkbox 的坐标（由 WindowManager 转换）
            rel_x = event.mouse.x
            rel_y = event.mouse.y
            
            if self.contains_point(rel_x, rel_y):
                # 切换状态
                new_value = not self.value
                if isinstance(self.value, ReactiveValue):
                    self.value.value = new_value
                else:
                    self.value = new_value
                # 取消半选中状态
                self.indeterminate = False
                self._trigger_repaint()
    
    def register_events(self, window_manager):
        """注册事件处理器"""
        super().register_events(window_manager)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
    
    def render(self, context: IGraphicsContext):
        """渲染复选框 - 全部使用逻辑像素，渲染层自动转换"""
        
        # 绘制复选框背景
        box_rect = Rect(
            self.x,
            self.y + (self.height - self.box_size) // 2,
            self.box_size,
            self.box_size
        )
        
        # 根据状态选择颜色
        if self.value or self.indeterminate:
            # 选中或半选中 - 主题色背景
            bg_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.primary))
            context.draw_rectangle(
                box_rect,
                fill_color=bg_color,
                border_color=bg_color,
                border_width=self.border_width,
                radius=3
            )
        else:
            # 未选中 - 白色背景，灰色边框
            bg_color = Color.from_tuple((255, 255, 255, 255))
            border_color_hex = DesignTokens.colors.BORDER_BASE
            border_color = Color.from_tuple(DesignTokens.colors.to_rgb(border_color_hex))
            context.draw_rectangle(
                box_rect,
                fill_color=bg_color,
                border_color=border_color,
                border_width=self.border_width,
                radius=3
            )
        
        # 绘制勾选标记或对号
        if self.value:
            # 绘制对号（简化版：两条线）
            check_color = Color.from_tuple((255, 255, 255, 255))
            # 第一条线（左下到右上）
            line1_start_x = self.x + self.box_size * 0.2
            line1_start_y = self.y + (self.height - self.box_size) // 2 + self.box_size * 0.5
            line1_end_x = self.x + self.box_size * 0.4
            line1_end_y = self.y + (self.height - self.box_size) // 2 + self.box_size * 0.7
            
            # 第二条线（左上到右下）
            line2_start_x = self.x + self.box_size * 0.4
            line2_start_y = self.y + (self.height - self.box_size) // 2 + self.box_size * 0.7
            line2_end_x = self.x + self.box_size * 0.8
            line2_end_y = self.y + (self.height - self.box_size) // 2 + self.box_size * 0.3
            
            # 使用矩形模拟线条
            line_width = 2
            # 第一条线
            line1_rect = Rect(line1_start_x, line1_start_y, line1_end_x - line1_start_x, line_width)
            context.draw_rectangle(line1_rect, fill_color=check_color)
            # 第二条线
            line2_rect = Rect(line2_start_x, line2_end_y, line2_end_x - line2_start_x, line_width)
            context.draw_rectangle(line2_rect, fill_color=check_color)
        
        elif self.indeterminate:
            # 绘制横线（半选中状态）
            dash_color = Color.from_tuple((255, 255, 255, 255))
            dash_width = self.box_size * 0.6
            dash_height = 2
            dash_x = self.x + (self.box_size - dash_width) // 2
            dash_y = self.y + (self.height - self.box_size) // 2 + (self.box_size - dash_height) // 2
            dash_rect = Rect(dash_x, dash_y, dash_width, dash_height)
            context.draw_rectangle(dash_rect, fill_color=dash_color)
        
        # 绘制标签文本
        if self.label:
            text_color_hex = DesignTokens.colors.TEXT_REGULAR
            text_color = Color.from_tuple(DesignTokens.colors.to_rgb(text_color_hex))
            font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)
            text_x = self.x + self.box_size + 10
            text_y = self.y + (self.height - 20) // 2
            text_rect = Rect(text_x, text_y, self.width - self.box_size - 10, self.height)
            context.draw_text(
                self.label,
                text_rect,
                font,
                text_color
            )

