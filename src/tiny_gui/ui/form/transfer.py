"""
Transfer 穿梭框组件
双栏穿梭选择框
"""

from dataclasses import dataclass
from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..display.icons import Right, Left


@dataclass
class TransferItem:
    """穿梭框数据项"""

    key: str
    label: str
    disabled: bool = False


class Transfer(Component):
    """
    穿梭框组件

    特性：
    - 支持左右双栏
    - 支持搜索过滤
    - 支持全选/反选
    - 支持禁用项
    - 支持自定义标题
    - 内容溢出时自动显示滚动条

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

    _HEADER_H = 36
    _ITEM_H = 28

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
        enabled: bool = True,
        **kwargs,
    ):
        """
        Args:
            data: 数据项列表
            value: 已选中的键列表
            titles: 左右面板标题
            on_change: 选中值变化回调，参数为当前选中键列表
            enabled: 是否启用
        """
        self._left_checked = set()
        self._right_checked = set()
        self._hovered_item = None
        self._titles = titles
        self._on_change = on_change

        self._scroll_offset_left = 0
        self._scroll_offset_right = 0
        self._scrollbar_dragging = None
        self._scrollbar_drag_start = 0

        super().__init__(**kwargs)

        self.enabled = enabled
        self.data = data
        self.value = value

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel)

    def _get_left_items(self) -> List[TransferItem]:
        return [item for item in self._data if item.key not in self._value]

    def _get_right_items(self) -> List[TransferItem]:
        return [item for item in self._data if item.key in self._value]

    def _panel_list_height(self) -> float:
        return self.height - self._HEADER_H

    def _get_left_content_height(self) -> float:
        return len(self._get_left_items()) * self._ITEM_H

    def _get_right_content_height(self) -> float:
        return len(self._get_right_items()) * self._ITEM_H

    def _get_left_max_scroll(self) -> float:
        return max(0, self._get_left_content_height() - self._panel_list_height())

    def _get_right_max_scroll(self) -> float:
        return max(0, self._get_right_content_height() - self._panel_list_height())

    def _clamp_scroll_left(self):
        max_scroll = self._get_left_max_scroll()
        if self._scroll_offset_left < 0:
            self._scroll_offset_left = 0
        elif self._scroll_offset_left > max_scroll:
            self._scroll_offset_left = max_scroll

    def _clamp_scroll_right(self):
        max_scroll = self._get_right_max_scroll()
        if self._scroll_offset_right < 0:
            self._scroll_offset_right = 0
        elif self._scroll_offset_right > max_scroll:
            self._scroll_offset_right = max_scroll

    def _handle_mouse_enter(self, event):
        if not self.enabled:
            self.set_cursor(CursorType.NO)

    def _handle_mouse_move(self, event):
        if not self.enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        panel_w = (self.width - 44) / 2
        header_h = self._HEADER_H
        item_h = self._ITEM_H

        if self._scrollbar_dragging:
            delta = local_y - self._scrollbar_drag_start
            panel_h = self._panel_list_height()
            if self._scrollbar_dragging == "left":
                track_h = max(panel_h - 4, 1)
                content_h = self._get_left_content_height()
                thumb_h = max(20, track_h * panel_h / max(content_h, 1))
                available = track_h - thumb_h
                if available > 0 and content_h > panel_h:
                    self._scroll_offset_left = max(
                        0, min(self._get_left_max_scroll(), (delta / available) * self._get_left_max_scroll())
                    )
            else:
                track_h = max(panel_h - 4, 1)
                content_h = self._get_right_content_height()
                thumb_h = max(20, track_h * panel_h / max(content_h, 1))
                available = track_h - thumb_h
                if available > 0 and content_h > panel_h:
                    self._scroll_offset_right = max(
                        0, min(self._get_right_max_scroll(), (delta / available) * self._get_right_max_scroll())
                    )
            self.request_repaint()
            return

        panel_list_h = self._panel_list_height()

        found = None
        if local_y > header_h and local_y < header_h + panel_list_h:
            if local_x < panel_w:
                items = self._get_left_items()
                idx = int((local_y - header_h + self._scroll_offset_left) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    found = ("left", idx)
            elif local_x > panel_w + 44:
                items = self._get_right_items()
                idx = int((local_y - header_h + self._scroll_offset_right) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    found = ("right", idx)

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
        if not self.enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        panel_w = (self.width - 44) / 2
        header_h = self._HEADER_H
        item_h = self._ITEM_H

        gap_center_x = panel_w + 22
        btn_w = 28
        btn_h = 28
        btn_cx = gap_center_x
        btn_left = btn_cx - btn_w / 2

        btn_y_top = self.height / 2 - 32
        btn_y_bot = btn_y_top + 36

        if abs(local_x - gap_center_x) < 20:
            if abs(btn_y_top + btn_h / 2 - local_y) < btn_h / 2 + 4:
                self._move_to_right()
                return
            if abs(btn_y_bot + btn_h / 2 - local_y) < btn_h / 2 + 4:
                self._move_to_left()
                return

        panel_list_h = self._panel_list_height()
        scrollbar_w = 6

        if local_y > header_h and local_y < header_h + panel_list_h:
            if local_x > panel_w - scrollbar_w - 1 and local_x < panel_w:
                self._start_scrollbar_drag("left", local_y)
                return
            if local_x > panel_w + 44 + panel_w - scrollbar_w - 1 and local_x < panel_w + 44 + panel_w:
                self._start_scrollbar_drag("right", local_y)
                return

            if local_x < panel_w - scrollbar_w:
                items = self._get_left_items()
                idx = int((local_y - header_h + self._scroll_offset_left) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    key = items[idx].key
                    if key in self._left_checked:
                        self._left_checked.discard(key)
                    else:
                        self._left_checked.add(key)
                    self.request_repaint()
            elif local_x > panel_w + 44 and local_x < panel_w + 44 + panel_w - scrollbar_w:
                items = self._get_right_items()
                idx = int((local_y - header_h + self._scroll_offset_right) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    key = items[idx].key
                    if key in self._right_checked:
                        self._right_checked.discard(key)
                    else:
                        self._right_checked.add(key)
                    self.request_repaint()

    def _start_scrollbar_drag(self, side, local_y):
        self._scrollbar_dragging = side
        self._scrollbar_drag_start = local_y

    def _handle_mouse_up(self, event):
        self._scrollbar_dragging = None

    def _handle_mouse_wheel(self, event):
        if not self.enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        panel_w = (self.width - 44) / 2
        header_h = self._HEADER_H

        if local_y < header_h:
            return

        delta = event.mouse.wheel_delta if hasattr(event.mouse, "wheel_delta") else 0
        scroll_step = self._ITEM_H

        if local_x < panel_w:
            self._scroll_offset_left -= delta * scroll_step
            self._clamp_scroll_left()
            event.stop_propagation()
        elif local_x > panel_w + 44:
            self._scroll_offset_right -= delta * scroll_step
            self._clamp_scroll_right()
            event.stop_propagation()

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
        self._clamp_scroll_left()
        self._clamp_scroll_right()
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        panel_w = (self.width - 44) / 2
        side = "left"
        self._render_panel(
            context, self.x, self._get_left_items(), self._titles[0], self._left_checked, self._scroll_offset_left, side
        )
        side = "right"
        self._render_panel(
            context,
            self.x + panel_w + 44,
            self._get_right_items(),
            self._titles[1],
            self._right_checked,
            self._scroll_offset_right,
            side,
        )
        self._render_buttons(context, panel_w)

    def _render_panel(
        self,
        context: IGraphicsContext,
        px: float,
        items: List[TransferItem],
        title: str,
        checked: set,
        scroll_offset: float,
        side: str,
    ):
        header_h = self._HEADER_H
        item_h = self._ITEM_H
        panel_w_size = (self.width - 44) / 2
        panel_list_h = self.height - header_h

        bg_rgb = Color.from_hex(
            DesignTokens.colors.bg_page if not self.enabled else DesignTokens.colors.bg_white
        ).to_rgb()
        border_rgb = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()
        header_bg_rgb = Color.from_hex(
            DesignTokens.colors.bg_page if not self.enabled else DesignTokens.colors.bg_page
        ).to_rgb()

        panel_rect = Rect(px, self.y, panel_w_size, self.height)
        context.draw_rectangle(
            panel_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        header_rect = Rect(px, self.y, panel_w_size, header_h)
        context.draw_rectangle(
            header_rect,
            fill_color=Color.from_tuple(header_bg_rgb),
            border_color=None,
            radius=0,
        )

        font_header = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=600)
        title_rgb = Color.from_hex(DesignTokens.colors.text_primary).to_rgb()
        header_text = f"{title} ({len(checked)}/{len(items)})"
        title_rect = Rect(px + 12, self.y + 8, panel_w_size - 24, DesignTokens.typography.FONT_SIZE_SM)
        context.draw_text(header_text, title_rect, font_header, Color.from_tuple(title_rgb))

        context.save_clip()
        list_clip_x = px + 1
        list_clip_y = self.y + header_h
        list_clip_w = panel_w_size - 2
        list_clip_h = panel_list_h
        context.clip_rect(list_clip_x, list_clip_y, list_clip_w, list_clip_h)

        first_visible = int(scroll_offset / item_h)
        last_visible = int((scroll_offset + panel_list_h) / item_h) + 1
        first_visible = max(0, first_visible)
        last_visible = min(len(items), last_visible)

        font_item = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
        primary_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
        text_rgb = Color.from_hex(DesignTokens.colors.text_regular).to_rgb()
        disabled_rgb = Color.from_hex(DesignTokens.colors.text_secondary).to_rgb()

        for i in range(first_visible, last_visible):
            item = items[i]
            item_y = self.y + header_h + i * item_h - scroll_offset

            if item.key in checked:
                sel_rect = Rect(px, item_y, panel_w_size, item_h)
                context.draw_rectangle(
                    sel_rect, fill_color=Color.from_rgba(primary_rgb[0], primary_rgb[1], primary_rgb[2], 15)
                )

            check_size = 14
            check_x = px + 10
            check_y = item_y + (item_h - check_size) / 2

            if item.key in checked:
                check_rect = Rect(check_x, check_y, check_size, check_size)
                context.draw_rectangle(check_rect, fill_color=Color.from_tuple(primary_rgb), radius=2)
                s = 3
                cx = check_x + check_size / 2
                cy = check_y + check_size / 2
                check_color = Color.from_hex(DesignTokens.colors.white)
                context.draw_line(cx - s, cy, cx - 1, cy + s, check_color, 1.5)
                context.draw_line(cx - 1, cy + s, cx + s, cy - s, check_color, 1.5)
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
            label_rect = Rect(
                px + 30,
                item_y + (item_h - DesignTokens.typography.FONT_SIZE_SM) / 2,
                panel_w_size - 42,
                DesignTokens.typography.FONT_SIZE_SM,
            )
            context.draw_text(item.label, label_rect, font_item, item_color)

        context.restore_clip()

        self._render_scrollbar(context, px, panel_w_size, panel_list_h, scroll_offset, side, items)

    def _render_scrollbar(
        self,
        context: IGraphicsContext,
        px: float,
        panel_w_size: float,
        panel_list_h: float,
        scroll_offset: float,
        side: str,
        items,
    ):
        content_h = len(items) * self._ITEM_H
        if content_h <= panel_list_h:
            return

        header_h = self._HEADER_H
        scrollbar_w = 6
        scrollbar_margin = 2
        sb_x = px + panel_w_size - scrollbar_w - scrollbar_margin
        sb_y = self.y + header_h + 2
        sb_h = panel_list_h - 4

        max_scroll = max(0, content_h - panel_list_h)
        if max_scroll <= 0:
            return

        thumb_h = max(20, sb_h * panel_list_h / content_h)
        thumb_ratio = scroll_offset / max_scroll if max_scroll > 0 else 0
        thumb_y = sb_y + (sb_h - thumb_h) * thumb_ratio

        track_rgb = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()
        track_rect = Rect(sb_x + (scrollbar_w - 2) / 2, sb_y, 2, sb_h)
        context.draw_rectangle(
            track_rect, fill_color=Color.from_rgba(track_rgb[0], track_rgb[1], track_rgb[2], 40), radius=1
        )

        thumb_rgb = Color.from_hex(DesignTokens.colors.text_secondary).to_rgb()
        thumb_rect = Rect(sb_x, thumb_y, scrollbar_w, thumb_h)
        context.draw_rectangle(
            thumb_rect, fill_color=Color.from_rgba(thumb_rgb[0], thumb_rgb[1], thumb_rgb[2], 120), radius=3
        )

    def _render_buttons(self, context: IGraphicsContext, panel_w: float):
        btn_w = 28
        btn_h = 28

        primary_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
        border_rgb = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()
        disabled_bg_rgb = Color.from_hex(DesignTokens.colors.bg_page).to_rgb()

        has_left = len(self._left_checked) > 0 and self.enabled
        has_right = len(self._right_checked) > 0 and self.enabled

        gap_center_x = self.x + panel_w + 22

        for i, (active, icon_class) in enumerate(
            [
                (has_left, Right),
                (has_right, Left),
            ]
        ):
            by = self.y + self.height / 2 - 32 + i * 36
            bx = gap_center_x - btn_w / 2

            if active:
                bg_color = Color.from_tuple(primary_rgb)
                icon_color = DesignTokens.colors.bg_white
            else:
                bg_color = Color.from_tuple(disabled_bg_rgb)
                icon_color = DesignTokens.colors.text_secondary

            btn_rect = Rect(bx, by, btn_w, btn_h)
            context.draw_rectangle(
                btn_rect,
                fill_color=bg_color,
                border_color=None,
                radius=4,
            )

            arrow_s = 14
            arrow_x = panel_w + 22 - arrow_s / 2
            arrow_y = self.height / 2 - 32 + i * 36 + (btn_h - arrow_s) / 2
            icon = icon_class(size=arrow_s, color=icon_color)
            icon.parent = self
            icon.layout(BoxConstraints.tight(arrow_s, arrow_s))
            icon.set_bounds_internal(arrow_x, arrow_y, arrow_s, arrow_s)
            icon.update_absolute_position()
            icon.render(context)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
