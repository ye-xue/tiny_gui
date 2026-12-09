from tiny_gui.theme import theme_manager
from tiny_gui.ui import BoxConstraints, Rate

from ..display._spy_context import SpyContext


class TestRate:
    def test_default(self):
        r = Rate()
        assert r.value == 0
        assert r.count == 5
        assert r.allow_half is False
        assert r.read_only is False

    def test_with_value(self):
        r = Rate(value=3)
        assert r.value == 3

    def test_max_count(self):
        r = Rate(count=10)
        assert r.count == 10

    def test_allow_half(self):
        r = Rate(allow_half=True)
        assert r.allow_half is True

    def test_readonly(self):
        r = Rate(read_only=True)
        assert r.read_only is True

    def test_default_star_size(self):
        r = Rate()
        # None = 使用 size 档位默认值（DEFAULT 档 = metrics star_size）
        assert r.star_size is None
        assert r.effective_star_size == 20

    def test_size_tiers(self):
        assert Rate(size="small").get_preferred_size()[1] == 15
        assert Rate().get_preferred_size()[1] == 20
        assert Rate(size="large").get_preferred_size()[1] == 25

    def test_gap_is_uniform(self):
        # antd Rate：星间距固定 marginXS = 8
        for size in ("small", "medium", "large"):
            assert Rate(size=size).effective_gap == 8

    def test_custom_star_size_overrides_size(self):
        r = Rate(size="large", star_size=32)
        assert r.effective_star_size == 32

    def test_custom_star_size(self):
        r = Rate(star_size=24)
        assert r.star_size == 24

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


class TestRateDisabledRendering:
    """禁用态对齐 antd：只禁用交互，保留填充/空星颜色对比，分值可辨识"""

    def _draw_texts(self, rate):
        ctx = SpyContext()
        rate.render(ctx)
        return ctx, [c for c in ctx.calls if c["method"] == "draw_text"]

    def test_disabled_keeps_active_and_void_contrast(self):
        theme = theme_manager.current_theme
        _ctx, calls = self._draw_texts(Rate(value=3, disabled=True))
        assert len(calls) == 5
        assert all(c["color"] == theme.yellow for c in calls[:3])
        assert all(c["color"] == theme.fill_secondary for c in calls[3:])
        # 回归：禁用态曾把填充星与空星统一成 fill，导致五颗星同色无法分辨
        assert len({c["color"] for c in calls}) == 2

    def test_disabled_colors_match_enabled(self):
        _ctx, enabled = self._draw_texts(Rate(value=3))
        _ctx, disabled = self._draw_texts(Rate(value=3, disabled=True))
        assert [c["color"] for c in disabled] == [c["color"] for c in enabled]

    def test_disabled_half_star_preserved(self):
        theme = theme_manager.current_theme
        ctx, calls = self._draw_texts(Rate(value=2.5, allow_half=True, disabled=True))
        # 2 颗填充 + 1 颗半星（void 底 + 裁剪后的 active 覆盖）+ 2 颗空星
        assert [c["color"] for c in calls] == [
            theme.yellow,
            theme.yellow,
            theme.fill_secondary,
            theme.yellow,
            theme.fill_secondary,
            theme.fill_secondary,
        ]
        clips = [c for c in ctx.calls if c["method"] == "clip_rect"]
        assert len(clips) == 1
        assert clips[0]["w"] == Rate(value=2.5, allow_half=True).effective_star_size / 2
