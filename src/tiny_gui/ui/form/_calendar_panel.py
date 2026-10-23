"""
日历面板（DateTimePicker 内部组件）

结构：
CalendarPanel
├── DoubleLeft / Left / Right / DoubleRight（年月切换）
├── Text（标题：YYYY年MM月）
├── 7 × Text（星期表头）
└── 6 × 7 × Container（日期单元格，容器内 Text）
"""

import calendar
from datetime import date
from typing import Callable, Dict, List, Optional, Tuple

from ...core.events import Event, EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..display import Text
from ..display.icons import DoubleLeft, DoubleRight, Left, Right
from ..layouts import Container

_WEEKDAY_LABELS = ["日", "一", "二", "三", "四", "五", "六"]


class CalendarPanel(Component):
    """月历面板：年月切换、日期选中、今天标记、hover 高亮。"""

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
        year: int,
        month: int,
        selected: Optional[date] = None,
        on_select: Optional[Callable[[date], None]] = None,
        today: Optional[date] = None,
        on_view_change: Optional[Callable[[int, int], None]] = None,
    ):
        super().__init__()
        t = theme_manager.current_theme
        self._view_year = year
        self._view_month = month
        self._selected = selected
        self._on_select = on_select
        self._on_view_change = on_view_change
        self._today = today if today is not None else date.today()
        self._hovered: Optional[date] = None
        self._cell_dates: List[Optional[date]] = [None] * 42
        self._cell_index: Dict[date, int] = {}

        self._title = Text(
            text="",
            font_size=t.font_size_lg,
            bold=True,
            selectable=False,
        )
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
    def view_year(self) -> int:
        return self._view_year

    @property
    def view_month(self) -> int:
        return self._view_month

    @property
    def selected(self) -> Optional[date]:
        return self._selected

    def set_selected(self, value: Optional[date]):
        if value == self._selected:
            return
        old = self._selected
        self._selected = value
        if old is not None and old in self._cell_index:
            self._apply_cell_style(self._cell_index[old])
        if value is not None and value in self._cell_index:
            self._apply_cell_style(self._cell_index[value])

    def set_view(self, year: int, month: int):
        if (year, month) == (self._view_year, self._view_month):
            return
        self._view_year = year
        self._view_month = month
        self._refresh()
        if self._on_view_change is not None:
            self._on_view_change(year, month)

    def _prev_year(self):
        self.set_view(self._view_year - 1, self._view_month)

    def _next_year(self):
        self.set_view(self._view_year + 1, self._view_month)

    def _prev_month(self):
        if self._view_month == 1:
            self.set_view(self._view_year - 1, 12)
        else:
            self.set_view(self._view_year, self._view_month - 1)

    def _next_month(self):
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
        if cell_date is not None and self._on_select is not None:
            self._on_select(cell_date)

    def _handle_cell_enter(self, index: int):
        cell_date = self._cell_dates[index]
        if cell_date is None or cell_date == self._hovered:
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

    # ==================== 布局与渲染 ====================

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
