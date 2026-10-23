"""
DatePicker 日期选择器组件

- 触发器 + 浮层月历面板（复用内部 CalendarPanel，年月切换 / 选中 / today 标记）
- 支持 format 参数（YYYY-MM-DD / YYYY/MM/DD 等，兼容 strftime 原生格式）
- 选中日期即时提交并关闭面板；点击面板外 / Esc / 失焦关闭
"""

from datetime import date as dt_date
from datetime import datetime
from typing import Callable, Optional, Tuple, Union

from ...theme import theme_manager
from ..core import Component
from ..display.icon import Icon
from ..display.icons import Calendar
from ..enums import ComponentSize
from ._calendar_panel import CalendarPanel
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

    _selected_date: Optional[dt_date]
    _calendar_panel: Optional[CalendarPanel]
    _view_year: int
    _view_month: int

    def __init__(
        self,
        value: str = "",
        placeholder: str = "选择日期",
        format: str = "YYYY-MM-DD",
        on_change: Optional[Callable[[str], None]] = None,
        enabled: bool = True,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        height: Optional[int] = None,
        font_size: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            value: 日期字符串（默认格式 "YYYY-MM-DD"，空字符串表示未选择）
            placeholder: 占位提示文本
            format: 显示格式（antd 风格 token：YYYY/MM/DD，兼容 strftime 原生格式）
            on_change: 日期变化回调，参数为格式化后的日期字符串
            enabled: 是否启用
            size: 组件尺寸（ComponentSize 或 small/default/large）
            height: 触发器高度（None 使用 size 档位默认值）
            font_size: 字体大小（None 使用 size 档位默认值）
        """
        # 例外：_selected_date/_view_year/_view_month 在 super() 期间由基类 _build_trigger → _state_value
        # 与 value setter → _set_parsed 读写（虚拟钩子在基类初始化中被调用），必须前置初始化
        today = dt_date.today()
        self._selected_date = None
        self._view_year = today.year
        self._view_month = today.month

        super().__init__(size=size, height=height, font_size=font_size, enabled=enabled, **kwargs)

        # 面板引用（纯内部状态）
        self._calendar_panel = None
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

    @property
    def effective_input_h(self) -> int:
        """最终生效的输入框高度（保留旧属性名，等价于 effective_height）。"""
        return self.effective_height

    # ==================== 面板钩子 ====================

    def _trigger_width(self) -> float:
        return 240.0

    def _build_trigger_icon(self) -> Icon:
        return Calendar(size=14, color=theme_manager.current_theme.text_quaternary)

    def _panel_size(self) -> Tuple[float, float]:
        return (float(CalendarPanel.WIDTH), float(CalendarPanel.HEIGHT))

    def _build_panel(self) -> Component:
        self._calendar_panel = CalendarPanel(
            year=self._view_year,
            month=self._view_month,
            selected=self._selected_date,
            on_select=self._on_date_pick,
            on_view_change=self._on_view_change,
        )
        return self._calendar_panel

    def _on_panel_closed(self):
        self._calendar_panel = None

    def _on_view_change(self, year: int, month: int):
        """记忆面板浏览的年月（关闭再打开时保持，与旧版行为一致）。"""
        self._view_year = year
        self._view_month = month

    def _on_date_pick(self, day: dt_date):
        self._selected_date = day
        self._view_year = day.year
        self._view_month = day.month
        self._sync_trigger()
        self._hide_panel()
        self.request_repaint()
        if self._on_change is not None:
            self._on_change(self.value)
