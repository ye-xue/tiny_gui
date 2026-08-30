"""
Slider 滑块组件
数值范围选择，支持拖拽和点击
"""

import math
from typing import Callable, Dict, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ComponentSize, SliderStyle


class Slider(Component):
    """
    滑块组件

    特性：
    - 支持拖拽和点击调整数值
    - 支持设置最小值/最大值/步长
    - 支持显示当前值
    - 支持禁用状态
    - 支持自定义颜色

    用法：
        slider = Slider(min_val=0, max_val=100, value=50, on_change=lambda v: print(v))
        slider = Slider(min_val=0, max_val=1, step=0.1, value=0.5)
    """

    # 私有字段类型声明：property 在 __init__ 之前引用这些字段，需类级注解供 mypy 推断
    _size: ComponentSize
    _thumb_size: Optional[int]
    _track_height: Optional[int]
    _font_size: Optional[int]

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。"""
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: {
                "track_height": t.slider_rail_size_small,
                "thumb_size": t.slider_handle_size_small,
            },
            ComponentSize.DEFAULT: {
                "track_height": t.slider_rail_size,
                "thumb_size": t.slider_handle_size,
            },
            ComponentSize.LARGE: {
                "track_height": t.slider_rail_size_large,
                "thumb_size": t.slider_handle_size_large,
            },
        }

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        self.request_layout()

    @property
    def effective_thumb_size(self) -> int:
        """滑块尺寸（用户值优先于 size 档位默认值）。"""
        if self._thumb_size is not None:
            return int(self._thumb_size)
        return self._SIZE_CONFIG[self._size]["thumb_size"]

    @property
    def effective_track_height(self) -> int:
        """轨道高度（用户值优先于 size 档位默认值）。"""
        if self._track_height is not None:
            return int(self._track_height)
        return self._SIZE_CONFIG[self._size]["track_height"]

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, val: float):
        self._value = self._clamp_value(val)
        self.request_repaint()

    @property
    def min_val(self) -> float:
        return self._min_val

    @min_val.setter
    def min_val(self, val: float):
        self._min_val = val
        self._value = self._clamp_value(self._value)
        self.request_layout()

    @property
    def max_val(self) -> float:
        return self._max_val

    @max_val.setter
    def max_val(self, val: float):
        self._max_val = val
        self._value = self._clamp_value(self._value)
        self.request_layout()

    @property
    def step(self) -> float:
        return self._step

    @step.setter
    def step(self, val: float):
        self._step = val
        self._value = self._clamp_value(self._value)
        self.request_repaint()

    def __init__(
        self,
        value: float = 0,
        min_val: float = 0,
        max_val: float = 100,
        step: float = 1,
        on_change: Optional[Callable[[float], None]] = None,
        show_value: bool = False,
        style: Union[SliderStyle, str] = SliderStyle.DEFAULT,
        enabled: bool = True,
        color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        track_height: Optional[int] = None,
        thumb_size: Optional[int] = None,
        font_size: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            value: 当前值
            min_val: 最小值
            max_val: 最大值
            step: 步长
            on_change: 值变化回调，参数为当前值
            show_value: 是否显示当前值文字
            style: 滑块样式，可选 SliderStyle.DEFAULT 或对应字符串
            enabled: 是否启用
            color: 主色（None 时使用主题 primary）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），决定轨道/滑块默认尺寸
            track_height: 轨道高度（None 使用 size 档位默认值）
            thumb_size: 滑块尺寸（None 使用 size 档位默认值）
            font_size: 值显示字体大小（None 使用 size 档位默认值）
        """
        # setter 依赖的前置字段：min_val/max_val/step/value setter 调用 _clamp_value，依赖这四个字段
        self._value = 0
        self._min_val = 0
        self._max_val = 100
        self._step = 1
        # size setter 有相等性守卫（守卫会先读字段），需前置初始化
        self._size = ComponentSize.DEFAULT

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._dragging = False
        self._hovered = False
        self._on_change = on_change
        # color setter 有相等性守卫，需前置初始化
        self._color = None

        # property 参数走 setter
        self.enabled = enabled
        self.min_val = min_val
        self.max_val = max_val
        self.step = step
        self.show_value = show_value
        self.style = self.convert_enum(style, SliderStyle)
        self.value = value
        self.color = color
        self.size = self.convert_enum(size, ComponentSize)
        self.thumb_size = thumb_size
        self.font_size = font_size
        self.track_height = track_height

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    def _clamp_value(self, val: float) -> float:
        val = max(self._min_val, min(self._max_val, val))
        if self._step > 0:
            val = math.floor(val / self._step) * self._step
        return val

    @property
    def show_value(self) -> bool:
        return self._show_value

    @show_value.setter
    def show_value(self, value: bool):
        self._show_value = value
        self.request_repaint()

    @property
    def style(self) -> SliderStyle:
        return self._style

    @style.setter
    def style(self, value):
        self._style = self.convert_enum(value, SliderStyle)
        self.request_layout()

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, value: Optional[Color]):
        if getattr(self, "_color", None) == value:
            return
        self._color = value
        self.request_repaint()

    _color: Optional[Color]

    @property
    def effective_color(self) -> Color:
        """最终生效的主色（用户值优先于主题 primary）。"""
        if self._color is not None:
            return self._color
        return theme_manager.current_theme.primary

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return theme_manager.current_theme.font_size_base

    @property
    def thumb_size(self) -> Optional[int]:
        return self._thumb_size

    @thumb_size.setter
    def thumb_size(self, val: Optional[int]):
        self._thumb_size = val
        self.request_layout()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, val: Optional[int]):
        self._font_size = val
        self.request_repaint()

    @property
    def track_height(self) -> Optional[int]:
        return self._track_height

    @track_height.setter
    def track_height(self, value: Optional[int]):
        self._track_height = value
        self.request_layout()

    def _get_track_rect(self) -> Rect:
        # 局部坐标：原点 (0,0) 已由 render() 的 translate 应用
        thumb_size = self.effective_thumb_size
        track_height = self.effective_track_height
        padding = thumb_size / 2
        track_y = (self.height - track_height) / 2
        return Rect(padding, track_y, self.width - thumb_size, track_height)

    def _get_thumb_x(self) -> float:
        if self._max_val == self._min_val:
            ratio = 0.0
        else:
            ratio = (self._value - self._min_val) / (self._max_val - self._min_val)
        # 局部坐标：thumb x 基于 padding
        thumb_size = self.effective_thumb_size
        padding = thumb_size / 2
        return padding + ratio * (self.width - thumb_size)

    def _value_from_x(self, mouse_x: float) -> float:
        thumb_size = self.effective_thumb_size
        padding = thumb_size / 2
        track_width = self.width - thumb_size
        if track_width <= 0:
            return self._min_val
        ratio = (mouse_x - padding) / track_width
        ratio = max(0.0, min(1.0, ratio))
        return self._min_val + ratio * (self._max_val - self._min_val)

    def _handle_mouse_enter(self, event):
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self.request_repaint()
        else:
            self.set_cursor(CursorType.NO)

    def _handle_mouse_leave(self, event):
        self._hovered = False
        if not self._dragging:
            self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if not self.enabled or not hasattr(event, "mouse") or not event.mouse:
            return

        local_x = event.local_x

        new_val = self._value_from_x(local_x)
        new_val = self._clamp_value(new_val)

        if new_val != self._value:
            self._value = new_val
            if self._on_change is not None:
                self._on_change(self._value)

        self._dragging = True
        window = self.get_root_window()
        if window is not None:
            window.focus_manager.request_mouse_capture(self)
        self.request_repaint()

    def _handle_mouse_move(self, event):
        if not self._dragging or not self.enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return

        local_x = event.local_x

        new_val = self._value_from_x(local_x)
        new_val = self._clamp_value(new_val)

        if new_val != self._value:
            self._value = new_val
            if self._on_change is not None:
                self._on_change(self._value)
            self.request_repaint()

    def _handle_mouse_up(self, event):
        if self._dragging:
            self._dragging = False
            window = self.get_root_window()
            if window is not None:
                window.focus_manager.release_mouse_capture(self)
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        h = self.effective_thumb_size + 10
        w = 200
        if self._show_value:
            w += 40
        return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        track_rect = self._get_track_rect()
        thumb_x = self._get_thumb_x()
        # 局部坐标：thumb y 居中
        thumb_y = self.height / 2
        thumb = self.effective_thumb_size
        track_height = self.effective_track_height
        font_size = self.effective_font_size

        # ✅ theme_manager.current_theme.X 已是 Color 实例；effective_color 已归一化为 Color
        theme = theme_manager.current_theme
        theme_color = self.effective_color
        if not self.enabled:
            # antd 禁用态：轨道用 fill_tertiary，手柄用 fill
            track_bg_color = theme.fill_tertiary
            track_fill_color = theme.fill_tertiary
            thumb_fill = theme.fill
        else:
            # antd 语义：rail = colorFillTertiary
            track_bg_color = theme.fill_tertiary
            track_fill_color = theme_color
            if self._hovered or self._dragging:
                thumb_fill = theme_color
            else:
                # antd 手柄填充 = colorBgContainer
                thumb_fill = theme.bg_container

        track_radius = track_height / 2

        bg_track = Rect(track_rect.x, track_rect.y, track_rect.width, track_rect.height)
        context.draw_rectangle(
            bg_track,
            fill_color=track_bg_color,
            border_color=None,
            radius=track_radius,
        )

        if self._max_val > self._min_val:
            ratio = (self._value - self._min_val) / (self._max_val - self._min_val)
            fill_width = ratio * track_rect.width
            if fill_width > 0:
                context.save_clip()
                try:
                    context.clip_rect(
                        track_rect.x,
                        track_rect.y - 1,
                        fill_width,
                        track_rect.height + 2,
                    )
                    context.draw_rectangle(
                        bg_track,
                        fill_color=track_fill_color,
                        border_color=None,
                        radius=track_radius,
                    )
                finally:
                    context.restore_clip()

        thumb_radius = thumb / 2

        thumb_rect = Rect(thumb_x - thumb / 2, thumb_y - thumb / 2, thumb, thumb)
        if self.enabled and not self._dragging and not self._hovered:
            context.draw_rectangle(
                thumb_rect,
                fill_color=thumb_fill,
                border_color=theme_color,
                border_width=2,
                radius=thumb_radius,
            )
        else:
            context.draw_rectangle(
                thumb_rect,
                fill_color=thumb_fill,
                border_color=None,
                radius=thumb_radius,
            )

        if self._show_value:
            val_text = f"{self._value:.0f}" if self._step >= 1 else f"{self._value:.1f}"
            font = Font(size=font_size, weight=400)
            text_color = theme_manager.current_theme.text

            # 局部坐标：值文本 x = width + spacing，y 居中
            val_x = self.width + 8
            val_y = (self.height - font_size) / 2
            val_rect = Rect(val_x, val_y, 40, font_size)
            context.draw_text(val_text, val_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled and not self._dragging:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
