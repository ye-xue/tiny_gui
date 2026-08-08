"""
UI组件系统（已重构）

注意：此文件已被重构为模块化结构
- 表单组件已移至 form_components.py
- 展示组件已移至 display_components.py

为了保持向后兼容性，本文件现在从新模块中重新导出所有组件
"""

# Window 组件保留在此文件中，因为它与窗口管理紧密相关
from typing import TYPE_CHECKING, Any, Callable, List, Optional

from ..core import Color, EventLoop, FocusManager, OverlayStack, TimerManager, set_current_window
from ..core.logger import logger
from ..core.scheduler import SchedulerBinding
from ..platform import PlatformRenderer, PlatformWindow
from ..platform.system import ActivationReason, TrayMenuItem
from ._window_event_mixin import _WindowEventMixin
from ._window_frame_mixin import _WindowFrameMixin
from ._window_platform_mixin import _WindowPlatformMixin
from .core import Component

if TYPE_CHECKING:
    from ..core.animation import AnimationManager
    from ..core.perf_stats import PerfStats
    from .media_query import MediaQueryData


class Window(_WindowPlatformMixin, _WindowEventMixin, _WindowFrameMixin, Component):
    """
    窗口组件
    """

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
    event_loop: "Optional[Any]"
    timer_manager: "Optional[Any]"

    def __init__(
        self,
        title: str = "Window",
        width: int = 800,
        height: int = 600,
        child: Component = None,
        children: list = None,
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
        self._renderer = renderer if renderer is not None else PlatformRenderer()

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
        # DesignTokens.colors.bg_white 在主题切换时返回新 Color 实例，按 Color 相等性比对失效。
        self._cached_bg_color_source: Optional[Color] = None
        self._cached_bg_color: Optional[Color] = None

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
        self._system = None  # 全局 system 单例的引用（bind_tray 时获取，便于内部同步状态）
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

    @property
    def width(self) -> int:
        return self._width

    @width.setter
    def width(self, value: int):
        if self._width == value:
            return
        self._width = value
        if self._platform_window is not None and not getattr(self, "_skip_window_resize", False):
            self._platform_window.set_size(int(value), int(self._height))

    @property
    def height(self) -> int:
        return self._height

    @height.setter
    def height(self, value: int):
        if self._height == value:
            return
        self._height = value
        if self._platform_window is not None and not getattr(self, "_skip_window_resize", False):
            self._platform_window.set_size(int(self._width), int(value))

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
                self._renderer.set_window_scale_factor(self.hwnd, value)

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
        message_pump, wake_func, drain_func = self._platform_window.create_message_pump()
        self.event_loop.set_platform_message_pump(message_pump, wake_func, drain_func)
        self.event_loop.run()

        # 清理
        self.unmount()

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

    def find_component_at(self, x: int, y: int) -> Optional["Component"]:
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
            return overlay_result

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

    # ==================== 任务栏状态控制 ====================
    # 这些方法是 IWindow 任务栏接口的薄包装，
    # 内部自动传入 self.hwnd，避免调用方重复传递窗口句柄。

    # ==================== 绘制与刷新 ====================
    # ==================== IME 输入法控制 ====================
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
        if hasattr(self, "timer_manager"):
            self.timer_manager.clear_all_timers()

        # ✅ 清理性能统计
        if hasattr(self, "perf_stats"):
            self.perf_stats.reset()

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
        if hasattr(self, "event_loop"):
            self.event_loop.stop()

        # ✅ 重置窗口状态
        self.hwnd = None
        self._platform_window = None

    def _on_destroy(self):
        """销毁事件"""
        # ✅ 打印性能报告（如果启用了性能统计）
        if hasattr(self, "perf_stats"):
            self.perf_stats.print_full_report()

        # ✅ 清理动画管理器
        if hasattr(self, "animation_manager"):
            self.animation_manager.cleanup()

        # ✅ 清理焦点管理器
        self.focus_manager.cleanup()

        # 清理双缓冲资源
        if self._renderer is not None and self.hwnd:
            self._renderer.cleanup(self.hwnd)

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
