"""
GUI框架核心模块
包含响应式系统、路由系统、焦点管理、Z轴管理和定时器管理
"""

from .reactive import ReactiveValue
from .router import Router, RouteConfig, RouteRecord
from .focus_manager import FocusManager, focus_manager
from .zindex import ZIndexManager
from .timer_manager import TimerManager, timer_manager

__all__ = [
    'ReactiveValue',
    'Router',
    'RouteConfig',
    'RouteRecord',
    'FocusManager',
    'focus_manager',
    'ZIndexManager',
    'TimerManager',
    'timer_manager',
]
