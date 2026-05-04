"""
Loading - 加载动画组件
提供可复用的旋转加载指示器（Spinner）
"""

from typing import Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens
from ...core.animation import Animatable, AnimationFrame


class Spinner(Component, Animatable):
    """
    旋转加载指示器（Spinner）
    
    这是一个轻量级的、可嵌入到其他组件中的加载动画。
    可以独立使用，也可以作为子组件添加到任何容器中。
    
    特性：
    - 与渲染帧同步，自动跳帧优化
    - 生命周期管理（on_mount/on_unmount）
    - 可自定义大小和颜色
    - 由全局动画管理器统一管理
    """

    def __init__(
        self,
        size: int = None,
        color: str = None,
        line_width: int = 2,
    ):
        """
        初始化 Spinner 组件
        
        Args:
            size: spinner直径（逻辑像素），默认使用主题值
            color: spinner颜色，默认使用主题primary色
            line_width: 线条宽度（逻辑像素）
        """
        super().__init__()
        
        # ✅ 直接设置私有属性，避免触发setter
        self._size = size if size is not None else DesignTokens.size.AVATAR_SIZE_NORMAL
        self._color = color if color is not None else DesignTokens.colors.primary
        self._line_width = line_width
        
        # 动画状态
        self._animation_frame = 0  # 当前旋转角度（0-359度）
        self._animation_active = False  # 动画是否激活
        self._rotation_speed = 180.0  # 旋转速度（度/秒）

    @property
    def size(self) -> int:
        return self._size
    
    @size.setter
    def size(self, value: int):
        self._size = value
        self._trigger_repaint()
    
    @property
    def color(self) -> str:
        return self._color
    
    @color.setter
    def color(self, value: str):
        self._color = value
        self._trigger_repaint()
    
    @property
    def animation_frame(self) -> int:
        return self._animation_frame

    def on_mount(self):
        """组件挂载时自动启动动画"""
        if self._animation_active:
            # 注册到窗口的动画管理器
            window = self.get_root_window()
            if window and hasattr(window, 'animation_manager'):
                window.animation_manager.register(self)

    def on_unmount(self):
        """组件卸载时自动停止动画"""
        self.stop_animation()

    def start_animation(self):
        """启动动画（注册到窗口动画管理器）"""
        if self._animation_active:
            return  # 已经在运行
        
        self._animation_active = True
        # ✅ 注册到窗口的动画管理器
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register(self)

    def stop_animation(self):
        """停止动画（从窗口动画管理器注销）"""
        if not self._animation_active:
            return
        
        self._animation_active = False
        # ✅ 从窗口动画管理器注销
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self)
    
    def is_animation_active(self) -> bool:
        """实现 Animatable 接口"""
        return self._animation_active and self.visible
    
    def on_animation_frame(self, frame: AnimationFrame):
        """
        实现 Animatable 接口 - 在每一帧被调用
        
        Args:
            frame: 动画帧数据，包含时间戳和时间间隔
        """
        if not self._animation_active:
            return
        
        # ✅ 基于时间的动画更新（而非固定步长）
        # 这样即使跳帧，动画也能保持正确的速度
        delta_degrees = self._rotation_speed * frame.delta_time
        self._animation_frame = (self._animation_frame - delta_degrees) % 360
        
        # ✅ 触发重绘（全局调度会合并多次请求）
        self._trigger_repaint()

    def get_preferred_size(self) -> Tuple[int, int]:
        """返回spinner的首选大小"""
        return (self._size, self._size)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """布局 Spinner 组件"""
        final_width = max(constraints.min_width, min(
            self._size, constraints.max_width))
        final_height = max(constraints.min_height, min(
            self._size, constraints.max_height))

        self.set_bounds(
            self.x if hasattr(self, 'x') else 0,
            self.y if hasattr(self, 'y') else 0,
            final_width,
            final_height
        )

        return (final_width, final_height)

    def render(self, context: IGraphicsContext):
        """渲染 spinner"""
        # 绘制旋转的圆弧
        circle_rect = Rect(
            self.x,
            self.y,
            self.width,
            self.height
        )
        
        color_rgb = DesignTokens.colors.to_rgb(self._color)
        color_obj = Color.from_tuple(color_rgb)
        
        context.draw_arc(
            circle_rect,
            start_angle=self._animation_frame,
            sweep_angle=270,
            color=color_obj,
            width=self._line_width
        )

