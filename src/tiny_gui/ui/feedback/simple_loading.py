"""
轻量级加载指示器 - 性能优化的Loading组件
"""

import math
from typing import Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.cursor import CursorType
from ...platform.events import EventType
from ...theme import DesignTokens


class SimpleLoading(Component):
    """
    简单加载指示器 - 呼吸效果

    优势：
    - 不需要复杂的圆弧绘制
    - 只需改变透明度/颜色
    - 渲染调用极少
    - 性能提升10倍以上

    尺寸通过 SizedBox 包裹控制（Flutter 风格）：
        SizedBox(width=16, height=16, child=SimpleLoading())
    
    包裹子组件（有 child 时大小由子组件决定，加载指示器呼吸动画）：
        SimpleLoading(
            child=Button(text="提交"),
            loading=True,
        )

    """

    DEFAULT_SIZE = 16

    def __init__(self, color: str = DesignTokens.colors.primary, size: int = None,
                 child: Component = None, loading: bool = False,
                 overlay_opacity: float = 0.5, key=None):
        """
        Args:
            color: 圆点颜色
            size: 加载图标尺寸，None 使用默认值
            child: 子组件
            loading: 是否处于加载状态
            overlay_opacity: 加载遮罩透明度
        """
        super().__init__(key=key)
        self.color = color
        self._size = size if size is not None else self.DEFAULT_SIZE

        self._child = child
        if child:
            child.parent = self

        self._overlay_opacity = overlay_opacity

        self._loading = False

        self._opacity = 1.0
        self._scale = 1.0
        self._animation_phase = 0.0
        self._animation_speed = 1.5
        self._animation_active = False

        self.on(
            [EventType.MOUSE_ENTER, EventType.MOUSE_LEAVE],
            lambda e: self._handle_cursor(e)
        )

        self.loading = loading

    @property
    def color(self):
        return self._color

    @color.setter
    def color(self, value):
        self._color = value
        self.request_repaint()

    @property
    def child(self) -> Optional[Component]:
        return self._child

    @property
    def virtual_children(self):
        if self._child:
            return [self._child]
        return []

    @property
    def loading(self) -> bool:
        return self._loading

    @loading.setter
    def loading(self, value: bool):
        if self._loading != value:
            self._loading = value
            if value and self._child:
                self._start_animation()
            elif not value:
                self._stop_animation()
            self.request_repaint()

    @property
    def overlay_opacity(self) -> float:
        return self._overlay_opacity

    @overlay_opacity.setter
    def overlay_opacity(self, value: float):
        self._overlay_opacity = max(0, min(1.0, value))
        self.request_repaint()

    @property
    def size(self) -> int:
        return self._size

    @size.setter
    def size(self, value: int):
        self._size = value
        self.request_repaint()

    def mount(self):
        super().mount()
        should_animate = self._loading if self._child else True
        if should_animate:
            self._start_animation()

    def _start_animation(self):
        if self._animation_active:
            return
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            self._animation_active = True
            window.animation_manager.register(self)

    def _stop_animation(self):
        if not self._animation_active:
            return
        self._animation_active = False
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self)

    def stop_animation(self):
        self._stop_animation()

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._child:
            return self._child.get_preferred_size()
        return (self._size, self._size)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            size = self._child.layout(constraints)
            self._child.set_bounds_internal(0, 0, size[0], size[1])
            self.width = size[0]
            self.height = size[1]
            self.set_bounds_internal(
                self.offset_x, self.offset_y,
                self.width, self.height
            )
            return size
        else:
            final_width = max(constraints.min_width, min(
                self._size, constraints.max_width))
            final_height = max(constraints.min_height, min(
                self._size, constraints.max_height))
            self.set_bounds_internal(
                self.offset_x, self.offset_y,
                final_width, final_height
            )
            return (final_width, final_height)

    def on_animation_frame(self, frame):
        if not self._animation_active:
            return

        self._animation_phase += frame.delta_time * self._animation_speed
        breath = 0.5 + 0.5 * math.sin(self._animation_phase * math.pi * 2)
        self._opacity = 0.1 + 0.9 * breath
        self._scale = 0.4 + 0.6 * breath

        # 不需要 request_repaint：AnimationManager 帧循环已通过 schedule_repaint 驱动持续重绘

    def is_animation_active(self) -> bool:
        return self._animation_active and self.visible

    def render(self, context: IGraphicsContext):
        if not self.visible:
            return

        if isinstance(self.color, str):
            color_rgb = DesignTokens.colors.to_rgb(self.color)
        else:
            color_rgb = self.color

        if self._child:
            self._child.render(context)

        if self._loading and self._child:
            abs_x = self.x
            abs_y = self.y

            overlay_rect = Rect(abs_x, abs_y, self.width, self.height)
            overlay_color = Color(255, 255, 255, int(255 * self._overlay_opacity))
            context.draw_rectangle(overlay_rect, overlay_color)

            display_size = self._size * self._scale
            center_x = abs_x + self.width / 2
            center_y = abs_y + self.height / 2
            radius = display_size / 2

            fill_color = Color(color_rgb[0], color_rgb[1], color_rgb[2], int(255 * self._opacity))

            rect = Rect(
                center_x - radius, center_y - radius,
                display_size, display_size
            )
            context.draw_rectangle(
                rect,
                fill_color=fill_color,
                border_color=None,
                radius=display_size / 2
            )
        elif not self._child:
            center_x = self.x + self.width / 2
            center_y = self.y + self.height / 2
            size = min(self.width, self.height) * self._scale
            radius = size / 2

            fill_color = Color(color_rgb[0], color_rgb[1], color_rgb[2], int(255 * self._opacity))

            rect = Rect(
                center_x - radius, center_y - radius,
                size, size
            )
            context.draw_rectangle(
                rect,
                fill_color=fill_color,
                border_color=None,
                radius=size / 2
            )

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self._loading and self._child:
            return self

        if self._child:
            child_x = x - self._child.offset_x
            child_y = y - self._child.offset_y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _handle_cursor(self, event):
        if event.type == EventType.MOUSE_LEAVE:
            self.set_cursor(CursorType.ARROW)
        elif self._loading or (not self._child and self._animation_active):
            self.set_cursor(CursorType.WAIT)


class DotLoading(Component):
    """
    点阵加载指示器 - 呼吸效果

    比SimpleLoading稍微复杂一点，但仍然比Spinner轻量很多

    尺寸通过 SizedBox 包裹控制（Flutter 风格）：
        SizedBox(width=48, height=16, child=DotLoading())

    包裹子组件（有 child 时大小由子组件决定，加载指示器呼吸动画）：
        DotLoading(
            child=Button(text="提交"),
            loading=True,
        )

    """

    DEFAULT_SIZE = 48

    def __init__(self, color: str = DesignTokens.colors.primary, dot_count: int = 3,
                 size: int = None, child: Component = None, loading: bool = False,
                 overlay_opacity: float = 0.5, key=None):
        """
        Args:
            color: 圆点颜色
            dot_count: 圆点数量
            size: 加载图标尺寸，None 使用默认值
            child: 子组件
            loading: 是否处于加载状态
            overlay_opacity: 加载遮罩透明度
        """
        super().__init__(key=key)
        self.color = color
        self.dot_count = dot_count
        self._size = size if size is not None else self.DEFAULT_SIZE
        self.dot_size = self._size // (dot_count * 2)

        self._child = child
        if child:
            child.parent = self

        self._overlay_opacity = overlay_opacity

        self._loading = False

        self._base_phases = [i * (1.0 / dot_count) for i in range(dot_count)]
        self._phases = [i * (1.0 / dot_count) for i in range(dot_count)]
        self._scales = [1.0] * dot_count
        self._animation_speed = 1.0
        self._animation_active = False

        self.on(
            [EventType.MOUSE_ENTER, EventType.MOUSE_LEAVE],
            lambda e: self._handle_cursor(e)
        )

        self.loading = loading

    @property
    def child(self) -> Optional[Component]:
        return self._child

    @property
    def virtual_children(self):
        if self._child:
            return [self._child]
        return []

    @property
    def loading(self) -> bool:
        return self._loading

    @loading.setter
    def loading(self, value: bool):
        if self._loading != value:
            self._loading = value
            if value and self._child:
                self._start_animation()
            elif not value:
                self._stop_animation()
            self.request_repaint()

    @property
    def overlay_opacity(self) -> float:
        return self._overlay_opacity

    @overlay_opacity.setter
    def overlay_opacity(self, value: float):
        self._overlay_opacity = max(0, min(1.0, value))
        self.request_repaint()

    @property
    def size(self) -> int:
        return self._size

    @size.setter
    def size(self, value: int):
        self._size = value
        self.dot_size = self._size // (self.dot_count * 2)
        self.request_repaint()

    @property
    def dot_count(self):
        return self._dot_count

    @dot_count.setter
    def dot_count(self, value):
        self._dot_count = value
        self.request_repaint()

    def mount(self):
        super().mount()
        should_animate = self._loading if self._child else True
        if should_animate:
            self._start_animation()

    def _start_animation(self):
        if self._animation_active:
            return
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            self._animation_active = True
            window.animation_manager.register(self)

    def _stop_animation(self):
        if not self._animation_active:
            return
        self._animation_active = False
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self)

    def stop_animation(self):
        self._stop_animation()

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._child:
            return self._child.get_preferred_size()
        return (self._size, self.dot_size * 2)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            size = self._child.layout(constraints)
            self._child.set_bounds_internal(0, 0, size[0], size[1])
            self.width = size[0]
            self.height = size[1]
            self.set_bounds_internal(
                self.offset_x, self.offset_y,
                self.width, self.height
            )
            return size
        else:
            final_width = max(constraints.min_width, min(
                self._size, constraints.max_width))
            final_height = max(constraints.min_height, min(
                self.dot_size * 2, constraints.max_height))
            self.set_bounds_internal(
                self.offset_x, self.offset_y,
                final_width, final_height
            )
            return (final_width, final_height)

    def on_animation_frame(self, frame):
        if not self._animation_active:
            return

        for i in range(self.dot_count):
            self._phases[i] += frame.delta_time * self._animation_speed
            breath = 0.5 + 0.5 * math.sin((self._phases[i] + self._base_phases[i]) * math.pi * 2)
            self._scales[i] = 0.4 + 0.6 * breath

        # 不需要 request_repaint：AnimationManager 帧循环已通过 schedule_repaint 驱动持续重绘

    def is_animation_active(self) -> bool:
        return self._animation_active and self.visible

    def _draw_dots(self, context, abs_x, abs_y, area_w, area_h, color_rgb):
        spacing = area_w / self.dot_count

        for i in range(self.dot_count):
            breath = 0.5 + 0.5 * math.sin((self._phases[i] + self._base_phases[i]) * math.pi * 2)
            opacity = 0.1 + 0.9 * breath

            dot_size = self.dot_size * self._scales[i]
            dot_radius = dot_size / 2

            dot_x = abs_x + i * spacing + (spacing - dot_size) / 2
            dot_y = abs_y + (area_h - dot_size) / 2

            rect = Rect(dot_x, dot_y, dot_size, dot_size)
            fill_color = Color(color_rgb[0], color_rgb[1], color_rgb[2], int(255 * opacity))

            context.draw_rectangle(
                rect,
                fill_color=fill_color,
                border_color=None,
                radius=dot_radius
            )

    def render(self, context: IGraphicsContext):
        if not self.visible:
            return

        if isinstance(self.color, str):
            color_rgb = DesignTokens.colors.to_rgb(self.color)
        else:
            color_rgb = self.color

        if self._child:
            self._child.render(context)

        if self._loading and self._child:
            abs_x = self.x
            abs_y = self.y

            overlay_rect = Rect(abs_x, abs_y, self.width, self.height)
            overlay_color = Color(255, 255, 255, int(255 * self._overlay_opacity))
            context.draw_rectangle(overlay_rect, overlay_color)

            area_w = self._size
            area_h = self.dot_size * 2
            dots_x = abs_x + (self.width - area_w) / 2
            dots_y = abs_y + (self.height - area_h) / 2
            self._draw_dots(context, dots_x, dots_y, area_w, area_h, color_rgb)
        elif not self._child:
            self._draw_dots(context, self.x, self.y, self.width, self.height, color_rgb)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self._loading and self._child:
            return self

        if self._child:
            child_x = x - self._child.offset_x
            child_y = y - self._child.offset_y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _handle_cursor(self, event):
        if event.type == EventType.MOUSE_LEAVE:
            self.set_cursor(CursorType.ARROW)
        elif self._loading or (not self._child and self._animation_active):
            self.set_cursor(CursorType.WAIT)
