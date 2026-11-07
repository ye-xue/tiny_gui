"""上下文菜单（右键菜单）

统一入口是窗口级服务 ``window.context_menu.show(...)``：

- 菜单是 ``popover`` 层的浮层条目，以请求点为锚，不进入目标组件子树；
- 打开时按窗口边缘自动翻转 / 夹取；
- 点击外部关闭并消费该次点击（菜单是模态式临时浮层）；
- 打开时接管焦点，↑ / ↓ / Enter / Esc 直接作用于菜单，关闭后焦点归还；
- 仅支持单层菜单项（``MenuItem.children`` 暂不支持，传入即报错）。

组件本身只负责“一次菜单面板”的展示与交互；创建 / 销毁 / 替换由
``ContextMenuService`` 统一管理。
"""

from typing import Callable, List, Optional, Sequence, Tuple

from ...core import Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import context_menu_metrics
from ..core import BoxConstraints, Component
from ..overlay.component import OverlayComponent
from ..overlay.placement import OverlayPlacement, OverlaySide
from .menu import DIVIDER_HEIGHT, MenuItem, is_divider_item, render_menu_icon

# 图标槽位 = 字号 + 4（与 Menu 行布局一致）
_ICON_SLOT_EXTRA = 4.0
_ICON_GAP = 6.0
# 文字右侧呼吸空间
_LABEL_TRAILING = 8.0


class ContextMenu(OverlayComponent):
    """单层上下文菜单面板（由 ``window.context_menu`` 创建与销毁）。

    公开行为入口只有 ``window.context_menu.show(...)``；直接实例化后需要自行
    adopt / 销毁，通常不推荐。
    """

    default_layer = "popover"

    # 面板距窗口客户区边缘的最小间距
    VIEWPORT_MARGIN = 4.0

    def __init__(
        self,
        items: Sequence[MenuItem],
        on_select: Optional[Callable[[str], None]] = None,
        on_close: Optional[Callable[[], None]] = None,
        **kwargs,
    ) -> None:
        """
        Args:
            items: 菜单项（``MenuItem``）；控件在打开时求值，菜单期间保持静态。
            on_select: 选中叶子项回调，接收 ``MenuItem.key``。
            on_close: 菜单关闭回调（外点 / Esc / 选中项 / 主动 close 均触发一次）。
        """
        super().__init__(**kwargs)
        if not items:
            raise ValueError("ContextMenu requires at least one item")
        nested = [item.key for item in items if item.children]
        if nested:
            raise ValueError(f"ContextMenu does not support nested items yet: {nested}")

        # 构造后不可见：由 adopt(show=True) 的可见性切换触发 show() / _on_show，
        # 保证窗口级输入注册与焦点接管发生在组件挂到层之后。
        self._visible = False

        self._items: List[MenuItem] = list(items)
        self._on_select = on_select
        self._on_close = on_close
        self._hovered_index = -1
        self._closed = False
        self._input_target: Optional[Component] = None
        self._previous_focus: Optional[Component] = None

        # 外点关闭并消费该次点击：与原生菜单 / Flutter barrier 一致，
        # 避免“关菜单的同一次点击又触发下层交互”。
        self.overlay_dismiss_on_outside_click = True
        self.overlay_consume_outside_press = True

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel)
        self.on(EventType.KEY_DOWN, self._handle_key_down)
        self.on(EventType.CONTEXT_MENU, self._handle_context_menu)
        self.on(EventType.FOCUS_OUT, self._handle_focus_out)

    # ==================== 配置 ====================

    @property
    def items(self) -> List[MenuItem]:
        return self._items

    @property
    def on_select(self) -> Optional[Callable[[str], None]]:
        return self._on_select

    @property
    def on_close(self) -> Optional[Callable[[], None]]:
        return self._on_close

    def place_at(self, x: float, y: float) -> None:
        """以窗口客户区坐标点 ``(x, y)`` 为锚点设置放置描述（show 前调用）。"""
        point_x = float(x)
        point_y = float(y)

        def _point_rect() -> Tuple[float, float, float, float]:
            return (point_x, point_y, 0.0, 0.0)

        self.overlay_placement = OverlayPlacement(
            anchor=None,
            anchor_rect_provider=_point_rect,
            preferred_side=OverlaySide.BOTTOM,
            offset=(0.0, 0.0),
            margin=self.VIEWPORT_MARGIN,
            cross_axis_align="start",
        )

    # ==================== 尺寸 ====================

    def _item_height(self) -> float:
        return float(context_menu_metrics()["item_height"])

    def _row_height(self, item: MenuItem) -> float:
        return DIVIDER_HEIGHT if is_divider_item(item) else self._item_height()

    def _label_width(self, label: str) -> float:
        return estimate_text_width(label, theme_manager.current_theme.font_size_base)

    def _has_icon_column(self) -> bool:
        return any(item.icon for item in self._items)

    def get_preferred_size(self) -> Tuple[float, float]:
        metrics = context_menu_metrics()
        font_size = theme_manager.current_theme.font_size_base
        label_width = max((self._label_width(item.label) for item in self._items), default=0.0)
        width = float(metrics["padding_x"]) * 2 + label_width + _LABEL_TRAILING
        if self._has_icon_column():
            width += font_size + _ICON_SLOT_EXTRA + _ICON_GAP
        width = max(width, float(metrics["min_width"]))
        height = sum(self._row_height(item) for item in self._items)
        return (width, height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width, self.height = constraints.constrain(pref_w, pref_h)
        return (self.width, self.height)

    # ==================== 命中 ====================

    def _row_at(self, local_y: float) -> int:
        if local_y < 0 or local_y >= self.height:
            return -1
        top = 0.0
        for index, item in enumerate(self._items):
            row_height = self._row_height(item)
            if top <= local_y < top + row_height:
                return index
            top += row_height
        return -1

    @staticmethod
    def _is_selectable(item: MenuItem) -> bool:
        return not item.disabled and not is_divider_item(item)

    # ==================== 输入 ====================

    def _handle_mouse_move(self, event) -> None:
        if not hasattr(event, "mouse") or not event.mouse:
            return
        index = self._row_at(event.local_y)
        item = self._items[index] if index >= 0 else None
        hovered = index if item is not None and self._is_selectable(item) else -1
        if hovered != self._hovered_index:
            self._hovered_index = hovered
            self.request_repaint()
        self.set_cursor(CursorType.HAND if hovered >= 0 else CursorType.ARROW)

    def _handle_mouse_leave(self, event) -> None:
        if self._hovered_index >= 0:
            self._hovered_index = -1
            self.request_repaint()
        self.set_cursor(CursorType.ARROW)

    def _handle_mouse_down(self, event) -> None:
        # 面板内按下由面板消费，避免冒泡到下层内容
        event.stop_propagation()
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if getattr(event.mouse, "button", "left") != "left":
            return
        index = self._row_at(event.local_y)
        if index < 0:
            return
        self._activate(index)

    def _handle_focus_out(self, event) -> None:
        # Tab / 程序化焦点转移：菜单失去焦点即关闭，避免“可见但键盘失效”的僵尸菜单
        self.hide()

    def _handle_context_menu(self, event) -> None:
        # 菜单内再次右键：关闭并吞掉，不再向声明处冒泡重新打开
        self.hide()
        event.stop_propagation()

    def _handle_mouse_wheel(self, event) -> None:
        if self.visible:
            self.hide()
            event.stop_propagation()

    def _handle_key_down(self, event) -> None:
        if not self.visible:
            return
        key = getattr(event, "key", None)
        key_name = getattr(key, "key_name", "")
        if key_name in ("ArrowDown", "ArrowUp"):
            self._move_hover(1 if key_name == "ArrowDown" else -1)
            event.stop_propagation()
        elif key_name == "Enter":
            if self._hovered_index >= 0:
                self._activate(self._hovered_index)
            event.stop_propagation()
        elif key_name == "Escape":
            self.hide()
            event.stop_propagation()

    def _handle_global_wheel(self, event) -> None:
        if not self.visible:
            return
        self.hide()
        event.stop_propagation()

    def _move_hover(self, delta: int) -> None:
        if not self._items:
            return
        count = len(self._items)
        index = self._hovered_index
        for _ in range(count):
            if index < 0:
                index = 0 if delta > 0 else count - 1
            else:
                index = (index + delta) % count
            if self._is_selectable(self._items[index]):
                self._hovered_index = index
                self.request_repaint()
                return

    def _activate(self, index: int) -> None:
        if not (0 <= index < len(self._items)):
            return
        item = self._items[index]
        if not self._is_selectable(item):
            return
        callback = self._on_select
        # 先关菜单再执行动作：动作可能打开对话框 / 销毁声明组件
        self.hide()
        if callback is not None:
            callback(item.key)

    # ==================== 生命周期 ====================

    def on_unmount(self):
        self._unregister_global_wheel()
        self._restore_focus()
        super().on_unmount()

    def _global_input_target(self) -> Optional[Component]:
        root = self.get_root_window()
        return getattr(root, "overlay_host", None) if root is not None else None

    def _register_global_wheel(self) -> None:
        """滚轮在任意内容上滚动都收起菜单（键盘由菜单自身焦点接管）。"""
        target = self._global_input_target()
        if target is None or self._input_target is target:
            return
        self._unregister_global_wheel()
        target.on(EventType.MOUSE_WHEEL, self._handle_global_wheel, capture=True)
        self._input_target = target

    def _unregister_global_wheel(self) -> None:
        target = self._input_target
        if target is None:
            return
        target.off(EventType.MOUSE_WHEEL, self._handle_global_wheel, capture=True)
        self._input_target = None

    def _take_focus(self) -> None:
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
        self._register_global_wheel()
        self._take_focus()

    def _on_hide(self):
        if self._closed:
            return
        self._closed = True
        self._unregister_global_wheel()
        self._restore_focus()
        self._hovered_index = -1
        self.set_cursor(CursorType.ARROW)
        callback = self._on_close
        if callback is not None:
            callback()

    # ==================== 渲染 ====================

    def render(self, context: IGraphicsContext):
        t = theme_manager.current_theme
        font_size = t.font_size_base
        font = Font(size=font_size)
        metrics = context_menu_metrics()
        padding_x = float(metrics["padding_x"])
        panel_radius = t.border_radius_sm

        context.draw_rectangle(
            Rect(0, 0, self.width, self.height),
            fill_color=t.bg_elevated,
            border_color=t.border_secondary,
            border_width=1,
            radius=panel_radius,
        )

        has_icon_column = self._has_icon_column()
        row_y = 0.0
        for index, item in enumerate(self._items):
            if row_y >= self.height:
                break
            row_height = self._row_height(item)

            # 独立分割项（空标签 + divided）：整行就是一根线
            if is_divider_item(item):
                context.draw_rectangle(
                    Rect(8, row_y + (row_height - 1) / 2, self.width - 16, 1),
                    fill_color=t.border_secondary,
                )
                row_y += row_height
                continue

            # 分割线（divided 项顶部，首行不画）
            if item.divided and index > 0:
                context.draw_rectangle(
                    Rect(8, row_y, self.width - 16, 1),
                    fill_color=t.border_secondary,
                )

            is_hovered = index == self._hovered_index and self._is_selectable(item)
            if is_hovered:
                context.draw_rectangle(
                    Rect(4, row_y + 1, self.width - 8, row_height - 2),
                    fill_color=t.fill_tertiary,
                    radius=panel_radius,
                )

            if item.disabled:
                text_color = t.text_disabled
            elif is_hovered:
                text_color = t.primary
            else:
                text_color = t.text

            content_x = padding_x
            if item.icon:
                icon_size = font_size + _ICON_SLOT_EXTRA
                render_menu_icon(
                    context,
                    item.icon,
                    content_x,
                    row_y + (row_height - icon_size) / 2,
                    icon_size,
                    icon_size,
                    font,
                    text_color,
                    host=self,
                )
            if has_icon_column:
                content_x += font_size + _ICON_SLOT_EXTRA + _ICON_GAP

            context.draw_text(
                item.label,
                Rect(
                    content_x,
                    row_y + (row_height - font_size) / 2,
                    max(0.0, self.width - content_x - padding_x),
                    font_size,
                ),
                font,
                text_color,
            )
            row_y += row_height


__all__ = ["ContextMenu"]
