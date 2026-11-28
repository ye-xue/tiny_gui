"""
Carousel 轮播图组件
在有限空间内循环播放同一类型的图片/内容
"""

from typing import Callable, List, Optional, Tuple

from ...core import Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import carousel_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from .icons import Left, Right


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

    _current_index: int
    _autoplay: bool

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
            self._current_index = new_idx
            if self._on_change is not None:
                self._on_change(new_idx)
            self.request_layout()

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
            current = self._items[self._current_index]
            child_constraints = BoxConstraints.tight(self.width, self.height)
            current.layout(child_constraints)
            current.set_bounds_internal(0, 0, self.width, self.height)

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

        current = self._items[self._current_index]
        # current 已通过 set_bounds_internal(0,0,...) 定位
        current.paint(context)

        if self.arrows and self._items:
            self._render_arrows(context)

        if self.dots and self._items:
            self._render_indicators(context)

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
