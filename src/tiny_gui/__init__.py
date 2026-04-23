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

事件处理机制:
- 组件通过 handle_event() 方法处理事件
- 事件从目标组件向父组件冒泡
- WindowsWindowManager 负责消息转换和事件分发
"""

# ==================== 核心模块 ====================
from .core import Signal, Computed, effect, StateManager

# ==================== UI组件 ====================
from .ui import (
    # 核心
    Component, BoxConstraints,
    
    # 布局组件 (Flutter标准命名)
    Column, Row, Stack, Wrap, Center, Padding, SizedBox, Align, Container, ListView, GridView, Expanded, Flexible,
    
    # UI控件
    Window, Button, Text, Tag, Badge, Loading, Divider, Avatar, Progress, Slider, Switch, Checkbox, Radio, TextField
)

# ==================== 主题系统 ====================
from .theme import theme, ThemeColors, ThemeSizes, ThemeConfig, toggle_dark_mode, get_current_theme

# ==================== 平台抽象层 ====================
from .platform import (
    PlatformWindowManager,
    PlatformRenderer,
    # 核心抽象接口
    IWindowManager,
    IRenderer, IGraphicsContext,
    # 数据类型
    Rect, Color, Font,
    # 事件类型
    MouseEvent, KeyEvent, WindowEvent,
)

# ==================== 公共API ====================
__all__ = [
    # 核心
    'Signal', 'Computed', 'effect', 'StateManager', 'ReactiveValue',
    
    # UI基础
    'Component', 'BoxConstraints',
    
    # 布局组件 (Flutter标准命名)
    'Column', 'Row', 'Stack', 'Wrap', 'Center', 'Padding', 'SizedBox', 'Align', 'Container', 'ListView', 'GridView', 'Expanded', 'Flexible',
    
    # UI控件
    'Window', 'Button', 'Text', 'Tag', 'Badge', 'Loading', 'Divider', 'Avatar', 'Progress', 'Slider', 'Switch', 'Checkbox', 'Radio', 'TextField',
    
    # 主题
    'theme', 'ThemeColors', 'ThemeSizes', 'ThemeConfig', 'toggle_dark_mode', 'get_current_theme',
    
    # 平台抽象（两大核心能力）
    'PlatformWindowManager',
    'PlatformRenderer',
    
    # 核心接口
    'IWindowManager',
    'IRenderer', 'IGraphicsContext',
    
    # 平台数据类型
    'Rect', 'Color', 'Font',
    'MouseEvent', 'KeyEvent', 'WindowEvent',
]
