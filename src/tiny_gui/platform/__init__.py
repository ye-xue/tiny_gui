"""
平台抽象层
支持不同操作系统的后端实现
提供三大核心能力的抽象接口：
1. 窗口管理 (IWindowManager)
2. 渲染系统 (IRenderer)
3. 系统服务 (ISystem)：托盘、通知、对话框、开机自启动的统一入口

渲染后端：
- 使用 Direct2D 渲染器（硬件加速，高性能）

注意：事件处理通过组件的 handle_event() 方法直接实现冒泡机制，
无需全局事件管理器。WindowsWindowManager 负责将 Windows 消息
转换为事件对象并触发组件的事件处理流程。
"""

import os
import sys

from ..core.events import (
    CustomEvent,
    Event,
    EventType,
    KeyEvent,
    KeyEventType,
    MouseEvent,
    MouseEventType,
    PaintEvent,
    WindowEvent,
    WindowEventType,
)
from ..core.logger import logger
from .rendering import IGraphicsContext, IRenderer
from .system import ActivationReason, ISystem, NotificationIcon, TrayMenuItem
from .windowing import IWindowManager

_PlatformRendererClass = None


def set_renderer_backend(backend: str):
    """
    设置渲染后端（已弃用）

    当前仅支持 Direct2D 渲染器，此函数保留仅为向后兼容。

    Args:
        backend: 渲染后端名称，仅支持 'd2d' 或 'direct2d'

    Note:
        此函数在 GDI+ 后端移除后保留仅为兼容性。
    """
    global _PlatformRendererClass

    if _PlatformRendererClass is not None:
        logger.warning("Renderer already initialized, cannot switch backend")
        return

    backend = backend.lower().strip()
    if backend in ("d2d", "direct2d"):
        logger.info("Renderer backend set to Direct2D")
    else:
        logger.warning("Unknown renderer backend '%s', using Direct2D", backend)


def get_renderer_backend() -> str:
    """
    获取当前渲染后端名称

    Returns:
        'd2d'
    """
    return "d2d"


def _init_renderer():
    global _PlatformRendererClass

    if _PlatformRendererClass is not None:
        return _PlatformRendererClass

    from .d2d_renderer import DIRECT2D_AVAILABLE, D2DRenderer

    if DIRECT2D_AVAILABLE:
        _PlatformRendererClass = D2DRenderer
        logger.info("Using Direct2D renderer (hardware acceleration)")
        return _PlatformRendererClass
    else:
        raise RuntimeError(
            "Direct2D is not available on this system. tiny_gui requires Direct2D (Windows 7+ with Platform Update)."
        )


class _LazyRenderer:
    """延迟加载的渲染器代理

    在首次实例化时才加载 Direct2D 渲染器，
    允许用户在 import 后、创建 Window 前进行配置。
    """

    def __new__(cls, *args, **kwargs):
        actual_cls = _init_renderer()
        return actual_cls(*args, **kwargs)


if sys.platform == "win32":
    from .system import IAutostart, IClipboard, ISystemDialogs, ISystemTray
    from .windows_system import WindowsSystem
    from .windows_window_manager import WindowsWindowManager

    PlatformWindowManager = WindowsWindowManager
    PlatformSystem = WindowsSystem
    PlatformRenderer = _LazyRenderer
else:
    raise NotImplementedError(f"Platform {sys.platform} is not supported yet")


# ==================== System 全局单例工厂 ====================

_system_instance = None


def init_system(**kwargs) -> "ISystem":
    """显式初始化全局 system 单例（带配置）

    在创建窗口前调用以自定义托盘参数（tooltip/icon_path/on_double_click/menu_items 等）。
    若单例已存在，则返回现有实例并忽略 kwargs（配置需通过 setter 修改）。

    Args:
        **kwargs: 传递给 PlatformSystem 构造函数的参数

    Returns:
        全局 system 单例

    Example:
        from tiny_gui.platform import init_system
        init_system(tooltip="MyApp", icon_path="icon.ico")
    """
    global _system_instance
    if _system_instance is None:
        _system_instance = PlatformSystem(**kwargs)
        logger.info("Global system instance initialized")
    return _system_instance


def get_system() -> "ISystem":
    """获取全局 system 单例

    若未通过 init_system() 初始化，则用默认参数自动创建。

    Returns:
        全局 system 单例
    """
    global _system_instance
    if _system_instance is None:
        _system_instance = PlatformSystem()
        logger.info("Global system instance auto-initialized with defaults")
    return _system_instance


def shutdown_system():
    """清理全局 system 单例（程序退出时调用）

    会调用单例的 cleanup()，移除托盘图标、销毁隐藏窗口等。
    自启动注册表项不会被清理，如需移除请显式调用 disable_autostart()。
    """
    global _system_instance
    if _system_instance is not None:
        _system_instance.cleanup()
        _system_instance = None
        logger.info("Global system instance shutdown")


__all__ = [
    "IWindowManager",
    "ISystem",
    "ISystemTray",
    "IClipboard",
    "ISystemDialogs",
    "IAutostart",
    "TrayMenuItem",
    "NotificationIcon",
    "ActivationReason",
    "IRenderer",
    "IGraphicsContext",
    "Event",
    "MouseEvent",
    "KeyEvent",
    "WindowEvent",
    "EventType",
    "MouseEventType",
    "KeyEventType",
    "WindowEventType",
    "PaintEvent",
    "CustomEvent",
    "PlatformWindowManager",
    "PlatformSystem",
    "PlatformRenderer",
    "set_renderer_backend",
    "get_renderer_backend",
    "init_system",
    "get_system",
    "shutdown_system",
]
