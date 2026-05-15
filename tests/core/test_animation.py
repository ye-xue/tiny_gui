"""测试 AnimationManager 动画管理器"""

import pytest
from unittest.mock import MagicMock
from tiny_gui.core.animation import (
    AnimationManager, AnimationFrame, Animatable,
    Curve, LinearCurve, EaseInCurve, EaseOutCurve, EaseInOutCurve,
    CubicBezierCurve, Curves,
    Tween, ColorTween,
    AnimationController, CurvedAnimation, Animation,
    AnimationGroup, ParallelAnimationGroup, SequentialAnimationGroup,
)


class _MockAnimatable(Animatable):
    """模拟动画对象"""

    def __init__(self, name="", active=True):
        self.name = name
        self._active = active
        self.frame_count = 0
        self.last_frame = None

    def on_animation_frame(self, frame):
        self.frame_count += 1
        self.last_frame = frame

    def is_animation_active(self):
        return self._active

    def set_active(self, active):
        self._active = active


class _MockWindow:
    """模拟窗口"""

    def __init__(self):
        self.perf_stats = MagicMock()
        self._repaint_count = 0

    def request_repaint(self):
        self._repaint_count += 1


class TestAnimationManager:

    def test_default_state(self):
        am = AnimationManager()
        assert am._is_running is False
        assert am._animatables == []
        assert am._target_fps == 60

    def test_set_window(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        assert am._window is window

    def test_register_animatable(self):
        am = AnimationManager()
        anim = _MockAnimatable("test")
        am.register(anim)
        assert anim in am._animatables
        assert len(am._animatables) == 1

    def test_register_duplicate(self):
        am = AnimationManager()
        anim = _MockAnimatable("test")
        am.register(anim)
        am.register(anim)
        assert len(am._animatables) == 1

    def test_register_multiple(self):
        am = AnimationManager()
        a1 = _MockAnimatable("a1")
        a2 = _MockAnimatable("a2")
        am.register(a1)
        am.register(a2)
        assert len(am._animatables) == 2

    def test_register_starts_animation(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        anim = _MockAnimatable("test")
        am.register(anim)
        assert am._is_running is True
        assert window._repaint_count == 1

    def test_unregister(self):
        am = AnimationManager()
        anim = _MockAnimatable("test")
        am.register(anim)
        am.unregister(anim)
        assert anim not in am._animatables

    def test_unregister_nonexistent(self):
        am = AnimationManager()
        anim = _MockAnimatable("test")
        am.unregister(anim)

    def test_unregister_stops_when_empty(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        anim = _MockAnimatable("test")
        am.register(anim)
        assert am._is_running is True
        am.unregister(anim)
        assert am._is_running is False

    def test_register_without_window_does_not_start(self):
        am = AnimationManager()
        anim = _MockAnimatable("test")
        am.register(anim)
        assert anim in am._animatables
        assert am._is_running is False

    def test_register_with_window_starts(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        anim = _MockAnimatable("test")
        am.register(anim)
        assert am._is_running is True

    def test_stop(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        anim = _MockAnimatable("test")
        am.register(anim)
        assert am._is_running is True
        am.stop()
        assert am._is_running is False

    def test_cleanup(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        a1 = _MockAnimatable("a1")
        a2 = _MockAnimatable("a2")
        am.register(a1)
        am.register(a2)
        assert len(am._animatables) == 2
        am.cleanup()
        assert len(am._animatables) == 0
        assert am._is_running is False

    def test_process_frame_updates_animatables(self):
        am = AnimationManager()
        am._is_running = True
        anim = _MockAnimatable("test")
        am.register(anim)
        am._process_frame(0.016)
        assert anim.frame_count == 1
        assert anim.last_frame is not None
        assert anim.last_frame.delta_time == 0.016

    def test_process_frame_skips_inactive(self):
        am = AnimationManager()
        am._is_running = True
        anim = _MockAnimatable("test", active=False)
        am.register(anim)
        am._process_frame(0.016)
        assert anim.frame_count == 0

    def test_process_frame_cleans_inactive(self):
        am = AnimationManager()
        am._is_running = True
        a1 = _MockAnimatable("a1", active=True)
        a2 = _MockAnimatable("a2", active=False)
        am.register(a1)
        am.register(a2)
        assert len(am._animatables) == 2
        am._process_frame(0.016)
        assert len(am._animatables) == 1
        assert a1 in am._animatables

    def test_process_frame_clamps_large_delta(self):
        am = AnimationManager()
        am._is_running = True
        anim = _MockAnimatable("test")
        am.register(anim)
        am._process_frame(10.0)
        assert anim.frame_count == 1
        assert anim.last_frame.delta_time == am._MAX_DELTA

    def test_process_frame_stops_when_no_animatables(self):
        am = AnimationManager()
        am._is_running = True
        anim = _MockAnimatable("test", active=False)
        am.register(anim)
        am._process_frame(0.016)
        assert am._is_running is False

    def test_process_frame_guards_against_reentry(self):
        am = AnimationManager()
        am._is_running = True

        call_count = [0]

        class ReentrantAnimatable(Animatable):
            def is_animation_active(self):
                return True

            def on_animation_frame(self, frame):
                call_count[0] += 1
                if call_count[0] == 1:
                    am._process_frame(0.016)

        am.register(ReentrantAnimatable())
        am._process_frame(0.016)
        assert call_count[0] == 1

    def test_get_active_count(self):
        am = AnimationManager()
        a1 = _MockAnimatable("a1", active=True)
        a2 = _MockAnimatable("a2", active=False)
        a3 = _MockAnimatable("a3", active=True)
        am.register(a1)
        am.register(a2)
        am.register(a3)
        assert am.get_active_count() == 2

    def test_has_active_animations_true(self):
        am = AnimationManager()
        anim = _MockAnimatable("test", active=True)
        am.register(anim)
        assert am.has_active_animations() is True

    def test_has_active_animations_false(self):
        am = AnimationManager()
        anim = _MockAnimatable("test", active=False)
        am.register(anim)
        assert am.has_active_animations() is False

    def test_has_active_animations_empty(self):
        am = AnimationManager()
        assert am.has_active_animations() is False

    def test_set_target_fps(self):
        am = AnimationManager()
        am.set_target_fps(30)
        assert am._target_fps == 30
        assert am._frame_interval == 1.0 / 30.0

    def test_set_target_fps_zero(self):
        am = AnimationManager()
        with pytest.raises(ValueError):
            am.set_target_fps(0)

    def test_set_target_fps_negative(self):
        am = AnimationManager()
        with pytest.raises(ValueError):
            am.set_target_fps(-10)

    def test_animation_frame_creation(self):
        import time
        ts = time.time()
        frame = AnimationFrame(timestamp=ts, delta_time=0.016)
        assert frame.timestamp == ts
        assert frame.delta_time == 0.016

    def test_start_when_already_running(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        anim = _MockAnimatable("test")
        am.register(anim)
        repaint_before = window._repaint_count
        am.start()
        assert window._repaint_count == repaint_before

    def test_start_without_window(self):
        am = AnimationManager()
        am.start()
        assert am._is_running is False

    def test_many_animatables(self):
        am = AnimationManager()
        am._is_running = True
        anims = [_MockAnimatable(f"a{i}", active=True) for i in range(100)]
        for a in anims:
            am.register(a)
        assert len(am._animatables) == 100
        am._process_frame(0.016)
        for a in anims:
            assert a.frame_count == 1

    def test_register_without_window_does_not_start(self):
        am = AnimationManager()
        anim = _MockAnimatable("test")
        am.register(anim)
        assert am._is_running is False
        assert anim in am._animatables

    def test_start_triggers_repaint(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        am.start()
        assert window._repaint_count == 1
        assert am._is_running is True


# ==================== 缓动曲线测试 ====================


class TestCurve:
    """测试缓动曲线"""

    def test_linear_curve(self):
        c = LinearCurve()
        assert c.transform(0) == 0
        assert c.transform(0.5) == 0.5
        assert c.transform(1) == 1

    def test_ease_in_curve(self):
        c = EaseInCurve()
        assert c.transform(0) == 0
        assert c.transform(0.5) == 0.25
        assert c.transform(1) == 1

    def test_ease_out_curve(self):
        c = EaseOutCurve()
        assert c.transform(0) == 0
        assert c.transform(0.5) == 0.75
        assert c.transform(1) == 1

    def test_ease_in_out_curve(self):
        c = EaseInOutCurve()
        assert c.transform(0) == 0
        assert c.transform(0.5) == 0.5
        assert c.transform(1) == 1
        assert c.transform(0.25) < 0.25

    def test_cubic_bezier_curve(self):
        c = CubicBezierCurve(0.25, 0.1, 0.25, 1.0)
        assert c.transform(0) == 0
        assert c.transform(1) == 1
        assert 0 < c.transform(0.5) < 1

    def test_cubic_bezier_clamps_x(self):
        c = CubicBezierCurve(2.0, 0.5, -1.0, 0.5)
        assert c._x1 == 1.0
        assert c._x2 == 0.0

    def test_curves_presets(self):
        for name in ['linear', 'ease_in', 'ease_out', 'ease_in_out',
                      'ease', 'ease_in_cubic', 'ease_out_cubic',
                      'ease_in_out_cubic', 'fast_out_slow_in',
                      'decelerate', 'accelerate']:
            curve = getattr(Curves, name)
            assert isinstance(curve, Curve)
            assert curve.transform(0) == 0
            assert curve.transform(1) == 1


# ==================== 补间动画测试 ====================


class TestTween:
    """测试补间动画"""

    def test_tween_lerp_start(self):
        t = Tween(0, 100)
        assert t.lerp(0) == 0

    def test_tween_lerp_end(self):
        t = Tween(0, 100)
        assert t.lerp(1) == 100

    def test_tween_lerp_mid(self):
        t = Tween(0, 100)
        assert t.lerp(0.5) == 50

    def test_tween_lerp_clamped(self):
        t = Tween(0, 100)
        assert t.lerp(-0.5) == 0
        assert t.lerp(1.5) == 100

    def test_tween_float(self):
        t = Tween(1.0, 2.0)
        assert t.lerp(0.5) == 1.5

    def test_color_tween(self):
        t = ColorTween("#000000", "#ffffff")
        assert t.lerp(0) == "#000000"
        assert t.lerp(1) == "#ffffff"
        mid = t.lerp(0.5)
        assert mid == "#7f7f7f"

    def test_color_tween_tuple(self):
        t = ColorTween((0, 0, 0), (255, 255, 255))
        assert t.lerp(0.5) == "#7f7f7f"


# ==================== 动画控制器测试 ====================


class TestAnimationController:
    """测试动画控制器"""

    def test_default_state(self):
        ctrl = AnimationController(duration=1.0)
        assert ctrl.value == 0
        assert ctrl.is_running is False
        assert ctrl.is_completed is False

    def test_forward_starts_animation(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.forward()
        assert ctrl.is_running is True
        assert ctrl.is_completed is False

    def test_forward_preserves_current_value(self):
        ctrl = AnimationController(duration=1.0)
        ctrl._elapsed = 0.5
        ctrl.forward()
        assert ctrl.value == pytest.approx(0.5)

    def test_forward_from_start(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.forward()
        assert ctrl._elapsed == 0
        assert ctrl.value == 0.0

    def test_reverse_starts_animation(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.reverse()
        assert ctrl.is_running is True

    def test_reverse_value_decreases(self):
        ctrl = AnimationController(duration=1.0)
        ctrl._elapsed = ctrl._duration
        ctrl.reverse()
        assert ctrl.value == pytest.approx(1.0)
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert ctrl.value == pytest.approx(0.5)

    def test_reverse_value_reaches_zero(self):
        ctrl = AnimationController(duration=1.0)
        ctrl._elapsed = ctrl._duration
        ctrl.reverse()
        frame = AnimationFrame(timestamp=0, delta_time=1.0)
        ctrl.on_animation_frame(frame)
        assert ctrl.value == pytest.approx(0.0)
        assert ctrl.is_completed is True
        assert ctrl.is_running is False

    def test_mid_animation_direction_change(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.3)
        ctrl.on_animation_frame(frame)
        assert ctrl.value == pytest.approx(0.3)
        ctrl.reverse()
        assert ctrl.value == pytest.approx(0.3)
        frame2 = AnimationFrame(timestamp=0, delta_time=0.2)
        ctrl.on_animation_frame(frame2)
        assert ctrl.value == pytest.approx(0.1)

    def test_auto_reverse_produces_oscillating_values(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.repeat(times=0, auto_reverse=True)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=1.0)
        ctrl.on_animation_frame(frame)
        assert ctrl._direction == -1
        assert ctrl.value == pytest.approx(1.0)
        ctrl.on_animation_frame(frame)
        assert ctrl._direction == 1
        assert ctrl.value == pytest.approx(0.0)

    def test_value_increases_with_frame(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert ctrl.value == 0.5

    def test_value_reaches_one(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=1.0)
        ctrl.on_animation_frame(frame)
        assert ctrl.value == 1.0
        assert ctrl.is_completed is True
        assert ctrl.is_running is False

    def test_value_with_curve(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, EaseInCurve())
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert curved.value == 0.25

    def test_stop(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.forward()
        ctrl.stop()
        assert ctrl.is_running is False
        assert ctrl.is_completed is True

    def test_reset(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        ctrl.reset()
        assert ctrl._elapsed == 0
        assert ctrl.is_running is False
        assert ctrl.is_completed is False

    def test_repeat_infinite(self):
        ctrl = AnimationController(duration=0.5)
        ctrl.repeat(times=0)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.6)
        ctrl.on_animation_frame(frame)
        assert ctrl.is_running is True
        assert ctrl._elapsed == pytest.approx(0.1)

    def test_repeat_finite(self):
        ctrl = AnimationController(duration=0.5)
        ctrl.repeat(times=2)
        ctrl.forward()
        for _ in range(3):
            frame = AnimationFrame(timestamp=0, delta_time=0.5)
            ctrl.on_animation_frame(frame)
        assert ctrl.is_completed is True

    def test_repeat_auto_reverse(self):
        ctrl = AnimationController(duration=0.5)
        ctrl.repeat(times=0, auto_reverse=True)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert ctrl._direction == -1

    def test_duration_setter(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.duration = 2.0
        assert ctrl.duration == 2.0

    def test_duration_setter_clamps_zero(self):
        ctrl = AnimationController(duration=1.0)
        ctrl.duration = -1.0
        assert ctrl.duration == 0

    def test_lifecycle_on_start(self):
        started = []
        ctrl = AnimationController(duration=1.0, on_start=lambda: started.append(True))
        ctrl.forward()
        assert len(started) == 1

    def test_lifecycle_on_end(self):
        ended = []
        ctrl = AnimationController(duration=0.5, on_end=lambda: ended.append(True))
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert len(ended) == 1

    def test_lifecycle_on_repeat(self):
        repeated = []
        ctrl = AnimationController(duration=0.5, on_repeat=lambda: repeated.append(True))
        ctrl.repeat(times=0)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert len(repeated) == 1

    def test_is_animation_active(self):
        ctrl = AnimationController(duration=1.0)
        assert ctrl.is_animation_active() is False
        ctrl.forward()
        assert ctrl.is_animation_active() is True

    def test_inactive_skips_frame(self):
        ctrl = AnimationController(duration=1.0)
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert ctrl._elapsed == 0


# ==================== 动画组测试 ====================


class TestAnimationGroup:
    """测试动画组"""

    def test_parallel_group_starts_all(self):
        c1 = AnimationController(duration=1.0)
        c2 = AnimationController(duration=1.0)
        group = ParallelAnimationGroup([c1, c2])
        group.start()
        assert c1.is_running is True
        assert c2.is_running is True

    def test_parallel_group_completes_when_all_done(self):
        c1 = AnimationController(duration=0.5)
        c2 = AnimationController(duration=0.5)
        group = ParallelAnimationGroup([c1, c2])
        group.start()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        group.on_animation_frame(frame)
        assert group.is_completed is True

    def test_parallel_group_not_done_when_one_active(self):
        c1 = AnimationController(duration=1.0)
        c2 = AnimationController(duration=0.5)
        group = ParallelAnimationGroup([c1, c2])
        group.start()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        group.on_animation_frame(frame)
        assert group.is_completed is False

    def test_sequential_group_plays_in_order(self):
        c1 = AnimationController(duration=0.5)
        c2 = AnimationController(duration=0.5)
        group = SequentialAnimationGroup([c1, c2])
        group.start()
        assert c1.is_running is True
        assert c2.is_running is False

    def test_sequential_group_advances(self):
        c1 = AnimationController(duration=0.5)
        c2 = AnimationController(duration=0.5)
        group = SequentialAnimationGroup([c1, c2])
        group.start()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        group.on_animation_frame(frame)
        assert c1.is_running is False
        assert c2.is_running is True

    def test_sequential_group_completes(self):
        c1 = AnimationController(duration=0.5)
        c2 = AnimationController(duration=0.5)
        group = SequentialAnimationGroup([c1, c2])
        group.start()
        for _ in range(2):
            frame = AnimationFrame(timestamp=0, delta_time=0.5)
            group.on_animation_frame(frame)
        assert group.is_completed is True

    def test_group_stop(self):
        c1 = AnimationController(duration=1.0)
        c2 = AnimationController(duration=1.0)
        group = ParallelAnimationGroup([c1, c2])
        group.start()
        group.stop()
        assert group.is_completed is True
        assert c1.is_completed is True
        assert c2.is_completed is True

    def test_group_reset(self):
        c1 = AnimationController(duration=1.0)
        group = SequentialAnimationGroup([c1])
        group.start()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        group.on_animation_frame(frame)
        group.reset()
        assert group.is_completed is False
        assert group._current_index == 0

    def test_group_add_remove(self):
        c1 = AnimationController(duration=1.0)
        c2 = AnimationController(duration=1.0)
        group = ParallelAnimationGroup([c1])
        group.add(c2)
        assert len(group.animations) == 2
        group.remove(c1)
        assert len(group.animations) == 1

    def test_group_is_animation_active(self):
        group = ParallelAnimationGroup([])
        assert group.is_animation_active() is False
        group.start()
        assert group.is_animation_active() is True


# ==================== CurvedAnimation 测试 ====================


class TestCurvedAnimation:

    def test_curved_animation_value(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, EaseInCurve())
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert curved.value == 0.25

    def test_curved_animation_listener(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, LinearCurve())
        called = []
        curved.add_listener(lambda: called.append(True))
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.1)
        ctrl.on_animation_frame(frame)
        assert len(called) >= 1

    def test_curved_animation_remove_listener(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, LinearCurve())
        called = []
        cb = lambda: called.append(True)
        curved.add_listener(cb)
        curved.remove_listener(cb)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.1)
        ctrl.on_animation_frame(frame)
        assert len(called) == 0

    def test_curved_animation_caches_value(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, EaseInCurve())
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        v1 = curved.value
        v2 = curved.value
        assert v1 == v2


# ==================== Animation<T> 测试 ====================


class TestAnimation:

    def test_animation_value(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, LinearCurve())
        anim = Tween(0.0, 100.0).animate(curved)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert anim.value == 50.0

    def test_animation_value_with_curve(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, EaseInCurve())
        anim = Tween(0.0, 100.0).animate(curved)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert anim.value == 25.0

    def test_animation_listener(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, LinearCurve())
        anim = Tween(0.0, 100.0).animate(curved)
        called = []
        anim.add_listener(lambda: called.append(True))
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.1)
        ctrl.on_animation_frame(frame)
        assert len(called) >= 1

    def test_animation_remove_listener(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, LinearCurve())
        anim = Tween(0.0, 100.0).animate(curved)
        called = []
        cb = lambda: called.append(True)
        anim.add_listener(cb)
        anim.remove_listener(cb)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.1)
        ctrl.on_animation_frame(frame)
        assert len(called) == 0

    def test_animation_caches_value(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, LinearCurve())
        anim = Tween(0.0, 100.0).animate(curved)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        v1 = anim.value
        v2 = anim.value
        assert v1 == v2

    def test_tween_animate_returns_animation(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, LinearCurve())
        anim = Tween(0.0, 100.0).animate(curved)
        assert isinstance(anim, Animation)

    def test_color_tween_animate(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, LinearCurve())
        anim = ColorTween("#000000", "#ffffff").animate(curved)
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.5)
        ctrl.on_animation_frame(frame)
        assert anim.value == "#7f7f7f"