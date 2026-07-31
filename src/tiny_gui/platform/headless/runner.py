"""HeadlessRunner

驱动 ``Window`` 完整生命周期（mount + 帧调度 + 事件分发）的测试运行器，
**不**调用 ``Window.run()``（避免创建真实 OS 窗口与进入阻塞消息循环）。

设计要点：
- **镜像 ``Window.run()`` 第 380-419 行**：手动创建 ``HeadlessWindow`` 并赋给
  ``window._platform_window`` / ``window.hwnd``，注册根组件，调用 ``window.mount()``。
- **跳过消息循环**：不调用 ``event_loop.run()``，改为暴露 ``pump_frame()`` 让测试主动驱动一帧。
- **事件分发**：``dispatch_mouse`` / ``dispatch_key`` / ``click`` / ``type_text`` 构造事件并调用
  ``window.handle_event``，绕过平台消息转换层。
- **可作上下文管理器**：``with HeadlessRunner(window) as runner: ...`` 自动 setup/teardown。
"""

from typing import Optional

from ...core.events import (
    DpiChangedEvent,
    DpiChangedInputEvent,
    EventType,
    KeyEvent,
    KeyInputEvent,
    MouseEvent,
    MouseInputEvent,
)
from .renderer import HeadlessRenderer
from .window import HeadlessWindow


class HeadlessRunner:
    """测试运行器：在无 GUI 环境下驱动 ``Window`` 渲染与事件。

    用法::

        win = Window(title="Test", width=400, height=300, child=Text("Hello"))
        runner = HeadlessRunner(win)
        ctx = runner.setup()  # 注入 HeadlessWindow + mount()

        runner.pump_frame()  # 驱动一次 _on_paint（layout + render）
        assert "Hello" in ctx.texts()

        runner.click(50, 30)  # 在 (50, 30) 模拟鼠标点击
        runner.teardown()

    或作为上下文管理器::

        with HeadlessRunner(window) as runner:
            runner.pump_frame()
            ...
    """

    def __init__(
        self,
        window,
        *,
        width: Optional[int] = None,
        height: Optional[int] = None,
        dpi_scale: float = 1.0,
        refresh_rate: int = 60,
        auto_setup: bool = False,
    ):
        self.window = window
        self._configured_width = width
        self._configured_height = height
        self._dpi_scale = dpi_scale
        self._refresh_rate = refresh_rate

        self._headless_window: Optional[HeadlessWindow] = None
        self._headless_renderer: Optional[HeadlessRenderer] = None
        self._original_renderer = None  # 备份原 renderer，便于 teardown 恢复
        self._original_platform_window = None
        self._original_hwnd = None
        self._setup_done = False

        if auto_setup:
            self.setup()

    # ==================== 生命周期 ====================

    def setup(self) -> "HeadlessRenderer":
        """注入 HeadlessWindow + HeadlessRenderer 并 mount 组件树。

        镜像 ``Window.run()`` 第 380-419 行，但跳过消息循环启动。
        """
        if self._setup_done:
            return self._headless_renderer

        win = self.window
        target_w = self._configured_width if self._configured_width is not None else int(win.width)
        target_h = self._configured_height if self._configured_height is not None else int(win.height)

        # 1. 若 renderer 不是 HeadlessRenderer，替换之（绕过 PlatformRenderer/Direct2D）
        if not isinstance(win._renderer, HeadlessRenderer):
            self._original_renderer = win._renderer
            self._headless_renderer = HeadlessRenderer(
                width=target_w, height=target_h, dpi_scale=self._dpi_scale, refresh_rate=self._refresh_rate
            )
            win._renderer = self._headless_renderer
        else:
            self._headless_renderer = win._renderer
            # 同步尺寸
            self._headless_renderer.resize(target_w, target_h)

        # 2. 创建 HeadlessWindow 并注入回调
        headless_window = HeadlessWindow(
            title=win.title,
            width=target_w,
            height=target_h,
            dpi_scale=self._dpi_scale,
            refresh_rate=self._refresh_rate,
        )
        # 注入 resize 回调：HeadlessWindow.set_size → Window._notify_resize
        # 注意 Window._notify_resize 签名 (old_w, old_h, new_w, new_h)
        def _on_resized(new_w: int, new_h: int):
            old_w, old_h = int(win.width), int(win.height)
            # 标记跳过 window resize 反向调用，避免无限递归
            win._skip_window_resize = True
            try:
                win.width = new_w
                win.height = new_h
            finally:
                win._skip_window_resize = False
            # 同步 renderer 尺寸
            self._headless_renderer.resize(new_w, new_h)
            # 通知组件层
            win._notify_resize(old_w, old_h, new_w, new_h)

        headless_window._on_resized = _on_resized

        # 3. 备份原 _platform_window / hwnd 并注入 headless
        self._original_platform_window = win._platform_window
        self._original_hwnd = win.hwnd
        win._platform_window = headless_window
        win.hwnd = headless_window.handle
        self._headless_window = headless_window

        # 3.5 应用配置的尺寸到 Window（如果指定了 width/height 覆盖）
        # HeadlessWindow 已以 target_w/target_h 创建，此处同步 Window 的逻辑尺寸，
        # 使后续 mount() / layout() 使用正确的客户区尺寸。
        # 使用 _skip_window_resize 跳过 setter 内部的 set_size 回调，避免递归：
        # HeadlessWindow 尺寸已是 target_w/target_h，再 set_size 也是 no-op。
        if self._configured_width is not None or self._configured_height is not None:
            win._skip_window_resize = True
            try:
                if self._configured_width is not None:
                    win.width = int(self._configured_width)
                if self._configured_height is not None:
                    win.height = int(self._configured_height)
            finally:
                win._skip_window_resize = False

        # 4. 注册根组件（与 Window.run() 第 413 行一致）
        headless_window.register_root_component(win)

        # 5. 递归注册组件事件处理器（与 Window.run() 第 416 行一致）
        win._register_all_events(headless_window)

        # 6. mount 组件树（触发 before_mount/on_mount，与 Window.run() 第 419 行一致）
        win.mount()

        self._setup_done = True
        return self._headless_renderer

    def teardown(self) -> None:
        """清理：unmount 组件树，恢复原 renderer/platform_window。"""
        if not self._setup_done:
            return

        win = self.window
        # unmount 组件树（触发 on_unmount + 清理响应式订阅）
        try:
            win.unmount()
        except Exception:
            pass

        # 恢复 backup
        if self._original_renderer is not None:
            win._renderer = self._original_renderer
        win._platform_window = self._original_platform_window
        win.hwnd = self._original_hwnd

        self._setup_done = False

    # ==================== 上下文管理器协议 ====================

    def __enter__(self) -> "HeadlessRunner":
        self.setup()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.teardown()
        # 不吞异常
        return None

    # ==================== 帧驱动 ====================

    def pump_frame(self, reset: bool = True):
        """驱动一次 ``Window._on_paint``：TRANSIENT(动画) + PERSISTENT(布局+绘制)。

        Args:
            reset: 是否在绘制前清空共享 context 的记录。默认 True，使每次断言从干净状态开始。
                  传 False 可累积多帧记录（少见，用于断言跨帧行为）。

        Returns:
            共享的 ``HeadlessGraphicsContext``，便于断言渲染输出。
        """
        if not self._setup_done:
            raise RuntimeError("HeadlessRunner.setup() must be called before pump_frame()")
        if reset and self._headless_renderer is not None:
            self._headless_renderer.paint_context.reset()
        self.window._on_paint(self.window.hwnd)
        return self._headless_renderer.paint_context

    # ==================== 事件分发 ====================

    def dispatch_mouse(
        self,
        event_type: EventType,
        x: int,
        y: int,
        button: str = "left",
        click_count: int = 1,
        shift: bool = False,
        ctrl: bool = False,
        wheel_delta: int = 0,
    ) -> None:
        """分发鼠标事件到 ``Window.handle_event``。

        ``(x, y)`` 为窗口客户区逻辑像素坐标。
        """
        if not self._setup_done:
            raise RuntimeError("HeadlessRunner.setup() must be called before dispatch_mouse()")
        mouse_data = MouseEvent(
            x=x,
            y=y,
            button=button,
            click_count=click_count,
            wheel_delta=wheel_delta,
            shift=shift,
            ctrl=ctrl,
        )
        event = MouseInputEvent(event_type, mouse_data, source=self.window.hwnd)
        self.window.handle_event(event)

    def dispatch_key(
        self,
        event_type: EventType,
        key_code: int,
        char: Optional[str] = None,
        ctrl: bool = False,
        shift: bool = False,
        alt: bool = False,
    ) -> None:
        """分发键盘事件到 ``Window.handle_event``。"""
        if not self._setup_done:
            raise RuntimeError("HeadlessRunner.setup() must be called before dispatch_key()")
        key_data = KeyEvent(key_code=key_code, char=char, ctrl=ctrl, shift=shift, alt=alt)
        event = KeyInputEvent(event_type, key_data, source=self.window.hwnd)
        self.window.handle_event(event)

    def dispatch_char(self, char: str) -> None:
        """分发字符输入事件（用于 Input 等文本输入组件）。

        等价于平台层调用 ``Window.handle_char_input(char_code)``——这是 Windows 平台
        ``WM_CHAR`` 消息的标准入口，由聚焦组件的 ``handle_char_input`` 处理。
        """
        if not self._setup_done:
            raise RuntimeError("HeadlessRunner.setup() must be called before dispatch_char()")
        if not char:
            return
        self.window.handle_char_input(ord(char))

    def click(self, x: int, y: int, button: str = "left") -> None:
        """在 ``(x, y)`` 模拟一次完整点击：MOUSE_DOWN → MOUSE_UP。

        ``Window._synthesize_click_event`` 会在 MOUSE_UP 后自动派发 MOUSE_CLICK。
        """
        self.dispatch_mouse(EventType.MOUSE_DOWN, x, y, button=button)
        self.dispatch_mouse(EventType.MOUSE_UP, x, y, button=button)

    def double_click(self, x: int, y: int, button: str = "left") -> None:
        """模拟双击：两次 click（间隔 < CLICK_INTERVAL=0.5s）。"""
        self.click(x, y, button=button)
        self.click(x, y, button=button)

    def move_mouse(self, x: int, y: int) -> None:
        """移动鼠标到 ``(x, y)``，触发 MOUSE_MOVE（及衍生 MOUSE_ENTER/LEAVE）。"""
        self.dispatch_mouse(EventType.MOUSE_MOVE, x, y)

    def type_text(self, text: str) -> None:
        """逐字符输入文本（用于 Input 等文本输入组件）。

        等价于对每个字符调用 ``dispatch_char``。
        """
        for ch in text:
            self.dispatch_char(ch)

    def press_key(self, key_code: int, ctrl: bool = False, shift: bool = False, alt: bool = False) -> None:
        """模拟按键按下与释放。"""
        self.dispatch_key(EventType.KEY_DOWN, key_code, ctrl=ctrl, shift=shift, alt=alt)
        self.dispatch_key(EventType.KEY_UP, key_code, ctrl=ctrl, shift=shift, alt=alt)

    # ==================== 窗口/平台事件 ====================

    def resize(self, new_width: int, new_height: int) -> None:
        """调整窗口尺寸：更新 HeadlessWindow.set_size 触发 _on_resized → Window._notify_resize。"""
        if not self._setup_done:
            raise RuntimeError("HeadlessRunner.setup() must be called before resize()")
        self._headless_window.set_size(int(new_width), int(new_height))
        # 标记需要重新布局，下一帧会重新 layout
        self.window._needs_layout = True

    def set_dpi_scale(self, new_scale: float) -> None:
        """触发 DPI_CHANGED 事件，测试 DPI 切换的重新布局/重测。"""
        if not self._setup_done:
            raise RuntimeError("HeadlessRunner.setup() must be called before set_dpi_scale()")
        old_dpi = int(96 * self._dpi_scale)
        self._dpi_scale = new_scale
        new_dpi = int(96 * new_scale)
        dpi_data = DpiChangedEvent(old_dpi=old_dpi, new_dpi=new_dpi, scale=new_dpi / 96.0)
        event = DpiChangedInputEvent(EventType.DPI_CHANGED, dpi_data, source=self.window.hwnd)
        self.window.handle_event(event)

    # ==================== 访问内部对象 ====================

    @property
    def headless_window(self) -> HeadlessWindow:
        if self._headless_window is None:
            raise RuntimeError("HeadlessRunner.setup() must be called first")
        return self._headless_window

    @property
    def headless_renderer(self) -> HeadlessRenderer:
        if self._headless_renderer is None:
            raise RuntimeError("HeadlessRunner.setup() must be called first")
        return self._headless_renderer

    @property
    def context(self):
        """共享绘制 context（等同 ``headless_renderer.paint_context``）。"""
        return self.headless_renderer.paint_context
