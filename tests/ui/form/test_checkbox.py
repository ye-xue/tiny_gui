from tiny_gui.ui import Component, BoxConstraints, Checkbox
from tiny_gui.ui.enums import ComponentSize, CheckState


class TestCheckbox:

    def test_default(self):
        c = Checkbox()
        assert c.checked is False
        assert c.indeterminate is False
        assert c.label == ""
        assert c.size == ComponentSize.DEFAULT
        assert c.enabled is True

    def test_with_label(self):
        c = Checkbox(label="同意")
        assert c.label == "同意"

    def test_checked(self):
        c = Checkbox(checked=True)
        assert c.checked is True

    def test_indeterminate(self):
        c = Checkbox(indeterminate=True)
        assert c.indeterminate is True

    def test_disabled(self):
        c = Checkbox(enabled=False)
        assert c.enabled is False

    def test_size_enum(self):
        c = Checkbox(size=ComponentSize.SMALL)
        assert c.size == ComponentSize.SMALL

    def test_size_string(self):
        c = Checkbox(size="large")
        assert c.size == ComponentSize.LARGE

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

    def test_all_sizes(self):
        for cs in ComponentSize:
            c = Checkbox(size=cs)
            assert c.size == cs
