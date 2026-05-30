"""
Tag 标签组件
用于标记和分类，支持关闭、自定义颜色
"""

from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ..enums import ComponentType, ComponentSize


class Tag(Component):
    """
    标签组件

    特性：
    - 支持多种类型（default/primary/success/warning/danger/info）
    - 支持关闭按钮
    - 支持自定义颜色
    - 支持三种尺寸
    - 默认样式类似朴素按钮（文字主题色，浅色背景，有边框）

    用法：
        Tag(text="标签")
        Tag(text="成功", type=ComponentType.SUCCESS)
        Tag(text="可关闭", closable=True, on_close=lambda: print("closed"))
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'height': 22,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
            'padding_x': 6,
            'close_size': 12,
        },
        ComponentSize.DEFAULT: {
            'height': 28,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
            'padding_x': 8,
            'close_size': 14,
        },
        ComponentSize.LARGE: {
            'height': 34,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
            'padding_x': 10,
            'close_size': 16,
        }
    }

    _TYPE_COLOR_MAP = {
        ComponentType.DEFAULT: {
            'bg': DesignTokens.colors.bg_white,
            'border': DesignTokens.colors.border_base,
            'text': DesignTokens.colors.text_regular,
        },
        ComponentType.PRIMARY: {
            'bg': '#ecf5ff',
            'border': DesignTokens.colors.primary,
            'text': DesignTokens.colors.primary,
        },
        ComponentType.SUCCESS: {
            'bg': '#f0f9eb',
            'border': DesignTokens.colors.success,
            'text': DesignTokens.colors.success,
        },
        ComponentType.WARNING: {
            'bg': '#fdf6ec',
            'border': DesignTokens.colors.warning,
            'text': DesignTokens.colors.warning,
        },
        ComponentType.DANGER: {
            'bg': '#fef0f0',
            'border': DesignTokens.colors.danger,
            'text': DesignTokens.colors.danger,
        },
        ComponentType.INFO: {
            'bg': '#f4f4f5',
            'border': DesignTokens.colors.info,
            'text': DesignTokens.colors.info,
        },
    }

    _TYPE_LIGHT_COLOR_MAP = {
        ComponentType.DEFAULT: {
            'bg': DesignTokens.colors.bg_white,
            'border': DesignTokens.colors.border_base,
            'text': DesignTokens.colors.text_regular,
        },
        ComponentType.PRIMARY: {
            'bg': '#ecf5ff',
            'border': DesignTokens.colors.primary,
            'text': DesignTokens.colors.primary,
        },
        ComponentType.SUCCESS: {
            'bg': '#f0f9eb',
            'border': DesignTokens.colors.success,
            'text': DesignTokens.colors.success,
        },
        ComponentType.WARNING: {
            'bg': '#fdf6ec',
            'border': DesignTokens.colors.warning,
            'text': DesignTokens.colors.warning,
        },
        ComponentType.DANGER: {
            'bg': '#fef0f0',
            'border': DesignTokens.colors.danger,
            'text': DesignTokens.colors.danger,
        },
        ComponentType.INFO: {
            'bg': '#f4f4f5',
            'border': DesignTokens.colors.info,
            'text': DesignTokens.colors.info,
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
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value):
        self._size = self.convert_enum(value, ComponentSize)
        self.request_layout()

    @property
    def closable(self) -> bool:
        return self._closable

    @closable.setter
    def closable(self, value: bool):
        self._closable = value
        self.request_layout()

    def __init__(
        self,
        text: str = "",
        type: Union[ComponentType, str] = ComponentType.DEFAULT,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        closable: bool = False,
        on_close: Callable = None,
        light: bool = False,
        height: int = None,
        font_size: int = None,
        padding_x: int = None,
        close_size: int = None,
        color: str = None,
        **kwargs
    ):
        self._on_close = on_close
        self._light = light
        self._close_rect = (0, 0, 0, 0)
        self._close_pressed = False
        self._close_hovered = False
        self._height = height
        self._font_size = font_size
        self._padding_x = padding_x
        self._close_size = close_size
        self._color = color

        super().__init__(**kwargs)

        self.text = text
        self.type = type
        self.size = size
        self.closable = closable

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
    def color(self) -> Optional[str]:
        return self._color

    @color.setter
    def color(self, val: Optional[str]):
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
    def effective_height(self) -> int:
        if self._height is not None:
            return self._height
        return self._SIZE_CONFIG[self._size]['height']

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    @property
    def effective_padding_x(self) -> int:
        if self._padding_x is not None:
            return self._padding_x
        return self._SIZE_CONFIG[self._size]['padding_x']

    @property
    def effective_close_size(self) -> int:
        if self._close_size is not None:
            return self._close_size
        return self._SIZE_CONFIG[self._size]['close_size']

    @property
    def effective_color(self) -> str:
        if self._color is not None:
            return self._color
        colors = self._get_colors()
        return colors['text']

    def _get_colors(self) -> dict:
        if self._light:
            return self._TYPE_LIGHT_COLOR_MAP.get(self._type, self._TYPE_LIGHT_COLOR_MAP[ComponentType.DEFAULT])
        return self._TYPE_COLOR_MAP.get(self._type, self._TYPE_COLOR_MAP[ComponentType.DEFAULT])

    def _handle_close(self):
        if self._on_close:
            self._on_close()
        self.visible = False

    def _get_local_pos(self, event) -> Tuple[float, float]:
        if hasattr(event, 'mouse') and event.mouse:
            abs_x, abs_y = self.get_absolute_position()
            return (event.mouse.x - abs_x, event.mouse.y - abs_y)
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
        char_count = len(self._text)
        chinese_chars = sum(1 for c in self._text if '\u4e00' <= c <= '\u9fff')
        other_chars = char_count - chinese_chars
        text_width = chinese_chars * self.effective_font_size + other_chars * (self.effective_font_size * 0.6)
        w = text_width + self.effective_padding_x * 2
        if self._closable:
            w += self.effective_close_size + 4
        h = self.effective_height
        return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self._closable:
            close_s = self.effective_close_size
            close_x = self.width - self.effective_padding_x - close_s
            close_y = (self.height - close_s) // 2
            self._close_rect = (close_x, close_y, close_s, close_s)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        colors = self._get_colors()
        bg_hex = colors['bg']
        border_hex = colors['border']
        text_hex = colors['text']

        bg_rgb = DesignTokens.colors.to_rgb(bg_hex) if not bg_hex.startswith('#') else DesignTokens.hex_to_rgb(bg_hex)
        border_rgb = DesignTokens.colors.to_rgb(border_hex) if not border_hex.startswith('#') else DesignTokens.hex_to_rgb(border_hex)
        text_rgb = DesignTokens.colors.to_rgb(text_hex) if not text_hex.startswith('#') else DesignTokens.hex_to_rgb(text_hex)

        tag_rect = Rect(self._absolute_x, self._absolute_y, self.width, self.height)
        context.draw_rectangle(
            tag_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=0,
        )

        font = Font(size=self.effective_font_size, weight=400)
        text_str = str(self._text)
        text_width, text_height = context.measure_text(text_str, font) if hasattr(
            context, 'measure_text') else (self.effective_font_size * len(text_str), self.effective_font_size)

        close_space = self.effective_close_size + 4 if self._closable else 0
        available_width = self.width - self.effective_padding_x * 2 - close_space
        text_x = self._absolute_x + self.effective_padding_x + (available_width - text_width) // 2
        text_y = self._absolute_y + (self.height - text_height) // 2
        text_rect = Rect(text_x, text_y, text_width, text_height)
        context.draw_text(text_str, text_rect, font, Color.from_tuple(text_rgb))

        if self._closable:
            cx, cy, cw, ch = self._close_rect
            close_font = Font(size=self.effective_close_size, weight=400)
            close_width, close_height = context.measure_text("×", close_font) if hasattr(
                context, 'measure_text') else (self.effective_close_size, self.effective_close_size)
            close_text_x = self._absolute_x + cx + (cw - close_width) // 2
            close_text_y = self._absolute_y + cy + (ch - close_height) // 2
            close_text_rect = Rect(close_text_x, close_text_y, close_width, close_height)
            if self._close_hovered:
                close_alpha = 0.75
            else:
                close_alpha = 0.55
            r = int(text_rgb[0] + (255 - text_rgb[0]) * (1 - close_alpha))
            g = int(text_rgb[1] + (255 - text_rgb[1]) * (1 - close_alpha))
            b = int(text_rgb[2] + (255 - text_rgb[2]) * (1 - close_alpha))
            close_color = (r, g, b)
            context.draw_text("×", close_text_rect, close_font, Color.from_tuple(close_color))

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
