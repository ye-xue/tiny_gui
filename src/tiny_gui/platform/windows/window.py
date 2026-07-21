"""
Windows 平台窗口实现（薄包装器）

WindowsWindow 是 IWindow 的 Windows 平台实现，
持有窗口句柄 hwnd 和 WindowsWindowManager 引用，
所有方法委托到 WindowsWindowManager 的对应方法。
"""

from typing import Any, Callable, List, Optional

from ...core import Rect
from ...core.events import ImePurpose
from ..window import CursorType, IWindow, MonitorInfo, TaskbarProgressState, WindowState


class WindowsWindow(IWindow):
    """Windows 平台窗口实现（薄包装器）

    持有窗口句柄 hwnd 和 WindowManager 引用，
    所有方法委托到 WindowsWindowManager 的对应方法。
    """

    def __init__(self, hwnd: Any, wm: "WindowsWindowManager"):
        self._hwnd = hwnd
        self._wm = wm

    @property
    def handle(self) -> Any:
        return self._hwnd

    # === 窗口生命周期 ===

    def show(self):
        return self._wm.show_window(self._hwnd)

    def hide(self):
        return self._wm.hide_window(self._hwnd)

    def destroy(self):
        return self._wm.destroy_window(self._hwnd)

    def register_root_component(self, component: Any):
        return self._wm.register_root_component(self._hwnd, component)

    # === 标题/位置/尺寸 ===

    def set_title(self, title: str):
        return self._wm.set_window_title(self._hwnd, title)

    def get_title(self) -> str:
        return self._wm.get_window_title(self._hwnd)

    def set_position(self, x: int, y: int):
        return self._wm.set_window_position(self._hwnd, x, y)

    def set_size(self, width: int, height: int):
        return self._wm.set_window_size(self._hwnd, width, height)

    def get_position(self) -> tuple:
        return self._wm.get_window_position(self._hwnd)

    def get_size(self) -> tuple:
        return self._wm.get_window_size(self._hwnd)

    def set_bounds(self, x: int, y: int, width: int, height: int):
        return self._wm.set_window_bounds(self._hwnd, x, y, width, height)

    def get_client_rect(self) -> Rect:
        return self._wm.get_client_rect(self._hwnd)

    # === 绘制 ===

    def invalidate_rect(self, rect: Optional[Rect] = None):
        return self._wm.invalidate_rect(self._hwnd, rect)

    def update(self):
        return self._wm.update_window(self._hwnd)

    def schedule_repaint(self):
        return self._wm.schedule_repaint(self._hwnd)

    def stop_animation_timer(self):
        return self._wm.stop_animation_timer(self._hwnd)

    # === DPI/缩放 ===

    def get_dpi_scale(self) -> float:
        return self._wm.get_dpi_scale(self._hwnd)

    def get_monitor_refresh_rate(self) -> int:
        return self._wm.get_monitor_refresh_rate(self._hwnd)

    def get_refresh_rate(self) -> int:
        return self._wm.get_refresh_rate(self._hwnd)

    def set_scale_factor(self, scale: float):
        return self._wm.set_scale_factor(self._hwnd, scale)

    def get_scale_factor(self) -> float:
        return self._wm.get_scale_factor(self._hwnd)

    # === IME ===

    def set_ime_cursor_area(self, x: float, y: float, width: float, height: float):
        return self._wm.set_ime_cursor_area(self._hwnd, x, y, width, height)

    def set_ime_allowed(self, allowed: bool):
        return self._wm.set_ime_allowed(self._hwnd, allowed)

    def set_ime_purpose(self, purpose: ImePurpose):
        return self._wm.set_ime_purpose(self._hwnd, purpose)

    # === 窗口状态 ===

    def minimize(self):
        return self._wm.minimize_window(self._hwnd)

    def maximize(self):
        return self._wm.maximize_window(self._hwnd)

    def restore(self):
        return self._wm.restore_window(self._hwnd)

    def is_visible(self) -> bool:
        return self._wm.is_window_visible(self._hwnd)

    def is_minimized(self) -> bool:
        return self._wm.is_window_minimized(self._hwnd)

    def is_maximized(self) -> bool:
        return self._wm.is_window_maximized(self._hwnd)

    def enter_fullscreen(self):
        return self._wm.enter_fullscreen(self._hwnd)

    def exit_fullscreen(self):
        return self._wm.exit_fullscreen(self._hwnd)

    def is_fullscreen(self) -> bool:
        return self._wm.is_fullscreen(self._hwnd)

    # === 透明度/置顶 ===

    def set_opacity(self, opacity: float) -> bool:
        return self._wm.set_window_opacity(self._hwnd, opacity)

    def get_opacity(self) -> float:
        return self._wm.get_window_opacity(self._hwnd)

    def set_topmost(self, topmost: bool = True):
        return self._wm.set_window_topmost(self._hwnd, topmost)

    def is_topmost(self) -> bool:
        return self._wm.is_window_topmost(self._hwnd)

    # === 关闭/约束/焦点 ===

    def set_close_handler(self, handler: Callable[[], bool]):
        return self._wm.set_close_handler(self._hwnd, handler)

    def remove_close_handler(self):
        return self._wm.remove_close_handler(self._hwnd)

    def set_size_constraints(
        self, min_width: int = 0, min_height: int = 0, max_width: int = 0, max_height: int = 0
    ):
        return self._wm.set_window_size_constraints(
            self._hwnd, min_width, min_height, max_width, max_height
        )

    def clear_size_constraints(self):
        return self._wm.clear_window_size_constraints(self._hwnd)

    def focus(self):
        return self._wm.focus_window(self._hwnd)

    def has_focus(self) -> bool:
        return self._wm.has_focus(self._hwnd)

    # === 图标 ===

    def set_icon(self, icon, width: int = 0, height: int = 0) -> bool:
        return self._wm.set_icon(self._hwnd, icon, width, height)

    # === 任务栏 ===

    def set_taskbar_progress(self, current: int, total: int) -> bool:
        return self._wm.set_taskbar_progress(self._hwnd, current, total)

    def set_taskbar_progress_state(self, state: TaskbarProgressState) -> bool:
        return self._wm.set_taskbar_progress_state(self._hwnd, state)

    def clear_taskbar_progress(self) -> bool:
        return self._wm.clear_taskbar_progress(self._hwnd)

    def flash_taskbar(self, count: int = 3, timeout_ms: int = 0) -> bool:
        return self._wm.flash_taskbar(self._hwnd, count, timeout_ms)

    def stop_flash_taskbar(self) -> bool:
        return self._wm.stop_flash_taskbar(self._hwnd)

    def supports_taskbar_progress(self) -> bool:
        return self._wm.supports_taskbar_progress(self._hwnd)

    def supports_taskbar_flash(self) -> bool:
        return self._wm.supports_taskbar_flash(self._hwnd)

    # === 标题栏 ===

    def set_title_bar_visible(self, visible: bool):
        return self._wm.set_title_bar_visible(self._hwnd, visible)

    def is_title_bar_visible(self) -> bool:
        return self._wm.is_title_bar_visible(self._hwnd)

    # === 鼠标/光标 ===

    def capture_mouse(self):
        return self._wm.capture_mouse(self._hwnd)

    def set_cursor(self, cursor_type: CursorType):
        return self._wm.set_cursor(self._hwnd, cursor_type)

    # === 显示器 ===

    def get_monitor(self) -> Optional[MonitorInfo]:
        return self._wm.get_window_monitor(self._hwnd)

    def move_to_monitor(self, monitor_handle: Any) -> bool:
        return self._wm.move_window_to_monitor(self._hwnd, monitor_handle)

    # === 拖拽 ===

    def start_drag(self):
        return self._wm.start_window_drag(self._hwnd)

    def set_drag_region(self, rects: List[Rect]):
        return self._wm.set_drag_region(self._hwnd, rects)

    def clear_drag_region(self):
        return self._wm.clear_drag_region(self._hwnd)

    # === 状态持久化 ===

    def save_state(self) -> Optional[WindowState]:
        return self._wm.save_window_state(self._hwnd)

    def restore_state(self, state: WindowState) -> bool:
        return self._wm.restore_window_state(self._hwnd, state)

    # === 拖放 ===

    def enable_file_drop(self, enabled: bool = True):
        return self._wm.enable_file_drop(self._hwnd, enabled)
