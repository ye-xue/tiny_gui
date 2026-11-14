"""
DatePicker 日期选择器组件

- 触发器 + 浮层月历面板（复用公开 Calendar，年月切换 / 选中 / today 标记）
- 支持 format 参数（YYYY-MM-DD / YYYY/MM/DD 等，兼容 strftime 原生格式）
- 选中日期即时提交并关闭面板；点击面板外 / Esc / 失焦关闭
"""

from datetime import date as dt_date
from datetime import datetime
from typing import Callable, Optional, Tuple, Union, cast

from ...theme import theme_manager
from ..core import Component
from ..display.icon import Icon
from ..display.icons import Calendar as CalendarIcon
from ..enums import ComponentSize
from ._calendar_panel import Calendar
from ._picker_base import _BasePicker


class DatePicker(_BasePicker):
    """日期选择器组件。

    特性：
    - 月历面板（年月切换、选中高亮、今天标记、hover 反馈）
    - format 决定显示与解析格式（默认 "YYYY-MM-DD"）
    - size 三档、height / font_size 覆盖、placeholder、enabled
    - 选中日期即时提交并关闭面板

    用法：
        DatePicker(on_change=lambda d: print(d))
        DatePicker(value="2024-06-15", on_change=lambda d: print(d))
    """

    _metrics_component = "DatePicker"

    _selected_date: Optional[dt_date]
    _calendar_panel: Optional[Calendar]
    _view_year: int
    _view_month: int

    def __init__(
        self,
        value: str = "",
        placeholder: str = "选择日期",
        format: str = "YYYY-MM-DD",
        on_change: Optional[Callable[[str], None]] = None,
        disabled: bool = False,
        read_only: bool = False,
        allow_clear: bool = True,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        height: Optional[int] = None,
        font_size: Optional[int] = None,
        disabled_date: Optional[Callable[[dt_date], bool]] = None,
        **kwargs,
    ):
        """
        Args:
            value: 日期字符串（默认格式 "YYYY-MM-DD"，空字符串表示未选择）
            placeholder: 占位提示文本
            format: 显示格式（antd 风格 token：YYYY/MM/DD，兼容 strftime 原生格式）
            on_change: 日期变化回调，参数为格式化后的日期字符串
            disabled: 是否禁用
            read_only: 触发器只读（禁止键入；仍可通过面板选择）
            allow_clear: 有值时 hover / 面板展开显示清空按钮（默认 True）
            size: 组件尺寸（ComponentSize 或 small/default/large）
            height: 触发器高度（None 使用 size 档位默认值）
            font_size: 字体大小（None 使用 size 档位默认值）
            disabled_date: 禁用日期谓词 ``fn(date) -> bool``（None 不禁用）
        """
        # 例外：_selected_date/_view_year/_view_month 在 super() 期间由基类 _build_trigger → _state_value
        # 与 value setter → _set_parsed 读写（虚拟钩子在基类初始化中被调用），必须前置初始化
        today = dt_date.today()
        self._selected_date = None
        self._view_year = today.year
        self._view_month = today.month

        super().__init__(size=size, height=height, font_size=font_size, disabled=disabled, read_only=read_only, allow_clear=allow_clear, **kwargs)

        # 面板引用（纯内部状态）
        self._calendar_panel = None
        self._disabled_date = disabled_date
        # format setter 依赖字段（相等性守卫读取 _format），super 后、setter 前初始化
        self._format = "YYYY-MM-DD"
        self._strftime = "%Y-%m-%d"
        self._on_change = on_change
        self.placeholder = placeholder
        self.format = format
        self.value = value

    # ==================== 值处理钩子 ====================

    def _state_value(self) -> Optional[dt_date]:
        return self._selected_date

    def _value_fallbacks(self) -> Tuple[str, ...]:
        return ("%Y-%m-%d",)

    def _set_parsed(self, parsed: datetime):
        self._selected_date = parsed.date()
        self._view_year = parsed.year
        self._view_month = parsed.month

    def _clear_state(self):
        self._selected_date = None

    def _capture_state(self) -> object:
        return (self._selected_date, self._view_year, self._view_month)

    def _restore_state(self, snapshot: object):
        selected, view_year, view_month = cast(Tuple[Optional[dt_date], int, int], snapshot)
        self._selected_date = selected
        self._view_year = view_year
        self._view_month = view_month

    def _sync_panel_state(self):
        """把键入值实时同步到已打开月历（切换浏览月份 + 更新选中高亮）。"""
        panel = self._calendar_panel
        if panel is None:
            return
        if self._selected_date is not None:
            panel.set_view(self._view_year, self._view_month)
        panel.set_selected(self._selected_date)

    # ==================== 面板钩子 ====================

    def _trigger_width(self) -> float:
        return 240.0

    def _build_trigger_icon(self) -> Icon:
        return CalendarIcon(size=14, color=theme_manager.current_theme.text_quaternary)

    def _build_panel(self) -> Component:
        self._calendar_panel = Calendar(
            value=self._selected_date,
            year=self._view_year,
            month=self._view_month,
            on_change=self._on_date_pick,
            on_panel_change=self._on_panel_change,
            disabled_date=self._disabled_date,
        )
        return self._calendar_panel

    @property
    def disabled_date(self) -> Optional[Callable[[dt_date], bool]]:
        """禁用日期谓词（None 不禁用）。"""
        return self._disabled_date

    @disabled_date.setter
    def disabled_date(self, value: Optional[Callable[[dt_date], bool]]):
        if self._disabled_date == value:
            return
        self._disabled_date = value
        if self._calendar_panel is not None:
            self._calendar_panel.disabled_date = value

    def _on_panel_closed(self):
        self._calendar_panel = None

    def _on_panel_change(self, view_date, mode: str):
        """记忆面板浏览的年月（关闭再打开时保持，与旧版行为一致）。"""
        self._view_year = view_date.year
        self._view_month = view_date.month

    def _on_date_pick(self, day: dt_date):
        self._selected_date = day
        self._view_year = day.year
        self._view_month = day.month
        # 面板选择覆盖未提交的键入草稿
        self._sync_trigger(force_text=True)
        self._hide_panel()
        self.request_repaint()
        if self._on_change is not None:
            self._on_change(self.value)
