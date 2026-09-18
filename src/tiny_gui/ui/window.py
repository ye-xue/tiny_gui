"""
UI组件系统（已重构）

注意：此文件已被重构为模块化结构
- 表单组件已移至 form_components.py
- 展示组件已移至 display_components.py

为了保持向后兼容性，本文件现在从新模块中重新导出所有组件
"""

# Window 组件保留在此文件中，因为它与窗口管理紧密相关
import time
from typing import TYPE_CHECKING, Any, Callable, List, Optional, Tuple

from ..core import Color, EventLoop, FocusManager, OverlayStack, Rect, TimerManager, set_current_window
from ..core.events import Event, EventType, ImePurpose
from ..core.logger import logger
from ..core.scheduler import SchedulerBinding
from ..platform import CursorType, PlatformRenderer, PlatformWindow, TaskbarProgressState, get_system
from ..platform.system import ActivationReason, TrayMenuItem
from ..theme import theme_manager
from .core import BoxConstraints, Component

if TYPE_CHECKING:
    from ..core.animation import AnimationManager
    from ..core.perf_stats import PerfStats
    from ..platform.system import ISystem
    from .media_query import MediaQueryData


class Window(Component):
    """
    窗口组件
    """

    _reactive_props = {"title", "width", "height", "icon_path"}
    # 显式标记：Window 为 True，用于替代 hasattr(x, 'focus_manager') 判别
    _is_window = True

    # 默认图标缓存（类级别共享）
    _default_icon_data = None
    _default_icon_size = 32

    @staticmethod
    def _generate_default_icon(size=32):
        """生成默认图标：透明背景蓝色 L 字母（BGRA 格式）"""
        data = bytearray(size * size * 4)

        # 蓝色 "L" 字母
        blue_b, blue_g, blue_r = 200, 80, 30
        l_top = size // 5
        l_bottom = size * 4 // 5
        l_left = size // 3
        stem_w = max(size // 5, 3)
        bar_h = max(size // 5, 3)
        bar_right = size * 4 // 5

        for y in range(l_top, l_bottom + bar_h):
            for x in range(l_left, bar_right):
                idx = (y * size + x) * 4
                if y < l_bottom and x < l_left + stem_w:
                    data[idx] = blue_b
                    data[idx + 1] = blue_g
                    data[idx + 2] = blue_r
                    data[idx + 3] = 255
                elif y >= l_bottom and y < l_bottom + bar_h:
                    data[idx] = blue_b
                    data[idx + 1] = blue_g
                    data[idx + 2] = blue_r
                    data[idx + 3] = 255

        return bytes(data)

    # Manager type annotations (for IDE autocomplete when using get_root_window())
    overlay_stack: "OverlayStack"
    focus_manager: "FocusManager"
    animation_manager: "AnimationManager"
    perf_stats: "Optional[PerfStats]"
    hwnd: "Optional[Any]"
    _platform_window: "Optional[Any]"
    event_loop: "Any"
    timer_manager: "Any"

    def __init__(
        self,
        title: str = "Window",
        width: int = 800,
        height: int = 600,
        child: Optional[Component] = None,
        children: Optional[list] = None,
        icon_path: Optional[str] = None,
        on_resize: Optional[Callable] = None,
        on_ready: Optional[Callable] = None,
        # ✅ 平台层事件回调（默认 None，赋值即启用；签名见 handle_event 各分支注释）
        on_drop_files: Optional[Callable] = None,
        on_dpi_changed: Optional[Callable] = None,
        on_monitor_changed: Optional[Callable] = None,
        on_app_foreground: Optional[Callable] = None,
        on_app_background: Optional[Callable] = None,
        on_window_focus: Optional[Callable] = None,
        on_window_blur: Optional[Callable] = None,
        on_window_move: Optional[Callable] = None,
        on_window_destroy: Optional[Callable] = None,
        renderer=None,
        key=None,
        title_bar: bool = True,
        router=None,
    ):
        """
        Args:
            title: 窗口标题
            width: 窗口宽度（逻辑像素）
            height: 窗口高度（逻辑像素）
            child: 单个子组件
            children: 多个子组件列表
            icon_path: 窗口图标文件路径（None 使用默认图标）
            on_resize: 窗口尺寸变化时的回调，接收 (new_w, new_h, old_w, old_h)
            on_ready: 窗口创建完成时的回调，接收 window 实例
            on_drop_files: 文件拖放回调，签名 (files: List[str], x: int, y: int)
                x/y 为客户区逻辑像素坐标
            on_dpi_changed: DPI 变化回调，签名 (old_dpi: int, new_dpi: int, scale: float)
                scale = new_dpi / 96.0；触发后会自动标记重布局
            on_monitor_changed: 显示器变化回调，签名 (monitor_handle, reason: str)
                reason ∈ {"window_moved", "display_change"}；
                handle 可通过 get_system().get_monitor_info(handle) 查询详情
            on_app_foreground: 应用进入前台回调（无参）
            on_app_background: 应用进入后台回调（无参）
            on_window_focus: 窗口获得焦点回调（无参）
            on_window_blur: 窗口失去焦点回调（无参）
            on_window_move: 窗口移动回调，签名 (x: int, y: int) 逻辑像素客户区坐标
            on_window_destroy: 窗口销毁回调（无参，在内部清理后调用）
            renderer: 平台渲染器实例（None 使用默认渲染器）
            key: 组件标识键
            title_bar: 是否显示窗口标题栏
            router: Router 实例，子组件可通过 get_router() 获取

        Note:
            托盘功能请通过 ``bind_tray()`` 方法绑定：绑定后关闭窗口将隐藏到托盘
            而非退出程序。``bind_tray()`` 应在 ``run()`` 之前调用。
        """
        self.hwnd = None
        self._platform_window = None  # 由 run() 创建，对应 self.hwnd 的每窗口抽象
        self._children = []
        self.class_name = f"CustomGUI_Window_{id(self)}"
        self._width = 0
        self._height = 0
        self._router = router
        # ✅ 初始化渲染器（Window 持有 renderer 实例，子组件通过 renderer 属性从 Window 获取）
        self._renderer: Any = renderer if renderer is not None else PlatformRenderer()

        # ✅ 单窗口架构：注册为当前窗口，使所有组件的 get_root_window() 能 O(1) 查找到本实例
        set_current_window(self)

        super().__init__(
            key=key,
            title=title,
            width=width,
            height=height,
            icon_path=icon_path,
        )

        # 初始化浮层栈
        self.overlay_stack = OverlayStack()
        # find_component_at 缓存：按 overlay_stack.version 失效，避免每次 mousemove 重建集合
        self._overlay_cache_version: int = -1
        self._overlay_set_cache: set = set()
        self._overlay_has_opaque: bool = False

        # ✅ 初始化焦点管理器
        # capture_hook：逻辑鼠标捕获与平台层 SetCapture/ReleaseCapture 打通，
        # 保证拖拽出窗口后仍能收到 MOUSE_MOVE / MOUSE_UP（并在窗口外释放时清理捕获）
        self.focus_manager = FocusManager(window=self, capture_hook=self._on_mouse_capture_changed)

        # ✅ 初始化动画管理器（窗口级别）
        from ..core.animation import AnimationManager

        self.animation_manager = AnimationManager(window=self)

        # ✅ 帧调度绑定（参考 Flutter SchedulerBinding）
        self.scheduler = SchedulerBinding()

        # ✅ 事件循环与定时器管理器（构造即创建，run() 只负责启动）
        # 创建时立即生效：run_in_background 等核心 API 在窗口构建后即可投递任务
        self.event_loop = EventLoop()
        self.timer_manager = TimerManager()
        self.timer_manager.set_scheduler(self.event_loop.post_event)

        # ✅ 性能统计（延迟创建，仅在 enable_perf_stats=True 时初始化）
        self._enable_perf_stats = False

        # ✅ 背景色缓存：避免每帧重复构造。
        # theme_manager.current_theme.bg_container 在主题切换时返回新 Color 实例，按 Color 相等性比对失效。
        self._cached_bg_color_source: Optional[Color] = None
        self._cached_bg_color: Optional[Color] = None

        # ✅ 主题切换监听：set_theme() 后强制整窗重布局 + 重绘
        theme_manager.add_listener(self._on_theme_changed)

        # ✅ 自定义缩放因子（1.0 为默认大小）
        self._scale_factor = 1.0

        # ✅ 强制重测标记（用于缩放后强制重新测量文本）
        self._force_remeasure = False

        # ✅ 帧调度标志（类似Flutter的_hasScheduledFrame）
        # 防止在当前帧未完成时重复调度下一帧
        self._frame_scheduled = False

        # ✅ 布局脏标记（类似Flutter的_markNeedsLayout）
        # True = 需要重新布局，False = 仅重绘（跳过layout计算）
        # 初始为 True，确保首次绘制时执行布局
        self._needs_layout = True

        # ✅ 绘制期间挂起的 repaint/layout 请求标记
        # _painting=True 时触发的 request_repaint/request_layout 会设此标记
        # _on_paint finally 中检查并补一帧 InvalidateRect
        self._pending_repaint = False
        self._pending_needs_layout = False

        # ✅ 点击合成状态（用于生成 CLICK/DOUBLE_CLICK/TRIPLE_CLICK 事件）
        self._click_count = 0
        self._last_click_time = 0.0
        self._last_click_pos = (0, 0)
        self._last_click_button = None
        self._last_click_target = None
        # MOUSE_DOWN 目标记录（按按键区分），CLICK 合成时校验 down/up 目标一致性
        self._mouse_down_targets: dict = {}
        self._CLICK_INTERVAL = 0.5  # 双击/三击判定间隔（秒）
        self._CLICK_DISTANCE = 5  # 同一位置判定距离（逻辑像素）

        # ✅ 托盘功能（通过 bind_tray() 绑定后启用）
        self._tray_bound = False  # 是否已绑定托盘（绑定后关闭窗口隐藏到托盘）
        self._start_minimized = False  # 启动时是否最小化到托盘（由 bind_tray 设置）
        self._system: Optional["ISystem"] = None  # 全局 system 单例的引用（bind_tray 时获取，便于内部同步状态）
        self._hidden_to_tray = False  # 是否已隐藏到托盘

        # ✅ 标题栏控制
        self._title_bar = title_bar  # 标题栏是否可见

        # ✅ resize 回调（用户可通过 Window(on_resize=fn) 设置）
        self.on_resize: Optional[Callable] = on_resize

        # ✅ 平台层事件回调（赋值即启用；签名见 handle_event 各分支注释）
        self.on_drop_files: Optional[Callable] = on_drop_files
        self.on_dpi_changed: Optional[Callable] = on_dpi_changed
        self.on_monitor_changed: Optional[Callable] = on_monitor_changed
        self.on_app_foreground: Optional[Callable] = on_app_foreground
        self.on_app_background: Optional[Callable] = on_app_background
        self.on_window_focus: Optional[Callable] = on_window_focus
        self.on_window_blur: Optional[Callable] = on_window_blur
        self.on_window_move: Optional[Callable] = on_window_move
        self.on_window_destroy: Optional[Callable] = on_window_destroy

        # ✅ on_ready 回调（窗口创建完成后调用，可设置图标等）
        self._on_ready = on_ready

        # ✅ MediaQuery 数据（懒初始化，首次访问时创建）
        self._media_query_data: Optional["MediaQueryData"] = None

        # 添加子组件并设置 parent 关系（支持单组件和多组件）
        if children:
            for c in children:
                self.add_child(c)
        if child is not None:
            self.add_child(child)

    @property
    def renderer(self):
        """Window 重写 renderer 属性，直接返回自身持有的渲染器实例。"""
        return self._renderer

    @property
    def system(self):
        """对外暴露的全局 system 单例引用（懒初始化）。

        仅获取单例本身，不会自动配置托盘。如需启用关闭窗口到托盘的流程，
        请显式调用 ``bind_tray()``。
        """
        if self._system is None:
            from ..platform import get_system

            self._system = get_system()
        return self._system

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value
        if self._platform_window is not None:
            self._platform_window.set_title(value)

    @property  # type: ignore[override]
    def width(self) -> int:
        return self._width

    @width.setter
    def width(self, value: float):
        int_value = int(value)
        if self._width == int_value:
            return
        self._width = int_value
        if self._platform_window is not None and not getattr(self, "_skip_window_resize", False):
            self._platform_window.set_size(int_value, int(self._height))

    @property  # type: ignore[override]
    def height(self) -> int:
        return self._height

    @height.setter
    def height(self, value: float):
        int_value = int(value)
        if self._height == int_value:
            return
        self._height = int_value
        if self._platform_window is not None and not getattr(self, "_skip_window_resize", False):
            self._platform_window.set_size(int(self._width), int_value)

    @property
    def icon_path(self) -> Optional[str]:
        return self._icon_path

    @icon_path.setter
    def icon_path(self, value: Optional[str]):
        self._icon_path = value
        if self._platform_window is not None and value:
            self._platform_window.set_icon(value)

    @property
    def scale_factor(self) -> float:
        """获取当前窗口的缩放因子"""
        return self._scale_factor

    @scale_factor.setter
    def scale_factor(self, value: float):
        """设置窗口缩放因子并触发重绘

        Args:
            value: 缩放比例，1.0 为原始大小，>1.0 放大，<1.0 缩小
        """
        if value <= 0:
            raise ValueError("scale_factor must be positive")

        old_scale = self._scale_factor
        self._scale_factor = value

        # 如果缩放因子发生变化，执行以下操作：
        if old_scale != value and self._platform_window is not None:
            # ✅ 架构重构：通过标准接口通知各层
            # 1. 通知渲染层
            if self._renderer is not None:
                renderer = self._renderer
                if hasattr(renderer, "set_window_scale_factor"):
                    renderer.set_window_scale_factor(self.hwnd, value)

            # 2. 通知平台层
            self._platform_window.set_scale_factor(value)

            # 3. 递归清除所有子组件的测量缓存
            def clear_cache(comp):
                if hasattr(comp, "_measured_size"):
                    comp._measured_size = None
                if hasattr(comp, "_lines"):
                    comp._lines = []
                for child in getattr(comp, "children", []):
                    clear_cache(child)
                for child in getattr(comp, "children_list", []):
                    clear_cache(child)

            clear_cache(self)

            # 4. 【核心修复】立即更新窗口的逻辑尺寸
            # 获取当前的物理尺寸
            physical_w, physical_h = self._platform_window.get_size()
            dpi_scale = self._platform_window.get_dpi_scale()
            total_scale = dpi_scale * value

            # 计算新的逻辑尺寸
            new_logical_w = int(physical_w / total_scale)
            new_logical_h = int(physical_h / total_scale)

            # 只有当逻辑尺寸真正变化时才更新，避免无限循环
            if self.width != new_logical_w or self.height != new_logical_h:
                self._skip_window_resize = True
                self.width = new_logical_w
                self.height = new_logical_h
                self._skip_window_resize = False
                # ✅ Flutter风格：不需要标记dirty，下一帧会自动重新布局

            # 5. 设置强制重测标记
            self._force_remeasure = True

            # 6. 触发重绘
            self.request_repaint()

    def run(self, enable_perf_stats: bool = False):
        """
        运行窗口应用

        Args:
            enable_perf_stats: 是否启用性能统计输出（默认False）
        """
        # ✅ 每个窗口有自己独立的事件循环和定时器管理器
        # （EventLoop / TimerManager 已在 __init__ 中创建，此处仅启动）

        # ✅ 保存性能统计开关，仅在启用时创建统计实例
        self._enable_perf_stats = enable_perf_stats
        if enable_perf_stats:
            from ..core.perf_stats import PerfStats

            self.perf_stats = PerfStats()

        # ✅ 创建平台窗口（构造即建窗，使用逻辑像素大小，平台层负责 DPI 转换）
        self._platform_window = PlatformWindow(
            self.title,
            int(self.width),  # 逻辑像素
            int(self.height),  # 逻辑像素
            icon_path=self.icon_path,  # 传递图标路径
        )
        self.hwnd = self._platform_window.handle

        # 注册根组件
        self._platform_window.register_root_component(self)

        # ✅ 注册所有子组件事件处理器
        self._register_all_events(self._platform_window)

        # ✅ 触发组件挂载生命周期
        self.mount()

        # ✅ 注意：不需要在这里调用_ensure_running()
        # register 会在窗口准备好后自动启动动画

        # ✅ 设置默认图标（如果没有指定 icon_path）
        if not self.icon_path:
            if Window._default_icon_data is None:
                Window._default_icon_data = Window._generate_default_icon(Window._default_icon_size)
            self._platform_window.set_icon(Window._default_icon_data, Window._default_icon_size, Window._default_icon_size)

        # ✅ 标题栏控制：如果构造时指定 title_bar=False，隐藏标题栏
        if not self._title_bar:
            self._platform_window.set_title_bar_visible(False)

        # ✅ 托盘模式：若已 bind_tray，同步对话框宿主窗口（tray 本身已在 bind_tray 中配置并 show）
        if self._tray_bound and self._system and self.hwnd:
            self._system.dialogs.set_owner_window(self.hwnd)

        # ✅ 调用 on_ready 回调（窗口和托盘已创建，可设置图标等）
        if self._on_ready:
            self._on_ready(self)

        # ✅ 启动模式：根据 start_minimized 决定是否显示窗口
        if self._tray_bound and self._start_minimized:
            # 启动时最小化到托盘，不显示窗口
            self._hidden_to_tray = True
            # 窗口已创建但未 show_window，保持隐藏状态
        else:
            # 显示窗口
            self._platform_window.show()

        # ✅ 新架构：设置平台消息泵和唤醒函数，启动本窗口的事件循环
        platform_window = self._platform_window
        if platform_window is None:
            raise RuntimeError("Platform window was not created")
        message_pump, wake_func, drain_func = platform_window.create_message_pump()
        self.event_loop.set_platform_message_pump(message_pump, wake_func, drain_func)
        self.event_loop.run()

        # 清理
        self.unmount()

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

        return self._platform_window.get_position()  # type: ignore[no-any-return]

    def get_cursor_position(self) -> tuple:
        """
        获取鼠标光标的全局屏幕坐标

        Returns:
            (x, y) 元组
        """
        if not hasattr(self, "_platform_window"):
            return (0, 0)
        return get_system().get_cursor_position()

    def add_child(self, child: Component):
        """添加子组件"""
        super().add_child(child)

    def remove_child(self, child: Component):
        """移除子组件（同时从浮层栈中清理）"""
        self.overlay_stack.pop(child)
        super().remove_child(child)

    def insert_child(self, index: int, child: Component):
        """在指定位置插入子组件"""
        super().insert_child(index, child)

    def remove_child_at(self, index: int) -> Component:
        """按索引移除子组件"""
        child = self._children[index]
        self.overlay_stack.pop(child)
        return super().remove_child_at(index)

    def replace_child(self, old_child: Component, new_child: Component):
        """替换子组件"""
        self.overlay_stack.pop(old_child)
        super().replace_child(old_child, new_child)

    def _unmount_overlay_entries(self):
        """卸载浮层栈内仍挂载的组件（浮层不在 _children 树中，需单独清理）。

        幂等：已卸载的组件由 _is_mounted 守卫跳过。pop 只出栈不卸载，
        因此窗口销毁/卸载时必须在此统一闭合浮层生命周期。
        """
        if not hasattr(self, "overlay_stack"):
            return
        for entry in self.overlay_stack.entries:
            component = entry.component
            if getattr(component, "_is_mounted", False) and hasattr(component, "unmount"):
                component.unmount()

    def unmount(self):
        """窗口卸载：先卸载浮层栈组件，再走标准组件树卸载。"""
        self._unmount_overlay_entries()
        super().unmount()

    def find_component_at(self, x: float, y: float) -> Optional["Component"]:
        """
        查找包含指定坐标的子组件（Flutter Overlay 风格，顶层优先 + opaque 拦截）

        核心逻辑：
        1. 先从 OverlayStack 顶层往下查找，遇到 opaque entry 停止穿透
        2. 如果 OverlayStack 未命中且无 opaque 拦截，再查找未注册的普通子组件

        性能优化：OverlayStack 的 render_list 集合和 opaque 拦截标志按 version 缓存，
        避免每次鼠标移动都重建 set / 复制 entries 列表。

        Args:
            x: X坐标（相对于窗口）
            y: Y坐标（相对于窗口）

        Returns:
            找到的组件，如果没有则返回None
        """
        if not self.visible or not self.contains_point(x, y):
            return None

        # Flutter Overlay 风格：先从 OverlayStack 顶层查找
        overlay_result = self.overlay_stack.find_component_at(
            x, y, lambda comp, cx, cy: comp.find_component_at(cx - comp.offset_x, cy - comp.offset_y)
        )
        if overlay_result is not None:
            return overlay_result  # type: ignore[no-any-return]

        # 按 overlay_stack.version 缓存派生数据，避免每次 mousemove 重建
        if self._overlay_cache_version != self.overlay_stack.version:
            self._overlay_cache_version = self.overlay_stack.version
            self._overlay_set_cache = set(self.overlay_stack.get_render_list())
            self._overlay_has_opaque = any(
                entry.opaque and getattr(entry.component, "visible", True)
                for entry in self.overlay_stack._entries
            )

        # 检查是否有 opaque entry 拦截
        if self._overlay_has_opaque:
            return None

        # 查找未注册到 OverlayStack 的普通子组件
        overlay_components = self._overlay_set_cache
        for child in reversed(self._children):
            if not child.visible or child in overlay_components:
                continue
            child_x = x - child.offset_x
            child_y = y - child.offset_y
            result = child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _register_all_events(self, window_manager):
        """
        递归注册所有子组件事件处理器

        Args:
            window_manager: 窗口管理器实例
        """
        # 如果当前组件有register_events方法，调用它
        if hasattr(self, "register_events") and callable(getattr(self, "register_events")):
            self.register_events(window_manager)

        # ✅ 使用all_children统一处理实际子组件和虚拟子组件
        for child in self.all_children:
            if hasattr(child, "_register_all_events") and callable(getattr(child, "_register_all_events")):
                child._register_all_events(window_manager)
            elif hasattr(child, "register_events") and callable(getattr(child, "register_events")):
                child.register_events(window_manager)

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

        return result  # type: ignore[no-any-return]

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

    def on_close(self, handler: Callable[[], bool]):
        """
        设置窗口关闭处理器

        Args:
            handler: 关闭处理函数，返回 True 允许关闭，False 阻止关闭
        """
        if self._platform_window is not None:
            self._platform_window.set_close_handler(handler)

    def remove_close_handler(self):
        """移除窗口关闭处理器（恢复默认关闭行为）"""
        if self._platform_window is not None:
            self._platform_window.remove_close_handler()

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

    def _dispatch_event(self, event, target, bubble: bool = True):
        """
        统一的事件分发方法，执行完整的三阶段事件流

        1. 捕获阶段：从 Window 向下传播到目标组件
        2. 目标阶段：触发目标组件的回调
        3. 冒泡阶段：从目标组件向上传播回 Window

        Args:
            event: 事件对象
            target: 目标组件
            bubble: 是否执行冒泡阶段。合成的 MOUSE_ENTER/LEAVE 传 False
                （DOM mouseenter/mouseleave 不冒泡，避免子组件切换时
                祖先收到 LEAVE/ENTER 回声导致悬停抖动）
        """
        self._dispatch_capturing(event, target)

        if not event.is_stopped:
            event.event_phase = Event.AT_TARGET
            event.current_target = target
            callbacks = target._event_callbacks.get(event.type)
            if callbacks:
                for cb in list(callbacks):
                    try:
                        cb(event)
                    except Exception as e:
                        logger.error("Error in target handler for %s: %s", type(target).__name__, e)

        if bubble and not event.is_stopped:
            self._dispatch_bubbling(event, target)

    def _dispatch_capturing(self, event, target):
        """
        捕获阶段：从 Window 向下传播到目标组件

        事件沿组件树从外向内传播，祖先组件可以在事件到达目标之前拦截。
        调用 event.stop_propagation() 可阻止事件继续向下传播。

        与 Web 行为一致：只调用 capture=True 注册的回调（_capture_callbacks）。

        Args:
            event: 事件对象
            target: 目标组件
        """
        path = []
        current = target
        while current and current != self:
            path.append(current)
            current = current.parent

        path.reverse()

        event.event_phase = Event.CAPTURING_PHASE
        for component in path:
            if event.is_stopped:
                break

            event.current_target = component

            callbacks = component._capture_callbacks.get(event.type)
            if callbacks:
                for cb in list(callbacks):
                    try:
                        cb(event)
                    except Exception as e:
                        logger.error("Error in capture handler for %s: %s", type(component).__name__, e)

    def _dispatch_bubbling(self, event, target):
        """
        冒泡阶段：从目标组件向上传播回 Window

        事件沿组件树从内向外传播，祖先组件可以在事件被目标处理之后收到通知。
        调用 event.stop_propagation() 可阻止事件继续向上冒泡。

        与 Web addEventListener 行为一致：调用 on() 注册的回调（_event_callbacks），
        这些回调在目标阶段和冒泡阶段都会被触发。

        Args:
            event: 事件对象
            target: 目标组件
        """
        event.event_phase = Event.BUBBLING_PHASE
        current = target.parent
        while current and current != self:
            if event.is_stopped:
                break

            event.current_target = current

            callbacks = current._event_callbacks.get(event.type)
            if callbacks:
                for cb in list(callbacks):
                    try:
                        cb(event)
                    except Exception as e:
                        logger.error("Error in bubble handler for %s: %s", type(current).__name__, e)

            current = current.parent

    def _dispatch_key_event_to_tree(self, event):
        def _dispatch_recursive(component):
            callbacks = getattr(component, "_event_callbacks", {}).get(EventType.KEY_DOWN)
            if callbacks:
                for cb in list(callbacks):
                    try:
                        cb(event)
                    except Exception as e:
                        logger.error("Error in key handler for %s: %s", type(component).__name__, e)
                if getattr(event, "is_stopped", False):
                    return True

            for child in getattr(component, "_children", []):
                if _dispatch_recursive(child):
                    return True

            return False

        for child in self._children:
            if _dispatch_recursive(child):
                break

    def handle_event(self, event):
        """
        重写事件处理方法，实现 Web 标准的三阶段事件流

        事件流三个阶段：
        1. 捕获阶段（Capturing）：从 Window 向下传播到目标父组件
        2. 目标阶段（Target）：触发目标组件的事件
        3. 冒泡阶段（Bubbling）：从目标向上传播回 Window

        Args:
            event: 事件对象
        """
        # ✅ 性能统计：记录事件处理开始时间
        event_start = time.perf_counter()

        from ..core.events import EventType, MouseInputEvent

        # ✅ 对于鼠标事件，先查找目标组件
        if isinstance(event, MouseInputEvent):
            mouse_data = event.get_data()
            if mouse_data:
                target = None

                # ✅ 检查是否有组件捕获了鼠标（所有鼠标事件类型均需检查）
                mouse_capture = self.focus_manager.get_mouse_capture()

                # ✅ 对于 MOUSE_MOVE 事件，先处理鼠标追踪（触发 MOUSE_ENTER/LEAVE）
                if event.type == EventType.MOUSE_MOVE:
                    # 查找当前鼠标下的组件（用于鼠标追踪）
                    hover_target = self.find_component_at(mouse_data.x, mouse_data.y)

                    # 处理鼠标追踪，触发 MOUSE_ENTER/LEAVE 事件
                    self.handle_mouse_tracking(event, hover_target)

                    # 如果有组件捕获了鼠标，MOUSE_MOVE 也发给捕获者
                    if mouse_capture:
                        target = mouse_capture
                    else:
                        target = hover_target
                else:
                    # 其他鼠标事件（DOWN/UP等），正常查找目标
                    if mouse_capture:
                        target = mouse_capture
                    else:
                        # 查找鼠标位置下的组件
                        target = self.find_component_at(mouse_data.x, mouse_data.y)

                if target and target != self:
                    event.target = target

                    # ✅ 记录按下目标（按按键区分），供 CLICK 合成校验 down/up 目标一致性
                    if event.type == EventType.MOUSE_DOWN:
                        self._mouse_down_targets[mouse_data.button] = target

                    self._dispatch_event(event, target)

                    if event.type == EventType.MOUSE_UP and mouse_data.is_left_button:
                        self._synthesize_click_event(mouse_data, target)

                    return

                # ✅ 按下发生在空白区域/窗口自身：清除该按键的按下目标，
                # 避免残留记录导致后续在组件上释放时误判为 CLICK
                if event.type == EventType.MOUSE_DOWN:
                    self._mouse_down_targets[mouse_data.button] = None
                    # 点击空白区域清除组件焦点（与 Web / Element Plus 行为一致）
                    self.focus_manager.clear_focus()

        # 处理窗口级别的事件
        if event.type == EventType.WINDOW_CLOSE:
            # ✅ 托盘模式：隐藏到托盘而不是关闭
            if self._tray_bound:
                self.hide_to_tray()
                event.stop_propagation()
                return
            # 正常关闭
            self.close()
            event.stop_propagation()
            return

        elif event.type == EventType.WINDOW_DESTROY:
            if hasattr(self, "_on_destroy"):
                self._on_destroy()
            if self.on_window_destroy:
                # ✅ 用户销毁回调（在内部清理之后调用）
                self.on_window_destroy()
            event.stop_propagation()
            return

        elif event.type in (EventType.WINDOW_MINIMIZE, EventType.WINDOW_MAXIMIZE, EventType.WINDOW_RESTORE):
            if hasattr(self, "_on_window_state_change"):
                self._on_window_state_change(event.type)
            event.stop_propagation()
            return

        elif event.type == EventType.WINDOW_MOVE:
            data = event.get_data() if hasattr(event, "get_data") else None
            if data and self.on_window_move:
                # 回调签名：(x: int, y: int) 逻辑像素客户区坐标
                self.on_window_move(data.x, data.y)
            event.stop_propagation()
            return

        elif event.type == EventType.DROP_FILES:
            data = event.get_data()
            if data and self.on_drop_files:
                # 回调签名：(files: List[str], x: int, y: int) 客户区逻辑像素坐标
                self.on_drop_files(data.files, data.x, data.y)
            event.stop_propagation()
            return

        elif event.type == EventType.DPI_CHANGED:
            data = event.get_data()
            if data:
                # ✅ DPI 变化：标记重布局 + 强制重测文本（缓存测量失效）
                self._needs_layout = True
                self._force_remeasure = True
                if self.on_dpi_changed:
                    # 回调签名：(old_dpi: int, new_dpi: int, scale: float)
                    self.on_dpi_changed(data.old_dpi, data.new_dpi, data.scale)
                # 触发重绘（布局会在下一帧 _on_paint 中重算）
                self.request_repaint()
            event.stop_propagation()
            return

        elif event.type == EventType.MONITOR_CHANGED:
            data = event.get_data()
            if data and self.on_monitor_changed:
                # 回调签名：(monitor_handle, reason: str)
                # reason ∈ {"window_moved", "display_change"}
                self.on_monitor_changed(data.monitor_handle, data.reason)
            event.stop_propagation()
            return

        elif event.type == EventType.APP_FOREGROUND:
            if self.on_app_foreground:
                self.on_app_foreground()
            event.stop_propagation()
            return

        elif event.type == EventType.APP_BACKGROUND:
            if self.on_app_background:
                self.on_app_background()
            event.stop_propagation()
            return

        elif event.type == EventType.WINDOW_FOCUS:
            if self.on_window_focus:
                self.on_window_focus()
            event.stop_propagation()
            return

        elif event.type == EventType.WINDOW_BLUR:
            if self.on_window_blur:
                self.on_window_blur()
            event.stop_propagation()
            return

        elif event.type == EventType.PAINT:
            # 处理绘制事件
            if self._platform_window is not None and hasattr(self, "_on_paint"):
                self._on_paint(self.hwnd)
            event.stop_propagation()
            return

        elif event.type == EventType.KEY_DOWN:
            focused = self.focus_manager.get_focused()
            if focused:
                event.target = focused
                self._dispatch_event(event, focused)
            else:
                self._dispatch_key_event_to_tree(event)
            event.stop_propagation()
            return

        elif event.type == EventType.CHAR_INPUT:
            # 字符输入交给有焦点的组件
            focused_component = self.focus_manager.get_focused_component()
            if focused_component and hasattr(focused_component, "handle_char_input"):
                if focused_component.handle_char_input(ord(event.key.char)):
                    event.stop_propagation()
                    return

        elif event.type == EventType.IME_COMPOSITION_START:
            # IME 开始组合
            focused_component = self.focus_manager.get_focused_component()
            if focused_component and hasattr(focused_component, "_handle_ime_composition"):
                focused_component._handle_ime_composition("")
                event.stop_propagation()
                return

        elif event.type == EventType.IME_PREEDIT:
            # IME 预编辑文本变化
            focused_component = self.focus_manager.get_focused_component()
            if focused_component and hasattr(focused_component, "_handle_ime_composition"):
                focused_component._handle_ime_composition(event.key.char)
                event.stop_propagation()
                return

        elif event.type == EventType.IME_COMPOSITION_END:
            # IME 组合结束
            focused_component = self.focus_manager.get_focused_component()
            if focused_component:
                if event.key.char:  # 有文本内容
                    if hasattr(focused_component, "_handle_ime_composition_end"):
                        focused_component._handle_ime_composition_end(event.key.char)
                else:
                    if hasattr(focused_component, "_handle_ime_end_composition"):
                        focused_component._handle_ime_end_composition()
                event.stop_propagation()
                return

        # ✅ 性能统计：记录事件处理耗时
        event_time = (time.perf_counter() - event_start) * 1000
        perf_stats = getattr(self, "perf_stats", None)
        if perf_stats is not None:
            perf_stats.record_event(str(event.type), event_time)

    def handle_keyboard_event(self, event):
        """
        处理键盘事件（由平台层调用）

        Args:
            event: 键盘事件对象

        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        focused = self.focus_manager.get_focused()
        if focused:
            event.target = focused
            self._dispatch_event(event, focused)
        else:
            self._dispatch_key_event_to_tree(event)
        return getattr(event, "is_stopped", False)

    def handle_char_input(self, char_code: int) -> bool:
        """
        处理字符输入（由平台层调用）

        Args:
            char_code: 字符代码

        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        # ✅ 查找当前有焦点的 Input 组件
        focused_component = self.focus_manager.get_focused_component()

        if focused_component and hasattr(focused_component, "handle_char_input"):
            return focused_component.handle_char_input(char_code)  # type: ignore[no-any-return]

        return False

    def handle_ime_composition(self, composition_text: str):
        """
        处理 IME 组合事件（由平台层调用）

        Args:
            composition_text: 组合文本
        """
        focused_component = self.focus_manager.get_focused_component()

        if focused_component and hasattr(focused_component, "_handle_ime_composition"):
            focused_component._handle_ime_composition(composition_text)

    def handle_ime_composition_end(self, final_text: str):
        """
        处理 IME 组合结束事件（由平台层调用）

        Args:
            final_text: 最终文本
        """
        focused_component = self.focus_manager.get_focused_component()

        if focused_component and hasattr(focused_component, "_handle_ime_composition_end"):
            focused_component._handle_ime_composition_end(final_text)

    def handle_ime_end_composition(self):
        """
        处理 IME 结束组合事件（由平台层调用）
        """
        focused_component = self.focus_manager.get_focused_component()

        if focused_component:
            # 重置 IME 状态
            if hasattr(focused_component, "_ime_composition_text"):
                focused_component._ime_composition_text = ""
            if hasattr(focused_component, "_ime_composing"):
                focused_component._ime_composing = False
            # 记录 IME 结束时间，用于阻止后续 WM_CHAR
            if hasattr(focused_component, "_ime_end_time"):
                focused_component._ime_end_time = time.time()
            # 触发重绘
            focused_component.request_repaint()

    def handle_timer_event(self, timer_id: int):
        """
        处理定时器事件（由平台层调用）

        Args:
            timer_id: 定时器 ID

        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """

        # ✅ 递归分发定时器事件到所有子组件
        def dispatch_to_component(component):
            # 如果组件有 on_timer 方法，调用它
            if hasattr(component, "on_timer") and callable(getattr(component, "on_timer")):
                try:
                    component.on_timer(timer_id)
                except Exception as e:
                    logger.error("Timer callback error in %s: %s", type(component).__name__, e)

            # 递归处理子组件
            for child in getattr(component, "children", []):
                dispatch_to_component(child)

            # 处理 children_list（用于 ListView 等）
            for child in getattr(component, "children_list", []):
                dispatch_to_component(child)

        dispatch_to_component(self)
        return True

    def _synthesize_click_event(self, mouse_data, target):
        """
        合成点击事件 - 在 MOUSE_UP 后判断是否生成 CLICK/DOUBLE_CLICK/TRIPLE_CLICK

        逻辑（遵循 Web/Flutter 惯例）：
        1. 仅当 MOUSE_DOWN 与 MOUSE_UP 命中同一目标时才合成 CLICK
           （在 A 上按下、拖到 B 上释放 → 不产生点击；空白处按下 → 不产生点击）
        2. 同一按钮、同一目标、同一位置（5px内）、间隔 < 500ms → 累加点击计数
        3. 计数到达 2 时额外触发 MOUSE_DOUBLE_CLICK
        4. 计数到达 3+ 时额外触发 MOUSE_TRIPLE_CLICK 并重置
        """
        from ..core.events import MouseEvent, MouseInputEvent

        # ✅ 按下/释放目标一致性校验（Web 语义：click 只在同一目标上产生）
        down_target = self._mouse_down_targets.get(mouse_data.button)
        if down_target is None or down_target is not target:
            # 拖拽/跨组件释放不产生点击；保持点击计数不跨目标累积
            self._click_count = 0
            self._last_click_target = None
            return

        now = time.time()
        pos = (mouse_data.x, mouse_data.y)
        button = mouse_data.button

        is_same_click = (
            button == self._last_click_button
            and target == self._last_click_target
            and now - self._last_click_time < self._CLICK_INTERVAL
            and abs(pos[0] - self._last_click_pos[0]) <= self._CLICK_DISTANCE
            and abs(pos[1] - self._last_click_pos[1]) <= self._CLICK_DISTANCE
        )

        if is_same_click:
            self._click_count += 1
        else:
            self._click_count = 1

        self._last_click_time = now
        self._last_click_pos = pos
        self._last_click_button = button
        self._last_click_target = target

        # 1. MOUSE_CLICK 总是触发（Web/Flutter 惯例）
        click_data = MouseEvent(
            x=mouse_data.x, y=mouse_data.y, button=button, click_count=1, shift=mouse_data.shift, ctrl=mouse_data.ctrl
        )
        click_event = MouseInputEvent(EventType.MOUSE_CLICK, click_data, source=self.hwnd)
        click_event.target = target
        self._dispatch_event(click_event, target)

        # 2. 计数到达 2 时额外触发 DOUBLE_CLICK
        if self._click_count == 2:
            dbl_data = MouseEvent(
                x=mouse_data.x,
                y=mouse_data.y,
                button=button,
                click_count=2,
                shift=mouse_data.shift,
                ctrl=mouse_data.ctrl,
            )
            dbl_event = MouseInputEvent(EventType.MOUSE_DOUBLE_CLICK, dbl_data, source=self.hwnd)
            dbl_event.target = target
            self._dispatch_event(dbl_event, target)
        # 3. 计数到达 3+ 时额外触发 TRIPLE_CLICK 并重置计数
        elif self._click_count >= 3:
            tri_data = MouseEvent(
                x=mouse_data.x,
                y=mouse_data.y,
                button=button,
                click_count=3,
                shift=mouse_data.shift,
                ctrl=mouse_data.ctrl,
            )
            tri_event = MouseInputEvent(EventType.MOUSE_TRIPLE_CLICK, tri_data, source=self.hwnd)
            tri_event.target = target
            self._dispatch_event(tri_event, target)
            self._click_count = 0

    def handle_mouse_tracking(self, event, current_component):
        """
        处理鼠标移入/移出追踪（由平台层/事件分发调用）

        MOUSE_ENTER / MOUSE_LEAVE 事件遵循 DOM 语义，沿公共祖先链分发：
        - 鼠标从 A 移到 B：对"旧路径中公共祖先之外的组件"（叶子优先）派发 LEAVE，
          对"新路径中公共祖先之外的组件"（根优先）派发 ENTER。
        - 因此父容器在子组件之间移动时不会产生 LEAVE/ENTER 抖动，
          只在真正进出其边界时收到事件。
        - current_component 为 None（鼠标移出窗口或悬停于空白区域）时，
          对旧路径全部组件派发 LEAVE。

        每个组件收到独立的 ENTER/LEAVE 事件（仅捕获 + 目标阶段，不冒泡，
        对齐 DOM mouseenter/mouseleave），某处调用 stop_propagation() 不影响
        其他组件的派发。

        Args:
            event: 鼠标事件对象
            current_component: 当前鼠标下的组件（None = 不在任何组件上/窗口外）

        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        from ..core.events import EventType, MouseEvent

        if not hasattr(self, "_mouse_tracking"):
            self._mouse_tracking = {"last_component": None, "initialized": False}

        tracking = self._mouse_tracking

        if not tracking["initialized"]:
            # 首次追踪视为"从窗口外进入"：让已悬停的组件也能收到 ENTER
            tracking["initialized"] = True
            tracking["last_component"] = None

        # Window 自身（空白区域）视为"不在任何组件上"
        if current_component is self:
            current_component = None

        last_component = tracking["last_component"]

        if current_component is last_component:
            return True

        mouse_data = MouseEvent(x=event.mouse.x, y=event.mouse.y)

        if current_component is None:
            # 鼠标离开窗口/进入空白区域：沿旧路径逐层派发 LEAVE（叶子优先）
            for comp in reversed(self._mouse_ancestor_path(last_component)):
                self._dispatch_mouse_enter_leave(EventType.MOUSE_LEAVE, comp, mouse_data)
        else:
            old_path = self._mouse_ancestor_path(last_component)
            new_path = self._mouse_ancestor_path(current_component)

            # 计算公共祖先前缀长度
            common_len = 0
            for a, b in zip(old_path, new_path):
                if a is b:
                    common_len += 1
                else:
                    break

            # LEAVE：旧路径公共祖先之外的组件，叶子优先（自内向外）
            for comp in reversed(old_path[common_len:]):
                self._dispatch_mouse_enter_leave(EventType.MOUSE_LEAVE, comp, mouse_data)
            # ENTER：新路径公共祖先之外的组件，根优先（自外向内）
            for comp in new_path[common_len:]:
                self._dispatch_mouse_enter_leave(EventType.MOUSE_ENTER, comp, mouse_data)

        tracking["last_component"] = current_component
        return True

    def _mouse_ancestor_path(self, component) -> List["Component"]:
        """返回从窗口根到 component 的祖先路径（不含 Window 自身，根优先）"""
        path = []
        current = component
        while current is not None and current is not self:
            path.append(current)
            current = current.parent
        path.reverse()
        return path

    def _dispatch_mouse_enter_leave(self, event_type, component, mouse_data):
        """为单个组件派发独立的 MOUSE_ENTER / MOUSE_LEAVE 事件

        仅执行捕获 + 目标阶段（bubble=False）：合成悬停事件不冒泡，
        避免子组件切换时祖先收到 LEAVE/ENTER 回声导致悬停抖动
        （对齐 DOM mouseenter/mouseleave 语义）。
        """
        from ..core.events import MouseInputEvent

        if component is None:
            return
        evt = MouseInputEvent(event_type, mouse_data, source=None)
        evt.target = component
        self._dispatch_event(evt, component, bubble=False)

    def _on_mouse_capture_changed(self, captured: bool):
        """
        FocusManager 鼠标捕获钩子：打通平台层 SetCapture/ReleaseCapture

        逻辑捕获（_mouse_capture_component）生效时同步调用平台 SetCapture，
        保证拖拽出窗口后仍能收到 MOUSE_MOVE / MOUSE_UP；释放时调用
        ReleaseCapture 恢复常规分发。
        """
        if self._platform_window is None:
            return
        try:
            if captured:
                self._platform_window.capture_mouse()
            else:
                self._platform_window.release_mouse_capture()
        except Exception as e:
            logger.warning("Mouse capture sync error: %s", e)

    def handle_capture_lost(self):
        """
        平台通知：鼠标捕获被系统夺走（如 Alt+Tab / 窗口失活，WM_CAPTURECHANGED）

        清理逻辑捕获状态，避免后续鼠标事件被错误路由给已结束拖拽的组件。
        """
        self.focus_manager.release_mouse_capture()

    def handle_mouse_leave(self):
        """
        处理鼠标离开窗口客户区（由平台层 WM_MOUSELEAVE 调用）

        对当前悬停路径上的全部组件派发 MOUSE_LEAVE（叶子优先），
        并重置追踪状态，使鼠标重新进入时能正常触发 ENTER。
        """
        from ..core.events import EventType, MouseEvent, MouseInputEvent

        if not hasattr(self, "_mouse_tracking") or not self._mouse_tracking["initialized"]:
            return
        tracking = self._mouse_tracking
        last_component = tracking["last_component"]
        tracking["last_component"] = None
        if last_component is None:
            return
        for comp in reversed(self._mouse_ancestor_path(last_component)):
            evt = MouseInputEvent(EventType.MOUSE_LEAVE, MouseEvent(x=-1, y=-1), source=None)
            evt.target = comp
            self._dispatch_event(evt, comp, bubble=False)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """
        Window 布局方法

        Window 作为根组件，其尺寸由操作系统决定（窗口大小）。
        这个方法主要用于：
        1. 确保 Window 的尺寸符合约束
        2. 为子组件创建约束并布局它们
        3. 返回 Window 的实际尺寸

        注意：
        - Window 的 width/height 通常由窗口管理器设置
        - 在实际渲染时，_on_paint() 会直接调用子组件的 layout()
        - 这个方法提供了一个标准的布局入口，符合 Flutter 风格
        """
        # Window 的尺寸通常已经由窗口管理器设置
        # 这里只需要确保它符合约束
        self.width = int(min(float(self.width), constraints.max_width))
        self.height = int(min(float(self.height), constraints.max_height))

        # 如果有子组件，为它们创建约束并布局
        if self._children:
            # 为子组件创建约束（使用 Window 的完整尺寸）
            child_constraints = BoxConstraints(min_width=0, max_width=self.width, min_height=0, max_height=self.height)

            # 布局所有直接子组件
            for child in self._children:
                if child.visible:
                    # 递归布局：constraints go down, sizes go up
                    child_w, child_h = child.layout(child_constraints)
                    # 设置子组件位置为 (0, 0)
                    child.set_bounds_internal(0, 0, child_w, child_h)

        return (self.width, self.height)

    def _notify_resize(self, old_width: int, old_height: int, new_width: int, new_height: int):
        """通知组件层窗口尺寸变化

        当窗口尺寸发生变化时：
        1. 调用 Window 自身的 on_resize 回调
        2. 递归通知所有子组件（调用 on_window_resize 钩子）
        3. 更新 MediaQueryData（如果已初始化）
        """
        # 1. 调用 Window 级别的 on_resize 回调
        if self.on_resize:
            try:
                self.on_resize(new_width, new_height, old_width, old_height)
            except Exception as e:
                logger.error("[Window] on_resize callback error: %s", e)

        # 2. 递归通知所有子组件
        def _notify_component(comp):
            if hasattr(comp, "on_window_resize") and callable(comp.on_window_resize):
                try:
                    comp.on_window_resize(new_width, new_height, old_width, old_height)
                except Exception as e:
                    logger.error("[Window] on_window_resize error in %s: %s", type(comp).__name__, e)
            for child in getattr(comp, "all_children", comp._children):
                _notify_component(child)

        for child in self._children:
            _notify_component(child)

        # 3. 更新 MediaQueryData
        if hasattr(self, "_media_query_data") and self._media_query_data is not None:
            self._media_query_data.update(new_width, new_height)

    def _get_bg_color(self) -> Color:
        """获取背景色 Color 对象（按 Color 相等性缓存，主题切换时自动失效）"""
        # ✅ theme_manager.current_theme.bg_container 已是 Color 实例，无需 Color.from_hex 转换
        bg_color = theme_manager.current_theme.bg_container
        if self._cached_bg_color_source != bg_color:
            self._cached_bg_color_source = bg_color
            self._cached_bg_color = bg_color
        if self._cached_bg_color is None:
            return bg_color
        return self._cached_bg_color

    def _on_theme_changed(self, theme_name: str):
        """主题切换回调：清空缓存并强制整窗重布局 + 重绘（对齐 antd ConfigProvider 行为）"""
        self._cached_bg_color_source = None
        self._cached_bg_color = None
        self._needs_layout = True
        self._force_remeasure = True
        self.request_repaint()

    def _on_paint(self, hwnd):
        """
        绘制事件 - Flutter 风格帧调度 + 布局系统

        帧阶段（参考 Flutter SchedulerBinding）：
        1. TRANSIENT  — 动画 ticker 更新（pre-frame）
        2. PERSISTENT — 布局 + 绘制（build/layout/paint）
        3. POST_FRAME — 帧后回调（测量、清理）

        性能说明：time.perf_counter 与 timings/render_times 收集仅在
        _enable_perf_stats=True 时进行，避免每帧 8+ 次 perf_counter 调用
        和字典操作的热点开销。
        """

        if getattr(self, "_painting", False):
            return
        self._painting = True

        enable_perf = self._enable_perf_stats
        frame_start = time.perf_counter() if enable_perf else 0.0
        timings: dict = {} if enable_perf else None  # type: ignore[assignment]
        render_times: dict = {} if enable_perf else None  # type: ignore[assignment]
        render_count = 0

        try:
            # ── TRANSIENT 阶段：动画 ticker 更新 ──────────────
            # 注意：这里的 perf_counter 用于动画 delta 计算，不能用 perf_stats 开关门控
            now = time.perf_counter()
            last = self.animation_manager._last_frame_time
            delta = now - last if last > 0 else 0.016
            self.animation_manager._last_frame_time = now

            # TRANSIENT 阶段：执行 transient 回调。
            # AnimationManager 已注册为 transient callback（对齐 Flutter TickerProvider），
            # 其 _process_frame 由 handle_begin_frame → _on_transient_tick 间接调用，
            # 不再在此直接调用 animation_manager._process_frame。
            self.scheduler.handle_begin_frame(delta)
            has_active_animations = (
                hasattr(self, "animation_manager")
                and self.animation_manager.has_active_animations()
            )

            # ── PERSISTENT 阶段：布局 + 绘制 ──────────────────
            self.scheduler.set_persistent_phase()

            if enable_perf:
                t0 = time.perf_counter()
            client_rect = self.renderer.get_client_rect(hwnd)
            dpi_scale = self._platform_window.get_dpi_scale() if self._platform_window is not None else 1.0
            current_scale = getattr(self, "_scale_factor", 1.0)
            total_scale = dpi_scale * current_scale

            logical_width = int(client_rect.width / total_scale)
            logical_height = int(client_rect.height / total_scale)

            size_changed = self.width != logical_width or self.height != logical_height
            old_width, old_height = self.width, self.height

            if size_changed:
                self._skip_window_resize = True
                self.width = logical_width
                self.height = logical_height
                self._skip_window_resize = False

                # ✅ 窗口尺寸变化，需要重新布局
                self._needs_layout = True

                # ✅ 通知组件层窗口尺寸变化
                self._notify_resize(int(old_width), int(old_height), int(logical_width), int(logical_height))

            if enable_perf:
                timings["get_window_size"] = (time.perf_counter() - t0) * 1000
                t0 = time.perf_counter()
            context = self.renderer.begin_paint(hwnd)
            if enable_perf:
                timings["begin_paint"] = (time.perf_counter() - t0) * 1000

            try:
                if enable_perf:
                    t0 = time.perf_counter()
                # 背景色：使用缓存的 Color 对象，避免每帧 from_hex + from_rgb 构造
                context.clear(self._get_bg_color())
                if enable_perf:
                    timings["clear_background"] = (time.perf_counter() - t0) * 1000

                # ✅ 仅在布局脏标记为 True 时执行布局计算
                # request_layout() 会设置 _needs_layout=True
                # request_repaint() 仅触发重绘，不设置此标记
                if self._needs_layout:
                    if enable_perf:
                        t0 = time.perf_counter()
                    window_constraints = BoxConstraints.tight(self.width, self.height)
                    self.layout(window_constraints)
                    self._needs_layout = False
                    if enable_perf:
                        timings["layout"] = (time.perf_counter() - t0) * 1000

                    # 布局后强制遍历整棵树，确保深层子组件的绝对坐标同步更新。
                    # 布局过程中 set_bounds_internal 的 dirty 标记无法覆盖所有情况
                    # （例如子组件 offset 未变但父组件位置变化），必须强制遍历。
                    self.update_absolute_position(force=True)
                elif enable_perf:
                    timings["layout"] = 0.0

                if enable_perf:
                    t0 = time.perf_counter()
                # Flutter Overlay 风格：渲染顺序 = 普通子组件 + OverlayStack 栈顺序
                overlay_components = set(self.overlay_stack.get_render_list())
                unregistered_children = [
                    child for child in self._children if child.visible and child not in overlay_components
                ]
                overlay_render_list = self.overlay_stack.get_render_list()
                render_list = unregistered_children + overlay_render_list

                for child in render_list:
                    if child.visible:
                        if enable_perf:
                            comp_type = type(child).__name__
                            comp_start = time.perf_counter()
                        child.paint(context)
                        if enable_perf:
                            comp_time = (time.perf_counter() - comp_start) * 1000
                            if comp_type not in render_times:
                                render_times[comp_type] = {"count": 0, "total": 0.0}
                            render_times[comp_type]["count"] += 1
                            render_times[comp_type]["total"] += comp_time

                        render_count += 1

                if enable_perf:
                    total_render_time = (time.perf_counter() - t0) * 1000
                    timings["render_components"] = total_render_time
                    timings["render_count"] = render_count
            except Exception as e:
                logger.error("Render exception: %s", e, exc_info=True)
                try:
                    context.clear(self._get_bg_color())
                except Exception:
                    logger.error("[Window] 渲染异常后恢复背景失败", exc_info=True)
            finally:
                if enable_perf:
                    t0 = time.perf_counter()
                self.renderer.end_paint(hwnd, context)
                if enable_perf:
                    timings["end_paint"] = (time.perf_counter() - t0) * 1000

            if has_active_animations:
                if not self._frame_scheduled:
                    self._frame_scheduled = True
                    if self._platform_window is not None:
                        self._platform_window.schedule_repaint()
            else:
                self._frame_scheduled = False
                if self._platform_window is not None:
                    self._platform_window.stop_animation_timer()

            if enable_perf:
                frame_total = (time.perf_counter() - frame_start) * 1000
                timings["total"] = frame_total
                self._last_frame_render_time = frame_total

                perf_stats = getattr(self, "perf_stats", None)
                if perf_stats is not None:
                    perf_stats.record_render_frame(
                        frame_total, timings, render_times if render_count > 0 else None
                    )
                    perf_stats.print_frame_report(timings, render_times if render_count > 0 else None)

            # ── POST_FRAME 阶段：帧后回调 ────────────────────
            self.scheduler.handle_end_frame()
        finally:
            self._painting = False
            if self._pending_needs_layout:
                self._needs_layout = True
                self._pending_needs_layout = False
            if self._pending_repaint:
                self._pending_repaint = False
                # 动画帧循环中（_frame_scheduled=True）：下一帧已由 schedule_repaint 的
                # WM_TIMER 排定，此处再立即 invalidate 会形成"渲染完立即下一帧"的
                # 双通道自激循环——帧间隔坍缩为渲染耗时，导致 CPU 100% 与界面卡顿。
                # 动画结束帧（stop_animation_timer 后 _frame_scheduled=False）与
                # 非动画场景照常 invalidate，保证终值/交互变更能渲染。
                if not self._frame_scheduled and self._platform_window is not None:
                    self._platform_window.invalidate_rect()

    def _on_timer(self, timer_id: int):
        """✅ 定时器事件处理 - 转发给组件自己处理"""

        # 递归查找并通知有定时器的组件
        def notify_components(comp):
            # 调用组件的 on_timer 方法
            if hasattr(comp, "on_timer"):
                comp.on_timer(timer_id)

            # 递归处理子组件
            for c in getattr(comp, "children", []):
                notify_components(c)
            for c in getattr(comp, "children_list", []):
                notify_components(c)

        for child in self._children:
            if child.visible:
                notify_components(child)

    def close(self):
        """
        关闭窗口并清理所有相关资源

        此方法会执行以下操作：
        1. 触发组件卸载生命周期
        2. 清理动画、焦点等管理器
        3. 销毁窗口句柄
        4. 退出事件循环
        """
        if self._platform_window is None:
            return

        # ✅ 隐藏托盘图标（单例生命周期由 platform 模块管理，不在此销毁）
        if self._tray_bound and self._system:
            self._system.tray.hide()
            self._tray_bound = False
            self._system = None

        # ✅ 触发组件卸载生命周期
        self.unmount()

        # ✅ 清理动画管理器
        if hasattr(self, "animation_manager"):
            self.animation_manager.cleanup()

        # ✅ 清理焦点管理器
        self.focus_manager.cleanup()

        # ✅ 清理定时器管理器
        timer_manager = getattr(self, "timer_manager", None)
        if timer_manager is not None:
            timer_manager.clear_all_timers()

        # ✅ 清理性能统计
        perf_stats = getattr(self, "perf_stats", None)
        if perf_stats is not None:
            perf_stats.reset()

        # ✅ 移除主题切换监听
        theme_manager.remove_listener(self._on_theme_changed)

        # 清理浮层栈
        if hasattr(self, "overlay_stack"):
            self.overlay_stack.clear()

        # ✅ 清理双缓冲资源
        if self._renderer is not None and self.hwnd:
            self._renderer.cleanup(self.hwnd)

        # ✅ 调用子组件的unmount方法
        for child in self._children:
            if hasattr(child, "unmount"):
                child.unmount()

        # ✅ 关闭渲染器，释放全局资源
        if self._renderer is not None:
            self._renderer.shutdown()

        # ✅ 销毁窗口
        try:
            self._platform_window.destroy()
        except Exception as e:
            logger.error("[WINDOW CLOSE] Error destroying window: %s", e)

        # ✅ 发送退出消息（必须在销毁窗口后，确保消息泵能收到）
        try:
            self._platform_window.post_quit_message(0)
        except Exception as e:
            logger.error("[WINDOW CLOSE] Error posting quit message: %s", e)

        # ✅ 停止事件循环（在发送WM_QUIT之后）
        event_loop = getattr(self, "event_loop", None)
        if event_loop is not None:
            event_loop.stop()

        # ✅ 重置窗口状态
        self.hwnd = None
        self._platform_window = None

    def _on_destroy(self):
        """销毁事件"""
        # ✅ 打印性能报告（如果启用了性能统计）
        perf_stats = getattr(self, "perf_stats", None)
        if perf_stats is not None:
            perf_stats.print_full_report()

        # ✅ 清理动画管理器
        if hasattr(self, "animation_manager"):
            self.animation_manager.cleanup()

        # ✅ 清理焦点管理器
        self.focus_manager.cleanup()

        # 清理双缓冲资源
        if self._renderer is not None and self.hwnd:
            self._renderer.cleanup(self.hwnd)

        # ✅ 卸载浮层栈组件（浮层不在 _children 树中）
        self._unmount_overlay_entries()

        # ✅ 调用组件的unmount方法（会自动触发生命周期和清理资源）
        for child in self._children:
            if hasattr(child, "unmount"):
                child.unmount()

        # ✅ 关闭渲染器，释放全局资源（通过统一接口）
        if self._renderer is not None:
            self._renderer.shutdown()

        # ✅ 清理全局 system 单例（单窗口：直接 shutdown,无需 unregister）
        if self._system:
            from ..platform import shutdown_system

            self._system = None
            shutdown_system()

        # ✅ 守卫：close 流程可能已将 _platform_window 置 None（DESTROY 事件异步处理）
        if self._platform_window is not None:
            self._platform_window.post_quit_message(0)

    # ==================== 托盘功能 ====================

    def bind_tray(
        self,
        tooltip: Optional[str] = None,
        icon=None,
        icon_width: int = 0,
        icon_height: int = 0,
        on_double_click: Optional[Callable[[], None]] = None,
        on_activate: Optional[Callable[[ActivationReason], None]] = None,
        menu_items: Optional[List[TrayMenuItem]] = None,
        start_minimized: bool = False,
    ):
        """绑定系统托盘，启用「关闭窗口隐藏到托盘」流程

        应在 ``run()`` 之前调用。绑定后：
        - 关闭窗口（WINDOW_CLOSE 事件）将隐藏到托盘而非退出程序
        - 托盘图标立即显示（除非 start_minimized，此时窗口隐藏、托盘可见）
        - 双击托盘图标默认恢复窗口（on_double_click 为 None 时）

        Args:
            tooltip: 托盘提示文本（None 使用窗口标题）
            icon: 托盘图标（None 使用窗口图标或默认图标）
                  支持 str=路径 / bytes=BGRA 像素 / int=HICON
            icon_width: 图标宽度（仅 bytes 类型需要）
            icon_height: 图标高度（仅 bytes 类型需要）
            on_double_click: 双击回调（None 使用 show_from_tray）
            on_activate: 激活回调（参数为 ActivationReason）
            menu_items: 右键菜单项列表（None 使用默认菜单：显示主窗口/退出）
            start_minimized: 启动时是否最小化到托盘（窗口不显示，仅托盘可见）
        """
        from ..platform import get_system

        system = get_system()
        self._system = system
        self._tray_bound = True
        self._start_minimized = start_minimized

        # 解析默认值
        if tooltip is None:
            tooltip = self.title

        if icon is None:
            if self.icon_path:
                icon = self.icon_path
            elif Window._default_icon_data:
                icon = Window._default_icon_data
                icon_width = icon_width or Window._default_icon_size
                icon_height = icon_height or Window._default_icon_size

        if menu_items is None:
            menu_items = [
                TrayMenuItem(text="显示主窗口", callback=self.show_from_tray),
                TrayMenuItem(separator=True),
                TrayMenuItem(text="退出", callback=self.close),
            ]

        if on_double_click is None:
            on_double_click = self.show_from_tray

        # 一次性配置托盘并显示
        system.tray.init(
            tooltip=tooltip,
            icon=icon,
            icon_width=icon_width,
            icon_height=icon_height,
            on_double_click=on_double_click,
            on_activate=on_activate,
            menu_items=menu_items,
        )
        system.tray.show()

        # 若窗口已创建（如 on_ready 中调用 bind_tray），同步对话框宿主
        if self.hwnd:
            system.dialogs.set_owner_window(self.hwnd)

    def hide_to_tray(self):
        """隐藏窗口到系统托盘"""
        if self._platform_window is None:
            return

        # 托盘已由 bind_tray 配置并显示，此处仅隐藏窗口
        self._platform_window.hide()
        self._hidden_to_tray = True

    def show_from_tray(self):
        """从系统托盘恢复窗口"""
        if self._platform_window is None:
            return

        self._platform_window.show()
        self._platform_window.focus()
        self._hidden_to_tray = False

    def is_hidden_to_tray(self) -> bool:
        """检查窗口是否隐藏在托盘中"""
        return self._hidden_to_tray

    # ==================== 系统服务（已迁移至全局单例）====================
    # 托盘通知、自启动、文件对话框、剪贴板等功能请直接使用全局单例：
    #     from tiny_gui.platform import get_system
    #     get_system().tray.show_notification(...)
    #     get_system().dialogs.show_confirm(...)
    #     get_system().autostart.enable(...)
    #     get_system().dialogs.open_file(...)
    #     get_system().clipboard.set_text(...)
