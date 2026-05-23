"""
平台抽象层
支持不同操作系统的后端实现
提供两大核心能力的抽象接口：
1. 窗口管理 (IWindowManager)
2. 渲染系统 (IRenderer)

渲染后端：
- 使用 Direct2D 渲染器（硬件加速，高性能）

注意：事件处理通过组件的 handle_event() 方法直接实现冒泡机制，
无需全局事件管理器。WindowsWindowManager 负责将 Windows 消息
转换为事件对象并触发组件的事件处理流程。
"""

import os
import sys
import logging

logger = logging.getLogger('tiny_gui')

from .windowing import IWindowManager
from .system_tray import ISystemTray, TrayMenuItem, NotificationIcon, ActivationReason
from .autostart import IAutoStart
from .rendering import IRenderer, IGraphicsContext, Rect, Color, Font, DEFAULT_FALLBACK_FAMILIES
from .events import (
    Event, MouseEventType, KeyEventType, WindowEventType, PaintEvent, CustomEvent,
    MouseEvent, KeyEvent, WindowEvent,
    EventType
)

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
    if backend in ('d2d', 'direct2d'):
        logger.info("Renderer backend set to Direct2D")
    else:
        logger.warning("Unknown renderer backend '%s', using Direct2D", backend)


def get_renderer_backend() -> str:
    """
    获取当前渲染后端名称

    Returns:
        'd2d'
    """
    return 'd2d'


def _init_renderer():
    global _PlatformRendererClass

    if _PlatformRendererClass is not None:
        return _PlatformRendererClass

    from .d2d_renderer import D2DRenderer, DIRECT2D_AVAILABLE
    if DIRECT2D_AVAILABLE:
        _PlatformRendererClass = D2DRenderer
        logger.info("Using Direct2D renderer (hardware acceleration)")
        return _PlatformRendererClass
    else:
        raise RuntimeError(
            "Direct2D is not available on this system. "
            "tiny_gui requires Direct2D (Windows 7+ with Platform Update)."
        )


class _LazyRenderer:
    """延迟加载的渲染器代理

    在首次实例化时才加载 Direct2D 渲染器，
    允许用户在 import 后、创建 Window 前进行配置。
    """

    def __new__(cls, *args, **kwargs):
        actual_cls = _init_renderer()
        return actual_cls(*args, **kwargs)


if sys.platform == 'win32':
    from .windows_window_manager import WindowsWindowManager
    from .windows_system_tray import WindowsSystemTray
    from .windows_autostart import WindowsAutoStart

    PlatformWindowManager = WindowsWindowManager
    PlatformSystemTray = WindowsSystemTray
    PlatformAutoStart = WindowsAutoStart
    PlatformRenderer = _LazyRenderer
else:
    raise NotImplementedError(f"Platform {sys.platform} is not supported yet")

__all__ = [
    'IWindowManager',
    'ISystemTray', 'TrayMenuItem', 'NotificationIcon', 'ActivationReason',
    'IAutoStart',
    'IRenderer', 'IGraphicsContext',

    'Rect', 'Color', 'Font', 'DEFAULT_FALLBACK_FAMILIES',
    'Event', 'MouseEvent', 'KeyEvent', 'WindowEvent',
    'EventType',

    'MouseEventType', 'KeyEventType', 'WindowEventType',
    'PaintEvent', 'CustomEvent',

    'PlatformWindowManager',
    'PlatformSystemTray',
    'PlatformAutoStart',
    'PlatformRenderer',

    'set_renderer_backend',
    'get_renderer_backend',
]
