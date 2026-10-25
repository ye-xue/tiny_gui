"""
Windows 平台窗口实现

WindowsWindow 是 IWindow 的 Windows 平台实现，直接通过 Win32 API 调用
操作窗口。持有窗口句柄 hwnd 和所有每窗口状态（标量属性）。
WindowsWindowManager 作为内部助手，仅提供窗口类注册、WndProc 路由、
共享 COM 资源和进程级方法（显示器/光标）。
"""

import ctypes
import os
from ctypes import (
    POINTER,
    WINFUNCTYPE,
    Structure,
    byref,
    c_int,
    c_long,
    c_short,
    c_uint,
    c_ulong,
    c_ulonglong,
    c_void_p,
    c_wchar,
    c_wchar_p,
    cast,
    sizeof,
    windll,
    wintypes,
)
from typing import Any, Callable, Dict, List, Optional, Tuple

from ...core import Rect
from ...core.events import (
    DpiChangedEvent,
    DpiChangedInputEvent,
    DropFilesEvent,
    DropFilesInputEvent,
    Event,
    EventType,
    ImePurpose,
    KeyEvent,
    KeyInputEvent,
    MonitorChangedEvent,
    MonitorChangedInputEvent,
    MouseEvent,
    MouseInputEvent,
    WindowEvent,
    WindowInputEvent,
)
from ...core.logger import logger
from ..window import CursorType, IWindow, MonitorInfo, TaskbarProgressState, WindowState
from .coordinates import (
    decode_point,
    decode_size,
    is_negative_one_point,
    physical_to_logical,
    unsigned_high_word,
    unsigned_low_word,
    wheel_delta,
)
from .threading_support import assert_ui_thread, current_thread_id
from .window_manager import (
    CW_USEDEFAULT,
    FLASHW_ALL,
    FLASHW_STOP,
    FLASHW_TIMER,
    FLASHWINFO,
    GWL_EXSTYLE,
    GWL_STYLE,
    HTCAPTION,
    HTCLIENT,
    HWND_NOTOPMOST,
    HWND_TOPMOST,
    LWA_ALPHA,
    MONITOR_DEFAULTTONEAREST,
    MONITORINFOEXW,
    S_OK,
    SW_HIDE,
    SW_MAXIMIZE,
    SW_MINIMIZE,
    SW_RESTORE,
    SW_SHOW,
    SWP_NOACTIVATE,
    SWP_NOZORDER,
    TBPF_ERROR,
    TBPF_INDETERMINATE,
    TBPF_NOPROGRESS,
    TBPF_NORMAL,
    TBPF_PAUSED,
    TME_LEAVE,
    TRACKMOUSEEVENT,
    WINDOWPLACEMENT,
    WM_ACTIVATE,
    WM_ACTIVATEAPP,
    WM_DESTROY,
    WM_DPICHANGED,
    WM_DROPFILES,
    WM_NCHITTEST,
    WM_NCLBUTTONDOWN,
    WM_SETTINGCHANGE,
    WNDCLASS,
    WNDCLASSEXW,
    WNDPROC,
    WS_EX_LAYERED,
    WS_MAXIMIZE,
    WS_MINIMIZE,
    WS_OVERLAPPEDWINDOW,
    ITaskbarList3,
    WindowsWindowManager,
    _GetWindowLong,
    _SetWindowLong,
    gdi32,
    kernel32,
    shell32,
    user32,
)

# ==================== 进程级 WindowsWindowManager 单例 ====================

_window_manager_instance = None


def _get_window_manager() -> WindowsWindowManager:
    """获取进程级 WindowsWindowManager 单例"""
    global _window_manager_instance
    if _window_manager_instance is None:
        _window_manager_instance = WindowsWindowManager()
    return _window_manager_instance


def shutdown_window_manager():
    """进程退出时清理 WindowsWindowManager 单例（COM Release / CoUninitialize）

    由 ``platform.shutdown_system()`` 调用；重复调用安全。
    同时释放进程级共享的 DirectComposition 设备链（若存在）。
    """
    global _window_manager_instance
    if _window_manager_instance is not None:
        _window_manager_instance.cleanup()
        _window_manager_instance = None

    # 进程级共享 DComp 设备链（懒加载；未使用 DComp 后端时为零开销）
    try:
        from .dcomp_renderer import shutdown_dcomp_shared

        shutdown_dcomp_shared()
    except Exception:
        pass


class WindowsWindow(IWindow):
    """Windows 平台窗口实现

    持有窗口句柄 hwnd 和所有每窗口状态（标量属性），直接通过 Win32 API
    操作窗口。WindowsWindowManager 仅作为内部助手，提供窗口类注册、
    WndProc 路由、共享 COM 资源和进程级方法。
    """

    def __init__(
        self,
        title: str,
        width: int,
        height: int,
        x: int = 100,
        y: int = 100,
        icon_path: Optional[str] = None,
    ):
        # 获取进程级 WindowManager（窗口类注册 / WndProc 路由 / 共享 COM）
        self._wm = _get_window_manager()
        # UI 线程亲和性（debug 构建下关键窗口方法会校验）
        self._ui_thread_id = current_thread_id()
        self._destroyed = False

        class_name = "PythonGUIWindow"

        # 注册窗口类（如果尚未注册）
        if class_name not in self._wm._class_names:
            self._wm.register_window_class(class_name, icon_path=icon_path)
        elif icon_path:
            # 如果已经注册但提供了新图标，重新注册
            logger.debug("Window class already registered, icon will be set after creation")

        # ✅ 计算 DPI（hwnd 尚未创建，使用系统 DPI 路径）
        hdc = user32.GetDC(None)
        dpi = gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
        user32.ReleaseDC(None, hdc)
        dpi_scale = dpi / 96.0
        self._wm._dpi_scale = dpi_scale

        # === 初始化每窗口状态（标量属性）===
        self._root_component: Any = None
        self._fullscreen_state: Optional[Dict[str, Any]] = None  # {"style": int, "ex_style": int, "rect": RECT} 全屏前状态
        self._close_handler: Optional[Callable[[], bool]] = None
        self._size_constraints: Optional[Dict[str, int]] = None  # {"min_width", "min_height", "max_width", "max_height"}
        self._cursor_override: Optional[CursorType] = None
        self._ime_cursor_cache: Optional[Tuple[int, int, int, int]] = None  # (x, y, w, h)（物理像素）
        self._ime_caret_created = False
        self._ime_allowed = True
        self._ime_purpose = ImePurpose.NORMAL
        # 本窗口持有的原生资源（替换/销毁时释放，避免句柄泄漏）
        self._owned_icon: Optional[int] = None  # HICON（仅限本窗口创建/加载的图标）
        # 本窗口专属隐藏唤醒窗口（每实例唯一类名，销毁时释放并注销类）
        self._wake_hwnd: Optional[int] = None
        self._wake_class_name: Optional[str] = None
        # 帧调度守卫：已有动画帧定时器在途时重复 schedule_repaint 为 no-op
        self._frame_timer_active = False
        self._scale_factor = 1.0
        self._title_bar_visible: Optional[bool] = True
        self._drag_regions: Optional[List[Rect]] = None  # 逻辑像素，客户区坐标
        self._file_drop_enabled = False
        self._current_dpi = dpi  # 当前 DPI（用于检测变化）
        self._last_monitor: Optional[int] = None  # HMONITOR 上次所在显示器
        self._tracking_mouse_leave = False  # WM_MOUSELEAVE 追踪是否已武装（TME_LEAVE 一次性）

        # 【关键】不使用 WS_VISIBLE，避免窗口创建后立即接收事件
        style = WS_OVERLAPPEDWINDOW  # | WS_VISIBLE

        # ✅ 恢复：不使用 WS_EX_COMPOSITED
        ex_style = 0

        # ✅ 将逻辑像素转换为物理像素（平台层负责 DPI 转换）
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

        self._hwnd = hwnd

        # 保持 WndProc 引用，防止被垃圾回收（窗口类已持有实际使用的 WndProc）
        self._wndproc = self._wm._create_window_proc()

        # 注册到 WindowManager 路由表（hwnd → WindowsWindow）
        self._wm._register_window(self._hwnd, self)

        # 如果窗口类已存在但提供了图标，在创建后设置
        if icon_path and class_name in self._wm._class_names:
            self.set_icon(icon_path)

    @property
    def handle(self) -> Any:
        return self._hwnd

    # === 窗口生命周期 ===

    def show(self):
        """显示窗口（异步重绘，不绕过帧调度）"""
        assert_ui_thread(self, "show")
        user32.ShowWindow(self._hwnd, SW_SHOW)

    def hide(self):
        """隐藏窗口"""
        assert_ui_thread(self, "hide")
        user32.ShowWindow(self._hwnd, 0)  # SW_HIDE

    def destroy(self):
        """销毁窗口并释放窗口级原生资源（幂等）

        重复调用不再向失效句柄发送消息；WM_DESTROY 在 ``_hwnd`` 仍有效时
        同步处理（路由注销依赖句柄），销毁完成后清空 ``_hwnd``。
        """
        assert_ui_thread(self, "destroy")
        if self._destroyed or not self._hwnd:
            return
        self._destroyed = True
        hwnd = self._hwnd
        self._destroy_wake_window()
        self._release_window_resources()
        user32.DestroyWindow(hwnd)
        self._hwnd = None

    def _release_window_resources(self):
        """释放本窗口持有的原生资源：IME caret、自有 HICON（幂等）"""
        # IME caret：部分 IME 依赖其定位组合窗口；窗口销毁时必须释放
        if self._ime_caret_created:
            try:
                user32.DestroyCaret()
            except Exception:
                logger.debug("DestroyCaret failed", exc_info=True)
            self._ime_caret_created = False
        # 本窗口创建/加载的 HICON（外部传入的句柄不释放）
        if self._owned_icon:
            try:
                user32.DestroyIcon(self._owned_icon)
            except Exception:
                logger.debug("DestroyIcon failed", exc_info=True)
            self._owned_icon = None

    def _track_owned_icon(self, h_icon):
        """记录自有图标句柄；替换时释放上一个，避免 HICON 持续增长"""
        if self._owned_icon and self._owned_icon != h_icon:
            try:
                user32.DestroyIcon(self._owned_icon)
            except Exception:
                logger.debug("DestroyIcon failed", exc_info=True)
        self._owned_icon = h_icon or None

    def register_root_component(self, component: Any):
        """
        注册窗口的根组件

        Args:
            component: 根组件（通常是Window对象）
        """
        self._root_component = component

    # === 标题/位置/尺寸 ===

    def set_title(self, title: str):
        """设置窗口标题"""
        user32.SetWindowTextW(self._hwnd, title)

    def get_title(self) -> str:
        """获取窗口标题"""
        buffer = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(self._hwnd, buffer, 256)
        return buffer.value

    def set_position(self, x: int, y: int):
        """
        设置窗口位置

        Args:
            x: 新的 x 坐标（屏幕坐标）
            y: 新的 y 坐标（屏幕坐标）
        """
        assert_ui_thread(self, "set_position")
        flags = 0x0010  # SWP_NOACTIVATE - 不激活窗口
        flags |= 0x0001  # SWP_NOSIZE - 不改变大小
        flags |= 0x0004  # SWP_NOZORDER - 不改变 Z 顺序

        result = user32.SetWindowPos(self._hwnd, None, x, y, 0, 0, flags)

        if not result:
            logger.error("Failed to set window position to (%s, %s)", x, y)

    def set_size(self, width: int, height: int):
        """
        设置窗口大小

        Args:
            width: 新的宽度（逻辑像素，含系统 DPI 与自定义缩放）
            height: 新的高度（逻辑像素，含系统 DPI 与自定义缩放）
        """
        assert_ui_thread(self, "set_size")
        # ✅ 逻辑像素 → 物理像素（get_total_scale = 系统 DPI × 自定义缩放）。
        # 与窗口层逻辑尺寸的换算口径一致：缩放≠1 时 resize(w) 得到的窗口
        # 逻辑宽度仍为 w（否则会被下一帧缩水为 w/scale）。
        total_scale = self.get_total_scale()
        physical_width = int(width * total_scale)
        physical_height = int(height * total_scale)

        flags = 0x0010  # SWP_NOACTIVATE - 不激活窗口
        flags |= 0x0002  # SWP_NOMOVE - 不移动位置
        flags |= 0x0004  # SWP_NOZORDER - 不改变 Z 顺序

        result = user32.SetWindowPos(self._hwnd, None, 0, 0, physical_width, physical_height, flags)

        if not result:
            logger.error("Failed to set window size to %sx%s (logical)", width, height)

    def set_bounds(self, x: int, y: int, width: int, height: int):
        """
        同时设置窗口位置和大小

        Args:
            x: 新的 x 坐标（屏幕坐标）
            y: 新的 y 坐标（屏幕坐标）
            width: 新的宽度（逻辑像素，含系统 DPI 与自定义缩放）
            height: 新的高度（逻辑像素，含系统 DPI 与自定义缩放）
        """
        assert_ui_thread(self, "set_bounds")
        # ✅ 逻辑像素 → 物理像素（口径与 set_size 一致：系统 DPI × 自定义缩放）
        total_scale = self.get_total_scale()
        physical_width = int(width * total_scale)
        physical_height = int(height * total_scale)

        flags = 0x0010  # SWP_NOACTIVATE - 不激活窗口
        flags |= 0x0004  # SWP_NOZORDER - 不改变 Z 顺序

        result = user32.SetWindowPos(self._hwnd, None, x, y, physical_width, physical_height, flags)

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

    def get_position(self) -> tuple:
        """
        获取窗口位置

        Returns:
            (x, y) 元组，表示窗口的左上角坐标
        """
        rect = wintypes.RECT()
        if user32.GetWindowRect(self._hwnd, byref(rect)):
            return (rect.left, rect.top)
        else:
            logger.error("Failed to get window position")
            return (0, 0)

    def get_size(self) -> tuple:
        """
        获取窗口大小

        Returns:
            (width, height) 元组，表示窗口的宽度和高度
        """
        rect = wintypes.RECT()
        if user32.GetWindowRect(self._hwnd, byref(rect)):
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            return (width, height)
        else:
            logger.error("Failed to get window size")
            return (0, 0)

    def get_client_rect(self) -> Rect:
        """获取客户区矩形 - 返回逻辑像素（含系统 DPI × 自定义缩放换算）"""
        rect = wintypes.RECT()
        user32.GetClientRect(self._hwnd, byref(rect))

        # ✅ 物理像素 → 逻辑像素（口径与窗口层逻辑尺寸换算一致）
        physical_width = rect.right - rect.left
        physical_height = rect.bottom - rect.top
        total_scale = self.get_total_scale()
        logical_width = int(physical_width / total_scale)
        logical_height = int(physical_height / total_scale)

        return Rect(rect.left, rect.top, logical_width, logical_height)

    # === 绘制 ===

    def invalidate_rect(self, rect: Optional[Rect] = None):
        """使区域无效，触发重绘 - rect是逻辑像素，需转为物理像素"""
        assert_ui_thread(self, "invalidate_rect")
        if rect:
            dpi_scale = self.get_dpi_scale()
            physical_x = int(rect.x * dpi_scale)
            physical_y = int(rect.y * dpi_scale)
            physical_width = int(rect.width * dpi_scale)
            physical_height = int(rect.height * dpi_scale)

            win_rect = wintypes.RECT(physical_x, physical_y, physical_x + physical_width, physical_y + physical_height)
            user32.InvalidateRect(self._hwnd, byref(win_rect), False)
        else:
            user32.InvalidateRect(self._hwnd, None, False)

    def update(self):
        """强制立即更新窗口（同步发送 WM_PAINT 并等待完成）

        ⚠️ 内部调试/测试用途：绕过帧调度，直接同步绘制。
        常规帧请求请使用 ``schedule_repaint()``（动画）或
        ``invalidate_rect()``（事件驱动重绘）。
        """
        assert_ui_thread(self, "update")
        user32.UpdateWindow(self._hwnd)

    def schedule_repaint(self):
        """调度下一帧重绘（模拟Flutter的scheduleFrame机制）

        Flutter的scheduleFrame()核心设计：
        1. 不立即重绘，而是向系统请求下一个VSync信号
        2. VSync到来时才执行动画+渲染
        3. _hasScheduledFrame防止重复请求

        本实现用SetTimer模拟VSync：
        - 根据显示器实际刷新率计算帧间隔
        - WM_TIMER是最低优先级消息，用户事件优先处理
        - One-shot设计：触发后KillTimer，由 UI 根组件按需重新调度
        - `_frame_timer_active` 防重复：已有帧定时器在途时直接返回，
          避免同 ID SetTimer 重置倒计时导致帧率不可控
        """
        assert_ui_thread(self, "schedule_repaint")
        if self._frame_timer_active:
            return
        ANIMATION_TIMER_ID = 1
        refresh_rate = self.get_monitor_refresh_rate()
        frame_interval_ms = max(1000 // refresh_rate, 1)
        if user32.SetTimer(self._hwnd, ANIMATION_TIMER_ID, frame_interval_ms, None):
            self._frame_timer_active = True

    def stop_animation_timer(self):
        """停止动画定时器（动画结束时调用，类似Flutter取消scheduleFrame）

        当没有活跃动画时，应调用此方法停止定时器，
        避免不必要的定时器消息占用资源。
        """
        assert_ui_thread(self, "stop_animation_timer")
        ANIMATION_TIMER_ID = 1
        if not self._frame_timer_active:
            return
        user32.KillTimer(self._hwnd, ANIMATION_TIMER_ID)
        self._frame_timer_active = False

    # === DPI/缩放 ===

    def get_dpi_scale(self) -> float:
        """获取系统 DPI 缩放比例（不含自定义缩放因子）

        用于逻辑像素 ↔ 物理像素 之间的转换：
            physical = logical * dpi_scale * custom_scale

        Returns:
            DPI 缩放比例（1.0 = 96 DPI, 1.25 = 120 DPI, 1.5 = 144 DPI, 2.0 = 192 DPI）
        """
        try:
            # 优先尝试 GetDpiForWindow（Win10 1607+），失败则用 GetDeviceCaps
            try:
                dpi = user32.GetDpiForWindow(self._hwnd)
            except (AttributeError, OSError):
                hdc = user32.GetDC(self._hwnd)
                if hdc:
                    dpi = gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
                    user32.ReleaseDC(self._hwnd, hdc)
                else:
                    hdc = user32.GetDC(None)
                    dpi = gdi32.GetDeviceCaps(hdc, 88)
                    user32.ReleaseDC(None, hdc)

            # 标准 DPI 是 96
            scale = float(dpi) / 96.0
            self._wm._dpi_scale = scale
            return scale
        except Exception:
            logger.warning("Failed to get DPI scale, using cached value %s", self._wm._dpi_scale, exc_info=True)
            return self._wm._dpi_scale

    def get_total_scale(self) -> float:
        """获取总缩放比例（系统 DPI * 自定义缩放）

        Returns:
            总缩放比例
        """
        return self.get_dpi_scale() * self._scale_factor

    # ---- 消息坐标解码（统一 GET_X/Y_LPARAM 有符号语义）----

    def _client_point_from_lparam(self, lparam: int) -> Tuple[int, int]:
        """lparam 客户区坐标（物理像素）→ 逻辑像素

        lparam 低/高 16 位为有符号客户区坐标：
        - 拖拽出窗口时 x/y 为负（如 -5）
        - 无符号解码会把 -5 变成 65531（历史 bug）
        """
        x, y = decode_point(lparam)
        return physical_to_logical(x, y, self.get_total_scale())

    def _screen_point_from_lparam(self, lparam: int) -> Tuple[int, int]:
        """lparam 屏幕坐标（物理像素）→ 客户区逻辑像素

        lparam 低/高 16 位为有符号屏幕坐标（多屏负坐标），
        先 ScreenToClient 转换为客户区物理像素，再换算为逻辑像素。
        """
        x, y = decode_point(lparam)
        pt = wintypes.POINT(x, y)
        user32.ScreenToClient(self._hwnd, byref(pt))
        return physical_to_logical(pt.x, pt.y, self.get_total_scale())

    def set_scale_factor(self, scale: float):
        """设置自定义缩放因子

        Args:
            scale: 缩放比例
        """
        self._scale_factor = scale

    def get_scale_factor(self) -> float:
        """获取自定义缩放因子

        Returns:
            缩放比例，默认 1.0
        """
        return self._scale_factor

    def get_monitor_refresh_rate(self) -> int:
        """获取窗口所在显示器的刷新率(Hz)

        使用 GetDeviceCaps(VREFRESH) 查询，适配不同刷新率的显示器。
        对于多显示器环境，查询窗口所在显示器的刷新率。
        返回值0或1表示默认刷新率，此时回退到60Hz。
        """
        hdc = user32.GetDC(self._hwnd)
        if hdc:
            VREFRESH = 116
            refresh_rate = gdi32.GetDeviceCaps(hdc, VREFRESH)
            user32.ReleaseDC(self._hwnd, hdc)
            if refresh_rate <= 1:
                return 60
            return int(refresh_rate)
        return 60

    def get_refresh_rate(self) -> int:
        """获取屏幕刷新率

        Returns:
            刷新率（Hz），例如 60、120、144 等。失败时返回默认值 60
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

            if self._hwnd:
                # 获取窗口所在的显示器
                monitor = user32.MonitorFromWindow(
                    self._hwnd,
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

    # === IME ===

    def set_ime_cursor_area(self, x: float, y: float, width: float, height: float):
        """设置 IME 光标区域，参考 Qt 的实现方案

        Qt 方案:
        - Composition: CFS_FORCE_POSITION — 强制在 ptCurrentPos 显示
        - Candidate: CFS_EXCLUDE — 候选窗口避开 rcArea 区域（显示在下方）
        - 创建不可见 caret，部分中文输入法依赖 caret 位置定位窗口

        Args:
            x: 光标区域左上角 x（客户区坐标，逻辑像素）
            y: 光标区域左上角 y（客户区坐标，逻辑像素）
            width: 光标区域宽度（逻辑像素）
            height: 光标区域高度（逻辑像素）
        """
        try:
            dpi_scale = self.get_dpi_scale()
            x_physical = int(x * dpi_scale)
            y_physical = int(y * dpi_scale)
            w_physical = max(1, int(width * dpi_scale))
            h_physical = max(1, int(height * dpi_scale))

            self._ime_cursor_cache = (x_physical, y_physical, w_physical, h_physical)

            self._create_ime_caret(x_physical, y_physical, h_physical)
            self._apply_ime_position_sync()
        except Exception:
            pass

    def _create_ime_caret(self, x: int, y: int, h: int):
        """创建不可见 caret，参考 Qt 实现：部分中文输入法依赖 caret 定位窗口

        caret 由窗口持有，销毁窗口时通过 ``_release_window_resources`` 调用
        ``DestroyCaret`` 释放（系统同时回收 caret 位图），避免 GDI 资源泄漏。
        """
        try:
            if not self._ime_caret_created:
                bmp_data = ctypes.c_uint32(0)
                transparent_bmp = windll.gdi32.CreateBitmap(2, 2, 1, 1, ctypes.byref(bmp_data))
                if transparent_bmp:
                    created = windll.user32.CreateCaret(self._hwnd, transparent_bmp, 0, 0)
                    if created:
                        self._ime_caret_created = True
                    else:
                        # CreateCaret 失败：位图未被 caret 接管，必须自行删除
                        windll.gdi32.DeleteObject(transparent_bmp)
            windll.user32.SetCaretPos(x, y + h)
            windll.user32.ShowCaret(self._hwnd)
        except Exception:
            pass

    def _apply_ime_position_sync(self):
        """同步设置 IME 组合窗口和候选窗口位置，参考 Qt 方案"""
        from ctypes.wintypes import POINT
        from ctypes.wintypes import RECT as WIN_RECT

        cached = self._ime_cursor_cache
        if not cached:
            return

        x, y, w, h = cached

        himc = windll.imm32.ImmGetContext(self._hwnd)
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
            windll.imm32.ImmReleaseContext(self._hwnd, himc)

    def set_ime_allowed(self, allowed: bool):
        """启用或禁用 IME 输入，与 winit 的 set_ime_allowed 接口保持一致

        Args:
            allowed: True 启用 IME，False 禁用 IME
        """
        self._ime_allowed = allowed

        if allowed:
            windll.imm32.ImmAssociateContextEx(self._hwnd, None, 0x0010)
        else:
            windll.imm32.ImmAssociateContextEx(self._hwnd, None, 0)

    def set_ime_purpose(self, purpose: ImePurpose):
        """设置 IME 输入目的，与 winit 的 set_ime_purpose 接口保持一致

        Args:
            purpose: IME 输入目的（NORMAL / PASSWORD / TERMINAL）
        """
        self._ime_purpose = purpose

        if purpose == ImePurpose.PASSWORD:
            self.set_ime_allowed(False)
        else:
            self.set_ime_allowed(True)

    # === 窗口状态 ===

    def minimize(self):
        """最小化窗口"""
        assert_ui_thread(self, "minimize")
        user32.ShowWindow(self._hwnd, SW_MINIMIZE)

    def maximize(self):
        """最大化窗口"""
        assert_ui_thread(self, "maximize")
        user32.ShowWindow(self._hwnd, SW_MAXIMIZE)

    def restore(self):
        """恢复窗口（从最小化/最大化状态恢复）"""
        assert_ui_thread(self, "restore")
        user32.ShowWindow(self._hwnd, SW_RESTORE)

    def is_visible(self) -> bool:
        """检查窗口是否可见

        Returns:
            如果窗口可见返回 True，否则返回 False
        """
        return bool(user32.IsWindowVisible(self._hwnd) != 0)

    def is_minimized(self) -> bool:
        """检查窗口是否最小化

        Returns:
            如果窗口最小化返回 True，否则返回 False
        """
        style = _GetWindowLong(self._hwnd, GWL_STYLE)
        return bool((style & WS_MINIMIZE) != 0)

    def is_maximized(self) -> bool:
        """检查窗口是否最大化

        Returns:
            如果窗口最大化返回 True，否则返回 False
        """
        # 使用 GetWindowLong 获取窗口样式
        style = _GetWindowLong(self._hwnd, GWL_STYLE)
        return bool((style & WS_MAXIMIZE) != 0)

    def enter_fullscreen(self):
        """进入全屏模式（安全的全屏实现）"""
        assert_ui_thread(self, "enter_fullscreen")
        # 如果已经在全屏模式，不重复操作
        if self._fullscreen_state is not None:
            logger.debug("Already in fullscreen")
            return

        # 保存当前窗口状态
        style = _GetWindowLong(self._hwnd, GWL_STYLE)
        ex_style = _GetWindowLong(self._hwnd, GWL_EXSTYLE)

        rect = wintypes.RECT()
        user32.GetWindowRect(self._hwnd, byref(rect))

        # 保存状态
        self._fullscreen_state = {"style": style, "ex_style": ex_style, "rect": rect}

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
        _SetWindowLong(self._hwnd, GWL_STYLE, new_style)
        _SetWindowLong(self._hwnd, GWL_EXSTYLE, 0)

        # 第2步：设置窗口位置和大小为整个屏幕，并置顶
        logger.debug("Fullscreen step 2: Setting fullscreen position")
        user32.SetWindowPos(
            self._hwnd,
            HWND_TOPMOST,
            0,
            0,
            screen_width,
            screen_height,
            0x0040,  # SWP_SHOWWINDOW
        )

        # 第3步：显示窗口（异步重绘，不绕过帧调度）
        logger.debug("Fullscreen step 3: Showing and invalidating window")
        user32.ShowWindow(self._hwnd, 3)  # SW_MAXIMIZE
        user32.InvalidateRect(self._hwnd, None, False)

        logger.debug("Fullscreen activated successfully")

    def exit_fullscreen(self):
        """退出全屏模式"""
        assert_ui_thread(self, "exit_fullscreen")
        # 如果不在全屏模式，不操作
        if self._fullscreen_state is None:
            logger.debug("Not in fullscreen")
            return

        logger.debug("Restoring from fullscreen...")

        try:
            # 恢复之前的状态
            state = self._fullscreen_state
            self._fullscreen_state = None

            rect = state["rect"]
            width = rect.right - rect.left
            height = rect.bottom - rect.top

            logger.debug("Exit fullscreen target: pos=(%s,%s) size=%sx%s", rect.left, rect.top, width, height)

            logger.debug("Exit fullscreen step 1: Restoring window state")
            user32.ShowWindow(self._hwnd, SW_RESTORE)
            # 不再用 time.sleep 等待恢复动画：SetWindowPos 会同步发送
            # WM_WINDOWPOSCHANGING/CHANGED，后续定位/尺寸以最新窗口状态为准；
            # 阻塞 UI 线程只会冻结消息循环（T3.4）。
            # 检查全屏前是否处于置顶状态，退出时保留
            WS_EX_TOPMOST = 0x00000008
            was_topmost = (state["ex_style"] & WS_EX_TOPMOST) != 0
            insert_after = HWND_TOPMOST if was_topmost else HWND_NOTOPMOST
            logger.debug("Exit fullscreen: was_topmost=%s", was_topmost)

            logger.debug("Exit fullscreen step 2: Setting position and size")
            result = user32.SetWindowPos(
                self._hwnd, insert_after, rect.left, rect.top, width, height, 0x0040 | 0x0020
            )

            if result == 0:
                error_code = windll.kernel32.GetLastError()
                logger.error("Exit fullscreen SetWindowPos failed: %s", error_code)
            else:
                logger.debug("Exit fullscreen SetWindowPos succeeded")

            # 第3步：现在恢复窗口样式
            logger.debug("Exit fullscreen step 3: Restoring window styles")
            _SetWindowLong(self._hwnd, GWL_STYLE, state["style"])
            _SetWindowLong(self._hwnd, GWL_EXSTYLE, state["ex_style"])

            # 第4步：再次设置位置和大小（确保生效）
            logger.debug("Exit fullscreen step 4: Re-applying position and size")
            user32.SetWindowPos(
                self._hwnd,
                insert_after,
                rect.left,
                rect.top,
                width,
                height,
                0x0040 | 0x0020,  # SWP_SHOWWINDOW | SWP_FRAMECHANGED
            )

            # 验证窗口是否真的恢复了
            new_rect = wintypes.RECT()
            user32.GetWindowRect(self._hwnd, byref(new_rect))
            actual_width = new_rect.right - new_rect.left
            actual_height = new_rect.bottom - new_rect.top
            logger.debug(
                "Exit fullscreen actual: pos=(%s,%s) size=%sx%s",
                new_rect.left,
                new_rect.top,
                actual_width,
                actual_height,
            )

            # 第5步：异步请求重绘（不绕过帧调度）
            logger.debug("Exit fullscreen step 5: Invalidating window")
            user32.InvalidateRect(self._hwnd, None, False)

            logger.debug("Exit fullscreen success")
        except Exception as e:
            logger.exception("Exit fullscreen error: %s", e)

    def is_fullscreen(self) -> bool:
        """检查窗口是否处于全屏模式

        Returns:
            如果窗口全屏返回 True，否则返回 False
        """
        return self._fullscreen_state is not None

    # === 透明度/置顶 ===

    def set_opacity(self, opacity: float) -> bool:
        """设置窗口透明度

        Args:
            opacity: 透明度 (0.0-1.0)，1.0 为完全不透明，0.0 为完全透明

        Returns:
            是否成功
        """
        if not 0.0 <= opacity <= 1.0:
            raise ValueError("Opacity must be between 0.0 and 1.0")

        try:
            # 获取当前扩展样式
            ex_style = _GetWindowLong(self._hwnd, GWL_EXSTYLE)

            # 添加 WS_EX_LAYERED 样式（如果还没有）
            if not (ex_style & WS_EX_LAYERED):
                _SetWindowLong(self._hwnd, GWL_EXSTYLE, ex_style | WS_EX_LAYERED)

            # 设置透明度 (0-255)
            alpha = int(opacity * 255)
            result = user32.SetLayeredWindowAttributes(
                self._hwnd,
                0,  # crKey - 颜色键（不使用）
                alpha,  # bAlpha - 透明度
                LWA_ALPHA,  # 使用 Alpha 通道
            )

            if result:
                logger.debug("Window opacity set to %.2f (%s/255)", opacity, alpha)
            else:
                error_code = windll.kernel32.GetLastError()
                logger.error("Failed to set window opacity: %s", error_code)

            return bool(result != 0)
        except Exception as e:
            logger.error("Window opacity error: %s", e)
            return False

    def get_opacity(self) -> float:
        """获取窗口透明度

        Returns:
            透明度值 (0.0-1.0)，失败返回 1.0
        """
        try:
            flags = wintypes.DWORD()
            color_key = wintypes.COLORREF()
            alpha = wintypes.BYTE()

            result = user32.GetLayeredWindowAttributes(self._hwnd, byref(color_key), byref(alpha), byref(flags))

            if result and (flags.value & LWA_ALPHA):
                opacity = alpha.value / 255.0
                return opacity
            else:
                return 1.0  # 默认不透明
        except Exception as e:
            logger.error("Error getting window opacity: %s", e)
            return 1.0

    def set_topmost(self, topmost: bool = True):
        """设置窗口置顶

        参考 Qt 和 Microsoft PowerToys 的实现：
        1. 先显式设置/清除 WS_EX_TOPMOST 扩展样式（通过 _SetWindowLong）
        2. 再调用 SetWindowPos 调整 Z-order

        Args:
            topmost: True 为置顶，False 为取消置顶
        """
        WS_EX_TOPMOST = 0x00000008

        ex_style = _GetWindowLong(self._hwnd, GWL_EXSTYLE)
        if topmost:
            ex_style |= WS_EX_TOPMOST
        else:
            ex_style &= ~WS_EX_TOPMOST
        _SetWindowLong(self._hwnd, GWL_EXSTYLE, ex_style)

        hwnd_insert_after = HWND_TOPMOST if topmost else HWND_NOTOPMOST

        result = user32.SetWindowPos(
            self._hwnd,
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

    def is_topmost(self) -> bool:
        """检查窗口是否置顶

        Returns:
            如果窗口置顶返回 True，否则返回 False
        """
        try:
            ex_style = _GetWindowLong(self._hwnd, GWL_EXSTYLE)
            # WS_EX_TOPMOST = 0x00000008
            return bool((ex_style & 0x00000008) != 0)
        except Exception as e:
            logger.error("Error checking window topmost: %s", e)
            return False

    # === 标题栏 ===

    def set_title_bar_visible(self, visible: bool):
        """设置窗口标题栏是否可见

        通过修改窗口样式实现：
        - 隐藏标题栏：移除 WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX，
          保留 WS_THICKFRAME（允许调整大小）和 WS_OVERLAPPED 基础样式
        - 显示标题栏：恢复 WS_OVERLAPPEDWINDOW 完整样式

        Args:
            visible: True 显示标题栏，False 隐藏标题栏
        """
        # 窗口样式常量
        WS_CAPTION = 0x00C00000
        WS_THICKFRAME = 0x00040000
        WS_SYSMENU = 0x00080000
        WS_MINIMIZEBOX = 0x00020000
        WS_MAXIMIZEBOX = 0x00010000

        current_style = _GetWindowLong(self._hwnd, GWL_STYLE)

        if visible:
            # 恢复标题栏：添加 WS_OVERLAPPEDWINDOW 的所有组成部分
            new_style = current_style | (WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX)
            self._title_bar_visible = True
        else:
            # 隐藏标题栏：移除标题栏相关样式，保留 WS_THICKFRAME 以支持调整大小
            new_style = current_style & ~(WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX)
            new_style |= WS_THICKFRAME  # 确保可调整大小
            self._title_bar_visible = False

        _SetWindowLong(self._hwnd, GWL_STYLE, new_style)

        # 通知 Windows 窗口框架已改变，需要重新计算非客户区
        # SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_FRAMECHANGED | SWP_NOACTIVATE
        user32.SetWindowPos(self._hwnd, None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0020 | 0x0010)

        # 强制重绘
        user32.InvalidateRect(self._hwnd, None, 1)

        status = "visible" if visible else "hidden"
        logger.debug("Title bar set to %s", status)

    def is_title_bar_visible(self) -> bool:
        """检查窗口标题栏是否可见

        Returns:
            如果标题栏可见返回 True，否则返回 False
        """
        # 优先从缓存中获取
        if self._title_bar_visible is not None:
            return self._title_bar_visible

        # 默认认为标题栏可见（标准窗口样式）
        WS_CAPTION = 0x00C00000
        try:
            style = _GetWindowLong(self._hwnd, GWL_STYLE)
            return bool((style & WS_CAPTION) != 0)
        except Exception as e:
            logger.error("Error checking title bar visibility: %s", e)
            return True

    # === 关闭/约束/焦点 ===

    def set_close_handler(self, handler: Callable[[], bool]):
        """设置窗口关闭处理器（IWindow 契约存储；由 UI 层在 WINDOW_CLOSE 时调用）

        WM_CLOSE 仍转换为 WINDOW_CLOSE 事件；UI 层 Window.handle_event 在关闭前
        同步调用该 handler，返回 False 则阻止关闭。真实窗口与 headless 路径
        共用同一判定，避免平台层与 UI 层重复调用。

        Args:
            handler: 关闭处理函数，返回 True 允许关闭，False 阻止关闭
        """
        self._close_handler = handler
        logger.debug("Close handler registered for window %s", self._hwnd)

    def remove_close_handler(self):
        """移除窗口关闭处理器"""
        if self._close_handler is not None:
            self._close_handler = None
            logger.debug("Close handler removed for window %s", self._hwnd)

    def set_size_constraints(
        self, min_width: int = 0, min_height: int = 0, max_width: int = 0, max_height: int = 0
    ):
        """设置窗口大小约束

        Args:
            min_width: 最小宽度（0 表示无限制）
            min_height: 最小高度（0 表示无限制）
            max_width: 最大宽度（0 表示无限制）
            max_height: 最大高度（0 表示无限制）
        """
        self._size_constraints = {
            "min_width": max(0, min_width),
            "min_height": max(0, min_height),
            "max_width": max(0, max_width),
            "max_height": max(0, max_height),
        }
        logger.debug(
            "Window size constraints set for window %s: min=%sx%s, max=%sx%s",
            self._hwnd,
            min_width,
            min_height,
            max_width,
            max_height,
        )

    def clear_size_constraints(self):
        """清除窗口大小约束"""
        if self._size_constraints is not None:
            self._size_constraints = None
            logger.debug(
                "Window size constraints cleared for window %s",
                self._hwnd,
            )

    def focus(self):
        """将焦点设置到窗口"""
        # 如果窗口最小化，先恢复
        if self.is_minimized():
            self.restore()

        # 设置前台窗口
        result = user32.SetForegroundWindow(self._hwnd)

        if result:
            logger.debug("Focus set to window %s", self._hwnd)
        else:
            # SetForegroundWindow 可能因权限问题失败，尝试其他方法
            user32.ShowWindow(self._hwnd, SW_RESTORE)
            user32.BringWindowToTop(self._hwnd)
            logger.debug("Attempted to focus window %s", self._hwnd)

    def has_focus(self) -> bool:
        """检查窗口是否有焦点

        Returns:
            如果窗口有焦点返回 True，否则返回 False
        """
        try:
            # 获取当前前景窗口
            foreground = user32.GetForegroundWindow()
            return bool(foreground == self._hwnd)
        except Exception as e:
            logger.error("Error checking focus: %s", e)
            return False

    # === 图标 ===

    def set_icon(self, icon, width: int = 0, height: int = 0) -> bool:
        """设置窗口图标（统一接口，内部自动判断类型）

        Args:
            icon: str=文件路径 / bytes=BGRA像素数据 / int=HICON句柄
            width: 图标宽度（仅 bytes 类型需要）
            height: 图标高度（仅 bytes 类型需要）

        Returns:
            是否成功
        """
        if isinstance(icon, str):
            # 文件路径
            return self._set_icon_from_path(icon)
        elif isinstance(icon, (bytes, bytearray)):
            # BGRA 像素数据
            return self._set_icon_from_data(bytes(icon), width, height)
        elif isinstance(icon, int):
            # HICON 句柄
            return self._set_icon_from_handle(icon)
        else:
            logger.warning("Unsupported icon type: %s", type(icon))
            return False

    def _set_icon_from_path(self, icon_path: str) -> bool:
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

        self._track_owned_icon(h_icon)
        user32.SendMessageW(self._hwnd, 0x0080, 1, h_icon)  # ICON_BIG
        user32.SendMessageW(self._hwnd, 0x0080, 0, h_icon)  # ICON_SMALL

        logger.debug("Icon set successfully from %s", icon_path)
        return True

    def _set_icon_from_data(self, data: bytes, width: int, height: int) -> bool:
        """从 BGRA 像素数据设置窗口图标"""
        from .system import create_icon_from_bgra

        h_icon = create_icon_from_bgra(data, width, height)
        if not h_icon:
            logger.error("Failed to create icon from pixel data")
            return False

        self._track_owned_icon(h_icon)
        user32.SendMessageW(self._hwnd, 0x0080, 1, h_icon)  # ICON_BIG
        user32.SendMessageW(self._hwnd, 0x0080, 0, h_icon)  # ICON_SMALL
        return True

    def _set_icon_from_handle(self, handle) -> bool:
        """从 HICON 句柄设置窗口图标"""
        if not handle:
            return False

        # 外部传入的句柄由调用方持有，本窗口不接管所有权（仅释放之前自有的图标）
        self._track_owned_icon(None)
        user32.SendMessageW(self._hwnd, 0x0080, 1, handle)  # ICON_BIG
        user32.SendMessageW(self._hwnd, 0x0080, 0, handle)  # ICON_SMALL
        return True

    # ==================== 任务栏状态控制 ====================

    def set_taskbar_progress(self, current: int, total: int) -> bool:
        """在任务栏按钮上显示进度"""
        if total <= 0:
            return False
        taskbar = self._wm._get_taskbar_list()
        if taskbar is None:
            return False

        interface = cast(taskbar, POINTER(ITaskbarList3)).contents
        vt = interface.lpVtbl.contents
        # HRESULT SetProgressValue(HWND, ULONGLONG completed, ULONGLONG total)
        set_progress = WINFUNCTYPE(c_long, c_void_p, c_void_p, c_ulonglong, c_ulonglong)(vt.SetProgressValue)
        hr = set_progress(taskbar, self._hwnd, int(current), int(total))
        if hr != S_OK:
            logger.error("SetProgressValue failed: 0x%08X", hr & 0xFFFFFFFF)
            return False
        return True

    def set_taskbar_progress_state(self, state: TaskbarProgressState) -> bool:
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

        taskbar = self._wm._get_taskbar_list()
        if taskbar is None:
            return False

        interface = cast(taskbar, POINTER(ITaskbarList3)).contents
        vt = interface.lpVtbl.contents
        # HRESULT SetProgressState(HWND, TBPFLAG)
        set_state = WINFUNCTYPE(c_long, c_void_p, c_void_p, c_uint)(vt.SetProgressState)
        hr = set_state(taskbar, self._hwnd, flag)
        if hr != S_OK:
            logger.error("SetProgressState failed: 0x%08X", hr & 0xFFFFFFFF)
            return False
        return True

    def clear_taskbar_progress(self) -> bool:
        """清除任务栏进度显示"""
        return self.set_taskbar_progress_state(TaskbarProgressState.NONE)

    def flash_taskbar(self, count: int = 3, timeout_ms: int = 0) -> bool:
        """闪烁任务栏按钮以请求用户注意"""
        fwi = FLASHWINFO()
        fwi.cbSize = sizeof(FLASHWINFO)
        fwi.hwnd = self._hwnd
        if count == 0:
            # 持续闪烁直到调用 stop_flash_taskbar（FLASHW_TIMER）
            fwi.dwFlags = FLASHW_ALL | FLASHW_TIMER
        else:
            # 闪烁指定次数（uCount 控制，无需 TIMER）
            fwi.dwFlags = FLASHW_ALL
        fwi.uCount = count
        fwi.dwTimeout = timeout_ms
        return bool(user32.FlashWindowEx(byref(fwi)))

    def stop_flash_taskbar(self) -> bool:
        """停止任务栏闪烁"""
        fwi = FLASHWINFO()
        fwi.cbSize = sizeof(FLASHWINFO)
        fwi.hwnd = self._hwnd
        fwi.dwFlags = FLASHW_STOP
        fwi.uCount = 0
        fwi.dwTimeout = 0
        return bool(user32.FlashWindowEx(byref(fwi)))

    def supports_taskbar_progress(self) -> bool:
        """Windows 7+ 支持任务栏进度"""
        return True

    def supports_taskbar_flash(self) -> bool:
        """Windows 支持任务栏闪烁"""
        return True

    # === 鼠标/光标 ===

    def capture_mouse(self):
        """捕获鼠标输入

        当组件需要跟踪鼠标拖拽等操作时，即使鼠标移出组件范围也能接收事件。
        """
        user32.SetCapture(self._hwnd)

    def release_mouse_capture(self):
        """释放鼠标捕获

        恢复正常的鼠标事件分发。
        """
        user32.ReleaseCapture()

    def _arm_mouse_leave_tracking(self):
        """武装 WM_MOUSELEAVE 追踪（TME_LEAVE 为一次性，需在每次离开后重新武装）"""
        if self._tracking_mouse_leave:
            return
        self._tracking_mouse_leave = True
        try:
            tme = TRACKMOUSEEVENT()
            tme.cbSize = sizeof(TRACKMOUSEEVENT)
            tme.dwFlags = TME_LEAVE
            tme.hwndTrack = self._hwnd
            tme.dwHoverTime = 0
            user32.TrackMouseEvent(byref(tme))
        except Exception as e:
            logger.debug("TrackMouseEvent failed: %s", e)
            self._tracking_mouse_leave = False

    def set_cursor(self, cursor_type: CursorType):
        """设置鼠标光标形状

        Args:
            cursor_type: 光标类型（CursorType 枚举）
        """
        # ✅ 检查是否与当前设置相同，避免重复设置
        if self._cursor_override == cursor_type:
            return

        # ✅ 只保存光标设置，由 WM_SETCURSOR 消息统一处理
        # 不立即调用 SetCursor，避免与 WM_SETCURSOR 冲突导致闪烁
        self._cursor_override = cursor_type

    # === 显示器 ===

    def get_monitor(self) -> Optional[MonitorInfo]:
        """获取窗口所在显示器"""
        if not self._hwnd:
            return None
        hmon = user32.MonitorFromWindow(self._hwnd, MONITOR_DEFAULTTONEAREST)
        if not hmon:
            return None
        return self._wm._build_monitor_info(hmon)

    def move_to_monitor(self, monitor_id: int) -> bool:
        """将窗口移动到指定显示器（monitor_id 为 MonitorInfo.id）

        保持窗口在源工作区的相对位置比例，迁移到目标工作区的对应位置。
        若目标显示器 DPI 不同，由系统发送 WM_DPICHANGED 触发重布局。
        """
        if not self._hwnd or not monitor_id:
            return False
        target = self._wm._build_monitor_info(monitor_id)
        if target is None:
            return False

        # 源工作区相对位置比例迁移到目标工作区
        src = self.get_monitor()
        cur_rect = wintypes.RECT()
        user32.GetWindowRect(self._hwnd, byref(cur_rect))
        cur_w = max(1, cur_rect.right - cur_rect.left)
        cur_h = max(1, cur_rect.bottom - cur_rect.top)

        if src and src.work_rect.width > 0 and src.work_rect.height > 0:
            rel_x = (cur_rect.left - src.work_rect.x) / src.work_rect.width
            rel_y = (cur_rect.top - src.work_rect.y) / src.work_rect.height
            new_x = int(target.work_rect.x + rel_x * target.work_rect.width)
            new_y = int(target.work_rect.y + rel_y * target.work_rect.height)
        else:
            new_x = int(target.work_rect.x)
            new_y = int(target.work_rect.y)

        # 确保不超出目标工作区
        new_x = max(int(target.work_rect.x), min(new_x, int(target.work_rect.right) - cur_w))
        new_y = max(int(target.work_rect.y), min(new_y, int(target.work_rect.bottom) - cur_h))

        user32.SetWindowPos(
            self._hwnd,
            None,
            new_x,
            new_y,
            cur_w,
            cur_h,
            SWP_NOZORDER | SWP_NOACTIVATE,
        )
        self._last_monitor = monitor_id
        return True

    # === 拖拽 ===

    def start_drag(self):
        """启动无边框窗口拖拽

        通过 ReleaseCapture + SendMessage(WM_NCLBUTTONDOWN, HTCAPTION) 实现，
        调用后由系统接管鼠标拖拽流程，窗口跟随鼠标移动。
        应在自定义标题栏组件的 MOUSE_DOWN 事件中调用。
        """
        if not self._hwnd:
            return
        user32.ReleaseCapture()
        user32.SendMessageW(self._hwnd, WM_NCLBUTTONDOWN, HTCAPTION, 0)

    def set_drag_region(self, rects: List[Rect]):
        """设置可拖拽区域

        在指定矩形区域内，WM_NCHITTEST 返回 HTCAPTION，使窗口可被拖动。
        通常用于无边框窗口的自定义标题栏。

        Args:
            rects: 可拖拽矩形列表（逻辑像素，客户区坐标）
        """
        self._drag_regions = list(rects) if rects else []

    def clear_drag_region(self):
        """清除可拖拽区域"""
        self._drag_regions = None

    # === 状态持久化 ===

    def save_state(self) -> Optional[WindowState]:
        """保存窗口状态快照

        包含位置、尺寸、最大化/最小化状态，可用于应用退出时持久化。

        Returns:
            窗口状态快照，失败返回 None
        """
        if not self._hwnd:
            return None
        wp = WINDOWPLACEMENT()
        wp.length = sizeof(WINDOWPLACEMENT)
        if not user32.GetWindowPlacement(self._hwnd, byref(wp)):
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

    def restore_state(self, state: WindowState) -> bool:
        """恢复窗口状态

        Args:
            state: save_state 返回的状态快照

        Returns:
            恢复成功返回 True，失败返回 False
        """
        if not self._hwnd or state is None:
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
        return bool(user32.SetWindowPlacement(self._hwnd, byref(wp)))

    # === 拖放 ===

    def enable_file_drop(self, enabled: bool = True):
        """启用或禁用文件拖放

        启用后，从外部拖入文件会触发 DROP_FILES 事件。

        Args:
            enabled: True 启用，False 禁用
        """
        if not self._hwnd:
            return
        shell32.DragAcceptFiles(self._hwnd, bool(enabled))
        self._file_drop_enabled = bool(enabled)

    # === 事件循环 ===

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

        # ✅ 本窗口专属隐藏唤醒窗口（每实例唯一类名；销毁时释放并注销）
        WM_WAKEUP = 0x0400 + 100  # 自定义唤醒消息

        def wake_func():
            """
            唤醒函数 - 被核心层调用

            通过向隐藏窗口发送消息来唤醒阻塞的 GetMessageW
            """
            if self._wake_hwnd:
                # 发送唤醒消息（PostMessage 是异步的，不会阻塞）
                user32.PostMessageW(self._wake_hwnd, WM_WAKEUP, 0, 0)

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
            if self._wake_hwnd is None:
                self._create_wake_window()

            msg = wintypes.MSG()

            # ✅ 使用阻塞的 GetMessageW 等待下一条消息
            # 依赖 wake_func 来唤醒（当定时器回调提交时）
            result = user32.GetMessageW(byref(msg), None, 0, 0)

            if result == 0:  # WM_QUIT
                self._destroy_wake_window()
                return False

            if result == -1:  # Error
                logger.error("GetMessageW failed: %s", kernel32.GetLastError())
                self._destroy_wake_window()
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
            if self._wake_hwnd is None:
                self._create_wake_window()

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

    def _create_wake_window(self):
        """创建本窗口专属的隐藏唤醒窗口（每实例唯一类名，幂等）

        历史缺陷：类名进程级固定（"TinyGUIWakeWindow"），第二次 run()/多窗口时
        RegisterClassExW 失败被静默忽略 → wake_func 永久 no-op，定时器回调停摆。
        现在类名含实例 id，注册/建窗失败记录 error，并在窗口销毁时释放 + 注销类。
        """
        if self._wake_hwnd:
            return self._wake_hwnd

        class_name = f"TinyGUIWakeWindow_{id(self)}"

        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.style = 0
        wc.lpfnWndProc = cast(user32.DefWindowProcW, c_void_p).value
        wc.cbClsExtra = 0
        wc.cbWndExtra = 0
        wc.hInstance = kernel32.GetModuleHandleW(None)
        wc.hIcon = None
        wc.hCursor = None
        wc.hbrBackground = None
        wc.lpszMenuName = None
        wc.lpszClassName = class_name
        wc.hIconSm = None

        atom = user32.RegisterClassExW(ctypes.byref(wc))
        if not atom:
            logger.error(
                "RegisterClassExW failed for wake window class %s (err=%s)", class_name, kernel32.GetLastError()
            )
            return None

        wake_hwnd = user32.CreateWindowExW(
            0, class_name, None, 0, 0, 0, 0, 0, None, None, ctypes.c_void_p(wc.hInstance), None
        )
        if not wake_hwnd:
            logger.error("CreateWindowExW failed for wake window (err=%s)", kernel32.GetLastError())
            user32.UnregisterClassW(class_name, wc.hInstance)
            return None

        self._wake_hwnd = wake_hwnd
        self._wake_class_name = class_name
        return wake_hwnd

    def _destroy_wake_window(self):
        """销毁唤醒窗口并注销其窗口类（幂等）"""
        if self._wake_hwnd:
            user32.DestroyWindow(self._wake_hwnd)
            self._wake_hwnd = None
        if self._wake_class_name:
            user32.UnregisterClassW(self._wake_class_name, kernel32.GetModuleHandleW(None))
            self._wake_class_name = None

    def post_quit_message(self, code: int = 0):
        """发送退出消息"""
        user32.PostQuitMessage(code)

    # ==================== WndProc 派发（由 WindowsWindowManager 路由调用）====================

    def _dispatch_message(self, msg: int, wparam: int, lparam: int) -> int:
        """
        窗口消息派发入口（由 WindowManager 的 WndProc 路由调用）

        职责：
        1. 接收 Windows 消息
        2. 尝试处理特殊消息（如 WM_ERASEBKGND）
        3. 将其他消息转换为 Event 并分发给根组件
        4. 未处理的消息交给 DefWindowProc

        严格遵循平台层职责：只做消息转发，不包含 UI 业务逻辑
        """
        try:
            # 第1步：尝试处理特殊消息（WM_PAINT、WM_DESTROY等需要立即响应的消息）
            special_result = self._handle_special_message(msg, wparam, lparam)
            if special_result is not None:
                return special_result

            # 第2步：将平台消息转换为Event并入队
            event = self._convert_message_to_event(msg, wparam, lparam)

            if event:
                # 第3步：找到根组件
                root = self._root_component
                if root:
                    # ✅ 统一消息处理：将事件处理包装成回调，提交到窗口级别的事件循环
                    # 这样所有事件（平台+组件）都通过同一个队列在主线程按顺序处理
                    # ✅ 使用窗口自己的 event_loop，而不是全局的
                    if hasattr(root, "event_loop"):
                        root.event_loop.post_event(lambda e=event, r=root: r.handle_event(e))

                    # 返回0表示已接收（实际处理在下一轮循环）
                    return 0

            # 第4步：未处理的消息交给默认窗口过程
            return int(
                user32.DefWindowProcW(
                    ctypes.c_void_p(self._hwnd), ctypes.c_uint(msg), ctypes.c_void_p(wparam), ctypes.c_void_p(lparam)
                )
            )
        except Exception:
            # ✅ WndProc 中任何异常都不能向外抛（ctypes 会吞掉异常并返回 0，
            # 对 WM_NCHITTEST 等消息返回 0 = HTNOWHERE 会导致窗口无法操作）。
            # 记录日志后回退到 DefWindowProcW，确保窗口保持响应。
            logger.error("[WndProc] Error dispatching message 0x%04X (wparam=0x%X)", msg, wparam, exc_info=True)
            return int(
                user32.DefWindowProcW(
                    ctypes.c_void_p(self._hwnd), ctypes.c_uint(msg), ctypes.c_void_p(wparam), ctypes.c_void_p(lparam)
                )
            )

    def _handle_special_message(self, msg: int, wparam: int, lparam: int) -> Optional[int]:
        """
        处理必须在窗口过程中直接处理的特殊 Windows 消息

        这些消息不能转换为 Event，必须在窗口过程中立即处理。
        遵循平台层职责：只做必要的系统级处理，不包含 UI 业务逻辑。

        Args:
            msg: Windows 消息类型
            wparam: 消息参数
            lparam: 消息参数

        Returns:
            如果消息已处理，返回结果值；否则返回 None（继续正常流程）
        """
        # ✅ WM_PAINT = 0x000F - 必须在 window_proc 中立即处理
        # 因为 WM_PAINT 必须调用 EndPaint 来验证区域，否则 Windows 会不断生成新的 WM_PAINT
        # 只通过 IRootHost 窄接口驱动 UI，不访问 UI 私有状态
        if msg == 0x000F:
            root = self._root_component
            if root and hasattr(root, "on_paint_requested"):
                root.on_paint_requested(self._hwnd)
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
        # One-shot设计：触发后立即KillTimer，由 UI 根组件按需重新调度
        ANIMATION_TIMER_ID = 1
        if msg == 0x0113:
            if wparam == ANIMATION_TIMER_ID:
                user32.KillTimer(self._hwnd, ANIMATION_TIMER_ID)
                self._frame_timer_active = False
                root = self._root_component
                if root and hasattr(root, "on_animation_timer"):
                    root.on_animation_timer()
                else:
                    user32.InvalidateRect(self._hwnd, None, False)
            else:
                root = self._root_component
                if root and hasattr(root, "on_timer"):
                    root.on_timer(wparam)
            return 0

        # === WM_MOUSELEAVE = 0x02A3 - 鼠标离开客户区 ===
        # 由 TrackMouseEvent(TME_LEAVE) 触发，通知 UI 层清理悬停状态。
        elif msg == 0x02A3:
            self._tracking_mouse_leave = False
            root = self._root_component
            if root and hasattr(root, "on_pointer_leave"):
                root.on_pointer_leave()
            return 0

        # === WM_CAPTURECHANGED = 0x0215 - 鼠标捕获转移 ===
        # 捕获被系统/其他窗口夺走（如 Alt+Tab）时清理逻辑捕获状态，
        # 避免后续鼠标事件被错误路由给已结束拖拽的组件。
        elif msg == 0x0215:
            if lparam != self._hwnd:
                root = self._root_component
                if root and hasattr(root, "on_capture_lost"):
                    root.on_capture_lost()
            return None  # 继续默认处理

        # WM_ERASEBKGND = 0x0014 - 背景擦除消息
        # 告诉 Windows 我们自己处理背景，避免闪烁
        if msg == 0x0014:
            return 1

        # ✅ WM_SETCURSOR = 0x0020 - 设置光标消息
        # lParam: LOWORD = hit-test code, HIWORD = 鼠标消息标识符
        # 参考 MSDN 标准做法: https://learn.microsoft.com/en-us/windows/win32/learnwin32/setting-the-cursor-image
        elif msg == 0x0020:
            hit_test_code = unsigned_low_word(lparam)  # LOWORD = hit-test code

            # ✅ 非客户区（标题栏、边框等）：交给 DefWindowProc 处理
            # HTCLIENT = 1，客户区由我们自行处理
            if hit_test_code != 1:
                return int(
                    user32.DefWindowProcW(
                        ctypes.c_void_p(self._hwnd),
                        ctypes.c_uint(msg),
                        ctypes.c_void_p(wparam),
                        ctypes.c_void_p(lparam),
                    )
                )

            # ✅ 客户区：直接设置光标，不调用 DefWindowProc
            # 避免 DefWindowProc 先将光标设为窗口类光标（IDC_ARROW）再被我们覆盖，导致闪烁
            if cursor_type := self._cursor_override:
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
            constraints = self._size_constraints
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
                self._apply_ime_position_sync()
            return None  # 让 DefWindowProc 正确初始化 IME 上下文

        # WM_IME_STARTCOMPOSITION = 0x010D - IME 开始组合（IME 窗口即将显示）
        elif msg == 0x010D:
            self._apply_ime_position_sync()
            return None  # 继续派发事件给组件

        # WM_IME_COMPOSITION = 0x010F - IME 组合更新（部分 IME 在此重设位置）
        elif msg == 0x010F:
            self._apply_ime_position_sync()
            return None  # 继续派发事件给组件

        # WM_IME_NOTIFY = 0x0282 - IME 通知事件
        elif msg == 0x0282:
            IMN_OPENCANDIDATE = 0x0004
            if wparam == IMN_OPENCANDIDATE:
                self._apply_ime_position_sync()
            return 0

        # WM_IME_ENDCOMPOSITION = 0x010E - IME 结束组合
        elif msg == 0x010E:
            return None  # 继续派发事件给组件

        # === WM_NCHITTEST - 非客户区命中测试（无边框窗口拖拽）===
        elif msg == WM_NCHITTEST:
            # 仅当窗口设置了拖拽区域时拦截
            regions = self._drag_regions
            if regions:
                # lparam 为屏幕坐标（有符号），统一解码 → 客户区逻辑像素
                lx, ly = self._screen_point_from_lparam(lparam)
                for r in regions:
                    if r.x <= lx < r.right and r.y <= ly < r.bottom:
                        return HTCAPTION  # 命中可拖拽区域
                return HTCLIENT  # 客户区其他位置
            # 无拖拽区域：交给默认处理
            return None

        # === WM_DPICHANGED - DPI 变化（应用系统建议的新矩形）===
        elif msg == WM_DPICHANGED:
            # wparam 低字 = 新 x DPI，高字 = 新 y DPI
            new_dpi_x = unsigned_low_word(wparam)
            new_dpi_y = unsigned_high_word(wparam)
            new_dpi = new_dpi_x if new_dpi_x else new_dpi_y
            old_dpi = self._current_dpi or 96
            # lparam 指向建议的新窗口矩形（物理像素）
            suggested = ctypes.cast(lparam, ctypes.POINTER(wintypes.RECT)).contents
            user32.SetWindowPos(
                self._hwnd,
                None,
                suggested.left,
                suggested.top,
                suggested.right - suggested.left,
                suggested.bottom - suggested.top,
                SWP_NOZORDER | SWP_NOACTIVATE,
            )
            self._current_dpi = new_dpi
            scale = new_dpi / 96.0
            # 投递 DPI_CHANGED 事件通知 UI 重布局
            event = DpiChangedInputEvent(
                EventType.DPI_CHANGED,
                DpiChangedEvent(old_dpi=old_dpi, new_dpi=new_dpi, scale=scale),
                source=self._hwnd,
            )
            self._post_window_event(event)
            return 0  # 已处理（应用了建议矩形）

        # === WM_SETTINGCHANGE - 系统设置变化（经 ISystemTheme 公共接口转发）===
        elif msg == WM_SETTINGCHANGE:
            # 区域过滤是 Windows 平台实现细节：仅 "ImmersiveColorSet"（主题变化）
            # 需要通知主题子系统；抽象层只暴露 refresh_from_system() 公共入口。
            try:
                region = ctypes.c_wchar_p(lparam).value if lparam else None
                if region == "ImmersiveColorSet":
                    from .. import get_system

                    get_system().theme.refresh_from_system()
            except Exception:
                logger.debug("WM_SETTINGCHANGE forward failed", exc_info=True)
            return None  # 继续让默认处理

        # 其他消息不在此处理
        return None

    def _post_window_event(self, event):
        """将 Event 投递到窗口的事件循环（异步入队）

        供 _handle_special_message 中需同步处理但又需投递事件的消息使用
        （如 WM_DPICHANGED 已应用建议矩形后通知 UI 重布局）。
        复用 _dispatch_message 中的入队逻辑。
        """
        root = self._root_component
        if root and hasattr(root, "event_loop"):
            root.event_loop.post_event(lambda e=event, r=root: r.handle_event(e))

    def _check_monitor_changed(self):
        """检查窗口是否跨屏移动，变化时投递 MONITOR_CHANGED 事件

        在 WM_MOVE / WM_SIZE(SIZE_RESTORED) 中调用。
        首次记录不触发事件，仅初始化 _last_monitor。
        """
        if not self._hwnd:
            return
        hmon = user32.MonitorFromWindow(self._hwnd, MONITOR_DEFAULTTONEAREST)
        if not hmon:
            return
        last = self._last_monitor
        if last is None:
            # 首次记录，不触发事件
            self._last_monitor = hmon
            return
        if hmon != last:
            self._last_monitor = hmon
            event = MonitorChangedInputEvent(
                EventType.MONITOR_CHANGED,
                MonitorChangedEvent(monitor_handle=hmon, reason="window_moved"),
                source=self._hwnd,
            )
            self._post_window_event(event)

    def _convert_message_to_event(self, msg: int, wparam: int, lparam: int) -> Optional[Event]:
        """将Windows消息转换为Event对象（不包括WM_PAINT和WM_DESTROY）- 鼠标坐标转为逻辑像素"""
        # ✅ 获取总缩放比例（系统 DPI * 自定义缩放）
        total_scale = self.get_total_scale()

        #  WM_PAINT = 0x000F - 不再转换为 Event，由 window_proc 直接处理
        # 因为 WM_PAINT 必须立即处理并调用 EndPaint，否则 Windows 会不断生成新的 WM_PAINT
        if msg == 0x000F:
            return None  # 不转换为 Event

        # ✅ WM_CLOSE = 0x0010 - 窗口关闭消息（用户点击标题栏X按钮）
        # 转换为 WINDOW_CLOSE 事件，让 Window 层决定如何处理
        elif msg == 0x0010:
            return WindowInputEvent(EventType.WINDOW_CLOSE, WindowEvent(), source=self._hwnd)

        # WM_LBUTTONDOWN = 0x0201
        if msg == 0x0201:
            x, y = self._client_point_from_lparam(lparam)
            # 检测 Shift 和 Ctrl 键状态
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0  # VK_SHIFT
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0  # VK_CONTROL
            return MouseInputEvent(
                EventType.MOUSE_DOWN,
                MouseEvent(x=x, y=y, button="left", shift=shift_pressed, ctrl=ctrl_pressed),
                source=self._hwnd,
            )

        # WM_LBUTTONUP = 0x0202
        elif msg == 0x0202:
            x, y = self._client_point_from_lparam(lparam)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseInputEvent(
                EventType.MOUSE_UP,
                MouseEvent(x=x, y=y, button="left", shift=shift_pressed, ctrl=ctrl_pressed),
                source=self._hwnd,
            )

        # WM_LBUTTONDBLCLK = 0x0203
        # ✅ 双击由框架层合成，此处将 DBLCLK 当作第二次 MOUSE_DOWN 处理
        # Windows 双击消息序列：DOWN → UP → DBLCLK → UP
        elif msg == 0x0203:
            x, y = self._client_point_from_lparam(lparam)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseInputEvent(
                EventType.MOUSE_DOWN,
                MouseEvent(x=x, y=y, button="left", shift=shift_pressed, ctrl=ctrl_pressed),
                source=self._hwnd,
            )

        # WM_RBUTTONDOWN = 0x0204 - 鼠标右键按下
        elif msg == 0x0204:
            x, y = self._client_point_from_lparam(lparam)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseInputEvent(
                EventType.MOUSE_DOWN,
                MouseEvent(x=x, y=y, button="right", shift=shift_pressed, ctrl=ctrl_pressed),
                source=self._hwnd,
            )

        # WM_RBUTTONUP = 0x0205 - 鼠标右键释放
        elif msg == 0x0205:
            x, y = self._client_point_from_lparam(lparam)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseInputEvent(
                EventType.MOUSE_UP,
                MouseEvent(x=x, y=y, button="right", shift=shift_pressed, ctrl=ctrl_pressed),
                source=self._hwnd,
            )

        # WM_CONTEXTMENU = 0x007B - 上下文菜单（右键菜单键或Shift+F10）
        elif msg == 0x007B:
            # 键盘唤出：坐标为 (-1, -1)（有符号解码后才可能命中），使用当前光标位置
            if is_negative_one_point(decode_point(lparam)):
                cursor = wintypes.POINT()
                user32.GetCursorPos(byref(cursor))
                pt = cursor
                user32.ScreenToClient(self._hwnd, byref(pt))
                x, y = physical_to_logical(pt.x, pt.y, total_scale)
            else:
                x, y = self._screen_point_from_lparam(lparam)
            return MouseInputEvent(EventType.CONTEXT_MENU, MouseEvent(x=x, y=y, button="right"), source=self._hwnd)

        # WM_MOUSEMOVE = 0x0200
        elif msg == 0x0200:
            x, y = self._client_point_from_lparam(lparam)
            # ✅ 武装 WM_MOUSELEAVE 追踪：鼠标移出客户区时通知 UI 清理悬停状态
            self._arm_mouse_leave_tracking()
            return MouseInputEvent(EventType.MOUSE_MOVE, MouseEvent(x=x, y=y), source=self._hwnd)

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
            return KeyInputEvent(
                EventType.KEY_DOWN,
                KeyEvent(key_code=wparam, char=char, shift=shift_pressed, ctrl=ctrl_pressed, alt=alt_pressed),
                source=self._hwnd,
            )

        # WM_KEYUP = 0x0101
        elif msg == 0x0101:
            return KeyInputEvent(EventType.KEY_UP, KeyEvent(key_code=wparam), source=self._hwnd)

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
            return KeyInputEvent(EventType.CHAR_INPUT, KeyEvent(key_code=char_code, char=char), source=self._hwnd)

        # WM_SIZE = 0x0005
        # wparam: SIZE_RESTORED=0, SIZE_MINIMIZED=1, SIZE_MAXIMIZED=2, SIZE_MAXSHOW=4, SIZE_MAXHIDE=6
        # ✅ 修复：物理像素 → 逻辑像素（与鼠标事件坐标保持一致）
        elif msg == 0x0005:
            width_physical, height_physical = decode_size(lparam)
            width = round(width_physical / total_scale)
            height = round(height_physical / total_scale)
            size_type = unsigned_low_word(wparam)
            if size_type == 1:
                return WindowInputEvent(
                    EventType.WINDOW_MINIMIZE, WindowEvent(width=width, height=height), source=self._hwnd
                )
            elif size_type == 2:
                return WindowInputEvent(
                    EventType.WINDOW_MAXIMIZE, WindowEvent(width=width, height=height), source=self._hwnd
                )
            else:
                # SIZE_RESTORED：普通调整大小（或从最大化/最小化恢复）
                # 同步检查跨屏变化
                self._check_monitor_changed()
                return WindowInputEvent(
                    EventType.WINDOW_RESIZE, WindowEvent(width=width, height=height), source=self._hwnd
                )

        # WM_MOVE = 0x0003
        # ✅ 修复：物理像素 → 逻辑像素 + 跨屏检测
        elif msg == 0x0003:
            # 屏幕坐标可能为负（多屏左侧/上方监视器）：必须按有符号 16 位解码
            x_physical, y_physical = decode_point(lparam)
            x = round(x_physical / total_scale)
            y = round(y_physical / total_scale)
            self._check_monitor_changed()
            return WindowInputEvent(EventType.WINDOW_MOVE, WindowEvent(x=x, y=y), source=self._hwnd)

        # WM_MOUSEWHEEL = 0x020A - 鼠标滚轮
        elif msg == 0x020A:
            # wparam 的高位字是 delta 值（120 的倍数，有符号）
            # wparam 的低位字是按键状态；lparam 为鼠标屏幕坐标（可为负）
            delta = wheel_delta(wparam)
            logical_x, logical_y = self._screen_point_from_lparam(lparam)

            # 获取修饰键状态
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0

            return MouseInputEvent(
                EventType.MOUSE_WHEEL,
                MouseEvent(x=logical_x, y=logical_y, wheel_delta=delta, ctrl=ctrl_pressed, shift=shift_pressed),
                source=self._hwnd,
            )

        # ✅ WM_MOUSEHWHEEL = 0x020E - 水平鼠标滚轮
        elif msg == 0x020E:
            # wparam 的高位字是 delta 值（120 的倍数，有符号）
            # wparam 的低位字是按键状态；lparam 为鼠标屏幕坐标（可为负）
            delta = wheel_delta(wparam)
            logical_x, logical_y = self._screen_point_from_lparam(lparam)

            # 获取修饰键状态
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0

            return MouseInputEvent(
                EventType.MOUSE_WHEEL,
                MouseEvent(
                    x=logical_x, y=logical_y, wheel_delta_horizontal=delta, ctrl=ctrl_pressed, shift=shift_pressed
                ),
                source=self._hwnd,
            )

        # IME 消息 - 支持中文输入法
        # WM_IME_COMPOSITION = 0x010F - IME 组合事件
        elif msg == 0x010F:
            GCS_COMPSTR = 0x0008  # 组合中字符串
            GCS_RESULTSTR = 0x0800  # 最终结果字符串

            # 先检查 IME 是否被禁用
            if not self._ime_allowed:
                return None

            himc = windll.imm32.ImmGetContext(self._hwnd)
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

                    return KeyInputEvent(EventType.IME_PREEDIT, KeyEvent(key_code=0, char=preedit_text), source=self._hwnd)

                # 处理最终结果字符串
                if lparam & GCS_RESULTSTR:
                    str_len = windll.imm32.ImmGetCompositionStringW(himc, GCS_RESULTSTR, None, 0)
                    if str_len > 0:
                        buffer = ctypes.create_unicode_buffer(str_len // 2 + 1)
                        windll.imm32.ImmGetCompositionStringW(himc, GCS_RESULTSTR, buffer, str_len)

                        ime_text = buffer.value
                        if ime_text:
                            return KeyInputEvent(
                                EventType.IME_COMPOSITION_END, KeyEvent(key_code=0, char=ime_text), source=self._hwnd
                            )
            finally:
                windll.imm32.ImmReleaseContext(self._hwnd, himc)

            return None

        # WM_IME_STARTCOMPOSITION = 0x010D - IME 开始组合
        elif msg == 0x010D:
            return KeyInputEvent(EventType.IME_COMPOSITION_START, KeyEvent(key_code=0, char=""), source=self._hwnd)

        # WM_IME_ENDCOMPOSITION = 0x010E - IME 结束组合
        elif msg == 0x010E:
            return KeyInputEvent(EventType.IME_COMPOSITION_END, KeyEvent(key_code=0, char=""), source=self._hwnd)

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
            return DropFilesInputEvent(
                EventType.DROP_FILES,
                DropFilesEvent(files=files, x=lx, y=ly),
                source=self._hwnd,
            )

        # === WM_ACTIVATEAPP - 应用前后台切换 ===
        elif msg == WM_ACTIVATEAPP:
            # wparam: TRUE = 即将进入前台, FALSE = 即将进入后台
            is_foreground = bool(wparam)
            if is_foreground:
                return WindowInputEvent(EventType.APP_FOREGROUND, WindowEvent(), source=self._hwnd)
            else:
                return WindowInputEvent(EventType.APP_BACKGROUND, WindowEvent(), source=self._hwnd)

        # === WM_ACTIVATE - 窗口激活/失活 ===
        elif msg == WM_ACTIVATE:
            # 低字: WA_INACTIVE=0 / WA_ACTIVE=1 / WA_CLICKACTIVE=2
            activate_state = unsigned_low_word(wparam)
            if activate_state == 0:
                return WindowInputEvent(EventType.WINDOW_BLUR, WindowEvent(), source=self._hwnd)
            else:
                return WindowInputEvent(EventType.WINDOW_FOCUS, WindowEvent(), source=self._hwnd)

        # === WM_DESTROY - 窗口销毁 ===
        elif msg == WM_DESTROY:
            # 释放窗口级原生资源（唤醒窗口/caret/HICON，幂等）
            self._destroy_wake_window()
            self._release_window_resources()
            self._frame_timer_active = False
            # 清理本窗口的状态标量并取消路由注册
            self._drag_regions = None
            self._file_drop_enabled = False
            self._current_dpi = 96
            self._last_monitor = None
            self._wm._unregister_window(self._hwnd)
            return WindowInputEvent(EventType.WINDOW_DESTROY, WindowEvent(), source=self._hwnd)

        return None
