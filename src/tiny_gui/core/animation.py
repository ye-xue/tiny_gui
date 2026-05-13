"""
动画管理器 - 统一管理窗口内所有组件的动画
与渲染帧同步，由渲染循环驱动（而非独立 Timer）
每个窗口有独立的 AnimationManager 实例
"""

import time
import logging
from typing import List, Optional

logger = logging.getLogger('tiny_gui')


class AnimationFrame:
    """动画帧数据"""
    def __init__(self, timestamp: float, delta_time: float):
        self.timestamp = timestamp
        self.delta_time = delta_time


class Animatable:
    """可动画对象接口"""

    def on_animation_frame(self, frame: AnimationFrame):
        """在每一帧被调用，更新动画状态"""
        pass

    def is_animation_active(self) -> bool:
        """检查动画是否活跃"""
        return False


class AnimationManager:
    """
    窗口级动画管理器

    由渲染循环驱动：Window._on_paint() 在渲染前调用 _process_frame(delta)。
    不再使用独立 Timer，动画帧与渲染帧天然同步。

    特性：
    - 与渲染帧同步，零额外线程开销
    - Delta 钳制防止大跳跃（窗口拖拽/挂起恢复）
    - 统一管理窗口内所有类型的动画
    - 自动清理已完成的动画
    - 窗口关闭时自动停止
    """

    _MAX_DELTA = 1.0 / 15  # 单帧最大 delta（~67ms），防止挂起恢复后的大跳跃

    def __init__(self, window=None):
        self._window = window
        self._animatables: List[Animatable] = []
        self._target_fps = 60
        self._frame_interval = 1.0 / self._target_fps
        self._last_frame_time = 0.0
        self._is_running = False
        self._processing = False  # 防重入

    def set_window(self, window):
        self._window = window

    def register(self, animatable: Animatable):
        """
        注册一个可动画对象

        Args:
            animatable: 实现了 Animatable 接口的对象
        """
        if animatable not in self._animatables:
            self._animatables.append(animatable)
            if self._window:
                self._ensure_running()

    def unregister(self, animatable: Animatable):
        """
        注销一个可动画对象
        """
        if animatable in self._animatables:
            self._animatables.remove(animatable)
            if not self._animatables and self._is_running:
                self.stop()

    def _ensure_running(self):
        if not self._is_running:
            self.start()

    def start(self):
        """启动动画循环（触发首帧渲染）"""
        if self._is_running:
            return

        if not self._window:
            return

        self._is_running = True
        self._last_frame_time = time.perf_counter()

        if hasattr(self._window, 'request_repaint'):
            self._window.request_repaint()

    def stop(self):
        """停止动画循环"""
        self._is_running = False

    def cleanup(self):
        """清理所有动画（窗口关闭时调用）"""
        self.stop()
        self._animatables.clear()

    def _process_frame(self, delta_time: float) -> bool:
        """
        处理一帧动画（由渲染循环调用）

        Args:
            delta_time: 距离上一帧的时间（秒），由渲染循环传入

        Returns:
            是否仍有活跃动画需要继续渲染
        """
        if not self._is_running:
            return False

        if self._processing:
            return self._is_running

        self._processing = True
        try:
            anim_start = time.perf_counter()

            applied_delta = min(delta_time, self._MAX_DELTA)

            frame = AnimationFrame(
                timestamp=time.perf_counter(),
                delta_time=applied_delta
            )

            active = [a for a in self._animatables if a.is_animation_active()]

            for animatable in active:
                try:
                    animatable.on_animation_frame(frame)
                except Exception as e:
                    logger.error("[AnimationManager] Error updating animation: %s", e)

            self._animatables = [a for a in self._animatables if a.is_animation_active()]

            anim_time = (time.perf_counter() - anim_start) * 1000
            if self._window and hasattr(self._window, 'perf_stats'):
                self._window.perf_stats.record_animation_frame(anim_time, len(active))

            if not self._animatables:
                self.stop()
                return False

            return True
        finally:
            self._processing = False

    def set_target_fps(self, fps: int):
        """
        设置目标帧率

        Args:
            fps: 目标帧率（建议 30-60）
        """
        if fps <= 0:
            raise ValueError("FPS must be positive")

        self._target_fps = fps
        self._frame_interval = 1.0 / fps

    def get_active_count(self) -> int:
        """获取当前活跃的动画数量"""
        return len([a for a in self._animatables if a.is_animation_active()])

    def has_active_animations(self) -> bool:
        """检查是否有活跃的动画"""
        return any(a.is_animation_active() for a in self._animatables)


# ==================== 缓动曲线 (Easing Curves) ====================


class Curve:
    """缓动曲线基类"""

    def transform(self, t: float) -> float:
        """
        将线性进度 0→1 转换为缓动后的进度

        Args:
            t: 线性进度，范围 [0, 1]

        Returns:
            缓动后的进度，范围 [0, 1]
        """
        return t


class LinearCurve(Curve):
    """线性曲线"""
    def transform(self, t: float) -> float:
        return t


class EaseInCurve(Curve):
    """缓入曲线（二次）"""
    def transform(self, t: float) -> float:
        return t * t


class EaseOutCurve(Curve):
    """缓出曲线（二次）"""
    def transform(self, t: float) -> float:
        return 1 - (1 - t) * (1 - t)


class EaseInOutCurve(Curve):
    """缓入缓出曲线（二次）"""
    def transform(self, t: float) -> float:
        if t < 0.5:
            return 2 * t * t
        return 1 - (-2 * t + 2) ** 2 / 2


class CubicBezierCurve(Curve):
    """
    三次贝塞尔曲线

    参数格式同 CSS cubic-bezier: (x1, y1, x2, y2)
    控制点范围 [0, 1]
    """

    def __init__(self, x1: float, y1: float, x2: float, y2: float):
        self._x1 = max(0, min(1, x1))
        self._y1 = y1
        self._x2 = max(0, min(1, x2))
        self._y2 = y2

    def transform(self, t: float) -> float:
        if t <= 0:
            return 0
        if t >= 1:
            return 1

        low, high = 0.0, 1.0
        for _ in range(20):
            mid = (low + high) / 2
            x = self._sample_curve_x(mid)
            if abs(x - t) < 0.00001:
                return self._sample_curve_y(mid)
            if x < t:
                low = mid
            else:
                high = mid

        return self._sample_curve_y((low + high) / 2)

    def _sample_curve_x(self, t: float) -> float:
        return ((1 - t) ** 3 * 0 +
                3 * (1 - t) ** 2 * t * self._x1 +
                3 * (1 - t) * t ** 2 * self._x2 +
                t ** 3 * 1)

    def _sample_curve_y(self, t: float) -> float:
        return ((1 - t) ** 3 * 0 +
                3 * (1 - t) ** 2 * t * self._y1 +
                3 * (1 - t) * t ** 2 * self._y2 +
                t ** 3 * 1)


# 常用缓动曲线预设
Curves = type('Curves', (), {
    'linear': LinearCurve(),
    'ease_in': EaseInCurve(),
    'ease_out': EaseOutCurve(),
    'ease_in_out': EaseInOutCurve(),
    'ease': CubicBezierCurve(0.25, 0.1, 0.25, 1.0),
    'ease_in_cubic': CubicBezierCurve(0.55, 0.055, 0.675, 0.19),
    'ease_out_cubic': CubicBezierCurve(0.215, 0.61, 0.355, 1.0),
    'ease_in_out_cubic': CubicBezierCurve(0.645, 0.045, 0.355, 1.0),
    'fast_out_slow_in': CubicBezierCurve(0.4, 0.0, 0.2, 1.0),
    'decelerate': CubicBezierCurve(0.0, 0.0, 0.2, 1.0),
    'accelerate': CubicBezierCurve(0.4, 0.0, 1.0, 1.0),
})


# ==================== 补间动画 (Tween) ====================


class Tween:
    """
    值补间动画

    在 begin 和 end 之间按进度 t 插值

    用法：
        tween = Tween(0, 100)
        value = tween.lerp(0.5)  # 50
    """

    def __init__(self, begin, end):
        self.begin = begin
        self.end = end

    def lerp(self, t: float):
        """
        线性插值

        Args:
            t: 进度，范围 [0, 1]

        Returns:
            插值结果
        """
        t = max(0, min(1, t))
        return self.begin + (self.end - self.begin) * t


class ColorTween(Tween):
    """颜色补间（RGB 分量分别插值）"""

    @staticmethod
    def _parse_color(c):
        if isinstance(c, str):
            c = c.lstrip('#')
            return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
        if isinstance(c, (list, tuple)) and len(c) == 3:
            return tuple(c)
        raise ValueError(f"Unsupported color format: {c}")

    def lerp(self, t: float):
        t = max(0, min(1, t))
        begin_rgb = self._parse_color(self.begin)
        end_rgb = self._parse_color(self.end)
        r = int(begin_rgb[0] + (end_rgb[0] - begin_rgb[0]) * t)
        g = int(begin_rgb[1] + (end_rgb[1] - begin_rgb[1]) * t)
        b = int(begin_rgb[2] + (end_rgb[2] - begin_rgb[2]) * t)
        return f"#{r:02x}{g:02x}{b:02x}"


# ==================== 动画控制器 (AnimationController) ====================


class AnimationController(Animatable):
    """
    动画控制器 — 驱动进度 0→1，支持 forward/reverse/repeat

    实现了 Animatable 接口，可直接注册到 AnimationManager。

    用法：
        controller = AnimationController(duration=0.3, curve=Curves.ease_out)
        controller.forward()

        # 在渲染循环中读取
        progress = controller.value  # 0.0 ~ 1.0
        animated_value = tween.lerp(progress)

    生命周期回调：
        - on_start: 动画开始时调用
        - on_end: 动画完成时调用
        - on_repeat: 动画重复时调用
    """

    def __init__(
        self,
        duration: float,
        curve: Curve = None,
        on_start=None,
        on_end=None,
        on_repeat=None,
    ):
        """
        Args:
            duration: 动画时长（秒）
            curve: 缓动曲线，默认线性
            on_start: 动画开始回调
            on_end: 动画完成回调
            on_repeat: 动画重复回调
        """
        self._duration = duration
        self._curve = curve or Curves.linear
        self._elapsed = 0.0
        self._direction = 1  # 1=forward, -1=reverse
        self._active = False
        self._repeat_count = 0
        self._max_repeats = 0  # 0=无限重复
        self._auto_reverse = False
        self._repeat_enabled = False
        self._completed = False

        self.on_start = on_start
        self.on_end = on_end
        self.on_repeat = on_repeat

    @property
    def value(self) -> float:
        """当前进度 [0, 1]，已应用缓动曲线"""
        raw = max(0, min(1, self._elapsed / self._duration)) if self._duration > 0 else 1.0
        return self._curve.transform(raw)

    @property
    def raw_value(self) -> float:
        """原始线性进度 [0, 1]（未应用缓动）"""
        return max(0, min(1, self._elapsed / self._duration)) if self._duration > 0 else 1.0

    @property
    def is_running(self) -> bool:
        return self._active

    @property
    def is_completed(self) -> bool:
        return self._completed

    @property
    def duration(self) -> float:
        return self._duration

    @duration.setter
    def duration(self, value: float):
        self._duration = max(0, value)

    def forward(self):
        """正向播放"""
        self._direction = 1
        self._elapsed = 0.0
        self._completed = False
        self._repeat_count = 0
        self._active = True
        if self.on_start:
            self.on_start()

    def reverse(self):
        """反向播放"""
        self._direction = -1
        self._elapsed = 0.0
        self._completed = False
        self._repeat_count = 0
        self._active = True
        if self.on_start:
            self.on_start()

    def repeat(self, times: int = 0, auto_reverse: bool = False):
        """
        设置重复播放

        Args:
            times: 重复次数，0=无限重复
            auto_reverse: 是否自动反向（来回播放）
        """
        self._repeat_enabled = True
        self._max_repeats = times
        self._auto_reverse = auto_reverse

    def stop(self):
        """停止动画"""
        self._active = False
        self._completed = True

    def reset(self):
        """重置到初始状态"""
        self._elapsed = 0.0
        self._active = False
        self._completed = False
        self._repeat_count = 0

    def is_animation_active(self) -> bool:
        return self._active

    def on_animation_frame(self, frame: AnimationFrame):
        if not self._active:
            return

        self._elapsed += frame.delta_time

        if self._elapsed >= self._duration:
            if self._repeat_enabled and (self._max_repeats == 0 or self._repeat_count < self._max_repeats):
                self._repeat_count += 1
                self._elapsed -= self._duration

                if self._auto_reverse:
                    self._direction *= -1

                if self.on_repeat:
                    self.on_repeat()
            else:
                self._elapsed = self._duration
                self._active = False
                self._completed = True
                if self.on_end:
                    self.on_end()


# ==================== 动画组 (Animation Group) ====================


class AnimationGroup(Animatable):
    """动画组基类"""

    def __init__(self, animations=None):
        self._animations = list(animations) if animations else []
        self._active = False
        self._completed = False

    def add(self, animatable: Animatable):
        self._animations.append(animatable)

    def remove(self, animatable: Animatable):
        if animatable in self._animations:
            self._animations.remove(animatable)

    @property
    def animations(self):
        return list(self._animations)

    def is_animation_active(self) -> bool:
        return self._active

    @property
    def is_completed(self) -> bool:
        return self._completed

    def stop(self):
        self._active = False
        self._completed = True
        for a in self._animations:
            if hasattr(a, 'stop'):
                a.stop()

    def reset(self):
        self._active = False
        self._completed = False
        for a in self._animations:
            if hasattr(a, 'reset'):
                a.reset()


class ParallelAnimationGroup(AnimationGroup):
    """
    并行动画组 — 所有动画同时播放

    用法：
        group = ParallelAnimationGroup([
            controller1,
            controller2,
        ])
        group.start()
    """

    def start(self):
        self._active = True
        self._completed = False
        for a in self._animations:
            if hasattr(a, 'forward'):
                a.forward()
            elif hasattr(a, 'start'):
                a.start()

    def on_animation_frame(self, frame: AnimationFrame):
        if not self._active:
            return

        all_done = True
        for a in self._animations:
            if a.is_animation_active():
                a.on_animation_frame(frame)
                if a.is_animation_active():
                    all_done = False

        if all_done:
            self._active = False
            self._completed = True


class SequentialAnimationGroup(AnimationGroup):
    """
    顺序动画组 — 动画依次播放

    用法：
        group = SequentialAnimationGroup([
            controller1,
            controller2,
        ])
        group.start()
    """

    def __init__(self, animations=None):
        super().__init__(animations)
        self._current_index = 0

    def start(self):
        self._current_index = 0
        self._active = True
        self._completed = False
        self._start_current()

    def _start_current(self):
        if self._current_index < len(self._animations):
            a = self._animations[self._current_index]
            if hasattr(a, 'forward'):
                a.forward()
            elif hasattr(a, 'start'):
                a.start()

    def on_animation_frame(self, frame: AnimationFrame):
        if not self._active:
            return

        if self._current_index >= len(self._animations):
            self._active = False
            self._completed = True
            return

        current = self._animations[self._current_index]
        if current.is_animation_active():
            current.on_animation_frame(frame)
            if not current.is_animation_active():
                self._current_index += 1
                if self._current_index >= len(self._animations):
                    self._active = False
                    self._completed = True
                else:
                    self._start_current()
        else:
            self._current_index += 1
            if self._current_index >= len(self._animations):
                self._active = False
                self._completed = True
            else:
                self._start_current()

    def reset(self):
        super().reset()
        self._current_index = 0