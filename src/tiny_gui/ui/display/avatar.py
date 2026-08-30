"""
Avatar 头像组件
用图标、图片或文字展示用户信息
"""

from typing import Dict, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ComponentSize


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
        Avatar(text="张三", size=48)            # 数值像素尺寸（具体值优先）
        Avatar(text="张三", size="large")       # size 档位（主题三档 token 驱动）
        Avatar(src="avatar.png")
    """

    # 私有字段类型声明：property 在 __init__ 之前引用这些字段，需类级注解供 mypy 推断
    _size: Optional[Union[int, ComponentSize]]

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, int]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。"""
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: t.avatar_size_small,
            ComponentSize.DEFAULT: t.avatar_size,
            ComponentSize.LARGE: t.avatar_size_large,
        }

    @property
    def effective_avatar_size(self) -> int:
        """最终生效的头像尺寸（数值优先；枚举/字符串按 size 档位取主题值）。"""
        if isinstance(self._size, (int, float)):
            return int(self._size)
        tier = self._size if isinstance(self._size, ComponentSize) else ComponentSize.DEFAULT
        return self._SIZE_CONFIG[tier]

    def __init__(
        self,
        text: str = "",
        src: Optional[Union[str, bytes]] = None,
        color: Optional[Color] = None,
        text_color: Optional[Color] = None,
        circle: bool = True,
        size: Optional[Union[int, ComponentSize, str]] = None,
        font_size: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            text: 显示的文字（取首字作为头像内容）
            src: 图片路径或字节流（None 表示使用文字模式）
            color: 背景颜色（None 时使用主题主色），接受 Color / str / tuple
            text_color: 文字颜色（None 时使用白色），接受 Color / str / tuple
            circle: 是否为圆形
            size: 头像尺寸——数值为像素尺寸（具体值优先）；ComponentSize 或字符串 small/default/large
                走主题三档 token（avatar_size_small/40/large）；None 使用 DEFAULT 档
            font_size: 字体大小（None 时使用默认 FONT_SIZE_BASE）
        """
        super().__init__(**kwargs)

        # size setter 有相等性守卫（守卫会先读字段），需前置初始化
        self._size = None

        self.text = text
        self.src = src
        self.color = color
        self.text_color = text_color
        self.circle = circle
        self.size = self.convert_enum(size, ComponentSize) if isinstance(size, str) else size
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
    def color(self, value: Optional[Color]):
        self._color = value
        self.request_repaint()

    @property
    def effective_color(self) -> Color:
        """最终生效的背景色（用户值优先于默认主色）。"""
        if self._color is not None:
            return self._color
        return theme_manager.current_theme.primary

    @property
    def text_color(self) -> Optional[Color]:
        return self._text_color

    @text_color.setter
    def text_color(self, value: Optional[Color]):
        self._text_color = value
        self.request_repaint()

    @property
    def effective_text_color(self) -> Color:
        """最终生效的文字色（用户值优先于默认白色）。"""
        if self._text_color is not None:
            return self._text_color
        return theme_manager.current_theme.white

    @property
    def src(self) -> Optional[Union[str, bytes]]:
        return self._src

    @src.setter
    def src(self, value: Optional[Union[str, bytes]]):
        self._src = value
        self.request_repaint()

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        self._text = value
        self.request_repaint()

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
        return theme_manager.current_theme.font_size_base

    @property
    def size(self) -> Optional[Union[int, ComponentSize]]:
        """头像尺寸：int 像素值，或 ComponentSize 档位（None = DEFAULT 档）。"""
        return self._size

    @size.setter
    def size(self, value: Optional[Union[int, ComponentSize, str]]):
        if value is None:
            new_size: Optional[Union[int, ComponentSize]] = None
        elif isinstance(value, (int, float)):
            new_size = int(value)
        else:
            new_size = self.convert_enum(value, ComponentSize)
        if self._size == new_size:
            return
        self._size = new_size
        self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        s = self.effective_avatar_size
        return (s, s)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        s = self.effective_avatar_size
        self.width = max(constraints.min_width, min(s, constraints.max_width))
        self.height = max(constraints.min_height, min(s, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        s = min(self.width, self.height)
        radius = s / 2 if self._circle else theme_manager.current_theme.border_radius_sm

        if self.src:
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
                context.draw_image(self.src, img_rect)
                context.restore_clip()
            else:
                img_rect = Rect(0, 0, s, s)
                context.draw_image(self.src, img_rect)
        else:
            # 局部坐标：背景框原点为 (0, 0)
            avatar_rect = Rect(0, 0, s, s)
            context.draw_rectangle(
                avatar_rect,
                fill_color=self.effective_color,
                border_color=None,
                radius=radius,
            )

            if self.text:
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

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
