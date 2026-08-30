"""
Switch 开关组件
布尔值切换控件，比 Checkbox 更直观
"""

from typing import Callable, Dict, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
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
        switch = Switch(value=True, on_change=lambda v: print(v))
        switch = Switch(label="启用通知", active_text="开", inactive_text="关")
    """

    # 私有字段类型声明：property 在 __init__ 之前引用这些字段，需类级注解供 mypy 推断
    _size: ComponentSize
    _thumb_size: Optional[int]
    _font_size: Optional[int]

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。"""
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: {
                "width": t.switch_width_small,
                "height": t.switch_height_small,
                "thumb_size": t.switch_thumb_size_small,
                "font_size": t.font_size_sm,
            },
            ComponentSize.DEFAULT: {
                "width": t.switch_width,
                "height": t.switch_height,
                "thumb_size": t.switch_thumb_size,
                "font_size": t.font_size_base,
            },
            ComponentSize.LARGE: {
                "width": t.switch_width_large,
                "height": t.switch_height_large,
                "thumb_size": t.switch_thumb_size_large,
                "font_size": t.font_size_lg,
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
    def effective_width(self) -> int:
        """轨道宽度（size 档位；带内部文字时按内容加宽）。"""
        return self._SIZE_CONFIG[self._size]["width"]

    @property
    def effective_height(self) -> int:
        """轨道高度（size 档位）。"""
        return self._SIZE_CONFIG[self._size]["height"]

    @property
    def effective_thumb_size(self) -> int:
        """滑块尺寸（用户值优先于 size 档位默认值）。"""
        if self._thumb_size is not None:
            return int(self._thumb_size)
        return self._SIZE_CONFIG[self._size]["thumb_size"]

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
        active_color: Optional[Color] = None,
        inactive_color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        thumb_size: Optional[int] = None,
        font_size: Optional[int] = None,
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
            active_color: 开启状态颜色（None 时使用主题 primary）
            inactive_color: 关闭状态颜色（None 时使用主题 fill_quaternary，antd colorFillQuaternary）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），
                决定轨道宽高/滑块尺寸/字号的默认值（来自主题三档 token）
            thumb_size: 滑块尺寸（None 使用 size 档位默认值）
            font_size: 标签字体大小（None 使用 size 档位默认值）
        """
        # size setter 有相等性守卫（守卫会先读字段），需前置初始化
        self._size = ComponentSize.DEFAULT

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered = False
        self._pressed = False
        self._on_change = on_change
        # active/inactive_color setter 有相等性守卫，需前置初始化
        self._active_color = None
        self._inactive_color = None

        # property 参数走 setter
        self.enabled = enabled
        self.value = value
        self.label = label
        self.active_text = active_text
        self.inactive_text = inactive_text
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
    def active_color(self) -> Optional[Color]:
        return self._active_color

    @active_color.setter
    def active_color(self, val: Optional[Color]):
        if getattr(self, "_active_color", None) == val:
            return
        self._active_color = val
        self.request_repaint()

    _active_color: Optional[Color]
    _inactive_color: Optional[Color]

    @property
    def effective_active_color(self) -> Color:
        """最终生效的开启色（用户值优先于主题 primary）。"""
        if self._active_color is not None:
            return self._active_color
        return theme_manager.current_theme.primary

    @property
    def inactive_color(self) -> Optional[Color]:
        return self._inactive_color

    @inactive_color.setter
    def inactive_color(self, val: Optional[Color]):
        if getattr(self, "_inactive_color", None) == val:
            return
        self._inactive_color = val
        self.request_repaint()

    @property
    def effective_inactive_color(self) -> Color:
        """最终生效的关闭色（用户值优先于主题 fill_quaternary）。"""
        if self._inactive_color is not None:
            return self._inactive_color
        return theme_manager.current_theme.fill_quaternary

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return self._SIZE_CONFIG[self._size]["font_size"]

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

        inner_font_size = max(9, (self.effective_font_size) - 4)
        max_text = max(self._active_text, self._inactive_text, key=len)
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
        if self._label:
            label_width = self._estimate_text_width(self._label, self.effective_font_size) + 8
            w += 8 + label_width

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
            if self._value:
                # antd 禁用开启态：主色降透明度
                track_color = theme.primary.with_alpha(128)
            else:
                track_color = theme.fill_quaternary
            thumb_fill = white
        elif self._value:
            # EP 语义：悬停不改变开启态颜色
            track_color = active_color
            thumb_fill = white
        else:
            # EP 语义：悬停不改变关闭态颜色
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
            if self._value:
                text_x = padding + (available_width - tw) / 2
            else:
                text_x = padding + thumb + (available_width - tw) / 2
            text_y = track_y + (sh - th) / 2
            text_rect = Rect(text_x, text_y, tw, th)
            context.draw_text(inner_text, text_rect, font, white)

        if self._label:
            # 局部坐标：label 起始 x = sw + spacing
            label_x = sw + 8
            font = Font(size=self.effective_font_size, weight=400)

            if not self.enabled:
                text_color = theme_manager.current_theme.text_disabled
            else:
                # antd 语义：label 文字使用 colorText
                text_color = theme_manager.current_theme.text

            tw, th = (
                context.measure_text(self._label, font)
                if hasattr(context, "measure_text")
                else (
                    len(self._label) * self.effective_font_size * 0.6,
                    float(self.effective_font_size),
                )
            )
            label_y = (self.height - th) / 2
            label_rect = Rect(label_x, label_y, self.width - sw - 8, th)
            context.draw_text(self._label, label_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
