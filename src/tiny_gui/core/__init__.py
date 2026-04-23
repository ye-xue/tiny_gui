"""
GUI框架核心模块
包含响应式系统、路由系统、焦点管理、Z轴管理和定时器管理
"""

from .reactive_enhanced import Signal, Computed, effect, StateManager
from .router import Router, RouteConfig, RouteRecord
from .focus_manager import FocusManager, focus_manager
from .zindex import ZIndexManager
from .timer_manager import TimerManager, timer_manager

__all__ = [
    # 响应式系统
    'Signal',         # 类型安全的响应式原语
    'Computed',       # 计算属性
    'effect',         # 副作用
    'StateManager',   # 状态管理器
    
    # 路由系统
    'Router',
    'RouteConfig',
    'RouteRecord',
    
    # 焦点管理
    'FocusManager',
    'focus_manager',
    
    # Z轴管理
    'ZIndexManager',
    
    # 定时器管理
    'TimerManager',
    'timer_manager',
]
