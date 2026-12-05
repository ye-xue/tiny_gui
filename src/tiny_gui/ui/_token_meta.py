"""ComponentToken 元数据层（Phase 1 pilot）。

每个组件 token 声明一条 :class:`TokenMeta`：类型（颜色 / 尺寸 / 字号 / 枚举）、
失效语义（layout / repaint）、是否公开契约、稳定性。

设计约束（``docs/PLAN_component_token_system.md`` §2.3）：

- **public key 是契约**，internal key 只给组件内部使用；
- 新增公开 key 必须同时补 ``TOKEN_META`` 与测试（``tests/theme/test_component_tokens_phase1.py``）；
- Phase 1 迁移期校验器仍接受 schema 全量 key（``public=False`` 仅作标注，
  不拒绝覆盖），收紧到 ``public`` 子集留给后续批次。

本模块只放数据，不导入 ``_metrics`` / ``_component_tokens``，避免循环依赖。
"""

from dataclasses import dataclass
from typing import Dict, Literal, Sequence, Tuple

TokenKind = Literal["color", "size", "font", "enum"]
TokenInvalidates = Literal["layout", "repaint"]
TokenStability = Literal["stable", "experimental"]


@dataclass(frozen=True)
class TokenMeta:
    """单个组件 token 的元数据。"""

    kind: TokenKind
    invalidates: TokenInvalidates
    public: bool = True
    stability: TokenStability = "stable"


def _color(*, public: bool = True, stability: TokenStability = "stable") -> TokenMeta:
    return TokenMeta("color", "repaint", public=public, stability=stability)


def _size(*, public: bool = True, stability: TokenStability = "stable") -> TokenMeta:
    return TokenMeta("size", "layout", public=public, stability=stability)


def _font(*, public: bool = True, stability: TokenStability = "stable") -> TokenMeta:
    return TokenMeta("font", "layout", public=public, stability=stability)


def _enum(*, public: bool = True, stability: TokenStability = "stable") -> TokenMeta:
    return TokenMeta("enum", "repaint", public=public, stability=stability)


def _meta_map(
    *,
    colors: Sequence[str] = (),
    sizes: Sequence[str] = (),
    fonts: Sequence[str] = (),
    enums: Sequence[str] = (),
    internal: Sequence[str] = (),
) -> Dict[str, TokenMeta]:
    """按类别批量声明（``internal`` = 尺寸类但暂不承诺公开）。"""
    meta: Dict[str, TokenMeta] = {}
    for key in colors:
        meta[key] = _color()
    for key in sizes:
        meta[key] = _size()
    for key in fonts:
        meta[key] = _font()
    for key in enums:
        meta[key] = _enum()
    for key in internal:
        meta[key] = _size(public=False)
    return meta


_BUTTON_COLORS = (
    "bg",
    "bg_hover",
    "bg_active",
    "bg_disabled",
    "border",
    "border_hover",
    "border_active",
    "border_disabled",
    "text",
    "text_hover",
    "text_active",
    "text_disabled",
)

_INPUT_COLORS = (
    "bg",
    "text",
    "border",
    "border_hover",
    "border_focus",
    "disabled_bg",
    "disabled_border",
    "disabled_text",
    "placeholder",
    "icon",
    "icon_active",
    "icon_hover_bg",
    "count",
    "selection_bg",
    "cursor",
    "resize_handle",
    "addon_bg",
    "addon_text",
    "addon_disabled_text",
)

_CARD_COLORS = (
    "bg",
    "border",
    "border_hover",
    "disabled_bg",
    "disabled_border",
)

_TABLE_COLORS = (
    "bg",
    "text",
    "header_bg",
    "header_color",
    "row_hover_bg",
    "row_selected_bg",
    "stripe_bg",
    "border",
    "summary_bg",
    "summary_color",
    "progress_track",
    "muted",
    "empty",
)

_SELECT_COLORS = (
    "selector_bg",
    "selector_border",
    "selector_border_active",
    "disabled_bg",
    "disabled_border",
    "disabled_text",
    "placeholder",
    "arrow",
    "clear_icon",
    "icon_hover_bg",
    "dropdown_bg",
    "option_selected_bg",
    "option_hover_bg",
    "option_disabled_text",
    "option_group_text",
    "option_selected_color",
    "empty_text",
    "chip_bg",
    "chip_text",
    "chip_icon",
    "chip_icon_active",
    "chip_close_bg",
    "chip_plus_text",
)

#: 组件 → token key → 元数据。
#:
#: Phase 1 pilot：Button / Input / Card / Table / Select。其余组件的 schema key
#: 在后续批次登记；校验器仍接受其全量 schema（迁移期）。
TOKEN_META: Dict[str, Dict[str, TokenMeta]] = {
    "Button": _meta_map(
        colors=_BUTTON_COLORS,
        sizes=(
            "height",
            "padding_x",
            "padding_y",
            "icon_gap",
            "loading_gap",
            "loading_icon_size",
            "border_radius",
        ),
        fonts=("font_size",),
        # control schema 的下述 key 对 Button 无消费路径，schema 放行但非公开契约
        internal=("addon_pad_x", "resize_handle_size"),
    ),
    "Input": _meta_map(
        colors=_INPUT_COLORS,
        sizes=("height", "padding_x", "padding_y", "addon_pad_x", "resize_handle_size", "border_radius"),
        fonts=("font_size",),
        internal=("icon_gap", "ring_spread", "ring_alpha"),
    ),
    "Card": _meta_map(
        colors=_CARD_COLORS,
        sizes=(
            "padding",
            "header_padding",
            "header_gap",
            "content_gap",
            "actions_gap",
            "actions_padding",
            "loading_size",
            "border_radius",
            "border_width",
        ),
        fonts=("header_font_size", "subtitle_font_size"),
        internal=("preferred_width", "preferred_height"),
    ),
    "Table": _meta_map(
        colors=_TABLE_COLORS,
        sizes=(
            "cell_padding_x",
            "header_padding_x",
            "summary_padding_x",
            "row_height",
            "header_height",
            "tree_indent",
            "icon_gap",
            "expand_icon_size",
            "progress_bar_height",
        ),
        fonts=("cell_font_size", "header_font_size", "summary_font_size"),
        internal=(
            "expand_column_padding",
            "ellipsis_reserve",
            "auto_wrap_extra",
            "expand_arrow_gap",
            "bar_radius",
            "data_bar_padding",
            "color_scale_alpha",
            "icon_slot",
            "tooltip_slack",
            "expand_caret_width",
            "expand_caret_half_height",
            "expand_caret_top_offset",
            "sort_indicator_size",
            "sort_indicator_gap",
            "sort_indicator_arrow_size",
            "sort_indicator_up_ratio",
            "sort_indicator_down_ratio",
            "sort_indicator_number_gap",
            "progress_font_size",
            "image_placeholder_font_size",
        ),
    ),
    "Select": _meta_map(
        colors=_SELECT_COLORS,
        sizes=(
            "height",
            "padding_x",
            "padding_y",
            "item_height",
            "option_padding_x",
            "group_indent",
            "chip_padding_x",
            "chip_gap",
            "chip_close_gap",
            "clear_slot",
            "clear_icon_size",
            "icon_gap",
            "empty_padding",
            "border_radius",
            "panel_border_radius",
            "arrow_size",
            "chip_radius",
        ),
        fonts=("font_size", "option_group_font_size"),
    ),
}


def token_meta(component: str, key: str) -> TokenMeta:
    """取组件 token 元数据；未登记时抛 ``KeyError``（新增 key 必须补登记）。"""
    return TOKEN_META[component][key]


def public_token_keys(component: str) -> Tuple[str, ...]:
    """组件公开 token key（稳定排序，测试与文档消费）。"""
    return tuple(sorted(key for key, meta in TOKEN_META[component].items() if meta.public))


def internal_token_keys(component: str) -> Tuple[str, ...]:
    """组件内部 token key（迁移期仍可覆盖，但不是公开契约）。"""
    return tuple(sorted(key for key, meta in TOKEN_META[component].items() if not meta.public))


__all__ = [
    "TokenMeta",
    "TokenKind",
    "TokenInvalidates",
    "TokenStability",
    "TOKEN_META",
    "token_meta",
    "public_token_keys",
    "internal_token_keys",
]
