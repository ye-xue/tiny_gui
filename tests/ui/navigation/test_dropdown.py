"""Dropdown 测试。"""

import time

from tiny_gui.core.events import EventType
from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Button, Dropdown, MenuItem, TriggerMode, Window


def _settle_animation(win, runner, frames: int = 10):
    """确定性推进面板退场动画。

    headless 帧 delta 默认取墙钟（进程早期 ``perf_counter`` 可能小于 1，回拨 1s
    会变负）；这里直接把上一帧时间设为「当前 - 1/15」，保证 delta 取满
    ``AnimationManager._MAX_DELTA``。
    """
    for _ in range(frames):
        win.animation_manager._last_frame_time = time.perf_counter() - 1.0 / 15.0
        runner.pump_frame()


def _mount(dropdown, width=500, height=320):
    win = Window(title="t", width=width, height=height, children=[dropdown])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


def _click_trigger(runner, dropdown):
    x, y = dropdown.child.get_absolute_position()
    runner.click(int(x + dropdown.child.width / 2), int(y + dropdown.child.height / 2))


def _items():
    return [
        MenuItem("edit", "编辑"),
        MenuItem("copy", "复制"),
        MenuItem("delete", "删除", divided=True, danger=True),
        MenuItem("disabled", "不可用", disabled=True),
    ]


class TestDropdownClick:
    def test_open_and_close_by_trigger(self):
        dropdown = Dropdown(child=Button(text="操作"), menu=_items())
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
            child=Button(text="操作"),
            menu=_items(),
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
        dropdown = Dropdown(child=Button(text="操作"), menu=_items())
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
        dropdown = Dropdown(child=Button(text="操作"), menu=_items())
        _, runner = _mount(dropdown)
        try:
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            dropdown.menu = [MenuItem("new", "新项")]
            assert [item.key for item in dropdown._panel.menu.items] == ["new"]
        finally:
            runner.teardown()


class TestDropdownControlled:
    def test_controlled_open(self):
        changes = []
        dropdown = Dropdown(
            child=Button(text="操作"),
            menu=_items(),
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
        dropdown = Dropdown(child=Button(text="操作"), menu=_items(), open=True)
        win, runner = _mount(dropdown)
        try:
            dropdown.open = False
            assert dropdown.open is False
            # 面板先播 0.2s slide-down 退场，settled 后才隐藏 / 出层
            assert dropdown._panel is not None and dropdown._panel.visible
            _settle_animation(win, runner)
            assert dropdown._panel is not None and not dropdown._panel.visible
        finally:
            runner.teardown()


class TestDropdownHover:
    def test_hover_open_and_delayed_close(self):
        dropdown = Dropdown(child=Button(text="悬停"), menu=_items(), trigger="hover")
        _, runner = _mount(dropdown)
        try:
            x, y = dropdown.child.get_absolute_position()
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
            child=Button(text="操作"),
            menu=[
                {"key": "delete", "label": "删除", "danger": True, "divided": True},
                {"key": "plain", "label": "普通"},
            ],
        )
        assert dropdown.menu[0].extra.get("danger") is True
        assert dropdown.menu[0].divided is True
        assert dropdown.menu[1].extra.get("danger") is None

    def test_invalid_placement_rejected(self):
        try:
            Dropdown(child=Button(text="操作"), menu=_items(), placement="left")
        except ValueError:
            pass
        else:  # pragma: no cover
            raise AssertionError("非法 placement 应抛 ValueError")

    def test_placement_maps_to_overlay_side(self):
        from tiny_gui.ui.overlay.placement import OverlaySide

        dropdown = Dropdown(child=Button(text="操作"), menu=_items(), placement="topRight")
        _, runner = _mount(dropdown)
        try:
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            placement = dropdown._panel.overlay_placement
            assert placement.preferred_side == OverlaySide.TOP
        finally:
            runner.teardown()

    def test_items_property_returns_copy(self):
        dropdown = Dropdown(child=Button(text="操作"), menu=_items())
        items = dropdown.menu
        items.clear()
        assert len(dropdown.menu) == 4

    def test_disabled_dropdown_does_not_open(self):
        dropdown = Dropdown(child=Button(text="操作"), menu=_items(), disabled=True)
        _, runner = _mount(dropdown)
        try:
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            assert dropdown.open is False
        finally:
            runner.teardown()


class TestDropdownApiSurface:
    def test_menu_accepts_items_dict(self):
        dropdown = Dropdown(
            child=Button(text="操作"),
            menu={"items": [{"key": "a", "label": "A"}]},
        )
        assert [item.key for item in dropdown.menu] == ["a"]

    def test_menu_dict_rejects_unknown_keys(self):
        try:
            Dropdown(child=Button(text="操作"), menu={"children": []})
        except ValueError:
            pass
        else:  # pragma: no cover
            raise AssertionError("未知 menu 键应抛 ValueError")

    def test_child_property_replaces_trigger(self):
        dropdown = Dropdown(child=Button(text="旧"), menu=_items())
        new_child = Button(text="新")
        dropdown.child = new_child
        assert dropdown.child is new_child
        assert new_child.parent is dropdown
        runner_win = Window(title="t", width=300, height=200, children=[dropdown])
        runner = HeadlessRunner(runner_win)
        runner.setup()
        try:
            runner.pump_frame()
            assert new_child.width > 0
        finally:
            runner.teardown()

    def test_trigger_accepts_multiple_modes(self):
        dropdown = Dropdown(child=Button(text="操作"), menu=_items(), trigger=["click", "hover"])
        assert dropdown.trigger == frozenset({TriggerMode.CLICK, TriggerMode.HOVER})
        dropdown.trigger = "hover"
        assert dropdown.trigger == frozenset({TriggerMode.HOVER})
        try:
            dropdown.trigger = "focus"
        except ValueError:
            pass
        else:  # pragma: no cover
            raise AssertionError("Dropdown 不支持 focus 触发，应抛 ValueError")

    def test_old_params_removed(self):
        for kwargs in ({"items": []}, {"trigger_mode": "hover"}):
            try:
                Dropdown(child=Button(text="操作"), **kwargs)
            except ValueError:
                pass
            else:  # pragma: no cover
                raise AssertionError(f"旧参数 {sorted(kwargs)} 应抛 ValueError")


class TestDropdownMultiTrigger:
    def test_click_and_hover_combined(self):
        dropdown = Dropdown(
            child=Button(text="操作"),
            menu=_items(),
            trigger=["click", "hover"],
        )
        _, runner = _mount(dropdown)
        try:
            x, y = dropdown.child.get_absolute_position()
            runner.move_mouse(int(x + 2), int(y + 2))
            runner.pump_frame()
            assert dropdown.open is True

            runner.move_mouse(480, 300)
            runner.pump_frame()
            assert dropdown._close_timer_id is not None
            dropdown._cancel_pending_close()

            # hover 打开后仍可点击关闭
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            assert dropdown.open is False
        finally:
            runner.teardown()

    def test_hover_only_ignores_click(self):
        dropdown = Dropdown(child=Button(text="操作"), menu=_items(), trigger="hover")
        _, runner = _mount(dropdown)
        try:
            _click_trigger(runner, dropdown)
            runner.pump_frame()
            assert dropdown.open is False
        finally:
            runner.teardown()

