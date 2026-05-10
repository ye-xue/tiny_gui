from tiny_gui.ui import Component, BoxConstraints, Divider, Text
from tiny_gui.ui.enums import DividerDirection


class TestDivider:

    def test_default_horizontal(self):
        d = Divider()
        assert d.direction == DividerDirection.HORIZONTAL
        assert d.text == ""
        assert d.dashed is False

    def test_with_text(self):
        d = Divider(text="分割线")
        assert d.text == "分割线"

    def test_vertical(self):
        d = Divider(direction="vertical")
        assert d.direction == DividerDirection.VERTICAL

    def test_dashed(self):
        d = Divider(dashed=True)
        assert d.dashed is True

    def test_layout_horizontal(self):
        d = Divider()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_vertical(self):
        d = Divider(direction=DividerDirection.VERTICAL)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w > 0
        assert h > 0

    def test_direction_setter(self):
        d = Divider()
        d.direction = "vertical"
        assert d.direction == DividerDirection.VERTICAL
        d.direction = DividerDirection.HORIZONTAL
        assert d.direction == DividerDirection.HORIZONTAL

    def test_enum_string_conversion(self):
        d = Divider(direction="horizontal")
        assert d.direction == DividerDirection.HORIZONTAL
        d2 = Divider(direction="vertical")
        assert d2.direction == DividerDirection.VERTICAL
