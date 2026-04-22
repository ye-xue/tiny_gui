"""
UI组件系统
包含所有用户界面组件

模块化结构：
- core.py: 核心基类和约束
- layouts/: 布局组件（Column, Row, Stack等）
- form.py: 表单组件（输入框等）
- display/: 展示组件（按钮、文本、标签等）
- window.py: 窗口组件
- control_flow.py: 控制流组件（ForEach, Conditional, SwitchCase）
"""

from .core import Component, BoxConstraints
from .layouts import Column, Row, Stack, Wrap, Center, Padding, SizedBox, Align, Container, ListView, GridView, Expanded, Flexible
from .form import Input, TextField, Checkbox, Radio, Slider, Switch  # 表单组件
from .display import Button, Text, Tag, Badge, Divider, Avatar, Progress
from .scrollbar import Scrollbar
from .window import Window
from .router_view import RouterView
from .control_flow import ForEach, Conditional, SwitchCase
from .feedback import Dialog, Message, Notification, Tooltip, Loading

__all__ = [
    # 核心
    'Component', 'BoxConstraints',
    
    # 布局组件 (Flutter标准命名)
    'Column', 'Row', 'Stack', 'Wrap', 'Center', 'Padding', 'SizedBox', 'Align', 'Container', 'ListView', 'GridView', 'Expanded', 'Flexible',
    
    # 表单组件
    'Input', 'TextField',  # TextField是Input的别名
    'Checkbox', 'Radio', 'Slider', 'Switch',
    
    # 展示组件
    'Button', 'Text', 'Tag', 'Badge', 'Loading', 'Divider', 'Avatar', 'Progress',
    
    # 控制流组件
    'ForEach', 'Conditional', 'SwitchCase',
    
    # 反馈组件
    'Dialog', 'Message', 'Notification', 'Tooltip', 'Loading',
    
    # 滚动条组件
    'Scrollbar',
    
    # 路由组件
    'RouterView',
    
    # 窗口组件
    'Window'
]
