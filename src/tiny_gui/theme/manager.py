"""
主题管理系统 - Theme Manager
管理命名主题的注册与切换（set_theme 按注册名切换）

参考 Ant Design 5.x 设计，Theme 持有所有属性（扁平），
从 seeds 自动生成。DesignTokens 完全移除。
"""

from typing import Any, Callable, Dict, List, Mapping, Optional

from ..core.graphics import set_default_font_family
from ..core.logger import logger
from .theme import SeedTokens, Theme, resolve_primary_font_family


def _apply_font_default(theme: Theme) -> None:
    """把活动主题的 font_family 解析为 Font 默认族（进程级）。"""
    set_default_font_family(resolve_primary_font_family(theme.font_family))


class ThemeManager:
    """主题管理器 - 管理多个主题并提供切换功能。"""

    def __init__(self):
        self._themes: Dict[str, Theme] = {}
        self._current_theme: Optional[Theme] = None
        self._listeners: List[Callable[[str], None]] = []
        self._component_validator: Optional[
            Callable[[Mapping[str, Mapping[str, Any]]], None]
        ] = None

    def set_component_validator(
        self, validator: Optional[Callable[[Mapping[str, Mapping[str, Any]]], None]]
    ) -> None:
        """注册组件级覆盖校验器（由 ui 层在导入时注册，避免 theme → ui 依赖）。"""
        self._component_validator = validator

    def register(self, theme: Theme):
        """注册主题（有组件覆盖时先校验，失败则不注册）。"""
        if theme.components and self._component_validator is not None:
            self._component_validator(theme.components)
        self._themes[theme.name] = theme
        if self._current_theme is None:
            self._current_theme = theme
            _apply_font_default(theme)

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
        _apply_font_default(self._current_theme)
        self._notify(name)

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
            color_bg_base="#000000",
            color_text_base="#FFFFFF",
        )
    )
)
