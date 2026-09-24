"""
_VirtualScrollContainer 虚拟滚动容器基类

提取 VirtualTable 等虚拟滚动组件共有的：
- scroll_offset / max_scroll / _content_size 状态
- overscan_count (buffer) 策略
- scrollbar 创建与接线
- 鼠标滚轮处理
- scrollbar 滚动回调
- clip-rect 渲染惯用法
- find_component_at 中 scrollbar 优先检查
"""

from typing import Tuple, Union

from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ..attributes import reactive_attr
from ..core import Component
from ..enums import ScrollbarMode, ScrollPhysics
from .scrollbar import Scrollbar


def fixed_extent_content_size(count: int, item_extent: int, spacing: int, padding: int) -> float:
    """固定主轴尺寸虚拟列表的内容总长（含 padding 与 spacing）"""
    if count <= 0:
        return 2.0 * padding
    return 2.0 * padding + count * item_extent + max(0, count - 1) * spacing


def fixed_extent_visible_range(
    scroll_offset: float,
    viewport_size: float,
    item_extent: int,
    spacing: int,
    padding: int,
    count: int,
    overscan: int = 0,
) -> Tuple[int, int]:
    """固定主轴尺寸的可见项区间 [start, end)（含 overscan 缓冲）

    约定：第 i 项的主轴位置 = padding + i * (item_extent + spacing) - scroll_offset。
    """
    if count <= 0 or item_extent <= 0:
        return (0, 0)

    stride = item_extent + spacing
    first = int((scroll_offset - padding) // stride) if stride > 0 else 0
    first = max(0, min(first, count - 1))

    if viewport_size <= 0:
        visible_count = 1
    else:
        visible_count = int(viewport_size // stride) + 2

    start = max(0, first - overscan)
    end = min(count, first + visible_count + overscan)
    return (start, end)


class _VirtualScrollContainer(Component):
    """虚拟滚动容器基类，提供滚动状态管理和交互基础设施。"""

    # ── 声明式属性（reactive_attr）──
    physics = reactive_attr(default=ScrollPhysics.CLAMPING, invalidates="layout", enum=ScrollPhysics)

    # scrollbar_mode 保留手写 property：setter 需同步子组件 scrollbar.mode
    _scrollbar_mode: ScrollbarMode

    def __init__(
        self,
        physics: Union[ScrollPhysics, str] = ScrollPhysics.CLAMPING,
        scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        scroll_direction: str = "vertical",
        overscan_count: int = 5,
        key=None,
    ):
        super().__init__(key=key)

        # scrollbar_mode setter 访问 self.scrollbar（子组件），super 后、setter 前初始化
        self.scrollbar = None

        # 纯内部状态（scroll_direction 为 str，无 property）
        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_size = 0
        self._scroll_direction = scroll_direction

        # property 参数走 setter
        self.physics = self.convert_enum(physics, ScrollPhysics)
        self.scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)
        self.overscan_count = overscan_count

        if self._scrollbar_mode != ScrollbarMode.NEVER:
            self.scrollbar = Scrollbar(
                orientation=self._scroll_direction, mode=self._scrollbar_mode, on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

    # ===== 公开属性 =====

    @property
    def scrollbar_mode(self) -> ScrollbarMode:
        return self._scrollbar_mode

    @scrollbar_mode.setter
    def scrollbar_mode(self, value: Union[ScrollbarMode, str]):
        self._scrollbar_mode = self.convert_enum(value, ScrollbarMode)
        if self.scrollbar:
            self.scrollbar.mode = self._scrollbar_mode

    @property
    def overscan_count(self) -> int:
        return self._overscan_count

    @overscan_count.setter
    def overscan_count(self, value: int):
        self._overscan_count = max(0, value)
        self.request_repaint()

    # ===== 滚动处理 =====

    def _clamp_scroll_offset(self):
        if self.physics == ScrollPhysics.CLAMPING:
            self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

    def _handle_mouse_wheel(self, event):
        if hasattr(event, "mouse") and event.mouse:
            if self._scroll_direction == "vertical" or (
                hasattr(self._scroll_direction, "name") and self._scroll_direction.name == "VERTICAL"
            ):
                delta = event.mouse.wheel_delta if hasattr(event.mouse, "wheel_delta") else 0
            else:
                delta = event.mouse.wheel_delta_horizontal if hasattr(event.mouse, "wheel_delta_horizontal") else 0

            if delta != 0:
                scroll_distance = int(delta / 120 * 40)

                if self._scroll_direction == "vertical" or (
                    hasattr(self._scroll_direction, "name") and self._scroll_direction.name == "VERTICAL"
                ):
                    self.scroll_offset -= scroll_distance
                else:
                    self.scroll_offset += scroll_distance

                # 不在这里 clamp，由各子类的 layout 统一处理
                # 因为 max_scroll 可能在 layout 后变化

                self.request_layout()
                self.request_repaint()
                event.stop_propagation()
                return True
        return False

    def _on_scrollbar_scroll(self, offset: int):
        self.scroll_offset = offset
        if self.scrollbar:
            self.scrollbar.notify_scroll_active()
        self.request_layout()
        self.request_repaint()

    def _handle_mouse_wheel_event(self, event):
        from ...core.events import MouseInputEvent

        if not isinstance(event, MouseInputEvent):
            return

        if self.hit_test(event.mouse.x, event.mouse.y):
            self._handle_mouse_wheel(event)

    # ===== 渲染辅助 =====

    def _render_with_clip(self, context: IGraphicsContext, render_items):
        """统一的 clip-rect 渲染惯用法：裁剪 → 遍历可见项 → 恢复 → 渲染 scrollbar。

        由 paint() 完成 translate(offset_x, offset_y) 后调用，处于局部坐标系。
        """
        context.save_clip()
        context.clip_rect(0, 0, self.width, self.height)

        for item in render_items:
            if not item.visible:
                continue
            if item.offset_y + item.height < 0 or item.offset_y > self.height:
                continue
            item.paint(context)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.paint(context)

    def _find_component_at_with_scrollbar(self, x: float, y: float, hit_items):
        """统一的 find_component_at：scrollbar 优先 → 遍历可见项 → 回退 self。"""
        if not self.visible or not self.contains_point(x, y):
            return None

        if self.scrollbar and self.scrollbar.visible:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        for item in reversed(hit_items):
            if not item.visible:
                continue
            child_x = x - item.offset_x
            child_y = y - item.offset_y
            result = item.find_component_at(child_x, child_y)
            if result:
                return result

        return self
