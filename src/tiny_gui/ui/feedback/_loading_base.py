"""Loading 类组件共享基类。

Spinner / SimpleLoading / DotLoading 遵循相同的包装器协议：

- 可选 ``child``：包裹时尺寸跟随 child，加载指示器叠加在遮罩之上
- ``loading`` 遮罩激活时拦截命中测试（阻止事件穿透到被遮罩的 child），光标为等待样式
- 动画经 ``AnimationManager`` 注册/注销（实现 ``Animatable`` 接口）
- 无 child 时按指示器占位尺寸在约束内取尺寸（``_indicator_extent()``）

提取此基类以消除三个组件中逐字重复的包装器协议样板
（loading / overlay_opacity 属性、动画注册、命中拦截、光标与布局）。

子类实现：
- ``on_animation_frame(frame)``：每帧动画推进（旋转 / 呼吸）
- ``render(context)``：绘制指示器
- 可覆盖 ``_indicator_extent()``：无 child 时的指示器占位宽高
"""

from typing import Optional, Tuple

from ...core import Color
from ...core.animation import Animatable
from ...core.events import EventType
from ...platform.window import CursorType
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component


class _LoadingBase(Component, Animatable):
    """Loading 类组件共享基类（包装器协议 + 动画注册 + 布局）。

    要求子类提供具体的 ``on_animation_frame`` / ``render`` 实现。
    """

    # ── 声明式属性（reactive_attr，子类共享）──
    color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    size: Optional[int] = reactive_attr(default=None, invalidates="repaint")

    # loading/overlay_opacity 保留手写 property：setter 含动画副作用 / 值钳制

    def __init__(
        self,
        color: Optional[Color] = None,
        size: Optional[int] = None,
        child: Optional[Component] = None,
        loading: bool = False,
        overlay_opacity: float = 0.5,
        key=None,
    ):
        """
        Args:
            color: 指示器颜色，None 使用主题色
            size: 指示器尺寸，None 使用主题 height_small（渲染时经 effective_size 解析）
            child: 子组件
            loading: 是否处于加载状态
            overlay_opacity: 加载遮罩透明度
        """
        super().__init__(key=key)

        self.color = color  # setter 自动处理 None → 主题 primary
        self.size = size

        self._child = child
        if child:
            child.parent = self

        self.overlay_opacity = overlay_opacity

        self._loading = False
        self._animation_active = False

        self.on([EventType.MOUSE_ENTER, EventType.MOUSE_LEAVE], lambda e: self._handle_cursor(e))

        self.loading = loading

    # ==================== 属性 ====================

    @property
    def effective_color(self) -> Color:
        """最终生效的颜色（None 时回退当前主题 primary，主题切换安全）。"""
        if self.color is not None:
            return self.color
        return theme_manager.current_theme.primary

    @property
    def effective_size(self) -> int:
        """最终生效的加载图标尺寸（用户值优先于主题 height_small）。"""
        if self.size is not None:
            return int(self.size)
        return int(theme_manager.current_theme.height_small)

    @property
    def child(self) -> Optional[Component]:
        return self._child

    @property
    def virtual_children(self):
        if self._child:
            return [self._child]
        return []

    @property
    def loading(self) -> bool:
        return self._loading

    @loading.setter
    def loading(self, value: bool):
        if self._loading != value:
            self._loading = value
            if value and self._child:
                self._start_animation()
            elif not value:
                self._stop_animation()
            self.request_repaint()

    @property
    def overlay_opacity(self) -> float:
        return self._overlay_opacity

    @overlay_opacity.setter
    def overlay_opacity(self, value: float):
        self._overlay_opacity = max(0, min(1.0, value))
        self.request_repaint()

    # ==================== 动画注册（Animatable 接口） ====================

    def on_mount(self):
        """挂载时按需启动动画：包裹 child 时跟随 loading，独立使用时始终动画。"""
        should_animate = self._loading if self._child else True
        if should_animate:
            self._start_animation()

    def on_unmount(self):
        """卸载时自动停止动画并注销（避免帧循环继续推进已卸载组件）。"""
        self._stop_animation()
        super().on_unmount()

    def _start_animation(self):
        if self._animation_active:
            return
        window = self.get_root_window()
        animation_manager = getattr(window, "animation_manager", None)
        if window is not None and animation_manager is not None:
            self._animation_active = True
            animation_manager.register(self)

    def _stop_animation(self):
        if not self._animation_active:
            return
        self._animation_active = False
        window = self.get_root_window()
        animation_manager = getattr(window, "animation_manager", None)
        if window is not None and animation_manager is not None:
            animation_manager.unregister(self)

    def is_animation_active(self) -> bool:
        return self._animation_active and self.visible

    # ==================== 命中测试与光标 ====================

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self._loading and self._child:
            return self  # loading 遮罩拦截：阻止事件穿透到被遮罩的 child

        if self._child:
            child_x = x - self._child.offset_x
            child_y = y - self._child.offset_y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _handle_cursor(self, event):
        if event.type == EventType.MOUSE_LEAVE:
            self.set_cursor(CursorType.ARROW)
        elif self._loading or (not self._child and self._animation_active):
            self.set_cursor(CursorType.WAIT)

    # ==================== 布局 ====================

    def _indicator_extent(self) -> Tuple[float, float]:
        """无 child 时指示器占位的首选宽高（子类可覆盖，如 DotLoading 高度=圆点直径）。"""
        return (float(self.effective_size), float(self.effective_size))

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._child:
            child_w, child_h = self._child.get_preferred_size()
            return (float(child_w), float(child_h))
        return self._indicator_extent()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            size = self._child.layout(constraints)
            self._child.set_bounds_internal(0, 0, size[0], size[1])
            self.width = size[0]
            self.height = size[1]
            self.set_bounds_internal(self.offset_x, self.offset_y, self.width, self.height)
            return size

        pref_w, pref_h = self._indicator_extent()
        final_width = max(constraints.min_width, min(pref_w, constraints.max_width))
        final_height = max(constraints.min_height, min(pref_h, constraints.max_height))
        self.set_bounds_internal(self.offset_x, self.offset_y, final_width, final_height)
        return (final_width, final_height)
