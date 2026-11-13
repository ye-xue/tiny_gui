from datetime import date

from tiny_gui.core.events import EventType
from tiny_gui.ui import BoxConstraints, DateTimePicker, Window


class TestDateTimePicker:
    def test_default(self):
        p = DateTimePicker()
        assert p.value == ""
        assert p.placeholder == "选择日期时间"
        assert p.panel_visible is False

    def test_with_value(self):
        p = DateTimePicker(value="2024-06-15 13:45:30")
        assert p.value == "2024-06-15 13:45:30"

    def test_value_without_seconds(self):
        p = DateTimePicker(value="2024-06-15 13:45")
        assert p.value == "2024-06-15 13:45:00"

    def test_value_without_time(self):
        p = DateTimePicker(value="2024-06-15")
        assert p.value == "2024-06-15 00:00:00"

    def test_format_minutes_only(self):
        p = DateTimePicker(value="2024-06-15 13:45", format="YYYY-MM-DD HH:mm")
        assert p.value == "2024-06-15 13:45"

    def test_format_change_updates_value_display(self):
        p = DateTimePicker(value="2024-06-15 13:45:30")
        p.format = "YYYY/MM/DD HH:mm"
        assert p.value == "2024/06/15 13:45"
        p.value = "2024/07/01 08:30"
        assert p.value == "2024/07/01 08:30"

    def test_invalid_value_keeps_previous(self):
        p = DateTimePicker(value="2024-06-15 13:45:30")
        p.value = "不是日期"
        assert p.value == "2024-06-15 13:45:30"

    def test_clear_value(self):
        p = DateTimePicker(value="2024-06-15 13:45:30")
        p.value = ""
        assert p.value == ""

    def test_layout(self):
        p = DateTimePicker()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = p.layout(constraints)
        assert w > 0
        assert h > 0

    def test_size(self):
        small = DateTimePicker(size="small")
        large = DateTimePicker(size="large")
        assert small.effective_height < large.effective_height
        assert small.effective_column_width < large.effective_column_width


class TestDateTimePickerPanel:
    @staticmethod
    def _open(headless_runner, **kwargs):
        picker = DateTimePicker(**kwargs)
        window = Window(title="T", width=600, height=400, children=[picker])
        runner = headless_runner(window)
        runner.pump_frame()
        picker._show_panel()
        runner.pump_frame()
        return picker, window, runner

    def test_open_builds_calendar_and_time_panel(self, headless_runner):
        picker, _, _ = self._open(headless_runner, value="2024-06-15 13:45:30")
        assert picker.panel_visible is True
        assert picker._calendar_panel is not None
        assert picker._time_panel is not None
        assert picker._calendar_panel.selected == date(2024, 6, 15)
        assert (picker._calendar_panel.view_year, picker._calendar_panel.view_month) == (2024, 6)
        # 浮层子树挂载
        assert picker._panel._is_mounted is True
        assert picker._calendar_panel._is_mounted is True
        assert picker._time_panel._is_mounted is True

    def test_panel_renders_calendar_and_time_labels(self, headless_runner):
        """回归：面板须同时绘制日历日期与右侧时间列。"""
        picker, _, runner = self._open(headless_runner, value="2024-06-15 13:47:39")
        ctx = runner.pump_frame()
        assert picker.panel_visible is True
        assert "2024年06月" in ctx.texts()  # 日历标题可见
        assert "47" in ctx.texts()  # 分钟列可见
        assert "39" in ctx.texts()  # 秒列可见

    def test_click_date_keeps_time(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15 13:45:30")
        calendar = picker._calendar_panel
        cell = calendar._cells[calendar._cell_index[date(2024, 6, 20)]]
        x, y = cell.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert picker.value == "2024-06-20 13:45:30"
        assert calendar.selected == date(2024, 6, 20)

    def test_click_time_keeps_date(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15 13:45:30")
        hour_col = picker._time_panel.columns[0]
        row = hour_col._rows[12]
        x, y = row.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert picker.value == "2024-06-15 12:45:30"

    def test_date_pick_without_value_defaults_time(self, headless_runner):
        picker = DateTimePicker()
        window = Window(title="T", width=600, height=400, children=[picker])
        runner = headless_runner(window)
        runner.pump_frame()
        picker._show_panel()
        runner.pump_frame()
        calendar = picker._calendar_panel
        assert calendar is not None
        calendar.set_view(2024, 6)
        runner.pump_frame()
        cell = calendar._cells[calendar._cell_index[date(2024, 6, 10)]]
        x, y = cell.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert picker.value.startswith("2024-06-10 ")

    def test_on_change_fires(self, headless_runner):
        changes = []
        picker, _, runner = self._open(
            headless_runner, value="2024-06-15 13:45:30", on_change=changes.append
        )
        hour_col = picker._time_panel.columns[0]
        row = hour_col._rows[12]
        x, y = row.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert changes == ["2024-06-15 12:45:30"]

    def test_view_navigation(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15 13:45:30")
        calendar = picker._calendar_panel
        calendar._next_month()
        assert (calendar.view_year, calendar.view_month) == (2024, 7)
        calendar._prev_year()
        assert (calendar.view_year, calendar.view_month) == (2023, 7)
        runner.pump_frame()
        assert picker.value == "2024-06-15 13:45:30"

    def test_format_determines_time_columns(self, headless_runner):
        picker, _, _ = self._open(
            headless_runner, value="2024-06-15 13:45", format="YYYY-MM-DD HH:mm"
        )
        assert [c.unit for c in picker._time_panel.columns] == ["hour", "minute"]

    def test_outside_click_closes_panel(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15 13:45:30")
        runner.click(590, 390)
        assert picker.panel_visible is False

    def test_esc_closes_panel(self, headless_runner):
        picker, window, runner = self._open(headless_runner, value="2024-06-15 13:45:30")
        assert window.focus_manager.get_focused() is picker._trigger_input
        runner.dispatch_key(EventType.KEY_DOWN, 27)  # Escape
        assert picker.panel_visible is False

    def test_disabled_cannot_open(self, headless_runner):
        picker, _, _ = self._open(headless_runner, value="2024-06-15 13:45:30", disabled=True)
        assert picker.panel_visible is False

    def test_month_view_persists_after_time_pick(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15 13:45:30")
        picker._calendar_panel._next_month()
        hour_col = picker._time_panel.columns[0]
        row = hour_col._rows[10]
        x, y = row.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert picker.value == "2024-06-15 10:45:30"
        assert (picker._calendar_panel.view_year, picker._calendar_panel.view_month) == (2024, 7)
