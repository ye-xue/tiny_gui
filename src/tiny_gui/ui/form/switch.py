"""
Switch 开关组件
布尔值切换控件，比 Checkbox 更直观
"""

from typing import Callable, Optional, Tuple

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import DesignTokens
from ..core import BoxConstraints, Component


class Switch(Component):
    """
    开关组件

    特性：
    - 滑块式布尔切换
    - 平滑的视觉反馈
    - 支持禁用状态
    - 支持自定义颜色和尺寸
    - 支持活跃/非活跃文字标签

    用法：
        switch = Switch(value=True, on_change=lambda v: print(v))
        switch = Switch(label="启用通知", active_text="开", inactive_text="关")
    """

    DEFAULT_WIDTH = 44
    DEFAULT_HEIGHT = 22
    DEFAULT_THUMB_SIZE = 18
    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_BASE

    @property
    def value(self) -> bool:
        return self._value

    @value.setter
    def value(self, val: bool):
        self._value = val
        self.request_repaint()

    @property
    def label(self) -> str:
        return self._label

    @label.setter
    def label(self, val: str):
        self._label = val
        self.request_layout()

    def __init__(
        self,
        value: bool = False,
        label: str = "",
        active_text: str = "",
        inactive_text: str = "",
        on_change: Optional[Callable[[bool], None]] = None,
        enabled: bool = True,
        active_color: Color = DesignTokens.colors.primary,
        inactive_color: Color = DesignTokens.colors.border_base,
        thumb_size: int = DEFAULT_THUMB_SIZE,
        font_size: int = DEFAULT_FONT_SIZE,
        **kwargs,
    ):
        """
        Args:
            value: 开关状态
            label: 标签文本
            active_text: 开启时内部显示文字
            inactive_text: 关闭时内部显示文字
            on_change: 状态变化回调，参数为当前是否开启
            enabled: 是否启用
            active_color: 开启状态颜色
            inactive_color: 关闭状态颜色
            thumb_size: 滑块尺寸
            font_size: 标签字体大小
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered = False
        self._pressed = False
        self._on_change = on_change

        # property 参数走 setter
        self.enabled = enabled
        self.value = value
        self.label = label
        self.active_text = active_text
        self.inactive_text = inactive_text
        self.active_color = active_color
        self.inactive_color = inactive_color
        self.thumb_size = thumb_size
        self.font_size = font_size

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    @property
    def active_text(self) -> str:
        return self._active_text

    @active_text.setter
    def active_text(self, value: str):
        self._active_text = value
        self.request_repaint()

    @property
    def inactive_text(self) -> str:
        return self._inactive_text

    @inactive_text.setter
    def inactive_text(self, value: str):
        self._inactive_text = value
        self.request_repaint()

    @property
    def active_color(self) -> Color:
        return self._active_color

    @active_color.setter
    def active_color(self, val: Color):
        self._active_color = val
        self.request_repaint()

    @property
    def inactive_color(self) -> Color:
        return self._inactive_color

    @inactive_color.setter
    def inactive_color(self, val: Color):
        self._inactive_color = val
        self.request_repaint()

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

    def _handle_mouse_enter(self, event):
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self.request_repaint()
        else:
            self.set_cursor(CursorType.NO)

    def _handle_mouse_leave(self, event):
        self._hovered = False
        self._pressed = False
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if self.enabled:
            self._pressed = True
            self.request_repaint()

    def _handle_mouse_up(self, event):
        if self.enabled and self._pressed:
            self._pressed = False
            self._value = not self._value
            if self._on_change is not None:
                self._on_change(self._value)
            self.request_repaint()

    def _estimate_text_width(self, text: str, font_size: int) -> float:
        return estimate_text_width(text, font_size)

    def _calculate_inner_text_switch_width(self) -> float:
        if not self._active_text and not self._inactive_text:
            return 0

        inner_font_size = max(9, (self._font_size or self.DEFAULT_FONT_SIZE) - 4)
        max_text = max(self._active_text, self._inactive_text, key=len)
        text_w = self._estimate_text_width(max_text, inner_font_size)

        thumb = self._thumb_size or self.DEFAULT_THUMB_SIZE
        sh = self.DEFAULT_HEIGHT
        padding = (sh - thumb) / 2
        min_sw = padding * 2 + thumb + text_w + 8
        return min_sw

    def _get_effective_switch_width(self) -> float:
        sw: float = self.DEFAULT_WIDTH
        inner_sw = self._calculate_inner_text_switch_width()
        if inner_sw > sw:
            sw = inner_sw
        return sw

    def get_preferred_size(self) -> Tuple[float, float]:
        sw = self._get_effective_switch_width()
        sh = self.DEFAULT_HEIGHT
        h = max(sh, (self._font_size or self.DEFAULT_FONT_SIZE) + 4)

        w = sw
        if self._label:
            label_width = self._estimate_text_width(self._label, self._font_size or self.DEFAULT_FONT_SIZE) + 8
            w += DesignTokens.spacing.SPACING_2 + label_width

        return (w, float(h))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        sw = self._get_effective_switch_width()
        sh = self.DEFAULT_HEIGHT
        thumb = self._thumb_size or self.DEFAULT_THUMB_SIZE
        # 局部坐标：track 起始 y 居中
        track_y = (self.height - sh) / 2

        # ✅ DesignTokens.colors.X 已是 Color 实例；self._active_color / self._inactive_color 已归一化
        white = DesignTokens.colors.white
        if not self.enabled:
            if self._value:
                # 半透明 primary（×0.5）
                p = DesignTokens.colors.primary
                track_color = Color(p.r // 2, p.g // 2, p.b // 2)
            else:
                track_color = DesignTokens.colors.border_disabled
            thumb_fill = white
        elif self._value:
            if self._hovered:
                # hover 时 active_color ×1.1（cap 255）
                ac = self._active_color
                track_color = Color(
                    min(255, int(ac.r * 1.1)),
                    min(255, int(ac.g * 1.1)),
                    min(255, int(ac.b * 1.1)),
                )
            else:
                track_color = self._active_color
            thumb_fill = white
        else:
            if self._hovered:
                track_color = DesignTokens.colors.border_base
            else:
                track_color = self._inactive_color
            thumb_fill = white

        # 局部坐标：track 原点为 (0, track_y)
        track_rect = Rect(0, track_y, sw, sh)
        context.draw_rectangle(
            track_rect,
            fill_color=track_color,
            border_color=None,
            radius=sh / 2,
        )

        padding = (sh - thumb) / 2
        if self._value:
            thumb_x = sw - thumb - padding
        else:
            thumb_x = padding
        thumb_y = track_y + padding

        thumb_rect = Rect(thumb_x, thumb_y, thumb, thumb)
        context.draw_rectangle(
            thumb_rect,
            fill_color=thumb_fill,
            border_color=None,
            radius=thumb / 2,
        )

        inner_text = self._active_text if self._value else self._inactive_text
        if inner_text:
            inner_font_size = max(9, (self._font_size or self.DEFAULT_FONT_SIZE) - 4)
            font = Font(size=inner_font_size, weight=400)
            tw: float
            th: float
            tw, th = (
                context.measure_text(inner_text, font)
                if hasattr(context, "measure_text")
                else (len(inner_text) * 6.0, float(inner_font_size))
            )

            available_width = sw - thumb - padding * 2
            if self._value:
                text_x = padding + (available_width - tw) / 2
            else:
                text_x = padding + thumb + (available_width - tw) / 2
            text_y = track_y + (sh - th) / 2
            text_rect = Rect(text_x, text_y, tw, th)
            context.draw_text(inner_text, text_rect, font, white)

        if self._label:
            # 局部坐标：label 起始 x = sw + spacing
            label_x = sw + DesignTokens.spacing.SPACING_2
            font = Font(size=self._font_size or self.DEFAULT_FONT_SIZE, weight=400)

            if not self.enabled:
                text_color = DesignTokens.colors.text_disabled
            else:
                text_color = DesignTokens.colors.text_regular

            tw, th = (
                context.measure_text(self._label, font)
                if hasattr(context, "measure_text")
                else (
                    len(self._label) * (self._font_size or self.DEFAULT_FONT_SIZE) * 0.6,
                    float(self._font_size or self.DEFAULT_FONT_SIZE),
                )
            )
            label_y = (self.height - th) / 2
            label_rect = Rect(label_x, label_y, self.width - sw - DesignTokens.spacing.SPACING_2, th)
            context.draw_text(self._label, label_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
