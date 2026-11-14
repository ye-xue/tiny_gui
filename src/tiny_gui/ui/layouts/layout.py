"""Layout 页面骨架（Ant Design ``Layout``）。

- ``Layout``：自动检测 Sider 决定水平布局，否则垂直堆叠；Header/Footer 固定高度，
  Content 与嵌套 Layout 填满剩余空间
- ``Header`` / ``Footer`` / ``Content`` / ``Sider``：带默认高度/宽度/内边距的槽位组件
- ``Sider`` 支持可折叠：``collapsible`` / ``collapsed`` / ``default_collapsed`` /
  ``collapsed_width`` / ``breakpoint`` / ``on_collapse`` / 自定义 ``trigger``；
  折叠宽度通过 AnimationController 驱动，逐帧请求布局。
"""

from typing import Callable, List, Optional, Tuple

from ...core import Color, Rect
from ...core.animation import AnimationController, CurvedAnimation, EaseOutCurve
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..media_query import MediaQuery

__all__ = ["Layout", "Header", "Footer", "Content", "Sider"]

_BREAKPOINTS = ("xs", "sm", "md", "lg", "xl", "xxl")


class _SlotBase(Component):
    """单子组件槽位基类（布局由子类声明固定尺寸/伸缩性）。"""

    layout_fixed_height: Optional[float] = None
    layout_fixed_width: Optional[float] = None

    def __init__(
        self,
        child: Optional[Component] = None,
        *,
        padding: int = 0,
        color: Optional[Color] = None,
        key=None,
    ):
        super().__init__(key=key)
        self._child: Optional[Component] = None
        self.padding = int(padding)
        self.color = color
        if child is not None:
            self.set_child(child)

    @property
    def child(self) -> Optional[Component]:
        return self._child

    def set_child(self, child: Optional[Component]):
        if self._child is child:
            return
        old = self._child
        if old is not None:
            self.remove_child(old)
        self._child = child
        if child is not None:
            self.add_child(child)
        self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        child_w = child_h = 0.0
        if self._child is not None:
            child_w, child_h = self._child.get_preferred_size()
        width = child_w + self.padding * 2
        height = child_h + self.padding * 2
        if self.layout_fixed_width is not None:
            width = self.layout_fixed_width
        if self.layout_fixed_height is not None:
            height = self.layout_fixed_height
        return (width, height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        width = constraints.max_width if constraints.max_width != float("inf") else pref_w
        height = constraints.max_height if constraints.max_height != float("inf") else pref_h
        if self.layout_fixed_width is not None:
            width = self.layout_fixed_width
        if self.layout_fixed_height is not None:
            height = self.layout_fixed_height
        self.width, self.height = constraints.constrain(width, height)
        if self._child is not None:
            inner = BoxConstraints(
                min_width=max(0.0, self.width - self.padding * 2),
                max_width=max(0.0, self.width - self.padding * 2),
                min_height=max(0.0, self.height - self.padding * 2),
                max_height=max(0.0, self.height - self.padding * 2),
            )
            child_w, child_h = self._child.layout(inner)
            self._child.set_bounds_internal(self.padding, self.padding, child_w, child_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self.color is not None:
            context.draw_rectangle(Rect(0, 0, self.width, self.height), fill_color=self.color)
        if self._child is not None and self._child.visible:
            self._child.paint(context)


class Header(_SlotBase):
    """页头（默认高度 64，内边距 24）。"""

    def __init__(self, child: Optional[Component] = None, *, height: float = 64, padding: int = 24, color=None, key=None):
        super().__init__(child, padding=padding, color=color, key=key)
        self.layout_fixed_height = float(height)


class Footer(_SlotBase):
    """页脚（默认高度 64，内边距 24）。"""

    def __init__(self, child: Optional[Component] = None, *, height: float = 64, padding: int = 24, color=None, key=None):
        super().__init__(child, padding=padding, color=color, key=key)
        self.layout_fixed_height = float(height)


class Sider(_SlotBase):
    """侧边栏（默认宽度 200，撑满高度，可折叠）。

    折叠行为对齐 AntD：``collapsible`` 打开底部触发区；``collapsed`` 传入即为
    受控（点击触发区只回调 ``on_collapse``，实际状态由外部回写）；否则用
    ``default_collapsed`` 管理内部状态。``breakpoint`` 按 MediaQuery 视口宽度
    自动折叠/展开（``on_collapse(collapsed, "responsive")``）。

    折叠宽度通过 AnimationController + Tween 曲线推进，无动画环境（未挂载 /
    headless 无 animation manager）直接跳变。展开宽度用 ``expanded_width``
    读写（基类 ``width`` 是布局结果，不能作为配置 property）。
    """

    # 底部触发区高度（AntD 默认 48）
    TRIGGER_HEIGHT = 48
    _ANIM_DURATION = 0.2

    def __init__(
        self,
        child: Optional[Component] = None,
        *,
        width: float = 200,
        padding: int = 16,
        color: Optional[Color] = None,
        collapsible: bool = False,
        collapsed: Optional[bool] = None,
        default_collapsed: bool = False,
        collapsed_width: float = 80,
        breakpoint: Optional[str] = None,
        on_collapse: Optional[Callable[[bool, str], None]] = None,
        trigger: Optional[Component] = None,
        key=None,
    ):
        super().__init__(child, padding=padding, color=color, key=key)
        self._expanded_width = self._check_width("expanded_width", width)
        self._collapsed_width = self._check_width("collapsed_width", collapsed_width)
        self._collapsible = bool(collapsible)
        self._controlled = collapsed is not None
        self._collapsed_prop = bool(collapsed) if collapsed is not None else False
        self._collapsed_internal = bool(default_collapsed)
        self._on_collapse = on_collapse
        self._breakpoint = self._normalize_breakpoint(breakpoint)
        self._responsive_broken = False
        self._trigger_hovered = False
        self._trigger_component: Optional[Component] = None

        self._anim_ctrl = AnimationController(duration=self._ANIM_DURATION)
        self._anim_curved = CurvedAnimation(self._anim_ctrl, EaseOutCurve())
        self._anim_ctrl.add_listener(self._on_anim_frame)
        # 初始进度：展开 0 / 折叠 1（构造期不播放动画）
        self._anim_ctrl._elapsed = (
            self._anim_ctrl._duration if self.collapsed else 0.0
        )
        self.layout_fixed_width = self._current_width()
        if trigger is not None:
            self.trigger = trigger

        if self._collapsible:
            self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
            self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
            self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)

    @staticmethod
    def _normalize_breakpoint(value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        normalized = str(value).strip().lower()
        if normalized not in _BREAKPOINTS:
            raise ValueError(f"Sider.breakpoint 只接受 {', '.join(_BREAKPOINTS)} 或 None，收到 {value!r}")
        return normalized

    # ==================== 配置 ====================

    @property
    def expanded_width(self) -> float:
        """展开状态宽度（构造参数 ``width`` 的运行时读写入口）。"""
        return self._expanded_width

    @expanded_width.setter
    def expanded_width(self, value: float):
        value = self._check_width("expanded_width", value)
        if self._expanded_width == value:
            return
        self._expanded_width = value
        self._refresh_width()

    @property
    def collapsed_width(self) -> float:
        return self._collapsed_width

    @collapsed_width.setter
    def collapsed_width(self, value: float):
        value = self._check_width("collapsed_width", value)
        if self._collapsed_width == value:
            return
        self._collapsed_width = value
        self._refresh_width()

    @staticmethod
    def _check_width(name: str, value) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise ValueError(f"Sider.{name} 只接受非负数值，收到 {value!r}")
        return float(value)

    @property
    def collapsible(self) -> bool:
        return self._collapsible

    @collapsible.setter
    def collapsible(self, value: bool):
        value = bool(value)
        if self._collapsible == value:
            return
        self._collapsible = value
        if value:
            self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
            self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
            self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        else:
            self.off(EventType.MOUSE_DOWN, self._handle_mouse_down)
            self.off(EventType.MOUSE_MOVE, self._handle_mouse_move)
            self.off(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
            self._set_collapsed_state(False)
        self.request_layout()

    @property
    def collapsed(self) -> bool:
        """当前折叠状态（受控时同步外部属性值）。"""
        return self._collapsed_prop if self._controlled else self._collapsed_internal

    @collapsed.setter
    def collapsed(self, value: Optional[bool]):
        if value is None:
            self._controlled = False
            return
        desired = bool(value)
        if self._controlled:
            if self._collapsed_prop == desired:
                return
            self._collapsed_prop = desired
        else:
            self._collapsed_internal = desired
        self._start_width_animation(desired)

    @property
    def breakpoint(self) -> Optional[str]:
        return self._breakpoint

    @breakpoint.setter
    def breakpoint(self, value: Optional[str]):
        normalized = self._normalize_breakpoint(value)
        if self._breakpoint == normalized:
            return
        self._breakpoint = normalized
        self._responsive_broken = False
        self._apply_breakpoint()
        self.request_layout()

    @property
    def on_collapse(self) -> Optional[Callable[[bool, str], None]]:
        """折叠变化回调 ``fn(collapsed, type)``（type: click / responsive）。"""
        return self._on_collapse

    @on_collapse.setter
    def on_collapse(self, value: Optional[Callable[[bool, str], None]]):
        self._on_collapse = value

    @property
    def trigger(self) -> Optional[Component]:
        """自定义触发区组件（None 使用内置箭头）。"""
        return self._trigger_component

    @trigger.setter
    def trigger(self, value: Optional[Component]):
        if self._trigger_component is value:
            return
        old = self._trigger_component
        if old is not None:
            self.remove_child(old)
        self._trigger_component = value
        if value is not None:
            self.add_child(value)
        self.request_layout()

    # ==================== 折叠动画 ====================

    def _width_at(self, progress: float) -> float:
        eased = max(0.0, min(1.0, progress))
        return self._expanded_width + (self._collapsed_width - self._expanded_width) * eased

    def _current_width(self) -> float:
        return self._width_at(self._anim_curved.value)

    def _refresh_width(self):
        self.layout_fixed_width = self._current_width()
        self.request_layout()

    def _on_anim_frame(self):
        self.layout_fixed_width = self._current_width()
        self.request_layout()
        self.request_repaint()

    def _start_width_animation(self, collapsed: bool):
        window = self.get_root_window()
        manager = getattr(window, "animation_manager", None) if window else None
        if manager is None:
            # 无动画环境（未挂载 / 测试）：直接跳变到目标进度
            self._anim_ctrl._active = False
            self._anim_ctrl._completed = True
            self._anim_ctrl._direction = 1
            self._anim_ctrl._elapsed = self._anim_ctrl._duration if collapsed else 0.0
            self._on_anim_frame()
            return
        if collapsed:
            self._anim_ctrl.forward()
        else:
            self._anim_ctrl.reverse()
        manager.register(self._anim_ctrl)
        self._refresh_width()

    def _set_collapsed_state(self, value: bool):
        """直接写入内部折叠状态并同步动画（不触发回调）。"""
        if self._collapsed_internal == value:
            return
        self._collapsed_internal = value
        self._start_width_animation(value)

    # ==================== 断点响应 ====================

    def _apply_breakpoint(self):
        if not self._collapsible or self._breakpoint is None:
            return
        viewport_width = MediaQuery.of(self).width
        if viewport_width <= 0:
            return
        threshold = getattr(theme_manager.current_theme, f"grid_breakpoint_{self._breakpoint}")
        broken = viewport_width < threshold
        if broken == self._responsive_broken:
            return
        self._responsive_broken = broken
        if self._controlled:
            if self.collapsed != broken:
                self._notify_collapse(broken, "responsive")
            return
        if self._collapsed_internal != broken:
            self._collapsed_internal = broken
            self._start_width_animation(broken)
            self._notify_collapse(broken, "responsive")

    def _notify_collapse(self, collapsed: bool, source: str):
        if self._on_collapse is not None:
            self._on_collapse(collapsed, source)

    # ==================== 触发区交互 ====================

    def _trigger_top(self) -> float:
        return max(0.0, self.height - float(self.TRIGGER_HEIGHT))

    def _in_trigger(self, local_x: float, local_y: float) -> bool:
        return (
            self._collapsible
            and 0 <= local_x < self.width
            and self._trigger_top() <= local_y < self.height
        )

    def _handle_mouse_down(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if self._in_trigger(event.local_x, event.local_y):
            self.toggle()
            event.stop_propagation()

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        hovered = self._in_trigger(event.local_x, event.local_y)
        if hovered != self._trigger_hovered:
            self._trigger_hovered = hovered
            self.request_repaint()
        if hovered:
            self.set_cursor(CursorType.HAND)

    def _handle_mouse_leave(self, event):
        if self._trigger_hovered:
            self._trigger_hovered = False
            self.request_repaint()
        self.set_cursor(CursorType.ARROW)

    def toggle(self):
        """切换折叠状态（受控时只回调 ``on_collapse``，由外部回写）。"""
        if not self._collapsible:
            return
        desired = not self.collapsed
        if self._controlled:
            self._notify_collapse(desired, "click")
            return
        self._collapsed_internal = desired
        self._start_width_animation(desired)
        self._notify_collapse(desired, "click")

    # ==================== 生命周期 ====================

    def on_mount(self):
        super().on_mount()
        manager = getattr(self.get_root_window(), "animation_manager", None)
        if manager is not None and self._anim_ctrl.is_animation_active():
            manager.register(self._anim_ctrl)
        self._apply_breakpoint()

    def on_unmount(self):
        manager = getattr(self.get_root_window(), "animation_manager", None)
        if manager is not None:
            manager.unregister(self._anim_ctrl)
        self._anim_ctrl.stop()
        super().on_unmount()

    # ==================== 布局 ====================

    def _content_height(self) -> float:
        reserved = float(self.TRIGGER_HEIGHT) if self._collapsible else 0.0
        return max(0.0, self.height - reserved)

    def get_preferred_size(self) -> Tuple[float, float]:
        width = self._current_width()
        child_h = self._child.get_preferred_size()[1] if self._child is not None else 0.0
        reserved = float(self.TRIGGER_HEIGHT) if self._collapsible else 0.0
        return (width, child_h + self.padding * 2 + reserved)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self._apply_breakpoint()
        pref_w, pref_h = self.get_preferred_size()
        width = self._current_width()
        height = constraints.max_height if constraints.max_height != float("inf") else pref_h
        self.width, self.height = constraints.constrain(width, height)
        content_h = self._content_height()

        if self._child is not None:
            inner_w = max(0.0, self.width - self.padding * 2)
            inner_h = max(0.0, content_h - self.padding * 2)
            child_w, child_h = self._child.layout(
                BoxConstraints(inner_w, inner_w, inner_h, inner_h)
            )
            self._child.set_bounds_internal(self.padding, self.padding, child_w, child_h)

        if self._trigger_component is not None:
            available_h = float(self.TRIGGER_HEIGHT)
            trigger_w, trigger_h = self._trigger_component.layout(
                BoxConstraints(0, self.width, 0, available_h)
            )
            self._trigger_component.set_bounds_internal(
                max(0.0, (self.width - trigger_w) / 2),
                content_h + max(0.0, (available_h - trigger_h) / 2),
                trigger_w,
                trigger_h,
            )
        return (self.width, self.height)

    # ==================== 绘制 ====================

    def render(self, context: IGraphicsContext):
        if self.color is not None:
            context.draw_rectangle(Rect(0, 0, self.width, self.height), fill_color=self.color)
        content_h = self._content_height()
        # 折叠动画期间继续绘制被裁剪的内容，动画结束（或直接跳变）后才隐藏
        hide_content = self.collapsed and not self._anim_ctrl.is_animation_active()
        if self._child is not None and not hide_content:
            context.save_clip()
            context.clip_rect(0, 0, self.width, content_h)
            self._child.paint(context)
            context.restore_clip()
        if not self._collapsible:
            return
        t = theme_manager.current_theme
        context.draw_line(0, content_h, self.width, content_h, t.border_secondary, 1)
        if self._trigger_component is not None:
            self._trigger_component.paint(context)
            return
        cx = self.width / 2
        cy = content_h + self.TRIGGER_HEIGHT / 2
        color = t.text_secondary if self._trigger_hovered else t.text_tertiary
        size = 4.0
        if self.collapsed:
            context.draw_line(cx - size, cy - size, cx + size, cy, color, 1.5)
            context.draw_line(cx + size, cy, cx - size, cy + size, color, 1.5)
        else:
            context.draw_line(cx + size, cy - size, cx - size, cy, color, 1.5)
            context.draw_line(cx - size, cy, cx + size, cy + size, color, 1.5)


class Content(_SlotBase):
    """内容区（填满剩余宽高，默认内边距 24）。"""

    def __init__(self, child: Optional[Component] = None, *, padding: int = 24, color=None, key=None):
        super().__init__(child, padding=padding, color=color, key=key)


class Layout(Component):
    """页面骨架。

    - 子组件含 ``Sider`` → 水平布局（Sider 固定宽度，其余槽位共享剩余宽度）
    - 否则垂直布局（Header/Footer 固定高度，Content / 嵌套 Layout 填满剩余高度）
    - ``direction="horizontal" | "vertical"`` 可显式覆盖自动检测
    """

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        direction: Optional[str] = None,
        key=None,
    ):
        super().__init__(key=key)
        self._direction = direction
        for child in children or []:
            self.add_child(child)

    @property
    def direction(self) -> str:
        if self._direction is not None:
            return "horizontal" if str(self._direction).lower().startswith("h") else "vertical"
        if any(isinstance(child, Sider) for child in self._children):
            return "horizontal"
        return "vertical"

    @direction.setter
    def direction(self, value: Optional[str]):
        self._direction = value
        self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        if self.direction == "horizontal":
            width = sum(child.get_preferred_size()[0] for child in self._children)
            height = max((child.get_preferred_size()[1] for child in self._children), default=0.0)
            return (width, height)
        width = max((child.get_preferred_size()[0] for child in self._children), default=0.0)
        height = sum(child.get_preferred_size()[1] for child in self._children)
        return (width, height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        children = [child for child in self._children if child.visible]
        if not children:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)
        if self.direction == "horizontal":
            self._layout_horizontal(children, constraints)
        else:
            self._layout_vertical(children, constraints)
        return (self.width, self.height)

    def _layout_horizontal(self, children: List[Component], constraints: BoxConstraints):
        pref_w, pref_h = self.get_preferred_size()
        max_w = constraints.max_width if constraints.max_width != float("inf") else pref_w
        max_h = constraints.max_height if constraints.max_height != float("inf") else pref_h
        if max_h <= 0:
            max_h = 1.0
        fixed = [child for child in children if getattr(child, "layout_fixed_width", None) is not None]
        flexible = [child for child in children if child not in fixed]
        used = sum(float(getattr(child, "layout_fixed_width", 0.0)) for child in fixed)
        share = max(0.0, (max_w - used) / len(flexible)) if flexible else 0.0
        x = 0.0
        for child in children:
            fixed_w = getattr(child, "layout_fixed_width", None)
            width = float(fixed_w) if fixed_w is not None else share
            child.layout(BoxConstraints.tight(width, max_h))
            child.set_bounds_internal(x, 0, width, max_h)
            x += width
        self.width = max(0.0, min(max_w, x))
        self.height = max(0.0, max_h)

    def _layout_vertical(self, children: List[Component], constraints: BoxConstraints):
        max_w = constraints.max_width if constraints.max_width != float("inf") else self.get_preferred_size()[0]
        max_h = constraints.max_height if constraints.max_height != float("inf") else 0.0
        fixed = [child for child in children if getattr(child, "layout_fixed_height", None) is not None]
        flexible = [child for child in children if child not in fixed]
        used = sum(float(getattr(child, "layout_fixed_height", 0.0)) for child in fixed)
        if max_h > 0 and flexible:
            share = max(0.0, (max_h - used) / len(flexible))
            fill = True
        else:
            share = 0.0
            fill = False
        y = 0.0
        for child in children:
            fixed_h = getattr(child, "layout_fixed_height", None)
            if fixed_h is not None:
                height = float(fixed_h)
            elif fill:
                height = share
            else:
                height = child.get_preferred_size()[1]
            child.layout(BoxConstraints.tight(max_w, height))
            child.set_bounds_internal(0, y, max_w, height)
            y += height
        self.width = max(0.0, max_w)
        self.height = max(0.0, y if not fill else max_h)
        if constraints.max_height != float("inf"):
            self.height = min(self.height, constraints.max_height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.paint(context)
