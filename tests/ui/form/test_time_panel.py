"""公开 TimePanel 组件测试。"""

from datetime import time

from tiny_gui.ui import TimePanel


def test_time_panel_exports():
    from tiny_gui.ui import form

    assert form.TimePanel is TimePanel


def test_default_format_has_three_columns():
    panel = TimePanel(value=time(13, 45, 30))
    assert [column.unit for column in panel.columns] == ["hour", "minute", "second"]
    assert panel.value == time(13, 45, 30)


def test_format_controls_columns():
    assert [c.unit for c in TimePanel(format="HH:mm").columns] == ["hour", "minute"]
    assert [c.unit for c in TimePanel(format="hh:mm A").columns] == [
        "hour",
        "minute",
        "period",
    ]


def test_show_seconds_override():
    panel = TimePanel(value=time(13, 45, 30), format="HH:mm:ss", show_seconds=False)
    assert [c.unit for c in panel.columns] == ["hour", "minute"]


def test_value_setter_moves_selection():
    panel = TimePanel(value=time(8, 0, 0))
    panel.value = time(22, 30, 0)
    assert panel.value == time(22, 30, 0)
    assert panel.columns[0]._selected == 22
    assert panel.columns[1]._selected == 30


def test_pick_fires_on_change_with_time():
    changes = []
    panel = TimePanel(value=time(8, 0, 0), on_change=changes.append)
    panel.columns[0]._pick(11)
    assert panel.value == time(11, 0, 0)
    assert changes == [time(11, 0, 0)]


def test_12h_period_pick_converts_to_24h():
    changes = []
    panel = TimePanel(value=time(13, 0, 0), format="hh:mm A", on_change=changes.append)
    period_column = panel.columns[2]
    assert period_column._selected == 1
    period_column._pick(0)
    assert panel.value == time(1, 0, 0)
    assert changes == [time(1, 0, 0)]


def test_steps_limit_candidates():
    panel = TimePanel(value=time(0, 0, 0), hour_step=6, minute_step=15, show_seconds=False)
    assert list(panel.columns[0]._values) == [0, 6, 12, 18]
    assert list(panel.columns[1]._values) == [0, 15, 30, 45]


def test_theme_switch_preserves_value(headless_runner):
    from tiny_gui.theme import theme_manager
    from tiny_gui.ui import Window

    panel = TimePanel(value=time(13, 45, 30))
    window = Window(title="T", width=400, height=400, child=panel)
    runner = headless_runner(window)
    runner.pump_frame()

    original = theme_manager.current_theme.name
    theme_manager.set_theme("dark")
    try:
        runner.pump_frame()
        assert panel.value == time(13, 45, 30)
        assert len(panel.columns) == 3
        assert panel.columns[0]._selected == 13
    finally:
        theme_manager.set_theme(original)
