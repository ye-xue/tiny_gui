"""
Fullscreen 全屏组件
将子组件全屏显示在整个显示器上
"""

from typing import Callable, Optional, Tuple

from ...core import Color, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from ..core import BoxConstraints, Component


class Fullscreen(Component):
    """
    全屏组件

    将子组件全屏显示在整个显示器上。
    当激活时，窗口进入全屏模式，子组件填充整个屏幕。

    特性：
    - 子组件填充整个屏幕（无遮罩层）
    - 自动管理窗口全屏状态
    - 支持 ESC 键退出
    - 注册到最高 Z 轴层级，确保覆盖所有内容
    - 支持响应式绑定（active / visible 均可接收 Signal getter）

    用法：
        fs = Fullscreen(child=VideoPlayer())
        window.add_child(fs)
        fs.enter()  # 进入全屏
        fs.exit()   # 退出全屏

        # 响应式用法
        active, set_active = create_signal(False)
        fs = Fullscreen(child=content, active=active)
        set_active(True)  # 自动进入全屏
    """

    def __init__(
        self,
        child: Component = None,
        active=False,
        close_on_esc: bool = True,
        background_color: Optional[Color] = None,
        on_enter: Callable = None,
        on_exit: Callable = None,
        **kwargs,
    ):
        """
        Args:
            child: 子组件
            active: 是否激活全屏（支持 Signal/Computed getter）
            close_on_esc: 是否支持 ESC 键退出全屏
            background_color: 全屏背景色，None 时使用 DesignTokens.colors.bg_overlay
            on_enter: 进入全屏时的回调
            on_exit: 退出全屏时的回调
        """
        # 必须在 super().__init__() 前设置，确保 **kwargs 中的 visible 赋值安全
        self._active = False

        super().__init__(**kwargs)

        self._child = child
        self._close_on_esc = close_on_esc
        self._background_color = (
            background_color if background_color is not None else DesignTokens.colors.bg_page
        )
        self._on_enter = on_enter
        self._on_exit = on_exit

        if child:
            self.add_child(child)

        self.on(EventType.KEY_DOWN, self._handle_key_down)
        self.on(EventType.KEY_DOWN, self._handle_key_down, capture=True)

        # active 参数 — _wrap_property_setter 自动处理响应式绑定
        self.active = active

    def on_mount(self):
        """挂载时注册到 Window 的 OverlayStack。"""
        super().on_mount()
        if (root := self.get_root_window()) is not None:
            root.overlay_stack.push(self, layer_name="fullscreen")

    def on_unmount(self):
        """卸载时从 Window 的 OverlayStack 注销。"""
        if (root := self.get_root_window()) is not None:
            root.overlay_stack.pop(self)
        super().on_unmount()

    @property
    def active(self) -> bool:
        return self._active

    @active.setter
    def active(self, value: bool):
        if self._active == bool(value):
            return
        self._active = bool(value)
        if self._active:
            self._do_enter_fullscreen()
            if self._on_enter:
                self._on_enter()
        else:
            self._do_exit_fullscreen()
            if self._on_exit:
                self._on_exit()
        self.request_layout()

    @property
    def background_color(self) -> Color:
        return self._background_color

    @background_color.setter
    def background_color(self, value: Optional[Color]):
        self._background_color = value if value is not None else DesignTokens.colors.bg_page
        self.request_repaint()

    @property
    def visible(self) -> bool:
        return self._active

    @visible.setter
    def visible(self, value: bool):
        self.active = value

    def enter(self):
        self.active = True

    def exit(self):
        self.active = False

    def toggle(self):
        self.active = not self._active

    def is_active(self) -> bool:
        return self._active

    def _do_enter_fullscreen(self):
        root = self._get_root_window()
        if root and hasattr(root, "enter_fullscreen"):
            root.enter_fullscreen()

    def _do_exit_fullscreen(self):
        root = self._get_root_window()
        if root and hasattr(root, "exit_fullscreen"):
            root.exit_fullscreen()

    def _get_root_window(self):
        current = self
        while current.parent is not None:
            current = current.parent
        if hasattr(current, "enter_fullscreen"):
            return current
        return None

    def _handle_key_down(self, event):
        if not self._close_on_esc or not self._active:
            return
        if hasattr(event, "key") and event.key:
            key_name = event.key.key_name if hasattr(event.key, "key_name") else event.key
            if key_name == "Escape":
                self.exit()
                event.stop_propagation()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._active:
            self.width = 0
            self.height = 0
            return (0, 0)

        self.width = constraints.max_width
        self.height = constraints.max_height

        if self._child and self._child in self._children:
            child_constraints = BoxConstraints.tight(self.width, self.height)
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._active:
            return

        # ✅ self._background_color 已是 Color 实例
        bg_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(bg_rect, fill_color=self._background_color)

        if self._child and self._child in self._children and self._child.visible:
            self._child.render(context)

    def find_component_at(self, x: float, y: float):
        if not self._active:
            return None

        if self._child and self._child in self._children:
            child_x = x - self._child.offset_x
            child_y = y - self._child.offset_y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return self._active
