from tiny_gui.ui import BoxConstraints, Rate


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
        # None = 使用 size 档位默认值（DEFAULT 档 = 主题 rate_star_size）
        assert r._star_size is None
        assert r.effective_star_size == 20

    def test_size_tiers(self):
        assert Rate(size="small").get_preferred_size()[1] == 16
        assert Rate().get_preferred_size()[1] == 20
        assert Rate(size="large").get_preferred_size()[1] == 24

    def test_custom_star_size_overrides_size(self):
        r = Rate(size="large", star_size=32)
        assert r.effective_star_size == 32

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
