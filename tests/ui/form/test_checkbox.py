from tiny_gui.ui import BoxConstraints, Checkbox
from tiny_gui.ui.enums import CheckState


class TestCheckbox:
    def test_default(self):
        c = Checkbox()
        assert c.checked is False
        assert c.indeterminate is False
        assert c.label == ""
        assert c.enabled is True

    def test_with_label(self):
        c = Checkbox(label="同意")
        assert c.label == "同意"

    def test_with_value(self):
        c = Checkbox(label="选项", value="opt_a")
        assert c.value == "opt_a"

    def test_value_defaults_to_label(self):
        c = Checkbox(label="选项A")
        assert c.value == "选项A"

    def test_checked(self):
        c = Checkbox(checked=True)
        assert c.checked is True

    def test_indeterminate(self):
        c = Checkbox(indeterminate=True)
        assert c.indeterminate is True

    def test_disabled(self):
        c = Checkbox(enabled=False)
        assert c.enabled is False

    def test_custom_box_size(self):
        c = Checkbox(box_size=20)
        assert c._box_size == 20

    def test_custom_font_size(self):
        c = Checkbox(font_size=14)
        assert c.font_size == 14

    def test_layout(self):
        c = Checkbox(label="选项")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w > 0
        assert h > 0

    def test_check_state_unchecked(self):
        c = Checkbox(checked=False, indeterminate=False)
        assert c.check_state == CheckState.UNCHECKED

    def test_check_state_checked(self):
        c = Checkbox(checked=True)
        assert c.check_state == CheckState.CHECKED

    def test_check_state_indeterminate(self):
        c = Checkbox(indeterminate=True)
        assert c.check_state == CheckState.INDETERMINATE
