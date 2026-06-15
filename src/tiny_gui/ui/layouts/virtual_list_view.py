"""
VirtualListView 虚拟滚动列表组件
仅创建和布局可见区域的子组件，适用于大数据量场景

对外接口类似 VTable：
    VirtualListView(
        row_count=10000,
        row_height=40,
        row_builder=lambda i: Text(f"Item {i}"),
    )
"""

import logging
from typing import List, Optional, Tuple, Union, Callable
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...platform.events import EventType
from ..enums import ScrollDirection, ScrollPhysics, ScrollbarMode
from .scrollbar import Scrollbar

logger = logging.getLogger('tiny_gui')


class VirtualScrollController:
    """虚拟滚动控制器

    用于程序化控制 VirtualListView 的滚动位置，以及监听滚动事件。

    用法:
        controller = VirtualScrollController()
        list_view = VirtualListView(row_count=1000, row_height=40,
                                     row_builder=..., controller=controller)

        controller.jump_to(100)       # 跳转到偏移 100
        controller.animate_to(200)     # 动画滚动到偏移 200

        controller.on_scroll(lambda offset: print(f"scrolled to {offset}"))
    """

    def __init__(self):
        self._component: Optional['VirtualListView'] = None
        self._scroll_listeners: List[Callable] = []

    def _attach(self, component: 'VirtualListView'):
        self._component = component

    def _detach(self):
        self._component = None

    @property
    def offset(self) -> float:
        if self._component is None:
            return 0
        return self._component.scroll_offset

    @property
    def max_scroll_extent(self) -> float:
        if self._component is None:
            return 0
        return self._component.max_scroll

    @property
    def has_clients(self) -> bool:
        return self._component is not None

    def jump_to(self, offset: float):
        if self._component is None:
            return
        self._component.scroll_offset = max(0, min(offset, self._component.max_scroll))
        self._component.request_layout()
        self._component.request_repaint()
        self._notify_listeners()

    def animate_to(self, offset: float):
        self.jump_to(offset)

    def scroll_to_start(self):
        self.jump_to(0)

    def scroll_to_end(self):
        if self._component is None:
            return
        self.jump_to(self._component.max_scroll)

    def on_scroll(self, listener: Callable[[float], None]):
        self._scroll_listeners.append(listener)

    def remove_scroll_listener(self, listener: Callable[[float], None]):
        if listener in self._scroll_listeners:
            self._scroll_listeners.remove(listener)

    def _notify_listeners(self):
        offset = self.offset
        for listener in self._scroll_listeners:
            try:
                listener(offset)
            except Exception:
                logger.warning("VirtualScrollController scroll listener 异常", exc_info=True)


class VirtualListView(Component):
    """虚拟滚动列表组件

    仅创建和布局可见区域的子组件，适用于大数据量场景。

    对外接口类似 VTable：
        VirtualListView(
            row_count=10000,
            row_height=40,
            row_builder=lambda i: Text(f"Item {i}"),
        )

    也支持可变行高（通过 estimated_row_height + 高度缓存）：
        VirtualListView(
            row_count=10000,
            row_builder=lambda i: Container(height=30 + i % 3 * 20, ...),
            estimated_row_height=40,
        )
    """

    def __init__(self,
                 row_count: int = 0,
                 row_builder: Callable[[int], Component] = None,
                 row_height: float = None,
                 estimated_row_height: float = 40,
                 spacing: int = 0,
                 padding: int = 0,
                 scroll_direction: Union[ScrollDirection, str] = ScrollDirection.VERTICAL,
                 physics: Union[ScrollPhysics, str] = ScrollPhysics.CLAMPING,
                 scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
                 controller: VirtualScrollController = None,
                 key=None):
        super().__init__(key=key)
        self._row_count = row_count
        self._row_builder = row_builder
        self._fixed_row_height = row_height
        self._estimated_row_height = estimated_row_height if row_height is None else row_height
        self._spacing = spacing
        self._padding = padding
        self._scroll_direction = self.convert_enum(scroll_direction, ScrollDirection)
        self._physics = self.convert_enum(physics, ScrollPhysics)
        self._scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)
        self._controller = controller

        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_size = 0

        # 虚拟滚动状态
        self._height_cache: dict = {}
        self._visible_items: dict = {}
        self._buffer_count = 5

        self.scrollbar = None
        if self._scrollbar_mode != ScrollbarMode.NEVER:
            self.scrollbar = Scrollbar(
                orientation=self._scroll_direction,
                mode=self._scrollbar_mode,
                on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

        if self._controller is not None:
            self._controller._attach(self)

    # ===== 属性 =====

    @property
    def row_count(self) -> int:
        return self._row_count

    @row_count.setter
    def row_count(self, value: int):
        self._row_count = value
        self._height_cache.clear()
        self._visible_items.clear()
        self.scroll_offset = 0
        self.request_layout()

    @property
    def row_builder(self) -> Callable:
        return self._row_builder

    @row_builder.setter
    def row_builder(self, value: Callable):
        self._row_builder = value
        self._height_cache.clear()
        self._visible_items.clear()
        self.request_layout()

    @property
    def row_height(self) -> Optional[float]:
        return self._fixed_row_height

    @row_height.setter
    def row_height(self, value: Optional[float]):
        self._fixed_row_height = value
        if value is not None:
            self._estimated_row_height = value
        self._height_cache.clear()
        self.request_layout()

    @property
    def estimated_row_height(self) -> float:
        return self._estimated_row_height

    @estimated_row_height.setter
    def estimated_row_height(self, value: float):
        self._estimated_row_height = value
        self.request_layout()

    @property
    def spacing(self) -> int:
        return self._spacing

    @spacing.setter
    def spacing(self, value: int):
        self._spacing = value
        self.request_layout()

    @property
    def padding(self) -> int:
        return self._padding

    @padding.setter
    def padding(self, value: int):
        self._padding = value
        self.request_layout()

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

    @property
    def controller(self) -> Optional[VirtualScrollController]:
        return self._controller

    @controller.setter
    def controller(self, value: Optional[VirtualScrollController]):
        if self._controller is not None:
            self._controller._detach()
        self._controller = value
        if self._controller is not None:
            self._controller._attach(self)
        self.request_layout()

    @property
    def virtual_children(self) -> list:
        return list(self._visible_items.values())

    # ===== 内部方法 =====

    def _get_item_height(self, index: int) -> float:
        if (cached := self._height_cache.get(index)) is not None:
            return cached
        if self._fixed_row_height is not None:
            return self._fixed_row_height
        return self._estimated_row_height

    def _calculate_total_height(self) -> float:
        if self._row_count == 0:
            return 0
        total = self._padding * 2
        for i in range(self._row_count):
            total += self._get_item_height(i)
            if i < self._row_count - 1:
                total += self._spacing
        return total

    def _calculate_total_width(self) -> float:
        total = self._padding * 2
        for i in range(self._row_count):
            total += self._get_item_height(i)
            if i < self._row_count - 1:
                total += self._spacing
        return total

    def _find_visible_range_vertical(self, viewport_height: float) -> Tuple[int, int]:
        if self._row_count == 0:
            return (0, 0)

        # 固定行高快速路径
        if self._fixed_row_height is not None:
            rh = self._fixed_row_height
            step = rh + self._spacing
            start_index = max(0, int(self.scroll_offset / step) - self._buffer_count)
            visible_count = int(viewport_height / step) + 2 * self._buffer_count + 1
            end_index = min(self._row_count - 1, start_index + visible_count)
            return (start_index, end_index)

        start_index = 0
        y = self._padding
        for i in range(self._row_count):
            item_h = self._get_item_height(i)
            item_bottom = y + item_h
            if item_bottom > self.scroll_offset:
                start_index = max(0, i - self._buffer_count)
                break
            y += item_h + self._spacing
        else:
            start_index = max(0, self._row_count - 1 - self._buffer_count)

        end_index = start_index
        y = self._padding
        for i in range(start_index):
            y += self._get_item_height(i) + self._spacing
        for i in range(start_index, self._row_count):
            item_h = self._get_item_height(i)
            item_top = y
            if item_top > self.scroll_offset + viewport_height:
                end_index = min(self._row_count - 1, i + self._buffer_count)
                break
            y += item_h + self._spacing
            end_index = i
        else:
            end_index = self._row_count - 1

        end_index = min(end_index + self._buffer_count, self._row_count - 1)
        return (start_index, end_index)

    def _find_visible_range_horizontal(self, viewport_width: float) -> Tuple[int, int]:
        if self._row_count == 0:
            return (0, 0)

        if self._fixed_row_height is not None:
            rw = self._fixed_row_height
            step = rw + self._spacing
            start_index = max(0, int(self.scroll_offset / step) - self._buffer_count)
            visible_count = int(viewport_width / step) + 2 * self._buffer_count + 1
            end_index = min(self._row_count - 1, start_index + visible_count)
            return (start_index, end_index)

        start_index = 0
        x = self._padding
        for i in range(self._row_count):
            item_w = self._get_item_height(i)
            item_right = x + item_w
            if item_right > self.scroll_offset:
                start_index = max(0, i - self._buffer_count)
                break
            x += item_w + self._spacing
        else:
            start_index = max(0, self._row_count - 1 - self._buffer_count)

        end_index = start_index
        x = self._padding
        for i in range(start_index):
            x += self._get_item_height(i) + self._spacing
        for i in range(start_index, self._row_count):
            item_w = self._get_item_height(i)
            item_left = x
            if item_left > self.scroll_offset + viewport_width:
                end_index = min(self._row_count - 1, i + self._buffer_count)
                break
            x += item_w + self._spacing
            end_index = i
        else:
            end_index = self._row_count - 1

        end_index = min(end_index + self._buffer_count, self._row_count - 1)
        return (start_index, end_index)

    def _update_visible_items(self, start_index: int, end_index: int):
        new_indices = set(range(start_index, end_index + 1))
        current_indices = set(self._visible_items.keys())

        for idx in current_indices - new_indices:
            item = self._visible_items.pop(idx)
            if hasattr(item, 'unmount'):
                item.unmount()

        for idx in new_indices - current_indices:
            item = self._row_builder(idx)
            item.parent = self
            if self._is_mounted and hasattr(item, 'mount'):
                item.mount()
            self._visible_items[idx] = item

    # ===== 布局 =====

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._scroll_direction == ScrollDirection.VERTICAL:
            h = self._calculate_total_height()
            return (200, h)
        else:
            w = self._calculate_total_width()
            return (w, 200)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if self._row_count == 0:
            if self.scrollbar:
                self.scrollbar.update_scroll_state(0, 0, 0, 0)
            result = constraints.constrain(0, 0)
            self.width, self.height = result
            return result

        if self._scroll_direction == ScrollDirection.VERTICAL:
            return self._layout_vertical(constraints)
        else:
            return self._layout_horizontal(constraints)

    def _layout_vertical(self, constraints: BoxConstraints) -> Tuple[int, int]:
        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        available_width = max(0, constraints.max_width - 2 * self._padding - scrollbar_width)

        viewport_height = constraints.max_height if constraints.max_height != float('inf') else 600
        viewport_width = constraints.max_width if constraints.max_width != float('inf') else available_width + 2 * self._padding

        start_index, end_index = self._find_visible_range_vertical(viewport_height)
        self._update_visible_items(start_index, end_index)

        y = self._padding
        for i in range(start_index):
            y += self._get_item_height(i) + self._spacing

        max_child_width = 0
        for i in range(start_index, end_index + 1):
            if i not in self._visible_items:
                continue
            item = self._visible_items[i]

            child_constraints = BoxConstraints(
                min_width=0,
                max_width=max(0, available_width),
                min_height=0,
                max_height=float('inf')
            )

            child_width, child_height = item.layout(child_constraints)

            if child_width == float('inf'):
                child_width = int(available_width)
            if child_height == float('inf'):
                child_height = int(self._estimated_row_height)

            self._height_cache[i] = child_height

            item.set_bounds_internal(
                self._padding, y - self.scroll_offset, child_width, child_height)

            max_child_width = max(max_child_width, child_width)
            y += child_height + self._spacing

        total_height = self._calculate_total_height()
        total_width = max_child_width + 2 * self._padding + scrollbar_width

        self._content_size = total_height
        self.max_scroll = max(0, total_height - viewport_height)

        if self._physics == ScrollPhysics.CLAMPING:
            self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(
                self.scroll_offset, self.max_scroll, viewport_height, total_height)
            scrollbar_x = viewport_width - scrollbar_width
            self.scrollbar.set_bounds_internal(
                scrollbar_x, 0, scrollbar_width, viewport_height)

        result = constraints.constrain(viewport_width, viewport_height)
        self.width, self.height = result
        return result

    def _layout_horizontal(self, constraints: BoxConstraints) -> Tuple[int, int]:
        scrollbar_reserve_height = 0
        if self.scrollbar:
            scrollbar_reserve_height = self.scrollbar.fixed_size

        viewport_width = constraints.max_width if constraints.max_width != float('inf') else 600
        viewport_height = constraints.max_height if constraints.max_height != float('inf') else 200

        start_index, end_index = self._find_visible_range_horizontal(viewport_width)
        self._update_visible_items(start_index, end_index)

        x = self._padding
        for i in range(start_index):
            x += self._get_item_height(i) + self._spacing

        max_child_height = 0
        for i in range(start_index, end_index + 1):
            if i not in self._visible_items:
                continue
            item = self._visible_items[i]

            child_constraints = BoxConstraints(
                min_width=0,
                max_width=float('inf'),
                min_height=0,
                max_height=max(0, viewport_height - 2 * self._padding - scrollbar_reserve_height)
            )

            child_width, child_height = item.layout(child_constraints)

            if child_width == float('inf'):
                child_width = 100
            if child_height == float('inf'):
                child_height = int(viewport_height - 2 * self._padding)

            self._height_cache[i] = child_width

            item.set_bounds_internal(
                x - self.scroll_offset, self._padding, child_width, child_height)

            max_child_height = max(max_child_height, child_height)
            x += child_width + self._spacing

        total_width = self._calculate_total_width()
        total_height = max_child_height + 2 * self._padding

        self._content_size = total_width
        self.max_scroll = max(0, total_width - viewport_width)

        if self._physics == ScrollPhysics.CLAMPING:
            self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(
                self.scroll_offset, self.max_scroll, viewport_width, total_width)
            scrollbar_height = self.scrollbar.fixed_size
            scrollbar_y = viewport_height - scrollbar_height
            self.scrollbar.set_bounds_internal(
                0, scrollbar_y, viewport_width, scrollbar_height)
            total_height += scrollbar_height

        result = constraints.constrain(viewport_width, total_height)
        self.width, self.height = result
        return result

    # ===== 滚动处理 =====

    def _handle_mouse_wheel(self, event):
        if hasattr(event, 'mouse') and event.mouse:
            if self._scroll_direction == ScrollDirection.VERTICAL:
                delta = event.mouse.wheel_delta if hasattr(event.mouse, 'wheel_delta') else 0
            else:
                delta = event.mouse.wheel_delta_horizontal if hasattr(event.mouse, 'wheel_delta_horizontal') else 0

            if delta != 0:
                scroll_distance = int(delta / 120 * 40)

                if self._scroll_direction == ScrollDirection.VERTICAL:
                    self.scroll_offset -= scroll_distance
                else:
                    self.scroll_offset += scroll_distance

                if self._physics == ScrollPhysics.CLAMPING:
                    self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

                if self.scrollbar:
                    viewport_size = self.height if self._scroll_direction == ScrollDirection.VERTICAL else self.width
                    self.scrollbar.update_scroll_state(
                        self.scroll_offset, self.max_scroll, viewport_size, self._content_size)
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
        event.current_target = self
        if event.type in self._event_callbacks:
            try:
                self._event_callbacks[event.type](event)
            except Exception as e:
                logger.error("VirtualListView 事件回调处理异常: %s", e, exc_info=True)

        if self._controller is not None:
            self._controller._notify_listeners()

    def _trigger_repaint(self):
        window = self.get_root_window()
        if window and hasattr(window, 'wm') and window.hwnd:
            window.wm.invalidate_rect(window.hwnd)

    # ===== 渲染 =====

    def render(self, context: IGraphicsContext):
        context.save_clip()
        context.clip_rect(self.x, self.y, self.width, self.height)

        for idx in sorted(self._visible_items.keys()):
            item = self._visible_items[idx]
            if not item.visible:
                continue

            if self._scroll_direction == ScrollDirection.VERTICAL:
                if item.y + item.height < self.y or item.y > self.y + self.height:
                    continue
            else:
                if item.x + item.width < self.x or item.x > self.x + self.width:
                    continue

            item.render(context)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.render(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self.scrollbar and self.scrollbar.visible:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        for idx in reversed(sorted(self._visible_items.keys())):
            item = self._visible_items[idx]
            if not item.visible:
                continue
            child_x = x - item.offset_x
            child_y = y - item.offset_y
            result = item.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _handle_mouse_wheel_event(self, event):
        from ...platform.events import MouseEventType

        if not isinstance(event, MouseEventType):
            return

        mouse_data = event.get_data()
        if not mouse_data:
            return

        if self.hit_test(mouse_data.x, mouse_data.y):
            self._handle_mouse_wheel(event)
