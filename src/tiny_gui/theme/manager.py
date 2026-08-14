"""
主题管理系统 - Theme Manager
支持多主题切换、自定义主题和深色模式

参考 Element Plus 的主题系统设计：
- 浅色主题（Light Theme）
- 深色主题（Dark Theme）
- 自定义主题（Custom Theme）
"""

from typing import Callable, Dict, List, Optional, Union

from ..core import Color
from ..core.logger import logger
from .tokens import ColorTokens


class Theme:
    """
    主题类 - 封装一个完整的主题配置

    每个主题包含一套完整的设计令牌值。
    colors 字典统一存储 Color 实例。
    """

    def __init__(self, name: str, is_dark: bool = False):
        self.name = name
        self.is_dark = is_dark

        # 颜色映射（Color 实例，可以被覆盖）
        self.colors: Dict[str, Color] = {}

        # 初始化默认颜色
        self._init_default_colors()

    def _init_default_colors(self):
        """初始化默认颜色（基于设计令牌）"""
        if self.is_dark:
            # 深色主题颜色（Color.from_hex 内部缓存，相同十六进制返回同一实例）
            self.colors = {
                "primary": Color.from_hex("#409EFF"),
                "success": Color.from_hex("#67C23A"),
                "warning": Color.from_hex("#E6A23C"),
                "danger": Color.from_hex("#F56C6C"),
                "info": Color.from_hex("#909399"),
                # 文本色（深色主题需要调整）
                "text_primary": Color.from_hex("#E5EAF3"),
                "text_regular": Color.from_hex("#CFD3DC"),
                "text_secondary": Color.from_hex("#A3A6AD"),
                "text_placeholder": Color.from_hex("#8D9095"),
                "text_disabled": Color.from_hex("#5D5D5D"),
                "text_placeholder_disabled": Color.from_hex("#4A4A4A"),
                # 背景色（深色主题）
                "bg_white": Color.from_hex("#141414"),
                "bg_page": Color.from_hex("#0A0A0A"),
                "bg_overlay": Color.from_hex("#1D1E1F"),
                "bg_disabled": Color.from_hex("#1D1E1F"),
                # 边框色（深色主题）
                "border_base": Color.from_hex("#4C4D4F"),
                "border_light": Color.from_hex("#414243"),
                "border_lighter": Color.from_hex("#363637"),
                "border_disabled": Color.from_hex("#414243"),
                # 遮罩色（深色主题）
                "mask_disabled": Color.from_hex("rgba(0, 0, 0, 0.5)"),
            }
        else:
            # 浅色主题颜色（使用设计令牌，已是 Color 实例）
            self.colors = {
                "primary": ColorTokens.BLUE_500,
                "success": ColorTokens.GREEN_500,
                "warning": ColorTokens.ORANGE_500,
                "danger": ColorTokens.RED_500,
                "info": ColorTokens.GRAY_500,
                # 文本色
                "text_primary": ColorTokens.TEXT_PRIMARY,
                "text_regular": ColorTokens.TEXT_REGULAR,
                "text_secondary": ColorTokens.TEXT_SECONDARY,
                "text_placeholder": ColorTokens.TEXT_PLACEHOLDER,
                "text_disabled": ColorTokens.TEXT_DISABLED,
                "text_placeholder_disabled": ColorTokens.TEXT_PLACEHOLDER_DISABLED,
                # 背景色
                "bg_white": ColorTokens.BG_WHITE,
                "bg_page": ColorTokens.BG_PAGE,
                "bg_overlay": ColorTokens.BG_OVERLAY,
                "bg_disabled": ColorTokens.BG_DISABLED,
                # 边框色
                "border_base": ColorTokens.BORDER_BASE,
                "border_light": ColorTokens.BORDER_LIGHT,
                "border_lighter": ColorTokens.BORDER_LIGHTER,
                "border_disabled": ColorTokens.BORDER_DISABLED,
                # 遮罩色
                "mask_disabled": ColorTokens.MASK_DISABLED,
            }

    def get_color(self, color_name: str) -> Color:
        """获取颜色值（Color 实例）"""
        return self.colors.get(color_name, ColorTokens.TEXT_PRIMARY)

    def set_color(self, color_name: str, color_value: Union[str, Color, tuple, list]):
        """设置颜色值（用于自定义主题）

        接受 Color / str / tuple，内部统一归一化为 Color 实例。
        """
        self.colors[color_name] = Color.from_hex(color_value)

    def to_dict(self) -> Dict[str, Color]:
        """导出主题为字典（Color 实例）"""
        return self.colors.copy()


class ThemeManager:
    """
    主题管理器 - 管理多个主题并提供切换功能

    使用示例：
        manager = ThemeManager()
        manager.set_theme('dark')
        primary_color = manager.get_color('primary')
    """

    def __init__(self):
        # 注册的主题
        self.themes: Dict[str, Theme] = {}

        # 当前主题
        self.current_theme: Optional[Theme] = None

        # ✅ 主题变更监听器列表
        self._theme_change_listeners: List[Callable[[str], None]] = []

        # 注册默认主题
        self._register_default_themes()

    def _register_default_themes(self):
        """注册默认主题"""
        # 浅色主题
        light_theme = Theme("light", is_dark=False)
        self.register_theme("light", light_theme)

        # 深色主题
        dark_theme = Theme("dark", is_dark=True)
        self.register_theme("dark", dark_theme)

        # 设置默认为浅色主题
        self.set_theme("light")

    def register_theme(self, name: str, theme: Theme):
        """
        注册主题

        Args:
            name: 主题名称
            theme: 主题对象
        """
        self.themes[name] = theme

    def set_theme(self, theme_name: str):
        """
        切换主题

        Args:
            theme_name: 主题名称

        Raises:
            ValueError: 如果主题不存在
        """
        if theme_name not in self.themes:
            raise ValueError(f"Theme '{theme_name}' not found. Available themes: {list(self.themes.keys())}")

        self.current_theme = self.themes[theme_name]

        # 触发主题变更事件（预留）
        self._on_theme_changed(theme_name)

    def get_theme(self, theme_name: str) -> Theme:
        """获取主题对象"""
        if theme_name not in self.themes:
            raise ValueError(f"Theme '{theme_name}' not found")
        return self.themes[theme_name]

    def get_current_theme(self) -> Theme:
        """获取当前主题"""
        if self.current_theme is None:
            raise RuntimeError("No theme is currently set")
        return self.current_theme

    def get_color(self, color_name: str) -> Color:
        """
        获取当前主题的颜色值

        Args:
            color_name: 颜色名称

        Returns:
            颜色值（Color 实例）
        """
        assert self.current_theme is not None, "No theme is currently set"
        return self.current_theme.get_color(color_name)

    def create_custom_theme(
        self,
        name: str,
        base_theme: str = "light",
        overrides: Optional[Dict[str, Union[str, Color, tuple, list]]] = None,
    ) -> Theme:
        """
        创建自定义主题

        Args:
            name: 新主题名称
            base_theme: 基础主题名称
            overrides: 覆盖的颜色配置

        Returns:
            新创建的主题对象
        """
        # 复制基础主题
        base = self.get_theme(base_theme)
        custom_theme = Theme(name, is_dark=base.is_dark)
        custom_theme.colors = base.to_dict()

        # 应用覆盖
        if overrides:
            for key, value in overrides.items():
                custom_theme.set_color(key, value)

        # 注册新主题
        self.register_theme(name, custom_theme)

        return custom_theme

    def _on_theme_changed(self, theme_name: str):
        """
        主题变更回调 - 通知所有监听器

        Args:
            theme_name: 新主题名称
        """
        logger.debug("[ThemeManager] Theme changed to: %s", theme_name)

        # ✅ 通知所有监听器
        for listener in self._theme_change_listeners:
            try:
                listener(theme_name)
            except Exception as e:
                logger.error("[ThemeManager] Error in theme change listener: %s", e)

    def toggle_dark_mode(self):
        """切换深色/浅色模式"""
        if self.current_theme is None:
            raise RuntimeError("No theme is currently set")
        if self.current_theme.is_dark:
            self.set_theme("light")
        else:
            self.set_theme("dark")

    def is_dark_mode(self) -> bool:
        """检查是否为深色模式"""
        if self.current_theme is None:
            raise RuntimeError("No theme is currently set")
        return self.current_theme.is_dark

    def list_themes(self) -> list:
        """列出所有已注册的主题"""
        return list(self.themes.keys())

    # ==================== 主题变更监听器 ====================

    def add_theme_change_listener(self, listener: Callable[[str], None]):
        """
        添加主题变更监听器

        Args:
            listener: 回调函数，接收主题名称作为参数
        """
        if listener not in self._theme_change_listeners:
            self._theme_change_listeners.append(listener)

    def remove_theme_change_listener(self, listener: Callable[[str], None]):
        """
        移除主题变更监听器

        Args:
            listener: 要移除的回调函数
        """
        if listener in self._theme_change_listeners:
            self._theme_change_listeners.remove(listener)


# ==================== 全局主题管理器实例 ====================

# 创建全局主题管理器
theme_manager = ThemeManager()


# 便捷函数
def get_theme_manager() -> ThemeManager:
    """获取全局主题管理器"""
    return theme_manager


def get_current_theme() -> Theme:
    """获取当前主题"""
    return theme_manager.get_current_theme()


def set_theme(theme_name: str):
    """切换主题"""
    theme_manager.set_theme(theme_name)


def toggle_dark_mode():
    """切换深色/浅色模式"""
    theme_manager.toggle_dark_mode()
