"""
Loading - 加载动画组件
提供可复用的旋转加载指示器（Spinner）
"""

from typing import Optional, Tuple

from ...core import Color, Rect
from ...core.animation import Animatable, AnimationFrame
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ._loading_base import _LoadingHitTestMixin


class Spinner(_LoadingHitTestMixin, Component, Animatable):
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

    _size: Optional[int]
    _color: Optional[Color]

    @property
    def effective_size(self) -> int:
        """最终生效的加载图标尺寸（用户值优先于主题 height_small）。"""
        if self._size is not None:
            return self._size
        return theme_manager.current_theme.height_small

    def __init__(
        self,
        color: Optional[Color] = None,
        line_width: int = 2,
        size: Optional[int] = None,
        child: Optional[Component] = None,
        loading: bool = False,
        overlay_opacity: float = 0.5,
        key=None,
    ):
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

        # color/size setter 有相等性守卫，需前置初始化
        self._color = None
        self._size = None
        self.color = color  # setter 自动处理 None → 主题 primary
        self.line_width = line_width
        self.size = size  # setter 不处理 None，渲染时经 effective_size 解析

        self._child = child
        if child:
            child.parent = self

        self.overlay_opacity = overlay_opacity

        self._loading = False

        self._animation_frame: float = 0
        self._animation_active = False
        self._rotation_speed = 360.0

        self.on([EventType.MOUSE_ENTER, EventType.MOUSE_LEAVE], lambda e: self._handle_cursor(e))

        self.loading = loading

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, value: Optional[Color]):
        if self._color == value:
            return
        self._color = value
        self.request_repaint()

    @property
    def effective_color(self) -> Color:
        """最终生效的颜色（None 时回退当前主题 primary，主题切换安全）。"""
        if self._color is not None:
            return self._color
        return theme_manager.current_theme.primary

    @property
    def animation_frame(self) -> float:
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
    def size(self) -> Optional[int]:
        return self._size

    @size.setter
    def size(self, value: Optional[int]):
        if self._size == value:
            return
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
        animation_manager = getattr(window, "animation_manager", None)
        if window is not None and animation_manager is not None:
            self._animation_active = True
            animation_manager.register(self)

    def _stop_animation(self):
        """停止动画"""
        if not self._animation_active:
            return

        self._animation_active = False
        window = self.get_root_window()
        animation_manager = getattr(window, "animation_manager", None)
        if window is not None and animation_manager is not None:
            animation_manager.unregister(self)

    def is_animation_active(self) -> bool:
        """实现 Animatable 接口"""
        return self._animation_active and self.visible

    def on_animation_frame(self, frame: AnimationFrame):
        if not self._animation_active:
            return
        delta_degrees = self._rotation_speed * frame.delta_time
        self._animation_frame = (self._animation_frame - delta_degrees) % 360

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._child:
            child_w, child_h = self._child.get_preferred_size()
            return (float(child_w), float(child_h))
        return (float(self.effective_size), float(self.effective_size))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            size = self._child.layout(constraints)
            self._child.set_bounds_internal(0, 0, size[0], size[1])
            self.width = size[0]
            self.height = size[1]

            self.set_bounds_internal(self.offset_x, self.offset_y, self.width, self.height)

            return size
        else:
            final_width = max(constraints.min_width, min(self.effective_size, constraints.max_width))
            final_height = max(constraints.min_height, min(self.effective_size, constraints.max_height))

            self.set_bounds_internal(self.offset_x, self.offset_y, final_width, final_height)

            return (final_width, final_height)

    def _render_spinner(self, context, center_x, center_y, display_size):
        """绘制旋转弧线（几何体由 D2D 层缓存，start_angle 由平台旋转处理）"""
        half = display_size / 2
        circle_rect = Rect(center_x - half, center_y - half, display_size, display_size)
        # ✅ self._color 已是 Color 实例，无需每帧 Color.from_hex 转换
        context.draw_arc(circle_rect, self._animation_frame, 240, color=self.effective_color, width=self._line_width)

    def render(self, context: IGraphicsContext):
        if self._child:
            self._child.paint(context)

        if self._loading and self._child:
            overlay_rect = Rect(0, 0, self.width, self.height)
            overlay_color = theme_manager.current_theme.bg_mask.with_alpha(int(255 * self._overlay_opacity))
            context.draw_rectangle(overlay_rect, overlay_color)

            center_x = self.width / 2
            center_y = self.height / 2
            self._render_spinner(context, center_x, center_y, self.effective_size)
        elif not self._child:
            center_x = self.width / 2
            center_y = self.height / 2
            display_size = min(self.width, self.height)
            self._render_spinner(context, center_x, center_y, display_size)


class Loading(Spinner):
    """
    加载包装组件 - Spinner 的便捷别名

    用法与 README 文档一致：
        Loading(loading=is_loading, child=Button(text="提交"))

    等价于：
        Spinner(loading=is_loading, child=Button(text="提交"))

    """

    def __init__(
        self,
        child: Optional[Component] = None,
        loading: bool = True,
        color: Optional[Color] = None,
        line_width: int = 2,
        size: Optional[int] = None,
        overlay_opacity: float = 0.5,
        key=None,
    ):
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
            key=key,
        )
