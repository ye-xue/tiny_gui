"""
Carousel 轮播图组件
在有限空间内循环播放同一类型的图片/内容
"""

from typing import Callable, List, Optional, Tuple

from ...core import Rect
from ...core.animation import AnimationController, CurvedAnimation, Curves
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import carousel_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..motion import animation_manager_of, motion_curve, should_animate
from .icons import Left, Right

# antd Carousel 基于 react-slick，默认切换速度 speed=500ms（effect=scrollx 平移）。
# 属 antd 规格常量（主题 duration_* 无 0.5s 档），在此命名并注明来源。
_SWITCH_DURATION = 0.5


class Carousel(Component):
    """
    轮播图组件

    特性：
    - 支持自动播放
    - 支持指示器
    - 支持前后切换箭头
    - 支持悬停暂停
    - 支持切换回调

    用法：
        Carousel(
            children=[
                Image(src="1.png"),
                Image(src="2.png"),
                Image(src="3.png"),
            ],
            autoplay=True,
            interval=3.0,
        )
    """

    # ── 声明式属性（reactive_attr）──
    arrows = reactive_attr(default=False, invalidates="layout")
    dots = reactive_attr(default=True, invalidates="repaint")

    # 切换动画在绘制期对轮播项子树施加平移：动画期间禁止按布局坐标剔除子树
    # （AGENTS §18 / 审计 §6：绘制期变换三件套）；静态帧恢复默认剔除。
    _allows_subtree_culling = True

    _current_index: int
    _autoplay: bool
    # 切换动画状态（绘制期平移 + clip；动画帧只 request_repaint）
    _switch_from: int
    _switch_direction: int
    _switch_ctrl: AnimationController
    _switch_curved: CurvedAnimation
    _switch_active: bool

    @property
    def current_index(self) -> int:
        """当前显示项索引（只读查询；切换请用 go_to/next/prev）。"""
        return self._current_index

    @property
    def after_change(self) -> Optional[Callable[[int], None]]:
        """切换完成回调（仅实际索引变化时触发；可运行时替换/置 None）。"""
        return self._on_change

    @after_change.setter
    def after_change(self, value: Optional[Callable[[int], None]]):
        self._on_change = value

    @property
    def autoplay(self) -> bool:
        return self._autoplay

    @autoplay.setter
    def autoplay(self, value: bool):
        if self._autoplay == value:
            return
        self._autoplay = value
        if value:
            self._start_autoplay()
        else:
            self._stop_autoplay()

    @property
    def interval(self) -> float:
        return self._interval

    @interval.setter
    def interval(self, value: float):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(f"Carousel.interval 必须是大于 0 的秒数，收到 {value!r}")
        converted = float(value)
        if getattr(self, "_interval", None) == converted:
            return
        self._interval = converted
        if self._autoplay_timer_id is not None:
            # 间隔变化时重启定时器；hover 暂停期间不重启（移出后再恢复）
            self._stop_autoplay()
            if not getattr(self, "_hovered", False):
                self._start_autoplay()

    _items: List[Component]

    @property
    def items(self):
        """轮播项只读查询（构造时通过 ``children=`` 传入）。"""
        return self._items

    def set_children(self, value: Optional[List[Component]]):
        """替换轮播项（保留箭头等内部子组件；旧项走树卸载语义）。"""
        self._stop_switch_anim()
        old_items = list(self._items)
        new_items = list(value or [])
        for item in old_items:
            if item not in new_items and item in self._children:
                self.remove_child(item)
        self._items = new_items
        for item in new_items:
            if item not in self._children:
                self.add_child(item)
        if self._items:
            self._current_index = min(self._current_index, len(self._items) - 1)
        else:
            self._current_index = 0
        self.request_layout()
        self.request_repaint()

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        current_index: int = 0,
        autoplay: bool = False,
        interval: float = 3.0,
        arrows: bool = False,
        dots: bool = True,
        after_change: Optional[Callable[[int], None]] = None,
        **kwargs,
    ):
        """
        Args:
            children: 轮播项列表（Component 列表）
            current_index: 初始显示项索引（后续切换用 go_to/next/prev）
            autoplay: 是否自动播放（默认 False）
            interval: 自动播放间隔（秒）
            arrows: 是否显示切换箭头（默认 False）
            dots: 是否显示指示器（默认 True）
            after_change: 切换完成回调，接收当前索引
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_arrow: Optional[str] = None
        self._hovered_indicator = -1
        self._hovered = False
        self._autoplay = False
        self._autoplay_timer_id: Optional[int] = None
        # 箭头颜色由 _render_arrows 每帧从当前主题解析，构造期不缓存主题值
        self._arrow_left = Left(size=24)
        self._arrow_right = Right(size=24)
        self._items = []
        self._current_index = 0
        # 切换动画：layout 阶段已排好全部 items，动画只做绘制期平移 + clip
        self._switch_from = 0
        self._switch_direction = 1
        self._switch_ctrl = AnimationController(0.0)
        self._switch_curved = CurvedAnimation(self._switch_ctrl, Curves.ease_in_out)
        self._switch_ctrl.add_listener(self._on_switch_frame)
        self._switch_active = False

        self.set_children(children or [])
        self._children.append(self._arrow_left)
        self._children.append(self._arrow_right)
        self._arrow_left.parent = self
        self._arrow_right.parent = self
        self._current_index = max(0, min(current_index, len(self._items) - 1)) if self._items else 0
        # interval 必须先于 autoplay 赋值：autoplay setter 会读取 _interval
        self.interval = interval
        self.autoplay = autoplay
        self.arrows = arrows
        self.dots = dots
        self._on_change = after_change

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def mount(self):
        super().mount()
        self._start_autoplay()

    def unmount(self):
        self._stop_autoplay()
        self._stop_switch_anim()
        super().unmount()

    def _start_autoplay(self):
        """启动自动轮播定时器（非动画帧循环，空闲零渲染）。"""
        if not self._is_mounted:
            return
        if not (self._autoplay and len(self._items) >= 2):
            return
        if self._autoplay_timer_id is not None:
            return
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            self._autoplay_timer_id = timer_manager.set_interval(
                self._on_autoplay_tick, int(self._interval * 1000)
            )

    def _stop_autoplay(self):
        if self._autoplay_timer_id is None:
            return
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            timer_manager.kill_timer(self._autoplay_timer_id)
        self._autoplay_timer_id = None

    def _on_autoplay_tick(self):
        self.next()

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if self.disabled:
            # 禁用后不显示可点击箭头 / 指示点手型
            if self._hovered_arrow is not None or self._hovered_indicator >= 0:
                self._hovered_arrow = None
                self._hovered_indicator = -1
                self.set_cursor(CursorType.ARROW)
                self.request_repaint()
            return
        if not self._hovered:
            self._hovered = True
            if self._autoplay_timer_id is not None:
                self._stop_autoplay()
        local_x, local_y = event.local_x, event.local_y

        old_arrow = self._hovered_arrow
        self._hovered_arrow = None

        if self.arrows and self._items:
            left_rect, right_rect = self._arrow_rects()
            if self._rect_hit(left_rect, local_x, local_y):
                self._hovered_arrow = "left"
            elif self._rect_hit(right_rect, local_x, local_y):
                self._hovered_arrow = "right"

        old_ind = self._hovered_indicator
        self._hovered_indicator = -1

        if self.dots and self._items:
            start_x, indicator_y, dot_size_active, gap = self._indicator_geometry()
            n = len(self._items)
            for i in range(n):
                cx = start_x + i * (dot_size_active + gap) + dot_size_active / 2
                if cx < 0 or cx > self.width:
                    continue
                if abs(local_x - cx) < dot_size_active / 2 and abs(local_y - indicator_y) < dot_size_active / 2:
                    self._hovered_indicator = i
                    break

        if old_arrow != self._hovered_arrow or old_ind != self._hovered_indicator:
            self.set_cursor(
                CursorType.HAND if (self._hovered_arrow or self._hovered_indicator >= 0) else CursorType.ARROW
            )
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._hovered_arrow = None
        self._hovered_indicator = -1
        self._hovered = False
        self.set_cursor(CursorType.ARROW)
        if self._autoplay:
            self._start_autoplay()
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, "mouse") or not event.mouse or self.disabled:
            return

        if self._hovered_arrow == "left":
            self.prev()
        elif self._hovered_arrow == "right":
            self.next()
        elif self._hovered_indicator >= 0:
            self.go_to(self._hovered_indicator)

    def go_to(self, index: int):
        n = len(self._items)
        if n == 0:
            return
        new_idx = index % n
        if new_idx != self._current_index:
            previous = self._current_index
            self._current_index = new_idx
            if self._on_change is not None:
                self._on_change(new_idx)
            self._start_switch_anim(previous)
            # 首帧前（尚未布局）切项仍需一次布局把 items 尺寸落位；动画帧绝不 layout
            if self.width <= 0.0:
                self.request_layout()
        self.request_repaint()

    # ==================== 切换动画（绘制期平移 + clip） ====================

    @staticmethod
    def _calc_switch_direction(previous: int, current: int, count: int) -> int:
        """按最短路径选择滑动方向（+1 = 新项从右侧进入，-1 = 从左侧进入）。"""
        forward = (current - previous) % count
        return 1 if forward <= count - forward else -1

    def _start_switch_anim(self, previous: int) -> None:
        """启动 0.5s 切换动画；无 manager / 动效关闭直接落终值（不注册动画）。"""
        self._switch_from = previous
        self._switch_direction = self._calc_switch_direction(
            previous, self._current_index, len(self._items)
        )
        manager = animation_manager_of(self)
        if manager is None or not should_animate():
            self._switch_active = False
            self._switch_from = self._current_index
            self._allows_subtree_culling = True
            return
        self._switch_curved._curve = motion_curve("default")
        self._switch_ctrl.duration = _SWITCH_DURATION
        self._switch_ctrl.reset()
        self._switch_ctrl.forward()
        self._switch_active = True
        self._allows_subtree_culling = False
        manager.register(self._switch_ctrl)

    def _stop_switch_anim(self) -> None:
        """停止并注销切换动画（卸载 / 降级路径）。"""
        self._switch_active = False
        self._allows_subtree_culling = True
        self._switch_ctrl.stop()
        manager = animation_manager_of(self)
        if manager is not None:
            manager.unregister(self._switch_ctrl)

    def _on_switch_frame(self) -> None:
        """controller listener：逐帧只请求重绘（分层渲染脏标记依赖，AGENTS §8.5）。"""
        if not self._switch_ctrl.is_animation_active():
            self._switch_active = False
            self._switch_from = self._current_index
            self._allows_subtree_culling = True
        self.request_repaint()

    def _switch_progress(self) -> float:
        """当前切换进度（0→1；未在动画中返回 1）。"""
        if not self._switch_active or not self._switch_ctrl.is_animation_active():
            return 1.0
        return max(0.0, min(1.0, self._switch_curved.value))

    def next(self):
        n = len(self._items)
        if n == 0:
            return
        self.go_to((self._current_index + 1) % n)

    def prev(self):
        n = len(self._items)
        if n == 0:
            return
        self.go_to((self._current_index - 1) % n)

    def get_preferred_size(self) -> Tuple[float, float]:
        return (400, 200)

    def _arrow_rects(self) -> Tuple[Rect, Rect]:
        """左右箭头矩形（布局/绘制/命中唯一来源；窄宽时钳制在布局矩形内）。"""
        # 箭头尺寸走 carousel metrics（P3 死 key 接通，默认 24 = 原字面量）
        arrow_s = float(carousel_metrics()["arrow_size"])
        arrow_y = (self.height - arrow_s) / 2.0
        left_x = min(8.0, max(0.0, self.width - arrow_s))
        right_x = max(0.0, self.width - 8.0 - arrow_s)
        return (Rect(left_x, arrow_y, arrow_s, arrow_s), Rect(right_x, arrow_y, arrow_s, arrow_s))

    def _indicator_geometry(self) -> Tuple[float, float, float, float]:
        """指示点几何：起始 x / 圆心 y / 激活点直径 / 间距（绘制与命中共用）。"""
        metrics = carousel_metrics()
        dot_size_active = float(metrics["dot_size_active"])
        gap = float(metrics["dot_gap"])
        n = len(self._items)
        total_w = n * dot_size_active + (n - 1) * gap
        # 窄宽/多指示点：起点不越出左边界，右侧放不下的点跳过（见各调用方）
        start_x = max(0.0, (self.width - total_w) / 2.0)
        center_y = self.height - float(metrics["indicator_offset"])
        return (start_x, center_y, dot_size_active, gap)

    @staticmethod
    def _rect_hit(rect: Rect, x: float, y: float) -> bool:
        return rect.x <= x <= rect.x + rect.width and rect.y <= y <= rect.y + rect.height

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self._items:
            # 切换动画需要在绘制期同时绘制出场/入场两项，因此 layout 阶段把全部
            # items 排到同一矩形（tight 0,0,w,h）；切换动画不再触发任何布局。
            child_constraints = BoxConstraints.tight(self.width, self.height)
            for item in self._items:
                item.layout(child_constraints)
                item.set_bounds_internal(0, 0, self.width, self.height)

        if self.arrows:
            left_rect, right_rect = self._arrow_rects()
            self._arrow_left.layout(BoxConstraints.tight(left_rect.width, left_rect.height))
            self._arrow_left.set_bounds_internal(left_rect.x, left_rect.y, left_rect.width, left_rect.height)
            self._arrow_right.layout(BoxConstraints.tight(right_rect.width, right_rect.height))
            self._arrow_right.set_bounds_internal(right_rect.x, right_rect.y, right_rect.width, right_rect.height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._items:
            return

        if self._switch_active and self._switch_ctrl.is_animation_active():
            self._render_switch(context)
        else:
            self._switch_active = False
            self._allows_subtree_culling = True
            # current 已通过 set_bounds_internal(0,0,...) 定位
            self._items[self._current_index].paint(context)

        if self.arrows and self._items:
            self._render_arrows(context)

        if self.dots and self._items:
            self._render_indicators(context)

    def _render_switch(self, context: IGraphicsContext):
        """切换动画：绘制期平移 + clip（react-slick scrollx 等价）。

        出场项沿切换方向移出布局矩形，入场项从对侧滑入；两者都在 clip 内绘制，
        动画帧只 request_repaint（不触发布局，AGENTS §8.7）。
        """
        progress = self._switch_progress()
        width = max(0.0, self.width)
        height = max(0.0, self.height)
        outgoing = self._items[self._switch_from]
        incoming = self._items[self._current_index]
        context.save_clip()
        context.clip_rect(0, 0, width, height)
        try:
            context.save()
            context.translate(-self._switch_direction * progress * width, 0)
            try:
                outgoing.paint(context)
            finally:
                context.restore()
            context.save()
            context.translate(self._switch_direction * (1.0 - progress) * width, 0)
            try:
                incoming.paint(context)
            finally:
                context.restore()
        finally:
            context.restore_clip()

    def find_component_at(self, x: float, y: float):
        """命中跟随当前项的**终值**布局位置（绘制期平移不改变命中，AGENTS §18）。

        轮播项在 layout 中全部排到同一矩形；非当前项不参与命中，避免切换动画
        期间把事件派发给不可见项。箭头 / 指示点由本组件的鼠标处理器统一处理。
        """
        if not self.visible or not self.contains_point(x, y):
            return None
        if self._items:
            current = self._items[self._current_index]
            if current.visible:
                result = current.find_component_at(x - current.offset_x, y - current.offset_y)
                if result:
                    return result
        return self

    def _render_arrows(self, context: IGraphicsContext):
        # antd 语义：箭头为白色（悬停不透明，常规半透明），叠加在图片上
        left_color = (
            theme_manager.current_theme.white
            if self._hovered_arrow == "left"
            else theme_manager.current_theme.white.with_alpha(160)
        )
        right_color = (
            theme_manager.current_theme.white
            if self._hovered_arrow == "right"
            else theme_manager.current_theme.white.with_alpha(160)
        )
        self._arrow_left.color = left_color
        self._arrow_right.color = right_color
        self._arrow_left.paint(context)
        self._arrow_right.paint(context)

    def _render_indicators(self, context: IGraphicsContext):
        n = len(self._items)
        # 局部坐标：原点 (0,0) 已由 render() 的 translate 应用
        metrics = carousel_metrics()
        start_x, indicator_y, dot_size_active, gap = self._indicator_geometry()
        dot_size_inactive = float(metrics["dot_size_inactive"])

        for i in range(n):
            is_active = i == self._current_index
            is_hovered = i == self._hovered_indicator

            if is_active:
                dot_color = theme_manager.current_theme.white
                dot_size = dot_size_active
            else:
                alpha = 200 if is_hovered else 120
                dot_color = theme_manager.current_theme.white.with_alpha(alpha)
                dot_size = dot_size_inactive

            cx = start_x + i * (dot_size_active + gap) + dot_size_active / 2
            # 窄宽/多指示点：放不下的点不绘制（禁止画到布局矩形外）
            if cx - dot_size / 2 < 0 or cx + dot_size / 2 > self.width:
                continue
            cy = indicator_y
            dot_rect = Rect(cx - dot_size / 2, cy - dot_size / 2, dot_size, dot_size)
            context.draw_ellipse(dot_rect, fill_color=dot_color)
