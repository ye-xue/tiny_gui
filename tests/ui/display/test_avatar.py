from tiny_gui.ui import Component, BoxConstraints, Avatar
from tiny_gui.ui.enums import ComponentSize


class TestAvatar:

    def test_default(self):
        a = Avatar()
        assert a.text == ""
        assert a.size == ComponentSize.DEFAULT
        assert a.circle is True

    def test_with_text(self):
        a = Avatar(text="U")
        assert a.text == "U"

    def test_size_small(self):
        a = Avatar(text="S", size=ComponentSize.SMALL)
        assert a.size == ComponentSize.SMALL

    def test_size_large(self):
        a = Avatar(text="L", size="large")
        assert a.size == ComponentSize.LARGE

    def test_circle(self):
        a = Avatar(text="U", circle=True)
        assert a.circle is True

    def test_square(self):
        a = Avatar(text="U", circle=False)
        assert a.circle is False

    def test_layout(self):
        a = Avatar(text="U")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = a.layout(constraints)
        assert w > 0
        assert h > 0
        assert w == h

    def test_layout_small(self):
        a = Avatar(text="S", size=ComponentSize.SMALL)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = a.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_large(self):
        a = Avatar(text="L", size=ComponentSize.LARGE)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = a.layout(constraints)
        assert w > 0
        assert h > 0

    def test_text_setter(self):
        a = Avatar(text="A")
        a.text = "B"
        assert a.text == "B"

    def test_size_setter(self):
        a = Avatar(text="U", size="default")
        a.size = ComponentSize.LARGE
        assert a.size == ComponentSize.LARGE

    def test_all_sizes(self):
        for cs in ComponentSize:
            a = Avatar(text="X", size=cs)
            assert a.size == cs
