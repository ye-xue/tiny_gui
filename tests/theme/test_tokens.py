"""测试新主题系统"""

import pytest

from tiny_gui.core import Color
from tiny_gui.theme import SeedTokens, Theme, theme_manager


class TestSeedTokens:
    def test_default_values(self):
        seeds = SeedTokens()
        assert seeds.name == "light"
        assert seeds.is_dark is False
        assert seeds.color_primary == "#409EFF"
        assert seeds.color_success == "#67C23A"
        assert seeds.color_warning == "#E6A23C"
        assert seeds.color_error == "#F56C6C"
        assert seeds.color_info == "#909399"
        assert seeds.color_bg_base == "#FFFFFF"
        assert seeds.color_text_base == "#000000"
        assert seeds.border_radius == 6
        assert seeds.font_size_base == 14
        assert seeds.spacing_unit == 4
        assert seeds.height_small == 24
        assert seeds.height_default == 32
        assert seeds.height_large == 40

    def test_custom_values(self):
        seeds = SeedTokens(
            name="custom",
            color_primary="#123456",
            border_radius=8,
            font_size_base=16,
        )
        assert seeds.name == "custom"
        assert seeds.color_primary == "#123456"
        assert seeds.border_radius == 8
        assert seeds.font_size_base == 16


class TestTheme:
    def test_theme_from_seeds(self):
        seeds = SeedTokens()
        theme = Theme(seeds)
        assert theme.name == "light"
        assert theme.is_dark is False

    def test_theme_color_properties_are_color_objects(self):
        theme = Theme(SeedTokens())
        assert isinstance(theme.primary, Color)
        assert isinstance(theme.success, Color)
        assert isinstance(theme.warning, Color)
        assert isinstance(theme.error, Color)
        assert isinstance(theme.info, Color)
        assert isinstance(theme.text, Color)
        assert isinstance(theme.text_secondary, Color)
        assert isinstance(theme.bg_container, Color)
        assert isinstance(theme.bg_layout, Color)
        assert isinstance(theme.border, Color)
        assert isinstance(theme.white, Color)
        assert isinstance(theme.black, Color)

    def test_theme_font_sizes(self):
        theme = Theme(SeedTokens())
        assert theme.font_size_base == 14
        assert theme.font_size_sm == 12
        assert theme.font_size_xs == 10
        assert theme.font_size_lg == 16
        assert theme.font_size_xl == 18

    def test_theme_line_heights(self):
        """行高令牌与字号配对（比例对齐 antd lineHeight/SM/LG）。"""
        theme = Theme(SeedTokens())
        assert theme.line_height_sm == 20
        assert theme.line_height_base == 22
        assert theme.line_height_lg == 24
        assert theme.line_height_xl == 26

    def test_theme_line_heights_follow_font_size_seed(self):
        theme = Theme(SeedTokens(font_size_base=16))
        assert theme.line_height_base == round(16 * 1.57)
        assert theme.line_height_sm == round(14 * 1.67)

    def test_theme_bg_code_is_dark_surface(self):
        """bg_code：两个主题下均为深色表面（Console / 代码块）。"""
        light = Theme(SeedTokens(name="light", is_dark=False))
        dark = Theme(SeedTokens(name="dark", is_dark=True, color_bg_base="#141414", color_text_base="#FFFFFF"))
        # 亮色主题：接近 #1F1F1F（背景基色混入 88% 文字色）
        assert light.bg_code.r < 64 and light.bg_code.g < 64 and light.bg_code.b < 64
        # 暗色主题：比页面底色更深，仍是深色表面
        assert dark.bg_code.r < 32 and dark.bg_code.g < 32 and dark.bg_code.b < 32
        assert dark.bg_code.r <= dark.bg_layout.r

    def test_theme_heights(self):
        theme = Theme(SeedTokens())
        assert theme.height_small == 24
        assert theme.height_default == 32
        assert theme.height_large == 40

    def test_theme_border_radius(self):
        theme = Theme(SeedTokens())
        assert theme.border_radius == 6
        assert theme.border_radius_sm == 4
        assert theme.border_radius_xs == 2
        assert theme.border_radius_lg == 8   # antd 5.x: lg = 8
        assert theme.border_radius_xl == 16  # antd 5.x: xl = 16
        assert theme.border_radius_full == 9999


class TestThemeManager:
    def test_current_theme_is_not_none(self):
        assert theme_manager.current_theme is not None

    def test_default_theme_is_light(self):
        assert theme_manager.current_theme.name == "light"
        assert theme_manager.current_theme.is_dark is False

    def test_set_theme_dark(self):
        theme_manager.set_theme("dark")
        try:
            assert theme_manager.current_theme.name == "dark"
            assert theme_manager.current_theme.is_dark is True
        finally:
            theme_manager.set_theme("light")

    def test_set_theme_invalid_raises(self):
        with pytest.raises(ValueError, match="not registered"):
            theme_manager.set_theme("nonexistent")

    def test_listener_notified(self):
        calls = []
        theme_manager.add_listener(lambda name: calls.append(name))
        try:
            theme_manager.set_theme("dark")
            assert calls == ["dark"]
        finally:
            theme_manager.set_theme("light")
            calls.clear()
            theme_manager.remove_listener(lambda name: None)

    def test_dark_theme_colors_differ(self):
        theme_manager.set_theme("dark")
        try:
            dark_theme = theme_manager.current_theme
            theme_manager.set_theme("light")
            light_theme = theme_manager.current_theme
            # Dark theme should have different bg colors
            assert dark_theme.bg_container != light_theme.bg_container
        finally:
            theme_manager.set_theme("light")


class TestEPVariantTokens:
    """EP 状态变体 token：X_lightN = 基色混入 N/10 白色，X_dark2 = 混入 20% 黑色"""

    def test_mix_formula(self):
        theme = Theme(SeedTokens())
        assert theme.primary_light3 == theme.primary.mix(theme.white, 0.3)
        assert theme.primary_light5 == theme.primary.mix(theme.white, 0.5)
        assert theme.primary_light7 == theme.primary.mix(theme.white, 0.7)
        assert theme.primary_light8 == theme.primary.mix(theme.white, 0.8)
        assert theme.primary_light9 == theme.primary.mix(theme.white, 0.9)
        assert theme.primary_dark2 == theme.primary.mix(theme.black, 0.2)

    def test_all_semantic_series_have_variants(self):
        theme = Theme(SeedTokens())
        for prefix in ("primary", "success", "warning", "error", "info"):
            for level in (3, 5, 7, 8, 9):
                assert isinstance(getattr(theme, f"{prefix}_light{level}"), Color)
            assert isinstance(getattr(theme, f"{prefix}_dark2"), Color)

    def test_reference_values_match_element_plus(self):
        """EP 种子默认值下复现 EP 官方色值：primary-light-3=#79bbff、light-9=#ecf5ff、dark-2=#337ecc"""
        theme = Theme(SeedTokens())
        assert theme.primary_light3 == Color.from_hex("#79BBFF")
        assert theme.primary_light9 == Color.from_hex("#ECF5FF")
        assert theme.primary_dark2 == Color.from_hex("#337ECC")

    def test_dark_theme_mix_direction(self):
        """暗色主题：light-N 向 bg_base 混合，dark-2 向白色混合（对齐 EP 暗色主题）"""
        theme = Theme(SeedTokens(name="dark", is_dark=True, color_bg_base="#141414"))
        bg = Color.from_hex("#141414")
        assert theme.primary_light3 == theme.primary.mix(bg, 0.3)
        assert theme.primary_dark2 == theme.primary.mix(theme.white, 0.2)


class TestDefaultTypeTokens:
    """default 类型专属系列（EP 默认按钮：中性色 + primary 着色状态）"""

    def test_default_series(self):
        theme = Theme(SeedTokens())
        assert theme.default_color == theme.text_secondary
        assert theme.default_bg == theme.bg_container
        assert theme.default_border == theme.border
        assert theme.default_hover_color == theme.primary
        assert theme.default_hover_bg == theme.primary_light9
        assert theme.default_hover_border == theme.primary_light7
        assert theme.default_active_color == theme.primary
        assert theme.default_active_bg == theme.primary_light9
        assert theme.default_active_border == theme.primary
        assert theme.default_disabled_color == theme.text_disabled
        assert theme.default_disabled_bg == theme.bg_container
        assert theme.default_disabled_border == theme.border_light

    def test_border_light_is_lighter_than_border(self):
        theme = Theme(SeedTokens())
        assert theme.border_light == Color.from_hex("#FFFFFF").mix(
            Color.from_hex("#000000"), 0.10
        )
        assert theme.border_light != theme.border

    def test_default_tokens_overridable(self):
        """overrides 可覆盖新增 token（机制基于 vars(self) 动态校验）"""
        theme = Theme(SeedTokens(overrides={"default_hover_bg": "#FF0000", "primary_light9": "#00FF00"}))
        assert theme.default_hover_bg == Color.from_hex("#FF0000")
        assert theme.primary_light9 == Color.from_hex("#00FF00")


# ==================== 选中面 / 文本选区令牌 ====================


def _composite(fg: Color, bg: Color) -> Color:
    """把带 alpha 的前景色合成到不透明背景上。"""
    a = fg.a / 255
    return Color(
        int(round(fg.r * a + bg.r * (1 - a))),
        int(round(fg.g * a + bg.g * (1 - a))),
        int(round(fg.b * a + bg.b * (1 - a))),
        255,
    )


def _relative_luminance(c: Color) -> float:
    def channel(v: int) -> float:
        s = v / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b)


def _contrast_ratio(a: Color, b: Color) -> float:
    la, lb = _relative_luminance(a), _relative_luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _theme_pair():
    light = Theme(SeedTokens(name="light", is_dark=False))
    dark = Theme(
        SeedTokens(name="dark", is_dark=True, color_bg_base="#141414", color_text_base="#FFFFFF")
    )
    return light, dark


class TestSelectionSurfaceTokens:
    """选中面统一走 light9；文本选区使用独立半透明令牌（hover/selected 语义分离）"""

    def test_primary_bg_is_light9_surface(self):
        for theme in _theme_pair():
            assert theme.primary_bg == theme.primary_light9

    def test_text_selection_bg_is_translucent_primary(self):
        for theme in _theme_pair():
            assert theme.text_selection_bg == theme.primary.with_alpha(60)

    def test_primary_bg_hover_removed(self):
        # 未使用的旧 token 已删除，避免再次被误用为选中面
        assert not hasattr(Theme(SeedTokens()), "primary_bg_hover")

    def test_body_text_readable_on_selection_surface(self):
        for theme in _theme_pair():
            bg = theme.primary_bg
            assert _contrast_ratio(_composite(theme.text, bg), bg) >= 4.5

    def test_body_text_readable_on_text_selection_bg(self):
        for theme in _theme_pair():
            bg = _composite(theme.text_selection_bg, theme.bg_container)
            assert _contrast_ratio(_composite(theme.text, bg), bg) >= 4.5
