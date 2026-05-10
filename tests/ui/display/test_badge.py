from tiny_gui.ui import Component, BoxConstraints, Badge, Text
from tiny_gui.ui.enums import ComponentType


class TestBadge:

    def test_default(self):
        b = Badge()
        assert b.value == 0
        assert b.max == 99
        assert b.dot is False
        assert b.hidden is False

    def test_with_value(self):
        b = Badge(value=5)
        assert b.value == 5

    def test_max_overflow(self):
        b = Badge(value=100, max=99)
        display_text = b._get_display_text()
        assert display_text == "99+"

    def test_within_max(self):
        b = Badge(value=50, max=99)
        display_text = b._get_display_text()
        assert display_text == "50"

    def test_dot_mode(self):
        b = Badge(dot=True)
        display_text = b._get_display_text()
        assert display_text == ""

    def test_hidden(self):
        b = Badge(hidden=True)
        assert b.hidden is True

    def test_with_child(self):
        child = Text(text="消息")
        b = Badge(value=3, child=child)
        assert b.children is not None
        assert len(b.children) > 0

    def test_layout_with_child(self):
        child = Text(text="消息")
        b = Badge(value=3, child=child)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = b.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_without_child(self):
        b = Badge(value=3)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = b.layout(constraints)
        assert w > 0
        assert h > 0

    def test_value_setter(self):
        b = Badge(value=0)
        b.value = 10
        assert b.value == 10

    def test_dot_setter(self):
        b = Badge(dot=False)
        b.dot = True
        assert b.dot is True

    def test_hidden_setter(self):
        b = Badge(hidden=False)
        b.hidden = True
        assert b.hidden is True
