"""
Windows 开机自启动实现
使用注册表 HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run

跨平台对照：
- Windows: 注册表 Run 键
- Linux:   ~/.config/autostart/*.desktop
- macOS:   ~/Library/LaunchAgents/*.plist
"""

import logging
import os
import sys
from typing import Optional

from .autostart import IAutoStart

logger = logging.getLogger('tiny_gui')

# 注册表路径
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

# 注册表操作常量
KEY_READ = 0x20019
KEY_WRITE = 0x20006
KEY_ALL_ACCESS = 0xF003F
REG_SZ = 1

# 根键
HKEY_CURRENT_USER = 0x80000001


class WindowsAutoStart(IAutoStart):
    """Windows 开机自启动实现

    使用 HKCU\\...\\Run 注册表键，无需管理员权限。
    """

    def enable(self, name: str, exec_path: str, args: str = "") -> bool:
        """启用开机自启动

        在注册表中添加:
            HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run
                name = "exec_path args"
        """
        try:
            import winreg

            # 确保路径使用绝对路径
            exec_path = os.path.abspath(exec_path)

            # 构建注册表值（路径加引号防止空格问题）
            value = f'"{exec_path}"'
            if args:
                value += f" {args}"

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                _RUN_KEY,
                0,
                winreg.KEY_SET_VALUE
            )

            try:
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
                logger.info("AutoStart enabled: %s = %s", name, value)
                return True
            finally:
                winreg.CloseKey(key)

        except Exception as e:
            logger.error("Failed to enable autostart '%s': %s", name, e)
            return False

    def disable(self, name: str) -> bool:
        """禁用开机自启动"""
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                _RUN_KEY,
                0,
                winreg.KEY_SET_VALUE
            )

            try:
                winreg.DeleteValue(key, name)
                logger.info("AutoStart disabled: %s", name)
                return True
            finally:
                winreg.CloseKey(key)

        except FileNotFoundError:
            # 值不存在，视为已禁用
            return True
        except Exception as e:
            logger.error("Failed to disable autostart '%s': %s", name, e)
            return False

    def is_enabled(self, name: str) -> bool:
        """检查是否已启用开机自启动"""
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                _RUN_KEY,
                0,
                winreg.KEY_READ
            )

            try:
                value, _ = winreg.QueryValueEx(key, name)
                return True
            except FileNotFoundError:
                return False
            finally:
                winreg.CloseKey(key)

        except Exception as e:
            logger.error("Failed to check autostart '%s': %s", name, e)
            return False

    def get_exec_path(self, name: str) -> str:
        """获取已注册的执行路径"""
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                _RUN_KEY,
                0,
                winreg.KEY_READ
            )

            try:
                value, _ = winreg.QueryValueEx(key, name)
                # 解析引号包裹的路径
                if value.startswith('"'):
                    end = value.find('"', 1)
                    if end > 0:
                        return value[1:end]
                return value.split()[0] if value else ""
            except FileNotFoundError:
                return ""
            finally:
                winreg.CloseKey(key)

        except Exception:
            return ""
