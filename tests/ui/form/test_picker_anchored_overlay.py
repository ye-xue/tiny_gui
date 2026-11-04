"""Picker 锚定浮层回归（T2.4）：面板尺寸 / resize / 边缘翻转 / 外点关闭。"""

from tiny_gui.core.events import EventType
from tiny_gui.ui import Container, Padding, TimePicker, Window


def _open(headless_runner, window, picker):
    runner = headless_runner(window)
    runner.pump_frame()
    picker._show_panel()
    runner.pump_frame()
    return runner


class TestPickerAnchoredOverlay:
    def test_panel_is_content_sized_and_anchored_below_trigger(self, headless_runner):
        picker = TimePicker(value="08:00:30", format="HH:mm")
        holder = Padding(padding=(20, 0, 0, 0), child=picker)
        window = Window(title="picker", width=500, height=400, children=[holder])
        _open(headless_runner, window, picker)

        panel = picker._panel
        overlay = picker._overlay
        anchor_x, anchor_y = picker.get_absolute_position()
        assert (overlay.offset_x, overlay.offset_y) == (
            anchor_x,
            anchor_y + picker.effective_height + picker.GAP,
        )
        # 浮层矩形 = 面板矩形（不再铺满窗口）
        assert overlay.width == panel.width
        assert overlay.height == panel.height
        assert overlay.width < window.width
        assert overlay.height < window.height
        assert panel.width == 2 * picker.effective_column_width

    def test_resize_repositions_and_flips_panel(self, headless_runner):
        picker = TimePicker(value="08:00:30", format="HH:mm")
        holder = Padding(padding=(20, 200, 0, 0), child=picker)
        window = Window(title="picker", width=500, height=450, children=[holder])
        runner = _open(headless_runner, window, picker)

        panel = picker._panel
        overlay = picker._overlay
        assert overlay.offset_y == 200 + picker.effective_height + picker.GAP

        # 下方空间不足、上方足够 → 翻转到触发器上方
        runner.resize(500, 400)
        runner.pump_frame()

        assert picker.panel_visible is True
        assert overlay.offset_y + overlay.height <= 200
        assert overlay.offset_x == 20
        assert panel.height == overlay.height

    def test_resize_clamps_panel_into_window(self, headless_runner):
        picker = TimePicker(value="08:00:30", format="HH:mm")
        window = Window(title="picker", width=500, height=400, children=[picker])
        runner = _open(headless_runner, window, picker)

        panel = picker._panel
        overlay = picker._overlay
        runner.resize(120, 400)
        runner.pump_frame()

        assert panel.width <= 120 - 2 * picker.PANEL_MARGIN + 1e-6
        assert overlay.offset_x >= picker.PANEL_MARGIN

    def test_panel_follows_trigger_movement(self, headless_runner):
        picker = TimePicker(value="08:00:30", format="HH:mm")
        holder = Padding(padding=(20, 20, 0, 0), child=picker)
        window = Window(title="picker", width=500, height=400, children=[holder])
        runner = _open(headless_runner, window, picker)

        panel = picker._panel
        overlay = picker._overlay
        old_offset = (overlay.offset_x, overlay.offset_y)
        holder.padding = (120, 80, 0, 0)
        runner.pump_frame()

        assert (overlay.offset_x, overlay.offset_y) != old_offset
        assert overlay.offset_x == 120
        assert overlay.offset_y == 80 + picker.effective_height + picker.GAP
        assert panel.height == overlay.height

    def test_outside_click_closes_panel_and_passes_through(self, headless_runner):
        picker = TimePicker(value="08:00:30", format="HH:mm")
        content = Container(width=500, height=400)
        content_downs = []
        content.on(EventType.MOUSE_DOWN, lambda event: content_downs.append("down"))
        window = Window(title="picker", width=500, height=400, children=[content, picker])
        runner = _open(headless_runner, window, picker)

        assert picker.panel_visible is True
        runner.dispatch_mouse(EventType.MOUSE_DOWN, 490, 390)

        assert picker.panel_visible is False
        # 默认放行：关闭面板的同一击继续落到下层内容
        assert content_downs == ["down"]
        runner.pump_frame()
        assert picker._overlay.visible is False

    def test_click_inside_panel_does_not_close(self, headless_runner):
        picker = TimePicker(value="08:00:30", format="HH:mm")
        window = Window(title="picker", width=500, height=400, children=[picker])
        runner = _open(headless_runner, window, picker)

        panel = picker._panel
        runner.click(int(panel.x) + 5, int(panel.y) + 5)

        assert picker.panel_visible is True
