"""
选择器组件共享基类

为 DatePicker / TimePicker / DateTimePicker 提供：
- 触发器（可编辑 Input + 图标）构建与同步，支持键盘 / 输入法直接键入
- 键入提交管线（Enter / 失焦提交、非法回退、Esc 取消）
- 锚定浮层面板的生命周期管理（锚定放置 / 外点关闭 / Esc 关闭）
- size 三档 → 主题 token 映射（动态构建，遵循 §6）
- antd/Java 风格格式 token 与 Python strftime 的双向转换工具
"""

import re
import unicodedata
from datetime import date as dt_date
from datetime import datetime
from datetime import time as dt_time
from typing import Callable, Dict, Optional, Sequence, Tuple, Union

from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import picker_metrics
from ..core import BoxConstraints, Component
from ..display.icon import Icon
from ..display.icons import ClockCircle
from ..enums import ComponentSize
from ..layouts import Container
from ..overlay.component import OverlayComponent
from ..overlay.placement import OverlayPlacement, OverlaySide
from ._trigger import ThemeListenerMixin
from .input import Input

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
    """按 format（含回退格式）解析日期时间字符串，全部失败返回 None。

    解析前做 NFKC 归一化，使中文输入法下的全角数字 / 冒号 / 短横线等
    可直接参与解析（如 ``２０２４－０６－１５``）。
    """
    value = unicodedata.normalize("NFKC", text).strip()
    if not value:
        return None
    for pattern in (format_to_strftime(fmt), *fallbacks):
        try:
            return datetime.strptime(value, pattern)
        except ValueError:
            continue
    return None


class _PickerOverlay(OverlayComponent):
    """选择器锚定浮层：面板参与正常 layout pass，点击面板外关闭。

    面板尺寸由内容 + 约束决定（不再读取 root 尺寸手工定位）；
    翻转 / 夹取 / resize 跟随由 ``OverlayPlacement`` 统一解析。
    """

    # 选择器显式 adopt/release（与触发器焦点/面板显隐联动），不使用默认层
    default_layer = None

    def __init__(self, picker: "_BasePicker"):
        super().__init__()
        self._picker = picker
        self.overlay_placement = OverlayPlacement(
            anchor=picker,
            preferred_side=OverlaySide.BOTTOM,
            offset=(0.0, float(picker.GAP)),
            margin=float(picker.PANEL_MARGIN),
        )
        self.overlay_dismiss_on_outside_click = True

    def _on_overlay_outside_press(self, x: float, y: float):
        self._picker._handle_outside_press(x, y)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        panel = self._picker._panel
        if panel is None:
            self.width = 0.0
            self.height = 0.0
            return (0.0, 0.0)
        child_w, child_h = panel.layout(
            BoxConstraints.loose(constraints.max_width, constraints.max_height)
        )
        self.width, self.height = constraints.constrain(child_w, child_h)
        panel.set_bounds_internal(0, 0, self.width, self.height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        panel = self._picker._panel
        if panel is not None:
            panel.paint(context)


class _BasePicker(ThemeListenerMixin):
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
    _trigger_input: Optional[Input]
    _trigger_icon: Optional[Icon]
    _edit_dirty: bool
    _edit_snapshot: object
    _on_change: Optional[Callable[[str], None]]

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
        previous = self._state_value()
        if not val:
            self._clear_state()
        else:
            parsed = parse_with_format(str(val), self._format, fallbacks=self._value_fallbacks())
            if parsed is not None:
                self._set_parsed(parsed)
        state_changed = previous != self._state_value()
        # 编辑期间受控回写相同值（on_change → value 回环）不打断键入文本
        if self._edit_dirty and not state_changed:
            self._sync_trigger()
            return
        self._sync_trigger(force_text=True)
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
        # placeholder setter 有相等性守卫，_build_trigger → _sync_trigger 会读取
        self._placeholder = ""
        # 面板/触发器内部状态（无 property）
        self._panel_visible = False
        self._panel = None
        self._overlay = None
        self._trigger_input = None
        self._trigger_icon = None
        self._edit_dirty = False
        self._edit_snapshot = None
        # 子类构造末尾写入业务回调；键入提交由基类统一触发 on_change
        self._on_change = None

        # property 参数走 setter
        self._build_trigger()
        self.size = self.convert_enum(size, ComponentSize)
        self.font_size = font_size
        self.preferred_height = height
        self.enabled = enabled

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.KEY_DOWN, self._handle_key_down)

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

    # ==================== 子类钩子 ====================

    def _build_panel(self) -> Component:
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
        """触发器即可编辑输入框：直接支持键盘 / 输入法键入日期时间字符串。"""
        self._trigger_icon = self._build_trigger_icon()
        self._trigger_input = Input(
            padding_x=0,
            padding_y=0,
            font_size=self.effective_font_size,
            height=self.effective_height,
            suffix=self._trigger_icon,
            on_change=self._on_edit_changed,
            on_submit=self._on_edit_submitted,
        )
        # 焦点事件不冒泡（FocusManager 直接分发给目标），需注册在 Input 上
        self._trigger_input.on(EventType.FOCUS_OUT, self._handle_focus_out)
        self.add_child(self._trigger_input)
        self._sync_trigger(force_text=True)

    def _sync_trigger(self, force_text: bool = False):
        """同步触发器样式 / 文本。

        ``force_text=True`` 丢弃未提交的键入草稿并按值状态重写文本；
        普通样式同步（主题 / 尺寸 / 启用态）不覆盖用户正在编辑的内容。
        """
        if self._trigger_input is None:
            return
        if force_text:
            self._edit_dirty = False
            self._edit_snapshot = None
        inp = self._trigger_input
        inp.enabled = self._enabled
        inp.preferred_height = self.effective_height
        inp.font_size = self.effective_font_size
        inp.padding_x = picker_metrics(self._size)["padding_x"]
        inp.placeholder = self._placeholder
        if not self._edit_dirty:
            inp.value = self._format_state() if self._has_value() else ""
        if self._trigger_icon is not None:
            self._trigger_icon.color = theme_manager.current_theme.text_quaternary
        self.request_layout()

    # ==================== 键入联动与提交 ====================

    def _on_edit_changed(self, text: str):
        """用户键入 / IME 提交 / 粘贴等编辑动作：合法值实时写回并联动面板。"""
        if not self._edit_dirty:
            self._edit_snapshot = self._capture_state()
        self._edit_dirty = True
        self._sync_state_from_text(text)

    def _on_edit_submitted(self, text: str):
        """Enter 提交：规范化显示并收起面板。"""
        self._commit_edit()
        if self._panel_visible:
            self._hide_panel()

    def _sync_state_from_text(self, text: str):
        """键入过程中把合法值实时写回状态并同步已打开面板（不重写触发器文本）。"""
        if not text.strip():
            if self._has_value():
                self._clear_state()
                self._sync_panel_state()
                self._emit_change()
            return
        parsed = parse_with_format(text, self._format, fallbacks=self._value_fallbacks())
        if parsed is None:
            return
        if self._apply_parsed(parsed):
            self._sync_panel_state()
            self._emit_change()

    def _apply_parsed(self, parsed: datetime) -> bool:
        """写入解析结果并返回值状态是否发生变化。"""
        previous = self._state_value()
        self._set_parsed(parsed)
        return previous != self._state_value()

    def _commit_edit(self):
        """提交键入文本：合法则规范化显示，非法则回退到上次有效值。"""
        if not self._edit_dirty or self._trigger_input is None:
            return
        self._edit_dirty = False
        self._edit_snapshot = None
        raw = self._trigger_input.value
        if not raw.strip():
            had_value = self._has_value()
            self._clear_state()
            if had_value:
                self._sync_panel_state()
                self._emit_change()
            self._sync_trigger(force_text=True)
            return
        parsed = parse_with_format(raw, self._format, fallbacks=self._value_fallbacks())
        if parsed is None:
            self._sync_trigger(force_text=True)
            return
        if self._apply_parsed(parsed):
            self._sync_panel_state()
            self._emit_change()
        self._sync_trigger(force_text=True)

    def _cancel_edit(self):
        """Esc：恢复编辑前的值状态与面板显示（如有变化则通知 on_change）。"""
        if not self._edit_dirty:
            return
        current = self._state_value()
        self._edit_dirty = False
        self._restore_state(self._edit_snapshot)
        self._edit_snapshot = None
        self._sync_panel_state()
        self._sync_trigger(force_text=True)
        if current != self._state_value():
            self._emit_change()

    def _capture_state(self) -> object:
        """编辑前的值状态快照（子类覆盖以包含草稿 / 浏览视图）。"""
        raise NotImplementedError

    def _restore_state(self, snapshot: object):
        """恢复编辑前的值状态快照。"""
        raise NotImplementedError

    def _sync_panel_state(self):
        """把当前值状态增量同步到已打开面板（保留滚动与浏览位置）。

        子类按自身面板实现；面板未打开时为空操作。
        """

    def _emit_change(self):
        if self._on_change is not None:
            self._on_change(self.value)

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
            root.overlay_host.adopt(
                overlay,
                layer="popover",
                owner=self,
                placement=overlay.overlay_placement,
                dismiss_on_outside_click=True,
            )
            if self._trigger_input is not None:
                root.focus_manager.request_focus(self._trigger_input)
        self.request_repaint()

    def _hide_panel(self):
        if not self._panel_visible:
            return
        self._panel_visible = False
        # 先落值再出层：提交时不再重建即将 release 的面板
        self._commit_edit()
        self.set_cursor(CursorType.ARROW)
        root = self.get_root_window()
        if root is not None and self._overlay is not None:
            root.overlay_host.release(self._overlay)
        self._on_panel_closed()
        self.request_repaint()

    def _on_theme_changed(self, theme_name: str):
        self._sync_trigger()
        if self._panel_visible:
            self._rebuild_panel()

    # ==================== 焦点外点清理 ====================

    def on_mount(self):
        super().on_mount()
        host = self._global_mouse_target()
        if host is not None:
            host.on(EventType.MOUSE_DOWN, self._handle_global_mouse_down, capture=True)

    def _global_mouse_target(self) -> Optional[Component]:
        """窗口级鼠标监听的挂载点（OverlayHost）。

        ``Window`` 是事件边界节点，自身 ``on()`` 回调不会被派发；OverlayHost
        是内容区与全部浮层的共同祖先，捕获阶段注册可覆盖窗口内任意点击目标。
        """
        root = self.get_root_window()
        return getattr(root, "overlay_host", None) if root is not None else None

    def _handle_global_mouse_down(self, event):
        """点击触发框 / 面板之外的区域时移除输入焦点（面板打开时由浮层外点路径处理）。"""
        mouse = getattr(event, "mouse", None)
        if mouse is None or not self._is_trigger_focused():
            return
        if self.hit_test(mouse.x, mouse.y) or self._point_in_panel(mouse.x, mouse.y):
            return
        self._clear_trigger_focus()

    def _handle_outside_press(self, x: float, y: float):
        """浮层外点关闭：关闭面板；点击不在触发框内时同时移除输入焦点。"""
        self._hide_panel()
        if not self.hit_test(x, y):
            self._clear_trigger_focus()

    def _is_trigger_focused(self) -> bool:
        root = self.get_root_window()
        focus_manager = getattr(root, "focus_manager", None) if root is not None else None
        return focus_manager is not None and focus_manager.get_focused_component() is self._trigger_input

    def _clear_trigger_focus(self):
        root = self.get_root_window()
        focus_manager = getattr(root, "focus_manager", None) if root is not None else None
        if focus_manager is not None and focus_manager.get_focused_component() is self._trigger_input:
            focus_manager.clear_focus()

    def _point_in_panel(self, x: float, y: float) -> bool:
        panel = self._panel
        if not self._panel_visible or panel is None or not panel.visible:
            return False
        panel_x, panel_y = panel.get_absolute_position()
        return 0 <= x - panel_x <= panel.width and 0 <= y - panel_y <= panel.height

    def on_unmount(self):
        """卸载时移除窗口级焦点监听并销毁浮层面板（stack-only 浮层需显式移除）。"""
        host = self._global_mouse_target()
        if host is not None:
            host.off(EventType.MOUSE_DOWN, self._handle_global_mouse_down, capture=True)
        overlay = self._overlay
        if overlay is not None:
            root = self.get_root_window()
            if root is not None:
                root.overlay_host.dispose(overlay)
            self._overlay = None
        self._panel_visible = False
        super().on_unmount()

    def _rebuild_panel(self):
        overlay = self._ensure_overlay()
        t = theme_manager.current_theme
        panel = Container(
            child=self._build_panel(),
            color=t.bg_elevated,
            border_color=t.border_secondary,
            border_width=1,
            border_radius=t.border_radius_sm,
            alignment="top_left",
        )
        old_panel = self._panel
        self._panel = panel
        if old_panel is not None and old_panel in overlay.children:
            overlay.replace_child(old_panel, panel)
        else:
            overlay.add_child(panel)
        # 面板尺寸由内容 + OverlayLayer 约束决定；下一次 layout pass 落位
        overlay.request_layout()

    # ==================== 事件处理 ====================

    def _handle_mouse_down(self, event):
        if not self._enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if 0 <= event.local_y < self.effective_height:
            # 点击触发框保持面板打开（光标定位由 Input 处理）；关闭走外点 / Esc
            self._show_panel()

    def _handle_key_down(self, event):
        if not self._enabled:
            return
        key_data = getattr(event, "key", None)
        if not key_data:
            return
        key = key_data.key_name
        if key in ("Escape", "Esc"):
            acted = False
            if self._edit_dirty:
                self._cancel_edit()
                acted = True
            if self._panel_visible:
                self._hide_panel()
                acted = True
            if acted:
                event.stop_propagation()
            return
        # 编辑态下 Enter / Space 由 Input 处理（提交 / 输入空格），不再切换面板
        if getattr(event, "target", None) is self._trigger_input:
            return
        if key in ("Enter", "Return", " ") and not self._panel_visible:
            self._show_panel()
            event.stop_propagation()

    def _handle_focus_out(self, event):
        if self._panel_visible:
            self._hide_panel()
        else:
            self._commit_edit()

    # ==================== 布局与渲染 ====================

    def get_preferred_size(self) -> Tuple[float, float]:
        return (self._trigger_width(), self.effective_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        if self._trigger_input is not None:
            trigger_h = self.effective_height
            self._trigger_input.layout(BoxConstraints.tight(self.width, trigger_h))
            self._trigger_input.set_bounds_internal(0, 0, self.width, trigger_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._trigger_input is not None:
            self._trigger_input.paint(context)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (
            abs_x <= window_mouse_x < abs_x + self.width
            and abs_y <= window_mouse_y < abs_y + self.effective_height
        )
