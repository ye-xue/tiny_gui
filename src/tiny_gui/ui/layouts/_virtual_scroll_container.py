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

import logging
from typing import Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...platform.events import EventType
from ..enums import ScrollPhysics, ScrollbarMode
from .scrollbar import Scrollbar

logger = logging.getLogger('tiny_gui')


class _VirtualScrollContainer(Component):
    """虚拟滚动容器基类，提供滚动状态管理和交互基础设施。"""

    def __init__(self,
                 physics: Union[ScrollPhysics, str] = ScrollPhysics.CLAMPING,
                 scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
                 scroll_direction: str = 'vertical',
                 overscan_count: int = 5,
                 key=None):
        super().__init__(key=key)
        self._physics = self.convert_enum(physics, ScrollPhysics)
        self._scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)
        self._scroll_direction = scroll_direction
        self._overscan_count = overscan_count

        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_size = 0

        self.scrollbar = None
        if self._scrollbar_mode != ScrollbarMode.NEVER:
            self.scrollbar = Scrollbar(
                orientation=self._scroll_direction,
                mode=self._scrollbar_mode,
                on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

    # ===== 公开属性 =====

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
    def overscan_count(self) -> int:
        return self._overscan_count

    @overscan_count.setter
    def overscan_count(self, value: int):
        self._overscan_count = max(0, value)

    # ===== 滚动处理 =====

    def _clamp_scroll_offset(self):
        if self._physics == ScrollPhysics.CLAMPING:
            self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

    def _handle_mouse_wheel(self, event):
        if hasattr(event, 'mouse') and event.mouse:
            if self._scroll_direction == 'vertical' or self._scroll_direction.name == 'VERTICAL':
                delta = event.mouse.wheel_delta if hasattr(event.mouse, 'wheel_delta') else 0
            else:
                delta = event.mouse.wheel_delta_horizontal if hasattr(event.mouse, 'wheel_delta_horizontal') else 0

            if delta != 0:
                scroll_distance = int(delta / 120 * 40)

                if self._scroll_direction == 'vertical' or (hasattr(self._scroll_direction, 'name') and self._scroll_direction.name == 'VERTICAL'):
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
        self._trigger_repaint()

    def _trigger_repaint(self):
        window = self.get_root_window()
        if window and hasattr(window, 'wm') and window.hwnd:
            window.wm.invalidate_rect(window.hwnd)

    def _handle_mouse_wheel_event(self, event):
        from ...platform.events import MouseEventType

        if not isinstance(event, MouseEventType):
            return

        mouse_data = event.get_data()
        if not mouse_data:
            return

        if self.hit_test(mouse_data.x, mouse_data.y):
            self._handle_mouse_wheel(event)

    # ===== 渲染辅助 =====

    def _render_with_clip(self, context: IGraphicsContext, render_items):
        """统一的 clip-rect 渲染惯用法：裁剪 → 遍历可见项 → 恢复 → 渲染 scrollbar。"""
        context.save_clip()
        context.clip_rect(self.x, self.y, self.width, self.height)

        for item in render_items:
            if not item.visible:
                continue
            if item.y + item.height < self.y or item.y > self.y + self.height:
                continue
            item.render(context)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.render(context)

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
