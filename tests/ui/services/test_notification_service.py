"""Notification 服务（O3.2）

- ``window.notification.notify(title=..., body=...)`` 无需把视图放进树；
- 视图懒创建一次，挂在 ``"notification"`` 命名层；
- ``add_item`` / ``close`` / ``clear`` / max_count / duration 与组件版一致；
- 窗口关闭清理定时器与服务，不触发用户 ``on_close``。
"""

import pytest

from tiny_gui.ui import Text, Window
from tiny_gui.ui.enums import MessageType
from tiny_gui.ui.feedback.notification import NotificationItem


def _make_window(headless_runner):
    win = Window(title="notification-service", width=400, height=300, child=Text("content"))
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


class TestNotificationServiceBasics:
    def test_notify_creates_view_on_notification_layer(self, headless_runner):
        win, runner = _make_window(headless_runner)

        item = win.notification.notify(title="构建完成", body="产物已写入 dist/")
        runner.pump_frame()

        view = win.notification.view
        assert isinstance(item, NotificationItem)
        assert view.parent is not win.overlay_host.base_layer
        layer = win.overlay_host.layer_for(view)
        assert layer is not None and layer.name == "notification"
        assert win.notification.items == [item]
        assert item.title == "构建完成"
        assert item.message == "产物已写入 dist/"
        assert item.type is MessageType.INFO

    def test_view_created_once_and_shared(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.notification.notify(title="a")
        view = win.notification.view
        win.notification.notify(title="b", type="success")
        runner.pump_frame()

        assert win.notification.view is view
        assert [item.title for item in win.notification.items] == ["a", "b"]

    def test_add_item_and_close_by_item(self, headless_runner):
        win, runner = _make_window(headless_runner)
        first = NotificationItem(title="第一条")
        second = NotificationItem(title="第二条")
        win.notification.add_item(first)
        win.notification.add_item(second)
        runner.pump_frame()

        assert win.notification.close(first) is True
        assert win.notification.close(first) is False
        assert [item.title for item in win.notification.items] == ["第二条"]

        win.notification.clear()
        assert win.notification.items == []

    def test_max_count_trims_oldest(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.notification.max_count = 2
        win.notification.notify(title="1")
        win.notification.notify(title="2")
        win.notification.notify(title="3")
        runner.pump_frame()

        assert [item.title for item in win.notification.items] == ["2", "3"]

    def test_clear_removes_all_and_stops_timers(self, headless_runner):
        win, runner = _make_window(headless_runner)
        closed = []
        first = win.notification.notify(title="1", duration=100.0, on_close=lambda: closed.append("1"))
        win.notification.notify(title="2", duration=100.0, on_close=lambda: closed.append("2"))
        runner.pump_frame()
        assert first.timer_id is not None

        win.notification.clear()
        runner.pump_frame()

        assert win.notification.items == []
        assert closed == ["1", "2"]
        assert first.timer_id is None
        assert win.timer_manager.get_active_timer_count() == 0


class TestTimersAndLifecycle:
    def test_duration_schedules_timer(self, headless_runner):
        win, runner = _make_window(headless_runner)
        item = win.notification.notify(title="自动关闭", duration=100.0)
        runner.pump_frame()

        assert item.timer_id is not None
        assert win.timer_manager.get_active_timer_count() >= 1

    def test_auto_close_timeout_removes_item(self, headless_runner, monkeypatch):
        win, runner = _make_window(headless_runner)
        captured = {}
        closed = []

        def fake_set_timer(callback, interval_ms, priority=None):
            captured["callback"] = callback
            captured["interval_ms"] = interval_ms
            return 100

        monkeypatch.setattr(win.timer_manager, "set_timer", fake_set_timer)
        item = win.notification.notify(
            title="自动关闭", duration=1.5, on_close=lambda: closed.append("closed")
        )
        runner.pump_frame()
        assert captured["interval_ms"] == 1500

        captured["callback"]()

        assert win.notification.items == []
        assert closed == ["closed"]
        assert item.timer_id is None

    def test_close_stops_timer(self, headless_runner, monkeypatch):
        win, runner = _make_window(headless_runner)
        killed = []

        monkeypatch.setattr(win.timer_manager, "set_timer", lambda *args, **kwargs: 42)
        monkeypatch.setattr(win.timer_manager, "kill_timer", killed.append)

        item = win.notification.notify(title="手动关闭", duration=100.0)
        runner.pump_frame()
        assert item.timer_id == 42

        assert win.notification.close(item) is True

        assert killed == [42]
        assert item.timer_id is None
        assert win.notification.items == []

    def test_window_close_cleans_timers_without_user_callback(self, headless_runner):
        win, runner = _make_window(headless_runner)
        closed = []
        item = win.notification.notify(
            title="关闭窗口", duration=100.0, on_close=lambda: closed.append("closed")
        )
        runner.pump_frame()
        assert item.timer_id is not None
        view = win.notification.view

        win.close()

        assert closed == []
        assert item.timer_id is None
        assert win.timer_manager.get_active_timer_count() == 0
        assert win.overlay_host.layer_for(view) is None
        with pytest.raises(RuntimeError):
            win.notification.view

    def test_two_windows_isolated(self, headless_runner):
        win_a, runner_a = _make_window(headless_runner)
        win_b, runner_b = _make_window(headless_runner)
        win_a.notification.notify(title="A")
        runner_a.pump_frame()
        runner_b.pump_frame()

        assert win_a.notification.view is not win_b.notification.view
        assert len(win_a.notification.items) == 1
        assert win_b.notification.items == []
        win_a.close()
        win_b.close()
