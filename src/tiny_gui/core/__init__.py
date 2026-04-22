"""
GUI框架核心模块
包含响应式系统和路由系统
"""

from .reactive import ReactiveValue
from .router import Router, RouteConfig, RouteRecord
from .focus_manager import FocusManager, focus_manager

__all__ = [
    'ReactiveValue',
    'Router',
    'RouteConfig',
    'RouteRecord',
    'FocusManager',
    'focus_manager',
]
