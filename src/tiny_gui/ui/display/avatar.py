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
        color: str = DesignTokens.colors.primary,
        text_color: str = '#ffffff',
        circle: bool = True,
        avatar_size: int = None,
        font_size: int = None,
        **kwargs
    ):
        super().__init__(**kwargs)

        self.text = text
        self.src = src
        self.size = size
        self.color = color
        self.text_color = text_color
        self.circle = circle
        self.avatar_size = avatar_size
        self.font_size = font_size

    @property
    def circle(self) -> bool:
        return self._circle

    @circle.setter
    def circle(self, value: bool):
        self._circle = value
        self.request_repaint()

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, value: str):
        self._color = value
        self.request_repaint()

    @property
    def text_color(self) -> str:
        return self._text_color

    @text_color.setter
    def text_color(self, value: str):
        self._text_color = value
        self.request_repaint()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self.request_repaint()

    @property
    def avatar_size(self) -> Optional[int]:
        return self._avatar_size

    @avatar_size.setter
    def avatar_size(self, value: Optional[int]):
        self._avatar_size = value
        self.request_layout()

    @property
    def effective_size(self) -> int:
        if self._avatar_size is not None:
            return self._avatar_size
        return self._SIZE_CONFIG[self._size]['size']

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    def get_preferred_size(self) -> Tuple[float, float]:
        s = self.effective_size
        return (s, s)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        s = self.effective_size
        self.width = max(constraints.min_width, min(s, constraints.max_width))
        self.height = max(constraints.min_height, min(s, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        s = self.effective_size
        radius = s / 2 if self._circle else DesignTokens.border_radius.RADIUS_SM

        if self._src:
            if self._circle:
                context.save_clip()
                path = context.create_path()
                cx = self._absolute_x + s / 2
                cy = self._absolute_y + s / 2
                r = s / 2
                path.move_to(cx + r, cy)
                path.arc_to(Rect(cx - r, cy - r, 2 * r, 2 * r), 0, 360)
                path.close()
                context.clip_path(path)
                img_rect = Rect(self._absolute_x, self._absolute_y, s, s)
                context.draw_image(self._src, img_rect)
                context.restore_clip()
            else:
                img_rect = Rect(self._absolute_x, self._absolute_y, s, s)
                context.draw_image(self._src, img_rect)
        else:
            bg_rgb = DesignTokens.colors.to_rgb(self._color)
            avatar_rect = Rect(self._absolute_x, self._absolute_y, s, s)
            context.draw_rectangle(
                avatar_rect,
                fill_color=Color.from_tuple(bg_rgb),
                border_color=None,
                radius=radius,
            )

            if self._text:
                display_char = self._text[0] if self._text else ""
                font = Font(size=self.effective_font_size, weight=700)
                text_rgb = DesignTokens.colors.to_rgb(self._text_color) if not self._text_color.startswith('#') else DesignTokens.hex_to_rgb(self._text_color)
                text_color = Color.from_tuple(text_rgb)

                tw, th = context.measure_text(display_char, font) if hasattr(context, 'measure_text') else (self.effective_font_size * 0.6, self.effective_font_size)
                text_rect = Rect(self._absolute_x + (s - tw) / 2, self._absolute_y + (s - th) / 2, tw, th)
                context.draw_text(display_char, text_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
