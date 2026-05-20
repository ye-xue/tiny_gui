"""测试字体回退功能

本测试覆盖：
1. Font dataclass 的 fallback_families 字段和默认值
2. DEFAULT_FALLBACK_FAMILIES 常量
3. _get_fallback_chain() 回退链构建
4. _font_has_glyph() 字形检测
5. _split_text_by_font() 文本分段
6. 渲染器 measure_text 字体回退（GDI+ 和 D2D）
7. 缓存清理
8. 边界条件
"""

import pytest

from tiny_gui.platform.rendering import Font, DEFAULT_FALLBACK_FAMILIES


# ==================== 1. Font dataclass 测试 ====================

class TestFontDataclass:

    def test_default_fallback_families_empty(self):
        font = Font()
        assert font.fallback_families == ()

    def test_default_fallback_families_empty_explicit(self):
        font = Font(family="Consolas", size=16, weight=700, italic=True)
        assert font.fallback_families == ()

    def test_custom_fallback_families(self):
        font = Font(fallback_families=("Arial", "SimSun"))
        assert font.fallback_families == ("Arial", "SimSun")

    def test_custom_fallback_single(self):
        font = Font(fallback_families=("Microsoft YaHei",))
        assert font.fallback_families == ("Microsoft YaHei",)

    def test_default_fields_unchanged(self):
        font = Font()
        assert font.family == "Microsoft YaHei"
        assert font.size == 14
        assert font.weight == 400
        assert font.italic is False
        assert font.underline is False
        assert font.strikeout is False

    def test_equality_with_same_fallback(self):
        f1 = Font(family="Arial", fallback_families=("SimSun",))
        f2 = Font(family="Arial", fallback_families=("SimSun",))
        assert f1 == f2

    def test_inequality_different_fallback(self):
        f1 = Font(family="Arial", fallback_families=("SimSun",))
        f2 = Font(family="Arial", fallback_families=("Microsoft YaHei",))
        assert f1 != f2

    def test_inequality_fallback_vs_no_fallback(self):
        f1 = Font(family="Arial", fallback_families=("SimSun",))
        f2 = Font(family="Arial")
        assert f1 != f2


# ==================== 2. DEFAULT_FALLBACK_FAMILIES 测试 ====================

class TestDefaultFallbackFamilies:

    def test_not_empty(self):
        assert len(DEFAULT_FALLBACK_FAMILIES) > 0

    def test_is_tuple(self):
        assert isinstance(DEFAULT_FALLBACK_FAMILIES, tuple)

    def test_contains_microsoft_ya_hei(self):
        assert "Microsoft YaHei" in DEFAULT_FALLBACK_FAMILIES

    def test_contains_emoji_font(self):
        assert "Segoe UI Emoji" in DEFAULT_FALLBACK_FAMILIES

    def test_contains_symbol_font(self):
        assert "Segoe UI Symbol" in DEFAULT_FALLBACK_FAMILIES

    def test_contains_fallback_sans(self):
        assert "Arial" in DEFAULT_FALLBACK_FAMILIES

    def test_from_main_package(self):
        from tiny_gui import DEFAULT_FALLBACK_FAMILIES as df
        assert df == DEFAULT_FALLBACK_FAMILIES


# ==================== 3. _get_fallback_chain 测试 ====================

class TestGetFallbackChain:

    def test_returns_default_when_empty(self):
        from tiny_gui.platform.gdiplus_renderer import _get_fallback_chain
        font = Font(family="Arial")
        chain = _get_fallback_chain(font)
        assert chain == DEFAULT_FALLBACK_FAMILIES

    def test_returns_custom_when_specified(self):
        from tiny_gui.platform.gdiplus_renderer import _get_fallback_chain
        custom = ("SimSun", "KaiTi")
        font = Font(family="Arial", fallback_families=custom)
        chain = _get_fallback_chain(font)
        assert chain == custom

    def test_custom_chain_overrides_default(self):
        from tiny_gui.platform.gdiplus_renderer import _get_fallback_chain
        custom = ("SimSun",)
        font = Font(family="Arial", fallback_families=custom)
        chain = _get_fallback_chain(font)
        assert chain == custom
        assert chain != DEFAULT_FALLBACK_FAMILIES


# ==================== 4. _font_has_glyph 字形检测测试 ====================

@pytest.fixture(scope="module")
def _init_gdi():
    """初始化 GDI+（模块级别，只初始化一次）"""
    from tiny_gui.platform.gdiplus_renderer import initialize_gdiplus
    initialize_gdiplus()
    yield


class TestFontHasGlyph:

    def test_ascii_char_present(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _font_has_glyph
        assert _font_has_glyph("Consolas", "A") is True
        assert _font_has_glyph("Microsoft YaHei", "A") is True

    def test_cjk_char_in_cjk_font(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _font_has_glyph
        assert _font_has_glyph("Microsoft YaHei", u"\u4e2d") is True  # 中
        assert _font_has_glyph("SimSun", u"\u4e2d") is True

    def test_empty_char_returns_false(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _font_has_glyph
        assert _font_has_glyph("Consolas", "") is False

    def test_empty_family_returns_false(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _font_has_glyph
        assert _font_has_glyph("", "A") is False

    def test_numeric_char_present(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _font_has_glyph
        assert _font_has_glyph("Consolas", "1") is True
        assert _font_has_glyph("Arial", "9") is True

    def test_symbol_chars_present(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _font_has_glyph
        for ch in ("!", "@", "#", "$", "%", " ", "."):
            assert _font_has_glyph("Arial", ch) is True, f"Arial should have '{ch}'"

    def test_result_is_cached(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _font_has_glyph, _glyph_cache
        _glyph_cache.clear()
        _font_has_glyph("Consolas", "A", 400, False)
        cache_key = ("Consolas", 400, False, "A")
        assert cache_key in _glyph_cache
        assert _glyph_cache[cache_key] is True

    def test_mixed_weight_and_italic_in_cache(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _font_has_glyph, _glyph_cache
        _glyph_cache.clear()
        _font_has_glyph("Consolas", "A", 400, False)
        _font_has_glyph("Consolas", "A", 700, False)
        _font_has_glyph("Consolas", "A", 400, True)
        assert ("Consolas", 400, False, "A") in _glyph_cache
        assert ("Consolas", 700, False, "A") in _glyph_cache
        assert ("Consolas", 400, True, "A") in _glyph_cache


# ==================== 5. _split_text_by_font 文本分段测试 ====================

class TestSplitTextByFont:

    def test_empty_text_returns_empty(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        result = _split_text_by_font("", font)
        assert result == []

    def test_pure_ascii_no_fallback_needed(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        result = _split_text_by_font("Hello World", font)
        assert len(result) == 1
        assert result[0][0] == "Consolas"
        assert result[0][1] == "Hello World"

    def test_pure_cjk_with_cjk_font(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Microsoft YaHei")
        result = _split_text_by_font(u"\u4f60\u597d\u4e16\u754c", font)  # 你好世界
        assert len(result) == 1
        assert result[0][0] == "Microsoft YaHei"

    def test_single_character(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        result = _split_text_by_font("X", font)
        assert len(result) == 1
        assert result[0][1] == "X"

    def test_all_segments_concatenate_to_original(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        text = u"Hello\u4f60\u597dWorld\u4e16\u754c123"
        result = _split_text_by_font(text, font)
        reconstructed = "".join(seg[1] for seg in result)
        assert reconstructed == text

    def test_no_duplicate_families_adjacent(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        result = _split_text_by_font("ABC DEF", font)
        assert len(result) == 1

    def test_segments_are_tuples(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        result = _split_text_by_font("Test", font)
        for seg in result:
            assert isinstance(seg, tuple)
            assert len(seg) == 2
            assert isinstance(seg[0], str)
            assert isinstance(seg[1], str)

    def test_custom_fallback_chain(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas", fallback_families=("Arial",))
        result = _split_text_by_font("Hello", font)
        assert result[0][0] == "Consolas"

    def test_mixed_emoji_text(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        text = "Hello \u2605 World"  # ★ (BLACK STAR)
        result = _split_text_by_font(text, font)
        reconstructed = "".join(seg[1] for seg in result)
        assert reconstructed == text


# ==================== 6. GDI+ Renderer measure_text 测试 ====================

@pytest.fixture(scope="module")
def _gdiplus_renderer():
    from tiny_gui.platform.gdiplus_renderer import GDIPlusRenderer, initialize_gdiplus
    initialize_gdiplus()
    renderer = GDIPlusRenderer()
    yield renderer
    renderer.shutdown()


class TestGDIPlusMeasureText:

    def test_measure_ascii_text(self, _gdiplus_renderer):
        font = Font(family="Consolas", size=14)
        w, h = _gdiplus_renderer.measure_text("Hello", font)
        assert w > 0
        assert h > 0

    def test_measure_empty_text(self, _gdiplus_renderer):
        font = Font(family="Consolas")
        w, h = _gdiplus_renderer.measure_text("", font)
        assert w == 0
        assert h == 0

    def test_measure_mixed_text(self, _gdiplus_renderer):
        font = Font(family="Consolas", size=14)
        w, h = _gdiplus_renderer.measure_text(u"Hello\u4f60\u597dWorld", font)
        assert w > 0
        assert h > 0

    def test_measure_single_char(self, _gdiplus_renderer):
        font = Font(family="Consolas", size=14)
        w_single, _ = _gdiplus_renderer.measure_text("A", font)
        w_double, _ = _gdiplus_renderer.measure_text("AB", font)
        assert w_double > w_single

    def test_measure_with_fallback_font(self, _gdiplus_renderer):
        font = Font(family="Consolas", size=14,
                     fallback_families=("Microsoft YaHei",))
        w, h = _gdiplus_renderer.measure_text(u"Hello\u4f60\u597d", font)
        assert w > 0
        assert h > 0

    def test_measure_with_bold_italic(self, _gdiplus_renderer):
        font = Font(family="Consolas", size=14, weight=700, italic=True)
        w, h = _gdiplus_renderer.measure_text("Hello", font)
        assert w > 0
        assert h > 0


# ==================== 7. D2D Renderer measure_text 测试 ====================

@pytest.fixture(scope="module")
def _d2d_renderer():
    from tiny_gui.platform.d2d_renderer import D2DRenderer, DIRECT2D_AVAILABLE
    if not DIRECT2D_AVAILABLE:
        pytest.skip("Direct2D 不可用")
    renderer = D2DRenderer()
    yield renderer
    renderer.shutdown()


class TestD2DMeasureText:

    def test_measure_ascii_text(self, _d2d_renderer):
        font = Font(family="Consolas", size=14)
        w, h = _d2d_renderer.measure_text("Hello", font)
        assert w > 0
        assert h > 0

    def test_measure_empty_text(self, _d2d_renderer):
        font = Font(family="Consolas")
        w, h = _d2d_renderer.measure_text("", font)
        assert w == 0
        assert h == 0

    def test_measure_mixed_text(self, _d2d_renderer):
        font = Font(family="Consolas", size=14)
        w, h = _d2d_renderer.measure_text(u"Hello\u4f60\u597dWorld", font)
        assert w > 0
        assert h > 0

    def test_measure_single_char(self, _d2d_renderer):
        font = Font(family="Consolas", size=14)
        w_single, _ = _d2d_renderer.measure_text("A", font)
        w_double, _ = _d2d_renderer.measure_text("AB", font)
        assert w_double > w_single

    def test_measure_with_fallback_font(self, _d2d_renderer):
        font = Font(family="Consolas", size=14,
                     fallback_families=("Microsoft YaHei",))
        w, h = _d2d_renderer.measure_text(u"Hello\u4f60\u597d", font)
        assert w > 0
        assert h > 0

    def test_measure_bold_italic(self, _d2d_renderer):
        font = Font(family="Consolas", size=14, weight=700, italic=True)
        w, h = _d2d_renderer.measure_text("Hello", font)
        assert w > 0
        assert h > 0


# ==================== 8. 边界条件测试 ====================

class TestEdgeCases:

    def test_very_long_text_measure(self, _gdiplus_renderer):
        font = Font(family="Consolas", size=14)
        long_text = "A" * 1000
        w, h = _gdiplus_renderer.measure_text(long_text, font)
        assert w > 0
        assert h > 0

    def test_unicode_special_chars(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        text = u"\u00A9\u00AE\u2122\u00B0\u00B1\u00BD"  # (c)(r)(tm)deg+-1/2
        result = _split_text_by_font(text, font)
        reconstructed = "".join(seg[1] for seg in result)
        assert reconstructed == text

    def test_newline_tab_in_text(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        text = "Line1\nLine2\tTab"
        result = _split_text_by_font(text, font)
        reconstructed = "".join(seg[1] for seg in result)
        assert reconstructed == text

    def test_only_whitespace(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        result = _split_text_by_font("   \t  ", font)
        assert len(result) >= 1

    def test_multiple_fonts_in_result(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font
        font = Font(family="Consolas")
        result = _split_text_by_font("Test String", font)
        for family, segment in result:
            assert family
            assert isinstance(family, str)
            assert segment

    def test_fallback_chain_does_not_include_primary(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _split_text_by_font, _get_fallback_chain
        font = Font(family="Consolas")
        chain = _get_fallback_chain(font)
        assert "Consolas" not in chain


# ==================== 9. 缓存清理测试 ====================

class TestCacheCleanup:

    def test_glyph_cache_can_be_cleared(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import (
            _font_has_glyph, _glyph_cache, _cleanup_glyph_cache
        )
        _glyph_cache.clear()
        _font_has_glyph("Consolas", "A")
        assert len(_glyph_cache) > 0
        _cleanup_glyph_cache()
        assert len(_glyph_cache) == 0

    def test_glyph_cache_fills_on_use(self, _init_gdi):
        from tiny_gui.platform.gdiplus_renderer import _font_has_glyph, _glyph_cache
        _glyph_cache.clear()
        assert len(_glyph_cache) == 0
        _font_has_glyph("Consolas", "X")
        assert len(_glyph_cache) > 0