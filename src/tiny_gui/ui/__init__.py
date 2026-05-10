"""
UI组件系统
包含所有用户界面组件

模块化结构：
- core.py: 核心基类和约束
- layouts/: 布局组件（Column, Row, Stack等）
- form.py: 表单组件（输入框等）
- display/: 展示组件（按钮、文本、标签等）
- window.py: 窗口组件
"""

from .core import Component, BoxConstraints
from .enums import (
    ComponentType, ComponentSize, DividerDirection,
    MessageType, MessagePosition, InputType,
    MainAxisAlignment, CrossAxisAlignment, MainAxisSize,
    StackFit, StackAlignment, WrapAlignment, FlexFit,
    ContainerAlignment, ScrollDirection, ScrollPhysics, ScrollbarMode,
)
from .layouts import (
    Column, Row, SizedBox, Container, ListView,
    Stack, Positioned, Flexible, Expanded, Wrap, Spacer, Center,
)
from .form import Input, TextField
from .display import Button, Text, Divider
from .scrollbar import Scrollbar
from .window import Window
from .router_view import RouterView
from .feedback import Message, Spinner
from .control_flow import Show, Switch, ForEach, Visible

__all__ = [
    # 核心
    'Component', 'BoxConstraints',

    # 布局组件 (Flutter标准命名)
    'Column', 'Row', 'SizedBox', 'Container', 'ListView',
    'Stack', 'Positioned', 'Flexible', 'Expanded', 'Wrap', 'Spacer', 'Center',

    # UI 枚举
    'ComponentType', 'ComponentSize', 'DividerDirection',
    'MessageType', 'MessagePosition', 'InputType',
    'MainAxisAlignment', 'CrossAxisAlignment', 'MainAxisSize',
    'StackFit', 'StackAlignment', 'WrapAlignment', 'FlexFit',
    'ContainerAlignment', 'ScrollDirection', 'ScrollPhysics', 'ScrollbarMode',

    # 表单组件
    'Input', 'TextField',

    # 展示组件
    'Button', 'Text', 'Divider',

    # 反馈组件
    'Message', 'Spinner',

    # 滚动条组件
    'Scrollbar',

    # 路由组件
    'RouterView',

    # 控制流组件
    'Show', 'Switch', 'ForEach', 'Visible',

    # 窗口组件
    'Window',
]
