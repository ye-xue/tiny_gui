"""Select / Menu / Picker 迁移到宿主层（O4.3）

- 下拉/面板走 ``OverlayHost.adopt / release / dispose``，不再手工入栈；
- 生命周期绑定触发器：打开 adopt、关闭 release、触发器卸载 dispose；
- 定位 / 键盘 / 外点关闭 / 路由切换行为不回退；
- Menu 多级面板每级一个条目，z 序按打开顺序。
"""

from tiny_gui.core.events import EventType
from tiny_gui.ui import Menu, MenuItem, Select, TimePicker, Window


def _make_window(headless_runner, content=None):
    win = Window(title="dropdown-migration", width=400, height=300, child=content)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


class TestSelect:
    def test_open_uses_popover_layer_and_release_keeps_it(self, headless_runner):
        select = Select(options=[{"label": 'A', "value": 'A'}, {"label": 'B', "value": 'B'}, {"label": 'C', "value": 'C'}])
        win, runner = _make_window(headless_runner, select)
        runner.pump_frame()

        select._open_dropdown()
        runner.pump_frame()
        overlay = select._overlay
        layer = win.overlay_host.layer_for(overlay)
        assert layer is not None and layer.name == "popover"
        assert win.overlay_host._get_entry(overlay).dismiss_on_outside_click is True
        assert overlay.logical_parent is select

        select._close_dropdown()
        runner.pump_frame()
        assert win.overlay_host.contains(overlay) is False
        assert win.overlay_host.layer_for(overlay) is layer  # release 保留层

        select._open_dropdown()
        runner.pump_frame()
        assert win.overlay_host.layer_for(overlay) is layer
        assert win.overlay_host.contains(overlay) is True

    def test_unmount_disposes_dropdown(self, headless_runner):
        select = Select(options=[{"label": 'A', "value": 'A'}])
        win, runner = _make_window(headless_runner, select)
        select._open_dropdown()
        runner.pump_frame()
        overlay = select._overlay

        win.remove_child(select)
        runner.pump_frame()

        assert win.overlay_host.layer_for(overlay) is None
        assert select._overlay is None

    def test_outside_click_closes(self, headless_runner):
        select = Select(options=[{"label": 'A', "value": 'A'}, {"label": 'B', "value": 'B'}])
        win, runner = _make_window(headless_runner, select)
        select._open_dropdown()
        runner.pump_frame()

        runner.dispatch_mouse(EventType.MOUSE_DOWN, 380, 280)
        runner.pump_frame()

        assert select._dropdown_open is False


class TestPicker:
    def test_timepicker_panel_uses_popover_layer(self, headless_runner):
        picker = TimePicker()
        win, runner = _make_window(headless_runner, picker)
        runner.pump_frame()

        picker._show_panel()
        runner.pump_frame()
        overlay = picker._overlay
        layer = win.overlay_host.layer_for(overlay)
        assert layer is not None and layer.name == "popover"

        picker._hide_panel()
        runner.pump_frame()
        assert win.overlay_host.contains(overlay) is False
        assert win.overlay_host.layer_for(overlay) is layer


class TestMenu:
    def test_open_panels_use_popover_layer_and_close_disposes(self, headless_runner):
        menu = Menu(
            items=[
                MenuItem(key="a", label="A", children=[MenuItem(key="a1", label="A1")]),
                MenuItem(key="b", label="B"),
            ]
        )
        win, runner = _make_window(headless_runner, menu)
        runner.pump_frame()

        menu._open_popup(menu.items[0])
        runner.pump_frame()
        controller = menu._overlay
        panels = list(controller._panels)
        assert panels
        assert win.overlay_host.layer_for(panels[0]).name == "popover"

        menu._close_popup()
        runner.pump_frame()
        for panel in panels:
            assert win.overlay_host.layer_for(panel) is None
