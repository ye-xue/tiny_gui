"""
反馈组件模块
提供用户交互反馈机制

包含：
- Message: 消息提示（自动消失）
- Spinner: 旋转加载指示器（可复用）
- Loading: 加载包装组件（Spinner便捷别名，支持child+loading）
- SimpleLoading: 简单闪烁加载指示器（高性能）
- DotLoading: 点阵加载指示器（高性能）
- Modal: 模态遮罩（Dialog基础）
- Dialog: 对话框
- Tooltip: 文字提示
- Popover: 气泡卡片
- Drawer: 抽屉面板
- Notification: 通知提醒框
- Alert: 警告横幅
- Fullscreen: 全屏显示组件
"""

from .message import Message
from .loading import Spinner, Loading
from .simple_loading import SimpleLoading, DotLoading
from .modal import Modal
from .dialog import Dialog
from .tooltip import Tooltip
from .popover import Popover
from .drawer import Drawer
from .notification import Notification, NotificationItem
from .alert import Alert
from .console import Console, ConsoleLine
from .fullscreen import Fullscreen

__all__ = [
    'Message',
    'Spinner',
    'Loading',
    'SimpleLoading',
    'DotLoading',
    'Modal',
    'Dialog',
    'Tooltip',
    'Popover',
    'Drawer',
    'Notification',
    'NotificationItem',
    'Alert',
    'Console',
    'ConsoleLine',
    'Fullscreen',
]
