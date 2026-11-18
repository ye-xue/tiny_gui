"""消息与通知的可中断条目过渡。"""

from typing import Callable, NamedTuple, Optional

from ...core.animation import AnimationController, CubicBezierCurve, CurvedAnimation, Tween
from ..core import Component


class NoticePose(NamedTuple):
    x: float
    y: float
    opacity: float = 1.0
    scale: float = 1.0
    clip: float = 0.0


class NoticeMotion:
    DURATION = 0.3  # 对齐 antd motionDurationSlow
    DISTANCE = 64.0

    def __init__(self, owner: Component, initial: NoticePose):
        self.owner = owner
        self.target = initial
        self.controller = AnimationController(duration=self.DURATION, on_end=self._finish)
        self.curved = CurvedAnimation(self.controller, CubicBezierCurve(0.645, 0.045, 0.355, 1.0))
        self._tweens = [Tween(value, value) for value in initial]
        self._on_complete: Optional[Callable[[], None]] = None
        # 条目内移动只影响绘制：请求重绘让分层渲染只更新浮层表面；
        # 请求布局会把整窗（含页面内容）标脏并逐帧全量重绘。
        self.controller.add_listener(owner.request_repaint)

    @property
    def value(self) -> NoticePose:
        progress = self.curved.value
        return NoticePose(*(tween.lerp(progress) for tween in self._tweens))

    def move_to(self, target: NoticePose, on_complete: Optional[Callable[[], None]] = None) -> None:
        if target == self.target:
            if on_complete is not None:
                self._on_complete = on_complete
                if not self.controller.is_running:
                    self._finish()
            return
        current = self.value
        self.target = target
        self._on_complete = on_complete
        window = self.owner.get_root_window() if self.owner._is_mounted else None
        if window is None:
            self._tweens = [Tween(value, value) for value in target]
            self._finish()
            return
        self._tweens = [Tween(start, end) for start, end in zip(current, target)]
        self.controller.reset()
        self.controller.forward()
        window.animation_manager.register(self.controller)

    def _finish(self) -> None:
        callback = self._on_complete
        self._on_complete = None
        if callback is not None:
            callback()

    def dispose(self) -> None:
        self._on_complete = None
        self.controller.stop()
        self.controller.remove_listener(self.owner.request_repaint)
        self.curved.dispose()
        window = self.owner.get_root_window()
        if window is not None:
            window.animation_manager.unregister(self.controller)
