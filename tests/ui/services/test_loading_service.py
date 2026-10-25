"""Loading 服务（O3.3）

- 引用计数：多次 ``show()`` 需同样次数 ``hide()``；
- ``"loading"`` 层（默认在 modal 之下，可调整宿主层顺序）；
- 默认不阻塞键盘/焦点；``blocking=True`` 时条目 barrier 拦截命中/焦点；
- 窗口关闭自动清理。
"""

import pytest

from tiny_gui.ui import BoxConstraints, Column, Component, Window
from tiny_gui.ui.services.loading import LoadingService


class _Focusable(Component):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.width = 40
        self.height = 20

    def layout(self, constraints: BoxConstraints):
        self.width, self.height = constraints.constrain(40, 20)
        return (self.width, self.height)

    def render(self, context):
        return

    def on_mount(self):
        window = self.get_root_window()
        if window is not None:
            window.focus_manager.register(self)


def _make_window(headless_runner, content=None):
    win = Window(title="loading-service", width=400, height=300, child=content)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


class TestReferenceCounting:
    def test_nested_show_hide_counts(self, headless_runner):
        win, runner = _make_window(headless_runner)

        win.loading.show("加载中")
        runner.pump_frame()
        assert win.loading.count == 1
        assert win.loading.is_visible is True
        view = win.loading.view
        assert win.overlay_host.layer_for(view) is not None
        assert win.overlay_host.layer_for(view).name == "loading"

        win.loading.show("仍然加载")
        assert win.loading.count == 2
        assert view.text == "仍然加载"

        win.loading.hide()
        runner.pump_frame()
        assert win.loading.count == 1
        assert view.visible is True  # 仍有一次 show 未 hide

        win.loading.hide()
        runner.pump_frame()
        assert win.loading.count == 0
        assert view.visible is False
        # 视图与层保留（可再次 show 复用）
        assert win.overlay_host.layer_for(view) is not None

    def test_hide_without_show_is_noop(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.loading.hide()
        runner.pump_frame()
        assert win.loading.count == 0
        assert win.loading.view is None

    def test_reshow_reuses_view(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.loading.show()
        runner.pump_frame()
        view = win.loading.view
        win.loading.hide()
        win.loading.show("再次")
        runner.pump_frame()

        assert win.loading.view is view
        assert view.visible is True
        assert view.text == "再次"


class TestBlockingSemantics:
    def test_default_does_not_block_focus_or_hit(self, headless_runner):
        focusable = _Focusable()
        win, runner = _make_window(headless_runner, Column(children=[focusable]))
        win.focus_manager.request_focus(focusable)
        assert win.focus_manager.get_focused() is focusable

        win.loading.show()
        runner.pump_frame()

        # 默认非阻塞：焦点保留、命中穿透到内容
        assert win.focus_manager.get_focused() is focusable
        assert win.content_stack.is_blocked_by_opaque(focusable) is False
        assert win.find_component_at(10, 10) is focusable

    def test_blocking_intercepts_hit_and_clears_focus(self, headless_runner):
        focusable = _Focusable()
        win, runner = _make_window(headless_runner, Column(children=[focusable]))
        win.focus_manager.request_focus(focusable)

        win.loading.show("处理中", blocking=True)
        runner.pump_frame()

        view = win.loading.view
        assert view.blocking is True
        assert win.content_stack.get_entry(view).barrier is True
        assert win.focus_manager.get_focused() is None  # 遮挡 → 焦点被校正
        assert win.find_component_at(10, 10) is not focusable
        assert win.content_stack.is_blocked_by_opaque(focusable) is True

    def test_switch_between_blocking_modes(self, headless_runner):
        win, runner = _make_window(headless_runner, Column(children=[_Focusable()]))

        win.loading.show("a")
        win.loading.show("b", blocking=True)
        runner.pump_frame()
        view = win.loading.view
        assert view.blocking is True
        assert win.content_stack.get_entry(view).barrier is True

        win.loading.hide()
        win.loading.show("c", blocking=False)
        runner.pump_frame()
        assert view.blocking is False
        assert win.content_stack.get_entry(view).barrier is False


class TestLifecycle:
    def test_window_close_disposes_view(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.loading.show("loading")
        runner.pump_frame()
        view = win.loading.view

        win.close()

        assert win.overlay_host.layer_for(view) is None
        assert view._is_mounted is False
        with pytest.raises(RuntimeError):
            win.loading.show("after-close")

    def test_two_windows_isolated(self, headless_runner):
        win_a, runner_a = _make_window(headless_runner)
        win_b, runner_b = _make_window(headless_runner)
        win_a.loading.show("A")
        runner_a.pump_frame()
        runner_b.pump_frame()

        assert win_a.loading.view is not win_b.loading.view
        assert win_a.loading.count == 1
        assert win_b.loading.count == 0
        win_a.close()
        win_b.close()

    def test_service_is_registered_per_window(self, headless_runner):
        win, _runner = _make_window(headless_runner)
        service = win._services.get("loading")
        assert isinstance(service, LoadingService)
        assert service.window is win
