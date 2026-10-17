"""平台配置 hints（集中定义 / 环境变量读取 / 程序化覆盖）

对齐 SDL 的 hint 思路：平台层所有运行期配置项集中在本模块定义与读取，
实现代码不再各自散落 ``os.environ.get``。读取语义：

- **程序化覆盖优先**：``set_hint()`` 设置的值优先于环境变量（对应 SDL_SetHint）；
  ``set_hint(name, None)`` 清除覆盖、回落到环境变量。
- **环境变量兜底**：未设置程序化覆盖时读取 ``os.environ``。
- **读取时机由使用方决定**：后端选择在**首次解析**时读取；渲染器选择在
  **创建首个渲染器**时读取。读取结果此后不再变化（与 SDL "hint 须在 init 前设置"
  的契约一致，但把时限放宽到"首次使用前"）。

已定义的配置项：

- ``TINY_GUI_BACKEND``：平台后端候选链（``windows`` / ``headless``，逗号分隔
  从左到右尝试；``auto`` 或未设置为按平台默认候选）。见 ``platform/__init__.py``。
- ``TINY_GUI_RENDERER``：Windows 渲染器选择（``auto`` / ``dcomp`` / ``d2d``）。
  见 ``platform/windows/renderer_factory.py``。
"""

from __future__ import annotations

import os
from typing import Dict, Iterable, Optional

#: 平台后端候选链（见 ``platform/__init__.py`` 的惰性解析）
BACKEND = "TINY_GUI_BACKEND"

#: Windows 渲染器选择（auto / dcomp / d2d）
RENDERER = "TINY_GUI_RENDERER"

#: 程序化覆盖（优先于环境变量）；None 值不存入（set_hint(name, None) 为清除）
_OVERRIDES: Dict[str, str] = {}


def set_hint(name: str, value: Optional[str]) -> None:
    """程序化设置 hint（优先于环境变量）；``value=None`` 清除覆盖。

    Args:
        name: hint 名（使用本模块的常量，如 ``hints.BACKEND``）
        value: 字符串值；None 表示清除程序化覆盖
    """
    if value is None:
        _OVERRIDES.pop(name, None)
    else:
        _OVERRIDES[name] = value


def get_hint(name: str) -> Optional[str]:
    """读取 hint 原始值（程序化覆盖 > 环境变量 > None）。"""
    if name in _OVERRIDES:
        return _OVERRIDES[name]
    return os.environ.get(name)


def get_normalized_hint(name: str) -> str:
    """读取并归一化 hint（strip + lower）；未设置返回空串。"""
    return (get_hint(name) or "").strip().lower()


def get_choice(name: str, allowed: Iterable[str], default: str) -> str:
    """读取枚举型 hint；未设置返回 default，非法值抛 ValueError。

    错误信息包含全部合法值，便于定位拼写错误。
    """
    allowed = tuple(allowed)
    value = get_normalized_hint(name) or default
    if value not in allowed:
        expected = ", ".join(repr(item) for item in allowed)
        raise ValueError(f"Unknown {name}: {value!r} (expected one of: {expected})")
    return value


def reset_hints() -> None:
    """清除全部程序化覆盖（测试隔离用；不影响环境变量）。"""
    _OVERRIDES.clear()


__all__ = [
    "BACKEND",
    "RENDERER",
    "set_hint",
    "get_hint",
    "get_normalized_hint",
    "get_choice",
    "reset_hints",
]
