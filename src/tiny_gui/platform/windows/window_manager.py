"""
Windows平台窗口管理器实现
实现平台无关的窗口管理抽象接口
直接调用Windows API，不依赖WindowsBackend
实现事件冒泡机制
"""

import ctypes
import os
import queue
import sys
from ctypes import (
    CFUNCTYPE,
    POINTER,
    Structure,
    WINFUNCTYPE,
    addressof,
    byref,
    c_int,
    c_long,
    c_longlong,
    c_short,
    c_ubyte,
    c_uint,
    c_ulong,
    c_ulonglong,
    c_ushort,
    c_void_p,
    c_wchar,
    c_wchar_p,
    cast,
    sizeof,
    windll,
    wintypes,
)
from typing import Any, Callable, List, Optional

from ...core import Rect
from ...core.events import (
    DpiChangedEvent,
    DpiChangedEventType,
    DropFilesEvent,
    DropFilesEventType,
    Event,
    EventType,
    ImePurpose,
    KeyEvent,
    KeyEventType,
    MonitorChangedEvent,
    MonitorChangedEventType,
    MouseEvent,
    MouseEventType,
    PaintEvent,
    WindowEvent,
    WindowEventType,
)
from ...core.logger import logger
from ..window import CursorType, MonitorInfo, TaskbarProgressState, WindowState


# ==================== Windows API常量定义 ====================

WS_OVERLAPPEDWINDOW = 0x00CF0000
WS_VISIBLE = 0x10000000
CS_HREDRAW = 0x0002
CS_VREDRAW = 0x0001
IDC_ARROW = 32512
WHITE_BRUSH = 0
SW_SHOW = 5
SW_HIDE = 0
SW_MINIMIZE = 6
SW_MAXIMIZE = 3
SW_RESTORE = 9
CW_USEDEFAULT = 0x80000000

# 窗口状态检查常量
GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_MINIMIZE = 0x20000000
WS_MAXIMIZE = 0x01000000

# 全屏相关常量
SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
MONITOR_DEFAULTTONEAREST = 2

# DPI 感知相关常量
PROCESS_PER_MONITOR_DPI_AWARE = 2  # Per-Monitor DPI Aware (Windows 8.1+)
PROCESS_SYSTEM_DPI_AWARE = 1  # System DPI Aware

# 分层窗口相关常量
WS_EX_LAYERED = 0x00080000
LWA_ALPHA = 0x00000002
LWA_COLORKEY = 0x00000001

# === 拖放 ===
WM_DROPFILES = 0x0233

# === DPI 变化 ===
WM_DPICHANGED = 0x02E0

# === 应用前后台 / 窗口焦点 ===
WM_ACTIVATEAPP = 0x001C
WM_ACTIVATE = 0x0006
WM_DESTROY = 0x0002

# === 系统设置变化 ===
WM_SETTINGCHANGE = 0x001A

# === 非客户区命中测试 ===
WM_NCHITTEST = 0x0084
HTCLIENT = 1
HTCAPTION = 2
WM_NCLBUTTONDOWN = 0xA1

# === SetWindowPos 标志 ===
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010

# === RegisterHotKey 修饰键 ===
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

# === WM_HOTKEY ===
WM_HOTKEY = 0x0312

# === 任务栏进度状态标志 (ITaskbarList3::SetProgressState) ===
TBPF_NOPROGRESS = 0x00000000
TBPF_INDETERMINATE = 0x00000001
TBPF_NORMAL = 0x00000002
TBPF_ERROR = 0x00000004
TBPF_PAUSED = 0x00000008

# === FlashWindowEx 标志 ===
FLASHW_STOP = 0x00000000
FLASHW_CAPTION = 0x00000001
FLASHW_TRAY = 0x00000002
FLASHW_ALL = FLASHW_CAPTION | FLASHW_TRAY
FLASHW_TIMER = 0x00000004
FLASHW_TIMERNOFG = 0x0000000C  # 持续闪烁直到窗口获得焦点

# === COM 相关常量 ===
CLSCTX_INPROC_SERVER = 0x1
COINIT_APARTMENTTHREADED = 0x2
S_OK = 0
S_FALSE = 1


# ==================== Windows结构体定义 ====================


class WNDCLASS(Structure):
    """窗口类结构"""

    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", c_void_p),
        ("cbClsExtra", c_int),
        ("cbWndExtra", c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", c_void_p),  # HICON
        ("hCursor", c_void_p),  # HCURSOR
        ("hbrBackground", c_void_p),  # HBRUSH
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


class WNDCLASSEXW(Structure):
    """扩展窗口类结构（Unicode版本）"""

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


class MONITORINFOEXW(Structure):
    """显示器信息结构（Unicode 版本）"""

    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
        ("szDevice", c_wchar * 32),
    ]


class WINDOWPLACEMENT(Structure):
    """窗口位置与状态结构"""

    _fields_ = [
        ("length", wintypes.UINT),
        ("flags", wintypes.UINT),
        ("showCmd", wintypes.UINT),
        ("ptMinPosition", wintypes.POINT),
        ("ptMaxPosition", wintypes.POINT),
        ("rcNormalPosition", wintypes.RECT),
    ]


class FLASHWINFO(Structure):
    """FlashWindowEx 参数结构"""

    _fields_ = [
        ("cbSize", c_uint),
        ("hwnd", c_void_p),
        ("dwFlags", c_uint),
        ("uCount", c_uint),
        ("dwTimeout", c_uint),
    ]


# ==================== COM 接口结构定义 ====================


class _GUID(Structure):
    """Windows GUID/CLSID/IID"""

    _fields_ = [
        ("Data1", c_ulong),
        ("Data2", c_ushort),
        ("Data3", c_ushort),
        ("Data4", c_ubyte * 8),
    ]


# CLSID/IID 常量
CLSID_TaskbarList = _GUID(0x56FDF344, 0xFD6D, 0x11D0, (0x95, 0x8A, 0x00, 0x60, 0x97, 0xC9, 0xA0, 0x90))
IID_ITaskbarList3 = _GUID(0xEA1AFB91, 0x9E28, 0x4B86, (0x90, 0xE9, 0x9E, 0x9F, 0x8A, 0x5E, 0xEF, 0xAF))


# --- COM 接口 vtable 定义 ---
# 每个 COM 接口的第一个字段是指向 vtable 的指针，vtable 中按声明顺序排列虚函数指针。


class ITaskbarList3Vtbl(Structure):
    """ITaskbarList3 vtable（含 IUnknown + ITaskbarList + ITaskbarList2 + ITaskbarList3）"""

    _fields_ = [
        # IUnknown
        ("QueryInterface", c_void_p),
        ("AddRef", c_void_p),
        ("Release", c_void_p),
        # ITaskbarList
        ("HrInit", c_void_p),
        ("AddTab", c_void_p),
        ("DeleteTab", c_void_p),
        ("ActivateTab", c_void_p),
        ("SetActiveAlt", c_void_p),
        # ITaskbarList2
        ("MarkFullscreenWindow", c_void_p),
        # ITaskbarList3
        ("SetProgressValue", c_void_p),
        ("SetProgressState", c_void_p),
        ("RegisterTab", c_void_p),
        ("UnregisterTab", c_void_p),
        ("SetTabOrder", c_void_p),
        ("SetTabOrderActivate", c_void_p),
        ("SetTabActive", c_void_p),
        ("ThumbBarAddButtons", c_void_p),
        ("ThumbBarSetImageList", c_void_p),
        ("SetOverlayIcon", c_void_p),
        ("SetThumbnailTooltip", c_void_p),
        ("SetThumbnailClip", c_void_p),
    ]


class ITaskbarList3(Structure):
    _fields_ = [("lpVtbl", POINTER(ITaskbarList3Vtbl))]


# ==================== Windows DLL加载 ====================

user32 = windll.user32
gdi32 = windll.gdi32
kernel32 = windll.kernel32
ole32 = windll.ole32
shell32 = windll.shell32
try:
    shcore = windll.shcore
except (FileNotFoundError, OSError):
    shcore = None  # shcore.dll 仅在 Windows 8.1+ 可用

# 设置 GlobalAlloc 和 GlobalLock 的返回类型
kernel32.GlobalAlloc.restype = c_void_p
kernel32.GlobalLock.restype = c_void_p
kernel32.GetLastError.restype = wintypes.DWORD

# COM 相关函数签名
ole32.CoInitializeEx.argtypes = [c_void_p, c_uint]
ole32.CoInitializeEx.restype = c_long  # HRESULT
ole32.CoCreateInstance.argtypes = [c_void_p, c_void_p, c_uint, c_void_p, POINTER(c_void_p)]
ole32.CoCreateInstance.restype = c_long  # HRESULT

# FlashWindowEx 函数签名
user32.FlashWindowEx.argtypes = [POINTER(FLASHWINFO)]
user32.FlashWindowEx.restype = wintypes.BOOL

# ✅ 设置 SetWindowPos 的 argtypes/restype（64位兼容）
user32.SetWindowPos.argtypes = [
    wintypes.HWND,  # hWnd
    wintypes.HWND,  # hWndInsertAfter
    ctypes.c_int,  # X
    ctypes.c_int,  # Y
    ctypes.c_int,  # cx
    ctypes.c_int,  # cy
    wintypes.UINT,  # uFlags
]
user32.SetWindowPos.restype = wintypes.BOOL

# ✅ 设置 GetWindowLong/SetWindowLong（32位/64位兼容）
# 64位系统使用 Ptr 版本，32位系统使用普通版本
_is_64bit = sys.maxsize > 2**32
if _is_64bit:
    _GetWindowLong = user32.GetWindowLongPtrW
    _GetWindowLong.argtypes = [wintypes.HWND, ctypes.c_int]
    _GetWindowLong.restype = ctypes.c_longlong
    _SetWindowLong = user32.SetWindowLongPtrW
    _SetWindowLong.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_longlong]
    _SetWindowLong.restype = ctypes.c_longlong
else:
    _GetWindowLong = user32.GetWindowLongW
    _GetWindowLong.argtypes = [wintypes.HWND, ctypes.c_int]
    _GetWindowLong.restype = ctypes.c_long
    _SetWindowLong = user32.SetWindowLongW
    _SetWindowLong.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    _SetWindowLong.restype = ctypes.c_long

# ✅ 设置其他常用函数的 argtypes
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
user32.GetWindowRect.restype = wintypes.BOOL
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
user32.GetClientRect.restype = wintypes.BOOL

# shell32 用于拖放（DragAcceptFiles / DragQueryFileW / DragQueryPointW / DragFinish）
shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
shell32.DragAcceptFiles.restype = None
shell32.DragQueryFileW.argtypes = [c_void_p, c_uint, c_wchar_p, c_uint]
shell32.DragQueryFileW.restype = c_uint
# DragQueryPoint 无 W/A 变体（坐标为 int，非字符串）
shell32.DragQueryPoint.argtypes = [c_void_p, c_void_p]
shell32.DragQueryPoint.restype = wintypes.BOOL
shell32.DragFinish.argtypes = [c_void_p]
shell32.DragFinish.restype = None

# 显示器枚举与查询
user32.EnumDisplayMonitors.argtypes = [c_void_p, c_void_p, c_void_p, wintypes.LPARAM]
user32.EnumDisplayMonitors.restype = wintypes.BOOL
user32.GetMonitorInfoW.argtypes = [c_void_p, c_void_p]
user32.GetMonitorInfoW.restype = wintypes.BOOL
# MonitorFromWindow 已是 stdcall 函数，无 argtypes 也能用；显式声明提高 64 位稳定性
user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.MonitorFromWindow.restype = c_void_p

# GetDpiForMonitor（Win8.1+，shcore 可用时设置）
if shcore is not None:
    try:
        shcore.GetDpiForMonitor.argtypes = [
            c_void_p,        # HMONITOR
            ctypes.c_int,    # MONITOR_DPI_TYPE (MDT_EFFECTIVE_DPI=0)
            ctypes.POINTER(c_uint),  # dpiX
            ctypes.POINTER(c_uint),  # dpiY
        ]
        shcore.GetDpiForMonitor.restype = ctypes.c_long  # HRESULT
    except (AttributeError, OSError):
        pass

# 窗口状态持久化
user32.GetWindowPlacement.argtypes = [wintypes.HWND, c_void_p]
user32.GetWindowPlacement.restype = wintypes.BOOL
user32.SetWindowPlacement.argtypes = [wintypes.HWND, c_void_p]
user32.SetWindowPlacement.restype = wintypes.BOOL

# 全局光标控制
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = wintypes.BOOL
user32.ShowCursor.argtypes = [wintypes.BOOL]
user32.ShowCursor.restype = ctypes.c_int
user32.ClipCursor.argtypes = [c_void_p]
user32.ClipCursor.restype = wintypes.BOOL

# 全局快捷键
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL

# SendMessageW 用于 start_window_drag
user32.SendMessageW.argtypes = [wintypes.HWND, c_uint, wintypes.WPARAM, wintypes.LPARAM]
user32.SendMessageW.restype = ctypes.c_long
user32.ReleaseCapture.argtypes = []
user32.ReleaseCapture.restype = wintypes.BOOL
user32.ScreenToClient.argtypes = [wintypes.HWND, c_void_p]
user32.ScreenToClient.restype = wintypes.BOOL

# 定义窗口过程函数类型
WNDPROC = CFUNCTYPE(ctypes.c_long, wintypes.HWND, c_uint, wintypes.WPARAM, wintypes.LPARAM)

# 显示器枚举回调类型
MONITORENUMPROC = CFUNCTYPE(
    wintypes.BOOL, c_void_p, c_void_p, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM
)


class WindowsWindowManager:
    """Windows 窗口管理器具体实现

    重构后不再继承抽象基类 IWindowManager（已移除）。本类作为 Win32 后端，
    被 WindowsWindow 委托调用——所有每窗口方法均以 hwnd 为首参。
    进程级方法（create_message_pump/post_quit_message/get_cursor_position 等）
    由 WindowsSystem 委托调用。

    支持事件冒泡和高 DPI。
    """

    def __init__(self):
        # 设置 DPI 感知（必须在创建窗口之前调用）
        self._setup_dpi_awareness()

        # 初始化 COM（任务栏进度与跳转列表需要 COM 支持）
        # 忽略已初始化的返回值，沿用现有初始化即可
        try:
            ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED)
        except OSError as e:
            logger.warning("CoInitializeEx failed: %s", e)

        self._taskbar_list = None  # 缓存 ITaskbarList3 COM 实例指针

        self._window_procs = {}  # 存储每个窗口的WNDPROC引用，防止GC
        self._class_names = set()  # 已注册的窗口类名
        self._root_components = {}  # {hwnd: root_component} 窗口到根组件的映射
        self._dpi_scale = 1.0  # DPI 缩放比例
        # {hwnd: {"style": int, "ex_style": int, "rect": RECT}} 保存全屏前的状态
        self._fullscreen_state = {}
        self._close_handlers = {}  # {hwnd: handler} 窗口关闭处理器
        # {hwnd: {"min_width": int, "min_height": int, "max_width": int, "max_height": int}}
        self._size_constraints = {}
        self._cursor_overrides = {}  # {hwnd: cursor_type} 窗口的光标覆盖设置
        self._ime_cursor_cache = {}  # {hwnd: (x_physical, y_physical, w_physical, h_physical)} 缓存 IME 光标区域
        self._ime_caret_created = set()  # 已创建不可见 caret 的窗口集合

        # IME 状态追踪 {hwnd: bool}
        self._ime_allowed = {}
        # IME 输入目的 {hwnd: ImePurpose}
        self._ime_purpose = {}

        # ✅ 窗口自定义缩放因子映射 {hwnd: scale_factor}
        self._window_scales = {}

        # ✅ 标题栏可见性追踪 {hwnd: bool}
        self._title_bar_visible = {}

        # ✅ 多屏 / DPI / 拖拽 / 拖放状态追踪
        self._drag_regions = {}        # {hwnd: List[Rect]} 可拖拽区域（逻辑像素，客户区坐标）
        self._file_drop_enabled = {}   # {hwnd: bool}
        self._current_dpi = {}         # {hwnd: int} 当前 DPI（用于检测变化）
        self._last_monitor = {}       # {hwnd: HMONITOR} 上次所在显示器（用于跨屏检测）

        # ✅ 注意：不再在 __init__ 中设置全局定时器调度器
        # 每个窗口应该在 Window.run() 中设置自己的定时器管理器

    def _setup_dpi_awareness(self):
        """
        设置 DPI 感知模式
        优先使用 Per-Monitor DPI Aware（Windows 8.1+）
        如果不支持则降级为 System DPI Aware
        """
        try:
            # 尝试设置为 Per-Monitor DPI Aware v2 (Windows 10 1703+)
            # SetProcessDpiAwarenessContext 是 Windows 10 1703+ 的 API
            DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
            user32.SetProcessDpiAwarenessContext.restype = ctypes.c_bool
            user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_int]

            if user32.SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2):
                logger.debug("DPI set to Per-Monitor DPI Aware v2")
                return
        except Exception:
            logger.debug("Per-Monitor DPI Aware v2 failed, trying fallback", exc_info=True)

        if shcore is not None:
            try:
                shcore.SetProcessDpiAwareness.restype = ctypes.c_long
                shcore.SetProcessDpiAwareness.argtypes = [ctypes.c_int]

                result = shcore.SetProcessDpiAwareness(PROCESS_PER_MONITOR_DPI_AWARE)
                if result == 0:
                    logger.debug("DPI set to Per-Monitor DPI Aware")
                    return
            except Exception:
                logger.debug("Per-Monitor DPI Aware failed, trying fallback", exc_info=True)

        try:
            user32.SetProcessDPIAware.restype = ctypes.c_bool
            if user32.SetProcessDPIAware():
                logger.debug("DPI set to System DPI Aware")
        except Exception:
            logger.debug("System DPI Aware failed", exc_info=True)

    def register_root_component(self, hwnd, component):
        """
        注册窗口的根组件

        Args:
            hwnd: 窗口句柄
            component: 根组件（通常是Window对象）
        """
        self._root_components[hwnd] = component

    def get_dpi_scale(self, window_handle: Any = None) -> float:
        """
        获取 DPI 缩放比例（仅包含系统 DPI，不包含自定义缩放）

        Args:
            window_handle: 窗口句柄（可选），用于 Per-Monitor DPI

        Returns:
            DPI 缩放比例（1.0 = 96 DPI, 1.25 = 120 DPI, 1.5 = 144 DPI, 2.0 = 192 DPI）
        """
        try:
            if window_handle:
                # 优先尝试 GetDpiForWindow（Win10 1607+），失败则用 GetDeviceCaps
                try:
                    dpi = user32.GetDpiForWindow(window_handle)
                except (AttributeError, OSError):
                    hdc = user32.GetDC(window_handle)
                    if hdc:
                        dpi = gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
                        user32.ReleaseDC(window_handle, hdc)
                    else:
                        hdc = user32.GetDC(None)
                        dpi = gdi32.GetDeviceCaps(hdc, 88)
                        user32.ReleaseDC(None, hdc)
            else:
                # 获取系统 DPI
                hdc = user32.GetDC(None)
                dpi = gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
                user32.ReleaseDC(None, hdc)

            # 标准 DPI 是 96
            scale = dpi / 96.0
            self._dpi_scale = scale
            return scale
        except Exception:
            logger.warning("Failed to get DPI scale, using cached value %s", self._dpi_scale, exc_info=True)
            return self._dpi_scale

    def get_total_scale(self, window_handle: Any = None) -> float:
        """
        获取总缩放比例（系统 DPI * 自定义缩放）

        Args:
            window_handle: 窗口句柄

        Returns:
            总缩放比例
        """
        system_scale = self.get_dpi_scale(window_handle)

        # 获取自定义缩放因子
        custom_scale = self._window_scales.get(window_handle, 1.0) if window_handle else 1.0

        return system_scale * custom_scale

    def set_scale_factor(self, window_handle: Any, scale: float):
        """
        设置指定窗口的自定义缩放因子

        Args:
            window_handle: 窗口句柄
            scale: 缩放比例
        """
        self._window_scales[window_handle] = scale

    def get_scale_factor(self, window_handle: Any) -> float:
        """
        获取指定窗口的自定义缩放因子

        Args:
            window_handle: 窗口句柄

        Returns:
            缩放比例，默认 1.0
        """
        return self._window_scales.get(window_handle, 1.0)

    def get_refresh_rate(self, window_handle: Any = None) -> int:
        """
        获取屏幕刷新率

        Args:
            window_handle: 窗口句柄（可选），用于获取该窗口所在显示器的刷新率
                          如果为 None，则返回主显示器的刷新率

        Returns:
            刷新率（Hz），例如 60、120、144 等。失败时返回默认值 60

        Example:
            >>> wm = WindowsWindowManager()
            >>> refresh_rate = wm.get_refresh_rate()  # 获取主显示器刷新率
            >>> print(f"刷新率: {refresh_rate} Hz")

            >>> hwnd = wm.create_window("Test", 800, 600)
            >>> refresh_rate = wm.get_refresh_rate(hwnd)  # 获取窗口所在显示器刷新率
        """
        try:
            # 定义 DEVMODE 结构体
            class DEVMODE(Structure):
                _fields_ = [
                    ("dmDeviceName", ctypes.c_wchar * 32),
                    ("dmSpecVersion", wintypes.WORD),
                    ("dmDriverVersion", wintypes.WORD),
                    ("dmSize", wintypes.WORD),
                    ("dmDriverExtra", wintypes.WORD),
                    ("dmFields", wintypes.DWORD),
                    ("dmPosition", ctypes.c_long * 2),
                    ("dmDisplayOrientation", wintypes.DWORD),
                    ("dmDisplayFixedOutput", wintypes.DWORD),
                    ("dmColor", ctypes.c_short),
                    ("dmDuplex", ctypes.c_short),
                    ("dmYResolution", ctypes.c_short),
                    ("dmTTOption", ctypes.c_short),
                    ("dmCollate", ctypes.c_short),
                    ("dmFormName", ctypes.c_wchar * 32),
                    ("dmLogPixels", wintypes.WORD),
                    ("dmBitsPerPel", wintypes.DWORD),
                    ("dmPelsWidth", wintypes.DWORD),
                    ("dmPelsHeight", wintypes.DWORD),
                    ("dmDisplayFlags", wintypes.DWORD),
                    ("dmDisplayFrequency", wintypes.DWORD),  # ← 刷新率字段
                    ("dmICMMethod", wintypes.DWORD),
                    ("dmICMIntent", wintypes.DWORD),
                    ("dmMediaType", wintypes.DWORD),
                    ("dmDitherType", wintypes.DWORD),
                    ("dmReserved1", wintypes.DWORD),
                    ("dmReserved2", wintypes.DWORD),
                    ("dmPanningWidth", wintypes.DWORD),
                    ("dmPanningHeight", wintypes.DWORD),
                ]

            dev_mode = DEVMODE()
            dev_mode.dmSize = ctypes.sizeof(DEVMODE)

            if window_handle:
                # 获取窗口所在的显示器
                monitor = user32.MonitorFromWindow(
                    window_handle,
                    MONITOR_DEFAULTTONEAREST,  # 返回最近的显示器
                )

                if monitor:
                    # 获取显示器信息
                    class MONITORINFOEX(Structure):
                        _fields_ = [
                            ("cbSize", wintypes.DWORD),
                            ("rcMonitor", wintypes.RECT),
                            ("rcWork", wintypes.RECT),
                            ("dwFlags", wintypes.DWORD),
                            ("szDevice", ctypes.c_wchar * 32),
                        ]

                    monitor_info = MONITORINFOEX()
                    monitor_info.cbSize = ctypes.sizeof(MONITORINFOEX)

                    if user32.GetMonitorInfoW(monitor, byref(monitor_info)):
                        device_name = monitor_info.szDevice

                        # 使用 EnumDisplaySettings 获取显示设置
                        result = windll.user32.EnumDisplaySettingsW(
                            device_name,
                            -1,  # ENUM_CURRENT_SETTINGS - 当前设置
                            byref(dev_mode),
                        )

                        if result and dev_mode.dmDisplayFrequency > 0:
                            return int(dev_mode.dmDisplayFrequency)

            # 如果没有窗口句柄或获取失败，尝试获取主显示器
            result = windll.user32.EnumDisplaySettingsW(
                None,  # NULL - 主显示器
                -1,  # ENUM_CURRENT_SETTINGS
                byref(dev_mode),
            )

            if result and dev_mode.dmDisplayFrequency > 0:
                return int(dev_mode.dmDisplayFrequency)

            # 默认返回 60 Hz
            return 60

        except Exception as e:
            logger.warning("Failed to get refresh rate: %s", e)
            return 60  # 失败时返回默认值

    def set_ime_cursor_area(self, hwnd, x: float, y: float, width: float, height: float):
        """
        设置 IME 光标区域，参考 Qt 的实现方案

        Qt 方案:
        - Composition: CFS_FORCE_POSITION — 强制在 ptCurrentPos 显示
        - Candidate: CFS_EXCLUDE — 候选窗口避开 rcArea 区域（显示在下方）
        - 创建不可见 caret，部分中文输入法依赖 caret 位置定位窗口

        Args:
            hwnd: 窗口句柄
            x: 光标区域左上角 x（客户区坐标，逻辑像素）
            y: 光标区域左上角 y（客户区坐标，逻辑像素）
            width: 光标区域宽度（逻辑像素）
            height: 光标区域高度（逻辑像素）
        """
        try:
            dpi_scale = self.get_dpi_scale(hwnd)
            x_physical = int(x * dpi_scale)
            y_physical = int(y * dpi_scale)
            w_physical = max(1, int(width * dpi_scale))
            h_physical = max(1, int(height * dpi_scale))

            self._ime_cursor_cache[hwnd] = (x_physical, y_physical, w_physical, h_physical)

            self._create_ime_caret(hwnd, x_physical, y_physical, h_physical)
            self._apply_ime_position_sync(hwnd)
        except Exception:
            pass

    def _create_ime_caret(self, hwnd, x: int, y: int, h: int):
        """创建不可见 caret，参考 Qt 实现：部分中文输入法依赖 caret 定位窗口"""
        try:
            if hwnd not in self._ime_caret_created:
                bmp_data = ctypes.c_uint32(0)
                transparent_bmp = windll.gdi32.CreateBitmap(2, 2, 1, 1, ctypes.byref(bmp_data))
                if transparent_bmp:
                    created = windll.user32.CreateCaret(hwnd, transparent_bmp, 0, 0)
                    if created:
                        self._ime_caret_created.add(hwnd)
            windll.user32.SetCaretPos(x, y + h)
            windll.user32.ShowCaret(hwnd)
        except Exception:
            pass

    def _apply_ime_position_sync(self, hwnd):
        """同步设置 IME 组合窗口和候选窗口位置，参考 Qt 方案"""
        from ctypes.wintypes import POINT
        from ctypes.wintypes import RECT as WIN_RECT

        cached = self._ime_cursor_cache.get(hwnd)
        if not cached:
            return

        x, y, w, h = cached

        himc = windll.imm32.ImmGetContext(hwnd)
        if not himc:
            return

        try:

            class COMPOSITIONFORM(Structure):
                _fields_ = [("dwStyle", c_uint), ("ptCurrentPos", POINT), ("rcArea", WIN_RECT)]

            comp_form = COMPOSITIONFORM()
            comp_form.dwStyle = 0x0020  # CFS_FORCE_POSITION: 强制在指定位置显示
            comp_form.ptCurrentPos = POINT(x, y + h)
            comp_form.rcArea = WIN_RECT(x, y, x + w, y + h)
            windll.imm32.ImmSetCompositionWindow(himc, byref(comp_form))

            class CANDIDATEFORM(Structure):
                _fields_ = [("dwIndex", c_uint), ("dwStyle", c_uint), ("ptCurrentPos", POINT), ("rcArea", WIN_RECT)]

            cand_form = CANDIDATEFORM()
            cand_form.dwIndex = 0
            cand_form.dwStyle = 0x0001  # CFS_EXCLUDE: 候选窗口避开 rcArea
            cand_form.ptCurrentPos = POINT(x, y + h)
            cand_form.rcArea = WIN_RECT(x, y, x + w, y + h)
            windll.imm32.ImmSetCandidateWindow(himc, byref(cand_form))
        finally:
            windll.imm32.ImmReleaseContext(hwnd, himc)

    def set_ime_allowed(self, hwnd, allowed: bool):
        """
        启用或禁用 IME 输入，与 winit 的 set_ime_allowed 接口保持一致

        Args:
            hwnd: 窗口句柄
            allowed: True 启用 IME，False 禁用 IME
        """
        self._ime_allowed[hwnd] = allowed

        if allowed:
            windll.imm32.ImmAssociateContextEx(hwnd, None, 0x0010)
        else:
            windll.imm32.ImmAssociateContextEx(hwnd, None, 0)

    def set_ime_purpose(self, hwnd, purpose: ImePurpose):
        """
        设置 IME 输入目的，与 winit 的 set_ime_purpose 接口保持一致

        Args:
            hwnd: 窗口句柄
            purpose: IME 输入目的（NORMAL / PASSWORD / TERMINAL）
        """
        self._ime_purpose[hwnd] = purpose

        if purpose == ImePurpose.PASSWORD:
            self.set_ime_allowed(hwnd, False)
        else:
            self.set_ime_allowed(hwnd, True)

    def minimize_window(self, window_handle: Any):
        """
        最小化窗口

        Args:
            window_handle: 窗口句柄
        """
        user32.ShowWindow(window_handle, SW_MINIMIZE)

    def maximize_window(self, window_handle: Any):
        """
        最大化窗口

        Args:
            window_handle: 窗口句柄
        """
        user32.ShowWindow(window_handle, SW_MAXIMIZE)

    def restore_window(self, window_handle: Any):
        """
        恢复窗口（从最小化/最大化状态恢复）

        Args:
            window_handle: 窗口句柄
        """
        user32.ShowWindow(window_handle, SW_RESTORE)

    def is_window_visible(self, window_handle: Any) -> bool:
        """
        检查窗口是否可见

        Args:
            window_handle: 窗口句柄

        Returns:
            如果窗口可见返回 True，否则返回 False
        """
        return user32.IsWindowVisible(window_handle) != 0

    def is_window_minimized(self, window_handle: Any) -> bool:
        """
        检查窗口是否最小化

        Args:
            window_handle: 窗口句柄

        Returns:
            如果窗口最小化返回 True，否则返回 False
        """
        style = _GetWindowLong(window_handle, GWL_STYLE)
        return (style & WS_MINIMIZE) != 0

    def is_window_maximized(self, window_handle: Any) -> bool:
        """
        检查窗口是否最大化

        Args:
            window_handle: 窗口句柄

        Returns:
            如果窗口最大化返回 True，否则返回 False
        """
        # 使用 GetWindowLong 获取窗口样式
        style = _GetWindowLong(window_handle, GWL_STYLE)
        return (style & WS_MAXIMIZE) != 0

    def enter_fullscreen(self, window_handle: Any):
        """
        进入全屏模式（安全的全屏实现）

        Args:
            window_handle: 窗口句柄
        """
        # 如果已经在全屏模式，不重复操作
        if window_handle in self._fullscreen_state:
            logger.debug("Already in fullscreen")
            return

        # 保存当前窗口状态
        style = _GetWindowLong(window_handle, GWL_STYLE)
        ex_style = _GetWindowLong(window_handle, GWL_EXSTYLE)

        rect = wintypes.RECT()
        user32.GetWindowRect(window_handle, byref(rect))

        # 保存状态
        self._fullscreen_state[window_handle] = {"style": style, "ex_style": ex_style, "rect": rect}

        logger.debug(
            "Fullscreen saved: pos=(%s,%s) size=%sx%s",
            rect.left,
            rect.top,
            rect.right - rect.left,
            rect.bottom - rect.top,
        )

        screen_width = user32.GetSystemMetrics(0)
        screen_height = user32.GetSystemMetrics(1)

        logger.debug("Fullscreen screen size: %sx%s", screen_width, screen_height)

        # 第1步：移除窗口装饰样式，只保留 WS_POPUP
        logger.debug("Fullscreen step 1: Setting WS_POPUP style")
        new_style = 0x80000000  # WS_POPUP
        _SetWindowLong(window_handle, GWL_STYLE, new_style)
        _SetWindowLong(window_handle, GWL_EXSTYLE, 0)

        # 第2步：设置窗口位置和大小为整个屏幕，并置顶
        logger.debug("Fullscreen step 2: Setting fullscreen position")
        user32.SetWindowPos(
            window_handle,
            HWND_TOPMOST,
            0,
            0,
            screen_width,
            screen_height,
            0x0040,  # SWP_SHOWWINDOW
        )

        # 第3步：显示并更新窗口
        logger.debug("Fullscreen step 3: Showing and updating window")
        user32.ShowWindow(window_handle, 3)  # SW_MAXIMIZE
        user32.UpdateWindow(window_handle)

        logger.debug("Fullscreen activated successfully")

    def exit_fullscreen(self, window_handle: Any):
        """
        退出全屏模式

        Args:
            window_handle: 窗口句柄
        """
        # 如果不在全屏模式，不操作
        if window_handle not in self._fullscreen_state:
            logger.debug("Not in fullscreen")
            return

        logger.debug("Restoring from fullscreen...")

        try:
            # 恢复之前的状态
            state = self._fullscreen_state.pop(window_handle)

            rect = state["rect"]
            width = rect.right - rect.left
            height = rect.bottom - rect.top

            logger.debug("Exit fullscreen target: pos=(%s,%s) size=%sx%s", rect.left, rect.top, width, height)

            logger.debug("Exit fullscreen step 1: Restoring window state")
            user32.ShowWindow(window_handle, 9)

            import time

            time.sleep(0.05)

            # 检查全屏前是否处于置顶状态，退出时保留
            WS_EX_TOPMOST = 0x00000008
            was_topmost = (state["ex_style"] & WS_EX_TOPMOST) != 0
            insert_after = HWND_TOPMOST if was_topmost else HWND_NOTOPMOST
            logger.debug("Exit fullscreen: was_topmost=%s", was_topmost)

            logger.debug("Exit fullscreen step 2: Setting position and size")
            result = user32.SetWindowPos(
                window_handle, insert_after, rect.left, rect.top, width, height, 0x0040 | 0x0020
            )

            if result == 0:
                error_code = windll.kernel32.GetLastError()
                logger.error("Exit fullscreen SetWindowPos failed: %s", error_code)
            else:
                logger.debug("Exit fullscreen SetWindowPos succeeded")

            # 第3步：现在恢复窗口样式
            logger.debug("Exit fullscreen step 3: Restoring window styles")
            _SetWindowLong(window_handle, GWL_STYLE, state["style"])
            _SetWindowLong(window_handle, GWL_EXSTYLE, state["ex_style"])

            # 第4步：再次设置位置和大小（确保生效）
            logger.debug("Exit fullscreen step 4: Re-applying position and size")
            user32.SetWindowPos(
                window_handle,
                insert_after,
                rect.left,
                rect.top,
                width,
                height,
                0x0040 | 0x0020,  # SWP_SHOWWINDOW | SWP_FRAMECHANGED
            )

            # 验证窗口是否真的恢复了
            new_rect = wintypes.RECT()
            user32.GetWindowRect(window_handle, byref(new_rect))
            actual_width = new_rect.right - new_rect.left
            actual_height = new_rect.bottom - new_rect.top
            logger.debug(
                "Exit fullscreen actual: pos=(%s,%s) size=%sx%s",
                new_rect.left,
                new_rect.top,
                actual_width,
                actual_height,
            )

            # 第5步：更新窗口
            logger.debug("Exit fullscreen step 5: Updating window")
            user32.UpdateWindow(window_handle)

            # 强制重绘
            logger.debug("Exit fullscreen: Forcing redraw")
            user32.InvalidateRect(window_handle, None, 1)
            user32.RedrawWindow(window_handle, None, None, 0x0400 | 0x0100 | 0x0001)

            logger.debug("Exit fullscreen success")
        except Exception as e:
            logger.exception("Exit fullscreen error: %s", e)

    def is_fullscreen(self, window_handle: Any) -> bool:
        """
        检查窗口是否处于全屏模式

        Args:
            window_handle: 窗口句柄

        Returns:
            如果窗口全屏返回 True，否则返回 False
        """
        return window_handle in self._fullscreen_state

    def set_window_opacity(self, window_handle: Any, opacity: float) -> bool:
        """
        设置窗口透明度

        Args:
            window_handle: 窗口句柄
            opacity: 透明度 (0.0-1.0)，1.0 为完全不透明，0.0 为完全透明

        Returns:
            是否成功
        """
        if not 0.0 <= opacity <= 1.0:
            raise ValueError("Opacity must be between 0.0 and 1.0")

        try:
            # 获取当前扩展样式
            ex_style = _GetWindowLong(window_handle, GWL_EXSTYLE)

            # 添加 WS_EX_LAYERED 样式（如果还没有）
            if not (ex_style & WS_EX_LAYERED):
                _SetWindowLong(window_handle, GWL_EXSTYLE, ex_style | WS_EX_LAYERED)

            # 设置透明度 (0-255)
            alpha = int(opacity * 255)
            result = user32.SetLayeredWindowAttributes(
                window_handle,
                0,  # crKey - 颜色键（不使用）
                alpha,  # bAlpha - 透明度
                LWA_ALPHA,  # 使用 Alpha 通道
            )

            if result:
                logger.debug("Window opacity set to %.2f (%s/255)", opacity, alpha)
            else:
                error_code = windll.kernel32.GetLastError()
                logger.error("Failed to set window opacity: %s", error_code)

            return result != 0
        except Exception as e:
            logger.error("Window opacity error: %s", e)
            return False

    def get_window_opacity(self, window_handle: Any) -> float:
        """
        获取窗口透明度

        Args:
            window_handle: 窗口句柄

        Returns:
            透明度值 (0.0-1.0)，失败返回 1.0
        """
        try:
            flags = wintypes.DWORD()
            color_key = wintypes.COLORREF()
            alpha = wintypes.BYTE()

            result = user32.GetLayeredWindowAttributes(window_handle, byref(color_key), byref(alpha), byref(flags))

            if result and (flags.value & LWA_ALPHA):
                opacity = alpha.value / 255.0
                return opacity
            else:
                return 1.0  # 默认不透明
        except Exception as e:
            logger.error("Error getting window opacity: %s", e)
            return 1.0

    def set_window_topmost(self, window_handle: Any, topmost: bool = True):
        """
        设置窗口置顶

        参考 Qt 和 Microsoft PowerToys 的实现：
        1. 先显式设置/清除 WS_EX_TOPMOST 扩展样式（通过 _SetWindowLong）
        2. 再调用 SetWindowPos 调整 Z-order

        Args:
            window_handle: 窗口句柄
            topmost: True 为置顶，False 为取消置顶
        """
        WS_EX_TOPMOST = 0x00000008

        ex_style = _GetWindowLong(window_handle, GWL_EXSTYLE)
        if topmost:
            ex_style |= WS_EX_TOPMOST
        else:
            ex_style &= ~WS_EX_TOPMOST
        _SetWindowLong(window_handle, GWL_EXSTYLE, ex_style)

        hwnd_insert_after = HWND_TOPMOST if topmost else HWND_NOTOPMOST

        result = user32.SetWindowPos(
            window_handle,
            hwnd_insert_after,
            0,
            0,
            0,
            0,
            0x0001 | 0x0002 | 0x0010,  # SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
        )

        if result:
            status = "topmost" if topmost else "normal"
            logger.debug("Window topmost set to %s", status)
        else:
            error_code = windll.kernel32.GetLastError()
            logger.error("Failed to set window topmost: %s", error_code)

    def is_window_topmost(self, window_handle: Any) -> bool:
        """
        检查窗口是否置顶

        Args:
            window_handle: 窗口句柄

        Returns:
            如果窗口置顶返回 True，否则返回 False
        """
        try:
            ex_style = _GetWindowLong(window_handle, GWL_EXSTYLE)
            # WS_EX_TOPMOST = 0x00000008
            return (ex_style & 0x00000008) != 0
        except Exception as e:
            logger.error("Error checking window topmost: %s", e)
            return False

    def set_title_bar_visible(self, window_handle: Any, visible: bool):
        """
        设置窗口标题栏是否可见

        通过修改窗口样式实现：
        - 隐藏标题栏：移除 WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX，
          保留 WS_THICKFRAME（允许调整大小）和 WS_OVERLAPPED 基础样式
        - 显示标题栏：恢复 WS_OVERLAPPEDWINDOW 完整样式

        Args:
            window_handle: 窗口句柄
            visible: True 显示标题栏，False 隐藏标题栏
        """
        # 窗口样式常量
        WS_CAPTION = 0x00C00000
        WS_THICKFRAME = 0x00040000
        WS_SYSMENU = 0x00080000
        WS_MINIMIZEBOX = 0x00020000
        WS_MAXIMIZEBOX = 0x00010000

        current_style = _GetWindowLong(window_handle, GWL_STYLE)

        if visible:
            # 恢复标题栏：添加 WS_OVERLAPPEDWINDOW 的所有组成部分
            new_style = current_style | (WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX)
            self._title_bar_visible[window_handle] = True
        else:
            # 隐藏标题栏：移除标题栏相关样式，保留 WS_THICKFRAME 以支持调整大小
            new_style = current_style & ~(WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX)
            new_style |= WS_THICKFRAME  # 确保可调整大小
            self._title_bar_visible[window_handle] = False

        _SetWindowLong(window_handle, GWL_STYLE, new_style)

        # 通知 Windows 窗口框架已改变，需要重新计算非客户区
        # SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_FRAMECHANGED | SWP_NOACTIVATE
        user32.SetWindowPos(window_handle, None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0020 | 0x0010)

        # 强制重绘
        user32.InvalidateRect(window_handle, None, 1)

        status = "visible" if visible else "hidden"
        logger.debug("Title bar set to %s", status)

    def is_title_bar_visible(self, window_handle: Any) -> bool:
        """
        检查窗口标题栏是否可见

        Args:
            window_handle: 窗口句柄

        Returns:
            如果标题栏可见返回 True，否则返回 False
        """
        # 优先从缓存中获取
        if (result := self._title_bar_visible.get(window_handle)) is not None:
            return result

        # 默认认为标题栏可见（标准窗口样式）
        WS_CAPTION = 0x00C00000
        try:
            style = _GetWindowLong(window_handle, GWL_STYLE)
            return (style & WS_CAPTION) != 0
        except Exception as e:
            logger.error("Error checking title bar visibility: %s", e)
            return True

    # === 显示器管理 ===

    def get_monitors(self) -> List[MonitorInfo]:
        """枚举所有显示器

        通过 EnumDisplayMonitors + GetMonitorInfoW 获取所有显示器的信息，
        并补充 Per-Monitor DPI 与刷新率。

        Returns:
            显示器信息列表（主显示器可能不在首位）
        """
        monitors: List[MonitorInfo] = []

        def _enum_proc(hmon, hdc, lprect, lparam):
            info = self._build_monitor_info(hmon)
            if info is not None:
                monitors.append(info)
            return 1  # 继续枚举

        # ✅ 关键：将 CFUNCTYPE 实例赋值给局部变量 cb，防止枚举过程中被 GC
        cb = MONITORENUMPROC(_enum_proc)
        user32.EnumDisplayMonitors(None, None, cb, 0)
        return monitors

    def get_monitor_info(self, monitor_handle: Any) -> Optional[MonitorInfo]:
        """获取指定显示器信息"""
        if not monitor_handle:
            return None
        return self._build_monitor_info(monitor_handle)

    def get_window_monitor(self, window_handle: Any) -> Optional[MonitorInfo]:
        """获取窗口所在显示器"""
        if not window_handle:
            return None
        hmon = user32.MonitorFromWindow(window_handle, MONITOR_DEFAULTTONEAREST)
        if not hmon:
            return None
        return self._build_monitor_info(hmon)

    def move_window_to_monitor(self, window_handle: Any, monitor_handle: Any) -> bool:
        """将窗口移动到指定显示器

        保持窗口在源工作区的相对位置比例，迁移到目标工作区的对应位置。
        若目标显示器 DPI 不同，由系统发送 WM_DPICHANGED 触发重布局。
        """
        if not window_handle or not monitor_handle:
            return False
        target = self._build_monitor_info(monitor_handle)
        if target is None:
            return False

        # 源工作区相对位置比例迁移到目标工作区
        src = self.get_window_monitor(window_handle)
        cur_rect = wintypes.RECT()
        user32.GetWindowRect(window_handle, byref(cur_rect))
        cur_w = max(1, cur_rect.right - cur_rect.left)
        cur_h = max(1, cur_rect.bottom - cur_rect.top)

        if src and src.work_rect.width > 0 and src.work_rect.height > 0:
            rel_x = (cur_rect.left - src.work_rect.x) / src.work_rect.width
            rel_y = (cur_rect.top - src.work_rect.y) / src.work_rect.height
            new_x = int(target.work_rect.x + rel_x * target.work_rect.width)
            new_y = int(target.work_rect.y + rel_y * target.work_rect.height)
        else:
            new_x = target.work_rect.x
            new_y = target.work_rect.y

        # 确保不超出目标工作区
        new_x = max(target.work_rect.x, min(new_x, target.work_rect.right - cur_w))
        new_y = max(target.work_rect.y, min(new_y, target.work_rect.bottom - cur_h))

        user32.SetWindowPos(
            window_handle,
            None,
            new_x,
            new_y,
            cur_w,
            cur_h,
            SWP_NOZORDER | SWP_NOACTIVATE,
        )
        self._last_monitor[window_handle] = monitor_handle
        return True

    def _build_monitor_info(self, hmon) -> Optional[MonitorInfo]:
        """从 HMONITOR 构造 MonitorInfo（含 DPI / 主屏标志 / 设备名 / 刷新率）"""
        if not hmon:
            return None

        mi = MONITORINFOEXW()
        mi.cbSize = sizeof(MONITORINFOEXW)
        if not user32.GetMonitorInfoW(hmon, byref(mi)):
            return None

        # MONITORINFOF_PRIMARY = 1
        is_primary = (mi.dwFlags & 1) != 0
        monitor_rect = Rect(
            mi.rcMonitor.left,
            mi.rcMonitor.top,
            mi.rcMonitor.right,
            mi.rcMonitor.bottom,
        )
        work_rect = Rect(
            mi.rcWork.left,
            mi.rcWork.top,
            mi.rcWork.right,
            mi.rcWork.bottom,
        )

        # DPI（shcore 可用则查 Per-Monitor DPI）
        dpi_scale = 1.0
        if shcore is not None:
            dpi_x = c_uint(0)
            dpi_y = c_uint(0)
            # MDT_EFFECTIVE_DPI = 0
            try:
                if shcore.GetDpiForMonitor(hmon, 0, byref(dpi_x), byref(dpi_y)) == 0:
                    dpi_scale = dpi_x.value / 96.0
            except Exception:
                logger.debug("GetDpiForMonitor failed", exc_info=True)

        # 刷新率
        refresh_rate = self._get_monitor_refresh_rate(mi.szDevice)

        return MonitorInfo(
            handle=hmon,
            name=mi.szDevice,
            is_primary=is_primary,
            work_rect=work_rect,
            monitor_rect=monitor_rect,
            dpi_scale=dpi_scale,
            refresh_rate=refresh_rate,
        )

    def _get_monitor_refresh_rate(self, device_name: str) -> int:
        """通过 EnumDisplaySettingsW 获取指定设备刷新率

        Args:
            device_name: 设备名（如 \\\\.\\DISPLAY1），空字符串表示主显示器

        Returns:
            刷新率（Hz），失败返回 60
        """
        try:

            class DEVMODE(Structure):
                _fields_ = [
                    ("dmDeviceName", c_wchar * 32),
                    ("dmSpecVersion", wintypes.WORD),
                    ("dmDriverVersion", wintypes.WORD),
                    ("dmSize", wintypes.WORD),
                    ("dmDriverExtra", wintypes.WORD),
                    ("dmFields", wintypes.DWORD),
                    ("dmPosition", c_long * 2),
                    ("dmDisplayOrientation", wintypes.DWORD),
                    ("dmDisplayFixedOutput", wintypes.DWORD),
                    ("dmColor", c_short),
                    ("dmDuplex", c_short),
                    ("dmYResolution", c_short),
                    ("dmTTOption", c_short),
                    ("dmCollate", c_short),
                    ("dmFormName", c_wchar * 32),
                    ("dmLogPixels", wintypes.WORD),
                    ("dmBitsPerPel", wintypes.DWORD),
                    ("dmPelsWidth", wintypes.DWORD),
                    ("dmPelsHeight", wintypes.DWORD),
                    ("dmDisplayFlags", wintypes.DWORD),
                    ("dmDisplayFrequency", wintypes.DWORD),
                ]

            dev_mode = DEVMODE()
            dev_mode.dmSize = sizeof(DEVMODE)

            # ENUM_CURRENT_SETTINGS = -1
            result = windll.user32.EnumDisplaySettingsW(
                device_name if device_name else None, -1, byref(dev_mode)
            )
            if result and dev_mode.dmDisplayFrequency > 0:
                return int(dev_mode.dmDisplayFrequency)
        except Exception as e:
            logger.warning("Failed to get monitor refresh rate: %s", e)
        return 60

    def set_close_handler(self, window_handle: Any, handler: Callable[[], bool]):
        """
        设置窗口关闭处理器

        Args:
            window_handle: 窗口句柄
            handler: 关闭处理函数，返回 True 允许关闭，False 阻止关闭

        Example:
            def on_close():
                if has_unsaved_changes():
                    return show_confirm_dialog("确定要关闭吗？")
                return True

            wm.set_close_handler(hwnd, on_close)
        """
        self._close_handlers[window_handle] = handler
        logger.debug("Close handler registered for window %s", window_handle)

    def remove_close_handler(self, window_handle: Any):
        """
        移除窗口关闭处理器

        Args:
            window_handle: 窗口句柄
        """
        if window_handle in self._close_handlers:
            del self._close_handlers[window_handle]
            logger.debug("Close handler removed for window %s", window_handle)

    def set_window_size_constraints(
        self, window_handle: Any, min_width: int = 0, min_height: int = 0, max_width: int = 0, max_height: int = 0
    ):
        """
        设置窗口大小约束

        Args:
            window_handle: 窗口句柄
            min_width: 最小宽度（0 表示无限制）
            min_height: 最小高度（0 表示无限制）
            max_width: 最大宽度（0 表示无限制）
            max_height: 最大高度（0 表示无限制）
        """
        self._size_constraints[window_handle] = {
            "min_width": max(0, min_width),
            "min_height": max(0, min_height),
            "max_width": max(0, max_width),
            "max_height": max(0, max_height),
        }
        logger.debug(
            "Window size constraints set for window %s: min=%sx%s, max=%sx%s",
            window_handle,
            min_width,
            min_height,
            max_width,
            max_height,
        )

    def clear_window_size_constraints(self, window_handle: Any):
        """
        清除窗口大小约束

        Args:
            window_handle: 窗口句柄
        """
        if window_handle in self._size_constraints:
            del self._size_constraints[window_handle]
            logger.debug(
                "Window size constraints cleared for window %s",
                window_handle,
            )

    # === 无边框拖拽 ===

    def start_window_drag(self, window_handle: Any):
        """启动无边框窗口拖拽

        通过 ReleaseCapture + SendMessage(WM_NCLBUTTONDOWN, HTCAPTION) 实现，
        调用后由系统接管鼠标拖拽流程，窗口跟随鼠标移动。
        应在自定义标题栏组件的 MOUSE_DOWN 事件中调用。
        """
        if not window_handle:
            return
        user32.ReleaseCapture()
        user32.SendMessageW(window_handle, WM_NCLBUTTONDOWN, HTCAPTION, 0)

    def set_drag_region(self, window_handle: Any, rects: List[Rect]):
        """设置可拖拽区域

        在指定矩形区域内，WM_NCHITTEST 返回 HTCAPTION，使窗口可被拖动。
        通常用于无边框窗口的自定义标题栏。

        Args:
            window_handle: 窗口句柄
            rects: 可拖拽矩形列表（逻辑像素，客户区坐标）
        """
        self._drag_regions[window_handle] = list(rects) if rects else []

    def clear_drag_region(self, window_handle: Any):
        """清除可拖拽区域"""
        self._drag_regions.pop(window_handle, None)

    # === 窗口状态持久化 ===

    def save_window_state(self, window_handle: Any) -> Optional[WindowState]:
        """保存窗口状态快照

        包含位置、尺寸、最大化/最小化状态，可用于应用退出时持久化。

        Args:
            window_handle: 窗口句柄

        Returns:
            窗口状态快照，失败返回 None
        """
        if not window_handle:
            return None
        wp = WINDOWPLACEMENT()
        wp.length = sizeof(WINDOWPLACEMENT)
        if not user32.GetWindowPlacement(window_handle, byref(wp)):
            return None
        r = wp.rcNormalPosition
        return WindowState(
            x=r.left,
            y=r.top,
            width=r.right - r.left,
            height=r.bottom - r.top,
            show_state=int(wp.showCmd),
            flags=int(wp.flags),
        )

    def restore_window_state(self, window_handle: Any, state: WindowState) -> bool:
        """恢复窗口状态

        Args:
            window_handle: 窗口句柄
            state: save_window_state 返回的状态快照

        Returns:
            恢复成功返回 True，失败返回 False
        """
        if not window_handle or state is None:
            return False
        wp = WINDOWPLACEMENT()
        wp.length = sizeof(WINDOWPLACEMENT)
        wp.showCmd = state.show_state if state.show_state else 1  # SW_RESTORE=1
        wp.flags = state.flags
        wp.rcNormalPosition = wintypes.RECT(
            state.x,
            state.y,
            state.x + state.width,
            state.y + state.height,
        )
        return bool(user32.SetWindowPlacement(window_handle, byref(wp)))

    # === 全局光标控制 ===

    def set_cursor_position(self, x: int, y: int):
        """设置全局光标位置

        Args:
            x: 屏幕横坐标（物理像素）
            y: 屏幕纵坐标（物理像素）
        """
        user32.SetCursorPos(int(x), int(y))

    def set_cursor_visible(self, visible: bool):
        """设置光标全局可见性

        内部使用计数器，多次调用会累积。窗口失焦时应主动恢复可见。

        Args:
            visible: True 显示光标，False 隐藏光标
        """
        user32.ShowCursor(bool(visible))

    def clip_cursor(self, rect: Optional[Rect] = None):
        """裁剪光标到指定矩形

        Args:
            rect: 裁剪矩形（物理像素，屏幕坐标），None 解除裁剪
        """
        if rect is None:
            user32.ClipCursor(None)
        else:
            r = wintypes.RECT(
                int(rect.x), int(rect.y), int(rect.right), int(rect.bottom)
            )
            user32.ClipCursor(byref(r))

    # === 拖放 ===

    def enable_file_drop(self, window_handle: Any, enabled: bool = True):
        """启用或禁用文件拖放

        启用后，从外部拖入文件会触发 DROP_FILES 事件。

        Args:
            window_handle: 窗口句柄
            enabled: True 启用，False 禁用
        """
        if not window_handle:
            return
        shell32.DragAcceptFiles(window_handle, bool(enabled))
        self._file_drop_enabled[window_handle] = bool(enabled)

    def focus_window(self, window_handle: Any):
        """
        将焦点设置到窗口

        Args:
            window_handle: 窗口句柄
        """
        # 如果窗口最小化，先恢复
        if self.is_window_minimized(window_handle):
            self.restore_window(window_handle)

        # 设置前台窗口
        result = user32.SetForegroundWindow(window_handle)

        if result:
            logger.debug("Focus set to window %s", window_handle)
        else:
            # SetForegroundWindow 可能因权限问题失败，尝试其他方法
            user32.ShowWindow(window_handle, SW_RESTORE)
            user32.BringWindowToTop(window_handle)
            logger.debug("Attempted to focus window %s", window_handle)

    def has_focus(self, window_handle: Any) -> bool:
        """
        检查窗口是否有焦点

        Args:
            window_handle: 窗口句柄

        Returns:
            如果窗口有焦点返回 True，否则返回 False
        """
        try:
            # 获取当前前景窗口
            foreground = user32.GetForegroundWindow()
            return foreground == window_handle
        except Exception as e:
            logger.error("Error checking focus: %s", e)
            return False

    def create_window(
        self, title: str, width: int, height: int, x: int = 100, y: int = 100, icon_path: Optional[str] = None
    ) -> Any:
        """
        创建窗口（初始不可见，需要调用 show_window 显示）

        Args:
            title: 窗口标题
            width: 窗口宽度（逻辑像素）
            height: 窗口高度（逻辑像素）
            x: 窗口 x 坐标（默认 100）
            y: 窗口 y 坐标（默认 100）
            icon_path: 图标文件路径（可选），支持 .ico 文件
        """
        class_name = "PythonGUIWindow"

        # 注册窗口类（如果尚未注册）
        if class_name not in self._class_names:
            self.register_window_class(class_name, icon_path=icon_path)
        elif icon_path:
            # 如果已经注册但提供了新图标，重新注册
            logger.debug("Window class already registered, icon will be set after creation")

        # 【关键】不使用 WS_VISIBLE，避免窗口创建后立即接收事件
        style = WS_OVERLAPPEDWINDOW  # | WS_VISIBLE

        # ✅ 恢复：不使用 WS_EX_COMPOSITED
        ex_style = 0

        # ✅ 将逻辑像素转换为物理像素（平台层负责 DPI 转换）
        dpi_scale = self.get_dpi_scale()
        physical_width = int(width * dpi_scale)
        physical_height = int(height * dpi_scale)

        hwnd = user32.CreateWindowExW(
            ex_style,  # dwExStyle
            class_name,  # lpClassName
            title,  # lpWindowName
            style,  # dwStyle
            x if x is not None else CW_USEDEFAULT,
            y if y is not None else CW_USEDEFAULT,
            physical_width,  # nWidth (物理像素)
            physical_height,  # nHeight (物理像素)
            None,  # hWndParent
            None,  # hMenu
            kernel32.GetModuleHandleW(None),  # hInstance
            None,  # lpParam
        )

        if not hwnd:
            raise RuntimeError(f"Failed to create window: {kernel32.GetLastError()}")

        # 如果窗口类已存在但提供了图标，在创建后设置
        if icon_path and class_name in self._class_names:
            self.set_icon(hwnd, icon_path)

        return hwnd

    def destroy_window(self, window_handle: Any):
        """销毁窗口"""
        user32.DestroyWindow(window_handle)

    def show_window(self, window_handle: Any):
        """显示窗口"""
        user32.ShowWindow(window_handle, SW_SHOW)
        user32.UpdateWindow(window_handle)

    def hide_window(self, window_handle: Any):
        """隐藏窗口"""
        user32.ShowWindow(window_handle, 0)  # SW_HIDE

    def set_window_title(self, window_handle: Any, title: str):
        """设置窗口标题"""
        user32.SetWindowTextW(window_handle, title)

    def set_icon(self, window_handle: Any, icon, width: int = 0, height: int = 0) -> bool:
        """
        设置窗口图标（统一接口，内部自动判断类型）

        Args:
            window_handle: 窗口句柄
            icon: str=文件路径 / bytes=BGRA像素数据 / int=HICON句柄
            width: 图标宽度（仅 bytes 类型需要）
            height: 图标高度（仅 bytes 类型需要）

        Returns:
            是否成功
        """
        if isinstance(icon, str):
            # 文件路径
            return self._set_icon_from_path(window_handle, icon)
        elif isinstance(icon, (bytes, bytearray)):
            # BGRA 像素数据
            return self._set_icon_from_data(window_handle, bytes(icon), width, height)
        elif isinstance(icon, int):
            # HICON 句柄
            return self._set_icon_from_handle(window_handle, icon)
        else:
            logger.warning("Unsupported icon type: %s", type(icon))
            return False

    def _set_icon_from_path(self, window_handle: Any, icon_path: str) -> bool:
        """从文件路径设置窗口图标"""
        if not icon_path or not os.path.exists(icon_path):
            logger.warning("Icon file not found: %s", icon_path)
            return False

        h_icon = user32.LoadImageW(
            None,  # hinst - NULL 表示从文件加载
            icon_path,  # lpszName - 文件路径
            1,  # uType - IMAGE_ICON
            0,
            0,  # cx, cy - 0 表示使用实际大小
            0x0010 | 0x0000,  # fuLoad - LR_LOADFROMFILE
        )

        if not h_icon:
            error_code = windll.kernel32.GetLastError()
            logger.error("Failed to load icon: %s", error_code)
            return False

        user32.SendMessageW(window_handle, 0x0080, 1, h_icon)  # ICON_BIG
        user32.SendMessageW(window_handle, 0x0080, 0, h_icon)  # ICON_SMALL

        logger.debug("Icon set successfully from %s", icon_path)
        return True

    def _set_icon_from_data(self, window_handle: Any, data: bytes, width: int, height: int) -> bool:
        """从 BGRA 像素数据设置窗口图标"""
        from .system import create_icon_from_bgra

        h_icon = create_icon_from_bgra(data, width, height)
        if not h_icon:
            logger.error("Failed to create icon from pixel data")
            return False

        user32.SendMessageW(window_handle, 0x0080, 1, h_icon)  # ICON_BIG
        user32.SendMessageW(window_handle, 0x0080, 0, h_icon)  # ICON_SMALL
        return True

    def _set_icon_from_handle(self, window_handle: Any, handle) -> bool:
        """从 HICON 句柄设置窗口图标"""
        if not handle:
            return False

        user32.SendMessageW(window_handle, 0x0080, 1, handle)  # ICON_BIG
        user32.SendMessageW(window_handle, 0x0080, 0, handle)  # ICON_SMALL
        return True

    # ==================== 任务栏状态控制 ====================

    @staticmethod
    def _release_com(ptr: Any) -> None:
        """调用 COM 对象的 Release 方法（IUnknown vtable 索引 2）"""
        if not ptr:
            return
        try:
            # 读取对象第一个字段（vtable 指针），再读取 vtable 索引 2（Release）
            vt_ptr = cast(ptr, POINTER(POINTER(c_void_p)))[0]
            release_ptr = cast(vt_ptr, POINTER(c_void_p))[2]
            release_func = WINFUNCTYPE(c_ulong, c_void_p)(release_ptr)
            release_func(ptr)
        except Exception as e:
            logger.warning("COM Release failed: %s", e)

    def _get_taskbar_list(self) -> Any:
        """获取或创建 ITaskbarList3 COM 实例（带缓存）"""
        if self._taskbar_list is not None:
            return self._taskbar_list

        ptr = c_void_p()
        hr = ole32.CoCreateInstance(
            byref(CLSID_TaskbarList), None, CLSCTX_INPROC_SERVER, byref(IID_ITaskbarList3), byref(ptr)
        )
        if hr != S_OK or not ptr:
            logger.error("CoCreateInstance(ITaskbarList3) failed: 0x%08X", hr & 0xFFFFFFFF)
            return None

        # 调用 HrInit 初始化（ITaskbarList vtable 索引 3）
        interface = cast(ptr, POINTER(ITaskbarList3)).contents
        vt = interface.lpVtbl.contents
        hr_init = WINFUNCTYPE(c_long, c_void_p)(vt.HrInit)
        hr = hr_init(ptr)
        if hr != S_OK:
            logger.error("ITaskbarList3::HrInit failed: 0x%08X", hr & 0xFFFFFFFF)
            self._release_com(ptr)
            return None

        self._taskbar_list = ptr
        return ptr

    def set_taskbar_progress(self, window_handle: Any, current: int, total: int) -> bool:
        """在任务栏按钮上显示进度"""
        if total <= 0:
            return False
        taskbar = self._get_taskbar_list()
        if taskbar is None:
            return False

        interface = cast(taskbar, POINTER(ITaskbarList3)).contents
        vt = interface.lpVtbl.contents
        # HRESULT SetProgressValue(HWND, ULONGLONG completed, ULONGLONG total)
        set_progress = WINFUNCTYPE(c_long, c_void_p, c_void_p, c_ulonglong, c_ulonglong)(vt.SetProgressValue)
        hr = set_progress(taskbar, window_handle, int(current), int(total))
        if hr != S_OK:
            logger.error("SetProgressValue failed: 0x%08X", hr & 0xFFFFFFFF)
            return False
        return True

    def set_taskbar_progress_state(self, window_handle: Any, state: TaskbarProgressState) -> bool:
        """设置任务栏进度状态（颜色/动画）"""
        state_map = {
            TaskbarProgressState.NONE: TBPF_NOPROGRESS,
            TaskbarProgressState.NORMAL: TBPF_NORMAL,
            TaskbarProgressState.PAUSED: TBPF_PAUSED,
            TaskbarProgressState.ERROR: TBPF_ERROR,
            TaskbarProgressState.INDETERMINATE: TBPF_INDETERMINATE,
        }
        flag = state_map.get(state)
        if flag is None:
            logger.warning("Unknown TaskbarProgressState: %s", state)
            return False

        taskbar = self._get_taskbar_list()
        if taskbar is None:
            return False

        interface = cast(taskbar, POINTER(ITaskbarList3)).contents
        vt = interface.lpVtbl.contents
        # HRESULT SetProgressState(HWND, TBPFLAG)
        set_state = WINFUNCTYPE(c_long, c_void_p, c_void_p, c_uint)(vt.SetProgressState)
        hr = set_state(taskbar, window_handle, flag)
        if hr != S_OK:
            logger.error("SetProgressState failed: 0x%08X", hr & 0xFFFFFFFF)
            return False
        return True

    def clear_taskbar_progress(self, window_handle: Any) -> bool:
        """清除任务栏进度显示"""
        return self.set_taskbar_progress_state(window_handle, TaskbarProgressState.NONE)

    def flash_taskbar(self, window_handle: Any, count: int = 3, timeout_ms: int = 0) -> bool:
        """闪烁任务栏按钮以请求用户注意"""
        fwi = FLASHWINFO()
        fwi.cbSize = sizeof(FLASHWINFO)
        fwi.hwnd = window_handle
        if count == 0:
            # 持续闪烁直到调用 stop_flash_taskbar（FLASHW_TIMER）
            fwi.dwFlags = FLASHW_ALL | FLASHW_TIMER
        else:
            # 闪烁指定次数（uCount 控制，无需 TIMER）
            fwi.dwFlags = FLASHW_ALL
        fwi.uCount = count
        fwi.dwTimeout = timeout_ms
        return bool(user32.FlashWindowEx(byref(fwi)))

    def stop_flash_taskbar(self, window_handle: Any) -> bool:
        """停止任务栏闪烁"""
        fwi = FLASHWINFO()
        fwi.cbSize = sizeof(FLASHWINFO)
        fwi.hwnd = window_handle
        fwi.dwFlags = FLASHW_STOP
        fwi.uCount = 0
        fwi.dwTimeout = 0
        return bool(user32.FlashWindowEx(byref(fwi)))

    def supports_taskbar_progress(self, window_handle: Any) -> bool:
        """Windows 7+ 支持任务栏进度"""
        return True

    def supports_taskbar_flash(self, window_handle: Any) -> bool:
        """Windows 支持任务栏闪烁"""
        return True

    def get_window_title(self, window_handle: Any) -> str:
        """获取窗口标题"""
        buffer = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(window_handle, buffer, 256)
        return buffer.value

    def set_window_position(self, window_handle: Any, x: int, y: int, keep_size: bool = True, keep_zorder: bool = True):
        """
        设置窗口位置

        Args:
            window_handle: 窗口句柄
            x: 新的 x 坐标（屏幕坐标）
            y: 新的 y 坐标（屏幕坐标）
            keep_size: 是否保持当前大小（默认True）
            keep_zorder: 是否保持 Z 顺序（默认True）
        """
        flags = 0x0010  # SWP_NOACTIVATE - 不激活窗口

        if keep_size:
            flags |= 0x0001  # SWP_NOSIZE - 不改变大小

        if keep_zorder:
            flags |= 0x0004  # SWP_NOZORDER - 不改变 Z 顺序

        result = user32.SetWindowPos(window_handle, None, x, y, 0, 0, flags)

        if not result:
            logger.error("Failed to set window position to (%s, %s)", x, y)

    def set_window_size(
        self, window_handle: Any, width: int, height: int, keep_position: bool = True, keep_zorder: bool = True
    ):
        """
        设置窗口大小

        Args:
            window_handle: 窗口句柄
            width: 新的宽度（逻辑像素）
            height: 新的高度（逻辑像素）
            keep_position: 是否保持当前位置（默认True）
            keep_zorder: 是否保持 Z 顺序（默认True）
        """
        # ✅ 将逻辑像素转换为物理像素
        dpi_scale = self.get_dpi_scale(window_handle)
        physical_width = int(width * dpi_scale)
        physical_height = int(height * dpi_scale)

        flags = 0x0010  # SWP_NOACTIVATE - 不激活窗口

        if keep_position:
            flags |= 0x0002  # SWP_NOMOVE - 不移动位置

        if keep_zorder:
            flags |= 0x0004  # SWP_NOZORDER - 不改变 Z 顺序

        result = user32.SetWindowPos(window_handle, None, 0, 0, physical_width, physical_height, flags)

        if not result:
            logger.error("Failed to set window size to %sx%s (logical)", width, height)

    def set_window_bounds(self, window_handle: Any, x: int, y: int, width: int, height: int, keep_zorder: bool = True):
        """
        同时设置窗口位置和大小

        Args:
            window_handle: 窗口句柄
            x: 新的 x 坐标（屏幕坐标）
            y: 新的 y 坐标（屏幕坐标）
            width: 新的宽度（逻辑像素）
            height: 新的高度（逻辑像素）
            keep_zorder: 是否保持 Z 顺序（默认True）
        """
        # ✅ 将逻辑像素转换为物理像素
        dpi_scale = self.get_dpi_scale(window_handle)
        physical_width = int(width * dpi_scale)
        physical_height = int(height * dpi_scale)

        flags = 0x0010  # SWP_NOACTIVATE - 不激活窗口

        if keep_zorder:
            flags |= 0x0004  # SWP_NOZORDER - 不改变 Z 顺序

        result = user32.SetWindowPos(window_handle, None, x, y, physical_width, physical_height, flags)

        if not result:
            logger.error("Failed to set window bounds to (%s, %s, %sx%s) (logical)", x, y, width, height)
        else:
            logger.debug(
                "Window bounds set to (%s, %s, %sx%s) logical / (%s, %s, %sx%s) physical",
                x,
                y,
                width,
                height,
                x,
                y,
                physical_width,
                physical_height,
            )

    def get_window_position(self, window_handle: Any) -> tuple:
        """
        获取窗口位置

        Args:
            window_handle: 窗口句柄

        Returns:
            (x, y) 元组，表示窗口的左上角坐标
        """
        rect = wintypes.RECT()
        if user32.GetWindowRect(window_handle, byref(rect)):
            return (rect.left, rect.top)
        else:
            logger.error("Failed to get window position")
            return (0, 0)

    def get_window_size(self, window_handle: Any) -> tuple:
        """
        获取窗口大小

        Args:
            window_handle: 窗口句柄

        Returns:
            (width, height) 元组，表示窗口的宽度和高度
        """
        rect = wintypes.RECT()
        if user32.GetWindowRect(window_handle, byref(rect)):
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            return (width, height)
        else:
            logger.error("Failed to get window size")
            return (0, 0)

    def get_client_rect(self, window_handle: Any) -> Rect:
        """获取客户区矩形 - 返回逻辑像素"""
        rect = wintypes.RECT()
        user32.GetClientRect(window_handle, byref(rect))

        # ✅ 将物理像素转换为逻辑像素
        physical_width = rect.right - rect.left
        physical_height = rect.bottom - rect.top
        dpi_scale = self.get_dpi_scale(window_handle)
        logical_width = int(physical_width / dpi_scale)
        logical_height = int(physical_height / dpi_scale)

        return Rect(rect.left, rect.top, logical_width, logical_height)

    def invalidate_rect(self, window_handle: Any, rect: Optional[Rect] = None):
        """使区域无效，触发重绘 - rect是逻辑像素，需转为物理像素"""
        if rect:
            dpi_scale = self.get_dpi_scale(window_handle)
            physical_x = int(rect.x * dpi_scale)
            physical_y = int(rect.y * dpi_scale)
            physical_width = int(rect.width * dpi_scale)
            physical_height = int(rect.height * dpi_scale)

            win_rect = wintypes.RECT(physical_x, physical_y, physical_x + physical_width, physical_y + physical_height)
            user32.InvalidateRect(window_handle, byref(win_rect), False)
        else:
            user32.InvalidateRect(window_handle, None, False)

    def update_window(self, window_handle: Any):
        """强制立即更新窗口"""
        user32.UpdateWindow(window_handle)

    def get_monitor_refresh_rate(self, hwnd) -> int:
        """获取窗口所在显示器的刷新率(Hz)

        使用 GetDeviceCaps(VREFRESH) 查询，适配不同刷新率的显示器。
        对于多显示器环境，查询窗口所在显示器的刷新率。
        返回值0或1表示默认刷新率，此时回退到60Hz。
        """
        hdc = user32.GetDC(hwnd)
        if hdc:
            VREFRESH = 116
            refresh_rate = gdi32.GetDeviceCaps(hdc, VREFRESH)
            user32.ReleaseDC(hwnd, hdc)
            if refresh_rate <= 1:
                return 60
            return refresh_rate
        return 60

    def schedule_repaint(self, window_handle: Any):
        """调度下一帧重绘（模拟Flutter的scheduleFrame机制）

        Flutter的scheduleFrame()核心设计：
        1. 不立即重绘，而是向系统请求下一个VSync信号
        2. VSync到来时才执行动画+渲染
        3. _hasScheduledFrame防止重复请求

        本实现用SetTimer模拟VSync：
        - 根据显示器实际刷新率计算帧间隔（60Hz→16ms, 120Hz→8ms, 144Hz→7ms）
        - WM_TIMER是最低优先级消息，用户事件优先处理
        - 一次SetTimer只触发一帧，在_on_paint中按需重新调度
        """
        ANIMATION_TIMER_ID = 1
        refresh_rate = self.get_monitor_refresh_rate(window_handle)
        frame_interval_ms = max(1000 // refresh_rate, 1)
        user32.SetTimer(window_handle, ANIMATION_TIMER_ID, frame_interval_ms, None)

    def stop_animation_timer(self, window_handle: Any):
        """停止动画定时器（动画结束时调用，类似Flutter取消scheduleFrame）"""
        ANIMATION_TIMER_ID = 1
        user32.KillTimer(window_handle, ANIMATION_TIMER_ID)

    def set_timer(self, window_handle: Any, timer_id: int, interval_ms: int) -> int:
        """设置通用定时器，返回 timer_id"""
        user32.SetTimer(window_handle, timer_id, interval_ms, None)
        return timer_id

    def kill_timer(self, window_handle: Any, timer_id: int):
        """停止通用定时器"""
        user32.KillTimer(window_handle, timer_id)

    def register_window_class(
        self, class_name: str, window_proc: Callable = None, icon_path: Optional[str] = None
    ) -> bool:
        """
        注册窗口类

        Args:
            class_name: 窗口类名
            window_proc: 窗口过程函数（可选）
            icon_path: 图标文件路径（可选），支持 .ico 文件
                      如果为 None，使用默认应用程序图标
        """
        wc = WNDCLASS()
        wc.style = CS_HREDRAW | CS_VREDRAW

        # 如果没有提供窗口过程，使用带事件处理的默认过程
        if window_proc is None:
            wnd_proc_func = self._create_window_proc()
        else:
            wnd_proc_func = WNDPROC(window_proc)

        wc.lpfnWndProc = cast(wnd_proc_func, c_void_p).value
        wc.cbClsExtra = 0
        wc.cbWndExtra = 0
        wc.hInstance = kernel32.GetModuleHandleW(None)

        # 加载图标
        if icon_path:
            # 加载自定义图标
            h_icon = user32.LoadImageW(
                None,  # hinst - NULL 表示从文件加载
                icon_path,  # lpszName - 文件路径
                1,  # uType - IMAGE_ICON
                0,
                0,  # cx, cy - 0 表示使用实际大小
                0x0010 | 0x0000,  # fuLoad - LR_LOADFROMFILE
            )
            if not h_icon:
                logger.debug("[WINDOW ICON] Failed to load icon from '%s', using default", icon_path)
                h_icon = user32.LoadIconW(None, 0)  # 使用默认图标
            else:
                logger.debug("Loaded custom icon from %s", icon_path)
        else:
            # 使用默认应用程序图标
            h_icon = user32.LoadIconW(None, 0)

        wc.hIcon = h_icon
        wc.hCursor = user32.LoadCursorW(None, IDC_ARROW)
        # NULL_BRUSH - 让Windows不自动填充背景，由我们的WM_PAINT完全控制
        wc.hbrBackground = gdi32.GetStockObject(5)
        wc.lpszMenuName = None
        wc.lpszClassName = class_name

        result = user32.RegisterClassW(byref(wc))

        if result:
            self._class_names.add(class_name)
            # 保存WNDPROC引用，防止被垃圾回收
            self._window_procs[class_name] = wnd_proc_func

        return result != 0

    def create_message_pump(self):
        """
        创建平台消息泵函数和唤醒函数

        ✅ 新架构：平台层提供消息泵和唤醒函数，主循环在核心层

        Returns:
            tuple: (message_pump, wake_func, drain_func)
                   - message_pump: 消息泵函数，返回 bool 表示是否继续运行
                   - wake_func: 唤醒函数，用于唤醒阻塞的 GetMessageW
                   - drain_func: 非阻塞排空函数，使用 PeekMessageW 批量获取消息
        """

        # ✅ 创建一个隐藏的窗口用于接收唤醒消息
        # 当需要唤醒时，向这个窗口发送一个自定义消息
        wake_hwnd = None
        WM_WAKEUP = 0x0400 + 100  # 自定义唤醒消息

        def create_wake_window():
            """创建一个隐藏的窗口用于接收唤醒消息"""
            nonlocal wake_hwnd

            # 注册窗口类
            wc = WNDCLASSEXW()
            wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
            wc.style = 0
            wc.lpfnWndProc = cast(user32.DefWindowProcW, c_void_p).value
            wc.cbClsExtra = 0
            wc.cbWndExtra = 0
            wc.hInstance = windll.kernel32.GetModuleHandleW(None)
            wc.hIcon = None
            wc.hCursor = None
            wc.hbrBackground = None
            wc.lpszMenuName = None
            wc.lpszClassName = "TinyGUIWakeWindow"
            wc.hIconSm = None

            atom = user32.RegisterClassExW(ctypes.byref(wc))
            if not atom:
                return None

            # 创建隐藏窗口
            wake_hwnd = user32.CreateWindowExW(
                0, "TinyGUIWakeWindow", None, 0, 0, 0, 0, 0, None, None, ctypes.c_void_p(wc.hInstance), None
            )

            return wake_hwnd

        def wake_func():
            """
            唤醒函数 - 被核心层调用

            通过向隐藏窗口发送消息来唤醒阻塞的 GetMessageW
            """
            if wake_hwnd:
                # 发送唤醒消息（PostMessage 是异步的，不会阻塞）
                user32.PostMessageW(wake_hwnd, WM_WAKEUP, 0, 0)

        def message_pump() -> bool:
            """
            平台消息泵函数（恢复 GetMessageW + 唤醒机制）

            职责：
            1. 等待平台消息（使用阻塞的 GetMessageW）
            2. 分发消息到 window_proc
            3. 返回是否继续运行

            ✅ 阻塞设计：低CPU占用，只在有消息时唤醒
            ✅ 依赖唤醒机制：通过 wake_func 唤醒阻塞的 GetMessageW
            """
            # 首次调用时创建唤醒窗口
            if wake_hwnd is None:
                create_wake_window()

            msg = wintypes.MSG()

            # ✅ 使用阻塞的 GetMessageW 等待下一条消息
            # 依赖 wake_func 来唤醒（当定时器回调提交时）
            result = user32.GetMessageW(byref(msg), None, 0, 0)

            if result == 0:  # WM_QUIT
                return False

            if result == -1:  # Error
                return False

            # 忽略唤醒消息（不需要处理）
            if msg.message == WM_WAKEUP:
                # ✅ 重要：唤醒后立即处理所有待处理的消息，包括可能生成的WM_PAINT
                # 使用 PeekMessage 非阻塞地获取所有消息
                while user32.PeekMessageW(byref(msg), None, 0, 0, 1):
                    if msg.message == WM_WAKEUP:
                        # 移除并忽略后续的唤醒消息
                        user32.TranslateMessage(byref(msg))
                        user32.DispatchMessageW(byref(msg))
                        continue

                    # 处理其他消息
                    user32.TranslateMessage(byref(msg))
                    user32.DispatchMessageW(byref(msg))

                return True

            # 分发消息（触发 window_proc）
            user32.TranslateMessage(byref(msg))
            user32.DispatchMessageW(byref(msg))

            return True

        def drain_func() -> bool:
            """
            非阻塞排空函数 - 使用 PeekMessageW 批量获取并分发所有待处理消息

            ✅ 用于事件循环 inner loop：在 UI 回调批次之间快速排空平台消息，
            避免 wake_func + GetMessageW 的两次内核切换开销。

            Returns:
                是否处理了任何消息
            """
            if wake_hwnd is None:
                create_wake_window()

            msg = wintypes.MSG()
            processed = 0
            # PM_REMOVE = 1：取出并移除消息
            while user32.PeekMessageW(byref(msg), None, 0, 0, 1):
                if msg.message == WM_WAKEUP:
                    # 忽略唤醒消息（已无阻塞的 GetMessageW 需要唤醒）
                    continue
                user32.TranslateMessage(byref(msg))
                user32.DispatchMessageW(byref(msg))
                processed += 1
            return processed > 0

        return message_pump, wake_func, drain_func

    def post_quit_message(self, code: int = 0):
        """发送退出消息"""
        user32.PostQuitMessage(code)

    def default_window_proc(self, window_handle: Any, msg: int, wparam: int, lparam: int) -> int:
        """调用默认窗口过程"""
        return user32.DefWindowProcW(window_handle, msg, wparam, lparam)

    def _handle_special_message(self, hwnd, msg: int, wparam: int, lparam: int) -> Optional[int]:
        """
        处理必须在窗口过程中直接处理的特殊 Windows 消息

        这些消息不能转换为 Event，必须在窗口过程中立即处理。
        遵循平台层职责：只做必要的系统级处理，不包含 UI 业务逻辑。

        Args:
            hwnd: 窗口句柄
            msg: Windows 消息类型
            wparam: 消息参数
            lparam: 消息参数

        Returns:
            如果消息已处理，返回结果值；否则返回 None（继续正常流程）
        """
        # ✅ WM_PAINT = 0x000F - 必须在 window_proc 中立即处理
        # 因为 WM_PAINT 必须调用 EndPaint 来验证区域，否则 Windows 会不断生成新的 WM_PAINT
        if msg == 0x000F:
            # 找到根组件并调用其 _on_paint 方法
            root = self._root_components.get(hwnd)
            if root and hasattr(root, "_on_paint"):
                root._on_paint(hwnd)
            else:
                # 如果没有找到根组件，使用默认处理（调用 DefWindowProc）
                # 这会调用 EndPaint 来验证区域
                return None

            return 0  # 消息已处理

        # ✅ WM_TIMER = 0x0113 - 定时器消息
        # 动画帧定时器（模拟Flutter的VSync回调）
        # 由 schedule_repaint 通过 SetTimer 启动，基于显示器刷新率
        # WM_TIMER是最低优先级消息，只有用户事件处理完后才触发
        # 这确保了"先处理输入，再渲染"的Flutter风格行为
        # One-shot设计：触发后立即KillTimer，在_on_paint中按需重新调度
        ANIMATION_TIMER_ID = 1
        if msg == 0x0113:
            if wparam == ANIMATION_TIMER_ID:
                user32.KillTimer(hwnd, ANIMATION_TIMER_ID)
                root = self._root_components.get(hwnd)
                if root and hasattr(root, "_on_paint"):
                    if hasattr(root, "_frame_scheduled"):
                        root._frame_scheduled = False
                    user32.InvalidateRect(hwnd, None, False)
            else:
                root = self._root_components.get(hwnd)
                if root and hasattr(root, "_on_timer"):
                    root._on_timer(wparam)
            return 0

        # WM_ERASEBKGND = 0x0014 - 背景擦除消息
        # 告诉 Windows 我们自己处理背景，避免闪烁
        if msg == 0x0014:
            return 1

        # ✅ WM_SETCURSOR = 0x0020 - 设置光标消息
        # lParam: LOWORD = hit-test code, HIWORD = 鼠标消息标识符
        # 参考 MSDN 标准做法: https://learn.microsoft.com/en-us/windows/win32/learnwin32/setting-the-cursor-image
        elif msg == 0x0020:
            hit_test_code = lparam & 0xFFFF  # LOWORD = hit-test code

            # ✅ 非客户区（标题栏、边框等）：交给 DefWindowProc 处理
            # HTCLIENT = 1，客户区由我们自行处理
            if hit_test_code != 1:
                return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

            # ✅ 客户区：直接设置光标，不调用 DefWindowProc
            # 避免 DefWindowProc 先将光标设为窗口类光标（IDC_ARROW）再被我们覆盖，导致闪烁
            if cursor_type := self._cursor_overrides.get(hwnd):
                cursor_map = {
                    "arrow": 32512,  # IDC_ARROW
                    "ibeam": 32513,  # IDC_IBEAM
                    "hand": 32649,  # IDC_HAND
                    "wait": 32514,  # IDC_WAIT
                    "cross": 32515,  # IDC_CROSS
                    "size_ns": 32645,  # IDC_SIZENS
                    "size_we": 32644,  # IDC_SIZEWE
                    "size_nwse": 32642,  # IDC_SIZENWSE
                    "size_nesw": 32643,  # IDC_SIZENESW
                    "no": 32648,  # IDC_NO
                    "move": 32646,  # IDC_SIZEALL
                }
                cursor_id = cursor_map.get(cursor_type.value, 32512)
            else:
                cursor_id = 32512  # IDC_ARROW

            h_cursor = user32.LoadCursorW(None, cursor_id)
            user32.SetCursor(h_cursor)
            return 1  # 消息已处理

        # WM_GETMINMAXINFO = 0x0024 - 获取最小/最大尺寸信息
        elif msg == 0x0024:
            constraints = self._size_constraints.get(hwnd)
            if constraints:

                class MINMAXINFO(Structure):
                    _fields_ = [
                        ("ptReserved", wintypes.POINT),
                        ("ptMaxSize", wintypes.POINT),
                        ("ptMaxPosition", wintypes.POINT),
                        ("ptMinTrackSize", wintypes.POINT),
                        ("ptMaxTrackSize", wintypes.POINT),
                    ]

                mmi = ctypes.cast(lparam, ctypes.POINTER(MINMAXINFO)).contents

                if constraints["min_width"] > 0:
                    mmi.ptMinTrackSize.x = constraints["min_width"]
                if constraints["min_height"] > 0:
                    mmi.ptMinTrackSize.y = constraints["min_height"]

                if constraints["max_width"] > 0:
                    mmi.ptMaxTrackSize.x = constraints["max_width"]
                if constraints["max_height"] > 0:
                    mmi.ptMaxTrackSize.y = constraints["max_height"]

                return 0

        # === IME 消息同步处理 ===
        # 关键：IME 窗口在 WM_IME_STARTCOMPOSITION 时创建，必须在此之前同步设置位置
        # 否则 IME 使用默认 (0,0) 位置，显示在屏幕左上角

        # WM_IME_SETCONTEXT = 0x0281 - IME 上下文切换
        elif msg == 0x0281:
            if wparam:
                self._apply_ime_position_sync(hwnd)
            return None  # 让 DefWindowProc 正确初始化 IME 上下文

        # WM_IME_STARTCOMPOSITION = 0x010D - IME 开始组合（IME 窗口即将显示）
        elif msg == 0x010D:
            self._apply_ime_position_sync(hwnd)
            return None  # 继续派发事件给组件

        # WM_IME_COMPOSITION = 0x010F - IME 组合更新（部分 IME 在此重设位置）
        elif msg == 0x010F:
            self._apply_ime_position_sync(hwnd)
            return None  # 继续派发事件给组件

        # WM_IME_NOTIFY = 0x0282 - IME 通知事件
        elif msg == 0x0282:
            IMN_OPENCANDIDATE = 0x0004
            if wparam == IMN_OPENCANDIDATE:
                self._apply_ime_position_sync(hwnd)
            return 0

        # WM_IME_ENDCOMPOSITION = 0x010E - IME 结束组合
        elif msg == 0x010E:
            return None  # 继续派发事件给组件

        # === WM_NCHITTEST - 非客户区命中测试（无边框窗口拖拽）===
        elif msg == WM_NCHITTEST:
            # 仅当窗口设置了拖拽区域时拦截
            regions = self._drag_regions.get(hwnd)
            if regions:
                # lparam 为屏幕坐标，转客户区坐标
                screen_x = lparam & 0xFFFF
                screen_y = (lparam >> 16) & 0xFFFF
                # 处理符号扩展（多屏负坐标）
                if screen_x > 32767:
                    screen_x -= 65536
                if screen_y > 32767:
                    screen_y -= 65536
                pt = wintypes.POINT(screen_x, screen_y)
                user32.ScreenToClient(hwnd, byref(pt))
                total_scale = self.get_total_scale(hwnd)
                lx = round(pt.x / total_scale)
                ly = round(pt.y / total_scale)
                for r in regions:
                    if r.x <= lx < r.right and r.y <= ly < r.bottom:
                        return HTCAPTION  # 命中可拖拽区域
                return HTCLIENT  # 客户区其他位置
            # 无拖拽区域：交给默认处理
            return None

        # === WM_DPICHANGED - DPI 变化（应用系统建议的新矩形）===
        elif msg == WM_DPICHANGED:
            # wparam 低字 = 新 x DPI，高字 = 新 y DPI
            new_dpi_x = wparam & 0xFFFF
            new_dpi_y = (wparam >> 16) & 0xFFFF
            new_dpi = new_dpi_x if new_dpi_x else new_dpi_y
            old_dpi = self._current_dpi.get(hwnd, 96)
            # lparam 指向建议的新窗口矩形（物理像素）
            suggested = ctypes.cast(lparam, ctypes.POINTER(wintypes.RECT)).contents
            user32.SetWindowPos(
                hwnd,
                None,
                suggested.left,
                suggested.top,
                suggested.right - suggested.left,
                suggested.bottom - suggested.top,
                SWP_NOZORDER | SWP_NOACTIVATE,
            )
            self._current_dpi[hwnd] = new_dpi
            scale = new_dpi / 96.0
            # 投递 DPI_CHANGED 事件通知 UI 重布局
            event = DpiChangedEventType(
                EventType.DPI_CHANGED,
                DpiChangedEvent(old_dpi=old_dpi, new_dpi=new_dpi, scale=scale),
                source=hwnd,
            )
            self._post_window_event(hwnd, event)
            return 0  # 已处理（应用了建议矩形）

        # === WM_SETTINGCHANGE - 系统设置变化（转发到 WindowsSystemTheme）===
        elif msg == WM_SETTINGCHANGE:
            # 延迟导入避免循环引用
            # 注意：_on_setting_change 是 WindowsSystemTheme 的平台特定方法，
            # 不在 ISystemTheme 抽象层定义（抽象层不持有平台消息概念）
            try:
                from .. import get_system

                system = get_system()
                theme = system.theme
                theme._on_setting_change(wparam, lparam)
            except Exception:
                logger.debug("WM_SETTINGCHANGE forward failed", exc_info=True)
            return None  # 继续让默认处理

        # 其他消息不在此处理
        return None

    def _post_window_event(self, hwnd, event):
        """将 Event 投递到窗口的事件循环（异步入队）

        供 _handle_special_message 中需同步处理但又需投递事件的消息使用
        （如 WM_DPICHANGED 已应用建议矩形后通知 UI 重布局）。
        复用 _create_window_proc 中的入队逻辑。
        """
        root = self._root_components.get(hwnd)
        if root and hasattr(root, "event_loop"):
            root.event_loop.post_event(lambda e=event, r=root: r.handle_event(e))

    def _check_monitor_changed(self, hwnd):
        """检查窗口是否跨屏移动，变化时投递 MONITOR_CHANGED 事件

        在 WM_MOVE / WM_SIZE(SIZE_RESTORED) 中调用。
        首次记录不触发事件，仅初始化 _last_monitor。
        """
        if not hwnd:
            return
        hmon = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
        if not hmon:
            return
        last = self._last_monitor.get(hwnd)
        if last is None:
            # 首次记录，不触发事件
            self._last_monitor[hwnd] = hmon
            return
        if hmon != last:
            self._last_monitor[hwnd] = hmon
            event = MonitorChangedEventType(
                EventType.MONITOR_CHANGED,
                MonitorChangedEvent(monitor_handle=hmon, reason="window_moved"),
                source=hwnd,
            )
            self._post_window_event(hwnd, event)

    def _create_window_proc(self):
        """
        创建窗口过程函数

        职责：
        1. 接收 Windows 消息
        2. 尝试处理特殊消息（如 WM_ERASEBKGND）
        3. 将其他消息转换为 Event 并分发给 Window
        4. 未处理的消息交给 DefWindowProc

        严格遵循平台层职责：只做消息转发，不包含 UI 业务逻辑
        """
        wm = self  # 捕获self引用

        @WNDPROC
        def window_proc(hwnd, msg, wparam, lparam):
            # 第1步：尝试处理特殊消息（WM_PAINT、WM_DESTROY等需要立即响应的消息）
            special_result = wm._handle_special_message(hwnd, msg, wparam, lparam)
            if special_result is not None:
                return special_result

            # 第2步：将平台消息转换为Event并入队
            event = wm._convert_message_to_event(hwnd, msg, wparam, lparam)

            if event:
                # 第3步：找到根组件
                root = wm._root_components.get(hwnd)
                if root:
                    # ✅ 统一消息处理：将事件处理包装成回调，提交到窗口级别的事件循环
                    # 这样所有事件（平台+组件）都通过同一个队列在主线程按顺序处理
                    # ✅ 使用窗口自己的 event_loop，而不是全局的
                    if hasattr(root, "event_loop"):
                        root.event_loop.post_event(lambda e=event, r=root: r.handle_event(e))

                    # 返回0表示已接收（实际处理在下一轮循环）
                    return 0

            # 第4步：未处理的消息交给默认窗口过程
            return user32.DefWindowProcW(
                ctypes.c_void_p(hwnd), ctypes.c_uint(msg), ctypes.c_void_p(wparam), ctypes.c_void_p(lparam)
            )

        return window_proc

    def _convert_message_to_event(self, hwnd, msg: int, wparam: int, lparam: int) -> Optional[Event]:
        """将Windows消息转换为Event对象（不包括WM_PAINT和WM_DESTROY）- 鼠标坐标转为逻辑像素"""
        # ✅ 获取总缩放比例（系统 DPI * 自定义缩放）
        total_scale = self.get_total_scale(hwnd)

        #  WM_PAINT = 0x000F - 不再转换为 Event，由 window_proc 直接处理
        # 因为 WM_PAINT 必须立即处理并调用 EndPaint，否则 Windows 会不断生成新的 WM_PAINT
        if msg == 0x000F:
            return None  # 不转换为 Event

        # ✅ WM_CLOSE = 0x0010 - 窗口关闭消息（用户点击标题栏X按钮）
        # 转换为 WINDOW_CLOSE 事件，让 Window 层决定如何处理
        elif msg == 0x0010:
            return WindowEventType(EventType.WINDOW_CLOSE, WindowEvent(), source=hwnd)

        # WM_LBUTTONDOWN = 0x0201
        if msg == 0x0201:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素（使用总缩放比例）
            x = round(x_physical / total_scale)
            y = round(y_physical / total_scale)
            # 检测 Shift 和 Ctrl 键状态
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0  # VK_SHIFT
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0  # VK_CONTROL
            return MouseEventType(
                EventType.MOUSE_DOWN,
                MouseEvent(x=x, y=y, button="left", shift=shift_pressed, ctrl=ctrl_pressed),
                source=hwnd,
            )

        # WM_LBUTTONUP = 0x0202
        elif msg == 0x0202:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素（使用总缩放比例）
            x = round(x_physical / total_scale)
            y = round(y_physical / total_scale)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseEventType(
                EventType.MOUSE_UP,
                MouseEvent(x=x, y=y, button="left", shift=shift_pressed, ctrl=ctrl_pressed),
                source=hwnd,
            )

        # WM_LBUTTONDBLCLK = 0x0203
        # ✅ 双击由框架层合成，此处将 DBLCLK 当作第二次 MOUSE_DOWN 处理
        # Windows 双击消息序列：DOWN → UP → DBLCLK → UP
        elif msg == 0x0203:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            x = round(x_physical / total_scale)
            y = round(y_physical / total_scale)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseEventType(
                EventType.MOUSE_DOWN,
                MouseEvent(x=x, y=y, button="left", shift=shift_pressed, ctrl=ctrl_pressed),
                source=hwnd,
            )

        # WM_RBUTTONDOWN = 0x0204 - 鼠标右键按下
        elif msg == 0x0204:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素（使用总缩放比例）
            x = round(x_physical / total_scale)
            y = round(y_physical / total_scale)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseEventType(
                EventType.MOUSE_DOWN,
                MouseEvent(x=x, y=y, button="right", shift=shift_pressed, ctrl=ctrl_pressed),
                source=hwnd,
            )

        # WM_RBUTTONUP = 0x0205 - 鼠标右键释放
        elif msg == 0x0205:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            x = round(x_physical / total_scale)
            y = round(y_physical / total_scale)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseEventType(
                EventType.MOUSE_UP,
                MouseEvent(x=x, y=y, button="right", shift=shift_pressed, ctrl=ctrl_pressed),
                source=hwnd,
            )

        # WM_CONTEXTMENU = 0x007B - 上下文菜单（右键菜单键或Shift+F10）
        elif msg == 0x007B:
            x_screen = lparam & 0xFFFF
            y_screen = (lparam >> 16) & 0xFFFF
            if x_screen == -1 and y_screen == -1:
                pass
            else:

                class _POINT(ctypes.Structure):
                    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

                pt = _POINT(x_screen, y_screen)
                windll.user32.ScreenToClient(hwnd, ctypes.byref(pt))
                x = round(pt.x / total_scale)
                y = round(pt.y / total_scale)
                return MouseEventType(EventType.CONTEXT_MENU, MouseEvent(x=x, y=y, button="right"), source=hwnd)

        # WM_MOUSEMOVE = 0x0200
        elif msg == 0x0200:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素（使用总缩放比例）
            x = round(x_physical / total_scale)
            y = round(y_physical / total_scale)
            return MouseEventType(EventType.MOUSE_MOVE, MouseEvent(x=x, y=y), source=hwnd)

        # WM_KEYDOWN = 0x0100
        elif msg == 0x0100:
            # 检测 Shift 和 Ctrl 键状态
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0  # VK_SHIFT
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0  # VK_CONTROL
            alt_pressed = (windll.user32.GetKeyState(0x12) & 0x8000) != 0  # VK_MENU (Alt)

            # ✅ 使用 ToUnicode 获取按键对应的字符
            char = None
            try:
                # 准备缓冲区
                buf = ctypes.create_unicode_buffer(5)

                # 获取当前键盘状态
                keyboard_state = ctypes.create_string_buffer(256)
                windll.user32.GetKeyboardState(keyboard_state)

                # 调用 ToUnicode 将虚拟键码转换为字符
                result = windll.user32.ToUnicode(
                    ctypes.c_uint(wparam),  # 虚拟键码
                    ctypes.c_uint(lparam >> 16 & 0xFF),  # 扫描码
                    keyboard_state,  # 键盘状态
                    buf,  # 输出缓冲区
                    ctypes.c_int(5),  # 缓冲区大小
                    ctypes.c_uint(0),  # 标志
                )

                if result > 0:
                    char = buf.value
            except Exception:
                # 如果转换失败，char 保持为 None
                pass

            # ✅ 创建键盘事件，包含字符信息
            return KeyEventType(
                EventType.KEY_DOWN,
                KeyEvent(key_code=wparam, char=char, shift=shift_pressed, ctrl=ctrl_pressed, alt=alt_pressed),
                source=hwnd,
            )

        # WM_KEYUP = 0x0101
        elif msg == 0x0101:
            return KeyEventType(EventType.KEY_UP, KeyEvent(key_code=wparam), source=hwnd)

        # WM_CHAR = 0x0102 - 字符输入（包括中文、数字、字母等）
        elif msg == 0x0102:
            # wparam 包含字符的 Unicode 码点
            char_code = wparam

            # 过滤掉控制字符（Backspace=8, Tab=9, Enter=13, Escape=27, Delete=127 等）
            # 只处理可打印字符（>= 32）
            if char_code < 32:
                return None  # 控制字符，不转换为事件

            # 检查是否是 CJK 字符（中文、日文、韩文）
            # CJK 统一汉字：0x4E00-0x9FFF
            # CJK 扩展 A：0x3400-0x4DBF
            # CJK 兼容汉字：0xF900-0xFAFF
            is_cjk = 0x3400 <= char_code <= 0x4DBF or 0x4E00 <= char_code <= 0x9FFF or 0xF900 <= char_code <= 0xFAFF

            # 如果是 CJK 字符，忽略 WM_CHAR，由 IME 完成事件处理
            # 这样可以避免中文输入重复
            if is_cjk:
                return None

            # 创建字符输入事件
            char = chr(char_code)
            return KeyEventType(EventType.CHAR_INPUT, KeyEvent(key_code=char_code, char=char), source=hwnd)

        # WM_SIZE = 0x0005
        # wparam: SIZE_RESTORED=0, SIZE_MINIMIZED=1, SIZE_MAXIMIZED=2, SIZE_MAXSHOW=4, SIZE_MAXHIDE=6
        # ✅ 修复：物理像素 → 逻辑像素（与鼠标事件坐标保持一致）
        elif msg == 0x0005:
            width_physical = lparam & 0xFFFF
            height_physical = (lparam >> 16) & 0xFFFF
            width = round(width_physical / total_scale)
            height = round(height_physical / total_scale)
            size_type = wparam & 0xFFFF
            if size_type == 1:
                return WindowEventType(
                    EventType.WINDOW_MINIMIZE, WindowEvent(width=width, height=height), source=hwnd
                )
            elif size_type == 2:
                return WindowEventType(
                    EventType.WINDOW_MAXIMIZE, WindowEvent(width=width, height=height), source=hwnd
                )
            else:
                # SIZE_RESTORED：普通调整大小（或从最大化/最小化恢复）
                # 同步检查跨屏变化
                self._check_monitor_changed(hwnd)
                return WindowEventType(
                    EventType.WINDOW_RESIZE, WindowEvent(width=width, height=height), source=hwnd
                )

        # WM_MOVE = 0x0003
        # ✅ 修复：物理像素 → 逻辑像素 + 跨屏检测
        elif msg == 0x0003:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            x = round(x_physical / total_scale)
            y = round(y_physical / total_scale)
            self._check_monitor_changed(hwnd)
            return WindowEventType(EventType.WINDOW_MOVE, WindowEvent(x=x, y=y), source=hwnd)

        # WM_MOUSEWHEEL = 0x020A - 鼠标滚轮
        elif msg == 0x020A:
            # wparam 的高位字是 delta 值（120 的倍数）
            # wparam 的低位字是按键状态
            # lparam 包含鼠标坐标（屏幕坐标）
            delta = (wparam >> 16) & 0xFFFF
            # 转换为有符号数
            if delta > 32767:
                delta -= 65536

            # 获取鼠标位置（屏幕坐标）
            screen_x = lparam & 0xFFFF
            screen_y = (lparam >> 16) & 0xFFFF

            # 转换为窗口客户区坐标
            from ctypes.wintypes import POINT

            pt = POINT(screen_x, screen_y)
            windll.user32.ScreenToClient(hwnd, byref(pt))

            # ✅ 将物理像素转换为逻辑像素（使用总缩放比例）
            total_scale = self.get_total_scale(hwnd)
            logical_x = round(pt.x / total_scale)
            logical_y = round(pt.y / total_scale)

            # 获取修饰键状态
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0

            return MouseEventType(
                EventType.MOUSE_WHEEL,
                MouseEvent(x=logical_x, y=logical_y, wheel_delta=delta, ctrl=ctrl_pressed, shift=shift_pressed),
                source=hwnd,
            )

        # ✅ WM_MOUSEHWHEEL = 0x020E - 水平鼠标滚轮
        elif msg == 0x020E:
            # wparam 的高位字是 delta 值（120 的倍数）
            # wparam 的低位字是按键状态
            # lparam 包含鼠标坐标（屏幕坐标）
            delta = (wparam >> 16) & 0xFFFF
            # 转换为有符号数
            if delta > 32767:
                delta -= 65536

            # 获取鼠标位置（屏幕坐标）
            screen_x = lparam & 0xFFFF
            screen_y = (lparam >> 16) & 0xFFFF

            # 转换为窗口客户区坐标
            from ctypes.wintypes import POINT

            pt = POINT(screen_x, screen_y)
            windll.user32.ScreenToClient(hwnd, byref(pt))

            # ✅ 将物理像素转换为逻辑像素（使用总缩放比例）
            total_scale = self.get_total_scale(hwnd)
            logical_x = round(pt.x / total_scale)
            logical_y = round(pt.y / total_scale)

            # 获取修饰键状态
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0

            return MouseEventType(
                EventType.MOUSE_WHEEL,
                MouseEvent(
                    x=logical_x, y=logical_y, wheel_delta_horizontal=delta, ctrl=ctrl_pressed, shift=shift_pressed
                ),
                source=hwnd,
            )

        # IME 消息 - 支持中文输入法
        # WM_IME_COMPOSITION = 0x010F - IME 组合事件
        elif msg == 0x010F:
            GCS_COMPSTR = 0x0008  # 组合中字符串
            GCS_RESULTSTR = 0x0800  # 最终结果字符串

            # 先检查 IME 是否被禁用
            if not self._ime_allowed.get(hwnd, True):
                return None

            himc = windll.imm32.ImmGetContext(hwnd)
            if not himc:
                return None

            try:
                # 处理组合中字符串（Preedit）- 必须在 ResultStr 之前处理
                if lparam & GCS_COMPSTR:
                    str_len = windll.imm32.ImmGetCompositionStringW(himc, GCS_COMPSTR, None, 0)
                    preedit_text = ""
                    if str_len > 0:
                        buffer = ctypes.create_unicode_buffer(str_len // 2 + 1)
                        windll.imm32.ImmGetCompositionStringW(himc, GCS_COMPSTR, buffer, str_len)
                        preedit_text = buffer.value

                    return KeyEventType(EventType.IME_PREEDIT, KeyEvent(key_code=0, char=preedit_text), source=hwnd)

                # 处理最终结果字符串
                if lparam & GCS_RESULTSTR:
                    str_len = windll.imm32.ImmGetCompositionStringW(himc, GCS_RESULTSTR, None, 0)
                    if str_len > 0:
                        buffer = ctypes.create_unicode_buffer(str_len // 2 + 1)
                        windll.imm32.ImmGetCompositionStringW(himc, GCS_RESULTSTR, buffer, str_len)

                        ime_text = buffer.value
                        if ime_text:
                            return KeyEventType(
                                EventType.IME_COMPOSITION_END, KeyEvent(key_code=0, char=ime_text), source=hwnd
                            )
            finally:
                windll.imm32.ImmReleaseContext(hwnd, himc)

            return None

        # WM_IME_STARTCOMPOSITION = 0x010D - IME 开始组合
        elif msg == 0x010D:
            return KeyEventType(EventType.IME_COMPOSITION_START, KeyEvent(key_code=0, char=""), source=hwnd)

        # WM_IME_ENDCOMPOSITION = 0x010E - IME 结束组合
        elif msg == 0x010E:
            return KeyEventType(EventType.IME_COMPOSITION_END, KeyEvent(key_code=0, char=""), source=hwnd)

        # === WM_DROPFILES - 文件拖放 ===
        elif msg == WM_DROPFILES:
            hdrop = wparam  # HDROP 句柄
            # 查询文件数量（0xFFFFFFFF 表示查询总数）
            file_count = shell32.DragQueryFileW(hdrop, 0xFFFFFFFF, None, 0)
            files = []
            for i in range(file_count):
                # 先查长度（不含 NULL）
                length = shell32.DragQueryFileW(hdrop, i, None, 0)
                buf = ctypes.create_unicode_buffer(length + 1)
                shell32.DragQueryFileW(hdrop, i, buf, length + 1)
                files.append(buf.value)
            # 查询拖放点（客户区坐标，物理像素）
            pt = wintypes.POINT()
            shell32.DragQueryPoint(hdrop, byref(pt))
            shell32.DragFinish(hdrop)
            # 转逻辑像素
            lx = round(pt.x / total_scale)
            ly = round(pt.y / total_scale)
            return DropFilesEventType(
                EventType.DROP_FILES,
                DropFilesEvent(files=files, x=lx, y=ly),
                source=hwnd,
            )

        # === WM_ACTIVATEAPP - 应用前后台切换 ===
        elif msg == WM_ACTIVATEAPP:
            # wparam: TRUE = 即将进入前台, FALSE = 即将进入后台
            is_foreground = bool(wparam)
            if is_foreground:
                return WindowEventType(EventType.APP_FOREGROUND, WindowEvent(), source=hwnd)
            else:
                return WindowEventType(EventType.APP_BACKGROUND, WindowEvent(), source=hwnd)

        # === WM_ACTIVATE - 窗口激活/失活 ===
        elif msg == WM_ACTIVATE:
            # 低字: WA_INACTIVE=0 / WA_ACTIVE=1 / WA_CLICKACTIVE=2
            activate_state = wparam & 0xFFFF
            if activate_state == 0:
                return WindowEventType(EventType.WINDOW_BLUR, WindowEvent(), source=hwnd)
            else:
                return WindowEventType(EventType.WINDOW_FOCUS, WindowEvent(), source=hwnd)

        # === WM_DESTROY - 窗口销毁 ===
        elif msg == WM_DESTROY:
            # 清理本窗口的状态字典
            self._drag_regions.pop(hwnd, None)
            self._file_drop_enabled.pop(hwnd, None)
            self._current_dpi.pop(hwnd, None)
            self._last_monitor.pop(hwnd, None)
            return WindowEventType(EventType.WINDOW_DESTROY, WindowEvent(), source=hwnd)

        return None

    # === 鼠标捕获控制实现 ===

    def capture_mouse(self, window_handle: Any):
        """
        捕获鼠标输入

        当组件需要跟踪鼠标拖拽等操作时，即使鼠标移出组件范围也能接收事件。

        Args:
            window_handle: 窗口句柄
        """
        user32.SetCapture(window_handle)

    def release_mouse_capture(self):
        """
        释放鼠标捕获

        恢复正常的鼠标事件分发。
        """
        user32.ReleaseCapture()

    def set_cursor(self, window_handle: Any, cursor_type: CursorType):
        """
        设置鼠标光标形状

        Args:
            window_handle: 窗口句柄
            cursor_type: 光标类型（CursorType 枚举）
        """
        # ✅ 检查是否与当前设置相同，避免重复设置
        if self._cursor_overrides.get(window_handle) == cursor_type:
            return

        # ✅ 只保存光标设置，由 WM_SETCURSOR 消息统一处理
        # 不立即调用 SetCursor，避免与 WM_SETCURSOR 冲突导致闪烁
        self._cursor_overrides[window_handle] = cursor_type

    def get_cursor_position(self) -> tuple:
        """
        获取鼠标光标的全局屏幕坐标

        Returns:
            (x, y) 元组，表示光标在屏幕上的坐标
        """
        pt = wintypes.POINT()
        user32.GetCursorPos(byref(pt))
        return (pt.x, pt.y)

    def is_mouse_button_pressed(self, button: str = "left") -> bool:
        """
        检查鼠标按键是否处于按下状态（全局检测，不限于本窗口）

        Args:
            button: 按键名称，支持 'left', 'right', 'middle'

        Returns:
            True 表示按键当前按下中
        """
        vk_map = {"left": 0x01, "right": 0x02, "middle": 0x04}
        vk_code = vk_map.get(button, 0x01)
        return (user32.GetAsyncKeyState(vk_code) & 0x8000) != 0
