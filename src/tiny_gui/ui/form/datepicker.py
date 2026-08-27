"""
DatePicker 日期选择器组件
用于选择日期
"""

import calendar
import datetime
from typing import Callable, Optional, Tuple

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component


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

    _selected_date: Optional[datetime.date]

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
        on_change: Optional[Callable[[str], None]] = None,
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

    PANEL_H = 32 + 24 + 28 * 6 + 8
    GAP = 4

    @property
    def effective_input_h(self) -> int:
        """最终生效的输入框高度（对齐 antd controlHeight）。"""
        return theme_manager.current_theme.height_default

    def _get_panel_offset(self) -> float:
        root = self.get_root_window()
        abs_x, abs_y = self.get_absolute_position()
        if root and abs_y + self.effective_input_h + self.GAP + self.PANEL_H > root.height:
            return -self.PANEL_H - self.GAP
        return self.effective_input_h + self.GAP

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
        local_x, local_y = event.local_x, event.local_y

        if not self._panel_visible:
            if 0 <= local_x < self.width and 0 <= local_y < self.effective_input_h:
                self._show_panel()
            return

        if 0 <= local_x < self.width and 0 <= local_y < self.effective_input_h:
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
                if self._on_change is not None:
                    self._on_change(self.value)

    def _handle_mouse_move(self, event):
        if not self._panel_visible or not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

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
        return (240, theme_manager.current_theme.height_default)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._render_input(context)

    def _render_input(self, context: IGraphicsContext):
        input_h = self.effective_input_h
        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        bg_color = theme_manager.current_theme.fill_quaternary if not self.enabled else theme_manager.current_theme.bg_container
        border_color = theme_manager.current_theme.border_disabled

        input_rect = Rect(0, 0, self.width, input_h)
        context.draw_rectangle(
            input_rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=1,
            radius=theme_manager.current_theme.border_radius_sm,
        )

        font = Font(size=theme_manager.current_theme.font_size_base, weight=400)
        if self._selected_date:
            text = self._selected_date.strftime("%Y-%m-%d")
            text_color = theme_manager.current_theme.text_disabled if not self.enabled else theme_manager.current_theme.text
        else:
            text = self._placeholder
            # antd 语义：placeholder 用 colorTextPlaceholder，禁用时用 colorTextDisabled
            text_color = (
                theme_manager.current_theme.text_disabled
                if not self.enabled
                else theme_manager.current_theme.text_placeholder
            )

        text_rect = Rect(
            10,
            (input_h - theme_manager.current_theme.font_size_base) / 2,
            self.width - 30,
            theme_manager.current_theme.font_size_base,
        )
        context.draw_text(text, text_rect, font, text_color)

    def _render_panel(self, context: IGraphicsContext):
        # 面板由全屏 overlay 渲染，原点定位到 DatePicker 的输入框位置
        abs_x, abs_y = self.get_absolute_position()
        panel_y = abs_y + self._get_panel_offset()
        panel_h = self.PANEL_H
        # antd 语义：浮层用 colorBgElevated
        bg_color = theme_manager.current_theme.bg_elevated
        border_color = theme_manager.current_theme.border_secondary

        context.save()
        context.translate(abs_x, panel_y)

        panel_rect = Rect(0, 0, self.width, panel_h)
        context.draw_rectangle(
            panel_rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=1,
            radius=theme_manager.current_theme.border_radius_sm,
        )

        self._render_header(context, 0, 0)
        self._render_weekdays(context, 0, 32)
        self._render_days(context, 0, 32 + 24)
        context.restore()

    def _render_header(self, context: IGraphicsContext, x: float, y: float):
        font = Font(size=theme_manager.current_theme.font_size_lg, weight=600)
        text_color = theme_manager.current_theme.text
        arrow_color = theme_manager.current_theme.text_secondary

        title = f"{self._view_year}年{self._view_month:02d}月"
        title_rect = Rect(
            x + (self.width - len(title) * 7) / 2, y + 6, len(title) * 7, theme_manager.current_theme.font_size_lg
        )
        context.draw_text(title, title_rect, font, text_color)

        nav_y = y + 10
        s = 4

        # << prev year
        cx = x + 4
        context.draw_line(cx + s, nav_y - s, cx, nav_y, arrow_color, 1.5)
        context.draw_line(cx, nav_y, cx + s, nav_y + s, arrow_color, 1.5)
        cx = x + 10
        context.draw_line(cx + s, nav_y - s, cx, nav_y, arrow_color, 1.5)
        context.draw_line(cx, nav_y, cx + s, nav_y + s, arrow_color, 1.5)

        # < prev month
        cx = x + 27
        context.draw_line(cx + s, nav_y - s, cx, nav_y, arrow_color, 1.5)
        context.draw_line(cx, nav_y, cx + s, nav_y + s, arrow_color, 1.5)

        # > next month
        cx = x + self.width - 27
        context.draw_line(cx - s, nav_y - s, cx, nav_y, arrow_color, 1.5)
        context.draw_line(cx, nav_y, cx - s, nav_y + s, arrow_color, 1.5)

        # >> next year
        cx = x + self.width - 10
        context.draw_line(cx - s, nav_y - s, cx, nav_y, arrow_color, 1.5)
        context.draw_line(cx, nav_y, cx - s, nav_y + s, arrow_color, 1.5)
        cx = x + self.width - 4
        context.draw_line(cx - s, nav_y - s, cx, nav_y, arrow_color, 1.5)
        context.draw_line(cx, nav_y, cx - s, nav_y + s, arrow_color, 1.5)

    def _render_weekdays(self, context: IGraphicsContext, x: float, y: float):
        font = Font(size=theme_manager.current_theme.font_size_xs, weight=400)
        text_color = theme_manager.current_theme.text_tertiary
        weekdays = ["日", "一", "二", "三", "四", "五", "六"]
        col_w = self.width / 7

        for i, day in enumerate(weekdays):
            cell_rect = Rect(x + i * col_w + (col_w - 7) / 2, y + 4, 14, theme_manager.current_theme.font_size_xs)
            context.draw_text(day, cell_rect, font, text_color)

    def _render_days(self, context: IGraphicsContext, x: float, y: float):
        weeks = self._get_month_days()
        col_w = self.width / 7
        day_h = 28
        font = Font(size=theme_manager.current_theme.font_size_lg, weight=400)
        active_font = Font(size=theme_manager.current_theme.font_size_lg, weight=700)

        primary_color = theme_manager.current_theme.primary
        text_color = theme_manager.current_theme.text
        # antd 语义：hover 用 colorPrimaryBg，today 用描边
        hover_color = theme_manager.current_theme.primary_bg

        for row_i, week in enumerate(weeks):
            for col_i, day in enumerate(week):
                if day == 0:
                    continue

                cell_x = x + col_i * col_w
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
                    context.draw_ellipse(sel_rect, fill_color=primary_color)
                    day_text = str(day)
                    tw, th = context.measure_text(day_text, active_font)
                    day_rect = Rect(cell_cx - tw / 2, cell_cy - th / 2, tw, th)
                    context.draw_text(day_text, day_rect, active_font, theme_manager.current_theme.white)
                elif is_today:
                    today_rect = Rect(cell_cx - 12, cell_cy - 12, 24, 24)
                    # antd 语义：today 为描边态（colorPrimary 边框，透明填充）
                    context.draw_ellipse(today_rect, fill_color=Color(0, 0, 0, 0), border_color=primary_color)
                    day_text = str(day)
                    tw, th = context.measure_text(day_text, active_font)
                    day_rect = Rect(cell_cx - tw / 2, cell_cy - th / 2, tw, th)
                    context.draw_text(day_text, day_rect, active_font, primary_color)
                else:
                    if is_hovered:
                        hover_rect = Rect(cell_cx - 12, cell_cy - 12, 24, 24)
                        context.draw_ellipse(hover_rect, fill_color=hover_color)
                    day_text = str(day)
                    tw, th = context.measure_text(day_text, font)
                    day_rect = Rect(cell_cx - tw / 2, cell_cy - th / 2, tw, th)
                    context.draw_text(day_text, day_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        if self._panel_visible:
            panel_offset = self._get_panel_offset()
            if panel_offset < 0:
                h = -panel_offset + self.effective_input_h
            else:
                h = panel_offset + self.PANEL_H
        else:
            h = self.effective_input_h
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + h
