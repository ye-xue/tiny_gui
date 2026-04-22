"""
GUI框架核心模块
包含响应式系统和路由系统
"""

from .reactive import ReactiveValue
from .router import Router, RouteConfig, RouteRecord

__all__ = [
    'ReactiveValue',
    'Router',
    'RouteConfig',
    'RouteRecord',
]
