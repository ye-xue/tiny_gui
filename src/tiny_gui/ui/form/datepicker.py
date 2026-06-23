"""
DatePicker 日期选择器组件
用于选择日期
"""

import calendar
from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
import datetime


class _DatePickerOverlay(Component):
    def __init__(self, datepicker: "DatePicker"):
        super().__init__()
        self._datepicker = datepicker

    def render(self, context: IGraphicsContext):
        if self._datepicker._panel_visible:
            self._datepicker._render_panel(context)

    def find_component_at(self, x: float, y: float):
        if self._datepicker._panel_visible:
            return self._datepicker
        return None

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return False


class DatePicker(Component):
    """
    日期选择器组件

    特性：
    - 支持日历面板
    - 支持年月切换
    - 支持选中日期高亮
    - 支持今天标记
    - 支持自定义格式

    用法：
        DatePicker(on_change=lambda d: print(d))
        DatePicker(value="2024-06-15", on_change=lambda d: print(d))
    """

    @property
    def value(self) -> str:
        if self._selected_date:
            return self._selected_date.strftime("%Y-%m-%d")
        return ""

    @value.setter
    def value(self, val: str):
        if val:
            try:
                self._selected_date = datetime.datetime.strptime(val, "%Y-%m-%d").date()
                self._view_year = self._selected_date.year
                self._view_month = self._selected_date.month
            except ValueError:
                pass
        else:
            self._selected_date = None
        self.request_repaint()

    def __init__(
        self,
        value: str = "",
        placeholder: str = "选择日期",
        on_change: Callable[[str], None] = None,
        enabled: bool = True,
        **kwargs,
    ):
        """
        Args:
            value: 日期字符串（YYYY-MM-DD 格式，空字符串表示未选择）
            placeholder: 占位提示文本
            on_change: 日期变化回调，参数为日期字符串（YYYY-MM-DD）
            enabled: 是否启用
        """
        self._hovered_cell = None
        self._panel_visible = False
        self._selected_date = None
        self._today = datetime.date.today()
        self._view_year = self._today.year
        self._view_month = self._today.month

        super().__init__(**kwargs)

        self.enabled = enabled
        self._on_change = on_change
        self.value = value
        self.placeholder = placeholder

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)

    @property
    def placeholder(self) -> str:
        return self._placeholder

    @placeholder.setter
    def placeholder(self, value: str):
        self._placeholder = value
        self.request_repaint()

    INPUT_H = DesignTokens.size.HEIGHT_DEFAULT
    PANEL_H = 32 + 24 + 28 * 6 + 8
    GAP = 4

    def _get_panel_offset(self) -> float:
        root = self.get_root_window()
        abs_x, abs_y = self.get_absolute_position()
        if root and abs_y + self.INPUT_H + self.GAP + self.PANEL_H > root.height:
            return -self.PANEL_H - self.GAP
        return self.INPUT_H + self.GAP

    def _get_month_days(self) -> list:
        cal = calendar.Calendar(firstweekday=6)
        weeks = cal.monthdayscalendar(self._view_year, self._view_month)
        return weeks

    def _ensure_overlay(self):
        if not hasattr(self, "_overlay"):
            self._overlay = _DatePickerOverlay(self)

    def _show_panel(self):
        if not self._panel_visible:
            self._panel_visible = True
            self._ensure_overlay()
            root = self.get_root_window()
            if root:
                root.overlay_stack.push(self._overlay, layer_name="popover")
            self.request_repaint()

    def _hide_panel(self):
        if self._panel_visible:
            self._panel_visible = False
            self._hovered_cell = None
            root = self.get_root_window()
            if root and hasattr(self, "_overlay"):
                root.overlay_stack.pop(self._overlay)
            self.request_repaint()

    def _handle_mouse_enter(self, event):
        if not self.enabled:
            self.set_cursor(CursorType.NO)

    def _handle_mouse_down(self, event):
        if not self.enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        if not self._panel_visible:
            if 0 <= local_x < self.width and 0 <= local_y < self.INPUT_H:
                self._show_panel()
            return

        if 0 <= local_x < self.width and 0 <= local_y < self.INPUT_H:
            self._hide_panel()
            return

        panel_offset = self._get_panel_offset()

        if not (0 <= local_x < self.width and panel_offset <= local_y < panel_offset + self.PANEL_H):
            self._hide_panel()
            return

        header_h = 32
        weekday_h = 24
        nav_w = 36

        if local_y < panel_offset + header_h:
            if local_x < nav_w / 2:
                self._prev_year()
            elif local_x < nav_w:
                self._prev_month()
            elif local_x > self.width - nav_w / 2:
                self._next_year()
            elif local_x > self.width - nav_w:
                self._next_month()
            return

        day_start_y = panel_offset + header_h + weekday_h
        day_h = 28
        weeks = self._get_month_days()
        col_w = self.width / 7

        row = int((local_y - day_start_y) / day_h)
        col = int(local_x / col_w)

        if 0 <= row < len(weeks) and 0 <= col < 7:
            day = weeks[row][col]
            if day > 0:
                self._selected_date = datetime.date(self._view_year, self._view_month, day)
                self._hide_panel()
                if self._on_change:
                    self._on_change(self.value)

    def _handle_mouse_move(self, event):
        if not self._panel_visible or not hasattr(event, "mouse") or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        if local_x < 0 or local_x >= self.width:
            self._hovered_cell = None
            self.set_cursor(CursorType.ARROW)
            return

        panel_offset = self._get_panel_offset()
        header_h = 32
        weekday_h = 24
        day_start_y = panel_offset + header_h + weekday_h
        day_h = 28
        col_w = self.width / 7

        if local_y < day_start_y or local_y >= day_start_y + day_h * 6:
            self._hovered_cell = None
            self.set_cursor(CursorType.ARROW)
            return

        row = int((local_y - day_start_y) / day_h)
        col = int(local_x / col_w)

        weeks = self._get_month_days()
        if 0 <= row < len(weeks) and 0 <= col < 7:
            day = weeks[row][col]
            if day > 0:
                new_cell = (row, col)
                if self._hovered_cell != new_cell:
                    self._hovered_cell = new_cell
                    self.set_cursor(CursorType.HAND)
                    self.request_repaint()
                return

        self._hovered_cell = None
        self.set_cursor(CursorType.ARROW)

    def _handle_mouse_leave(self, event):
        if self._panel_visible and self._hovered_cell is not None:
            self._hovered_cell = None
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _prev_year(self):
        self._view_year -= 1
        self.request_repaint()

    def _next_year(self):
        self._view_year += 1
        self.request_repaint()

    def _prev_month(self):
        if self._view_month == 1:
            self._view_month = 12
            self._view_year -= 1
        else:
            self._view_month -= 1
        self.request_repaint()

    def _next_month(self):
        if self._view_month == 12:
            self._view_month = 1
            self._view_year += 1
        else:
            self._view_month += 1
        self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (240, DesignTokens.size.HEIGHT_DEFAULT)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._render_input(context)

    def _render_input(self, context: IGraphicsContext):
        abs_x, abs_y = self.get_absolute_position()
        input_h = self.INPUT_H
        bg_rgb = Color.from_hex(
            DesignTokens.colors.bg_disabled if not self.enabled else DesignTokens.colors.bg_white
        ).to_rgb()
        border_rgb = Color.from_hex(DesignTokens.colors.border_disabled).to_rgb()

        input_rect = Rect(abs_x, abs_y, self.width, input_h)
        context.draw_rectangle(
            input_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)
        if self._selected_date:
            text = self._selected_date.strftime("%Y-%m-%d")
            text_rgb = Color.from_hex(
                DesignTokens.colors.text_disabled if not self.enabled else DesignTokens.colors.text_primary
            ).to_rgb()
        else:
            text = self._placeholder
            text_rgb = Color.from_hex(
                DesignTokens.colors.text_placeholder_disabled
                if not self.enabled
                else DesignTokens.colors.text_secondary
            ).to_rgb()

        text_rect = Rect(
            abs_x + 10,
            abs_y + (input_h - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            self.width - 30,
            DesignTokens.typography.FONT_SIZE_BASE,
        )
        context.draw_text(text, text_rect, font, Color.from_tuple(text_rgb))

    def _render_panel(self, context: IGraphicsContext):
        abs_x, abs_y = self.get_absolute_position()
        panel_y = abs_y + self._get_panel_offset()
        panel_h = self.PANEL_H
        bg_rgb = Color.from_hex(DesignTokens.colors.bg_white).to_rgb()
        border_rgb = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()

        panel_rect = Rect(abs_x, panel_y, self.width, panel_h)
        context.draw_rectangle(
            panel_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        self._render_header(context, abs_x, panel_y)
        self._render_weekdays(context, abs_x, panel_y + 32)
        self._render_days(context, abs_x, panel_y + 32 + 24)

    def _render_header(self, context: IGraphicsContext, abs_x: float, y: float):
        font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=600)
        text_rgb = Color.from_hex(DesignTokens.colors.text_primary).to_rgb()
        arrow_rgb = Color.from_hex(DesignTokens.colors.text_regular).to_rgb()

        title = f"{self._view_year}年{self._view_month:02d}月"
        title_rect = Rect(
            abs_x + (self.width - len(title) * 7) / 2, y + 6, len(title) * 7, DesignTokens.typography.FONT_SIZE_SM
        )
        context.draw_text(title, title_rect, font, Color.from_tuple(text_rgb))

        nav_y = y + 10
        s = 4

        # << prev year
        cx = abs_x + 4
        context.draw_line(cx + s, nav_y - s, cx, nav_y, Color.from_tuple(arrow_rgb), 1.5)
        context.draw_line(cx, nav_y, cx + s, nav_y + s, Color.from_tuple(arrow_rgb), 1.5)
        cx = abs_x + 10
        context.draw_line(cx + s, nav_y - s, cx, nav_y, Color.from_tuple(arrow_rgb), 1.5)
        context.draw_line(cx, nav_y, cx + s, nav_y + s, Color.from_tuple(arrow_rgb), 1.5)

        # < prev month
        cx = abs_x + 27
        context.draw_line(cx + s, nav_y - s, cx, nav_y, Color.from_tuple(arrow_rgb), 1.5)
        context.draw_line(cx, nav_y, cx + s, nav_y + s, Color.from_tuple(arrow_rgb), 1.5)

        # > next month
        cx = abs_x + self.width - 27
        context.draw_line(cx - s, nav_y - s, cx, nav_y, Color.from_tuple(arrow_rgb), 1.5)
        context.draw_line(cx, nav_y, cx - s, nav_y + s, Color.from_tuple(arrow_rgb), 1.5)

        # >> next year
        cx = abs_x + self.width - 10
        context.draw_line(cx - s, nav_y - s, cx, nav_y, Color.from_tuple(arrow_rgb), 1.5)
        context.draw_line(cx, nav_y, cx - s, nav_y + s, Color.from_tuple(arrow_rgb), 1.5)
        cx = abs_x + self.width - 4
        context.draw_line(cx - s, nav_y - s, cx, nav_y, Color.from_tuple(arrow_rgb), 1.5)
        context.draw_line(cx, nav_y, cx - s, nav_y + s, Color.from_tuple(arrow_rgb), 1.5)

    def _render_weekdays(self, context: IGraphicsContext, abs_x: float, y: float):
        font = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)
        text_rgb = Color.from_hex(DesignTokens.colors.text_secondary).to_rgb()
        weekdays = ["日", "一", "二", "三", "四", "五", "六"]
        col_w = self.width / 7

        for i, day in enumerate(weekdays):
            cell_rect = Rect(abs_x + i * col_w + (col_w - 7) / 2, y + 4, 14, DesignTokens.typography.FONT_SIZE_XS)
            context.draw_text(day, cell_rect, font, Color.from_tuple(text_rgb))

    def _render_days(self, context: IGraphicsContext, abs_x: float, y: float):
        weeks = self._get_month_days()
        col_w = self.width / 7
        day_h = 28
        font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
        active_font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=700)

        primary_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
        text_rgb = Color.from_hex(DesignTokens.colors.text_primary).to_rgb()
        other_rgb = Color.from_hex(DesignTokens.colors.text_secondary).to_rgb()
        hover_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()

        for row_i, week in enumerate(weeks):
            for col_i, day in enumerate(week):
                if day == 0:
                    continue

                cell_x = abs_x + col_i * col_w
                cell_y = y + row_i * day_h
                cell_cx = cell_x + col_w / 2
                cell_cy = cell_y + day_h / 2

                is_selected = (
                    self._selected_date
                    and self._selected_date.year == self._view_year
                    and self._selected_date.month == self._view_month
                    and self._selected_date.day == day
                )
                is_today = (
                    self._today.year == self._view_year
                    and self._today.month == self._view_month
                    and self._today.day == day
                )
                is_hovered = self._hovered_cell is not None and self._hovered_cell == (row_i, col_i)

                if is_selected:
                    sel_rect = Rect(cell_cx - 12, cell_cy - 12, 24, 24)
                    context.draw_ellipse(sel_rect, fill_color=Color.from_tuple(primary_rgb))
                    day_text = str(day)
                    tw, th = context.measure_text(day_text, active_font)
                    day_rect = Rect(cell_cx - tw / 2, cell_cy - th / 2, tw, th)
                    context.draw_text(day_text, day_rect, active_font, Color.from_hex(DesignTokens.colors.white))
                elif is_today:
                    today_rect = Rect(cell_cx - 12, cell_cy - 12, 24, 24)
                    context.draw_ellipse(today_rect, fill_color=None, border_color=Color.from_tuple(primary_rgb))
                    day_text = str(day)
                    tw, th = context.measure_text(day_text, active_font)
                    day_rect = Rect(cell_cx - tw / 2, cell_cy - th / 2, tw, th)
                    context.draw_text(day_text, day_rect, active_font, Color.from_tuple(primary_rgb))
                else:
                    if is_hovered:
                        hover_rect = Rect(cell_cx - 12, cell_cy - 12, 24, 24)
                        context.draw_ellipse(hover_rect, fill_color=Color(hover_rgb[0], hover_rgb[1], hover_rgb[2], 40))
                    day_text = str(day)
                    tw, th = context.measure_text(day_text, font)
                    day_rect = Rect(cell_cx - tw / 2, cell_cy - th / 2, tw, th)
                    context.draw_text(day_text, day_rect, font, Color.from_tuple(text_rgb))

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        if self._panel_visible:
            panel_offset = self._get_panel_offset()
            if panel_offset < 0:
                h = -panel_offset + self.INPUT_H
            else:
                h = panel_offset + self.PANEL_H
        else:
            h = self.INPUT_H
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + h
