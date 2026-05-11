"""
Alert 警告横幅组件
用于页面中展示重要的提示信息
"""

from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentType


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
        **kwargs
    ):
        self._hovered_close = False
        self._center = center
        self._on_close = on_close

        super().__init__(**kwargs)

        self.init_props(title=title, message=message, type=type, closable=closable, show_icon=show_icon)

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _get_colors(self) -> dict:
        return self._TYPE_COLOR_MAP.get(self._type, self._TYPE_COLOR_MAP[ComponentType.DEFAULT])

    def _handle_mouse_move(self, event):
        if not self._closable or not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y
        close_x = self.x + self.width - 28
        close_y = self.y + 8
        is_hover = close_x <= local_x <= close_x + 20 and close_y <= local_y <= close_y + 20
        if is_hover != self._hovered_close:
            self._hovered_close = is_hover
            self.set_cursor(CursorType.HAND if is_hover else CursorType.ARROW)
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
        local_y = event.mouse.y - abs_y
        close_x = self.x + self.width - 28
        close_y = self.y + 8
        if close_x <= local_x <= close_x + 20 and close_y <= local_y <= close_y + 20:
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
            close_x = self.x + self.width - 24
            close_y = self.y + 10
            close_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary))
            if self._hovered_close:
                close_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary))
            s = 4
            context.draw_line(close_x - s, close_y - s, close_x + s, close_y + s, close_color, 1.5)
            context.draw_line(close_x + s, close_y - s, close_x - s, close_y + s, close_color, 1.5)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
