"""
主题系统
管理UI样式和主题配置

架构说明：
- tokens.py: 设计令牌系统（Design Tokens）
  - ColorTokens: 颜色系统
  - TypographyTokens: 字体系统
  - SpacingTokens: 间距系统
  - BorderRadiusTokens: 圆角系统
  - ShadowTokens: 阴影系统
  - AnimationTokens: 动画系统
  - BreakpointTokens: 断点系统
  - ZIndexTokens: Z-Index系统
  - SizeTokens: 尺寸系统
  
- manager.py: 主题管理器
  - Theme: 主题类
  - ThemeManager: 主题管理器
  - 支持浅色/深色/自定义主题
  
- styles.py: 组件样式配置（基于设计令牌）
  - ButtonStyles, TextStyles, TagStyles等
  - 向后兼容旧的API
"""

from .tokens import (
    DesignTokens,
    ColorTokens,
    TypographyTokens,
    SpacingTokens,
    BorderRadiusTokens,
    ShadowTokens,
    AnimationTokens,
    BreakpointTokens,
    ZIndexTokens,
    SizeTokens,
)

from .manager import (
    Theme,
    ThemeManager,
    theme_manager,
    get_theme_manager,
    get_current_theme,
    get_color,
    set_theme,
    toggle_dark_mode,
)

from .styles import (
    theme, ThemeConfig,
    ThemeColors, ThemeSizes,
    ButtonStyles, TextStyles, TagStyles, BadgeStyles, LoadingStyles,
    AvatarStyles, DividerStyles, ProgressStyles, SliderStyles,
    SwitchStyles, CheckboxStyles, RadioStyles, TextFieldStyles,
)

__all__ = [
    # 设计令牌
    'DesignTokens',
    'ColorTokens',
    'TypographyTokens',
    'SpacingTokens',
    'BorderRadiusTokens',
    'ShadowTokens',
    'AnimationTokens',
    'BreakpointTokens',
    'ZIndexTokens',
    'SizeTokens',
    
    # 主题管理
    'Theme',
    'ThemeManager',
    'theme_manager',
    'get_theme_manager',
    'get_current_theme',
    'get_color',
    'set_theme',
    'toggle_dark_mode',
    
    # 组件样式（向后兼容）
    'theme', 'ThemeConfig',
    'ThemeColors', 'ThemeSizes',
    'ButtonStyles', 'TextStyles', 'TagStyles', 'BadgeStyles', 'LoadingStyles',
    'AvatarStyles', 'DividerStyles', 'ProgressStyles', 'SliderStyles',
    'SwitchStyles', 'CheckboxStyles', 'RadioStyles', 'TextFieldStyles',
]
