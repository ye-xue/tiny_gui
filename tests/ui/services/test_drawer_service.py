"""Drawer 服务（抽屉命令式入口）

- ``window.drawer.open(child=...)`` 返回 ``OverlayHandle``，落在 ``modal`` 层；
- 四个方向参数透传；关闭后延迟自动销毁；
- 声明式 ``Drawer.default_layer`` 仍为 None（不影响内联用法）。
"""

import pytest

from tiny_gui.ui import Drawer, Text, Window
from tiny_gui.ui.enums import DrawerDirection
from tiny_gui.ui.overlay import OverlayHandle
from tiny_gui.ui.overlay.component import COMMAND_DESTROY_DELAY_MS
from tiny_gui.ui.services.drawer import DrawerService


def _make_window(headless_runner, content=None):
    win = Window(title="drawer-service", width=400, height=300, child=content)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


@pytest.fixture
def capture_timer(win, monkeypatch):
    captured = {}

    def fake_set_timer(callback, interval_ms, priority=None):
        captured["callback"] = callback
        captured["interval_ms"] = interval_ms
        return 1

    monkeypatch.setattr(win.timer_manager, "set_timer", fake_set_timer)
    return captured


@pytest.fixture
def win(headless_runner):
    w, _ = _make_window(headless_runner)
    return w


class TestOpen:
    def test_opens_in_modal_layer(self, win):
        content = Text(text="抽屉内容")
        handle = win.drawer.open(child=content, title="设置")

        assert isinstance(handle, OverlayHandle)
        drawer = handle.component
        assert isinstance(drawer, Drawer)
        assert drawer.title == "设置"
        assert drawer._child is content
        assert drawer._is_mounted is True
        assert drawer.visible is True
        assert drawer in list(win.overlays)

        layer = win.overlay_host.layer_for(drawer)
        assert layer is not None and layer.name == "modal"
        entry = win.overlay_host._get_entry(drawer)
        assert entry is not None
        assert entry.barrier is True

    @pytest.mark.parametrize(
        "direction,expected",
        [
            ("left", DrawerDirection.LEFT),
            ("right", DrawerDirection.RIGHT),
            ("top", DrawerDirection.TOP),
            ("bottom", DrawerDirection.BOTTOM),
        ],
    )
    def test_direction_forwarded(self, win, direction, expected):
        handle = win.drawer.open(child=Text(text="内容"), direction=direction)
        assert handle.component.direction is expected

    def test_mask_options_forwarded(self, win):
        handle = win.drawer.open(
            child=Text(text="内容"),
            show_mask=False,
            close_on_mask=False,
        )
        drawer = handle.component
        assert drawer.show_mask is False
        assert drawer.close_on_mask is False

    def test_declarative_default_layer_unchanged(self):
        assert Drawer.default_layer is None


class TestCloseAndDestroy:
    def test_close_fires_callback_and_destroys(self, win, capture_timer):
        closed = []
        handle = win.drawer.open(
            child=Text(text="内容"),
            on_close=lambda: closed.append(1),
        )
        drawer = handle.component

        drawer.hide()
        assert closed == [1]
        assert capture_timer["interval_ms"] == COMMAND_DESTROY_DELAY_MS

        capture_timer["callback"]()
        assert win.overlay_host.layer_for(drawer) is None
        assert drawer._is_mounted is False
        assert drawer not in list(win.overlays)

    def test_handle_close_path(self, win, capture_timer):
        handle = win.drawer.open(child=Text(text="内容"))
        drawer = handle.component

        handle.close()
        assert drawer._visible is False
        assert handle.is_adopted is False

        capture_timer["callback"]()
        assert win.overlay_host.layer_for(drawer) is None


class TestLifecycle:
    def test_window_close_disposes_open_drawers(self, headless_runner):
        win, _runner = _make_window(headless_runner)
        first = win.drawer.open(child=Text(text="一"))
        second = win.drawer.open(child=Text(text="二"), direction="left")
        drawers = [first.component, second.component]

        win.close()

        for drawer in drawers:
            assert win.overlay_host.layer_for(drawer) is None
            assert drawer._is_mounted is False
        with pytest.raises(RuntimeError):
            win.drawer.open(child=Text(text="关闭后"))

    def test_service_is_per_window(self, headless_runner):
        win, _runner = _make_window(headless_runner)
        service = win._services.get("drawer")
        assert isinstance(service, DrawerService)
        assert service.window is win
