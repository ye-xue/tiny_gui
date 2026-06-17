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

from .core import create_signal, create_computed, create_effect, signal, computed, effect, batch, untrack, is_reactive, get_reactive_type, bind
from .core import TaskPriority, PriorityTask, EventLoop, event_loop
from .core import run_in_background, BackgroundTask
from .core import Router, RouteConfig, RouteRecord
from .core import timer_manager

from .ui import (
    Component, BoxConstraints, Key,

    Column, Row, SizedBox, Container, ListView, ScrollController,
    Stack, Positioned, Flexible, Expanded, Wrap, Spacer, Center,
    Scrollbar, Padding, GridView, Align, Alignment,
    LinearGradient, RadialGradient,

    Input, TextField, Checkbox, Radio, RadioGroup, Switch, Slider,
    Select, SelectOption, DatePicker, Rate, Transfer, TransferItem,

    Button, Text, Divider, Progress,
    Image, Tag, Badge, Avatar, Card, Collapse, CollapseItem,
    TableColumn, VirtualTable,
    Timeline, TimelineItem, Tree, TreeNode, Carousel,
    Icon, Svg,
    FadeTransition, ScaleTransition, SlideTransition,
    AnimatedBuilder,
    Opacity, Transform, ClipRect,
    AnimatedOpacity, AnimatedPositioned, AnimatedScale, AnimatedContainer,

    Menu, MenuItem, Breadcrumb, BreadcrumbItem,
    Tabs, TabItem, Steps, StepItem, Pagination,

    Message, Spinner, Loading, SimpleLoading, DotLoading, Modal, Dialog,
    Tooltip, Popover, Drawer,
    Notification, NotificationItem, Alert,
    Console, ConsoleLine,
    Fullscreen,

    Show, Match, ForEach, Visible, Disabled,

    Chart, ChartType,
    CHART_LINE, CHART_BAR, CHART_PIE, CHART_DOUGHNUT,
    CHART_RADAR, CHART_POLAR_AREA, CHART_SCATTER, CHART_BUBBLE,

    Shortcut, Shortcuts, Actions,

    MediaQuery, MediaQueryData, LayoutBuilder,

    RouterView,
    Window,

    ComponentType, ComponentSize, DividerDirection,
    MessageType, MessagePosition, InputType,
    MainAxisAlignment, CrossAxisAlignment, MainAxisSize,
    StackFit, StackAlignment, WrapAlignment, WrapCrossAlignment, RunAlignment, WrapDirection, FlexFit,
    ContainerAlignment, ScrollDirection, ScrollPhysics, ScrollbarMode,
    DialogType, CheckState, SliderStyle,
    DrawerDirection, StepsDirection, ImageFit,
    TooltipPosition, PopoverPosition,
    MenuMode, TriggerMode, TableColumnAlign, TableCellType, TableWidthMode, TableSelectMode, NotificationPosition, SortOrder,
)

from .theme import DesignTokens, toggle_dark_mode, get_current_theme

from .platform import (
    PlatformWindowManager,
    PlatformRenderer,
    IWindowManager,
    IRenderer, IGraphicsContext,
    Rect, Color, Font, DEFAULT_FALLBACK_FAMILIES,
    MouseEvent, KeyEvent, WindowEvent,
    set_renderer_backend,
    get_renderer_backend,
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

    # 后台任务
    'run_in_background', 'BackgroundTask',

    # 定时器管理
    'timer_manager',

    # 路由系统
    'Router', 'RouteConfig', 'RouteRecord',

    # UI基础
    'Component', 'BoxConstraints', 'Key',

    # 布局组件
    'Column', 'Row', 'SizedBox', 'Container', 'ListView', 'ScrollController',
    'Stack', 'Positioned', 'Flexible', 'Expanded', 'Wrap', 'Spacer', 'Center',
    'Scrollbar', 'Padding', 'GridView', 'Align', 'Alignment',
    'LinearGradient', 'RadialGradient',

    # 表单组件
    'Input', 'TextField',
    'Checkbox', 'Radio', 'RadioGroup', 'Switch', 'Slider',
    'Select', 'SelectOption', 'DatePicker', 'Rate',
    'Transfer', 'TransferItem',

    # 展示组件
    'Button', 'Text', 'Divider', 'Progress',
    'Image', 'Tag', 'Badge', 'Avatar', 'Card', 'Collapse', 'CollapseItem',
    'TableColumn', 'VirtualTable',
    'Timeline', 'TimelineItem', 'Tree', 'TreeNode', 'Carousel',
    'Icon', 'Svg',
    'FadeTransition', 'ScaleTransition', 'SlideTransition',
    'AnimatedBuilder',
    'Opacity', 'Transform', 'ClipRect',
    'AnimatedOpacity', 'AnimatedPositioned', 'AnimatedScale', 'AnimatedContainer',

    # 导航组件
    'Menu', 'MenuItem', 'Breadcrumb', 'BreadcrumbItem',
    'Tabs', 'TabItem', 'Steps', 'StepItem', 'Pagination',

    # 反馈组件
    'Message', 'Spinner', 'Loading', 'SimpleLoading', 'DotLoading', 'Modal', 'Dialog',
    'Tooltip', 'Popover', 'Drawer',
    'Notification', 'NotificationItem', 'Alert',
    'Console', 'ConsoleLine',
    'Fullscreen',

    # 控制流组件
    'Show', 'Match', 'ForEach', 'Visible', 'Disabled',

    # 图表组件
    'Chart', 'ChartType',
    'CHART_LINE', 'CHART_BAR', 'CHART_PIE', 'CHART_DOUGHNUT',
    'CHART_RADAR', 'CHART_POLAR_AREA', 'CHART_SCATTER', 'CHART_BUBBLE',

    # 快捷键系统
    'Shortcut', 'Shortcuts', 'Actions',

    # 媒体查询
    'MediaQuery', 'MediaQueryData', 'LayoutBuilder',

    # 路由组件
    'RouterView',

    # 窗口组件
    'Window',

    # UI 枚举
    'ComponentType', 'ComponentSize', 'DividerDirection',
    'MessageType', 'MessagePosition', 'InputType',
    'MainAxisAlignment', 'CrossAxisAlignment', 'MainAxisSize',
    'StackFit', 'StackAlignment', 'WrapAlignment', 'WrapCrossAlignment', 'RunAlignment', 'WrapDirection', 'FlexFit',
    'ContainerAlignment', 'ScrollDirection', 'ScrollPhysics', 'ScrollbarMode',
    'DialogType', 'CheckState', 'SliderStyle',
    'DrawerDirection', 'StepsDirection', 'ImageFit',
    'TooltipPosition', 'PopoverPosition',
    'MenuMode', 'TriggerMode', 'TableColumnAlign', 'TableCellType', 'TableWidthMode', 'TableSelectMode', 'NotificationPosition', 'SortOrder',

    # 主题
    'DesignTokens', 'toggle_dark_mode', 'get_current_theme',

    # 平台抽象
    'PlatformWindowManager', 'PlatformRenderer',
    'IWindowManager', 'IRenderer', 'IGraphicsContext',
    'Rect', 'Color', 'Font', 'DEFAULT_FALLBACK_FAMILIES',
    'MouseEvent', 'KeyEvent', 'WindowEvent',

    # 渲染后端控制
    'set_renderer_backend', 'get_renderer_backend',
]
