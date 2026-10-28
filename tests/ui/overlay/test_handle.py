"""``OverlayHandle`` 与 ``window.show_overlay`` / ``window.overlays``（O2.2）

验收面（TODO O2.2）：

- handle 关闭后可再次 open，dispose 后不可（终态）；
- ``is_open`` = 可见（组件 hide 后为 False），``is_adopted`` = 仍在层内（release 后为 False）；
- handle 顺序操作只影响所在命名层（不跨 band）；
- ``window.overlays`` 与宿主层一致（z 序）；
- 嵌套 host 内声明的组件被 ``window.show_overlay`` 跨宿主采用时抛错；
- 不再需要手工入栈。
"""

import inspect

import pytest

from tiny_gui.ui import Container, Window
from tiny_gui.ui.overlay import OverlayHandle


def _make_window(headless_runner, content=None):
    win = Window(title="handle", width=320, height=240, child=content)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


class TestHandleLifecycle:
    def test_handle_identity_and_open_state(self, headless_runner):
        win, _runner = _make_window(headless_runner)
        panel = Container(width=20, height=20)
        handle = win.show_overlay(panel, layer="tooltip")

        assert isinstance(handle, OverlayHandle)
        assert handle.component is panel
        assert handle.is_open is True
        assert handle.is_adopted is True
        assert win.overlays == (panel,)

        handle.close()
        assert handle.is_open is False
        assert handle.is_adopted is False
        assert win.overlays == ()
        # release 保留层内实例
        assert win.overlay_host.layer_for(panel) is not None

    def test_hide_without_release_keeps_adopted(self, headless_runner):
        win, runner = _make_window(headless_runner)
        panel = Container(width=20, height=20)
        handle = win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()

        panel.visible = False  # 组件级隐藏（非 OverlayComponent 的等价写法）
        runner.pump_frame()

        # 组件级 hide 只切可见性：仍在层内（is_adopted），但不再可见（is_open）
        assert handle.is_open is False
        assert handle.is_adopted is True
        assert win.overlays == (panel,)

    def test_close_then_reopen_reuses_instance_and_layer(self, headless_runner):
        win, runner = _make_window(headless_runner)
        panel = Container(width=20, height=20)
        handle = win.show_overlay(panel, layer="tooltip")
        layer = win.overlay_host.layer_for(panel)
        handle.close()

        handle = win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()

        assert handle.is_open is True
        assert win.overlay_host.layer_for(panel) is layer
        assert win.overlays == (panel,)

    def test_dispose_is_terminal(self, headless_runner):
        win, _runner = _make_window(headless_runner)
        panel = Container(width=20, height=20)
        handle = win.show_overlay(panel, layer="tooltip")

        handle.dispose()
        assert handle.is_open is False
        assert win.overlay_host.layer_for(panel) is None

        with pytest.raises(RuntimeError):
            win.show_overlay(panel, layer="tooltip")

        # 幂等：重复 dispose 不抛错
        handle.dispose()

    def test_reopen_keeps_placement(self, headless_runner):
        from tiny_gui.ui.overlay import OverlayPlacement

        win, runner = _make_window(headless_runner)
        anchor = Container(width=40, height=20)
        win.add_child(anchor)
        panel = Container(width=60, height=30)
        placement = OverlayPlacement(anchor=anchor)
        handle = win.show_overlay(panel, layer="popover", placement=placement)
        runner.pump_frame()
        before = (panel.offset_x, panel.offset_y)

        handle.close()
        win.show_overlay(panel, layer="popover", placement=placement)
        runner.pump_frame()

        assert (panel.offset_x, panel.offset_y) == before


class TestHandleOrdering:
    def test_to_front_only_affects_its_layer(self, headless_runner):
        win, runner = _make_window(headless_runner)
        modal = Container(width=50, height=50)
        first = Container(width=50, height=50)
        second = Container(width=50, height=50)
        modal_handle = win.show_overlay(modal, layer="modal")
        win.show_overlay(first, layer="tooltip")
        second_handle = win.show_overlay(second, layer="tooltip")
        runner.pump_frame()

        # tooltip 在 modal 之上（band），to_front 不改变跨 band 顺序
        assert win.find_component_at(5, 5) is second
        modal_handle.to_front()
        runner.pump_frame()
        assert win.find_component_at(5, 5) is second

        # 层内顺序：second 置底后 first 命中
        second_handle.to_back()
        runner.pump_frame()
        tooltip_layer = win.overlay_host.layer_for(first)
        assert tooltip_layer.children == [second, first]
        assert win.find_component_at(5, 5) is first

    def test_overlays_order_matches_host_layers(self, headless_runner):
        win, runner = _make_window(headless_runner)
        tooltip = Container(width=40, height=40)
        modal = Container(width=40, height=40)
        win.show_overlay(tooltip, layer="tooltip")
        win.show_overlay(modal, layer="modal")
        runner.pump_frame()

        assert win.overlays == (modal, tooltip)
        expected = [
            component
            for layer in win.overlay_host.layers
            for component in layer.children
            if win.overlay_host._get_entry(component) is not None
        ]
        assert list(win.overlays) == expected


class TestCrossHost:
    def test_nested_host_declared_component_cannot_be_adopted_by_window(self, headless_runner):
        from tiny_gui.ui.overlay import OverlayHost

        win, runner = _make_window(headless_runner)
        inner_host = OverlayHost()
        win.add_child(inner_host)
        runner.pump_frame()

        panel = Container(width=20, height=20)
        inner_host.adopt(panel, layer="modal")
        runner.pump_frame()

        with pytest.raises(ValueError):
            win.show_overlay(panel, layer="tooltip")
        # 不静默搬移：仍在原宿主层内
        assert inner_host.layer_for(panel) is not None


class TestNoManualPush:
    def test_show_overlay_signature_has_no_index(self):
        params = inspect.signature(Window.show_overlay).parameters
        assert "index" not in params
        for name in ("component", "layer", "placement", "barrier", "dismiss_on_outside_click", "owner"):
            assert name in params

    def test_window_has_no_hide_or_dispose_overlay(self):
        assert not hasattr(Window, "hide_overlay")
        assert not hasattr(Window, "dispose_overlay")

    def test_custom_component_shown_without_manual_push(self, headless_runner):
        win, runner = _make_window(headless_runner)

        class _Panel(Container):
            pass

        panel = _Panel(width=30, height=30)
        handle = win.show_overlay(panel, layer="popover")
        runner.pump_frame()

        assert handle.is_open is True
        assert win.overlays == (panel,)
