from tiny_gui.ui import BoxConstraints, Switch


class TestSwitch:
    def test_default(self):
        s = Switch()
        assert s.checked is False
        assert s.text == ""
        assert s.enabled is True

    def test_with_value(self):
        s = Switch(checked=True)
        assert s.checked is True

    def test_with_label(self):
        s = Switch(text="开关")
        assert s.text == "开关"

    def test_active_text(self):
        s = Switch(checked_children="开")
        assert s.checked_children == "开"

    def test_inactive_text(self):
        s = Switch(un_checked_children="关")
        assert s.un_checked_children == "关"

    def test_disabled(self):
        s = Switch(disabled=True)
        assert s.enabled is False

    def test_custom_thumb_size(self):
        s = Switch(thumb_size=16)
        assert s.thumb_size == 16

    def test_custom_font_size(self):
        s = Switch(font_size=14)
        assert s.font_size == 14

    def test_layout(self):
        s = Switch(text="开关")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_on(self):
        s = Switch(checked=True)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w > 0
        assert h > 0
