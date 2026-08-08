"""
平台抽象层
支持不同操作系统的后端实现
提供三大核心能力的抽象接口：
1. 系统服务 (ISystem)：进程级单例，组合系统服务子模块（托盘/剪贴板/对话框/
   自启动/热键/主题）与进程级窗口无关方法（显示器枚举/全局光标/全局鼠标）
2. 每窗口抽象 (IWindow)：绑定具体窗口句柄，方法无需传 hwnd；含窗口相关
   进程级方法（消息循环 create_message_pump / post_quit_message）
3. 渲染系统 (IRenderer/IGraphicsContext)：Direct2D 硬件加速

目录结构：
- 本目录（platform/）：平台无关的抽象接口与数据类型
    - system.py / window.py / rendering.py
- windows/ 子包：Windows 平台的具体实现（内部，不对外暴露）
    - system.py（WindowsSystem）、window.py（WindowsWindow）、
      window_manager.py（WindowsWindowManager）、d2d_renderer.py、font_fallback.py

Windows 后端（单窗口设计）：
- WindowsWindow 实现 IWindow：构造即建窗，直接调用 Win32 API，持有全部每窗口
  状态（标量属性）。UI 层通过 PlatformWindow 别名使用。
- WindowsWindowManager 为内部助手：窗口类注册、WndProc 路由（hwnd→WindowsWindow）、
  共享 COM 资源、进程级显示器/光标方法。不对外暴露。
- WindowsSystem 实现 ISystem：聚合系统服务子模块 + 委托 WindowsWindowManager 的
  进程级窗口无关方法。

UI 层仅依赖 PlatformWindow / PlatformSystem / PlatformRenderer 三个别名。
渲染后端使用 Direct2D（硬件加速，高性能）。

事件处理通过组件的 handle_event() 方法直接实现冒泡机制，无需全局事件管理器。
Windows 消息由 WindowsWindow 转换为事件对象并投递到窗口事件循环。
"""

import sys

from ..core.events import (
    CustomEvent,
    DpiChangedEvent,
    DpiChangedInputEvent,
    DropFilesEvent,
    DropFilesInputEvent,
    Event,
    EventType,
    KeyEvent,
    KeyInputEvent,
    MonitorChangedEvent,
    MonitorChangedInputEvent,
    MouseEvent,
    MouseInputEvent,
    PaintEvent,
    WindowEvent,
    WindowInputEvent,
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


class _LazyRenderer:
    """延迟加载的渲染器代理

    在首次实例化时才加载 Direct2D 渲染器并检查可用性，
    允许用户在 import 后、创建 Window 前进行配置。
    """

    def __new__(cls, *args, **kwargs):
        from .windows.d2d_renderer import DIRECT2D_AVAILABLE, D2DRenderer

        if not DIRECT2D_AVAILABLE:
            raise RuntimeError(
                "Direct2D is not available on this system. tiny_gui requires Direct2D (Windows 7+ with Platform Update)."
            )
        return D2DRenderer(*args, **kwargs)


if sys.platform == "win32":
    from .windows import WindowsSystem, WindowsWindow, WindowsWindowManager

    PlatformWindowManager = WindowsWindowManager
    PlatformWindow = WindowsWindow
    PlatformSystem = WindowsSystem
    PlatformRenderer = _LazyRenderer
else:
    # 非 Windows：允许框架导入（headless 测试 / CI 环境需要），
    # 仅在真正实例化平台对象时抛出 NotImplementedError。
    def _raise_unsupported_platform(name: str):
        raise NotImplementedError(f"Platform {sys.platform} is not supported yet ({name})")

    def PlatformRenderer(*args, **kwargs):
        """占位实现：非 Windows 平台上实例化渲染器时抛出 NotImplementedError。"""
        _raise_unsupported_platform("renderer")

    class PlatformWindow:
        """占位实现：非 Windows 平台上创建平台窗口时抛出 NotImplementedError。"""

        def __init__(self, *args, **kwargs):
            _raise_unsupported_platform("window")

    class PlatformSystem:
        """占位实现：非 Windows 平台上创建系统服务时抛出 NotImplementedError。"""

        def __init__(self, *args, **kwargs):
            _raise_unsupported_platform("system")

    class PlatformWindowManager:
        """占位实现：非 Windows 平台上创建窗口管理器时抛出 NotImplementedError。"""

        def __init__(self, *args, **kwargs):
            _raise_unsupported_platform("window manager")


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
    "MouseInputEvent",
    "KeyInputEvent",
    "WindowInputEvent",
    "PaintEvent",
    "CustomEvent",
    "DropFilesEvent",
    "DropFilesInputEvent",
    "DpiChangedEvent",
    "DpiChangedInputEvent",
    "MonitorChangedEvent",
    "MonitorChangedInputEvent",
    "PlatformWindowManager",
    "PlatformWindow",
    "PlatformSystem",
    "PlatformRenderer",
    "get_system",
    "shutdown_system",
    "get_platform",
    "shutdown_platform",
]
