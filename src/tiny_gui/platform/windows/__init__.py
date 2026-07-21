"""
Windows 平台实现层

本包包含 Windows 平台的具体实现：
- system.py：WindowsSystem（ISystem 实现，系统服务 + 进程级窗口方法）
- window.py：WindowsWindow（IWindow 实现，每窗口方法委托 WindowManager）
- window_manager.py：WindowsWindowManager（Win32 后端具体实现）
- d2d_renderer.py：D2DRenderer（Direct2D 渲染器）
- font_fallback.py：Windows 字体回退（DirectWrite 系统字体集）

抽象接口定义在父包 tiny_gui.platform 中（ISystem / IWindow / IRenderer）。
"""

from .system import WindowsSystem
from .window import WindowsWindow
from .window_manager import WindowsWindowManager

__all__ = [
    "WindowsSystem",
    "WindowsWindow",
    "WindowsWindowManager",
]
