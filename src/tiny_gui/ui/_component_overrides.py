"""组件级覆盖（``SeedTokens(components=...)``）的校验与兜底。

校验分两处执行：

- ``theme_manager.register()`` 时由 ``ui/__init__.py`` 注册的 validator 调用；
- 直接构造 ``Theme``（未经 manager）时，resolver / metrics 首次解析兜底调用。

规则（ADR 0006）：
- 未知组件 / 未知 key / 类型错误抛 ``ValueError``，错误信息列出可用项；
- 颜色接受 ``Color`` 或 ``"#RRGGBB"``；
- 尺寸接受 ``int`` / ``float``（非 bool、有限、>= 0）。
"""

import math
import re
from typing import Any, Mapping, Set, Tuple

from ..core import Color

_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _available_components() -> Set[str]:
    from ._component_tokens import COLOR_SCHEMAS
    from ._metrics import COMPONENT_METRICS_SCHEMA

    return set(COLOR_SCHEMAS) | set(COMPONENT_METRICS_SCHEMA)


def _schemas(component: str) -> Tuple[Set[str], Set[str]]:
    """返回 (颜色 key, 尺寸 key)。"""
    from ._component_tokens import COLOR_SCHEMAS
    from ._metrics import COMPONENT_METRICS_SCHEMA, METRICS_SCHEMAS

    color_keys = set(COLOR_SCHEMAS.get(component, {}))
    metric_keys: Set[str] = set()
    schema_name = COMPONENT_METRICS_SCHEMA.get(component)
    if schema_name is not None:
        for tier_keys in METRICS_SCHEMAS[schema_name].values():
            metric_keys.update(tier_keys)
    return color_keys, metric_keys


def _validate_color(component: str, key: str, value: Any) -> None:
    if isinstance(value, Color):
        return
    if isinstance(value, str) and _HEX_COLOR.match(value):
        return
    raise ValueError(
        f"Component override '{component}.{key}' must be Color or '#RRGGBB', "
        f"got {type(value).__name__}: {value!r}"
    )


def _validate_size(component: str, key: str, value: Any) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"Component override '{component}.{key}' must be int/float, "
            f"got {type(value).__name__}: {value!r}"
        )
    if not math.isfinite(value) or value < 0:
        raise ValueError(
            f"Component override '{component}.{key}' must be finite and >= 0, got {value!r}"
        )


def validate_component_overrides(components: Mapping[str, Mapping[str, Any]]) -> None:
    """校验 ``SeedTokens.components``；非法输入抛 ``ValueError``。"""
    available_components = _available_components()
    for component, values in components.items():
        if component not in available_components:
            raise ValueError(
                f"Unknown component '{component}' in components override. "
                f"Available components: {sorted(available_components)}"
            )
        if not isinstance(values, Mapping):
            raise ValueError(
                f"Component override '{component}' must be a mapping of token -> value, "
                f"got {type(values).__name__}"
            )

        color_keys, metric_keys = _schemas(component)
        available_keys = color_keys | metric_keys
        for key, value in values.items():
            if key not in available_keys:
                raise ValueError(
                    f"Unknown token '{component}.{key}' in components override. "
                    f"Available tokens: {sorted(available_keys)}"
                )
            if key in color_keys:
                _validate_color(component, key, value)
            else:
                _validate_size(component, key, value)


def ensure_component_overrides_valid(theme: Any) -> None:
    """resolver / metrics 的兜底校验（每个 Theme 实例只执行一次）。"""
    if getattr(theme, "_component_overrides_validated", False):
        return
    components = theme.components
    if components:
        validate_component_overrides(components)
    setattr(theme, "_component_overrides_validated", True)


__all__ = ["validate_component_overrides", "ensure_component_overrides_valid"]
