from tiny_gui.core.events import EventType, MouseEvent, MouseInputEvent
from tiny_gui.ui import BoxConstraints, Radio
from tiny_gui.ui.form.radio import RadioGroup


class TestRadioGroup:
    def test_default(self):
        rg = RadioGroup()
        assert rg.value is None

    def test_with_value(self):
        rg = RadioGroup(value="option1")
        assert rg.value == "option1"

    def test_is_column(self):
        rg = RadioGroup()
        from tiny_gui.ui.layouts.column import Column

        assert isinstance(rg, Column)

    def test_mutual_exclusion(self):
        rg = RadioGroup(
            value="a",
            children=[
                Radio(label="A", value="a"),
                Radio(label="B", value="b"),
            ],
        )
        children = rg.children
        assert children[0].checked is True
        assert children[1].checked is False

    def test_change_value_syncs_children(self):
        r1 = Radio(label="A", value="a")
        r2 = Radio(label="B", value="b")
        rg = RadioGroup(value="a", children=[r1, r2])
        rg.value = "b"
        assert r1.checked is False
        assert r2.checked is True

    def test_on_change_callback(self):
        calls = []
        rg = RadioGroup(
            value="a",
            on_change=lambda v: calls.append(v),
            children=[Radio(label="A", value="a"), Radio(label="B", value="b")],
        )
        rg.value = "b"
        assert calls == ["b"]

    def test_add_child_sync(self):
        rg = RadioGroup(value="a")
        r = Radio(label="B", value="b")
        rg.add_child(r)
        assert r.checked is False
        r2 = Radio(label="A", value="a")
        rg.add_child(r2)
        assert r2.checked is True


class TestRadio:
    def test_default(self):
        r = Radio()
        assert r.label == ""
        assert r.checked is False
        assert r.enabled is True

    def test_with_label(self):
        r = Radio(label="选项A")
        assert r.label == "选项A"

    def test_with_value(self):
        r = Radio(label="选项", value="opt_a")
        assert r.value == "opt_a"

    def test_value_defaults_to_label(self):
        r = Radio(label="选项A")
        assert r.value == "选项A"

    def test_checked(self):
        r = Radio(checked=True)
        assert r.checked is True

    def test_disabled(self):
        r = Radio(enabled=False)
        assert r.enabled is False

    def test_custom_font_size(self):
        r = Radio(font_size=14)
        assert r.effective_font_size == 14

    def test_effective_font_size_default(self):
        r = Radio()
        assert r.effective_font_size == Radio.DEFAULT_FONT_SIZE

    def test_effective_dot_size_default(self):
        r = Radio()
        assert r.effective_dot_size == Radio.DEFAULT_DOT_SIZE

    def test_effective_color_default(self):
        r = Radio()
        from tiny_gui.theme import DesignTokens

        assert r.effective_color == DesignTokens.colors.primary

    def test_effective_font_size_cascade_from_group(self):
        rg = RadioGroup(
            font_size=20,
            children=[
                Radio(label="A", value="a"),
            ],
        )
        child = rg.children[0]
        assert child.effective_font_size == 20

    def test_effective_dot_size_cascade_from_group(self):
        rg = RadioGroup(
            dot_size=24,
            children=[
                Radio(label="A", value="a"),
            ],
        )
        child = rg.children[0]
        assert child.effective_dot_size == 24

    def test_effective_color_cascade_from_group(self):
        from tiny_gui.theme import DesignTokens

        rg = RadioGroup(
            color=DesignTokens.colors.success,
            children=[
                Radio(label="A", value="a"),
            ],
        )
        child = rg.children[0]
        assert child.effective_color == DesignTokens.colors.success

    def test_child_override_beats_group_cascade(self):
        rg = RadioGroup(
            font_size=20,
            dot_size=24,
            children=[
                Radio(label="A", value="a", font_size=14, dot_size=16),
            ],
        )
        child = rg.children[0]
        assert child.effective_font_size == 14
        assert child.effective_dot_size == 16

    def test_layout(self):
        r = Radio(label="选项")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = r.layout(constraints)
        assert w > 0
        assert h > 0

    def test_in_radio_group_click_selects(self):
        r1 = Radio(label="A", value="a")
        r2 = Radio(label="B", value="b")
        RadioGroup(value="a", children=[r1, r2])

        # 布局以设置尺寸，使 hit_test 通过
        constraints = BoxConstraints(0, 500, 0, 500)
        r1.layout(constraints)
        r2.layout(constraints)

        # simulate mouse up to select r2
        evt = MouseInputEvent(
            EventType.MOUSE_UP,
            MouseEvent(x=5, y=5, button="left"),
            source=None,
        )
        r2._pressed = True
        r2._handle_press_up(evt)
        assert r1.checked is False
        assert r2.checked is True
