"""测试 AnimatedBuilder 动画桥接组件"""

from unittest.mock import MagicMock

from tiny_gui.core.animation import (
    AnimationController,
    AnimationFrame,
    CurvedAnimation,
    Curves,
    Tween,
)
from tiny_gui.ui.core import BoxConstraints, Component
from tiny_gui.ui.display.animated_builder import AnimatedBuilder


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


class TestAnimatedBuilder:
    def test_default_state(self):
        ctrl = AnimationController(duration=1.0)
        builder = MagicMock()
        ab = AnimatedBuilder(animation=ctrl, builder=builder)
        assert ab._animation is ctrl
        assert ab._builder is builder
        assert ab._child is None
        assert ab._listening is False

    def test_with_child(self):
        ctrl = AnimationController(duration=1.0)
        builder = MagicMock()
        child = _MockChild()
        ab = AnimatedBuilder(animation=ctrl, builder=builder, child=child)
        assert ab._child is child
        assert child.parent is ab

    def test_mount_starts_listening(self):
        ctrl = AnimationController(duration=1.0)
        builder = MagicMock()
        ab = AnimatedBuilder(animation=ctrl, builder=builder)
        ab.mount()
        assert ab._listening is True

    def test_unmount_stops_listening(self):
        ctrl = AnimationController(duration=1.0)
        builder = MagicMock()
        ab = AnimatedBuilder(animation=ctrl, builder=builder)
        ab.mount()
        assert ab._listening is True
        ab.unmount()
        assert ab._listening is False

    def test_mount_does_not_double_listen(self):
        ctrl = AnimationController(duration=1.0)
        builder = MagicMock()
        ab = AnimatedBuilder(animation=ctrl, builder=builder)
        ab.mount()
        ab.mount()
        assert ab._listening is True

    def test_unmount_does_not_double_stop(self):
        ctrl = AnimationController(duration=1.0)
        builder = MagicMock()
        ab = AnimatedBuilder(animation=ctrl, builder=builder)
        ab.mount()
        ab.unmount()
        ab.unmount()
        assert ab._listening is False

    def test_builder_called_during_render(self):
        ctrl = AnimationController(duration=1.0)
        builder_calls = []

        def builder(ctx, child):
            builder_calls.append(True)

        ab = AnimatedBuilder(animation=ctrl, builder=builder)
        # 局部坐标模型：paint 需要 ctx 做 save/translate/restore
        ab.paint(MagicMock())
        assert len(builder_calls) == 1

    def test_builder_receives_child(self):
        ctrl = AnimationController(duration=1.0)
        child = _MockChild()
        received_child = []

        def builder(ctx, c):
            received_child.append(c)

        ab = AnimatedBuilder(animation=ctrl, builder=builder, child=child)
        ab.paint(MagicMock())
        assert received_child[0] is child

    def test_builder_receives_none_child_when_no_child(self):
        ctrl = AnimationController(duration=1.0)
        received_child = []

        def builder(ctx, c):
            received_child.append(c)

        ab = AnimatedBuilder(animation=ctrl, builder=builder)
        ab.render(MagicMock())
        assert received_child[0] is None

    def test_get_preferred_size_from_child(self):
        ctrl = AnimationController(duration=1.0)
        child = _MockChild(100, 60)
        ab = AnimatedBuilder(animation=ctrl, builder=MagicMock(), child=child)
        assert ab.get_preferred_size() == (100, 60)

    def test_get_preferred_size_no_child(self):
        ctrl = AnimationController(duration=1.0)
        ab = AnimatedBuilder(animation=ctrl, builder=MagicMock())
        assert ab.get_preferred_size() == (0, 0)

    def test_layout_constrains_child(self):
        ctrl = AnimationController(duration=1.0)
        child = _MockChild(80, 40)
        ab = AnimatedBuilder(animation=ctrl, builder=MagicMock(), child=child)
        constraints = BoxConstraints(min_width=0, max_width=200, min_height=0, max_height=200)
        ab.layout(constraints)
        assert child.width == 80
        assert child.height == 40

    def test_on_animation_changed_updates_state(self):
        """动画帧推进时 on_animation_changed 逐帧请求重绘（分层渲染下驱动脏标记）"""
        ctrl = AnimationController(duration=1.0)
        builder = MagicMock()
        ab = AnimatedBuilder(animation=ctrl, builder=builder)
        root = _MockRoot()
        ab.parent = root
        ab.mount()
        ctrl.forward()
        frame = AnimationFrame(timestamp=0, delta_time=0.1)
        ctrl.on_animation_frame(frame)
        # 验证动画控制器状态已更新 + 组件逐帧请求重绘
        assert ctrl.value > 0
        root.request_repaint_from.assert_called_with(ab)

    def test_with_curved_animation(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, Curves.ease_out)
        builder = MagicMock()
        ab = AnimatedBuilder(animation=curved, builder=builder)
        ab.mount()
        assert ab._listening is True

    def test_with_type_animation(self):
        ctrl = AnimationController(duration=1.0)
        curved = CurvedAnimation(ctrl, Curves.ease_out)
        anim = Tween(0.0, 100.0).animate(curved)
        builder = MagicMock()
        ab = AnimatedBuilder(animation=anim, builder=builder)
        ab.mount()
        assert ab._listening is True

    def test_mount_starts_listening_only_once(self):
        ctrl = AnimationController(duration=1.0)
        builder = MagicMock()
        ab = AnimatedBuilder(animation=ctrl, builder=builder)
        ab.mount()
        ab.unmount()
        ab.mount()
        assert ab._listening is True
