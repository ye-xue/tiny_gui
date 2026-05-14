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
    - 可自定义大小和颜色
    - 由全局动画管理器统一管理
    - ✅ 支持包裹子组件，loading时显示遮罩和动画
    
    用法：
    # 方式1：独立使用
    Spinner(size=20)
    
    # 方式2：包裹子组件（推荐）
    Spinner(
        child=Button(text="提交", on_click=submit),
        loading=True,
        size=24,
        overlay_opacity=0.5
    )
    """

    def __init__(
        self,
        size: int = None,
        color: str = None,
        line_width: int = 2,
        # ✅ 新增：支持子组件和loading状态
        child: Component = None,
        loading: bool = False,
        overlay_opacity: float = 0.5,
        key=None):
        """
        初始化 Spinner 组件
        
        Args:
            size: spinner直径（逻辑像素），默认使用主题值
            color: spinner颜色，默认使用主题primary色
            line_width: 线条宽度（逻辑像素）
            child: ✅ 可选的子组件，loading时会被遮罩覆盖
            loading: ✅ 是否显示加载状态（仅当有child时有效）
            overlay_opacity: ✅ 遮罩透明度（0.0-1.0），默认0.5
        """
        super().__init__(key=key)
        
        # ✅ 直接设置私有属性，避免触发setter
        self._size = size if size is not None else DesignTokens.size.AVATAR_SIZE_NORMAL
        self._color = color if color is not None else DesignTokens.colors.primary
        self._line_width = line_width
        
        # ✅ 子组件相关
        self._child = child
        if child:
            child.parent = self
        
        self._loading = loading
        self._overlay_opacity = overlay_opacity
        
        # 动画状态
        self._animation_frame = 0  # 当前旋转角度（0-359度）
        self._animation_active = False  # 动画是否激活
        self._rotation_speed = 360.0

        self.on(EventType.MOUSE_ENTER, lambda e: self._handle_mouse_enter(e))
        self.on(EventType.MOUSE_LEAVE, lambda e: self._handle_mouse_leave(e))

    @property
    def size(self) -> int:
        return self._size
    
    @size.setter
    def size(self, value: int):
        self._size = value
        self.request_repaint()
    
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
            # 如果loading状态改变，更新动画状态
            if value and self._child:
                self._start_animation()
            elif not value:
                self._stop_animation()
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
        if self._child and self._loading and not self._animation_active:
            self._start_animation()
        elif not self._child and not self._animation_active:
            self._animation_active = True
            window = self.get_root_window()
            if window and hasattr(window, 'animation_manager'):
                window.animation_manager.register(self)
    
    def on_unmount(self):
        """组件卸载时自动停止动画"""
        self._stop_animation()
        super().on_unmount()

    def _start_animation(self):
        """启动动画"""
        if self._animation_active:
            return
        
        self._animation_active = True
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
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

    def get_preferred_size(self) -> Tuple[int, int]:
        """返回spinner的首选大小"""
        # ✅ 如果有子组件，返回子组件的大小
        if self._child:
            return self._child.get_preferred_size()
        return (self._size, self._size)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """布局 Spinner 组件"""
        # ✅ 如果有子组件，先布局子组件
        if self._child:
            size = self._child.layout(constraints)
            self.width = size[0]
            self.height = size[1]
            
            # ✅ 关键：使用set_bounds_internal避免触发mark_layout_dirty
            # set_bounds会调用mark_layout_dirty()，导致子组件被重新布局并丢失尺寸
            self.set_bounds_internal(
                self.x if hasattr(self, 'x') else 0,
                self.y if hasattr(self, 'y') else 0,
                self.width,
                self.height
            )
            
            return size
        else:
            # ✅ 没有子组件，使用原有逻辑
            final_width = max(constraints.min_width, min(
                self._size, constraints.max_width))
            final_height = max(constraints.min_height, min(
                self._size, constraints.max_height))

            self.set_bounds_internal(
                self.x if hasattr(self, 'x') else 0,
                self.y if hasattr(self, 'y') else 0,
                final_width,
                final_height
            )

            return (final_width, final_height)

    def render(self, context: IGraphicsContext):
        if self._child:
            if hasattr(self, '_absolute_x') and hasattr(self, '_absolute_y'):
                orig_child_x = self._child.x
                orig_child_y = self._child.y
                
                self._child._absolute_x = self._absolute_x + orig_child_x
                self._child._absolute_y = self._absolute_y + orig_child_y
                
                self._child.x = self._child._absolute_x
                self._child.y = self._child._absolute_y
                
                self._child.render(context)
                
                self._child.x = orig_child_x
                self._child.y = orig_child_y
            else:
                self._child.render(context)
        
        if self._loading and self._child:
            abs_x = self._absolute_x if hasattr(self, '_absolute_x') else self.x
            abs_y = self._absolute_y if hasattr(self, '_absolute_y') else self.y

            overlay_rect = Rect(abs_x, abs_y, self.width, self.height)
            overlay_color = Color(255, 255, 255, int(255 * self._overlay_opacity))
            context.draw_rectangle(overlay_rect, overlay_color)

            spinner_x = abs_x + (self.width - self._size) / 2
            spinner_y = abs_y + (self.height - self._size) / 2
            circle_rect = Rect(spinner_x, spinner_y, self._size, self._size)

            arc_color_rgb = DesignTokens.colors.to_rgb(self._color)
            arc_color = Color(*arc_color_rgb)
            context.draw_arc(circle_rect, self._animation_frame, 240,
                            color=arc_color, width=self._line_width)
        elif not self._child:
            circle_rect = Rect(self.x, self.y, self._size, self._size)
            arc_color_rgb = DesignTokens.colors.to_rgb(self._color)
            arc_color = Color(*arc_color_rgb)
            context.draw_arc(circle_rect, self._animation_frame, 240,
                            color=arc_color, width=self._line_width)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self._loading:
            return self

        if self._child:
            child_x = x - self._child.x
            child_y = y - self._child.y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _handle_mouse_enter(self, event):
        if self._loading or (not self._child and self._animation_active):
            self.set_cursor(CursorType.WAIT)

    def _handle_mouse_leave(self, event):
        self.set_cursor(CursorType.ARROW)

    def handle_event(self, event):
        """事件处理 - loading时阻止子组件事件"""
        event_type = getattr(event, 'type', None)
        if event_type in (EventType.MOUSE_ENTER, EventType.MOUSE_LEAVE):
            super().handle_event(event)
            return True

        if self._loading and self._child:
            return False

        if self._child:
            return self._child.handle_event(event)

        return super().handle_event(event)


class Loading(Spinner):
    """
    加载包装组件 - Spinner 的便捷别名

    用法与 README 文档一致：
        Loading(loading=is_loading, child=Button(text="提交"))

    等价于：
        Spinner(loading=is_loading, child=Button(text="提交"))
    """

    def __init__(self, child: Component = None, loading: bool = True,
                 size: int = None, color: str = None, line_width: int = 2,
                 overlay_opacity: float = 0.5, key=None):
        super().__init__(
            child=child,
            loading=loading,
            size=size,
            color=color,
            line_width=line_width,
            overlay_opacity=overlay_opacity,
            key=key
        )

