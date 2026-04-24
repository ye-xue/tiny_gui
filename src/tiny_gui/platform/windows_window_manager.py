"""
Windows平台窗口管理器实现
实现平台无关的窗口管理抽象接口
直接调用Windows API，不依赖WindowsBackend
实现事件冒泡机制
"""

import ctypes
import os
import queue
from ctypes import wintypes, windll, byref, Structure, c_int, c_uint, c_void_p, CFUNCTYPE, cast
from typing import Any, Callable, Optional

from .windowing import IWindowManager
from .rendering import Rect
from .events import Event, MouseEventType, KeyEventType, WindowEventType, PaintEvent, MouseEvent, KeyEvent, WindowEvent, EventType
from .cursor import CursorType

# ✅ 导入焦点管理器
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from tiny_gui.core.focus_manager import focus_manager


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
PROCESS_SYSTEM_DPI_AWARE = 1       # System DPI Aware

# 分层窗口相关常量
WS_EX_LAYERED = 0x00080000
LWA_ALPHA = 0x00000002
LWA_COLORKEY = 0x00000001


# ==================== Windows结构体定义 ====================

class WNDCLASS(Structure):
    """窗口类结构"""
    _fields_ = [
        ('style', wintypes.UINT),
        ('lpfnWndProc', c_void_p),
        ('cbClsExtra', c_int),
        ('cbWndExtra', c_int),
        ('hInstance', wintypes.HINSTANCE),
        ('hIcon', c_void_p),      # HICON
        ('hCursor', c_void_p),    # HCURSOR
        ('hbrBackground', c_void_p),  # HBRUSH
        ('lpszMenuName', wintypes.LPCWSTR),
        ('lpszClassName', wintypes.LPCWSTR),
    ]


# ==================== Windows DLL加载 ====================

user32 = windll.user32
gdi32 = windll.gdi32
kernel32 = windll.kernel32

# 设置 GlobalAlloc 和 GlobalLock 的返回类型
kernel32.GlobalAlloc.restype = c_void_p
kernel32.GlobalLock.restype = c_void_p
kernel32.GetLastError.restype = wintypes.DWORD

# 设置 user32 函数的返回类型
user32.GetClipboardData.restype = c_void_p
user32.SetClipboardData.restype = c_void_p

# 定义窗口过程函数类型
WNDPROC = CFUNCTYPE(ctypes.c_long, wintypes.HWND, c_uint, wintypes.WPARAM, wintypes.LPARAM)


class WindowsWindowManager(IWindowManager):
    """Windows窗口管理器实现，支持事件冒泡和高 DPI"""
    
    def __init__(self):
        # 设置 DPI 感知（必须在创建窗口之前调用）
        self._setup_dpi_awareness()
        
        self._window_procs = {}  # 存储每个窗口的WNDPROC引用，防止GC
        self._class_names = set()  # 已注册的窗口类名
        self._root_components = {}  # {hwnd: root_component} 窗口到根组件的映射
        self._mouse_tracking = {}  # {hwnd: {"last_component": component, "is_tracked": bool}}
        self._dpi_scale = 1.0  # DPI 缩放比例
        self._fullscreen_state = {}  # {hwnd: {"style": int, "ex_style": int, "rect": RECT}} 保存全屏前的状态
        self._close_handlers = {}  # {hwnd: handler} 窗口关闭处理器
        self._size_constraints = {}  # {hwnd: {"min_width": int, "min_height": int, "max_width": int, "max_height": int}}
        self._cursor_overrides = {}  # {hwnd: cursor_type} 窗口的光标覆盖设置
        
        # ✅ 主线程回调队列 - 用于将后台线程的UI操作调度到主线程
        self._ui_callback_queue = queue.Queue()
        
        # ✅ 设置定时器管理器的调度器
        from ..core import timer_manager
        timer_manager.set_scheduler(self._schedule_ui_callback)
    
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
                print("[DPI] Set to Per-Monitor DPI Aware v2")
                return
        except:
            pass
        
        try:
            # 尝试设置为 Per-Monitor DPI Aware (Windows 8.1+)
            shcore.SetProcessDpiAwareness.restype = ctypes.c_long
            shcore.SetProcessDpiAwareness.argtypes = [ctypes.c_int]
            
            result = shcore.SetProcessDpiAwareness(PROCESS_PER_MONITOR_DPI_AWARE)
            if result == 0:  # S_OK
                print("[DPI] Set to Per-Monitor DPI Aware")
                return
        except:
            pass
        
        try:
            # 降级为 System DPI Aware (Windows Vista+)
            user32.SetProcessDPIAware.restype = ctypes.c_bool
            if user32.SetProcessDPIAware():
                print("[DPI] Set to System DPI Aware")
        except:
            print("[DPI] Warning: Could not set DPI awareness")
    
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
        获取 DPI 缩放比例
        
        Args:
            window_handle: 窗口句柄（可选），用于 Per-Monitor DPI
        
        Returns:
            DPI 缩放比例（1.0 = 96 DPI, 1.25 = 120 DPI, 1.5 = 144 DPI, 2.0 = 192 DPI）
        """
        try:
            if window_handle:
                # 获取指定窗口的 DPI（Per-Monitor DPI Aware）
                dpi = user32.GetDpiForWindow(window_handle)
            else:
                # 获取系统 DPI
                hdc = user32.GetDC(None)
                dpi = gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
                user32.ReleaseDC(None, hdc)
            
            # 标准 DPI 是 96
            scale = dpi / 96.0
            self._dpi_scale = scale
            return scale
        except:
            return self._dpi_scale
    
    def set_ime_window_position(self, hwnd, x: float, y: float):
        """
        设置 IME 组合窗口的位置
        
        Args:
            hwnd: 窗口句柄
            x: 光标的 x 坐标（客户区坐标，逻辑像素，浮点数）
            y: 光标的 y 坐标（客户区坐标，逻辑像素，浮点数）
        """
        try:
            from ctypes.wintypes import POINT, RECT
            
            # ✅ 将逻辑像素转换为物理像素
            dpi_scale = self.get_dpi_scale(hwnd)
            x_physical = int(x * dpi_scale)  # ✅ 转换后取整
            y_physical = int(y * dpi_scale)  # ✅ 转换后取整
            
            # ✅ 获取 IMC (Input Method Context)
            himc = windll.imm32.ImmGetContext(hwnd)
            if not himc:
                return
            
            try:
                # ✅ 方案：同时设置组合窗口和候选窗口
                # 1. 设置组合窗口到光标位置（用于控制候选框位置）
                from ctypes.wintypes import RECT as WIN_RECT
                
                class COMPOSITIONFORM(Structure):
                    _fields_ = [
                        ('dwStyle', c_uint),
                        ('ptCurrentPos', POINT),
                        ('rcArea', WIN_RECT)
                    ]
                
                comp_form = COMPOSITIONFORM()
                comp_form.dwStyle = 0x0002 | 0x0020  # CFS_POINT | CFS_FORCE_POSITION
                comp_form.ptCurrentPos.x = x_physical
                comp_form.ptCurrentPos.y = y_physical
                comp_form.rcArea.left = x_physical
                comp_form.rcArea.top = y_physical
                comp_form.rcArea.right = x_physical + 1
                comp_form.rcArea.bottom = y_physical + 1
                
                windll.imm32.ImmSetCompositionWindow(himc, byref(comp_form))
                
                # 2. 设置候选窗口位置
                class CANDIDATEFORM(Structure):
                    _fields_ = [
                        ('dwIndex', c_uint),
                        ('dwStyle', c_uint),
                        ('ptCurrentPos', POINT),
                        ('rcArea', WIN_RECT)
                    ]
                
                cand_form = CANDIDATEFORM()
                cand_form.dwIndex = 0
                cand_form.dwStyle = 0x0040  # CFS_CANDIDATEPOS
                cand_form.ptCurrentPos.x = x_physical
                cand_form.ptCurrentPos.y = y_physical
                cand_form.rcArea.left = 0
                cand_form.rcArea.top = 0
                cand_form.rcArea.right = 0
                cand_form.rcArea.bottom = 0
                
                windll.imm32.ImmSetCandidateWindow(himc, byref(cand_form))
                
            finally:
                # 释放 IMC
                windll.imm32.ImmReleaseContext(hwnd, himc)
        except Exception as e:
            pass
    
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
        # 使用 GetWindowLong 获取窗口样式
        style = user32.GetWindowLongW(window_handle, GWL_STYLE)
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
        style = user32.GetWindowLongW(window_handle, GWL_STYLE)
        return (style & WS_MAXIMIZE) != 0
    
    def enter_fullscreen(self, window_handle: Any):
        """
        进入全屏模式（安全的全屏实现）
        
        Args:
            window_handle: 窗口句柄
        """
        # 如果已经在全屏模式，不重复操作
        if window_handle in self._fullscreen_state:
            print("[FULLSCREEN] Already in fullscreen")
            return
        
        # 保存当前窗口状态
        style = user32.GetWindowLongW(window_handle, GWL_STYLE)
        ex_style = user32.GetWindowLongW(window_handle, GWL_EXSTYLE)
        
        rect = wintypes.RECT()
        user32.GetWindowRect(window_handle, byref(rect))
        
        # 保存状态
        self._fullscreen_state[window_handle] = {
            'style': style,
            'ex_style': ex_style,
            'rect': rect
        }
        
        print(f"[FULLSCREEN] Saved: pos=({rect.left},{rect.top}) size={rect.right-rect.left}x{rect.bottom-rect.top}")
        
        # 获取屏幕尺寸
        screen_width = user32.GetSystemMetrics(0)  # SM_CXSCREEN
        screen_height = user32.GetSystemMetrics(1)  # SM_CYSCREEN
        
        print(f"[FULLSCREEN] Screen size: {screen_width}x{screen_height}")
        
        # 第1步：移除窗口装饰样式，只保留 WS_POPUP
        print("[FULLSCREEN] Step 1: Setting WS_POPUP style...")
        new_style = 0x80000000  # WS_POPUP
        user32.SetWindowLongW(window_handle, GWL_STYLE, new_style)
        user32.SetWindowLongW(window_handle, GWL_EXSTYLE, 0)
        
        # 第2步：设置窗口位置和大小为整个屏幕，并置顶
        print("[FULLSCREEN] Step 2: Setting fullscreen position...")
        user32.SetWindowPos(
            window_handle,
            HWND_TOPMOST,
            0, 0,
            screen_width,
            screen_height,
            0x0040  # SWP_SHOWWINDOW
        )
        
        # 第3步：显示并更新窗口
        print("[FULLSCREEN] Step 3: Showing and updating window...")
        user32.ShowWindow(window_handle, 3)  # SW_MAXIMIZE
        user32.UpdateWindow(window_handle)
        
        print("[FULLSCREEN] Fullscreen activated successfully")
    
    def exit_fullscreen(self, window_handle: Any):
        """
        退出全屏模式
        
        Args:
            window_handle: 窗口句柄
        """
        # 如果不在全屏模式，不操作
        if window_handle not in self._fullscreen_state:
            print("[EXIT FULLSCREEN] Not in fullscreen")
            return
        
        print("[EXIT FULLSCREEN] Restoring...")
        
        try:
            # 恢复之前的状态
            state = self._fullscreen_state.pop(window_handle)
            
            rect = state['rect']
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            
            print(f"[EXIT FULLSCREEN] Target: pos=({rect.left},{rect.top}) size={width}x{height}")
            
            # 第1步：先调用 ShowWindow(SW_RESTORE) 解除最大化状态
            print("[EXIT FULLSCREEN] Step 1: Restoring window state (SW_RESTORE)...")
            user32.ShowWindow(window_handle, 9)  # SW_RESTORE
            
            # 等待一小会儿让窗口状态更新
            import time
            time.sleep(0.05)
            
            # 第2步：设置窗口位置和大小（在恢复样式之前）
            print(f"[EXIT FULLSCREEN] Step 2: Setting position and size...")
            result = user32.SetWindowPos(
                window_handle,
                HWND_NOTOPMOST,
                rect.left, rect.top,
                width, height,
                0x0040 | 0x0020  # SWP_SHOWWINDOW | SWP_FRAMECHANGED
            )
            
            if result == 0:
                error_code = windll.kernel32.GetLastError()
                print(f"[EXIT FULLSCREEN ERROR] SetWindowPos failed: {error_code}")
            else:
                print(f"[EXIT FULLSCREEN] SetWindowPos succeeded")
            
            # 第3步：现在恢复窗口样式
            print("[EXIT FULLSCREEN] Step 3: Restoring window styles...")
            user32.SetWindowLongW(window_handle, GWL_STYLE, state['style'])
            user32.SetWindowLongW(window_handle, GWL_EXSTYLE, state['ex_style'])
            
            # 第4步：再次设置位置和大小（确保生效）
            print("[EXIT FULLSCREEN] Step 4: Re-applying position and size...")
            user32.SetWindowPos(
                window_handle,
                HWND_NOTOPMOST,
                rect.left, rect.top,
                width, height,
                0x0040 | 0x0020  # SWP_SHOWWINDOW | SWP_FRAMECHANGED
            )
            
            # 验证窗口是否真的恢复了
            new_rect = wintypes.RECT()
            user32.GetWindowRect(window_handle, byref(new_rect))
            actual_width = new_rect.right - new_rect.left
            actual_height = new_rect.bottom - new_rect.top
            print(f"[EXIT FULLSCREEN] Actual: pos=({new_rect.left},{new_rect.top}) size={actual_width}x{actual_height}")
            
            # 第5步：更新窗口
            print("[EXIT FULLSCREEN] Step 5: Updating window...")
            user32.UpdateWindow(window_handle)
            
            # 强制重绘
            print("[EXIT FULLSCREEN] Forcing redraw...")
            user32.InvalidateRect(window_handle, None, 1)
            user32.RedrawWindow(
                window_handle,
                None,
                None,
                0x0400 | 0x0100 | 0x0001
            )
            
            print("[EXIT FULLSCREEN] SUCCESS")
        except Exception as e:
            print(f"[EXIT FULLSCREEN ERROR] Exception: {e}")
            import traceback
            traceback.print_exc()
    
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
            ex_style = user32.GetWindowLongW(window_handle, GWL_EXSTYLE)
            
            # 添加 WS_EX_LAYERED 样式（如果还没有）
            if not (ex_style & WS_EX_LAYERED):
                user32.SetWindowLongW(window_handle, GWL_EXSTYLE, 
                                     ex_style | WS_EX_LAYERED)
            
            # 设置透明度 (0-255)
            alpha = int(opacity * 255)
            result = user32.SetLayeredWindowAttributes(
                window_handle,
                0,              # crKey - 颜色键（不使用）
                alpha,          # bAlpha - 透明度
                LWA_ALPHA       # 使用 Alpha 通道
            )
            
            if result:
                print(f"[WINDOW OPACITY] Set to {opacity:.2f} ({alpha}/255)")
            else:
                error_code = windll.kernel32.GetLastError()
                print(f"[WINDOW OPACITY] Failed to set opacity: {error_code}")
            
            return result != 0
        except Exception as e:
            print(f"[WINDOW OPACITY] Error: {e}")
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
            
            result = user32.GetLayeredWindowAttributes(
                window_handle,
                byref(color_key),
                byref(alpha),
                byref(flags)
            )
            
            if result and (flags.value & LWA_ALPHA):
                opacity = alpha.value / 255.0
                return opacity
            else:
                return 1.0  # 默认不透明
        except Exception as e:
            print(f"[WINDOW OPACITY] Error getting opacity: {e}")
            return 1.0
    
    def set_window_topmost(self, window_handle: Any, topmost: bool = True):
        """
        设置窗口置顶
        
        Args:
            window_handle: 窗口句柄
            topmost: True 为置顶，False 为取消置顶
        """
        hwnd_insert_after = HWND_TOPMOST if topmost else HWND_NOTOPMOST
        
        result = user32.SetWindowPos(
            window_handle,
            hwnd_insert_after,
            0, 0, 0, 0,
            0x0001 | 0x0002 | 0x0010  # SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
        )
        
        if result:
            status = "topmost" if topmost else "normal"
            print(f"[WINDOW TOPMOST] Set to {status}")
        else:
            error_code = windll.kernel32.GetLastError()
            print(f"[WINDOW TOPMOST] Failed to set: {error_code}")
    
    def is_window_topmost(self, window_handle: Any) -> bool:
        """
        检查窗口是否置顶
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            如果窗口置顶返回 True，否则返回 False
        """
        try:
            ex_style = user32.GetWindowLongW(window_handle, GWL_EXSTYLE)
            # WS_EX_TOPMOST = 0x00000008
            return (ex_style & 0x00000008) != 0
        except Exception as e:
            print(f"[WINDOW TOPMOST] Error checking: {e}")
            return False
    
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
        print(f"[WINDOW CLOSE] Handler registered for window {window_handle}")
    
    def remove_close_handler(self, window_handle: Any):
        """
        移除窗口关闭处理器
        
        Args:
            window_handle: 窗口句柄
        """
        if window_handle in self._close_handlers:
            del self._close_handlers[window_handle]
            print(f"[WINDOW CLOSE] Handler removed for window {window_handle}")
    
    def set_window_size_constraints(self, window_handle: Any, 
                                   min_width: int = 0, 
                                   min_height: int = 0,
                                   max_width: int = 0, 
                                   max_height: int = 0):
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
            'min_width': max(0, min_width),
            'min_height': max(0, min_height),
            'max_width': max(0, max_width),
            'max_height': max(0, max_height)
        }
        print(f"[WINDOW SIZE CONSTRAINTS] Set for window {window_handle}: "
              f"min={min_width}x{min_height}, max={max_width}x{max_height}")
    
    def clear_window_size_constraints(self, window_handle: Any):
        """
        清除窗口大小约束
        
        Args:
            window_handle: 窗口句柄
        """
        if window_handle in self._size_constraints:
            del self._size_constraints[window_handle]
            print(f"[WINDOW SIZE CONSTRAINTS] Cleared for window {window_handle}")
    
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
            print(f"[WINDOW FOCUS] Focus set to window {window_handle}")
        else:
            # SetForegroundWindow 可能因权限问题失败，尝试其他方法
            user32.ShowWindow(window_handle, SW_RESTORE)
            user32.BringWindowToTop(window_handle)
            print(f"[WINDOW FOCUS] Attempted to focus window {window_handle}")
    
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
            print(f"[WINDOW FOCUS] Error checking focus: {e}")
            return False
    
    def create_window(self, title: str, width: int, height: int,
                     x: int = 100, y: int = 100,
                     icon_path: Optional[str] = None) -> Any:
        """
        创建窗口（初始不可见，需要调用 show_window 显示）
        
        Args:
            title: 窗口标题
            width: 窗口宽度
            height: 窗口高度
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
            print(f"[WINDOW] Window class already registered, icon will be set after creation")
        
        # 【关键】不使用 WS_VISIBLE，避免窗口创建后立即接收事件
        style = WS_OVERLAPPEDWINDOW  # | WS_VISIBLE
        
        # ✅ 恢复：不使用 WS_EX_COMPOSITED
        ex_style = 0
        
        hwnd = user32.CreateWindowExW(
            ex_style,                   # dwExStyle
            class_name,                 # lpClassName
            title,                      # lpWindowName
            style,                      # dwStyle
            x if x is not None else CW_USEDEFAULT,
            y if y is not None else CW_USEDEFAULT,
            width,                      # nWidth
            height,                     # nHeight
            None,                       # hWndParent
            None,                       # hMenu
            kernel32.GetModuleHandleW(None),  # hInstance
            None                        # lpParam
        )
        
        if not hwnd:
            raise RuntimeError(f"Failed to create window: {kernel32.GetLastError()}")
        
        # 如果窗口类已存在但提供了图标，在创建后设置
        if icon_path and class_name in self._class_names:
            self.set_window_icon(hwnd, icon_path)
        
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
    
    def set_window_icon(self, window_handle: Any, icon_path: str) -> bool:
        """
        设置窗口图标（运行时）
        
        Args:
            window_handle: 窗口句柄
            icon_path: 图标文件路径（.ico 文件）
            
        Returns:
            是否成功
        """
        if not icon_path or not os.path.exists(icon_path):
            print(f"[WINDOW ICON] Icon file not found: {icon_path}")
            return False
        
        # 加载图标文件
        h_icon = user32.LoadImageW(
            None,                       # hinst - NULL 表示从文件加载
            icon_path,                  # lpszName - 文件路径
            1,                          # uType - IMAGE_ICON
            0, 0,                       # cx, cy - 0 表示使用实际大小
            0x0010 | 0x0000             # fuLoad - LR_LOADFROMFILE
        )
        
        if not h_icon:
            error_code = windll.kernel32.GetLastError()
            print(f"[WINDOW ICON] Failed to load icon: {error_code}")
            return False
        
        # 设置窗口图标
        # WM_SETICON = 0x0080
        # ICON_BIG = 1 (任务栏和 Alt+Tab 显示)
        # ICON_SMALL = 0 (窗口左上角显示)
        user32.SendMessageW(window_handle, 0x0080, 1, h_icon)  # 设置大图标
        user32.SendMessageW(window_handle, 0x0080, 0, h_icon)  # 设置小图标
        
        print(f"[WINDOW ICON] Icon set successfully from '{icon_path}'")
        return True
    
    def set_window_icon_from_resource(self, window_handle: Any, resource_id: int) -> bool:
        """
        从资源中设置窗口图标
        
        Args:
            window_handle: 窗口句柄
            resource_id: 资源 ID
            
        Returns:
            是否成功
        """
        h_instance = kernel32.GetModuleHandleW(None)
        
        # 从资源加载图标
        h_icon = user32.LoadIconW(h_instance, resource_id)
        
        if not h_icon:
            print(f"[WINDOW ICON] Failed to load icon from resource {resource_id}")
            return False
        
        # 设置窗口图标
        user32.SendMessageW(window_handle, 0x0080, 1, h_icon)  # ICON_BIG
        user32.SendMessageW(window_handle, 0x0080, 0, h_icon)  # ICON_SMALL
        
        print(f"[WINDOW ICON] Icon set from resource {resource_id}")
        return True
    
    def get_window_title(self, window_handle: Any) -> str:
        """获取窗口标题"""
        buffer = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(window_handle, buffer, 256)
        return buffer.value
    
    def set_window_position(self, window_handle: Any, x: int, y: int, 
                           keep_size: bool = True, keep_zorder: bool = True):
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
            print(f"[WINDOW] Failed to set window position to ({x}, {y})")
        else:
            print(f"[WINDOW] Window position set to ({x}, {y})")
    
    def set_window_size(self, window_handle: Any, width: int, height: int,
                       keep_position: bool = True, keep_zorder: bool = True):
        """
        设置窗口大小
        
        Args:
            window_handle: 窗口句柄
            width: 新的宽度（像素）
            height: 新的高度（像素）
            keep_position: 是否保持当前位置（默认True）
            keep_zorder: 是否保持 Z 顺序（默认True）
        """
        flags = 0x0010  # SWP_NOACTIVATE - 不激活窗口
        
        if keep_position:
            flags |= 0x0002  # SWP_NOMOVE - 不移动位置
        
        if keep_zorder:
            flags |= 0x0004  # SWP_NOZORDER - 不改变 Z 顺序
        
        result = user32.SetWindowPos(window_handle, None, 0, 0, width, height, flags)
        
        if not result:
            print(f"[WINDOW] Failed to set window size to {width}x{height}")
        else:
            print(f"[WINDOW] Window size set to {width}x{height}")
    
    def set_window_bounds(self, window_handle: Any, x: int, y: int, 
                         width: int, height: int, keep_zorder: bool = True):
        """
        同时设置窗口位置和大小
        
        Args:
            window_handle: 窗口句柄
            x: 新的 x 坐标（屏幕坐标）
            y: 新的 y 坐标（屏幕坐标）
            width: 新的宽度（像素）
            height: 新的高度（像素）
            keep_zorder: 是否保持 Z 顺序（默认True）
        """
        flags = 0x0010  # SWP_NOACTIVATE - 不激活窗口
        
        if keep_zorder:
            flags |= 0x0004  # SWP_NOZORDER - 不改变 Z 顺序
        
        result = user32.SetWindowPos(window_handle, None, x, y, width, height, flags)
        
        if not result:
            print(f"[WINDOW] Failed to set window bounds to ({x}, {y}, {width}x{height})")
        else:
            print(f"[WINDOW] Window bounds set to ({x}, {y}, {width}x{height})")
    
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
            print(f"[WINDOW] Failed to get window position")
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
            print(f"[WINDOW] Failed to get window size")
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
            # ✅ 将逻辑像素转换为物理像素
            dpi_scale = self.get_dpi_scale(window_handle)
            physical_x = int(rect.x * dpi_scale)
            physical_y = int(rect.y * dpi_scale)
            physical_width = int(rect.width * dpi_scale)
            physical_height = int(rect.height * dpi_scale)
            
            win_rect = wintypes.RECT(
                physical_x, physical_y,
                physical_x + physical_width,
                physical_y + physical_height
            )
            user32.InvalidateRect(window_handle, byref(win_rect), False)
        else:
            user32.InvalidateRect(window_handle, None, False)
    
    def register_window_class(self, class_name: str,
                             window_proc: Callable = None,
                             icon_path: Optional[str] = None) -> bool:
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
                None,                       # hinst - NULL 表示从文件加载
                icon_path,                  # lpszName - 文件路径
                1,                          # uType - IMAGE_ICON
                0, 0,                       # cx, cy - 0 表示使用实际大小
                0x0010 | 0x0000             # fuLoad - LR_LOADFROMFILE
            )
            if not h_icon:
                print(f"[WINDOW ICON] Failed to load icon from '{icon_path}', using default")
                h_icon = user32.LoadIconW(None, 0)  # 使用默认图标
            else:
                print(f"[WINDOW ICON] Loaded custom icon from '{icon_path}'")
        else:
            # 使用默认应用程序图标
            h_icon = user32.LoadIconW(None, 0)
        
        wc.hIcon = h_icon
        wc.hCursor = user32.LoadCursorW(None, IDC_ARROW)
        wc.hbrBackground = gdi32.GetStockObject(5)  # NULL_BRUSH - 让Windows不自动填充背景，由我们的WM_PAINT完全控制
        wc.lpszMenuName = None
        wc.lpszClassName = class_name
        
        result = user32.RegisterClassW(byref(wc))
        
        if result:
            self._class_names.add(class_name)
            # 保存WNDPROC引用，防止被垃圾回收
            self._window_procs[class_name] = wnd_proc_func
        
        return result != 0
    
    def _schedule_ui_callback(self, callback: Callable):
        """
        将回调函数调度到主线程执行
        
        Args:
            callback: 要在主线程执行的回调函数
        """
        self._ui_callback_queue.put(callback)
    
    def _process_ui_callbacks(self):
        """
        处理UI回调队列中的所有回调
        应该在主线程的消息循环中定期调用
        """
        while not self._ui_callback_queue.empty():
            try:
                callback = self._ui_callback_queue.get_nowait()
                callback()
            except queue.Empty:
                break
            except Exception as e:
                print(f"[UI CALLBACK] Error executing callback: {e}")
                import traceback
                traceback.print_exc()
    
    def message_loop(self):
        """运行消息循环"""
        msg = wintypes.MSG()
        while user32.GetMessageW(byref(msg), None, 0, 0) > 0:
            # ✅ 在处理消息前，先处理UI回调队列
            self._process_ui_callbacks()
            
            user32.TranslateMessage(byref(msg))
            user32.DispatchMessageW(byref(msg))
        return msg.wParam
    
    def post_quit_message(self, code: int = 0):
        """发送退出消息"""
        user32.PostQuitMessage(code)
    
    def set_timer(self, window_handle: Any, timer_id: int, interval_ms: int) -> int:
        """
        设置定时器
        
        Args:
            window_handle: 窗口句柄
            timer_id: 定时器ID
            interval_ms: 间隔时间（毫秒）
        
        Returns:
            定时器ID，失败返回0
        """
        return user32.SetTimer(window_handle, timer_id, interval_ms, None)
    
    def kill_timer(self, window_handle: Any, timer_id: int):
        """
        销毁定时器
        
        Args:
            window_handle: 窗口句柄
            timer_id: 定时器ID
        """
        user32.KillTimer(window_handle, timer_id)
    
    def set_clipboard_text(self, text: str) -> bool:
        """
        复制文本到剪贴板
        
        Args:
            text: 要复制的文本
            
        Returns:
            是否成功
        """
        import ctypes
        from ctypes import c_wchar_p, c_size_t, c_void_p, c_int
        
        if not text:
            return False
        
        # 打开剪贴板
        if not user32.OpenClipboard(None):
            print(f"[CLIPBOARD] Failed to open clipboard")
            return False
        
        try:
            # 清空剪贴板
            user32.EmptyClipboard()
            
            # 分配全局内存
            # GHND = GMEM_MOVEABLE (0x0002) | GMEM_ZEROINIT (0x0040)
            text_bytes = (text + '\0').encode('utf-16-le')
            size = len(text_bytes)
            
            # 使用 GHND 标志分配可移动且初始化为零的内存
            h_mem = windll.kernel32.GlobalAlloc(0x0042, size)  # 0x0042 = 0x0002 | 0x0040
            if not h_mem:
                print(f"[CLIPBOARD] Failed to allocate global memory, size={size}")
                return False
            
            print(f"[CLIPBOARD] Allocated memory handle: {h_mem}, size: {size}")
            
            # 锁定内存并复制数据
            # GlobalLock 需要一个 HGLOBAL (void*) 参数
            ptr = windll.kernel32.GlobalLock(ctypes.c_void_p(h_mem))
            if not ptr:
                error_code = windll.kernel32.GetLastError()
                print(f"[CLIPBOARD] Failed to lock global memory, error code: {error_code}")
                windll.kernel32.GlobalFree(h_mem)
                return False
            
            print(f"[CLIPBOARD] Locked memory at address: {ptr}")
            
            try:
                # 复制数据到锁定的内存
                ctypes.memmove(ptr, text_bytes, size)
                print(f"[CLIPBOARD] Copied {len(text_bytes)} bytes to memory")
            finally:
                # 解锁内存（在设置剪贴板数据之前必须解锁）
                unlock_result = windll.kernel32.GlobalUnlock(ctypes.c_void_p(h_mem))
                if not unlock_result:
                    error_code = windll.kernel32.GetLastError()
                    # ERROR_SUCCESS = 0, 如果返回0但GetLastError也返回0，说明成功
                    if error_code != 0:
                        print(f"[CLIPBOARD] Warning: GlobalUnlock failed with error {error_code}")
            
            # 设置剪贴板数据 (CF_UNICODETEXT = 13)
            # 注意：设置成功后，内存所有权转移给系统，不能再访问或释放
            result = user32.SetClipboardData(13, ctypes.c_void_p(h_mem))
            if not result:
                error_code = windll.kernel32.GetLastError()
                print(f"[CLIPBOARD] Failed to set clipboard data, error code: {error_code}")
                # 如果设置失败，需要手动释放内存
                windll.kernel32.GlobalFree(ctypes.c_void_p(h_mem))
                return False
            
            print(f"[CLIPBOARD] Successfully copied {len(text)} chars to clipboard")
            return True
        except Exception as e:
            print(f"[CLIPBOARD] Error: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            user32.CloseClipboard()
    
    def get_clipboard_text(self) -> str:
        """
        从剪贴板获取文本
        
        Returns:
            剪贴板中的文本，失败返回空字符串
        """
        import ctypes
        from ctypes import c_wchar_p, c_size_t, c_void_p
        
        # 打开剪贴板
        if not user32.OpenClipboard(None):
            print(f"[CLIPBOARD] Failed to open clipboard for reading")
            return ""
        
        try:
            # 首先检查是否有 Unicode 文本格式的数据
            if not user32.IsClipboardFormatAvailable(13):  # CF_UNICODETEXT = 13
                # 尝试 ANSI 文本格式 (CF_TEXT = 1)
                if user32.IsClipboardFormatAvailable(1):
                    print(f"[CLIPBOARD] Clipboard has ANSI text, trying to read...")
                    h_mem = user32.GetClipboardData(1)
                    if h_mem:
                        ptr = windll.kernel32.GlobalLock(h_mem)
                        if ptr:
                            try:
                                # 读取 ANSI 字符串并转换为 UTF-8
                                text_bytes = ctypes.string_at(ptr)
                                return text_bytes.decode('gbk', errors='ignore')
                            finally:
                                windll.kernel32.GlobalUnlock(h_mem)
                print(f"[CLIPBOARD] No text format available in clipboard")
                return ""
            
            # 获取剪贴板数据 (CF_UNICODETEXT = 13)
            h_mem = user32.GetClipboardData(13)
            if not h_mem:
                print(f"[CLIPBOARD] GetClipboardData returned NULL")
                return ""
            
            print(f"[CLIPBOARD] Got clipboard data handle: {h_mem}")
            
            # 锁定内存并读取数据
            ptr = windll.kernel32.GlobalLock(ctypes.c_void_p(h_mem))
            if not ptr:
                error_code = windll.kernel32.GetLastError()
                print(f"[CLIPBOARD] GlobalLock failed, error code: {error_code}")
                return ""
            
            try:
                # 读取以 null 结尾的宽字符串
                text = ctypes.wstring_at(ptr)
                print(f"[CLIPBOARD] Successfully read {len(text)} chars from clipboard")
                return text
            finally:
                windll.kernel32.GlobalUnlock(ctypes.c_void_p(h_mem))
        except Exception as e:
            print(f"[CLIPBOARD] Error reading clipboard: {e}")
            return ""
        finally:
            user32.CloseClipboard()
    
    def default_window_proc(self, window_handle: Any, msg: int,
                           wparam: int, lparam: int) -> int:
        """调用默认窗口过程"""
        return user32.DefWindowProcW(window_handle, msg, wparam, lparam)
    
    def _create_window_proc(self):
        """创建带事件冒泡的窗口过程"""
        wm = self  # 捕获self引用
        
        @WNDPROC
        def window_proc(hwnd, msg, wparam, lparam):
            # 特殊消息直接处理，不经过事件系统
            
            # WM_ERASEBKGND = 0x0014 - 背景擦除消息
            # 在这里填充背景色，确保窗口初始化时就显示正确的颜色
            if msg == 0x0014:
                hdc = wparam  # WM_ERASEBKGND 的 wParam 是 DC 句柄
                
                # 获取客户区大小
                client_rect = wintypes.RECT()
                user32.GetClientRect(hwnd, byref(client_rect))
                width = client_rect.right - client_rect.left
                height = client_rect.bottom - client_rect.top
                
                # 获取根组件的背景色
                root = wm._root_components.get(hwnd)
                if root and hasattr(root, 'background_color'):
                    from ..theme.tokens import DesignTokens
                    bg_color = root.background_color
                    bg_rgb = DesignTokens.colors.to_rgb(bg_color)
                    # Windows 使用 BGR 格式
                    bgr_color = (bg_rgb[2] << 16) | (bg_rgb[1] << 8) | bg_rgb[0]
                    brush = gdi32.CreateSolidBrush(bgr_color)
                    old_brush = gdi32.SelectObject(ctypes.c_void_p(hdc), ctypes.c_void_p(brush))
                    gdi32.PatBlt(ctypes.c_void_p(hdc), 0, 0, width, height, 0x000F0001)  # PATCOPY
                    gdi32.SelectObject(ctypes.c_void_p(hdc), old_brush)
                    gdi32.DeleteObject(brush)
                
                return 1  # 返回 1 告诉 Windows 我们已经处理了背景擦除
            
            # WM_PAINT = 0x000F - 绘制消息
            if msg == 0x000F:
                root = wm._root_components.get(hwnd)
                if root and hasattr(root, '_on_paint'):
                    # ✅ 恢复正常的渲染流程
                    root._on_paint(hwnd)
                    return 0
            
            # WM_DESTROY = 0x0002 - 销毁消息
            elif msg == 0x0002:
                root = wm._root_components.get(hwnd)
                if root and hasattr(root, '_on_destroy'):
                    root._on_destroy()
                return 0
            
            # WM_CLOSE = 0x0010 - 关闭消息
            elif msg == 0x0010:
                # 检查是否有自定义关闭处理器
                if hwnd in wm._close_handlers:
                    handler = wm._close_handlers[hwnd]
                    try:
                        # 调用处理器，如果返回 True 则允许关闭
                        if handler():
                            user32.DestroyWindow(hwnd)
                        # 如果返回 False，阻止关闭，不做任何操作
                        return 0
                    except Exception as e:
                        print(f"[WINDOW CLOSE] Handler error: {e}")
                        # 出错时默认允许关闭
                        user32.DestroyWindow(hwnd)
                        return 0
                else:
                    # 没有自定义处理器，使用默认行为
                    user32.DestroyWindow(hwnd)
                    return 0
            
            # WM_GETMINMAXINFO = 0x0024 - 获取最小/最大尺寸信息
            elif msg == 0x0024:
                # 检查是否有大小约束
                if hwnd in wm._size_constraints:
                    constraints = wm._size_constraints[hwnd]
                    
                    # MINMAXINFO 结构
                    class MINMAXINFO(Structure):
                        _fields_ = [
                            ('ptReserved', wintypes.POINT),
                            ('ptMaxSize', wintypes.POINT),
                            ('ptMaxPosition', wintypes.POINT),
                            ('ptMinTrackSize', wintypes.POINT),
                            ('ptMaxTrackSize', wintypes.POINT),
                        ]
                    
                    # 获取 MINMAXINFO 指针
                    mmi = ctypes.cast(lparam, ctypes.POINTER(MINMAXINFO)).contents
                    
                    # 应用最小尺寸约束
                    if constraints['min_width'] > 0:
                        mmi.ptMinTrackSize.x = constraints['min_width']
                    if constraints['min_height'] > 0:
                        mmi.ptMinTrackSize.y = constraints['min_height']
                    
                    # 应用最大尺寸约束
                    if constraints['max_width'] > 0:
                        mmi.ptMaxTrackSize.x = constraints['max_width']
                    if constraints['max_height'] > 0:
                        mmi.ptMaxTrackSize.y = constraints['max_height']
                    
                    return 0
            
            # WM_TIMER = 0x0113 - 定时器消息
            elif msg == 0x0113:
                root = wm._root_components.get(hwnd)
                if root and hasattr(root, '_on_timer'):
                    root._on_timer(wparam)  # wparam 是定时器ID
                    return 0
            
            # ✅ WM_SETCURSOR = 0x0020 - 设置光标消息
            elif msg == 0x0020:
                # wparam 包含触发光标的窗口句柄
                # lparam 的低16位是 Hit Test 代码
                hit_test = lparam & 0xFFFF
                
                # Hit Test 代码：如果在窗口边缘/角落，让 Windows 处理
                # HTLEFT=10, HTRIGHT=11, HTTOP=12, HTTOPLEFT=13, HTTOPRIGHT=14,
                # HTBOTTOM=15, HTBOTTOMLEFT=16, HTBOTTOMRIGHT=17
                resize_areas = [10, 11, 12, 13, 14, 15, 16, 17]
                
                if hit_test in resize_areas:
                    # 在调整大小区域，使用默认处理（显示调整大小光标）
                    return user32.DefWindowProcW(
                        ctypes.c_void_p(hwnd),
                        ctypes.c_uint(msg),
                        ctypes.c_void_p(wparam),
                        ctypes.c_void_p(lparam)
                    )
                
                # 检查是否有光标覆盖设置
                if hwnd in wm._cursor_overrides:
                    cursor_type = wm._cursor_overrides[hwnd]
                    cursor_map = {
                        CursorType.ARROW: 32512,      # IDC_ARROW
                        CursorType.IBEAM: 32513,      # IDC_IBEAM
                        CursorType.HAND: 32649,       # IDC_HAND
                        CursorType.WAIT: 32514,       # IDC_WAIT
                        CursorType.CROSS: 32515,      # IDC_CROSS
                        CursorType.SIZE_NS: 32645,    # IDC_SIZENS
                        CursorType.SIZE_WE: 32644,    # IDC_SIZEWE
                        CursorType.SIZE_NWSE: 32642,  # IDC_SIZENWSE
                        CursorType.SIZE_NESW: 32643,  # IDC_SIZENESW
                        CursorType.NO: 32648,         # IDC_NO
                        CursorType.MOVE: 32646,       # IDC_SIZEALL
                    }
                    
                    cursor_id = cursor_map.get(cursor_type, 32512)
                    h_cursor = user32.LoadCursorW(None, cursor_id)
                    
                    if h_cursor:
                        user32.SetCursor(h_cursor)
                        return 1  # 返回非零值表示已处理
                
                # 如果没有覆盖设置，使用默认处理
                return user32.DefWindowProcW(
                    ctypes.c_void_p(hwnd),
                    ctypes.c_uint(msg),
                    ctypes.c_void_p(wparam),
                    ctypes.c_void_p(lparam)
                )
            
            # 其他消息转换为事件并进行冒泡
            event = wm._convert_message_to_event(hwnd, msg, wparam, lparam)
            
            if event:
                # ✅ 对于鼠标按下事件，清除所有焦点
                if event.type == EventType.MOUSE_DOWN:
                    from ..core.focus_manager import focus_manager
                    focus_manager.clear_focus()
                
                # 对于鼠标移动事件，先处理鼠标追踪（移入/移出）
                if event.type == EventType.MOUSE_MOVE:
                    wm._handle_mouse_tracking(hwnd, event)
                
                # ✅ 如果有组件捕获了鼠标，直接将它作为目标（忽略坐标查找）
                from ..core.focus_manager import focus_manager
                mouse_capture = focus_manager.get_mouse_capture()
                if hasattr(event, 'mouse') and mouse_capture:
                    target = mouse_capture
                else:
                    # 找到事件的目标组件
                    target = wm._find_target_component(hwnd, event)
                
                if target:
                    # ✅ 对于鼠标事件，将坐标转换为相对于目标组件的坐标
                    # ✅ 但如果目标是捕获鼠标的组件，保持窗口坐标不变（用于拖拽）
                    from ..core.focus_manager import focus_manager
                    is_mouse_captured = (focus_manager.get_mouse_capture() == target)
                    
                    if hasattr(event, 'mouse') and event.mouse and not is_mouse_captured:
                        # 获取目标组件的绝对位置
                        if hasattr(target, 'get_absolute_position'):
                            abs_x, abs_y = target.get_absolute_position()
                            # 转换为相对于目标组件的坐标
                            event.mouse.x = event.mouse.x - abs_x
                            event.mouse.y = event.mouse.y - abs_y
                    
                    # 设置事件目标
                    event.target = target
                    
                    # 从目标组件开始冒泡
                    target.handle_event(event)
                    
                    # 如果事件被处理，返回0
                    if event.is_handled:
                        return 0
            
            # 未处理的消息交给默认窗口过程
            # 注意：需要将参数转换为正确的类型
            return user32.DefWindowProcW(
                ctypes.c_void_p(hwnd),
                ctypes.c_uint(msg),
                ctypes.c_void_p(wparam),
                ctypes.c_void_p(lparam)
            )
        
        return window_proc
    
    def _convert_message_to_event(self, hwnd, msg: int, wparam: int, lparam: int) -> Optional[Event]:
        """将Windows消息转换为Event对象（不包括WM_PAINT和WM_DESTROY）- 鼠标坐标转为逻辑像素"""
        # ✅ 获取DPI缩放比例
        dpi_scale = self.get_dpi_scale(hwnd)
        
        # WM_LBUTTONDOWN = 0x0201
        if msg == 0x0201:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素
            x = int(x_physical / dpi_scale)
            y = int(y_physical / dpi_scale)
            # 检测 Shift 和 Ctrl 键状态
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0  # VK_SHIFT
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0   # VK_CONTROL
            return MouseEventType(
                EventType.MOUSE_DOWN,
                MouseEvent(x=x, y=y, button="left", shift=shift_pressed, ctrl=ctrl_pressed),
                source=hwnd
            )
        
        # WM_LBUTTONUP = 0x0202
        elif msg == 0x0202:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素
            x = int(x_physical / dpi_scale)
            y = int(y_physical / dpi_scale)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseEventType(
                EventType.MOUSE_UP,
                MouseEvent(x=x, y=y, button="left", shift=shift_pressed, ctrl=ctrl_pressed),
                source=hwnd
            )
        
        # WM_LBUTTONDBLCLK = 0x0203
        elif msg == 0x0203:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素
            x = int(x_physical / dpi_scale)
            y = int(y_physical / dpi_scale)
            return MouseEventType(
                EventType.MOUSE_DOUBLE_CLICK,
                MouseEvent(x=x, y=y, button="left", click_count=2),
                source=hwnd
            )
        
        # WM_RBUTTONDOWN = 0x0204 - 鼠标右键按下
        elif msg == 0x0204:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素
            x = int(x_physical / dpi_scale)
            y = int(y_physical / dpi_scale)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseEventType(
                EventType.MOUSE_DOWN,
                MouseEvent(x=x, y=y, button="right", shift=shift_pressed, ctrl=ctrl_pressed),
                source=hwnd
            )
        
        # WM_RBUTTONUP = 0x0205 - 鼠标右键释放
        elif msg == 0x0205:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素
            x = int(x_physical / dpi_scale)
            y = int(y_physical / dpi_scale)
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0
            return MouseEventType(
                EventType.MOUSE_UP,
                MouseEvent(x=x, y=y, button="right", shift=shift_pressed, ctrl=ctrl_pressed),
                source=hwnd
            )
        
        # WM_MOUSEMOVE = 0x0200
        elif msg == 0x0200:
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            # ✅ 将物理像素转换为逻辑像素
            x = int(x_physical / dpi_scale)
            y = int(y_physical / dpi_scale)
            return MouseEventType(
                EventType.MOUSE_MOVE,
                MouseEvent(x=x, y=y),
                source=hwnd
            )
        
        # WM_KEYDOWN = 0x0100
        elif msg == 0x0100:
            key_code = wparam
            
            # 检测 Shift 和 Ctrl 键状态
            shift_pressed = (windll.user32.GetKeyState(0x10) & 0x8000) != 0  # VK_SHIFT
            ctrl_pressed = (windll.user32.GetKeyState(0x11) & 0x8000) != 0   # VK_CONTROL
            alt_pressed = (windll.user32.GetKeyState(0x12) & 0x8000) != 0    # VK_MENU (Alt)
            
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
                    ctypes.c_uint(0)  # 标志
                )
                
                if result > 0:
                    char = buf.value
            except Exception as e:
                # 如果转换失败，char 保持为 None
                pass
            
            # ✅ 创建键盘事件，包含字符信息
            event = KeyEventType(
                EventType.KEY_DOWN,
                KeyEvent(
                    key_code=wparam,
                    char=char,
                    shift=shift_pressed,
                    ctrl=ctrl_pressed,
                    alt=alt_pressed
                ),
                source=hwnd
            )
            
            # ✅ 通过 FocusManager 将键盘事件分发给焦点组件
            # 平台代码不关心具体是什么组件，只负责分发
            if focus_manager.dispatch_keyboard_event(event):
                return 0  # 事件已被处理
            
            # 如果焦点组件没有处理，返回事件让其他机制处理
            return event
        
        # WM_KEYUP = 0x0101
        elif msg == 0x0101:
            return KeyEventType(
                EventType.KEY_UP,
                KeyEvent(key_code=wparam),
                source=hwnd
            )
        
        # WM_TIMER = 0x0113 - 定时器事件
        elif msg == 0x0113:
            timer_id = wparam
            
            # ✅ 查找根组件并调用其子组件的on_timer方法
            root = self._root_components.get(hwnd)
            if root:
                # 先检查是否是Input的光标闪烁定时器
                text_field = self._find_focused_textfield(root)
                if text_field and hasattr(text_field, '_cursor_blink_timer'):
                    if text_field._cursor_blink_timer == timer_id:
                        # 切换光标可见性
                        text_field.cursor_visible = not text_field.cursor_visible
                        text_field._trigger_repaint()
                        return 0  # 已处理
                
                # ✅ 递归查找所有组件并调用on_timer
                self._dispatch_timer_to_components(root, timer_id)
            
            return 0  # 定时器事件已处理
        
        # WM_CHAR = 0x0102 - 字符输入（包括中文、数字、字母等）
        elif msg == 0x0102:
            # wparam 包含字符的 Unicode 码点
            char_code = wparam
            
            # 过滤掉控制字符（Backspace=8, Tab=9, Enter=13, Escape=27, Delete=127 等）
            # 只处理可打印字符（>= 32）
            if char_code < 32:
                return None  # 控制字符，不处理
            
            # 检查是否是 CJK 字符（中文、日文、韩文）
            # CJK 统一汉字：0x4E00-0x9FFF
            # CJK 扩展 A：0x3400-0x4DBF
            # CJK 兼容汉字：0xF900-0xFAFF
            is_cjk = (0x3400 <= char_code <= 0x4DBF or
                      0x4E00 <= char_code <= 0x9FFF or
                      0xF900 <= char_code <= 0xFAFF)
            
            # 如果是 CJK 字符，忽略 WM_CHAR，由 IME 完成事件处理
            # 这样可以避免中文输入重复
            if is_cjk:
                return None
            
            # 找到当前焦点的 TextField
            root = self._root_components.get(hwnd)
            if root:
                text_field = self._find_focused_textfield(root)
                if text_field and hasattr(text_field, '_insert_char'):
                    # 如果正在 IME 组合，忽略 WM_CHAR 消息（由 IME 完成事件处理）
                    if hasattr(text_field, '_ime_composing') and text_field._ime_composing:
                        return None  # IME 组合期间，不处理 WM_CHAR
                    
                    # 如果 IME 刚结束（100ms 内），忽略 WM_CHAR 避免重复
                    if hasattr(text_field, '_ime_end_time') and text_field._ime_end_time > 0:
                        import time
                        elapsed = (time.time() - text_field._ime_end_time) * 1000  # 转换为毫秒
                        if elapsed < 100:  # 100ms 内的 WM_CHAR 都忽略
                            return None
                        # 超过 100ms，重置时间戳
                        text_field._ime_end_time = 0
                    
                    # 直接插入字符
                    try:
                        char = chr(char_code)
                        text_field._insert_char(char)
                        text_field._set_ime_window_position()
                        text_field._trigger_repaint()
                    except:
                        pass
                    return None  # 已处理，不继续传递
            
            return None  # 如果没有 TextField，也不传递给默认处理
        
        # WM_SIZE = 0x0005
        elif msg == 0x0005:
            width = lparam & 0xFFFF
            height = (lparam >> 16) & 0xFFFF
            return WindowEventType(
                EventType.WINDOW_RESIZE,
                WindowEvent(width=width, height=height),
                source=hwnd
            )
        
        # WM_MOVE = 0x0003
        elif msg == 0x0003:
            x = lparam & 0xFFFF
            y = (lparam >> 16) & 0xFFFF
            return WindowEventType(
                EventType.WINDOW_MOVE,
                WindowEvent(x=x, y=y),
                source=hwnd
            )
        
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
            
            # ✅ 将物理像素转换为逻辑像素
            dpi_scale = self.get_dpi_scale(hwnd) if hwnd in self._root_components else 1.0
            logical_x = int(pt.x / dpi_scale)
            logical_y = int(pt.y / dpi_scale)
            
            return MouseEventType(
                EventType.MOUSE_WHEEL,
                MouseEvent(x=logical_x, y=logical_y, wheel_delta=delta),
                source=hwnd
            )
        
        # IME 消息 - 支持中文输入法
        # WM_IME_COMPOSITION = 0x010F - IME 组合事件
        elif msg == 0x010F:
            # lparam 包含组合标志
            GCS_RESULTSTR = 0x0800  # 最终结果字符串
            
            if lparam & GCS_RESULTSTR:
                # 获取组合结果字符串
                import ctypes
                
                # 获取 IMC
                himc = windll.imm32.ImmGetContext(hwnd)
                if himc:
                    # 获取结果字符串长度
                    str_len = windll.imm32.ImmGetCompositionStringW(himc, 0x0800, None, 0)
                    if str_len > 0:
                        # 分配缓冲区
                        buffer = ctypes.create_unicode_buffer(str_len // 2 + 1)
                        # 获取字符串
                        windll.imm32.ImmGetCompositionStringW(himc, 0x0800, buffer, str_len)
                        
                        # 释放 IMC
                        windll.imm32.ImmReleaseContext(hwnd, himc)
                        
                        # 创建 IME 事件
                        ime_text = buffer.value
                        if ime_text:
                            # 找到当前焦点的 TextField
                            root = self._root_components.get(hwnd)
                            if root:
                                text_field = self._find_focused_textfield(root)
                                if text_field and hasattr(text_field, '_handle_ime_composition_end'):
                                    text_field._handle_ime_composition_end(ime_text)
                    else:
                        # 释放 IMC（str_len <= 0 的情况）
                        windll.imm32.ImmReleaseContext(hwnd, himc)
            # 始终返回 None，不传递给 DefWindowProc，避免重复处理
            return None
        
        # WM_IME_STARTCOMPOSITION = 0x010D - IME 开始组合
        elif msg == 0x010D:
            root = self._root_components.get(hwnd)
            if root:
                text_field = self._find_focused_textfield(root)
                if text_field and hasattr(text_field, '_handle_ime_composition'):
                    text_field._handle_ime_composition("")
            return None  # 不传递给 DefWindowProc，避免重复处理
        
        # WM_IME_ENDCOMPOSITION = 0x010E - IME 结束组合
        elif msg == 0x010E:
            root = self._root_components.get(hwnd)
            if root:
                text_field = self._find_focused_textfield(root)
                if text_field and hasattr(text_field, '_ime_composition_text'):
                    text_field._ime_composition_text = ""
                    text_field._ime_composing = False
                    # 记录 IME 结束时间，用于阻止后续 WM_CHAR
                    if hasattr(text_field, '_ime_end_time'):
                        import time
                        text_field._ime_end_time = time.time()
                    text_field._trigger_repaint()
            return None  # 不传递给 DefWindowProc，避免重复处理
        
        return None
    
    def _find_target_component(self, hwnd, event: Event) -> Optional[Any]:
        """
        查找事件的目标组件
        
        Args:
            hwnd: 窗口句柄
            event: 事件对象
            
        Returns:
            目标组件，如果没有则返回None
        """
        # 获取根组件
        root = self._root_components.get(hwnd)
        if not root:
            return None
        
        # 对于鼠标事件，根据坐标查找组件
        if hasattr(event, 'mouse'):
            x = event.mouse.x
            y = event.mouse.y
            return root.find_component_at(x, y)
        
        # 对于其他事件，返回根组件
        return root
    
    def _find_focused_textfield(self, component) -> Optional[Any]:
        """
        递归查找当前有焦点的 TextField 组件
        
        Args:
            component: 要搜索的组件
            
        Returns:
            找到的 Input 组件，如果没有则返回None
        """
        # 检查当前组件是否是 Input 且有焦点
        if hasattr(component, 'focused') and component.focused:
            from ..ui.form import Input
            if isinstance(component, Input):
                return component
        
        # 递归搜索子组件
        for child in getattr(component, 'children', []):
            result = self._find_focused_textfield(child)
            if result:
                return result
        
        # 搜索 children_list（用于 ListView 等）
        for child in getattr(component, 'children_list', []):
            result = self._find_focused_textfield(child)
            if result:
                return result
        
        return None
    
    def _dispatch_timer_to_components(self, component, timer_id: int):
        """
        递归分发定时器事件到所有组件
        
        Args:
            component: 当前组件
            timer_id: 定时器ID
        """
        # 如果组件有on_timer方法，调用它
        if hasattr(component, 'on_timer') and callable(getattr(component, 'on_timer')):
            try:
                component.on_timer(timer_id)
            except Exception as e:
                print(f"Timer callback error in {type(component).__name__}: {e}")
        
        # 递归处理子组件
        for child in getattr(component, 'children', []):
            self._dispatch_timer_to_components(child, timer_id)
        
        # 处理 children_list（用于 ListView 等）
        for child in getattr(component, 'children_list', []):
            self._dispatch_timer_to_components(child, timer_id)
    
    def _handle_mouse_tracking(self, hwnd, event):
        """
        处理鼠标移入/移出追踪
        
        Args:
            hwnd: 窗口句柄
            event: 鼠标事件
        """
        if not hasattr(event, 'mouse'):
            return
        
        # 初始化追踪信息
        if hwnd not in self._mouse_tracking:
            self._mouse_tracking[hwnd] = {"last_component": None, "hovered_component": None, "initialized": False}
        
        tracking = self._mouse_tracking[hwnd]
        root = self._root_components.get(hwnd)
        
        if not root:
            return
        
        # 找到当前鼠标下的组件
        current_component = root.find_component_at(event.mouse.x, event.mouse.y)
        last_component = tracking["last_component"]
        hovered_component = tracking["hovered_component"]
        is_initialized = tracking.get("initialized", False)
        
        # 第一次初始化时，设置 last_component 但不触发事件
        if not is_initialized:
            tracking["last_component"] = current_component
            tracking["hovered_component"] = None
            tracking["initialized"] = True
            return
        
        # 检测鼠标移入新组件
        if current_component != last_component:
            # 如果之前有组件，触发 MOUSE_LEAVE
            if last_component and hasattr(last_component, 'handle_event'):
                leave_event = MouseEventType(
                    EventType.MOUSE_LEAVE,
                    MouseEvent(x=event.mouse.x, y=event.mouse.y),
                    source=hwnd
                )
                leave_event.target = last_component
                last_component.handle_event(leave_event)
            
            # 如果现在有组件，触发 MOUSE_ENTER
            if current_component and hasattr(current_component, 'handle_event'):
                enter_event = MouseEventType(
                    EventType.MOUSE_ENTER,
                    MouseEvent(x=event.mouse.x, y=event.mouse.y),
                    source=hwnd
                )
                enter_event.target = current_component
                current_component.handle_event(enter_event)
                tracking["hovered_component"] = current_component
            
            # 更新追踪信息
            tracking["last_component"] = current_component
    
    def _find_target_component(self, hwnd, event):
        """
        找到事件的目标组件
        
        Args:
            hwnd: 窗口句柄
            event: 事件对象
            
        Returns:
            目标组件，如果找不到则返回根组件
        """
        root = self._root_components.get(hwnd)
        if not root:
            return None
        
        # 对于鼠标事件，使用坐标查找组件
        if hasattr(event, 'mouse') and event.mouse:
            mouse_x = event.mouse.x
            mouse_y = event.mouse.y
            target = root.find_component_at(mouse_x, mouse_y)
            
            # ✅ 对于滚轮事件，如果目标是不可滚动的组件，向上查找可滚动的父组件
            from ..platform.events import EventType
            if event.type == EventType.MOUSE_WHEEL and target:
                # 检查目标是否支持滚轮（有_handle_mouse_wheel方法或show_scrollbar属性）
                current = target
                while current:
                    if (hasattr(current, '_handle_mouse_wheel') or 
                        (hasattr(current, 'show_scrollbar') and current.show_scrollbar)):
                        return current
                    current = current.parent
                # 如果没找到可滚动的父组件，返回原始目标
            
            return target if target else root
        
        # 非鼠标事件，返回根组件
        return root
    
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
        # ✅ 保存光标设置，在 WM_SETCURSOR 消息中应用
        self._cursor_overrides[window_handle] = cursor_type
        
        # ✅ 立即触发一次 WM_SETCURSOR 消息来更新光标
        user32.SetCursor(user32.LoadCursorW(None, 32512))  # 先设置为箭头
        
        # 强制发送 WM_SETCURSOR 消息
        rect = wintypes.RECT()
        user32.GetClientRect(window_handle, byref(rect))
        
        # 获取当前鼠标位置
        point = wintypes.POINT()
        user32.GetCursorPos(byref(point))
        user32.ScreenToClient(window_handle, byref(point))
        
        # 构造 lParam (x, y)
        lparam = (point.y << 16) | (point.x & 0xFFFF)
        
        # 发送 WM_SETCURSOR 消息 (0x0020)
        user32.PostMessageW(window_handle, 0x0020, window_handle, lparam)
