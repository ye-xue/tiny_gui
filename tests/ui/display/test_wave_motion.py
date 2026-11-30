"""Button 点击波纹（antd Wave；审计 §3.7 / §5 批次3）。

覆盖：
- ``WaveController``：命中点触发、半径扩散 + alpha 渐隐、clip 圆角、逐帧
  ``request_repaint``、controller 结束自动注销、``on_unmount`` 清理；
- 降级：动效关闭（reduced / off）/ 无 ``animation_manager`` 直接不播放；
- Button 接入：默认 ``wave=True``、仅 solid / filled 播放、text/link/outline/dashed
  不播放、``wave=False`` / disabled / loading 不播放；
- 动画帧只 ``request_repaint``，绝不 ``request_layout``（AGENTS §8.7）。
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from tiny_gui.core.animation import AnimationFrame
from tiny_gui.ui import BoxConstraints, Button, Window
from tiny_gui.ui.motion import reset_motion_state, set_motion_tier

from ._spy_context import SpyContext


class _FakePath:
    def __init__(self):
        self.rects = []
        self.disposed = False

    def add_rect(self, rect, radius=0.0):
        self.rects.append((rect, radius))

    def dispose(self):
        self.disposed = True


class _WaveSpyContext(SpyContext):
    """在 SpyContext 上补齐 wave 绘制用到的路径 / clip 方法。"""

    def __init__(self):
        super().__init__()
        self.paths = []

    def create_path(self):
        path = _FakePath()
        self.paths.append(path)
        return path

    def clip_path(self, path):
        self._record("clip_path", path=path)


class _MockRoot:
    _is_window = True

    def __init__(self):
        self.animation_manager = MagicMock()
        self.hwnd = None
        self.parent = None
        self.offset_x = 0.0
        self.offset_y = 0.0

    def __bool__(self):
        return True


class _MouseLikeEvent:
    """最小鼠标事件桩（handler 直调路径；无 window 派发上下文）。"""

    def __init__(self, x=2.0, y=2.0, target=None):
        self.mouse = SimpleNamespace(x=x, y=y)
        self.local_x = x
        self.local_y = y
        self.current_target = target


@pytest.fixture(autouse=True)
def _reset_motion():
    reset_motion_state()
    yield
    reset_motion_state()


def _mounted_button(**kwargs) -> tuple:
    root = _MockRoot()
    button = Button(text="x", **kwargs)
    button.parent = root
    button.layout(BoxConstraints(0, 200, 0, 100))
    return button, root


def _render(button) -> _WaveSpyContext:
    ctx = _WaveSpyContext()
    button.render(ctx)
    return ctx


def _ellipses(ctx: SpyContext):
    return [c for c in ctx.calls if c["method"] == "draw_ellipse"]


def _method_calls(ctx: SpyContext, method: str):
    return [c for c in ctx.calls if c["method"] == method]


def _trigger(button: Button, x: float = 2.0, y: float = 2.0) -> bool:
    return button._trigger_wave(_MouseLikeEvent(x, y, target=button))


class TestWaveVariantGate:
    def test_default_wave_property(self):
        button = Button(text="x")
        assert button.wave is True
        button.wave = False
        assert button.wave is False

    def test_only_solid_class_variants_play(self):
        cases = [
            ({"type": "primary"}, True),  # SOLID
            ({"type": "default", "variant": "solid"}, True),
            ({"type": "primary", "variant": "filled"}, True),
            ({"type": "default"}, False),  # OUTLINED
            ({"type": "text"}, False),
            ({"type": "link"}, False),
            ({"variant": "dashed"}, False),
        ]
        for kwargs, expected in cases:
            button, root = _mounted_button(**kwargs)
            assert _trigger(button) is expected, kwargs
            if not expected:
                root.animation_manager.register.assert_not_called()

    def test_wave_false_does_not_play(self):
        button, root = _mounted_button(type="primary", wave=False)
        assert _trigger(button) is False
        assert button._wave_controller.pulses == ()
        root.animation_manager.register.assert_not_called()

    def test_disabled_and_loading_do_not_play(self):
        button, root = _mounted_button(type="primary")
        button.disabled = True
        button._handle_mouse_down(_MouseLikeEvent(target=button))
        assert button._wave_controller.pulses == ()
        button.disabled = False
        button.loading = True
        button._handle_mouse_down(_MouseLikeEvent(target=button))
        assert button._wave_controller.pulses == ()
        # loading 自身会注册入场过渡 controller；这里只断言没有波纹 controller
        registered = [c.args[0] for c in root.animation_manager.register.call_args_list]
        assert all(ctrl is not button._wave_controller for ctrl in registered)


class TestWaveAnimation:
    def test_trigger_registers_controller_and_renders_clipped_circle(self):
        button, root = _mounted_button(type="primary")
        assert _trigger(button) is True
        assert len(button._wave_controller.pulses) == 1
        ctrl = button._wave_controller.pulses[0].controller
        root.animation_manager.register.assert_called_once_with(ctrl)

        ctx = _render(button)
        # 波纹 clip 到按钮圆角矩形（clip_path + save/restore_clip 成对）
        assert _method_calls(ctx, "save_clip")
        assert _method_calls(ctx, "restore_clip")
        clip_calls = _method_calls(ctx, "clip_path")
        assert len(clip_calls) == 1
        path = clip_calls[0]["path"]
        assert path.disposed is True
        rect, radius = path.rects[0]
        assert radius == button.effective_border_radius

        ctrl.on_animation_frame(AnimationFrame(0.0, 0.05))
        ctx2 = _render(button)
        ellipses = _ellipses(ctx2)
        assert len(ellipses) == 1
        assert ellipses[0]["rect"].width > 0

    def test_radius_grows_and_alpha_fades(self):
        button, _root = _mounted_button(type="primary")
        _trigger(button)
        ctrl = button._wave_controller.pulses[0].controller

        ctrl.on_animation_frame(AnimationFrame(0.0, 0.02))
        first = _ellipses(_render(button))[0]
        ctrl.on_animation_frame(AnimationFrame(0.02, 0.15))
        second = _ellipses(_render(button))[0]

        assert second["rect"].width > first["rect"].width
        assert second["fill"].a < first["fill"].a

    def test_frame_invalidates_only_repaint(self):
        button, _root = _mounted_button(type="primary")
        _trigger(button)
        button.request_repaint = MagicMock()
        button.request_layout = MagicMock()
        ctrl = button._wave_controller.pulses[0].controller
        for _ in range(10):
            ctrl.on_animation_frame(AnimationFrame(0.0, 1 / 60))
        assert button.request_repaint.called
        assert not button.request_layout.called

    def test_controller_auto_unregisters_on_finish(self):
        button, root = _mounted_button(type="primary")
        _trigger(button)
        ctrl = button._wave_controller.pulses[0].controller
        ctrl.on_animation_frame(AnimationFrame(0.0, 0.5))  # > 0.4s 时长：一帧走完
        assert button._wave_controller.pulses == ()
        assert ctrl.is_animation_active() is False
        root.animation_manager.unregister.assert_called_once_with(ctrl)
        # 收尾帧后不再绘制波纹
        assert _ellipses(_render(button)) == []

    def test_multiple_concurrent_waves(self):
        button, root = _mounted_button(type="primary")
        assert _trigger(button, 2.0, 2.0) is True
        assert _trigger(button, 30.0, 10.0) is True
        assert len(button._wave_controller.pulses) == 2
        assert root.animation_manager.register.call_count == 2

    def test_unmount_disposes_active_waves(self):
        button, root = _mounted_button(type="primary")
        _trigger(button)
        ctrl = button._wave_controller.pulses[0].controller
        button.on_unmount()
        assert button._wave_controller.pulses == ()
        assert ctrl.is_animation_active() is False
        root.animation_manager.unregister.assert_called_with(ctrl)


class TestWaveDegrade:
    def test_motion_off_does_not_play(self):
        button, root = _mounted_button(type="primary")
        set_motion_tier("off")
        assert _trigger(button) is False
        assert button._wave_controller.pulses == ()
        root.animation_manager.register.assert_not_called()

    def test_motion_reduced_does_not_play(self):
        button, root = _mounted_button(type="primary")
        set_motion_tier("reduced")
        assert _trigger(button) is False
        root.animation_manager.register.assert_not_called()

    def test_no_animation_manager_does_not_play(self):
        button = Button(text="x", type="primary")
        button.layout(BoxConstraints(0, 200, 0, 100))
        assert _trigger(button) is False
        assert button._wave_controller.pulses == ()


class TestWaveHeadless:
    @staticmethod
    def _dispatch(win, button, event_type, dx=2, dy=2):
        from tiny_gui.core.events import MouseEvent, MouseInputEvent

        ax, ay = button.get_absolute_position()
        win.handle_event(MouseInputEvent(event_type, MouseEvent(int(ax + dx), int(ay + dy))))

    def test_primary_button_click_plays_wave_through_frame_loop(self, headless_runner):
        from tiny_gui.core.events import EventType

        button = Button(text="提交", type="primary")
        win = Window(title="t", width=240, height=120, child=button)
        runner = headless_runner(win)
        runner.pump_frame()
        assert win.animation_manager.get_active_count() == 0

        self._dispatch(win, button, EventType.MOUSE_DOWN)
        assert button._wave_controller.is_animating is True
        assert win.animation_manager.has_active_animations() is True

        ctx = runner.pump_frame()  # 首帧：波纹从命中点开始扩散
        assert button._wave_controller.pulses != ()
        assert ctx is not None

        for _ in range(40):
            win.animation_manager._process_frame(1 / 60)
            if not button._wave_controller.is_animating:
                break
        assert button._wave_controller.pulses == ()
        assert win.animation_manager.get_active_count() == 0
        runner.pump_frame()
        assert win._needs_layout is False

    def test_text_button_click_does_not_play(self, headless_runner):
        from tiny_gui.core.events import EventType

        button = Button(text="文字", type="text")
        win = Window(title="t", width=240, height=120, child=button)
        runner = headless_runner(win)
        runner.pump_frame()
        self._dispatch(win, button, EventType.MOUSE_DOWN)
        assert button._wave_controller.pulses == ()
        assert win.animation_manager.get_active_count() == 0

    def test_layered_wave_frames_only_repaint_base_layer_without_relayout(self, headless_runner):
        from tests.ui._layered import BASE_LAYER, make_layered_window
        from tiny_gui.core.events import EventType

        button = Button(text="提交", type="primary")
        win, runner, renderer = make_layered_window(headless_runner, child=button)
        runner.pump_frame()
        renderer.reset_recording()
        all_dirty_before = renderer.all_dirty_calls

        self._dispatch(win, button, EventType.MOUSE_DOWN)
        for _ in range(40):
            runner.pump_frame()
            win.animation_manager._process_frame(1 / 60)
            if not win.animation_manager.has_active_animations():
                break

        assert renderer.frames
        assert all(frame == [BASE_LAYER] for frame in renderer.frames)
        assert renderer.all_dirty_calls == all_dirty_before
