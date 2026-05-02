"""
Loading - 加载动画组件
提供可复用的旋转加载指示器（Spinner）
"""

from typing import Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens


class Spinner(Component):
    """
    旋转加载指示器（Spinner）
    
    这是一个轻量级的、可嵌入到其他组件中的加载动画。
    可以独立使用，也可以作为子组件添加到任何容器中。
    
    特性：
    - 自动根据屏幕刷新率调整动画帧率
    - 生命周期管理（on_mount/on_unmount）
    - 可自定义大小和颜色
    - 平台无关的定时器管理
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
        self._timer_id = None  # 定时器ID
        self._animation_active = False  # 动画是否激活
        self._refresh_rate = 60  # 默认刷新率（Hz）
        self._frame_interval = 17  # 默认帧间隔（ms），约60fps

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
        # 如果之前因为窗口未准备好而未能启动，现在重新启动
        if self._animation_active and self._timer_id is None:
            self.start_animation()
        elif self._timer_id is None:
            # 正常启动
            self.start_animation()

    def on_unmount(self):
        """组件卸载时自动停止动画"""
        self.stop_animation()

    def start_animation(self):
        """启动动画定时器（根据屏幕刷新率自动调整）"""
        if self._timer_id is not None:
            # 已经在运行，不需要重复启动
            return
        
        # ✅ 从根窗口获取定时器管理器
        window = self.get_root_window()
        if not window or not hasattr(window, 'timer_manager'):
            # 窗口还未准备好，等待 on_mount() 时再启动
            # 标记为需要启动动画
            self._animation_active = True
            return
        
        timer_manager = window.timer_manager
        hwnd = window.hwnd if window and hasattr(window, 'hwnd') else None

        # ✅ 根据屏幕刷新率计算帧间隔
        if hwnd and window and hasattr(window, 'wm'):
            try:
                # 获取当前窗口的刷新率
                self._refresh_rate = window.wm.get_refresh_rate(hwnd)
                # 计算帧间隔（毫秒）：1000ms / 刷新率
                # ✅ 限制最高30fps，避免过多定时器回调导致性能问题
                target_fps = min(30, self._refresh_rate)
                self._frame_interval = max(
                    16, int(1000 / target_fps))  # 最低16ms间隔（约60fps）
            except Exception as e:
                print(f"[Spinner] 获取刷新率失败，使用默认值: {e}")
                self._refresh_rate = 60
                self._frame_interval = 33  # 30fps

        # ✅ 使用窗口级别的定时器管理器
        def on_tick():
            self.update_animation()
            self._trigger_repaint()
            # 如果动画仍然活跃，设置下一个定时器
            if self._animation_active:
                # ✅ 直接设置下一个定时器
                self._timer_id = timer_manager.set_timer(
                    on_tick, self._frame_interval)

        self._timer_id = timer_manager.set_timer(
            on_tick, self._frame_interval)
        self._animation_active = True

    def stop_animation(self):
        """停止动画定时器"""
        if self._timer_id:
            # ✅ 从根窗口获取定时器管理器
            window = self.get_root_window()
            if window and hasattr(window, 'timer_manager'):
                window.timer_manager.kill_timer(self._timer_id)
            self._timer_id = None
            self._animation_active = False

    def update_animation(self):
        """更新动画帧 - 顺时针旋转"""
        # Windows GDI 角度系统：逆时针为正，所以要顺时针旋转需要递减
        self._animation_frame = (self._animation_frame - 1) % 360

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

