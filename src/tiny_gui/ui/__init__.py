"""
UI组件系统
包含所有用户界面组件

模块化结构：
- core.py: 核心基类和约束
- layouts/: 布局组件（Column, Row, Stack, Scrollbar等）
- form/: 表单组件（输入框、复选框、单选框、开关、滑块、下拉选择、日期选择器、评分、穿梭框等）
- display/: 展示组件（按钮、文本、进度条、图片、标签、头像、卡片、表格等）
- navigation/: 导航组件（菜单、面包屑、选项卡、步骤条、分页器等）
- feedback/: 反馈组件（消息提示、对话框、模态遮罩、文字提示、气泡卡片、抽屉、通知、警告等）
- control_flow/: 控制流组件（Show, Match, ForEach, Visible）
- chart/: 图表组件（折线图、柱状图、饼图）
- window.py: 窗口组件
"""

from .core import Component, BoxConstraints, Key
from .enums import (
    ComponentType, ComponentSize, DividerDirection,
    MessageType, MessagePosition, InputType,
    MainAxisAlignment, CrossAxisAlignment, MainAxisSize,
    StackFit, StackAlignment, WrapAlignment, WrapCrossAlignment, RunAlignment, WrapDirection, FlexFit,
    ContainerAlignment, ScrollDirection, ScrollPhysics, ScrollbarMode,
    DialogType, CheckState, SliderStyle,
    DrawerDirection, StepsDirection, ImageFit,
    TooltipPosition, PopoverPosition,
    MenuMode, TriggerMode, TableColumnAlign, TableCellType, TableWidthMode, TableColumnWidthMode, TableSelectMode,
    NotificationPosition, SortOrder,
)
from .layouts import (
    Column, Row, SizedBox, Container, ListView, ScrollController,
    Stack, Positioned, Flexible, Expanded, Wrap, Spacer, Center,
    Scrollbar, Padding, GridView, Align, Alignment, LinearGradient, RadialGradient,
)
from .form import (
    Input, TextField, Checkbox, Radio, RadioGroup, Switch, Slider,
    Select, SelectOption, DatePicker, Rate, Transfer, TransferItem,
)
from .display import (
    Button, Text, Divider, Progress,
    Image, Tag, Badge, Avatar, Card, Collapse, CollapseItem,
    TableColumn,
    Timeline, TimelineItem, Tree, TreeNode, Carousel,
    Icon, Svg,
    FadeTransition, ScaleTransition, SlideTransition,
    AnimatedBuilder,
    Opacity, Transform, ClipRect,
    AnimatedOpacity, AnimatedPositioned, AnimatedScale, AnimatedContainer,
    VirtualTable,
)
from .navigation import (
    Menu, MenuItem, Breadcrumb, BreadcrumbItem,
    Tabs, TabItem, Steps, StepItem, Pagination,
)
from .window import Window
from .router_view import RouterView
from .feedback import (
    Message, Spinner, Loading, SimpleLoading, DotLoading, Modal, Dialog,
    Tooltip, Popover, Drawer,
    Notification, NotificationItem, Alert,
    Console, ConsoleLine,
    Fullscreen,
)
from .control_flow import Show, Match, ForEach, Visible, Disabled
from .chart import Chart, ChartType, CHART_LINE, CHART_BAR, CHART_PIE, CHART_DOUGHNUT, CHART_RADAR, CHART_POLAR_AREA, CHART_SCATTER, CHART_BUBBLE
from .shortcuts import Shortcut, Shortcuts, Actions
from .media_query import MediaQuery, MediaQueryData, LayoutBuilder

__all__ = [
    # 核心
    'Component', 'BoxConstraints',

    # 布局组件
    'Column', 'Row', 'SizedBox', 'Container', 'ListView', 'ScrollController',
    'Stack', 'Positioned', 'Flexible', 'Expanded', 'Wrap', 'Spacer', 'Center',
    'Scrollbar', 'Padding', 'GridView', 'Align', 'Alignment', 'LinearGradient', 'RadialGradient',

    # UI 枚举
    'ComponentType', 'ComponentSize', 'DividerDirection',
    'MessageType', 'MessagePosition', 'InputType',
    'MainAxisAlignment', 'CrossAxisAlignment', 'MainAxisSize',
    'StackFit', 'StackAlignment', 'WrapAlignment', 'WrapCrossAlignment', 'RunAlignment', 'WrapDirection', 'FlexFit',
    'ContainerAlignment', 'ScrollDirection', 'ScrollPhysics', 'ScrollbarMode',
    'DialogType', 'CheckState', 'SliderStyle',
    'DrawerDirection', 'StepsDirection', 'ImageFit',
    'TooltipPosition', 'PopoverPosition',
    'MenuMode', 'TriggerMode', 'TableColumnAlign', 'TableCellType', 'TableWidthMode', 'TableColumnWidthMode', 'TableSelectMode',
    'NotificationPosition', 'SortOrder',

    # 表单组件
    'Input', 'TextField',
    'Checkbox', 'Radio', 'RadioGroup', 'Switch', 'Slider',
    'Select', 'SelectOption', 'DatePicker', 'Rate',
    'Transfer', 'TransferItem',

    # 展示组件
    'Button', 'Text', 'Divider', 'Progress',
    'Image', 'Tag', 'Badge', 'Avatar', 'Card', 'Collapse', 'CollapseItem',
    'Table', 'TableColumn',
    'Timeline', 'TimelineItem', 'Tree', 'TreeNode', 'Carousel',
    'Icon', 'Svg',
    'FadeTransition', 'ScaleTransition', 'SlideTransition',
    'AnimatedBuilder',
    'Opacity', 'Transform', 'ClipRect',
    'AnimatedOpacity', 'AnimatedPositioned', 'AnimatedScale', 'AnimatedContainer',
    'VirtualTable',

    # 导航组件
    'Menu', 'MenuItem', 'Breadcrumb', 'BreadcrumbItem',
    'Tabs', 'TabItem', 'Steps', 'StepItem', 'Pagination',

    # 反馈组件
    'Message', 'Spinner', 'Loading', 'SimpleLoading', 'DotLoading', 'Modal', 'Dialog',
    'Tooltip', 'Popover', 'Drawer',
    'Notification', 'NotificationItem', 'Alert',
    'Console', 'ConsoleLine',
    'Fullscreen',

    # 路由组件
    'RouterView',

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

    # 窗口组件
    'Window',
]
