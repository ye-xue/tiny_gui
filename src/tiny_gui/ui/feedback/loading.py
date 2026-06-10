"""
Loading - 加载动画组件
提供可复用的旋转加载指示器（Spinner）
"""

from typing import Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.cursor import CursorType
from ...platform.events import EventType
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
    - 可自定义颜色
    - 由全局动画管理器统一管理
    - 支持包裹子组件，loading时显示遮罩和动画

    尺寸通过 SizedBox 包裹控制（Flutter 风格）：
        SizedBox(width=20, height=20, child=Spinner())

    用法：
        # 独立使用
        Spinner()

        # 包裹子组件（推荐）
        Spinner(
            child=Button(text="提交", on_click=submit),
            loading=True,
            overlay_opacity=0.5
        )

    """

    DEFAULT_SIZE = DesignTokens.size.AVATAR_SIZE_NORMAL

    def __init__(
        self,
        color: str = None,
        line_width: int = 2,
        size: int = None,
        child: Component = None,
        loading: bool = False,
        overlay_opacity: float = 0.5,
        key=None):
        """
        Args:
            color: 旋转弧线颜色，None 使用主题色
            line_width: 弧线宽度
            size: 旋转图标尺寸，None 使用默认值
            child: 子组件
            loading: 是否处于加载状态
            overlay_opacity: 加载遮罩透明度
        """
        super().__init__(key=key)
        
        self._color = color if color is not None else DesignTokens.colors.primary
        self.line_width = line_width
        self._size = size if size is not None else self.DEFAULT_SIZE
        
        self._child = child
        if child:
            child.parent = self

        self.overlay_opacity = overlay_opacity

        self._loading = False

        self._animation_frame = 0
        self._animation_active = False
        self._rotation_speed = 360.0

        self.on(
            [EventType.MOUSE_ENTER, EventType.MOUSE_LEAVE],
            lambda e: self._handle_cursor(e)
        )

        self.loading = loading

    @property
    def color(self) -> str:
        return self._color
    
    @color.setter
    def color(self, value: str):
        self._color = value
        self.request_repaint()
    
    @property
    def animation_frame(self) -> int:
        return self._animation_frame
    
    # ✅ 新增：loading 属性
    @property
    def loading(self) -> bool:
        return self._loading
    
    @loading.setter
    def loading(self, value: bool):
        if self._loading != value:
            self._loading = value
            if value and self._child:
                self._start_animation()
            elif not value:
                self._stop_animation()
            self.request_repaint()

    @property
    def overlay_opacity(self) -> float:
        return self._overlay_opacity

    @overlay_opacity.setter
    def overlay_opacity(self, value: float):
        self._overlay_opacity = max(0, min(1.0, value))
        self.request_repaint()

    @property
    def line_width(self) -> int:
        return self._line_width

    @line_width.setter
    def line_width(self, value: int):
        self._line_width = value
        self.request_repaint()

    @property
    def size(self) -> int:
        return self._size

    @size.setter
    def size(self, value: int):
        self._size = value
        self.request_repaint()
    
    @property
    def child(self) -> Optional[Component]:
        return self._child

    @property
    def virtual_children(self):
        if self._child:
            return [self._child]
        return []

    def on_mount(self):
        """组件挂载时自动启动动画"""
        should_animate = self._loading if self._child else True
        if should_animate and not self._animation_active:
            self._start_animation()
    
    def on_unmount(self):
        """组件卸载时自动停止动画"""
        self._stop_animation()
        super().on_unmount()

    def _start_animation(self):
        """启动动画"""
        if self._animation_active:
            return

        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            self._animation_active = True
            window.animation_manager.register(self)
    
    def _stop_animation(self):
        """停止动画"""
        if not self._animation_active:
            return
        
        self._animation_active = False
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self)

    def stop_animation(self):
        """停止动画（从窗口动画管理器注销）- 保留向后兼容"""
        self._stop_animation()
    
    def is_animation_active(self) -> bool:
        """实现 Animatable 接口"""
        return self._animation_active and self.visible
    
    def on_animation_frame(self, frame: AnimationFrame):
        if not self._animation_active:
            return
        delta_degrees = self._rotation_speed * frame.delta_time
        self._animation_frame = (self._animation_frame - delta_degrees) % 360
        # 不需要 request_repaint：AnimationManager 帧循环已通过 schedule_repaint 驱动持续重绘

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._child:
            return self._child.get_preferred_size()
        return (self._size, self._size)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            size = self._child.layout(constraints)
            self._child.set_bounds_internal(0, 0, size[0], size[1])
            self.width = size[0]
            self.height = size[1]
            
            self.set_bounds_internal(
                self.offset_x,
                self.offset_y,
                self.width,
                self.height
            )
            
            return size
        else:
            final_width = max(constraints.min_width, min(
                self._size, constraints.max_width))
            final_height = max(constraints.min_height, min(
                self._size, constraints.max_height))

            self.set_bounds_internal(
                self.offset_x,
                self.offset_y,
                final_width,
                final_height
            )

            return (final_width, final_height)

    def _render_spinner(self, context, center_x, center_y, display_size):
        """绘制旋转弧线（几何体由 D2D 层缓存，start_angle 由平台旋转处理）"""
        half = display_size / 2
        circle_rect = Rect(center_x - half, center_y - half, display_size, display_size)
        color_rgb = DesignTokens.colors.to_rgb(self._color)
        color = Color(*color_rgb)
        context.draw_arc(circle_rect, self._animation_frame, 240,
                        color=color, width=self._line_width)

    def render(self, context: IGraphicsContext):
        if self._child:
            self._child.render(context)

        if self._loading and self._child:
            abs_x = self.x
            abs_y = self.y

            overlay_rect = Rect(abs_x, abs_y, self.width, self.height)
            overlay_color = Color(255, 255, 255, int(255 * self._overlay_opacity))
            context.draw_rectangle(overlay_rect, overlay_color)

            center_x = abs_x + self.width / 2
            center_y = abs_y + self.height / 2
            self._render_spinner(context, center_x, center_y, self._size)
        elif not self._child:
            center_x = self.x + self.width / 2
            center_y = self.y + self.height / 2
            display_size = min(self.width, self.height)
            self._render_spinner(context, center_x, center_y, display_size)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self._loading and self._child:
            return self

        if self._child:
            child_x = x - self._child.offset_x
            child_y = y - self._child.offset_y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _handle_cursor(self, event):
        if event.type == EventType.MOUSE_LEAVE:
            self.set_cursor(CursorType.ARROW)
        elif self._loading or (not self._child and self._animation_active):
            self.set_cursor(CursorType.WAIT)


class Loading(Spinner):
    """
    加载包装组件 - Spinner 的便捷别名

    用法与 README 文档一致：
        Loading(loading=is_loading, child=Button(text="提交"))

    等价于：
        Spinner(loading=is_loading, child=Button(text="提交"))

    """

    def __init__(self, child: Component = None, loading: bool = True,
                 color: str = None, line_width: int = 2,
                 size: int = None,
                 overlay_opacity: float = 0.5, key=None):
        """
        Args:
            child: 子组件
            loading: 是否处于加载状态
            color: 旋转弧线颜色，None 使用主题色
            line_width: 弧线宽度
            size: 旋转图标尺寸，None 使用默认值
            overlay_opacity: 加载遮罩透明度
        """

        super().__init__(
            child=child,
            loading=loading,
            color=color,
            line_width=line_width,
            size=size,
            overlay_opacity=overlay_opacity,
            key=key
        )

