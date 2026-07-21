"""
平台抽象层
支持不同操作系统的后端实现
提供三大核心能力的抽象接口：
1. 系统服务 (ISystem)：进程级单例，合并系统服务子模块（托盘/剪贴板/对话框/
   自启动/热键/主题）与进程级窗口方法（消息循环/显示器枚举/全局光标/全局鼠标）
2. 每窗口抽象 (IWindow)：绑定具体窗口句柄，方法无需传 hwnd
3. 渲染系统 (IRenderer/IGraphicsContext)：Direct2D 硬件加速

目录结构：
- 本目录（platform/）：平台无关的抽象接口与数据类型
    - system.py / window.py / rendering.py
- windows/ 子包：Windows 平台的具体实现
    - system.py（WindowsSystem）、window.py（WindowsWindow）、
      window_manager.py（WindowsWindowManager）、d2d_renderer.py、font_fallback.py

Windows 后端：
- WindowsSystem 实现 ISystem（聚合系统服务子模块 + 委托活跃 WindowManager 的
  进程级窗口方法）
- WindowsWindow 实现 IWindow（委托 WindowsWindowManager 的每窗口方法）
- WindowsWindowManager 为具体类，作为 Win32 后端被上述两者委托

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
    DpiChangedEvent,
    DpiChangedEventType,
    DropFilesEvent,
    DropFilesEventType,
    Event,
    EventType,
    KeyEvent,
    KeyEventType,
    MonitorChangedEvent,
    MonitorChangedEventType,
    MouseEvent,
    MouseEventType,
    PaintEvent,
    WindowEvent,
    WindowEventType,
)
from ..core.logger import logger
from .rendering import IGraphicsContext, IRenderer
from .system import (
    ActivationReason,
    ClipboardData,
    HotkeySpec,
    IAutostart,
    IClipboard,
    IHotkeys,
    ISystem,
    ISystemDialogs,
    ISystemTheme,
    ISystemTray,
    NotificationIcon,
    SystemThemeEvent,
    SystemThemeInfo,
    TrayMenuItem,
)
from .window import CursorType, IWindow, MonitorInfo, TaskbarProgressState, WindowState

# 向后兼容别名：旧名 IPlatformWindow → 新名 IWindow
IPlatformWindow = IWindow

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

    from .windows.d2d_renderer import DIRECT2D_AVAILABLE, D2DRenderer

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
    from .windows import WindowsSystem, WindowsWindow, WindowsWindowManager

    PlatformWindowManager = WindowsWindowManager
    PlatformWindow = WindowsWindow
    PlatformSystem = WindowsSystem
    PlatformRenderer = _LazyRenderer
    # 向后兼容别名：旧名 WindowsPlatformWindow → 新名 WindowsWindow
    WindowsPlatformWindow = WindowsWindow
else:
    raise NotImplementedError(f"Platform {sys.platform} is not supported yet")


# ==================== System 全局单例工厂 ====================

_system_instance = None


def get_system() -> "ISystem":
    """获取全局 system 单例（懒初始化）

    合并 ISystem 的全部子模块（托盘/剪贴板/对话框/自启动/热键/主题）
    与进程级窗口方法（消息循环/显示器枚举/全局光标/全局鼠标）。

    首次调用时以默认参数自动创建。托盘为按需配置的可视化资源，
    调用方在需要时通过 system.tray.init(...) 配置参数后再 show()。

    Returns:
        全局 system 单例
    """
    global _system_instance
    if _system_instance is None:
        _system_instance = PlatformSystem()
        logger.info("Global system instance auto-initialized")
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


# ==================== 向后兼容别名 ====================
# get_platform / shutdown_platform 保留为 get_system / shutdown_system 的别名，
# 行为完全一致（返回同一个单例）。新代码请使用 get_system / shutdown_system。


def get_platform() -> "ISystem":
    """[别名] 获取全局 system 单例，等价于 get_system()

    Returns:
        全局 system 单例
    """
    return get_system()


def shutdown_platform():
    """[别名] 清理全局 system 单例，等价于 shutdown_system()"""
    shutdown_system()


__all__ = [
    "IWindow",
    "IPlatformWindow",  # 向后兼容别名 → IWindow
    "ISystem",
    "ISystemTray",
    "IClipboard",
    "ISystemDialogs",
    "IAutostart",
    "IHotkeys",
    "ISystemTheme",
    "TrayMenuItem",
    "NotificationIcon",
    "ActivationReason",
    "ClipboardData",
    "HotkeySpec",
    "SystemThemeEvent",
    "SystemThemeInfo",
    "CursorType",
    "IRenderer",
    "IGraphicsContext",
    "MonitorInfo",
    "WindowState",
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
    "DropFilesEvent",
    "DropFilesEventType",
    "DpiChangedEvent",
    "DpiChangedEventType",
    "MonitorChangedEvent",
    "MonitorChangedEventType",
    "PlatformWindowManager",
    "PlatformWindow",
    "PlatformSystem",
    "PlatformRenderer",
    "WindowsSystem",
    "WindowsWindow",
    "WindowsWindowManager",
    "WindowsPlatformWindow",  # 向后兼容别名 → WindowsWindow
    "set_renderer_backend",
    "get_renderer_backend",
    "get_system",
    "shutdown_system",
    "get_platform",
    "shutdown_platform",
]
