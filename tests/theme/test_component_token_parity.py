"""组件 token parity 基线（AntD 视觉阶段）。

锁定组件当前行为：颜色矩阵、尺寸/间距、选中面与 metrics 三档输出。
期望值按 AntD map roles 表达（T10 起不再保留 EP 期望）；T11 调整组件状态
规格后同步更新。
"""

from typing import Dict, Optional, Tuple

import pytest

from tiny_gui.core import Color
from tiny_gui.theme import SeedTokens, Theme, generate_palette, theme_manager
from tiny_gui.ui import Alert, BoxConstraints, Button, Select, Tag
from tiny_gui.ui._metrics import (
    avatar_metrics,
    checkbox_metrics,
    control_metrics,
    pagination_metrics,
    picker_metrics,
    progress_metrics,
    radio_metrics,
    rate_metrics,
    select_metrics,
    slider_metrics,
    switch_metrics,
    tabs_metrics,
    tag_metrics,
    text_metrics,
)
from tiny_gui.ui.display.icons import CheckCircle, CloseCircle, ExclamationCircle, InfoCircle
from tiny_gui.ui.enums import ComponentSize, ComponentType

SMALL = ComponentSize.SMALL
DEFAULT = ComponentSize.DEFAULT
LARGE = ComponentSize.LARGE

CUSTOM = Color.from_hex("#123456")

_BUTTON_PREFIX = {
    ComponentType.PRIMARY: "primary",
    ComponentType.SUCCESS: "success",
    ComponentType.WARNING: "warning",
    ComponentType.ERROR: "error",
    ComponentType.INFO: "info",
    ComponentType.CONFIRM: "warning",
}
_TAG_PREFIX = {ComponentType.DEFAULT: "primary", **_BUTTON_PREFIX}
_ALERT_PREFIX = {
    ComponentType.DEFAULT: "info",
    ComponentType.PRIMARY: "info",
    ComponentType.SUCCESS: "success",
    ComponentType.WARNING: "warning",
    ComponentType.ERROR: "error",
    ComponentType.INFO: "info",
    ComponentType.CONFIRM: "warning",
}
_ALERT_ICONS = {
    ComponentType.SUCCESS: CheckCircle,
    ComponentType.WARNING: ExclamationCircle,
    ComponentType.ERROR: CloseCircle,
    ComponentType.INFO: InfoCircle,
}

_ALL_TYPES = (
    ComponentType.DEFAULT,
    ComponentType.PRIMARY,
    ComponentType.SUCCESS,
    ComponentType.WARNING,
    ComponentType.ERROR,
    ComponentType.INFO,
    ComponentType.CONFIRM,
)


@pytest.fixture(params=("light", "dark"))
def theme_name(request):
    original = theme_manager.current_theme.name
    theme_manager.set_theme(request.param)
    try:
        yield request.param
    finally:
        theme_manager.set_theme(original)


def _antd_variants(theme: Theme, base: Color) -> Dict[str, Color]:
    """AntD 色板角色（与 make_variants 独立手写，避免测到实现自身）。"""
    palette = generate_palette(base.to_hex(), is_dark=theme.is_dark)
    return {
        "bg": palette[1],
        "bg_hover": palette[2],
        "border": palette[3],
        "border_hover": palette[4],
        "hover": palette[5],
        "active": palette[7],
        "text_hover": palette[8],
        "text": palette[9],
        "text_active": palette[10],
        # 过渡别名（T12a 删除）
        "light3": palette[5],
        "light5": palette[3],
        "light7": palette[4],
        "light8": palette[4],
        "light9": palette[1],
        "dark2": palette[7],
    }


def _button_variants(theme: Theme, ctype: ComponentType, custom: Optional[Color]):
    if custom is not None:
        return custom, _antd_variants(theme, custom)
    prefix = _BUTTON_PREFIX.get(ctype, "primary")
    variants = {
        "light3": getattr(theme, f"{prefix}_hover"),
        "light5": getattr(theme, f"{prefix}_border"),
        "light8": getattr(theme, f"{prefix}_border_hover"),
        "light9": getattr(theme, f"{prefix}_bg"),
        "dark2": getattr(theme, f"{prefix}_active"),
    }
    return getattr(theme, prefix), variants


def _expected_button_colors(
    theme: Theme,
    ctype: ComponentType,
    state: str,
    *,
    plain: bool,
    only_text: bool,
    custom: Optional[Color],
) -> Tuple[Optional[Color], Optional[Color], Color]:
    is_default = ctype is ComponentType.DEFAULT
    base, variants = _button_variants(theme, ctype, custom)

    if only_text:
        if state == "disabled":
            return (None, None, theme.text_disabled)
        text = theme.default_color if is_default else base
        if state == "active":
            return (theme.fill_secondary, None, text)
        if state == "hover":
            return (theme.fill_tertiary, None, text)
        return (None, None, text)

    if plain:
        if is_default:
            table = {
                "normal": (theme.default_bg, theme.default_border, theme.default_color),
                "hover": (theme.default_bg, theme.primary, theme.primary),
                "active": (theme.default_active_bg, theme.default_active_border, theme.default_active_color),
                "disabled": (theme.default_disabled_bg, theme.default_disabled_border, theme.default_disabled_color),
            }
        else:
            table = {
                "normal": (variants["light9"], variants["light5"], base),
                "hover": (base, base, theme.white),
                "active": (variants["dark2"], variants["dark2"], theme.white),
                "disabled": (variants["light9"], variants["light8"], variants["light5"]),
            }
        return table[state]

    if is_default:
        table = {
            "normal": (theme.default_bg, theme.default_border, theme.default_color),
            "hover": (theme.default_hover_bg, theme.default_hover_border, theme.default_hover_color),
            "active": (theme.default_active_bg, theme.default_active_border, theme.default_active_color),
            "disabled": (theme.default_disabled_bg, theme.default_disabled_border, theme.default_disabled_color),
        }
    else:
        table = {
            "normal": (base, base, theme.white),
            "hover": (variants["light3"], variants["light3"], theme.white),
            "active": (variants["dark2"], variants["dark2"], theme.white),
            "disabled": (variants["light5"], variants["light5"], theme.white),
        }
    return table[state]


def _apply_button_state(btn: Button, state: str) -> None:
    if state == "disabled":
        btn.enabled = False
    elif state == "active":
        btn._pressed = True
    elif state == "hover":
        btn._hovered = True


@pytest.mark.parametrize("ctype", _ALL_TYPES)
@pytest.mark.parametrize("state", ("normal", "hover", "active", "disabled"))
@pytest.mark.parametrize("plain", (False, True))
@pytest.mark.parametrize("only_text", (False, True))
@pytest.mark.parametrize("use_custom", (False, True))
def test_button_color_parity(theme_name, ctype, state, plain, only_text, use_custom):
    theme = theme_manager.current_theme
    custom = CUSTOM if use_custom else None
    btn = Button(text="x", type=ctype, plain=plain, only_text=only_text, color=custom)
    _apply_button_state(btn, state)
    assert btn._get_state_colors() == _expected_button_colors(
        theme, ctype, state, plain=plain, only_text=only_text, custom=custom
    )


def _expected_tag_colors(
    theme: Theme,
    ctype: ComponentType,
    *,
    light: bool,
    dark: bool,
    custom: Optional[Color],
) -> Dict[str, Color]:
    if custom is not None:
        base = custom
        variants = _antd_variants(theme, custom)
    else:
        prefix = _TAG_PREFIX[ctype]
        base = getattr(theme, prefix)
        variants = {
            "light5": getattr(theme, f"{prefix}_border"),
            "light8": getattr(theme, f"{prefix}_border_hover"),
            "light9": getattr(theme, f"{prefix}_bg"),
        }

    if dark:
        return {"bg": base, "border": base, "text": theme.white}
    if light:
        return {"bg": theme.bg_container, "border": variants["light5"], "text": base}
    return {"bg": variants["light9"], "border": variants["light8"], "text": base}


@pytest.mark.parametrize("ctype", _ALL_TYPES)
@pytest.mark.parametrize("effect", ("default", "light", "dark"))
@pytest.mark.parametrize("use_custom", (False, True))
def test_tag_color_parity(theme_name, ctype, effect, use_custom):
    theme = theme_manager.current_theme
    custom = CUSTOM if use_custom else None
    tag = Tag(text="x", type=ctype, light=effect == "light", dark=effect == "dark", color=custom)
    assert tag._get_colors() == _expected_tag_colors(
        theme, ctype, light=effect == "light", dark=effect == "dark", custom=custom
    )


@pytest.mark.parametrize("ctype", _ALL_TYPES)
@pytest.mark.parametrize("use_custom", (False, True))
def test_tag_close_hover_parity(theme_name, ctype, use_custom):
    theme = theme_manager.current_theme
    custom = CUSTOM if use_custom else None
    tag = Tag(text="x", type=ctype, closable=True, color=custom)
    if use_custom:
        expected = custom
    else:
        expected = getattr(theme, _TAG_PREFIX[ctype])
    assert tag._get_close_hover_bg() == expected

    dark_tag = Tag(text="x", type=ctype, closable=True, dark=True, color=custom)
    if use_custom:
        expected_dark = _antd_variants(theme, custom)["light3"]
    else:
        expected_dark = getattr(theme, f"{_TAG_PREFIX[ctype]}_hover")
    assert dark_tag._get_close_hover_bg() == expected_dark


@pytest.mark.parametrize("ctype", _ALL_TYPES)
@pytest.mark.parametrize("use_custom", (False, True))
def test_alert_color_parity(theme_name, ctype, use_custom):
    theme = theme_manager.current_theme
    custom = CUSTOM if use_custom else None
    alert = Alert(title="x", type=ctype, color=custom)
    colors = alert._get_colors()
    prefix = _ALERT_PREFIX[ctype]
    assert colors["bg"] == getattr(theme, f"{prefix}_bg")
    assert colors["border"] == getattr(theme, f"{prefix}_border_hover")
    assert colors["title"] == (custom if use_custom else getattr(theme, prefix))
    assert colors["icon"] is _ALERT_ICONS.get(ctype, InfoCircle)


def _expected_metrics(theme: Theme) -> Dict[str, Dict[ComponentSize, Dict[str, int]]]:
    control = {
        SMALL: {
            "height": theme.height_small,
            "font_size": theme.font_size_sm,
            "padding_x": theme.control_padding_horizontal_sm,
            "padding_y": theme.spacing_xxs,
        },
        DEFAULT: {
            "height": theme.height_default,
            "font_size": theme.font_size_base,
            "padding_x": theme.control_padding_horizontal,
            "padding_y": theme.spacing_xxs,
        },
        LARGE: {
            "height": theme.height_large,
            "font_size": theme.font_size_lg,
            "padding_x": theme.control_padding_horizontal_lg,
            "padding_y": theme.spacing_xxs,
        },
    }
    return {
        "control": control,
        "text": {
            SMALL: {"font_size": theme.font_size_sm},
            DEFAULT: {"font_size": theme.font_size_base},
            LARGE: {"font_size": theme.font_size_lg},
        },
        "tag": {
            SMALL: {**control[SMALL], "height": theme.tag_height_small, "close_size": theme.tag_close_size},
            DEFAULT: {**control[DEFAULT], "height": theme.tag_height, "close_size": theme.tag_close_size},
            LARGE: {**control[LARGE], "height": theme.tag_height_large, "close_size": theme.tag_close_size},
        },
        "select": {
            SMALL: {**control[SMALL], "item_height": theme.option_height_small},
            DEFAULT: {**control[DEFAULT], "item_height": theme.option_height},
            LARGE: {**control[LARGE], "item_height": theme.option_height_large},
        },
        "picker": {
            SMALL: {**control[SMALL], "option_height": theme.option_height_small, "column_width": theme.time_column_width_small},
            DEFAULT: {**control[DEFAULT], "option_height": theme.option_height, "column_width": theme.time_column_width},
            LARGE: {**control[LARGE], "option_height": theme.option_height_large, "column_width": theme.time_column_width_large},
        },
        "checkbox": {
            SMALL: {"box_size": theme.checkbox_size_small, "font_size": theme.font_size_sm},
            DEFAULT: {"box_size": theme.checkbox_size, "font_size": theme.font_size_base},
            LARGE: {"box_size": theme.checkbox_size_large, "font_size": theme.font_size_lg},
        },
        "radio": {
            SMALL: {"dot_size": theme.radio_size_small, "font_size": theme.font_size_sm},
            DEFAULT: {"dot_size": theme.radio_size, "font_size": theme.font_size_base},
            LARGE: {"dot_size": theme.radio_size_large, "font_size": theme.font_size_lg},
        },
        "switch": {
            SMALL: {
                "width": theme.switch_width_small,
                "height": theme.switch_height_small,
                "thumb_size": theme.switch_thumb_size_small,
                "font_size": theme.font_size_sm,
            },
            DEFAULT: {
                "width": theme.switch_width,
                "height": theme.switch_height,
                "thumb_size": theme.switch_thumb_size,
                "font_size": theme.font_size_base,
            },
            LARGE: {
                "width": theme.switch_width_large,
                "height": theme.switch_height_large,
                "thumb_size": theme.switch_thumb_size_large,
                "font_size": theme.font_size_lg,
            },
        },
        "slider": {
            SMALL: {"thumb_size": theme.slider_handle_size_small, "track_height": theme.slider_rail_size_small},
            DEFAULT: {"thumb_size": theme.slider_handle_size, "track_height": theme.slider_rail_size},
            LARGE: {"thumb_size": theme.slider_handle_size_large, "track_height": theme.slider_rail_size_large},
        },
        "rate": {
            SMALL: {"star_size": theme.rate_star_size_small, "gap": theme.rate_gap_small},
            DEFAULT: {"star_size": theme.rate_star_size, "gap": theme.rate_gap},
            LARGE: {"star_size": theme.rate_star_size_large, "gap": theme.rate_gap_large},
        },
        "progress": {
            SMALL: {"bar_height": theme.progress_bar_height_small, "circle_size": theme.progress_circle_size_small},
            DEFAULT: {"bar_height": theme.progress_bar_height, "circle_size": theme.progress_circle_size},
            LARGE: {"bar_height": theme.progress_bar_height_large, "circle_size": theme.progress_circle_size_large},
        },
        "avatar": {
            SMALL: {"size": theme.avatar_size_small},
            DEFAULT: {"size": theme.avatar_size},
            LARGE: {"size": theme.avatar_size_large},
        },
        "pagination": {
            SMALL: {"btn_size": theme.pagination_item_size_small, "font_size": theme.font_size_xs},
            DEFAULT: {"btn_size": theme.pagination_item_size, "font_size": theme.font_size_sm},
            LARGE: {"btn_size": theme.pagination_item_size_large, "font_size": theme.font_size_base},
        },
        "tabs": {
            SMALL: {"tab_height": theme.tabs_tab_height_small, "font_size": theme.font_size_sm},
            DEFAULT: {"tab_height": theme.tabs_tab_height, "font_size": theme.font_size_base},
            LARGE: {"tab_height": theme.tabs_tab_height_large, "font_size": theme.font_size_lg},
        },
    }


_METRIC_FUNCS = {
    "control": control_metrics,
    "text": text_metrics,
    "tag": tag_metrics,
    "select": select_metrics,
    "picker": picker_metrics,
    "checkbox": checkbox_metrics,
    "radio": radio_metrics,
    "switch": switch_metrics,
    "slider": slider_metrics,
    "rate": rate_metrics,
    "progress": progress_metrics,
    "avatar": avatar_metrics,
    "pagination": pagination_metrics,
    "tabs": tabs_metrics,
}


@pytest.mark.parametrize("size", (SMALL, DEFAULT, LARGE))
def test_metrics_parity(theme_name, size):
    theme = theme_manager.current_theme
    expected = _expected_metrics(theme)
    for name, fn in _METRIC_FUNCS.items():
        assert fn(size) == expected[name][size], name


def test_selection_surface_parity(theme_name):
    """Select / Menu / TimePanel / Tree 当前都消费 primary_bg（AntD colorPrimaryBg）。"""
    theme = theme_manager.current_theme
    palette = theme.primary_palette
    expected = palette[3] if theme.is_dark else palette[1]
    assert theme.primary_bg == expected
    assert theme.primary_light9 == expected


def test_select_option_bg_parity(theme_name):
    from tiny_gui.ui.form.select import _SelectOverlay

    theme = theme_manager.current_theme
    select = Select(options=["a", "b"], value="a")
    panel = _SelectOverlay(select)
    assert panel._option_bg(0, select._options[0]) == theme.primary_bg
    select._hovered_index = 1
    assert panel._option_bg(1, select._options[1]) == theme.fill_tertiary


def test_button_spacing_parity(theme_name):
    theme = theme_manager.current_theme
    btn = Button(text="")
    assert btn.get_preferred_size() == (int(theme.height_default * 1.5), theme.height_default)

    text_btn = Button(text="", only_text=True)
    assert text_btn.get_preferred_size() == (0, theme.font_size_base + 4)


def test_tag_spacing_parity(theme_name):
    theme = theme_manager.current_theme
    plain_tag = Tag(text="tage")
    close_tag = Tag(text="tage", closable=True)
    plain_w, plain_h = plain_tag.get_preferred_size()
    close_w, close_h = close_tag.get_preferred_size()
    assert close_h == plain_h == theme.tag_height
    assert close_w - plain_w == pytest.approx(theme.tag_close_size + 4)

    close_tag.layout(BoxConstraints.loose(500, 500))
    cx, cy, cw, ch = close_tag._close_rect
    assert (cw, ch) == (theme.tag_close_size, theme.tag_close_size)
    assert cx == pytest.approx(close_tag.width - theme.control_padding_horizontal - theme.tag_close_size)
    assert close_tag._close_icon.icon_size == theme.tag_close_size


def test_alert_spacing_parity(theme_name):
    theme = theme_manager.current_theme
    alert = Alert(title="t", message="m", closable=True)
    root = alert._root
    assert root.padding == (
        theme.alert_padding_h,
        theme.alert_padding_v,
        theme.alert_padding_h,
        theme.alert_padding_v,
    )
    assert root.border_radius == theme.border_radius_sm

    row = root._children[0]
    assert row.spacing == 0
    assert row.padding == 0
    assert row._children[1].preferred_width == 12
    assert row._children[3].preferred_width == 8
    assert row._children[4].icon_size == 14

    column = row._children[2]._children[0]
    assert column.spacing == 4
    assert column.padding == 0


def test_no_component_overrides_baseline(theme_name):
    """结构阶段：没有 components 覆盖时保持当前 EP 默认种子与渲染。"""
    seeds = SeedTokens()
    assert getattr(seeds, "components", None) is None
    theme = Theme(seeds)
    assert theme.primary == Color.from_hex("#1677ff")

    current = theme_manager.current_theme
    assert Button(text="x", type=ComponentType.PRIMARY)._get_state_colors() == (
        current.primary,
        current.primary,
        current.white,
    )
