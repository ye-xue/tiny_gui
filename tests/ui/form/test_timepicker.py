from datetime import time as dt_time

from tiny_gui import create_signal
from tiny_gui.core.events import EventType
from tiny_gui.ui import BoxConstraints, TimePicker, Window


class TestTimePicker:
    def test_default(self):
        p = TimePicker()
        assert p.value == ""
        assert p.placeholder == "选择时间"
        assert p.enabled is True
        assert p.panel_visible is False

    def test_with_value(self):
        p = TimePicker(value="13:45:30")
        assert p.value == "13:45:30"

    def test_value_without_seconds_normalized(self):
        p = TimePicker(value="13:45")
        assert p.value == "13:45:00"

    def test_format_12h(self):
        p = TimePicker(value="13:45:30", format="hh:mm:ss A")
        assert p.value == "01:45:30 PM"

    def test_format_python_strftime_compatible(self):
        p = TimePicker(value="13:45:30", format="%H:%M")
        assert p.value == "13:45"

    def test_format_change_updates_value_display(self):
        p = TimePicker(value="13:45:30")
        p.format = "hh:mm A"
        assert p.value == "01:45 PM"
        p.value = "01:45 PM"
        assert p.value == "01:45 PM"

    def test_invalid_value_keeps_previous(self):
        p = TimePicker(value="13:45:30")
        p.value = "不是时间"
        assert p.value == "13:45:30"

    def test_clear_value(self):
        p = TimePicker(value="13:45:30")
        p.value = ""
        assert p.value == ""

    def test_placeholder(self):
        p = TimePicker(placeholder="请选择")
        assert p.placeholder == "请选择"

    def test_size(self):
        small = TimePicker(size="small")
        large = TimePicker(size="large")
        assert small.effective_height < large.effective_height
        assert small.effective_font_size < large.effective_font_size
        assert small.effective_column_width < large.effective_column_width

    def test_step_validation(self):
        p = TimePicker(hour_step=0, minute_step=-5, second_step=3)
        assert p.hour_step == 1
        assert p.minute_step == 1
        assert p.second_step == 3

    def test_layout(self):
        p = TimePicker()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = p.layout(constraints)
        assert w > 0
        assert h > 0
        assert h == p.effective_height

    def test_reactive_value_binding(self):
        value, set_value = create_signal("13:45:30")
        p = TimePicker(value=value)
        assert p.value == "13:45:30"
        set_value("01:02:03")
        assert p.value == "01:02:03"


class TestTimePickerPanel:
    @staticmethod
    def _open(headless_runner, **kwargs):
        picker = TimePicker(**kwargs)
        window = Window(title="T", width=500, height=400, children=[picker])
        runner = headless_runner(window)
        runner.pump_frame()
        picker._show_panel()
        runner.pump_frame()
        return picker, window, runner

    def test_open_builds_three_columns(self, headless_runner):
        picker, _, _ = self._open(headless_runner, value="08:00:30")
        assert picker.panel_visible is True
        panel = picker._panel.children[0]
        assert len(panel.columns) == 3
        assert picker._time_panel is panel
        # 面板子树随浮层挂载（request_repaint 不被挂载守卫吞掉）
        assert picker._panel._is_mounted is True
        assert panel._is_mounted is True

    def test_panel_renders_time_labels(self, headless_runner):
        """回归：TimePanel 为普通 Component，须显式绘制子组件，否则时间列不可见。"""
        picker, _, runner = self._open(headless_runner, value="13:47:39")
        ctx = runner.pump_frame()
        assert picker.panel_visible is True
        assert "47" in ctx.texts()  # 分钟列可见
        assert "39" in ctx.texts()  # 秒列可见

    def test_format_determines_columns(self, headless_runner):
        picker, _, _ = self._open(headless_runner, value="13:45", format="HH:mm")
        panel = picker._panel.children[0]
        assert len(panel.columns) == 2
        assert [c.unit for c in panel.columns] == ["hour", "minute"]

    def test_12h_columns_include_period(self, headless_runner):
        picker, _, _ = self._open(headless_runner, value="13:45", format="hh:mm A")
        panel = picker._panel.children[0]
        assert [c.unit for c in panel.columns] == ["hour", "minute", "period"]
        hour_col = panel.columns[0]
        assert hour_col._selected == 1  # 13:45 → 01 PM
        period_col = panel.columns[2]
        assert period_col._selected == 1

    def test_initial_selection_and_scroll(self, headless_runner):
        picker, _, _ = self._open(headless_runner, value="12:30:45")
        panel = picker._panel.children[0]
        assert panel.columns[0]._selected == 12
        assert panel.columns[1]._selected == 30
        assert panel.columns[2]._selected == 45
        # 选中项自动滚动到可见区域
        hour_list = panel.columns[0]._list
        assert hour_list.scroll_offset > 0

    def test_click_hour_commits_value(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="08:00:30")
        panel = picker._panel.children[0]
        row = panel.columns[0]._rows[10]
        x, y = row.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert picker.value == "10:00:30"
        # 即时提交后面板保持打开
        assert picker.panel_visible is True

    def test_click_period_converts_12h(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="01:00:00", format="hh:mm:ss A")
        panel = picker._panel.children[0]
        period_col = panel.columns[3]
        pm_row = period_col._rows[1]
        x, y = pm_row.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert picker.value == "01:00:00 PM"

    def test_on_change_fires_with_formatted_value(self, headless_runner):
        changes = []
        picker, _, runner = self._open(headless_runner, value="08:00:30", on_change=changes.append)
        panel = picker._panel.children[0]
        row = panel.columns[1]._rows[2]
        x, y = row.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert changes == ["08:02:30"]

    def test_selection_highlight_moves(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="08:00:30")
        panel = picker._panel.children[0]
        hour_col = panel.columns[0]
        row = hour_col._rows[10]
        x, y = row.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert hour_col._selected == 10

    def test_wheel_scrolls_column_and_relayouts(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="00:00:00")
        picker._on_time_change(dt_time(0, 0, 0))
        panel = picker._panel.children[0]
        hour_list = panel.columns[0]._list
        assert hour_list.max_scroll > 0
        row0 = panel.columns[0]._rows[0]
        x, y = row0.get_absolute_position()
        runner.dispatch_mouse(EventType.MOUSE_WHEEL, int(x) + 5, int(y) + 5, wheel_delta=-120)
        assert hour_list.scroll_offset > 0
        # 滚动后由正常 layout pass 重排子项 offset（浮层不再手工重布局）
        runner.pump_frame()
        assert panel.columns[0]._rows[0].offset_y < 0

    def test_outside_click_closes_panel(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="08:00:30")
        runner.click(490, 390)
        assert picker.panel_visible is False

    def test_esc_closes_panel(self, headless_runner):
        picker, window, runner = self._open(headless_runner, value="08:00:30")
        assert window.focus_manager.get_focused() is picker._trigger_input
        runner.dispatch_key(EventType.KEY_DOWN, 27)  # Escape
        assert picker.panel_visible is False

    def test_trigger_click_opens_panel(self, headless_runner):
        picker = TimePicker(value="08:00:30")
        window = Window(title="T", width=500, height=400, children=[picker])
        runner = headless_runner(window)
        runner.pump_frame()
        runner.click(20, 10)
        assert picker.panel_visible is True

    def test_disabled_cannot_open(self, headless_runner):
        picker, _, _ = self._open(headless_runner, disabled=True)
        assert picker.panel_visible is False

    def test_format_change_while_open_rebuilds_panel(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="08:00:30")
        picker.format = "hh:mm A"
        runner.pump_frame()
        panel = picker._panel.children[0]
        assert [c.unit for c in panel.columns] == ["hour", "minute", "period"]
        assert picker.panel_visible is True

    def test_hover_highlights_row(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="08:00:30")
        hour_col = picker._panel.children[0].columns[0]
        row = hour_col._rows[10]
        x, y = row.get_absolute_position()
        runner.dispatch_mouse(EventType.MOUSE_MOVE, int(x) + 5, int(y) + 5)
        assert hour_col._hovered_value == 10

    def test_panel_flips_above_when_near_window_bottom(self, headless_runner):
        from tiny_gui.ui import Column, SizedBox

        picker = TimePicker(value="08:00:30")
        window = Window(
            title="T",
            width=500,
            height=260,
            children=[Column(children=[SizedBox(height=200), picker])],
        )
        runner = headless_runner(window)
        runner.pump_frame()
        picker._show_panel()
        runner.pump_frame()
        assert picker.panel_visible is True
        # 下方空间不足，面板翻转到触发器上方
        assert picker._panel.offset_y < picker.get_absolute_position()[1]
