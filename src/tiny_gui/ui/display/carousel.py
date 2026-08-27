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
            items=[
                Image(src="1.png"),
                Image(src="2.png"),
                Image(src="3.png"),
            ],
            autoplay=True,
            interval=3000,
        )
    """

    _current_index: int
    _autoplay: bool

    @property
    def current_index(self) -> int:
        return self._current_index

    @current_index.setter
    def current_index(self, value: int):
        n = len(self._items)
        if n == 0:
            return
        self._current_index = value % n
        self.request_repaint()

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
        self._interval = value
        if self._autoplay_timer_id is not None:
            # 间隔变化时重启定时器
            self._stop_autoplay()
            self._start_autoplay()

    @property
    def show_arrows(self) -> bool:
        return self._show_arrows

    @show_arrows.setter
    def show_arrows(self, value: bool):
        self._show_arrows = value
        self.request_repaint()

    @property
    def show_indicators(self) -> bool:
        return self._show_indicators

    @show_indicators.setter
    def show_indicators(self, value: bool):
        self._show_indicators = value
        self.request_repaint()

    @property
    def items(self):
        return self._items

    @items.setter
    def items(self, value):
        self._items = value or []
        self.request_layout()

    def __init__(
        self,
        items: Optional[List[Component]] = None,
        current_index: int = 0,
        autoplay: bool = True,
        interval: float = 3000,
        show_arrows: bool = True,
        show_indicators: bool = True,
        on_change: Optional[Callable[[int], None]] = None,
        **kwargs,
    ):
        """
        Args:
            items: 轮播项列表（Component 列表）
            current_index: 当前显示项的索引
            autoplay: 是否自动播放
            interval: 自动播放间隔（毫秒）
            show_arrows: 是否显示切换箭头
            show_indicators: 是否显示指示器
            on_change: 切换回调，接收当前索引参数
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_arrow: Optional[str] = None
        self._hovered_indicator = -1
        self._autoplay = False
        self._autoplay_timer_id: Optional[int] = None
        self._arrow_left = Left(size=24, color=theme_manager.current_theme.white)
        self._arrow_right = Right(size=24, color=theme_manager.current_theme.white)

        self.items = items or []
        self._children.append(self._arrow_left)
        self._children.append(self._arrow_right)
        self._arrow_left.parent = self
        self._arrow_right.parent = self
        self._current_index = max(0, min(current_index, len(self._items) - 1)) if self._items else 0
        self.autoplay = autoplay
        self.interval = interval
        self.show_arrows = show_arrows
        self.show_indicators = show_indicators
        self._on_change = on_change

        for item in self._items:
            item.parent = self
            self._children.append(item)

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
        if not (self._autoplay and len(self._items) >= 2):
            return
        if self._autoplay_timer_id is not None:
            return
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            self._autoplay_timer_id = timer_manager.set_interval(
                self._on_autoplay_tick, int(self._interval)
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
        local_x, local_y = event.local_x, event.local_y

        old_arrow = self._hovered_arrow
        self._hovered_arrow = None

        if self._show_arrows and self._items:
            arrow_size = 30
            if local_x < arrow_size and abs(local_y - self.height / 2) < arrow_size:
                self._hovered_arrow = "left"
            elif local_x > self.width - arrow_size and abs(local_y - self.height / 2) < arrow_size:
                self._hovered_arrow = "right"

        old_ind = self._hovered_indicator
        self._hovered_indicator = -1

        if self._show_indicators and self._items:
            indicator_y = self.height - 16
            n = len(self._items)
            dot_size_active = 10
            gap = 8
            total_w = n * dot_size_active + (n - 1) * gap
            start_x = (self.width - total_w) / 2
            for i in range(n):
                cx = start_x + i * (dot_size_active + gap) + dot_size_active / 2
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
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return

        if self._hovered_arrow == "left":
            self.prev()
        elif self._hovered_arrow == "right":
            self.next()
        elif self._hovered_indicator >= 0:
            self._go_to(self._hovered_indicator)

    def _go_to(self, index: int):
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
        self._go_to((self._current_index + 1) % n)

    def prev(self):
        n = len(self._items)
        if n == 0:
            return
        self._go_to((self._current_index - 1) % n)

    def get_preferred_size(self) -> Tuple[float, float]:
        return (400, 200)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self._items:
            current = self._items[self._current_index]
            child_constraints = BoxConstraints.tight(self.width, self.height)
            current.layout(child_constraints)
            current.set_bounds_internal(0, 0, self.width, self.height)

        if self._show_arrows:
            arrow_s = 24
            arrow_y = (self.height - arrow_s) / 2
            self._arrow_left.layout(BoxConstraints.tight(arrow_s, arrow_s))
            self._arrow_left.set_bounds_internal(8, arrow_y, arrow_s, arrow_s)
            self._arrow_right.layout(BoxConstraints.tight(arrow_s, arrow_s))
            self._arrow_right.set_bounds_internal(self.width - 8 - arrow_s, arrow_y, arrow_s, arrow_s)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._items:
            return

        current = self._items[self._current_index]
        # current 已通过 set_bounds_internal(0,0,...) 定位
        current.paint(context)

        if self._show_arrows and self._items:
            self._render_arrows(context)

        if self._show_indicators and self._items:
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
        indicator_y = self.height - 16
        dot_size_active = 10
        dot_size_inactive = 6
        gap = 8
        total_w = n * dot_size_active + (n - 1) * gap
        start_x = (self.width - total_w) / 2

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
            cy = indicator_y
            dot_rect = Rect(cx - dot_size / 2, cy - dot_size / 2, dot_size, dot_size)
            context.draw_ellipse(dot_rect, fill_color=dot_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
