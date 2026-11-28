"""
Switch 开关组件
布尔值切换控件，比 Checkbox 更直观
"""

from typing import Callable, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._component_tokens import surface_colors
from .._metrics import switch_metrics
from .._semantic_colors import make_variants, resolve_color
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ComponentSize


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
        switch = Switch(checked=True, on_change=lambda v: print(v))
        switch = Switch(text="启用通知", checked_children="开", un_checked_children="关")
    """

    # ── 声明式属性（reactive_attr）──
    size = reactive_attr(default=ComponentSize.MEDIUM, invalidates="layout", enum=ComponentSize)
    checked = reactive_attr(default=False, invalidates="repaint")
    loading = reactive_attr(default=False, invalidates="repaint")
    text = reactive_attr(default="", invalidates="layout")

    # checked_children / un_checked_children 保留手写 property：仅接受字符串
    _checked_children: str
    _un_checked_children: str

    @property
    def checked_children(self) -> str:
        """开启时内部显示文字（仅字符串）。"""
        return self._checked_children

    @checked_children.setter
    def checked_children(self, value: str):
        if not isinstance(value, str):
            raise TypeError(f"checked_children 仅支持字符串，收到 {type(value).__name__}")
        if self._checked_children == value:
            return
        self._checked_children = value
        self.request_repaint()

    @property
    def un_checked_children(self) -> str:
        """关闭时内部显示文字（仅字符串）。"""
        return self._un_checked_children

    @un_checked_children.setter
    def un_checked_children(self, value: str):
        if not isinstance(value, str):
            raise TypeError(f"un_checked_children 仅支持字符串，收到 {type(value).__name__}")
        if self._un_checked_children == value:
            return
        self._un_checked_children = value
        self.request_repaint()

    @property
    def on_change(self) -> Optional[Callable[[bool], None]]:
        """状态变化回调（仅用户操作触发；可运行时替换/置 None）。"""
        return self._on_change

    @on_change.setter
    def on_change(self, value: Optional[Callable[[bool], None]]):
        self._on_change = value
    active_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    inactive_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    thumb_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    font_size: Optional[int] = reactive_attr(default=None, invalidates="layout")

    @property
    def effective_width(self) -> int:
        """轨道宽度（size 档位；带内部文字时按内容加宽）。"""
        return switch_metrics(self.size)["width"]

    @property
    def effective_height(self) -> int:
        """轨道高度（size 档位）。"""
        return switch_metrics(self.size)["height"]

    @property
    def effective_thumb_size(self) -> int:
        """滑块尺寸（用户值优先于 size 档位默认值）。"""
        if self.thumb_size is not None:
            return int(self.thumb_size)
        return switch_metrics(self.size)["thumb_size"]

    def __init__(
        self,
        checked: bool = False,
        text: str = "",
        checked_children: str = "",
        un_checked_children: str = "",
        on_change: Optional[Callable[[bool], None]] = None,
        disabled: bool = False,
        active_color: Optional[Color] = None,
        inactive_color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        thumb_size: Optional[int] = None,
        font_size: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            checked: 开关状态
            text: 外侧标签文本
            checked_children: 开启时内部显示文字（仅字符串）
            un_checked_children: 关闭时内部显示文字（仅字符串）
            on_change: 状态变化回调，参数为当前是否开启
            disabled: 是否禁用
            active_color: 开启状态颜色（None 时使用主题 primary）
            inactive_color: 关闭状态颜色（None 时使用主题 text_quaternary，antd colorTextQuaternary）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），
                决定轨道宽高/滑块尺寸/字号的默认值（来自主题三档 token）
            thumb_size: 滑块尺寸（None 使用 size 档位默认值）
            font_size: 标签字体大小（None 使用 size 档位默认值）
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered = False
        self._pressed = False
        self._on_change = on_change
        self._checked_children = ""
        self._un_checked_children = ""

        # property/descriptor 参数走 setter
        self.disabled = disabled
        self.checked = checked
        self.text = text
        self.checked_children = checked_children
        self.un_checked_children = un_checked_children
        self.active_color = active_color
        self.inactive_color = inactive_color
        self.size = self.convert_enum(size, ComponentSize)
        self.thumb_size = thumb_size
        self.font_size = font_size

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    @property
    def effective_active_color(self) -> Color:
        """最终生效的开启色（用户值优先于主题 primary）。"""
        return resolve_color(self.active_color, default_token="primary")

    @property
    def effective_inactive_color(self) -> Color:
        """最终生效的关闭色（用户值优先于主题 colorTextQuaternary）。"""
        return resolve_color(self.inactive_color, default_token="text_quaternary")

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self.font_size is not None:
            return int(self.font_size)
        return switch_metrics(self.size)["font_size"]

    def _is_interaction_blocked(self) -> bool:
        return self._disabled or self.loading

    def _handle_mouse_enter(self, event):
        if self.loading:
            self.set_cursor(CursorType.WAIT)
        elif self.enabled:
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
        if self.enabled and not self.loading:
            self._pressed = True
            self.request_repaint()

    def _handle_mouse_up(self, event):
        if self.enabled and not self.loading and self._pressed:
            self._pressed = False
            self.checked = not self.checked
            if self._on_change is not None:
                self._on_change(self.checked)
            self.request_repaint()

    def _estimate_text_width(self, text: str, font_size: int) -> float:
        return estimate_text_width(text, font_size)

    def _calculate_inner_text_switch_width(self) -> float:
        if not self.checked_children and not self.un_checked_children:
            return 0

        inner_font_size = max(9, (self.effective_font_size) - 4)
        max_text = max(self.checked_children, self.un_checked_children, key=len)
        text_w = self._estimate_text_width(max_text, inner_font_size)

        thumb = self.effective_thumb_size
        sh = self.effective_height
        padding = (sh - thumb) / 2
        min_sw = padding * 2 + thumb + text_w + 8
        return min_sw

    def _get_effective_switch_width(self) -> float:
        sw: float = self.effective_width
        inner_sw = self._calculate_inner_text_switch_width()
        if inner_sw > sw:
            sw = inner_sw
        return sw

    def get_preferred_size(self) -> Tuple[float, float]:
        sw = self._get_effective_switch_width()
        sh = self.effective_height
        h = max(sh, (self.effective_font_size) + 4)

        w = sw
        if self.text:
            label_gap = switch_metrics(self.size)["label_gap"]
            label_width = self._estimate_text_width(self.text, self.effective_font_size) + label_gap
            w += label_gap + label_width

        return (w, float(h))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        sw = self._get_effective_switch_width()
        sh = self.effective_height
        thumb = self.effective_thumb_size
        # 局部坐标：track 起始 y 居中
        track_y = (self.height - sh) / 2

        # ✅ theme_manager.current_theme.X 已是 Color 实例；effective_*_color 已归一化
        theme = theme_manager.current_theme
        white = theme.white
        active_color = self.effective_active_color
        if not self.enabled:
            # AntD 禁用态：整体 65% 不透明度（用 alpha 近似）
            track_color = (
                active_color.with_alpha(166) if self.checked else self.effective_inactive_color.with_alpha(166)
            )
            thumb_fill = white.with_alpha(166)
        elif self.checked:
            if self._hovered:
                track_color = (
                    make_variants(self.active_color, theme=theme).hover
                    if self.active_color is not None
                    else surface_colors(theme).border_hover
                )
            else:
                track_color = active_color
            thumb_fill = white
        else:
            # AntD：关闭态 colorTextQuaternary，悬停 colorTextTertiary
            if self._hovered and self.inactive_color is None:
                track_color = theme.text_tertiary
            else:
                track_color = self.effective_inactive_color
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
        if self.checked:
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

        inner_text = self.checked_children if self.checked else self.un_checked_children
        if inner_text:
            inner_font_size = max(9, self.effective_font_size - 4)
            font = Font(size=inner_font_size, weight=400)
            tw: float
            th: float
            tw, th = (
                context.measure_text(inner_text, font)
                if hasattr(context, "measure_text")
                else (len(inner_text) * 6.0, float(inner_font_size))
            )

            available_width = sw - thumb - padding * 2
            if self.checked:
                text_x = padding + (available_width - tw) / 2
            else:
                text_x = padding + thumb + (available_width - tw) / 2
            text_y = track_y + (sh - th) / 2
            text_rect = Rect(text_x, text_y, tw, th)
            context.draw_text(inner_text, text_rect, font, white)

        if self.text:
            # 局部坐标：label 起始 x = sw + label_gap
            label_gap = switch_metrics(self.size)["label_gap"]
            label_x = sw + label_gap
            font = Font(size=self.effective_font_size, weight=400)

            if not self.enabled:
                text_color = theme_manager.current_theme.text_disabled
            else:
                # antd 语义：label 文字使用 colorText
                text_color = theme_manager.current_theme.text

            tw, th = (
                context.measure_text(self.text, font)
                if hasattr(context, "measure_text")
                else (
                    len(self.text) * self.effective_font_size * 0.6,
                    float(self.effective_font_size),
                )
            )
            label_y = (self.height - th) / 2
            label_rect = Rect(label_x, label_y, self.width - sw - label_gap, th)
            context.draw_text(self.text, label_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
