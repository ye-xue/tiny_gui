"""
Rate 评分组件
用于评分场景
"""

import builtins
from typing import Callable, Dict, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ComponentSize


class Rate(Component):
    """
    评分组件

    特性：
    - 支持半星
    - 支持自定义图标字符
    - 支持最大分值
    - 支持只读模式
    - 支持自定义颜色

    用法：
        Rate(value=3, on_change=lambda v: print(v))
        Rate(value=3.5, allow_half=True, max=10)
    """

    # ── 声明式属性（reactive_attr）──
    size = reactive_attr(default=ComponentSize.DEFAULT, invalidates="layout", enum=ComponentSize)
    allow_half = reactive_attr(default=False, invalidates="repaint")
    readonly = reactive_attr(default=False, invalidates="repaint")
    color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    void_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    star_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    gap: Optional[int] = reactive_attr(default=None, invalidates="layout")
    icon = reactive_attr(default="★", invalidates="repaint")

    # value / max_count 保留手写 property：setter 含范围钳制（value → [0, max]，max_count → >= 1）
    _value: float

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。"""
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: {"star_size": t.rate_star_size_small, "gap": t.rate_gap_small},
            ComponentSize.DEFAULT: {"star_size": t.rate_star_size, "gap": t.rate_gap},
            ComponentSize.LARGE: {"star_size": t.rate_star_size_large, "gap": t.rate_gap_large},
        }

    @property
    def effective_star_size(self) -> int:
        """星星尺寸（用户值优先于 size 档位默认值）。"""
        if self.star_size is not None:
            return int(self.star_size)
        return self._SIZE_CONFIG[self.size]["star_size"]

    @property
    def effective_gap(self) -> int:
        """星星间距（用户值优先于 size 档位默认值）。"""
        if self.gap is not None:
            return int(self.gap)
        return self._SIZE_CONFIG[self.size]["gap"]

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, val: float):
        self._value = max(0, min(val, self._max))
        self.request_repaint()

    @property
    def max(self) -> int:
        return self._max

    @max.setter
    def max(self, val: int):
        self._max = builtins.max(1, val)
        self.request_layout()

    def __init__(
        self,
        value: float = 0,
        max_count: int = 5,
        allow_half: bool = False,
        readonly: bool = False,
        enabled: bool = True,
        color: Optional[Color] = None,
        void_color: Optional[Color] = None,
        icon: str = "★",
        on_change: Optional[Callable[[float], None]] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        star_size: Optional[int] = None,
        gap: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            value: 当前评分值
            max_count: 最大分值（星星数量）
            allow_half: 是否允许半星
            readonly: 是否只读
            enabled: 是否启用
            color: 星星颜色（None 时使用主题 warning，antd colorWarning）
            void_color: 未选中星星颜色（None 时使用主题 fill）
            icon: 星星图标字符
            on_change: 评分变化回调，参数为当前评分值
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），决定星星尺寸/间距的默认值
            star_size: 星星尺寸（None 使用 size 档位默认值）
            gap: 星星间距（None 使用 size 档位默认值）
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_value: float = -1
        self._on_change = on_change

        # property/descriptor 参数走 setter
        self.enabled = enabled
        self.max_count = max_count
        self.allow_half = allow_half
        self.readonly = readonly
        self.value = value
        self.color = color
        self.size = self.convert_enum(size, ComponentSize)
        self.star_size = star_size
        self.gap = gap
        self.void_color = void_color
        self.icon = icon

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        if not self.readonly:
            self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    @property
    def max_count(self) -> int:
        return self._max

    @max_count.setter
    def max_count(self, value: int):
        self._max = builtins.max(1, value)
        self.request_layout()

    @property
    def effective_color(self) -> Color:
        """最终生效的星星颜色（用户值优先于主题 warning）。"""
        if self.color is not None:
            return self.color
        return theme_manager.current_theme.warning

    @property
    def effective_void_color(self) -> Color:
        """最终生效的未选中星星颜色（用户值优先于主题 fill）。"""
        if self.void_color is not None:
            return self.void_color
        return theme_manager.current_theme.fill

    def _value_from_x(self, local_x: float) -> float:
        step_w = self.effective_star_size + self.effective_gap
        for i in range(self._max):
            star_x = i * step_w
            if local_x < star_x + step_w:
                if self.allow_half:
                    if local_x < star_x + step_w / 2:
                        return i + 0.5
                    else:
                        return i + 1
                else:
                    return i + 1
        return float(self._max)

    def _handle_mouse_enter(self, event):
        if self.enabled:
            if self.readonly:
                self.set_cursor(CursorType.NO)
            else:
                self.set_cursor(CursorType.HAND)
        else:
            self.set_cursor(CursorType.NO)

    def _handle_mouse_move(self, event):
        if not self.enabled or not hasattr(event, "mouse") or not event.mouse:
            return
        local_x = event.local_x
        new_val = self._value_from_x(local_x)
        if new_val != self._hovered_value:
            self._hovered_value = new_val
            if self.readonly:
                self.set_cursor(CursorType.NO)
            else:
                self.set_cursor(CursorType.HAND)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_value != -1:
            self._hovered_value = -1
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not self.enabled or not hasattr(event, "mouse") or not event.mouse:
            return
        local_x = event.local_x
        new_val = self._value_from_x(local_x)
        if new_val != self._value:
            self._value = new_val
            if self._on_change is not None:
                self._on_change(new_val)
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        step_w = self.effective_star_size + self.effective_gap
        w = self._max * step_w - self.effective_gap
        return (w, float(self.effective_star_size))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        active_val = (
            self._value if self.readonly else (self._hovered_value if self._hovered_value >= 0 else self._value)
        )
        step_w = self.effective_star_size + self.effective_gap
        star_size = self.effective_star_size

        # ✅ effective_color / effective_void_color 已是 Color 实例
        if self.enabled:
            active_color = self.effective_color
            void_color = self.effective_void_color
        else:
            # antd 禁用态：星星统一用 fill 系列
            active_color = theme_manager.current_theme.fill
            void_color = theme_manager.current_theme.fill

        font = Font(size=star_size, weight=400)

        for i in range(self._max):
            # 局部坐标：星星起始 x = i*step_w，y = 0
            star_x = i * step_w
            star_y = 0

            if i < int(active_val):
                star_rect = Rect(star_x, star_y, star_size, star_size)
                context.draw_text(self.icon, star_rect, font, active_color)
            elif i == int(active_val) and active_val > int(active_val) and self.allow_half:
                half_w = star_size / 2
                star_rect = Rect(star_x, star_y, star_size, star_size)
                context.draw_text(self.icon, star_rect, font, void_color)

                context.save_clip()
                context.clip_rect(star_x, star_y, half_w, star_size)
                context.draw_text(self.icon, star_rect, font, active_color)
                context.restore_clip()
            else:
                star_rect = Rect(star_x, star_y, star_size, star_size)
                context.draw_text(self.icon, star_rect, font, void_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
