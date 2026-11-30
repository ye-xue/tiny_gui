"""动效策略 / motion token 消费 / 状态过渡基元（审计批次 0）。"""

from unittest.mock import MagicMock

import pytest

from tiny_gui.core.animation import AnimationFrame, Curves
from tiny_gui.core.graphics import Color
from tiny_gui.platform import hints
from tiny_gui.theme import SeedTokens, Theme, theme_manager
from tiny_gui.ui import Text
from tiny_gui.ui.motion import (
    MotionTier,
    MotionValue,
    lerp_color,
    motion_curve,
    motion_duration,
    motion_tier,
    refresh_system_motion_preference,
    reset_motion_state,
    resolve_curve,
    set_motion_tier,
    should_animate,
    should_register_animations,
)


class _MockRoot:
    _is_window = True

    def __init__(self):
        self.animation_manager = MagicMock()
        self._repaint_count = 0

    def request_repaint(self):
        self._repaint_count += 1

    def __bool__(self):
        return True


@pytest.fixture(autouse=True)
def _clean_motion_state():
    """每个用例前后恢复动效策略与环境变量，避免全局状态泄漏。"""
    previous_theme = theme_manager.current_theme.name
    reset_motion_state()
    hints.reset_hints()
    yield
    reset_motion_state()
    hints.reset_hints()
    theme_manager.set_theme(previous_theme)


class TestMotionTier:
    def test_default_full(self):
        assert motion_tier() is MotionTier.FULL
        assert should_animate() is True
        assert should_register_animations() is True

    def test_programmatic_override(self):
        set_motion_tier("off")
        assert motion_tier() is MotionTier.OFF
        assert should_animate() is False
        assert should_register_animations() is False

    def test_override_coerce_enum_and_case(self):
        set_motion_tier(MotionTier.REDUCED)
        assert motion_tier() is MotionTier.REDUCED
        set_motion_tier("OFF")
        assert motion_tier() is MotionTier.OFF

    def test_clear_override(self):
        set_motion_tier("off")
        set_motion_tier(None)
        assert motion_tier() is MotionTier.FULL

    def test_invalid_override_raises(self):
        with pytest.raises(ValueError):
            set_motion_tier("sometimes")

    def test_env_hint(self):
        hints.set_hint(hints.MOTION, "REDUCED")
        assert motion_tier() is MotionTier.REDUCED
        assert should_animate() is False

    def test_invalid_env_hint_raises(self):
        hints.set_hint(hints.MOTION, "fast")
        with pytest.raises(ValueError):
            motion_tier()

    def test_programmatic_beats_env(self):
        hints.set_hint(hints.MOTION, "off")
        set_motion_tier("full")
        assert motion_tier() is MotionTier.FULL

    def test_env_beats_theme(self):
        theme_manager.register(Theme(SeedTokens(name="audit-motion-false", motion=False)))
        theme_manager.set_theme("audit-motion-false")
        hints.set_hint(hints.MOTION, "full")
        assert motion_tier() is MotionTier.FULL

    def test_theme_motion_false_reduces(self):
        theme_manager.register(Theme(SeedTokens(name="audit-motion-false", motion=False)))
        theme_manager.set_theme("audit-motion-false")
        assert motion_tier() is MotionTier.REDUCED

    def test_theme_motion_true_forces_full(self):
        theme_manager.register(Theme(SeedTokens(name="audit-motion-true", motion=True)))
        theme_manager.set_theme("audit-motion-true")
        reset_motion_state()
        assert motion_tier() is MotionTier.FULL

    def test_system_reduced_motion(self):
        from tiny_gui.platform.headless import HeadlessSystem

        system = HeadlessSystem()
        system.theme.set_reduced_motion(True)
        system.install_as_global_singleton()
        try:
            assert refresh_system_motion_preference() is True
            assert motion_tier() is MotionTier.REDUCED
        finally:
            reset_motion_state()

    def test_theme_beats_system(self):
        from tiny_gui.platform.headless import HeadlessSystem

        system = HeadlessSystem()
        system.theme.set_reduced_motion(True)
        system.install_as_global_singleton()
        refresh_system_motion_preference()
        theme_manager.register(Theme(SeedTokens(name="audit-motion-true2", motion=True)))
        theme_manager.set_theme("audit-motion-true2")
        reset_motion_state()
        # 重新安装系统缓存；主题显式为 True 时优先
        refresh_system_motion_preference()
        assert motion_tier() is MotionTier.FULL


class TestMotionTokens:
    def test_duration_tokens(self):
        assert motion_duration("fast") == pytest.approx(0.1)
        assert motion_duration("base") == pytest.approx(0.2)
        assert motion_duration("slow") == pytest.approx(0.3)
        assert motion_duration("slower") == pytest.approx(0.4)
        assert motion_duration(None) == pytest.approx(0.2)

    def test_duration_explicit_seconds(self):
        assert motion_duration(0.45) == pytest.approx(0.45)

    def test_duration_unknown_token_raises(self):
        with pytest.raises(ValueError):
            motion_duration("medium")

    def test_duration_zero_when_motion_off(self):
        set_motion_tier("reduced")
        assert motion_duration("base") == 0.0
        set_motion_tier("off")
        assert motion_duration("slow") == 0.0

    def test_duration_reads_theme_dynamically(self):
        """主题切换后新动画使用新时长（不得在构造器快照）。"""
        theme_manager.register(
            Theme(SeedTokens(name="audit-motion-duration", motion=True, overrides={"duration_base": 0.65}))
        )
        theme_manager.set_theme("audit-motion-duration")
        assert motion_duration("base") == pytest.approx(0.65)

    def test_curves_from_theme_tokens(self):
        for name in ("default", "enter", "leave"):
            curve = motion_curve(name)
            assert curve.transform(0.0) == 0.0
            assert curve.transform(1.0) == 1.0

    def test_curve_unknown_token_raises(self):
        with pytest.raises(ValueError):
            motion_curve("bounce")

    def test_resolve_curve_accepts_antd_names(self):
        assert resolve_curve("ease_out_circ") is Curves.ease_out_circ
        assert resolve_curve("ease-in-back") is Curves.ease_in_back
        assert resolve_curve(Curves.ease_out_quint) is Curves.ease_out_quint
        assert resolve_curve(None) is motion_curve("default")

    def test_lerp_color(self):
        a = Color(0, 0, 0)
        b = Color(255, 100, 50)
        mid = lerp_color(a, b, 0.5)
        assert (mid.r, mid.g, mid.b) == (127, 50, 25)
        assert lerp_color(a, b, -1) == a
        assert lerp_color(a, b, 2) == b


class TestRuntimeSwitch:
    def test_switch_off_finishes_active_controllers(self):
        """运行时切到 off/reduced：活跃动画立即终值落位 + 触发 on_end。"""
        from tiny_gui.core import set_current_app
        from tiny_gui.core.animation import AnimationController, AnimationManager

        class _FakeWindow:
            def __init__(self):
                self.animation_manager = AnimationManager()

        class _FakeApp:
            def __init__(self, windows):
                self._windows = list(windows)

            @property
            def windows(self):
                return tuple(self._windows)

        manager = AnimationManager()
        ended = []
        ctrl = AnimationController(0.2, on_end=lambda: ended.append("end"))
        ctrl.forward()
        manager.register(ctrl)
        assert manager.has_active_animations() is True

        app = _FakeApp([_FakeWindow()])
        app.windows[0].animation_manager = manager
        set_current_app(app)
        try:
            set_motion_tier("off")
        finally:
            set_current_app(None)

        assert ended == ["end"]
        assert ctrl.value == 1.0
        assert manager._animatables == []
        assert manager.has_active_animations() is False

    def test_switch_back_full_does_not_replay(self):
        set_motion_tier("off")
        set_motion_tier("full")
        assert motion_tier() is MotionTier.FULL


class TestMotionValue:
    def test_initial_and_snap(self):
        owner = Text("x")
        mv = MotionValue(owner, initial=0.0)
        assert mv.value == 0.0
        mv.snap_to(1.0)
        assert mv.value == 1.0
        assert mv.is_animating is False

    def test_unmounted_owner_jumps_to_target(self):
        owner = Text("x")
        mv = MotionValue(owner)
        mv.set_target(1.0)
        assert mv.value == 1.0
        assert mv.is_animating is False

    def test_animates_and_finishes(self):
        root = _MockRoot()
        owner = Text("x")
        owner.parent = root
        mv = MotionValue(owner, duration="base", curve="ease_in_out")
        mv.set_target(1.0)
        assert mv.is_animating is True
        root.animation_manager.register.assert_called_with(mv._ctrl)
        assert mv.value == pytest.approx(0.0)

        mv._ctrl.on_animation_frame(AnimationFrame(timestamp=0.0, delta_time=0.1))
        assert 0.0 < mv.value < 1.0

        mv._ctrl.on_animation_frame(AnimationFrame(timestamp=0.1, delta_time=0.2))
        assert mv.value == pytest.approx(1.0)
        assert mv.is_animating is False

    def test_interruptible_from_current_value(self):
        root = _MockRoot()
        owner = Text("x")
        owner.parent = root
        mv = MotionValue(owner)
        mv.set_target(1.0)
        mv._ctrl.on_animation_frame(AnimationFrame(timestamp=0.0, delta_time=0.12))
        mid = mv.value
        assert 0.5 < mid < 1.0
        mv.set_target(0.0)
        mv._ctrl.on_animation_frame(AnimationFrame(timestamp=0.0, delta_time=0.001))
        # 反向从当前值续播：不跳回 1
        assert mv.value <= mid
        assert mv.value > 0.5

    def test_motion_off_jumps(self):
        root = _MockRoot()
        owner = Text("x")
        owner.parent = root
        set_motion_tier("off")
        mv = MotionValue(owner)
        mv.set_target(1.0)
        assert mv.value == 1.0
        root.animation_manager.register.assert_not_called()

    def test_zero_duration_jumps(self):
        root = _MockRoot()
        owner = Text("x")
        owner.parent = root
        mv = MotionValue(owner, duration=0.0)
        mv.set_target(1.0)
        assert mv.value == 1.0
        root.animation_manager.register.assert_not_called()

    def test_dispose_unregisters(self):
        root = _MockRoot()
        owner = Text("x")
        owner.parent = root
        mv = MotionValue(owner)
        mv.set_target(1.0)
        mv.dispose()
        assert mv.is_animating is False
        root.animation_manager.unregister.assert_called_with(mv._ctrl)
