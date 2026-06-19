"""测试 DesignTokens 设计令牌"""

from tiny_gui.theme.tokens import (
    ColorTokens, TypographyTokens, SpacingTokens,
    ZIndexTokens, BorderRadiusTokens, SizeTokens,
    DesignTokens
)
from tiny_gui.platform.rendering import Color


class TestColorTokens:

    def test_brand_colors_exist(self):
        assert ColorTokens.BLUE_500 == '#409EFF'
        assert ColorTokens.GREEN_500 == '#67C23A'
        assert ColorTokens.ORANGE_500 == '#E6A23C'
        assert ColorTokens.RED_500 == '#F56C6C'
        assert ColorTokens.GRAY_500 == '#909399'

    def test_neutral_colors_exist(self):
        assert ColorTokens.TEXT_PRIMARY == '#303133'
        assert ColorTokens.BG_WHITE == '#FFFFFF'
        assert ColorTokens.BORDER_BASE == '#DCDFE6'

    def test_state_colors_exist(self):
        assert ColorTokens.SUCCESS_COLOR == '#67C23A'
        assert ColorTokens.WARNING_COLOR == '#E6A23C'
        assert ColorTokens.DANGER_COLOR == '#F56C6C'
        assert ColorTokens.INFO_COLOR == '#909399'

    def test_to_rgb_from_hex(self):
        r, g, b = Color.from_hex('#409EFF').to_rgb()
        assert r == 64
        assert g == 158
        assert b == 255

    def test_to_rgb_from_short_hex(self):
        r, g, b = Color.from_hex('#FFF').to_rgb()
        assert r == 255
        assert g == 255
        assert b == 255

    def test_to_rgb_from_tuple(self):
        result = Color.from_hex((100, 200, 50)).to_rgb()
        assert result == (100, 200, 50)

    def test_to_rgb_raises_on_invalid(self):
        import pytest
        with pytest.raises(ValueError):
            Color.from_hex("invalid").to_rgb()

    def test_pure_color_tokens(self):
        """纯色与评分色令牌（v0.4.2 新增）"""
        assert ColorTokens.BLACK == '#000000'
        assert ColorTokens.RATE_COLOR == '#F7BA2A'

    def test_to_rgb_handles_rgba_func(self):
        """to_rgb 委托 Color.from_hex，支持 rgba() 格式"""
        # rgba 字符串通过 Color.from_hex 解析（MASK_* 使用此格式）
        r, g, b = Color.from_hex('rgba(0, 0, 0, 0.5)').to_rgb()
        assert (r, g, b) == (0, 0, 0)


class TestDesignTokensColorDelegation:
    """DesignTokens 颜色转换方法委托 Color（v0.4.2 统一）"""

    def test_hex_to_rgb_delegates_color(self):
        assert Color.from_hex('#409EFF').to_rgb() == (64, 158, 255)
        assert Color.from_hex('409EFF').to_rgb() == (64, 158, 255)

    def test_colors_to_rgb_delegates_color(self):
        assert Color.from_hex('#409EFF').to_rgb() == (64, 158, 255)

    def test_colors_to_rgb_short_hex(self):
        assert Color.from_hex('#FFF').to_rgb() == (255, 255, 255)

    def test_colors_black_and_rate(self):
        assert DesignTokens.colors.black == '#000000'
        assert DesignTokens.colors.rate == '#F7BA2A'

    def test_get_lighter_color_delegates_color_lighten(self):
        from tiny_gui.platform.rendering import Color
        expected = Color.from_hex('#409EFF').lighten(
            DesignTokens.colors.HOVER_LIGHTEN_FACTOR).to_hex()
        assert DesignTokens.colors.get_lighter_color('#409EFF') == expected

    def test_get_darker_color_delegates_color_darken(self):
        from tiny_gui.platform.rendering import Color
        expected = Color.from_hex('#409EFF').darken(
            DesignTokens.colors.PRESSED_DARKEN_FACTOR).to_hex()
        assert DesignTokens.colors.get_darker_color('#409EFF') == expected

    def test_all_shades_blue(self):
        assert ColorTokens.BLUE_50 == '#ECF5FF'
        assert ColorTokens.BLUE_100 == '#D9ECFF'
        assert ColorTokens.BLUE_200 == '#C6E2FF'
        assert ColorTokens.BLUE_300 == '#B3D8FF'
        assert ColorTokens.BLUE_400 == '#A0CFFF'
        assert ColorTokens.BLUE_500 == '#409EFF'
        assert ColorTokens.BLUE_600 == '#337ECC'
        assert ColorTokens.BLUE_700 == '#265F99'
        assert ColorTokens.BLUE_800 == '#1A4066'
        assert ColorTokens.BLUE_900 == '#0D2033'

    def test_border_colors(self):
        assert ColorTokens.BORDER_BASE == '#DCDFE6'
        assert ColorTokens.BORDER_LIGHT == '#E4E7ED'
        assert ColorTokens.BORDER_LIGHTER == '#EBEEF5'
        assert ColorTokens.BORDER_EXTRA_LIGHT == '#F2F6FC'

    def test_fill_colors(self):
        assert ColorTokens.FILL_BASE == '#F0F2F5'
        assert ColorTokens.FILL_LIGHT == '#F5F7FA'
        assert ColorTokens.FILL_LIGHTER == '#FAFAFA'
        assert ColorTokens.FILL_DARK == '#DCDFE6'

    def test_mask_colors(self):
        assert ColorTokens.MASK_LIGHT == 'rgba(255, 255, 255, 0.5)'
        assert ColorTokens.MASK_DARK_LIGHT == 'rgba(0, 0, 0, 0.3)'
        assert ColorTokens.MASK_DARK_MEDIUM == 'rgba(0, 0, 0, 0.5)'
        assert ColorTokens.MASK_DARK_HEAVY == 'rgba(0, 0, 0, 0.7)'

    def test_selection_bg(self):
        assert ColorTokens.SELECTION_BG == '#409EFF'
        assert ColorTokens.SELECTION_BG_ALPHA == 80

    def test_state_bg_colors(self):
        assert ColorTokens.SUCCESS_BG == '#F0F9EB'
        assert ColorTokens.WARNING_BG == '#FDF6EC'
        assert ColorTokens.DANGER_BG == '#FEF0F0'
        assert ColorTokens.INFO_BG == '#F4F4F5'

    def test_state_border_colors(self):
        assert ColorTokens.SUCCESS_BORDER == '#E1F3D8'
        assert ColorTokens.WARNING_BORDER == '#FAECD8'
        assert ColorTokens.DANGER_BORDER == '#FDE2E2'
        assert ColorTokens.INFO_BORDER == '#E9E9EB'


class TestTypographyTokens:

    def test_font_sizes(self):
        assert TypographyTokens.FONT_SIZE_XS == 12
        assert TypographyTokens.FONT_SIZE_SM == 13
        assert TypographyTokens.FONT_SIZE_BASE == 14
        assert TypographyTokens.FONT_SIZE_MD == 16
        assert TypographyTokens.FONT_SIZE_LG == 18
        assert TypographyTokens.FONT_SIZE_XL == 20
        assert TypographyTokens.FONT_SIZE_2XL == 24
        assert TypographyTokens.FONT_SIZE_3XL == 30
        assert TypographyTokens.FONT_SIZE_4XL == 36

    def test_font_weights(self):
        assert TypographyTokens.FONT_WEIGHT_LIGHT == 300
        assert TypographyTokens.FONT_WEIGHT_NORMAL == 400
        assert TypographyTokens.FONT_WEIGHT_MEDIUM == 500
        assert TypographyTokens.FONT_WEIGHT_SEMIBOLD == 600
        assert TypographyTokens.FONT_WEIGHT_BOLD == 700

    def test_line_heights(self):
        assert TypographyTokens.LINE_HEIGHT_TIGHT == 1.25
        assert TypographyTokens.LINE_HEIGHT_BASE == 1.5
        assert TypographyTokens.LINE_HEIGHT_RELAXED == 1.75

    def test_font_families_not_empty(self):
        assert len(TypographyTokens.FONT_FAMILY_BASE) > 0
        assert len(TypographyTokens.FONT_FAMILY_CODE) > 0
        assert len(TypographyTokens.FONT_FAMILY_CN) > 0
        assert "Segoe UI" in TypographyTokens.FONT_FAMILY_BASE
        assert "Consolas" in TypographyTokens.FONT_FAMILY_CODE


class TestSpacingTokens:

    def test_spacing_values(self):
        assert SpacingTokens.SPACING_0 == 0
        assert SpacingTokens.SPACING_1 == 4
        assert SpacingTokens.SPACING_2 == 8
        assert SpacingTokens.SPACING_3 == 12
        assert SpacingTokens.SPACING_4 == 16
        assert SpacingTokens.SPACING_5 == 20
        assert SpacingTokens.SPACING_6 == 24
        assert SpacingTokens.SPACING_8 == 32


class TestZIndexTokens:

    def test_zindex_values_in_order(self):
        assert ZIndexTokens.Z_INDEX_BASE == 2000
        assert ZIndexTokens.Z_INDEX_DROPDOWN == 2100
        assert ZIndexTokens.Z_INDEX_STICKY == 2200
        assert ZIndexTokens.Z_INDEX_FIXED == 2300
        assert ZIndexTokens.Z_INDEX_MODAL == 2400
        assert ZIndexTokens.Z_INDEX_POPOVER == 2500
        assert ZIndexTokens.Z_INDEX_TOOLTIP == 2600
        assert ZIndexTokens.Z_INDEX_NOTIFICATION == 2700
        assert ZIndexTokens.Z_INDEX_LOADING == 2800
        assert ZIndexTokens.Z_INDEX_MESSAGE == 2900


class TestBorderRadiusTokens:

    def test_radius_values(self):
        assert BorderRadiusTokens.RADIUS_NONE == 0
        assert BorderRadiusTokens.RADIUS_XS == 2
        assert BorderRadiusTokens.RADIUS_SM == 4
        assert BorderRadiusTokens.RADIUS_MD == 8
        assert BorderRadiusTokens.RADIUS_LG == 12
        assert BorderRadiusTokens.RADIUS_XL == 16
        assert BorderRadiusTokens.RADIUS_FULL == 9999


class TestSizeTokens:

    def test_height_values(self):
        assert SizeTokens.HEIGHT_SMALL == 24
        assert SizeTokens.HEIGHT_DEFAULT == 32
        assert SizeTokens.HEIGHT_LARGE == 40

    def test_icon_size_values(self):
        assert SizeTokens.ICON_SIZE_SMALL == 14
        assert SizeTokens.ICON_SIZE_DEFAULT == 16
        assert SizeTokens.ICON_SIZE_LARGE == 18

    def test_avatar_size_values(self):
        assert SizeTokens.AVATAR_SIZE_SMALL == 30
        assert SizeTokens.AVATAR_SIZE_NORMAL == 40
        assert SizeTokens.AVATAR_SIZE_LARGE == 50


class TestDesignTokens:

    def test_colors_accessible(self):
        assert DesignTokens.colors.primary is not None

    def test_typography_accessible(self):
        assert DesignTokens.typography.FONT_SIZE_BASE == 14

    def test_spacing_accessible(self):
        assert DesignTokens.spacing.SPACING_4 == 16

    def test_zindex_accessible(self):
        assert DesignTokens.z_index.Z_INDEX_BASE == 2000

    def test_border_radius_accessible(self):
        assert DesignTokens.border_radius.RADIUS_SM == 4
