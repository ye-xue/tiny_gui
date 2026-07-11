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
│   └── control_flow/ - 控制流 (Show, Match, ForEach)
├── theme/         - 主题系统
└── platform/      - 平台抽象层

不使用第三方库，直接调用Windows API
支持响应式更新、自动布局、Flutter风格布局
"""

# 顶层公开 API 通过聚合各子模块的 __all__ 自动生成。
# 新增组件时只需在对应子模块的 __init__.py 中导出，顶层无需修改。
from .core import *
from .platform import *
from .theme import *
from .ui import *

from .core import __all__ as _core_all
from .platform import __all__ as _platform_all
from .theme import __all__ as _theme_all
from .ui import __all__ as _ui_all

__all__ = sorted(
    set(_core_all) | set(_platform_all) | set(_theme_all) | set(_ui_all)
)
