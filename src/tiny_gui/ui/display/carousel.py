"""
Carousel 轮播图组件
在有限空间内循环播放同一类型的图片/内容
"""

import time
from typing import Callable, List, Tuple

from ...core import Color, Rect
from ...platform.window import CursorType
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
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
        self._autoplay = value

    @property
    def interval(self) -> float:
        return self._interval

    @interval.setter
    def interval(self, value: float):
        self._interval = value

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
        items: List[Component] = None,
        current_index: int = 0,
        autoplay: bool = True,
        interval: float = 3000,
        show_arrows: bool = True,
        show_indicators: bool = True,
        on_change: Callable[[int], None] = None,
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
        self._hovered_arrow = None
        self._hovered_indicator = -1
        self._last_auto_time = 0
        self._arrow_left = Left(size=24, color=DesignTokens.colors.white)
        self._arrow_right = Right(size=24, color=DesignTokens.colors.white)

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
        self._last_auto_time = time.time() * 1000

        for item in self._items:
            item.parent = self
            self._children.append(item)

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def mount(self):
        super().mount()
        if self._autoplay and self._items:
            window = self.get_root_window()
            if window and hasattr(window, "animation_manager"):
                window.animation_manager.register(self)

    def unmount(self):
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.unregister(self)
        super().unmount()

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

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
            self._last_auto_time = time.time() * 1000
            if self._on_change:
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

    def is_animation_active(self) -> bool:
        return self._autoplay and len(self._items) > 1

    def on_animation_frame(self, frame):
        if self._autoplay and len(self._items) > 1:
            now = time.time() * 1000
            if now - self._last_auto_time >= self._interval:
                self.next()
                self._last_auto_time = now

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

        # 局部坐标模型：translate 到自身相对父级的位置，所有绘制基于局部 (0,0)
        context.save()
        context.translate(self.offset_x, self.offset_y)

        current = self._items[self._current_index]
        # current 已通过 set_bounds_internal(0,0,...) 定位
        if current.visible:
            current.render(context)

        if self._show_arrows and self._items:
            self._render_arrows(context)

        if self._show_indicators and self._items:
            self._render_indicators(context)

        context.restore()

    def _render_arrows(self, context: IGraphicsContext):
        left_color = (
            DesignTokens.colors.white if self._hovered_arrow == "left" else DesignTokens.colors.text_placeholder
        )
        right_color = (
            DesignTokens.colors.white if self._hovered_arrow == "right" else DesignTokens.colors.text_placeholder
        )
        self._arrow_left.color = left_color
        self._arrow_right.color = right_color
        self._arrow_left.render(context)
        self._arrow_right.render(context)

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
                dot_color = DesignTokens.colors.white
                dot_size = dot_size_active
            else:
                alpha = 200 if is_hovered else 120
                dot_color = DesignTokens.colors.white.with_alpha(alpha)
                dot_size = dot_size_inactive

            cx = start_x + i * (dot_size_active + gap) + dot_size_active / 2
            cy = indicator_y
            dot_rect = Rect(cx - dot_size / 2, cy - dot_size / 2, dot_size, dot_size)
            context.draw_ellipse(dot_rect, fill_color=dot_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
