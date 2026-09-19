"""平台后端注册表（可插拔后端选择）

平台后端由 :class:`BackendSpec` 描述，通过 :func:`register_backend` 注册。
``tiny_gui.platform`` 在导入时解析 ``TINY_GUI_BACKEND`` 环境变量完成选择，
因此后端必须在平台包导入前完成注册。

本模块只依赖标准库，可在 ``tiny_gui.platform`` 导入前使用。

内置后端
--------
- ``windows``：Windows 实现（仅 ``sys.platform == "win32"`` 可用，默认选择）
- ``headless``：纯 Python 测试后端（任意平台，需显式 ``TINY_GUI_BACKEND=headless``）

外部插件后端
------------
1. 插件模块（任意可导入路径）在导入时调用 :func:`register_backend` 注册后端；
2. 应用入口在 ``import tiny_gui`` 前设置环境变量::

       TINY_GUI_BACKEND_PLUGIN=my_pkg.my_backend   # 先加载插件（触发注册）
       TINY_GUI_BACKEND=my_backend                 # 再按名选择

插件模块只能依赖本模块与平台抽象接口（``tiny_gui.platform.system`` 等），
不得导入 ``tiny_gui.ui``（插件加载时 UI 包仍处于导入过程中）。

用法::

    # my_pkg/my_backend.py
    from tiny_gui.backends import BackendSpec, register_backend

    def _build_spec() -> BackendSpec:
        from my_pkg.window import MyWindow
        from my_pkg.system import MySystem
        from my_pkg.renderer import MyRenderer

        def _shutdown() -> None:
            ...

        return BackendSpec(
            window=MyWindow,
            system=MySystem,
            renderer=MyRenderer,
            shutdown_platform_resources=_shutdown,
        )

    register_backend("my_backend", _build_spec)
"""

import os
import sys
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple


def _noop_shutdown() -> None:
    """默认进程级资源清理钩子（无原生资源需释放的后端使用）。"""


@dataclass(frozen=True)
class BackendSpec:
    """一个平台后端的实现集合

    Attributes:
        window: ``IWindow`` 实现类（构造签名由 UI 层 ``Window`` 决定）
        system: ``ISystem`` 实现类（无参构造）
        renderer: ``IRenderer`` 实现（类或工厂 callable，调用后返回 IRenderer）
        shutdown_platform_resources: 进程退出时的平台资源共享清理钩子
            （由 ``shutdown_system()`` 调用，须可重复调用）
    """

    window: Any
    system: Any
    renderer: Any
    shutdown_platform_resources: Callable[[], None] = _noop_shutdown


BackendBuilder = Callable[[], BackendSpec]

# name -> (builder, available_on)；available_on 为 None 表示全平台可用
_BACKENDS: Dict[str, Tuple[BackendBuilder, Optional[Tuple[str, ...]]]] = {}

#: 外部插件模块环境变量：平台包导入前加载该模块以触发 register_backend()
PLUGIN_ENV_VAR = "TINY_GUI_BACKEND_PLUGIN"


def register_backend(
    name: str,
    builder: BackendBuilder,
    *,
    available_on: Optional[Sequence[str]] = None,
) -> None:
    """注册平台后端（后端模块/外部插件使用）

    Args:
        name: 后端名（``TINY_GUI_BACKEND`` 的取值，小写）
        builder: 无参工厂，返回 :class:`BackendSpec`。实现须在工厂内部延迟导入
            平台模块，避免注册即加载
        available_on: 允许的 ``sys.platform`` 值；``None`` 表示全平台可用

    Raises:
        ValueError: 同名后端已注册
    """
    if name in _BACKENDS:
        raise ValueError(f"Backend already registered: {name!r}")
    _BACKENDS[name] = (builder, tuple(available_on) if available_on is not None else None)


def unregister_backend(name: str) -> bool:
    """注销后端（测试/插件重载使用），返回是否实际移除。"""
    return _BACKENDS.pop(name, None) is not None


def get_registered_backends() -> List[str]:
    """返回已注册后端名列表（排序）。"""
    return sorted(_BACKENDS)


def is_backend_available(name: str) -> bool:
    """指定后端在当前平台是否可用（未注册返回 False）。"""
    entry = _BACKENDS.get(name)
    if entry is None:
        return False
    available_on = entry[1]
    return available_on is None or sys.platform in available_on


def get_backend_spec(name: str) -> BackendSpec:
    """按名构建后端描述（调用 builder 延迟导入实现）。

    Raises:
        ValueError: 后端未注册
    """
    if name not in _BACKENDS:
        raise ValueError(f"Unknown backend: {name!r} (registered: {get_registered_backends()})")
    builder, _ = _BACKENDS[name]
    return builder()


def load_backend_plugin() -> Optional[str]:
    """加载 ``TINY_GUI_BACKEND_PLUGIN`` 指定的外部插件模块

    插件模块导入时应调用 :func:`register_backend` 完成注册。

    Returns:
        实际加载的模块路径；未设置环境变量返回 None
    """
    plugin = os.environ.get(PLUGIN_ENV_VAR, "").strip()
    if not plugin:
        return None
    import importlib

    importlib.import_module(plugin)
    return plugin


def select_backend() -> str:
    """解析当前后端名：环境变量 ``TINY_GUI_BACKEND`` 优先，默认按平台

    Raises:
        ValueError: 环境变量指定了未注册的后端名
        NotImplementedError: 指定后端在当前平台不可用，且当前平台无默认后端
    """
    requested = os.environ.get("TINY_GUI_BACKEND", "").strip().lower()
    if requested:
        if requested not in _BACKENDS:
            raise ValueError(
                f"Unknown TINY_GUI_BACKEND: {requested!r} (registered: {get_registered_backends()})"
            )
        if not is_backend_available(requested):
            available_on = _BACKENDS[requested][1] or ()
            raise NotImplementedError(
                f"TINY_GUI_BACKEND={requested!r} is not available on {sys.platform} "
                f"(available on: {', '.join(available_on)})"
            )
        return requested
    if sys.platform == "win32" and "windows" in _BACKENDS:
        return "windows"
    raise NotImplementedError(
        f"Platform {sys.platform} is not supported yet. "
        "Set TINY_GUI_BACKEND=headless for the headless test backend, "
        "or register a backend via tiny_gui.backends.register_backend()."
    )


# ==================== 内置后端注册 ====================


def _windows_spec() -> BackendSpec:
    from .platform.windows import (
        WindowsRendererFactory,
        WindowsSystem,
        WindowsWindow,
        shutdown_window_manager,
    )

    return BackendSpec(
        window=WindowsWindow,
        system=WindowsSystem,
        renderer=WindowsRendererFactory,
        shutdown_platform_resources=shutdown_window_manager,
    )


def _headless_spec() -> BackendSpec:
    from .platform.headless import (
        HeadlessRenderer,
        HeadlessSystem,
        HeadlessWindow,
        shutdown_platform_resources,
    )

    return BackendSpec(
        window=HeadlessWindow,
        system=HeadlessSystem,
        renderer=HeadlessRenderer,
        shutdown_platform_resources=shutdown_platform_resources,
    )


register_backend("windows", _windows_spec, available_on=("win32",))
register_backend("headless", _headless_spec)

__all__ = [
    "BackendSpec",
    "PLUGIN_ENV_VAR",
    "get_backend_spec",
    "get_registered_backends",
    "is_backend_available",
    "load_backend_plugin",
    "register_backend",
    "select_backend",
    "unregister_backend",
]
