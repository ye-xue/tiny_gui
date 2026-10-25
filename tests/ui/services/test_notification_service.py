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
        win.notification.view.max_count = 2
        win.notification.notify(title="1")
        win.notification.notify(title="2")
        win.notification.notify(title="3")
        runner.pump_frame()

        assert [item.title for item in win.notification.items] == ["2", "3"]


class TestTimersAndLifecycle:
    def test_duration_schedules_timer(self, headless_runner):
        win, runner = _make_window(headless_runner)
        item = win.notification.notify(title="自动关闭", duration=100.0)
        runner.pump_frame()

        assert item.timer_id is not None
        assert win.timer_manager.get_active_timer_count() >= 1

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
