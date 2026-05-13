"""测试 AnimationManager 动画管理器"""

import pytest
from unittest.mock import MagicMock, Mock
from tiny_gui.core.animation import AnimationManager, AnimationFrame, Animatable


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


class _MockTimerManager:
    """模拟定时器管理器"""

    def __init__(self):
        self.timers = {}
        self.next_id = 1

    def set_timer(self, callback, delay_ms):
        tid = self.next_id
        self.next_id += 1
        self.timers[tid] = {'callback': callback, 'delay': delay_ms}
        return tid

    def kill_timer(self, timer_id):
        if timer_id in self.timers:
            del self.timers[timer_id]

    def fire_all(self):
        for tid, info in list(self.timers.items()):
            info['callback']()


class _MockWindow:
    """模拟窗口"""

    def __init__(self):
        self.timer_manager = _MockTimerManager()
        self._last_frame_render_time = 0
        self.perf_stats = MagicMock()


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
        assert am._timer_id is not None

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

    def test_register_pending(self):
        am = AnimationManager()
        anim = _MockAnimatable("test")
        am.register_pending(anim)
        assert anim in am._animatables

    def test_register_pending_with_window_starts(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        anim = _MockAnimatable("test")
        am.register_pending(anim)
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
        assert am._timer_id is None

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
        anim = _MockAnimatable("test")
        am.register(anim)
        am._last_frame_time = 100.0
        am._process_frame()
        assert anim.frame_count == 1
        assert anim.last_frame is not None
        assert anim.last_frame.delta_time >= 0

    def test_process_frame_skips_inactive(self):
        am = AnimationManager()
        anim = _MockAnimatable("test", active=False)
        am.register(anim)
        am._last_frame_time = 100.0
        am._process_frame()
        assert anim.frame_count == 0

    def test_process_frame_cleans_inactive(self):
        am = AnimationManager()
        a1 = _MockAnimatable("a1", active=True)
        a2 = _MockAnimatable("a2", active=False)
        am.register(a1)
        am.register(a2)
        assert len(am._animatables) == 2
        am._last_frame_time = 100.0
        am._process_frame()
        assert len(am._animatables) == 1
        assert a1 in am._animatables

    def test_process_frame_skip_on_high_render_time(self):
        am = AnimationManager()
        window = _MockWindow()
        window._last_frame_render_time = 20.0
        am.set_window(window)
        anim = _MockAnimatable("test")
        am.register(anim)
        am._last_frame_time = 100.0
        am._process_frame()
        assert anim.frame_count == 1
        assert anim.last_frame is not None
        assert anim.last_frame.delta_time <= am._max_delta_per_frame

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
        timer_id_before = am._timer_id
        am.start()
        assert am._timer_id == timer_id_before

    def test_start_without_window(self):
        am = AnimationManager()
        am.start()
        assert am._is_running is False

    def test_frame_callback_stops_when_animatables_empty(self):
        am = AnimationManager()
        window = _MockWindow()
        am.set_window(window)
        anim = _MockAnimatable("test")
        am.register(anim)
        assert am._is_running is True
        am._animatables.clear()
        assert len(am._animatables) == 0
        window.timer_manager.fire_all()
        assert am._is_running is False

    def test_many_animatables(self):
        am = AnimationManager()
        anims = [_MockAnimatable(f"a{i}", active=True) for i in range(100)]
        for a in anims:
            am.register(a)
        assert len(am._animatables) == 100
        am._last_frame_time = 100.0
        am._process_frame()
        for a in anims:
            assert a.frame_count == 1
