"""
DateTimePicker 日期时间选择器组件

- 触发器 + 浮层面板（左日历 + 右时间列）
- format 参数同时决定日期与时间部分的显示格式
- 选日期 / 选时间均即时提交并触发 on_change
"""

from datetime import date as dt_date
from datetime import datetime
from typing import Callable, Optional, Tuple, Union, cast

from ..core import Component
from ..enums import ComponentSize, CrossAxisAlignment, MainAxisSize
from ..layouts import Row
from ._calendar_panel import CalendarPanel
from ._time_panel import TimePanel
from .timepicker import _TimePickerBase


class DateTimePicker(_TimePickerBase):
    """日期时间选择器组件。

    特性：
    - 面板左侧月历（年月切换 / 选中高亮 / 今天标记），右侧可滚动时间列
    - format 同时控制日期时间显示与时间列组成（含 ss 显示秒列，含 A 显示 AM-PM 列）
    - 选日期与选时间均即时提交；点击面板外 / Esc / 失焦关闭
    - size 三档、placeholder、enabled

    用法：
        DateTimePicker(on_change=lambda v: print(v))
        DateTimePicker(value="2024-06-15 13:45:30")
        DateTimePicker(format="YYYY-MM-DD HH:mm", value="2024-06-15 13:45")
    """

    _selected: Optional[datetime]
    _draft: Optional[datetime]
    _calendar_panel: Optional[CalendarPanel]
    _time_panel: Optional[TimePanel]
    _view_year: int
    _view_month: int

    def __init__(
        self,
        value: str = "",
        placeholder: str = "选择日期时间",
        format: str = "YYYY-MM-DD HH:mm:ss",
        on_change: Optional[Callable[[str], None]] = None,
        enabled: bool = True,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        height: Optional[int] = None,
        font_size: Optional[int] = None,
        hour_step: int = 1,
        minute_step: int = 1,
        second_step: int = 1,
        **kwargs,
    ):
        """
        Args:
            value: 日期时间字符串（默认格式 "YYYY-MM-DD HH:mm:ss"，空字符串表示未选择）
            placeholder: 占位提示文本
            format: 显示格式（antd 风格 token：YYYY/MM/DD/HH/hh/mm/ss/A）
            on_change: 值变化回调，参数为格式化后的日期时间字符串
            enabled: 是否启用
            size: 组件尺寸（ComponentSize 或 small/default/large）
            height: 触发器高度（None 使用 size 档位默认值）
            font_size: 字体大小（None 使用 size 档位默认值）
            hour_step: 小时列步长（默认 1）
            minute_step: 分钟列步长（默认 1）
            second_step: 秒列步长（默认 1）
        """
        # 例外：_selected/_draft/_view_year/_view_month 在 super() 期间由基类 _build_trigger → _state_value
        # 与 value setter → _set_parsed/_clear_state 读写（虚拟钩子在基类初始化中被调用），必须前置初始化
        today = dt_date.today()
        self._selected = None
        self._draft = None
        self._view_year = today.year
        self._view_month = today.month

        super().__init__(
            value=value,
            placeholder=placeholder,
            format=format,
            on_change=on_change,
            enabled=enabled,
            size=size,
            height=height,
            font_size=font_size,
            hour_step=hour_step,
            minute_step=minute_step,
            second_step=second_step,
            **kwargs,
        )

        # 面板引用（纯内部状态）
        self._calendar_panel = None
        self._time_panel = None

    # ==================== 值处理钩子 ====================

    def _state_value(self) -> Optional[datetime]:
        return self._selected

    def _value_fallbacks(self) -> Tuple[str, ...]:
        return ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d")

    def _set_parsed(self, parsed: datetime):
        self._selected = parsed
        self._draft = parsed
        self._view_year = parsed.year
        self._view_month = parsed.month

    def _clear_state(self):
        self._selected = None
        self._draft = None

    def _capture_state(self) -> object:
        return (self._selected, self._draft, self._view_year, self._view_month)

    def _restore_state(self, snapshot: object):
        selected, draft, view_year, view_month = cast(
            Tuple[Optional[datetime], Optional[datetime], int, int], snapshot
        )
        self._selected = selected
        self._draft = draft
        self._view_year = view_year
        self._view_month = view_month

    def _sync_panel_state(self):
        """把键入值实时同步到已打开的日历 + 时间列。"""
        if self._calendar_panel is not None:
            if self._draft is not None:
                self._calendar_panel.set_view(self._view_year, self._view_month)
            self._calendar_panel.set_selected(self._draft.date() if self._draft is not None else None)
        if self._time_panel is not None:
            self._time_panel.set_selection(self._time_selection(self._current_base()))

    # ==================== 面板钩子 ====================

    def _trigger_width(self) -> float:
        return 240.0

    def _current_base(self) -> datetime:
        return self._draft or self._selected or datetime.now()

    def _panel_viewport_height(self) -> float:
        return float(CalendarPanel.HEIGHT - 2 * CalendarPanel.PAD)

    def _build_panel(self) -> Component:
        base = self._current_base()
        self._calendar_panel = CalendarPanel(
            year=self._view_year,
            month=self._view_month,
            selected=self._draft.date() if self._draft is not None else None,
            on_select=self._on_date_pick,
            on_view_change=self._on_view_change,
        )
        self._time_panel = TimePanel(
            columns=self._build_time_columns(base),
            on_pick=self._on_time_pick,
            item_height=self.effective_item_height,
            column_width=self.effective_column_width,
            font_size=self.effective_font_size,
            viewport_height=self._panel_viewport_height(),
        )
        return Row(
            children=[self._calendar_panel, self._time_panel],
            spacing=0,
            padding=0,
            main_axis_size=MainAxisSize.MIN,
            cross_axis_align=CrossAxisAlignment.START,
        )

    def _on_panel_closed(self):
        self._calendar_panel = None
        self._time_panel = None

    def _on_view_change(self, year: int, month: int):
        """记忆面板浏览的年月（关闭再打开时保持）。"""
        self._view_year = year
        self._view_month = month

    def _notify_change(self):
        # 面板选择覆盖未提交的键入草稿
        self._sync_trigger(force_text=True)
        self.request_layout()
        self.request_repaint()
        if self._on_change is not None:
            self._on_change(self.value)

    def _on_date_pick(self, day: dt_date):
        base = self._current_base()
        updated = datetime.combine(day, base.time())
        self._draft = updated
        self._selected = updated
        self._view_year = day.year
        self._view_month = day.month
        if self._calendar_panel is not None:
            self._calendar_panel.set_selected(day)
        self._notify_change()

    def _on_time_pick(self, unit: str, picked: int):
        updated = self._apply_time_pick(self._current_base(), unit, picked)
        self._draft = updated
        self._selected = updated
        if self._time_panel is not None:
            self._time_panel.set_selection(self._time_selection(updated))
        self._notify_change()
