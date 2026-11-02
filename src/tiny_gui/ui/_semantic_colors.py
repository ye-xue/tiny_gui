"""语义色解析与 EP 状态变体派生的唯一入口。

组件不再各自维护 ``ComponentType → 主题 token`` 映射：

- ``type_token``：类型 → token 前缀；``DEFAULT`` 的语义由组件通过
  ``default_token`` 指定（Button → ``bg_container``、Tag → ``primary``、
  Alert → ``info``、Text → ``default_color``）。
- ``resolve_type_color``：类型 → 当前主题的基色。
- ``resolve_color``：实例具体值（``color``）优先于类型派生值。
- ``make_variants``：按 EP 规则派生 ``light3/5/7/8/9`` 与 ``dark2``，
  与 ``Theme._derive()`` 的暗色/亮色混合策略保持一致。

所有函数都在调用时读取 ``theme_manager.current_theme``，主题切换即时生效。
"""

from typing import NamedTuple, Optional, cast

from ..core import Color
from ..theme import Theme, theme_manager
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
    """语义基色及其 EP 状态变体（X_lightN / X_dark2）。"""

    base: Color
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
    """按 EP 规则从任意基色派生状态变体。

    - 亮色主题：light-N 向白混合 N/10，dark2 向黑混合 20%；
    - 暗色主题：light-N 向 ``bg_container`` 混合，dark2 向白混合 20%
      （与 ``Theme._derive()`` 的行为一致）。

    Args:
        base: 基色。
        theme: 显式主题；None 时读取 ``theme_manager.current_theme``。
            resolver / metrics 应显式传入，避免隐含全局读取。
    """
    theme = theme or theme_manager.current_theme
    if theme.is_dark:
        tint = theme.bg_container
        shade = theme.white
    else:
        tint = theme.white
        shade = theme.black

    return SemanticVariants(
        base=base,
        light3=base.mix(tint, 0.3),
        light5=base.mix(tint, 0.5),
        light7=base.mix(tint, 0.7),
        light8=base.mix(tint, 0.8),
        light9=base.mix(tint, 0.9),
        dark2=base.mix(shade, 0.2),
    )


__all__ = [
    "SemanticVariants",
    "type_token",
    "resolve_type_color",
    "resolve_color",
    "make_variants",
]
