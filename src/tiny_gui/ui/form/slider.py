"""
Slider 滑块组件
数值范围选择，支持拖拽和点击
"""

import math
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import slider_metrics
from .._semantic_colors import resolve_color
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ComponentSize, SliderStyle

_VALUE_TEXT_WIDTH = 80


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
        slider = Slider(min=0, max=100, value=50, on_change=lambda v: print(v))
        slider = Slider(min=0, max=1, step=0.1, value=0.5)
    """

    # ── 声明式属性（reactive_attr）──
    size = reactive_attr(default=ComponentSize.MEDIUM, invalidates="layout", enum=ComponentSize)
    show_value = reactive_attr(default=False, invalidates="repaint")
    style = reactive_attr(default=SliderStyle.DEFAULT, invalidates="layout", enum=SliderStyle)
    color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    thumb_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    font_size: Optional[int] = reactive_attr(default=None, invalidates="repaint")
    track_height: Optional[int] = reactive_attr(default=None, invalidates="layout")

    # value/min/max/step 保留手写 property：setter 含 _clamp_value 钳制与联动
    _value: Union[float, Tuple[float, float]]
    _min: float
    _max: float
    _step: float
    _range: bool
    _active_thumb: int
    _marks: Dict[float, str]

    @property
    def effective_thumb_size(self) -> int:
        """滑块尺寸（用户值优先于 size 档位默认值）。"""
        if self.thumb_size is not None:
            return int(self.thumb_size)
        return slider_metrics(self.size)["thumb_size"]

    @property
    def effective_track_height(self) -> int:
        """轨道高度（用户值优先于 size 档位默认值）。"""
        if self.track_height is not None:
            return int(self.track_height)
        return slider_metrics(self.size)["track_height"]

    @property
    def value(self) -> Union[float, Tuple[float, float]]:
        return self._value

    @value.setter
    def value(self, val):
        if self._range:
            self._value = self._clamp_pair(val)
        else:
            self._value = self._clamp_value(float(val))
        self.request_repaint()

    @property
    def range(self) -> bool:
        """是否双滑块区间模式。"""
        return self._range

    @range.setter
    def range(self, value: bool):
        value = bool(value)
        if self._range == value:
            return
        self._range = value
        if value:
            if not isinstance(self._value, tuple):
                current = self._single()
                self._value = self._clamp_pair((current, current))
        else:
            if isinstance(self._value, tuple):
                self._value = self._value[0]
        self.request_layout()
        self.request_repaint()

    @property
    def marks(self) -> Dict[float, str]:
        return dict(self._marks)

    @marks.setter
    def marks(self, value: Optional[Dict[float, str]]):
        self._marks = dict(value or {})
        self.request_layout()
        self.request_repaint()

    @property
    def min(self) -> float:
        return self._min

    @min.setter
    def min(self, val: float):
        val = float(val)
        if not math.isfinite(val):
            raise ValueError(f"min 必须是有限数值，收到 {val!r}")
        if val > self._max:
            raise ValueError(f"min ({val}) 不能大于 max ({self._max})")
        self._min = val
        self._value = self._clamp_pair(self._value) if self._range else self._clamp_value(self._single())
        self.request_layout()

    @property
    def max(self) -> float:
        return self._max

    @max.setter
    def max(self, val: float):
        val = float(val)
        if not math.isfinite(val):
            raise ValueError(f"max 必须是有限数值，收到 {val!r}")
        if val < self._min:
            raise ValueError(f"max ({val}) 不能小于 min ({self._min})")
        self._max = val
        self._value = self._clamp_pair(self._value) if self._range else self._clamp_value(self._single())
        self.request_layout()

    @property
    def step(self) -> float:
        return self._step

    @step.setter
    def step(self, val: float):
        val = float(val)
        if not math.isfinite(val) or val <= 0:
            raise ValueError(f"step 必须是正有限数值，收到 {val!r}")
        self._step = val
        self._value = self._clamp_pair(self._value) if self._range else self._clamp_value(self._single())
        self.request_repaint()

    @property
    def on_change(self) -> Optional[Callable[[Any], None]]:
        """值变化回调（仅用户操作触发；range 模式载荷为 (start, end)）。"""
        return self._on_change

    @on_change.setter
    def on_change(self, value: Optional[Callable[[Any], None]]):
        self._on_change = value

    def __init__(
        self,
        value: float = 0,
        min: float = 0,
        max: float = 100,
        step: float = 1,
        on_change: Optional[Callable[[float], None]] = None,
        show_value: bool = False,
        style: Union[SliderStyle, str] = SliderStyle.DEFAULT,
        disabled: bool = False,
        color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        track_height: Optional[int] = None,
        thumb_size: Optional[int] = None,
        font_size: Optional[int] = None,
        range: bool = False,
        marks: Optional[Dict[float, str]] = None,
        **kwargs,
    ):
        """
        Args:
            value: 当前值
            min: 最小值
            max: 最大值
            step: 步长（必须为正有限数值）
            on_change: 值变化回调，参数为当前值
            show_value: 是否显示当前值文字
            style: 滑块样式，可选 SliderStyle.DEFAULT 或对应字符串
            disabled: 是否禁用
            color: 主色（None 时使用主题 primary）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），决定轨道/滑块默认尺寸
            track_height: 轨道高度（None 使用 size 档位默认值）
            thumb_size: 滑块尺寸（None 使用 size 档位默认值）
            font_size: 值显示字体大小（None 使用 size 档位默认值）
            range: 是否双滑块区间模式（value 使用 (start, end)）
            marks: 刻度标记 {数值: 标签}
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._dragging = False
        self._hovered = False
        self._on_change = on_change
        # value/min_val/max_val/step 保留手写 property：_clamp_value 依赖这四个字段，
        # 必须在首次 setter 赋值前初始化
        self._range = False
        self._active_thumb = 0
        self._marks = {}
        self._value = 0
        self._min = 0.0
        self._max = 100.0
        self._step = 1.0

        # property/descriptor 参数走 setter
        self.disabled = disabled
        self.min = min
        self.max = max
        self.step = step
        self.show_value = show_value
        self.style = self.convert_enum(style, SliderStyle)
        self._range = False
        self.range = range
        if marks is not None:
            self.marks = marks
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
        """按 min 起点量化到 step，并在出口钳制到 [min, max]。"""
        value = max(self._min, min(self._max, float(val)))
        steps = math.floor((value - self._min) / self._step)
        return max(self._min, min(self._max, self._min + steps * self._step))

    def _clamp_pair(self, pair) -> Tuple[float, float]:
        try:
            first, second = float(pair[0]), float(pair[1])
        except (TypeError, ValueError, IndexError):
            first = second = float(self._min)
        low = self._clamp_value(first)
        high = self._clamp_value(second)
        return (low, high) if low <= high else (high, low)

    @property
    def effective_color(self) -> Color:
        """最终生效的主色（用户值优先于主题 primary）。"""
        return resolve_color(self.color, default_token="primary")

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self.font_size is not None:
            return int(self.font_size)
        return theme_manager.current_theme.font_size_base

    def _marks_height(self) -> float:
        return 18.0 if self._marks else 0.0

    def _content_height(self) -> float:
        return max(1.0, self.height - self._marks_height())

    def _get_value_text_rect(self) -> Rect:
        font_size = self.effective_font_size
        return Rect(
            self.width + 8,
            (self._content_height() - font_size) / 2,
            _VALUE_TEXT_WIDTH,
            font_size,
        )

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界：show_value 的值文本绘制在布局矩形右侧之外（局部坐标）。

        分层渲染按该边界归因脏区，漏掉值文本会导致拖动时文本不重绘。
        """
        if not self.show_value:
            return super().paint_bounds()
        rect = self._get_value_text_rect()
        return (0.0, 0.0, rect.x + rect.width, max(self.height, rect.y + rect.height))

    def _get_track_rect(self) -> Rect:
        # 局部坐标：原点 (0,0) 已由 render() 的 translate 应用
        thumb_size = self.effective_thumb_size
        track_height = self.effective_track_height
        padding = thumb_size / 2
        track_y = (self._content_height() - track_height) / 2
        return Rect(padding, track_y, self.width - thumb_size, track_height)

    def _thumb_x_for(self, value: float) -> float:
        if self._max == self._min:
            ratio = 0.0
        else:
            ratio = (value - self._min) / (self._max - self._min)
        thumb_size = self.effective_thumb_size
        padding = thumb_size / 2
        return padding + ratio * (self.width - thumb_size)

    def _get_thumb_x(self) -> float:
        return self._thumb_x_for(self._single())

    def _value_from_x(self, mouse_x: float) -> float:
        thumb_size = self.effective_thumb_size
        padding = thumb_size / 2
        track_width = self.width - thumb_size
        if track_width <= 0:
            return self._min
        ratio = (mouse_x - padding) / track_width
        ratio = max(0.0, min(1.0, ratio))
        return self._min + ratio * (self._max - self._min)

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

        new_val = self._clamp_value(self._value_from_x(local_x))

        if self._range:
            low, high = self._value if isinstance(self._value, tuple) else (self._single(), self._single())
            self._active_thumb = 0 if abs(new_val - low) <= abs(new_val - high) else 1
            if self._active_thumb == 0:
                low = min(new_val, high)
            else:
                high = max(new_val, low)
            new_value: Union[float, Tuple[float, float]] = (low, high)
        else:
            new_value = new_val

        if new_value != self._value:
            self._value = new_value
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

        new_val = self._clamp_value(self._value_from_x(local_x))
        if self._range and isinstance(self._value, tuple):
            low, high = self._value
            if self._active_thumb == 0:
                low = min(new_val, high)
            else:
                high = max(new_val, low)
            new_value: Union[float, Tuple[float, float]] = (low, high)
        else:
            new_value = new_val

        if new_value != self._value:
            self._value = new_value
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
        h = self.effective_thumb_size + 10 + self._marks_height()
        w = 200
        if self.show_value:
            w += 40
        return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        track_rect = self._get_track_rect()
        thumb = self.effective_thumb_size
        track_height = self.effective_track_height
        font_size = self.effective_font_size
        thumb_y = self._content_height() / 2

        theme = theme_manager.current_theme
        theme_color = self.effective_color
        if not self.enabled:
            track_bg_color = theme.fill_tertiary
            track_fill_color = theme.fill_tertiary
            thumb_fill = theme.fill
        else:
            track_bg_color = theme.fill_tertiary
            track_fill_color = theme_color
            thumb_fill = theme_color if (self._hovered or self._dragging) else theme.bg_container

        track_radius = track_height / 2
        bg_track = Rect(track_rect.x, track_rect.y, track_rect.width, track_rect.height)
        context.draw_rectangle(bg_track, fill_color=track_bg_color, border_color=None, radius=track_radius)

        if self._max > self._min:
            if self._range and isinstance(self._value, tuple):
                low = self._thumb_x_for(self._value[0])
                high = self._thumb_x_for(self._value[1])
            else:
                low = track_rect.x
                high = self._thumb_x_for(self._single())
            fill_width = max(0.0, high - low)
            if fill_width > 0:
                context.save_clip()
                try:
                    context.clip_rect(low, track_rect.y - 1, fill_width, track_rect.height + 2)
                    context.draw_rectangle(bg_track, fill_color=track_fill_color, border_color=None, radius=track_radius)
                finally:
                    context.restore_clip()

        # 刻度标记
        if self._marks:
            mark_font = Font(size=theme.font_size_sm, weight=400)
            mark_y = self._content_height() + 2
            for value, label in sorted(self._marks.items()):
                if not (self._min <= float(value) <= self._max):
                    continue
                x = self._thumb_x_for(float(value))
                context.draw_rectangle(Rect(x - 1, mark_y, 2, 3), fill_color=theme.text_quaternary)
                text = str(label)
                tw, th = context.measure_text(text, mark_font)
                context.draw_text(
                    text,
                    Rect(x - tw / 2, mark_y + 3, tw, th),
                    mark_font,
                    theme.text_secondary,
                )

        values: List[float] = (
            list(self._value) if self._range and isinstance(self._value, tuple) else [self._single()]
        )
        for value in values:
            thumb_x = self._thumb_x_for(value)
            thumb_rect = Rect(thumb_x - thumb / 2, thumb_y - thumb / 2, thumb, thumb)
            if self.enabled and not self._dragging and not self._hovered:
                context.draw_rectangle(
                    thumb_rect,
                    fill_color=thumb_fill,
                    border_color=theme_color,
                    border_width=2,
                    radius=thumb / 2,
                )
            else:
                context.draw_rectangle(
                    thumb_rect,
                    fill_color=thumb_fill,
                    border_color=None,
                    radius=thumb / 2,
                )

        if self.show_value:
            if self._range and isinstance(self._value, tuple):
                val_text = self._format_value(self._value[0]) + " - " + self._format_value(self._value[1])
            else:
                val_text = self._format_value(self._single())
            font = Font(size=font_size, weight=400)
            context.draw_text(val_text, self._get_value_text_rect(), font, theme.text)

    def _single(self) -> float:
        value = self._value
        return float(value[0]) if isinstance(value, tuple) else float(value)

    def _format_value(self, value: float) -> str:
        return f"{value:.0f}" if self._step >= 1 else f"{value:.1f}"

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled and not self._dragging:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
