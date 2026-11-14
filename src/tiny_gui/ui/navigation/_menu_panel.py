"""共享菜单面板与级联控制器（Menu 弹层 / ContextMenu）。

``MenuPanel`` 只负责一个面板的布局、绘制与行交互；跨面板的级联、hover 同步、
延迟关闭由 ``MenuPanelController`` 统一管理。宿主（Menu / ContextMenu）通过
``MenuPanelHost`` 协议提供行高、宽度、选中态与生命周期钩子。
"""

from typing import TYPE_CHECKING, List, Optional, Protocol, Tuple

from ...core import Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._component_tokens import surface_colors
from ..core import BoxConstraints, Component
from ..overlay.component import OverlayComponent
from ..overlay.placement import OverlayPlacement, OverlaySide
from ._menu_items import (
    ARROW_SIZE,
    DIVIDER_HEIGHT,
    ITEM_PAD_X,
    POPUP_GAP,
    WINDOW_MARGIN,
    MenuItem,
    is_divider_item,
    render_menu_icon,
)

if TYPE_CHECKING:  # pragma: no cover - 仅类型检查
    pass

_AUTO_CLOSE_DELAY_MS = 250


class MenuPanelHost(Protocol):
    """菜单面板的宿主契约（Menu / ContextMenu 共同实现）。"""

    def menu_is_open(self) -> bool: ...

    def menu_item_height(self) -> float: ...

    def menu_panel_width(self, items: List[MenuItem]) -> float: ...

    def menu_label_width(self, label: str) -> float: ...

    def menu_show_icon(self) -> bool: ...

    def menu_active_key(self) -> str: ...

    def menu_controller(self) -> Optional["MenuPanelController"]: ...

    def menu_on_panel_hover(self, panel: "MenuPanel", item: Optional[MenuItem]) -> None: ...

    def menu_on_panel_leave(self, panel: "MenuPanel", x: float, y: float) -> None: ...

    def menu_select_leaf(self, key: str, event=None) -> None: ...

    def menu_close_panels(self) -> None: ...

    def menu_outside_press(self, x: float, y: float) -> None: ...

    def menu_point_in_trigger(self, x: float, y: float) -> bool: ...

    def menu_panel_owner(self) -> Component: ...

    def get_root_window(self): ...


class MenuPanel(OverlayComponent):
    """一层菜单面板（独立锚定浮层条目）。"""

    # 由 MenuPanelController 显式 adopt/release，不使用默认层
    default_layer: Optional[str] = None

    def __init__(
        self,
        host: MenuPanelHost,
        items: List[MenuItem],
        parent_item: Optional[MenuItem],
        level: int,
        placement: OverlayPlacement,
        dismiss_on_outside_click: bool = False,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._host = host
        self.items = items
        self.parent_item = parent_item
        self.level = level
        self.hovered_index = -1
        self.overlay_placement = placement
        self.overlay_dismiss_on_outside_click = dismiss_on_outside_click
        # 由 adopt(show=True) 的可见性切换驱动显示（与 ContextMenu 一致）
        self._visible = False
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel)

    # ==================== 几何 ====================

    @property
    def item_height(self) -> float:
        return self._host.menu_item_height()

    def _row_height(self, item: MenuItem) -> float:
        return DIVIDER_HEIGHT if is_divider_item(item) else self.item_height

    def row_top(self, index: int) -> float:
        """第 index 行的顶部 y（行高逐行累加，分割线行更矮）。"""
        return sum(self._row_height(it) for it in self.items[:index])

    def get_preferred_size(self) -> Tuple[float, float]:
        return (
            self._host.menu_panel_width(self.items),
            sum(self._row_height(it) for it in self.items),
        )

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width, self.height = constraints.constrain(pref_w, pref_h)
        return (self.width, self.height)

    def contains(self, mx: float, my: float) -> bool:
        """窗口坐标命中（测试/级联同步使用）。"""
        ax, ay = self.get_absolute_position()
        return ax <= mx < ax + self.width and ay <= my < ay + self.height

    def _row_at(self, ly: float) -> int:
        """局部 y 命中的行下标（含分割线行），未命中返回 -1。"""
        if ly < 0 or ly > self.height:
            return -1
        top = 0.0
        for i, item in enumerate(self.items):
            bottom = top + self._row_height(item)
            if top <= ly < bottom:
                return i
            top = bottom
        return -1

    def index_at(self, mx: float, my: float) -> int:
        """返回窗口坐标 (mx, my) 命中的菜单项下标，未命中返回 -1。"""
        if not self.contains(mx, my):
            return -1
        ax, ay = self.get_absolute_position()
        return self._row_at(my - ay)

    def _item_at_local(self, lx: float, ly: float) -> Tuple[Optional[MenuItem], int]:
        if lx < 0 or ly < 0 or lx > self.width or ly > self.height:
            return None, -1
        idx = self._row_at(ly)
        if idx < 0:
            return None, -1
        item = self.items[idx]
        if is_divider_item(item):
            return None, -1
        return item, idx

    # ==================== 事件处理 ====================

    def _handle_mouse_move(self, event):
        host = self._host
        if not host.menu_is_open():
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        item, idx = self._item_at_local(event.local_x, event.local_y)
        if idx != self.hovered_index:
            self.hovered_index = idx
            self.request_repaint()
        if item is not None and item.disabled:
            item = None
        self.set_cursor(CursorType.HAND if item is not None else CursorType.ARROW)
        host.menu_on_panel_hover(self, item)

    def _handle_mouse_down(self, event):
        host = self._host
        if not host.menu_is_open():
            return
        if not hasattr(event, "mouse") or not event.mouse:
            host.menu_close_panels()
            return
        item, _idx = self._item_at_local(event.local_x, event.local_y)
        # 面板内按下由面板消费，避免冒泡到下层内容
        event.stop_propagation()
        if getattr(event.mouse, "button", "left") != "left":
            return
        if item is None or item.disabled:
            return
        if item.children:
            controller = host.menu_controller()
            if controller is not None:
                controller.sync_subpanels(self, item)
        else:
            host.menu_select_leaf(item.key, event)

    def _handle_mouse_leave(self, event):
        if not self._host.menu_is_open():
            return
        mouse = getattr(event, "mouse", None)
        x = float(getattr(mouse, "x", -1.0))
        y = float(getattr(mouse, "y", -1.0))
        self._host.menu_on_panel_leave(self, x, y)

    def _handle_mouse_wheel(self, event):
        if not self._host.menu_is_open():
            return
        self._host.menu_close_panels()
        event.stop_propagation()

    def _on_overlay_outside_press(self, x: float, y: float):
        self._host.menu_outside_press(x, y)

    # ==================== 渲染 ====================

    def render(self, context: IGraphicsContext):
        host = self._host
        if not host.menu_is_open():
            return
        t = theme_manager.current_theme
        font_size = t.font_size_base
        font = Font(size=font_size, weight=400)
        active_font = Font(size=font_size, weight=500)
        panel_radius = t.border_radius_sm
        active_key = host.menu_active_key()
        show_icon = host.menu_show_icon()

        # antd 语义：浮层用 colorBgElevated + colorBorderSecondary 边框
        context.draw_rectangle(
            Rect(0, 0, self.width, self.height),
            fill_color=t.bg_elevated,
            border_color=t.border_secondary,
            border_width=1,
            radius=panel_radius,
        )

        has_icon_col = any(it.checked is not None for it in self.items) or (
            show_icon and any(it.icon for it in self.items)
        )

        row_y = 0.0
        for i, item in enumerate(self.items):
            if row_y >= self.height:
                break
            row_h = self._row_height(item)

            # 独立分割项（空标签 + divided）：整行就是一根线
            if is_divider_item(item):
                context.draw_rectangle(
                    Rect(8, row_y + (row_h - 1) / 2, self.width - 16, 1),
                    fill_color=t.border_secondary,
                )
                row_y += row_h
                continue

            is_active = item.key == active_key
            is_hovered = i == self.hovered_index and not item.disabled

            # 分割线（divided 项顶部，首行不画）
            if item.divided and i > 0:
                context.draw_rectangle(
                    Rect(8, row_y, self.width - 16, 1),
                    fill_color=t.border_secondary,
                )

            # 选中项 primary_bg / hover fill_tertiary（antd 语义）
            if is_active or is_hovered:
                context.draw_rectangle(
                    Rect(4, row_y + 1, self.width - 8, row_h - 2),
                    fill_color=surface_colors(t).bg if is_active else t.fill_tertiary,
                    radius=panel_radius,
                )

            if item.disabled:
                color_obj = t.text_disabled
            elif is_active or is_hovered:
                color_obj = t.primary
            else:
                color_obj = t.text

            content_x = ITEM_PAD_X
            if has_icon_col:
                slot_w = font_size + 4
                if item.checked:
                    context.draw_text(
                        "✓",
                        Rect(content_x, row_y + (row_h - font_size) / 2, slot_w, font_size),
                        font,
                        color_obj,
                    )
                elif item.icon and show_icon:
                    render_menu_icon(
                        context,
                        item.icon,
                        content_x,
                        row_y + (row_h - font_size) / 2,
                        slot_w,
                        font_size,
                        font,
                        color_obj,
                        host=self,
                    )
                content_x += slot_w + 6

            context.draw_text(
                item.label,
                Rect(
                    content_x,
                    row_y + (row_h - font_size) / 2,
                    host.menu_label_width(item.label) + 6,
                    font_size,
                ),
                active_font if is_active else font,
                color_obj,
            )

            if item.shortcut:
                shortcut_size = t.font_size_sm
                shortcut_w = estimate_text_width(item.shortcut, shortcut_size)
                shortcut_right = self.width - ITEM_PAD_X
                if item.children:
                    shortcut_right -= ARROW_SIZE + 8
                shortcut_color = t.text_disabled if item.disabled else t.text_tertiary
                context.draw_text(
                    item.shortcut,
                    Rect(
                        shortcut_right - shortcut_w,
                        row_y + (row_h - shortcut_size) / 2,
                        shortcut_w,
                        shortcut_size,
                    ),
                    Font(size=shortcut_size),
                    shortcut_color,
                )

            if item.children:
                from ..display.icons import Right

                arrow = Right(
                    size=ARROW_SIZE,
                    color=t.text_disabled if item.disabled else t.text,
                )
                arrow.parent = self
                arrow.layout(BoxConstraints.tight(ARROW_SIZE, ARROW_SIZE))
                arrow.set_bounds_internal(
                    self.width - ITEM_PAD_X - ARROW_SIZE,
                    row_y + (row_h - ARROW_SIZE) / 2,
                    ARROW_SIZE,
                    ARROW_SIZE,
                )
                arrow.update_absolute_position()
                arrow.paint(context)

            row_y += row_h


class MenuPanelController:
    """多级菜单面板协调器（入栈/出栈、hover 级联、延迟关闭）。"""

    def __init__(self, host: MenuPanelHost, *, dispose_root: bool = True):
        self._host = host
        self._dispose_root = dispose_root
        self._panels: List[MenuPanel] = []
        self._root: Optional[MenuPanel] = None
        self._auto_close_timer_id: Optional[int] = None

    @property
    def root_panel(self) -> Optional[MenuPanel]:
        return self._root

    @property
    def panels(self) -> Tuple[MenuPanel, ...]:
        return tuple(self._panels)

    @property
    def deepest_panel(self) -> Optional[MenuPanel]:
        return self._panels[-1] if self._panels else None

    # ==================== 面板构建 ====================

    def build_root_panel(
        self,
        items: List[MenuItem],
        parent_item: Optional[MenuItem],
        placement: OverlayPlacement,
        dismiss_on_outside_click: bool = True,
    ) -> MenuPanel:
        """构建并采用根面板（重置所有级联面板）。"""
        self.close_all()
        panel = MenuPanel(
            self._host,
            items,
            parent_item,
            level=0,
            placement=placement,
            dismiss_on_outside_click=dismiss_on_outside_click,
        )
        self._root = panel
        self._panels.append(panel)
        self._push(panel)
        return panel

    def attach_root_panel(self, panel: MenuPanel) -> None:
        """注册已由外部 adopt 的根面板（ContextMenu 自身即根面板）。"""
        self.close_all()
        self._root = panel
        self._panels.append(panel)

    def sync_subpanels(self, panel: MenuPanel, hovered_item: Optional[MenuItem]) -> bool:
        """hover 同步级联面板：截断更深层，hover 项有子菜单时向右展开。"""
        try:
            level = self._panels.index(panel)
        except ValueError:
            return False
        changed = False
        while len(self._panels) > level + 1:
            self._dispose_panel(self._panels.pop())
            changed = True
        if hovered_item is not None and hovered_item.children:
            already_open = (
                level + 1 < len(self._panels)
                and self._panels[level + 1].parent_item is hovered_item
            )
            if not already_open:
                placement = OverlayPlacement(
                    anchor=panel,
                    preferred_side=OverlaySide.RIGHT,
                    offset=(POPUP_GAP, self._row_offset(panel, hovered_item)),
                    margin=WINDOW_MARGIN,
                )
                sub = MenuPanel(
                    self._host,
                    hovered_item.children,
                    parent_item=hovered_item,
                    level=level + 1,
                    placement=placement,
                    dismiss_on_outside_click=False,
                )
                self._panels.append(sub)
                self._push(sub)
                changed = True
        return changed

    def close_deepest(self) -> Optional[MenuPanel]:
        """关闭最深层子面板（根面板保留）。"""
        if len(self._panels) <= 1:
            return None
        panel = self._panels.pop()
        self._dispose_panel(panel)
        return panel

    # ==================== 键盘导航 ====================

    def active_panel(self) -> Optional[MenuPanel]:
        """当前接收键盘导航的面板（最深层）。"""
        return self.deepest_panel or self._root

    def move_hover(self, delta: int) -> bool:
        """在当前面板内移动高亮项（跳过禁用项与分割线）。"""
        panel = self.active_panel()
        if panel is None or not panel.items:
            return False
        count = len(panel.items)
        index = panel.hovered_index
        for _ in range(count):
            if index < 0:
                index = 0 if delta > 0 else count - 1
            else:
                index = (index + delta) % count
            item = panel.items[index]
            if not item.disabled and not is_divider_item(item):
                panel.hovered_index = index
                panel.request_repaint()
                return True
        return False

    def focus_first(self, panel: MenuPanel) -> None:
        """把面板高亮定位到第一个可用项。"""
        for index, item in enumerate(panel.items):
            if not item.disabled and not is_divider_item(item):
                panel.hovered_index = index
                panel.request_repaint()
                return

    def activate_hovered(self, event=None) -> bool:
        """Enter：有子菜单则展开，叶子项交给宿主选择。"""
        panel = self.active_panel()
        if panel is None:
            return False
        index = panel.hovered_index
        if index < 0 or index >= len(panel.items):
            return False
        item = panel.items[index]
        if item.disabled or is_divider_item(item):
            return False
        if item.children:
            return self.open_hovered_submenu()
        self._host.menu_select_leaf(item.key, event)
        return True

    def open_hovered_submenu(self) -> bool:
        """→：展开当前高亮项的子菜单并聚焦首项。"""
        panel = self.active_panel()
        if panel is None:
            return False
        index = panel.hovered_index
        if index < 0 or index >= len(panel.items):
            return False
        item = panel.items[index]
        if item.disabled or not item.children:
            return False
        self.sync_subpanels(panel, item)
        subpanel = self.deepest_panel
        if subpanel is not None and subpanel is not panel:
            self.focus_first(subpanel)
            return True
        return False

    def handle_key(self, event) -> bool:
        """处理菜单键盘事件；返回是否已消费。"""
        if not self._host.menu_is_open():
            return False
        key_name = getattr(getattr(event, "key", None), "key_name", "")
        if key_name in ("ArrowDown", "ArrowUp"):
            self.move_hover(1 if key_name == "ArrowDown" else -1)
            return True
        if key_name == "ArrowRight":
            self.open_hovered_submenu()
            return True
        if key_name == "ArrowLeft":
            self.close_deepest()
            return True
        if key_name == "Enter":
            self.activate_hovered(event)
            return True
        if key_name == "Escape":
            self._host.menu_close_panels()
            return True
        return False

    def _push(self, panel: MenuPanel):
        root = self._host.get_root_window()
        if root is None:
            return
        root.overlay_host.adopt(
            panel,
            layer="popover",
            owner=self._host.menu_panel_owner(),
            placement=panel.overlay_placement,
            dismiss_on_outside_click=panel.overlay_dismiss_on_outside_click,
        )

    def _dispose_panel(self, panel: MenuPanel):
        root = self._host.get_root_window()
        if root is not None:
            root.overlay_host.dispose(panel)

    @staticmethod
    def _row_offset(panel: MenuPanel, item: MenuItem) -> float:
        for i, it in enumerate(panel.items):
            if it is item:
                return panel.row_top(i)
        return 0.0

    # ==================== 查询 / 关闭 ====================

    def level_of(self, panel: MenuPanel) -> int:
        try:
            return self._panels.index(panel)
        except ValueError:
            return -1

    def point_in_panels(self, x: float, y: float, min_level: int = 0) -> bool:
        return any(p.level >= min_level and p.contains(x, y) for p in self._panels)

    def point_in_bar(self, x: float, y: float) -> bool:
        return self._host.menu_point_in_trigger(x, y)

    def close_all(self):
        self.cancel_auto_close()
        while self._panels:
            panel = self._panels.pop()
            if panel is self._root and not self._dispose_root:
                continue
            self._dispose_panel(panel)
        self._root = None

    # ==================== 延迟关闭 ====================

    def schedule_auto_close(self):
        """鼠标移出所有浮层区域后延迟关闭（面板间隙穿越时不闪烁）。"""
        if self._auto_close_timer_id is not None:
            return
        root = self._host.get_root_window()
        if root is None:
            return
        self._auto_close_timer_id = root.timer_manager.set_timer(
            self._auto_close_tick, _AUTO_CLOSE_DELAY_MS
        )

    def cancel_auto_close(self):
        if self._auto_close_timer_id is not None:
            root = self._host.get_root_window()
            if root is not None:
                root.timer_manager.kill_timer(self._auto_close_timer_id)
            self._auto_close_timer_id = None

    def _auto_close_tick(self):
        self._auto_close_timer_id = None
        if self._host.menu_is_open():
            self._host.menu_close_panels()


__all__ = ["MenuPanel", "MenuPanelController", "MenuPanelHost"]
