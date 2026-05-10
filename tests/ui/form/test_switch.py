from tiny_gui.ui import Component, BoxConstraints, Switch
from tiny_gui.ui.enums import ComponentSize


class TestSwitch:

    def test_default(self):
        s = Switch()
        assert s.value is False
        assert s.label == ""
        assert s.size == ComponentSize.DEFAULT
        assert s.enabled is True

    def test_with_value(self):
        s = Switch(value=True)
        assert s.value is True

    def test_with_label(self):
        s = Switch(label="开关")
        assert s.label == "开关"

    def test_active_text(self):
        s = Switch(active_text="开")
        assert s.active_text == "开"

    def test_inactive_text(self):
        s = Switch(inactive_text="关")
        assert s.inactive_text == "关"

    def test_disabled(self):
        s = Switch(enabled=False)
        assert s.enabled is False

    def test_size_small(self):
        s = Switch(size=ComponentSize.SMALL)
        assert s.size == ComponentSize.SMALL

    def test_size_string(self):
        s = Switch(size="large")
        assert s.size == ComponentSize.LARGE

    def test_layout(self):
        s = Switch(label="开关")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_on(self):
        s = Switch(value=True)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w > 0
        assert h > 0

    def test_all_sizes(self):
        for cs in ComponentSize:
            s = Switch(size=cs)
            assert s.size == cs
