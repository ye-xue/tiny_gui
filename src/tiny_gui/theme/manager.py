"""
主题管理系统 - Theme Manager
支持多主题切换、自定义主题和深色模式

参考 Ant Design 5.x 设计，Theme 持有所有属性（扁平），
从 seeds 自动生成。DesignTokens 完全移除。
"""

from typing import Callable, Dict, List, Optional

from ..core.logger import logger
from .theme import SeedTokens, Theme


class ThemeManager:
    """主题管理器 - 管理多个主题并提供切换功能。"""

    def __init__(self):
        self._themes: Dict[str, Theme] = {}
        self._current_theme: Optional[Theme] = None
        self._listeners: List[Callable[[str], None]] = []

    def register(self, theme: Theme):
        """注册主题。"""
        self._themes[theme.name] = theme
        if self._current_theme is None:
            self._current_theme = theme

    def set_theme(self, name: str):
        """切换主题。

        Raises:
            ValueError: 如果主题不存在
        """
        if name not in self._themes:
            raise ValueError(
                f"Theme '{name}' not registered. Available: {list(self._themes.keys())}"
            )
        self._current_theme = self._themes[name]
        self._notify(name)

    def toggle_dark_mode(self):
        """切换深色/浅色模式。"""
        if self._current_theme is not None and self._current_theme.is_dark:
            self.set_theme("light")
        else:
            self.set_theme("dark")

    @property
    def current_theme(self) -> Theme:
        """获取当前主题。"""
        assert self._current_theme is not None, "No theme registered"
        return self._current_theme

    def add_listener(self, fn: Callable[[str], None]):
        """添加主题变更监听器。"""
        self._listeners.append(fn)

    def remove_listener(self, fn: Callable[[str], None]):
        """移除主题变更监听器。"""
        if fn in self._listeners:
            self._listeners.remove(fn)

    def _notify(self, theme_name: str):
        """通知所有监听器。"""
        for fn in self._listeners:
            try:
                fn(theme_name)
            except Exception:
                logger.exception("Theme change listener error")


# === 全局主题管理器实例 ===
theme_manager = ThemeManager()
theme_manager.register(Theme(SeedTokens(name="light", is_dark=False)))
theme_manager.register(
    Theme(
        SeedTokens(
            name="dark",
            is_dark=True,
            color_bg_base="#141414",
            color_text_base="#FFFFFF",
        )
    )
)
