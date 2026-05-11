"""
Transfer 穿梭框组件
双栏穿梭选择框
"""

from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens


class TransferItem:
    """穿梭框数据项"""

    def __init__(self, key: str, label: str, disabled: bool = False):
        self.key = key
        self.label = label
        self.disabled = disabled


class Transfer(Component):
    """
    穿梭框组件

    特性：
    - 支持左右双栏
    - 支持搜索过滤
    - 支持全选/反选
    - 支持禁用项
    - 支持自定义标题

    用法：
        Transfer(
            data=[
                TransferItem("1", "选项1"),
                TransferItem("2", "选项2"),
                TransferItem("3", "选项3"),
            ],
            value=["2"],
            on_change=lambda v: print(v)
        )
    """

    @property
    def value(self) -> List[str]:
        return self._value[:]

    @value.setter
    def value(self, val: List[str]):
        self._value = val or []
        self.request_repaint()

    @property
    def data(self) -> List[TransferItem]:
        return self._data

    @data.setter
    def data(self, val: List[TransferItem]):
        self._data = val or []
        self.request_layout()

    def __init__(
        self,
        data: List[TransferItem] = None,
        value: List[str] = None,
        titles: Tuple[str, str] = ("列表1", "列表2"),
        on_change: Callable[[List[str]], None] = None,
        **kwargs
    ):
        self._left_checked = set()
        self._right_checked = set()
        self._hovered_item = None
        self._titles = titles
        self._on_change = on_change

        super().__init__(**kwargs)

        self.init_props(data=data, value=value)

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _get_left_items(self) -> List[TransferItem]:
        return [item for item in self._data if item.key not in self._value]

    def _get_right_items(self) -> List[TransferItem]:
        return [item for item in self._data if item.key in self._value]

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        panel_w = (self.width - 44) / 2
        header_h = 36
        item_h = 28

        found = None
        if local_y > header_h:
            if local_x < panel_w:
                items = self._get_left_items()
                idx = int((local_y - header_h) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    found = ('left', idx)
            elif local_x > panel_w + 44:
                items = self._get_right_items()
                idx = int((local_y - header_h) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    found = ('right', idx)

        if found != self._hovered_item:
            self._hovered_item = found
            self.set_cursor(CursorType.HAND if found else CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_item:
            self._hovered_item = None
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        panel_w = (self.width - 44) / 2
        header_h = 36
        item_h = 28

        btn_y = self.height / 2 - 20
        if abs(panel_w + 22 - local_x) < 20:
            if abs(btn_y - local_y) < 16:
                self._move_to_right()
                return
            if abs(btn_y + 40 - local_y) < 16:
                self._move_to_left()
                return

        if local_y > header_h:
            if local_x < panel_w:
                items = self._get_left_items()
                idx = int((local_y - header_h) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    key = items[idx].key
                    if key in self._left_checked:
                        self._left_checked.discard(key)
                    else:
                        self._left_checked.add(key)
                    self.request_repaint()
            elif local_x > panel_w + 44:
                items = self._get_right_items()
                idx = int((local_y - header_h) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    key = items[idx].key
                    if key in self._right_checked:
                        self._right_checked.discard(key)
                    else:
                        self._right_checked.add(key)
                    self.request_repaint()

    def _move_to_right(self):
        if self._left_checked:
            self._value.extend(self._left_checked)
            self._left_checked.clear()
            if self._on_change:
                self._on_change(self.value)
            self.request_repaint()

    def _move_to_left(self):
        if self._right_checked:
            self._value = [v for v in self._value if v not in self._right_checked]
            self._right_checked.clear()
            if self._on_change:
                self._on_change(self.value)
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (480, 280)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        panel_w = (self.width - 44) / 2
        self._render_panel(context, self.x, self._get_left_items(), self._titles[0], self._left_checked)
        self._render_panel(context, self.x + panel_w + 44, self._get_right_items(), self._titles[1], self._right_checked)
        self._render_buttons(context, panel_w)

    def _render_panel(self, context: IGraphicsContext, px: float, items: List[TransferItem], title: str, checked: set):
        header_h = 36
        item_h = 28

        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        header_bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)

        panel_rect = Rect(px, self.y, (self.width - 44) / 2, self.height)
        context.draw_rectangle(
            panel_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        header_rect = Rect(px, self.y, (self.width - 44) / 2, header_h)
        context.draw_rectangle(
            header_rect,
            fill_color=Color.from_tuple(header_bg_rgb),
            border_color=None,
            radius=0,
        )

        font_header = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=600)
        title_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        header_text = f"{title} ({len(checked)}/{len(items)})"
        title_rect = Rect(px + 12, self.y + 8, (self.width - 44) / 2 - 24, DesignTokens.typography.FONT_SIZE_SM)
        context.draw_text(header_text, title_rect, font_header, Color.from_tuple(title_rgb))

        font_item = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        disabled_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)

        for i, item in enumerate(items):
            item_y = self.y + header_h + i * item_h

            if item.key in checked:
                sel_rect = Rect(px, item_y, (self.width - 44) / 2, item_h)
                context.draw_rectangle(sel_rect, fill_color=Color.from_rgba(primary_rgb[0], primary_rgb[1], primary_rgb[2], 15))

            check_size = 14
            check_x = px + 10
            check_y = item_y + (item_h - check_size) / 2

            if item.key in checked:
                check_rect = Rect(check_x, check_y, check_size, check_size)
                context.draw_rectangle(check_rect, fill_color=Color.from_tuple(primary_rgb), radius=2)
                s = 3
                cx = check_x + check_size / 2
                cy = check_y + check_size / 2
                context.draw_line(cx - s, cy, cx - 1, cy + s, Color.from_rgb(255, 255, 255), 1.5)
                context.draw_line(cx - 1, cy + s, cx + s, cy - s, Color.from_rgb(255, 255, 255), 1.5)
            else:
                check_rect = Rect(check_x, check_y, check_size, check_size)
                context.draw_rectangle(
                    check_rect,
                    fill_color=None,
                    border_color=Color.from_tuple(border_rgb),
                    border_width=1,
                    radius=2,
                )

            item_color = Color.from_tuple(disabled_rgb if item.disabled else text_rgb)
            label_rect = Rect(px + 30, item_y + (item_h - DesignTokens.typography.FONT_SIZE_SM) / 2,
                              (self.width - 44) / 2 - 42, DesignTokens.typography.FONT_SIZE_SM)
            context.draw_text(item.label, label_rect, font_item, item_color)

    def _render_buttons(self, context: IGraphicsContext, panel_w: float):
        btn_x = self.x + panel_w + 8
        btn_w = 28
        btn_h = 28

        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        disabled_bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)

        has_left = len(self._left_checked) > 0
        has_right = len(self._right_checked) > 0

        for i, (active, label) in enumerate([(has_left, ">"), (has_right, "<")]):
            by = self.y + self.height / 2 - 32 + i * 36
            bx = btn_x + (44 - btn_w) / 2

            if active:
                bg_color = Color.from_tuple(primary_rgb)
                text_color = Color.from_rgb(255, 255, 255)
            else:
                bg_color = Color.from_tuple(disabled_bg_rgb)
                text_color = Color.from_tuple(border_rgb)

            btn_rect = Rect(bx, by, btn_w, btn_h)
            context.draw_rectangle(
                btn_rect,
                fill_color=bg_color,
                border_color=None,
                radius=4,
            )

            font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=700)
            text_rect = Rect(bx + (btn_w - 7) / 2, by + (btn_h - DesignTokens.typography.FONT_SIZE_SM) / 2,
                             7, DesignTokens.typography.FONT_SIZE_SM)
            context.draw_text(label, text_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
