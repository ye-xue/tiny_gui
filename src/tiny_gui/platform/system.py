"""
系统服务抽象接口
定义平台无关的系统服务统一 API（托盘、通知、对话框、剪贴板、自启动等）

采用组合门面模式：ISystem 作为统一入口，内部聚合多个职责清晰的子模块：
- ISystemTray：托盘图标 + 气泡通知（通知依赖托盘的隐藏消息窗口，故合并）
- IClipboard：剪贴板读写
- ISystemDialogs：文件对话框 + 确认对话框（模态对话框）
- IAutostart：开机自启动

跨平台实现对照：
- Windows: Shell_NotifyIconW + 隐藏消息窗口 + MessageBox + 注册表 Run 键
- Linux:   StatusNotifierItem (D-Bus) + ~/.config/autostart/*.desktop
- macOS:   NSStatusItem + ~/Library/LaunchAgents/*.plist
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
    DOUBLE_CLICK = auto()  # 双击
    TRIGGER = auto()  # 单击/选择
    CONTEXT = auto()  # 右键菜单
    MIDDLE_CLICK = auto()  # 中键点击


@dataclass
class TrayMenuItem:
    """托盘菜单项"""

    text: str = ""
    callback: Optional[Callable[[], None]] = None
    separator: bool = False
    enabled: bool = True
    checked: bool = False


# ==================== 子模块抽象接口 ====================


class ISystemTray(ABC):
    """托盘子系统抽象接口

    聚合托盘图标管理与气泡通知（气泡通知复用托盘的隐藏消息窗口与 NOTIFYICONDATAW 结构）。
    托盘是有状态的可视化资源，需显式 show()/hide() 控制生命周期。

    典型用法：构造无参 → 调用 init(...) 一次性配置 → 调用 show() 显示。
    也可通过各 setter 在 show() 前后增量修改单项配置。
    """

    @abstractmethod
    def init(
        self,
        tooltip: str = "",
        icon=None,
        icon_width: int = 0,
        icon_height: int = 0,
        on_double_click: Optional[Callable[[], None]] = None,
        on_activate: Optional[Callable[[ActivationReason], None]] = None,
        menu_items: Optional[List[TrayMenuItem]] = None,
    ):
        """一次性配置托盘参数（应在 show() 之前调用）

        等价于依次调用 set_tooltip / set_icon / set_double_click_callback /
        set_activate_callback / set_menu，便于绑定方一次完成配置。

        Args:
            tooltip: 提示文本
            icon: 图标（str=路径 / bytes=BGRA / int=HICON）
            icon_width: 图标宽度（仅 bytes 类型需要）
            icon_height: 图标高度（仅 bytes 类型需要）
            on_double_click: 双击回调
            on_activate: 激活回调（参数为激活原因）
            menu_items: 右键菜单项列表
        """
        pass

    @abstractmethod
    def show(self):
        """显示托盘图标"""
        pass

    @abstractmethod
    def hide(self):
        """隐藏托盘图标"""
        pass

    @abstractmethod
    def is_visible(self) -> bool:
        """托盘图标是否已显示"""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """当前平台/环境是否支持托盘"""
        pass

    @abstractmethod
    def set_icon(self, icon, width: int = 0, height: int = 0):
        """设置托盘图标

        Args:
            icon: str=文件路径 / bytes=BGRA像素数据 / int=HICON句柄
            width: 图标宽度（仅 bytes 类型需要）
            height: 图标高度（仅 bytes 类型需要）
        """
        pass

    @abstractmethod
    def set_tooltip(self, tooltip: str):
        """设置托盘提示文本"""
        pass

    @abstractmethod
    def set_menu(self, items: List[TrayMenuItem]):
        """设置右键菜单项"""
        pass

    @abstractmethod
    def set_double_click_callback(self, callback: Optional[Callable[[], None]]):
        """设置双击回调"""
        pass

    @abstractmethod
    def set_activate_callback(self, callback: Optional[Callable[[ActivationReason], None]]):
        """设置激活回调（参数为激活原因）"""
        pass

    @abstractmethod
    def show_notification(
        self, title: str, message: str, icon: NotificationIcon = NotificationIcon.NONE, timeout_ms: int = 10000
    ):
        """显示气泡通知（依赖托盘窗口）"""
        pass

    @abstractmethod
    def cleanup(self):
        """清理托盘资源（销毁图标、菜单、隐藏窗口）"""
        pass


class IClipboard(ABC):
    """剪贴板抽象接口（无状态）"""

    @abstractmethod
    def set_text(self, text: str) -> bool:
        """复制文本到剪贴板，返回是否成功"""
        pass

    @abstractmethod
    def get_text(self) -> str:
        """从剪贴板获取文本，失败返回空字符串"""
        pass


class ISystemDialogs(ABC):
    """系统对话框抽象接口（文件对话框 + 确认对话框，均为模态）"""

    @abstractmethod
    def set_owner_window(self, window_handle):
        """设置宿主窗口句柄（作为模态对话框的父窗口）"""
        pass

    @abstractmethod
    def show_confirm(self, title: str, message: str, icon: NotificationIcon = NotificationIcon.NONE) -> bool:
        """显示确认对话框，返回用户是否确认"""
        pass

    @abstractmethod
    def open_file(
        self, title: str = "打开文件", filters: list = None, initial_dir: str = "", multi_select: bool = False
    ):
        """打开文件选择对话框

        Returns:
            单选返回路径 str，多选返回 List[str]，取消返回 None
        """
        pass

    @abstractmethod
    def save_file(
        self,
        title: str = "保存文件",
        filters: list = None,
        initial_dir: str = "",
        default_extension: str = "",
        default_filename: str = "",
    ) -> Optional[str]:
        """打开保存文件对话框，取消返回 None"""
        pass

    @abstractmethod
    def open_folder(self, title: str = "选择文件夹", initial_dir: str = "") -> Optional[str]:
        """打开文件夹选择对话框，取消返回 None"""
        pass


class IAutostart(ABC):
    """开机自启动抽象接口"""

    @abstractmethod
    def enable(self, name: str, exec_path: str, args: str = "") -> bool:
        """启用自启动"""
        pass

    @abstractmethod
    def disable(self, name: str) -> bool:
        """禁用自启动"""
        pass

    @abstractmethod
    def is_enabled(self, name: str) -> bool:
        """是否已启用自启动"""
        pass

    @abstractmethod
    def get_exec_path(self, name: str) -> str:
        """获取已注册的执行路径，未注册返回空字符串"""
        pass


# ==================== 系统服务门面 ====================


class ISystem(ABC):
    """系统服务门面（组合多个子模块）

    作为系统服务的统一入口，通过子模块属性访问各职责功能：
        system = get_system()
        system.tray.show()                  # 托盘
        system.tray.show_notification(...)  # 气泡通知
        system.clipboard.set_text(...)      # 剪贴板
        system.dialogs.open_file(...)       # 文件对话框
        system.dialogs.show_confirm(...)    # 确认对话框
        system.autostart.enable(...)        # 自启动

    一个程序通常只需一个实例，推荐使用 platform.get_system() 获取全局单例。
    托盘为按需配置的可视化资源：调用方在需要时通过 ISystemTray.init(...) 一次性
    配置参数（或通过各 setter 增量修改），再调用 show() 显示。
    """

    @property
    @abstractmethod
    def tray(self) -> ISystemTray:
        """托盘子系统（含气泡通知）"""
        pass

    @property
    @abstractmethod
    def clipboard(self) -> IClipboard:
        """剪贴板"""
        pass

    @property
    @abstractmethod
    def dialogs(self) -> ISystemDialogs:
        """系统对话框（文件对话框 + 确认对话框）"""
        pass

    @property
    @abstractmethod
    def autostart(self) -> IAutostart:
        """开机自启动"""
        pass

    @abstractmethod
    def cleanup(self):
        """清理所有子模块资源（程序退出时由 shutdown_system() 调用）"""
        pass
