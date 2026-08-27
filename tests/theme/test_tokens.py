"""测试新主题系统"""

import pytest

from tiny_gui.core import Color
from tiny_gui.theme import SeedTokens, Theme, theme_manager


class TestSeedTokens:
    def test_default_values(self):
        seeds = SeedTokens()
        assert seeds.name == "light"
        assert seeds.is_dark is False
        assert seeds.color_primary == "#1677FF"
        assert seeds.color_success == "#52C41A"
        assert seeds.color_warning == "#FAAD14"
        assert seeds.color_error == "#FF4D4F"
        assert seeds.color_info == "#1677FF"
        assert seeds.color_bg_base == "#FFFFFF"
        assert seeds.color_text_base == "#000000"
        assert seeds.border_radius == 6
        assert seeds.font_size_base == 14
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

    def test_toggle_dark_mode(self):
        original_name = theme_manager.current_theme.name
        try:
            theme_manager.toggle_dark_mode()
            assert theme_manager.current_theme.is_dark is True
            theme_manager.toggle_dark_mode()
            assert theme_manager.current_theme.is_dark is False
        finally:
            theme_manager.set_theme(original_name)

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
