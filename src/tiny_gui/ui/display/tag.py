"""
Tag 标签组件
用于标记和分类，支持关闭、自定义颜色
"""

from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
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
    - 支持圆角和边框样式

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
            'bg': DesignTokens.colors.bg_page,
            'border': DesignTokens.colors.border_lighter,
            'text': DesignTokens.colors.text_regular,
        },
        ComponentType.PRIMARY: {
            'bg': DesignTokens.colors.primary,
            'border': DesignTokens.colors.primary,
            'text': '#ffffff',
        },
        ComponentType.SUCCESS: {
            'bg': DesignTokens.colors.success,
            'border': DesignTokens.colors.success,
            'text': '#ffffff',
        },
        ComponentType.WARNING: {
            'bg': DesignTokens.colors.warning,
            'border': DesignTokens.colors.warning,
            'text': '#ffffff',
        },
        ComponentType.DANGER: {
            'bg': DesignTokens.colors.danger,
            'border': DesignTokens.colors.danger,
            'text': '#ffffff',
        },
        ComponentType.INFO: {
            'bg': DesignTokens.colors.info,
            'border': DesignTokens.colors.info,
            'text': '#ffffff',
        },
    }

    _TYPE_LIGHT_COLOR_MAP = {
        ComponentType.DEFAULT: {
            'bg': DesignTokens.colors.bg_page,
            'border': DesignTokens.colors.border_lighter,
            'text': DesignTokens.colors.text_regular,
        },
        ComponentType.PRIMARY: {
            'bg': '#ecf5ff',
            'border': '#d9ecff',
            'text': DesignTokens.colors.primary,
        },
        ComponentType.SUCCESS: {
            'bg': '#f0f9eb',
            'border': '#e1f3d8',
            'text': DesignTokens.colors.success,
        },
        ComponentType.WARNING: {
            'bg': '#fdf6ec',
            'border': '#faecd8',
            'text': DesignTokens.colors.warning,
        },
        ComponentType.DANGER: {
            'bg': '#fef0f0',
            'border': '#fde2e2',
            'text': DesignTokens.colors.danger,
        },
        ComponentType.INFO: {
            'bg': '#f4f4f5',
            'border': '#e9e9eb',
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
        **kwargs
    ):
        self._hovered_close = False

        super().__init__(**kwargs)

        self._text = text
        self._type = self.convert_enum(type, ComponentType)
        self._size = self.convert_enum(size, ComponentSize)
        self._closable = closable
        self._on_close = on_close
        self._light = light

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    @property
    def tag_height(self) -> int:
        return self._SIZE_CONFIG[self._size]['height']

    @property
    def font_size(self) -> int:
        return self._SIZE_CONFIG[self._size]['font_size']

    @property
    def padding_x(self) -> int:
        return self._SIZE_CONFIG[self._size]['padding_x']

    @property
    def close_size(self) -> int:
        return self._SIZE_CONFIG[self._size]['close_size']

    def _get_colors(self) -> dict:
        if self._light:
            return self._TYPE_LIGHT_COLOR_MAP.get(self._type, self._TYPE_LIGHT_COLOR_MAP[ComponentType.DEFAULT])
        return self._TYPE_COLOR_MAP.get(self._type, self._TYPE_COLOR_MAP[ComponentType.DEFAULT])

    def _handle_mouse_move(self, event):
        if not self._closable or not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        close_x = self.width - self.padding_x - self.close_size
        if close_x <= local_x <= self.width - self.padding_x:
            if not self._hovered_close:
                self._hovered_close = True
                self.set_cursor(CursorType.HAND)
                self.request_repaint()
        else:
            if self._hovered_close:
                self._hovered_close = False
                self.set_cursor(CursorType.ARROW)
                self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_close:
            self._hovered_close = False
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not self._closable or not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        close_x = self.width - self.padding_x - self.close_size
        if close_x <= local_x <= self.width - self.padding_x:
            if self._on_close:
                self._on_close()
            self.visible = False

    def get_preferred_size(self) -> Tuple[float, float]:
        char_count = len(self._text)
        chinese_chars = sum(1 for c in self._text if '\u4e00' <= c <= '\u9fff')
        other_chars = char_count - chinese_chars
        text_width = chinese_chars * self.font_size + other_chars * (self.font_size * 0.6)
        w = text_width + self.padding_x * 2
        if self._closable:
            w += self.close_size + 4
        h = self.tag_height
        return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        colors = self._get_colors()
        bg_hex = colors['bg']
        border_hex = colors['border']
        text_hex = colors['text']

        bg_rgb = DesignTokens.colors.to_rgb(bg_hex) if not bg_hex.startswith('#') else self._hex_to_rgb(bg_hex)
        border_rgb = DesignTokens.colors.to_rgb(border_hex) if not border_hex.startswith('#') else self._hex_to_rgb(border_hex)
        text_rgb = DesignTokens.colors.to_rgb(text_hex) if not text_hex.startswith('#') else self._hex_to_rgb(text_hex)

        tag_rect = Rect(self.x, self.y, self.width, self.height)
        context.draw_rectangle(
            tag_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        font = Font(size=self.font_size, weight=400)
        text_rect = Rect(self.x + self.padding_x, self.y + (self.height - self.font_size) / 2,
                         self.width - self.padding_x * 2, self.font_size)
        context.draw_text(self._text, text_rect, font, Color.from_tuple(text_rgb))

        if self._closable:
            close_x = self.x + self.width - self.padding_x - self.close_size
            close_y = self.y + (self.height - self.close_size) / 2
            cx = close_x + self.close_size / 2
            cy = close_y + self.close_size / 2
            s = self.close_size * 0.3

            close_color = Color.from_tuple(text_rgb)
            if self._hovered_close:
                close_color = Color.from_tuple((min(255, text_rgb[0] + 40), min(255, text_rgb[1] + 40), min(255, text_rgb[2] + 40)))

            context.draw_line(cx - s, cy - s, cx + s, cy + s, close_color, 1.5)
            context.draw_line(cx + s, cy - s, cx - s, cy + s, close_color, 1.5)

    @staticmethod
    def _hex_to_rgb(hex_color: str) -> tuple:
        hex_color = hex_color.lstrip('#')
        return (int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16))

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
