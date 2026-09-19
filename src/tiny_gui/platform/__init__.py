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

Windows 后端（单窗口设计，P2-3 定调方案 A）：
- WindowsWindow 实现 IWindow：构造即建窗，直接调用 Win32 API，持有全部每窗口
  状态（标量属性）。UI 层通过 PlatformWindow 别名使用。
- WindowsWindowManager 为内部助手：窗口类注册、WndProc 路由（hwnd→WindowsWindow）、
  共享 COM 资源、进程级显示器/光标方法。不对外暴露。
- WindowsSystem 实现 ISystem：聚合系统服务子模块 + 委托 WindowsWindowManager 的
  进程级窗口无关方法。
- **当前仅支持单窗口**：全局当前窗口引用（``core.current_window``）、进程级
  WindowsWindowManager/隐藏唤醒窗口、模块级 Direct2D 共享工厂均按单窗口设计；
  多窗口需要引入 ``WindowContext`` 隔离这些全局状态（未实现，见 TODO.md P2-3 方案 B）。

UI 层仅依赖 PlatformWindow / PlatformSystem / PlatformRenderer 三个别名。
渲染后端使用 Direct2D（硬件加速，高性能）。

后端选择（P2 可插拔）：
- 默认：win32 使用 Windows 后端；非 win32 抛出 NotImplementedError。
- 显式选择：设置环境变量 ``TINY_GUI_BACKEND=headless``（须在 import tiny_gui 前设置），
  三个别名指向 Headless 桩实现，可在无图形环境下驱动完整框架生命周期
  （测试/CI 用；搭配 ``HeadlessRunner`` 手动驱动帧与事件）。
- 可通过 ``get_platform_backend()`` 查询当前后端名。

事件处理通过组件的 handle_event() 方法直接实现冒泡机制，无需全局事件管理器。
Windows 消息由 WindowsWindow 转换为事件对象并投递到窗口事件循环。
"""

import os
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
from .window import CursorType, IRootHost, IWindow, MonitorInfo, TaskbarProgressState, WindowState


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


def _select_backend() -> str:
    """解析后端选择：环境变量 TINY_GUI_BACKEND 优先，默认按平台。"""
    requested = os.environ.get("TINY_GUI_BACKEND", "").strip().lower()
    if requested:
        if requested not in ("windows", "headless"):
            raise ValueError(f"Unknown TINY_GUI_BACKEND: {requested!r} (expected 'windows' or 'headless')")
        if requested == "windows" and sys.platform != "win32":
            raise NotImplementedError("TINY_GUI_BACKEND=windows requires Windows (win32)")
        return requested
    if sys.platform == "win32":
        return "windows"
    raise NotImplementedError(
        f"Platform {sys.platform} is not supported yet. "
        "Set TINY_GUI_BACKEND=headless for the headless test backend, "
        "or implement ISystem/IWindow/IRenderer for this platform."
    )


_platform_backend = _select_backend()


def get_platform_backend() -> str:
    """返回当前平台后端名（'windows' 或 'headless'）。"""
    return _platform_backend


if _platform_backend == "windows":
    PlatformWindowManager = WindowsWindowManager
    PlatformWindow = WindowsWindow
    PlatformSystem = WindowsSystem
    PlatformRenderer = _LazyRenderer
else:
    # Headless 后端（测试/CI 用）：三个别名指向纯 Python 桩实现。
    # 仅按需导入，不触碰任何 Windows 模块，可在 Linux/macOS 运行。
    from .headless import HeadlessRenderer, HeadlessSystem, HeadlessWindow

    PlatformWindowManager = None
    PlatformWindow = HeadlessWindow
    PlatformSystem = HeadlessSystem
    PlatformRenderer = HeadlessRenderer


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

    # 窗口管理器共享资源（任务栏 COM / CoUninitialize）在应用退出时释放一次
    try:
        from .windows.window import shutdown_window_manager

        shutdown_window_manager()
    except Exception:
        logger.debug("Window manager shutdown failed", exc_info=True)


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
    "IRootHost",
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
    "get_platform_backend",
    "get_system",
    "shutdown_system",
    "get_platform",
    "shutdown_platform",
]
