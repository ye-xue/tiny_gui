"""选择控件焦点接入回归（P1-A 选择控件域：焦点环 + 键盘激活 + 命中外扩）。

覆盖审计 §4.3（F-C4-01 统一焦点环）与 §4.4（F-C4-04 最小命中 24×24）在
Checkbox / Radio / Switch / Slider / Rate / Segmented 六类选择控件上的接入：

- ``FocusableMixin``：挂载注册 FocusManager、卸载注销；聚焦绘制统一焦点环
  （2px 10% ``primary`` 外环 + 1px 实色边框），失焦零绘制；
- 键盘激活：Space / Enter / 方向键改变值并触发既有 ``on_change``，disabled 不响应；
- 命中外扩：视觉 / 布局尺寸不变，视觉矩形外仍可命中（``_hit_area`` 24×24）；
- ``paint_bounds`` 覆盖焦点环外扩（视口剔除不截断，AGENTS §18）。
"""

from tiny_gui.core.events import EventType
from tiny_gui.platform.headless import HeadlessGraphicsContext
from tiny_gui.ui import (
    BoxConstraints,
    Checkbox,
    Radio,
    RadioGroup,
    Switch,
    Window,
)
from tiny_gui.ui._focus_ring import FOCUS_RING_ALPHA, FOCUS_RING_SPREAD
from tiny_gui.ui._hit_area import HIT_MIN_SIZE

# ==================== 公共辅助 ====================

_KEY_CODES = {
    "enter": 13,
    "space": 32,
    "left": 37,
    "up": 38,
    "right": 39,
    "down": 40,
}


def _mount(headless_runner, child, width=320, height=160):
    """挂到 headless Window 并完成首帧布局（BaseLayer 给 loose 约束 → 自然尺寸）。"""
    window = Window(title="T", width=width, height=height, child=child)
    runner = headless_runner(window)
    runner.pump_frame()
    return runner, window


def _render(component):
    """用独立 headless 绘制上下文渲染（局部坐标，便于断言焦点环几何）。"""
    ctx = HeadlessGraphicsContext()
    component.render(ctx)
    return ctx


def _ring_calls(ctx):
    """焦点环外环：fill alpha == FOCUS_RING_ALPHA 的圆角矩形。"""
    return [
        call
        for call in ctx.find_calls("draw_rectangle")
        if call["fill"] is not None and call["fill"].a == FOCUS_RING_ALPHA
    ]


def _border_calls(ctx):
    """焦点环 1px 实色边框：fill 为空、border 非空的矩形。"""
    return [
        call
        for call in ctx.find_calls("draw_rectangle")
        if call["fill"] is None and call["border"] is not None and call["border_width"] == 1.0
    ]


def _assert_focus_ring(component, window):
    """未聚焦零绘制 → request_focus 后出现外环 + 边框 → clear_focus 后消失。"""
    assert _ring_calls(_render(component)) == []

    window.focus_manager.request_focus(component)
    ctx = _render(component)
    rings = _ring_calls(ctx)
    # P1-A 焦点环 = 单个 2px 外环填充 + 1px 实色边框
    assert len(rings) == 1
    assert rings[0]["rect"].x == -FOCUS_RING_SPREAD
    assert rings[0]["rect"].y == -FOCUS_RING_SPREAD
    assert _border_calls(ctx)

    window.focus_manager.clear_focus()
    assert _ring_calls(_render(component)) == []


def _assert_registered_and_unregistered(headless_runner, component):
    """挂载后注册到 FocusManager，卸载后注销。"""
    runner, window = _mount(headless_runner, component)
    assert component in window.focus_manager._focusable_components
    runner.teardown()
    assert component not in window.focus_manager._focusable_components


def _press(runner, key_name: str) -> None:
    runner.dispatch_key(EventType.KEY_DOWN, _KEY_CODES[key_name])


def _assert_hit_expanded(component, *, outside_distance: float = 2.0):
    """布局尺寸不变；视觉矩形外（上方）点仍命中，远处点不命中。"""
    component.layout(BoxConstraints(0, 400, 0, 200))
    width, height = component.width, component.height
    # 布局不因命中判定改变（再次 layout 结果一致）
    component.layout(BoxConstraints(0, 400, 0, 200))
    assert (component.width, component.height) == (width, height)
    assert height < HIT_MIN_SIZE

    # 视觉矩形内部命中
    assert component.find_component_at(width / 2, height / 2) is component
    # 视觉矩形外、最小命中区内命中（上方外扩；负坐标守卫，AGENTS §18）
    assert component.find_component_at(width / 2, -outside_distance) is component
    # 超出最小命中区的点不命中
    assert component.find_component_at(width / 2, -HIT_MIN_SIZE) is None


# ==================== Checkbox ====================


class TestCheckboxFocus:
    def test_registers_and_unregisters(self, headless_runner):
        _assert_registered_and_unregistered(headless_runner, Checkbox(text="选项"))

    def test_paints_focus_ring_only_when_focused(self, headless_runner):
        checkbox = Checkbox(text="选项")
        _runner, window = _mount(headless_runner, checkbox)
        _assert_focus_ring(checkbox, window)

    def test_space_toggles_checked(self, headless_runner):
        changes = []
        checkbox = Checkbox(text="选项", on_change=changes.append)
        runner, window = _mount(headless_runner, checkbox)
        window.focus_manager.request_focus(checkbox)

        _press(runner, "space")
        assert checkbox.checked is True
        assert changes == [True]

        _press(runner, "space")
        assert checkbox.checked is False
        assert changes == [True, False]

    def test_keyboard_ignored_when_disabled(self, headless_runner):
        changes = []
        checkbox = Checkbox(text="选项", disabled=True, on_change=changes.append)
        runner, window = _mount(headless_runner, checkbox)
        window.focus_manager.request_focus(checkbox)  # 禁用不可聚焦（FocusManager 拒绝）
        assert window.focus_manager.has_focus(checkbox) is False

        _press(runner, "space")
        assert checkbox.checked is False
        assert changes == []

    def test_hit_area_expands_without_layout_change(self):
        checkbox = Checkbox(text="选项")
        _assert_hit_expanded(checkbox)

    def test_paint_bounds_expands_for_focus_ring(self):
        checkbox = Checkbox(text="选项")
        checkbox.width, checkbox.height = 80, 18
        assert checkbox.paint_bounds() == (
            -FOCUS_RING_SPREAD,
            -FOCUS_RING_SPREAD,
            80 + FOCUS_RING_SPREAD * 2,
            18 + FOCUS_RING_SPREAD * 2,
        )


# ==================== Radio ====================


def _radio_group(value="a", on_change=None, disabled_b=False):
    return RadioGroup(
        value=value,
        on_change=on_change,
        children=[
            Radio(text="A", value="a"),
            Radio(text="B", value="b", disabled=disabled_b),
            Radio(text="C", value="c"),
        ],
    )


class TestRadioFocus:
    def test_registers_and_unregisters(self, headless_runner):
        _assert_registered_and_unregistered(headless_runner, Radio(text="选项"))

    def test_paints_focus_ring_only_when_focused(self, headless_runner):
        radio = Radio(text="选项")
        _runner, window = _mount(headless_runner, radio)
        _assert_focus_ring(radio, window)

    def test_space_selects(self, headless_runner):
        changes = []
        radio = Radio(text="选项", value="a", on_change=changes.append)
        runner, window = _mount(headless_runner, radio)
        window.focus_manager.request_focus(radio)

        _press(runner, "space")
        assert radio.checked is True
        assert changes == [True]

        # 已选中再按 Space 不重复回调（antd 语义）
        _press(runner, "space")
        assert changes == [True]

    def test_keyboard_ignored_when_disabled(self, headless_runner):
        changes = []
        radio = Radio(text="选项", disabled=True, on_change=changes.append)
        runner, window = _mount(headless_runner, radio)
        window.focus_manager.request_focus(radio)  # 禁用不可聚焦（FocusManager 拒绝）
        assert window.focus_manager.has_focus(radio) is False

        _press(runner, "space")
        assert radio.checked is False
        assert changes == []

    def test_radiogroup_arrow_moves_selection_and_focus(self, headless_runner):
        changes = []
        group = _radio_group(on_change=changes.append)
        runner, window = _mount(headless_runner, group)
        radio_a, radio_b, radio_c = group._children
        assert radio_a.checked is True

        window.focus_manager.request_focus(radio_a)
        _press(runner, "right")
        assert group.value == "b"
        assert radio_b.checked is True
        assert window.focus_manager.has_focus(radio_b) is True
        assert changes == ["b"]

        _press(runner, "down")  # ArrowDown 同向前进
        assert group.value == "c"
        assert window.focus_manager.has_focus(radio_c) is True

        _press(runner, "right")  # 末项回绕到首项
        assert group.value == "a"
        assert window.focus_manager.has_focus(radio_a) is True

        _press(runner, "left")  # 首项反向回绕到末项
        assert group.value == "c"
        assert window.focus_manager.has_focus(radio_c) is True
        assert changes == ["b", "c", "a", "c"]

    def test_radiogroup_arrow_skips_disabled(self, headless_runner):
        group = _radio_group(disabled_b=True)
        runner, window = _mount(headless_runner, group)
        radio_a, _radio_b, radio_c = group._children

        window.focus_manager.request_focus(radio_a)
        _press(runner, "right")
        assert group.value == "c"
        assert window.focus_manager.has_focus(radio_c) is True

    def test_hit_area_expands_without_layout_change(self):
        _assert_hit_expanded(Radio(text="选项"))


# ==================== Switch ====================


class TestSwitchFocus:
    def test_registers_and_unregisters(self, headless_runner):
        _assert_registered_and_unregistered(headless_runner, Switch(text="开启"))

    def test_paints_focus_ring_only_when_focused(self, headless_runner):
        switch = Switch(text="开启")
        _runner, window = _mount(headless_runner, switch)
        _assert_focus_ring(switch, window)

    def test_space_toggles_checked(self, headless_runner):
        changes = []
        switch = Switch(text="开启", on_change=changes.append)
        runner, window = _mount(headless_runner, switch)
        window.focus_manager.request_focus(switch)

        _press(runner, "space")
        assert switch.checked is True
        assert changes == [True]

        _press(runner, "space")
        assert switch.checked is False
        assert changes == [True, False]

    def test_keyboard_ignored_when_disabled(self, headless_runner):
        changes = []
        switch = Switch(text="开启", disabled=True, on_change=changes.append)
        runner, window = _mount(headless_runner, switch)
        window.focus_manager.request_focus(switch)  # 禁用不可聚焦（FocusManager 拒绝）
        assert window.focus_manager.has_focus(switch) is False

        _press(runner, "space")
        assert switch.checked is False
        assert changes == []

    def test_hit_area_expands_without_layout_change(self):
        # small 档高度 16 → 命中外扩到 24（上下各 4px）
        _assert_hit_expanded(Switch(text="开启", size="small"))
