"""
选择器组件共享基类

为 TimePicker / DateTimePicker 提供：
- 触发器（Container + Text + 图标）构建与同步
- 全窗口浮层面板的生命周期管理（浮层栈注册 / 外点关闭 / Esc 关闭）
- size 三档 → 主题 token 映射（动态构建，遵循 §6）
- antd/Java 风格格式 token 与 Python strftime 的双向转换工具
"""

import re
from datetime import date as dt_date
from datetime import datetime
from datetime import time as dt_time
from typing import Dict, Optional, Sequence, Tuple, Union

from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import picker_metrics
from ..core import BoxConstraints, Component
from ..display import Text
from ..display.icon import Icon
from ..display.icons import ClockCircle
from ..enums import ComponentSize
from ..layouts import Container, Expanded, Row, SizedBox

# ==================== 格式 token 工具（antd/Java 风格） ====================

_FORMAT_TOKEN_RE = re.compile(r"YYYY|YY|MM|DD|HH|hh|mm|ss|A|a|H|h|m|s|M|D")

_TOKEN_TO_STRFTIME: Dict[str, str] = {
    "YYYY": "%Y",
    "YY": "%y",
    "MM": "%m",
    "M": "%m",
    "DD": "%d",
    "D": "%d",
    "HH": "%H",
    "H": "%H",
    "hh": "%I",
    "h": "%I",
    "mm": "%M",
    "m": "%M",
    "ss": "%S",
    "s": "%S",
    "A": "%p",
    "a": "%p",
}


def format_to_strftime(fmt: str) -> str:
    """antd 风格日期时间格式 → Python strftime 格式。

    已含 ``%`` 的格式视为 strftime 原生格式直接返回（兼容旧用法）；
    未识别的字符（分隔符、字面文本）原样保留。单次正则替换避免
    ``MM`` → ``%m`` 后被再次匹配为 ``m`` 的二次转换问题。
    """
    if "%" in fmt:
        return fmt
    return _FORMAT_TOKEN_RE.sub(lambda match: _TOKEN_TO_STRFTIME[match.group()], fmt)


def parse_with_format(text: str, fmt: str, fallbacks: Sequence[str] = ()) -> Optional[datetime]:
    """按 format（含回退格式）解析日期时间字符串，全部失败返回 None。"""
    value = text.strip()
    if not value:
        return None
    for pattern in (format_to_strftime(fmt), *fallbacks):
        try:
            return datetime.strptime(value, pattern)
        except ValueError:
            continue
    return None


class _PickerOverlay(Component):
    """选择器全窗口浮层：渲染并命中面板，点击面板外关闭。"""

    def __init__(self, picker: "_BasePicker"):
        super().__init__()
        self._picker = picker
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _handle_mouse_down(self, event):
        picker = self._picker
        if not picker._panel_visible:
            return
        panel = picker._panel
        if panel is not None and hasattr(event, "mouse") and event.mouse:
            panel_x = event.mouse.x - panel.offset_x
            panel_y = event.mouse.y - panel.offset_y
            if panel.contains_point(panel_x, panel_y):
                return
        picker._hide_panel()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        root = self._picker.get_root_window()
        if root is not None:
            self.width = root.width
            self.height = root.height
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        panel = self._picker._panel
        if self._picker._panel_visible and panel is not None:
            panel.paint(context)

    def find_component_at(self, x: float, y: float):
        if not self._picker._panel_visible:
            return None
        panel = self._picker._panel
        if panel is not None:
            panel_x = x - panel.offset_x
            panel_y = y - panel.offset_y
            if panel.contains_point(panel_x, panel_y):
                return panel.find_component_at(panel_x, panel_y) or panel
        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return self._picker._panel_visible


class _BasePicker(Component):
    """DatePicker / TimePicker / DateTimePicker 共享基类。

    提供：触发器 + 浮层面板 + size 档位 + 统一的 format/value 解析管线。
    """

    GAP = 4
    PANEL_MARGIN = 4

    # 手写 property / 方法依赖的字段（类级注解供 mypy 推断）
    _size: ComponentSize
    _font_size: Optional[int]
    _format: str
    _strftime: str
    _placeholder: str
    _panel_visible: bool
    _panel: Optional[Container]
    _overlay: Optional[_PickerOverlay]
    _trigger: Optional[Container]
    _trigger_text: Optional[Text]
    _hovered: bool

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        self._sync_trigger()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        if self._font_size == value:
            return
        self._font_size = value
        self._sync_trigger()

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        if self._enabled == value:
            return
        self._enabled = value
        self._sync_trigger()

    @property
    def effective_height(self) -> int:
        """最终生效的触发器高度（用户值优先于 size 档位默认值，§17）。"""
        if self.preferred_height is not None:
            return int(self.preferred_height)
        return picker_metrics(self._size)["height"]

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return picker_metrics(self._size)["font_size"]

    @property
    def effective_item_height(self) -> int:
        """最终生效的面板行高（size 档位默认值）。"""
        return picker_metrics(self._size)["option_height"]

    @property
    def effective_column_width(self) -> int:
        """最终生效的时间列宽（size 档位默认值）。"""
        return picker_metrics(self._size)["column_width"]

    @property
    def panel_visible(self) -> bool:
        return self._panel_visible

    @property
    def placeholder(self) -> str:
        return self._placeholder

    @placeholder.setter
    def placeholder(self, value: str):
        if self._placeholder == value:
            return
        self._placeholder = value
        self._sync_trigger()

    @property
    def format(self) -> str:
        return self._format

    @format.setter
    def format(self, value: str):
        if self._format == value:
            return
        self._format = value
        self._strftime = format_to_strftime(value)
        self._on_format_changed()
        self._sync_trigger()
        if self._panel_visible:
            self._rebuild_panel()

    @property
    def value(self) -> str:
        return self._format_state()

    @value.setter
    def value(self, val: str):
        if not val:
            self._clear_state()
        else:
            parsed = parse_with_format(str(val), self._format, fallbacks=self._value_fallbacks())
            if parsed is not None:
                self._set_parsed(parsed)
        self._sync_trigger()
        if self._panel_visible:
            self._rebuild_panel()

    def __init__(
        self,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        height: Optional[int] = None,
        font_size: Optional[int] = None,
        enabled: bool = True,
        **kwargs,
    ):
        super().__init__(**kwargs)

        # 手写 property 依赖字段（super 后、第一次 setter 赋值前初始化）：
        # size/font_size setter 有相等性守卫，且 _build_trigger → effective_* 会读取
        self._size = ComponentSize.DEFAULT
        self._font_size = None
        # placeholder setter 有相等性守卫，_build_trigger → _get_display_text 会读取
        self._placeholder = ""
        # 面板/触发器内部状态（无 property）
        self._panel_visible = False
        self._panel = None
        self._overlay = None
        self._trigger = None
        self._trigger_text = None
        self._trigger_icon: Optional[Icon] = None
        self._hovered = False

        # property 参数走 setter
        self._build_trigger()
        self.size = self.convert_enum(size, ComponentSize)
        self.font_size = font_size
        self.preferred_height = height
        self.enabled = enabled

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.KEY_DOWN, self._handle_key_down)
        self.on(EventType.FOCUS_OUT, self._handle_focus_out)

    # ==================== 值处理（统一解析/格式化管线） ====================

    def _state_value(self) -> Optional[Union[dt_date, dt_time, datetime]]:
        """当前选中状态值（date / time / datetime），未选中返回 None。"""
        raise NotImplementedError

    def _value_fallbacks(self) -> Sequence[str]:
        """format 解析失败后的回退 strftime 格式（子类按值类型提供）。"""
        return ()

    def _set_parsed(self, parsed: datetime):
        """解析成功后的状态写入（值类型转换 + 视图/草稿同步）。"""
        raise NotImplementedError

    def _clear_state(self):
        """清空选中值与草稿。"""
        raise NotImplementedError

    def _on_format_changed(self):
        """format 变化后的子类状态更新（默认无操作）。"""
        pass

    def _format_state(self) -> str:
        state = self._state_value()
        if state is None:
            return ""
        return state.strftime(self._strftime)

    def _has_value(self) -> bool:
        return self._state_value() is not None

    def _get_display_text(self) -> str:
        if not self._has_value():
            return self._placeholder
        return self._format_state()

    # ==================== 子类钩子 ====================

    def _build_panel(self) -> Component:
        raise NotImplementedError

    def _panel_size(self) -> Tuple[float, float]:
        raise NotImplementedError

    def _trigger_width(self) -> float:
        return 180.0

    def _on_panel_closed(self):
        """面板关闭后的子类清理钩子。"""
        pass

    # ==================== 触发器 ====================

    def _build_trigger_icon(self) -> Icon:
        return ClockCircle(size=14, color=theme_manager.current_theme.text_quaternary)

    def _build_trigger(self):
        self._trigger_text = Text(
            text="",
            font_size=self.effective_font_size,
            selectable=False,
            ellipsis=True,
        )
        self._trigger_icon = self._build_trigger_icon()
        self._trigger = Container(
            child=Row(
                children=[
                    SizedBox(width=10),
                    Expanded(child=self._trigger_text),
                    self._trigger_icon,
                    SizedBox(width=10),
                ],
                spacing=0,
                padding=0,
            ),
            height=self.effective_height,
            color=theme_manager.current_theme.bg_container,
            border_color=theme_manager.current_theme.border,
            border_width=1,
            border_radius=theme_manager.current_theme.border_radius_sm,
        )
        self.add_child(self._trigger)
        self._sync_trigger()

    def _sync_trigger(self):
        if self._trigger is None or self._trigger_text is None:
            return
        t = theme_manager.current_theme
        enabled = self._enabled
        self._trigger.preferred_height = self.effective_height
        self._trigger.bg_color = t.fill_quaternary if not enabled else t.bg_container
        if self._trigger_icon is not None:
            self._trigger_icon.color = t.text_quaternary
        if not enabled:
            self._trigger.border_color = t.border_disabled
        elif self._hovered:
            self._trigger.border_color = t.primary
        else:
            self._trigger.border_color = t.border
        self._trigger_text.text = self._get_display_text()
        self._trigger_text.font_size = self.effective_font_size
        if not enabled:
            self._trigger_text.color = t.text_disabled
        elif self._has_value():
            self._trigger_text.color = t.text
        else:
            self._trigger_text.color = t.text_placeholder
        self.request_layout()

    # ==================== 浮层面板 ====================

    def _ensure_overlay(self) -> _PickerOverlay:
        if self._overlay is None:
            self._overlay = _PickerOverlay(self)
        return self._overlay

    def _show_panel(self):
        if not self._enabled or self._panel_visible:
            return
        self._panel_visible = True
        overlay = self._ensure_overlay()
        self._rebuild_panel()
        root = self.get_root_window()
        if root is not None:
            root.content_stack.push(overlay, layer_name="dropdown", owner=self)
            root.focus_manager.request_focus(self)
        self.request_repaint()

    def _hide_panel(self):
        if not self._panel_visible:
            return
        self._panel_visible = False
        self.set_cursor(CursorType.ARROW)
        root = self.get_root_window()
        if root is not None and self._overlay is not None:
            root.content_stack.pop(self._overlay)
        self._on_panel_closed()
        self.request_repaint()

    def on_mount(self):
        """挂载时注册主题监听：触发器颜色是构建时快照。"""
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)

    def _on_theme_changed(self, theme_name: str):
        self._sync_trigger()
        if self._panel_visible:
            self._rebuild_panel()

    def on_unmount(self):
        """卸载时销毁浮层面板（stack-only 浮层作为隐藏窗口子组件保留，必须显式移除）。"""
        theme_manager.remove_listener(self._on_theme_changed)
        overlay = self._overlay
        if overlay is not None:
            root = self.get_root_window()
            if root is not None:
                root.content_stack.dispose(overlay)
            self._overlay = None
        self._panel_visible = False
        super().on_unmount()

    def _rebuild_panel(self):
        overlay = self._ensure_overlay()
        panel_w, panel_h = self._panel_size()
        t = theme_manager.current_theme
        panel = Container(
            child=self._build_panel(),
            width=int(panel_w),
            height=int(panel_h),
            color=t.bg_elevated,
            border_color=t.border_secondary,
            border_width=1,
            border_radius=t.border_radius_sm,
            alignment="top_left",
        )
        if self._panel is not None and self._panel in overlay.children:
            overlay.replace_child(self._panel, panel)
        else:
            overlay.add_child(panel)
        self._panel = panel
        self._layout_panel()

    def _layout_panel(self):
        panel = self._panel
        overlay = self._overlay
        if panel is None or overlay is None:
            return
        panel_w, panel_h = self._panel_size()
        panel_x, panel_y = self._get_panel_position(panel_w, panel_h)
        root = self.get_root_window()
        if root is not None:
            overlay.width = root.width
            overlay.height = root.height
        panel.layout(BoxConstraints.tight(panel_w, panel_h))
        panel.set_bounds_internal(panel_x, panel_y, panel_w, panel_h)
        panel.update_absolute_position()

    def _get_panel_position(self, panel_w: float, panel_h: float) -> Tuple[float, float]:
        abs_x, abs_y = self.get_absolute_position()
        root = self.get_root_window()
        margin = self.PANEL_MARGIN
        below_y = abs_y + self.effective_height + self.GAP
        panel_y = below_y
        if root is not None:
            if below_y + panel_h > root.height - margin:
                above_y = abs_y - panel_h - self.GAP
                if above_y >= margin:
                    panel_y = above_y
            panel_x = max(margin, min(abs_x, root.width - panel_w - margin))
            panel_y = max(margin, min(panel_y, root.height - panel_h - margin))
        else:
            panel_x = abs_x
        return (panel_x, panel_y)

    # ==================== 事件处理 ====================

    def _handle_mouse_enter(self, event):
        self._hovered = True
        if self._enabled:
            self.set_cursor(CursorType.HAND)
        else:
            self.set_cursor(CursorType.NO)
        self._sync_trigger()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        self.set_cursor(CursorType.ARROW)
        self._sync_trigger()

    def _handle_mouse_down(self, event):
        if not self._enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if 0 <= event.local_y < self.effective_height:
            if self._panel_visible:
                self._hide_panel()
            else:
                self._show_panel()

    def _handle_key_down(self, event):
        if not self._enabled:
            return
        key_data = getattr(event, "key", None)
        if not key_data:
            return
        key = key_data.key_name
        if key in ("Escape", "Esc") and self._panel_visible:
            self._hide_panel()
            event.stop_propagation()
        elif key in ("Enter", "Return", " ") and not self._panel_visible:
            self._show_panel()
            event.stop_propagation()

    def _handle_focus_out(self, event):
        if self._panel_visible:
            self._hide_panel()

    # ==================== 布局与渲染 ====================

    def get_preferred_size(self) -> Tuple[float, float]:
        return (self._trigger_width(), self.effective_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        if self._trigger is not None:
            trigger_h = self.effective_height
            self._trigger.layout(BoxConstraints.tight(self.width, trigger_h))
            self._trigger.set_bounds_internal(0, 0, self.width, trigger_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._trigger is not None:
            self._trigger.paint(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None
        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (
            abs_x <= window_mouse_x < abs_x + self.width
            and abs_y <= window_mouse_y < abs_y + self.effective_height
        )
