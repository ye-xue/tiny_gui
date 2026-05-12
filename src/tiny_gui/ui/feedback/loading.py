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
        self._rotation_speed = 180.0  # 旋转速度（度/秒）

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

    def on_mount(self):
        """组件挂载时自动启动动画"""
        # ✅ 如果有子组件且处于loading状态，启动动画
        if self._child and self._loading and not self._animation_active:
            self._start_animation()
        # ✅ 如果没有子组件（独立使用），也启动动画
        elif not self._child and not self._animation_active:
            self._animation_active = True
            window = self.get_root_window()
            if window and hasattr(window, 'animation_manager'):
                window.animation_manager.register_pending(self)
        
        # ✅ 传递mount给子组件
        if self._child:
            self._child.on_mount()
    
    def on_unmount(self):
        """组件卸载时自动停止动画"""
        self._stop_animation()
        
        # ✅ 传递unmount给子组件
        if self._child:
            self._child.on_unmount()
        
        super().on_unmount()

    def _start_animation(self):
        """启动动画"""
        if self._animation_active:
            return
        
        self._animation_active = True
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register_pending(self)
    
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
        self.request_repaint()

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
            
            # ✅ Spinner 居中显示
            spinner_width = self._size
            spinner_height = self._size
            self._spinner_x = self.x + (self.width - spinner_width) // 2
            self._spinner_y = self.y + (self.height - spinner_height) // 2
            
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
        """渲染 spinner"""
        # ✅ 如果有子组件，先渲染子组件（类似Column的做法）
        if self._child:
            # ✅ 设置绝对坐标：将相对坐标转换为绝对坐标进行渲染
            if hasattr(self, '_absolute_x') and hasattr(self, '_absolute_y'):
                orig_child_x = self._child.x
                orig_child_y = self._child.y
                
                self._child._absolute_x = self._absolute_x + orig_child_x
                self._child._absolute_y = self._absolute_y + orig_child_y
                
                # 临时更新为绝对坐标（用于渲染）
                self._child.x = self._child._absolute_x
                self._child.y = self._child._absolute_y
                
                self._child.render(context)
                
                # 恢复相对坐标（保持数据一致性）
                self._child.x = orig_child_x
                self._child.y = orig_child_y
            else:
                self._child.render(context)
        
        # ✅ 如果处于loading状态且有子组件，渲染遮罩和spinner
        if self._loading and self._child:
            # 绘制半透明遮罩
            overlay_rect = Rect(self.x, self.y, self.width, self.height)
            overlay_color = Color(255, 255, 255, int(255 * self._overlay_opacity))
            context.draw_rectangle(overlay_rect, overlay_color)
            
            # 绘制旋转的圆弧（居中）
            circle_rect = Rect(
                self._spinner_x,
                self._spinner_y,
                self._size,
                self._size
            )
            pen = Pen(Color(0, 120, 212), self._stroke_width)
            start_angle = self._rotation_angle
            sweep_angle = 270
            
            context.draw_arc(circle_rect, pen, start_angle, sweep_angle)
        elif not self._child:
            # ✅ 没有子组件，只渲染spinner
            circle_rect = Rect(
                self.x,
                self.y,
                self._size,
                self._size
            )
            pen = Pen(Color(0, 120, 212), self._stroke_width)
            start_angle = self._rotation_angle
            sweep_angle = 270
            
            context.draw_arc(circle_rect, pen, start_angle, sweep_angle)

    def handle_event(self, event):
        """事件处理 - loading时阻止子组件事件"""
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

