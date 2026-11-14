"""
日历面板（DatePicker / DateTimePicker / 公开 Calendar 共享）

结构：
Calendar
├── DoubleLeft / Left / Right / DoubleRight（年月切换）
├── Text（标题：YYYY年MM月）
├── 7 × Text（星期表头）
└── 6 × 7 × Container（日期单元格，容器内 Text）
"""

import calendar
from datetime import date
from typing import Callable, Dict, List, Optional, Tuple

from ...core.events import Event, EventType
from ...core.logger import logger
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._component_tokens import surface_colors
from ..core import BoxConstraints
from ..display import Text
from ..display.icons import DoubleLeft, DoubleRight, Left, Right
from ..layouts import Container
from ._trigger import ThemeListenerMixin

_WEEKDAY_LABELS = ["日", "一", "二", "三", "四", "五", "六"]


class Calendar(ThemeListenerMixin):
    """月历面板：年月切换、日期选中、今天标记、hover 高亮、可选日期范围。"""

    WIDTH = 240
    HEIGHT = 240
    PAD = 8
    HEADER_H = 32
    WEEKDAY_H = 24
    CELL_W = 32
    CELL_H = 28
    CELL_SIZE = 28
    NAV_ICON_SIZE = 12

    def __init__(
        self,
        value: Optional[date] = None,
        *,
        year: Optional[int] = None,
        month: Optional[int] = None,
        on_change: Optional[Callable[[date], None]] = None,
        min_date: Optional[date] = None,
        max_date: Optional[date] = None,
        disabled_date: Optional[Callable[[date], bool]] = None,
        today: Optional[date] = None,
        on_panel_change: Optional[Callable[[date, str], None]] = None,
        key=None,
    ):
        if min_date is not None and max_date is not None and min_date > max_date:
            raise ValueError("min_date must be <= max_date")
        super().__init__(key=key)
        t = theme_manager.current_theme
        base = value or today or date.today()
        self._view_year = base.year if year is None else year
        self._view_month = base.month if month is None else month
        self._selected = value
        self._on_change = on_change
        self._on_panel_change = on_panel_change
        self._min_date = min_date
        self._max_date = max_date
        self._disabled_date = disabled_date
        self._range_start: Optional[date] = None
        self._range_end: Optional[date] = None
        self._today = today if today is not None else date.today()
        self._hovered: Optional[date] = None
        self._cell_dates: List[Optional[date]] = [None] * 42
        self._cell_index: Dict[date, int] = {}

        self._title = Text(text="", font_size=t.font_size_lg, strong=True, selectable=False)
        self.add_child(self._title)

        nav_color = t.text_secondary
        self._nav_prev_year = DoubleLeft(size=self.NAV_ICON_SIZE, color=nav_color, on_click=self._prev_year)
        self._nav_prev_month = Left(size=self.NAV_ICON_SIZE, color=nav_color, on_click=self._prev_month)
        self._nav_next_month = Right(size=self.NAV_ICON_SIZE, color=nav_color, on_click=self._next_month)
        self._nav_next_year = DoubleRight(size=self.NAV_ICON_SIZE, color=nav_color, on_click=self._next_year)
        for icon in (self._nav_prev_year, self._nav_prev_month, self._nav_next_month, self._nav_next_year):
            self.add_child(icon)

        self._weekday_labels: List[Text] = []
        for label in _WEEKDAY_LABELS:
            text = Text(text=label, font_size=t.font_size_xs, color=t.text_tertiary, selectable=False)
            self._weekday_labels.append(text)
            self.add_child(text)

        self._cells: List[Container] = []
        self._cell_texts: List[Text] = []
        for index in range(42):
            cell_text = Text(text="", font_size=t.font_size_lg, selectable=False)
            cell = Container(
                child=cell_text,
                width=self.CELL_SIZE,
                height=self.CELL_SIZE,
                alignment="center",
                border_radius=self.CELL_SIZE // 2,
            )
            cell.on(EventType.MOUSE_DOWN, self._make_cell_handler(index, self._handle_cell_click))
            cell.on(EventType.MOUSE_ENTER, self._make_cell_handler(index, self._handle_cell_enter))
            cell.on(EventType.MOUSE_LEAVE, self._make_cell_handler(index, self._handle_cell_leave))
            self._cells.append(cell)
            self._cell_texts.append(cell_text)
            self.add_child(cell)

        self._refresh()

    @staticmethod
    def _make_cell_handler(index: int, handler: Callable[[int], None]) -> Callable[[Event], None]:
        def wrapper(event: Event) -> None:
            handler(index)

        return wrapper

    # ==================== 视图与选中 ====================

    @property
    def on_change(self) -> Optional[Callable[[date], None]]:
        """用户选择日期回调（程序 set_selected/value 静默）。"""
        return self._on_change

    @on_change.setter
    def on_change(self, value: Optional[Callable[[date], None]]):
        self._on_change = value

    @property
    def on_panel_change(self) -> Optional[Callable[[date, str], None]]:
        """面板年月切换回调，载荷为 (当月首日, "month")。"""
        return self._on_panel_change

    @on_panel_change.setter
    def on_panel_change(self, value: Optional[Callable[[date, str], None]]):
        self._on_panel_change = value

    @property
    def view_year(self) -> int:
        return self._view_year

    @property
    def view_month(self) -> int:
        return self._view_month

    @property
    def selected(self) -> Optional[date]:
        return self._selected

    @property
    def value(self) -> Optional[date]:
        return self._selected

    @value.setter
    def value(self, value: Optional[date]):
        self.set_selected(value)
        if value is not None and (value.year, value.month) != (self._view_year, self._view_month):
            self.set_view(value.year, value.month, notify=False)

    @property
    def min_date(self) -> Optional[date]:
        return self._min_date

    @min_date.setter
    def min_date(self, value: Optional[date]):
        if value == self._min_date:
            return
        self._min_date = value
        self._refresh_cell_styles()

    @property
    def max_date(self) -> Optional[date]:
        return self._max_date

    @max_date.setter
    def max_date(self, value: Optional[date]):
        if value == self._max_date:
            return
        self._max_date = value
        self._refresh_cell_styles()

    @property
    def disabled_date(self) -> Optional[Callable[[date], bool]]:
        """额外禁用日期谓词（RangePicker 的 disabledDate）。"""
        return self._disabled_date

    @disabled_date.setter
    def disabled_date(self, value: Optional[Callable[[date], bool]]):
        if value == self._disabled_date:
            return
        self._disabled_date = value
        self._refresh_cell_styles()

    def set_range(self, start: Optional[date], end: Optional[date]) -> None:
        """设置区间高亮端点（start/end 之间用浅色底，端点用主色）。"""
        if (start, end) == (self._range_start, self._range_end):
            return
        self._range_start = start
        self._range_end = end
        self._refresh_cell_styles()

    def _in_range(self, cell_date: date) -> bool:
        if self._range_start is None or self._range_end is None:
            return False
        return self._range_start < cell_date < self._range_end

    def _is_disabled(self, cell_date: date) -> bool:
        if self._disabled_date is not None:
            try:
                if self._disabled_date(cell_date):
                    return True
            except Exception:
                logger.warning("[Calendar] disabled_date 谓词异常", exc_info=True)
        return (self._min_date is not None and cell_date < self._min_date) or (
            self._max_date is not None and cell_date > self._max_date
        )

    def _refresh_cell_styles(self):
        for index in range(42):
            self._apply_cell_style(index)
        self.request_repaint()

    def set_selected(self, value: Optional[date]):
        if value == self._selected:
            return
        old = self._selected
        self._selected = value
        if old is not None and old in self._cell_index:
            self._apply_cell_style(self._cell_index[old])
        if value is not None and value in self._cell_index:
            self._apply_cell_style(self._cell_index[value])
        self.request_repaint()

    def set_view(self, year: int, month: int, *, notify: bool = True):
        if (year, month) == (self._view_year, self._view_month):
            return
        self._view_year = year
        self._view_month = month
        self._refresh()
        if notify and self._on_panel_change is not None:
            self._on_panel_change(date(year, month, 1), "month")

    def _prev_year(self, event=None):
        self.set_view(self._view_year - 1, self._view_month)

    def _next_year(self, event=None):
        self.set_view(self._view_year + 1, self._view_month)

    def _prev_month(self, event=None):
        if self._view_month == 1:
            self.set_view(self._view_year - 1, 12)
        else:
            self.set_view(self._view_year, self._view_month - 1)

    def _next_month(self, event=None):
        if self._view_month == 12:
            self.set_view(self._view_year + 1, 1)
        else:
            self.set_view(self._view_year, self._view_month + 1)

    # ==================== 单元格刷新 ====================

    def _refresh(self):
        weeks = calendar.Calendar(firstweekday=6).monthdayscalendar(self._view_year, self._view_month)
        flat_days = [day for week in weeks for day in week]
        self._cell_index = {}
        for index in range(42):
            day = flat_days[index] if index < len(flat_days) else 0
            if day == 0:
                self._cell_dates[index] = None
                self._cells[index].visible = False
            else:
                cell_date = date(self._view_year, self._view_month, day)
                self._cell_dates[index] = cell_date
                self._cell_index[cell_date] = index
                self._cells[index].visible = True
            self._apply_cell_style(index)
        self._title.text = f"{self._view_year}年{self._view_month:02d}月"

    def _apply_cell_style(self, index: int):
        t = theme_manager.current_theme
        cell = self._cells[index]
        text = self._cell_texts[index]
        cell_date = self._cell_dates[index]
        if cell_date is None:
            text.text = ""
            cell.bg_color = None
            cell.border_width = 0
            return
        text.text = str(cell_date.day)
        if self._selected == cell_date:
            cell.bg_color = t.primary
            cell.border_width = 0
            text.color = t.white
        elif self._is_disabled(cell_date):
            cell.bg_color = None
            cell.border_width = 0
            text.color = t.text_disabled
        elif cell_date == self._range_start or cell_date == self._range_end:
            cell.bg_color = t.primary
            cell.border_width = 0
            text.color = t.white
        elif self._in_range(cell_date):
            cell.bg_color = surface_colors(t).bg
            cell.border_width = 0
            text.color = t.text
        elif cell_date == self._today:
            cell.bg_color = None
            cell.border_color = t.primary
            cell.border_width = 1
            text.color = t.primary
        elif self._hovered == cell_date:
            cell.bg_color = t.fill_tertiary
            cell.border_width = 0
            text.color = t.text
        else:
            cell.bg_color = None
            cell.border_width = 0
            text.color = t.text

    # ==================== 事件 ====================

    def _handle_cell_click(self, index: int):
        cell_date = self._cell_dates[index]
        if cell_date is None or self._is_disabled(cell_date):
            return
        # 用户点击：先提交本地选中值，再通知一次
        self.set_selected(cell_date)
        if self._on_change is not None:
            self._on_change(cell_date)

    def _handle_cell_enter(self, index: int):
        cell_date = self._cell_dates[index]
        if cell_date is None or cell_date == self._hovered:
            return
        if self._is_disabled(cell_date):
            self.set_cursor(CursorType.ARROW)
            return
        old = self._hovered
        self._hovered = cell_date
        if old is not None and old in self._cell_index:
            self._apply_cell_style(self._cell_index[old])
        self._apply_cell_style(index)
        self.set_cursor(CursorType.HAND)

    def _handle_cell_leave(self, index: int):
        cell_date = self._cell_dates[index]
        if cell_date is None:
            return
        if self._hovered == cell_date:
            self._hovered = None
            self._apply_cell_style(index)
        self.set_cursor(CursorType.ARROW)

    # ==================== 主题 / 布局与渲染 ====================

    def _on_theme_changed(self, theme_name: str):
        t = theme_manager.current_theme
        self._title.font_size = t.font_size_lg
        for icon in (self._nav_prev_year, self._nav_prev_month, self._nav_next_month, self._nav_next_year):
            icon.color = t.text_secondary
        for label in self._weekday_labels:
            label.font_size = t.font_size_xs
            label.color = t.text_tertiary
        for text in self._cell_texts:
            text.font_size = t.font_size_lg
        self._refresh_cell_styles()
        self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (float(self.WIDTH), float(self.HEIGHT))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = max(constraints.min_width, min(float(self.WIDTH), constraints.max_width))
        self.height = max(constraints.min_height, min(float(self.HEIGHT), constraints.max_height))

        title_w, title_h = self._title.layout(BoxConstraints.loose(self.width - 2 * self.PAD, float(self.HEADER_H)))
        self._title.set_bounds_internal(
            (self.width - title_w) / 2,
            self.PAD + (self.HEADER_H - title_h) / 2,
            title_w,
            title_h,
        )

        nav_y = self.PAD + (self.HEADER_H - self.NAV_ICON_SIZE) / 2
        nav_size = float(self.NAV_ICON_SIZE)
        nav_left = float(self.PAD)
        for icon in (self._nav_prev_year, self._nav_prev_month):
            icon.layout(BoxConstraints.tight(nav_size, nav_size))
            icon.set_bounds_internal(nav_left, nav_y, nav_size, nav_size)
            nav_left += nav_size + 8
        nav_right = self.width - self.PAD - nav_size
        for icon in (self._nav_next_year, self._nav_next_month):
            icon.layout(BoxConstraints.tight(nav_size, nav_size))
            icon.set_bounds_internal(nav_right, nav_y, nav_size, nav_size)
            nav_right -= nav_size + 8

        weekday_y = self.PAD + self.HEADER_H
        for col, label in enumerate(self._weekday_labels):
            label_w, label_h = label.layout(BoxConstraints.loose(float(self.CELL_W), float(self.WEEKDAY_H)))
            label.set_bounds_internal(
                self.PAD + col * self.CELL_W + (self.CELL_W - label_w) / 2,
                weekday_y + (self.WEEKDAY_H - label_h) / 2,
                label_w,
                label_h,
            )

        grid_y = self.PAD + self.HEADER_H + self.WEEKDAY_H
        for index, cell in enumerate(self._cells):
            cell_w, cell_h = cell.layout(BoxConstraints.tight(float(self.CELL_SIZE), float(self.CELL_SIZE)))
            cell_x = self.PAD + (index % 7) * self.CELL_W + (self.CELL_W - self.CELL_SIZE) / 2
            cell_y = grid_y + (index // 7) * self.CELL_H + (self.CELL_H - self.CELL_SIZE) / 2
            cell.set_bounds_internal(cell_x, cell_y, cell_w, cell_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.paint(context)


__all__ = ["Calendar"]
