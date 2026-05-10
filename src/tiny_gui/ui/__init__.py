"""
UI组件系统
包含所有用户界面组件

模块化结构：
- core.py: 核心基类和约束
- layouts/: 布局组件（Column, Row, Stack等）
- form/: 表单组件（输入框、复选框、单选框、开关、滑块、下拉选择、日期选择器、评分、穿梭框等）
- display/: 展示组件（按钮、文本、进度条、选项卡、图片、标签、头像、卡片、表格、分页器、菜单等）
- feedback/: 反馈组件（消息提示、对话框、模态遮罩、文字提示、气泡卡片、抽屉、通知、警告等）
- window.py: 窗口组件
"""

from .core import Component, BoxConstraints
from .enums import (
    ComponentType, ComponentSize, DividerDirection,
    MessageType, MessagePosition, InputType,
    MainAxisAlignment, CrossAxisAlignment, MainAxisSize,
    StackFit, StackAlignment, WrapAlignment, FlexFit,
    ContainerAlignment, ScrollDirection, ScrollPhysics, ScrollbarMode,
    DialogType, CheckState, SelectSize, SliderStyle,
    DrawerDirection, StepsDirection, ImageFit,
    TooltipPosition, PopoverPosition,
    MenuMode, TriggerMode, TableColumnAlign, NotificationPosition, SortOrder,
)
from .layouts import (
    Column, Row, SizedBox, Container, ListView,
    Stack, Positioned, Flexible, Expanded, Wrap, Spacer, Center,
)
from .form import (
    Input, TextField, Checkbox, Radio, RadioGroup, Switch, Slider,
    Select, SelectOption, DatePicker, Rate, Transfer, TransferItem,
)
from .display import (
    Button, Text, Divider, Progress, Tabs, TabItem,
    Image, Tag, Badge, Avatar, Card, Collapse, CollapseItem,
    Table, TableColumn, Pagination, Breadcrumb, BreadcrumbItem,
    Steps, StepItem, Timeline, TimelineItem, Tree, TreeNode, Carousel,
    Menu, MenuItem,
)
from .scrollbar import Scrollbar
from .window import Window
from .router_view import RouterView
from .feedback import (
    Message, Spinner, Modal, Dialog,
    Tooltip, Popover, Drawer,
    Notification, NotificationItem, Alert,
)
from .control_flow import Show, Match, ForEach, Visible

__all__ = [
    # 核心
    'Component', 'BoxConstraints',

    # 布局组件
    'Column', 'Row', 'SizedBox', 'Container', 'ListView',
    'Stack', 'Positioned', 'Flexible', 'Expanded', 'Wrap', 'Spacer', 'Center',

    # UI 枚举
    'ComponentType', 'ComponentSize', 'DividerDirection',
    'MessageType', 'MessagePosition', 'InputType',
    'MainAxisAlignment', 'CrossAxisAlignment', 'MainAxisSize',
    'StackFit', 'StackAlignment', 'WrapAlignment', 'FlexFit',
    'ContainerAlignment', 'ScrollDirection', 'ScrollPhysics', 'ScrollbarMode',
    'DialogType', 'CheckState', 'SelectSize', 'SliderStyle',
    'DrawerDirection', 'StepsDirection', 'ImageFit',
    'TooltipPosition', 'PopoverPosition',
    'MenuMode', 'TriggerMode', 'TableColumnAlign', 'NotificationPosition', 'SortOrder',

    # 表单组件
    'Input', 'TextField',
    'Checkbox', 'Radio', 'RadioGroup', 'Switch', 'Slider',
    'Select', 'SelectOption', 'DatePicker', 'Rate',
    'Transfer', 'TransferItem',

    # 展示组件
    'Button', 'Text', 'Divider', 'Progress', 'Tabs', 'TabItem',
    'Image', 'Tag', 'Badge', 'Avatar', 'Card', 'Collapse', 'CollapseItem',
    'Table', 'TableColumn', 'Pagination', 'Breadcrumb', 'BreadcrumbItem',
    'Steps', 'StepItem', 'Timeline', 'TimelineItem', 'Tree', 'TreeNode', 'Carousel',
    'Menu', 'MenuItem',

    # 反馈组件
    'Message', 'Spinner', 'Modal', 'Dialog',
    'Tooltip', 'Popover', 'Drawer',
    'Notification', 'NotificationItem', 'Alert',

    # 滚动条组件
    'Scrollbar',

    # 路由组件
    'RouterView',

    # 控制流组件
    'Show', 'Match', 'ForEach', 'Visible',

    # 窗口组件
    'Window',
]
