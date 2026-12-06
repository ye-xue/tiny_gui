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
    input_number_metrics,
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
    table_metrics,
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

# B0 新增 key 的默认值分组（默认值 = 迁移前字面量，零视觉变化）
CONTROL_EXTRA = {"icon_gap": 4, "addon_pad_x": 8, "resize_handle_size": 12}
SELECT_EXTRA = {
    "option_padding_x": 10,
    "group_indent": 12,
    "chip_padding_x": 6,
    "chip_gap": 4,
    "chip_close_gap": 2,
    "clear_slot": 18,
    "clear_icon_size": 14,
    "icon_gap": 6,
    "empty_padding": 10,
    # Phase 1 ComponentToken：圆角 / 图标尺寸 / 分组标题字号（Alias 派生）
    # 触发器是控件表面（antd borderRadius 6），面板才是浮层表面（lg 8）
    "border_radius": 6,
    "panel_border_radius": 8,
    "arrow_size": 12,
    "chip_radius": 4,
    "option_group_font_size": 12,
}
PICKER_EXTRA = {
    "preset_gap": 2,
    "preset_width": 96,
    "icon_size": 14,
    "sep_width": 14,
    "clear_slot": 18,
    "footer_link_pad_x": 4,
    "footer_padding_h": 8,
    "panel_padding": 8,
    "panel_gap": 8,
}
PAGINATION_EXTRA = {
    "gap": 4,
    "simple_label_pad": 8,
    "total_gap": 16,
    "jump_gap": 6,
    "extra_gap": 4,
    "arrow_size": 12,
    "size_select_width": 92,
    "jump_input_width": 48,
    # Phase 2 ComponentToken：字重 / 描边 / 按钮圆角（Alias 派生）
    "font_weight": 400,
    "active_font_weight": 600,
    "border_width": 1,
    "item_border_radius": 4,
}
TABS_EXTRA = {
    "icon_gap": 6,
    "extra_gap": 8,
    "add_button_width": 40,
    "min_tab_width": 40,
    # Phase 2 ComponentToken：字重 / 卡片描边 / 关闭图标（Alias 派生）
    "font_weight": 400,
    "selected_font_weight": 600,
    "card_border_width": 1,
    "card_border_radius": 4,
    "close_icon_size": 12,
    "close_gap": 8,
    "add_icon_size": 10,
}
MENU_EXTRA = {
    "bar_pad_x": 8,
    "bar_gap": 4,
    "icon_gap": 6,
    "icon_slot": 18,
    "shortcut_gap": 16,
    "hover_inset": 4,
    "indent": 20,
    "base_indent": 20,
    "bar_item_min_width": 40,
    "popup_min_width": 120,
    "popup_max_width": 360,
    "arrow_size": 12,
    "divider_height": 9,
    # Phase 2 ComponentToken：字号 / 字重 / 圆角 / 描边（Alias 派生）
    "font_size": 14,
    "shortcut_font_size": 12,
    "item_border_radius": 4,
    "panel_border_radius": 8,
    "font_weight": 400,
    "selected_font_weight": 600,
    "divider_width": 1,
    "indicator_height": 2,
}
TREE_EXTRA = {
    "search_pad_y": 4,
    "search_height": 36,
    "text_gap": 20,
    "checkbox_gap": 20,
    "checkbox_size": 14,
    "arrow_size": 12,
    # Phase 2 ComponentToken：行高 / 字号 / 勾选与行圆角（Alias 派生）
    "row_height": 24,
    "font_size": 14,
    "font_weight": 400,
    "item_border_radius": 4,
    "checkbox_radius": 4,
    "check_border_width": 1,
    "check_mark_width": 2,
}
TRANSFER_EXTRA = {
    "header_padding_x": 12,
    "check_padding_x": 10,
    "label_offset_x": 30,
    "scrollbar_margin": 2,
    "gap_width": 44,
    "scrollbar_width": 6,
    "check_size": 14,
    "button_size": 28,
    # Phase 2 ComponentToken：字号 / 字重 / 描边 / 滚动条（Alias 派生）
    "font_size": 14,
    "header_font_weight": 600,
    "item_font_weight": 400,
    "panel_border_width": 1,
    "border_radius": 4,
    "check_border_width": 1,
    "track_width": 2,
    "title_offset_y": 8,
    "thumb_min_size": 20,
}
MODAL_EXTRA = {
    # antd contentPadding = 20px 24px（竖 / 横两档）
    "padding_v": 20,
    "padding_h": 24,
    "header_gap": 12,
    "title_icon_gap": 8,
    "content_gap": 16,
    "footer_gap": 8,
    "close_size": 14,
    # Phase 2 ComponentToken：字号 / 图标尺寸 / 表面圆角（Alias 派生）
    "title_font_size": 16,
    "content_font_size": 14,
    "icon_size": 18,
    "border_radius": 8,
}
DRAWER_EXTRA = {
    "padding_h": 24,
    "padding_v": 12,
    "footer_padding_v": 12,
    "header_height": 48,
    "close_size": 16,
    "close_gap": 12,
    # Phase 2 ComponentToken：标题字号 / 字重 / 表面圆角与描边（Alias 派生）
    "title_font_size": 16,
    "title_weight": 600,
    "border_radius": 8,
    "border_width": 1,
}
NOTIFICATION_EXTRA = {
    "padding_top": 14,
    "padding_bottom": 14,
    "padding_left": 13,
    "icon_size": 24,
    "close_size": 16,
    "group_left": 13,
    "group_right": 26,
    "desc_gap": 6,
    "close_inset": 15,
    # Phase 2 ComponentToken：字号 / 字重 / 间距 / 圆角（Alias 派生）
    "item_gap": 16,
    "stack_gap": 8,
    "title_font_size": 16,
    "text_font_size": 14,
    "desc_line_height": 24,
    "title_weight": 600,
    "text_weight": 400,
    "border_radius": 8,
}
POPOVER_EXTRA = {
    "width": 200,
    "title_gap": 8,
    "divider_gap": 4,
    "line_spacing": 4,
    # Phase 3 ComponentToken：箭头 / 字号 / 字重 / 圆角
    "arrow_size": 6,
    "title_font_size": 16,
    "content_font_size": 14,
    "title_weight": 600,
    "content_weight": 400,
    "border_radius": 8,
}


class TestControlMetrics:
    def test_tiers(self):
        assert control_metrics(SMALL) == {
            "height": 24,
            "font_size": 12,
            "padding_x": 8,
            "padding_y": 4,
            **CONTROL_EXTRA,
        }
        assert control_metrics(DEFAULT) == {
            "height": 32,
            "font_size": 14,
            "padding_x": 12,
            "padding_y": 4,
            **CONTROL_EXTRA,
        }
        assert control_metrics(LARGE) == {
            "height": 40,
            "font_size": 16,
            "padding_x": 16,
            "padding_y": 4,
            **CONTROL_EXTRA,
        }

    def test_text_only_font_size(self):
        assert text_metrics(SMALL) == {"font_size": 12}
        assert text_metrics(DEFAULT) == {"font_size": 14}
        assert text_metrics(LARGE) == {"font_size": 16}

    def test_tag_height_overrides_control(self):
        # antd Tag：字号统一 fontSizeSM（12），水平内边距 tagPaddingHorizontal(8) - lineWidth
        assert tag_metrics(SMALL) == {
            "height": 20,
            "font_size": 12,
            "padding_x": 7,
            "padding_y": 4,
            "close_size": 10,
        }
        assert tag_metrics(DEFAULT) == {
            "height": 22,
            "font_size": 12,
            "padding_x": 7,
            "padding_y": 4,
            "close_size": 10,
        }
        assert tag_metrics(LARGE) == {
            "height": 28,
            "font_size": 12,
            "padding_x": 7,
            "padding_y": 4,
            "close_size": 10,
        }


class TestFormMetrics:
    def test_select(self):
        # 触发器水平内边距：antd paddingInline - lineWidth（11 / 15，小档 7）
        assert select_metrics(SMALL) == {
            "height": 24,
            "font_size": 12,
            "padding_x": 7,
            "padding_y": 4,
            "item_height": 24,
            **SELECT_EXTRA,
        }
        assert select_metrics(DEFAULT) == {
            "height": 32,
            "font_size": 14,
            "padding_x": 11,
            "padding_y": 4,
            "item_height": 32,
            **SELECT_EXTRA,
        }
        assert select_metrics(LARGE) == {
            "height": 40,
            "font_size": 16,
            "padding_x": 15,
            "padding_y": 4,
            "item_height": 40,
            **SELECT_EXTRA,
        }

    def test_picker(self):
        assert picker_metrics(SMALL) == {
            "height": 24,
            "font_size": 14,
            "padding_x": 7,
            "padding_y": 4,
            **PICKER_EXTRA,
        }
        assert picker_metrics(DEFAULT) == {
            "height": 32,
            "font_size": 14,
            "padding_x": 11,
            "padding_y": 4,
            **PICKER_EXTRA,
        }
        assert picker_metrics(LARGE) == {
            "height": 40,
            "font_size": 16,
            "padding_x": 11,
            "padding_y": 4,
            **PICKER_EXTRA,
        }

    def test_input_number(self):
        assert input_number_metrics() == {"stepper_width": 22}
        assert COMPONENT_METRICS_SCHEMA["InputNumber"] == "input_number"

    def test_picker_panels(self):
        assert date_panel_metrics()["width"] == 276
        assert date_panel_metrics()["cell_size"] == 24
        assert date_panel_metrics()["cell_width"] == 36
        assert date_panel_metrics()["footer_height"] == 38
        assert time_panel_metrics()["item_height"] == 28
        assert time_panel_metrics()["column_height"] == 224
        assert time_panel_metrics()["column_width"] == 56

    def test_checkbox_and_radio(self):
        # Phase 3 ComponentToken：圆角 / 描边宽度（默认值 = 迁移前直读 Alias）
        box_extra = {"border_radius": 4, "border_width": 1}
        assert checkbox_metrics(SMALL) == {
            "box_size": 14,
            "font_size": 12,
            "label_gap": 8,
            **box_extra,
        }
        assert checkbox_metrics(DEFAULT) == {
            "box_size": 16,
            "font_size": 14,
            "label_gap": 8,
            **box_extra,
        }
        assert checkbox_metrics(LARGE) == {
            "box_size": 20,
            "font_size": 16,
            "label_gap": 8,
            **box_extra,
        }

        assert radio_metrics(SMALL) == {
            "dot_size": 14,
            "font_size": 12,
            "label_gap": 8,
            **box_extra,
        }
        assert radio_metrics(DEFAULT) == {
            "dot_size": 16,
            "font_size": 14,
            "label_gap": 8,
            **box_extra,
        }
        assert radio_metrics(LARGE) == {
            "dot_size": 20,
            "font_size": 16,
            "label_gap": 8,
            **box_extra,
        }

    def test_switch(self):
        extra = {"border_width": 1, "border_radius": 4}
        assert switch_metrics(SMALL) == {
            "width": 32,
            "height": 16,
            "thumb_size": 12,
            "font_size": 12,
            "label_gap": 8,
            **extra,
        }
        assert switch_metrics(DEFAULT) == {
            "width": 44,
            "height": 22,
            "thumb_size": 18,
            "font_size": 14,
            "label_gap": 8,
            **extra,
        }
        assert switch_metrics(LARGE) == {
            "width": 56,
            "height": 28,
            "thumb_size": 24,
            "font_size": 16,
            "label_gap": 8,
            **extra,
        }

    def test_slider_and_rate(self):
        extra = {
            "value_gap": 8,
            "value_text_width": 80,
            "mark_font_size": 12,
            "thumb_border_width": 2,
            "font_size": 14,
        }
        assert slider_metrics(SMALL) == {"thumb_size": 12, "track_height": 3, **extra}
        assert slider_metrics(DEFAULT) == {"thumb_size": 14, "track_height": 4, **extra}
        assert slider_metrics(LARGE) == {"thumb_size": 16, "track_height": 6, **extra}

        rate_extra = {"border_radius": 4, "border_width": 1}
        assert rate_metrics(SMALL) == {"star_size": 16, "gap": 4, **rate_extra}
        assert rate_metrics(DEFAULT) == {"star_size": 20, "gap": 8, **rate_extra}
        assert rate_metrics(LARGE) == {"star_size": 24, "gap": 12, **rate_extra}


class TestDisplayMetrics:
    def test_progress(self):
        # compact 补档（F-DA-28）：新增文案间距 info_gap / 最小高度内边距 info_pad
        extra = {"info_gap": 8, "info_pad": 4}
        assert progress_metrics(SMALL) == {"bar_height": 6, "circle_size": 80, **extra}
        assert progress_metrics(DEFAULT) == {"bar_height": 8, "circle_size": 120, **extra}
        assert progress_metrics(LARGE) == {"bar_height": 12, "circle_size": 160, **extra}

    def test_avatar(self):
        extra = {"border_radius": 4, "text_weight": 600}
        assert avatar_metrics(SMALL) == {"size": 24, **extra}
        assert avatar_metrics(DEFAULT) == {"size": 32, **extra}
        assert avatar_metrics(LARGE) == {"size": 40, **extra}


class TestNavigationMetrics:
    def test_pagination(self):
        # F-NAV-23：small 档字号 10 → font_size_sm（antd 最小正文 12）
        assert pagination_metrics(SMALL) == {"btn_size": 24, "font_size": 12, **PAGINATION_EXTRA}
        assert pagination_metrics(DEFAULT) == {"btn_size": 32, "font_size": 12, **PAGINATION_EXTRA}
        assert pagination_metrics(LARGE) == {"btn_size": 40, "font_size": 14, **PAGINATION_EXTRA}

    def test_tabs(self):
        spacing = {"gap": 32, "card_gap": 2, "card_padding_x": 16, **TABS_EXTRA}
        assert tabs_metrics(SMALL) == {"tab_height": 32, "indicator_height": 2, "font_size": 12, **spacing}
        assert tabs_metrics(DEFAULT) == {"tab_height": 40, "indicator_height": 2, "font_size": 14, **spacing}
        assert tabs_metrics(LARGE) == {"tab_height": 48, "indicator_height": 2, "font_size": 16, **spacing}

    def test_table_tiers(self):
        base = {
            "tree_indent": 16,
            "expand_icon_size": 12,
            "expand_column_padding": 4,
            # antd cellPaddingInline = 16
            "cell_padding_x": 16,
            "ellipsis_reserve": 32,
            "header_padding_x": 16,
            "summary_padding_x": 16,
            "auto_wrap_extra": 8,
            "expand_arrow_gap": 8,
            "bar_radius": 100,
            "data_bar_padding": 4,
            # 色阶条件格式半透明底 alpha（附录 D 残余：渲染期字面量 80 → metrics）
            "color_scale_alpha": 80,
            "icon_gap": 8,
            "icon_slot": 24,
            "tooltip_slack": 16,
            # F-TB-15 残余：进度条独立条高；F-TB-17 副项：展开三角 / 排序指示器
            # 手绘几何迁移到 metrics（三档同值，默认视觉零变化）
            "progress_bar_height": 16,
            "expand_caret_width": 14,
            "expand_caret_half_height": 3,
            "expand_caret_top_offset": 2,
            "sort_indicator_size": 16,
            "sort_indicator_gap": 4,
            "sort_indicator_arrow_size": 3,
            "sort_indicator_up_ratio": 30,
            "sort_indicator_down_ratio": 70,
            "sort_indicator_number_gap": 2,
            # Phase 1 ComponentToken：单元格 / 表头 / 表尾 / 进度 / 图片占位字号
            "cell_font_size": 14,
            "header_font_size": 14,
            "summary_font_size": 14,
            "progress_font_size": 12,
            "image_placeholder_font_size": 10,
            # Phase 2 ComponentToken：表面圆角 / 行高 / 焦点与选中框 / 排序与编辑字号
            "surface_border_radius": 8,
            "cell_line_height": 22,
            "focus_ring_radius": 4,
            "header_indicator_radius": 2,
            "selection_check_radius": 4,
            "sort_number_font_size": 12,
            "edit_error_font_size": 10,
        }
        assert table_metrics(SMALL) == {**base, "row_height": 32, "header_height": 36}
        assert table_metrics(DEFAULT) == {**base, "row_height": 40, "header_height": 44}
        assert table_metrics(LARGE) == {**base, "row_height": 48, "header_height": 52}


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
        assert menu_metrics() == {"item_height": 40, "item_pad_x": 12, **MENU_EXTRA}
        assert scrollbar_metrics() == {"size": 8, "min_thumb_size": 20}
        assert tree_metrics() == {"indent": 24, **TREE_EXTRA}
        assert badge_metrics() == {
            "count_size": 16,
            "dot_size": 6,
            "offset": 4,
            "text_width_ratio": 70,
            # Phase 3 ComponentToken：字号 / 字重 / 内边距
            "font_size": 12,
            "font_weight": 600,
            "padding": 4,
        }
        assert tabs_metrics(DEFAULT)["indicator_height"] == 2
        assert transfer_metrics() == {"header_height": 36, "item_height": 28, **TRANSFER_EXTRA}
        assert modal_metrics() == {"width": 520, **MODAL_EXTRA}
        assert drawer_metrics() == {"width": 378, "large_width": 736, **DRAWER_EXTRA}
        assert notification_metrics() == {"width": 384, **NOTIFICATION_EXTRA}
        assert message_metrics() == {
            "top": 8,
            # Phase 2 ComponentToken：内边距 / 间距 / 字号 / 圆角（Alias 派生）
            "padding_x": 8,
            "padding_y": 8,
            "icon_gap": 4,
            "item_gap": 16,
            "stack_peek": 4,
            "max_width": 600,
            "edge_margin": 24,
            "border_radius": 8,
            "font_size": 14,
            "icon_size": 18,
            "close_size": 14,
        }
        assert tooltip_metrics() == {
            "padding_v": 6,
            "padding_h": 8,
            "min_width": 10,
            # Phase 3 ComponentToken：字号 / 圆角 / 字重
            "font_size": 12,
            "border_radius": 4,
            "font_weight": 400,
        }
        assert popover_metrics() == {"padding_v": 12, "padding_h": 16, **POPOVER_EXTRA}
        assert splitter_metrics() == {
            "bar_size": 6,
            "handle_size": 20,
            "handle_thickness": 1,
            "icon_size": 8,
            "button_size": 20,
            # Phase 3 ComponentToken：折叠按钮圆角
            "border_radius": 4,
        }

    def test_component_overrides(self):
        original = theme_manager.current_theme
        name = "_scalar_metrics_override_test"
        theme_manager.register(
            Theme(
                SeedTokens(
                    name=name,
                    components={
                        "Menu": {"item_height": 48, "indent": 28},
                        "Tree": {"indent": 16},
                        "Badge": {"dot_size": 8},
                        "Tabs": {"indicator_height": 3},
                        "Transfer": {"header_height": 40, "item_height": 30},
                        "Modal": {"width": 600, "padding_v": 24, "padding_h": 28},
                        "Drawer": {"width": 420, "padding_v": 20},
                        "Notification": {"width": 400, "icon_size": 28},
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
            assert menu_metrics()["indent"] == 28
            assert tree_metrics()["indent"] == 16
            assert badge_metrics()["dot_size"] == 8
            assert tabs_metrics(DEFAULT)["indicator_height"] == 3
            assert transfer_metrics()["header_height"] == 40
            assert transfer_metrics()["item_height"] == 30
            assert modal_metrics()["width"] == 600
            assert modal_metrics()["padding_v"] == 24
            assert modal_metrics()["padding_h"] == 28
            assert drawer_metrics()["width"] == 420
            assert drawer_metrics()["padding_v"] == 20
            assert notification_metrics()["width"] == 400
            assert notification_metrics()["icon_size"] == 28
            assert message_metrics()["top"] == 12
            assert tooltip_metrics()["padding_v"] == 4
            assert tooltip_metrics()["padding_h"] == 6
            assert popover_metrics()["padding_v"] == 8
            assert popover_metrics()["padding_h"] == 10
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

    def test_build_tables_match_declared_schema(self):
        """每个 schema 在 light / compact 下都必须完整产出声明的 key（无死 key / 无漏 key）。"""
        from tiny_gui.ui._metrics import _SCHEMA_KEYS, _build

        for compact in (False, True):
            theme = Theme(SeedTokens(name=f"_schema_keys_{compact}", compact=compact))
            tables = _build(theme)
            for schema_name, keys in _SCHEMA_KEYS.items():
                assert schema_name in tables, schema_name
                for size, metrics in tables[schema_name].items():
                    assert set(metrics) == set(keys), (schema_name, size, set(keys) ^ set(metrics))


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
                **CONTROL_EXTRA,
            }
        finally:
            theme_manager.set_theme(original.name)
