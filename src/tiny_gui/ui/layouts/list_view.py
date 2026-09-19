"""
ListView 布局组件 - 基于设计令牌系统
普通列表布局，所有子组件都会被创建和布局
"""

from typing import Callable, List, Optional, Tuple, Union

from ...core.logger import logger
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..enums import ScrollbarMode, ScrollDirection, ScrollPhysics
from ._virtual_scroll_container import fixed_extent_content_size, fixed_extent_visible_range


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
        item_extent: Optional[int] = None,
        overscan_count: int = 3,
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

        # 虚拟化内部状态（item_extent 固定尺寸模式）
        self._virtual_laid_out: set = set()
        self._virtual_ready = False

        # property 参数走 setter（controller setter 自动 _attach，无需末尾重复 _attach）
        self.spacing = spacing
        self.padding = padding
        self.scroll_direction = self.convert_enum(scroll_direction, ScrollDirection)
        self.physics = self.convert_enum(physics, ScrollPhysics)
        self.scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)
        self.shrink_wrap = shrink_wrap
        self.controller = controller
        self.item_extent = item_extent
        self.overscan_count = overscan_count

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

    @property
    def item_extent(self) -> Optional[int]:
        """固定主轴尺寸（None = 全量布局；设置后启用虚拟化布局）"""
        return self._item_extent

    @item_extent.setter
    def item_extent(self, value: Optional[int]):
        if value is not None and value <= 0:
            raise ValueError("item_extent must be a positive int or None")
        self._item_extent = value
        self._virtual_laid_out.clear()
        self._virtual_ready = False
        self.request_layout()

    @property
    def overscan_count(self) -> int:
        """虚拟化视口上下各预布局的缓冲项数"""
        return self._overscan_count

    @overscan_count.setter
    def overscan_count(self, value: int):
        self._overscan_count = max(0, int(value))
        self._virtual_laid_out.clear()
        self._virtual_ready = False
        self.request_layout()

    def _items(self) -> List[Component]:
        """可见的非滚动条子项（虚拟化索引基于此列表）"""
        return [c for c in self._children if c is not self.scrollbar and c.visible]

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

        # 虚拟化布局：固定主轴尺寸时只布局视口内（含 overscan 缓冲）的子项
        if self._item_extent is not None:
            self._virtual_laid_out.clear()
            self._virtual_ready = False
            if self._scroll_direction == ScrollDirection.VERTICAL:
                return self._layout_virtual_vertical(constraints)
            return self._layout_virtual_horizontal(constraints)

        if self._scroll_direction == ScrollDirection.VERTICAL:
            return self._layout_vertical(constraints)
        else:
            return self._layout_horizontal(constraints)

    # ---- 固定尺寸虚拟化布局 ----

    def _layout_virtual_item(self, child: Component, extent: int, max_cross: float) -> Tuple[float, float]:
        """布局单个虚拟项：主轴 tight 到固定 extent，交叉轴 loose"""
        if self._scroll_direction == ScrollDirection.VERTICAL:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=max(0.0, max_cross - 2 * self._padding) if max_cross != float("inf") else float("inf"),
                min_height=extent,
                max_height=extent,
            )
        else:
            child_constraints = BoxConstraints(
                min_width=extent,
                max_width=extent,
                min_height=0,
                max_height=max(0.0, max_cross - 2 * self._padding) if max_cross != float("inf") else float("inf"),
            )
        child_w, child_h = child.layout(child_constraints)
        if child_w == float("inf"):
            child_w = 0.0
        if child_h == float("inf"):
            child_h = float(extent)
        self._virtual_laid_out.add(id(child))
        return (child_w, child_h)

    def _layout_virtual_vertical(self, constraints: BoxConstraints) -> Tuple[float, float]:
        items = self._items()
        n = len(items)
        extent = self._item_extent
        assert extent is not None
        total_height = fixed_extent_content_size(n, extent, self._spacing, self._padding)
        self._content_size = total_height

        viewport_height = int(constraints.max_height) if constraints.max_height != float("inf") else int(total_height)

        if self._shrink_wrap:
            viewport_height = int(total_height)
            self.max_scroll = 0.0
            self.scroll_offset = 0.0
        else:
            self.max_scroll = max(0.0, total_height - viewport_height)
            if self._physics == ScrollPhysics.CLAMPING:
                self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        start, end = fixed_extent_visible_range(
            self.scroll_offset,
            viewport_height,
            extent,
            self._spacing,
            self._padding,
            n,
            self._overscan_count,
        )
        stride = extent + self._spacing
        max_child_width = 0.0

        for i, child in enumerate(items):
            y = self._padding + i * stride - self.scroll_offset
            if start <= i < end:
                child_w, child_h = self._layout_virtual_item(
                    child, extent, constraints.max_width if constraints.max_width != float("inf") else self.width
                )
                child.set_bounds_internal(self._padding, y, child_w, child_h)
                max_child_width = max(max_child_width, child_w)
            else:
                # 视口外：仅平移主轴 offset（不布局），避免 stale 位置参与渲染/命中
                child.offset_y = y

        if constraints.max_width != float("inf"):
            viewport_width = int(constraints.max_width)
        else:
            viewport_width = int(max_child_width + 2 * self._padding)

        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size
            self.scrollbar.update_scroll_state(self.scroll_offset, self.max_scroll, viewport_height, total_height)
            self.scrollbar.set_bounds_internal(viewport_width - scrollbar_width, 0, scrollbar_width, viewport_height)

        self._virtual_ready = True
        result = constraints.constrain(viewport_width, viewport_height)
        self.width, self.height = result
        return result

    def _layout_virtual_horizontal(self, constraints: BoxConstraints) -> Tuple[float, float]:
        items = self._items()
        n = len(items)
        extent = self._item_extent
        assert extent is not None
        total_width = fixed_extent_content_size(n, extent, self._spacing, self._padding)
        self._content_size = total_width

        viewport_width = int(constraints.max_width) if constraints.max_width != float("inf") else int(total_width)

        if self._shrink_wrap:
            viewport_width = int(total_width)
            self.max_scroll = 0.0
            self.scroll_offset = 0.0
        else:
            self.max_scroll = max(0.0, total_width - viewport_width)
            if self._physics == ScrollPhysics.CLAMPING:
                self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        start, end = fixed_extent_visible_range(
            self.scroll_offset,
            viewport_width,
            extent,
            self._spacing,
            self._padding,
            n,
            self._overscan_count,
        )
        stride = extent + self._spacing
        max_child_height = 0.0

        for i, child in enumerate(items):
            x = self._padding + i * stride - self.scroll_offset
            if start <= i < end:
                child_w, child_h = self._layout_virtual_item(
                    child, extent, constraints.max_height if constraints.max_height != float("inf") else self.height
                )
                child.set_bounds_internal(x, self._padding, child_w, child_h)
                max_child_height = max(max_child_height, child_h)
            else:
                child.offset_x = x

        if constraints.max_height != float("inf"):
            viewport_height = int(constraints.max_height)
        else:
            viewport_height = int(max_child_height + 2 * self._padding)

        if self.scrollbar:
            # overlay 水平滚动条：贴视口底部
            scrollbar_height = self.scrollbar.fixed_size
            self.scrollbar.update_scroll_state(self.scroll_offset, self.max_scroll, viewport_width, total_width)
            self.scrollbar.set_bounds_internal(0, viewport_height - scrollbar_height, viewport_width, scrollbar_height)

        self._virtual_ready = True
        result = constraints.constrain(viewport_width, viewport_height)
        self.width, self.height = result
        return result

    def _sync_virtual_viewport(self) -> bool:
        """滚动后同步虚拟视口：平移子项 offset + 懒布局进入视口的项。

        不调用 request_layout()，避免滚动触发整树重新布局。
        """
        if self._item_extent is None or not self._virtual_ready or self._shrink_wrap:
            return False

        items = self._items()
        n = len(items)
        extent = self._item_extent
        stride = extent + self._spacing

        if self._scroll_direction == ScrollDirection.VERTICAL:
            viewport = int(self.height)
            start, end = fixed_extent_visible_range(
                self.scroll_offset, viewport, extent, self._spacing, self._padding, n, self._overscan_count
            )
            max_cross = self.width
            for i, child in enumerate(items):
                y = self._padding + i * stride - self.scroll_offset
                if start <= i < end:
                    if id(child) not in self._virtual_laid_out:
                        child_w, child_h = self._layout_virtual_item(child, extent, max_cross)
                    else:
                        child_w, child_h = child.width, child.height
                    child.set_bounds_internal(self._padding, y, child_w, child_h)
                else:
                    child.offset_y = y
        else:
            viewport = int(self.width)
            start, end = fixed_extent_visible_range(
                self.scroll_offset, viewport, extent, self._spacing, self._padding, n, self._overscan_count
            )
            max_cross = self.height
            for i, child in enumerate(items):
                x = self._padding + i * stride - self.scroll_offset
                if start <= i < end:
                    if id(child) not in self._virtual_laid_out:
                        child_w, child_h = self._layout_virtual_item(child, extent, max_cross)
                    else:
                        child_w, child_h = child.width, child.height
                    child.set_bounds_internal(x, self._padding, child_w, child_h)
                else:
                    child.offset_x = x

        if self.scrollbar:
            self.scrollbar.update_scroll_state(self.scroll_offset, self.max_scroll, viewport, self._content_size)
            self.scrollbar.notify_scroll_active()

        self.request_repaint()
        return True

    def _layout_vertical(self, constraints: BoxConstraints) -> Tuple[float, float]:
        current_y = float(self._padding)
        max_child_width = 0.0
        visible_count = 0

        # 滚动条为 overlay 模式：不占布局空间，覆盖在内容之上
        available_width = max(0, constraints.max_width - 2 * self._padding)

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
            # 滚动条贴视口右缘内部，覆盖在内容上（overlay），不挤占子组件宽度
            scrollbar_width = self.scrollbar.fixed_size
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
                max_height=constraints.max_height - 2 * self._padding,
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

            # 滚动条贴视口底部，覆盖在内容上（overlay），不再增加整体高度
            scrollbar_height = self.scrollbar.fixed_size
            scrollbar_y = viewport_height - scrollbar_height
            self.scrollbar.set_bounds_internal(0, scrollbar_y, viewport_width, scrollbar_height)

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

                if not self._sync_virtual_viewport():
                    # 普通模式：滚动需要重新布局（内容尺寸可能受子项测量影响）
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
        if not self._sync_virtual_viewport():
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

        # overlay：无可滚动内容时滚动条不渲染也不参与命中，避免死区遮挡内容
        if self.scrollbar and self.scrollbar.visible and self.max_scroll > 0:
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
