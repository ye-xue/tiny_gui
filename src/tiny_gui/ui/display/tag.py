"""
Tag 标签组件
用于标记和分类，支持关闭、自定义颜色
"""

from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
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
        if value and not self._close_btn:
            self._build_close_button()
        elif self._close_btn:
            self._close_btn.visible = value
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
        self._on_close = on_close
        self._light = light
        self._close_btn = None

        super().__init__(**kwargs)

        self.init_props(text=text, type=type, size=size, closable=closable)

        self._build_close_button()

    @property
    def light(self) -> bool:
        return self._light

    @light.setter
    def light(self, value: bool):
        self._light = value
        self.request_repaint()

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

    def _build_close_button(self):
        if self._closable:
            from .button import Button
            close_btn = Button(
                text="×",
                only_text=True,
                height=self.close_size,
                font_size=self.close_size,
                padding_x=0,
                on_click=self._handle_close,
            )
            self.add_child(close_btn)
            self._close_btn = close_btn

    def _handle_close(self):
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

        if self._close_btn:
            close_w, close_h = self._close_btn.get_preferred_size()
            close_x = self.width - self.padding_x - close_w
            close_y = (self.height - close_h) // 2
            self._close_btn.set_bounds_internal(close_x, close_y, close_w, close_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        colors = self._get_colors()
        bg_hex = colors['bg']
        border_hex = colors['border']
        text_hex = colors['text']

        bg_rgb = DesignTokens.colors.to_rgb(bg_hex) if not bg_hex.startswith('#') else DesignTokens.hex_to_rgb(bg_hex)
        border_rgb = DesignTokens.colors.to_rgb(border_hex) if not border_hex.startswith('#') else DesignTokens.hex_to_rgb(border_hex)
        text_rgb = DesignTokens.colors.to_rgb(text_hex) if not text_hex.startswith('#') else DesignTokens.hex_to_rgb(text_hex)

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
            self._close_btn.render(context)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
