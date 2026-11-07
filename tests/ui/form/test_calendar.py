"""公开 Calendar 组件测试。"""

from datetime import date

import pytest

from tiny_gui.core.events import EventType
from tiny_gui.ui import Calendar, Window


def _cell_center(calendar: Calendar, target: date):
    index = calendar._cell_index[target]
    cell = calendar._cells[index]
    ax, ay = cell.get_absolute_position()
    return int(ax + cell.width / 2), int(ay + cell.height / 2)


def test_calendar_exports():
    from tiny_gui.ui import form

    assert form.Calendar is Calendar


def test_value_setter_updates_view_and_selection():
    calendar = Calendar(value=date(2024, 6, 15))
    assert calendar.value == date(2024, 6, 15)
    assert (calendar.view_year, calendar.view_month) == (2024, 6)

    calendar.value = date(2024, 8, 1)
    assert calendar.value == date(2024, 8, 1)
    assert (calendar.view_year, calendar.view_month) == (2024, 8)


def test_min_date_greater_than_max_date_raises():
    with pytest.raises(ValueError):
        Calendar(min_date=date(2024, 6, 20), max_date=date(2024, 6, 10))


def test_click_selects_date_and_fires_on_change(headless_runner):
    changes = []
    calendar = Calendar(value=date(2024, 6, 15), on_change=changes.append)
    window = Window(title="T", width=400, height=400, child=calendar)
    runner = headless_runner(window)
    runner.pump_frame()

    x, y = _cell_center(calendar, date(2024, 6, 18))
    runner.dispatch_mouse(EventType.MOUSE_DOWN, x, y)

    assert changes == [date(2024, 6, 18)]


def test_out_of_range_date_is_not_selectable(headless_runner):
    changes = []
    calendar = Calendar(
        value=date(2024, 6, 15),
        min_date=date(2024, 6, 10),
        max_date=date(2024, 6, 20),
        on_change=changes.append,
    )
    window = Window(title="T", width=400, height=400, child=calendar)
    runner = headless_runner(window)
    runner.pump_frame()

    x, y = _cell_center(calendar, date(2024, 6, 5))
    runner.dispatch_mouse(EventType.MOUSE_DOWN, x, y)
    assert changes == []

    x, y = _cell_center(calendar, date(2024, 6, 15))
    runner.dispatch_mouse(EventType.MOUSE_DOWN, x, y)
    assert changes == [date(2024, 6, 15)]


def test_min_max_setters_refresh_styles(headless_runner):
    calendar = Calendar(value=date(2024, 6, 15))
    window = Window(title="T", width=400, height=400, child=calendar)
    runner = headless_runner(window)
    runner.pump_frame()

    out_of_range = date(2024, 6, 5)
    index = calendar._cell_index[out_of_range]
    calendar.min_date = date(2024, 6, 10)
    assert calendar._is_disabled(out_of_range)
    assert calendar._cell_texts[index].color is not None


def test_theme_switch_keeps_calendar_usable(headless_runner):
    from tiny_gui.theme import theme_manager

    calendar = Calendar(value=date(2024, 6, 15))
    window = Window(title="T", width=400, height=400, child=calendar)
    runner = headless_runner(window)
    runner.pump_frame()

    original = theme_manager.current_theme.name
    theme_manager.set_theme("dark")
    try:
        runner.pump_frame()
        assert calendar.value == date(2024, 6, 15)
        assert calendar._title.font_size == theme_manager.current_theme.font_size_lg
    finally:
        theme_manager.set_theme(original)
