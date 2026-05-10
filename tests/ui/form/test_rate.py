from tiny_gui.ui import Component, BoxConstraints, Rate
from tiny_gui.ui.enums import ComponentSize


class TestRate:

    def test_default(self):
        r = Rate()
        assert r.value == 0
        assert r.max_count == 5
        assert r.allow_half is False
        assert r.readonly is False

    def test_with_value(self):
        r = Rate(value=3)
        assert r.value == 3

    def test_max_count(self):
        r = Rate(max_count=10)
        assert r.max_count == 10

    def test_allow_half(self):
        r = Rate(allow_half=True)
        assert r.allow_half is True

    def test_readonly(self):
        r = Rate(readonly=True)
        assert r.readonly is True

    def test_size(self):
        r = Rate(size=ComponentSize.SMALL)
        assert r.size == ComponentSize.SMALL

    def test_layout(self):
        r = Rate()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = r.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_with_value(self):
        r = Rate(value=4)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = r.layout(constraints)
        assert w > 0
        assert h > 0

    def test_all_sizes(self):
        for cs in ComponentSize:
            r = Rate(size=cs)
            assert r.size == cs
