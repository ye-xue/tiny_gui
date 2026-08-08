"""Window 平台门面 mixin（阶段3.1 拆分）。

透传窗口/任务栏/IME/光标等平台能力到 _platform_window。
"""

from typing import Optional

from ..core import Rect
from ..core.events import ImePurpose
from ..platform import TaskbarProgressState, get_system
from ..platform.window import CursorType


class _WindowPlatformMixin:
    """平台能力透传门面：要求宿主提供 _platform_window / _tray_bound / _system。"""

    def get_size(self) -> tuple:
            """
            获取窗口大小

            Returns:
                (width, height) 元组，表示窗口的宽度和高度
            """
            if self._platform_window is None:
                return (0, 0)

            physical_width, physical_height = self._platform_window.get_size()

            # 转换为逻辑尺寸（考虑 DPI 缩放）
            dpi_scale = self._platform_window.get_dpi_scale()
            logical_width = int(physical_width / dpi_scale)
            logical_height = int(physical_height / dpi_scale)

            return (logical_width, logical_height)

    def set_icon(self, icon, width: int = 0, height: int = 0) -> bool:
            """
            设置窗口图标（统一接口，内部自动判断类型）

            支持多种输入类型：
            - str: 图标文件路径（.ico 文件）
            - bytes/bytearray: BGRA 格式像素数据（需指定 width/height）
            - 平台原生句柄: Windows HICON 等

            Args:
                icon: 图标来源（路径字符串 / BGRA 字节数据 / 平台句柄）
                width: 图标宽度（仅 bytes 类型需要）
                height: 图标高度（仅 bytes 类型需要）

            Returns:
                是否成功
            """
            if self._platform_window is None:
                return False

            result = self._platform_window.set_icon(icon, width, height)
            if result:
                # 更新 icon_path 属性
                if isinstance(icon, str):
                    self.icon_path = icon
                else:
                    self.icon_path = None

                # 同步更新托盘图标
                if self._tray_bound and self._system:
                    self._system.tray.set_icon(icon, width, height)

            return result

    def set_opacity(self, opacity: float) -> bool:
            """
            设置窗口透明度

            Args:
                opacity: 透明度 (0.0-1.0)，1.0 为完全不透明

            Returns:
                是否成功
            """
            if self._platform_window is None:
                return False
            return self._platform_window.set_opacity(opacity)

    def get_opacity(self) -> float:
            """获取窗口透明度"""
            if self._platform_window is None:
                return 1.0
            return self._platform_window.get_opacity()

    def set_topmost(self, topmost: bool = True):
            """设置窗口置顶"""
            if self._platform_window is not None:
                self._platform_window.set_topmost(topmost)

    def is_topmost(self) -> bool:
            """检查窗口是否置顶"""
            if self._platform_window is None:
                return False
            return self._platform_window.is_topmost()

    def show_title_bar(self):
            """显示窗口标题栏"""
            if self._platform_window is not None:
                self._platform_window.set_title_bar_visible(True)

    def hide_title_bar(self):
            """隐藏窗口标题栏"""
            if self._platform_window is not None:
                self._platform_window.set_title_bar_visible(False)

    def toggle_title_bar(self):
            """切换窗口标题栏显示/隐藏"""
            if self._platform_window is not None:
                visible = self._platform_window.is_title_bar_visible()
                self._platform_window.set_title_bar_visible(not visible)

    def is_title_bar_visible(self) -> bool:
            """检查窗口标题栏是否可见"""
            if self._platform_window is None:
                return True
            return self._platform_window.is_title_bar_visible()

    def set_size_constraints(self, min_width: int = 0, min_height: int = 0, max_width: int = 0, max_height: int = 0):
            """
            设置窗口大小约束

            Args:
                min_width: 最小宽度
                min_height: 最小高度
                max_width: 最大宽度
                max_height: 最大高度
            """
            if self._platform_window is not None:
                self._platform_window.set_size_constraints(min_width, min_height, max_width, max_height)

    def clear_size_constraints(self):
            """清除窗口大小约束"""
            if self._platform_window is not None:
                self._platform_window.clear_size_constraints()

    def focus(self):
            """将焦点设置到窗口"""
            if self._platform_window is not None:
                self._platform_window.focus()

    def has_focus(self) -> bool:
            """检查窗口是否有焦点"""
            if self._platform_window is None:
                return False
            return self._platform_window.has_focus()

    def minimize(self):
            """
            最小化窗口
            """
            if self._platform_window is not None:
                self._platform_window.minimize()

    def maximize(self):
            """
            最大化窗口
            """
            if self._platform_window is not None:
                self._platform_window.maximize()

    def restore(self):
            """
            恢复窗口（从最小化/最大化状态恢复）
            """
            if self._platform_window is not None:
                self._platform_window.restore()

    def show(self):
            """显示窗口（使其可见）"""
            if self._platform_window is not None:
                self._platform_window.show()

    def hide(self):
            """隐藏窗口（不可见但仍存在）"""
            if self._platform_window is not None:
                self._platform_window.hide()

    def is_visible(self) -> bool:
            """
            检查窗口是否可见

            Returns:
                如果窗口可见返回 True，否则返回 False
            """
            if self._platform_window is None:
                return False
            return self._platform_window.is_visible()

    def is_minimized(self) -> bool:
            """
            检查窗口是否最小化

            Returns:
                如果窗口最小化返回 True，否则返回 False
            """
            if self._platform_window is None:
                return False
            return self._platform_window.is_minimized()

    def is_maximized(self) -> bool:
            """
            检查窗口是否最大化

            Returns:
                如果窗口最大化返回 True，否则返回 False
            """
            if self._platform_window is None:
                return False
            return self._platform_window.is_maximized()

    def enter_fullscreen(self):
            """
            进入全屏模式
            """
            if self._platform_window is not None:
                self._platform_window.enter_fullscreen()

    def exit_fullscreen(self):
            """
            退出全屏模式
            """
            if self._platform_window is not None:
                self._platform_window.exit_fullscreen()

    def toggle_fullscreen(self):
            """
            切换全屏模式（如果全屏则退出，否则进入）
            """
            if self._platform_window is not None:
                if self.is_fullscreen():
                    self.exit_fullscreen()
                else:
                    self.enter_fullscreen()

    def is_fullscreen(self) -> bool:
            """
            检查窗口是否处于全屏模式

            Returns:
                如果窗口全屏返回 True，否则返回 False
            """
            if self._platform_window is None:
                return False
            return self._platform_window.is_fullscreen()

    def set_taskbar_progress(self, current: int, total: int) -> bool:
            """
            在任务栏按钮上显示进度

            Args:
                current: 当前进度值（>=0）
                total: 总进度值（>0，current/total 为进度比例）

            Returns:
                平台支持且设置成功返回 True，不支持返回 False
            """
            if self._platform_window is None:
                return False
            return self._platform_window.set_taskbar_progress(current, total)

    def set_taskbar_progress_state(self, state: TaskbarProgressState) -> bool:
            """
            设置任务栏进度状态（颜色/动画）

            Args:
                state: 进度状态

            Returns:
                平台支持且设置成功返回 True，不支持返回 False
            """
            if self._platform_window is None:
                return False
            return self._platform_window.set_taskbar_progress_state(state)

    def clear_taskbar_progress(self) -> bool:
            """
            清除任务栏进度显示

            Returns:
                平台支持且清除成功返回 True
            """
            if self._platform_window is None:
                return False
            return self._platform_window.clear_taskbar_progress()

    def flash_taskbar(self, count: int = 3, timeout_ms: int = 0) -> bool:
            """
            闪烁任务栏按钮以请求用户注意

            Args:
                count: 闪烁次数（0 表示持续到窗口获得焦点为止）
                timeout_ms: 闪烁持续时间（ms），0 表示使用系统默认

            Returns:
                平台支持且触发成功返回 True
            """
            if self._platform_window is None:
                return False
            return self._platform_window.flash_taskbar(count, timeout_ms)

    def stop_flash_taskbar(self) -> bool:
            """
            停止任务栏闪烁

            Returns:
                平台支持且停止成功返回 True
            """
            if self._platform_window is None:
                return False
            return self._platform_window.stop_flash_taskbar()

    def supports_taskbar_progress(self) -> bool:
            """当前平台/窗口是否支持任务栏进度显示"""
            if self._platform_window is None:
                return False
            return self._platform_window.supports_taskbar_progress()

    def supports_taskbar_flash(self) -> bool:
            """当前平台/窗口是否支持任务栏闪烁"""
            if self._platform_window is None:
                return False
            return self._platform_window.supports_taskbar_flash()

    def invalidate(self, rect: Optional[Rect] = None):
            """
            使窗口指定区域无效化，触发异步重绘

            Args:
                rect: 需要重绘的区域（逻辑像素），None 表示整个客户区
            """
            if self._platform_window is not None:
                self._platform_window.invalidate_rect(rect)

    def update(self):
            """立即更新窗口（同步发送 WM_PAINT，绕过异步队列）"""
            if self._platform_window is not None:
                self._platform_window.update()

    def set_cursor(self, cursor_type: CursorType):
            """设置窗口鼠标光标

            Args:
                cursor_type: 光标类型（CursorType 枚举）
            """
            if self._platform_window is not None:
                self._platform_window.set_cursor(cursor_type)

    def get_client_rect(self) -> Optional[Rect]:
            """
            获取窗口客户区矩形（逻辑像素）

            Returns:
                客户区 Rect，未就绪返回 None
            """
            if self._platform_window is not None:
                return self._platform_window.get_client_rect()
            return None

    def get_refresh_rate(self) -> int:
            """
            获取窗口所在显示器的刷新率

            Returns:
                刷新率（Hz），未就绪返回 0
            """
            if self._platform_window is not None:
                return self._platform_window.get_refresh_rate()
            return 0

    def set_ime_allowed(self, allowed: bool):
            """
            启用/禁用 IME 输入法

            Args:
                allowed: True 启用，False 禁用
            """
            if self._platform_window is not None:
                self._platform_window.set_ime_allowed(allowed)

    def set_ime_purpose(self, purpose: ImePurpose):
            """
            设置 IME 输入用途（影响候选词行为）

            Args:
                purpose: 输入用途（ImePurpose 枚举）
            """
            if self._platform_window is not None:
                self._platform_window.set_ime_purpose(purpose)

    def set_ime_cursor_area(self, x: float, y: float, width: float, height: float):
            """
            设置 IME 候选窗口位置（基于组件的插入符位置）

            Args:
                x: 候选窗口左上角 x（逻辑像素）
                y: 候选窗口左上角 y（逻辑像素）
                width: 候选窗口宽度
                height: 候选窗口高度
            """
            if self._platform_window is not None:
                self._platform_window.set_ime_cursor_area(x, y, width, height)

    def resize(self, width: int, height: int):
            """
            调整窗口大小（自动应用 DPI 缩放）

            Args:
                width: 逻辑宽度（像素）
                height: 逻辑高度（像素）
            """
            if self._platform_window is None:
                return

            self._skip_window_resize = True
            self.width = width
            self.height = height
            self._skip_window_resize = False
            self._platform_window.set_size(int(width), int(height))

    def move_to(self, x: int, y: int):
            """
            移动窗口到指定位置（屏幕坐标）

            Args:
                x: 新的 x 坐标（屏幕坐标）
                y: 新的 y 坐标（屏幕坐标）
            """
            if self._platform_window is None:
                return

            self._platform_window.set_position(x, y)

    def set_bounds(self, x: int, y: int, width: int, height: int):
            """
            同时设置窗口位置和大小

            Args:
                x: 新的 x 坐标（屏幕坐标）
                y: 新的 y 坐标（屏幕坐标）
                width: 新的宽度（像素）
                height: 新的高度（像素）
            """
            if self._platform_window is None:
                return

            self._skip_window_resize = True
            self.width = width
            self.height = height
            self._skip_window_resize = False
            self._platform_window.set_bounds(x, y, int(width), int(height))

    def get_position(self) -> tuple:
            """
            获取窗口位置

            Returns:
                (x, y) 元组，表示窗口的左上角坐标
            """
            if self._platform_window is None:
                return (0, 0)

            return self._platform_window.get_position()

    def get_cursor_position(self) -> tuple:
            """
            获取鼠标光标的全局屏幕坐标

            Returns:
                (x, y) 元组
            """
            if not hasattr(self, "_platform_window"):
                return (0, 0)
            return get_system().get_cursor_position()
