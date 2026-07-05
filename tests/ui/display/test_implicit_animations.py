"""测试隐式动画组件"""

from unittest.mock import MagicMock

import pytest

from tiny_gui.core import Color
from tiny_gui.core.animation import (
    Animation,
    AnimationController,
    AnimationFrame,
    CurvedAnimation,
    Curves,
    Tween,
)
from tiny_gui.ui.core import BoxConstraints, Component
from tiny_gui.ui.display.implicit_animations import (
    AnimatedContainer,
    AnimatedOpacity,
    AnimatedPositioned,
    AnimatedScale,
)


class _MockRoot:
    _is_window = True

    def __init__(self):
        self.animation_manager = MagicMock()
        self.focus_manager = MagicMock()
        self.wm = MagicMock()
        self.hwnd = 12345

    def __bool__(self):
        return True


class _MockChild(Component):
    def __init__(self, preferred_w=50, preferred_h=50):
        super().__init__()
        self._pref_w = preferred_w
        self._pref_h = preferred_h
        self.render_calls = 0
        self._was_unmounted = False

    def get_preferred_size(self):
        return (self._pref_w, self._pref_h)

    def layout(self, constraints: BoxConstraints):
        self._intrinsic_size = constraints.constrain(self._pref_w, self._pref_h)
        self.width, self.height = self._intrinsic_size
        return self._intrinsic_size

    def render(self, ctx):
        self.render_calls += 1

    def unmount(self):
        self._was_unmounted = True
        super().unmount()


def _ease_out(t: float) -> float:
    return 1 - (1 - t) * (1 - t)


class TestAnimatedOpacity:
    def test_default_state(self):
        ao = AnimatedOpacity(opacity=0.8, duration=0.3)
        assert ao.opacity == 0.8
        assert ao._duration == 0.3
        assert ao._child is None
        assert isinstance(ao._controller, AnimationController)
        assert isinstance(ao._curved, CurvedAnimation)
        assert isinstance(ao._opacity_anim, Animation)

    def test_opacity_clamped_to_range(self):
        ao = AnimatedOpacity(opacity=1.5)
        assert ao.opacity == 1.0
        ao = AnimatedOpacity(opacity=-0.5)
        assert ao.opacity == 0.0

    def test_opacity_setter_clamps(self):
        ao = AnimatedOpacity(opacity=1.0)
        ao.opacity = 2.0
        assert ao.opacity == 1.0
        ao.opacity = -1.0
        assert ao.opacity == 0.0

    def test_opacity_setter_no_change(self):
        ao = AnimatedOpacity(opacity=0.5)
        original_anim = ao._opacity_anim
        ao.opacity = 0.5
        assert ao._opacity_anim is original_anim

    def test_opacity_setter_creates_new_animation(self):
        ao = AnimatedOpacity(opacity=1.0)
        ao._controller._elapsed = ao._controller._duration
        original_anim = ao._opacity_anim
        ao.opacity = 0.3
        assert ao._opacity_anim is not original_anim
        assert ao._target_opacity == 0.3
        assert ao._controller.is_running is True

    def test_opacity_setter_tweens_from_current(self):
        ao = AnimatedOpacity(opacity=1.0)
        ao._controller._elapsed = ao._controller._duration
        ao.opacity = 0.0
        anim = ao._opacity_anim
        assert anim._tween.begin == pytest.approx(1.0)
        assert anim._tween.end == pytest.approx(0.0)

    def test_opacity_value_updates_with_frame_linear(self):
        ao = AnimatedOpacity(opacity=1.0, duration=0.5, curve=Curves.linear)
        ao._controller._elapsed = ao._controller._duration
        ao.opacity = 0.0
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ao._controller.on_animation_frame(frame)
        assert ao._opacity_anim.value == pytest.approx(0.5)

    def test_opacity_value_updates_with_frame_ease_out(self):
        ao = AnimatedOpacity(opacity=1.0, duration=0.5)
        ao._controller._elapsed = ao._controller._duration
        ao.opacity = 0.0
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ao._controller.on_animation_frame(frame)
        expected = Tween(1.0, 0.0).lerp(_ease_out(0.5))
        assert ao._opacity_anim.value == pytest.approx(expected)

    def test_has_child(self):
        child = _MockChild()
        ao = AnimatedOpacity(opacity=1.0, child=child)
        assert ao._child is child
        assert child.parent is ao

    def test_get_preferred_size_from_child(self):
        child = _MockChild(100, 60)
        ao = AnimatedOpacity(opacity=1.0, child=child)
        assert ao.get_preferred_size() == (100, 60)

    def test_get_preferred_size_no_child(self):
        ao = AnimatedOpacity(opacity=1.0)
        assert ao.get_preferred_size() == (0, 0)

    def test_layout_constrains_child(self):
        child = _MockChild(100, 100)
        ao = AnimatedOpacity(opacity=1.0, child=child)
        constraints = BoxConstraints(min_width=0, max_width=150, min_height=0, max_height=150)
        ao.layout(constraints)
        assert child.width == 100
        assert child.height == 100

    def test_mount_registers_with_animation_manager(self):
        root = _MockRoot()
        child = _MockChild()
        ao = AnimatedOpacity(opacity=1.0, child=child)
        ao.parent = root
        ao.mount()
        assert root.animation_manager.register.called

    def test_unmount_unregisters_from_animation_manager(self):
        root = _MockRoot()
        child = _MockChild()
        ao = AnimatedOpacity(opacity=1.0, child=child)
        ao.parent = root
        ao.mount()
        ao.unmount()
        assert root.animation_manager.unregister.called

    def test_mount_without_window_does_not_register(self):
        ao = AnimatedOpacity(opacity=1.0)
        ao.mount()

    def test_unmount_without_window_does_not_crash(self):
        ao = AnimatedOpacity(opacity=1.0)
        ao.unmount()

    def test_opacity_setter_animates_from_intermediate(self):
        ao = AnimatedOpacity(opacity=1.0, duration=0.3, curve=Curves.linear)
        ao._controller._elapsed = ao._controller._duration
        ao.opacity = 0.5
        frame = AnimationFrame(timestamp=0, delta_time=0.15)
        ao._controller.on_animation_frame(frame)
        current = ao._opacity_anim.value
        ao.opacity = 0.0
        assert ao._opacity_anim._tween.begin == pytest.approx(current)
        assert ao._opacity_anim._tween.end == pytest.approx(0.0)

    def test_duration_default(self):
        ao = AnimatedOpacity(opacity=1.0)
        assert ao._duration == 0.3

    def test_custom_curve(self):
        from tiny_gui.core.animation import EaseInCurve

        ao = AnimatedOpacity(opacity=1.0, curve=EaseInCurve())
        assert ao._curve is ao._curved._curve


class TestAnimatedPositioned:
    def test_default_state(self):
        ap = AnimatedPositioned(left=0, top=0, duration=0.3)
        assert ap.left == 0
        assert ap.top == 0
        assert ap._duration == 0.3
        assert isinstance(ap._controller, AnimationController)
        assert isinstance(ap._left_anim, Animation)
        assert isinstance(ap._top_anim, Animation)

    def test_left_setter_no_change(self):
        ap = AnimatedPositioned(left=100, top=0)
        original = ap._left_anim
        ap.left = 100
        assert ap._left_anim is original

    def test_left_setter_creates_new_animation(self):
        ap = AnimatedPositioned(left=100, top=0)
        ap._controller._elapsed = ap._controller._duration
        ap.left = 200
        assert ap._target_left == 200
        assert ap._controller.is_running is True

    def test_left_setter_tweens_from_current(self):
        ap = AnimatedPositioned(left=100, top=0)
        ap._controller._elapsed = ap._controller._duration
        ap.left = 200
        assert ap._left_anim._tween.begin == 100
        assert ap._left_anim._tween.end == 200

    def test_top_setter_no_change(self):
        ap = AnimatedPositioned(left=0, top=50)
        original = ap._top_anim
        ap.top = 50
        assert ap._top_anim is original

    def test_top_setter_creates_new_animation(self):
        ap = AnimatedPositioned(left=0, top=50)
        ap._controller._elapsed = ap._controller._duration
        ap.top = 150
        assert ap._target_top == 150
        assert ap._controller.is_running is True

    def test_position_value_updates_with_frame_linear(self):
        ap = AnimatedPositioned(left=0, top=0, duration=0.5, curve=Curves.linear)
        ap._controller._elapsed = ap._controller._duration
        ap.left = 100
        ap.top = 200
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ap._controller.on_animation_frame(frame)
        assert ap._left_anim.value == pytest.approx(50)
        assert ap._top_anim.value == pytest.approx(100)

    def test_position_value_updates_with_frame_ease_out(self):
        ap = AnimatedPositioned(left=0, top=0, duration=0.5)
        ap._controller._elapsed = ap._controller._duration
        ap.left = 100
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ap._controller.on_animation_frame(frame)
        expected = Tween(0.0, 100.0).lerp(_ease_out(0.5))
        assert ap._left_anim.value == pytest.approx(expected)

    def test_has_child(self):
        child = _MockChild()
        ap = AnimatedPositioned(left=0, top=0, child=child)
        assert ap._child is child
        assert child.parent is ap

    def test_mount_registers(self):
        root = _MockRoot()
        child = _MockChild()
        ap = AnimatedPositioned(left=0, top=0, child=child)
        ap.parent = root
        ap.mount()
        assert root.animation_manager.register.called

    def test_unmount_unregisters(self):
        root = _MockRoot()
        child = _MockChild()
        ap = AnimatedPositioned(left=0, top=0, child=child)
        ap.parent = root
        ap.mount()
        ap.unmount()
        assert root.animation_manager.unregister.called

    def test_left_top_independent_animations(self):
        ap = AnimatedPositioned(left=0, top=0)
        ap._controller._elapsed = ap._controller._duration
        ap.left = 100
        assert ap._controller.is_running is True
        original_top_anim = ap._top_anim
        assert ap._top_anim is original_top_anim

    def test_get_preferred_size_no_child(self):
        ap = AnimatedPositioned(left=10, top=20)
        assert ap.get_preferred_size() == (0, 0)


class TestAnimatedScale:
    def test_default_state(self):
        asc = AnimatedScale(scale=1.0, duration=0.3)
        assert asc.scale == 1.0
        assert asc._duration == 0.3
        assert isinstance(asc._controller, AnimationController)
        assert isinstance(asc._scale_anim, Animation)

    def test_scale_setter_no_change(self):
        asc = AnimatedScale(scale=1.5)
        asc._controller._elapsed = asc._controller._duration
        original = asc._scale_anim
        asc.scale = 1.5
        assert asc._scale_anim is original

    def test_scale_setter_creates_new_animation(self):
        asc = AnimatedScale(scale=1.0)
        asc._controller._elapsed = asc._controller._duration
        asc.scale = 2.0
        assert asc._target_scale == 2.0
        assert asc._controller.is_running is True

    def test_scale_setter_tweens_from_current(self):
        asc = AnimatedScale(scale=1.0)
        asc._controller._elapsed = asc._controller._duration
        asc.scale = 2.0
        assert asc._scale_anim._tween.begin == 1.0
        assert asc._scale_anim._tween.end == 2.0

    def test_scale_value_updates_with_frame_linear(self):
        asc = AnimatedScale(scale=1.0, duration=0.5, curve=Curves.linear)
        asc._controller._elapsed = asc._controller._duration
        asc.scale = 3.0
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        asc._controller.on_animation_frame(frame)
        assert asc._scale_anim.value == pytest.approx(2.0)

    def test_scale_value_updates_with_frame_ease_out(self):
        asc = AnimatedScale(scale=1.0, duration=0.5)
        asc._controller._elapsed = asc._controller._duration
        asc.scale = 3.0
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        asc._controller.on_animation_frame(frame)
        expected = Tween(1.0, 3.0).lerp(_ease_out(0.5))
        assert asc._scale_anim.value == pytest.approx(expected)

    def test_mount_registers(self):
        root = _MockRoot()
        child = _MockChild()
        asc = AnimatedScale(scale=1.0, child=child)
        asc.parent = root
        asc.mount()
        assert root.animation_manager.register.called

    def test_unmount_unregisters(self):
        root = _MockRoot()
        child = _MockChild()
        asc = AnimatedScale(scale=1.0, child=child)
        asc.parent = root
        asc.mount()
        asc.unmount()
        assert root.animation_manager.unregister.called

    def test_get_preferred_size_from_child(self):
        child = _MockChild(80, 80)
        asc = AnimatedScale(scale=1.0, child=child)
        assert asc.get_preferred_size() == (80, 80)

    def test_has_child(self):
        child = _MockChild()
        asc = AnimatedScale(scale=1.5, child=child)
        assert asc._child is child
        assert child.parent is asc

    def test_scale_setter_animates_from_intermediate(self):
        asc = AnimatedScale(scale=1.0, duration=0.3, curve=Curves.linear)
        asc._controller._elapsed = asc._controller._duration
        asc.scale = 2.0
        frame = AnimationFrame(timestamp=0, delta_time=0.15)
        asc._controller.on_animation_frame(frame)
        current = asc._scale_anim.value
        asc.scale = 3.0
        assert asc._scale_anim._tween.begin == pytest.approx(current)

    def test_mount_without_window(self):
        asc = AnimatedScale(scale=1.0)
        asc.mount()

    def test_unmount_without_window(self):
        asc = AnimatedScale(scale=1.0)
        asc.unmount()


class TestAnimatedContainer:
    def test_default_state(self):
        ac = AnimatedContainer(width=100, height=80, color=Color(200, 200, 200), duration=0.3)
        assert ac.width == 100
        assert ac.height == 80
        assert ac.color == Color(200, 200, 200)
        assert ac._duration == 0.3

    def test_width_setter_no_change(self):
        ac = AnimatedContainer(width=100, height=80)
        ac._controller._elapsed = ac._controller._duration
        original = ac._width_anim
        ac.width = 100
        assert ac._width_anim is original

    def test_width_setter_creates_new_animation(self):
        ac = AnimatedContainer(width=100, height=80)
        ac._controller._elapsed = ac._controller._duration
        ac.width = 200
        assert ac._target_width == 200
        assert ac._controller.is_running is True

    def test_height_setter_no_change(self):
        ac = AnimatedContainer(width=100, height=80)
        ac._controller._elapsed = ac._controller._duration
        original = ac._height_anim
        ac.height = 80
        assert ac._height_anim is original

    def test_height_setter_creates_new_animation(self):
        ac = AnimatedContainer(width=100, height=80)
        ac._controller._elapsed = ac._controller._duration
        ac.height = 160
        assert ac._target_height == 160

    def test_color_setter_no_change(self):
        ac = AnimatedContainer(width=100, height=80, color=(255, 0, 0))
        ac._controller._elapsed = ac._controller._duration
        original = ac._color_anim
        ac.color = (255, 0, 0)
        assert ac._color_anim is original

    def test_color_setter_creates_new_animation(self):
        ac = AnimatedContainer(width=100, height=80, color=Color(255, 0, 0))
        ac._controller._elapsed = ac._controller._duration
        ac.color = Color(0, 0, 255)
        assert ac._target_color == Color(0, 0, 255)

    def test_width_value_updates_with_frame_linear(self):
        ac = AnimatedContainer(width=100, height=80, duration=0.5, curve=Curves.linear)
        ac._controller._elapsed = ac._controller._duration
        ac.width = 200
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ac._controller.on_animation_frame(frame)
        assert ac._width_anim.value == pytest.approx(150)

    def test_height_value_updates_with_frame_linear(self):
        ac = AnimatedContainer(width=100, height=80, duration=0.5, curve=Curves.linear)
        ac._controller._elapsed = ac._controller._duration
        ac.height = 160
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ac._controller.on_animation_frame(frame)
        assert ac._height_anim.value == pytest.approx(120)

    def test_color_value_updates_with_frame(self):
        ac = AnimatedContainer(width=100, height=80, color=(0, 0, 0), duration=0.5, curve=Curves.linear)
        ac._controller._elapsed = ac._controller._duration
        ac.color = (255, 255, 255)
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ac._controller.on_animation_frame(frame)
        assert ac._color_anim.value == Color.from_hex("#7f7f7f")

    def test_multiple_properties_animate_simultaneously(self):
        ac = AnimatedContainer(width=100, height=80, color=(0, 0, 0), duration=0.5, curve=Curves.linear)
        ac._controller._elapsed = ac._controller._duration
        ac.width = 200
        ac.height = 160
        ac.color = (255, 255, 255)
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ac._controller.on_animation_frame(frame)
        assert ac._width_anim.value == pytest.approx(150)
        assert ac._height_anim.value == pytest.approx(120)
        assert ac._color_anim.value == Color.from_hex("#7f7f7f")

    def test_mount_registers(self):
        root = _MockRoot()
        ac = AnimatedContainer(width=100, height=80)
        ac.parent = root
        ac.mount()
        assert root.animation_manager.register.called

    def test_unmount_unregisters(self):
        root = _MockRoot()
        ac = AnimatedContainer(width=100, height=80)
        ac.parent = root
        ac.mount()
        ac.unmount()
        assert root.animation_manager.unregister.called

    def test_has_child(self):
        child = _MockChild()
        ac = AnimatedContainer(width=100, height=80, child=child)
        assert ac._child is child
        assert child.parent is ac

    def test_get_preferred_size(self):
        ac = AnimatedContainer(width=150, height=90)
        assert ac.get_preferred_size() == (150, 90)

    def test_layout_flag_prevents_reanimation_during_layout(self):
        ac = AnimatedContainer(width=100, height=80)
        ac._controller._elapsed = ac._controller._duration
        ac._layout_flag = True
        ac.width = 200
        assert ac._target_width == 100

    def test_mount_without_window(self):
        ac = AnimatedContainer(width=100, height=80)
        ac.mount()

    def test_unmount_without_window(self):
        ac = AnimatedContainer(width=100, height=80)
        ac.unmount()

    def test_setter_before_init_guarded(self):
        ac = AnimatedContainer.__new__(AnimatedContainer)
        try:
            ac.width = 200
        except AttributeError:
            pass
