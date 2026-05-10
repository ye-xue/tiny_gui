"""
ListView 布局组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from ..enums import ScrollDirection, ScrollPhysics, ScrollbarMode


class ListView(Component):
    """列表布局（Flutter ListView）

    可滚动的列表容器，子组件按垂直方向排列。

    Args:
        children: 子组件列表
        spacing: 子组件间距
        padding: 内边距
        scroll_direction: 滚动方向
        physics: 滚动物理效果
        scrollbar_mode: 滚动条显示模式
            - ALWAYS: 始终显示滑块 + 轨道
            - AUTO: 滚动时显示，停止后自动隐藏
            - HOVER: 鼠标悬停在滚动区域时显示
            - THUMB_ONLY: 只显示滑块，不显示轨道（默认）
            - NEVER: 完全不显示
    """

    def __init__(self, spacing: int = 0, padding: int = 0,
                 scroll_direction: Union[ScrollDirection, str] = ScrollDirection.VERTICAL,
                 physics: Union[ScrollPhysics, str] = ScrollPhysics.CLAMPING,
                 scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
                 child: Component = None,
                 children: List[Component] = None):
        super().__init__()
        self.spacing = spacing
        self.padding = padding
        self._scroll_direction = self.convert_enum(scroll_direction, ScrollDirection)
        self._physics = self.convert_enum(physics, ScrollPhysics)
        self._scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)

        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_size = 0

        self.scrollbar = None
        if self._scrollbar_mode != ScrollbarMode.NEVER:
            from ..scrollbar import Scrollbar
            self.scrollbar = Scrollbar(
                orientation=self._scroll_direction,
                mode=self._scrollbar_mode,
                on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        if child is not None:
            self.add_child(child)
        elif children:
            for c in children:
                self.add_child(c)

    @property
    def scroll_direction(self) -> ScrollDirection:
        return self._scroll_direction

    @scroll_direction.setter
    def scroll_direction(self, value: Union[ScrollDirection, str]):
        self._scroll_direction = self.convert_enum(value, ScrollDirection)

    @property
    def physics(self) -> ScrollPhysics:
        return self._physics

    @physics.setter
    def physics(self, value: Union[ScrollPhysics, str]):
        self._physics = self.convert_enum(value, ScrollPhysics)

    @property
    def scrollbar_mode(self) -> ScrollbarMode:
        return self._scrollbar_mode

    @scrollbar_mode.setter
    def scrollbar_mode(self, value: Union[ScrollbarMode, str]):
        self._scrollbar_mode = self.convert_enum(value, ScrollbarMode)
        if self.scrollbar:
            self.scrollbar.mode = self._scrollbar_mode

    def get_preferred_size(self) -> Tuple[int, int]:
        if not self._children:
            return (100, 50)

        if self._scroll_direction == ScrollDirection.VERTICAL:
            max_width = 0
            total_height = 0
            for child in self._children:
                w, h = child.get_preferred_size()
                max_width = max(max_width, w)
                total_height += h + self.spacing
            total_height += self.padding * 2 - self.spacing
            return (max_width + self.padding * 2, total_height)
        else:
            max_height = 0
            total_width = 0
            for child in self._children:
                w, h = child.get_preferred_size()
                total_width += w + self.spacing
                max_height = max(max_height, h)
            total_width += self.padding * 2 - self.spacing
            return (total_width, max_height + self.padding * 2)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            result = constraints.constrain(0, 0)
            return result

        if self._scroll_direction == ScrollDirection.VERTICAL:
            current_y = self.padding
            max_child_width = 0

            scrollbar_width = 0
            if self.scrollbar:
                scrollbar_width = self.scrollbar.fixed_size

            available_width = max(
                0, constraints.max_width - 2 * self.padding - scrollbar_width)

            for child in self._children:
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=max(0, available_width),
                    min_height=0,
                    max_height=float('inf')
                )

                child_width, child_height = child.layout(child_constraints)

                if child_width == float('inf'):
                    child_width = int(constraints.max_width - 2 * self.padding)
                if child_height == float('inf'):
                    child_height = 100

                child.set_bounds_internal(
                    self.padding, current_y - self.scroll_offset, child_width, child_height)

                max_child_width = max(max_child_width, child_width)
                current_y += child_height + self.spacing

            total_height = current_y - self.spacing + self.padding
            total_width = max_child_width + 2 * self.padding + scrollbar_width

            self._content_size = total_height
            if constraints.max_height != float('inf'):
                viewport_height = int(constraints.max_height)
            else:
                viewport_height = total_height

            if constraints.max_width != float('inf'):
                viewport_width = int(constraints.max_width)
            else:
                viewport_width = int(max_child_width + 2 * self.padding)

            self.max_scroll = max(0, total_height - viewport_height)

            if self._physics == ScrollPhysics.CLAMPING:
                self.scroll_offset = max(
                    0, min(self.scroll_offset, self.max_scroll))

            if self.scrollbar:
                self.scrollbar.update_scroll_state(
                    self.scroll_offset,
                    self.max_scroll,
                    viewport_height,
                    total_height
                )
                scrollbar_x = viewport_width - scrollbar_width
                self.scrollbar.set_bounds_internal(
                    scrollbar_x, 0, scrollbar_width, viewport_height)

            result = constraints.constrain(viewport_width, viewport_height)
            return result
        else:
            current_x = self.padding
            max_child_height = 0

            scrollbar_reserve_height = 0
            if self.scrollbar:
                scrollbar_reserve_height = self.scrollbar.fixed_size

            for child in self._children:
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=float('inf'),
                    min_height=0,
                    max_height=constraints.max_height - 2 * self.padding - scrollbar_reserve_height
                )

                child_width, child_height = child.layout(child_constraints)

                if child_width == float('inf'):
                    child_width = 100
                if child_height == float('inf'):
                    child_height = int(
                        constraints.max_height - 2 * self.padding)

                child.set_bounds_internal(
                    current_x - self.scroll_offset, self.padding, child_width, child_height)

                max_child_height = max(max_child_height, child_height)
                current_x += child_width + self.spacing

            total_width = current_x - self.spacing + self.padding
            total_height = max_child_height + 2 * self.padding

            self._content_size = total_width
            viewport_width = constraints.max_width if constraints.max_width != float(
                'inf') else total_width
            self.max_scroll = max(0, total_width - viewport_width)

            if self._physics == ScrollPhysics.CLAMPING:
                self.scroll_offset = max(
                    0, min(self.scroll_offset, self.max_scroll))

            if self.scrollbar:
                self.scrollbar.update_scroll_state(
                    self.scroll_offset,
                    self.max_scroll,
                    viewport_width,
                    total_width
                )
                if constraints.max_height != float('inf'):
                    viewport_height = int(constraints.max_height)
                else:
                    viewport_height = int(max_child_height + 2 * self.padding)

                scrollbar_height = self.scrollbar.height
                scrollbar_y = viewport_height - scrollbar_height
                self.scrollbar.set_bounds_internal(
                    0, scrollbar_y, viewport_width, scrollbar_height)

                total_height += scrollbar_height

            result = constraints.constrain(viewport_width, total_height)
            return result

    def _handle_mouse_wheel(self, event):
        if hasattr(event, 'mouse') and event.mouse:
            if self._scroll_direction == ScrollDirection.VERTICAL:
                delta = event.mouse.wheel_delta if hasattr(
                    event.mouse, 'wheel_delta') else 0
            else:
                delta = event.mouse.wheel_delta_horizontal if hasattr(
                    event.mouse, 'wheel_delta_horizontal') else 0

            if delta != 0:
                scroll_distance = int(delta / 120 * 40)

                if self._scroll_direction == ScrollDirection.VERTICAL:
                    self.scroll_offset -= scroll_distance
                else:
                    self.scroll_offset += scroll_distance

                if self._physics == ScrollPhysics.CLAMPING:
                    self.scroll_offset = max(
                        0, min(self.scroll_offset, self.max_scroll))

                if self.scrollbar:
                    viewport_size = self.height if self._scroll_direction == ScrollDirection.VERTICAL else self.width
                    self.scrollbar.update_scroll_state(
                        self.scroll_offset,
                        self.max_scroll,
                        viewport_size,
                        self._content_size
                    )
                    self.scrollbar.notify_scroll_active()

                self.request_layout()
                self.request_repaint()
                self._emit_scroll_event()
                event.stop_propagation()
                return True

        return False

    def _on_scrollbar_scroll(self, offset: int):
        self.scroll_offset = offset
        if self.scrollbar:
            self.scrollbar.notify_scroll_active()
        self.request_layout()
        self._trigger_repaint()
        self._emit_scroll_event()

    def _emit_scroll_event(self):
        """发射 SCROLL 事件，通知外部组件内容发生了滚动"""
        from ...platform.events import EventType, ScrollEventType, ScrollEvent
        
        direction = "vertical" if self._scroll_direction == ScrollDirection.VERTICAL else "horizontal"
        scroll_data = ScrollEvent(
            scroll_offset=self.scroll_offset,
            max_scroll=self.max_scroll,
            viewport_size=self.height if self._scroll_direction == ScrollDirection.VERTICAL else self.width,
            content_size=self._content_size,
            direction=direction
        )
        event = ScrollEventType(EventType.SCROLL, scroll_data)
        event.target = self
        self.handle_event(event)

    def _trigger_repaint(self):
        window = self.get_root_window()
        if window and hasattr(window, 'wm') and window.hwnd:
            window.wm.invalidate_rect(window.hwnd)

    def render(self, context: IGraphicsContext):
        context.save_clip()
        context.clip_rect(
            self._absolute_x,
            self._absolute_y,
            self.width,
            self.height
        )

        for child in self._children:
            if child.visible and child != self.scrollbar:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y

                child_abs_y = child.y
                child_abs_x = child.x

                if self._scroll_direction == ScrollDirection.VERTICAL:
                    if child_abs_y + child.height < self._absolute_y or child_abs_y > self._absolute_y + self.height:
                        child.x, child.y = orig_x, orig_y
                        continue
                else:
                    if child_abs_x + child.width < self._absolute_x or child_abs_x > self._absolute_x + self.width:
                        child.x, child.y = orig_x, orig_y
                        continue

                child.render(context)
                child.x, child.y = orig_x, orig_y

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            orig_x, orig_y = self.scrollbar.x, self.scrollbar.y
            self.scrollbar.x = self.x + orig_x
            self.scrollbar.y = self.y + orig_y
            self.scrollbar.render(context)
            self.scrollbar.x, self.scrollbar.y = orig_x, orig_y

    def handle_event(self, event) -> bool:
        from ...platform.events import EventType, MouseEventType

        if not isinstance(event, MouseEventType):
            return False

        mouse_data = event.get_data()
        if not mouse_data:
            return False

        if event.type == EventType.MOUSE_WHEEL:
            if self.hit_test(mouse_data.x, mouse_data.y):
                return self._handle_mouse_wheel(event)
            return False

        return False
