"""
Avatar 头像组件
用图标、图片或文字展示用户信息
"""

from typing import Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from ..core import BoxConstraints, Component


class Avatar(Component):
    """
    头像组件

    特性：
    - 支持文字头像（自动取首字）
    - 支持图片头像
    - 支持圆形/方形
    - 支持自定义颜色
    - 支持通过 size 参数控制尺寸

    用法：
        Avatar(text="张三")
        Avatar(text="张三", size=48)
        Avatar(src="avatar.png")
    """

    DEFAULT_SIZE = 36
    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_BASE
    DEFAULT_COLOR = DesignTokens.colors.primary
    DEFAULT_TEXT_COLOR = DesignTokens.colors.white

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
    def size(self) -> int:
        return self._size

    @size.setter
    def size(self, value: int):
        self._size = value
        self.request_layout()

    @property
    def effective_avatar_size(self) -> int:
        """最终生效的头像尺寸。"""
        return self._size

    def __init__(
        self,
        text: str = "",
        src: Union[str, bytes] = None,
        color: Optional[Color] = None,
        text_color: Optional[Color] = None,
        circle: bool = True,
        size: int = DEFAULT_SIZE,
        font_size: int = None,
        **kwargs,
    ):
        """
        Args:
            text: 显示的文字（取首字作为头像内容）
            src: 图片路径或字节流（None 表示使用文字模式）
            color: 背景颜色（None 时使用主题主色），接受 Color / str / tuple
            text_color: 文字颜色（None 时使用白色），接受 Color / str / tuple
            circle: 是否为圆形
            size: 头像尺寸
            font_size: 字体大小（None 时使用默认 FONT_SIZE_BASE）
        """
        super().__init__(**kwargs)

        self.text = text
        self.src = src
        self.color = color
        self.text_color = text_color
        self.circle = circle
        self.size = size
        self.font_size = font_size

    @property
    def circle(self) -> bool:
        return self._circle

    @circle.setter
    def circle(self, value: bool):
        self._circle = value
        self.request_repaint()

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, value):
        self._color = value
        self.request_repaint()

    @property
    def effective_color(self) -> Color:
        """最终生效的背景色（用户值优先于默认主色）。"""
        if self._color is not None:
            return self._color
        return self.DEFAULT_COLOR

    @property
    def text_color(self) -> Optional[Color]:
        return self._text_color

    @text_color.setter
    def text_color(self, value):
        self._text_color = value
        self.request_repaint()

    @property
    def effective_text_color(self) -> Color:
        """最终生效的文字色（用户值优先于默认白色）。"""
        if self._text_color is not None:
            return self._text_color
        return self.DEFAULT_TEXT_COLOR

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self.request_repaint()

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于默认值）。"""
        if self._font_size is not None:
            return self._font_size
        return self.DEFAULT_FONT_SIZE

    def get_preferred_size(self) -> Tuple[float, float]:
        s = self.effective_avatar_size
        return (s, s)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        s = self.effective_avatar_size
        self.width = max(constraints.min_width, min(s, constraints.max_width))
        self.height = max(constraints.min_height, min(s, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        # 局部坐标模型：translate 到自身相对父级的位置
        context.save()
        context.translate(self.offset_x, self.offset_y)
        s = min(self.width, self.height)
        radius = s / 2 if self._circle else DesignTokens.border_radius.RADIUS_SM

        if self._src:
            if self._circle:
                context.save_clip()
                path = context.create_path()
                # 局部坐标：圆心即 (s/2, s/2)
                cx = s / 2
                cy = s / 2
                r = s / 2
                path.move_to(cx + r, cy)
                path.arc_to(Rect(cx - r, cy - r, 2 * r, 2 * r), 0, 360)
                path.close()
                context.clip_path(path)
                img_rect = Rect(0, 0, s, s)
                context.draw_image(self._src, img_rect)
                context.restore_clip()
            else:
                img_rect = Rect(0, 0, s, s)
                context.draw_image(self._src, img_rect)
        else:
            # 局部坐标：背景框原点为 (0, 0)
            avatar_rect = Rect(0, 0, s, s)
            context.draw_rectangle(
                avatar_rect,
                fill_color=self.effective_color,
                border_color=None,
                radius=radius,
            )

            if self._text:
                display_char = self._text[0] if self._text else ""
                font_size = self.effective_font_size
                font = Font(size=font_size, weight=700)
                text_color = self.effective_text_color

                tw, th = (
                    context.measure_text(display_char, font)
                    if hasattr(context, "measure_text")
                    else (font_size * 0.6, font_size)
                )
                # 局部坐标：文字居中于 (s/2, s/2)
                text_rect = Rect((s - tw) / 2, (s - th) / 2, tw, th)
                context.draw_text(display_char, text_rect, font, text_color)

        context.restore()

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
