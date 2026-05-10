from tiny_gui.ui import Component, BoxConstraints, Progress
from tiny_gui.ui.enums import ComponentSize


class TestProgress:

    def test_default(self):
        p = Progress()
        assert p.value == 0
        assert p.max_value == 100
        assert p.indeterminate is False
        assert p.circle is False
        assert p.show_text is False

    def test_with_value(self):
        p = Progress(value=50)
        assert p.value == 50

    def test_percentage(self):
        p = Progress(value=50, max_value=100)
        assert p.percentage == 50.0

    def test_value_clamped(self):
        p = Progress(value=150)
        assert p.value == 100
        p2 = Progress(value=-10)
        assert p2.value == 0

    def test_circle_mode(self):
        p = Progress(value=50, circle=True)
        assert p.circle is True

    def test_indeterminate(self):
        p = Progress(indeterminate=True)
        assert p.indeterminate is True

    def test_show_text(self):
        p = Progress(value=75, show_text=True)
        assert p.show_text is True

    def test_size_enum(self):
        p = Progress(size=ComponentSize.SMALL)
        assert p.size == ComponentSize.SMALL

    def test_size_string(self):
        p = Progress(size="large")
        assert p.size == ComponentSize.LARGE

    def test_layout_bar(self):
        p = Progress(value=50)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = p.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_circle(self):
        p = Progress(value=50, circle=True)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = p.layout(constraints)
        assert w > 0
        assert h > 0

    def test_value_setter(self):
        p = Progress(value=0)
        p.value = 80
        assert p.value == 80

    def test_value_setter_clamped(self):
        p = Progress(value=0)
        p.value = 200
        assert p.value == 100
