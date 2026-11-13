"""RangePicker 区间选择测试。"""

from datetime import date

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Form, FormItem, RangePicker, Window
from tiny_gui.ui.form._calendar_panel import Calendar


def _mount(child, width=900, height=620):
    win = Window(title="t", width=width, height=height, children=[child])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


def _weekday_only(day):
    return day.weekday() >= 5


class TestRangeValue:
    def test_value_parsing_and_format(self):
        picker = RangePicker(value=("2024-06-01", "2024-06-10"))
        assert picker.value == ("2024-06-01", "2024-06-10")
        assert picker.start_date == date(2024, 6, 1)
        assert picker.end_date == date(2024, 6, 10)
        assert picker.has_value()

    def test_reversed_value_swapped(self):
        picker = RangePicker(value=("2024-06-10", "2024-06-01"))
        assert picker.value == ("2024-06-01", "2024-06-10")

    def test_custom_format(self):
        picker = RangePicker(format="DD/MM/YYYY", value=("01/06/2024", "10/06/2024"))
        assert picker.value == ("01/06/2024", "10/06/2024")
        assert picker.start_date == date(2024, 6, 1)

    def test_empty_value(self):
        picker = RangePicker()
        assert picker.value == ("", "")
        assert not picker.has_value()


class TestRangeSelection:
    def test_two_step_selection(self):
        changes = []
        picker = RangePicker(on_change=lambda start, end: changes.append((start, end)))
        _, runner = _mount(picker)
        try:
            picker._open_panel()
            assert picker.panel_visible
            assert len(picker._calendars) == 2

            picker._on_calendar_pick(date(2024, 6, 5))
            assert picker.value == ("2024-06-05", "")
            assert picker.panel_visible
            assert picker._calendars[0]._range_start == date(2024, 6, 5)

            picker._on_calendar_pick(date(2024, 6, 20))
            assert picker.value == ("2024-06-05", "2024-06-20")
            assert picker.panel_visible is False
            assert changes == [("2024-06-05", "2024-06-20")]
        finally:
            runner.teardown()

    def test_second_pick_before_start_swaps(self):
        picker = RangePicker()
        _, runner = _mount(picker)
        try:
            picker._open_panel()
            picker._on_calendar_pick(date(2024, 6, 20))
            picker._on_calendar_pick(date(2024, 6, 5))
            assert picker.value == ("2024-06-05", "2024-06-20")
        finally:
            runner.teardown()

    def test_presets_apply_and_close(self):
        changes = []
        picker = RangePicker(
            presets=[{"label": "六月上旬", "value": (date(2024, 6, 1), date(2024, 6, 10))}],
            on_change=lambda start, end: changes.append((start, end)),
        )
        _, runner = _mount(picker)
        try:
            picker._open_panel()
            picker._apply_preset(picker.presets[0])
            assert picker.value == ("2024-06-01", "2024-06-10")
            assert picker.panel_visible is False
            assert changes == [("2024-06-01", "2024-06-10")]
        finally:
            runner.teardown()

    def test_invalid_presets_rejected(self):
        try:
            RangePicker(presets=[{"label": "bad", "value": (None, None)}])
        except ValueError:
            pass
        else:  # pragma: no cover
            raise AssertionError("非法 presets 应抛 ValueError")


class TestRangeDisabledDate:
    def test_calendar_rejects_disabled_day(self):
        picker = RangePicker(disabled_date=_weekday_only)
        _, runner = _mount(picker)
        try:
            picker._open_panel()
            left = picker._calendars[0]
            saturday = date(left.view_year, left.view_month, 1)
            while saturday.weekday() != 5:
                saturday = date(saturday.year, saturday.month, saturday.day + 1)
            assert left._is_disabled(saturday) is True
            index = left._cell_index[saturday]
            left._handle_cell_click(index)
            assert picker.value == ("", "")
        finally:
            runner.teardown()

    def test_datepicker_disabled_date(self):
        from tiny_gui.ui import DatePicker

        picker = DatePicker(disabled_date=_weekday_only)
        assert picker.disabled_date is _weekday_only


class TestRangeInteraction:
    def test_trigger_click_opens_and_closes(self):
        picker = RangePicker()
        _, runner = _mount(picker)
        try:
            runner.click(10, int(picker.effective_height / 2))
            assert picker.panel_visible is True
            runner.pump_frame()
            runner.click(10, int(picker.effective_height / 2))
            assert picker.panel_visible is False
        finally:
            runner.teardown()

    def test_clear_button(self):
        cleared = []
        picker = RangePicker(value=("2024-06-01", "2024-06-10"), on_clear=lambda: cleared.append(True))
        _, runner = _mount(picker)
        try:
            runner.move_mouse(10, 10)
            x, y, size = picker._clear_rect()
            abs_x, abs_y = picker.get_absolute_position()
            assert picker._trigger.clear_visible()
            runner.click(int(abs_x + x + size / 2), int(abs_y + y + size / 2))
            assert picker.value == ("", "")
            assert cleared == [True]
        finally:
            runner.teardown()

    def test_allow_clear_false(self):
        picker = RangePicker(value=("2024-06-01", "2024-06-10"), allow_clear=False)
        _, runner = _mount(picker)
        try:
            runner.move_mouse(10, 10)
            assert picker._trigger.clear_visible() is False
        finally:
            runner.teardown()

    def test_trigger_renders_values_and_placeholder(self):
        picker = RangePicker(value=("2024-06-01", "2024-06-10"))
        _, runner = _mount(picker)
        try:
            ctx = runner.pump_frame()
            assert "2024-06-01" in ctx.texts()
            assert "2024-06-10" in ctx.texts()
            assert "~" in ctx.texts()
        finally:
            runner.teardown()

        empty_picker = RangePicker()
        _, runner = _mount(empty_picker)
        try:
            ctx = runner.pump_frame()
            assert "开始日期" in ctx.texts()
            assert "结束日期" in ctx.texts()
        finally:
            runner.teardown()


class TestRangeCalendarHighlight:
    def test_range_style(self):
        from tiny_gui.theme import theme_manager

        calendar = Calendar(value=date(2024, 6, 1), year=2024, month=6)
        calendar.set_range(date(2024, 6, 5), date(2024, 6, 20))
        middle = calendar._cell_index[date(2024, 6, 10)]
        assert calendar._cells[middle].bg_color == theme_manager.current_theme.primary_bg
        start = calendar._cell_index[date(2024, 6, 5)]
        assert calendar._cells[start].bg_color == theme_manager.current_theme.primary


class TestRangeFormIntegration:
    def test_form_item_collects_range(self):
        picker = RangePicker()
        item = FormItem(
            name="period",
            label="周期",
            rules=[{"required": True, "message": "请选择周期"}],
            child=picker,
        )
        form = Form(children=[item])
        _, runner = _mount(form)
        try:
            picker._open_panel()
            picker._on_calendar_pick(date(2024, 6, 1))
            picker._on_calendar_pick(date(2024, 6, 10))
            assert form.values["period"] == ("2024-06-01", "2024-06-10")
            assert form.validate_fields() == {}

            form.set_field_value("period", ("", ""))
            assert form.validate_fields() == {"period": "请选择周期"}
            assert picker._trigger is not None
        finally:
            runner.teardown()
