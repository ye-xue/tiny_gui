"""
Loading - 加载动画组件
提供可复用的旋转加载指示器（Spinner）
"""

from typing import Optional

from ...core import Color, Rect
from ...core.animation import AnimationFrame
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import Component
from ._loading_base import _LoadingBase


class Spinner(_LoadingBase):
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

    # ── 声明式属性（reactive_attr）──
    line_width = reactive_attr(default=2, invalidates="repaint")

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
        super().__init__(
            color=color,
            size=size,
            child=child,
            loading=loading,
            overlay_opacity=overlay_opacity,
            key=key,
        )

        self.line_width = line_width

        self._animation_frame: float = 0
        self._rotation_speed = 360.0

    @property
    def animation_frame(self) -> float:
        return self._animation_frame

    def on_animation_frame(self, frame: AnimationFrame):
        if not self._animation_active:
            return
        delta_degrees = self._rotation_speed * frame.delta_time
        self._animation_frame = (self._animation_frame - delta_degrees) % 360
        # 逐帧声明失效：帧循环只驱动 WM_PAINT，不驱动分层渲染的脏标记。
        # 绘制周期内调用被 _painting 守卫挂起（仅上报渲染器），单层后端零额外开销。
        self.request_repaint()

    def _render_spinner(self, context, center_x, center_y, display_size):
        """绘制旋转弧线（几何体由 D2D 层缓存，start_angle 由平台旋转处理）"""
        half = display_size / 2
        circle_rect = Rect(center_x - half, center_y - half, display_size, display_size)
        # ✅ self.color 已是 Color 实例，无需每帧 Color.from_hex 转换
        context.draw_arc(circle_rect, self._animation_frame, 240, color=self.effective_color, width=self.line_width)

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
