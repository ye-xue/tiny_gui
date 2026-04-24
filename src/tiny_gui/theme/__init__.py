"""
主题系统
管理UI样式和主题配置

架构说明：
- tokens.py: 设计令牌系统（Design Tokens）
  - DesignTokens: 统一的设计令牌访问接口
  - ColorAccessor: 颜色访问器（支持主题切换）
  - TypographyAccessor, SpacingAccessor等: 静态令牌访问器
  
- manager.py: 主题管理器
  - Theme: 主题类
  - ThemeManager: 主题管理器
  - 支持浅色/深色/自定义主题
"""

from .tokens import DesignTokens, ComponentType, ComponentSize

from .manager import (
    Theme,
    ThemeManager,
    theme_manager,
    get_theme_manager,
    get_current_theme,
    set_theme,
    toggle_dark_mode,
)

__all__ = [
    # 设计令牌（统一访问接口）
    'DesignTokens',
    
    # 组件类型枚举
    'ComponentType',
    
    # 组件尺寸枚举
    'ComponentSize',
    
    # 主题管理
    'Theme',
    'ThemeManager',
    'theme_manager',
    'get_theme_manager',
    'get_current_theme',
    'set_theme',
    'toggle_dark_mode',
]
