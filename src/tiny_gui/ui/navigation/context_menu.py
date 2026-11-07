"""上下文菜单（右键菜单）

统一入口是窗口级服务 ``window.context_menu.show(...)``：

- 菜单是 ``popover`` 层的浮层条目，以请求点为锚，不进入目标组件子树；
- 打开时按窗口边缘自动翻转 / 夹取；
- 点击外部关闭并消费该次点击（菜单是模态式临时浮层）；
- 默认打开时接管焦点，↑ / ↓ / Enter / Esc 直接作用于菜单，关闭后焦点归还；
  ``take_focus=False`` 时保持调用方焦点（文本菜单保留选区），键盘走宿主捕获阶段；
- 支持 ``MenuItem.children`` 级联子菜单（鼠标悬停 / 点击 / → 展开，← 收起）。

组件本身即根菜单面板；创建 / 销毁 / 替换由 ``ContextMenuService`` 统一管理。
"""

from typing import Callable, List, Optional, Sequence, Tuple

from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import context_menu_metrics
from ..core import Component
from ..overlay.placement import OverlayPlacement, OverlaySide
from ._menu_items import MenuItem, is_divider_item
from ._menu_panel import MenuPanel, MenuPanelController

# 图标槽位 = 字号 + 4（与 Menu 行布局一致）
_ICON_SLOT_EXTRA = 4.0
_ICON_GAP = 6.0
# 文字右侧呼吸空间
_LABEL_TRAILING = 8.0


class ContextMenu(MenuPanel):
    """上下文菜单根面板（由 ``window.context_menu`` 创建与销毁）。"""

    default_layer = "popover"

    # 面板距窗口客户区边缘的最小间距
    VIEWPORT_MARGIN = 4.0

    def __init__(
        self,
        items: Sequence[MenuItem],
        on_select: Optional[Callable[[str], None]] = None,
        on_close: Optional[Callable[[], None]] = None,
        take_focus: bool = True,
        **kwargs,
    ) -> None:
        """
        Args:
            items: 菜单项（``MenuItem``，支持 ``children`` 级联子菜单）。
            on_select: 选中叶子项回调，接收 ``MenuItem.key``。
            on_close: 菜单关闭回调（外点 / Esc / 选中项 / 主动 close 均触发一次）。
            take_focus: 打开时是否接管焦点。文本编辑类菜单传 False，避免
                FOCUS_OUT 清空选择；键盘导航改由 OverlayHost 捕获阶段处理。
        """
        if not items:
            raise ValueError("ContextMenu requires at least one item")

        # 宿主状态必须先于 MenuPanel.__init__ 就绪（host=self）
        self._on_select = on_select
        self._on_close = on_close
        self._take_focus = take_focus
        self._closed = False
        self._input_target: Optional[Component] = None
        self._previous_focus: Optional[Component] = None
        self._overlay: Optional[MenuPanelController] = None

        super().__init__(
            host=self,
            items=list(items),
            parent_item=None,
            level=0,
            placement=self._default_placement(),
            dismiss_on_outside_click=True,
        )
        self.overlay_consume_outside_press = True

        self._overlay = MenuPanelController(self, dispose_root=False)
        self._overlay.attach_root_panel(self)

        self.on(EventType.KEY_DOWN, self._handle_key_down)
        self.on(EventType.CONTEXT_MENU, self._handle_context_menu)
        self.on(EventType.FOCUS_OUT, self._handle_focus_out)

    # ==================== 配置 ====================

    @property
    def on_select(self) -> Optional[Callable[[str], None]]:
        return self._on_select

    @property
    def on_close(self) -> Optional[Callable[[], None]]:
        return self._on_close

    def place_at(self, x: float, y: float) -> None:
        """以窗口客户区坐标点 ``(x, y)`` 为锚点设置放置描述（show 前调用）。"""
        self.overlay_placement = _point_placement(x, y, self.VIEWPORT_MARGIN)

    def _default_placement(self) -> OverlayPlacement:
        return _point_placement(0.0, 0.0, self.VIEWPORT_MARGIN)

    # ==================== MenuPanelHost 协议 ====================

    def menu_is_open(self) -> bool:
        return self.visible

    def menu_item_height(self) -> float:
        return float(context_menu_metrics()["item_height"])

    def menu_panel_width(self, items: List[MenuItem]) -> float:
        metrics = context_menu_metrics()
        font_size = theme_manager.current_theme.font_size_base
        label_width = max((self.menu_label_width(item.label) for item in items), default=0.0)
        width = float(metrics["padding_x"]) * 2 + label_width + _LABEL_TRAILING
        if any(item.icon for item in items):
            width += font_size + _ICON_SLOT_EXTRA + _ICON_GAP
        return max(width, float(metrics["min_width"]))

    def menu_label_width(self, label: str) -> float:
        return estimate_text_width(label, theme_manager.current_theme.font_size_base)

    def menu_show_icon(self) -> bool:
        return True

    def menu_active_key(self) -> str:
        return ""

    def menu_controller(self) -> Optional[MenuPanelController]:
        return self._overlay

    def menu_on_panel_hover(self, panel: MenuPanel, item: Optional[MenuItem]) -> None:
        controller = self._overlay
        if controller is not None and controller.sync_subpanels(panel, item):
            self.request_repaint()

    def menu_on_panel_leave(self, panel: MenuPanel, x: float, y: float) -> None:
        # 原生右键菜单：鼠标移出面板不自动关闭
        pass

    def menu_select_leaf(self, key: str) -> None:
        self._select_leaf(key)

    def menu_close_panels(self) -> None:
        self._close_popup()

    def menu_outside_press(self, x: float, y: float) -> None:
        self.hide()

    def menu_point_in_trigger(self, x: float, y: float) -> bool:
        return False

    def menu_panel_owner(self) -> Component:
        return self

    # ==================== 选择 / 关闭 ====================

    def _select_leaf(self, key: str) -> None:
        callback = self._on_select
        # 先关菜单再执行动作：动作可能打开对话框 / 销毁声明组件
        self._close_popup()
        if callback is not None:
            callback(key)

    def _close_popup(self) -> None:
        controller = self._overlay
        if controller is not None:
            controller.close_all()
        self.hide()

    def _handle_context_menu(self, event) -> None:
        # 菜单内再次右键：关闭并吞掉，不再向声明处冒泡重新打开
        self.hide()
        event.stop_propagation()

    def _handle_focus_out(self, event) -> None:
        # Tab / 程序化焦点转移：菜单失去焦点即关闭，避免“可见但键盘失效”的僵尸菜单
        self.hide()

    # ==================== 键盘导航 ====================

    def _active_panel(self) -> MenuPanel:
        controller = self._overlay
        deepest = controller.deepest_panel if controller is not None else None
        return deepest if deepest is not None else self

    def _handle_key_down(self, event) -> None:
        if not self.visible:
            return
        key = getattr(event, "key", None)
        key_name = getattr(key, "key_name", "")
        if key_name in ("ArrowDown", "ArrowUp"):
            self._move_hover(1 if key_name == "ArrowDown" else -1)
            event.stop_propagation()
        elif key_name == "ArrowRight":
            self._open_hovered_submenu()
            event.stop_propagation()
        elif key_name == "ArrowLeft":
            self._close_deepest_panel()
            event.stop_propagation()
        elif key_name == "Enter":
            self._activate_hovered()
            event.stop_propagation()
        elif key_name == "Escape":
            self._close_popup()
            event.stop_propagation()

    def _move_hover(self, delta: int) -> None:
        panel = self._active_panel()
        if not panel.items:
            return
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
                return

    def _activate_hovered(self) -> None:
        panel = self._active_panel()
        index = panel.hovered_index
        if index < 0 or index >= len(panel.items):
            return
        item = panel.items[index]
        if item.disabled or is_divider_item(item):
            return
        if item.children:
            self._open_hovered_submenu()
        else:
            self._select_leaf(item.key)

    def _open_hovered_submenu(self) -> None:
        panel = self._active_panel()
        index = panel.hovered_index
        if index < 0 or index >= len(panel.items):
            return
        item = panel.items[index]
        if item.disabled or not item.children:
            return
        controller = self._overlay
        if controller is None:
            return
        controller.sync_subpanels(panel, item)
        subpanel = controller.deepest_panel
        if subpanel is not None and subpanel is not panel:
            self._focus_first(subpanel)

    def _focus_first(self, panel: MenuPanel) -> None:
        for index, item in enumerate(panel.items):
            if not item.disabled and not is_divider_item(item):
                panel.hovered_index = index
                panel.request_repaint()
                return

    def _close_deepest_panel(self) -> None:
        controller = self._overlay
        if controller is not None:
            controller.close_deepest()

    # ==================== 生命周期 ====================

    def on_unmount(self):
        self._unregister_global_wheel()
        self._restore_focus()
        if self._overlay is not None:
            self._overlay.close_all()
        super().on_unmount()

    def _global_input_target(self) -> Optional[Component]:
        root = self.get_root_window()
        return getattr(root, "overlay_host", None) if root is not None else None

    def _register_global_wheel(self) -> None:
        """窗口级捕获：滚轮收起菜单；未接管焦点时键盘导航也走这里。"""
        target = self._global_input_target()
        if target is None or self._input_target is target:
            return
        self._unregister_global_wheel()
        target.on(EventType.MOUSE_WHEEL, self._handle_global_wheel, capture=True)
        target.on(EventType.KEY_DOWN, self._handle_key_down, capture=True)
        self._input_target = target

    def _unregister_global_wheel(self) -> None:
        target = self._input_target
        if target is None:
            return
        target.off(EventType.MOUSE_WHEEL, self._handle_global_wheel, capture=True)
        target.off(EventType.KEY_DOWN, self._handle_key_down, capture=True)
        self._input_target = None

    def _handle_global_wheel(self, event) -> None:
        if not self.visible:
            return
        self._close_popup()
        event.stop_propagation()

    def _take_over_focus(self) -> None:
        """菜单打开时接管焦点（原生菜单语义），关闭后归还。"""
        root = self.get_root_window()
        focus_manager = getattr(root, "focus_manager", None) if root is not None else None
        if focus_manager is None:
            return
        current = focus_manager.get_focused()
        if current is not self:
            self._previous_focus = current
        self.request_focus()

    def _restore_focus(self) -> None:
        previous = self._previous_focus
        self._previous_focus = None
        if previous is None:
            return
        root = self.get_root_window()
        focus_manager = getattr(root, "focus_manager", None) if root is not None else None
        if focus_manager is None:
            return
        if focus_manager.get_focused() is self and getattr(previous, "_is_mounted", False):
            focus_manager.request_focus(previous)

    def _on_show(self):
        self._closed = False
        if self._overlay is not None and not self._overlay.panels:
            self._overlay.attach_root_panel(self)
        self._register_global_wheel()
        if self._take_focus:
            self._take_over_focus()

    def _on_hide(self):
        if self._closed:
            return
        self._closed = True
        if self._overlay is not None:
            self._overlay.close_all()
        self._unregister_global_wheel()
        self._restore_focus()
        self.set_cursor(CursorType.ARROW)
        callback = self._on_close
        if callback is not None:
            callback()


def _point_placement(x: float, y: float, margin: float) -> OverlayPlacement:
    point_x = float(x)
    point_y = float(y)

    def _point_rect() -> Tuple[float, float, float, float]:
        return (point_x, point_y, 0.0, 0.0)

    return OverlayPlacement(
        anchor=None,
        anchor_rect_provider=_point_rect,
        preferred_side=OverlaySide.BOTTOM,
        offset=(0.0, 0.0),
        margin=margin,
        cross_axis_align="start",
    )


__all__ = ["ContextMenu"]
