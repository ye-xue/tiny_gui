"""
滚动条组件
提供可视化的滚动条UI，支持多种显示模式
"""

import time
from typing import Callable, Optional, Union

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ScrollbarMode, ScrollDirection


class Scrollbar(Component):
    """滚动条组件

    显示当前滚动位置和可滚动范围。
    支持鼠标拖拽滚动，支持多种显示模式。
    """

    AUTO_HIDE_DELAY = 1.5

    def __init__(
        self,
        orientation: Union[ScrollDirection, str] = ScrollDirection.VERTICAL,
        mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        scroll_offset: int = 0,
        max_scroll: int = 0,
        viewport_size: int = 0,
        content_size: int = 0,
        on_scroll: Optional[Callable[[int], None]] = None,
        key=None,
    ):
        """初始化 Scrollbar

        Args:
            orientation: 滚动条方向（垂直/水平）
            mode: 滚动条显示模式
            scroll_offset: 当前滚动偏移量
            max_scroll: 最大可滚动距离
            viewport_size: 视口尺寸
            content_size: 内容总尺寸
            on_scroll: 滚动回调函数，接收新的滚动偏移量
            key: 组件的可选标识 key
        """
        # setter 有 `if self._xxx != value` 判断，必须前置初始化默认值
        self._orientation = ScrollDirection.VERTICAL
        self._mode = ScrollbarMode.THUMB_ONLY
        self._scroll_offset = 0
        self._max_scroll = 0
        self._viewport_size = 0
        self._content_size = 0

        super().__init__(key=key)

        # property 参数走 setter
        self.orientation = self.convert_enum(orientation, ScrollDirection)
        self.mode = self.convert_enum(mode, ScrollbarMode)
        self.scroll_offset = scroll_offset
        self.max_scroll = max_scroll
        self.viewport_size = viewport_size
        self.content_size = content_size
        self.on_scroll = on_scroll

        self.thumb_rect = Rect(0, 0, 0, 0)
        self.is_dragging = False
        self.drag_start_offset: float = 0
        self.drag_start_pos: float = 0

        self.saved_viewport_size: float = 0

        self.fixed_size = 8
        self.min_thumb_size = 20
        self.hovered = False
        self.track_hovered = False

        self._auto_visible = False
        self._last_scroll_time = 0.0
        self._opacity = 1.0
        self._auto_hide_timer_id: Optional[int] = None
        self._fade_timer_id: Optional[int] = None

        from ...core.events import EventType

        self.on(EventType.MOUSE_DOWN, self._on_mouse_down)
        self.on(EventType.MOUSE_UP, self._on_mouse_up)
        self.on(EventType.MOUSE_MOVE, self._on_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._on_mouse_leave)
        self.on(EventType.MOUSE_WHEEL, self._on_mouse_wheel)

    @property
    def orientation(self) -> ScrollDirection:
        return self._orientation

    @orientation.setter
    def orientation(self, value: Union[ScrollDirection, str]):
        self._orientation = self.convert_enum(value, ScrollDirection)
        self.request_layout()

    @property
    def mode(self) -> ScrollbarMode:
        return self._mode

    @mode.setter
    def mode(self, value: Union[ScrollbarMode, str]):
        self._mode = self.convert_enum(value, ScrollbarMode)
        self.request_repaint()

    @property
    def scroll_offset(self):
        return self._scroll_offset

    @scroll_offset.setter
    def scroll_offset(self, value):
        if self._scroll_offset != value:
            self._scroll_offset = value
            self.request_repaint()

    @property
    def max_scroll(self):
        return self._max_scroll

    @max_scroll.setter
    def max_scroll(self, value):
        if self._max_scroll != value:
            self._max_scroll = value
            self.request_repaint()

    @property
    def viewport_size(self):
        return self._viewport_size

    @viewport_size.setter
    def viewport_size(self, value):
        if self._viewport_size != value:
            self._viewport_size = value
            self.request_repaint()

    @property
    def content_size(self):
        return self._content_size

    @content_size.setter
    def content_size(self, value):
        if self._content_size != value:
            self._content_size = value
            self.request_repaint()

    def _should_show_track(self) -> bool:
        if self._mode == ScrollbarMode.NEVER or self._mode == ScrollbarMode.THUMB_ONLY:
            return False
        return self._is_visible()

    def _should_show_thumb(self) -> bool:
        if self._mode == ScrollbarMode.NEVER:
            return False
        return self._is_visible()

    def _is_visible(self) -> bool:
        if self._mode == ScrollbarMode.ALWAYS:
            return True
        if self._mode == ScrollbarMode.THUMB_ONLY:
            return True
        if self._mode == ScrollbarMode.HOVER:
            return self.hovered or self.track_hovered or self.is_dragging
        if self._mode == ScrollbarMode.AUTO:
            return self._auto_visible or self.hovered or self.track_hovered or self.is_dragging
        return False

    def _start_auto_hide_timer(self):
        if self._auto_hide_timer_id is not None or self._fade_timer_id is not None:
            return
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            # 一次性 timer：延迟 AUTO_HIDE_DELAY*60% 后进入淡出（空闲零渲染）
            self._auto_hide_timer_id = timer_manager.set_timer(
                self._on_auto_hide_delay, int(self.AUTO_HIDE_DELAY * 600)
            )

    def _stop_auto_hide_timer(self):
        if self._auto_hide_timer_id is not None:
            window = self.get_root_window()
            timer_manager = getattr(window, "timer_manager", None)
            if window is not None and timer_manager is not None:
                timer_manager.kill_timer(self._auto_hide_timer_id)
            self._auto_hide_timer_id = None
        self._stop_fade_timer()

    def _stop_fade_timer(self):
        if self._fade_timer_id is not None:
            window = self.get_root_window()
            timer_manager = getattr(window, "timer_manager", None)
            if window is not None and timer_manager is not None:
                timer_manager.kill_timer(self._fade_timer_id)
            self._fade_timer_id = None

    def _on_auto_hide_delay(self):
        """延迟结束：启动淡出 interval（仅淡出期间 ~0.4s 运行）。"""
        self._auto_hide_timer_id = None
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            self._fade_timer_id = timer_manager.set_interval(self._on_fade_tick, 16)

    def _on_fade_tick(self):
        elapsed = time.time() - self._last_scroll_time
        if self._mode != ScrollbarMode.AUTO or not self._auto_visible:
            self._stop_fade_timer()
            return
        if elapsed > self.AUTO_HIDE_DELAY:
            self._auto_visible = False
            self._opacity = 0.0
            self._stop_fade_timer()
            self.request_repaint()
        else:
            self._opacity = max(
                0.0, 1.0 - (elapsed - self.AUTO_HIDE_DELAY * 0.6) / (self.AUTO_HIDE_DELAY * 0.4)
            )
            self.request_repaint()

    def notify_scroll_active(self):
        if self._mode == ScrollbarMode.AUTO:
            self._auto_visible = True
            self._last_scroll_time = time.time()
            self._opacity = 1.0
            # 重置倒计时：取消进行中的延迟/淡出，重新开始（滚动即恢复显示）
            self._stop_auto_hide_timer()
            self._start_auto_hide_timer()

    def _check_auto_hide(self):
        pass

    def get_preferred_size(self) -> tuple:
        if self._orientation == ScrollDirection.VERTICAL:
            return (self.fixed_size, 100)
        else:
            return (100, self.fixed_size)

    def layout(self, constraints: BoxConstraints) -> tuple:
        if self._orientation == ScrollDirection.VERTICAL:
            width = min(self.fixed_size, constraints.max_width)
            height = constraints.max_height if constraints.max_height != float("inf") else 100
        else:
            width = constraints.max_width if constraints.max_width != float("inf") else 100
            height = min(self.fixed_size, constraints.max_height)

        # layout 返回值必须落在父约束内（clamp 到 min/max）
        width, height = constraints.constrain(width, height)
        self.width = int(width)
        self.height = int(height)

        self._update_thumb_rect()

        return (self.width, self.height)

    def _update_thumb_rect(self):
        if self.content_size <= 0 or self.max_scroll <= 0:
            self.thumb_rect = Rect(0, 0, 0, 0)
            return

        if self._orientation == ScrollDirection.VERTICAL:
            track_height = self.saved_viewport_size if self.saved_viewport_size > 0 else self.height
            thumb_height_ratio = self.viewport_size / self.content_size
            thumb_height: float = max(self.min_thumb_size, int(track_height * thumb_height_ratio))
            thumb_height = min(thumb_height, track_height)

            if self.max_scroll > 0:
                scroll_ratio = self.scroll_offset / self.max_scroll
                available_track = track_height - thumb_height
                thumb_y = int(scroll_ratio * available_track)
            else:
                thumb_y = 0

            thumb_x = 0
            self.thumb_rect = Rect(thumb_x, thumb_y, self.fixed_size, thumb_height)
        else:
            track_width = self.saved_viewport_size if self.saved_viewport_size > 0 else self.width
            thumb_width_ratio = self.viewport_size / self.content_size
            thumb_width: float = max(self.min_thumb_size, int(track_width * thumb_width_ratio))
            thumb_width = min(thumb_width, track_width)

            if self.max_scroll > 0:
                scroll_ratio = self.scroll_offset / self.max_scroll
                available_track = track_width - thumb_width
                thumb_x = int(scroll_ratio * available_track)
            else:
                thumb_x = 0

            thumb_y = 0
            self.thumb_rect = Rect(thumb_x, thumb_y, thumb_width, self.fixed_size)

    def _get_thumb_color(self) -> Color:
        # antd 语义：滑块 colorFillSecondary，hover/拖拽加深为 colorFill
        theme = theme_manager.current_theme
        if self.is_dragging or self.hovered:
            return theme.fill
        return theme.fill_secondary

    def _get_track_color(self) -> Color:
        return theme_manager.current_theme.fill_tertiary

    def render(self, context: IGraphicsContext):
        self._check_auto_hide()

        if self.thumb_rect.width <= 0 or self.thumb_rect.height <= 0:
            return

        if not self._should_show_thumb():
            return

        opacity = self._opacity
        if self._mode == ScrollbarMode.HOVER:
            if not self.hovered and not self.track_hovered and not self.is_dragging:
                opacity = 0.0

        if opacity <= 0.0:
            return

        # 轨道/滑块用局部坐标绘制
        if self._should_show_track():
            track_color = self._get_track_color()
            if opacity < 1.0:
                # opacity 减小时向背景色混合，模拟淡出效果（修复暗色主题闪白）
                bg = theme_manager.current_theme.bg_container
                track_color = Color(
                    int(track_color.r * opacity + bg.r * (1 - opacity)),
                    int(track_color.g * opacity + bg.g * (1 - opacity)),
                    int(track_color.b * opacity + bg.b * (1 - opacity)),
                )

            track_rect = Rect(0, 0, self.width, self.height)
            context.draw_rectangle(
                track_rect, fill_color=track_color, border_color=None, radius=theme_manager.current_theme.border_radius_sm
            )

        thumb_color = self._get_thumb_color()
        if opacity < 1.0:
            # opacity 减小时向背景色混合，模拟淡出效果
            bg = theme_manager.current_theme.bg_container
            thumb_color = Color(
                int(thumb_color.r * opacity + bg.r * (1 - opacity)),
                int(thumb_color.g * opacity + bg.g * (1 - opacity)),
                int(thumb_color.b * opacity + bg.b * (1 - opacity)),
            )

        # 滑块用局部坐标：thumb_rect 已是相对滚动条原点的偏移
        thumb_render_rect = Rect(
            self.thumb_rect.x, self.thumb_rect.y, self.thumb_rect.width, self.thumb_rect.height
        )
        context.draw_rectangle(
            thumb_render_rect, fill_color=thumb_color, border_color=None, radius=self.fixed_size // 2
        )

    def _hit_test_thumb(self, local_x: float, local_y: float) -> bool:
        return (
            self.thumb_rect.x <= local_x < self.thumb_rect.x + self.thumb_rect.width
            and self.thumb_rect.y <= local_y < self.thumb_rect.y + self.thumb_rect.height
        )

    def _hit_test_track(self, local_x: float, local_y: float) -> bool:
        return 0 <= local_x < self.width and 0 <= local_y < self.height

    def _on_mouse_down(self, event):
        from ...core.events import MouseInputEvent

        if not isinstance(event, MouseInputEvent):
            return

        if self._mode == ScrollbarMode.NEVER:
            return

        if not self.is_dragging:
            if not self.hit_test(event.mouse.x, event.mouse.y):
                if self.track_hovered:
                    self.track_hovered = False
                    self.request_repaint()
                return

        local_x, local_y = event.local_x, event.local_y
        thumb_hit = self._hit_test_thumb(local_x, local_y)
        track_hit = self._hit_test_track(local_x, local_y)

        if thumb_hit:
            self.is_dragging = True
            window = self.get_root_window()
            if window:
                window.focus_manager.request_mouse_capture(self)
            self.drag_start_offset = self.scroll_offset
            if self._orientation == ScrollDirection.VERTICAL:
                self.drag_start_pos = local_y
            else:
                self.drag_start_pos = local_x
            event.stop_propagation()
        elif track_hit:
            self._scroll_to_position(local_x, local_y)
            event.stop_propagation()

    def _on_mouse_up(self, event):
        from ...core.events import MouseInputEvent

        if not isinstance(event, MouseInputEvent):
            return

        if self.is_dragging:
            self.is_dragging = False
            window = self.get_root_window()
            if window:
                window.focus_manager.release_mouse_capture(self)
            event.stop_propagation()

    def _on_mouse_move(self, event):
        from ...core.events import MouseInputEvent

        if not isinstance(event, MouseInputEvent):
            return

        if self._mode == ScrollbarMode.NEVER:
            return

        local_x, local_y = event.local_x, event.local_y
        thumb_hit = self._hit_test_thumb(local_x, local_y)
        track_hit = self._hit_test_track(local_x, local_y)

        if self.is_dragging:
            if self._orientation == ScrollDirection.VERTICAL:
                track_height = self.saved_viewport_size if self.saved_viewport_size > 0 else self.height
                thumb_height = self.thumb_rect.height
                available_track = track_height - thumb_height

                if available_track > 0 and self.max_scroll > 0:
                    delta = local_y - self.drag_start_pos
                    scroll_ratio = delta / available_track
                    new_offset = int(self.drag_start_offset + scroll_ratio * self.max_scroll)
                    new_offset = max(0, min(new_offset, self.max_scroll))

                    if new_offset != self.scroll_offset:
                        self.scroll_offset = new_offset

                    if self.on_scroll:
                        self.on_scroll(new_offset)
            else:
                track_width = self.saved_viewport_size if self.saved_viewport_size > 0 else self.width
                thumb_width = self.thumb_rect.width
                available_track = track_width - thumb_width

                if available_track > 0 and self.max_scroll > 0:
                    delta = local_x - self.drag_start_pos
                    scroll_ratio = delta / available_track
                    new_offset = int(self.drag_start_offset + scroll_ratio * self.max_scroll)
                    new_offset = max(0, min(new_offset, self.max_scroll))

                    if self.on_scroll:
                        self.on_scroll(new_offset)

            event.stop_propagation()
        else:
            was_hovered = self.hovered
            was_track_hovered = self.track_hovered
            self.hovered = thumb_hit
            self.track_hovered = track_hit
            if was_hovered != self.hovered or was_track_hovered != self.track_hovered:
                self.request_repaint()

    def _on_mouse_leave(self, event):
        changed = False
        if self.hovered:
            self.hovered = False
            changed = True
        if self.track_hovered:
            self.track_hovered = False
            changed = True
        if changed:
            self.request_repaint()

    def _on_mouse_wheel(self, event):
        from ...core.events import MouseInputEvent

        if not isinstance(event, MouseInputEvent):
            return

        if self._mode == ScrollbarMode.NEVER:
            return

        mouse_data = event.get_data()

        if self.max_scroll > 0:
            delta = mouse_data.wheel_delta if hasattr(mouse_data, "wheel_delta") else 0
            if self._orientation == ScrollDirection.HORIZONTAL:
                delta = mouse_data.wheel_delta_horizontal if hasattr(mouse_data, "wheel_delta_horizontal") else delta

            if delta != 0:
                scroll_distance = int(delta / 120 * 40)
                new_offset = self.scroll_offset - scroll_distance
                new_offset = max(0, min(new_offset, self.max_scroll))

                if new_offset != self.scroll_offset:
                    self.scroll_offset = new_offset
                    self._update_thumb_rect()
                    self.notify_scroll_active()
                    if self.on_scroll:
                        self.on_scroll(new_offset)
                    self.request_repaint()
                event.stop_propagation()

    def _scroll_to_position(self, x: float, y: float):
        if self._orientation == ScrollDirection.VERTICAL:
            track_height = (
                self.saved_viewport_size if self.saved_viewport_size > 0 else self.height
            ) - self.thumb_rect.height
            if track_height > 0:
                scroll_ratio = y / track_height
                new_offset = int(scroll_ratio * self.max_scroll)
                new_offset = max(0, min(new_offset, self.max_scroll))
                if self.on_scroll:
                    self.on_scroll(new_offset)
        else:
            track_width = (
                self.saved_viewport_size if self.saved_viewport_size > 0 else self.width
            ) - self.thumb_rect.width
            if track_width > 0:
                scroll_ratio = x / track_width
                new_offset = int(scroll_ratio * self.max_scroll)
                new_offset = max(0, min(new_offset, self.max_scroll))
                if self.on_scroll:
                    self.on_scroll(new_offset)

    def update_scroll_state(self, scroll_offset: int, max_scroll: int, viewport_size: int, content_size: int):
        self.scroll_offset = scroll_offset
        self.max_scroll = max_scroll
        self.viewport_size = viewport_size
        self.content_size = content_size
        self.saved_viewport_size = viewport_size

        self._update_thumb_rect()
