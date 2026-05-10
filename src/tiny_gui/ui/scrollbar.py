"""
滚动条组件
提供可视化的滚动条UI
"""

from typing import Optional, Callable, Union
from ..ui.core import Component, BoxConstraints
from ..platform.rendering import IGraphicsContext, Rect, Color, Font
from ..theme import DesignTokens
from .enums import ScrollDirection


class Scrollbar(Component):
    """滚动条组件

    显示当前滚动位置和可滚动范围。
    支持鼠标拖拽滚动。

    Args:
        orientation: 方向 ('vertical' 或 'horizontal')
        scroll_offset: 当前滚动偏移量
        max_scroll: 最大滚动值
        viewport_size: 视口大小
        content_size: 内容总大小
        on_scroll: 滚动回调函数 callback(offset)
    """

    def __init__(self,
                 orientation: Union[ScrollDirection, str] = ScrollDirection.VERTICAL,
                 scroll_offset: int = 0,
                 max_scroll: int = 0,
                 viewport_size: int = 0,
                 content_size: int = 0,
                 on_scroll: Optional[Callable[[int], None]] = None):
        super().__init__()
        self._orientation = ScrollDirection.VERTICAL
        self.orientation = orientation
        self.scroll_offset = scroll_offset
        self.max_scroll = max_scroll
        self.viewport_size = viewport_size
        self.content_size = content_size
        self.on_scroll = on_scroll

        # 滚动条状态
        self.thumb_rect = Rect(0, 0, 0, 0)
        self.is_dragging = False
        self.drag_start_offset = 0
        self.drag_start_pos = 0

        self.saved_viewport_size = 0

        self.fixed_size = 12
        self.min_thumb_size = 20
        self.hovered = False

    @property
    def orientation(self) -> ScrollDirection:
        return self._orientation

    @orientation.setter
    def orientation(self, value: Union[ScrollDirection, str]):
        self._orientation = self.convert_enum(value, ScrollDirection)

    def get_preferred_size(self) -> tuple:
        if self._orientation == ScrollDirection.VERTICAL:
            return (self.fixed_size, 100)
        else:
            return (100, self.fixed_size)

    def layout(self, constraints: BoxConstraints) -> tuple:
        if self._orientation == ScrollDirection.VERTICAL:
            width = min(self.fixed_size, constraints.max_width)
            height = constraints.max_height if constraints.max_height != float('inf') else 100
        else:
            width = constraints.max_width if constraints.max_width != float('inf') else 100
            height = min(self.fixed_size, constraints.max_height)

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
            thumb_height = max(self.min_thumb_size, int(track_height * thumb_height_ratio))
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
            thumb_width = max(self.min_thumb_size, int(track_width * thumb_width_ratio))
            thumb_width = min(thumb_width, track_width)

            if self.max_scroll > 0:
                scroll_ratio = self.scroll_offset / self.max_scroll
                available_track = track_width - thumb_width
                thumb_x = int(scroll_ratio * available_track)
            else:
                thumb_x = 0

            thumb_y = 0
            self.thumb_rect = Rect(thumb_x, thumb_y, thumb_width, self.fixed_size)

    def render(self, context: IGraphicsContext):
        thumb_color = DesignTokens.colors.info
        thumb_hover_color = DesignTokens.colors.border_lighter
        thumb_active_color = DesignTokens.colors.primary

        if self.thumb_rect.width > 0 and self.thumb_rect.height > 0:
            if self.is_dragging:
                thumb_color_hex = thumb_active_color
            elif self.hovered:
                thumb_color_hex = thumb_hover_color
            else:
                thumb_color_hex = thumb_color

            thumb_rgb = DesignTokens.colors.to_rgb(thumb_color_hex) if isinstance(thumb_color_hex, str) else thumb_color_hex
            thumb_abs_rect = Rect(
                self.x + self.thumb_rect.x,
                self.y + self.thumb_rect.y,
                self.thumb_rect.width,
                self.thumb_rect.height
            )

            context.draw_rectangle(
                thumb_abs_rect,
                fill_color=Color.from_tuple(thumb_rgb),
                border_color=None,
                radius=6
            )

    def _hit_test_thumb(self, local_x: float, local_y: float) -> bool:
        return (self.thumb_rect.x <= local_x < self.thumb_rect.x + self.thumb_rect.width and
                self.thumb_rect.y <= local_y < self.thumb_rect.y + self.thumb_rect.height)

    def handle_event(self, event) -> bool:
        from ..platform.events import EventType, MouseEventType

        if not isinstance(event, MouseEventType):
            return False

        mouse_data = event.get_data()
        if not mouse_data:
            return False

        self.get_absolute_position()

        hit_result = self.hit_test(mouse_data.x, mouse_data.y)

        if not self.is_dragging:
            if not hit_result:
                return False

        local_x = mouse_data.x - self._absolute_x
        local_y = mouse_data.y - self._absolute_y
        thumb_hit = self._hit_test_thumb(local_x, local_y)

        if event.type == EventType.MOUSE_DOWN:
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
                return True
            else:
                self._scroll_to_position(local_x, local_y)
                return True

        elif event.type == EventType.MOUSE_UP:
            if self.is_dragging:
                self.is_dragging = False
                window = self.get_root_window()
                if window:
                    window.focus_manager.release_mouse_capture(self)
                return True

        elif event.type == EventType.MOUSE_MOVE:
            if self.is_dragging:
                if self._orientation == ScrollDirection.VERTICAL:
                    track_height = self.saved_viewport_size if self.saved_viewport_size > 0 else self.height
                    thumb_height = self.thumb_rect.height
                    available_track = track_height - thumb_height

                    if available_track > 0 and self.max_scroll > 0:
                        delta = local_y - self.drag_start_pos
                        scroll_ratio = delta / available_track
                        new_offset = self.drag_start_offset + int(scroll_ratio * self.max_scroll)
                        new_offset = max(0, min(new_offset, self.max_scroll))

                        if self.on_scroll:
                            self.on_scroll(new_offset)
                else:
                    track_width = self.saved_viewport_size if self.saved_viewport_size > 0 else self.width
                    thumb_width = self.thumb_rect.width
                    available_track = track_width - thumb_width

                    if available_track > 0 and self.max_scroll > 0:
                        delta = local_x - self.drag_start_pos
                        scroll_ratio = delta / available_track
                        new_offset = self.drag_start_offset + int(scroll_ratio * self.max_scroll)
                        new_offset = max(0, min(new_offset, self.max_scroll))

                        if self.on_scroll:
                            self.on_scroll(new_offset)

                return True
            else:
                was_hovered = self.hovered
                self.hovered = thumb_hit
                if was_hovered != self.hovered:
                    if hasattr(self, 'mark_render_dirty'):
                        self.mark_render_dirty()
                return self.hovered

        elif event.type == EventType.MOUSE_LEAVE:
            if self.hovered and hasattr(self, 'mark_render_dirty'):
                self.hovered = False
                self.mark_render_dirty()
            return True

        return False

    def _scroll_to_position(self, x: int, y: int):
        if self._orientation == ScrollDirection.VERTICAL:
            track_height = (self.saved_viewport_size if self.saved_viewport_size > 0 else self.height) - self.thumb_rect.height
            if track_height > 0:
                scroll_ratio = y / track_height
                new_offset = int(scroll_ratio * self.max_scroll)
                new_offset = max(0, min(new_offset, self.max_scroll))
                if self.on_scroll:
                    self.on_scroll(new_offset)
        else:
            track_width = (self.saved_viewport_size if self.saved_viewport_size > 0 else self.width) - self.thumb_rect.width
            if track_width > 0:
                scroll_ratio = x / track_width
                new_offset = int(scroll_ratio * self.max_scroll)
                new_offset = max(0, min(new_offset, self.max_scroll))
                if self.on_scroll:
                    self.on_scroll(new_offset)

    def update_scroll_state(self, scroll_offset: int, max_scroll: int,
                           viewport_size: int, content_size: int):
        self.scroll_offset = scroll_offset
        self.max_scroll = max_scroll
        self.viewport_size = viewport_size
        self.content_size = content_size
        self.saved_viewport_size = viewport_size

        self._update_thumb_rect()

        if hasattr(self, 'mark_layout_dirty'):
            self.request_layout()
        if hasattr(self, 'mark_render_dirty'):
            self.mark_render_dirty()