"""Dialog 服务（O3.4）

- ``window.dialog.confirm/info/alert`` 返回 ``OverlayHandle``，结果走回调；
- 与自定义 ``Dialog`` 共用 ``"modal"`` 层与 z 序；
- ``owner`` 页面级：页面卸载即销毁；默认 Window 级；
- 窗口关闭清理未关闭对话框。
"""

import pytest

from tiny_gui.ui import Column, Dialog, Text, Window
from tiny_gui.ui.overlay import OverlayHandle
from tiny_gui.ui.services.dialog import DialogService


def _make_window(headless_runner, content=None):
    win = Window(title="dialog-service", width=400, height=300, child=content)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


class TestConfirm:
    def test_confirm_opens_in_modal_layer(self, headless_runner):
        win, runner = _make_window(headless_runner)

        handle = win.dialog.confirm("确认删除？", on_confirm=lambda: None)
        runner.pump_frame()

        assert isinstance(handle, OverlayHandle)
        assert handle.is_open is True
        dialog = handle.component
        assert isinstance(dialog, Dialog)
        layer = win.overlay_host.layer_for(dialog)
        assert layer is not None and layer.name == "modal"
        assert dialog.is_open() is True

    def test_confirm_callbacks_and_close(self, headless_runner):
        win, runner = _make_window(headless_runner)
        events = []
        handle = win.dialog.confirm(
            "确认？",
            on_confirm=lambda: events.append("confirm"),
            on_cancel=lambda: events.append("cancel"),
            on_close=lambda: events.append("close"),
        )
        runner.pump_frame()
        dialog = handle.component

        dialog._handle_confirm()
        runner.pump_frame()

        assert events == ["confirm", "close"]
        assert dialog.is_open() is False

    def test_cancel_callback(self, headless_runner):
        win, runner = _make_window(headless_runner)
        events = []
        handle = win.dialog.confirm(
            "确认？",
            on_cancel=lambda: events.append("cancel"),
            on_close=lambda: events.append("close"),
        )
        runner.pump_frame()

        handle.component._handle_cancel()
        runner.pump_frame()

        assert events == ["cancel", "close"]


class TestInfoAndAlert:
    def test_info_single_button(self, headless_runner):
        win, runner = _make_window(headless_runner)
        events = []
        handle = win.dialog.info("保存成功", on_confirm=lambda: events.append("ok"))
        runner.pump_frame()

        assert handle.is_open is True
        handle.component._handle_confirm()
        runner.pump_frame()

        assert events == ["ok"]
        assert handle.component.is_open() is False

    def test_alert_uses_info_semantics(self, headless_runner):
        win, runner = _make_window(headless_runner)
        handle = win.dialog.alert("注意")
        runner.pump_frame()

        dialog = handle.component
        assert win.overlay_host.layer_for(dialog).name == "modal"
        assert dialog.confirm_text == "知道了"


class TestModalLayerSharing:
    def test_service_dialog_and_custom_dialog_share_layer(self, headless_runner):
        win, runner = _make_window(headless_runner)
        service_handle = win.dialog.info("服务框")
        custom = Dialog(title="自定义", content="内容")
        custom.show()
        runner.pump_frame()

        service_layer = win.overlay_host.layer_for(service_handle.component)
        custom_layer = win.overlay_host.layer_for(custom)
        assert service_layer is custom_layer
        assert service_layer.children == [service_handle.component, custom]
        assert win.find_component_at(5, 5) is custom  # 后入栈在上


class TestOwnership:
    def test_page_owner_disposed_on_unmount(self, headless_runner):
        page = Column(children=[Text("page")])
        win, runner = _make_window(headless_runner, page)

        handle = win.dialog.confirm("页面级", owner=page)
        runner.pump_frame()
        dialog = handle.component
        assert dialog.logical_parent is page

        win.remove_child(page)
        runner.pump_frame()

        assert win.overlay_host.layer_for(dialog) is None
        assert dialog._is_mounted is False

    def test_default_owner_is_window(self, headless_runner):
        win, runner = _make_window(headless_runner)
        handle = win.dialog.info("窗口级")
        runner.pump_frame()
        assert handle.component.logical_parent is win

    def test_window_close_disposes_open_dialogs(self, headless_runner):
        win, runner = _make_window(headless_runner)
        first = win.dialog.info("一")
        second = win.dialog.confirm("二")
        runner.pump_frame()
        dialogs = [first.component, second.component]

        win.close()

        for dialog in dialogs:
            assert win.overlay_host.layer_for(dialog) is None
            assert dialog._is_mounted is False
        with pytest.raises(RuntimeError):
            win.dialog.info("关闭后")

    def test_two_windows_isolated(self, headless_runner):
        win_a, runner_a = _make_window(headless_runner)
        win_b, runner_b = _make_window(headless_runner)
        win_a.dialog.info("A")
        runner_a.pump_frame()
        runner_b.pump_frame()

        assert win_a.dialog is not win_b.dialog
        assert win_b.overlays == ()
        win_a.close()
        win_b.close()


class TestServiceRegistration:
    def test_service_is_per_window(self, headless_runner):
        win, _runner = _make_window(headless_runner)
        service = win._services.get("dialog")
        assert isinstance(service, DialogService)
        assert service.window is win
