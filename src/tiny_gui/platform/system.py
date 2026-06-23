"""
系统服务抽象接口
定义平台无关的系统服务 API（托盘、通知、对话框等）

跨平台实现对照：
- Windows: Shell_NotifyIconW + 隐藏消息窗口 + MessageBox
- Linux:   StatusNotifierItem (D-Bus)
- macOS:   NSStatusItem
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable, List, Optional


class NotificationIcon(Enum):
    """通知图标类型"""
    NONE = auto()
    INFORMATION = auto()
    WARNING = auto()
    CRITICAL = auto()


class ActivationReason(Enum):
    """托盘图标激活原因（参考 Qt QSystemTrayIcon::ActivationReason）"""
    UNKNOWN = auto()
    DOUBLE_CLICK = auto()    # 双击
    TRIGGER = auto()         # 单击/选择
    CONTEXT = auto()         # 右键菜单
    MIDDLE_CLICK = auto()    # 中键点击


@dataclass
class TrayMenuItem:
    """托盘菜单项"""
    text: str = ""
    callback: Optional[Callable[[], None]] = None
    separator: bool = False
    enabled: bool = True
    checked: bool = False


class ISystem(ABC):
    """系统服务抽象接口

    提供系统级功能：托盘图标、通知、对话框等

    使用方式：
        system = PlatformSystem(
            tooltip="My App",
            icon_path="icon.ico",
            on_double_click=show_window,
            menu_items=[...]
        )
        system.show_tray()
    """

    @abstractmethod
    def show_tray(self):
        """显示托盘图标"""
        pass

    @abstractmethod
    def hide_tray(self):
        """隐藏托盘图标"""
        pass

    @abstractmethod
    def is_tray_visible(self) -> bool:
        """检查托盘图标是否可见"""
        pass

    @abstractmethod
    def set_tray_icon(self, icon, width: int = 0, height: int = 0):
        """设置托盘图标

        支持多种输入类型（内部自动判断）：
        - str: 图标文件路径（.ico 文件）
        - bytes: BGRA 格式像素数据（需指定 width/height）
        - 平台原生句柄: Windows HICON / Linux GdkPixbuf / macOS NSImage

        Args:
            icon: 图标来源（路径字符串 / BGRA 字节数据 / 平台句柄）
            width: 图标宽度（仅 bytes 类型需要，0表示自动检测）
            height: 图标高度（仅 bytes 类型需要，0表示自动检测）
        """
        pass

    @abstractmethod
    def set_tray_tooltip(self, tooltip: str):
        """设置托盘提示文本

        Args:
            tooltip: 提示文本
        """
        pass

    @abstractmethod
    def set_tray_menu(self, items: List[TrayMenuItem]):
        """设置托盘右键菜单项

        Args:
            items: 菜单项列表
        """
        pass

    @abstractmethod
    def show_notification(self, title: str, message: str,
                          icon: NotificationIcon = NotificationIcon.NONE,
                          timeout_ms: int = 10000):
        """显示气泡通知

        Args:
            title: 通知标题
            message: 通知内容
            icon: 通知图标类型
            timeout_ms: 显示时长（毫秒）
        """
        pass

    @abstractmethod
    def show_confirm(self, title: str, message: str,
                     icon: NotificationIcon = NotificationIcon.NONE) -> bool:
        """显示确认对话框

        Args:
            title: 对话框标题
            message: 对话框内容
            icon: 对话框图标类型

        Returns:
            True 表示用户确认，False 表示用户取消
        """
        pass

    @abstractmethod
    def is_tray_available(self) -> bool:
        """检查系统是否支持托盘图标

        Returns:
            True 表示系统支持托盘
        """
        pass

    @abstractmethod
    def cleanup(self):
        """清理资源（移除图标、销毁窗口等）"""
        pass
