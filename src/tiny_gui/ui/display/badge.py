"""
Badge 徽标组件
出现在图标或文字右上角的徽标数字
"""

from typing import Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens
from ..enums import ComponentType, ComponentSize


class Badge(Component):
    """
    徽标组件

    特性：
    - 支持数字徽标
    - 支持小红点模式
    - 支持自定义颜色
    - 自动定位在子组件右上角
    - 数字超过阈值显示 "99+"

    用法：
        Badge(value=5, child=Text(text="消息"))
        Badge(dot=True, child=Text(text="通知"))
        Badge(value=100, max=99, child=Text(text="邮件"))
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'font_size': DesignTokens.typography.FONT_SIZE_XS,
        },
        ComponentSize.DEFAULT: {
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
        },
        ComponentSize.LARGE: {
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
        }
    }

    @property
    def value(self) -> int:
        return self._value

    @value.setter
    def value(self, val: int):
        self._value = val
        self.request_repaint()

    @property
    def max(self) -> int:
        return self._max

    @max.setter
    def max(self, val: int):
        self._max = val
        self.request_repaint()

    @property
    def dot(self) -> bool:
        return self._dot

    @dot.setter
    def dot(self, val: bool):
        self._dot = val
        self.request_repaint()

    @property
    def hidden(self) -> bool:
        return self._hidden

    @hidden.setter
    def hidden(self, val: bool):
        self._hidden = val
        self.request_repaint()

    def __init__(
        self,
        value: int = 0,
        max: int = 99,
        dot: bool = False,
        hidden: bool = False,
        child: Component = None,
        color: str = DesignTokens.colors.danger,
        font_size: int = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        **kwargs
    ):
        super().__init__(**kwargs)

        self._max = max
        self.color = color
        self.font_size = font_size
        self._size = self.convert_enum(size, ComponentSize)
        self.value = value
        self.dot = dot
        self.hidden = hidden
        self._child = child

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, val: str):
        self._color = val
        self.request_repaint()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, val: Optional[int]):
        self._font_size = val
        self.request_repaint()

    @property
    def effective_color(self) -> str:
        return self._color

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    def _get_display_text(self) -> str:
        if self._dot:
            return ""
        if self._value > self._max:
            return f"{self._max}+"
        return str(self._value)

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._child:
            return self._child.get_preferred_size()
        return (20, 20)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            child_constraints = BoxConstraints(
                min_width=constraints.min_width,
                max_width=constraints.max_width,
                min_height=constraints.min_height,
                max_height=constraints.max_height,
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
            self.width = child_w
            self.height = child_h
        else:
            self.width = 20
            self.height = 20
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._child and self._child.visible:
            orig_x, orig_y = self._child.x, self._child.y
            self._child.x = self.x + orig_x
            self._child.y = self.y + orig_y
            self._child.render(context)
            self._child.x, self._child.y = orig_x, orig_y

        if not self._hidden and (self._dot or self._value > 0):
            self._render_badge(context)

    def _render_badge(self, context: IGraphicsContext):
        badge_rgb = DesignTokens.colors.to_rgb(self.effective_color)
        badge_color = Color.from_tuple(badge_rgb)

        if self._dot:
            dot_size = 8
            cx = self.x + self.width - dot_size / 2
            cy = self.y + dot_size / 2
            dot_rect = Rect(cx - dot_size / 2, cy - dot_size / 2, dot_size, dot_size)
            context.draw_ellipse(
                dot_rect,
                fill_color=badge_color,
                border_color=None,
            )
        else:
            text = self._get_display_text()
            font = Font(size=self.effective_font_size, weight=700)

            tw, th = context.measure_text(text, font) if hasattr(context, 'measure_text') else (len(text) * 7, self.effective_font_size)
            badge_h = max(th + 4, self.effective_font_size + 4)
            badge_w = max(tw + 8, badge_h)

            cx = self.x + self.width - badge_w / 2
            cy = self.y - badge_h / 2 + 2

            badge_rect = Rect(cx, cy, badge_w, badge_h)
            context.draw_ellipse(
                badge_rect,
                fill_color=badge_color,
                border_color=None,
            )

            text_color = Color.from_rgb(255, 255, 255)
            text_rect = Rect(cx + (badge_w - tw) / 2, cy + (badge_h - th) / 2, tw, th)
            context.draw_text(text, text_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
