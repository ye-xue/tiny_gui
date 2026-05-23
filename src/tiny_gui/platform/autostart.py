"""
开机自启动抽象接口
定义平台无关的自启动 API

跨平台实现对照：
- Windows: 注册表 HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run
- Linux:   ~/.config/autostart/*.desktop (XDG Autostart 规范)
- macOS:   ~/Library/LaunchAgents/*.plist (LaunchAgent)
"""

from abc import ABC, abstractmethod


class IAutoStart(ABC):
    """开机自启动抽象接口

    使用方式：
        autostart = PlatformAutoStart()
        autostart.enable("MyApp", "/path/to/app.exe", "--minimized")
        autostart.is_enabled("MyApp")  # True
        autostart.disable("MyApp")
    """

    @abstractmethod
    def enable(self, name: str, exec_path: str, args: str = "") -> bool:
        """启用开机自启动

        Args:
            name: 应用名称（用作注册表键名/文件名，需唯一）
            exec_path: 可执行文件路径
            args: 启动参数（如 "--minimized"）

        Returns:
            是否成功
        """
        pass

    @abstractmethod
    def disable(self, name: str) -> bool:
        """禁用开机自启动

        Args:
            name: 应用名称

        Returns:
            是否成功
        """
        pass

    @abstractmethod
    def is_enabled(self, name: str) -> bool:
        """检查是否已启用开机自启动

        Args:
            name: 应用名称

        Returns:
            是否已启用
        """
        pass

    @abstractmethod
    def get_exec_path(self, name: str) -> str:
        """获取已注册的执行路径

        Args:
            name: 应用名称

        Returns:
            执行路径，未注册时返回空字符串
        """
        pass
