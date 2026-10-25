"""Window 平台窗口 API 门面（T4.1 拆分）

把大量「转发到 ``IWindow``」的公开方法从 ``Window`` 拆出。这些方法只读写
``_platform_window`` 等窗口状态，不涉及布局/绘制/事件路由逻辑；``Window``
通过继承获得同名公开入口（公开 API 与 MRO 语义保持不变）。

未迁入的方法（``resize`` / ``set_bounds`` / ``set_icon`` /
``_finalize_platform_setup`` 等）依赖 ``Window`` 的 title/width/height/
icon_path 属性或托盘控制器，保留在 ``ui/window.py``。
"""

from typing import Any, Callable, List, Optional

from ..core import Rect
from ..core.events import ImePurpose
from ..platform import CursorType, MonitorInfo, TaskbarProgressState, WindowState, get_system


class WindowPlatformFacade:
    """平台窗口能力转发（由 ``Window`` 继承，方法内只使用下列窗口状态）。"""

    # 由 Window.__init__ 提供（仅类型声明，不产生运行时属性）
    _platform_window: Optional[Any]
    _renderer: Any
    _close_handler: Optional[Callable[[], bool]]
    _scale_factor: float

    # ==================== 位置与尺寸 ====================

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

    def get_position(self) -> tuple:
        """
        获取窗口位置

        Returns:
            (x, y) 元组，表示窗口的左上角坐标
        """
        if self._platform_window is None:
            return (0, 0)

        return self._platform_window.get_position()  # type: ignore[no-any-return]

    def get_cursor_position(self) -> tuple:
        """
        获取鼠标光标的全局屏幕坐标

        Returns:
            (x, y) 元组
        """
        return get_system().get_cursor_position()

    def get_size(self) -> tuple:
        """
        获取窗口大小

        Returns:
            (width, height) 元组，表示窗口的宽度和高度
        """
        if self._platform_window is None:
            return (0, 0)

        physical_width, physical_height = self._platform_window.get_size()

        # 转换为逻辑尺寸（系统 DPI × 自定义缩放；与 _on_paint 的换算口径一致）
        dpi_scale = self._platform_window.get_dpi_scale()
        total_scale = dpi_scale * getattr(self, "_scale_factor", 1.0)
        logical_width = int(physical_width / total_scale)
        logical_height = int(physical_height / total_scale)

        return (logical_width, logical_height)

    # ==================== 透明度 / 置顶 ====================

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
        return self._platform_window.set_opacity(opacity)  # type: ignore[no-any-return]

    def get_opacity(self) -> float:
        """获取窗口透明度"""
        if self._platform_window is None:
            return 1.0
        return self._platform_window.get_opacity()  # type: ignore[no-any-return]

    def set_topmost(self, topmost: bool = True):
        """设置窗口置顶"""
        if self._platform_window is not None:
            self._platform_window.set_topmost(topmost)

    def is_topmost(self) -> bool:
        """检查窗口是否置顶"""
        if self._platform_window is None:
            return False
        return self._platform_window.is_topmost()  # type: ignore[no-any-return]

    # ==================== 标题栏 ====================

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
        return self._platform_window.is_title_bar_visible()  # type: ignore[no-any-return]

    # ==================== 尺寸约束 / 关闭处理器 ====================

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

    def on_close(self, handler: Callable[[], bool]):
        """
        设置窗口关闭处理器（返回 False 阻止关闭）

        处理器由 ``handle_event`` 的 WINDOW_CLOSE 分支同步调用，
        真实窗口与 headless 路径行为一致；平台层同步保留 handler 以兼容 IWindow 契约。

        Args:
            handler: 关闭处理函数，返回 True 允许关闭，False 阻止关闭
        """
        self._close_handler = handler
        if self._platform_window is not None:
            self._platform_window.set_close_handler(handler)

    def remove_close_handler(self):
        """移除窗口关闭处理器（恢复默认关闭行为）"""
        self._close_handler = None
        if self._platform_window is not None:
            self._platform_window.remove_close_handler()

    # ==================== 显示状态 ====================

    def focus(self):
        """将焦点设置到窗口"""
        if self._platform_window is not None:
            self._platform_window.focus()

    def has_focus(self) -> bool:
        """检查窗口是否有焦点"""
        if self._platform_window is None:
            return False
        return self._platform_window.has_focus()  # type: ignore[no-any-return]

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
        return self._platform_window.is_visible()  # type: ignore[no-any-return]

    def is_minimized(self) -> bool:
        """
        检查窗口是否最小化

        Returns:
            如果窗口最小化返回 True，否则返回 False
        """
        if self._platform_window is None:
            return False
        return self._platform_window.is_minimized()  # type: ignore[no-any-return]

    def is_maximized(self) -> bool:
        """
        检查窗口是否最大化

        Returns:
            如果窗口最大化返回 True，否则返回 False
        """
        if self._platform_window is None:
            return False
        return self._platform_window.is_maximized()  # type: ignore[no-any-return]

    # ==================== 全屏 ====================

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
        return self._platform_window.is_fullscreen()  # type: ignore[no-any-return]

    # ==================== 任务栏状态控制 ====================
    # 这些方法是 IWindow 任务栏接口的薄包装，
    # 内部自动传入 self.hwnd，避免调用方重复传递窗口句柄。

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
        return self._platform_window.set_taskbar_progress(current, total)  # type: ignore[no-any-return]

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
        return self._platform_window.set_taskbar_progress_state(state)  # type: ignore[no-any-return]

    def clear_taskbar_progress(self) -> bool:
        """
        清除任务栏进度显示

        Returns:
            平台支持且清除成功返回 True
        """
        if self._platform_window is None:
            return False
        return self._platform_window.clear_taskbar_progress()  # type: ignore[no-any-return]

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
        return self._platform_window.flash_taskbar(count, timeout_ms)  # type: ignore[no-any-return]

    def stop_flash_taskbar(self) -> bool:
        """
        停止任务栏闪烁

        Returns:
            平台支持且停止成功返回 True
        """
        if self._platform_window is None:
            return False
        return self._platform_window.stop_flash_taskbar()  # type: ignore[no-any-return]

    def supports_taskbar_progress(self) -> bool:
        """当前平台/窗口是否支持任务栏进度显示"""
        if self._platform_window is None:
            return False
        return self._platform_window.supports_taskbar_progress()  # type: ignore[no-any-return]

    def supports_taskbar_flash(self) -> bool:
        """当前平台/窗口是否支持任务栏闪烁"""
        if self._platform_window is None:
            return False
        return self._platform_window.supports_taskbar_flash()  # type: ignore[no-any-return]

    # ==================== 绘制与刷新 ====================

    def invalidate(self, rect: Optional[Rect] = None):
        """
        使窗口指定区域无效化，触发异步重绘

        Args:
            rect: 需要重绘的区域（逻辑像素），None 表示整个客户区
        """
        if self._platform_window is not None:
            self._platform_window.invalidate_rect(rect)

    def update(self):
        """立即更新窗口（同步发送 WM_PAINT，绕过帧调度）

        ⚠️ 内部调试/测试用途。常规帧请求：
        - 事件驱动重绘：``invalidate()``
        - 动画帧：由帧调度器（``schedule_repaint``）驱动
        """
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
            return self._platform_window.get_client_rect()  # type: ignore[no-any-return]
        return None

    def get_refresh_rate(self) -> int:
        """
        获取窗口所在显示器的刷新率

        Returns:
            刷新率（Hz），未就绪返回 0
        """
        if self._platform_window is not None:
            return self._platform_window.get_refresh_rate()  # type: ignore[no-any-return]
        return 0

    # ==================== 显示器 ====================

    def get_monitor(self) -> Optional[MonitorInfo]:
        """获取窗口所在显示器信息

        Returns:
            MonitorInfo（物理像素坐标 + dpi_scale + refresh_rate）；未就绪返回 None
        """
        if self._platform_window is None:
            return None
        return self._platform_window.get_monitor()  # type: ignore[no-any-return]

    def move_to_monitor(self, monitor_id: int) -> bool:
        """将窗口移动到指定显示器

        保持窗口在源工作区的相对位置比例，迁移到目标工作区的对应位置。
        monitor_id 来自 ``get_monitor().id`` 或
        ``get_system().get_monitors()[i].id``。

        Args:
            monitor_id: 目标显示器 ID（``MonitorInfo.id``）

        Returns:
            移动成功返回 True
        """
        if self._platform_window is None:
            return False
        return bool(self._platform_window.move_to_monitor(monitor_id))

    # ==================== 状态持久化 ====================

    def save_state(self) -> Optional[WindowState]:
        """保存窗口状态快照（位置/尺寸/最大化/最小化状态，用于持久化）

        Returns:
            WindowState 快照；未就绪或失败返回 None
        """
        if self._platform_window is None:
            return None
        return self._platform_window.save_state()  # type: ignore[no-any-return]

    def restore_state(self, state: WindowState) -> bool:
        """恢复 ``save_state()`` 保存的窗口状态

        Args:
            state: 由 ``save_state()`` 返回的状态快照

        Returns:
            恢复成功返回 True
        """
        if self._platform_window is None or state is None:
            return False
        return bool(self._platform_window.restore_state(state))

    # ==================== 文件拖放 ====================

    def enable_file_drop(self, enabled: bool = True):
        """启用/禁用文件拖放（从资源管理器拖入文件触发 ``on_drop_files`` 回调）

        构造时已提供 ``on_drop_files`` 的窗口由 ``run()`` 自动启用；
        运行期后赋值回调时需显式调用本方法。

        Args:
            enabled: True 启用，False 禁用
        """
        if self._platform_window is not None:
            self._platform_window.enable_file_drop(enabled)

    # ==================== 无边框拖拽 ====================

    def start_drag(self):
        """启动无边框窗口拖拽（由系统接管，窗口跟随鼠标移动）

        应在自定义标题栏组件的 MOUSE_DOWN 事件回调中调用。
        也可以改用 ``set_drag_region()`` 声明静态可拖拽区域（无需事件回调）。
        """
        if self._platform_window is not None:
            self._platform_window.start_drag()

    def set_drag_region(self, rects: List[Rect]):
        """设置可拖拽区域（区域内 ``WM_NCHITTEST`` 返回 HTCAPTION，窗口可被拖动）

        通常用于无边框窗口的自定义标题栏；区域为逻辑像素、客户区坐标。

        Args:
            rects: 可拖拽矩形列表（``Rect``，逻辑像素）
        """
        if self._platform_window is not None:
            self._platform_window.set_drag_region(list(rects) if rects else [])

    def clear_drag_region(self):
        """清除可拖拽区域（恢复默认命中测试）"""
        if self._platform_window is not None:
            self._platform_window.clear_drag_region()

    # ==================== IME 输入法控制 ====================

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
