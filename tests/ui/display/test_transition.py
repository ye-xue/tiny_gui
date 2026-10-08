"""测试过渡动画组件"""

from unittest.mock import MagicMock

import pytest

from tiny_gui.core.animation import (
    Animation,
    AnimationController,
    AnimationFrame,
)
from tiny_gui.ui.core import BoxConstraints, Component
from tiny_gui.ui.display.transition import (
    FadeTransition,
    ScaleTransition,
    SlideTransition,
)

# 已废弃组件的既有行为测试：忽略构造时的 DeprecationWarning，
# 弃用契约由 test_transition_deprecated_warning 显式断言（pytest.warns 会覆盖此过滤器）
pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


class _MockRoot:
    _is_window = True

    def __init__(self):
        self.animation_manager = MagicMock()
        self.focus_manager = MagicMock()
        self.wm = MagicMock()
        self.hwnd = 12345
        self.request_repaint_from = MagicMock()

    def __bool__(self):
        return True


class _MockChild(Component):
    def __init__(self, preferred_w=50, preferred_h=50):
        super().__init__()
        self._pref_w = preferred_w
        self._pref_h = preferred_h
        self.render_calls = 0

    def get_preferred_size(self):
        return (self._pref_w, self._pref_h)

    def layout(self, constraints: BoxConstraints):
        self._intrinsic_size = constraints.constrain(self._pref_w, self._pref_h)
        self.width, self.height = self._intrinsic_size
        return self._intrinsic_size

    def render(self, ctx):
        self.render_calls += 1


class TestFadeTransition:
    def test_default_state_visible(self):
        ft = FadeTransition(visible=True, duration=0.3)
        assert ft._visible is True
        assert ft._duration == 0.3
        assert isinstance(ft._controller, AnimationController)
        assert isinstance(ft._opacity, Animation)

    def test_default_state_hidden(self):
        ft = FadeTransition(visible=False, duration=0.3)
        assert ft._visible is False
        assert ft._controller.is_running is False

    def test_visible_property_when_visible(self):
        ft = FadeTransition(visible=True)
        assert ft.visible is True

    def test_visible_property_when_animating_out(self):
        ft = FadeTransition(visible=True)
        ft.visible = False
        assert ft.visible is True

    def test_visible_setter_forward(self):
        ft = FadeTransition(visible=False)
        ft._controller._elapsed = 0
        ft.visible = True
        assert ft._controller._direction == 1
        assert ft._controller._active is True

    def test_visible_setter_reverse(self):
        ft = FadeTransition(visible=True)
        ft._controller._elapsed = ft._controller._duration
        ft._controller._active = False
        ft.visible = False
        assert ft._controller._direction == -1
        assert ft._controller._active is True

    def test_visible_setter_no_change(self):
        ft = FadeTransition(visible=True)
        ft._controller._active = False
        ft.visible = True
        assert ft._controller._active is False

    def test_opacity_value_animates(self):
        ft = FadeTransition(visible=False, duration=0.5)
        ft.visible = True
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ft._controller.on_animation_frame(frame)
        assert ft._opacity.value == pytest.approx(0.75)

    def test_opacity_value_animates_reverse(self):
        ft = FadeTransition(visible=True, duration=0.5)
        ft._controller._elapsed = ft._controller._duration
        ft.visible = False
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        ft._controller.on_animation_frame(frame)
        assert ft._opacity.value == pytest.approx(0.75)

    def test_duration_property(self):
        ft = FadeTransition(visible=True, duration=0.5)
        assert ft.duration == 0.5

    def test_duration_setter(self):
        ft = FadeTransition(visible=True, duration=0.3)
        ft.duration = 0.8
        assert ft.duration == 0.8
        assert ft._controller.duration == 0.8

    def test_has_child(self):
        child = _MockChild()
        ft = FadeTransition(visible=True, child=child)
        assert ft._child is child
        assert child.parent is ft

    def test_get_preferred_size_from_child(self):
        child = _MockChild(120, 80)
        ft = FadeTransition(visible=True, child=child)
        assert ft.get_preferred_size() == (120, 80)

    def test_get_preferred_size_no_child(self):
        ft = FadeTransition(visible=True)
        assert ft.get_preferred_size() == (0, 0)

    def test_mount_registers(self):
        root = _MockRoot()
        ft = FadeTransition(visible=True)
        ft.parent = root
        ft.mount()
        assert root.animation_manager.register.called

    def test_unmount_unregisters(self):
        root = _MockRoot()
        ft = FadeTransition(visible=True)
        ft.parent = root
        ft.mount()
        ft.unmount()
        assert root.animation_manager.unregister.called

    def test_mount_without_window(self):
        ft = FadeTransition(visible=True)
        ft.mount()

    def test_unmount_without_window(self):
        ft = FadeTransition(visible=True)
        ft.unmount()

    def test_layout_constrains_child(self):
        child = _MockChild(100, 60)
        ft = FadeTransition(visible=True, child=child)
        constraints = BoxConstraints(min_width=0, max_width=200, min_height=0, max_height=200)
        ft.layout(constraints)
        assert child.width == 100
        assert child.height == 60

    def test_visible_setter_triggers_animation_registration(self):
        root = _MockRoot()
        ft = FadeTransition(visible=True)
        ft.parent = root
        ft.visible = False
        assert root.animation_manager.register.called


class TestScaleTransition:
    def test_default_state_visible(self):
        st = ScaleTransition(visible=True, duration=0.3)
        assert st._visible is True
        assert st._duration == 0.3
        assert isinstance(st._controller, AnimationController)
        assert isinstance(st._scale, Animation)

    def test_default_state_hidden(self):
        st = ScaleTransition(visible=False)
        assert st._visible is False

    def test_visible_property_when_visible(self):
        st = ScaleTransition(visible=True)
        assert st.visible is True

    def test_visible_property_when_animating_out(self):
        st = ScaleTransition(visible=True)
        st.visible = False
        assert st.visible is True

    def test_visible_setter_forward(self):
        st = ScaleTransition(visible=False)
        st.visible = True
        assert st._controller._active is True
        assert st._controller._direction == 1

    def test_visible_setter_reverse(self):
        st = ScaleTransition(visible=True)
        st._controller._elapsed = st._controller._duration
        st._controller._active = False
        st.visible = False
        assert st._controller._active is True
        assert st._controller._direction == -1

    def test_scale_value_animates(self):
        st = ScaleTransition(visible=False, duration=0.5)
        st.visible = True
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        st._controller.on_animation_frame(frame)
        assert st._scale.value == pytest.approx(0.75)

    def test_scale_value_animates_reverse(self):
        st = ScaleTransition(visible=True, duration=0.5)
        st._controller._elapsed = st._controller._duration
        st.visible = False
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        st._controller.on_animation_frame(frame)
        assert st._scale.value == pytest.approx(0.75)

    def test_duration_property(self):
        st = ScaleTransition(visible=True, duration=0.8)
        assert st.duration == 0.8

    def test_duration_setter(self):
        st = ScaleTransition(visible=True, duration=0.3)
        st.duration = 0.6
        assert st.duration == 0.6
        assert st._controller.duration == 0.6

    def test_mount_registers(self):
        root = _MockRoot()
        st = ScaleTransition(visible=True)
        st.parent = root
        st.mount()
        assert root.animation_manager.register.called

    def test_unmount_unregisters(self):
        root = _MockRoot()
        st = ScaleTransition(visible=True)
        st.parent = root
        st.mount()
        st.unmount()
        assert root.animation_manager.unregister.called

    def test_has_child(self):
        child = _MockChild()
        st = ScaleTransition(visible=True, child=child)
        assert st._child is child
        assert child.parent is st

    def test_get_preferred_size_no_child(self):
        st = ScaleTransition(visible=True)
        assert st.get_preferred_size() == (0, 0)


class TestSlideTransition:
    def test_default_state_visible(self):
        slt = SlideTransition(visible=True, direction="left", duration=0.3)
        assert slt._visible is True
        assert slt._direction == "left"
        assert slt._duration == 0.3
        assert isinstance(slt._controller, AnimationController)
        assert isinstance(slt._progress, Animation)

    def test_default_direction_is_left(self):
        slt = SlideTransition(visible=True)
        assert slt._direction == "left"

    def test_custom_direction(self):
        for d in ["left", "right", "top", "bottom"]:
            slt = SlideTransition(visible=True, direction=d)
            assert slt._direction == d

    def test_visible_property_when_visible(self):
        slt = SlideTransition(visible=True)
        assert slt.visible is True

    def test_visible_setter_forward(self):
        slt = SlideTransition(visible=False, direction="right")
        slt.visible = True
        assert slt._controller._active is True
        assert slt._controller._direction == 1

    def test_visible_setter_reverse(self):
        slt = SlideTransition(visible=True, direction="top")
        slt._controller._elapsed = slt._controller._duration
        slt._controller._active = False
        slt.visible = False
        assert slt._controller._active is True
        assert slt._controller._direction == -1

    def test_progress_value_animates(self):
        slt = SlideTransition(visible=False, direction="left", duration=0.5)
        slt.visible = True
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        slt._controller.on_animation_frame(frame)
        assert slt._progress.value == pytest.approx(0.75)

    def test_progress_value_animates_reverse(self):
        slt = SlideTransition(visible=True, direction="right", duration=0.5)
        slt._controller._elapsed = slt._controller._duration
        slt.visible = False
        frame = AnimationFrame(timestamp=0, delta_time=0.25)
        slt._controller.on_animation_frame(frame)
        assert slt._progress.value == pytest.approx(0.75)

    def test_duration_property(self):
        slt = SlideTransition(visible=True, duration=0.7)
        assert slt.duration == 0.7

    def test_duration_setter(self):
        slt = SlideTransition(visible=True, duration=0.3)
        slt.duration = 0.9
        assert slt.duration == 0.9
        assert slt._controller.duration == 0.9

    def test_mount_registers(self):
        root = _MockRoot()
        slt = SlideTransition(visible=True)
        slt.parent = root
        slt.mount()
        assert root.animation_manager.register.called

    def test_unmount_unregisters(self):
        root = _MockRoot()
        slt = SlideTransition(visible=True)
        slt.parent = root
        slt.mount()
        slt.unmount()
        assert root.animation_manager.unregister.called

    def test_has_child(self):
        child = _MockChild()
        slt = SlideTransition(visible=True, child=child)
        assert slt._child is child
        assert child.parent is slt

    def test_get_preferred_size_from_child(self):
        child = _MockChild(200, 100)
        slt = SlideTransition(visible=True, child=child)
        assert slt.get_preferred_size() == (200, 100)

    def test_get_preferred_size_no_child(self):
        slt = SlideTransition(visible=True)
        assert slt.get_preferred_size() == (0, 0)

    def test_layout_constrains_child(self):
        child = _MockChild(80, 40)
        slt = SlideTransition(visible=True, child=child)
        constraints = BoxConstraints(min_width=0, max_width=300, min_height=0, max_height=300)
        slt.layout(constraints)
        assert child.width == 80
        assert child.height == 40

    def test_mount_without_window(self):
        slt = SlideTransition(visible=True)
        slt.mount()

    def test_unmount_without_window(self):
        slt = SlideTransition(visible=True)
        slt.unmount()


@pytest.mark.parametrize("factory", [FadeTransition, ScaleTransition, SlideTransition])
def test_transition_deprecated_warning(factory):
    """三个过渡组件已废弃：构造时发出 DeprecationWarning 并指引 AnimatedProps 替代。"""
    with pytest.warns(DeprecationWarning, match="已废弃.*AnimatedProps"):
        factory()

