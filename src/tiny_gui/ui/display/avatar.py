"""
Avatar 头像组件
用图标、图片或文字展示用户信息
"""

from typing import Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens
from ..enums import ComponentSize


class Avatar(Component):
    """
    头像组件

    特性：
    - 支持文字头像（自动取首字）
    - 支持图片头像
    - 支持三种尺寸
    - 支持圆形/方形
    - 支持自定义颜色

    用法：
        Avatar(text="张三")
        Avatar(src="avatar.png")
        Avatar(text="A", size=ComponentSize.LARGE)
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'size': 28,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
        },
        ComponentSize.DEFAULT: {
            'size': 36,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
        },
        ComponentSize.LARGE: {
            'size': 48,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
        }
    }

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        self._text = value
        self.request_repaint()

    @property
    def src(self):
        return self._src

    @src.setter
    def src(self, value):
        self._src = value
        self.request_repaint()

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value):
        self._size = self.convert_enum(value, ComponentSize)
        self.request_layout()

    def __init__(
        self,
        text: str = "",
        src: Union[str, bytes] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        color: str = None,
        text_color: str = None,
        circle: bool = True,
        **kwargs
    ):
        super().__init__(**kwargs)

        self._text = text
        self._src = src
        self._size = self.convert_enum(size, ComponentSize)
        self._color = color or DesignTokens.colors.primary
        self._text_color = text_color or '#ffffff'
        self._circle = circle

    @property
    def avatar_size(self) -> int:
        return self._SIZE_CONFIG[self._size]['size']

    @property
    def font_size(self) -> int:
        return self._SIZE_CONFIG[self._size]['font_size']

    def get_preferred_size(self) -> Tuple[float, float]:
        s = self.avatar_size
        return (s, s)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        s = self.avatar_size
        self.width = max(constraints.min_width, min(s, constraints.max_width))
        self.height = max(constraints.min_height, min(s, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        s = self.avatar_size
        radius = s if self._circle else DesignTokens.border_radius.RADIUS_SM

        if self._src:
            if self._circle:
                context.save()
                path = context.create_path()
                cx = self.x + s / 2
                cy = self.y + s / 2
                r = s / 2
                path.move_to(cx + r, cy)
                path.arc_to(cx - r, cy - r, r, r, 0, 360)
                path.close()
                context.clip_path(path)
                img_rect = Rect(self.x, self.y, s, s)
                context.draw_image(self._src, img_rect)
                context.restore()
            else:
                img_rect = Rect(self.x, self.y, s, s)
                context.draw_image(self._src, img_rect)
        else:
            bg_rgb = DesignTokens.colors.to_rgb(self._color)
            avatar_rect = Rect(self.x, self.y, s, s)
            context.draw_rectangle(
                avatar_rect,
                fill_color=Color.from_tuple(bg_rgb),
                border_color=None,
                radius=radius,
            )

            if self._text:
                display_char = self._text[0] if self._text else ""
                font = Font(size=self.font_size, weight=700)
                text_rgb = DesignTokens.colors.to_rgb(self._text_color) if not self._text_color.startswith('#') else self._hex_to_rgb(self._text_color)
                text_color = Color.from_tuple(text_rgb)

                tw, th = context.measure_text(display_char, font) if hasattr(context, 'measure_text') else (self.font_size * 0.6, self.font_size)
                text_rect = Rect(self.x + (s - tw) / 2, self.y + (s - th) / 2, tw, th)
                context.draw_text(display_char, text_rect, font, text_color)

    @staticmethod
    def _hex_to_rgb(hex_color: str) -> tuple:
        hex_color = hex_color.lstrip('#')
        return (int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16))

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
