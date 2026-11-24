"""共享尺寸 metrics（ui/_metrics.py）的单测。

锁定三档契约，并验证主题切换后缓存自动失效（§6：禁止导入时冻结）。
"""

from tiny_gui.theme import SeedTokens, Theme, theme_manager
from tiny_gui.ui import Button, Splitter, Switch, Tag
from tiny_gui.ui._metrics import (
    COMPONENT_METRICS_SCHEMA,
    METRICS_SCHEMAS,
    avatar_metrics,
    badge_metrics,
    checkbox_metrics,
    control_metrics,
    date_panel_metrics,
    drawer_metrics,
    menu_metrics,
    message_metrics,
    modal_metrics,
    notification_metrics,
    pagination_metrics,
    picker_metrics,
    popover_metrics,
    progress_metrics,
    radio_metrics,
    rate_metrics,
    scrollbar_metrics,
    select_metrics,
    slider_metrics,
    splitter_metrics,
    switch_metrics,
    tabs_metrics,
    tag_metrics,
    text_metrics,
    time_panel_metrics,
    tooltip_metrics,
    transfer_metrics,
    tree_metrics,
)
from tiny_gui.ui.enums import ComponentSize

SMALL = ComponentSize.SMALL
DEFAULT = ComponentSize.MEDIUM
LARGE = ComponentSize.LARGE


class TestControlMetrics:
    def test_tiers(self):
        assert control_metrics(SMALL) == {"height": 24, "font_size": 12, "padding_x": 8, "padding_y": 4}
        assert control_metrics(DEFAULT) == {"height": 32, "font_size": 14, "padding_x": 12, "padding_y": 4}
        assert control_metrics(LARGE) == {"height": 40, "font_size": 16, "padding_x": 16, "padding_y": 4}

    def test_text_only_font_size(self):
        assert text_metrics(SMALL) == {"font_size": 12}
        assert text_metrics(DEFAULT) == {"font_size": 14}
        assert text_metrics(LARGE) == {"font_size": 16}

    def test_tag_height_overrides_control(self):
        assert tag_metrics(SMALL) == {
            "height": 20,
            "font_size": 12,
            "padding_x": 8,
            "padding_y": 4,
            "close_size": 10,
        }
        assert tag_metrics(DEFAULT) == {
            "height": 22,
            "font_size": 14,
            "padding_x": 12,
            "padding_y": 4,
            "close_size": 10,
        }
        assert tag_metrics(LARGE) == {
            "height": 28,
            "font_size": 16,
            "padding_x": 16,
            "padding_y": 4,
            "close_size": 10,
        }


class TestFormMetrics:
    def test_select(self):
        assert select_metrics(SMALL) == {"height": 24, "font_size": 12, "padding_x": 8, "padding_y": 4, "item_height": 24}
        assert select_metrics(DEFAULT) == {"height": 32, "font_size": 14, "padding_x": 12, "padding_y": 4, "item_height": 32}
        assert select_metrics(LARGE) == {"height": 40, "font_size": 16, "padding_x": 16, "padding_y": 4, "item_height": 40}

    def test_picker(self):
        assert picker_metrics(SMALL) == {
            "height": 24,
            "font_size": 14,
            "padding_x": 7,
            "padding_y": 4,
        }
        assert picker_metrics(DEFAULT) == {
            "height": 32,
            "font_size": 14,
            "padding_x": 11,
            "padding_y": 4,
        }
        assert picker_metrics(LARGE) == {
            "height": 40,
            "font_size": 16,
            "padding_x": 11,
            "padding_y": 4,
        }

    def test_picker_panels(self):
        assert date_panel_metrics()["width"] == 276
        assert date_panel_metrics()["cell_size"] == 24
        assert date_panel_metrics()["cell_width"] == 36
        assert date_panel_metrics()["footer_height"] == 38
        assert time_panel_metrics()["item_height"] == 28
        assert time_panel_metrics()["column_height"] == 224
        assert time_panel_metrics()["column_width"] == 56

    def test_checkbox_and_radio(self):
        assert checkbox_metrics(SMALL) == {"box_size": 14, "font_size": 12}
        assert checkbox_metrics(DEFAULT) == {"box_size": 16, "font_size": 14}
        assert checkbox_metrics(LARGE) == {"box_size": 20, "font_size": 16}

        assert radio_metrics(SMALL) == {"dot_size": 14, "font_size": 12}
        assert radio_metrics(DEFAULT) == {"dot_size": 16, "font_size": 14}
        assert radio_metrics(LARGE) == {"dot_size": 20, "font_size": 16}

    def test_switch(self):
        assert switch_metrics(SMALL) == {
            "width": 32,
            "height": 16,
            "thumb_size": 12,
            "font_size": 12,
        }
        assert switch_metrics(DEFAULT) == {
            "width": 44,
            "height": 22,
            "thumb_size": 18,
            "font_size": 14,
        }
        assert switch_metrics(LARGE) == {
            "width": 56,
            "height": 28,
            "thumb_size": 24,
            "font_size": 16,
        }

    def test_slider_and_rate(self):
        assert slider_metrics(SMALL) == {"thumb_size": 12, "track_height": 3}
        assert slider_metrics(DEFAULT) == {"thumb_size": 14, "track_height": 4}
        assert slider_metrics(LARGE) == {"thumb_size": 16, "track_height": 6}

        assert rate_metrics(SMALL) == {"star_size": 16, "gap": 4}
        assert rate_metrics(DEFAULT) == {"star_size": 20, "gap": 8}
        assert rate_metrics(LARGE) == {"star_size": 24, "gap": 12}


class TestDisplayMetrics:
    def test_progress(self):
        assert progress_metrics(SMALL) == {"bar_height": 6, "circle_size": 80}
        assert progress_metrics(DEFAULT) == {"bar_height": 8, "circle_size": 120}
        assert progress_metrics(LARGE) == {"bar_height": 12, "circle_size": 160}

    def test_avatar(self):
        assert avatar_metrics(SMALL) == {"size": 24}
        assert avatar_metrics(DEFAULT) == {"size": 32}
        assert avatar_metrics(LARGE) == {"size": 40}


class TestNavigationMetrics:
    def test_pagination(self):
        assert pagination_metrics(SMALL) == {"btn_size": 24, "font_size": 10}
        assert pagination_metrics(DEFAULT) == {"btn_size": 32, "font_size": 12}
        assert pagination_metrics(LARGE) == {"btn_size": 40, "font_size": 14}

    def test_tabs(self):
        spacing = {"gap": 32, "card_gap": 2, "card_padding_x": 16}
        assert tabs_metrics(SMALL) == {"tab_height": 32, "indicator_height": 2, "font_size": 12, **spacing}
        assert tabs_metrics(DEFAULT) == {"tab_height": 40, "indicator_height": 2, "font_size": 14, **spacing}
        assert tabs_metrics(LARGE) == {"tab_height": 48, "indicator_height": 2, "font_size": 16, **spacing}


class TestThemeSwitch:
    def test_metrics_follow_current_theme(self):
        original = theme_manager.current_theme
        original_tag_height = tag_metrics(DEFAULT)["height"]
        name = "_metrics_theme_test"
        theme_manager.register(
            Theme(
                SeedTokens(
                    name=name,
                    overrides={"height_default": 36},
                    components={
                        "Tag": {"height": 30},
                        "Switch": {"width": 60},
                        "Avatar": {"size": 48},
                    },
                )
            )
        )
        try:
            theme_manager.set_theme(name)
            assert control_metrics(DEFAULT)["height"] == 36
            assert tag_metrics(DEFAULT)["height"] == 30
            assert switch_metrics(DEFAULT)["width"] == 60
            assert avatar_metrics(DEFAULT)["size"] == 48
        finally:
            theme_manager.set_theme(original.name)

        # 切回原主题后缓存必须失效，而不是沿用上一份表的数值
        assert control_metrics(DEFAULT)["height"] == original.height_default
        assert tag_metrics(DEFAULT)["height"] == original_tag_height

    def test_components_consume_dynamic_metrics(self):
        """组件 effective_xxx 直接消费共享 metrics，切主题即时生效。"""
        original = theme_manager.current_theme
        name = "_metrics_component_test"
        theme_manager.register(
            Theme(
                SeedTokens(
                    name=name,
                    overrides={"height_default": 36},
                    components={
                        "Tag": {"height": 30},
                        "Switch": {"width": 60},
                        "Splitter": {"bar_size": 10},
                    },
                )
            )
        )
        try:
            theme_manager.set_theme(name)
            assert Button().effective_height == 36
            assert Tag(text="t").effective_height == 30
            assert Switch().effective_width == 60
            assert Splitter().bar_size == 10
        finally:
            theme_manager.set_theme(original.name)


class TestScalarMetrics:
    def test_defaults(self):
        assert menu_metrics() == {"item_height": 40, "item_pad_x": 12}
        assert scrollbar_metrics() == {"size": 8, "min_thumb_size": 20}
        assert tree_metrics() == {"indent": 24}
        assert badge_metrics() == {"dot_size": 6}
        assert tabs_metrics(DEFAULT)["indicator_height"] == 2
        assert transfer_metrics() == {"header_height": 36, "item_height": 28}
        assert modal_metrics() == {"width": 520}
        assert drawer_metrics() == {"width": 378, "large_width": 736}
        assert notification_metrics() == {"width": 384}
        assert message_metrics() == {"top": 8}
        assert tooltip_metrics() == {"padding_v": 6, "padding_h": 8}
        assert popover_metrics() == {"padding_v": 12, "padding_h": 16}
        assert splitter_metrics() == {
            "bar_size": 6,
            "handle_size": 20,
            "handle_thickness": 1,
            "icon_size": 8,
            "button_size": 20,
        }

    def test_component_overrides(self):
        original = theme_manager.current_theme
        name = "_scalar_metrics_override_test"
        theme_manager.register(
            Theme(
                SeedTokens(
                    name=name,
                    components={
                        "Menu": {"item_height": 48},
                        "Tree": {"indent": 16},
                        "Badge": {"dot_size": 8},
                        "Tabs": {"indicator_height": 3},
                        "Transfer": {"header_height": 40, "item_height": 30},
                        "Modal": {"width": 600},
                        "Drawer": {"width": 420},
                        "Notification": {"width": 400},
                        "Message": {"top": 12},
                        "Tooltip": {"padding_v": 4, "padding_h": 6},
                        "Popover": {"padding_v": 8, "padding_h": 10},
                        "Splitter": {"bar_size": 10, "handle_size": 24},
                    },
                )
            )
        )
        try:
            theme_manager.set_theme(name)
            assert menu_metrics()["item_height"] == 48
            assert tree_metrics()["indent"] == 16
            assert badge_metrics()["dot_size"] == 8
            assert tabs_metrics(DEFAULT)["indicator_height"] == 3
            assert transfer_metrics() == {"header_height": 40, "item_height": 30}
            assert modal_metrics() == {"width": 600}
            assert drawer_metrics() == {"width": 420, "large_width": 736}
            assert notification_metrics() == {"width": 400}
            assert message_metrics() == {"top": 12}
            assert tooltip_metrics() == {"padding_v": 4, "padding_h": 6}
            assert popover_metrics() == {"padding_v": 8, "padding_h": 10}
            assert splitter_metrics()["bar_size"] == 10
            assert splitter_metrics()["handle_size"] == 24
        finally:
            theme_manager.set_theme(original.name)


class TestSpacingScale:
    def test_default_scale(self):
        theme = Theme(SeedTokens())
        assert theme.spacing_xxs == 4
        assert theme.spacing_xs == 8
        assert theme.spacing_sm == 12
        assert theme.spacing_md == 16
        assert theme.spacing_lg == 24
        assert theme.spacing_xl == 32

    def test_scale_follows_seed(self):
        theme = Theme(SeedTokens(spacing_unit=5))
        assert [theme.spacing_xxs, theme.spacing_xs, theme.spacing_sm, theme.spacing_md, theme.spacing_lg, theme.spacing_xl] == [
            5,
            10,
            15,
            20,
            30,
            40,
        ]


class TestMetricsSchemas:
    def test_schemas_cover_component_aliases(self):
        for component, schema in COMPONENT_METRICS_SCHEMA.items():
            assert component in METRICS_SCHEMAS
            assert METRICS_SCHEMAS[component] is METRICS_SCHEMAS[schema]

    def test_spacing_keys_present(self):
        assert "padding_y" in METRICS_SCHEMAS["Button"][DEFAULT]
        assert "padding_y" in METRICS_SCHEMAS["Tag"][DEFAULT]
        assert "padding_y" in control_metrics(DEFAULT)


class TestComponentMetricsOverrides:
    def test_component_override_applies_and_ignores_color_keys(self):
        original = theme_manager.current_theme
        name = "_metrics_override_test"
        theme = Theme(
            SeedTokens(
                name=name,
                components={
                    "Button": {"height": 36, "padding_x": 20, "bg": "#123456"},
                    "Tag": {"height": 30, "padding_x": 16},
                },
            )
        )
        theme_manager.register(theme)
        try:
            theme_manager.set_theme(name)
            button = control_metrics(DEFAULT, component="Button")
            assert button["height"] == 36
            assert button["padding_x"] == 20
            assert "bg" not in button

            # 其他组件与通用 Control 不受 Button 覆盖影响
            assert control_metrics(DEFAULT, component="Input")["height"] == 32
            assert control_metrics(DEFAULT)["height"] == 32

            tag = tag_metrics(DEFAULT)
            assert tag["height"] == 30
            assert tag["padding_x"] == 16
        finally:
            theme_manager.set_theme(original.name)

    def test_empty_overrides_keep_defaults(self):
        original = theme_manager.current_theme
        name = "_metrics_empty_override_test"
        theme = Theme(SeedTokens(name=name))
        theme_manager.register(theme)
        try:
            theme_manager.set_theme(name)
            assert control_metrics(DEFAULT) == {
                "height": 32,
                "font_size": 14,
                "padding_x": 12,
                "padding_y": 4,
            }
        finally:
            theme_manager.set_theme(original.name)
