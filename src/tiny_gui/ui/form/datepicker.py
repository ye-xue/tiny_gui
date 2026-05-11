"""
DatePicker 日期选择器组件
用于选择日期
"""

import calendar
from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentSize
import datetime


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
        **kwargs
    ):
        self._hovered_cell = None
        self._panel_visible = False

        super().__init__(**kwargs)

        self._placeholder = placeholder
        self._on_change = on_change
        self._selected_date = None
        self._today = datetime.date.today()

        if value:
            try:
                self._selected_date = datetime.datetime.strptime(value, "%Y-%m-%d").date()
                self._view_year = self._selected_date.year
                self._view_month = self._selected_date.month
            except ValueError:
                self._view_year = self._today.year
                self._view_month = self._today.month
        else:
            self._view_year = self._today.year
            self._view_month = self._today.month

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    @property
    def placeholder(self) -> str:
        return self._placeholder

    @placeholder.setter
    def placeholder(self, value: str):
        self._placeholder = value
        self.request_repaint()

    def _get_month_days(self) -> list:
        cal = calendar.Calendar(firstweekday=6)
        weeks = cal.monthdayscalendar(self._view_year, self._view_month)
        return weeks

    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        input_h = 32
        if local_y < input_h:
            self._panel_visible = not self._panel_visible
            self.request_repaint()
            return

        if not self._panel_visible:
            return

        panel_y = input_h + 4
        header_h = 32
        weekday_h = 24

        if local_y < panel_y + header_h:
            nav_w = 24
            if local_x < self.x + nav_w + abs_x - self.x:
                self._prev_month()
            elif local_x > self.x + self.width - nav_w - abs_x + self.x:
                self._next_month()
            return

        day_start_y = panel_y + header_h + weekday_h
        day_h = 28
        weeks = self._get_month_days()
        col_w = self.width / 7

        row = int((local_y - day_start_y) / day_h)
        col = int(local_x / col_w)

        if 0 <= row < len(weeks) and 0 <= col < 7:
            day = weeks[row][col]
            if day > 0:
                self._selected_date = datetime.date(self._view_year, self._view_month, day)
                self._panel_visible = False
                if self._on_change:
                    self._on_change(self.value)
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
        if self._panel_visible:
            return (240, 32 + 4 + 32 + 24 + 28 * 6 + 8)
        return (240, 32)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._render_input(context)
        if self._panel_visible:
            self._render_panel(context)

    def _render_input(self, context: IGraphicsContext):
        input_h = 32
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)

        input_rect = Rect(self.x, self.y, self.width, input_h)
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
            text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        else:
            text = self._placeholder
            text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)

        text_rect = Rect(self.x + 10, self.y + (input_h - DesignTokens.typography.FONT_SIZE_BASE) / 2,
                         self.width - 30, DesignTokens.typography.FONT_SIZE_BASE)
        context.draw_text(text, text_rect, font, Color.from_tuple(text_rgb))

    def _render_panel(self, context: IGraphicsContext):
        panel_y = self.y + 36
        panel_h = 32 + 24 + 28 * 6 + 8
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)

        panel_rect = Rect(self.x, panel_y, self.width, panel_h)
        context.draw_rectangle(
            panel_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=DesignTokens.border_radius.RADIUS_SM,
        )

        self._render_header(context, panel_y)
        self._render_weekdays(context, panel_y + 32)
        self._render_days(context, panel_y + 32 + 24)

    def _render_header(self, context: IGraphicsContext, y: float):
        font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=600)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        arrow_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)

        title = f"{self._view_year}年{self._view_month:02d}月"
        title_rect = Rect(self.x + (self.width - len(title) * 7) / 2, y + 6, len(title) * 7, DesignTokens.typography.FONT_SIZE_SM)
        context.draw_text(title, title_rect, font, Color.from_tuple(text_rgb))

        nav_y = y + 10
        nav_x = self.x + 6
        s = 4
        context.draw_line(nav_x + s, nav_y - s, nav_x, nav_y, Color.from_tuple(arrow_rgb), 1.5)
        context.draw_line(nav_x, nav_y, nav_x + s, nav_y + s, Color.from_tuple(arrow_rgb), 1.5)

        nav_x = self.x + self.width - 6
        context.draw_line(nav_x - s, nav_y - s, nav_x, nav_y, Color.from_tuple(arrow_rgb), 1.5)
        context.draw_line(nav_x, nav_y, nav_x - s, nav_y + s, Color.from_tuple(arrow_rgb), 1.5)

    def _render_weekdays(self, context: IGraphicsContext, y: float):
        font = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
        weekdays = ["日", "一", "二", "三", "四", "五", "六"]
        col_w = self.width / 7

        for i, day in enumerate(weekdays):
            cell_rect = Rect(self.x + i * col_w + (col_w - 7) / 2, y + 4, 14, DesignTokens.typography.FONT_SIZE_XS)
            context.draw_text(day, cell_rect, font, Color.from_tuple(text_rgb))

    def _render_days(self, context: IGraphicsContext, y: float):
        weeks = self._get_month_days()
        col_w = self.width / 7
        day_h = 28
        font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
        active_font = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=700)

        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        other_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)

        for row_i, week in enumerate(weeks):
            for col_i, day in enumerate(week):
                if day == 0:
                    continue

                cell_x = self.x + col_i * col_w
                cell_y = y + row_i * day_h
                cell_cx = cell_x + col_w / 2
                cell_cy = cell_y + day_h / 2

                is_selected = (self._selected_date and
                               self._selected_date.year == self._view_year and
                               self._selected_date.month == self._view_month and
                               self._selected_date.day == day)
                is_today = (self._today.year == self._view_year and
                            self._today.month == self._view_month and
                            self._today.day == day)

                if is_selected:
                    sel_rect = Rect(cell_cx - 12, cell_cy - 12, 24, 24)
                    context.draw_ellipse(sel_rect, fill_color=Color.from_tuple(primary_rgb))
                    day_text = str(day)
                    day_rect = Rect(cell_cx - 4, cell_cy - DesignTokens.typography.FONT_SIZE_SM / 2,
                                    8, DesignTokens.typography.FONT_SIZE_SM)
                    context.draw_text(day_text, day_rect, active_font, Color.from_rgb(255, 255, 255))
                elif is_today:
                    today_rect = Rect(cell_cx - 12, cell_cy - 12, 24, 24)
                    context.draw_ellipse(today_rect, fill_color=None,
                                         border_color=Color.from_tuple(primary_rgb), border_width=1)
                    day_text = str(day)
                    day_rect = Rect(cell_cx - 4, cell_cy - DesignTokens.typography.FONT_SIZE_SM / 2,
                                    8, DesignTokens.typography.FONT_SIZE_SM)
                    context.draw_text(day_text, day_rect, active_font, Color.from_tuple(primary_rgb))
                else:
                    day_text = str(day)
                    day_rect = Rect(cell_cx - 4, cell_cy - DesignTokens.typography.FONT_SIZE_SM / 2,
                                    8, DesignTokens.typography.FONT_SIZE_SM)
                    context.draw_text(day_text, day_rect, font, Color.from_tuple(text_rgb))

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        h = self.height if self._panel_visible else 32
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + h)
