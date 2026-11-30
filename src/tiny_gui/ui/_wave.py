"""点击波纹（antd ``_util/wave`` 等价物；docs/AUDIT_animation_2026-11-29.md §3.7 / §5 批次3）。

antd v6 Button / Checkbox / Radio 点击时叠加一层 Wave 效果：从命中点扩散的圆、
在约 0.4s（``motionEaseOutCirc``）内铺满控件并淡出，被控件圆角裁剪。本模块提供
与组件解耦的 ``WaveController``，组件只需在 mousedown 时调用 ``trigger()``、
在 ``render()`` 中调用 ``paint()``，无需关心帧注册 / 注销 / 降级：

- **绘制期属性**：半径与 alpha 每帧只影响绘制，绝不 ``request_layout()``
  （AGENTS §8.7）；
- **逐帧失效**：controller listener 每帧 ``owner.request_repaint()``，分层渲染下
  按钮所在视觉组才会重绘（AGENTS §8.5）；
- **圆角裁剪**：波纹圆用 ``clip_path`` 裁到按钮圆角矩形，绘制范围不超出布局矩形
  （无需重写 ``paint_bounds()``）；
- **降级**：``should_animate()`` 为 False（reduced / off）、时长 0 或无
  ``animation_manager``（未挂载 / 单测）时直接不播放 —— 一次性装饰动画没有
  完成回调语义，跳过即可（不是退场动画，不需要终值落位）；
- **生命周期**：controller 自然结束（含 ``complete_immediately()``）时自动注销；
  组件 ``on_unmount`` 调 ``dispose()`` 兜底清理。

时长 / 曲线只读 motion token（``motion_duration("slower")`` = 0.4s、
``resolve_curve`` 默认 ``ease_out_circ``），禁止在组件里硬编码。
"""

from typing import TYPE_CHECKING, List, Optional, Tuple, Union

from ..core import Color, Curve, Rect
from ..core.animation import AnimationController, CurvedAnimation, Curves
from .motion import animation_manager_of, motion_duration, resolve_curve, should_animate

if TYPE_CHECKING:
    from .core import Component

__all__ = ["WaveController", "WavePulse", "WAVE_MAX_ALPHA"]

#: 波纹初始不透明度（antd v6 ``_util/wave/style.ts``：``opacity: 0.2``）
WAVE_MAX_ALPHA = 0.2


class WavePulse:
    """一次波纹的绘制期状态（坐标 / 覆盖半径 / 颜色 / 缓动进度源）。

    由 ``WaveController.trigger()`` 创建，controller 结束后由控制器移除；
    外部只读（``WaveController.pulses`` 返回只读快照元组）。
    """

    __slots__ = ("x", "y", "max_radius", "color", "controller", "curved")

    def __init__(
        self,
        x: float,
        y: float,
        max_radius: float,
        color: Color,
        controller: AnimationController,
        curved: CurvedAnimation,
    ):
        self.x = x
        self.y = y
        self.max_radius = max_radius
        self.color = color
        self.controller = controller
        self.curved = curved


class WaveController:
    """组件点击波纹控制器（一个组件实例一个，内部维护多个并发波纹）。

    Args:
        owner: 宿主组件（提供 ``request_repaint`` / ``get_root_window``）
        duration: 时长 token（默认 ``"slower"`` = 主题 0.4s，对齐 antd wave）
        curve: 缓动曲线（默认 antd ``ease_out_circ``；接受 ``Curve`` / CSS / 名称）
    """

    __slots__ = ("_owner", "_duration_spec", "_curve_spec", "_pulses")

    def __init__(
        self,
        owner: "Component",
        *,
        duration: Union[str, float, int, None] = "slower",
        curve: Union[Curve, str, None] = None,
    ):
        self._owner = owner
        self._duration_spec = duration
        self._curve_spec = curve
        self._pulses: List[WavePulse] = []

    # ── 状态读取 ──

    @property
    def pulses(self) -> Tuple[WavePulse, ...]:
        """当前活跃波纹快照（render 读取；不暴露可变列表）。"""
        return tuple(self._pulses)

    @property
    def is_animating(self) -> bool:
        """是否有波纹在播放。"""
        return bool(self._pulses)

    # ── 驱动 ──

    def trigger(
        self,
        x: float,
        y: float,
        *,
        width: float,
        height: float,
        color: Color,
    ) -> bool:
        """在局部坐标 ``(x, y)`` 触发一次波纹；返回是否真的启动（降级时 False）。

        Args:
            x, y: 命中点局部坐标（会被夹到组件矩形内）
            width, height: 组件布局尺寸（决定圆的最大覆盖半径）
            color: 波纹颜色（组件传入前景色，alpha 由本模块控制）

        Returns:
            是否启动了波纹动画（动效关闭 / 无 ``animation_manager`` / 尺寸为 0 时 False）
        """
        if not should_animate():
            return False
        duration = motion_duration(self._duration_spec)
        if duration <= 0.0:
            return False
        manager = animation_manager_of(self._owner)
        if manager is None:
            return False
        if width <= 0.0 or height <= 0.0:
            return False
        # 点击点夹到控件矩形内：圆从命中点扩散到覆盖控件全部角落
        cx = max(0.0, min(float(x), float(width)))
        cy = max(0.0, min(float(y), float(height)))
        max_radius = max(
            (cx - corner_x) ** 2 + (cy - corner_y) ** 2
            for corner_x in (0.0, float(width))
            for corner_y in (0.0, float(height))
        ) ** 0.5
        if max_radius <= 0.0:
            return False

        pulse: Optional[WavePulse] = None
        controller = AnimationController(duration, on_end=lambda: self._finish(pulse))
        curved = CurvedAnimation(controller, resolve_curve(self._curve_spec or Curves.ease_out_circ))
        controller.add_listener(self._on_frame)
        pulse = WavePulse(cx, cy, max_radius, color, controller, curved)
        self._pulses.append(pulse)

        controller.reset()
        controller.forward()
        manager.register(controller)
        self._request_repaint()
        return True

    def paint(
        self,
        context,
        width: float,
        height: float,
        border_radius: float = 0.0,
    ) -> None:
        """绘制全部活跃波纹（render 调用；无波纹时零开销）。

        Args:
            context: 图形上下文
            width, height: 组件布局尺寸（裁剪区域）
            border_radius: 组件圆角（裁剪路径，保证波纹不溢出圆角）
        """
        pulses = self._pulses
        if not pulses or width <= 0.0 or height <= 0.0:
            return
        path = context.create_path()
        try:
            path.add_rect(Rect(0.0, 0.0, float(width), float(height)), radius=float(border_radius))
            context.save_clip()
            try:
                context.clip_path(path)
                for pulse in pulses:
                    progress = max(0.0, min(1.0, float(pulse.curved.value)))
                    radius = pulse.max_radius * progress
                    if radius <= 0.0:
                        continue
                    alpha = int(round(WAVE_MAX_ALPHA * (1.0 - progress) * 255.0))
                    if alpha <= 0:
                        continue
                    context.draw_ellipse(
                        Rect(pulse.x - radius, pulse.y - radius, radius * 2.0, radius * 2.0),
                        fill_color=pulse.color.with_alpha(alpha),
                    )
            finally:
                context.restore_clip()
        finally:
            path.dispose()

    def dispose(self) -> None:
        """停止全部波纹并注销 controller（``on_unmount`` 调用；幂等）。"""
        for pulse in self._pulses:
            self._release(pulse)
        self._pulses.clear()

    # ── 内部 ──

    def _on_frame(self) -> None:
        """逐帧声明失效（AGENTS §8.5）：波形变化区域必须主动 ``request_repaint``。"""
        self._request_repaint()

    def _finish(self, pulse: Optional[WavePulse]) -> None:
        """controller 自然结束/立即收尾：注销并从活跃表移除（幂等）。"""
        if pulse is None or pulse not in self._pulses:
            return
        self._release(pulse)
        self._pulses.remove(pulse)
        # 收尾帧需重绘清掉最后一次半透明波纹（否则残留在表面上）
        self._request_repaint()

    def _release(self, pulse: WavePulse) -> None:
        controller = pulse.controller
        try:
            controller.stop()
            controller.remove_listener(self._on_frame)
        finally:
            manager = animation_manager_of(self._owner)
            if manager is not None:
                manager.unregister(controller)
            pulse.curved.dispose()

    def _request_repaint(self) -> None:
        request = getattr(self._owner, "request_repaint", None)
        if callable(request):
            request()
