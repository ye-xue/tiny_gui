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
      window_manager.py（WindowsWindowManager）、renderer_factory.py（PlatformRenderer 工厂）、
      d2d_renderer.py、font_fallback.py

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

后端选择（启动时按系统直接选择）：
- 默认：win32 使用 Windows 后端；非 win32 抛出 NotImplementedError。
- 显式选择：设置环境变量 ``TINY_GUI_BACKEND=headless``（须在 import tiny_gui 前设置），
  三个别名指向 Headless 桩实现，可在无图形环境下驱动完整框架生命周期
  （测试/CI 用；搭配 ``HeadlessRunner`` 手动驱动帧与事件）；
  ``TINY_GUI_BACKEND=windows`` 仅 win32 可用。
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

# ==================== 后端选择（启动时按系统直接选择） ====================
# TINY_GUI_BACKEND 须在 import tiny_gui 前设置：
# - headless：任意平台可用（测试/CI 桩实现）
# - windows：仅 win32 可用（默认选择）
# 三个平台别名（UI 层仅依赖这三个别名）与进程清理钩子在导入时按后端确定。
_requested_backend = os.environ.get("TINY_GUI_BACKEND", "").strip().lower()

if _requested_backend and _requested_backend not in ("windows", "headless"):
    raise ValueError(
        f"Unknown TINY_GUI_BACKEND: {_requested_backend!r} (expected 'windows' or 'headless')"
    )

if _requested_backend == "headless":
    from .headless import HeadlessRenderer as PlatformRenderer
    from .headless import HeadlessSystem as PlatformSystem
    from .headless import HeadlessWindow as PlatformWindow
    from .headless import shutdown_platform_resources as _shutdown_platform_resources

    _platform_backend = "headless"
elif sys.platform == "win32":
    from .windows import WindowsRendererFactory as PlatformRenderer
    from .windows import WindowsSystem as PlatformSystem
    from .windows import WindowsWindow as PlatformWindow
    from .windows import shutdown_window_manager as _shutdown_platform_resources

    _platform_backend = "windows"
elif _requested_backend == "windows":
    raise NotImplementedError(
        f"TINY_GUI_BACKEND='windows' is only available on win32 (current platform: {sys.platform})"
    )
else:
    raise NotImplementedError(
        f"Platform {sys.platform} is not supported yet. "
        "Set TINY_GUI_BACKEND=headless for the headless test backend."
    )


def get_platform_backend() -> str:
    """返回当前平台后端名（'windows' 或 'headless'）。"""
    return _platform_backend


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

    # 后端进程级共享资源（如 Windows 任务栏 COM / 隐藏唤醒窗口）在应用退出时释放一次。
    # 由后端选择时确定的清理钩子直接调用，平台包不感知具体后端实现。
    _shutdown_platform_resources()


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
    "PlatformWindow",
    "PlatformSystem",
    "PlatformRenderer",
    "get_platform_backend",
    "get_system",
    "shutdown_system",
    "get_platform",
    "shutdown_platform",
]
