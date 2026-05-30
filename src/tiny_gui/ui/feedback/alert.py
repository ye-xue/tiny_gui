"""
Alert 警告横幅组件
用于页面中展示重要的提示信息
"""

from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens
from ..enums import ComponentType, ComponentSize


class Alert(Component):
    """
    警告横幅组件

    特性：
    - 支持四种类型（success/warning/danger/default）
    - 支持标题和描述
    - 支持关闭按钮
    - 支持居中显示

    用法：
        Alert(title="成功", message="操作已完成", type=ComponentType.SUCCESS)
        Alert(title="警告", message="请注意风险", type=ComponentType.WARNING, closable=True)
    """

    _TYPE_COLOR_MAP = {
        ComponentType.SUCCESS: {
            'bg': '#f0f9eb',
            'border': '#e1f3d8',
            'title': DesignTokens.colors.success,
            'icon': '✓',
        },
        ComponentType.WARNING: {
            'bg': '#fdf6ec',
            'border': '#faecd8',
            'title': DesignTokens.colors.warning,
            'icon': '!',
        },
        ComponentType.DANGER: {
            'bg': '#fef0f0',
            'border': '#fde2e2',
            'title': DesignTokens.colors.danger,
            'icon': '✕',
        },
        ComponentType.INFO: {
            'bg': '#f4f4f5',
            'border': '#e9e9eb',
            'title': DesignTokens.colors.info,
            'icon': 'i',
        },
        ComponentType.DEFAULT: {
            'bg': '#f4f4f5',
            'border': '#e9e9eb',
            'title': DesignTokens.colors.info,
            'icon': 'i',
        },
    }

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value
        self.request_layout()

    @property
    def message(self) -> str:
        return self._message

    @message.setter
    def message(self, value: str):
        self._message = value
        self.request_layout()

    @property
    def type(self) -> ComponentType:
        return self._type

    @type.setter
    def type(self, value):
        self._type = self.convert_enum(value, ComponentType)
        self.request_repaint()

    @property
    def alert_type(self) -> ComponentType:
        return self._type

    @alert_type.setter
    def alert_type(self, value):
        self.type = value

    @property
    def closable(self) -> bool:
        return self._closable

    @closable.setter
    def closable(self, value: bool):
        self._closable = value
        if value and not self._close_btn:
            self._build_close_button()
            self.request_layout()
        elif self._close_btn:
            self._close_btn.visible = value
            self.request_layout()
        self.request_repaint()

    @property
    def show_icon(self) -> bool:
        return self._show_icon

    @show_icon.setter
    def show_icon(self, value: bool):
        self._show_icon = value
        self.request_repaint()

    def __init__(
        self,
        title: str = "",
        message: str = "",
        type: Union[ComponentType, str] = ComponentType.DEFAULT,
        closable: bool = False,
        show_icon: bool = True,
        center: bool = False,
        on_close: Callable = None,
        color: str = None,
        **kwargs
    ):
        self._center = center
        self._on_close = on_close
        self._close_btn = None
        self._color = color

        super().__init__(**kwargs)

        self.title = title
        self.message = message
        self.type = type
        self.closable = closable
        self.show_icon = show_icon

        self._build_close_button()

    def _get_colors(self) -> dict:
        colors = self._TYPE_COLOR_MAP.get(self._type, self._TYPE_COLOR_MAP[ComponentType.DEFAULT])
        if self._color is not None:
            colors = dict(colors)
            colors['title'] = self._color
        return colors

    @property
    def effective_color(self) -> str:
        if self._color is not None:
            return self._color
        colors = self._TYPE_COLOR_MAP.get(self._type, self._TYPE_COLOR_MAP[ComponentType.DEFAULT])
        return colors['title']

    def _build_close_button(self):
        if self._closable:
            from ..display.button import Button
            close_btn = Button(
                text="×",
                only_text=True,
                size=ComponentSize.SMALL,
                font_size=14,
                padding_x=2,
                on_click=self._handle_close,
            )
            self.add_child(close_btn)
            self._close_btn = close_btn

    def _handle_close(self):
        self.visible = False
        if self._on_close:
            self._on_close()

    def _get_alert_height(self) -> float:
        h = 12
        if self._title:
            h += DesignTokens.typography.FONT_SIZE_BASE + 4
        if self._message:
            h += DesignTokens.typography.FONT_SIZE_SM + 4
        h += 12
        return max(h, 36)

    def get_preferred_size(self) -> Tuple[float, float]:
        return (400, self._get_alert_height())

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self._close_btn:
            close_constraints = BoxConstraints.loose(20, 20)
            close_w, close_h = self._close_btn.layout(close_constraints)
            close_x = self.width - close_w - 8
            close_y = (self.height - close_h) // 2
            self._close_btn.set_bounds_internal(close_x, close_y, close_w, close_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        colors = self._get_colors()

        bg_rgb = DesignTokens.hex_to_rgb(colors['bg'])
        border_rgb = DesignTokens.hex_to_rgb(colors['border'])
        title_hex = colors['title']
        title_rgb = DesignTokens.colors.to_rgb(title_hex)

        alert_rect = Rect(self.x, self.y, self.width, self.height)
        context.draw_rectangle(
            alert_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        content_x = self.x + 12
        if self._show_icon:
            icon_font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=700)
            icon_color = Color.from_tuple(title_rgb)
            icon_rect = Rect(content_x, self.y + (self.height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
                             16, DesignTokens.typography.FONT_SIZE_BASE)
            context.draw_text(colors['icon'], icon_rect, icon_font, icon_color)
            content_x += 24

        y_cursor = self.y + 10

        if self._title:
            font_title = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=700)
            title_rect = Rect(content_x, y_cursor, self.width - content_x + self.x - 40, DesignTokens.typography.FONT_SIZE_BASE)
            context.draw_text(self._title, title_rect, font_title, Color.from_tuple(title_rgb))
            y_cursor += DesignTokens.typography.FONT_SIZE_BASE + 4

        if self._message:
            font_msg = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
            msg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
            msg_rect = Rect(content_x, y_cursor, self.width - content_x + self.x - 24, DesignTokens.typography.FONT_SIZE_SM)
            context.draw_text(self._message, msg_rect, font_msg, Color.from_tuple(msg_rgb))

        if self._closable:
            orig_x, orig_y = self._close_btn.x, self._close_btn.y
            self._close_btn.x = self.x + orig_x
            self._close_btn.y = self.y + orig_y
            self._close_btn.render(context)
            self._close_btn.x, self._close_btn.y = orig_x, orig_y

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
