"""共享语义色解析（ui/_semantic_colors.py）的单测。

锁定：类型 → token 的组件差异、实例 color 优先级、EP 变体派生规则
（与 Theme._derive() 的亮/暗色混合策略一致）。
"""

from tiny_gui.core import Color
from tiny_gui.theme import theme_manager
from tiny_gui.ui import Alert, Button, Tag, Text
from tiny_gui.ui._semantic_colors import (
    make_variants,
    resolve_color,
    resolve_type_color,
    type_token,
)
from tiny_gui.ui.enums import ComponentType


class TestTypeToken:
    def test_default_token_is_component_specific(self):
        assert type_token(ComponentType.DEFAULT) == "primary"
        assert type_token(ComponentType.DEFAULT, default_token="bg_container") == "bg_container"
        assert type_token(ComponentType.DEFAULT, default_token="info") == "info"

    def test_semantic_types_map_to_token_names(self):
        assert type_token(ComponentType.PRIMARY) == "primary"
        assert type_token(ComponentType.SUCCESS) == "success"
        assert type_token(ComponentType.WARNING) == "warning"
        assert type_token(ComponentType.ERROR) == "error"
        assert type_token(ComponentType.INFO) == "info"


class TestResolveColor:
    def test_concrete_color_wins(self):
        custom = Color.from_hex("#123456")
        assert resolve_color(custom, ComponentType.SUCCESS) is custom

    def test_type_color_used_when_no_concrete_color(self):
        theme = theme_manager.current_theme
        assert resolve_color(None, ComponentType.SUCCESS) == theme.success
        assert resolve_type_color(ComponentType.ERROR) == theme.error

    def test_default_token_used_without_type(self):
        theme = theme_manager.current_theme
        assert resolve_color(None, default_token="primary") == theme.primary
        assert resolve_color(None, ComponentType.DEFAULT, default_token="warning") == theme.warning


class TestComponentDefaultRoles:
    def test_button_default_is_neutral_container(self):
        assert Button().effective_color == theme_manager.current_theme.bg_container

    def test_tag_default_is_primary(self):
        assert Tag(text="t").effective_color == theme_manager.current_theme.primary

    def test_alert_default_is_info(self):
        assert Alert(title="t").effective_color == theme_manager.current_theme.info

    def test_alert_primary_falls_back_to_info(self):
        # Alert 没有 primary 语义，保留历史回退行为
        assert Alert(title="t", type=ComponentType.PRIMARY).effective_color == theme_manager.current_theme.info

    def test_text_default_is_default_color(self):
        assert Text(text="t").effective_color == theme_manager.current_theme.default_color


class TestMakeVariants:
    def test_semantic_color_matches_theme_tokens(self):
        original = theme_manager.current_theme
        try:
            for name in ("light", "dark"):
                theme_manager.set_theme(name)
                theme = theme_manager.current_theme
                variants = make_variants(theme.primary)
                assert variants.base == theme.primary
                assert variants.light3 == theme.primary_light3
                assert variants.light5 == theme.primary_light5
                assert variants.light7 == theme.primary_light7
                assert variants.light8 == theme.primary_light8
                assert variants.light9 == theme.primary_light9
                assert variants.dark2 == theme.primary_dark2
        finally:
            theme_manager.set_theme(original.name)

    def test_custom_color_uses_ep_ratios(self):
        original = theme_manager.current_theme
        custom = Color.from_hex("#123456")
        try:
            theme_manager.set_theme("light")
            theme = theme_manager.current_theme
            variants = make_variants(custom)
            assert variants.light3 == custom.mix(theme.white, 0.3)
            assert variants.light5 == custom.mix(theme.white, 0.5)
            assert variants.light7 == custom.mix(theme.white, 0.7)
            assert variants.light8 == custom.mix(theme.white, 0.8)
            assert variants.light9 == custom.mix(theme.white, 0.9)
            assert variants.dark2 == custom.mix(theme.black, 0.2)

            theme_manager.set_theme("dark")
            theme = theme_manager.current_theme
            variants = make_variants(custom)
            assert variants.light3 == custom.mix(theme.bg_container, 0.3)
            assert variants.light9 == custom.mix(theme.bg_container, 0.9)
            assert variants.dark2 == custom.mix(theme.white, 0.2)
        finally:
            theme_manager.set_theme(original.name)

    def test_button_custom_color_dark_hover_uses_theme_tint(self):
        """自定义 color 的暗色悬停变体与主题 token 使用同一 tint 规则。"""
        original = theme_manager.current_theme
        custom = Color.from_hex("#123456")
        try:
            theme_manager.set_theme("dark")
            theme = theme_manager.current_theme
            btn = Button(text="x", type=ComponentType.PRIMARY, color=custom)
            btn._hovered = True
            bg, _, _ = btn._get_state_colors()
            assert bg == custom.mix(theme.bg_container, 0.3)
        finally:
            theme_manager.set_theme(original.name)
