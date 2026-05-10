"""
反馈组件模块
提供用户交互反馈机制

包含：
- Message: 消息提示（自动消失）
- Spinner: 旋转加载指示器（可复用）
- SimpleLoading: 简单闪烁加载指示器（高性能）
- DotLoading: 点阵加载指示器（高性能）
- Modal: 模态遮罩（Dialog基础）
- Dialog: 对话框
"""

from .message import Message
from .loading import Spinner
from .simple_loading import SimpleLoading, DotLoading
from .modal import Modal
from .dialog import Dialog

__all__ = [
    'Message',
    'Spinner',
    'SimpleLoading',
    'DotLoading',
    'Modal',
    'Dialog',
]
