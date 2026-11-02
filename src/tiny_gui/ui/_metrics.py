"""组件尺寸/间距 token 层（ComponentSize 三档 → 主题 token）。

本模块是 **size 三档 → 主题 token** 的唯一权威：组件不再各自维护
私有尺寸映射表，只读取这里返回的度量字典。

分层约定（ADR 0006）：
- ``theme`` 持有 Alias token（``height_*`` / ``spacing_*`` …）；
- 本模块持有组件 metrics schema（组件名 → 三档 → key 类型）与默认值映射；
- 组件负责“具体值优先于档位”的 ``effective_xxx`` 出口（§17）。

覆盖：``SeedTokens(components={"Button": {...}})`` 中的尺寸 key 在此应用，
优先级为「实例参数 > 组件覆盖 > size 档位默认」。颜色 key 会被忽略
（由 ``ui/_component_tokens.py`` 处理）。

主题切换安全：按当前 ``Theme`` 实例 identity 缓存，切换主题后自动重建；
同一主题下热路径零重复构建（§6：禁止导入时冻结）。覆盖属于 Theme 的一部分，
因此不单独缓存。
"""

from typing import Any, Dict, Mapping, Optional, Tuple, Type

from ..theme import Theme, theme_manager
from ._component_overrides import ensure_component_overrides_valid
from .enums import ComponentSize

_Metrics = Dict[ComponentSize, Dict[str, int]]

_SMALL = ComponentSize.SMALL
_DEFAULT = ComponentSize.DEFAULT
_LARGE = ComponentSize.LARGE

_SCHEMA_KEYS: Dict[str, Tuple[str, ...]] = {
    "control": ("height", "font_size", "padding_x", "padding_y"),
    "text": ("font_size",),
    "tag": ("height", "font_size", "padding_x", "padding_y", "close_size"),
    "alert": ("padding_v", "padding_h"),
    "select": ("height", "font_size", "padding_x", "padding_y", "item_height"),
    "picker": ("height", "font_size", "padding_x", "padding_y", "option_height", "column_width"),
    "checkbox": ("box_size", "font_size"),
    "radio": ("dot_size", "font_size"),
    "switch": ("width", "height", "thumb_size", "font_size"),
    "slider": ("thumb_size", "track_height"),
    "rate": ("star_size", "gap"),
    "progress": ("bar_height", "circle_size"),
    "avatar": ("size",),
    "pagination": ("btn_size", "font_size"),
    "tabs": ("tab_height", "font_size"),
}

# 组件默认尺寸（原 Theme 扁平 token，T12b–T12d 归位）
_TAG_HEIGHTS = {_SMALL: 20, _DEFAULT: 22, _LARGE: 28}
_TAG_CLOSE_SIZE = 10
_ALERT_PADDING = {"padding_v": 8, "padding_h": 12}

# 公开组件名 → 内部 schema 名（覆盖校验与解析共用）
COMPONENT_METRICS_SCHEMA: Dict[str, str] = {
    "Control": "control",
    "Button": "control",
    "Input": "control",
    "Text": "text",
    "Tag": "tag",
    "Alert": "alert",
    "Select": "select",
    "Picker": "picker",
    "DatePicker": "picker",
    "TimePicker": "picker",
    "DateTimePicker": "picker",
    "Checkbox": "checkbox",
    "Radio": "radio",
    "Switch": "switch",
    "Slider": "slider",
    "Rate": "rate",
    "Progress": "progress",
    "Avatar": "avatar",
    "Pagination": "pagination",
    "Tabs": "tabs",
}

# 组件名 → size → {key: 类型}（T9 覆盖校验读取；同时包含内部 schema 名与组件别名）
METRICS_SCHEMAS: Dict[str, Dict[ComponentSize, Dict[str, Type[int]]]] = {
    name: {
        size: {key: int for key in keys}
        for size in (_SMALL, _DEFAULT, _LARGE)
    }
    for name, keys in _SCHEMA_KEYS.items()
}
for _component, _schema in COMPONENT_METRICS_SCHEMA.items():
    METRICS_SCHEMAS[_component] = METRICS_SCHEMAS[_schema]

_cache_theme: Optional[Theme] = None
_cache_tables: Optional[Dict[str, _Metrics]] = None


def _build(theme: Theme) -> Dict[str, _Metrics]:
    """从当前主题一次性构建全部组件的三档度量。"""
    small = _SMALL
    default = _DEFAULT
    large = _LARGE

    control: _Metrics = {
        small: {
            "height": theme.height_small,
            "font_size": theme.font_size_sm,
            "padding_x": theme.control_padding_horizontal_sm,
            "padding_y": theme.spacing_xxs,
        },
        default: {
            "height": theme.height_default,
            "font_size": theme.font_size_base,
            "padding_x": theme.control_padding_horizontal,
            "padding_y": theme.spacing_xxs,
        },
        large: {
            "height": theme.height_large,
            "font_size": theme.font_size_lg,
            "padding_x": theme.control_padding_horizontal_lg,
            "padding_y": theme.spacing_xxs,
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
            small: {**control[small], "height": _TAG_HEIGHTS[small], "close_size": _TAG_CLOSE_SIZE},
            default: {**control[default], "height": _TAG_HEIGHTS[default], "close_size": _TAG_CLOSE_SIZE},
            large: {**control[large], "height": _TAG_HEIGHTS[large], "close_size": _TAG_CLOSE_SIZE},
        },
        "alert": {default: dict(_ALERT_PADDING)},
        "select": {
            small: {**control[small], "item_height": theme.option_height_small},
            default: {**control[default], "item_height": theme.option_height},
            large: {**control[large], "item_height": theme.option_height_large},
        },
        "picker": {
            small: {
                **control[small],
                "option_height": theme.option_height_small,
                "column_width": theme.time_column_width_small,
            },
            default: {
                **control[default],
                "option_height": theme.option_height,
                "column_width": theme.time_column_width,
            },
            large: {
                **control[large],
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


def _apply_overrides(table: _Metrics, schema_name: str, component: str, overrides: Mapping[str, Any]) -> _Metrics:
    """把组件覆盖合并到 metrics 表；只处理本 schema 的尺寸 key。"""
    allowed = set(_SCHEMA_KEYS[schema_name])
    effective: Dict[str, int] = {}
    for key, value in overrides.items():
        if key not in allowed:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(
                f"Metrics override '{component}.{key}' must be int/float, got {type(value).__name__}"
            )
        effective[key] = int(value)
    if not effective:
        return table
    return {
        size: {**metrics, **{key: value for key, value in effective.items() if key in metrics}}
        for size, metrics in table.items()
    }


def _table(name: str, component: Optional[str] = None) -> _Metrics:
    global _cache_theme, _cache_tables

    theme = theme_manager.current_theme
    tables = _cache_tables
    if _cache_theme is not theme or tables is None:
        tables = _build(theme)
        _cache_theme = theme
        _cache_tables = tables
    table = tables[name]

    if not component:
        return table
    components = theme.components
    if not components:
        return table
    overrides = components.get(component)
    if not overrides:
        return table
    ensure_component_overrides_valid(theme)
    return _apply_overrides(table, name, component, overrides)


def control_metrics(size: ComponentSize, *, component: str = "Control") -> Dict[str, int]:
    """控件通用三档：``height`` / ``font_size`` / ``padding_x`` / ``padding_y``。

    ``component`` 用于应用组件级覆盖（如 ``Button`` / ``Input``）；默认
    ``Control`` 只消费通用覆盖。
    """
    return _table("control", component)[size]


def text_metrics(size: ComponentSize) -> Dict[str, int]:
    """Text 三档：``font_size``。"""
    return _table("text", "Text")[size]


def tag_metrics(size: ComponentSize) -> Dict[str, int]:
    """Tag 三档：``height`` / ``font_size`` / ``padding_x`` / ``padding_y`` / ``close_size``。"""
    return _table("tag", "Tag")[size]


def alert_metrics() -> Dict[str, int]:
    """Alert 默认间距：``padding_v`` / ``padding_h``（无 size 档位）。"""
    return _table("alert", "Alert")[_DEFAULT]


def select_metrics(size: ComponentSize) -> Dict[str, int]:
    """Select 三档：``height`` / ``font_size`` / ``padding_x`` / ``padding_y`` / ``item_height``。"""
    return _table("select", "Select")[size]


def picker_metrics(size: ComponentSize) -> Dict[str, int]:
    """日期/时间选择器三档：``height`` / ``font_size`` / ``padding_x`` / ``padding_y`` /
    ``option_height`` / ``column_width``。"""
    return _table("picker", "Picker")[size]


def checkbox_metrics(size: ComponentSize) -> Dict[str, int]:
    """Checkbox 三档：``box_size`` / ``font_size``。"""
    return _table("checkbox", "Checkbox")[size]


def radio_metrics(size: ComponentSize) -> Dict[str, int]:
    """Radio 三档：``dot_size`` / ``font_size``。"""
    return _table("radio", "Radio")[size]


def switch_metrics(size: ComponentSize) -> Dict[str, int]:
    """Switch 三档：``width`` / ``height`` / ``thumb_size`` / ``font_size``。"""
    return _table("switch", "Switch")[size]


def slider_metrics(size: ComponentSize) -> Dict[str, int]:
    """Slider 三档：``thumb_size`` / ``track_height``。"""
    return _table("slider", "Slider")[size]


def rate_metrics(size: ComponentSize) -> Dict[str, int]:
    """Rate 三档：``star_size`` / ``gap``。"""
    return _table("rate", "Rate")[size]


def progress_metrics(size: ComponentSize) -> Dict[str, int]:
    """Progress 三档：``bar_height`` / ``circle_size``。"""
    return _table("progress", "Progress")[size]


def avatar_metrics(size: ComponentSize) -> Dict[str, int]:
    """Avatar 三档：``size``。"""
    return _table("avatar", "Avatar")[size]


def pagination_metrics(size: ComponentSize) -> Dict[str, int]:
    """Pagination 三档：``btn_size`` / ``font_size``。"""
    return _table("pagination", "Pagination")[size]


def tabs_metrics(size: ComponentSize) -> Dict[str, int]:
    """Tabs 三档：``tab_height`` / ``font_size``。"""
    return _table("tabs", "Tabs")[size]


__all__ = [
    "COMPONENT_METRICS_SCHEMA",
    "METRICS_SCHEMAS",
    "control_metrics",
    "text_metrics",
    "tag_metrics",
    "alert_metrics",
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
