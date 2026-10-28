"""Message 服务（O3.2）

- ``window.message.success(...)`` 无需把 ``Message`` 放进树即可使用；
- 视图懒创建一次，挂在 ``"message"`` 命名层；
- 队列 / max_count / duration / 手动关闭与组件版一致；
- 窗口级（跨页面）；窗口关闭清理定时器与服务。
"""

import pytest

from tiny_gui.core import Router
from tiny_gui.ui import Column, RouterView, Text, Window


def _make_window(headless_runner, content=None):
    win = Window(title="message-service", width=400, height=300, child=content)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


class TestMessageServiceBasics:
    def test_shortcuts_without_adding_to_tree(self, headless_runner):
        win, runner = _make_window(headless_runner, Text("content"))

        message_id = win.message.success("保存成功")
        runner.pump_frame()

        view = win.message.view
        assert isinstance(message_id, int)
        assert win.overlay_host.layer_for(view) is not None
        assert win.overlay_host.layer_for(view).name == "message"
        assert view in win.overlays
        assert len(win.message.active_messages) == 1
        assert win.message.active_messages[0]["content"] == "保存成功"
        # 内容区不包含视图
        assert view.parent is not win.overlay_host.base_layer

    def test_view_is_created_once(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.message.success("a")
        view = win.message.view
        win.message.warning("b")
        win.message.error("c")
        win.message.info("d")
        runner.pump_frame()

        assert win.message.view is view
        assert len(win.message.active_messages) == 4
        assert len(win.overlays) == 1  # 一个视图组件

    def test_show_returns_id_and_schedules_timer(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.message.view.max_count = 0
        message_id = win.message.show("带时长", duration=100000)
        runner.pump_frame()

        msg = win.message.active_messages[0]
        assert msg["id"] == message_id
        assert msg["timer_id"] is not None
        assert win.timer_manager.get_active_timer_count() >= 1


class TestQueueSemantics:
    def test_max_count_queue_and_pending(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.message.view.max_count = 2

        first = win.message.show("第一条")
        win.message.show("第二条")
        third = win.message.show("第三条")
        runner.pump_frame()

        assert len(win.message.active_messages) == 2
        assert len(win.message.pending_messages) == 1
        assert win.message.pending_messages[0]["id"] == third

        win.message.close_message(first)
        runner.pump_frame()

        # 关闭第一条后才允许排队项进入活跃列表
        assert all(msg["id"] != first for msg in win.message.active_messages)


class TestManualClose:
    def test_close_removes_message_after_exit(self, headless_runner):
        win, runner = _make_window(headless_runner)
        message_id = win.message.show("手动关闭", duration=100000)
        runner.pump_frame()
        msg = win.message.active_messages[0]
        view = win.message.view

        win.message.close_message(message_id)
        # 退出动画期间保留
        assert msg["_closing"] is True
        assert msg in win.message.active_messages

        # 动画自然结束（on_end）→ 真正移除
        view._finish_close_message(msg)
        runner.pump_frame()

        assert all(m["id"] != message_id for m in win.message.active_messages)

    def test_close_unknown_id_is_silent(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.message.close_message(999999)
        runner.pump_frame()
        assert win.message.active_messages == []


class TestWindowLifecycle:
    def test_window_close_disposes_service_and_timers(self, headless_runner):
        win, runner = _make_window(headless_runner)
        win.message.view.max_count = 0
        win.message.show("关窗口", duration=100000)
        runner.pump_frame()
        assert win.timer_manager.get_active_timer_count() >= 1
        view = win.message.view

        win.close()

        assert win.timer_manager.get_active_timer_count() == 0
        assert win.overlay_host.layer_for(view) is None
        with pytest.raises(RuntimeError):
            win.message.view

    def test_two_windows_are_isolated(self, headless_runner):
        win_a, runner_a = _make_window(headless_runner)
        win_b, runner_b = _make_window(headless_runner)

        win_a.message.success("A")
        runner_a.pump_frame()
        runner_b.pump_frame()

        assert win_a.message.view is not win_b.message.view
        assert len(win_a.message.active_messages) == 1
        assert win_b.message.active_messages == []
        win_b.close()
        win_a.close()


class TestRouteSwitch:
    def test_window_level_message_survives_route_change(self, headless_runner):
        router = Router(
            routes=[
                {"path": "/a", "component": lambda: Column(children=[Text("A")])},
                {"path": "/b", "component": lambda: Column(children=[Text("B")])},
            ],
            initial="/a",
        )
        view = RouterView()
        win = Window(title="message-router", width=400, height=300, child=view, router=router)
        runner = headless_runner(win)
        runner.pump_frame()

        win.message.success("跨页面")
        runner.pump_frame()
        message_view = win.message.view

        router.push("/b")
        runner.pump_frame()

        assert win.overlay_host.layer_for(message_view) is not None
        assert len(win.message.active_messages) == 1
        assert win.message.view is message_view
