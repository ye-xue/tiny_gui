"""
轻量级加载指示器 - 性能优化的Loading组件
"""

from ..core import Component
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens


class SimpleLoading(Component):
    """
    简单加载指示器 - 使用闪烁效果而非旋转动画
    
    优势：
    - 不需要复杂的圆弧绘制
    - 只需改变透明度/颜色
    - 渲染调用极少
    - 性能提升10倍以上

    尺寸通过 SizedBox 包裹控制（Flutter 风格）：
        SizedBox(width=16, height=16, child=SimpleLoading())
    """

    DEFAULT_SIZE = 16
    
    def __init__(self, color: str = DesignTokens.colors.primary, size: int = None, key=None):
        super().__init__(key=key)
        self.color = color
        self._size = size if size is not None else self.DEFAULT_SIZE
        
        self._opacity = 1.0
        self._animation_phase = 0.0
        self._animation_speed = 4.0
        self._animation_active = False
    
    def mount(self):
        """组件挂载时自动启动动画"""
        super().mount()
        # ✅ 在mount时自动注册到动画管理器
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            self._animation_active = True
            window.animation_manager.register(self)
    
    @property
    def size(self) -> int:
        return self._size

    @size.setter
    def size(self, value: int):
        self._size = value
        self.request_repaint()

    def get_preferred_size(self):
        return (self._size, self._size)
    
    def stop_animation(self):
        """停止动画"""
        if self._animation_active:
            self._animation_active = False
            window = self.get_root_window()
            if window and hasattr(window, 'animation_manager'):
                window.animation_manager.unregister(self)
    
    def on_animation_frame(self, frame):
        """动画帧更新 - 简单的正弦波闪烁"""
        if not self._animation_active:
            return
        
        # 使用正弦波实现平滑闪烁
        import math
        self._animation_phase += frame.delta_time * self._animation_speed
        self._opacity = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(self._animation_phase * math.pi * 2))
        
        # 触发重绘
        self.request_repaint()
    
    def is_animation_active(self) -> bool:
        """检查动画是否活跃"""
        return self._animation_active and self.visible
    
    def render(self, context: IGraphicsContext):
        if not self.visible:
            return
        
        center_x = self.x + self.width / 2
        center_y = self.y + self.height / 2
        size = min(self.width, self.height)
        radius = size / 2
        
        if isinstance(self.color, str):
            color_rgb = DesignTokens.colors.to_rgb(self.color)
        else:
            color_rgb = self.color
        
        adjusted_color = tuple(int(c * self._opacity) for c in color_rgb)
        
        rect = Rect(
            center_x - radius,
            center_y - radius,
            size,
            size
        )
        
        fill_color = Color.from_tuple(adjusted_color)
        
        context.draw_rectangle(
            rect,
            fill_color=fill_color,
            border_color=None,
            radius=size / 2
        )


class DotLoading(Component):
    """
    点阵加载指示器 - 3个点交替闪烁
    
    比SimpleLoading稍微复杂一点，但仍然比Spinner轻量很多

    尺寸通过 SizedBox 包裹控制（Flutter 风格）：
        SizedBox(width=48, height=16, child=DotLoading())
    """

    DEFAULT_SIZE = 48
    
    def __init__(self, color: str = DesignTokens.colors.primary, dot_count: int = 3, size: int = None, key=None):
        super().__init__(key=key)
        self.color = color
        self.dot_count = dot_count
        self._size = size if size is not None else self.DEFAULT_SIZE
        self.dot_size = self._size // (dot_count * 2)
        
        self._phases = [i * (1.0 / dot_count) for i in range(dot_count)]
        self._animation_speed = 2.0
        self._animation_active = False
    
    def mount(self):
        """组件挂载时自动启动动画"""
        super().mount()
        # ✅ 在mount时自动注册到动画管理器
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            self._animation_active = True
            window.animation_manager.register(self)
    
    @property
    def size(self) -> int:
        return self._size

    @size.setter
    def size(self, value: int):
        self._size = value
        self.dot_size = self._size // (self.dot_count * 2)
        self.request_repaint()

    def get_preferred_size(self):
        return (self._size, self.dot_size * 2)
    
    def stop_animation(self):
        """停止动画"""
        if self._animation_active:
            self._animation_active = False
            window = self.get_root_window()
            if window and hasattr(window, 'animation_manager'):
                window.animation_manager.unregister(self)
    
    def on_animation_frame(self, frame):
        """动画帧更新"""
        if not self._animation_active:
            return
        
        # 更新所有点的相位
        for i in range(self.dot_count):
            self._phases[i] += frame.delta_time * self._animation_speed
        
        # 触发重绘
        self.request_repaint()
    
    def is_animation_active(self) -> bool:
        """检查动画是否活跃"""
        return self._animation_active and self.visible
    
    def render(self, context: IGraphicsContext):
        if not self.visible:
            return
        
        import math
        
        if isinstance(self.color, str):
            color_rgb = DesignTokens.colors.to_rgb(self.color)
        else:
            color_rgb = self.color
        
        spacing = self.width / self.dot_count
        dot_radius = self.dot_size / 2
        
        for i in range(self.dot_count):
            opacity = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(self._phases[i] * math.pi * 2))
            
            adjusted_color = tuple(int(c * opacity) for c in color_rgb)
            
            dot_x = self.x + i * spacing + (spacing - self.dot_size) / 2
            dot_y = self.y + (self.height - self.dot_size) / 2
            
            rect = Rect(dot_x, dot_y, self.dot_size, self.dot_size)
            fill_color = Color.from_tuple(adjusted_color)
            
            context.draw_rectangle(
                rect,
                fill_color=fill_color,
                border_color=None,
                radius=dot_radius
            )
