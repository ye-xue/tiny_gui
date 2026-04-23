"""
Badge 组件
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ...core.reactive_enhanced import Signal, ReactiveValue


class Badge(Component):
    """徽章组件 - Element Plus风格，支持主题参数自定义"""
    
    def __init__(
        self, 
        value: Union[Any, ReactiveValue] = 0, 
        type: str = "danger",
        is_dot: bool = False, 
        max_value: int = 99,
        # ✅ 所有主题参数都可以自定义
        size: int = None,
        font_size: int = None,
        border_radius: int = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.value = value
        self.badge_type = type
        self.is_dot = is_dot
        self.max_value = max_value
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.size = size if size is not None else 20
        self.font_size = font_size if font_size is not None else DesignTokens.typography.FONT_SIZE_XS
        self.border_radius = border_radius if border_radius is not None else DesignTokens.border_radius.RADIUS_BADGE
        
        # 订阅响应式数据
        if isinstance(value, ReactiveValue):
            self.subscribe_reactive(value, lambda v: self._trigger_repaint())
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """徽章首选大小（逻辑像素）"""
        # 如果是点状徽章，返回固定大小
        if self.is_dot:
            return (DesignTokens.size.BADGE_DOT_SIZE, DesignTokens.size.BADGE_DOT_SIZE)
        
        # 计算徽章宽度（逻辑像素）
        val = self.value.value if isinstance(self.value, ReactiveValue) else self.value
        try:
            val_num = int(val)
            max_value = getattr(self, 'max_value', 99)
            if val_num > max_value:
                display_text = f"{max_value}+"
            else:
                display_text = str(val_num)
        except:
            display_text = str(val)
        
        badge_width = max(self.size, len(display_text) * 10 + 10)
        return (badge_width, self.size)
    
    def render(self, context: IGraphicsContext):
        """渲染徽章 - 全部使用逻辑像素，渲染层自动转换"""
        # ✅ 根据徽章类型获取颜色
        # 使用映射字典，将徽章类型映射到对应的颜色属性
        color_map = {
            'default': DesignTokens.colors.info,
            'primary': DesignTokens.colors.primary,
            'success': DesignTokens.colors.success,
            'warning': DesignTokens.colors.warning,
            'danger': DesignTokens.colors.danger,
            'info': DesignTokens.colors.info,
        }
        
        badge_color_hex = color_map.get(self.badge_type, DesignTokens.colors.danger)
        badge_color_rgb = DesignTokens.colors.to_rgb(badge_color_hex)
        color_obj = Color.from_tuple(badge_color_rgb)
        
        if self.is_dot:
            # ✅ 绘制小圆点 - 直接使用逻辑像素
            dot_size = DesignTokens.size.BADGE_DOT_SIZE
            dot_rect = Rect(
                self.x + 15,
                self.y + 5,
                dot_size,
                dot_size
            )
            context.draw_ellipse(dot_rect, fill_color=color_obj)
        else:
            # 获取值
            val = self.value.value if isinstance(self.value, ReactiveValue) else self.value
            max_value = getattr(self, 'max_value', 99)
            
            try:
                val_num = int(val)
                if val_num > max_value:
                    display_text = f"{max_value}+"
                else:
                    display_text = str(val_num)
            except:
                display_text = str(val)
            
            # ✅ 计算徽章宽度（逻辑像素）
            badge_width = max(self.size, len(display_text) * 10 + 10)
            
            # ✅ 绘制徽章背景 - 直接使用逻辑像素
            badge_rect = Rect(self.x, self.y, badge_width, self.size)
            context.draw_rectangle(
                badge_rect,
                fill_color=color_obj,
                radius=self.border_radius  # ✅ 使用实例属性
            )
            
            # ✅ 绘制文本 - 直接使用逻辑像素
            # 使用主题白色
            white_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.white))
            font = Font(size=self.font_size, weight=400)  # ✅ 使用实例属性
            
            # ✅ 测量文本高度，计算垂直居中位置
            if hasattr(context, 'measure_text'):
                text_width, text_height = context.measure_text(display_text, font)
                text_x = self.x + (badge_width - text_width) / 2
                text_y = self.y + (self.size - text_height) / 2
            else:
                # 降级方案：估算
                text_width = len(display_text) * 10
                text_height = self.font_size
                text_x = self.x + (badge_width - text_width) / 2
                text_y = self.y + (self.size - text_height) / 2
            
            text_rect = Rect(text_x, text_y, text_width, text_height)
            context.draw_text(
                display_text,
                text_rect,
                font,
                white_color
            )

