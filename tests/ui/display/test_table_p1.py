"""Table P1：size / expandable / 右冻结 / rowClassName / onRow 测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Table, TableColumn, Text, Window


def _rows(count=12):
    return [
        {"key": str(i), "name": f"row-{i}", "age": i, "status": "bad" if i % 3 == 0 else "ok"}
        for i in range(count)
    ]


def _columns():
    return [
        TableColumn("name", "Name", width=140),
        TableColumn("age", "Age", width=80, sorter=True),
        TableColumn("status", "Status", width=120),
    ]


def _mount(table, width=700, height=480):
    win = Window(title="t", width=width, height=height, children=[table])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestTableSize:
    def test_size_presets(self):
        small = Table(columns=_columns(), data_source=_rows(), size="small")
        assert (small.row_height, small.header_height) == (32.0, 36.0)
        medium = Table(columns=_columns(), data_source=_rows())
        assert (medium.row_height, medium.header_height) == (40.0, 44.0)
        large = Table(columns=_columns(), data_source=_rows(), size="large")
        assert (large.row_height, large.header_height) == (48.0, 52.0)

    def test_explicit_heights_survive_size_change(self):
        table = Table(columns=_columns(), data_source=_rows(), row_height=36, size="small")
        table.size = "large"
        assert table.row_height == 36.0
        assert table.header_height == 52.0  # 未显式指定 → 跟随 size

    def test_size_change_updates_defaults(self):
        table = Table(columns=_columns(), data_source=_rows())
        table.size = "small"
        assert table.row_height == 32.0
        assert table.header_height == 36.0


class TestTableExpandable:
    def test_toggle_and_callbacks(self):
        expands = []
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            expandable=True,
            expand_render=lambda record, idx: Text(text=f"detail-{record['name']}"),
            expand_height=60,
            on_expand=lambda expanded, record: expands.append((expanded, record.get("name"))),
        )
        _, runner = _mount(table)
        try:
            assert table.expanded_row_keys == set()
            base = table._get_row_base_height(0)
            table.toggle_row_expand_at(0)
            runner.pump_frame()
            assert table.expanded_row_keys == {"0"}
            assert table.effective_row_height_at(0) == base + 60
            assert expands == [(True, "row-0")]

            ctx = runner.pump_frame()
            assert "detail-row-0" in ctx.texts()

            table.toggle_row_expand("0")
            runner.pump_frame()
            assert table.expanded_row_keys == set()
            assert expands[-1] == (False, "row-0")
            assert table.effective_row_height_at(0) == base
        finally:
            runner.teardown()

    def test_caret_click_toggles(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            expandable=True,
            expand_render=lambda record, idx: Text(text="detail"),
        )
        _, runner = _mount(table)
        try:
            runner.click(6, int(table.header_height + table.row_height / 2))
            runner.pump_frame()
            assert table.expanded_row_keys == {"0"}
            runner.click(6, int(table.header_height + table.row_height / 2))
            runner.pump_frame()
            assert table.expanded_row_keys == set()
        finally:
            runner.teardown()

    def test_collapsed_caret_points_right(self):
        from unittest.mock import MagicMock

        from tiny_gui.ui import BoxConstraints

        table = Table(
            columns=_columns(),
            data_source=_rows(),
            expandable=True,
            expand_render=lambda record, idx: Text(text="detail"),
        )
        table.layout(BoxConstraints.tight(300, 200))
        ctx = MagicMock()
        table._render_expand_carets(ctx)
        assert ctx.draw_polygon.called
        points = ctx.draw_polygon.call_args.args[0]
        xs = [p[0] for p in points]
        assert xs.count(min(xs)) == 2, f"折叠态箭头左侧应为竖直边: {points}"
        assert max(xs) > min(xs)

    def test_initial_expanded_keys(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            expandable=True,
            expand_render=lambda record, idx: Text(text="detail"),
            expanded_row_keys={"1"},
        )
        _, runner = _mount(table)
        try:
            assert table.effective_row_height_at(1) > table.effective_row_height_at(0)
        finally:
            runner.teardown()

    def test_expand_disabled_without_config(self):
        table = Table(columns=_columns(), data_source=_rows())
        table.toggle_row_expand_at(0)
        assert table.expanded_row_keys == set()


class TestTableRightFrozen:
    def test_last_columns_pinned_to_right(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            right_frozen_col_count=1,
            frozen_col_count=1,
        )
        _, runner = _mount(table)
        try:
            widths = table._get_col_widths(table.width - table._v_scrollbar_width)
            starts = table._col_x_starts(widths)
            expected = table.width - table._v_scrollbar_width - widths[-1]
            assert abs(starts[-1] - expected) < 0.5
            # 首列固定在 0
            assert starts[0] == 0
        finally:
            runner.teardown()

    def test_horizontal_scroll_excludes_right_frozen(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            right_frozen_col_count=1,
        )
        table.preferred_width = 260
        _, runner = _mount(table, width=260)
        try:
            widths = table._get_col_widths(table.width - table._v_scrollbar_width)
            non_frozen = sum(widths[:-1])
            expected = max(0, non_frozen - (table.width - table._v_scrollbar_width - widths[-1]))
            assert table._h_max_scroll == expected
        finally:
            runner.teardown()

    def test_render_with_right_frozen(self):
        table = Table(columns=_columns(), data_source=_rows(), right_frozen_col_count=1)
        _, runner = _mount(table)
        try:
            ctx = runner.pump_frame()
            assert "row-0" in ctx.texts()
        finally:
            runner.teardown()


class TestTableRowHooks:
    def test_row_class_name_dict_style(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            row_class_name=lambda record, idx: {"bg_color": "#FFF1F0"} if record["status"] == "bad" else None,
        )
        assert table._row_style(0, _rows()[0]) == {"bg_color": "#FFF1F0"}
        assert table._row_style(1, _rows()[1]) == {}

    def test_row_class_name_named_class(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            row_class_name=lambda record, idx: "bad-row" if record["status"] == "bad" else None,
            row_classes={"bad-row": {"bg_color": "#FFF1F0"}},
        )
        assert table._row_style(0, _rows()[0]) == {"bg_color": "#FFF1F0"}

    def test_on_row_click(self):
        clicks = []
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            on_row=lambda record, idx: {"on_click": lambda event: clicks.append((idx, record["name"]))},
        )
        _, runner = _mount(table)
        try:
            runner.click(60, int(table.header_height + table.row_height / 2))
            assert clicks == [(0, "row-0")]
        finally:
            runner.teardown()

    def test_on_row_exception_ignored(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            on_row=lambda record, idx: {"on_click": lambda event: (_ for _ in ()).throw(RuntimeError("boom"))},
        )
        _, runner = _mount(table)
        try:
            runner.click(60, int(table.header_height + table.row_height / 2))
        finally:
            runner.teardown()

    def test_on_row_error_returns_empty(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            on_row=lambda record, idx: (_ for _ in ()).throw(RuntimeError("boom")),
        )
        assert table._row_event_handlers(_rows()[0], 0) == {}
