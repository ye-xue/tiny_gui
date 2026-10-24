"""HeadlessWindow

``IWindow`` 的纯 Python 桩实现，不创建任何真实 OS 窗口。

设计要点：
- **不调用 Win32 / 不分配 OS 资源**：构造仅初始化 Python 属性，可跨平台运行。
- **状态记录**：所有 mutating 方法更新对应 Python 属性并追加到 ``self.calls``，便于断言。
- **回调注入点**：``_on_resized`` / ``_on_update_request`` 由 ``HeadlessRunner`` 注入，
  使 ``set_size`` / ``update`` / ``invalidate_rect`` 能驱动 ``Window`` 帧调度。
- **非阻塞消息泵**：``create_message_pump`` 返回 no-op 三元组，``post_quit_message`` 仅置位
  ``_quit_requested``，避免测试进入阻塞消息循环。
- **handle 哨兵**：类级自增整数，赋给 ``Window.hwnd`` 作为标识符。
"""

from typing import Any, Callable, List, Optional

from ...core.events import ImePurpose
from ...core.graphics import Rect
from ..rendering import IGraphicsContext, IRenderer  # noqa: F401  (类型注解用)
from ..window import CursorType, IWindow, MonitorInfo, TaskbarProgressState, WindowState


class HeadlessWindow(IWindow):
    """``IWindow`` 的桩实现。

    用法::

        win = HeadlessWindow("Test", 800, 600)
        win.show()
        assert win.is_visible() is True

    完整 API 一致性由 ``tests/headless/test_headless_conformance.py`` 验证。
    """

    # 类级句柄自增器——每个 HeadlessWindow 实例获得唯一整数 handle
    _next_handle: int = 1

    def __init__(
        self,
        title: str,
        width: int,
        height: int,
        icon_path: Optional[str] = None,
        dpi_scale: float = 1.0,
        refresh_rate: int = 60,
    ):
        # === 标识与根组件 ===
        self._hwnd: int = HeadlessWindow._next_handle
        HeadlessWindow._next_handle += 1
        self._root_component: Any = None
        self._icon_path: Optional[str] = icon_path

        # === 状态字段（对标 WindowsWindow 的标量属性）===
        self._title: str = title
        self._width: int = int(width)
        self._height: int = int(height)
        self._x: int = 100
        self._y: int = 100
        self._visible: bool = False  # 与 Windows 一致：创建后未 show 不可见
        self._minimized: bool = False
        self._maximized: bool = False
        self._fullscreen: bool = False
        self._fullscreen_state: Optional[dict] = None
        self._opacity: float = 1.0
        self._topmost: bool = False
        self._title_bar_visible: bool = True
        self._scale_factor: float = 1.0
        self._cursor: Optional[CursorType] = None
        self._cursor_override: Optional[CursorType] = None
        self._close_handler: Optional[Callable[[], bool]] = None
        self._size_constraints: Optional[dict] = None
        self._drag_regions: Optional[List[Rect]] = None
        self._file_drop_enabled: bool = False

        # === DPI / 显示器 ===
        self._dpi_scale: float = dpi_scale
        self._refresh_rate: int = refresh_rate
        self._current_dpi: int = int(96 * dpi_scale)
        self._last_monitor: Any = None

        # === IME ===
        self._ime_allowed: bool = True
        self._ime_purpose: ImePurpose = ImePurpose.NORMAL
        self._ime_cursor_cache: Optional[tuple] = None

        # === 事件循环 ===
        self._quit_requested: bool = False
        self._quit_code: int = 0

        # === 调用记录（供断言） ===
        self.calls: List[dict] = []

        # === 由 HeadlessRunner 注入的回调 ===
        # set_size/set_bounds 触发，签名 (new_width, new_height)
        self._on_resized: Optional[Callable[[int, int], None]] = None
        # update() 触发，无参——让 Window.update() 在测试中同步刷新
        self._on_update_request: Optional[Callable[[], None]] = None
        # invalidate_rect 触发，签名 (rect,) 或 (None,)
        self._on_invalidate: Optional[Callable] = None

    def _record(self, method: str, **kwargs):
        self.calls.append({"method": method, **kwargs})

    # ==================== IWindow.handle ====================

    @property
    def handle(self) -> Any:
        return self._hwnd

    # ==================== 窗口生命周期 ====================

    def show(self):
        self._visible = True
        self._minimized = False
        self._record("show")

    def hide(self):
        self._visible = False
        self._record("hide")

    def destroy(self):
        self._visible = False
        self._record("destroy")

    def register_root_component(self, component: Any):
        self._root_component = component
        self._record("register_root_component")

    # ==================== 标题/位置/尺寸 ====================

    def set_title(self, title: str):
        self._title = title
        self._record("set_title", title=title)

    def get_title(self) -> str:
        return self._title

    def set_position(self, x: int, y: int):
        self._x = x
        self._y = y
        self._record("set_position", x=x, y=y)

    def set_size(self, width: int, height: int):
        old_w, old_h = self._width, self._height
        self._width = int(width)
        self._height = int(height)
        self._record("set_size", width=width, height=height)
        if self._on_resized is not None and (self._width != old_w or self._height != old_h):
            self._on_resized(self._width, self._height)

    def get_position(self) -> tuple:
        return (self._x, self._y)

    def get_size(self) -> tuple:
        # 返回物理像素（与 Windows 实现一致）：logical * dpi_scale
        return (int(self._width * self._dpi_scale), int(self._height * self._dpi_scale))

    def set_bounds(self, x: int, y: int, width: int, height: int):
        old_w, old_h = self._width, self._height
        self._x = x
        self._y = y
        self._width = int(width)
        self._height = int(height)
        self._record("set_bounds", x=x, y=y, width=width, height=height)
        if self._on_resized is not None and (self._width != old_w or self._height != old_h):
            self._on_resized(self._width, self._height)

    def get_client_rect(self) -> Rect:
        return Rect(0, 0, self._width, self._height)

    # ==================== 绘制 ====================

    def invalidate_rect(self, rect: Optional[Rect] = None):
        self._record("invalidate_rect", rect=rect)
        if self._on_invalidate is not None:
            self._on_invalidate(rect)

    def update(self):
        """立即更新窗口（测试中可触发 HeadlessRunner.pump_frame）。"""
        self._record("update")
        if self._on_update_request is not None:
            self._on_update_request()

    def schedule_repaint(self):
        """调度下一帧重绘（桩：no-op 或触发更新请求）。"""
        self._record("schedule_repaint")

    def stop_animation_timer(self):
        """停止动画定时器（桩：no-op）。"""
        self._record("stop_animation_timer")

    # ==================== DPI/缩放 ====================

    def get_dpi_scale(self) -> float:
        return self._dpi_scale

    def get_monitor_refresh_rate(self) -> int:
        return self._refresh_rate

    def get_refresh_rate(self) -> int:
        return self._refresh_rate

    def set_scale_factor(self, scale: float):
        self._scale_factor = scale
        self._record("set_scale_factor", scale=scale)

    def get_scale_factor(self) -> float:
        return self._scale_factor

    def set_dpi_scale(self, scale: float):
        """更新 DPI 缩放比（测试辅助；逻辑尺寸不变，物理尺寸随 get_size 变化）。"""
        self._dpi_scale = float(scale)
        self._current_dpi = int(96 * scale)
        self._record("set_dpi_scale", scale=scale)

    # ==================== IME ====================

    def set_ime_cursor_area(self, x: float, y: float, width: float, height: float):
        self._ime_cursor_cache = (x, y, width, height)
        self._record("set_ime_cursor_area", x=x, y=y, width=width, height=height)

    def set_ime_allowed(self, allowed: bool):
        self._ime_allowed = allowed
        self._record("set_ime_allowed", allowed=allowed)

    def set_ime_purpose(self, purpose: ImePurpose):
        self._ime_purpose = purpose
        self._record("set_ime_purpose", purpose=purpose)

    # ==================== 窗口状态 ====================

    def minimize(self):
        self._minimized = True
        self._maximized = False
        self._record("minimize")

    def maximize(self):
        self._maximized = True
        self._minimized = False
        self._record("maximize")

    def restore(self):
        self._minimized = False
        self._maximized = False
        self._record("restore")

    def is_visible(self) -> bool:
        return self._visible

    def is_minimized(self) -> bool:
        return self._minimized

    def is_maximized(self) -> bool:
        return self._maximized

    def enter_fullscreen(self):
        if not self._fullscreen:
            self._fullscreen_state = {
                "x": self._x,
                "y": self._y,
                "width": self._width,
                "height": self._height,
            }
        self._fullscreen = True
        self._record("enter_fullscreen")

    def exit_fullscreen(self):
        if self._fullscreen_state is not None:
            self._x = self._fullscreen_state["x"]
            self._y = self._fullscreen_state["y"]
            self._width = self._fullscreen_state["width"]
            self._height = self._fullscreen_state["height"]
        self._fullscreen = False
        self._fullscreen_state = None
        self._record("exit_fullscreen")

    def is_fullscreen(self) -> bool:
        return self._fullscreen

    # ==================== 透明度/置顶 ====================

    def set_opacity(self, opacity: float) -> bool:
        self._opacity = opacity
        self._record("set_opacity", opacity=opacity)
        return True

    def get_opacity(self) -> float:
        return self._opacity

    def set_topmost(self, topmost: bool = True):
        self._topmost = topmost
        self._record("set_topmost", topmost=topmost)

    def is_topmost(self) -> bool:
        return self._topmost

    # ==================== 关闭/约束/焦点 ====================

    def set_close_handler(self, handler: Callable[[], bool]):
        self._close_handler = handler
        self._record("set_close_handler")

    def remove_close_handler(self):
        self._close_handler = None
        self._record("remove_close_handler")

    def set_size_constraints(
        self, min_width: int = 0, min_height: int = 0, max_width: int = 0, max_height: int = 0
    ):
        self._size_constraints = {
            "min_width": min_width,
            "min_height": min_height,
            "max_width": max_width,
            "max_height": max_height,
        }
        self._record("set_size_constraints")

    def clear_size_constraints(self):
        self._size_constraints = None
        self._record("clear_size_constraints")

    def focus(self):
        self._record("focus")

    def has_focus(self) -> bool:
        return self._visible and not self._minimized

    # ==================== 图标 ====================

    def set_icon(self, icon, width: int = 0, height: int = 0) -> bool:
        self._record("set_icon", icon_type=type(icon).__name__, width=width, height=height)
        return True

    # ==================== 任务栏 ====================

    def set_taskbar_progress(self, current: int, total: int) -> bool:
        self._record("set_taskbar_progress", current=current, total=total)
        return False  # 桩实现：不支持

    def set_taskbar_progress_state(self, state: TaskbarProgressState) -> bool:
        self._record("set_taskbar_progress_state", state=state)
        return False

    def clear_taskbar_progress(self) -> bool:
        self._record("clear_taskbar_progress")
        return False

    def flash_taskbar(self, count: int = 3, timeout_ms: int = 0) -> bool:
        self._record("flash_taskbar", count=count, timeout_ms=timeout_ms)
        return False

    def stop_flash_taskbar(self) -> bool:
        self._record("stop_flash_taskbar")
        return False

    def supports_taskbar_progress(self) -> bool:
        return False

    def supports_taskbar_flash(self) -> bool:
        return False

    # ==================== 标题栏 ====================

    def set_title_bar_visible(self, visible: bool):
        self._title_bar_visible = visible
        self._record("set_title_bar_visible", visible=visible)

    def is_title_bar_visible(self) -> bool:
        return self._title_bar_visible

    # ==================== 鼠标/光标 ====================

    def capture_mouse(self):
        self._record("capture_mouse")

    def release_mouse_capture(self):
        self._record("release_mouse_capture")

    def set_cursor(self, cursor_type: CursorType):
        self._cursor = cursor_type
        self._record("set_cursor", cursor=cursor_type)

    # ==================== 显示器 ====================

    def get_monitor(self) -> Optional[MonitorInfo]:
        rect = Rect(0, 0, self._width * self._dpi_scale, self._height * self._dpi_scale)
        return MonitorInfo(
            handle=1,
            id=1,
            name="\\\\.\\HEADLESS1",
            is_primary=True,
            work_rect=rect,
            monitor_rect=rect,
            dpi_scale=self._dpi_scale,
            refresh_rate=self._refresh_rate,
        )

    def move_to_monitor(self, monitor_id: int) -> bool:
        """将窗口移动到指定显示器（monitor_id 为 MonitorInfo.id）"""
        self._last_monitor = monitor_id
        self._record("move_to_monitor", monitor_id=monitor_id)
        return True

    # ==================== 拖拽 ====================

    def start_drag(self):
        self._record("start_drag")

    def set_drag_region(self, rects: List[Rect]):
        self._drag_regions = list(rects) if rects else []
        self._record("set_drag_region", count=len(self._drag_regions))

    def clear_drag_region(self):
        self._drag_regions = None
        self._record("clear_drag_region")

    # ==================== 状态持久化 ====================

    def save_state(self) -> Optional[WindowState]:
        show_state = 3 if self._maximized else (6 if self._minimized else 1)
        return WindowState(x=self._x, y=self._y, width=self._width, height=self._height, show_state=show_state)

    def restore_state(self, state: WindowState) -> bool:
        self._x = state.x
        self._y = state.y
        self._width = state.width
        self._height = state.height
        self._record("restore_state")
        return True

    # ==================== 拖放 ====================

    def enable_file_drop(self, enabled: bool = True):
        self._file_drop_enabled = enabled
        self._record("enable_file_drop", enabled=enabled)

    # ==================== 事件循环 ====================

    def create_message_pump(self):
        """返回非阻塞消息泵三元组。

        - ``message_pump``: 立即返回 True（继续），quit 后返回 False
        - ``wake_func``: no-op
        - ``drain_func``: 立即返回 False（无待处理消息）
        """

        def message_pump() -> bool:
            return not self._quit_requested

        def wake_func():
            pass

        def drain_func() -> bool:
            return False

        self._record("create_message_pump")
        return (message_pump, wake_func, drain_func)

    def post_quit_message(self, code: int = 0):
        self._quit_requested = True
        self._quit_code = code
        self._record("post_quit_message", code=code)

    # ==================== 测试辅助访问 ====================

    @property
    def root_component(self) -> Any:
        return self._root_component

    @property
    def quit_requested(self) -> bool:
        return self._quit_requested

    @property
    def cursor(self) -> Optional[CursorType]:
        return self._cursor

    @property
    def size_constraints(self) -> Optional[dict]:
        return self._size_constraints

    @property
    def file_drop_enabled(self) -> bool:
        return self._file_drop_enabled
