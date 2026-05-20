"""
平台抽象层
支持不同操作系统的后端实现
提供两大核心能力的抽象接口：
1. 窗口管理 (IWindowManager)
2. 渲染系统 (IRenderer)

渲染后端选择：
- 默认使用 GDI+ 渲染器（兼容性最好）
- 可通过 set_renderer_backend('d2d') 切换到 Direct2D 渲染器（性能更好）
- 可通过环境变量 TINY_GUI_RENDERER=d2d 在启动前选择后端

注意：事件处理通过组件的 handle_event() 方法直接实现冒泡机制，
无需全局事件管理器。WindowsWindowManager 负责将 Windows 消息
转换为事件对象并触发组件的事件处理流程。
"""

import os
import sys
import logging

logger = logging.getLogger('tiny_gui')

# 导入核心抽象接口
from .windowing import IWindowManager
from .rendering import IRenderer, IGraphicsContext, Rect, Color, Font, DEFAULT_FALLBACK_FAMILIES
from .events import (
    Event, MouseEventType, KeyEventType, WindowEventType, PaintEvent, CustomEvent,
    MouseEvent, KeyEvent, WindowEvent,
    EventType
)

_current_renderer_backend = None
_PlatformRendererClass = None


def set_renderer_backend(backend: str):
    """
    设置渲染后端

    Args:
        backend: 渲染后端名称
            - 'gdiplus': GDI+ 渲染器（默认，兼容性最好）
            - 'd2d': Direct2D 渲染器（硬件加速，性能更好）

    Note:
        必须在创建 Window 之前调用。
        也可以通过环境变量 TINY_GUI_RENDERER 在启动前设置。

    Example:
        >>> from tiny_gui.platform import set_renderer_backend
        >>> set_renderer_backend('d2d')
        >>> window = Window(...)
        >>> window.run()
    """
    global _current_renderer_backend, _PlatformRendererClass

    if _PlatformRendererClass is not None:
        logger.warning("Renderer already initialized, cannot switch backend")
        return

    backend = backend.lower().strip()
    if backend in ('d2d', 'direct2d'):
        _current_renderer_backend = 'd2d'
        logger.info("Renderer backend set to Direct2D")
    elif backend in ('gdiplus', 'gdi+', 'gdi'):
        _current_renderer_backend = 'gdiplus'
        logger.info("Renderer backend set to GDI+")
    else:
        logger.warning("Unknown renderer backend '%s', using GDI+", backend)
        _current_renderer_backend = 'gdiplus'


def get_renderer_backend() -> str:
    """
    获取当前渲染后端名称

    Returns:
        'gdiplus' 或 'd2d'
    """
    global _current_renderer_backend
    if _current_renderer_backend is None:
        _current_renderer_backend = os.environ.get('TINY_GUI_RENDERER', 'd2d').lower().strip()
        if _current_renderer_backend not in ('d2d', 'direct2d'):
            _current_renderer_backend = 'gdiplus'
    return _current_renderer_backend


def _init_renderer():
    """初始化渲染器类（延迟加载）"""
    global _PlatformRendererClass

    if _PlatformRendererClass is not None:
        return _PlatformRendererClass

    backend = get_renderer_backend()

    if backend == 'd2d':
        try:
            from .d2d_renderer import D2DRenderer, DIRECT2D_AVAILABLE
            if DIRECT2D_AVAILABLE:
                _PlatformRendererClass = D2DRenderer
                logger.info("Using Direct2D renderer (hardware acceleration)")
                return _PlatformRendererClass
            else:
                logger.warning("Direct2D not available, falling back to GDI+")
                _current_renderer_backend = 'gdiplus'
        except Exception as e:
            logger.warning("Failed to load Direct2D renderer: %s, falling back to GDI+", e)
            _current_renderer_backend = 'gdiplus'

    from .gdiplus_renderer import GDIPlusRenderer
    _PlatformRendererClass = GDIPlusRenderer
    logger.info("Using GDI+ renderer")
    return _PlatformRendererClass


class _LazyRenderer:
    """延迟加载的渲染器代理

    在首次实例化时才决定使用哪个渲染后端，
    允许用户在 import 后、创建 Window 前切换后端。

    通过 __new__ 返回实际渲染器实例，确保类型和方法完全正确。
    """

    def __new__(cls, *args, **kwargs):
        actual_cls = _init_renderer()
        return actual_cls(*args, **kwargs)


# 根据操作系统导入相应的后端实现
if sys.platform == 'win32':
    from .windows_window_manager import WindowsWindowManager
    from .gdiplus_renderer import GDIPlusRenderer, initialize_gdiplus, shutdown_gdiplus

    PlatformWindowManager = WindowsWindowManager
    PlatformRenderer = _LazyRenderer
else:
    raise NotImplementedError(f"Platform {sys.platform} is not supported yet")

__all__ = [
    # 核心抽象接口
    'IWindowManager',
    'IRenderer', 'IGraphicsContext',

    # 数据类型
    'Rect', 'Color', 'Font', 'DEFAULT_FALLBACK_FAMILIES',
    'Event', 'MouseEvent', 'KeyEvent', 'WindowEvent',
    'EventType',

    # 事件类型
    'MouseEventType', 'KeyEventType', 'WindowEventType',
    'PaintEvent', 'CustomEvent',

    # 平台实现（自动选择）
    'PlatformWindowManager',
    'PlatformRenderer',

    # 渲染后端控制
    'set_renderer_backend',
    'get_renderer_backend',
]
