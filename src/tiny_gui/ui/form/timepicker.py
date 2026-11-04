"""
TimePicker 时间选择器组件

- 触发器 + 浮层时间列面板（时 / 分 / 秒 / AM-PM）
- 支持 format 参数（HH:mm:ss / HH:mm / hh:mm A）决定面板列与显示格式
- 点击列选项即时提交并触发 on_change；点击面板外 / Esc / 失焦关闭
"""

from datetime import date as dt_date
from datetime import datetime
from datetime import time as dt_time
from typing import Callable, Dict, List, Optional, Tuple, Union, cast

from ..core import Component
from ..enums import ComponentSize
from ._picker_base import _BasePicker
from ._time_panel import TimeColumnSpec, TimePanel

_TIME_ANCHOR = dt_date(2000, 1, 1)


class _TimePickerBase(_BasePicker):
    """时间部分共享基类：格式列标志 / 步长 / 面板列构建与取值。"""

    # 在 _TimePickerBase.__init__ 中、super() 之后初始化（setter 赋值前）
    _show_seconds: bool
    _use_12h: bool
    _show_period: bool
    _hour_step: int
    _minute_step: int
    _second_step: int

    def __init__(
        self,
        value: str = "",
        placeholder: str = "",
        format: str = "HH:mm:ss",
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
        super().__init__(size=size, height=height, font_size=font_size, enabled=enabled, **kwargs)

        # 手写 property 依赖字段（super 后、第一次 setter 赋值前初始化）：
        # format setter 有相等性守卫，并据 _strftime 计算时间列标志；步长 setter 有相等性守卫
        self._format = "HH:mm:ss"
        self._strftime = "%H:%M:%S"
        self._show_seconds = True
        self._use_12h = False
        self._show_period = False
        self._hour_step = 1
        self._minute_step = 1
        self._second_step = 1
        self._on_change = on_change

        # property 参数走 setter
        self.placeholder = placeholder
        self.format = format
        self.hour_step = hour_step
        self.minute_step = minute_step
        self.second_step = second_step
        self.value = value

    # ==================== 格式与步长 ====================

    def _on_format_changed(self):
        """format 变化后重算时间列组成标志（由 _BasePicker.format setter 调用）。"""
        self._show_seconds = "%S" in self._strftime
        self._use_12h = "%I" in self._strftime
        self._show_period = "%p" in self._strftime

    @property
    def hour_step(self) -> int:
        return self._hour_step

    @hour_step.setter
    def hour_step(self, value: int):
        converted = max(1, int(value))
        if self._hour_step == converted:
            return
        self._hour_step = converted
        if self._panel_visible:
            self._rebuild_panel()

    @property
    def minute_step(self) -> int:
        return self._minute_step

    @minute_step.setter
    def minute_step(self, value: int):
        converted = max(1, int(value))
        if self._minute_step == converted:
            return
        self._minute_step = converted
        if self._panel_visible:
            self._rebuild_panel()

    @property
    def second_step(self) -> int:
        return self._second_step

    @second_step.setter
    def second_step(self, value: int):
        converted = max(1, int(value))
        if self._second_step == converted:
            return
        self._second_step = converted
        if self._panel_visible:
            self._rebuild_panel()

    # ==================== 时间面板共享逻辑 ====================

    def _build_time_columns(self, base: datetime) -> List[TimeColumnSpec]:
        columns: List[TimeColumnSpec] = []
        if self._use_12h:
            columns.append(
                TimeColumnSpec("hour", list(range(1, 13, self._hour_step)), base.hour % 12 or 12)
            )
        else:
            columns.append(TimeColumnSpec("hour", list(range(0, 24, self._hour_step)), base.hour))
        columns.append(TimeColumnSpec("minute", list(range(0, 60, self._minute_step)), base.minute))
        if self._show_seconds:
            columns.append(TimeColumnSpec("second", list(range(0, 60, self._second_step)), base.second))
        if self._show_period:
            columns.append(
                TimeColumnSpec("period", [0, 1], 0 if base.hour < 12 else 1, labels={0: "AM", 1: "PM"})
            )
        return columns

    def _apply_time_pick(self, base: datetime, unit: str, picked: int) -> datetime:
        if unit == "hour":
            if self._use_12h:
                period = 1 if base.hour >= 12 else 0
                hour = (picked % 12) + (12 if period else 0)
            else:
                hour = picked
            return base.replace(hour=hour)
        if unit == "minute":
            return base.replace(minute=picked)
        if unit == "second":
            return base.replace(second=picked)
        if unit == "period":
            hour12 = base.hour % 12
            return base.replace(hour=hour12 + (12 if picked == 1 else 0))
        return base

    def _time_selection(self, base: datetime) -> Dict[str, int]:
        selection: Dict[str, int] = {"minute": base.minute}
        if self._use_12h:
            selection["hour"] = base.hour % 12 or 12
        else:
            selection["hour"] = base.hour
        if self._show_seconds:
            selection["second"] = base.second
        if self._show_period:
            selection["period"] = 0 if base.hour < 12 else 1
        return selection

class TimePicker(_TimePickerBase):
    """时间选择器组件。

    特性：
    - 可滚动时间列（时 / 分 / 秒 / AM-PM），点击即提交
    - format 决定显示格式与面板列（HH:mm:ss / HH:mm / hh:mm A 等）
    - hour_step / minute_step / second_step 自定义候选步长
    - size 三档、placeholder、enabled

    用法：
        TimePicker(on_change=lambda v: print(v))
        TimePicker(value="13:45:30", format="HH:mm:ss")
        TimePicker(value="01:45 PM", format="hh:mm A")
    """

    VISIBLE_ITEMS = 6

    _selected_time: Optional[dt_time]
    _draft_time: Optional[dt_time]
    _time_panel: Optional[TimePanel]

    def __init__(
        self,
        value: str = "",
        placeholder: str = "选择时间",
        format: str = "HH:mm:ss",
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
            value: 时间字符串（默认格式 "HH:mm:ss"，空字符串表示未选择）
            placeholder: 占位提示文本
            format: 显示格式（antd 风格 token：HH/hh/mm/ss/A），决定面板显示哪些列
            on_change: 时间变化回调，参数为格式化后的时间字符串
            enabled: 是否启用
            size: 组件尺寸（ComponentSize 或 small/default/large）
            height: 触发器高度（None 使用 size 档位默认值）
            font_size: 字体大小（None 使用 size 档位默认值）
            hour_step: 小时列步长（默认 1）
            minute_step: 分钟列步长（默认 1）
            second_step: 秒列步长（默认 1）
        """
        # 例外：_selected_time/_draft_time 在 super() 期间由基类 _build_trigger → _state_value
        # 与 value setter → _set_parsed/_clear_state 读写（虚拟钩子在基类初始化中被调用），必须前置初始化
        self._selected_time = None
        self._draft_time = None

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
        self._time_panel = None

    # ==================== 值处理钩子 ====================

    def _state_value(self) -> Optional[dt_time]:
        return self._selected_time

    def _value_fallbacks(self) -> Tuple[str, ...]:
        return ("%H:%M:%S", "%H:%M")

    def _set_parsed(self, parsed: datetime):
        self._selected_time = parsed.time()
        self._draft_time = self._selected_time

    def _clear_state(self):
        self._selected_time = None
        self._draft_time = None

    def _capture_state(self) -> object:
        return (self._selected_time, self._draft_time)

    def _restore_state(self, snapshot: object):
        selected, draft = cast(Tuple[Optional[dt_time], Optional[dt_time]], snapshot)
        self._selected_time = selected
        self._draft_time = draft

    def _sync_panel_state(self):
        """把键入值实时同步到已打开时间列（选中项 + 滚动到可见）。"""
        if self._time_panel is None:
            return
        self._time_panel.set_selection(self._time_selection(self._current_base()))

    # ==================== 面板钩子 ====================

    def _trigger_width(self) -> float:
        return 180.0

    def _current_base(self) -> datetime:
        base_time = self._draft_time or self._selected_time or datetime.now().time()
        return datetime.combine(_TIME_ANCHOR, base_time)

    def _panel_viewport_height(self) -> float:
        return float(self.effective_item_height * self.VISIBLE_ITEMS)

    def _build_panel(self) -> Component:
        base = self._current_base()
        self._time_panel = TimePanel(
            columns=self._build_time_columns(base),
            on_pick=self._on_time_pick,
            item_height=self.effective_item_height,
            column_width=self.effective_column_width,
            font_size=self.effective_font_size,
            viewport_height=self._panel_viewport_height(),
        )
        return self._time_panel

    def _on_panel_closed(self):
        self._time_panel = None

    def _on_time_pick(self, unit: str, picked: int):
        updated = self._apply_time_pick(self._current_base(), unit, picked)
        self._draft_time = updated.time()
        self._selected_time = updated.time()
        # 面板选择覆盖未提交的键入草稿
        self._sync_trigger(force_text=True)
        if self._time_panel is not None:
            self._time_panel.set_selection(self._time_selection(updated))
        self.request_layout()
        self.request_repaint()
        if self._on_change is not None:
            self._on_change(self.value)
