"""
时间列面板（TimePicker / DateTimePicker 共享内部组件）

结构：
TimePanel
└── _TimeColumn (时 / 分 / 秒 / AM-PM 各一列)
    └── ListView (可滚动选项列表)
        ├── Container + Text(选项 0)
        └── ...
"""

from typing import Callable, Dict, List, Optional, Tuple

from ...core.events import Event, EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..display import Text
from ..enums import ScrollbarMode
from ..layouts import Container, ListView

_UNIT_HOUR = "hour"
_UNIT_MINUTE = "minute"
_UNIT_SECOND = "second"
_UNIT_PERIOD = "period"


class TimeColumnSpec:
    """时间面板列描述：单位、候选值、初始选中值、可选显示标签。"""

    def __init__(
        self,
        unit: str,
        values: List[int],
        selected: int,
        labels: Optional[Dict[int, str]] = None,
    ):
        self.unit = unit
        self.values = values
        self.selected = selected
        self.labels = labels


class _TimeColumn(Container):
    """单列时间选项（时 / 分 / 秒 / AM-PM），点击选中，滚轮滚动。"""

    def __init__(
        self,
        unit: str,
        values: List[int],
        selected: int,
        on_pick: Callable[[str, int], None],
        on_scroll: Optional[Callable[[], None]],
        item_height: int,
        column_width: int,
        viewport_height: float,
        font_size: int,
        labels: Optional[Dict[int, str]] = None,
    ):
        super().__init__(width=column_width, height=int(viewport_height))

        # 纯内部状态（行构建依赖这些字段，super 后、构建行之前初始化）
        self._unit = unit
        self._values = list(values)
        self._labels = labels or {}
        self._selected = selected
        self._hovered_value: Optional[int] = None
        self._on_pick = on_pick
        self._on_scroll = on_scroll
        self._item_height = item_height
        self._column_width = column_width
        self._viewport_height = viewport_height
        self._font_size = font_size
        self._rows: Dict[int, Container] = {}
        self._texts: Dict[int, Text] = {}

        rows: List[Component] = [self._make_row(value) for value in self._values]
        self._list = ListView(
            children=rows,
            spacing=0,
            padding=0,
            scrollbar_mode=ScrollbarMode.THUMB_ONLY,
        )
        self.add_child(self._list)

        self._list.on(EventType.SCROLL, self._on_list_scroll)
        for value in self._values:
            self._apply_style(value)
        self._ensure_visible()

    @property
    def unit(self) -> str:
        return self._unit

    # ==================== 行构建与样式 ====================

    def _label_for(self, value: int) -> str:
        if value in self._labels:
            return self._labels[value]
        return f"{value:02d}"

    def _make_row(self, value: int) -> Container:
        text = Text(text=self._label_for(value), font_size=self._font_size, selectable=False)
        row = Container(
            child=text,
            width=self._column_width,
            height=self._item_height,
            alignment="center",
        )
        row.on(EventType.MOUSE_DOWN, self._make_pick_handler(value))
        row.on(EventType.MOUSE_ENTER, self._make_hover_handler(value))
        row.on(EventType.MOUSE_LEAVE, self._make_leave_handler())
        self._rows[value] = row
        self._texts[value] = text
        return row

    def _make_pick_handler(self, value: int) -> Callable[[Event], None]:
        def handler(event: Event) -> None:
            self._pick(value)

        return handler

    def _make_hover_handler(self, value: int) -> Callable[[Event], None]:
        def handler(event: Event) -> None:
            self._set_hovered(value)

        return handler

    def _make_leave_handler(self) -> Callable[[Event], None]:
        def handler(event: Event) -> None:
            self._set_hovered(None)

        return handler

    def _apply_style(self, value: int):
        row = self._rows.get(value)
        text = self._texts.get(value)
        if row is None or text is None:
            return
        t = theme_manager.current_theme
        if value == self._selected:
            row.bg_color = t.primary_light9
            text.color = t.primary
        elif value == self._hovered_value:
            row.bg_color = t.fill_tertiary
            text.color = t.text
        else:
            row.bg_color = None
            text.color = t.text

    def _set_hovered(self, value: Optional[int]):
        if self._hovered_value == value:
            return
        old = self._hovered_value
        self._hovered_value = value
        if old is not None:
            self._apply_style(old)
        if value is not None:
            self._apply_style(value)
        self.set_cursor(CursorType.HAND if value is not None else CursorType.ARROW)

    # ==================== 选中与滚动 ====================

    def _pick(self, value: int):
        self._on_pick(self._unit, value)

    def set_selected(self, value: int):
        if value not in self._rows or value == self._selected:
            return
        old = self._selected
        self._selected = value
        self._apply_style(old)
        self._apply_style(value)
        self._ensure_visible()

    def _ensure_visible(self):
        if self._selected not in self._rows:
            return
        index = self._values.index(self._selected)
        item_h = float(self._item_height)
        viewport = float(self._list.height or self._viewport_height)
        content = len(self._values) * item_h
        target = index * item_h - max(0.0, (viewport - item_h) / 2)
        self._list.scroll_offset = max(0.0, min(target, max(0.0, content - viewport)))

    def _on_list_scroll(self, event):
        if self._on_scroll is not None:
            self._on_scroll()


class TimePanel(Component):
    """时间列面板：Row 语义的多列组合（手动定位，浮层内使用）。"""

    def __init__(
        self,
        columns: List[TimeColumnSpec],
        on_pick: Callable[[str, int], None],
        item_height: int,
        column_width: int,
        font_size: int,
        viewport_height: float,
        on_scroll: Optional[Callable[[], None]] = None,
    ):
        super().__init__()
        self._column_width = column_width
        self._viewport_height = viewport_height
        self._columns: List[_TimeColumn] = []
        for spec in columns:
            column = _TimeColumn(
                unit=spec.unit,
                values=spec.values,
                selected=spec.selected,
                labels=spec.labels,
                on_pick=on_pick,
                on_scroll=on_scroll,
                item_height=item_height,
                column_width=column_width,
                viewport_height=viewport_height,
                font_size=font_size,
            )
            self._columns.append(column)
            self.add_child(column)

    @property
    def columns(self) -> List[_TimeColumn]:
        return self._columns

    def set_selection(self, selection: Dict[str, int]):
        for column in self._columns:
            if column.unit in selection:
                column.set_selected(selection[column.unit])

    def get_preferred_size(self) -> Tuple[float, float]:
        return (float(len(self._columns) * self._column_width), float(self._viewport_height))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        total_w = float(len(self._columns) * self._column_width)
        self.width = max(constraints.min_width, min(total_w, constraints.max_width))
        self.height = max(constraints.min_height, min(float(self._viewport_height), constraints.max_height))
        x = 0.0
        for column in self._columns:
            column.layout(BoxConstraints.tight(float(self._column_width), self.height))
            column.set_bounds_internal(x, 0, float(self._column_width), self.height)
            x += self._column_width
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.paint(context)
