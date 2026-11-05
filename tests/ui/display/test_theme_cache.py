"""ThemeCacheMixin 独立测试

验证 render/theme_cache.py 拆分后的：
1. 主题色缓存（_theme_color / _theme_rgb / _theme_color_alpha）
2. 字体缓存（_get_body_font）
3. 精确文本测量（_measure_text_precise）+ 缓存命中
4. 缓存失效（_invalidate_text_measure_cache / _invalidate_theme_cache）
5. 无 context 时回退到估算

使用最小宿主类测试 Mixin，避免依赖完整 VirtualTable 初始化。
"""

import pytest

from tiny_gui.core import Color, Font
from tiny_gui.libs.lru_cache import LruCache
from tiny_gui.ui.display.virtual_table.render.theme_cache import ThemeCacheMixin


class _FakeMeasureContext:
    """模拟 IGraphicsContext.measure_text，返回可控的固定宽度"""

    def __init__(self, width_map=None, default_width=50):
        self.width_map = width_map or {}
        self.default_width = default_width
        self.call_count = 0

    def measure_text(self, text, font):
        self.call_count += 1
        w = self.width_map.get(text, self.default_width)
        return (w, font.size)


class _Host(ThemeCacheMixin):
    """最小宿主类，提供 Mixin 所需的属性"""

    _ASCII_CHAR_W = 7.0
    _CJK_CHAR_W = 14.0

    def __init__(self):
        self._theme_color_cache = {}
        self._theme_rgb_cache = {}
        self._text_measure_cache = LruCache(max_size=2000)
        self._measure_context = None
        self._measure_dpi_scale = 1.0
        self._body_font_cache = None

    # Mixin 的 _measure_text_precise 在无 context 时回退到 _measure_text
    def _measure_text(self, text):
        if not text:
            return 0.0
        width = 0.0
        for ch in str(text):
            cp = ord(ch)
            if cp < 0x80:
                width += self._ASCII_CHAR_W
            else:
                width += self._CJK_CHAR_W
        return width


@pytest.fixture
def host():
    return _Host()


# ===== 导入与类定义验证 =====


class TestThemeCacheMixinImport:
    def test_import_path(self):
        assert ThemeCacheMixin.__module__ == "tiny_gui.ui.display.virtual_table.render.theme_cache"

    def test_class_name(self):
        assert ThemeCacheMixin.__name__ == "ThemeCacheMixin"

    def test_methods_exist(self):
        for method in (
            "_theme_color",
            "_theme_rgb",
            "_theme_color_alpha",
            "_get_body_font",
            "_set_measure_context",
            "_measure_text_precise",
            "_invalidate_text_measure_cache",
            "_invalidate_theme_cache",
        ):
            assert callable(getattr(ThemeCacheMixin, method, None)), f"missing method: {method}"


# ===== 主题色缓存 =====


class TestThemeColorCache:
    def test_theme_color_returns_color_instance(self, host):
        c = host._theme_color("#ff0000")
        assert isinstance(c, Color)
        assert c.r == 255 and c.g == 0 and c.b == 0

    def test_theme_color_caches_instance(self, host):
        """同一 hex 多次调用应返回同一 Color 实例（缓存命中）"""
        c1 = host._theme_color("#00ff00")
        c2 = host._theme_color("#00ff00")
        assert c1 is c2  # 同一对象引用
        assert len(host._theme_color_cache) == 1

    def test_theme_color_different_keys(self, host):
        c1 = host._theme_color("#ff0000")
        c2 = host._theme_color("#00ff00")
        assert c1 is not c2
        assert len(host._theme_color_cache) == 2

    def test_theme_rgb_returns_tuple(self, host):
        rgb = host._theme_rgb("#ff0000")
        assert rgb == (255, 0, 0)
        assert isinstance(rgb, tuple)

    def test_theme_rgb_caches_tuple(self, host):
        rgb1 = host._theme_rgb("#00ff00")
        rgb2 = host._theme_rgb("#00ff00")
        assert rgb1 is rgb2  # tuple 不可变，缓存应返回同一对象
        assert len(host._theme_rgb_cache) == 1

    def test_theme_color_alpha_uses_rgb_cache(self, host):
        """_theme_color_alpha 基于 _theme_rgb 缓存构造带 alpha 的 Color"""
        c = host._theme_color_alpha("#ff0000", 128)
        assert c.r == 255 and c.g == 0 and c.b == 0 and c.a == 128
        # 同时应填充 rgb 缓存
        assert "#ff0000" in host._theme_rgb_cache

    def test_theme_color_alpha_different_alpha(self, host):
        c1 = host._theme_color_alpha("#ff0000", 30)
        c2 = host._theme_color_alpha("#ff0000", 180)
        assert c1.a == 30
        assert c2.a == 180
        # rgb 缓存只应有一个条目
        assert len(host._theme_rgb_cache) == 1


# ===== 字体缓存 =====


class TestBodyFontCache:
    def test_get_body_font_returns_font(self, host):
        font = host._get_body_font()
        assert isinstance(font, Font)

    def test_get_body_font_caches_instance(self, host):
        f1 = host._get_body_font()
        f2 = host._get_body_font()
        assert f1 is f2

    def test_invalidate_theme_cache_clears_font(self, host):
        f1 = host._get_body_font()
        assert host._body_font_cache is not None
        host._invalidate_theme_cache()
        assert host._body_font_cache is None
        f2 = host._get_body_font()
        assert f2 is not f1  # 重新创建


# ===== 精确文本测量 =====


class TestMeasureTextPrecise:
    def test_empty_text_returns_zero(self, host):
        font = Font(size=14)
        assert host._measure_text_precise("", font) == 0.0

    def test_fallback_without_context(self, host):
        """无 context 时回退到 _measure_text 估算"""
        font = Font(size=14)
        w = host._measure_text_precise("hello", font)
        # 5 个 ASCII 字符 × 7.0 = 35.0
        assert w == 35.0

    def test_precise_with_context(self, host):
        """有 context 时使用 measure_text 精确测量"""
        ctx = _FakeMeasureContext(default_width=100)
        host._set_measure_context(ctx)
        font = Font(size=14)
        w = host._measure_text_precise("hello", font)
        assert w == 100.0
        assert ctx.call_count == 1

    def test_cache_hit_avoids_remeasure(self, host):
        """缓存命中时不再次调用 context.measure_text"""
        ctx = _FakeMeasureContext(default_width=100)
        host._set_measure_context(ctx)
        font = Font(size=14)
        host._measure_text_precise("hello", font)
        host._measure_text_precise("hello", font)
        host._measure_text_precise("hello", font)
        assert ctx.call_count == 1  # 只调用一次

    def test_cache_key_includes_font_size(self, host):
        """不同 font_size 应分别测量"""
        ctx = _FakeMeasureContext(default_width=100)
        host._set_measure_context(ctx)
        host._measure_text_precise("hello", Font(size=14))
        host._measure_text_precise("hello", Font(size=16))
        assert ctx.call_count == 2

    def test_cache_stores_correct_value(self, host):
        """缓存应存储精确测量值"""
        ctx = _FakeMeasureContext(width_map={"abc": 42})
        host._set_measure_context(ctx)
        font = Font(size=14)
        w1 = host._measure_text_precise("abc", font)
        assert w1 == 42.0
        # 第二次从缓存取
        ctx.width_map["abc"] = 999  # 改变源值，缓存应不受影响
        w2 = host._measure_text_precise("abc", font)
        assert w2 == 42.0

    def test_context_exception_falls_back(self, host):
        """context.measure_text 抛异常时回退到估算"""

        class BadContext:
            def measure_text(self, text, font):
                raise RuntimeError("boom")

        host._set_measure_context(BadContext())
        font = Font(size=14)
        w = host._measure_text_precise("hello", font)
        # 回退到估算：5 × 7.0 = 35.0
        assert w == 35.0

    def test_non_string_input_coerced(self, host):
        """非字符串输入应被转为字符串"""
        font = Font(size=14)
        w = host._measure_text_precise(12345, font)
        # "12345" 5 个 ASCII × 7.0 = 35.0
        assert w == 35.0


# ===== 缓存上限保护 =====


class TestCacheLimitProtection:
    def test_cache_lru_eviction_when_exceeding_limit(self, host):
        """超过 2000 条上限时使用 LRU 淘汰最旧条目（而非全量清空）

        LruCache 在 set() 时自动淘汰最久未使用的条目，避免全量清空引起的缓存抖动。
        """
        ctx = _FakeMeasureContext(default_width=50)
        host._set_measure_context(ctx)
        font = Font(size=14)
        # 填充 2001 条：LruCache(max_size=2000) 会在第 2001 次 set 时淘汰 text_0
        for i in range(2001):
            host._measure_text_precise(f"text_{i}", font)
        # 缓存大小受 max_size 限制
        assert len(host._text_measure_cache) == 2000
        # 缓存键含字体族 / 字重 / 斜体 / DPI（VT16），用同一 font 构造期望键
        def cache_key(text):
            return (text, font.size, font.family, font.weight, font.italic, host._measure_dpi_scale)

        # 最旧的 text_0 被淘汰
        assert cache_key("text_0") not in host._text_measure_cache
        # 最新的 text_2000 仍在缓存中
        assert cache_key("text_2000") in host._text_measure_cache


# ===== 缓存失效 =====


class TestCacheInvalidation:
    def test_invalidate_text_measure_cache(self, host):
        ctx = _FakeMeasureContext(default_width=50)
        host._set_measure_context(ctx)
        font = Font(size=14)
        host._measure_text_precise("hello", font)
        assert len(host._text_measure_cache) == 1
        host._invalidate_text_measure_cache()
        assert len(host._text_measure_cache) == 0

    def test_invalidate_theme_cache_clears_color(self, host):
        host._theme_color("#ff0000")
        host._theme_rgb("#00ff00")
        assert len(host._theme_color_cache) == 1
        assert len(host._theme_rgb_cache) == 1
        host._invalidate_theme_cache()
        assert len(host._theme_color_cache) == 0
        assert len(host._theme_rgb_cache) == 0

    def test_invalidate_theme_cache_clears_font(self, host):
        host._get_body_font()
        assert host._body_font_cache is not None
        host._invalidate_theme_cache()
        assert host._body_font_cache is None

    def test_invalidate_theme_cache_does_not_clear_text_measure(self, host):
        """主题缓存失效不应影响文本测量缓存（独立失效）"""
        ctx = _FakeMeasureContext(default_width=50)
        host._set_measure_context(ctx)
        font = Font(size=14)
        host._measure_text_precise("hello", font)
        host._invalidate_theme_cache()
        # 文本测量缓存应保留
        assert len(host._text_measure_cache) == 1

    def test_invalidate_text_measure_does_not_clear_theme(self, host):
        """文本测量缓存失效不应影响主题色缓存（独立失效）"""
        host._theme_color("#ff0000")
        host._invalidate_text_measure_cache()
        assert len(host._theme_color_cache) == 1


# ===== set_measure_context =====


class TestSetMeasureContext:
    def test_set_measure_context_stores(self, host):
        ctx = _FakeMeasureContext()
        host._set_measure_context(ctx)
        assert host._measure_context is ctx

    def test_set_measure_context_none(self, host):
        host._set_measure_context(None)
        assert host._measure_context is None
