"""
Image 图片组件
支持从文件路径或字节流加载图片，支持多种填充模式
"""

from typing import Optional, Tuple, Union

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ImageFit


class Image(Component):
    """
    图片组件

    特性：
    - 支持从文件路径加载
    - 支持从字节流加载
    - 支持多种填充模式（fill/contain/cover/none）
    - 支持设置透明度
    - 支持占位颜色
    - 支持圆角

    用法：
        # 从文件加载
        img = Image(src="C:/images/photo.png")

        # 从字节流加载
        with open("photo.png", "rb") as f:
            img = Image(src=f.read())

        # 设置填充模式和圆角
        img = Image(src="photo.png", fit=ImageFit.COVER, radius=8)
    """

    @property
    def src(self):
        return self._src

    @src.setter
    def src(self, value):
        self._src = value
        self._natural_width = 0.0
        self._natural_height = 0.0
        self._natural_src = None
        self.request_layout()

    @property
    def fit(self) -> ImageFit:
        return self._fit

    @fit.setter
    def fit(self, value):
        self._fit = self.convert_enum(value, ImageFit)
        self.request_repaint()

    @property
    def opacity(self) -> float:
        return self._opacity

    @opacity.setter
    def opacity(self, value: float):
        self._opacity = max(0.0, min(1.0, value))
        self.request_repaint()

    @property
    def radius(self) -> float:
        return self._radius

    @radius.setter
    def radius(self, value: float):
        self._radius = value
        self.request_repaint()

    @property
    def placeholder_color(self) -> Optional[Color]:
        return self._placeholder_color

    @placeholder_color.setter
    def placeholder_color(self, value: Optional[Color]):
        if getattr(self, "_placeholder_color", None) == value:
            return
        self._placeholder_color = value
        self.request_repaint()

    @property
    def effective_placeholder_color(self) -> Color:
        """最终生效的占位颜色（未指定时使用主题 bg_layout）。"""
        if self._placeholder_color is not None:
            return self._placeholder_color
        return theme_manager.current_theme.bg_layout

    def __init__(
        self,
        src: Optional[Union[str, bytes]] = None,
        width: Optional[float] = None,
        height: Optional[float] = None,
        fit: Union[ImageFit, str] = ImageFit.CONTAIN,
        opacity: float = 1.0,
        radius: float = 0,
        placeholder_color: Optional[Color] = None,
        **kwargs,
    ):
        """
        Args:
            src: 图片路径或字节流（None 显示占位色块）
            width: 固定宽度（None 根据图片比例自适应）
            height: 固定高度（None 根据图片比例自适应）
            fit: 填充模式，可选值为 ImageFit 枚举或字符串（fill/contain/cover/none）
            opacity: 透明度（0.0 ~ 1.0）
            radius: 圆角半径
            placeholder_color: 无图片时的占位颜色（None 时使用主题 bg_layout）
        """
        super().__init__(**kwargs)

        self.src = src
        self.fit = self.convert_enum(fit, ImageFit)
        self.opacity = opacity
        self.radius = radius
        self.placeholder_color = placeholder_color

        if width is not None:
            self.preferred_width = width
        if height is not None:
            self.preferred_height = height

    def _ensure_natural_size(self):
        """从渲染器测量并缓存图像自然尺寸（src 变化时失效）。

        无窗口/渲染器不可用时保持 0，走显式尺寸/占位路径。
        """
        if self._src is None or self._natural_src == self._src:
            return
        renderer = self.renderer
        if renderer is None:
            return
        try:
            measured = renderer.measure_image(self._src)
        except Exception:
            return
        if measured and measured[0] > 0 and measured[1] > 0:
            self._natural_width, self._natural_height = measured
        self._natural_src = self._src

    def get_preferred_size(self) -> Tuple[float, float]:
        self._ensure_natural_size()
        pref_w = self.preferred_width
        pref_h = self.preferred_height
        if pref_w is not None and pref_h is not None:
            return (pref_w, pref_h)
        if self._natural_width > 0 and self._natural_height > 0:
            ratio = self._natural_width / self._natural_height
            if pref_w is not None:
                return (pref_w, pref_w / ratio)
            if pref_h is not None:
                return (pref_h * ratio, pref_h)
            return (self._natural_width, self._natural_height)
        if pref_w is not None:
            return (pref_w, 100.0)
        if pref_h is not None:
            return (100.0, pref_h)
        return (100.0, 100.0)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._src:
            self._render_placeholder(context)
        elif self._radius > 0:
            self._render_with_radius(context)
        else:
            self._render_image(context)

    def _render_placeholder(self, context: IGraphicsContext):
        rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(
            rect,
            fill_color=self.effective_placeholder_color,
            border_color=theme_manager.current_theme.border_secondary,
            border_width=1,
            radius=self._radius,
        )

    def _render_image(self, context: IGraphicsContext):
        rect = Rect(0, 0, self.width, self.height)
        context.draw_image(self._src, rect, opacity=self._opacity)

    def _render_with_radius(self, context: IGraphicsContext):
        context.save_clip()
        path = context.create_path()
        r = self._radius
        x, y, w, h = 0, 0, self.width, self.height

        path.move_to(x + r, y)
        path.line_to(x + w - r, y)
        path.arc_to(Rect(x + w - 2 * r, y, 2 * r, 2 * r), -90, 90)
        path.line_to(x + w, y + h - r)
        path.arc_to(Rect(x + w - 2 * r, y + h - 2 * r, 2 * r, 2 * r), 0, 90)
        path.line_to(x + r, y + h)
        path.arc_to(Rect(x, y + h - 2 * r, 2 * r, 2 * r), 90, 90)
        path.line_to(x, y + r)
        path.arc_to(Rect(x, y, 2 * r, 2 * r), 180, 90)
        path.close()

        context.clip_path(path)
        rect = Rect(0, 0, self.width, self.height)
        context.draw_image(self._src, rect, opacity=self._opacity)
        context.restore_clip()

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
