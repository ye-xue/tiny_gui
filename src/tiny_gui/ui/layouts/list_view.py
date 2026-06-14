"""
ListView 布局组件 - 基于设计令牌系统
支持虚拟滚动（Virtual Scrolling），可高效渲染大量数据
"""

import logging
from typing import List, Optional, Tuple, Union, Callable
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from ..enums import ScrollDirection, ScrollPhysics, ScrollbarMode

logger = logging.getLogger('tiny_gui')


class ScrollController:
    """滚动控制器（Flutter ScrollController）

    用于程序化控制 ListView 的滚动位置，以及监听滚动事件。

    用法:
        controller = ScrollController()
        list_view = ListView(controller=controller, children=[...])

        # 程序化滚动
        controller.jump_to(100)       # 跳转到偏移 100
        controller.animate_to(200)     # 动画滚动到偏移 200（当前为同步跳转）

        # 监听滚动
        controller.on_scroll(lambda offset: print(f"scrolled to {offset}"))
    """

    def __init__(self):
        self._list_view: Optional['ListView'] = None
        self._scroll_listeners: List[Callable] = []

    def _attach(self, list_view: 'ListView'):
        """将控制器附加到 ListView"""
        self._list_view = list_view

    def _detach(self):
        """将控制器从 ListView 分离"""
        self._list_view = None

    @property
    def offset(self) -> float:
        """当前滚动偏移"""
        if self._list_view is None:
            return 0
        return self._list_view.scroll_offset

    @property
    def max_scroll_extent(self) -> float:
        """最大滚动范围"""
        if self._list_view is None:
            return 0
        return self._list_view.max_scroll

    @property
    def has_clients(self) -> bool:
        """是否有 ListView 附加"""
        return self._list_view is not None

    def jump_to(self, offset: float):
        """跳转到指定偏移位置

        Args:
            offset: 目标偏移值
        """
        if self._list_view is None:
            return
        self._list_view.scroll_offset = max(0, min(offset, self._list_view.max_scroll))
        self._list_view.request_layout()
        self._list_view.request_repaint()
        self._notify_listeners()

    def animate_to(self, offset: float):
        """滚动到指定偏移位置（当前实现为同步跳转）

        Args:
            offset: 目标偏移值
        """
        self.jump_to(offset)

    def scroll_to_start(self):
        """滚动到起始位置"""
        self.jump_to(0)

    def scroll_to_end(self):
        """滚动到末尾位置"""
        if self._list_view is None:
            return
        self.jump_to(self._list_view.max_scroll)

    def on_scroll(self, listener: Callable[[float], None]):
        """添加滚动监听器

        Args:
            listener: 回调函数，接收当前偏移值
        """
        self._scroll_listeners.append(listener)

    def remove_scroll_listener(self, listener: Callable[[float], None]):
        """移除滚动监听器"""
        if listener in self._scroll_listeners:
            self._scroll_listeners.remove(listener)

    def _notify_listeners(self):
        """通知所有监听器"""
        offset = self.offset
        for listener in self._scroll_listeners:
            try:
                listener(offset)
            except Exception:
                logger.warning("ListView scroll listener 异常", exc_info=True)


class ListView(Component):
    """列表布局（Flutter ListView）

    可滚动的列表容器，子组件按垂直方向排列。

    支持两种模式：
    1. 普通模式：传入 children 列表，所有子组件都会被创建和布局
    2. 虚拟滚动模式：传入 item_count + item_builder，仅创建和布局可见区域的子组件
    """

    def __init__(self, spacing: int = 0, padding: int = 0,
                 scroll_direction: Union[ScrollDirection, str] = ScrollDirection.VERTICAL,
                 physics: Union[ScrollPhysics, str] = ScrollPhysics.CLAMPING,
                 scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
                 shrink_wrap: bool = False,
                 controller: ScrollController = None,
                 child: Component = None,
                 children: List[Component] = None,
                 item_count: int = None,
                 item_builder: Callable[[int], Component] = None,
                 estimated_item_height: float = 40, key=None):
        super().__init__(key=key)
        self.spacing = spacing
        self.padding = padding
        self._scroll_direction = self.convert_enum(scroll_direction, ScrollDirection)
        self._physics = self.convert_enum(physics, ScrollPhysics)
        self._scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)
        self._shrink_wrap = shrink_wrap
        self._controller = controller

        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_size = 0

        self._virtual_mode = item_count is not None and item_builder is not None

        if self._virtual_mode:
            self._item_count = item_count
            self.item_builder = item_builder
            self.estimated_item_height = estimated_item_height
            self._height_cache: dict = {}
            self._visible_items: dict = {}
            self._buffer_count = 5
        else:
            self._item_count = 0
            self._item_builder = None
            self._estimated_item_height = estimated_item_height
            self._height_cache = {}
            self._visible_items = {}
            self._buffer_count = 5

        self.scrollbar = None
        if self._scrollbar_mode != ScrollbarMode.NEVER:
            from .scrollbar import Scrollbar
            self.scrollbar = Scrollbar(
                orientation=self._scroll_direction,
                mode=self._scrollbar_mode,
                on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        if not self._virtual_mode:
            if children:
                for c in children:
                    self.add_child(c)
            if child is not None:
                self.add_child(child)

        from ...platform.events import EventType
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

        # 附加 ScrollController
        if self._controller is not None:
            self._controller._attach(self)

    @classmethod
    def builder(cls, item_count: int, item_builder: Callable[[int], Component],
                estimated_item_height: float = 40, **kwargs) -> 'ListView':
        """创建虚拟滚动 ListView

        仅创建和布局可见区域内的子组件，适用于大数据量场景。

        Args:
            item_count: 数据项总数
            item_builder: 数据项构建器，接收索引返回 Component
            estimated_item_height: 估算项高度，用于滚动条比例计算
            **kwargs: 其他 ListView 参数（spacing, padding 等）

        Returns:
            ListView 实例（虚拟滚动模式）

        Example:
            list_view = ListView.builder(
                item_count=10000,
                item_builder=lambda i: Text(f"Item {i}"),
                estimated_item_height=40,
            )
        """
        return cls(item_count=item_count, item_builder=item_builder,
                   estimated_item_height=estimated_item_height, **kwargs)

    @property
    def virtual_children(self) -> list:
        if self._virtual_mode:
            return list(self._visible_items.values())
        return super().virtual_children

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
    def item_count(self) -> int:
        return self._item_count

    @item_count.setter
    def item_count(self, value: int):
        if not self._virtual_mode:
            return
        self._item_count = value
        self._height_cache.clear()
        self._visible_items.clear()
        self.scroll_offset = 0
        self.request_layout()

    @property
    def spacing(self) -> int:
        return self._spacing

    @spacing.setter
    def spacing(self, value: int):
        self._spacing = value

    @property
    def padding(self) -> int:
        return self._padding

    @padding.setter
    def padding(self, value: int):
        self._padding = value

    @property
    def item_builder(self):
        return self._item_builder

    @item_builder.setter
    def item_builder(self, value):
        self._item_builder = value
        self.request_layout()

    @property
    def estimated_item_height(self) -> int:
        return self._estimated_item_height

    @estimated_item_height.setter
    def estimated_item_height(self, value: int):
        self._estimated_item_height = value

    @property
    def shrink_wrap(self) -> bool:
        return self._shrink_wrap

    @shrink_wrap.setter
    def shrink_wrap(self, value: bool):
        self._shrink_wrap = value
        self.request_layout()

    @property
    def controller(self) -> Optional[ScrollController]:
        return self._controller

    @controller.setter
    def controller(self, value: Optional[ScrollController]):
        if self._controller is not None:
            self._controller._detach()
        self._controller = value
        if self._controller is not None:
            self._controller._attach(self)
        self.request_layout()

    def _get_item_height(self, index: int) -> float:
        if (cached := self._height_cache.get(index)) is not None:
            return cached
        return self._estimated_item_height

    def _calculate_total_height(self) -> float:
        if self._item_count == 0:
            return 0
        total = self.padding * 2
        for i in range(self._item_count):
            total += self._get_item_height(i)
            if i < self._item_count - 1:
                total += self.spacing
        return total

    def _calculate_total_width(self) -> float:
        total = self.padding * 2
        for i in range(self._item_count):
            total += self._get_item_height(i)
            if i < self._item_count - 1:
                total += self.spacing
        return total

    def _find_visible_range_vertical(self, viewport_height: float) -> Tuple[int, int]:
        if self._item_count == 0:
            return (0, 0)

        start_index = 0
        y = self.padding
        for i in range(self._item_count):
            item_h = self._get_item_height(i)
            item_bottom = y + item_h
            if item_bottom > self.scroll_offset:
                start_index = max(0, i - self._buffer_count)
                break
            y += item_h + self.spacing
        else:
            start_index = max(0, self._item_count - 1 - self._buffer_count)

        end_index = start_index
        y = self.padding
        for i in range(start_index):
            y += self._get_item_height(i) + self.spacing
        for i in range(start_index, self._item_count):
            item_h = self._get_item_height(i)
            item_top = y
            if item_top > self.scroll_offset + viewport_height:
                end_index = min(self._item_count - 1, i + self._buffer_count)
                break
            y += item_h + self.spacing
            end_index = i
        else:
            end_index = self._item_count - 1

        end_index = min(end_index + self._buffer_count, self._item_count - 1)
        return (start_index, end_index)

    def _find_visible_range_horizontal(self, viewport_width: float) -> Tuple[int, int]:
        if self._item_count == 0:
            return (0, 0)

        start_index = 0
        x = self.padding
        for i in range(self._item_count):
            item_w = self._get_item_height(i)
            item_right = x + item_w
            if item_right > self.scroll_offset:
                start_index = max(0, i - self._buffer_count)
                break
            x += item_w + self.spacing
        else:
            start_index = max(0, self._item_count - 1 - self._buffer_count)

        end_index = start_index
        x = self.padding
        for i in range(start_index):
            x += self._get_item_height(i) + self.spacing
        for i in range(start_index, self._item_count):
            item_w = self._get_item_height(i)
            item_left = x
            if item_left > self.scroll_offset + viewport_width:
                end_index = min(self._item_count - 1, i + self._buffer_count)
                break
            x += item_w + self.spacing
            end_index = i
        else:
            end_index = self._item_count - 1

        end_index = min(end_index + self._buffer_count, self._item_count - 1)
        return (start_index, end_index)

    def _update_visible_items(self, start_index: int, end_index: int):
        new_indices = set(range(start_index, end_index + 1))
        current_indices = set(self._visible_items.keys())

        for idx in current_indices - new_indices:
            item = self._visible_items.pop(idx)
            if hasattr(item, 'unmount'):
                item.unmount()

        for idx in new_indices - current_indices:
            item = self._item_builder(idx)
            item.parent = self
            if self._is_mounted and hasattr(item, 'mount'):
                item.mount()
            self._visible_items[idx] = item

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._virtual_mode:
            if self._scroll_direction == ScrollDirection.VERTICAL:
                h = self._calculate_total_height()
                return (200, h)
            else:
                w = self._calculate_total_width()
                return (w, 200)

        if not self._children:
            return (0, 0)

        if self._scroll_direction == ScrollDirection.VERTICAL:
            max_width = 0
            total_height = 0
            for child in self._children:
                if child == self.scrollbar:
                    continue
                w, h = child.get_preferred_size()
                max_width = max(max_width, w)
                total_height += h + self.spacing
            total_height += self.padding * 2 - self.spacing
            return (max_width + self.padding * 2, total_height)
        else:
            max_height = 0
            total_width = 0
            for child in self._children:
                if child == self.scrollbar:
                    continue
                w, h = child.get_preferred_size()
                total_width += w + self.spacing
                max_height = max(max_height, h)
            total_width += self.padding * 2 - self.spacing
            return (total_width, max_height + self.padding * 2)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if self._virtual_mode:
            return self._layout_virtual(constraints)
        return self._layout_normal(constraints)

    def _layout_virtual(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if self._item_count == 0:
            if self.scrollbar:
                self.scrollbar.update_scroll_state(0, 0, 0, 0)
            result = constraints.constrain(0, 0)
            return result

        if self._scroll_direction == ScrollDirection.VERTICAL:
            return self._layout_virtual_vertical(constraints)
        else:
            return self._layout_virtual_horizontal(constraints)

    def _layout_virtual_vertical(self, constraints: BoxConstraints) -> Tuple[int, int]:
        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        available_width = max(0, constraints.max_width - 2 * self.padding - scrollbar_width)

        viewport_height = constraints.max_height if constraints.max_height != float('inf') else 600
        viewport_width = constraints.max_width if constraints.max_width != float('inf') else available_width + 2 * self.padding

        start_index, end_index = self._find_visible_range_vertical(viewport_height)
        self._update_visible_items(start_index, end_index)

        y = self.padding
        for i in range(start_index):
            y += self._get_item_height(i) + self.spacing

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
                child_height = int(self._estimated_item_height)

            self._height_cache[i] = child_height

            item.set_bounds_internal(
                self.padding, y - self.scroll_offset, child_width, child_height)

            max_child_width = max(max_child_width, child_width)
            y += child_height + self.spacing

        total_height = self._calculate_total_height()
        total_width = max_child_width + 2 * self.padding + scrollbar_width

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
        return result

    def _layout_virtual_horizontal(self, constraints: BoxConstraints) -> Tuple[int, int]:
        scrollbar_reserve_height = 0
        if self.scrollbar:
            scrollbar_reserve_height = self.scrollbar.fixed_size

        viewport_width = constraints.max_width if constraints.max_width != float('inf') else 600
        viewport_height = constraints.max_height if constraints.max_height != float('inf') else 200

        start_index, end_index = self._find_visible_range_horizontal(viewport_width)
        self._update_visible_items(start_index, end_index)

        x = self.padding
        for i in range(start_index):
            x += self._get_item_height(i) + self.spacing

        max_child_height = 0
        for i in range(start_index, end_index + 1):
            if i not in self._visible_items:
                continue
            item = self._visible_items[i]

            child_constraints = BoxConstraints(
                min_width=0,
                max_width=float('inf'),
                min_height=0,
                max_height=max(0, viewport_height - 2 * self.padding - scrollbar_reserve_height)
            )

            child_width, child_height = item.layout(child_constraints)

            if child_width == float('inf'):
                child_width = 100
            if child_height == float('inf'):
                child_height = int(viewport_height - 2 * self.padding)

            self._height_cache[i] = child_width

            item.set_bounds_internal(
                x - self.scroll_offset, self.padding, child_width, child_height)

            max_child_height = max(max_child_height, child_height)
            x += child_width + self.spacing

        total_width = self._calculate_total_width()
        total_height = max_child_height + 2 * self.padding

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
        return result

    def _layout_normal(self, constraints: BoxConstraints) -> Tuple[int, int]:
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
                if child == self.scrollbar:
                    continue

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

            # shrinkWrap: ListView 高度 = 内容高度，不滚动
            if self._shrink_wrap:
                viewport_height = total_height
                self.max_scroll = 0
                self.scroll_offset = 0
            else:
                self.max_scroll = max(0, total_height - viewport_height)

            if not self._shrink_wrap and self._physics == ScrollPhysics.CLAMPING:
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
                if child == self.scrollbar:
                    continue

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

            # shrinkWrap: ListView 宽度 = 内容宽度，不滚动
            if self._shrink_wrap:
                viewport_width = total_width
                self.max_scroll = 0
                self.scroll_offset = 0
            else:
                self.max_scroll = max(0, total_width - viewport_width)

            if not self._shrink_wrap and self._physics == ScrollPhysics.CLAMPING:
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

                scrollbar_height = self.scrollbar.fixed_size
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
                logger.error("ListView 事件回调处理异常: %s", e, exc_info=True)

        # 通知 ScrollController
        if self._controller is not None:
            self._controller._notify_listeners()

    def _trigger_repaint(self):
        window = self.get_root_window()
        if window and hasattr(window, 'wm') and window.hwnd:
            window.wm.invalidate_rect(window.hwnd)

    def render(self, context: IGraphicsContext):
        context.save_clip()
        context.clip_rect(
            self.x,
            self.y,
            self.width,
            self.height
        )

        if self._virtual_mode:
            self._render_virtual(context)
        else:
            self._render_normal(context)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.render(context)

    def _render_virtual(self, context: IGraphicsContext):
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

    def _render_normal(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible and child != self.scrollbar:
                if self._scroll_direction == ScrollDirection.VERTICAL:
                    if child.y + child.height < self.y or child.y > self.y + self.height:
                        continue
                else:
                    if child.x + child.width < self.x or child.x > self.x + self.width:
                        continue

                child.render(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self.scrollbar and self.scrollbar.visible:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        if self._virtual_mode:
            for idx in reversed(sorted(self._visible_items.keys())):
                item = self._visible_items[idx]
                if not item.visible:
                    continue
                child_x = x - item.offset_x
                child_y = y - item.offset_y
                result = item.find_component_at(child_x, child_y)
                if result:
                    return result
        else:
            for child in reversed(self.all_children):
                if not child.visible:
                    continue
                if child == self.scrollbar:
                    continue
                child_x = x - child.offset_x
                child_y = y - child.offset_y
                result = child.find_component_at(child_x, child_y)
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
