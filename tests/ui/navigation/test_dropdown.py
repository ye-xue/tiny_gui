"""Dropdown 测试。"""

from tiny_gui.core.events import EventType
from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Button, Dropdown, MenuItem, Window


def _mount(dropdown, width=500, height=320):
    win = Window(title="t", width=width, height=height, children=[dropdown])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


def _click_trigger(runner, dropdown):
    x, y = dropdown.trigger.get_absolute_position()
    runner.click(int(x + dropdown.trigger.width / 2), int(y + dropdown.trigger.height / 2))


def _items():
    return [
        MenuItem("edit", "编辑"),
        MenuItem("copy", "复制"),
        MenuItem("delete", "删除", divided=True, danger=True),
        MenuItem("disabled", "不可用", disabled=True),
    ]


class TestDropdownClick:
    def test_open_and_close_by_trigger(self):
        dropdown = Dropdown(trigger=Button(text="操作"), items=_items())
        _, runner = _mount(dropdown)
        try:
            assert dropdown.open is False
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            assert dropdown.open is True
            assert dropdown._panel is not None and dropdown._panel.visible

            _click_trigger(runner, dropdown)
            runner.pump_frame()
            assert dropdown.open is False
        finally:
            runner.teardown()

    def test_menu_select_emits_and_closes(self):
        selected = []
        dropdown = Dropdown(
            trigger=Button(text="操作"),
            items=_items(),
            on_select=lambda key, item: selected.append((key, item.label)),
        )
        _, runner = _mount(dropdown)
        try:
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            dropdown._on_menu_select({"key": "copy"})
            assert selected == [("copy", "复制")]
            assert dropdown.open is False
        finally:
            runner.teardown()

    def test_escape_closes(self):
        dropdown = Dropdown(trigger=Button(text="操作"), items=_items())
        _, runner = _mount(dropdown)
        try:
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            assert dropdown.open
            runner.dispatch_key(EventType.KEY_DOWN, 27)  # Esc
            runner.pump_frame()
            assert dropdown.open is False
        finally:
            runner.teardown()

    def test_items_update_while_open(self):
        dropdown = Dropdown(trigger=Button(text="操作"), items=_items())
        _, runner = _mount(dropdown)
        try:
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            dropdown.items = [MenuItem("new", "新项")]
            assert [item.key for item in dropdown._panel.menu.items] == ["new"]
        finally:
            runner.teardown()


class TestDropdownControlled:
    def test_controlled_open(self):
        changes = []
        dropdown = Dropdown(
            trigger=Button(text="操作"),
            items=_items(),
            open=True,
            on_open_change=changes.append,
        )
        _, runner = _mount(dropdown)
        try:
            runner.pump_frame()
            assert dropdown.open is True
            assert dropdown._panel is not None and dropdown._panel.visible

            _click_trigger(runner, dropdown)
            runner.pump_frame()
            # 受控模式：只发请求，不擅自改变 open
            assert changes == [False]
            assert dropdown.open is True
        finally:
            runner.teardown()

    def test_controlled_false_closes(self):
        dropdown = Dropdown(trigger=Button(text="操作"), items=_items(), open=True)
        _, runner = _mount(dropdown)
        try:
            dropdown.open = False
            assert dropdown.open is False
            assert dropdown._panel is None or not dropdown._panel.visible
        finally:
            runner.teardown()


class TestDropdownHover:
    def test_hover_open_and_delayed_close(self):
        dropdown = Dropdown(trigger=Button(text="悬停"), items=_items(), trigger_mode="hover")
        _, runner = _mount(dropdown)
        try:
            x, y = dropdown.trigger.get_absolute_position()
            runner.move_mouse(int(x + 2), int(y + 2))
            runner.pump_frame()
            assert dropdown.open is True

            runner.move_mouse(480, 300)
            runner.pump_frame()
            assert dropdown._close_timer_id is not None
            dropdown._cancel_pending_close()
            assert dropdown._close_timer_id is None
            assert dropdown.open is True

            dropdown._close_after_delay()
            assert dropdown.open is False
        finally:
            runner.teardown()


class TestDropdownOptions:
    def test_danger_item_normalized(self):
        dropdown = Dropdown(
            trigger=Button(text="操作"),
            items=[
                {"key": "delete", "label": "删除", "danger": True, "divided": True},
                {"key": "plain", "label": "普通"},
            ],
        )
        assert dropdown.items[0].extra.get("danger") is True
        assert dropdown.items[0].divided is True
        assert dropdown.items[1].extra.get("danger") is None

    def test_invalid_placement_rejected(self):
        try:
            Dropdown(trigger=Button(text="操作"), items=_items(), placement="left")
        except ValueError:
            pass
        else:  # pragma: no cover
            raise AssertionError("非法 placement 应抛 ValueError")

    def test_placement_maps_to_overlay_side(self):
        from tiny_gui.ui.overlay.placement import OverlaySide

        dropdown = Dropdown(trigger=Button(text="操作"), items=_items(), placement="topRight")
        _, runner = _mount(dropdown)
        try:
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            placement = dropdown._panel.overlay_placement
            assert placement.preferred_side == OverlaySide.TOP
        finally:
            runner.teardown()

    def test_items_property_returns_copy(self):
        dropdown = Dropdown(trigger=Button(text="操作"), items=_items())
        items = dropdown.items
        items.clear()
        assert len(dropdown.items) == 4

    def test_disabled_dropdown_does_not_open(self):
        dropdown = Dropdown(trigger=Button(text="操作"), items=_items(), disabled=True)
        _, runner = _mount(dropdown)
        try:
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            assert dropdown.open is False
        finally:
            runner.teardown()
