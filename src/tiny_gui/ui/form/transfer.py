"""
Transfer 穿梭框组件
双栏穿梭选择框
"""

from dataclasses import dataclass
from typing import Callable, Dict, List, NamedTuple, Optional, Set, Tuple, Union

from ...core import Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._component_tokens import surface_colors
from .._empty_state import EMPTY_DESCRIPTION, EMPTY_IMAGE, draw_empty_state
from .._glyph_cache import paint_glyph_cached
from .._metrics import transfer_metrics
from ..core import BoxConstraints, Component
from ..display.icons import Left, Right


@dataclass
class TransferItem:
    """穿梭框数据项"""

    key: str
    title: str
    disabled: bool = False


class _PanelGeometry(NamedTuple):
    """左右面板 / 中间按钮区 / 滚动条的统一几何。"""

    panel_w: float
    header_h: float
    item_h: float
    list_h: float
    gap_w: float
    scrollbar_w: float


class Transfer(Component):
    """
    穿梭框组件

    特性：
    - 左右双栏单向移动（原生精简实现）
    - 支持禁用项
    - 支持自定义面板标题
    - 内容溢出时自动显示滚动条
    - 任一侧列表为空时绘制空态提示（``empty_tip`` / ``show_empty``）

    用法：
        Transfer(
            data_source=[
                TransferItem("1", "选项1"),
                TransferItem("2", "选项2"),
                TransferItem("3", "选项3"),
            ],
            target_keys=["2"],
            on_change=lambda keys, direction, moved: print(keys, direction, moved)
        )
    """

    _empty_tip: Optional[Union[str, Dict]]
    _show_empty: bool

    @property
    def _header_height(self) -> float:
        return float(transfer_metrics()["header_height"])

    @property
    def _item_height(self) -> float:
        return float(transfer_metrics()["item_height"])

    @property
    def _gap_w(self) -> float:
        """左右面板间距（layout/render 时读 metrics，不缓存）。"""
        return float(transfer_metrics()["gap_width"])

    @property
    def _scrollbar_w(self) -> float:
        """自绘滚动条宽度（render 时读 metrics；圆角按宽度派生，§0.1 B-7）。"""
        return float(transfer_metrics()["scrollbar_width"])

    @property
    def target_keys(self) -> List[str]:
        """已移动到右侧的目标键列表（程序赋值静默）。"""
        return self._value[:]

    @target_keys.setter
    def target_keys(self, val: List[str]):
        self._value = list(val) if val else []
        # 列表变短后旧偏移可能超过新滚动上限：立即钳制，避免首项被跳过 / 底部留白
        self._clamp_scroll_left()
        self._clamp_scroll_right()
        self.request_repaint()

    @property
    def data_source(self) -> List[TransferItem]:
        return self._data

    @data_source.setter
    def data_source(self, val: List[TransferItem]):
        self._data = val or []
        self._clamp_scroll_left()
        self._clamp_scroll_right()
        self.request_layout()

    @property
    def empty_tip(self) -> Optional[Union[str, Dict]]:
        """空态提示：``None`` 用默认「暂无数据」；``str`` 为主文案；``dict`` 支持
        ``text``（主文案）/ ``details``（次级说明）/ ``icon``（图形，``None`` 不绘制）。"""
        return self._empty_tip

    @empty_tip.setter
    def empty_tip(self, value: Optional[Union[str, Dict]]):
        if value == self._empty_tip:
            return
        self._empty_tip = value
        # 空态是绘制期内容（不参与面板几何），只需重绘
        self.request_repaint()

    @property
    def show_empty(self) -> bool:
        """是否在空列表一侧绘制空态提示（默认 True）。"""
        return self._show_empty

    @show_empty.setter
    def show_empty(self, value: bool):
        value = bool(value)
        if value == self._show_empty:
            return
        self._show_empty = value
        self.request_repaint()

    @property
    def on_change(self) -> Optional[Callable[[List[str], str, List[str]], None]]:
        """移动回调：``(target_keys, direction, move_keys)``（direction 为 left/right）。"""
        return self._on_change

    @on_change.setter
    def on_change(self, value: Optional[Callable[[List[str], str, List[str]], None]]):
        self._on_change = value

    def __init__(
        self,
        data_source: Optional[List[TransferItem]] = None,
        target_keys: Optional[List[str]] = None,
        titles: Tuple[str, str] = ("列表1", "列表2"),
        empty_tip: Optional[Union[str, Dict]] = None,
        show_empty: bool = True,
        on_change: Optional[Callable[[List[str], str, List[str]], None]] = None,
        disabled: bool = False,
        **kwargs,
    ):
        """
        Args:
            data_source: 数据项列表
            target_keys: 右侧目标键列表
            titles: 左右面板标题
            empty_tip: 空态提示；None 用默认「暂无数据」，str 为主文案，dict 支持
                text（主文案）/ details（次级说明）/ icon（图形，None 不绘制）
            show_empty: 是否显示空态提示（默认 True）
            on_change: 移动回调，载荷为 (target_keys, direction, move_keys)
            disabled: 是否禁用
        """
        super().__init__(**kwargs)

        # 内部状态（无 property，super 后初始化）
        self._left_checked: Set[str] = set()
        self._right_checked: Set[str] = set()
        self._hovered_item: Optional[Tuple[str, int]] = None
        self._titles = titles
        # empty_tip / show_empty 的 setter 相等守卫读私有字段，必须先初始化
        self._empty_tip = None
        self._show_empty = True
        self._on_change = on_change
        self._scroll_offset_left: float = 0
        self._scroll_offset_right: float = 0
        self._scrollbar_dragging: Optional[str] = None
        self._scrollbar_drag_start: float = 0

        # property 参数走 setter
        self.disabled = disabled
        self.data_source = data_source or []
        self.target_keys = target_keys or []
        self.empty_tip = empty_tip
        self.show_empty = show_empty

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel)

    def _get_left_items(self) -> List[TransferItem]:
        return [item for item in self._data if item.key not in self._value]

    def _get_right_items(self) -> List[TransferItem]:
        return [item for item in self._data if item.key in self._value]

    def _empty_tip_content(self) -> Tuple[str, Optional[str], Optional[str]]:
        """把 ``empty_tip`` 解析为 ``(主文案, 次级说明, 图形)``。

        绘制期读取（不缓存），运行期修改 ``empty_tip`` 下一帧即生效；图形为
        ``None`` 表示不绘制（与 ``draw_empty_state`` 契约一致）。
        """
        tip = self._empty_tip
        if isinstance(tip, str):
            return tip, None, EMPTY_IMAGE
        if isinstance(tip, dict):
            raw_text = tip.get("text", EMPTY_DESCRIPTION)
            text = raw_text if isinstance(raw_text, str) else EMPTY_DESCRIPTION
            raw_details = tip.get("details")
            details = raw_details if isinstance(raw_details, str) and raw_details else None
            if "icon" in tip:
                raw_icon = tip.get("icon")
                image = raw_icon if isinstance(raw_icon, str) and raw_icon else None
            else:
                image = EMPTY_IMAGE
            return text, details, image
        return EMPTY_DESCRIPTION, None, EMPTY_IMAGE

    def _panel_list_height(self) -> float:
        # 未布局前 height=0：钳到 0，避免 0 - 负数 得出虚假滚动上限
        return max(0.0, self.height - self._header_height)

    def _panel_geometry(self) -> _PanelGeometry:
        """统一几何：面板宽度 / 表头 / 行高 / 列表高度 / 间距 / 滚动条宽度。"""
        return _PanelGeometry(
            panel_w=(self.width - self._gap_w) / 2,
            header_h=float(self._header_height),
            item_h=float(self._item_height),
            list_h=self._panel_list_height(),
            gap_w=self._gap_w,
            scrollbar_w=self._scrollbar_w,
        )

    def _get_left_content_height(self) -> float:
        return len(self._get_left_items()) * self._item_height

    def _get_right_content_height(self) -> float:
        return len(self._get_right_items()) * self._item_height

    def _get_left_max_scroll(self) -> float:
        return max(0, self._get_left_content_height() - self._panel_list_height())

    def _get_right_max_scroll(self) -> float:
        return max(0, self._get_right_content_height() - self._panel_list_height())

    def _clamp_scroll_left(self):
        if not hasattr(self, "_scroll_offset_left") or not hasattr(self, "_value"):
            return
        max_scroll = self._get_left_max_scroll()
        if self._scroll_offset_left < 0:
            self._scroll_offset_left = 0
        elif self._scroll_offset_left > max_scroll:
            self._scroll_offset_left = max_scroll

    def _clamp_scroll_right(self):
        if not hasattr(self, "_scroll_offset_right") or not hasattr(self, "_value"):
            return
        max_scroll = self._get_right_max_scroll()
        if self._scroll_offset_right < 0:
            self._scroll_offset_right = 0
        elif self._scroll_offset_right > max_scroll:
            self._scroll_offset_right = max_scroll

    def _handle_mouse_enter(self, event):
        if not self.enabled:
            self.set_cursor(CursorType.NO)

    def _handle_mouse_move(self, event):
        if not self.enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

        geo = self._panel_geometry()
        panel_w, header_h, item_h = geo.panel_w, geo.header_h, geo.item_h

        if self._scrollbar_dragging:
            delta = local_y - self._scrollbar_drag_start
            panel_h = geo.list_h
            if self._scrollbar_dragging == "left":
                track_h = max(panel_h - 4, 1)
                content_h = self._get_left_content_height()
                thumb_h = max(20, track_h * panel_h / max(content_h, 1))
                available = track_h - thumb_h
                if available > 0 and content_h > panel_h:
                    self._scroll_offset_left = max(
                        0, min(self._get_left_max_scroll(), (delta / available) * self._get_left_max_scroll())
                    )
            else:
                track_h = max(panel_h - 4, 1)
                content_h = self._get_right_content_height()
                thumb_h = max(20, track_h * panel_h / max(content_h, 1))
                available = track_h - thumb_h
                if available > 0 and content_h > panel_h:
                    self._scroll_offset_right = max(
                        0, min(self._get_right_max_scroll(), (delta / available) * self._get_right_max_scroll())
                    )
            self.request_repaint()
            return

        panel_list_h = geo.list_h

        found = None
        if local_y > header_h and local_y < header_h + panel_list_h:
            if local_x < panel_w:
                items = self._get_left_items()
                idx = int((local_y - header_h + self._scroll_offset_left) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    found = ("left", idx)
            elif local_x > panel_w + geo.gap_w:
                items = self._get_right_items()
                idx = int((local_y - header_h + self._scroll_offset_right) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    found = ("right", idx)

        if found != self._hovered_item:
            self._hovered_item = found
            self.set_cursor(CursorType.HAND if found else CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_item is not None:
            self._hovered_item = None
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not self.enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

        geo = self._panel_geometry()
        panel_w, header_h, item_h = geo.panel_w, geo.header_h, geo.item_h

        gap_center_x = panel_w + geo.gap_w / 2
        btn_h = 28

        btn_y_top = self.height / 2 - 32
        btn_y_bot = btn_y_top + 36

        if abs(local_x - gap_center_x) < 20:
            if abs(btn_y_top + btn_h / 2 - local_y) < btn_h / 2 + 4:
                self._move_to_right()
                return
            if abs(btn_y_bot + btn_h / 2 - local_y) < btn_h / 2 + 4:
                self._move_to_left()
                return

        panel_list_h = geo.list_h
        scrollbar_w = geo.scrollbar_w

        if local_y > header_h and local_y < header_h + panel_list_h:
            if local_x > panel_w - scrollbar_w - 1 and local_x < panel_w:
                self._start_scrollbar_drag("left", local_y)
                return
            if local_x > panel_w + geo.gap_w + panel_w - scrollbar_w - 1 and local_x < panel_w + geo.gap_w + panel_w:
                self._start_scrollbar_drag("right", local_y)
                return

            if local_x < panel_w - scrollbar_w:
                items = self._get_left_items()
                idx = int((local_y - header_h + self._scroll_offset_left) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    key = items[idx].key
                    if key in self._left_checked:
                        self._left_checked.discard(key)
                    else:
                        self._left_checked.add(key)
                    self.request_repaint()
            elif local_x > panel_w + geo.gap_w and local_x < panel_w + geo.gap_w + panel_w - scrollbar_w:
                items = self._get_right_items()
                idx = int((local_y - header_h + self._scroll_offset_right) / item_h)
                if 0 <= idx < len(items) and not items[idx].disabled:
                    key = items[idx].key
                    if key in self._right_checked:
                        self._right_checked.discard(key)
                    else:
                        self._right_checked.add(key)
                    self.request_repaint()

    def _start_scrollbar_drag(self, side, local_y):
        self._scrollbar_dragging = side
        self._scrollbar_drag_start = local_y
        # 拖拽期间捕获鼠标：移出组件仍能收到 MOVE / UP，避免拖拽中断
        window = self.get_root_window()
        focus_manager = window.focus_manager if window else None
        if focus_manager is not None:
            focus_manager.request_mouse_capture(self)

    def _handle_mouse_up(self, event):
        if self._scrollbar_dragging is not None:
            window = self.get_root_window()
            focus_manager = window.focus_manager if window else None
            if focus_manager is not None:
                focus_manager.release_mouse_capture(self)
        self._scrollbar_dragging = None

    def _handle_mouse_wheel(self, event):
        if not self.enabled:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

        geo = self._panel_geometry()
        panel_w = geo.panel_w
        header_h = geo.header_h

        if local_y < header_h:
            return

        delta = event.mouse.wheel_delta if hasattr(event.mouse, "wheel_delta") else 0
        scroll_step = self._item_height

        if local_x < panel_w:
            self._scroll_offset_left -= delta * scroll_step
            self._clamp_scroll_left()
            event.stop_propagation()
        elif local_x > panel_w + geo.gap_w:
            self._scroll_offset_right -= delta * scroll_step
            self._clamp_scroll_right()
            event.stop_propagation()

        self.request_repaint()

    def _ordered_keys(self, keys: Set[str]) -> List[str]:
        """按数据源顺序输出键（move_keys 契约）。"""
        return [item.key for item in self._data if item.key in keys]

    def _emit_move(self, direction: str, move_keys: List[str]):
        self._value = [item.key for item in self._data if item.key in set(self._value)]
        if self._on_change is not None:
            self._on_change(self.target_keys, direction, move_keys)

    def _move_to_right(self):
        if self._left_checked:
            move_keys = self._ordered_keys(self._left_checked)
            self._value = list(dict.fromkeys(self._value + move_keys))
            self._left_checked.clear()
            self._emit_move("right", move_keys)
            self.request_repaint()

    def _move_to_left(self):
        if self._right_checked:
            move_keys = self._ordered_keys(self._right_checked)
            removed = set(move_keys)
            self._value = [v for v in self._value if v not in removed]
            self._right_checked.clear()
            self._emit_move("left", move_keys)
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (480, 280)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        self._clamp_scroll_left()
        self._clamp_scroll_right()
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        geo = self._panel_geometry()
        panel_w = geo.panel_w
        side = "left"
        self._render_panel(
            context, 0, self._get_left_items(), self._titles[0], self._left_checked, self._scroll_offset_left, side
        )
        side = "right"
        self._render_panel(
            context,
            panel_w + geo.gap_w,
            self._get_right_items(),
            self._titles[1],
            self._right_checked,
            self._scroll_offset_right,
            side,
        )
        self._render_buttons(context, panel_w)

    def _render_empty_state(
        self,
        context: IGraphicsContext,
        px: float,
        panel_w_size: float,
        header_h: float,
        panel_list_h: float,
    ):
        """在列表 body 区域（表头下、边框内、滚动条外）绘制空态。

        调用方已把裁剪限制在面板列表 body 内（见 ``_render_panel`` 的
        ``save_clip`` / ``clip_rect`` / ``restore_clip``），因此空态不会覆盖表头 /
        面板边框，也不会越出面板圆角。视觉细节（字号 / 色板 / 图标度量）统一由
        ``draw_empty_state`` 在绘制期读取主题令牌。
        """
        metrics = transfer_metrics()
        # body 右侧让出滚动条（含两侧 margin），空态居中区域不与滚动条重叠
        scrollbar_reserve = float(metrics["scrollbar_width"]) + 2 * float(metrics["scrollbar_margin"])
        body_rect = Rect(
            px + 1.0,
            header_h,
            max(0.0, panel_w_size - 2.0 - scrollbar_reserve),
            panel_list_h,
        )
        description, details, image = self._empty_tip_content()
        draw_empty_state(context, body_rect, description=description, details=details, image=image)

    def _render_panel(
        self,
        context: IGraphicsContext,
        px: float,
        items: List[TransferItem],
        title: str,
        checked: set,
        scroll_offset: float,
        side: str,
    ):
        geo = self._panel_geometry()
        header_h = geo.header_h
        item_h = geo.item_h
        panel_w_size = geo.panel_w
        panel_list_h = geo.list_h

        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        # antd 语义：面板始终 colorBgContainer
        bg_color = theme_manager.current_theme.bg_container
        border_color = theme_manager.current_theme.border_secondary
        header_bg_color = theme_manager.current_theme.bg_layout

        panel_rect = Rect(px, 0, panel_w_size, self.height)
        context.draw_rectangle(
            panel_rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=1,
            radius=theme_manager.current_theme.border_radius_sm,
        )

        header_rect = Rect(px, 0, panel_w_size, header_h)
        context.draw_rectangle(
            header_rect,
            fill_color=header_bg_color,
            border_color=None,
            radius=0,
        )

        font_header = Font(size=theme_manager.current_theme.font_size_lg, weight=600)
        title_color = theme_manager.current_theme.text
        header_text = f"{title} ({len(checked)}/{len(items)})"
        header_padding_x = transfer_metrics()["header_padding_x"]
        title_rect = Rect(
            px + header_padding_x,
            8,
            panel_w_size - header_padding_x * 2,
            theme_manager.current_theme.font_size_lg,
        )
        context.draw_text(header_text, title_rect, font_header, title_color)

        context.save_clip()
        list_clip_x = px + 1
        list_clip_y = header_h
        list_clip_w = panel_w_size - 2
        list_clip_h = panel_list_h
        context.clip_rect(list_clip_x, list_clip_y, list_clip_w, list_clip_h)

        first_visible = int(scroll_offset / item_h)
        last_visible = int((scroll_offset + panel_list_h) / item_h) + 1
        first_visible = max(0, first_visible)
        last_visible = min(len(items), last_visible)

        font_item = Font(size=theme_manager.current_theme.font_size_lg, weight=400)
        primary_color = theme_manager.current_theme.primary
        # item 文字 colorText，disabled colorTextDisabled；选中行 = 选中面 + primary 文字
        text_color = theme_manager.current_theme.text
        disabled_color = theme_manager.current_theme.text_disabled
        sel_bg_color = surface_colors(theme_manager.current_theme).bg
        hover_bg_color = theme_manager.current_theme.fill_tertiary
        # 勾选框圆角 = alias borderRadiusSM（antd Checkbox 无组件 token，§0.1 B-1）
        check_radius = theme_manager.current_theme.border_radius_sm
        row_metrics = transfer_metrics()
        check_padding_x = float(row_metrics["check_padding_x"])
        label_offset_x = float(row_metrics["label_offset_x"])

        for i in range(first_visible, last_visible):
            item = items[i]
            item_y = header_h + i * item_h - scroll_offset
            is_checked = item.key in checked

            # 选中优先于悬停
            if is_checked:
                sel_rect = Rect(px, item_y, panel_w_size, item_h)
                context.draw_rectangle(sel_rect, fill_color=sel_bg_color)
            elif self._hovered_item == (side, i):
                hov_rect = Rect(px, item_y, panel_w_size, item_h)
                context.draw_rectangle(hov_rect, fill_color=hover_bg_color)

            check_size = float(row_metrics["check_size"])
            check_x = px + check_padding_x
            check_y = item_y + (item_h - check_size) / 2

            if is_checked:
                check_rect = Rect(check_x, check_y, check_size, check_size)
                context.draw_rectangle(check_rect, fill_color=primary_color, radius=check_radius)
                s = 3
                cx = check_x + check_size / 2
                cy = check_y + check_size / 2
                check_color = theme_manager.current_theme.white
                context.draw_line(cx - s, cy, cx - 1, cy + s, check_color, 1.5)
                context.draw_line(cx - 1, cy + s, cx + s, cy - s, check_color, 1.5)
            else:
                check_rect = Rect(check_x, check_y, check_size, check_size)
                context.draw_rectangle(
                    check_rect,
                    fill_color=None,
                    border_color=border_color,
                    border_width=1,
                    radius=check_radius,
                )

            if item.disabled:
                item_color = disabled_color
            elif is_checked:
                item_color = primary_color
            else:
                item_color = text_color
            label_rect = Rect(
                px + label_offset_x,
                item_y + (item_h - theme_manager.current_theme.font_size_lg) / 2,
                panel_w_size - (label_offset_x + header_padding_x),
                theme_manager.current_theme.font_size_lg,
            )
            context.draw_text(item.title, label_rect, font_item, item_color)

        # 该侧无数据且允许空态：在列表 body 内绘制（仍在面板裁剪内，不覆盖表头 / 边框）
        if not items and self._show_empty:
            self._render_empty_state(context, px, panel_w_size, header_h, panel_list_h)

        context.restore_clip()

        self._render_scrollbar(context, px, panel_w_size, panel_list_h, scroll_offset, side, items)

    def _render_scrollbar(
        self,
        context: IGraphicsContext,
        px: float,
        panel_w_size: float,
        panel_list_h: float,
        scroll_offset: float,
        side: str,
        items,
    ):
        content_h = len(items) * self._item_height
        if content_h <= panel_list_h:
            return

        header_h = self._header_height
        # 滚动条宽度走 transfer metrics（§0.1 B-7：宽度/最小滑块由 metrics 提供）
        scrollbar_w = self._scrollbar_w
        scrollbar_margin = float(transfer_metrics()["scrollbar_margin"])
        sb_x = px + panel_w_size - scrollbar_w - scrollbar_margin
        sb_y = header_h + scrollbar_margin
        sb_h = panel_list_h - 2 * scrollbar_margin

        max_scroll = max(0, content_h - panel_list_h)
        if max_scroll <= 0:
            return

        thumb_h = max(20, sb_h * panel_list_h / content_h)
        thumb_ratio = scroll_offset / max_scroll if max_scroll > 0 else 0
        thumb_y = sb_y + (sb_h - thumb_h) * thumb_ratio

        # ✅ antd 语义：滚动条 track/thumb 用 fill 系列，圆角按宽/高尺寸派生胶囊（§0.1 B-7）
        track_color = theme_manager.current_theme.fill_tertiary
        track_w = 2.0
        track_rect = Rect(sb_x + (scrollbar_w - track_w) / 2, sb_y, track_w, sb_h)
        context.draw_rectangle(track_rect, fill_color=track_color, radius=track_w / 2)

        thumb_color = theme_manager.current_theme.fill
        thumb_rect = Rect(sb_x, thumb_y, scrollbar_w, thumb_h)
        context.draw_rectangle(thumb_rect, fill_color=thumb_color, radius=scrollbar_w / 2)

    def _render_buttons(self, context: IGraphicsContext, panel_w: float):
        button_size = float(transfer_metrics()["button_size"])
        btn_w = button_size
        btn_h = button_size

        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        primary_color = theme_manager.current_theme.primary
        # antd 语义：禁用按钮 bg = colorBgContainerDisabled 级（fill_quaternary），icon = colorTextDisabled
        disabled_bg_color = theme_manager.current_theme.fill_quaternary

        has_left = len(self._left_checked) > 0 and self.enabled
        has_right = len(self._right_checked) > 0 and self.enabled

        gap_center_x = panel_w + self._gap_w / 2

        for i, (active, icon_class) in enumerate(
            [
                (has_left, Right),
                (has_right, Left),
            ]
        ):
            by = self.height / 2 - 32 + i * 36
            bx = gap_center_x - btn_w / 2

            if active:
                bg_color = primary_color
                icon_color = theme_manager.current_theme.white
            else:
                bg_color = disabled_bg_color
                icon_color = theme_manager.current_theme.text_disabled

            btn_rect = Rect(bx, by, btn_w, btn_h)
            context.draw_rectangle(
                btn_rect,
                fill_color=bg_color,
                border_color=None,
                radius=theme_manager.current_theme.border_radius_sm,
            )

            arrow_s = 14
            arrow_x = panel_w + self._gap_w / 2 - arrow_s / 2
            arrow_y = self.height / 2 - 32 + i * 36 + (btn_h - arrow_s) / 2
            paint_glyph_cached(
                context,
                self,
                ("transfer-arrow", i),
                lambda: icon_class(size=arrow_s, color=icon_color),
                arrow_x,
                arrow_y,
                arrow_s,
                color=icon_color,
            )
