"""
自定义GUI框架 - 基于ctypes的Windows原生GUI

架构说明:
├── core/          - 核心功能（响应式、事件循环、路由等）
├── ui/            - UI组件系统
│   ├── core.py    - Component基类 + BoxConstraints
│   ├── enums.py   - 枚举定义
│   ├── layouts/   - 布局组件 (Column, Row, Stack, ListView等)
│   ├── form/      - 表单组件 (Input, Checkbox, Select等)
│   ├── display/   - 展示组件 (Button, Text, Table等)
│   ├── feedback/  - 反馈组件 (Dialog, Message, Tooltip等)
│   ├── navigation/- 导航组件 (Menu, Tabs, Breadcrumb等)
│   └── control_flow/ - 控制流 (Show, Switch, Match, For)
├── theme/         - 主题系统
└── platform/      - 平台抽象层

不使用第三方库，直接调用Windows API
支持响应式更新、自动布局、Flutter风格布局

导入约定:
- 顶层 tiny_gui 只导出精选 API（响应式/后台任务/路由 + 常用组件）
- 完整组件与枚举: from tiny_gui.ui import ...
- 主题令牌: from tiny_gui.theme import ...
- 功能/内部 API: from tiny_gui.core import ...
"""

from .backends import BackendSpec, get_registered_backends, register_backend
from .core import (
    BackgroundTask,
    Color,
    Router,
    TaskPriority,
    create_context,
    create_effect,
    create_memo,
    create_selector,
    create_signal,
    on,
    run_in_background,
    use_context,
)
from .theme import SeedTokens, Theme, theme_manager
from .ui import (
    Button,
    Center,
    Checkbox,
    Column,
    Component,
    Container,
    Dialog,
    Expanded,
    For,
    Input,
    ListView,
    Message,
    Padding,
    RouterView,
    Row,
    Show,
    SizedBox,
    Stack,
    Text,
    Window,
)

__all__ = [
    # 响应式系统
    "create_signal",
    "create_memo",
    "create_effect",
    "create_selector",
    "create_context",
    "use_context",
    "on",
    # 后台任务
    "run_in_background",
    "BackgroundTask",
    "TaskPriority",
    # 路由系统
    "Router",
    # 主题系统
    "theme_manager",
    "Theme",
    "SeedTokens",
    # 图形基础类型
    "Color",
    # 平台后端注册（插件/自定义后端）
    "BackendSpec",
    "register_backend",
    "get_registered_backends",
    # 核心组件
    "Window",
    "Component",
    # 布局组件
    "Column",
    "Row",
    "Container",
    "Stack",
    "Center",
    "Padding",
    "SizedBox",
    "Expanded",
    "ListView",
    # 展示组件
    "Text",
    "Button",
    # 表单组件
    "Input",
    "Checkbox",
    # 反馈组件
    "Dialog",
    "Message",
    # 控制流组件
    "Show",
    "For",
    # 路由视图
    "RouterView",
]
