"""测试 ThemeManager 主题管理器"""

import pytest

from tiny_gui.core import Color
from tiny_gui.theme.manager import Theme, ThemeManager


class TestTheme:
    def test_default_light_theme(self):
        theme = Theme("light", is_dark=False)
        assert theme.name == "light"
        assert theme.is_dark is False
        assert len(theme.colors) > 0

    def test_default_dark_theme(self):
        theme = Theme("dark", is_dark=True)
        assert theme.name == "dark"
        assert theme.is_dark is True
        assert len(theme.colors) > 0

    def test_get_color(self):
        theme = Theme("light")
        color = theme.get_color("primary")
        assert color == Color.from_hex("#409EFF")

    def test_get_color_nonexistent(self):
        theme = Theme("light")
        color = theme.get_color("nonexistent")
        assert color is not None

    def test_set_color(self):
        theme = Theme("light")
        theme.set_color("primary", "#FF0000")
        assert theme.get_color("primary") == Color.from_hex("#FF0000")

    def test_set_custom_color(self):
        theme = Theme("light")
        theme.set_color("custom_color", "#123456")
        assert theme.get_color("custom_color") == Color.from_hex("#123456")

    def test_to_dict(self):
        theme = Theme("light")
        d = theme.to_dict()
        assert isinstance(d, dict)
        assert len(d) > 0
        assert d["primary"] == Color.from_hex("#409EFF")

    def test_dark_theme_colors_different(self):
        light = Theme("light")
        dark = Theme("dark", is_dark=True)
        assert light.colors["text_primary"] != dark.colors["text_primary"]
        assert light.colors["bg_page"] != dark.colors["bg_page"]

    def test_light_theme_values(self):
        theme = Theme("light")
        assert theme.get_color("primary") == Color.from_hex("#409EFF")
        assert theme.get_color("success") == Color.from_hex("#67C23A")
        assert theme.get_color("warning") == Color.from_hex("#E6A23C")
        assert theme.get_color("danger") == Color.from_hex("#F56C6C")
        assert theme.get_color("info") == Color.from_hex("#909399")


class TestThemeManager:
    def test_default_creation(self):
        tm = ThemeManager()
        assert "light" in tm.themes
        assert "dark" in tm.themes
        assert tm.current_theme is not None
        assert tm.current_theme.name == "light"

    def test_register_theme(self):
        tm = ThemeManager()
        custom = Theme("custom")
        tm.register_theme("custom", custom)
        assert "custom" in tm.themes

    def test_set_theme(self):
        tm = ThemeManager()
        tm.set_theme("dark")
        assert tm.current_theme.name == "dark"
        assert tm.current_theme.is_dark is True

    def test_set_theme_raises_on_nonexistent(self):
        tm = ThemeManager()
        with pytest.raises(ValueError):
            tm.set_theme("nonexistent")

    def test_get_theme(self):
        tm = ThemeManager()
        theme = tm.get_theme("dark")
        assert theme.name == "dark"
        assert theme.is_dark is True

    def test_get_theme_raises_on_nonexistent(self):
        tm = ThemeManager()
        with pytest.raises(ValueError):
            tm.get_theme("nonexistent")

    def test_get_current_theme(self):
        tm = ThemeManager()
        theme = tm.get_current_theme()
        assert theme.name == "light"

    def test_get_color(self):
        tm = ThemeManager()
        color = tm.get_color("primary")
        assert color == Color.from_hex("#409EFF")

    def test_get_color_after_theme_switch(self):
        tm = ThemeManager()
        light_primary = tm.get_color("primary")
        tm.set_theme("dark")
        dark_primary = tm.get_color("primary")
        assert light_primary == dark_primary

    def test_get_color_after_theme_switch_bg(self):
        tm = ThemeManager()
        light_bg = tm.get_color("bg_white")
        tm.set_theme("dark")
        dark_bg = tm.get_color("bg_white")
        assert light_bg != dark_bg

    def test_create_custom_theme(self):
        tm = ThemeManager()
        custom = tm.create_custom_theme("my_theme", base_theme="light")
        assert isinstance(custom, Theme)
        assert custom.name == "my_theme"
        assert custom.is_dark is False

    def test_create_custom_theme_with_overrides(self):
        tm = ThemeManager()
        custom = tm.create_custom_theme("red_theme", base_theme="light", overrides={"primary": "#FF0000"})
        assert custom.get_color("primary") == Color.from_hex("#FF0000")
        assert custom.get_color("success") == Color.from_hex("#67C23A")

    def test_theme_change_listener(self):
        tm = ThemeManager()
        changes = []

        def listener(theme_name):
            changes.append(theme_name)

        tm._theme_change_listeners.append(listener)
        tm.set_theme("dark")
        assert "dark" in changes

    def test_multiple_theme_switches(self):
        tm = ThemeManager()
        tm.set_theme("dark")
        assert tm.current_theme.name == "dark"
        tm.set_theme("light")
        assert tm.current_theme.name == "light"

    def test_all_default_themes_registered(self):
        tm = ThemeManager()
        assert len(tm.themes) >= 2
        assert "light" in tm.themes
        assert "dark" in tm.themes
