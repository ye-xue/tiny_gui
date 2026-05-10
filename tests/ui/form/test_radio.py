from tiny_gui.ui import Component, BoxConstraints, Radio
from tiny_gui.ui.form.radio import RadioGroup
from tiny_gui.ui.enums import ComponentSize


class TestRadioGroup:

    def test_default(self):
        rg = RadioGroup()
        assert rg.value is None

    def test_with_value(self):
        rg = RadioGroup(value="option1")
        assert rg.value == "option1"

    def test_register(self):
        rg = RadioGroup()
        r = Radio(label="选项1", value="opt1", group=rg)
        rg.register(r)
        assert r in rg._radios


class TestRadio:

    def test_default(self):
        r = Radio()
        assert r.label == ""
        assert r.checked is False
        assert r.size == ComponentSize.DEFAULT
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

    def test_size(self):
        r = Radio(size=ComponentSize.SMALL)
        assert r.size == ComponentSize.SMALL

    def test_layout(self):
        r = Radio(label="选项")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = r.layout(constraints)
        assert w > 0
        assert h > 0

    def test_with_group(self):
        rg = RadioGroup(value="opt1")
        r1 = Radio(label="选项1", value="opt1", group=rg)
        r2 = Radio(label="选项2", value="opt2", group=rg)
        rg.register(r1)
        rg.register(r2)
        r1._update_from_group()
        assert r1.checked is True
