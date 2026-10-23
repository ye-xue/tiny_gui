from datetime import date

from tiny_gui import create_signal
from tiny_gui.core.events import EventType
from tiny_gui.ui import BoxConstraints, DatePicker, Window


class TestDatePicker:
    def test_default(self):
        d = DatePicker()
        assert d.value == ""
        assert d.placeholder == "选择日期"
        assert d.enabled is True
        assert d.panel_visible is False

    def test_with_value(self):
        d = DatePicker(value="2024-06-15")
        assert d.value == "2024-06-15"

    def test_value_normalized(self):
        d = DatePicker(value="2024-6-5")
        assert d.value == "2024-06-05"

    def test_format_slash(self):
        d = DatePicker(value="2024/06/15", format="YYYY/MM/DD")
        assert d.value == "2024/06/15"

    def test_format_python_strftime_compatible(self):
        d = DatePicker(value="2024-06-15", format="%Y/%m/%d")
        assert d.value == "2024/06/15"

    def test_format_change_updates_value_display(self):
        d = DatePicker(value="2024-06-15")
        d.format = "YYYY/MM/DD"
        assert d.value == "2024/06/15"
        d.value = "2024/07/01"
        assert d.value == "2024/07/01"

    def test_invalid_value_keeps_previous(self):
        d = DatePicker(value="2024-06-15")
        d.value = "不是日期"
        assert d.value == "2024-06-15"

    def test_clear_value(self):
        d = DatePicker(value="2024-06-15")
        d.value = ""
        assert d.value == ""

    def test_placeholder(self):
        d = DatePicker(placeholder="请选择")
        assert d.placeholder == "请选择"

    def test_size(self):
        small = DatePicker(size="small")
        large = DatePicker(size="large")
        assert small.effective_height < large.effective_height
        assert small.effective_font_size < large.effective_font_size

    def test_layout(self):
        d = DatePicker()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w > 0
        assert h > 0
        assert h == d.effective_height

    def test_effective_input_h_backward_compat(self):
        d = DatePicker()
        assert d.effective_input_h == d.effective_height

    def test_reactive_value_binding(self):
        value, set_value = create_signal("2024-06-15")
        d = DatePicker(value=value)
        assert d.value == "2024-06-15"
        set_value("2024-07-01")
        assert d.value == "2024-07-01"


class TestDatePickerPanel:
    @staticmethod
    def _open(headless_runner, **kwargs):
        picker = DatePicker(**kwargs)
        window = Window(title="T", width=600, height=400, children=[picker])
        runner = headless_runner(window)
        runner.pump_frame()
        picker._show_panel()
        runner.pump_frame()
        return picker, window, runner

    def test_open_builds_calendar(self, headless_runner):
        picker, _, _ = self._open(headless_runner, value="2024-06-15")
        assert picker.panel_visible is True
        assert picker._calendar_panel is not None
        assert picker._calendar_panel.selected == date(2024, 6, 15)
        assert (picker._calendar_panel.view_year, picker._calendar_panel.view_month) == (2024, 6)
        # 浮层子树随入栈挂载
        assert picker._panel._is_mounted is True
        assert picker._calendar_panel._is_mounted is True

    def test_panel_renders_calendar(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15")
        ctx = runner.pump_frame()
        assert "2024年06月" in ctx.texts()
        assert "15" in ctx.texts()

    def test_click_date_commits_and_closes(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15")
        calendar = picker._calendar_panel
        cell = calendar._cells[calendar._cell_index[date(2024, 6, 20)]]
        x, y = cell.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert picker.value == "2024-06-20"
        assert picker.panel_visible is False

    def test_click_date_fires_on_change(self, headless_runner):
        changes = []
        picker, _, runner = self._open(headless_runner, value="2024-06-15", on_change=changes.append)
        calendar = picker._calendar_panel
        cell = calendar._cells[calendar._cell_index[date(2024, 6, 1)]]
        x, y = cell.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert changes == ["2024-06-01"]

    def test_date_pick_without_value(self, headless_runner):
        picker, _, runner = self._open(headless_runner)
        calendar = picker._calendar_panel
        assert calendar is not None
        calendar.set_view(2024, 6)
        runner.pump_frame()
        cell = calendar._cells[calendar._cell_index[date(2024, 6, 10)]]
        x, y = cell.get_absolute_position()
        runner.click(int(x) + 5, int(y) + 5)
        assert picker.value == "2024-06-10"

    def test_view_navigation_does_not_change_value(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15")
        calendar = picker._calendar_panel
        calendar._next_month()
        assert (calendar.view_year, calendar.view_month) == (2024, 7)
        calendar._prev_year()
        assert (calendar.view_year, calendar.view_month) == (2023, 7)
        runner.pump_frame()
        assert picker.value == "2024-06-15"

    def test_reopen_keeps_selected_month(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15")
        picker._calendar_panel._next_month()
        picker._hide_panel()
        runner.pump_frame()
        picker._show_panel()
        runner.pump_frame()
        assert picker._calendar_panel is not None
        assert (picker._calendar_panel.view_year, picker._calendar_panel.view_month) == (2024, 7)
        assert picker._calendar_panel.selected == date(2024, 6, 15)

    def test_outside_click_closes_panel(self, headless_runner):
        picker, _, runner = self._open(headless_runner, value="2024-06-15")
        runner.click(590, 390)
        assert picker.panel_visible is False

    def test_esc_closes_panel(self, headless_runner):
        picker, window, runner = self._open(headless_runner, value="2024-06-15")
        assert window.focus_manager.get_focused() is picker
        runner.dispatch_key(EventType.KEY_DOWN, 27)  # Escape
        assert picker.panel_visible is False

    def test_trigger_click_opens_panel(self, headless_runner):
        picker = DatePicker(value="2024-06-15")
        window = Window(title="T", width=600, height=400, children=[picker])
        runner = headless_runner(window)
        runner.pump_frame()
        runner.click(20, 10)
        assert picker.panel_visible is True

    def test_disabled_cannot_open(self, headless_runner):
        picker, _, _ = self._open(headless_runner, value="2024-06-15", enabled=False)
        assert picker.panel_visible is False


class TestDatePickerTriggerTheme:
    """trigger（含日历图标）的颜色是构建时快照：切主题后必须同步"""

    def test_trigger_and_icon_follow_theme_after_switch(self):
        from tiny_gui.theme import theme_manager

        d = DatePicker()
        d.mount()
        original = theme_manager.current_theme.name
        try:
            theme_manager.set_theme("dark")
            dark = theme_manager.current_theme
            assert d._trigger.bg_color == dark.bg_container
            assert d._trigger.border_color == dark.border
            assert d._trigger_icon.color == dark.text_quaternary
            assert d._trigger_text.effective_color == dark.text_placeholder
        finally:
            theme_manager.set_theme(original)
            d.unmount()

    def test_hover_border_is_primary(self):
        from tiny_gui.theme import theme_manager

        d = DatePicker()
        d._hovered = True
        d._sync_trigger()
        assert d._trigger.border_color == theme_manager.current_theme.primary

    def test_listener_removed_on_unmount(self):
        from tiny_gui.theme import theme_manager

        d = DatePicker()
        d.mount()
        assert d._on_theme_changed in theme_manager._listeners
        d.unmount()
        assert d._on_theme_changed not in theme_manager._listeners
