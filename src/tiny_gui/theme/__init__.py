"""
主题系统

基于 Ant Design 5.x 设计，Theme 持有所有属性（扁平），
从 SeedTokens 自动生成。DesignTokens 完全移除。

架构：
    SeedTokens (dataclass，用户配置入口)
        │
        ▼  generate_palette() + generate_neutral_palette()
        │
    Theme (扁平属性，~80+ token，从 seeds 自动生成)
        │
        ▼  theme_manager.current_theme
        │
    Components (直接读 theme.xxx)
"""

from .manager import ThemeManager, theme_manager
from .palette import alpha, generate_neutral_palette, generate_palette, mix
from .theme import SeedTokens, Theme

__all__ = [
    "Theme",
    "SeedTokens",
    "ThemeManager",
    "theme_manager",
    "generate_palette",
    "generate_neutral_palette",
    "alpha",
    "mix",
]
