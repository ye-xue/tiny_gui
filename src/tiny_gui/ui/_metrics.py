"""组件尺寸档位（ComponentSize）的统一映射。

本模块是 **size 三档 → 主题 token** 的唯一权威：组件不再各自维护
私有尺寸映射表，只读取这里返回的度量字典。

分层约定：
- ``theme`` 只持有 token 值（``height_default`` / ``tag_height`` …）；
- 本模块负责“组件语义档位 → token”的策略；
- 组件负责“具体值优先于档位”的 ``effective_xxx`` 出口（§17）。

主题切换安全：按当前 ``Theme`` 实例 identity 缓存，切换主题后自动重建；
同一主题下热路径零重复构建（§6：禁止导入时冻结）。
"""

from typing import Dict, Optional

from ..theme import Theme, theme_manager
from .enums import ComponentSize

_Metrics = Dict[ComponentSize, Dict[str, int]]

_cache_theme: Optional[Theme] = None
_cache_tables: Optional[Dict[str, _Metrics]] = None


def _build(theme: Theme) -> Dict[str, _Metrics]:
    """从当前主题一次性构建全部组件的三档度量。"""
    small = ComponentSize.SMALL
    default = ComponentSize.DEFAULT
    large = ComponentSize.LARGE

    control: _Metrics = {
        small: {
            "height": theme.height_small,
            "font_size": theme.font_size_sm,
            "padding_x": theme.control_padding_horizontal_sm,
        },
        default: {
            "height": theme.height_default,
            "font_size": theme.font_size_base,
            "padding_x": theme.control_padding_horizontal,
        },
        large: {
            "height": theme.height_large,
            "font_size": theme.font_size_lg,
            "padding_x": theme.control_padding_horizontal_lg,
        },
    }

    return {
        "control": control,
        "text": {
            small: {"font_size": theme.font_size_sm},
            default: {"font_size": theme.font_size_base},
            large: {"font_size": theme.font_size_lg},
        },
        "tag": {
            small: {**control[small], "height": theme.tag_height_small},
            default: {**control[default], "height": theme.tag_height},
            large: {**control[large], "height": theme.tag_height_large},
        },
        "select": {
            small: {
                "height": theme.height_small,
                "font_size": theme.font_size_sm,
                "item_height": theme.option_height_small,
            },
            default: {
                "height": theme.height_default,
                "font_size": theme.font_size_base,
                "item_height": theme.option_height,
            },
            large: {
                "height": theme.height_large,
                "font_size": theme.font_size_lg,
                "item_height": theme.option_height_large,
            },
        },
        "picker": {
            small: {
                "height": theme.height_small,
                "font_size": theme.font_size_sm,
                "option_height": theme.option_height_small,
                "column_width": theme.time_column_width_small,
            },
            default: {
                "height": theme.height_default,
                "font_size": theme.font_size_base,
                "option_height": theme.option_height,
                "column_width": theme.time_column_width,
            },
            large: {
                "height": theme.height_large,
                "font_size": theme.font_size_lg,
                "option_height": theme.option_height_large,
                "column_width": theme.time_column_width_large,
            },
        },
        "checkbox": {
            small: {"box_size": theme.checkbox_size_small, "font_size": theme.font_size_sm},
            default: {"box_size": theme.checkbox_size, "font_size": theme.font_size_base},
            large: {"box_size": theme.checkbox_size_large, "font_size": theme.font_size_lg},
        },
        "radio": {
            small: {"dot_size": theme.radio_size_small, "font_size": theme.font_size_sm},
            default: {"dot_size": theme.radio_size, "font_size": theme.font_size_base},
            large: {"dot_size": theme.radio_size_large, "font_size": theme.font_size_lg},
        },
        "switch": {
            small: {
                "width": theme.switch_width_small,
                "height": theme.switch_height_small,
                "thumb_size": theme.switch_thumb_size_small,
                "font_size": theme.font_size_sm,
            },
            default: {
                "width": theme.switch_width,
                "height": theme.switch_height,
                "thumb_size": theme.switch_thumb_size,
                "font_size": theme.font_size_base,
            },
            large: {
                "width": theme.switch_width_large,
                "height": theme.switch_height_large,
                "thumb_size": theme.switch_thumb_size_large,
                "font_size": theme.font_size_lg,
            },
        },
        "slider": {
            small: {"thumb_size": theme.slider_handle_size_small, "track_height": theme.slider_rail_size_small},
            default: {"thumb_size": theme.slider_handle_size, "track_height": theme.slider_rail_size},
            large: {"thumb_size": theme.slider_handle_size_large, "track_height": theme.slider_rail_size_large},
        },
        "rate": {
            small: {"star_size": theme.rate_star_size_small, "gap": theme.rate_gap_small},
            default: {"star_size": theme.rate_star_size, "gap": theme.rate_gap},
            large: {"star_size": theme.rate_star_size_large, "gap": theme.rate_gap_large},
        },
        "progress": {
            small: {"bar_height": theme.progress_bar_height_small, "circle_size": theme.progress_circle_size_small},
            default: {"bar_height": theme.progress_bar_height, "circle_size": theme.progress_circle_size},
            large: {"bar_height": theme.progress_bar_height_large, "circle_size": theme.progress_circle_size_large},
        },
        "avatar": {
            small: {"size": theme.avatar_size_small},
            default: {"size": theme.avatar_size},
            large: {"size": theme.avatar_size_large},
        },
        "pagination": {
            small: {"btn_size": theme.pagination_item_size_small, "font_size": theme.font_size_xs},
            default: {"btn_size": theme.pagination_item_size, "font_size": theme.font_size_sm},
            large: {"btn_size": theme.pagination_item_size_large, "font_size": theme.font_size_base},
        },
        "tabs": {
            small: {"tab_height": theme.tabs_tab_height_small, "font_size": theme.font_size_sm},
            default: {"tab_height": theme.tabs_tab_height, "font_size": theme.font_size_base},
            large: {"tab_height": theme.tabs_tab_height_large, "font_size": theme.font_size_lg},
        },
    }


def _table(name: str) -> _Metrics:
    global _cache_theme, _cache_tables

    theme = theme_manager.current_theme
    tables = _cache_tables
    if _cache_theme is not theme or tables is None:
        tables = _build(theme)
        _cache_theme = theme
        _cache_tables = tables
    return tables[name]


def control_metrics(size: ComponentSize) -> Dict[str, int]:
    """控件通用三档：``height`` / ``font_size`` / ``padding_x``（Button、Input 等）。"""
    return _table("control")[size]


def text_metrics(size: ComponentSize) -> Dict[str, int]:
    """Text 三档：``font_size``。"""
    return _table("text")[size]


def tag_metrics(size: ComponentSize) -> Dict[str, int]:
    """Tag 三档：``height`` / ``font_size`` / ``padding_x``。"""
    return _table("tag")[size]


def select_metrics(size: ComponentSize) -> Dict[str, int]:
    """Select 三档：``height`` / ``font_size`` / ``item_height``。"""
    return _table("select")[size]


def picker_metrics(size: ComponentSize) -> Dict[str, int]:
    """日期/时间选择器三档：``height`` / ``font_size`` / ``option_height`` / ``column_width``。"""
    return _table("picker")[size]


def checkbox_metrics(size: ComponentSize) -> Dict[str, int]:
    """Checkbox 三档：``box_size`` / ``font_size``。"""
    return _table("checkbox")[size]


def radio_metrics(size: ComponentSize) -> Dict[str, int]:
    """Radio 三档：``dot_size`` / ``font_size``。"""
    return _table("radio")[size]


def switch_metrics(size: ComponentSize) -> Dict[str, int]:
    """Switch 三档：``width`` / ``height`` / ``thumb_size`` / ``font_size``。"""
    return _table("switch")[size]


def slider_metrics(size: ComponentSize) -> Dict[str, int]:
    """Slider 三档：``thumb_size`` / ``track_height``。"""
    return _table("slider")[size]


def rate_metrics(size: ComponentSize) -> Dict[str, int]:
    """Rate 三档：``star_size`` / ``gap``。"""
    return _table("rate")[size]


def progress_metrics(size: ComponentSize) -> Dict[str, int]:
    """Progress 三档：``bar_height`` / ``circle_size``。"""
    return _table("progress")[size]


def avatar_metrics(size: ComponentSize) -> Dict[str, int]:
    """Avatar 三档：``size``。"""
    return _table("avatar")[size]


def pagination_metrics(size: ComponentSize) -> Dict[str, int]:
    """Pagination 三档：``btn_size`` / ``font_size``。"""
    return _table("pagination")[size]


def tabs_metrics(size: ComponentSize) -> Dict[str, int]:
    """Tabs 三档：``tab_height`` / ``font_size``。"""
    return _table("tabs")[size]


__all__ = [
    "control_metrics",
    "text_metrics",
    "tag_metrics",
    "select_metrics",
    "picker_metrics",
    "checkbox_metrics",
    "radio_metrics",
    "switch_metrics",
    "slider_metrics",
    "rate_metrics",
    "progress_metrics",
    "avatar_metrics",
    "pagination_metrics",
    "tabs_metrics",
]
