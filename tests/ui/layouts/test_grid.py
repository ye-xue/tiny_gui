"""Row / Col 栅格契约测试（0.12 公开面）。"""

import importlib
import logging

import pytest

from tiny_gui.ui import BoxConstraints, Col, Component, CrossAxisAlignment, MainAxisAlignment, Row
from tiny_gui.ui.layouts.grid import Col as GridCol
from tiny_gui.ui.layouts.grid import Row as GridRow
from tiny_gui.ui.layouts.grid import resolve_breakpoint


class _FixedChild(Component):
    def __init__(self, width=50, height=30):
        super().__init__()
        self._pref_w = width
        self._pref_h = height
        self.layout_calls = 0

    def get_preferred_size(self):
        return (self._pref_w, self._pref_h)

    def layout(self, constraints):
        self.layout_calls += 1
        w = max(constraints.min_width, min(self._pref_w, constraints.max_width))
        h = max(constraints.min_height, min(self._pref_h, constraints.max_height))
        self.width = w
        self.height = h
        return (w, h)


def _row(width=240, height=1000, **kwargs):
    return Row(**kwargs), BoxConstraints(0, width, 0, height)


class TestPublicSurface:
    def test_row_and_col_are_public_grid(self):
        import tiny_gui

        assert Row is GridRow
        assert Col is GridCol
        assert tiny_gui.Row is GridRow
        assert tiny_gui.Col is GridCol

    def test_column_and_compat_modules_removed(self):
        import tiny_gui
        import tiny_gui.ui

        assert not hasattr(tiny_gui, "Column")
        assert not hasattr(tiny_gui.ui, "Column")
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module("tiny_gui.ui.layouts.column")
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module("tiny_gui.ui.layouts.row")


class TestDefaults:
    def test_row_defaults(self):
        row = Row()
        assert row.wrap is True
        assert row.justify == MainAxisAlignment.START
        assert row.align == CrossAxisAlignment.START
        assert row.gutter == (0, 0)

    def test_col_defaults(self):
        col = Col()
        assert col.span == 24
        assert col.offset == 0
        assert col.xs is None and col.xxl is None


class TestSpanAndOffset:
    def test_two_columns_span_12(self):
        left = Col(span=12, child=_FixedChild(height=30))
        right = Col(span=12, child=_FixedChild(height=30))
        row, constraints = _row(children=[left, right])
        assert row.layout(constraints) == (240, 30)
        assert (left.offset_x, left.width) == (0, 120)
        assert (right.offset_x, right.width) == (120, 120)

    def test_gutter_between_columns(self):
        left = Col(span=12, child=_FixedChild())
        right = Col(span=12, child=_FixedChild())
        row, constraints = _row(children=[left, right], gutter=12)
        row.layout(constraints)
        assert left.width == 114
        assert right.offset_x == 126

    def test_offset_shifts_column(self):
        col = Col(span=8, offset=8, child=_FixedChild())
        row, constraints = _row(children=[col])
        row.layout(constraints)
        assert col.offset_x == 80
        assert col.width == 80

    def test_span_plus_offset_clamped_to_24(self):
        col = Col(span=24, offset=8, child=_FixedChild())
        row, constraints = _row(children=[col])
        row.layout(constraints)
        assert col.offset_x == 80
        assert col.width == 160

    @pytest.mark.parametrize("value", [-1, 25, 1.5, True, "12"])
    def test_span_out_of_range_rejected(self, value):
        with pytest.raises(ValueError):
            Col(span=value)
        with pytest.raises(ValueError):
            Col(offset=value)

    def test_span_assignment_revalidated(self):
        col = Col()
        col.span = 12
        assert col.span == 12
        with pytest.raises(ValueError):
            col.span = 30


class TestWrapAndAlign:
    def test_wrap_splits_lines(self):
        first = Col(span=12, child=_FixedChild(height=30))
        second = Col(span=12, child=_FixedChild(height=40))
        third = Col(span=12, child=_FixedChild(height=50))
        row, constraints = _row(children=[first, second, third], gutter=(0, 10))
        width, height = row.layout(constraints)
        assert width == 240
        assert height == 100
        assert third.offset_y == 50

    def test_nowrap_keeps_single_line(self):
        first = Col(span=12, child=_FixedChild())
        second = Col(span=12, child=_FixedChild())
        third = Col(span=12, child=_FixedChild())
        row, constraints = _row(children=[first, second, third], wrap=False)
        row.layout(constraints)
        assert first.offset_y == second.offset_y == third.offset_y == 0

    def test_align_middle_and_bottom(self):
        tall = Col(span=12, child=_FixedChild(height=30))
        short = Col(span=12, child=_FixedChild(height=10))

        row, constraints = _row(children=[tall, short], align="middle")
        row.layout(constraints)
        assert short.offset_y == 10

        row, constraints = _row(children=[tall, short], align="bottom")
        row.layout(constraints)
        assert short.offset_y == 20

    def test_stretch_rejected(self):
        with pytest.raises(ValueError):
            Row(align="stretch")

    def test_wrap_requires_bool(self):
        with pytest.raises(ValueError):
            Row(wrap="yes")

    @pytest.mark.parametrize(
        "gutter",
        [-1, True, (1,), (1, 2, 3), (1, -2), (True, 2), float("nan"), float("inf")],
    )
    def test_invalid_gutter_rejected(self, gutter):
        with pytest.raises(ValueError):
            Row(gutter=gutter)

    def test_gutter_pair_truncated_to_int(self):
        assert Row(gutter=(12.9, 8.2)).gutter == (12, 8)


class TestResponsiveGutter:
    def test_six_breakpoints(self):
        row = Row(
            gutter={"xs": 4, "sm": 8, "md": (12, 6), "lg": 16, "xl": 20, "xxl": 24}
        )
        assert row._resolved_gutter("xs") == (4, 4)
        assert row._resolved_gutter("sm") == (8, 8)
        assert row._resolved_gutter("md") == (12, 6)
        assert row._resolved_gutter("lg") == (16, 16)
        assert row._resolved_gutter("xl") == (20, 20)
        assert row._resolved_gutter("xxl") == (24, 24)

    def test_falls_back_to_smaller_breakpoint(self):
        row = Row(gutter={"sm": 8, "lg": (16, 10)})
        assert row._resolved_gutter("xs") == (0, 0)
        assert row._resolved_gutter("md") == (8, 8)
        assert row._resolved_gutter("xl") == (16, 10)

    def test_gutter_property_returns_normalized_spec(self):
        assert Row(gutter=8).gutter == (8, 8)
        assert Row(gutter={"md": 8}).gutter == {"md": (8, 8)}

    def test_invalid_breakpoint_rejected(self):
        with pytest.raises(ValueError):
            Row(gutter={"xxs": 4})
        with pytest.raises(ValueError):
            Row(gutter={})
        with pytest.raises(ValueError):
            Row(gutter={"md": -1})

    def test_layout_uses_window_breakpoint(self, headless_runner):
        from tiny_gui.ui import Window

        left = Col(span=12, child=_FixedChild())
        right = Col(span=12, child=_FixedChild())
        row = Row(children=[left, right], gutter={"xs": 0, "md": 20})
        window = Window(title="grid-responsive", width=500, height=300, child=row)
        runner = headless_runner(window)
        try:
            runner.pump_frame()
            assert left.width == 250
            runner.resize(800, 300)
            runner.pump_frame()
            assert left.width == 390
            assert right.offset_x == 410
        finally:
            runner.teardown()


class TestResponsive:
    def test_breakpoint_thresholds(self):
        assert resolve_breakpoint(575) == "xs"
        assert resolve_breakpoint(576) == "sm"
        assert resolve_breakpoint(768) == "md"
        assert resolve_breakpoint(992) == "lg"
        assert resolve_breakpoint(1200) == "xl"
        assert resolve_breakpoint(1600) == "xxl"

    def test_responsive_span_falls_back_to_constraints_width(self):
        col = Col(span=24, md=8, child=_FixedChild(height=10))

        row, constraints = _row(children=[col], width=500)
        row.layout(constraints)
        assert col.width == 500

        row, constraints = _row(children=[col], width=1000)
        row.layout(constraints)
        assert col.width == pytest.approx(1000 * 8 / 24)

    def test_responsive_dict_span_and_offset(self):
        col = Col(md={"span": 8, "offset": 8}, child=_FixedChild(height=10))
        row, constraints = _row(children=[col], width=1000)
        row.layout(constraints)
        assert col.width == pytest.approx(1000 * 8 / 24)
        assert col.offset_x == pytest.approx(1000 * 8 / 24)

    @pytest.mark.parametrize("name", ["xs", "sm", "md", "lg", "xl", "xxl"])
    def test_responsive_value_validation(self, name):
        with pytest.raises(ValueError):
            Col(**{name: {"pull": 2}})
        with pytest.raises(ValueError):
            Col(**{name: {}})
        with pytest.raises(ValueError):
            Col(**{name: 30})
        with pytest.raises(ValueError):
            Col(**{name: True})

    def test_stored_responsive_dict_only_has_supported_keys(self):
        col = Col(md={"span": 8, "offset": 4})
        assert col.md == {"span": 8, "offset": 4}


class TestLayoutInvariants:
    def test_infinite_width_falls_back_to_intrinsic(self):
        left = Col(span=12, child=_FixedChild(width=50))
        right = Col(span=12, child=_FixedChild(width=50))
        row = Row(children=[left, right])
        width, height = row.layout(BoxConstraints.expand())
        assert width == 100
        assert height == 30
        assert left.width == 50

    def test_infinite_width_logs_once(self, caplog):
        row = Row(
            children=[
                Col(span=12, child=_FixedChild(width=50)),
                Col(span=12, child=_FixedChild(width=50)),
            ]
        )
        with caplog.at_level(logging.DEBUG, logger="tiny_gui"):
            row.layout(BoxConstraints.expand())
            row.layout(BoxConstraints.expand())
        records = [record for record in caplog.records if "无限宽" in record.getMessage()]
        assert len(records) == 1

    def test_each_child_layouts_once(self):
        left_child = _FixedChild()
        right_child = _FixedChild()
        row = Row(children=[Col(child=left_child), Col(child=right_child)])
        row.layout(BoxConstraints(0, 240, 0, 1000))
        assert left_child.layout_calls == 1
        assert right_child.layout_calls == 1

    def test_output_closed_by_constraints(self):
        row, constraints = _row(
            children=[Col(span=24, child=_FixedChild(height=100))],
            height=40,
        )
        width, height = row.layout(constraints)
        assert width == 240
        assert height == 40
