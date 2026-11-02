"""组件颜色 token 层。

组件不再自己拼接主题 token 名：颜色一律通过本模块的 resolver 解析。
resolver 显式接收 ``theme``（不读 ``theme_manager`` 单例），保证可测试、
无缓存、主题切换即时生效。

结构阶段（T3–T9）内部继续复用 EP ramp 与 ``make_variants``，公式不变；
T10 切换为 AntD map token 后，组件无需改动。角色命名按 AntD map token 语义：
``ButtonColors.bg/bg_hover/bg_active/bg_disabled`` 对应
``X_bg / X_bg_hover / X_hover / X_active`` 等，Tag / Alert 同理。

覆盖 schema（``COLOR_SCHEMAS``）由 T9 的 ``SeedTokens(components=...)``
校验器消费：key 为 dataclass 字段名，value 为 ``Color`` 类型。
"""

from dataclasses import dataclass, fields, replace
from typing import Any, Dict, Optional, Type, TypeVar

from ..core import Color
from ..theme import Theme
from ._component_overrides import ensure_component_overrides_valid
from ._semantic_colors import make_variants, type_token
from .enums import ComponentType

_BUTTON_STATES = ("normal", "hover", "active", "disabled")

_ALERT_PREFIX = {
    ComponentType.DEFAULT: "info",
    ComponentType.PRIMARY: "info",
    ComponentType.SUCCESS: "success",
    ComponentType.WARNING: "warning",
    ComponentType.ERROR: "error",
    ComponentType.INFO: "info",
}


@dataclass(frozen=True)
class StateColors:
    """单个状态的三色（bg / border 可为 None，如文字按钮）。"""

    bg: Optional[Color]
    border: Optional[Color]
    text: Optional[Color]


@dataclass(frozen=True)
class ButtonColors:
    """Button 全状态颜色矩阵（扁平字段，供覆盖校验与 mypy）。"""

    bg: Optional[Color]
    border: Optional[Color]
    text: Optional[Color]
    bg_hover: Optional[Color]
    border_hover: Optional[Color]
    text_hover: Optional[Color]
    bg_active: Optional[Color]
    border_active: Optional[Color]
    text_active: Optional[Color]
    bg_disabled: Optional[Color]
    border_disabled: Optional[Color]
    text_disabled: Optional[Color]

    def state_colors(self, state: str) -> StateColors:
        if state == "normal":
            return StateColors(self.bg, self.border, self.text)
        if state == "hover":
            return StateColors(self.bg_hover, self.border_hover, self.text_hover)
        if state == "active":
            return StateColors(self.bg_active, self.border_active, self.text_active)
        if state == "disabled":
            return StateColors(self.bg_disabled, self.border_disabled, self.text_disabled)
        raise ValueError(f"Unknown button state '{state}'. Available: {list(_BUTTON_STATES)}")


@dataclass(frozen=True)
class TagColors:
    """Tag 三效果颜色（bg / border / text）与关闭钮悬停底。"""

    bg: Color
    border: Color
    text: Color
    close_hover_bg: Color


@dataclass(frozen=True)
class AlertColors:
    """Alert 类型配色（背景 / 边框 / 标题与图标）。"""

    bg: Color
    border: Color
    title: Color


def _schema(cls: type) -> Dict[str, Type[Color]]:
    return {field.name: Color for field in fields(cls)}


# 组件名 → 允许的覆盖 key + 类型（T9 校验器读取）
COLOR_SCHEMAS: Dict[str, Dict[str, Type[Color]]] = {
    "Button": _schema(ButtonColors),
    "Tag": _schema(TagColors),
    "Alert": _schema(AlertColors),
}

_ColorsT = TypeVar("_ColorsT", ButtonColors, TagColors, AlertColors)


def _coerce_color(value: Any) -> Color:
    return value if isinstance(value, Color) else Color.from_hex(value)


def _apply_color_overrides(theme: Theme, component: str, record: _ColorsT) -> _ColorsT:
    """在组件颜色默认值之上应用 ``components`` 覆盖（实例参数优先由调用方处理）。"""
    ensure_component_overrides_valid(theme)
    overrides = theme.components.get(component)
    if not overrides:
        return record
    names = {field.name for field in fields(record)}
    effective = {key: _coerce_color(value) for key, value in overrides.items() if key in names}
    if not effective:
        return record
    return replace(record, **effective)


def _semantic_prefix(component_type: ComponentType, *, default_token: str = "primary") -> str:
    """纯函数：类型 → token 前缀（不读取全局主题）。"""
    return type_token(component_type, default_token=default_token)


def _variant_colors(theme: Theme, component_type: ComponentType, custom_color: Optional[Color]) -> Dict[str, Color]:
    """类型或自定义基色的 EP 状态变体（角色名沿用 T10 前的 EP ramp）。"""
    if custom_color is not None:
        variants = make_variants(custom_color, theme=theme)
        return {
            "base": variants.base,
            "light3": variants.light3,
            "light5": variants.light5,
            "light8": variants.light8,
            "light9": variants.light9,
            "dark2": variants.dark2,
        }

    prefix = _semantic_prefix(component_type)
    return {
        "base": getattr(theme, prefix),
        "light3": getattr(theme, f"{prefix}_light3"),
        "light5": getattr(theme, f"{prefix}_light5"),
        "light8": getattr(theme, f"{prefix}_light8"),
        "light9": getattr(theme, f"{prefix}_light9"),
        "dark2": getattr(theme, f"{prefix}_dark2"),
    }


def _button_matrix(
    theme: Theme,
    component_type: ComponentType,
    *,
    custom_color: Optional[Color],
    plain: bool,
    only_text: bool,
) -> ButtonColors:
    is_default = component_type is ComponentType.DEFAULT
    variants = None if is_default else _variant_colors(theme, component_type, custom_color)

    if only_text:
        text = theme.default_color if is_default else variants["base"]  # type: ignore[index]
        return ButtonColors(
            bg=None,
            border=None,
            text=text,
            bg_hover=theme.fill_tertiary,
            border_hover=None,
            text_hover=text,
            bg_active=theme.fill_secondary,
            border_active=None,
            text_active=text,
            bg_disabled=None,
            border_disabled=None,
            text_disabled=theme.text_disabled,
        )

    if plain:
        if is_default:
            return ButtonColors(
                bg=theme.default_bg,
                border=theme.default_border,
                text=theme.default_color,
                bg_hover=theme.default_bg,
                border_hover=theme.primary,
                text_hover=theme.primary,
                bg_active=theme.default_active_bg,
                border_active=theme.default_active_border,
                text_active=theme.default_active_color,
                bg_disabled=theme.default_disabled_bg,
                border_disabled=theme.default_disabled_border,
                text_disabled=theme.default_disabled_color,
            )
        return ButtonColors(
            bg=variants["light9"],  # type: ignore[index]
            border=variants["light5"],  # type: ignore[index]
            text=variants["base"],  # type: ignore[index]
            bg_hover=variants["base"],  # type: ignore[index]
            border_hover=variants["base"],  # type: ignore[index]
            text_hover=theme.white,
            bg_active=variants["dark2"],  # type: ignore[index]
            border_active=variants["dark2"],  # type: ignore[index]
            text_active=theme.white,
            bg_disabled=variants["light9"],  # type: ignore[index]
            border_disabled=variants["light8"],  # type: ignore[index]
            text_disabled=variants["light5"],  # type: ignore[index]
        )

    if is_default:
        return ButtonColors(
            bg=theme.default_bg,
            border=theme.default_border,
            text=theme.default_color,
            bg_hover=theme.default_hover_bg,
            border_hover=theme.default_hover_border,
            text_hover=theme.default_hover_color,
            bg_active=theme.default_active_bg,
            border_active=theme.default_active_border,
            text_active=theme.default_active_color,
            bg_disabled=theme.default_disabled_bg,
            border_disabled=theme.default_disabled_border,
            text_disabled=theme.default_disabled_color,
        )

    return ButtonColors(
        bg=variants["base"],  # type: ignore[index]
        border=variants["base"],  # type: ignore[index]
        text=theme.white,
        bg_hover=variants["light3"],  # type: ignore[index]
        border_hover=variants["light3"],  # type: ignore[index]
        text_hover=theme.white,
        bg_active=variants["dark2"],  # type: ignore[index]
        border_active=variants["dark2"],  # type: ignore[index]
        text_active=theme.white,
        bg_disabled=variants["light5"],  # type: ignore[index]
        border_disabled=variants["light5"],  # type: ignore[index]
        text_disabled=theme.white,
    )


def button_colors(
    theme: Theme,
    component_type: ComponentType,
    *,
    custom_color: Optional[Color] = None,
    plain: bool = False,
    only_text: bool = False,
    state: str = "normal",
) -> StateColors:
    """解析 Button 当前状态的三色。

    状态优先级由调用方决定（disabled > active > hover > normal），
    ``state`` 只接受 ``normal / hover / active / disabled``。
    """
    matrix = _button_matrix(
        theme,
        component_type,
        custom_color=custom_color,
        plain=plain,
        only_text=only_text,
    )
    if custom_color is None:
        matrix = _apply_color_overrides(theme, "Button", matrix)
    return matrix.state_colors(state)


def tag_colors(
    theme: Theme,
    component_type: ComponentType,
    *,
    custom_color: Optional[Color] = None,
    light: bool = False,
    dark: bool = False,
) -> TagColors:
    """解析 Tag 三效果配色（dark 优先于 light，对齐组件现有语义）。"""
    if custom_color is not None:
        variants = make_variants(custom_color, theme=theme)
        base = custom_color
        light3 = variants.light3
        light5 = variants.light5
        light8 = variants.light8
        light9 = variants.light9
    else:
        prefix = _semantic_prefix(component_type, default_token="primary")
        base = getattr(theme, prefix)
        light3 = getattr(theme, f"{prefix}_light3")
        light5 = getattr(theme, f"{prefix}_light5")
        light8 = getattr(theme, f"{prefix}_light8")
        light9 = getattr(theme, f"{prefix}_light9")

    if dark:
        bg, border, text = base, base, theme.white
        close_hover_bg = light3
    elif light:
        bg, border, text = theme.bg_container, light5, base
        close_hover_bg = base
    else:
        bg, border, text = light9, light8, base
        close_hover_bg = base

    colors = TagColors(bg=bg, border=border, text=text, close_hover_bg=close_hover_bg)
    if custom_color is None:
        colors = _apply_color_overrides(theme, "Tag", colors)
    return colors


def tag_close_hover_bg(
    theme: Theme,
    component_type: ComponentType,
    *,
    custom_color: Optional[Color] = None,
    dark: bool = False,
) -> Color:
    """关闭钮悬停圆底：light/plain 为类型色，dark 为 light3。"""
    return tag_colors(
        theme,
        component_type,
        custom_color=custom_color,
        dark=dark,
    ).close_hover_bg


def alert_colors(
    theme: Theme,
    component_type: ComponentType,
    *,
    custom_color: Optional[Color] = None,
) -> AlertColors:
    """解析 Alert 类型配色；PRIMARY / DEFAULT 回退 info，CONFIRM 使用 warning。"""
    prefix = _ALERT_PREFIX.get(component_type)
    if prefix is None:
        prefix = _semantic_prefix(component_type, default_token="info")
    colors = AlertColors(
        bg=getattr(theme, f"{prefix}_light9"),
        border=getattr(theme, f"{prefix}_light8"),
        title=getattr(theme, prefix),
    )
    colors = _apply_color_overrides(theme, "Alert", colors)
    if custom_color is not None:
        colors = replace(colors, title=custom_color)
    return colors


__all__ = [
    "StateColors",
    "ButtonColors",
    "TagColors",
    "AlertColors",
    "COLOR_SCHEMAS",
    "button_colors",
    "tag_colors",
    "tag_close_hover_bg",
    "alert_colors",
]
