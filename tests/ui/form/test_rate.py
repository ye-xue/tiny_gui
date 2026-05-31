from tiny_gui.ui import Component, BoxConstraints, Rate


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

    def test_default_star_size(self):
        r = Rate()
        assert r._star_size == Rate.DEFAULT_STAR_SIZE

    def test_custom_star_size(self):
        r = Rate(star_size=24)
        assert r._star_size == 24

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
