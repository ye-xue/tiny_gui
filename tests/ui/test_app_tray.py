"""应用级托盘与 App 运行循环测试（headless，注入 fake system）。"""

from types import SimpleNamespace

import pytest

from tiny_gui import App, Column, Text
from tiny_gui.platform.headless import HeadlessMessageLoop, HeadlessRunner


class _FakeTray:
    def __init__(self):
        self.init_calls = []
        self.menu_items = []
        self.visible = False
        self.hide_calls = 0

    def init(self, tooltip="", icon=None, icon_width=0, icon_height=0, on_double_click=None, on_activate=None, menu_items=None):
        self.init_calls.append(tooltip)
        self.menu_items = list(menu_items or [])

    def show(self):
        self.visible = True

    def hide(self):
        self.visible = False
        self.hide_calls += 1

    def is_visible(self):
        return self.visible

    def set_menu(self, items):
        self.menu_items = list(items)


class _FakeSystem:
    def __init__(self):
        self.tray = _FakeTray()


@pytest.fixture
def fake_platform(monkeypatch):
    system = _FakeSystem()
    monkeypatch.setattr("tiny_gui.platform.get_system", lambda: system)
    monkeypatch.setattr("tiny_gui.platform.get_capabilities", lambda: SimpleNamespace(tray=True))
    monkeypatch.setattr("tiny_gui.platform.shutdown_system", lambda: None)
    return system


def _attach_window(app, title):
    win = app.create_window(open=False, title=title, width=200, height=120, child=Column(children=[Text(title)]))
    runner = HeadlessRunner(win)
    runner.setup()
    app.attach_window(win)
    return win, runner


def test_window_bind_tray_shares_one_app_tray(fake_platform):
    app = App(message_loop=HeadlessMessageLoop())
    win_a, runner_a = _attach_window(app, "A")
    tray = fake_platform.tray
    runner_b = holder_b = None

    try:
        assert win_a.bind_tray() is True
        assert tray.visible is True
        assert len(tray.init_calls) == 1
        assert [item.text for item in tray.menu_items if not item.separator] == ["A", "退出"]

        win_b, runner_b = _attach_window(app, "B")
        holder_b = win_b
        assert [item.text for item in tray.menu_items if not item.separator] == ["A", "B", "退出"]

        assert win_b.bind_tray() is True
        assert len(tray.init_calls) == 1  # 共享同一图标，不重复 init

        win_b.close()
        assert tray.visible is True  # A 仍绑定，图标保留
        assert [item.text for item in tray.menu_items if not item.separator] == ["A", "退出"]

        win_a.close()
        assert tray.visible is False  # 最后一个绑定窗口释放后隐藏
        assert tray.hide_calls >= 1
    finally:
        runner_a.teardown()
        if runner_b is not None:
            runner_b.teardown()
        if holder_b is not None:
            holder_b.close()
        app.shutdown()


def test_explicit_app_tray_survives_window_release(fake_platform):
    app = App(quit_on_last_window_closed=False, message_loop=HeadlessMessageLoop())
    win, runner = _attach_window(app, "A")
    tray = fake_platform.tray

    try:
        assert app.bind_tray(tooltip="App", menu_items=[]) is True
        assert tray.visible is True
        win.bind_tray()
        win.close()
        assert app.is_shutdown is False
        assert tray.visible is True  # 显式 App 托盘不随窗口释放隐藏
    finally:
        runner.teardown()
        app.shutdown()


def test_pump_once_processes_app_queue(fake_platform):
    app = App(message_loop=HeadlessMessageLoop())
    win, runner = _attach_window(app, "A")
    calls = []

    try:
        app.event_loop.post_event(lambda: calls.append("event"))
        assert app.pump_once() is True
        assert calls == ["event"]
    finally:
        win.close()
        runner.teardown()
        app.shutdown()


def test_title_change_refreshes_tray_menu(fake_platform):
    app = App(quit_on_last_window_closed=False, message_loop=HeadlessMessageLoop())
    win_a, runner_a = _attach_window(app, "A")
    win_b, runner_b = _attach_window(app, "B")
    tray = fake_platform.tray

    try:
        assert win_a.bind_tray() is True
        assert [item.text for item in tray.menu_items if not item.separator] == ["A", "B", "退出"]

        win_a.title = "A2"

        assert [item.text for item in tray.menu_items if not item.separator] == ["A2", "B", "退出"]
    finally:
        runner_a.teardown()
        runner_b.teardown()
        app.shutdown()


def test_show_hide_tray_entry_points(fake_platform):
    app = App(quit_on_last_window_closed=False, message_loop=HeadlessMessageLoop())
    win, runner = _attach_window(app, "A")
    tray = fake_platform.tray

    try:
        assert app.show_tray() is False
        assert app.hide_tray() is False

        assert app.bind_tray(show=False) is True
        assert tray.visible is False

        assert app.show_tray() is True
        assert tray.visible is True
        assert app.show_tray() is True  # 幂等

        assert app.hide_tray() is True
        assert tray.visible is False
        assert app.hide_tray() is True  # 幂等

        # App 托盘已配置但未显示时，Window.bind_tray 按需显示
        assert win.bind_tray() is True
        assert tray.visible is True
    finally:
        runner.teardown()
        app.shutdown()
