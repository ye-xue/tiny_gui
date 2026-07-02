"""
Windows 系统服务实现
参考 Qt QSystemTrayIconSys 的设计：

1. 创建隐藏消息窗口接收托盘事件
2. 使用 Shell_NotifyIconW 管理图标
3. 支持 NOTIFYICON_VERSION_4 (Vista+)
4. 处理 TaskbarCreated 消息（Explorer 重启后恢复图标）
5. 使用 ChangeWindowMessageFilterEx 允许 UIPI 消息通过
6. 双击时忽略第二次鼠标释放（ignoreNextMouseRelease）

本模块采用组合门面模式，将系统服务拆分为多个职责清晰的子模块：
- WindowsSystemTray：托盘图标 + 气泡通知
- WindowsClipboard：剪贴板读写
- WindowsSystemDialogs：文件对话框 + 确认对话框
- WindowsAutoStart：开机自启动（通过注册表
  HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run 实现，无需管理员权限）

WindowsSystem 作为门面类聚合上述子模块，对外通过 ISystem 统一暴露。
"""

import ctypes
import os
import sys
from ctypes import (
    CFUNCTYPE,
    POINTER,
    Structure,
    byref,
    c_int,
    c_long,
    c_ubyte,
    c_uint,
    c_ulong,
    c_ushort,
    c_void_p,
    c_wchar_p,
    cast,
    create_unicode_buffer,
    memset,
    sizeof,
    windll,
    wintypes,
)
from typing import Callable, List, Optional

from ..core.logger import logger
from .system import (
    ActivationReason,
    IAutostart,
    IClipboard,
    ISystem,
    ISystemDialogs,
    ISystemTray,
    NotificationIcon,
    TrayMenuItem,
)

# ==================== Windows API 常量 ====================

# Shell_NotifyIcon 消息类型
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIM_SETVERSION = 0x00000004

# NOTIFYICONDATA 标志
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010
NIF_SHOWTIP = 0x00000080

# 通知图标类型
NIIF_NONE = 0x00000000
NIIF_INFO = 0x00000001
NIIF_WARNING = 0x00000002
NIIF_ERROR = 0x00000003

# NOTIFYICON 版本
NOTIFYICON_VERSION = 3
NOTIFYICON_VERSION_4 = 4

# NOTIFYICON_VERSION_4 事件通知
NIN_SELECT = 0x0400  # WM_USER + 0
NIN_KEYSELECT = 0x0401  # WM_USER + 1
NIN_BALLOONTIMEOUT = 0x0404  # WM_USER + 4
NIN_BALLOONUSERCLICK = 0x0405  # WM_USER + 5

# 鼠标消息
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_MBUTTONUP = 0x0208

# 窗口消息
WM_APP = 0x8000
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_COMMAND = 0x0111

# 窗口样式
WS_OVERLAPPED = 0x00000000

# 菜单标志
MF_STRING = 0x00000000
MF_SEPARATOR = 0x00000800
MF_GRAYED = 0x00000001
MF_CHECKED = 0x00000008
MF_POPUP = 0x00000010
TPM_LEFTALIGN = 0x0000
TPM_RIGHTBUTTON = 0x0002

# 系统指标
SM_CXSMICON = 49
SM_CYSMICON = 50

# 图标加载
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040
IMAGE_ICON = 1

# ChangeWindowMessageFilter
MSGFLT_ALLOW = 1

# MessageBox 标志
MB_OK = 0x00000000
MB_YESNO = 0x00000004
MB_OKCANCEL = 0x00000001
MB_YESNOCANCEL = 0x00000003
MB_ICONERROR = 0x00000010
MB_ICONWARNING = 0x00000030
MB_ICONINFORMATION = 0x00000040
MB_SETFOREGROUND = 0x00010000
MB_TOPMOST = 0x00040000
IDOK = 1
IDYES = 6
IDCANCEL = 2
IDNO = 7

# ==================== DLL ====================

user32 = windll.user32
kernel32 = windll.kernel32
shell32 = windll.shell32
gdi32 = windll.gdi32

# ==================== 结构体 ====================


class NOTIFYICONDATAW(Structure):
    """NOTIFYICONDATAW 结构体（完整版本）"""

    _fields_ = [
        ("cbSize", c_uint),
        ("hWnd", wintypes.HWND),
        ("uID", c_uint),
        ("uFlags", c_uint),
        ("uCallbackMessage", c_uint),
        ("hIcon", c_void_p),
        ("szTip", ctypes.c_wchar * 128),
        ("dwState", c_uint),
        ("dwStateMask", c_uint),
        ("szInfo", ctypes.c_wchar * 256),
        ("uVersion", c_uint),  # union with uTimeout
        ("szInfoTitle", ctypes.c_wchar * 64),
        ("dwInfoFlags", c_uint),
    ]


# Vista 之前的 NOTIFYICONDATA_V2_SIZE
NOTIFYICONDATA_V2_SIZE = (
    ctypes.sizeof(NOTIFYICONDATAW) - ctypes.sizeof(ctypes.c_wchar * 256) + ctypes.sizeof(ctypes.c_wchar * 64)
)

# ==================== 图标创建辅助结构体 ====================


class BITMAPINFOHEADER(Structure):
    """位图信息头（用于从像素数据创建图标）"""

    _fields_ = [
        ("biSize", c_uint),
        ("biWidth", c_long),
        ("biHeight", c_long),
        ("biPlanes", c_ushort),
        ("biBitCount", c_ushort),
        ("biCompression", c_uint),
        ("biSizeImage", c_uint),
        ("biXPelsPerMeter", c_long),
        ("biYPelsPerMeter", c_long),
        ("biClrUsed", c_uint),
        ("biClrImportant", c_uint),
    ]


class ICONINFO(Structure):
    """图标信息结构体"""

    _fields_ = [
        ("fIcon", c_int),
        ("xHotspot", c_uint),
        ("yHotspot", c_uint),
        ("hbmMask", c_void_p),
        ("hbmColor", c_void_p),
    ]


def create_icon_from_bgra(data: bytes, width: int, height: int):
    """从 BGRA 像素数据创建 HICON

    Args:
        data: BGRA 格式像素数据（每像素4字节，从上到下逐行排列）
        width: 图标宽度
        height: 图标高度

    Returns:
        HICON 句柄，失败返回 None
    """
    if not data or width <= 0 or height <= 0:
        return None

    expected_size = width * height * 4
    if len(data) < expected_size:
        logger.error("Icon data too small: got %d, expected %d", len(data), expected_size)
        return None

    # 创建颜色位图（BGRA 像素，需要翻转行序因为 DIB 是从下到上）
    bmi = BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.biWidth = width
    bmi.biHeight = -height  # 负值表示从上到下排列
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    bmi.biCompression = 0  # BI_RGB

    # 创建颜色位图
    hdc = user32.GetDC(None)
    ppv_bits = c_void_p()
    h_color = gdi32.CreateDIBSection(
        hdc,
        byref(bmi),
        0,  # DIB_RGB_COLORS
        byref(ppv_bits),
        None,
        0,
    )

    if h_color and ppv_bits.value:
        # 复制像素数据到位图
        ctypes.memmove(ppv_bits.value, data, expected_size)
    else:
        user32.ReleaseDC(None, hdc)
        return None

    # 创建掩码位图（1bpp，全零表示所有像素可见）
    h_mask = gdi32.CreateBitmap(width, height, 1, 1, None)

    user32.ReleaseDC(None, hdc)

    # 创建图标
    icon_info = ICONINFO()
    icon_info.fIcon = True  # 图标（非光标）
    icon_info.xHotspot = 0
    icon_info.yHotspot = 0
    icon_info.hbmMask = h_mask
    icon_info.hbmColor = h_color

    h_icon = user32.CreateIconIndirect(byref(icon_info))

    # 清理位图（CreateIconIndirect 会复制数据）
    gdi32.DeleteObject(h_color)
    gdi32.DeleteObject(h_mask)

    return h_icon


# ==================== 回调类型 ====================

WNDPROC = CFUNCTYPE(c_long, wintypes.HWND, c_uint, wintypes.WPARAM, wintypes.LPARAM)


# ==================== 文件对话框 COM 结构体/常量 ====================

HRESULT = c_long


class GUID(Structure):
    _fields_ = [
        ("Data1", c_uint),
        ("Data2", c_ushort),
        ("Data3", c_ushort),
        ("Data4", c_ubyte * 8),
    ]


CLSID_FileOpenDialog = GUID(0xDC1C5A9C, 0xE88A, 0x4DDE, (0xA5, 0xA1, 0x60, 0xF8, 0x2A, 0x20, 0xAE, 0xF7))
IID_IFileOpenDialog = GUID(0xD57C7288, 0xD4AD, 0x4768, (0xBE, 0x02, 0x9D, 0x96, 0x95, 0x32, 0xD9, 0x60))
IID_IShellItem = GUID(0x43826D1E, 0xE718, 0x42EE, (0xBC, 0x55, 0xA1, 0xE2, 0x61, 0xC3, 0x7B, 0xF0))

SIGDN_FILESYSPATH = 0x80058000
FOS_PICKFOLDERS = 0x00000020
FOS_FORCEFILESYSTEM = 0x00000040
CLSCTX_INPROC_SERVER = 0x1


class OPENFILENAMEW(Structure):
    _fields_ = [
        ("lStructSize", c_uint),
        ("hwndOwner", wintypes.HWND),
        ("hInstance", c_void_p),
        ("lpstrFilter", c_wchar_p),
        ("lpstrCustomFilter", c_wchar_p),
        ("nMaxCustFilter", c_uint),
        ("nFilterIndex", c_uint),
        ("lpstrFile", c_wchar_p),
        ("nMaxFile", c_uint),
        ("lpstrFileTitle", c_wchar_p),
        ("nMaxFileTitle", c_uint),
        ("lpstrInitialDir", c_wchar_p),
        ("lpstrTitle", c_wchar_p),
        ("Flags", c_uint),
        ("nFileOffset", c_ushort),
        ("nFileExtension", c_ushort),
        ("lpstrDefExt", c_wchar_p),
        ("lCustData", c_void_p),
        ("lpfnHook", c_void_p),
        ("lpTemplateName", c_wchar_p),
    ]


class IShellItemVtbl(Structure):
    _fields_ = [
        ("QueryInterface", CFUNCTYPE(HRESULT, c_void_p, POINTER(GUID), POINTER(c_void_p))),
        ("AddRef", CFUNCTYPE(c_ulong, c_void_p)),
        ("Release", CFUNCTYPE(c_ulong, c_void_p)),
        ("BindToHandler", c_void_p),
        ("GetParent", c_void_p),
        ("GetDisplayName", CFUNCTYPE(HRESULT, c_void_p, c_uint, POINTER(c_wchar_p))),
        ("GetAttributes", c_void_p),
        ("Compare", c_void_p),
    ]


class IFileOpenDialogVtbl(Structure):
    _fields_ = [
        ("QueryInterface", CFUNCTYPE(HRESULT, c_void_p, POINTER(GUID), POINTER(c_void_p))),
        ("AddRef", CFUNCTYPE(c_ulong, c_void_p)),
        ("Release", CFUNCTYPE(c_ulong, c_void_p)),
        ("Show", CFUNCTYPE(HRESULT, c_void_p, wintypes.HWND)),
        ("SetFileTypes", c_void_p),
        ("SetFileTypeIndex", c_void_p),
        ("GetFileTypeIndex", c_void_p),
        ("Advise", c_void_p),
        ("Unadvise", c_void_p),
        ("SetOptions", CFUNCTYPE(HRESULT, c_void_p, c_uint)),
        ("GetOptions", c_void_p),
        ("SetDefaultFolder", c_void_p),
        ("SetFolder", CFUNCTYPE(HRESULT, c_void_p, c_void_p)),
        ("GetFolder", c_void_p),
        ("GetCurrentSelection", c_void_p),
        ("SetFileName", c_void_p),
        ("GetFileName", c_void_p),
        ("SetTitle", CFUNCTYPE(HRESULT, c_void_p, c_wchar_p)),
        ("SetOkButtonLabel", c_void_p),
        ("SetFileNameLabel", c_void_p),
        ("GetResult", CFUNCTYPE(HRESULT, c_void_p, POINTER(c_void_p))),
        ("AddPlace", c_void_p),
    ]


# 设置剪贴板函数返回类型（64位兼容）
user32.GetClipboardData.restype = c_void_p
user32.SetClipboardData.restype = c_void_p


# ==================== 开机自启动实现 ====================

# 注册表路径
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


class WindowsAutoStart(IAutostart):
    """Windows 开机自启动实现（内部类）

    使用注册表 HKCU\\...\\Run 键，无需管理员权限。
    跨平台对照：Linux ~/.config/autostart/*.desktop / macOS ~/Library/LaunchAgents/*.plist

    本类为 WindowsSystem 的内部组合组件，通过 ISystem 对外暴露统一 API。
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

            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE)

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

            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE)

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

            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_READ)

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

            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_READ)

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


# ==================== 托盘 + 气泡通知实现 ====================


class WindowsSystemTray(ISystemTray):
    """Windows 托盘子系统实现

    参考 Qt 的 QSystemTrayIconSys 设计：
    - 创建隐藏窗口接收托盘回调消息
    - 支持 NOTIFYICON_VERSION_4 (Vista+)
    - 处理 TaskbarCreated 消息恢复图标
    - 双击时忽略第二次鼠标释放
    """

    # 自定义回调消息（参考 Qt: MYWM_NOTIFYICON = WM_APP + 101）
    _WM_TRAYICON = WM_APP + 101

    # TaskbarCreated 消息（动态注册，所有实例共享）
    _MYWM_TASKBARCREATED = 0

    def __init__(self):
        self._tooltip = ""
        self._icon_path = None
        self._on_double_click = None
        self._on_activate = None
        self._menu_items = []

        self._hwnd = None  # 隐藏消息窗口句柄
        self._h_icon = None  # 图标句柄
        self._visible = False
        self._notify_icon_id = 0  # 托盘图标 ID
        self._wnd_proc_ref = None  # 防止 GC 回收窗口过程
        self._h_menu = None  # 右键菜单句柄

        # ★ 参考 Qt: 忽略双击后的第二次鼠标释放
        self._ignore_next_mouse_release = False

        # ★ 参考 Qt: 根据系统版本选择 NOTIFYICON 版本
        self._version = NOTIFYICON_VERSION_4  # Vista+ 使用 V4
        self._notify_icon_size = ctypes.sizeof(NOTIFYICONDATAW)

        # 注册 TaskbarCreated 消息（只需一次）
        if not WindowsSystemTray._MYWM_TASKBARCREATED:
            WindowsSystemTray._MYWM_TASKBARCREATED = user32.RegisterWindowMessageW("TaskbarCreated")

    # ==================== ISystemTray 接口实现 ====================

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
        """
        self._tooltip = tooltip
        self._on_double_click = on_double_click
        self._on_activate = on_activate
        self._menu_items = menu_items or []
        # set_icon 内部会处理不同类型并更新 _icon_path / _h_icon
        if icon is not None:
            self.set_icon(icon, icon_width, icon_height)
        # 菜单句柄在下次显示时按 _menu_items 重建，此处无需额外处理

    def show(self):
        if self._visible:
            return
        self._create_message_window()
        self._load_icon()
        self._add_icon()
        self._visible = True

    def hide(self):
        if not self._visible:
            return
        self._delete_icon()
        self._destroy_menu()
        self._visible = False

    def is_visible(self) -> bool:
        return self._visible

    def set_icon(self, icon, width: int = 0, height: int = 0):
        """设置托盘图标（统一接口）

        Args:
            icon: str=文件路径 / bytes=BGRA像素数据 / int=HICON句柄
            width: 图标宽度（仅 bytes 类型需要）
            height: 图标高度（仅 bytes 类型需要）
        """
        if isinstance(icon, str):
            # 文件路径
            self._icon_path = icon
            if self._visible:
                old_icon = self._h_icon
                self._load_icon()
                self._modify_icon()
                if old_icon:
                    user32.DestroyIcon(old_icon)
        elif isinstance(icon, (bytes, bytearray)):
            # BGRA 像素数据
            h_icon = create_icon_from_bgra(bytes(icon), width, height)
            if not h_icon:
                logger.error("Failed to create icon from pixel data")
                return
            old_icon = self._h_icon
            self._h_icon = h_icon
            self._icon_path = None
            if self._visible:
                self._modify_icon()
            if old_icon:
                user32.DestroyIcon(old_icon)
        elif isinstance(icon, int):
            # HICON 句柄
            if not icon:
                return
            old_icon = self._h_icon
            self._h_icon = icon
            self._icon_path = None
            if self._visible:
                self._modify_icon()
            # 不销毁旧图标，句柄可能是外部管理的
        else:
            logger.warning("Unsupported icon type: %s", type(icon))

    def set_tooltip(self, tooltip: str):
        self._tooltip = tooltip
        if self._visible:
            self._modify_icon()

    def set_menu(self, items: List[TrayMenuItem]):
        self._menu_items = items
        self._destroy_menu()

    def show_notification(
        self, title: str, message: str, icon: NotificationIcon = NotificationIcon.NONE, timeout_ms: int = 10000
    ):
        if not self._visible or not self._hwnd:
            return

        tnd = NOTIFYICONDATAW()
        memset(byref(tnd), 0, self._notify_icon_size)

        tnd.cbSize = self._notify_icon_size
        tnd.hWnd = self._hwnd
        tnd.uID = self._notify_icon_id
        tnd.uFlags = NIF_INFO | NIF_SHOWTIP

        # 标题最多 63 字符 + NULL
        tnd.szInfoTitle = title[:63]
        # 内容最多 255 字符 + NULL
        tnd.szInfo = message[:255]
        tnd.dwInfoFlags = self._notification_icon_flag(icon)

        shell32.Shell_NotifyIconW(NIM_MODIFY, byref(tnd))

    def is_available(self) -> bool:
        # Windows 始终支持系统托盘
        return True

    # ==================== 托盘回调配置（单例场景）====================

    def set_double_click_callback(self, callback: Optional[Callable[[], None]]):
        self._on_double_click = callback

    def set_activate_callback(self, callback: Optional[Callable[[ActivationReason], None]]):
        self._on_activate = callback

    # ==================== 资源管理 ====================

    def cleanup(self):
        self.hide()
        if self._hwnd:
            user32.DestroyWindow(self._hwnd)
            self._hwnd = None
        if self._h_icon:
            user32.DestroyIcon(self._h_icon)
            self._h_icon = None
        self._wnd_proc_ref = None

    # ==================== 内部实现 ====================

    def _create_message_window(self):
        """创建隐藏消息窗口（参考 Qt: QSystemTrayIconSys 继承 QWidget）"""
        if self._hwnd:
            return

        class WNDCLASSEXW(Structure):
            _fields_ = [
                ("cbSize", c_uint),
                ("style", c_uint),
                ("lpfnWndProc", c_void_p),
                ("cbClsExtra", c_int),
                ("cbWndExtra", c_int),
                ("hInstance", wintypes.HINSTANCE),
                ("hIcon", c_void_p),
                ("hCursor", c_void_p),
                ("hbrBackground", c_void_p),
                ("lpszMenuName", c_wchar_p),
                ("lpszClassName", c_wchar_p),
                ("hIconSm", c_void_p),
            ]

        h_instance = kernel32.GetModuleHandleW(None)
        class_name = f"TinyGUI_TrayMsgWND_{id(self)}"

        # 创建窗口过程
        self._wnd_proc_ref = WNDPROC(self._wnd_proc)

        # 注册窗口类
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.style = 0
        wc.lpfnWndProc = cast(self._wnd_proc_ref, c_void_p)
        wc.hInstance = h_instance
        wc.lpszClassName = class_name
        user32.RegisterClassExW(byref(wc))

        # 创建隐藏窗口
        self._hwnd = user32.CreateWindowExW(
            0,  # dwExStyle
            class_name,  # lpClassName
            "TinyGUI_TrayMsgWindow",  # lpWindowName
            0,  # dwStyle (不可见)
            0,
            0,
            0,
            0,  # x, y, width, height
            None,  # hWndParent
            None,  # hMenu
            h_instance,  # hInstance
            None,  # lpParam
        )

        if not self._hwnd:
            logger.error("Failed to create tray message window")
            return

        # ★ 参考 Qt: 允许 TaskbarCreated 消息通过 UIPI 过滤器
        # 低权限进程可能收不到高权限 Explorer 发来的消息
        self._allow_message_filter()

    def _wnd_proc(self, hwnd, msg, wparam, lparam):
        """隐藏窗口的消息处理过程（参考 Qt: QSystemTrayIconSys::winEvent）"""
        if msg == self._WM_TRAYICON:
            self._handle_tray_message(wparam, lparam)
            return 0

        # ★ 参考 Qt: 处理 TaskbarCreated 消息（Explorer 重启后恢复图标）
        if self._MYWM_TASKBARCREATED and msg == self._MYWM_TASKBARCREATED:
            logger.debug("TaskbarCreated received, re-adding tray icon")
            self._add_icon()
            return 0

        # 处理菜单命令
        if msg == WM_COMMAND:
            self._handle_menu_command(wparam)
            return 0

        if msg == WM_DESTROY:
            return 0

        return user32.DefWindowProcW(wintypes.HWND(hwnd), c_uint(msg), wintypes.WPARAM(wparam), wintypes.LPARAM(lparam))

    def _handle_tray_message(self, wparam, lparam):
        """处理托盘回调消息（参考 Qt: winEvent 中的 MYWM_NOTIFYICON 分支）"""
        event = 0
        x, y = 0, 0

        if self._version == NOTIFYICON_VERSION_4:
            # ★ V4 格式: lParam 低字=事件, 高字=图标ID; wParam=坐标
            event = lparam & 0xFFFF
            x = wparam & 0xFFFF
            y = (wparam >> 16) & 0xFFFF
            # 处理符号扩展（负坐标）
            if x > 32767:
                x -= 65536
            if y > 32767:
                y -= 65536
        else:
            # 旧版格式: wParam=图标ID, lParam=事件
            event = lparam
            # 旧版没有坐标，需要自己获取
            point = wintypes.POINT()
            user32.GetCursorPos(byref(point))
            x, y = point.x, point.y

        if event == NIN_SELECT or event == NIN_KEYSELECT:
            # ★ 参考 Qt: 单击/键盘选择
            if self._ignore_next_mouse_release:
                self._ignore_next_mouse_release = False
            else:
                if self._on_activate:
                    self._on_activate(ActivationReason.TRIGGER)

        elif event == WM_LBUTTONDBLCLK:
            # ★ 参考 Qt: 双击时设置 ignoreNextMouseRelease
            self._ignore_next_mouse_release = True
            if self._on_double_click:
                self._on_double_click()
            if self._on_activate:
                self._on_activate(ActivationReason.DOUBLE_CLICK)

        elif event == WM_RBUTTONUP:
            # 右键弹出菜单
            self._show_context_menu(x, y)
            if self._on_activate:
                self._on_activate(ActivationReason.CONTEXT)

        elif event == WM_MBUTTONUP:
            if self._on_activate:
                self._on_activate(ActivationReason.MIDDLE_CLICK)

        elif event == NIN_BALLOONUSERCLICK:
            # 气泡被点击
            pass

    def _load_icon(self):
        """加载图标（参考 Qt: QSystemTrayIconSys::createIcon）"""
        self._h_icon = None

        if not self._icon_path or not os.path.exists(self._icon_path):
            # 使用默认应用程序图标
            self._h_icon = self._load_default_icon()
            return

        # 获取系统小图标尺寸
        icon_size_x = user32.GetSystemMetrics(SM_CXSMICON)
        icon_size_y = user32.GetSystemMetrics(SM_CYSMICON)

        # 从文件加载图标
        h_icon = user32.LoadImageW(
            None, self._icon_path, IMAGE_ICON, icon_size_x, icon_size_y, LR_LOADFROMFILE | LR_DEFAULTSIZE
        )

        if h_icon:
            self._h_icon = h_icon
        else:
            logger.warning("Failed to load icon from %s, using default", self._icon_path)
            self._h_icon = self._load_default_icon()

    def _load_default_icon(self):
        """加载默认应用程序图标"""
        # 尝试使用当前模块的可执行文件图标
        h_instance = kernel32.GetModuleHandleW(None)
        if h_instance:
            h_icon = user32.LoadIconW(h_instance, ctypes.c_void_p(1))  # IDI_APPLICATION = 32512
            if h_icon:
                return h_icon
        return user32.LoadIconW(None, ctypes.c_void_p(32512))  # IDI_APPLICATION

    def _add_icon(self):
        """添加托盘图标（参考 Qt: QSystemTrayIconSys::trayMessage(NIM_ADD)）"""
        if not self._hwnd:
            return

        tnd = NOTIFYICONDATAW()
        memset(byref(tnd), 0, self._notify_icon_size)

        tnd.cbSize = self._notify_icon_size
        tnd.hWnd = self._hwnd
        tnd.uID = self._notify_icon_id
        tnd.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_SHOWTIP
        tnd.uCallbackMessage = self._WM_TRAYICON
        tnd.hIcon = self._h_icon
        tnd.uVersion = self._version

        # 设置提示文本（最多 127 字符 + NULL）
        if self._tooltip:
            tnd.szTip = self._tooltip[:127]

        success = shell32.Shell_NotifyIconW(NIM_ADD, byref(tnd))
        if success:
            # ★ 参考 Qt: 添加后额外调用 NIM_SETVERSION 设置通知版本
            shell32.Shell_NotifyIconW(NIM_SETVERSION, byref(tnd))
        else:
            logger.error("Shell_NotifyIconW(NIM_ADD) failed")

    def _modify_icon(self):
        """修改托盘图标属性（参考 Qt: QSystemTrayIconSys::trayMessage(NIM_MODIFY)）"""
        if not self._hwnd:
            return

        tnd = NOTIFYICONDATAW()
        memset(byref(tnd), 0, self._notify_icon_size)

        tnd.cbSize = self._notify_icon_size
        tnd.hWnd = self._hwnd
        tnd.uID = self._notify_icon_id
        tnd.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_SHOWTIP
        tnd.uCallbackMessage = self._WM_TRAYICON
        tnd.hIcon = self._h_icon

        if self._tooltip:
            tnd.szTip = self._tooltip[:127]

        shell32.Shell_NotifyIconW(NIM_MODIFY, byref(tnd))

    def _delete_icon(self):
        """删除托盘图标"""
        if not self._hwnd:
            return

        tnd = NOTIFYICONDATAW()
        memset(byref(tnd), 0, self._notify_icon_size)
        tnd.cbSize = self._notify_icon_size
        tnd.hWnd = self._hwnd
        tnd.uID = self._notify_icon_id

        shell32.Shell_NotifyIconW(NIM_DELETE, byref(tnd))

    def _show_context_menu(self, x: int, y: int):
        """显示右键菜单"""
        if not self._menu_items:
            return

        self._destroy_menu()
        self._h_menu = user32.CreatePopupMenu()
        if not self._h_menu:
            return

        for i, item in enumerate(self._menu_items):
            if item.separator:
                user32.AppendMenuW(self._h_menu, MF_SEPARATOR, 0, None)
            else:
                flags = MF_STRING
                if not item.enabled:
                    flags |= MF_GRAYED
                if item.checked:
                    flags |= MF_CHECKED
                # 菜单 ID 从 1 开始（0 用于分隔符）
                user32.AppendMenuW(self._h_menu, flags, i + 1, item.text)

        # ★ 参考 Qt: 弹出菜单前设置前台窗口，否则菜单可能不消失
        user32.SetForegroundWindow(self._hwnd)

        # 显示菜单
        user32.TrackPopupMenu(self._h_menu, TPM_LEFTALIGN | TPM_RIGHTBUTTON, x, y, 0, self._hwnd, None)

        # TrackPopupMenu 在非阻塞模式下返回 0
        # 命令通过 WM_COMMAND 消息发送到窗口过程

    def _handle_menu_command(self, wparam):
        """处理菜单命令"""
        menu_id = wparam & 0xFFFF
        if menu_id == 0 or menu_id > len(self._menu_items):
            return

        item = self._menu_items[menu_id - 1]
        if item.callback and item.enabled:
            item.callback()

    def _destroy_menu(self):
        """销毁菜单"""
        if self._h_menu:
            user32.DestroyMenu(self._h_menu)
            self._h_menu = None

    def _allow_message_filter(self):
        """允许 TaskbarCreated 消息通过 UIPI 过滤器

        参考 Qt: QSystemTrayIconSys 构造函数中的 ChangeWindowMessageFilterEx 调用
        低权限进程需要此调用才能接收高权限 Explorer 发来的 TaskbarCreated 消息
        """
        if not self._MYWM_TASKBARCREATED or not self._hwnd:
            return

        try:
            # 优先使用 ChangeWindowMessageFilterEx (Vista+)
            ChangeWindowMessageFilterEx = ctypes.WINFUNCTYPE(
                wintypes.BOOL,
                wintypes.HWND,  # hWnd
                c_uint,  # message
                c_uint,  # action (MSGFLT_ALLOW=1)
                c_void_p,  # pChangeFilterStruct
            )(("ChangeWindowMessageFilterEx", user32))

            if ChangeWindowMessageFilterEx:
                ChangeWindowMessageFilterEx(self._hwnd, self._MYWM_TASKBARCREATED, MSGFLT_ALLOW, None)
                return
        except Exception:
            pass

        try:
            # 降级使用 ChangeWindowMessageFilter (已弃用但仍可用)
            ChangeWindowMessageFilter = ctypes.WINFUNCTYPE(
                wintypes.BOOL,
                c_uint,  # message
                c_uint,  # dwFlag (MSGFLT_ALLOW=1)
            )(("ChangeWindowMessageFilter", user32))

            if ChangeWindowMessageFilter:
                ChangeWindowMessageFilter(self._MYWM_TASKBARCREATED, MSGFLT_ALLOW)
        except Exception:
            pass

    @staticmethod
    def _notification_icon_flag(icon: NotificationIcon) -> int:
        """将 NotificationIcon 转换为 Windows NIIF_* 标志"""
        mapping = {
            NotificationIcon.NONE: NIIF_NONE,
            NotificationIcon.INFORMATION: NIIF_INFO,
            NotificationIcon.WARNING: NIIF_WARNING,
            NotificationIcon.CRITICAL: NIIF_ERROR,
        }
        return mapping.get(icon, NIIF_NONE)


# ==================== 剪贴板实现 ====================


class WindowsClipboard(IClipboard):
    """Windows 剪贴板实现（无状态）"""

    def set_text(self, text: str) -> bool:
        """复制文本到剪贴板"""
        if not text:
            return False

        if not user32.OpenClipboard(None):
            logger.error("Failed to open clipboard")
            return False

        try:
            user32.EmptyClipboard()

            # GHGD = GMEM_MOVEABLE (0x0002) | GMEM_ZEROINIT (0x0040)
            text_bytes = (text + "\0").encode("utf-16-le")
            size = len(text_bytes)

            h_mem = windll.kernel32.GlobalAlloc(0x0042, size)
            if not h_mem:
                logger.debug("[CLIPBOARD] Failed to allocate global memory, size=%s", size)
                return False

            ptr = windll.kernel32.GlobalLock(c_void_p(h_mem))
            if not ptr:
                logger.debug("[CLIPBOARD] Failed to lock global memory")
                windll.kernel32.GlobalFree(h_mem)
                return False

            try:
                ctypes.memmove(ptr, text_bytes, size)
            finally:
                windll.kernel32.GlobalUnlock(c_void_p(h_mem))

            # CF_UNICODETEXT = 13
            result = user32.SetClipboardData(13, c_void_p(h_mem))
            if not result:
                logger.debug("[CLIPBOARD] Failed to set clipboard data")
                windll.kernel32.GlobalFree(c_void_p(h_mem))
                return False

            return True
        except Exception as e:
            logger.exception("Clipboard error: %s", e)
            return False
        finally:
            user32.CloseClipboard()

    def get_text(self) -> str:
        """从剪贴板获取文本"""
        if not user32.OpenClipboard(None):
            logger.error("Failed to open clipboard for reading")
            return ""

        try:
            # CF_UNICODETEXT = 13, CF_TEXT = 1
            if not user32.IsClipboardFormatAvailable(13):
                if user32.IsClipboardFormatAvailable(1):
                    h_mem = user32.GetClipboardData(1)
                    if h_mem:
                        ptr = windll.kernel32.GlobalLock(h_mem)
                        if ptr:
                            try:
                                text_bytes = ctypes.string_at(ptr)
                                return text_bytes.decode("gbk", errors="ignore")
                            finally:
                                windll.kernel32.GlobalUnlock(h_mem)
                return ""

            h_mem = user32.GetClipboardData(13)
            if not h_mem:
                return ""

            ptr = windll.kernel32.GlobalLock(c_void_p(h_mem))
            if not ptr:
                return ""

            try:
                return ctypes.wstring_at(ptr)
            finally:
                windll.kernel32.GlobalUnlock(c_void_p(h_mem))
        except Exception as e:
            logger.error("Error reading clipboard: %s", e)
            return ""
        finally:
            user32.CloseClipboard()


# ==================== 系统对话框实现 ====================


class WindowsSystemDialogs(ISystemDialogs):
    """Windows 系统对话框实现（文件对话框 + 确认对话框，均为模态）"""

    def __init__(self):
        self._owner_hwnd = None  # 宿主窗口句柄（用于文件对话框父窗口）

    def set_owner_window(self, window_handle):
        self._owner_hwnd = window_handle

    def show_confirm(self, title: str, message: str, icon: NotificationIcon = NotificationIcon.NONE) -> bool:
        """显示确认对话框（Windows MessageBoxW）"""
        flags = MB_YESNO | MB_SETFOREGROUND | MB_TOPMOST
        flags |= self._messagebox_icon_flag(icon)

        result = user32.MessageBoxW(self._owner_hwnd if self._owner_hwnd else 0, message, title, flags)
        return result == IDYES

    # ==================== 文件对话框 ====================

    def open_file(
        self, title: str = "打开文件", filters: list = None, initial_dir: str = "", multi_select: bool = False
    ):
        return self._show_file_dialog(
            title=title, filters=filters, initial_dir=initial_dir, multi_select=multi_select, save_mode=False
        )

    def save_file(
        self,
        title: str = "保存文件",
        filters: list = None,
        initial_dir: str = "",
        default_extension: str = "",
        default_filename: str = "",
    ) -> Optional[str]:
        return self._show_file_dialog(
            title=title,
            filters=filters,
            initial_dir=initial_dir,
            multi_select=False,
            save_mode=True,
            default_extension=default_extension,
            default_filename=default_filename,
        )

    def open_folder(self, title: str = "选择文件夹", initial_dir: str = "") -> Optional[str]:
        """打开文件夹选择对话框（使用现代 IFileOpenDialog API）"""
        try:
            ole32 = windll.ole32
            shell32 = windll.shell32

            hr = ole32.CoInitializeEx(None, 0x2)
            com_initialized = hr == 0

            try:
                pfd = c_void_p()
                hr = ole32.CoCreateInstance(
                    byref(CLSID_FileOpenDialog), None, CLSCTX_INPROC_SERVER, byref(IID_IFileOpenDialog), byref(pfd)
                )
                if hr < 0:
                    logger.error("Folder dialog error: CoCreateInstance failed 0x%08X", hr)
                    return None

                vtbl = cast(pfd, POINTER(POINTER(IFileOpenDialogVtbl))).contents.contents

                options = FOS_PICKFOLDERS | FOS_FORCEFILESYSTEM
                vtbl.SetOptions(pfd, options)

                vtbl.SetTitle(pfd, title)

                if initial_dir:
                    ppsi = c_void_p()
                    hr = shell32.SHCreateItemFromParsingName(initial_dir, None, byref(IID_IShellItem), byref(ppsi))
                    if hr >= 0 and ppsi:
                        vtbl.SetFolder(pfd, ppsi)
                        psi_vtbl = cast(ppsi, POINTER(POINTER(IShellItemVtbl))).contents.contents
                        psi_vtbl.Release(ppsi)

                hr = vtbl.Show(pfd, self._owner_hwnd if self._owner_hwnd else None)
                if hr < 0:
                    vtbl.Release(pfd)
                    return None

                ppsi_result = c_void_p()
                hr = vtbl.GetResult(pfd, byref(ppsi_result))
                vtbl.Release(pfd)

                if hr < 0 or not ppsi_result:
                    return None

                psi_vtbl = cast(ppsi_result, POINTER(POINTER(IShellItemVtbl))).contents.contents
                psz_path = c_wchar_p()
                hr = psi_vtbl.GetDisplayName(ppsi_result, SIGDN_FILESYSPATH, byref(psz_path))
                result = psz_path.value if hr >= 0 and psz_path else None
                if psz_path:
                    ole32.CoTaskMemFree(psz_path)
                psi_vtbl.Release(ppsi_result)
                return result

            finally:
                if com_initialized:
                    ole32.CoUninitialize()

        except Exception as e:
            logger.error("Folder dialog error: %s", e)
            return None

    def _show_file_dialog(
        self,
        title: str,
        filters: list,
        initial_dir: str,
        multi_select: bool,
        save_mode: bool,
        default_extension: str = "",
        default_filename: str = "",
    ):
        try:
            buf_size = 65536 if multi_select else 260
            file_buf = create_unicode_buffer(buf_size)
            if default_filename:
                file_buf.value = default_filename

            ofn = OPENFILENAMEW()
            ofn.lStructSize = sizeof(OPENFILENAMEW)
            ofn.hwndOwner = self._owner_hwnd if self._owner_hwnd else None

            # lpstrFilter uses embedded nulls as Win32 separator, so we must
            # use a buffer instead of a Python string to avoid ctypes
            # "embedded null character" error.
            filter_buf = None
            if filters:
                filter_str = ""
                for desc, pattern in filters:
                    filter_str += f"{desc}\0{pattern}\0"
                filter_str += "\0"
                filter_buf = create_unicode_buffer(filter_str)
                ofn.lpstrFilter = cast(filter_buf, c_wchar_p)
            else:
                ofn.lpstrFilter = None

            ofn.nFilterIndex = 1
            ofn.lpstrFile = cast(file_buf, c_wchar_p)
            ofn.nMaxFile = buf_size
            ofn.lpstrFileTitle = None
            ofn.nMaxFileTitle = 0
            ofn.lpstrInitialDir = initial_dir if initial_dir else None
            ofn.lpstrTitle = title
            ofn.lpstrDefExt = default_extension if default_extension else None

            flags = 0x00080000
            flags |= 0x00002000
            flags |= 0x00001000
            if multi_select:
                flags |= 0x00000200
            ofn.Flags = flags

            comdlg32 = windll.comdlg32
            if save_mode:
                result = comdlg32.GetSaveFileNameW(byref(ofn))
            else:
                result = comdlg32.GetOpenFileNameW(byref(ofn))

            if not result:
                err = ctypes.windll.comdlg32.CommDlgExtendedError()
                if err == 0:
                    return None
                logger.error("File dialog error: %s", err)
                return None

            if multi_select:
                return self._parse_multi_select_result(file_buf, buf_size)
            else:
                return file_buf.value

        except Exception as e:
            logger.error("File dialog error: %s", e)
            return None

    def _parse_multi_select_result(self, file_buf, buf_size: int) -> List[str]:
        raw = file_buf[:]
        dir_end = raw.find("\0")
        if dir_end <= 0:
            return []
        directory = raw[:dir_end]
        rest = raw[dir_end + 1 :]
        double_null = rest.find("\0\0")
        if double_null >= 0:
            rest = rest[:double_null]
        filenames = [f for f in rest.split("\0") if f]
        if not filenames:
            return [directory]
        return [f"{directory}\\{f}" for f in filenames]

    @staticmethod
    def _messagebox_icon_flag(icon: NotificationIcon) -> int:
        """将 NotificationIcon 转换为 Windows MB_ICON* 标志"""
        mapping = {
            NotificationIcon.NONE: 0,
            NotificationIcon.INFORMATION: MB_ICONINFORMATION,
            NotificationIcon.WARNING: MB_ICONWARNING,
            NotificationIcon.CRITICAL: MB_ICONERROR,
        }
        return mapping.get(icon, 0)


# ==================== 系统服务门面 ====================


class WindowsSystem(ISystem):
    """Windows 系统服务门面（组合多个子模块）

    作为 Windows 平台系统服务的统一入口，通过子模块属性访问各职责功能：
        system = WindowsSystem()
        system.tray.show()                  # 托盘
        system.tray.show_notification(...)  # 气泡通知
        system.clipboard.set_text(...)      # 剪贴板
        system.dialogs.open_file(...)       # 文件对话框
        system.dialogs.show_confirm(...)    # 确认对话框
        system.autostart.enable(...)        # 自启动

    托盘为按需配置的可视化资源：构造时不接受任何参数，调用方在需要托盘时
    通过 ISystemTray.init(...) 一次性配置参数（或通过各 setter 增量修改），
    再调用 show() 显示。
    """

    def __init__(self):
        self._tray = WindowsSystemTray()
        self._clipboard = WindowsClipboard()
        self._dialogs = WindowsSystemDialogs()
        self._autostart = WindowsAutoStart()

    @property
    def tray(self) -> ISystemTray:
        return self._tray

    @property
    def clipboard(self) -> IClipboard:
        return self._clipboard

    @property
    def dialogs(self) -> ISystemDialogs:
        return self._dialogs

    @property
    def autostart(self) -> IAutostart:
        return self._autostart

    def cleanup(self):
        self._tray.cleanup()
