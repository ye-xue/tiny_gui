"""App 多窗口生命周期与归属测试（headless）

覆盖：
- 两个窗口共享 App.event_loop，但焦点/服务/渲染器独立
- 关闭非最后窗口不影响其他窗口；最后窗口关闭才停止循环
- quit_on_last_window_closed=False 的驻留模式
- 组件归属由树解析，跨窗口 reparent 报错
"""

import pytest

from tiny_gui import App, Column, Text
from tiny_gui.platform.headless import HeadlessAppRunner, HeadlessMessageLoop, HeadlessRunner


def _make_app(quit_on_last=True):
    return App(quit_on_last_window_closed=quit_on_last, message_loop=HeadlessMessageLoop())


def _attach_window(app, title):
    win = app.create_window(
        open=False,
        title=title,
        width=240,
        height=160,
        child=Column(children=[Text(title)]),
    )
    runner = HeadlessRunner(win)
    runner.setup()
    app.attach_window(win)
    runner.pump_frame()
    return win, runner


def test_two_windows_share_loop_and_close_one_keeps_other():
    app = _make_app()
    win_a, runner_a = _attach_window(app, "A")
    win_b, runner_b = _attach_window(app, "B")

    try:
        assert app.windows == (win_a, win_b)
        assert win_a.event_loop is app.event_loop
        assert win_b.event_loop is app.event_loop
        assert app.active_window is win_a

        win_b.close()

        assert app.windows == (win_a,)
        assert not win_b.is_open
        assert win_a.is_open
        assert app.active_window is win_a
        assert app._message_loop.is_stopped is False
        assert "A" in runner_a.pump_frame().texts()
    finally:
        runner_a.teardown()
        runner_b.teardown()
        app.shutdown()


def test_last_window_close_stops_loop_once():
    app = _make_app()
    win_a, runner_a = _attach_window(app, "A")
    loop = app._message_loop

    try:
        win_a.close()

        assert app.windows == ()
        assert app._shutdown_done is True
        assert loop.is_stopped is True
    finally:
        runner_a.teardown()
        app.shutdown()


def test_quit_on_last_window_closed_false_keeps_app_alive():
    app = _make_app(quit_on_last=False)
    win_a, runner_a = _attach_window(app, "A")
    win_b, runner_b = _attach_window(app, "B")

    try:
        win_b.close()
        win_a.close()

        assert app.windows == ()
        assert app._shutdown_done is False
        assert app._message_loop.is_stopped is False

        app.quit()
        assert app._shutdown_done is True
        assert app._message_loop.is_stopped is True
    finally:
        runner_a.teardown()
        runner_b.teardown()
        app.shutdown()


def test_app_quit_closes_all_windows():
    app = _make_app()
    win_a, runner_a = _attach_window(app, "A")
    win_b, runner_b = _attach_window(app, "B")

    try:
        app.quit()
        assert win_a._closed is True
        assert win_b._closed is True
        assert app.windows == ()
        assert app._shutdown_done is True
    finally:
        runner_a.teardown()
        runner_b.teardown()


def test_component_attribution_is_tree_based():
    app = _make_app()
    win_a, runner_a = _attach_window(app, "A")
    win_b, runner_b = _attach_window(app, "B")
    text_a = win_a.find_component_at(1, 1)
    text_b = win_b.find_component_at(1, 1)

    try:
        assert text_a is not None and text_a.get_root_window() is win_a
        assert text_b is not None and text_b.get_root_window() is win_b
        assert text_a.renderer is win_a.renderer
        assert text_b.renderer is win_b.renderer
    finally:
        runner_a.teardown()
        runner_b.teardown()
        app.shutdown()


def test_cross_window_reparent_raises():
    app = _make_app()
    win_a, runner_a = _attach_window(app, "A")
    win_b, runner_b = _attach_window(app, "B")
    child = Text("moved")
    win_a.add_child(child)

    try:
        with pytest.raises(ValueError, match="across windows"):
            win_b.add_child(child)
    finally:
        runner_a.teardown()
        runner_b.teardown()
        app.shutdown()


def test_headless_app_runner_smoke():
    with HeadlessAppRunner() as runner:
        win_a = runner.create_window(title="A", width=220, height=140, child=Text("A"))
        win_b = runner.create_window(title="B", width=220, height=140, child=Text("B"))

        assert runner.app.windows == (win_a, win_b)
        assert "A" in runner.pump_frame(win_a).texts()
        assert runner.pump_once() is True


def test_attach_window_rejects_pending_tasks_on_foreign_loop():
    from tiny_gui.core import EventLoop

    app = _make_app()
    win = app.create_window(open=False, title="foreign", width=100, height=100)
    win.event_loop = EventLoop()
    win.event_loop.post_event(lambda: None)

    with pytest.raises(ValueError, match="pending tasks"):
        app.attach_window(win)

    win.close()
    app.shutdown()


def test_create_window_opens_and_closes_without_process_loop(monkeypatch):
    import tiny_gui.ui.window.window as window_mod
    class FakePlatformWindow:
        _next_handle = 9000

        def __init__(self, *args, **kwargs):
            FakePlatformWindow._next_handle += 1
            self.handle = FakePlatformWindow._next_handle
            self.show_calls = 0
            self.destroy_calls = 0
            self.root = None

        def register_root_component(self, component):
            self.root = component

        def set_icon(self, icon, width=0, height=0):
            return True

        def set_title_bar_visible(self, visible):
            pass

        def show(self):
            self.show_calls += 1

        def destroy(self):
            self.destroy_calls += 1

    monkeypatch.setattr(window_mod, "PlatformWindow", lambda *a, **k: FakePlatformWindow())
    app = _make_app()

    win_a = app.create_window(title="A", width=120, height=80)
    win_b = app.create_window(title="B", width=120, height=80)

    try:
        assert app.windows == (win_a, win_b)
        assert win_a.is_open and win_b.is_open
        assert win_a._platform_window.show_calls == 1

        win_a.close()
        assert app.windows == (win_b,)
        assert app.active_window is win_b

        win_b.close()
        assert app.windows == ()
        assert app._shutdown_done is True
    finally:
        app.shutdown()
