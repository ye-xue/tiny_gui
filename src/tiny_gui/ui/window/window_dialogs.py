"""Window 级系统对话框门面

``ISystemDialogs`` 是进程级服务，但对话框的 owner 是每窗口概念。
本门面把当前窗口的 ``IWindow`` 作为 owner 随每次调用传入，避免把
每窗口状态存进进程单例，也避免 UI 层直接传递 ``hwnd``。
"""

from typing import TYPE_CHECKING, List, Optional, Union

from ...platform import get_system
from ...platform.system import NotificationIcon

if TYPE_CHECKING:
    from ...platform.system import ISystemDialogs
    from .window import Window


class WindowSystemDialogs:
    """按窗口绑定 owner 的系统对话框门面（由 ``Window.system_dialogs`` 返回）"""

    def __init__(self, window: "Window"):
        self._window = window

    def _dialogs(self) -> "ISystemDialogs":
        return get_system().dialogs

    def _owner(self):
        return self._window._platform_window

    def show_confirm(
        self,
        title: str,
        message: str,
        icon: NotificationIcon = NotificationIcon.NONE,
    ) -> bool:
        return self._dialogs().show_confirm(title, message, icon, owner=self._owner())

    def open_file(
        self,
        title: str = "打开文件",
        filters: Optional[list] = None,
        initial_dir: str = "",
        multi_select: bool = False,
    ) -> Optional[Union[str, List[str]]]:
        return self._dialogs().open_file(
            title=title,
            filters=filters,
            initial_dir=initial_dir,
            multi_select=multi_select,
            owner=self._owner(),
        )

    def save_file(
        self,
        title: str = "保存文件",
        filters: Optional[list] = None,
        initial_dir: str = "",
        default_extension: str = "",
        default_filename: str = "",
    ) -> Optional[str]:
        return self._dialogs().save_file(
            title=title,
            filters=filters,
            initial_dir=initial_dir,
            default_extension=default_extension,
            default_filename=default_filename,
            owner=self._owner(),
        )

    def open_folder(self, title: str = "选择文件夹", initial_dir: str = "") -> Optional[str]:
        return self._dialogs().open_folder(
            title=title,
            initial_dir=initial_dir,
            owner=self._owner(),
        )


__all__ = ["WindowSystemDialogs"]
