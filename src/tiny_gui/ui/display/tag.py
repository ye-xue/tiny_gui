"""
Tag 标签组件
用于标记和分类，支持关闭、自定义颜色
"""

from typing import Callable, Optional, Tuple, Union, cast

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ComponentType
from .icon import Icon
from .icons import Close


class Tag(Component):
    """
    标签组件

    特性：
    - 支持多种类型（default/primary/success/warning/danger/info）
    - 支持关闭按钮
    - 支持自定义颜色
    - 默认样式类似朴素按钮（文字主题色，浅色背景，有边框）

    用法：
        Tag(text="标签")
        Tag(text="成功", type=ComponentType.SUCCESS)
        Tag(text="可关闭", closable=True, on_close=lambda: print("closed"))
    """

    DEFAULT_HEIGHT = 28
    DEFAULT_FONT_SIZE = theme_manager.current_theme.font_size_base
    DEFAULT_PADDING_X = 8
    DEFAULT_CLOSE_SIZE = 14

    _close_icon: Optional[Icon]

    _TYPE_COLOR_MAP = {
        ComponentType.DEFAULT: {
            "bg": theme_manager.current_theme.bg_container,
            "border": theme_manager.current_theme.border,
            "text": theme_manager.current_theme.text_secondary,
        },
        ComponentType.PRIMARY: {
            "bg": theme_manager.current_theme.primary_bg,
            "border": theme_manager.current_theme.primary,
            "text": theme_manager.current_theme.primary,
        },
        ComponentType.SUCCESS: {
            "bg": theme_manager.current_theme.success_bg,
            "border": theme_manager.current_theme.success,
            "text": theme_manager.current_theme.success,
        },
        ComponentType.WARNING: {
            "bg": theme_manager.current_theme.warning_bg,
            "border": theme_manager.current_theme.warning,
            "text": theme_manager.current_theme.warning,
        },
        ComponentType.DANGER: {
            "bg": theme_manager.current_theme.error_bg,
            "border": theme_manager.current_theme.error,
            "text": theme_manager.current_theme.error,
        },
        ComponentType.INFO: {
            "bg": theme_manager.current_theme.info_bg,
            "border": theme_manager.current_theme.info,
            "text": theme_manager.current_theme.info,
        },
    }

    _TYPE_LIGHT_COLOR_MAP = {
        ComponentType.DEFAULT: {
            "bg": theme_manager.current_theme.bg_container,
            "border": theme_manager.current_theme.border,
            "text": theme_manager.current_theme.text_secondary,
        },
        ComponentType.PRIMARY: {
            "bg": theme_manager.current_theme.primary_bg,
            "border": theme_manager.current_theme.primary,
            "text": theme_manager.current_theme.primary,
        },
        ComponentType.SUCCESS: {
            "bg": theme_manager.current_theme.success_bg,
            "border": theme_manager.current_theme.success,
            "text": theme_manager.current_theme.success,
        },
        ComponentType.WARNING: {
            "bg": theme_manager.current_theme.warning_bg,
            "border": theme_manager.current_theme.warning,
            "text": theme_manager.current_theme.warning,
        },
        ComponentType.DANGER: {
            "bg": theme_manager.current_theme.error_bg,
            "border": theme_manager.current_theme.error,
            "text": theme_manager.current_theme.error,
        },
        ComponentType.INFO: {
            "bg": theme_manager.current_theme.info_bg,
            "border": theme_manager.current_theme.info,
            "text": theme_manager.current_theme.info,
        },
    }

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        self._text = value
        self.request_layout()

    @property
    def type(self) -> ComponentType:
        return self._type

    @type.setter
    def type(self, value):
        self._type = self.convert_enum(value, ComponentType)
        self.request_repaint()

    @property
    def closable(self) -> bool:
        return self._closable

    @closable.setter
    def closable(self, value: bool):
        self._closable = value
        if value:
            if not self._close_icon:
                self._close_icon = Close(size=self._close_size, color=theme_manager.current_theme.text_tertiary)
                self._close_icon.parent = self
                self._children.append(self._close_icon)
        else:
            if self._close_icon:
                if self._close_icon in self._children:
                    self._children.remove(self._close_icon)
                self._close_icon = None
        self.request_layout()

    def __init__(
        self,
        text: str = "",
        type: Union[ComponentType, str] = ComponentType.DEFAULT,
        closable: bool = False,
        on_close: Optional[Callable] = None,
        light: bool = False,
        font_size: Optional[int] = None,
        padding_x: Optional[int] = None,
        close_size: int = DEFAULT_CLOSE_SIZE,
        color: Optional[Color] = None,
        **kwargs,
    ):
        """
        Args:
            text: 标签文本
            type: 标签类型，可选值为 ComponentType 枚举或字符串（default/primary/success/warning/danger/info）
            closable: 是否可关闭
            on_close: 关闭回调函数
            light: 是否为浅色模式
            font_size: 字体大小（None 使用默认值）
            padding_x: 文字左右内边距（None 使用默认值）
            close_size: 关闭按钮大小
            color: 自定义文字颜色（None 使用 type 派生颜色）
        """
        # closable setter 访问 self._close_icon，必须前置初始化
        self._close_icon = None

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._on_close = on_close
        self._close_rect: Tuple[float, float, float, float] = (0, 0, 0, 0)
        self._close_pressed = False
        self._close_hovered = False

        # property 参数走 setter（close_size 必须先于 closable：closable setter 依赖 _close_size）
        self.close_size = close_size
        self.text = text
        self.type = self.convert_enum(type, ComponentType)
        self.closable = closable
        self.light = light
        self.font_size = font_size
        self.padding_x = padding_x
        self.color = color

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)

    @property
    def light(self) -> bool:
        return self._light

    @light.setter
    def light(self, value: bool):
        self._light = value
        self.request_repaint()

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, val: Optional[Color]):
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
    def padding_x(self) -> Optional[int]:
        return self._padding_x

    @padding_x.setter
    def padding_x(self, value: Optional[int]):
        self._padding_x = value
        self.request_layout()

    @property
    def close_size(self) -> int:
        return self._close_size

    @close_size.setter
    def close_size(self, value: int):
        self._close_size = value
        self.request_layout()

    @property
    def effective_color(self) -> Color:
        if self._color is not None:
            return self._color
        colors = self._get_colors()
        return cast(Color, colors["text"])

    @property
    def effective_height(self) -> int:
        """最终生效的标签高度（固定使用 DEFAULT_HEIGHT）。"""
        return self.DEFAULT_HEIGHT

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return self.DEFAULT_FONT_SIZE

    @property
    def effective_padding_x(self) -> int:
        """最终生效的水平内边距（用户值优先于默认值）。"""
        if self._padding_x is not None:
            return int(self._padding_x)
        return self.DEFAULT_PADDING_X

    def _get_colors(self) -> dict:
        if self._light:
            return self._TYPE_LIGHT_COLOR_MAP.get(self._type, self._TYPE_LIGHT_COLOR_MAP[ComponentType.DEFAULT])
        return self._TYPE_COLOR_MAP.get(self._type, self._TYPE_COLOR_MAP[ComponentType.DEFAULT])

    def _handle_close(self):
        if self._on_close is not None:
            self._on_close()
        self.visible = False

    def _get_local_pos(self, event) -> Tuple[float, float]:
        if hasattr(event, "mouse") and event.mouse:
            return (event.local_x, event.local_y)
        return (-1, -1)

    def _is_in_close_area(self, local_x: float, local_y: float) -> bool:
        cx, cy, cw, ch = self._close_rect
        return cx <= local_x <= cx + cw and cy <= local_y <= cy + ch

    def _handle_mouse_down(self, event):
        if not self._closable:
            return
        local_x, local_y = self._get_local_pos(event)
        if self._is_in_close_area(local_x, local_y):
            self._close_pressed = True
            self.request_repaint()

    def _handle_mouse_up(self, event):
        if not self._closable or not self._close_pressed:
            return
        self._close_pressed = False
        local_x, local_y = self._get_local_pos(event)
        if self._is_in_close_area(local_x, local_y):
            self._handle_close()
        self.request_repaint()

    def _handle_mouse_move(self, event):
        if not self._closable:
            return
        local_x, local_y = self._get_local_pos(event)
        was_hovered = self._close_hovered
        self._close_hovered = self._is_in_close_area(local_x, local_y)
        if was_hovered != self._close_hovered:
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        font_size = self.effective_font_size
        padding_x = self.effective_padding_x
        text_width = estimate_text_width(self._text, font_size)
        w = text_width + padding_x * 2
        if self._closable:
            w += self._close_size + 4
        return (w, self.effective_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self._closable:
            close_s = self._close_size
            close_x = self.width - self.effective_padding_x - close_s
            close_y = (self.height - close_s) // 2
            self._close_rect = (close_x, close_y, close_s, close_s)
            if self._close_icon:
                self._close_icon.layout(BoxConstraints.loose(close_s, close_s))
                self._close_icon.set_bounds_internal(close_x, close_y, close_s, close_s)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        colors = self._get_colors()
        bg_color = colors["bg"]
        border_color = colors["border"]
        text_color = self.effective_color  # 用户 color 优先于 type 派生 text 色

        font_size = self.effective_font_size
        padding_x = self.effective_padding_x

        tag_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(
            tag_rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=1,
            radius=0,
        )

        font = Font(size=font_size, weight=400)
        text_str = str(self._text)
        text_width, text_height = (
            context.measure_text(text_str, font)
            if hasattr(context, "measure_text")
            else (font_size * len(text_str), font_size)
        )

        close_space = self._close_size + 4 if self._closable else 0
        available_width = self.width - padding_x * 2 - close_space
        text_x = padding_x + (available_width - text_width) // 2
        text_y = (self.height - text_height) // 2
        text_rect = Rect(text_x, text_y, text_width, text_height)
        context.draw_text(text_str, text_rect, font, text_color)

        if self._closable:
            if self._close_icon:
                if self._close_hovered:
                    close_alpha = 0.75
                else:
                    close_alpha = 0.55
                # ✅ 直接基于 Color 通道构造悬停态颜色，避免 hex 中转
                r = int(text_color.r + (255 - text_color.r) * (1 - close_alpha))
                g = int(text_color.g + (255 - text_color.g) * (1 - close_alpha))
                b = int(text_color.b + (255 - text_color.b) * (1 - close_alpha))
                self._close_icon.color = Color(r, g, b)
                self._close_icon.paint(context)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
