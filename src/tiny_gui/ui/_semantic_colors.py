"""语义色解析与 AntD 变体派生的唯一入口。

组件不再各自维护 ``ComponentType → 主题 token`` 映射：

- ``type_token``：类型 → token 前缀；``DEFAULT`` 的语义由组件通过
  ``default_token`` 指定（Button → ``bg_container``、Tag → ``primary``、
  Alert → ``info``、Text → ``default_color``）。
- ``resolve_type_color``：类型 → 当前主题的基色。
- ``resolve_color``：实例具体值（``color``）优先于类型派生值。
- ``make_variants``：基于 AntD ``generate_palette`` 从任意基色派生 map roles
  （自定义 ``color=`` 路径）；``light3/5/7/8/9`` / ``dark2`` 为过渡别名。

所有函数都在调用时读取 ``theme_manager.current_theme``，主题切换即时生效。
"""

from typing import NamedTuple, Optional, cast

from ..core import Color
from ..theme import Theme, generate_palette, theme_manager
from .enums import ComponentType

_TYPE_TOKEN = {
    ComponentType.PRIMARY: "primary",
    ComponentType.SUCCESS: "success",
    ComponentType.WARNING: "warning",
    ComponentType.ERROR: "error",
    ComponentType.INFO: "info",
    # 确认类交互（如 Dialog CONFIRM）使用 warning 语义色
    ComponentType.CONFIRM: "warning",
}


class SemanticVariants(NamedTuple):
    """语义基色及其 AntD map roles（附过渡期 EP 别名）。"""

    base: Color
    bg: Color
    bg_hover: Color
    border: Color
    border_hover: Color
    hover: Color
    active: Color
    text_hover: Color
    text: Color
    text_active: Color
    # deprecated EP 别名（T12a 删除）
    light3: Color
    light5: Color
    light7: Color
    light8: Color
    light9: Color
    dark2: Color


def type_token(component_type: ComponentType, *, default_token: str = "primary") -> str:
    """将 ``ComponentType`` 解析为当前主题的 token 名。

    Args:
        component_type: 组件类型；``DEFAULT`` 使用 ``default_token``。
        default_token: 组件对 ``DEFAULT`` 的语义选择（如 Button 用 ``bg_container``）。
    """
    if component_type is ComponentType.DEFAULT:
        return default_token
    return _TYPE_TOKEN.get(component_type, default_token)


def resolve_type_color(component_type: ComponentType, *, default_token: str = "primary") -> Color:
    """按类型取当前主题的基色（不处理实例 ``color`` 覆盖）。"""
    token = type_token(component_type, default_token=default_token)
    return cast(Color, getattr(theme_manager.current_theme, token))


def resolve_color(
    color: Optional[Color],
    component_type: Optional[ComponentType] = None,
    *,
    default_token: str = "primary",
) -> Color:
    """解析最终生效的颜色：实例具体值 > 类型语义色 > 默认 token。

    这是组件 ``effective_color`` 的统一实现方式；调用方只需提供
    ``color``、可选的 ``type`` 和该组件对默认色的 token 选择。
    """
    if color is not None:
        return color
    if component_type is not None:
        return resolve_type_color(component_type, default_token=default_token)
    return cast(Color, getattr(theme_manager.current_theme, default_token))


def make_variants(base: Color, *, theme: Optional[Theme] = None) -> SemanticVariants:
    """按 AntD 色板算法从任意基色派生 map roles。

    - 亮色主题：``generate_palette(base, is_dark=False)``；
    - 暗色主题：AntD dark 色板（与 ``#141414`` 混合并按 dark 索引映射）。

    ``base`` 保持调用方传入的原始颜色（实例 ``color=`` 精确覆盖）；
    其余角色取 AntD 色板。``light3/5/7/8/9`` / ``dark2`` 为过渡别名：
    light3=hover、light5=border、light7/8=border_hover、light9=bg、dark2=active。

    Args:
        base: 基色。
        theme: 显式主题；None 时读取 ``theme_manager.current_theme``。
            resolver / metrics 应显式传入，避免隐含全局读取。
    """
    theme = theme or theme_manager.current_theme
    palette = generate_palette(base.to_hex(), is_dark=theme.is_dark)

    return SemanticVariants(
        base=base,
        bg=palette[1],
        bg_hover=palette[2],
        border=palette[3],
        border_hover=palette[4],
        hover=palette[5],
        active=palette[7],
        text_hover=palette[8],
        text=palette[9],
        text_active=palette[10],
        light3=palette[5],
        light5=palette[3],
        light7=palette[4],
        light8=palette[4],
        light9=palette[1],
        dark2=palette[7],
    )


__all__ = [
    "SemanticVariants",
    "type_token",
    "resolve_type_color",
    "resolve_color",
    "make_variants",
]
