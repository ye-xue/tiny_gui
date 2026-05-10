"""
Popover 气泡卡片组件
鼠标点击/悬停时弹出气泡式卡片
"""

import time
from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import PopoverPosition, TriggerMode


class Popover(Component):
    """
    气泡卡片组件

    特性：
    - 支持点击或悬停触发
    - 支持四个方向弹出
    - 支持标题和内容
    - 支持自定义宽度
    - 点击外部关闭

    用法：
        Popover(
            title="提示",
            content="这是一段说明文字",
            child=Button(text="点击查看")
        )
    """

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value
        self.request_repaint()

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str):
        self._content = value
        self.request_repaint()

    @property
    def position(self) -> PopoverPosition:
        return self._position

    @position.setter
    def position(self, value):
        self._position = self.convert_enum(value, PopoverPosition)

    @property
    def trigger(self) -> TriggerMode:
        return self._trigger

    @trigger.setter
    def trigger(self, value):
        self._trigger = self.convert_enum(value, TriggerMode)

    @property
    def popover_visible(self) -> bool:
        return self._popover_visible

    @popover_visible.setter
    def popover_visible(self, value: bool):
        if self._popover_visible != value:
            self._popover_visible = value
            self.request_repaint()

    def __init__(
        self,
        title: str = "",
        content: str = "",
        child: Component = None,
        position: Union[PopoverPosition, str] = PopoverPosition.BOTTOM,
        trigger: Union[TriggerMode, str] = TriggerMode.CLICK,
        width: float = 200,
        on_show: Callable = None,
        on_hide: Callable = None,
        **kwargs
    ):
        self._popover_visible = False
        self._hovered = False
        self._hover_start_time = 0

        super().__init__(**kwargs)

        self._title = title
        self._content = content
        self._child = child
        self._position = self.convert_enum(position, PopoverPosition)
        self._trigger = self.convert_enum(trigger, TriggerMode)
        self._popover_width = width
        self._on_show = on_show
        self._on_hide = on_hide

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _handle_mouse_enter(self, event):
        self._hovered = True
        if self._trigger == TriggerMode.HOVER:
            self._hover_start_time = time.time()
            self._show_popover()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        if self._trigger == TriggerMode.HOVER:
            self._hide_popover()

    def _handle_mouse_down(self, event):
        if self._trigger == TriggerMode.CLICK:
            if self._popover_visible:
                self._hide_popover()
            else:
                self._show_popover()

    def _show_popover(self):
        if not self._popover_visible:
            self._popover_visible = True
            if self._on_show:
                self._on_show()
            self.request_repaint()

    def _hide_popover(self):
        if self._popover_visible:
            self._popover_visible = False
            if self._on_hide:
                self._on_hide()
            self.request_repaint()

    def _get_popover_size(self) -> Tuple[float, float]:
        content_font = DesignTokens.typography.FONT_SIZE_BASE
        title_font = DesignTokens.typography.FONT_SIZE_MD
        padding = 12

        title_h = title_font + 8 if self._title else 0
        char_count = len(self._content)
        chinese_chars = sum(1 for c in self._content if '\u4e00' <= c <= '\u9fff')
        other_chars = char_count - chinese_chars
        content_w = chinese_chars * content_font + other_chars * (content_font * 0.6)
        lines = max(1, int(content_w / (self._popover_width - padding * 2)) + 1)
        content_h = lines * (content_font + 4)

        total_h = title_h + content_h + padding * 2
        if self._title:
            total_h += 4
        return (self._popover_width, total_h)

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            child_constraints = BoxConstraints(
                min_width=constraints.min_width,
                max_width=constraints.max_width,
                min_height=constraints.min_height,
                max_height=constraints.max_height,
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
            self.width = child_w
            self.height = child_h
        else:
            self.width = 0
            self.height = 0
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._child and self._child.visible:
            orig_x, orig_y = self._child.x, self._child.y
            self._child.x = self.x + orig_x
            self._child.y = self.y + orig_y
            self._child.render(context)
            self._child.x, self._child.y = orig_x, orig_y

        if self._popover_visible and self._content:
            self._render_popover(context)

    def _render_popover(self, context: IGraphicsContext):
        pw, ph = self._get_popover_size()
        gap = 8

        if self._position == PopoverPosition.TOP:
            px = self.x + (self.width - pw) / 2
            py = self.y - ph - gap
        elif self._position == PopoverPosition.BOTTOM:
            px = self.x + (self.width - pw) / 2
            py = self.y + self.height + gap
        elif self._position == PopoverPosition.LEFT:
            px = self.x - pw - gap
            py = self.y + (self.height - ph) / 2
        else:
            px = self.x + self.width + gap
            py = self.y + (self.height - ph) / 2

        shadow_color = Color.from_rgba(0, 0, 0, 15)
        shadow_rect = Rect(px + 2, py + 2, pw, ph)
        context.draw_rectangle(
            shadow_rect,
            fill_color=shadow_color,
            border_color=None,
            radius=DesignTokens.border_radius.RADIUS_MD,
        )

        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        popover_rect = Rect(px, py, pw, ph)
        context.draw_rectangle(
            popover_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_MD,
        )

        padding = 12
        y_cursor = py + padding

        if self._title:
            title_font = Font(size=DesignTokens.typography.FONT_SIZE_MD, weight=700)
            title_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
            title_color = Color.from_tuple(title_rgb)
            title_rect = Rect(px + padding, y_cursor, pw - padding * 2, DesignTokens.typography.FONT_SIZE_MD)
            context.draw_text(self._title, title_rect, title_font, title_color)
            y_cursor += DesignTokens.typography.FONT_SIZE_MD + 8

            divider_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            context.draw_line(px + padding, y_cursor - 4, px + pw - padding, y_cursor - 4,
                              Color.from_tuple(divider_rgb), 1)

        content_font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)
        content_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        content_color = Color.from_tuple(content_rgb)
        content_rect = Rect(px + padding, y_cursor, pw - padding * 2, ph - (y_cursor - py) - padding)
        context.draw_text(self._content, content_rect, content_font, content_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
