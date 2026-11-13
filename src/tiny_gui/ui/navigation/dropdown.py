"""Dropdown 下拉菜单（触发器 + 复用 Menu 的内联菜单浮层）。

- trigger_mode: click / hover
- menu items: MenuItem（danger / disabled / divided）
- 受控 open（``open=True/False`` + ``on_open_change``），placement 支持
  bottomLeft / bottom / bottomRight / topLeft / top / topRight
"""

from typing import Any, Callable, List, Optional, Tuple, Union, cast

from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import TriggerMode
from ..layouts import Container
from ..overlay.anchored_panel import AnchoredPanel
from ..overlay.placement import OverlaySide
from ._menu_items import MenuItem
from .menu import Menu

__all__ = ["Dropdown"]

_PLACEMENTS = {
    "bottomLeft": (OverlaySide.BOTTOM, "start"),
    "bottom": (OverlaySide.BOTTOM, "center"),
    "bottomRight": (OverlaySide.BOTTOM, "end"),
    "topLeft": (OverlaySide.TOP, "start"),
    "top": (OverlaySide.TOP, "center"),
    "topRight": (OverlaySide.TOP, "end"),
}

_CLOSE_DELAY_MS = 140


class _DropdownPanel(AnchoredPanel):
    def __init__(self, dropdown: "Dropdown", *, side: OverlaySide, cross_axis_align: str):
        super().__init__(
            dropdown,
            anchor=dropdown,
            preferred_side=side,
            gap=4.0,
            margin=4.0,
            cross_axis_align=cross_axis_align,
            dismiss_on_outside_click=True,
        )
        self._dropdown = dropdown
        self.menu = Menu(
            items=list(dropdown._items),
            mode="inline",
            on_select=dropdown._on_menu_select,
        )
        self.container = Container(
            child=self.menu,
            width=dropdown.menu_width,
            padding=4,
            color=theme_manager.current_theme.bg_elevated,
            border_color=theme_manager.current_theme.border_secondary,
            border_width=1,
            border_radius=theme_manager.current_theme.border_radius_sm,
            alignment="top_left",
        )
        self.add_child(self.container)
        self.on(EventType.MOUSE_ENTER, lambda e: dropdown._cancel_pending_close())
        self.on(EventType.MOUSE_LEAVE, lambda e: dropdown._schedule_close())

    def _on_overlay_outside_press(self, x: float, y: float):
        self._dropdown._request_open(False)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        child_w, child_h = self.container.layout(
            BoxConstraints.loose(constraints.max_width, constraints.max_height)
        )
        self.width, self.height = constraints.constrain(child_w, child_h)
        self.container.set_bounds_internal(0, 0, self.width, self.height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self.container.paint(context)


class Dropdown(Component):
    """下拉菜单。

    用法::

        Dropdown(
            trigger=Button(text="操作"),
            items=[
                MenuItem("edit", "编辑"),
                MenuItem("delete", "删除", divided=True, **{"danger": True}),
            ],
            on_select=lambda key, item: print(key),
        )
    """

    def __init__(
        self,
        trigger: Component,
        items: Optional[List[Union[MenuItem, dict]]] = None,
        trigger_mode: Union[TriggerMode, str] = TriggerMode.CLICK,
        placement: str = "bottomLeft",
        open: Optional[bool] = None,
        on_open_change: Optional[Callable[[bool], None]] = None,
        on_select: Optional[Callable[[str, MenuItem], None]] = None,
        menu_width: int = 160,
        disabled: bool = False,
        **kwargs,
    ):
        """
        Args:
            trigger: 触发器组件（Button / Text / 任意组件）
            items: 菜单项（MenuItem 或 {label, key, disabled, divided, danger} 字典）
            trigger_mode: 触发方式（click / hover）
            placement: 弹出位置（bottomLeft / bottom / bottomRight / topLeft / top / topRight）
            open: 受控开关（None 非受控；True/False 受控）
            on_open_change: 开合请求回调（受控模式必须自行更新 open）
            on_select: 菜单项选中回调 ``(key, MenuItem)``
            menu_width: 菜单浮层宽度
            disabled: 是否禁用
        """
        super().__init__(**kwargs)
        if not isinstance(trigger, Component):
            raise TypeError("Dropdown.trigger 必须是 Component")
        if placement not in _PLACEMENTS:
            raise ValueError(f"未知 placement {placement!r}，可用: {sorted(_PLACEMENTS)}")

        self._trigger = trigger
        self.add_child(trigger)
        self._items: List[MenuItem] = self._normalize_items(items)
        self._trigger_mode = self.convert_enum(trigger_mode, TriggerMode)
        self._placement = placement
        self._open_setting: Optional[bool] = None
        self._open_state = False
        self._on_open_change = on_open_change
        self._on_select = on_select
        self._menu_width = max(80, int(menu_width))
        self._disabled = bool(disabled)
        self._panel: Optional[_DropdownPanel] = None
        self._close_timer_id: Optional[int] = None

        # 经 property setter 赋值：支持 open=<signal> 的响应式受控绑定
        self.open = cast(Any, open)

        self.on(EventType.MOUSE_CLICK, self._handle_trigger_click)
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter, capture=True)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave, capture=True)
        self.on(EventType.KEY_DOWN, self._handle_key_down)

    # ==================== 配置 ====================

    @staticmethod
    def _normalize_items(items: Optional[List[Union[MenuItem, dict]]]) -> List[MenuItem]:
        normalized: List[MenuItem] = []
        for item in items or []:
            if isinstance(item, MenuItem):
                normalized.append(item)
            elif isinstance(item, dict):
                data = dict(item)
                danger = bool(data.pop("danger", False))
                entry = MenuItem.from_dict(data)
                if danger:
                    entry.extra["danger"] = True
                normalized.append(entry)
            else:
                raise TypeError(f"Dropdown items 只接受 MenuItem 或字典，收到 {type(item).__name__}")
        return normalized

    @property
    def items(self) -> List[MenuItem]:
        return list(self._items)

    @items.setter
    def items(self, value: Optional[List[Union[MenuItem, dict]]]):
        self._items = self._normalize_items(value)
        if self._panel is not None:
            self._panel.menu.items = list(self._items)
        self.request_repaint()

    @property
    def trigger(self) -> Component:
        return self._trigger

    @property
    def trigger_mode(self) -> TriggerMode:
        return self._trigger_mode

    @trigger_mode.setter
    def trigger_mode(self, value: Union[TriggerMode, str]):
        converted = self.convert_enum(value, TriggerMode)
        if self._trigger_mode == converted:
            return
        self._trigger_mode = converted

    @property
    def placement(self) -> str:
        return self._placement

    @placement.setter
    def placement(self, value: str):
        if value not in _PLACEMENTS:
            raise ValueError(f"未知 placement {value!r}，可用: {sorted(_PLACEMENTS)}")
        if self._placement == value:
            return
        self._placement = value
        if self._panel is not None:
            self._panel.dispose_panel()
            self._panel = None
            self._open_state = False
        self.request_repaint()

    @property
    def menu_width(self) -> int:
        return self._menu_width

    @menu_width.setter
    def menu_width(self, value: int):
        normalized = max(80, int(value))
        if self._menu_width == normalized:
            return
        self._menu_width = normalized
        if self._panel is not None:
            self._panel.container.preferred_width = normalized
            self._panel.request_layout()

    @property
    def open(self) -> bool:
        if self._open_setting is not None:
            return bool(self._open_setting)
        return self._open_state

    @open.setter
    def open(self, value: Optional[bool]):
        self._open_setting = value
        if value is not None:
            self._apply_open(bool(value))

    @property
    def on_open_change(self) -> Optional[Callable[[bool], None]]:
        return self._on_open_change

    @on_open_change.setter
    def on_open_change(self, value: Optional[Callable[[bool], None]]):
        self._on_open_change = value

    @property
    def on_select(self) -> Optional[Callable[[str, MenuItem], None]]:
        return self._on_select

    @on_select.setter
    def on_select(self, value: Optional[Callable[[str, MenuItem], None]]):
        self._on_select = value

    @property
    def disabled(self) -> bool:
        return self._disabled

    @disabled.setter
    def disabled(self, value: bool):
        value = bool(value)
        if self._disabled == value:
            return
        self._disabled = value
        if value:
            self._request_open(False)
        self.request_repaint()

    # ==================== 开合 ====================

    def _request_open(self, next_open: bool) -> None:
        if self._disabled and next_open:
            return
        if self._open_setting is not None:
            # 受控：只发请求，由父层更新 open
            if self._on_open_change is not None and next_open != self.open:
                self._on_open_change(next_open)
            return
        self._set_open_state(next_open)

    def _apply_open(self, next_open: bool) -> None:
        if next_open == self._open_state and next_open == (self._panel is not None and self._panel.visible):
            return
        self._set_open_state(next_open)

    def _set_open_state(self, next_open: bool) -> None:
        if next_open:
            self._cancel_pending_close()
            if self._panel is None:
                side, align = _PLACEMENTS[self._placement]
                self._panel = _DropdownPanel(self, side=side, cross_axis_align=align)
            self._panel.open_panel()
            self._open_state = True
            root = self.get_root_window()
            if root is not None:
                root.focus_manager.request_focus(self)
        else:
            if self._panel is not None and self._panel.visible:
                self._panel.close()
            self._open_state = False
        self.request_repaint()

    def _on_menu_select(self, info: Any) -> None:
        key = info.get("key") if isinstance(info, dict) else None
        item = next((entry for entry in self._items if entry.key == key), None)
        self._request_open(False)
        if item is not None and self._on_select is not None:
            self._on_select(item.key, item)

    # ==================== 触发器交互 ====================

    def _handle_trigger_click(self, event):
        if self._disabled:
            return
        if self._trigger_mode == TriggerMode.CLICK:
            self._request_open(not self.open)

    def _handle_mouse_enter(self, event):
        if self._trigger_mode != TriggerMode.HOVER or self._disabled:
            return
        self._cancel_pending_close()
        self._request_open(True)

    def _handle_mouse_leave(self, event):
        if self._trigger_mode != TriggerMode.HOVER:
            return
        if self._panel is not None and self._panel.visible:
            self._schedule_close()
        else:
            self._request_open(False)

    def _handle_key_down(self, event):
        if not hasattr(event, "key") or not event.key:
            return
        if event.key.key_name in ("Escape", "Esc") and self.open:
            self._request_open(False)
            event.stop_propagation()

    def _schedule_close(self) -> None:
        if self._trigger_mode != TriggerMode.HOVER or self._open_setting is not None:
            return
        root = self.get_root_window()
        timer_manager = getattr(root, "timer_manager", None) if root is not None else None
        self._cancel_pending_close()
        if timer_manager is not None:
            self._close_timer_id = timer_manager.set_timer(self._close_after_delay, _CLOSE_DELAY_MS)
        else:
            self._set_open_state(False)

    def _close_after_delay(self) -> None:
        self._close_timer_id = None
        self._request_open(False)

    def _cancel_pending_close(self) -> None:
        if self._close_timer_id is None:
            return
        root = self.get_root_window()
        timer_manager = getattr(root, "timer_manager", None) if root is not None else None
        if timer_manager is not None:
            timer_manager.kill_timer(self._close_timer_id)
        self._close_timer_id = None

    # ==================== 布局 / 绘制 ====================

    def on_mount(self):
        super().on_mount()
        if self._open_setting is not None and self._open_setting:
            self._set_open_state(True)

    def get_preferred_size(self) -> Tuple[float, float]:
        return self._trigger.get_preferred_size()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        width, height = self._trigger.layout(constraints)
        self._trigger.set_bounds_internal(0, 0, width, height)
        self.width, self.height = constraints.constrain(width, height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._trigger.paint(context)

    def on_unmount(self):
        self._cancel_pending_close()
        if self._panel is not None:
            self._panel.dispose_panel()
            self._panel = None
        self._open_state = False
        super().on_unmount()
