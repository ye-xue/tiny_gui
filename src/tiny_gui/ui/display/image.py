"""
Image 图片组件
支持从文件路径或字节流加载图片，支持多种填充模式
"""

from typing import Optional, Tuple, Union

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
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

    # ── 声明式属性（reactive_attr）──
    fit = reactive_attr(default=ImageFit.CONTAIN, invalidates="repaint", enum=ImageFit)
    radius: float = reactive_attr(default=0, invalidates="repaint")
    placeholder_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")

    # src/opacity 保留手写 property：src 含自然尺寸缓存清理，opacity 含 0~1 钳制
    _src: Optional[Union[str, bytes]]
    _opacity: float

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
    def opacity(self) -> float:
        return self._opacity

    @opacity.setter
    def opacity(self, value: float):
        self._opacity = max(0.0, min(1.0, value))
        self.request_repaint()

    @property
    def effective_placeholder_color(self) -> Color:
        """最终生效的占位颜色（未指定时使用主题 bg_layout）。"""
        if self.placeholder_color is not None:
            return self.placeholder_color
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
        elif self.radius > 0:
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
            radius=self.radius,
        )

    def _image_draw_rect(self) -> Rect:
        """按 fit 计算图像绘制矩形（相对组件局部坐标）。"""
        self._ensure_natural_size()
        w, h = self.width, self.height
        nw, nh = self._natural_width, self._natural_height
        if nw <= 0 or nh <= 0 or self.fit is ImageFit.FILL:
            return Rect(0, 0, w, h)
        if self.fit is ImageFit.NONE:
            return Rect((w - nw) / 2, (h - nh) / 2, nw, nh)
        if self.fit is ImageFit.CONTAIN:
            scale = min(w / nw, h / nh)
        else:  # COVER
            scale = max(w / nw, h / nh)
        dw, dh = nw * scale, nh * scale
        return Rect((w - dw) / 2, (h - dh) / 2, dw, dh)

    def _render_image(self, context: IGraphicsContext):
        rect = self._image_draw_rect()
        needs_clip = rect.x < 0 or rect.y < 0 or rect.x + rect.width > self.width or rect.y + rect.height > self.height
        if needs_clip:
            context.save_clip()
            context.clip_rect(0, 0, self.width, self.height)
        context.draw_image(self._src, rect, opacity=self.opacity)
        if needs_clip:
            context.restore_clip()

    def _render_with_radius(self, context: IGraphicsContext):
        context.save_clip()
        path = context.create_path()
        r = self.radius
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
        context.draw_image(self._src, self._image_draw_rect(), opacity=self.opacity)
        context.restore_clip()
