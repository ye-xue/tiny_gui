"""测试 Splitter / SplitterPanel 分割面板组件"""

import pytest

from tiny_gui.core import create_signal
from tiny_gui.core.events import EventType, MouseEvent, MouseInputEvent
from tiny_gui.platform.headless import HeadlessGraphicsContext
from tiny_gui.platform.window import CursorType
from tiny_gui.ui import BoxConstraints, Splitter, SplitterPanel, Text
from tiny_gui.ui._metrics import splitter_metrics
from tiny_gui.ui.enums import SplitterOrientation
from tiny_gui.ui.layouts.splitter import _chevron_points


def _layout(splitter: Splitter, width: float = 500, height: float = 300):
    splitter.layout(BoxConstraints(0, width, 0, height))
    return splitter


def _mouse(event_type: EventType, x: float, y: float, target) -> MouseInputEvent:
    event = MouseInputEvent(event_type, MouseEvent(int(x), int(y)))
    event.current_target = target
    return event


def _click_bar(bar, local_x: float, local_y: float):
    abs_x, abs_y = bar.get_absolute_position()
    x, y = abs_x + local_x, abs_y + local_y
    bar._on_mouse_down(_mouse(EventType.MOUSE_DOWN, x, y, bar))
    bar._on_mouse_up(_mouse(EventType.MOUSE_UP, x, y, bar))
    bar._on_mouse_click(_mouse(EventType.MOUSE_CLICK, x, y, bar))


def _drag(bar, start: float, end: float):
    horizontal = bar.splitter.orientation == SplitterOrientation.HORIZONTAL
    abs_x, abs_y = bar.get_absolute_position()
    if horizontal:
        start_x, start_y = start, abs_y + 3
        end_x, end_y = end, abs_y + 3
    else:
        start_x, start_y = abs_x + 3, start
        end_x, end_y = abs_x + 3, end
    bar._on_mouse_down(_mouse(EventType.MOUSE_DOWN, start_x, start_y, bar))
    bar._on_mouse_move(_mouse(EventType.MOUSE_MOVE, end_x, end_y, bar))
    bar._on_mouse_up(_mouse(EventType.MOUSE_UP, end_x, end_y, bar))


class TestSplitterPanel:
    def test_defaults(self):
        panel = SplitterPanel()
        assert panel.child is None
        assert panel.size == 0.0
        assert panel.collapsed is False
        assert panel.collapsible is False
        assert panel.resizable is True
        assert panel.min_size is None
        assert panel.max_size is None

    def test_child_setter_replaces(self):
        first = Text(text="first")
        second = Text(text="second")
        panel = SplitterPanel(child=first)
        assert panel.child is first
        panel.child = second
        assert panel.child is second
        assert first.parent is None

    def test_size_spec_normalization(self):
        assert SplitterPanel(size=200).size == 0.0  # 尚未布局
        assert SplitterPanel(size="200px")._size_spec == 200.0
        assert SplitterPanel(size="40%")._size_spec == "40%"

    def test_size_reactive_binding(self):
        width, set_width = create_signal(200)
        panel = SplitterPanel(size=width)
        assert panel._size_spec == 200.0
        set_width(260)
        assert panel._size_spec == 260.0

    @pytest.mark.parametrize("value", [-1, float("inf"), float("nan"), True, "", "-20%", "abc", object()])
    def test_invalid_size_spec(self, value):
        with pytest.raises(ValueError):
            SplitterPanel(size=value)

    def test_min_max_validation(self):
        with pytest.raises(ValueError):
            SplitterPanel(min_size=300, max_size=200)
        with pytest.raises(ValueError):
            SplitterPanel(min_size="60%", max_size="40%")

    def test_standalone_collapse_expand(self):
        panel = SplitterPanel(collapsible=True)
        panel._size_px = 120.0
        panel.collapse()
        assert panel.collapsed is True
        assert panel.size == 0.0
        panel.expand()
        assert panel.collapsed is False
        assert panel.size == 120.0

    def test_non_collapsible_ignores_collapse(self):
        panel = SplitterPanel()
        panel.collapse()
        assert panel.collapsed is False

    def test_disabling_collapsible_expands(self):
        panel = SplitterPanel(collapsible=True)
        panel._size_px = 100.0
        panel.collapse()
        panel.collapsible = False
        assert panel.collapsed is False


class TestSplitterLayout:
    def test_equal_split_with_bars(self):
        splitter = Splitter(children=[Text(text="A"), Text(text="B"), Text(text="C")])
        bar = splitter.bar_size
        _layout(splitter, 500, 300)
        available = 500 - bar * 2
        assert [p.size for p in splitter.panels] == pytest.approx([available / 3] * 3)
        assert [p.offset_x for p in splitter.panels] == pytest.approx(
            [0, available / 3 + bar, (available / 3 + bar) * 2]
        )
        assert len(splitter._bar_widgets) == 2

    def test_default_size_percent_and_pixels(self):
        splitter = Splitter(
            children=[
                SplitterPanel(default_size="40%"),
                SplitterPanel(default_size=100),
                SplitterPanel(),
            ]
        )
        bar = splitter.bar_size
        _layout(splitter, 500, 300)
        available = 500 - bar * 2
        sizes = [p.size for p in splitter.panels]
        assert sizes[0] == pytest.approx(available * 0.4)
        assert sizes[1] == pytest.approx(100)
        assert sizes[2] == pytest.approx(available - available * 0.4 - 100)

    def test_explicit_size_locks_and_percent_tracks_resize(self):
        splitter = Splitter(children=[SplitterPanel(size=200), SplitterPanel()])
        _layout(splitter, 500, 300)
        assert [p.size for p in splitter.panels] == pytest.approx([200, 294])
        _layout(splitter, 400, 300)
        assert [p.size for p in splitter.panels] == pytest.approx([200, 194])

        splitter.panels[0].size = "40%"
        _layout(splitter, 500, 300)
        assert splitter.panels[0].size == pytest.approx(197.6)
        _layout(splitter, 250, 300)
        assert splitter.panels[0].size == pytest.approx(97.6)

    def test_min_max_constraints(self):
        splitter = Splitter(children=[SplitterPanel(min_size=200, max_size=250), SplitterPanel()])
        _layout(splitter, 500, 300)
        assert [p.size for p in splitter.panels] == pytest.approx([247, 247])
        _layout(splitter, 300, 300)
        assert [p.size for p in splitter.panels] == pytest.approx([200, 94])

    def test_vertical_orientation(self):
        splitter = Splitter(
            children=[Text(text="A"), Text(text="B")],
            orientation=SplitterOrientation.VERTICAL,
        )
        bar = splitter.bar_size
        _layout(splitter, 400, 300)
        assert splitter.width == 400
        assert splitter.height == 300
        available = 300 - bar
        assert [p.size for p in splitter.panels] == pytest.approx([available / 2] * 2)
        assert [p.offset_y for p in splitter.panels] == pytest.approx([0, available / 2 + bar])
        assert splitter._bar_widgets[0].height == bar

    def test_orientation_string_conversion(self):
        splitter = Splitter(orientation="vertical")
        assert splitter.orientation == SplitterOrientation.VERTICAL
        splitter.orientation = "horizontal"
        assert splitter.orientation == SplitterOrientation.HORIZONTAL

    def test_hidden_panel_reflows_bars(self):
        splitter = Splitter(children=[Text(text="A"), Text(text="B"), Text(text="C")])
        _layout(splitter)
        assert len(splitter._bar_widgets) == 2

        splitter.panels[1].visible = False
        _layout(splitter)
        assert len(splitter._bar_widgets) == 1
        assert [p.size for p in splitter.panels[:1]] == pytest.approx([247])

        splitter.panels[1].visible = True
        _layout(splitter)
        assert len(splitter._bar_widgets) == 2
        assert all(p.size == pytest.approx(162.7, abs=0.1) for p in splitter.panels)

    def test_raw_component_auto_wrapped(self):
        splitter = Splitter(children=[Text(text="A"), Text(text="B")])
        assert all(isinstance(p, SplitterPanel) for p in splitter.panels)
        assert splitter.children == list(splitter.panels)

    def test_dynamic_add_insert_remove(self):
        splitter = Splitter(children=[Text(text="A")])
        _layout(splitter)
        assert len(splitter.panels) == 1

        splitter.insert_child(0, Text(text="B"))
        _layout(splitter)
        assert len(splitter.panels) == 2
        assert len(splitter._bar_widgets) == 1
        assert [p.size for p in splitter.panels] == pytest.approx([247, 247])

        splitter.remove_child(splitter.panels[0])
        _layout(splitter)
        assert len(splitter.panels) == 1
        assert len(splitter._bar_widgets) == 0
        assert splitter.panels[0].size == pytest.approx(500)

    def test_bar_size_override(self):
        splitter = Splitter(children=[Text(text="A"), Text(text="B")], bar_size=10)
        assert splitter.bar_size == 10
        _layout(splitter, 500, 300)
        assert [p.size for p in splitter.panels] == pytest.approx([245, 245])
        assert splitter._bar_widgets[0].width == 10

    def test_bar_size_default_from_metrics(self):
        assert Splitter().bar_size == splitter_metrics()["bar_size"]

    def test_invalid_bar_size(self):
        with pytest.raises(ValueError):
            Splitter(bar_size=-1)


class TestSplitterDrag:
    def test_drag_resizes_and_reports_callbacks(self):
        events = []
        splitter = Splitter(
            children=[SplitterPanel(default_size=200, min_size=50), SplitterPanel(max_size=300)],
            on_resize_start=lambda sizes: events.append(("start", list(sizes))),
            on_resize=lambda sizes: events.append(("move", list(sizes))),
            on_resize_end=lambda sizes: events.append(("end", list(sizes))),
        )
        _layout(splitter)
        bar = splitter._bar_widgets[0]
        bar_center = bar.offset_x + 3
        _drag(bar, bar_center, bar_center + 50)
        _layout(splitter)

        assert [p.size for p in splitter.panels] == pytest.approx([250, 244])
        assert [kind for kind, _ in events] == ["start", "move", "end"]
        assert events[1][1] == pytest.approx([250, 244])
        assert events[2][1] == pytest.approx([250, 244])

    def test_drag_clamps_to_min_max(self):
        splitter = Splitter(children=[SplitterPanel(min_size=100), SplitterPanel(max_size=300)])
        _layout(splitter)
        bar = splitter._bar_widgets[0]
        _drag(bar, bar.offset_x + 3, -500)
        assert [p.size for p in splitter.panels] == pytest.approx([194, 300])

    def test_non_resizable_panel_disables_drag(self):
        splitter = Splitter(children=[SplitterPanel(resizable=False), SplitterPanel()])
        _layout(splitter)
        bar = splitter._bar_widgets[0]
        assert bar._can_drag() is False
        _drag(bar, bar.offset_x + 3, bar.offset_x + 60)
        assert [p.size for p in splitter.panels] == pytest.approx([247, 247])

    def test_drag_to_zero_collapses_collapsible_panel(self):
        collapses = []
        splitter = Splitter(
            children=[SplitterPanel(collapsible=True), SplitterPanel()],
            on_collapse=lambda collapsed, sizes: collapses.append((list(collapsed), list(sizes))),
        )
        _layout(splitter)
        bar = splitter._bar_widgets[0]
        _drag(bar, bar.offset_x + 3, -500)
        _layout(splitter)

        assert splitter.panels[0].collapsed is True
        assert [p.size for p in splitter.panels] == pytest.approx([0, 494])
        assert collapses == [([True, False], pytest.approx([0, 494]))]

    def test_center_handle_still_drags_on_collapsible_bar(self):
        splitter = Splitter(children=[SplitterPanel(collapsible=True), SplitterPanel()])
        _layout(splitter)
        bar = splitter._bar_widgets[0]
        abs_x, abs_y = bar.get_absolute_position()
        start_x = abs_x + 3
        start_y = abs_y + bar.height / 2
        bar._on_mouse_down(_mouse(EventType.MOUSE_DOWN, start_x, start_y, bar))
        bar._on_mouse_move(_mouse(EventType.MOUSE_MOVE, start_x + 50, start_y, bar))
        bar._on_mouse_up(_mouse(EventType.MOUSE_UP, start_x + 50, start_y, bar))

        assert [p.collapsed for p in splitter.panels] == [False, False]
        assert [p.size for p in splitter.panels] == pytest.approx([297, 197])

    def test_drag_out_of_collapsed_panel_restores(self):
        splitter = Splitter(children=[SplitterPanel(collapsible=True), SplitterPanel()])
        _layout(splitter)
        splitter.panels[0].collapse()
        _layout(splitter)
        bar = splitter._bar_widgets[0]
        _drag(bar, bar.offset_x + 3, bar.offset_x + 103)
        _layout(splitter)

        assert splitter.panels[0].collapsed is False
        assert splitter.panels[0].size == pytest.approx(100)
        assert [p.size for p in splitter.panels] == pytest.approx([100, 394])


class TestSplitterCollapse:
    def test_bar_click_collapses_left_and_right(self):
        collapses = []
        splitter = Splitter(
            children=[
                SplitterPanel(collapsible=True),
                SplitterPanel(collapsible=True),
            ],
            on_collapse=lambda collapsed, sizes: collapses.append((list(collapsed), list(sizes))),
        )
        _layout(splitter)
        bar = splitter._bar_widgets[0]

        _click_bar(bar, -8, bar.height / 2)
        _layout(splitter)
        assert [p.collapsed for p in splitter.panels] == [True, False]
        assert [p.size for p in splitter.panels] == pytest.approx([0, 494])

        _click_bar(bar, 14, bar.height / 2)
        _layout(splitter)
        assert [p.collapsed for p in splitter.panels] == [True, True]
        assert [p.size for p in splitter.panels] == pytest.approx([0, 0])

        _click_bar(bar, -8, bar.height / 2)
        _layout(splitter)
        assert [p.collapsed for p in splitter.panels] == [False, True]
        assert [p.size for p in splitter.panels] == pytest.approx([494, 0])

        assert len(collapses) == 3
        assert collapses[-1][0] == [False, True]
        assert collapses[-1][1] == pytest.approx([494, 0])

    def test_collapse_ignores_min_size(self):
        splitter = Splitter(children=[SplitterPanel(collapsible=True, min_size=100), SplitterPanel()])
        _layout(splitter)
        splitter.panels[0].collapse()
        _layout(splitter)
        assert splitter.panels[0].size == pytest.approx(0)

    def test_expand_restores_previous_size(self):
        splitter = Splitter(children=[SplitterPanel(collapsible=True), SplitterPanel()])
        _layout(splitter)
        before = splitter.panels[0].size
        splitter.panels[0].collapse()
        _layout(splitter)
        splitter.panels[0].expand()
        _layout(splitter)
        assert splitter.panels[0].size == pytest.approx(before)
        assert splitter.panels[0].collapsed is False

    def test_click_outside_collapse_zone_does_not_toggle(self):
        splitter = Splitter(children=[SplitterPanel(collapsible=True), SplitterPanel(collapsible=True)])
        _layout(splitter)
        bar = splitter._bar_widgets[0]
        _click_bar(bar, 3, 10)
        _layout(splitter)
        assert [p.collapsed for p in splitter.panels] == [False, False]

    def test_disabled_splitter_ignores_collapse(self):
        splitter = Splitter(children=[SplitterPanel(collapsible=True), SplitterPanel()])
        _layout(splitter)
        splitter.enabled = False
        bar = splitter._bar_widgets[0]
        _click_bar(bar, -8, bar.height / 2)
        assert splitter.panels[0].collapsed is False

    def test_on_collapse_reports_all_panels(self):
        collapses = []
        splitter = Splitter(
            children=[SplitterPanel(collapsible=True), SplitterPanel(collapsible=True)],
            on_collapse=lambda collapsed, sizes: collapses.append((collapsed, sizes)),
        )
        _layout(splitter)
        splitter.panels[1].collapse()
        assert len(collapses) == 1
        assert collapses[0][0] == [False, True]
        assert len(collapses[0][1]) == 2


class TestSplitterRender:
    def test_horizontal_split_chevrons_point_left_right(self):
        start = _chevron_points(0, 0, "start", 8, horizontal_split=True)
        end = _chevron_points(0, 0, "end", 8, horizontal_split=True)
        assert start[1][0] < start[0][0] and start[1][0] < start[2][0]
        assert end[1][0] > end[0][0] and end[1][0] > end[2][0]

    def test_vertical_split_chevrons_point_up_down(self):
        start = _chevron_points(0, 0, "start", 8, horizontal_split=False)
        end = _chevron_points(0, 0, "end", 8, horizontal_split=False)
        assert start[1][1] < start[0][1] and start[1][1] < start[2][1]
        assert end[1][1] > end[0][1] and end[1][1] > end[2][1]

    def test_render_with_and_without_collapsible(self):
        for collapsible in (False, True):
            splitter = Splitter(
                children=[SplitterPanel(collapsible=collapsible), SplitterPanel(collapsible=collapsible)]
            )
            _layout(splitter, 400, 300)
            context = HeadlessGraphicsContext()
            splitter.paint(context)
            assert context.method_count("draw_line") >= 1
            assert not context._clip_stack
            assert not context._state_stack

    def test_collapse_buttons_are_side_by_side_with_backgrounds(self):
        splitter = Splitter(children=[SplitterPanel(collapsible=True), SplitterPanel(collapsible=True)])
        _layout(splitter, 400, 300)
        bar = splitter._bar_widgets[0]
        buttons = bar._collapse_button_rects()
        assert [side for side, _ in buttons] == ["start", "end"]
        start, end = buttons[0][1], buttons[1][1]
        assert start.x + start.width < end.x

        context = HeadlessGraphicsContext()
        bar.render(context)
        backgrounds = [rect for rect in context.rects() if rect.width == pytest.approx(20)]
        assert len(backgrounds) == 2
        assert sorted(rect.x for rect in backgrounds) == pytest.approx(sorted([start.x, end.x]))

    def test_handle_width_matches_line(self):
        splitter = Splitter(children=[SplitterPanel(), SplitterPanel()])
        _layout(splitter, 400, 300)
        context = HeadlessGraphicsContext()
        splitter._bar_widgets[0].render(context)
        rects = context.rects()
        assert len(rects) == 1
        assert rects[0].width == pytest.approx(1.0)
        assert rects[0].height == pytest.approx(splitter_metrics()["handle_size"])

    def test_bar_paint_bounds_covers_chevrons(self):
        splitter = Splitter(children=[SplitterPanel(collapsible=True), SplitterPanel()])
        _layout(splitter, 400, 300)
        bar = splitter._bar_widgets[0]
        x, y, width, height = bar.paint_bounds()
        assert x < 0 and y < 0
        assert width > bar.width and height > bar.height


class TestSplitterWindowIntegration:
    def test_mount_layout_and_render(self, headless_window):
        win, runner = headless_window
        splitter = Splitter(
            children=[
                SplitterPanel(Text(text="left"), default_size="30%", collapsible=True),
                SplitterPanel(Text(text="right")),
            ]
        )
        win.add_child(splitter)
        context = runner.pump_frame()

        assert splitter.width == pytest.approx(400)
        assert splitter.height == pytest.approx(300)
        assert [p.width for p in splitter.panels] == pytest.approx([118.2, 275.8])
        assert "left" in context.texts()
        assert "right" in context.texts()

    def test_drag_through_event_routing(self, headless_window):
        win, runner = headless_window
        splitter = Splitter(children=[SplitterPanel(), SplitterPanel()])
        win.add_child(splitter)
        runner.pump_frame()

        bar = splitter._bar_widgets[0]
        x = int(bar.offset_x + 3)
        y = int(bar.offset_y + bar.height / 2)
        runner.move_mouse(x, y)
        runner.dispatch_mouse(EventType.MOUSE_DOWN, x, y)
        runner.dispatch_mouse(EventType.MOUSE_MOVE, x + 50, y)
        runner.dispatch_mouse(EventType.MOUSE_UP, x + 50, y)
        runner.pump_frame()

        assert [p.size for p in splitter.panels] == pytest.approx([247, 147])

    def test_collapse_click_through_event_routing(self, headless_window):
        win, runner = headless_window
        splitter = Splitter(children=[SplitterPanel(collapsible=True), SplitterPanel(collapsible=True)])
        win.add_child(splitter)
        runner.pump_frame()

        bar = splitter._bar_widgets[0]
        x = int(bar.offset_x - 8)
        y = int(bar.offset_y + bar.height / 2)
        runner.click(x, y)
        runner.pump_frame()

        assert [p.collapsed for p in splitter.panels] == [True, False]

    def test_collapse_button_uses_hand_cursor(self, headless_window):
        win, runner = headless_window
        splitter = Splitter(children=[SplitterPanel(collapsible=True), SplitterPanel()])
        win.add_child(splitter)
        runner.pump_frame()

        bar = splitter._bar_widgets[0]
        x = int(bar.offset_x - 8)
        runner.move_mouse(x, int(bar.offset_y + bar.height / 2))
        assert win._platform_window.cursor == CursorType.HAND

        runner.move_mouse(int(bar.offset_x + 3), 5)
        assert win._platform_window.cursor == CursorType.SIZE_WE
