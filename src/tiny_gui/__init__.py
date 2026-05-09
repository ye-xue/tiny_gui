"""
自定义GUI框架 - 基于ctypes的Windows原生GUI

架构说明:
├── core/          - 核心功能（响应式）
├── ui/            - UI组件系统
│   ├── core.py    - Component基类 + BoxConstraints
│   ├── layouts.py - 布局组件 (VBox, HBox, Stack等)
│   └── components.py - UI控件 (Button, Text等)
├── theme/         - 主题系统
└── platform/      - 平台抽象层

不使用第三方库，直接调用Windows API
支持响应式更新、自动布局、Flutter风格布局
"""

from .core import create_signal, create_computed, create_effect, signal, computed, effect, batch, untrack, is_reactive, get_reactive_type, bind
from .core import TaskPriority, PriorityTask, EventLoop, event_loop

from .ui import (
    Component, BoxConstraints,
    Column, Row, SizedBox, Container, ListView,
    Stack, Positioned, Flexible, Expanded, Wrap, Spacer, Center,
    MainAxisAlignment, CrossAxisAlignment, MainAxisSize,
    StackFit, StackAlignment, WrapAlignment, FlexFit,
    ContainerAlignment, ScrollDirection, ScrollPhysics,
    Window, Button, Text, Divider, Message, Spinner,
)

from .theme import DesignTokens, toggle_dark_mode, get_current_theme

from .platform import (
    PlatformWindowManager,
    PlatformRenderer,
    IWindowManager,
    IRenderer, IGraphicsContext,
    Rect, Color, Font,
    MouseEvent, KeyEvent, WindowEvent,
)

__all__ = [
    # 响应式系统
    'create_signal', 'create_computed', 'create_effect',
    'signal', 'computed', 'effect',
    'batch', 'untrack',
    'is_reactive', 'get_reactive_type', 'bind',

    # 事件循环
    'EventLoop', 'event_loop',
    'TaskPriority', 'PriorityTask',

    # UI基础
    'Component', 'BoxConstraints',

    # 布局组件
    'Column', 'Row', 'SizedBox', 'Container', 'ListView',
    'Stack', 'Positioned', 'Flexible', 'Expanded', 'Wrap', 'Spacer', 'Center',

    # 布局枚举
    'MainAxisAlignment', 'CrossAxisAlignment', 'MainAxisSize',
    'StackFit', 'StackAlignment', 'WrapAlignment', 'FlexFit',
    'ContainerAlignment', 'ScrollDirection', 'ScrollPhysics',

    # UI控件
    'Window', 'Button', 'Text', 'Divider', 'Message', 'Spinner',

    # 主题
    'DesignTokens', 'toggle_dark_mode', 'get_current_theme',

    # 平台抽象
    'PlatformWindowManager', 'PlatformRenderer',
    'IWindowManager', 'IRenderer', 'IGraphicsContext',
    'Rect', 'Color', 'Font',
    'MouseEvent', 'KeyEvent', 'WindowEvent',
]
