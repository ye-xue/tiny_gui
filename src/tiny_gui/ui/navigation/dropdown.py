"""Dropdown 下拉菜单（触发器 + 复用 Menu 的内联菜单浮层）。

- child: 触发器组件；menu: 菜单项列表（或 ``{"items": [...]}``）
- trigger: 触发方式，接受 ``"click"`` / ``"hover"`` 或其序列（多触发）
- menu items: MenuItem（danger / disabled / divided）
- 受控 open（``open=True/False`` + ``on_open_change``），placement 支持
  bottomLeft / bottom / bottomRight / topLeft / top / topRight
"""

from typing import Any, Callable, FrozenSet, List, Optional, Tuple, Union, cast

from ...core import Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from .._metrics import dropdown_metrics, resolve_component_tokens
from .._trigger_modes import TriggerSelection, normalize_trigger_modes
from ..core import BoxConstraints, Component
from ..enums import TriggerMode
from ..feedback._shadow import paint_shadow_group, shadow_group_bounds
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

_DROPDOWN_TRIGGERS = frozenset({TriggerMode.CLICK, TriggerMode.HOVER})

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
            items=list(dropdown._menu_items),
            mode="inline",
            on_select=dropdown._on_menu_select,
        )
        self.container = Container(
            child=self.menu,
            width=dropdown.menu_width,
            alignment="top_left",
        )
        self._sync_surface()
        self.add_child(self.container)
        self.on(EventType.MOUSE_ENTER, lambda e: dropdown._cancel_pending_close())
        self.on(EventType.MOUSE_LEAVE, lambda e: dropdown._schedule_close())

    def _sync_surface(self) -> None:
        """按当前主题刷新浮层表面（B3-1：Dropdown 面板跨主题不得冻结）。

        面板关闭只隐藏、不销毁（同一实例复用），因此颜色 / 圆角 / 内边距必须
        在每次 layout 重新读取，不能在构造期把 ``current_theme`` 快照进 Container。
        表面语言 = bg_elevated + 次级阴影 + 表面圆角（阴影由面板自身绘制）。
        """
        tokens = resolve_component_tokens("Dropdown")
        container = self.container
        container.bg_color = tokens["panel_bg"]
        container.border_color = None
        container.border_width = 0
        container.border_radius = int(tokens["border_radius"])
        container.padding = dropdown_metrics()["padding"]

    def _on_overlay_outside_press(self, x: float, y: float):
        self._dropdown._request_open(False)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self._sync_surface()
        child_w, child_h = self.container.layout(
            BoxConstraints.loose(constraints.max_width, constraints.max_height)
        )
        self.width, self.height = constraints.constrain(child_w, child_h)
        self.container.set_bounds_internal(0, 0, self.width, self.height)
        return (self.width, self.height)

    def _render_content(self, context: IGraphicsContext):
        # 次级阴影先于面板表面绘制（浮层条目内部局部坐标；pose 变换由基类施加）
        paint_shadow_group(
            context,
            Rect(0.0, 0.0, self.width, self.height),
            float(resolve_component_tokens("Dropdown")["border_radius"]),
        )
        self.container.paint(context)

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界：pose 绘制范围 ∪ 次级阴影外扩（AGENTS §18）。"""
        left, top, width, height = super().paint_bounds()
        sx, sy, sw, sh = shadow_group_bounds(self.width, self.height)
        right = max(left + width, sx + sw)
        bottom = max(top + height, sy + sh)
        left = min(left, sx)
        top = min(top, sy)
        return (left, top, right - left, bottom - top)


class Dropdown(Component):
    """下拉菜单。

    用法::

        Dropdown(
            child=Button(text="操作"),
            menu=[
                MenuItem("edit", "编辑"),
                MenuItem("delete", "删除", divided=True, **{"danger": True}),
            ],
            trigger="click",
            on_select=lambda key, item: print(key),
        )
    """

    def __init__(
        self,
        child: Component,
        menu: Optional[Union[List[Union[MenuItem, dict]], dict]] = None,
        trigger: TriggerSelection = "click",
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
            child: 触发器组件（Button / Text / 任意组件）
            menu: 菜单项列表（MenuItem 或 {label, key, disabled, divided, danger} 字典），
                也接受 ``{"items": [...]}``
            trigger: 触发方式（``"click"`` / ``"hover"`` 或其序列）
            placement: 弹出位置（bottomLeft / bottom / bottomRight / topLeft / top / topRight）
            open: 受控开关（None 非受控；True/False 受控）
            on_open_change: 开合请求回调（受控模式必须自行更新 open）
            on_select: 菜单项选中回调 ``(key, MenuItem)``
            menu_width: 菜单浮层宽度
            disabled: 是否禁用
        """
        super().__init__(**kwargs)
        if not isinstance(child, Component):
            raise TypeError("Dropdown.child 必须是 Component")
        if placement not in _PLACEMENTS:
            raise ValueError(f"未知 placement {placement!r}，可用: {sorted(_PLACEMENTS)}")

        self._child: Component = child
        self.add_child(child)
        self._menu_items: List[MenuItem] = self._normalize_menu(menu)
        self._triggers = normalize_trigger_modes(
            trigger, allowed=_DROPDOWN_TRIGGERS, param_name="Dropdown.trigger"
        )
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
        # ENTER / LEAVE 用目标阶段：捕获阶段会收到子组件自身的 LEAVE，
        # 把「移入触发器子组件」误判为整体移出（红线 8）。DOM 语义下容器
        # 只在自己的有效悬停区域进出时收到 ENTER/LEAVE。
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.KEY_DOWN, self._handle_key_down)

    # ==================== 配置 ====================

    @staticmethod
    def _normalize_menu(
        menu: Optional[Union[List[Union[MenuItem, dict]], dict]],
    ) -> List[MenuItem]:
        if menu is None:
            raw_items: List[Union[MenuItem, dict]] = []
        elif isinstance(menu, dict):
            unknown = set(menu) - {"items"}
            if unknown:
                raise ValueError(f"Dropdown.menu 不支持键 {sorted(unknown)}，仅支持 'items'")
            raw_items = list(menu.get("items") or [])
        elif isinstance(menu, (list, tuple)):
            raw_items = list(menu)
        else:
            raise TypeError(
                f"Dropdown.menu 只接受列表或 {{'items': [...]}}，收到 {type(menu).__name__}"
            )

        normalized: List[MenuItem] = []
        for item in raw_items:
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
                raise TypeError(
                    f"Dropdown.menu 只接受 MenuItem 或字典，收到 {type(item).__name__}"
                )
        return normalized

    @property
    def child(self) -> Component:
        """触发器组件。"""
        return self._child

    @child.setter
    def child(self, value: Component):
        if not isinstance(value, Component):
            raise TypeError("Dropdown.child 必须是 Component")
        if value is self._child:
            return
        previous = self._child
        self._child = value
        self.replace_child(previous, value)

    @property
    def menu(self) -> List[MenuItem]:
        return list(self._menu_items)

    @menu.setter
    def menu(self, value: Optional[Union[List[Union[MenuItem, dict]], dict]]):
        self._menu_items = self._normalize_menu(value)
        if self._panel is not None:
            self._panel.menu.items = list(self._menu_items)
        self.request_repaint()

    @property
    def trigger(self) -> FrozenSet[TriggerMode]:
        return self._triggers

    @trigger.setter
    def trigger(self, value: TriggerSelection):
        converted = normalize_trigger_modes(
            value, allowed=_DROPDOWN_TRIGGERS, param_name="Dropdown.trigger"
        )
        if self._triggers == converted:
            return
        self._triggers = converted
        if TriggerMode.CLICK not in converted:
            self._request_open(False)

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
        item = next((entry for entry in self._menu_items if entry.key == key), None)
        self._request_open(False)
        if item is not None and self._on_select is not None:
            self._on_select(item.key, item)

    # ==================== 触发器交互 ====================

    def _handle_trigger_click(self, event):
        if self._disabled:
            return
        if TriggerMode.CLICK in self._triggers:
            self._request_open(not self.open)

    def _handle_mouse_enter(self, event):
        if TriggerMode.HOVER not in self._triggers or self._disabled:
            return
        self._cancel_pending_close()
        self._request_open(True)

    def _handle_mouse_leave(self, event):
        if TriggerMode.HOVER not in self._triggers:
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
        if TriggerMode.HOVER not in self._triggers or self._open_setting is not None:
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
        return self._child.get_preferred_size()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        width, height = self._child.layout(constraints)
        self._child.set_bounds_internal(0, 0, width, height)
        self.width, self.height = constraints.constrain(width, height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._child.paint(context)

    def on_unmount(self):
        self._cancel_pending_close()
        if self._panel is not None:
            self._panel.dispose_panel()
            self._panel = None
        self._open_state = False
        super().on_unmount()
