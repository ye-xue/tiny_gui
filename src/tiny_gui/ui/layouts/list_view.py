"""
ListView 布局组件 - 基于设计令牌系统
普通列表布局，所有子组件都会被创建和布局
"""

from typing import Callable, List, Optional, Tuple, Union

from ...core.logger import logger
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..enums import ScrollbarMode, ScrollDirection, ScrollPhysics


class ScrollController:
    """滚动控制器（Flutter ScrollController）

    用于程序化控制 ListView 的滚动位置，以及监听滚动事件。

    用法:
        controller = ScrollController()
        list_view = ListView(controller=controller, children=[...])

        # 程序化滚动
        controller.jump_to(100)
        controller.animate_to(200)

        # 监听滚动
        controller.on_scroll(lambda offset: print(f"scrolled to {offset}"))
    """

    def __init__(self):
        self._list_view: Optional["ListView"] = None
        self._scroll_listeners: List[Callable] = []

    def _attach(self, list_view: "ListView"):
        self._list_view = list_view

    def _detach(self):
        self._list_view = None

    @property
    def offset(self) -> float:
        if self._list_view is None:
            return 0
        return self._list_view.scroll_offset

    @property
    def max_scroll_extent(self) -> float:
        if self._list_view is None:
            return 0
        return self._list_view.max_scroll

    @property
    def has_clients(self) -> bool:
        return self._list_view is not None

    def jump_to(self, offset: float):
        if self._list_view is None:
            return
        self._list_view.scroll_offset = max(0.0, min(offset, self._list_view.max_scroll))
        self._list_view.request_layout()
        self._list_view.request_repaint()
        self._notify_listeners()

    def animate_to(self, offset: float):
        self.jump_to(offset)

    def scroll_to_start(self):
        self.jump_to(0)

    def scroll_to_end(self):
        if self._list_view is None:
            return
        self.jump_to(self._list_view.max_scroll)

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
                logger.warning("ListView scroll listener 异常", exc_info=True)


class ListView(Component):
    """列表布局（Flutter ListView）

    可滚动的列表容器，子组件按垂直方向排列。
    所有子组件都会被创建和布局。
    """

    def __init__(
        self,
        spacing: int = 0,
        padding: int = 0,
        scroll_direction: Union[ScrollDirection, str] = ScrollDirection.VERTICAL,
        physics: Union[ScrollPhysics, str] = ScrollPhysics.CLAMPING,
        scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        shrink_wrap: bool = False,
        controller: Optional[ScrollController] = None,
        child: Optional[Component] = None,
        children: Optional[List[Component]] = None,
        key=None,
    ):
        # scrollbar_mode setter 访问 self.scrollbar，controller setter 访问 self._controller，必须前置初始化
        self.scrollbar = None
        self._controller = None

        super().__init__(key=key)

        # 纯内部状态（无 property）
        self.scroll_offset: float = 0
        self.max_scroll: float = 0
        self._content_size: float = 0

        # property 参数走 setter（controller setter 自动 _attach，无需末尾重复 _attach）
        self.spacing = spacing
        self.padding = padding
        self.scroll_direction = self.convert_enum(scroll_direction, ScrollDirection)
        self.physics = self.convert_enum(physics, ScrollPhysics)
        self.scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)
        self.shrink_wrap = shrink_wrap
        self.controller = controller

        if self._scrollbar_mode != ScrollbarMode.NEVER:
            from .scrollbar import Scrollbar

            self.scrollbar = Scrollbar(
                orientation=self._scroll_direction, mode=self._scrollbar_mode, on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        if children:
            for c in children:
                self.add_child(c)
        if child is not None:
            self.add_child(child)

        from ...core.events import EventType

        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

    @property
    def scroll_direction(self) -> ScrollDirection:
        return self._scroll_direction

    @scroll_direction.setter
    def scroll_direction(self, value: Union[ScrollDirection, str]):
        self._scroll_direction = self.convert_enum(value, ScrollDirection)
        self.request_layout()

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

    def get_preferred_size(self) -> Tuple[float, float]:
        # 忽略隐藏的子组件：只对可见元素计算尺寸
        children = [c for c in self._children if c.visible]
        if not children:
            return (0.0, 0.0)

        if self._scroll_direction == ScrollDirection.VERTICAL:
            max_width = 0.0
            total_height = 0.0
            for child in children:
                if child == self.scrollbar:
                    continue
                w, h = child.get_preferred_size()
                max_width = max(max_width, w)
                total_height += h + self._spacing
            total_height += self._padding * 2 - self._spacing
            return (max_width + self._padding * 2, total_height)
        else:
            max_height = 0.0
            total_width = 0.0
            for child in children:
                if child == self.scrollbar:
                    continue
                w, h = child.get_preferred_size()
                total_width += w + self._spacing
                max_height = max(max_height, h)
            total_width += self._padding * 2 - self._spacing
            return (total_width, max_height + self._padding * 2)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._children:
            result = constraints.constrain(0, 0)
            self.width, self.height = result
            return result

        if self._scroll_direction == ScrollDirection.VERTICAL:
            return self._layout_vertical(constraints)
        else:
            return self._layout_horizontal(constraints)

    def _layout_vertical(self, constraints: BoxConstraints) -> Tuple[float, float]:
        current_y = float(self._padding)
        max_child_width = 0.0
        visible_count = 0

        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        available_width = max(0, constraints.max_width - 2 * self._padding - scrollbar_width)

        for child in self._children:
            if child == self.scrollbar:
                continue
            # 忽略隐藏的子组件：不占位、不计入间距
            if not child.visible:
                continue

            child_constraints = BoxConstraints(
                min_width=0, max_width=max(0, available_width), min_height=0, max_height=float("inf")
            )

            child_width, child_height = child.layout(child_constraints)

            if child_width == float("inf"):
                child_width = int(constraints.max_width - 2 * self._padding)
            if child_height == float("inf"):
                child_height = 100

            child.set_bounds_internal(self._padding, current_y - self.scroll_offset, child_width, child_height)

            max_child_width = max(max_child_width, child_width)
            current_y += child_height + self._spacing
            visible_count += 1

        if visible_count > 0:
            total_height = current_y - self._spacing + self._padding
        else:
            total_height = 2 * self._padding

        self._content_size = total_height
        if constraints.max_height != float("inf"):
            viewport_height = int(constraints.max_height)
        else:
            viewport_height = int(total_height)

        if constraints.max_width != float("inf"):
            viewport_width = int(constraints.max_width)
        else:
            viewport_width = int(max_child_width + 2 * self._padding)

        if self._shrink_wrap:
            viewport_height = int(total_height)
            self.max_scroll = 0.0
            self.scroll_offset = 0.0
        else:
            self.max_scroll = max(0.0, total_height - viewport_height)

        if not self._shrink_wrap and self._physics == ScrollPhysics.CLAMPING:
            self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(self.scroll_offset, self.max_scroll, viewport_height, total_height)
            scrollbar_x = viewport_width - scrollbar_width
            self.scrollbar.set_bounds_internal(scrollbar_x, 0, scrollbar_width, viewport_height)

        result = constraints.constrain(viewport_width, viewport_height)
        self.width, self.height = result
        return result

    def _layout_horizontal(self, constraints: BoxConstraints) -> Tuple[float, float]:
        current_x = float(self._padding)
        max_child_height = 0.0
        visible_count = 0

        scrollbar_reserve_height = 0.0
        if self.scrollbar:
            scrollbar_reserve_height = self.scrollbar.fixed_size

        for child in self._children:
            if child == self.scrollbar:
                continue
            # 忽略隐藏的子组件：不占位、不计入间距
            if not child.visible:
                continue

            child_constraints = BoxConstraints(
                min_width=0,
                max_width=float("inf"),
                min_height=0,
                max_height=constraints.max_height - 2 * self._padding - scrollbar_reserve_height,
            )

            child_width, child_height = child.layout(child_constraints)

            if child_width == float("inf"):
                child_width = 100
            if child_height == float("inf"):
                child_height = int(constraints.max_height - 2 * self._padding)

            child.set_bounds_internal(current_x - self.scroll_offset, self._padding, child_width, child_height)

            max_child_height = max(max_child_height, child_height)
            current_x += child_width + self._spacing
            visible_count += 1

        if visible_count > 0:
            total_width = current_x - self._spacing + self._padding
        else:
            total_width = 2 * self._padding
        total_height = max_child_height + 2 * self._padding

        self._content_size = total_width
        viewport_width = constraints.max_width if constraints.max_width != float("inf") else total_width

        if self._shrink_wrap:
            viewport_width = total_width
            self.max_scroll = 0.0
            self.scroll_offset = 0
        else:
            self.max_scroll = max(0.0, total_width - viewport_width)

        if not self._shrink_wrap and self._physics == ScrollPhysics.CLAMPING:
            self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(self.scroll_offset, self.max_scroll, viewport_width, total_width)
            if constraints.max_height != float("inf"):
                viewport_height = int(constraints.max_height)
            else:
                viewport_height = int(max_child_height + 2 * self._padding)

            scrollbar_height = self.scrollbar.fixed_size
            scrollbar_y = viewport_height - scrollbar_height
            self.scrollbar.set_bounds_internal(0, scrollbar_y, viewport_width, scrollbar_height)

            total_height += scrollbar_height

        result = constraints.constrain(viewport_width, total_height)
        self.width, self.height = result
        return result

    def _handle_mouse_wheel(self, event):
        if hasattr(event, "mouse") and event.mouse:
            if self._scroll_direction == ScrollDirection.VERTICAL:
                delta = event.mouse.wheel_delta if hasattr(event.mouse, "wheel_delta") else 0
            else:
                delta = event.mouse.wheel_delta_horizontal if hasattr(event.mouse, "wheel_delta_horizontal") else 0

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
                        self.scroll_offset, self.max_scroll, viewport_size, self._content_size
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
        self.request_repaint()
        self._emit_scroll_event()

    def _emit_scroll_event(self):
        from ...core.events import EventType, ScrollEvent, ScrollInputEvent

        direction = "vertical" if self._scroll_direction == ScrollDirection.VERTICAL else "horizontal"
        scroll_data = ScrollEvent(
            scroll_offset=self.scroll_offset,
            max_scroll=self.max_scroll,
            viewport_size=self.height if self._scroll_direction == ScrollDirection.VERTICAL else self.width,
            content_size=self._content_size,
            direction=direction,
        )
        event = ScrollInputEvent(EventType.SCROLL, scroll_data)
        event.target = self
        event.current_target = self
        callbacks = self._event_callbacks.get(event.type)
        if callbacks:
            for cb in list(callbacks):
                try:
                    cb(event)
                except Exception as e:
                    logger.error("ListView 事件回调处理异常: %s", e, exc_info=True)

        if self._controller is not None:
            self._controller._notify_listeners()

    def render(self, context: IGraphicsContext):
        context.save_clip()
        context.clip_rect(0, 0, self.width, self.height)

        for child in self._children:
            if child != self.scrollbar:
                if self._scroll_direction == ScrollDirection.VERTICAL:
                    if child.offset_y + child.height < 0 or child.offset_y > self.height:
                        continue
                else:
                    if child.offset_x + child.width < 0 or child.offset_x > self.width:
                        continue

                child.paint(context)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.paint(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self.scrollbar and self.scrollbar.visible:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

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
        from ...core.events import MouseInputEvent

        if not isinstance(event, MouseInputEvent):
            return

        if self.hit_test(event.mouse.x, event.mouse.y):
            self._handle_mouse_wheel(event)
