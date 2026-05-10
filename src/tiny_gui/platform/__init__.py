"""
平台抽象层
支持不同操作系统的后端实现
提供两大核心能力的抽象接口：
1. 窗口管理 (IWindowManager)
2. 渲染系统 (IRenderer)

注意：事件处理通过组件的 handle_event() 方法直接实现冒泡机制，
无需全局事件管理器。WindowsWindowManager 负责将 Windows 消息
转换为事件对象并触发组件的事件处理流程。
"""

import sys
import logging

logger = logging.getLogger('tiny_gui')

# 导入核心抽象接口
from .windowing import IWindowManager
from .rendering import IRenderer, IGraphicsContext, Rect, Color, Font
from .events import (
    Event, MouseEventType, KeyEventType, WindowEventType, PaintEvent, CustomEvent,
    MouseEvent, KeyEvent, WindowEvent,
    EventType
)

# 根据操作系统导入相应的后端实现
if sys.platform == 'win32':
    from .windows_window_manager import WindowsWindowManager
    from .gdiplus_renderer import GDIPlusRenderer, initialize_gdiplus, shutdown_gdiplus
    
    # 设置当前平台的实现（两大核心能力）
    PlatformWindowManager = WindowsWindowManager
    PlatformRenderer = GDIPlusRenderer
    logger.info("Using GDI+ renderer (hardware acceleration enabled)")
else:
    raise NotImplementedError(f"Platform {sys.platform} is not supported yet")

__all__ = [
    # 核心抽象接口
    'IWindowManager',
    'IRenderer', 'IGraphicsContext',
    
    # 数据类型
    'Rect', 'Color', 'Font',
    'Event', 'MouseEvent', 'KeyEvent', 'WindowEvent',
    'EventType',
    
    # 事件类型
    'MouseEventType', 'KeyEventType', 'WindowEventType', 
    'PaintEvent', 'CustomEvent',
    
    # 平台实现（自动选择）
    'PlatformWindowManager',
    'PlatformRenderer',
]
