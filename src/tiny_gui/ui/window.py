"""Window 窗口组件

窗口层是 UI 逻辑的入口：作为组件树根组件，管理生命周期、渲染循环、
焦点状态（FocusManager）与浮层宿主职责（OverlayHost：内容与浮层都是
窗口树子组件，``ContentStack`` 只记录浮层顺序/barrier），并持帧调度/动画管理。
其余 UI 组件按职能拆分在 form/、display/、layouts/、navigation/、
feedback/、control_flow/ 等子包中，由 ui/__init__.py 统一导出。
"""

# Window 组件保留在此文件中，因为它与窗口管理紧密相关
import time
from typing import TYPE_CHECKING, Any, Callable, List, Optional, Tuple

from ..core import Color, ContentStack, EventLoop, FocusManager, Rect, TimerManager, set_current_window
from ..core.events import EventType, ImePurpose
from ..core.logger import logger
from ..core.scheduler import SchedulerBinding
from ..platform import (
    BASE_LAYER,
    CursorType,
    IRootHost,
    MonitorInfo,
    TaskbarProgressState,
    WindowState,
    get_system,
)
from ..platform.system import ActivationReason, TrayMenuItem
from ..theme import theme_manager
from .click_synthesizer import ClickSynthesizer
from .core import BoxConstraints, Component
from .event_dispatcher import EventDispatcher
from .overlay_host import OverlayHandle

if TYPE_CHECKING:
    from ..core.animation import AnimationManager
    from ..core.perf_stats import PerfStats
    from ..platform.system import ISystem
    from .media_query import MediaQueryData


def PlatformWindow(*args: Any, **kwargs: Any) -> Any:
    """平台窗口类的惰性入口。

    模块导入不得触发平台后端选择（见 ``platform/__init__.py`` 的惰性解析），
    因此不在模块顶部导入别名，首次构造窗口时才解析。保留模块级名字，
    便于测试通过 monkeypatch 替换。
    """
    from ..platform import PlatformWindow as window_cls

    return window_cls(*args, **kwargs)


def PlatformRenderer(*args: Any, **kwargs: Any) -> Any:
    """平台渲染器工厂的惰性入口（同上）。"""
    from ..platform import PlatformRenderer as renderer_factory

    return renderer_factory(*args, **kwargs)


class Window(Component, IRootHost):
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
    content_stack: "ContentStack"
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
            on_monitor_changed: 显示器变化回调，签名 (monitor_id, reason: str)
                reason ∈ {"window_moved", "display_change"}；
                monitor_id（MonitorInfo.id）可通过 get_system().get_monitor_info(id) 查询详情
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
        # 例外（合法）：super().__init__() 的 kwargs 循环会通过 title/width/height/icon_path
        # setter 写属性，而这些 setter 读取 _platform_window / _width / _height，必须前置初始化。
        self.hwnd = None
        self._platform_window: Optional[Any] = None  # 由 run() 创建，对应 self.hwnd 的每窗口抽象
        self._platform_binding: Optional[tuple] = None  # attach_platform 前的绑定备份（headless 接入）
        self._children = []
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

        # 初始化浮层栈（Z 轴管理器：只记录浮层顺序/barrier）
        # 内容区 = Window._children 组件树；浮层也是树子组件，由本窗口作为宿主
        # 负责挂载、布局、命中与卸载（B 方案 / OverlayHost 语义）。
        self.content_stack = ContentStack(host=self)
        # 浮层派生缓存：按 content_stack.version 失效
        self._content_cache_version: int = -1
        self._overlay_token_set: set = set()

        # ✅ 分层渲染（可选能力）：窗口层只做组件→视觉组归因与视觉组声明；
        # 层的表面生命周期 / 脏状态 / 重绘调度由渲染器（平台层）统一管理。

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

        # ✅ 视口剔除：绘制期间由 _on_paint 写入窗口可见区（逻辑像素），
        # 组件 paint 中据此跳过完全在窗口外的子树（None = 不剔除）
        self._paint_clip_size: Optional[tuple] = None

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

        # ✅ 动画帧循环挂起标志（窗口最小化时暂停；恢复/最大化时重新调度）
        self._animations_paused = False

        # ✅ 布局脏标记（类似Flutter的_markNeedsLayout）
        # True = 需要重新布局，False = 仅重绘（跳过layout计算）
        # 初始为 True，确保首次绘制时执行布局
        self._needs_layout = True

        # ✅ 绘制期间挂起的 repaint/layout 请求标记
        # _painting=True 时触发的 request_repaint/request_layout 会设此标记
        # _on_paint finally 中检查并补一帧 InvalidateRect
        self._painting = False
        self._pending_repaint = False
        self._pending_needs_layout = False

        # ✅ 事件分发与点击合成（P2-4 拆分：独立模块，Window 仅持有实例并保留委托）
        self._dispatcher = EventDispatcher(self)
        self._click_synthesizer = ClickSynthesizer(dispatch=self._dispatch_event, source=lambda: self.hwnd)

        # ✅ 托盘功能（通过 bind_tray() 绑定后启用）
        self._tray_bound = False  # 是否已绑定托盘（绑定后关闭窗口隐藏到托盘）
        self._start_minimized = False  # 启动时是否最小化到托盘（由 bind_tray 设置）
        self._system: Optional["ISystem"] = None  # 全局 system 单例的引用（bind_tray 时获取，便于内部同步状态）
        self._hidden_to_tray = False  # 是否已隐藏到托盘

        # ✅ 标题栏控制
        self._title_bar = title_bar  # 标题栏是否可见

        # ✅ 关闭处理器（返回 False 阻止关闭；由 handle_event 的 WINDOW_CLOSE 分支调用）
        self._close_handler: Optional[Callable[[], bool]] = None

        # ✅ 销毁状态（close() 为唯一销毁入口；_closed/_destroyed 保证幂等）
        self._closed = False
        self._destroyed = False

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
            self._clear_measure_caches()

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

    def enable_perf_stats(self, enabled: bool = True) -> None:
        """启用/禁用帧性能统计（不经过 ``run()`` 的场景使用，如无头基准/嵌入式渲染）。

        Args:
            enabled: True 启用并（首次）创建 ``self.perf_stats``；False 禁用并释放统计实例。

        ``run(enable_perf_stats=True)`` 内部委托本方法。
        """
        self._enable_perf_stats = enabled
        if enabled:
            if getattr(self, "perf_stats", None) is None:
                from ..core.perf_stats import PerfStats

                self.perf_stats = PerfStats()
        else:
            self.perf_stats = None

    def run(self, enable_perf_stats: bool = False):
        """
        运行窗口应用

        Args:
            enable_perf_stats: 是否启用性能统计输出（默认False）。
                仅传入 True 时启用；已在外部通过 ``enable_perf_stats()`` 启用时保持启用。
        """
        # ✅ 每个窗口有自己独立的事件循环和定时器管理器
        # （EventLoop / TimerManager 已在 __init__ 中创建，此处仅启动）

        # ✅ 性能统计：仅在启用时创建统计实例（不主动关闭外部已启用的统计）
        if enable_perf_stats:
            self.enable_perf_stats(True)

        # ✅ 创建平台窗口（构造即建窗，使用逻辑像素大小，平台层负责 DPI 转换）
        platform_window = PlatformWindow(
            self.title,
            int(self.width),  # 逻辑像素
            int(self.height),  # 逻辑像素
            icon_path=self.icon_path,  # 传递图标路径
        )

        # ✅ 公开接入点：绑定平台窗口 + 注册根组件/事件 + 挂载组件树
        self.attach_platform(platform_window)

        # ✅ 注意：不需要在这里调用_ensure_running()
        # register 会在窗口准备好后自动启动动画

        # ✅ 平台窗口附加后的通用配置（默认图标 / 标题栏 / 文件拖放 / 托盘宿主）
        self._finalize_platform_setup()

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
            platform_window.show()

        # ✅ 新架构：设置平台消息泵和唤醒函数，启动本窗口的事件循环
        message_pump, wake_func, drain_func = platform_window.create_message_pump()
        self.event_loop.set_platform_message_pump(message_pump, wake_func, drain_func)
        try:
            self.event_loop.run()
        finally:
            # ✅ 事件循环退出即应用退出：收敛到唯一销毁入口 close()
            if not self._closed:
                self.close()
            # ✅ 进程级渲染资源（Direct2D 共享工厂/全局缓存）在应用退出时释放一次
            if self._renderer is not None:
                self._renderer.shutdown()
            # ✅ 进程级 system 单例（托盘/热键/COM）在应用退出时统一清理
            from ..platform import shutdown_system

            shutdown_system()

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

    # ==================== 子组件管理（组件树是唯一内容权威） ====================
    # B 方案（OverlayHost 语义）：窗口内容与浮层都是 ``_children`` 中的真实组件。
    # 浮层由 ContentStack 记录顺序/barrier，但布局、挂载、卸载、resize 通知与
    # 事件注册全部走组件树；内容区不再镜像到 ContentStack。

    def _content_children(self) -> List[Component]:
        """内容区子组件（组件树中除浮层外的组件，含隐藏组件）"""
        return [c for c in self._children if not self.content_stack.is_overlay(c)]

    def insert_child(self, index: int, child: Component):
        """在内容区指定位置插入子组件（浮层不计入内容索引）"""
        content = self._content_children()
        if index < 0:
            index = max(0, len(content) + index)
        if index >= len(content):
            super().add_child(child)
            return
        raw_index = self._children.index(content[index])
        super().insert_child(raw_index, child)

    def remove_child(self, child: Component):
        """移除子组件（同步移除浮层元数据；卸载由组件树负责）"""
        self.content_stack.release(child)
        super().remove_child(child)

    def remove_child_at(self, index: int) -> Component:
        """按内容区索引移除子组件（浮层不计入内容索引）"""
        content = self._content_children()
        if -len(content) <= index < len(content):
            child = content[index]
            self.content_stack.release(child)
            return super().remove_child_at(self._children.index(child))
        # 越界/无内容时保持基类语义（可能指向浮层，便于显式清理）
        child = self._children[index]
        self.content_stack.release(child)
        return super().remove_child_at(index)

    def replace_child(self, old_child: Component, new_child: Component):
        """替换子组件（浮层元数据随旧组件移除）"""
        self.content_stack.release(old_child)
        super().replace_child(old_child, new_child)

    def clear_children(self):
        """清空所有子组件（同步清空浮层元数据）"""
        for child in list(self._children):
            self.content_stack.release(child)
        super().clear_children()

    def swap_children(self, i: int, j: int):
        """交换两个内容区子组件的位置（浮层不计入内容索引）"""
        content = self._content_children()
        a = content[i]
        b = content[j]
        ia = self._children.index(a)
        ib = self._children.index(b)
        super().swap_children(ia, ib)

    def unmount(self):
        """窗口卸载：组件树统一卸载内容区与浮层（浮层也是树子组件）。"""
        # 根组件可能尚未挂载（测试/嵌入式场景）但子组件已被 push 主动挂载：
        # 仍要闭合这些子组件的生命周期，避免浮层定时器/订阅泄漏。
        if not self._is_mounted:
            for child in list(self._children):
                if getattr(child, "_is_mounted", False) and hasattr(child, "unmount"):
                    child.unmount()
        super().unmount()

    def _paint_overlay_component(self, context, component: Component) -> None:
        """绘制浮层组件（统一处理树内后代浮层的绝对坐标修正）。

        浮层通常是 Window 的直接子组件（offset 即窗口坐标）；Modal 等
        “双注册”浮层可能位于内容子树中，绘制到独立视觉组时必须按绝对坐标
        平移，而不是只应用相对父组件的 offset。
        """
        if component.parent is self or component.parent is None:
            component.paint(context)
            return
        abs_x, abs_y = component.get_absolute_position()
        dx = abs_x - component.offset_x
        dy = abs_y - component.offset_y
        if dx or dy:
            context.save()
            try:
                context.translate(dx, dy)
                component.paint(context)
            finally:
                context.restore()
        else:
            component.paint(context)

    def find_component_at(self, x: float, y: float) -> Optional["Component"]:
        """
        查找包含指定坐标的组件（浮层优先 + barrier 拦截）

        顺序：
        1. 浮层栈顶层 → 底层；barrier 浮层未命中时阻止继续穿透
        2. 内容区子组件逆序（后添加的在上）
        3. 都未命中时返回窗口自身

        浮层与内容区都是组件树中的真实组件，不再有“未注册兜底”路径。
        条目派生缓存按 content_stack.version 失效，避免每次 mousemove 重建。

        Args:
            x: X坐标（相对于窗口）
            y: Y坐标（相对于窗口）

        Returns:
            找到的组件，如果没有则返回None
        """
        if not self.visible or not self.contains_point(x, y):
            return None

        stack = self.content_stack
        for entry in reversed(stack.entries):
            comp = entry.component
            if not comp.visible:
                continue
            if comp.parent is self or comp.parent is None:
                ox, oy = comp.offset_x, comp.offset_y
            else:
                ox, oy = comp.get_absolute_position()
            result = comp.find_component_at(x - ox, y - oy)
            if result is not None:
                return result  # type: ignore[no-any-return]
            if entry.barrier:
                return None

        for child in reversed(self._children):
            if not child.visible or stack.is_overlay(child):
                continue
            result = child.find_component_at(x - child.offset_x, y - child.offset_y)
            if result is not None:
                return result  # type: ignore[no-any-return]

        return self

    # ==================== 浮层宿主 API（B 方案公开入口） ====================

    def _attach_overlay_component(self, component: Component) -> bool:
        """宿主协议：确保浮层组件已作为窗口树组件挂载。

        Returns:
            True = 组件由浮层栈拥有（stack-only，出栈时隐藏、dispose 时卸载）
            False = 组件已由组件树其他位置拥有（如 Dialog 的 Modal），
                    栈只记录层级，不掌管生命周期
        """
        stack = self.content_stack
        if not isinstance(component, Component):
            raise TypeError(f"overlay expects a Component, got {type(component).__name__}")
        if component.parent is self:
            if component in stack.host_added:
                component.visible = True
                component.request_layout()
                return True
            return False

        if component.parent is not None:
            old_parent = component.parent
            # 普通组件被提升为浮层时，从旧父组件摘下（不卸载），改为窗口根子组件；
            # 这样它只由浮层视觉组绘制，不会在内容子树里被二次绘制。
            # 例外：Modal 等由 Dialog 虚拟子组件持有的组件（不在 parent._children
            # 中）保持父链不变，Dialog.render 已有双绘守卫。
            if component in getattr(old_parent, "_children", ()):
                old_parent._children.remove(component)
                component.parent = None
            else:
                # 树内后代浮层（Modal 等双注册组件）：布局/卸载归其父组件
                if not getattr(component, "_is_mounted", False):
                    component.mount()
                return False

        # 栈外浮层：作为窗口子组件挂载，从此参与布局/命中/卸载
        self.add_child(component)
        if not getattr(component, "_is_mounted", False):
            component.mount()
        component.visible = True
        component.request_layout()
        return True

    def _detach_overlay_component(self, component: Component, added: bool) -> None:
        """宿主协议：浮层出栈。栈拥有的组件隐藏保留（可复用），其余不动。"""
        if added and component.parent is self:
            component.visible = False
            component.request_layout()

    def _dispose_overlay_component(self, component: Component, added: bool) -> None:
        """宿主协议：销毁浮层。栈拥有的组件从组件树移除（触发 unmount）。"""
        if added and component.parent is self:
            super().remove_child(component)

    def show_overlay(
        self,
        component: Component,
        *,
        layer: str = "modal",
        barrier: Optional[bool] = None,
        index: Optional[int] = None,
    ) -> "OverlayHandle":
        """显示浮层并返回句柄（推荐的自定义浮层入口）。

        ``close()`` 隐藏并保留实例，``dispose()`` 销毁并从窗口树移除。
        """
        if not isinstance(component, Component):
            raise TypeError(f"show_overlay expects a Component, got {type(component).__name__}")
        self.content_stack.push(
            component,
            layer_name=layer,
            barrier=barrier,
            index=index,
        )
        # 显式 show 语义：树内已存在但隐藏的组件也要可见；栈拥有的组件由
        # attach_overlay 负责显示，这里对两种情况都做一次幂等收尾。
        if not component.visible:
            component.visible = True
            component.request_layout()
        return OverlayHandle(self, component)

    def hide_overlay(self, component: Component) -> None:
        """隐藏浮层（出栈但不销毁，实例可再次 show）。"""
        self.content_stack.pop(component)

    def dispose_overlay(self, component: Component) -> None:
        """销毁浮层（出栈并从组件树移除，触发 unmount）。"""
        self.content_stack.dispose(component)

    @property
    def overlays(self) -> tuple:
        """当前浮层组件（按层级从底到顶，只读快照）"""
        return tuple(entry.component for entry in self.content_stack.entries)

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

        # 转换为逻辑尺寸（系统 DPI × 自定义缩放；与 _on_paint 的换算口径一致）
        dpi_scale = self._platform_window.get_dpi_scale()
        total_scale = dpi_scale * getattr(self, "_scale_factor", 1.0)
        logical_width = int(physical_width / total_scale)
        logical_height = int(physical_height / total_scale)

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

    # ==================== 分层渲染（可选能力；层机制由渲染器统一管理） ====================
    def _renderer_supports_layers(self) -> bool:
        """渲染器是否支持分层合成（可选能力，默认 False）"""
        return bool(getattr(self.renderer, "supports_layers", False))

    def _refresh_content_caches(self) -> None:
        """按 content_stack.version 刷新浮层派生缓存

        ``_overlay_token_set``：当前浮层组件集合（视觉组归因用）。
        """
        version = self.content_stack.version
        if version == self._content_cache_version:
            return
        self._content_cache_version = version
        tokens = set()
        for entry in self.content_stack.entries:
            tokens.add(entry.component)
        self._overlay_token_set = tokens

    def _layer_dirty_reports(self, component: Component) -> List[tuple]:
        """归因组件所属视觉组并给出保守脏区提示

        归因规则（最内层浮层祖先 + 嵌套浮层保守全标）：
        - 组件归属距其最近的浮层祖先（浮层组件自身是其子树的视觉组）；
          没有任何浮层祖先 → BASE_LAYER（内容区统一绘制）
        - 祖先链上存在多个浮层条目时（嵌套浮层极端场景）保守全部标脏

        脏区 = 组件在所属层表面内的绘制范围（组件到浮层根的 offset 链 +
        ``paint_bounds()``，逻辑像素）。**仅为提示**：合并、裁剪、部分更新
        （表面 updateRect）与整组退化判定全部由渲染器统一处理。以下情况
        无法可靠计算，提示为 None（整组）：
        - 路径上存在绘制期变换（``_allows_subtree_culling=False``，如 Transform）
        - 绘制范围为空（尚未布局等）
        - 命中多个浮层视觉组（外层组的位置基准不同于内层）

        契约：提示范围必须是**保守**的——重绘方（发起请求的组件或其应重绘
        的祖先）的绘制必须覆盖本次变化影响的全部区域。手动重定位子组件后
        仅重绘自身（不含容器）的场景，应改由覆盖新旧区域的容器发起重绘
        （ListView 滚动即如此，重绘视口容器）；无法保证时由容器层回退整组。
        """
        self._refresh_content_caches()
        overlay_tokens: List[Any] = []
        rect: Optional[Rect] = None
        reliable = True
        origin_x = 0.0
        origin_y = 0.0
        first_token: Optional[Component] = None
        node: Optional[Component] = component
        while node is not None and node is not self:
            if not getattr(node, "_allows_subtree_culling", True):
                reliable = False
            if first_token is None:
                # 层绘制链：token.paint 平移 token.offset，其后逐级累加子组件 offset
                origin_x += node.offset_x
                origin_y += node.offset_y
            if node in self._overlay_token_set:
                if node not in overlay_tokens:
                    overlay_tokens.append(node)
                if first_token is None:
                    first_token = node
                    # 层绘制起点按窗口绝对坐标：直接子组件 offset 即窗口坐标；
                    # 树内后代浮层（Dialog→Modal）需把累计相对偏移换成绝对坐标。
                    if node.parent is not self and node.parent is not None:
                        abs_x, abs_y = node.get_absolute_position()
                        origin_x = abs_x + (origin_x - node.offset_x)
                        origin_y = abs_y + (origin_y - node.offset_y)
            node = node.parent
        if reliable:
            try:
                bx, by, bw, bh = component.paint_bounds()
            except Exception:
                bw = bh = 0.0
            if bw > 0 and bh > 0:
                rect = Rect(origin_x + bx, origin_y + by, bw, bh)
        if overlay_tokens:
            # 多组命中：脏区只对最内层可靠，其余回退整组
            return [(overlay_tokens[0], rect)] + [(token, None) for token in overlay_tokens[1:]]
        return [(BASE_LAYER, rect)]

    def request_repaint_from(self, component: Component) -> None:
        """组件级重绘请求入口（Component.request_repaint 的统一落点）

        分层渲染器启用时，先把脏标记归因到组件所属视觉组并上报渲染器，
        再触发窗口异步重绘；单层渲染器仅做后者（与原行为完全一致）。

        绘制周期内调用（_painting=True）时挂起到 _pending_repaint，
        避免重复 invalidate 导致紧循环（WM_PAINT 不断产生）；
        脏标记已上报渲染器，由 finally 补帧机制接力绘制。
        """
        if self._renderer_supports_layers():
            renderer = self.renderer
            hwnd = self.hwnd
            for token, rect in self._layer_dirty_reports(component):
                renderer.mark_layer_dirty(hwnd, token, rect)
        if self._painting:
            self._pending_repaint = True
            return
        # 仅请求重绘，不设置 _needs_layout，避免不必要的布局计算
        self.invalidate()

    def request_layout_from(self, component: Component) -> None:
        """组件级重布局请求入口（Component.request_layout 的统一落点）

        语义与 request_repaint_from 相同，额外标记整窗布局脏（_needs_layout），
        布局帧由帧首全量重绘所有视觉组承载（布局可能移动任意组的内容），
        因此脏区提示为整组（None）。
        """
        if self._renderer_supports_layers():
            renderer = self.renderer
            hwnd = self.hwnd
            for token, _rect in self._layer_dirty_reports(component):
                renderer.mark_layer_dirty(hwnd, token, None)
        if self._painting:
            self._pending_repaint = True
            self._pending_needs_layout = True
            return
        self._needs_layout = True
        self.invalidate()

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

    def _dispatch_event(self, event, target, bubble: bool = True):
        """统一的事件分发入口（委托 EventDispatcher，保留兼容签名）

        完整三阶段事件流：捕获（Window→目标）→ 目标 → 冒泡（目标→Window）。
        `bubble=False` 用于合成的 MOUSE_ENTER/LEAVE（DOM 语义不冒泡）。
        """
        self._dispatcher.dispatch(event, target, bubble)

    def handle_event(self, event):
        """
        重写事件处理方法，实现 Web 标准的三阶段事件流

        事件流三个阶段：
        1. 捕获阶段（Capturing）：从 Window 向下传播到目标父组件
        2. 目标阶段（Target）：触发目标组件的事件
        3. 冒泡阶段（Bubbling）：从目标向上传播回 Window

        注：Window 是三阶段传播的边界节点，其自身 ``on()`` 回调不被派发
        （窗口级事件使用构造回调，如 ``on_resize`` / ``on_window_focus``）。

        性能统计：计时包裹全部分支（含提前返回路径），启用 perf_stats 时记录；
        实际分派逻辑见 ``_route_event``。

        Args:
            event: 事件对象
        """
        perf_stats = getattr(self, "perf_stats", None)
        event_start = time.perf_counter() if perf_stats is not None else 0.0
        try:
            self._route_event(event)
        finally:
            if perf_stats is not None:
                perf_stats.record_event(str(event.type), (time.perf_counter() - event_start) * 1000)

    def _route_event(self, event):
        """事件路由主体（由 ``handle_event`` 调用，耗时统计由外层负责）"""
        from ..core.events import MouseInputEvent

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
                    self._dispatcher.handle_pointer_motion(event, hover_target)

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
                        self._click_synthesizer.record_down(mouse_data.button, target)

                    self._dispatch_event(event, target)

                    if event.type == EventType.MOUSE_UP and mouse_data.is_left_button:
                        self._synthesize_click_event(mouse_data, target)

                    return

                # ✅ 按下发生在空白区域/窗口自身：清除该按键的按下目标，
                # 避免残留记录导致后续在组件上释放时误判为 CLICK
                if event.type == EventType.MOUSE_DOWN:
                    self._click_synthesizer.clear_down(mouse_data.button)
                    # 点击空白区域清除组件焦点（与 Web / Element Plus 行为一致）
                    self.focus_manager.clear_focus()

        # 处理窗口级别的事件
        if event.type == EventType.WINDOW_CLOSE:
            # ✅ 托盘模式：隐藏到托盘而不是关闭
            if self._tray_bound:
                self.hide_to_tray()
                event.stop_propagation()
                return
            # ✅ 关闭处理器：返回 False 阻止关闭（真实 WM_CLOSE 与 headless 同步路径一致）
            if self._close_handler is not None and not self._close_handler():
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

        elif event.type == EventType.WINDOW_MINIMIZE:
            # 最小化：挂起帧循环（不可见窗口不再持续渲染）
            self._suspend_frame_loop()
            event.stop_propagation()
            return

        elif event.type in (EventType.WINDOW_MAXIMIZE, EventType.WINDOW_RESTORE):
            # 恢复/最大化：标记重布局 + 重绘，并恢复帧循环（有活跃动画时重新调度）
            self._needs_layout = True
            self.request_repaint()
            self._resume_frame_loop()
            event.stop_propagation()
            return

        elif event.type == EventType.WINDOW_RESIZE:
            # 尺寸变化：标记重布局 + 请求重绘。
            # 逻辑尺寸更新与 on_resize 通知由 _on_paint 的尺寸检测统一负责
            # （避免同一尺寸变化被事件与绘制两条路径重复通知）。
            self._needs_layout = True
            self.request_repaint()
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
                # 回调签名：(monitor_id, reason: str)；monitor_id 为 MonitorInfo.id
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

        elif event.type in (EventType.KEY_DOWN, EventType.KEY_UP):
            self._dispatch_key_event(event)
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

    def _dispatch_key_event(self, event):
        """键盘事件统一派发（KEY_DOWN / KEY_UP 共用）

        聚焦组件优先；无聚焦组件时按树遍历（深度优先，命中即停）。
        """
        focused = self.focus_manager.get_focused()
        if focused:
            event.target = focused
            self._dispatch_event(event, focused)
        else:
            self._dispatcher.dispatch_key_to_tree(event)

    def handle_keyboard_event(self, event):
        """
        处理键盘事件（KEY_DOWN / KEY_UP 直呼入口，与 ``handle_event`` 键盘分支同一实现）

        Args:
            event: 键盘事件对象

        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        self._dispatch_key_event(event)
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

    def _synthesize_click_event(self, mouse_data, target):
        """合成点击事件（委托 ClickSynthesizer；详见模块 docstring）"""
        self._click_synthesizer.synthesize(mouse_data, target)

    def handle_mouse_tracking(self, event, current_component):
        """处理鼠标移入/移出追踪（委托 EventDispatcher，保留兼容入口）"""
        self._dispatcher.handle_pointer_motion(event, current_component)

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
        from ..core.events import MouseEvent, MouseInputEvent

        if not self._dispatcher.tracking_initialized:
            return
        last_component = self._dispatcher.take_last_component()
        if last_component is None:
            return
        for comp in reversed(self._dispatcher.ancestor_path(last_component)):
            evt = MouseInputEvent(EventType.MOUSE_LEAVE, MouseEvent(x=-1, y=-1), source=None)
            evt.target = comp
            self._dispatch_event(evt, comp, bubble=False)

    # ==================== IRootHost 窄接口（平台层调用，不暴露私有状态） ====================

    def on_paint_requested(self, hwnd):
        """平台请求立即绘制（WM_PAINT 等同步路径）"""
        self._on_paint(hwnd)

    def on_animation_timer(self) -> None:
        """动画帧定时器到达（模拟 VSync）：重置帧调度标志并请求重绘"""
        self._frame_scheduled = False
        if self._platform_window is not None:
            self._platform_window.invalidate_rect()

    def on_timer(self, timer_id: int) -> None:
        """通用定时器到达：转发给组件树"""
        self._on_timer(timer_id)

    def on_pointer_leave(self) -> None:
        """鼠标离开窗口客户区（WM_MOUSELEAVE）：投递到事件循环"""
        self.event_loop.post_event(self.handle_mouse_leave)

    def on_capture_lost(self) -> None:
        """鼠标捕获被系统夺走（WM_CAPTURECHANGED）：投递到事件循环"""
        self.event_loop.post_event(self.handle_capture_lost)

    # ==================== 平台绑定（headless / 嵌入式宿主公开接入点） ====================

    def attach_platform(self, platform_window, renderer=None):
        """附加平台窗口：注册根组件、注册事件、挂载组件树

        供 headless 测试与嵌入式宿主使用的公开接入点，避免私有属性注入。
        ``run()`` 内部也通过此方法绑定平台窗口。

        注意：attach 本身只做绑定与挂载；默认图标 / 标题栏 / 文件拖放等
        「附加后配置」由 ``_finalize_platform_setup()`` 统一应用（``run()``
        自动调用，嵌入式宿主如需同等行为请自行调用一次）。

        Args:
            platform_window: IWindow 实现实例
            renderer: 可选渲染器；None 表示保留当前渲染器

        Returns:
            之前的 (platform_window, hwnd, renderer) 绑定，``detach_platform`` 会恢复它
        """
        previous = (self._platform_window, self.hwnd, self._renderer)
        self._platform_window = platform_window
        self.hwnd = platform_window.handle
        if renderer is not None:
            self._renderer = renderer
        platform_window.register_root_component(self)
        self._register_all_events(platform_window)
        self.mount()
        self._platform_binding = previous
        return previous

    def detach_platform(self):
        """卸载组件树并恢复 ``attach_platform`` 之前的平台绑定"""
        self.unmount()
        previous = self._platform_binding
        self._platform_binding = None
        if previous is not None:
            self._platform_window, self.hwnd, self._renderer = previous
        else:
            self._platform_window = None
            self.hwnd = None

    def _finalize_platform_setup(self):
        """附加平台窗口后的通用配置（``run()`` 自动调用；嵌入式宿主可复用）

        - 默认图标（未指定 ``icon_path`` 时使用内置图标）
        - 标题栏可见性（构造 ``title_bar=False`` 时隐藏系统标题栏）
        - 文件拖放自动启用（构造时已提供 ``on_drop_files`` 回调；运行期后赋值
          请显式调用 ``enable_file_drop()``）
        - 托盘模式对话框宿主窗口同步
        """
        platform_window = self._platform_window
        if platform_window is None:
            return

        # 默认图标（类级缓存，进程内只生成一次）
        if not self.icon_path:
            if Window._default_icon_data is None:
                Window._default_icon_data = Window._generate_default_icon(Window._default_icon_size)
            platform_window.set_icon(
                Window._default_icon_data, Window._default_icon_size, Window._default_icon_size
            )

        # 标题栏控制：如果构造时指定 title_bar=False，隐藏标题栏
        if not self._title_bar:
            platform_window.set_title_bar_visible(False)

        # 文件拖放：构造时提供回调则自动启用（平台层 DragAcceptFiles）
        if self.on_drop_files is not None:
            platform_window.enable_file_drop(True)

        # 托盘模式：若已 bind_tray，同步对话框宿主窗口（tray 本身已在 bind_tray 中配置并 show）
        if self._tray_bound and self._system and self.hwnd:
            self._system.dialogs.set_owner_window(self.hwnd)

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

    def _clear_measure_caches(self):
        """递归清理组件文本测量缓存（DPI/主题/缩放变化时由 _force_remeasure 触发）"""

        def clear(comp):
            if hasattr(comp, "_measured_size"):
                comp._measured_size = None
            if hasattr(comp, "_layout_cache_key"):
                comp._layout_cache_key = None
            if hasattr(comp, "_lines"):
                comp._lines = []
            if hasattr(comp, "_line_prefix_sums"):
                comp._line_prefix_sums = [0]
            if hasattr(comp, "_line_heights"):
                comp._line_heights = []
            if hasattr(comp, "_selection_rects"):
                comp._selection_rects = None
            if hasattr(comp, "_text_size"):
                comp._text_size = None
            if hasattr(comp, "_text_metrics"):
                comp._text_metrics = None
            for child in getattr(comp, "all_children", []):
                clear(child)

        clear(self)

    # ==================== 帧循环挂起/恢复（最小化暂停渲染） ====================

    def _suspend_frame_loop(self):
        """挂起帧循环（最小化时调用）：停止动画帧定时器，不再调度新帧

        动画状态保留在 AnimationManager 中；恢复（``_resume_frame_loop``）时
        若仍有活跃动画，帧循环重新调度。
        """
        self._animations_paused = True
        self._frame_scheduled = False
        if self._platform_window is not None:
            self._platform_window.stop_animation_timer()

    def _resume_frame_loop(self):
        """恢复帧循环（最小化恢复/最大化时调用）：有活跃动画且无在途帧时重新调度"""
        was_paused = self._animations_paused
        self._animations_paused = False
        if not was_paused:
            return
        if (
            self._platform_window is not None
            and self.animation_manager.has_active_animations()
            and not self._frame_scheduled
        ):
            self._frame_scheduled = True
            self._platform_window.schedule_repaint()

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

            # ✅ DPI/主题/缩放变化：清理文本测量缓存（下一帧布局基于新尺寸重测）
            if self._force_remeasure:
                self._force_remeasure = False
                self._clear_measure_caches()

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
            if self._renderer_supports_layers():
                # ✅ 分层渲染：仅重绘脏层，干净层保留表面内容由合成器复用
                render_count = self._paint_layers(hwnd, enable_perf, timings, render_times)
            else:
                # 单层渲染：整窗绘制到单一渲染目标（原行为）
                render_count = self._paint_single_layer(hwnd, enable_perf, timings, render_times)

            if has_active_animations and not self._animations_paused:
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
            self._paint_clip_size = None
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

    def _content_components(self) -> List[Component]:
        """内容区组件列表（组件树中除浮层外的可见子组件）

        内容区统一绘制到 BASE_LAYER；浮层即使也是 Window 子组件，也由
        ``_overlay_components`` 单独成组绘制，不在此重复。
        """
        return [
            child
            for child in self._children
            if child.visible and not self.content_stack.is_overlay(child)
        ]

    def _overlay_components(self) -> List[Component]:
        """浮层组件列表（按栈序；含不可见条目——隐藏条目保留视觉组表面复用）"""
        return [entry.component for entry in self.content_stack.entries]

    def _paint_single_layer(self, hwnd, enable_perf: bool, timings, render_times) -> int:
        """单层渲染路径（原 _on_paint 绘制主体，行为保持不变）

        所有内容（内容区子树 + 浮层）绘制到单一渲染目标，整窗重绘。
        返回绘制的一级组件数量（perf 统计用）。
        """
        render_count = 0
        if enable_perf:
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
            # 视口剔除：声明窗口可见区（逻辑像素），paint 中跳过完全在区外的组件
            self._paint_clip_size = (self.width, self.height)
            # 渲染顺序 = 内容区（树序）+ 浮层（栈序，从底到顶）
            render_list = [(child, False) for child in self._content_components()]
            render_list += [(child, True) for child in self._overlay_components()]

            for child, is_overlay in render_list:
                if child.visible:
                    if enable_perf:
                        comp_type = type(child).__name__
                        comp_start = time.perf_counter()
                    if is_overlay:
                        self._paint_overlay_component(context, child)
                    else:
                        child.paint(context)
                    if enable_perf:
                        comp_time = (time.perf_counter() - comp_start) * 1000
                        if comp_type not in render_times:
                            render_times[comp_type] = {"count": 0, "total": 0.0}
                        render_times[comp_type]["count"] += 1
                        render_times[comp_type]["total"] += comp_time

                    render_count += 1

            if enable_perf:
                timings["render_components"] = (time.perf_counter() - t0) * 1000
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
        return render_count

    def _paint_layers(self, hwnd, enable_perf: bool, timings, render_times) -> int:
        """分层渲染路径（renderer.supports_layers=True 时启用）

        窗口层职责：布局（整窗语义）、视觉组列表声明（自底向上）、逐组绘制
        循环、清屏色选择。视觉组的表面生命周期 / 脏状态 / 重绘调度全部由
        渲染器（平台层）内部管理——本方法只按渲染器的 should_paint 判定
        跳过干净组。返回实际绘制的组件数量（perf 统计用）。
        """
        renderer = self.renderer

        # ✅ 布局与单层路径同语义：request_layout() 设置 _needs_layout
        layout_ran = False
        if self._needs_layout:
            if enable_perf:
                t0 = time.perf_counter()
            window_constraints = BoxConstraints.tight(self.width, self.height)
            self.layout(window_constraints)
            self._needs_layout = False
            if enable_perf:
                timings["layout"] = (time.perf_counter() - t0) * 1000

            # 布局后强制遍历整棵树，确保深层子组件的绝对坐标同步更新。
            # 计时口径与单层路径一致：遍历不计入 layout stage（否则
            # 全量绝对坐标遍历会污染布局统计，树越大偏差越大）。
            self.update_absolute_position(force=True)
            layout_ran = True
        elif enable_perf:
            timings["layout"] = 0.0

        # 布局可能移动任意视觉组的内容 → 全量重绘（由渲染器统一标记）
        if layout_ran:
            renderer.mark_all_layers_dirty(hwnd)

        overlay_list = self._overlay_components()
        base_children = self._content_components()

        # 声明本帧视觉组（自底向上）：base 在底 + 浮层条目栈序；
        # 渲染器内部 diff 组集合/顺序并快照脏状态
        renderer.begin_layered_frame(hwnd, [BASE_LAYER] + list(overlay_list))

        # 视口剔除：声明窗口可见区（逻辑像素），paint 中跳过完全在区外的组件
        self._paint_clip_size = (self.width, self.height)
        bg_color = self._get_bg_color()
        painted = 0
        if enable_perf:
            t0 = time.perf_counter()
            timings["begin_paint"] = 0.0
            timings["clear_background"] = 0.0

        # base 组：窗口背景色；不可见浮层保留其视觉组但跳过绘制（表面复用）
        painted += self._paint_one_layer(
            hwnd, BASE_LAYER, base_children, bg_color, enable_perf, render_times
        )
        for comp in overlay_list:
            # 不可见浮层默认跳过（表面保留复用）；但渲染器判定该组仍有待重绘时
            # 必须绘制一次——淡出完成帧的 listener 标脏时 visible 已转为 False，
            # 该帧正是清空表面的收尾帧，跳过会在合成结果中残留半透明的"幽灵"。
            if not comp.visible and not renderer.should_paint_layer(hwnd, comp):
                continue
            # 浮层表面：透明底（alpha 合成依赖预乘透明，渲染器负责格式匹配）
            painted += self._paint_one_layer(
                hwnd, comp, [comp], Color(0, 0, 0, 0), enable_perf, render_times, overlay=True
            )

        if enable_perf:
            timings["render_components"] = (time.perf_counter() - t0) * 1000
            timings["render_count"] = painted
            t0 = time.perf_counter()
        try:
            renderer.end_layered_frame(hwnd)
        finally:
            if enable_perf:
                timings["end_paint"] = (time.perf_counter() - t0) * 1000
        return painted

    def _paint_one_layer(
        self, hwnd, layer_token, children, clear_color, enable_perf, render_times, overlay: bool = False
    ) -> int:
        """绘制单个视觉组（渲染器判定为干净时跳过）。

        异常隔离在本组内：单组失败不影响其他组；end_paint_layer 兜底回收。
        返回该组绘制的组件数量。
        """
        renderer = self.renderer
        if not renderer.should_paint_layer(hwnd, layer_token):
            return 0

        painted = 0
        context = None
        try:
            context = renderer.begin_paint_layer(hwnd, layer_token)
            context.clear(clear_color)
            for child in children:
                if enable_perf:
                    comp_type = type(child).__name__
                    comp_start = time.perf_counter()
                if overlay:
                    self._paint_overlay_component(context, child)
                else:
                    child.paint(context)
                if enable_perf:
                    comp_time = (time.perf_counter() - comp_start) * 1000
                    if comp_type not in render_times:
                        render_times[comp_type] = {"count": 0, "total": 0.0}
                    render_times[comp_type]["count"] += 1
                    render_times[comp_type]["total"] += comp_time
                painted += 1
        except Exception as e:
            logger.error("Render exception (layer %s): %s", layer_token, e, exc_info=True)
            if context is not None:
                try:
                    context.clear(clear_color)
                except Exception:
                    logger.error("[Window] 渲染异常后恢复层背景失败", exc_info=True)
        finally:
            if context is not None:
                try:
                    renderer.end_paint_layer(hwnd, layer_token, context)
                except Exception as e:
                    logger.error(
                        "[Window] end_paint_layer failed (layer %s): %s", layer_token, e, exc_info=True
                    )
        return painted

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

        for child in self._children:
            if child.visible:
                notify_components(child)

    def close(self):
        """
        关闭窗口并清理所有相关资源（幂等，唯一销毁入口）

        此方法会执行以下操作：
        1. 触发组件卸载生命周期
        2. 清理动画、焦点、定时器、浮层等管理器
        3. 释放窗口级渲染资源（``renderer.cleanup(hwnd)``）
        4. 销毁窗口句柄并退出事件循环

        进程级资源（Direct2D 共享工厂、全局 system 单例）不在此处释放，
        由 ``run()`` 退出路径统一负责（单窗口应用只释放一次）。
        重复调用是安全的 no-op。
        """
        if self._closed:
            return
        self._closed = True

        platform_window = self._platform_window

        # ✅ 隐藏托盘图标（单例生命周期由 platform 模块管理，不在此销毁）
        if self._tray_bound and self._system:
            self._system.tray.hide()
            self._tray_bound = False
            self._system = None

        # ✅ 释放窗口级运行时资源（组件树 / 动画 / 焦点 / 渲染器窗口资源，幂等）
        self._teardown_window_runtime()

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

        # 清理窗口浮层栈
        if hasattr(self, "content_stack"):
            self.content_stack.clear()

        # ✅ 销毁窗口
        if platform_window is not None:
            try:
                platform_window.destroy()
            except Exception as e:
                logger.error("[WINDOW CLOSE] Error destroying window: %s", e)

            # ✅ 发送退出消息（必须在销毁窗口后，确保消息泵能收到）
            try:
                platform_window.post_quit_message(0)
            except Exception as e:
                logger.error("[WINDOW CLOSE] Error posting quit message: %s", e)

        # ✅ 停止事件循环（在发送WM_QUIT之后）
        event_loop = getattr(self, "event_loop", None)
        if event_loop is not None:
            event_loop.stop()

        # ✅ 重置窗口状态
        self.hwnd = None
        self._platform_window = None
        self._platform_binding = None

    def _teardown_window_runtime(self):
        """释放窗口级运行时资源（``close()`` 与平台销毁路径共用，幂等）

        - 卸载组件树与浮层（订阅 / 生命周期钩子）
        - 清理动画管理器 / 焦点管理器
        - 释放窗口级渲染资源（``renderer.cleanup(hwnd)``，内部 pop，重复调用为 no-op）
        """
        self.unmount()
        if hasattr(self, "animation_manager"):
            self.animation_manager.cleanup()
        self.focus_manager.cleanup()
        if self._renderer is not None and self.hwnd:
            self._renderer.cleanup(self.hwnd)

    def _on_destroy(self):
        """平台销毁事件处理（幂等）

        唯一销毁入口是 ``close()``。本方法由 WINDOW_DESTROY 事件触发，可能在
        ``close()`` 之后异步到达，因此必须幂等，且不重复释放进程级资源
        （Direct2D 工厂 / 全局 system 单例由 ``run()`` 退出路径负责）。
        """
        if self._destroyed:
            return
        self._destroyed = True

        # ✅ 打印性能报告（如果启用了性能统计）
        perf_stats = getattr(self, "perf_stats", None)
        if perf_stats is not None:
            perf_stats.print_full_report()

        # ✅ 释放窗口级运行时资源（幂等；close() 已释放时为空操作）
        self._teardown_window_runtime()

        # ✅ 非 close() 路径（平台直接销毁）：通知事件循环退出
        if not self._closed and self._platform_window is not None:
            try:
                self._platform_window.post_quit_message(0)
            except Exception as e:
                logger.error("[WINDOW DESTROY] Error posting quit message: %s", e)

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

        Returns:
            绑定成功返回 True；当前后端不支持托盘
            （``BackendCapabilities.tray`` 为 False）时返回 False（no-op + 日志）
        """
        from ..platform import get_capabilities, get_system

        if not get_capabilities().tray:
            logger.warning("bind_tray: system tray is not supported by the current backend, binding ignored")
            return False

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

        return True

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
