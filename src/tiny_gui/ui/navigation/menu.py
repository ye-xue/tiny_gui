"""
Menu 菜单组件
为页面和功能提供导航的菜单
"""

from typing import Callable, List, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._component_tokens import surface_colors
from .._glyph_cache import paint_glyph_cached
from .._metrics import menu_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..display.icons import Down, Right
from ..enums import MenuMode
from ..overlay.placement import OverlayPlacement, OverlaySide
from ._menu_items import POPUP_GAP as _POPUP_GAP
from ._menu_items import WINDOW_MARGIN as _WINDOW_MARGIN
from ._menu_items import MenuItem, is_divider_item, render_menu_icon
from ._menu_panel import MenuPanel, MenuPanelController

_AUTO_CLOSE_DELAY_MS = 250


class Menu(Component):
    """
    菜单组件

    特性：
    - 支持垂直/水平/内联三种模式
    - 水平模式：顶级项横向排列，子菜单以浮层（浮层栈 dropdown 层）弹出，
      支持多级级联、点击外部关闭、弹出期间悬停切换顶级面板（对齐主流 GUI 菜单栏行为）
    - 支持 Menu 嵌套 Menu 的层级结构
    - 支持展开/折叠（内联模式）
    - 支持禁用菜单项
    - 支持选中高亮
    - 支持分割线
    - 支持图标
    - 支持隐藏图标（show_icon=False，纯文字布局）

    用法：
        # 方式一：Menu 嵌套 Menu（推荐）
        Menu(
            children=[
                Menu(label="首页", icon="🏠", key="home"),
                Menu(label="用户管理", icon="👤", key="user", children=[
                    Menu(label="用户列表", key="user-list"),
                    Menu(label="角色管理", key="user-role"),
                ]),
                Menu(label="系统设置", icon="⚙", key="settings"),
            ],
            mode=MenuMode.INLINE,
            on_select=lambda key: print(f"选中: {key}"),
        )

        # 方式二：使用 MenuItem 对象（兼容）
        Menu(
            items=[
                MenuItem("home", "首页", icon="🏠"),
                MenuItem("user", "用户管理", children=[
                    MenuItem("user-list", "用户列表"),
                ]),
            ],
            mode=MenuMode.INLINE,
        )

        # 方式三：使用嵌套字典数据（兼容）
        Menu(
            data=[
                {'title': '首页', 'name': 'home', 'icon': '🏠'},
                {'title': '用户管理', 'name': 'user', 'children': [
                    {'title': '用户列表', 'name': 'user-list'},
                ]},
            ],
            mode=MenuMode.INLINE,
        )

    """

    # ── 声明式属性（reactive_attr）──
    mode = reactive_attr(default=MenuMode.INLINE, invalidates="layout", enum=MenuMode)
    inline_collapsed = reactive_attr(default=False, invalidates="layout")
    # selected_keys/open_keys 保留手写 property：单选取限制 / 稳定 key 校验 / 用户通知
    _selected_keys: List[str]
    _open_keys: List[str]
    _collapsed_width: float

    @property
    def selected_keys(self) -> List[str]:
        """选中 key 列表（最多 1 项）。"""
        return list(self._selected_keys)

    @selected_keys.setter
    def selected_keys(self, value: Optional[List[str]]):
        keys = list(dict.fromkeys(value or []))
        if len(keys) > 1:
            raise ValueError("Menu.selected_keys 最多只能包含 1 个 key")
        known = {item.key for item in self._all_items(self._items)}
        unknown = [key for key in keys if key not in known]
        if unknown:
            raise ValueError(f"Menu.selected_keys 包含未知 key: {unknown}")
        self._selected_keys = keys
        self.request_repaint()

    @property
    def open_keys(self) -> List[str]:
        """展开的子菜单 key 列表。"""
        return list(self._open_keys)

    @open_keys.setter
    def open_keys(self, value: Optional[List[str]]):
        keys = list(dict.fromkeys(value or []))
        known = {item.key for item in self._all_items(self._items)}
        unknown = [key for key in keys if key not in known]
        if unknown:
            raise ValueError(f"Menu.open_keys 包含未知 key: {unknown}")
        self._open_keys = keys
        self.request_layout()

    @property
    def on_select(self):
        return self._on_select

    @on_select.setter
    def on_select(self, value):
        self._on_select = value

    @property
    def on_open_change(self):
        return self._on_open_change

    @on_open_change.setter
    def on_open_change(self, value):
        self._on_open_change = value

    @property
    def collapsed_width(self) -> float:
        return self._collapsed_width

    @collapsed_width.setter
    def collapsed_width(self, value: float):
        self._collapsed_width = float(value)
        self.request_layout()

    def _all_items(self, items: Optional[List[MenuItem]] = None, depth: int = 0, path: Tuple[str, ...] = ()) -> List[MenuItem]:
        result = []
        for item in items or []:
            result.append(item)
            if item.children:
                result.extend(self._all_items(item.children, depth + 1))
        return result

    @property
    def active_key(self) -> str:
        """兼容只读查询：当前选中 key 或空串。"""
        return self._selected_keys[0] if self._selected_keys else ""

    # items/data/show_icon 保留手写 property：
    # setter 含列表归一化（value or []）/ bool() 归一化

    @property
    def items(self):
        return self._items

    @items.setter
    def items(self, value):
        self._items = value or []
        self.request_layout()

    @property
    def data(self):
        return self._items

    @data.setter
    def data(self, value):
        self._items = MenuItem.from_list(value) if value else []
        self.request_layout()

    @property
    def show_icon(self) -> bool:
        return self._show_icon

    @show_icon.setter
    def show_icon(self, value: bool):
        self._show_icon = bool(value)
        self.request_repaint()

    @property
    def popup_open(self) -> bool:
        """水平模式下子菜单浮层是否打开（只读）"""
        return self._popup_open

    def __init__(
        self,
        items: Optional[List[MenuItem]] = None,
        mode: Union[MenuMode, str] = MenuMode.INLINE,
        selected_keys: Optional[List[str]] = None,
        open_keys: Optional[List[str]] = None,
        inline_collapsed: bool = False,
        collapsed_width: float = 64,
        show_icon: bool = True,
        on_select: Optional[Callable] = None,
        on_open_change: Optional[Callable] = None,
        **kwargs,
    ):
        """
        Args:
            items: MenuItem 列表（仅此一种数据入口；字典用 MenuItem.from_list 转换）
            mode: 菜单模式（horizontal / inline）
            selected_keys: 选中 key 列表（最多 1 项）
            open_keys: 展开的子菜单 key 列表
            inline_collapsed: inline 模式是否收起为图标栏
            collapsed_width: 收起后的宽度
            show_icon: 是否显示菜单项图标
            on_select: 选中回调，接收 info（key / selected_keys / key_path / event）
            on_open_change: 展开回调，接收最新 open_keys 列表
            **kwargs: 基类 Component 参数
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_key: Optional[str] = None
        self._on_select = on_select
        self._on_open_change = on_open_change
        self._selected_keys = []
        self._open_keys = []
        self._collapsed_width = float(collapsed_width)
        self._items = []
        # 水平模式弹出子菜单浮层状态
        self._popup_open = False
        self._overlay: Optional[MenuPanelController] = None

        # property 参数走 setter
        self.show_icon = show_icon
        self.mode = self.convert_enum(mode, MenuMode)
        self.inline_collapsed = inline_collapsed
        self.collapsed_width = collapsed_width

        seen = set()

        def validate(entries: List[MenuItem]):
            for entry in entries:
                if not entry.key:
                    raise ValueError("MenuItem 必须提供非空 key")
                if entry.key in seen:
                    raise ValueError(f"MenuItem key 重复: {entry.key!r}")
                seen.add(entry.key)
                if entry.children:
                    validate(entry.children)

        validate(items or [])
        self._items = items or []
        self.selected_keys = selected_keys or []
        self.open_keys = open_keys or []

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _flatten_visible_items(self, items: Optional[List[MenuItem]] = None, depth: int = 0) -> List[Tuple[MenuItem, int]]:
        result = []
        for item in items or self._items:
            result.append((item, depth))
            if self.mode == MenuMode.INLINE and item.key in self._open_keys and item.children:
                result.extend(self._flatten_visible_items(item.children, depth + 1))
        return result

    def _get_item_height(self) -> float:
        return menu_metrics()["item_height"]

    def _get_sub_item_height(self) -> float:
        return menu_metrics()["item_height"]

    @staticmethod
    def _is_divider_item(item: MenuItem) -> bool:
        return is_divider_item(item)

    def _row_height(self, item: MenuItem, depth: int = 0) -> float:
        if self._is_divider_item(item):
            return float(menu_metrics()["divider_height"])
        return self._get_sub_item_height() if depth > 0 else self._get_item_height()

    def _get_total_height(self) -> float:
        if self.mode == MenuMode.HORIZONTAL:
            return self._get_item_height()
        visible = self._flatten_visible_items()
        return sum(self._row_height(item, depth) for item, depth in visible)

    def _find_item_by_key(self, items: List[MenuItem], key: str) -> Optional[MenuItem]:
        for item in items:
            if item.key == key:
                return item
            if item.children:
                found = self._find_item_by_key(item.children, key)
                if found:
                    return found
        return None

    def _is_ancestor_of_active(self, item: MenuItem) -> bool:
        if not self.active_key or not item.children:
            return False
        return self._find_item_by_key(item.children, self.active_key) is not None

    def _render_menu_icon(
        self,
        context: IGraphicsContext,
        icon,
        x: float,
        y: float,
        w: float,
        h: float,
        font: Font,
        color: Color,
        parent: Optional[Component] = None,
    ):
        render_menu_icon(context, icon, x, y, w, h, font, color, parent if parent is not None else self)

    def _find_item_at_y(self, local_y: float):
        """根据 y 坐标查找对应的菜单项（考虑子项不同高度；分割线行不可命中）"""
        visible = self._flatten_visible_items()
        y_offset = 0.0
        for item, depth in visible:
            item_h = self._row_height(item, depth)
            if y_offset <= local_y < y_offset + item_h:
                if self._is_divider_item(item):
                    return None, None
                return item, depth
            y_offset += item_h
        return None, None

    def _handle_mouse_move(self, event):
        # 弹出面板是 logical_parent=本 Menu 的浮层，其 MOUSE_MOVE 会冒泡回这里；
        # 只处理直接命中菜单自身的移动，否则会把面板内悬停误判为菜单栏悬停。
        if event.target is not self:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_y = event.local_y

        if self.mode == MenuMode.HORIZONTAL:
            item = self._bar_item_at_local(event.local_x)
            found = item.key if item is not None and not item.disabled else None
            if found != self._hovered_key:
                self._hovered_key = found
                self.set_cursor(CursorType.HAND if found else CursorType.ARROW)
                self.request_repaint()
            controller = self._overlay
            if self._popup_open and controller is not None:
                controller.cancel_auto_close()
                if item is not None and not item.disabled and item.children:
                    root_panel = controller.root_panel
                    if root_panel is None or root_panel.parent_item is not item:
                        # 切换顶级父项：关闭旧面板（触发 close 回调）后打开新面板
                        self._close_popup()
                        self._open_popup(item)
                        self._hovered_key = item.key
                        self.request_repaint()
                    self.set_cursor(CursorType.HAND)
                    return
                if item is not None and not item.disabled:
                    # 悬停叶子顶级项：立即收起（旧行为）
                    self._close_popup()
                    return
                # 菜单栏空白 / 禁用项：延迟关闭，给鼠标移入面板留缓冲
                controller.schedule_auto_close()
                return
            # 悬停含子菜单的顶级项：直接展开浮层（主流 GUI 菜单栏行为）
            if item is not None and not item.disabled and item.children:
                self._open_popup(item)
            return

        found = None
        item, depth = self._find_item_at_y(local_y)
        if item and not item.disabled:
            found = item.key

        if found != self._hovered_key:
            self._hovered_key = found
            self.set_cursor(CursorType.HAND if found else CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_key is not None:
            self._hovered_key = None
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()
        if self.mode != MenuMode.HORIZONTAL or not self._popup_open:
            return
        controller = self._overlay
        if controller is None:
            return
        mouse = getattr(event, "mouse", None)
        x = float(getattr(mouse, "x", -1.0))
        y = float(getattr(mouse, "y", -1.0))
        if x < 0 or y < 0:
            # 鼠标离开窗口客户区：立即关闭
            self._close_popup()
            return
        if controller.point_in_panels(x, y) or controller.point_in_bar(x, y):
            # 移入面板/菜单栏：由目标组件接管 hover
            return
        controller.schedule_auto_close()

    def _handle_mouse_down(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return

        if self.mode == MenuMode.HORIZONTAL:
            item = self._bar_item_at_local(event.local_x)
            if item is None or item.disabled:
                return
            if item.children:
                self._open_popup(item)
            else:
                self._select_leaf(item.key)
            return

        local_y = event.local_y

        item, depth = self._find_item_at_y(local_y)
        if not item or item.disabled:
            return

        if item.children and self.mode == MenuMode.INLINE:
            self._toggle_open_key(item.key)
        else:
            self._select_key(item.key, event)
            self.request_repaint()

    def _global_wheel_target(self) -> Optional[Component]:
        """窗口级滚轮监听的挂载点（OverlayHost）。

        ``Window`` 是三阶段事件流的边界节点，自身 ``on()`` 回调不会被派发；
        ``OverlayHost`` 是内容区与全部浮层的共同祖先，在其捕获阶段注册可
        覆盖窗口内任意组件目标（旧全屏浮层"滚动即收起"行为）。
        """
        root = self.get_root_window()
        return getattr(root, "overlay_host", None) if root is not None else None

    def on_mount(self):
        super().on_mount()
        # 弹出期间滚轮任意位置都应收起面板（旧全屏浮层行为）；捕获阶段拦截，
        # 避免滚轮先滚动下层内容。键盘导航同样走宿主捕获阶段（不依赖焦点）。
        target = self._global_wheel_target()
        if target is not None:
            target.on(EventType.MOUSE_WHEEL, self._handle_global_wheel, capture=True)
            # 捕获阶段覆盖“有焦点”的派发路径；普通监听覆盖无焦点时的树遍历路径
            target.on(EventType.KEY_DOWN, self._handle_key_down, capture=True)
            target.on(EventType.KEY_DOWN, self._handle_key_down)

    def _handle_global_wheel(self, event):
        if self.mode == MenuMode.HORIZONTAL and self._popup_open:
            self._close_popup()
            event.stop_propagation()

    def _handle_key_down(self, event):
        if self.mode != MenuMode.HORIZONTAL or not self._popup_open:
            return
        controller = self._overlay
        if controller is not None and controller.handle_key(event):
            event.stop_propagation()

    def on_unmount(self):
        """卸载时关闭全部子菜单面板并移除窗口级滚轮/键盘监听。"""
        self._close_popup()
        target = self._global_wheel_target()
        if target is not None:
            target.off(EventType.MOUSE_WHEEL, self._handle_global_wheel, capture=True)
            target.off(EventType.KEY_DOWN, self._handle_key_down, capture=True)
            target.off(EventType.KEY_DOWN, self._handle_key_down)
        self._overlay = None
        super().on_unmount()

    def get_preferred_size(self) -> Tuple[float, float]:
        metrics = menu_metrics()
        bar_pad_x = float(metrics["bar_pad_x"])
        if self.mode == MenuMode.HORIZONTAL:
            layout = self._get_bar_layout()
            if layout:
                total_w = layout[-1][1] + layout[-1][2] + bar_pad_x
            else:
                total_w = bar_pad_x * 2
            return (total_w, self._get_item_height())
        if self.inline_collapsed:
            return (self.collapsed_width, self._get_total_height())
        else:
            return (240, self._get_total_height())

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self.mode == MenuMode.HORIZONTAL:
            self._render_horizontal(context)
        else:
            self._render_vertical(context)

    # ==================== 水平模式（浮层子菜单） ====================

    def _label_width(self, label: str) -> float:
        """文字宽度估算（CJK 全角 / 其他 0.6 倍，跨平台降级方案）"""
        return estimate_text_width(label, theme_manager.current_theme.font_size_base)

    def _get_bar_layout(self) -> List[Tuple[MenuItem, float, float]]:
        """计算水平菜单栏顶级项布局，返回 (item, x, width) 列表（x 相对 Menu 左缘）

        菜单项按内容自适应宽度（文字估算 + 图标/箭头占位），对齐主流 GUI 菜单栏。
        """
        metrics = menu_metrics()
        item_pad_x = metrics["item_pad_x"]
        icon_gap = float(metrics["icon_gap"])
        icon_slot = float(metrics["icon_slot"])
        arrow_size = float(metrics["arrow_size"])
        x = float(metrics["bar_pad_x"])
        result: List[Tuple[MenuItem, float, float]] = []
        for item in self._items:
            w = item_pad_x * 2 + self._label_width(item.label)
            if item.icon and self._show_icon:
                w += icon_slot + icon_gap
            if item.children:
                w += arrow_size + 4
            w = max(w, float(metrics["bar_item_min_width"]))
            result.append((item, x, w))
            x += w + float(metrics["bar_gap"])
        return result

    def _bar_item_at_local(self, local_x: float) -> Optional[MenuItem]:
        """根据 Menu 局部 x 坐标查找菜单栏顶级项"""
        for item, bx, bw in self._get_bar_layout():
            if bx <= local_x < bx + bw:
                return item
        return None

    def _bar_item_at_window(self, window_x: float, window_y: float) -> Optional[MenuItem]:
        """根据窗口坐标查找菜单栏顶级项（y 须落在菜单栏高度范围内）"""
        abs_x, abs_y = self.get_absolute_position()
        if not (abs_y <= window_y < abs_y + self.height):
            return None
        return self._bar_item_at_local(window_x - abs_x)

    def _get_popup_anchor_offset(self, item: MenuItem) -> float:
        """顶级项在菜单栏内的 x 偏移（根面板锚定 Menu 时的水平平移量）"""
        for it, bx, _bw in self._get_bar_layout():
            if it is item:
                return bx
        return 0.0

    def _get_popup_width(self, items: List[MenuItem]) -> float:
        """计算弹出面板宽度（容纳最长标签 + 可选图标列 + 可选快捷键 + 可选箭头列）"""
        theme = theme_manager.current_theme
        metrics = menu_metrics()
        has_icon = any(item.checked is not None for item in items) or (
            self._show_icon and any(item.icon for item in items)
        )
        has_arrow = any(item.children for item in items)
        label_w = max((self._label_width(item.label) for item in items), default=0.0)
        width = metrics["item_pad_x"] * 2 + label_w
        if has_icon:
            width += float(metrics["icon_slot"]) + float(metrics["icon_gap"])
        shortcut_w = max(
            (
                estimate_text_width(item.shortcut, theme.font_size_sm)
                for item in items
                if item.shortcut
            ),
            default=0.0,
        )
        if shortcut_w:
            width += shortcut_w + float(metrics["shortcut_gap"])
        if has_arrow:
            width += float(metrics["arrow_size"]) + 8
        return max(width, float(metrics["popup_min_width"]))

    def _ensure_popup_overlay(self) -> "MenuPanelController":
        if self._overlay is None:
            self._overlay = MenuPanelController(self)
        return self._overlay

    def _open_popup(self, item: MenuItem):
        """打开顶级项的子菜单面板（已打开时切换到该项）

        悬停顶级父项（推荐）或点击均可触发。每个面板是独立锚定浮层条目，
        由 ``OverlayLayer`` 参与正常 layout pass。
        """
        if not item.children:
            return
        controller = self._ensure_popup_overlay()
        root_panel = controller.root_panel
        if self._popup_open and root_panel is not None and root_panel.parent_item is item:
            controller.cancel_auto_close()
            return
        self._popup_open = True
        # 切换顶层浮层时移除旧根项 key：否则 open_keys / on_open_change
        # 会同时保留两个“已展开”的顶层菜单（脏数据）。
        old_root_key = ""
        if controller.root_panel is not None and controller.root_panel.parent_item is not None:
            old_root_key = controller.root_panel.parent_item.key
        placement = OverlayPlacement(
            anchor=self,
            preferred_side=OverlaySide.BOTTOM,
            offset=(self._get_popup_anchor_offset(item), _POPUP_GAP),
            margin=_WINDOW_MARGIN,
        )
        controller.build_root_panel(
            item.children or [],
            item,
            placement,
            dismiss_on_outside_click=True,
        )
        if old_root_key and old_root_key != item.key and old_root_key in self._open_keys:
            self._open_keys.remove(old_root_key)
        if item.key not in self._open_keys:
            self._open_keys.append(item.key)
        if self._on_open_change:
            self._on_open_change(list(self._open_keys))
        self.request_repaint()

    def _close_popup(self):
        """关闭全部子菜单面板（含级联层）"""
        if not self._popup_open:
            return
        controller = self._overlay
        root_item_key = ""
        if (
            controller is not None
            and controller.root_panel is not None
            and controller.root_panel.parent_item is not None
        ):
            root_item_key = controller.root_panel.parent_item.key
        self._popup_open = False
        if controller is not None:
            controller.close_all()
        self._hovered_key = None
        if root_item_key and root_item_key in self._open_keys:
            self._open_keys.remove(root_item_key)
            if self._on_open_change:
                self._on_open_change(list(self._open_keys))
        self.request_repaint()

    # ==================== MenuPanelHost 协议 ====================

    def menu_is_open(self) -> bool:
        return self._popup_open

    def menu_item_height(self) -> float:
        return self._get_item_height()

    def menu_item_pad_x(self) -> float:
        return float(menu_metrics()["item_pad_x"])

    def menu_icon_slot(self, font_size: float) -> float:
        """面板行图标槽宽（menu schema ``icon_slot``，默认 = font_size_base + 4）。"""
        return float(menu_metrics()["icon_slot"])

    def menu_icon_gap(self) -> float:
        """图标槽与文字之间 / 文字右侧呼吸空间（menu schema ``icon_gap``）。"""
        return float(menu_metrics()["icon_gap"])

    def menu_panel_width(self, items: List[MenuItem]) -> float:
        return self._get_popup_width(items)

    def menu_label_width(self, label: str) -> float:
        return self._label_width(label)

    def menu_show_icon(self) -> bool:
        return self._show_icon

    def menu_active_key(self) -> str:
        return self.active_key

    def menu_controller(self) -> Optional["MenuPanelController"]:
        return self._overlay

    def menu_on_panel_hover(self, panel: "MenuPanel", item: Optional[MenuItem]) -> None:
        self._on_panel_hover(panel, item)

    def menu_on_panel_leave(self, panel: "MenuPanel", x: float, y: float) -> None:
        self._on_panel_leave(panel, x, y)

    def menu_select_leaf(self, key: str, event=None) -> None:
        self._select_key(key, event)

    def menu_close_panels(self) -> None:
        self._close_popup()

    def menu_outside_press(self, x: float, y: float) -> None:
        self._on_popup_outside_press(x, y)

    def menu_point_in_trigger(self, x: float, y: float) -> bool:
        return self.hit_test(x, y)

    def menu_panel_owner(self) -> Component:
        return self

    # ==================== 面板交互协调 ====================

    def _on_panel_hover(self, panel: "MenuPanel", item: Optional[MenuItem]):
        """面板内 hover：更新菜单栏高亮并同步级联面板。"""
        controller = self._overlay
        if controller is None or not self._popup_open:
            return
        controller.cancel_auto_close()
        key = item.key if item is not None else None
        if key != self._hovered_key:
            self._hovered_key = key
            self.request_repaint()
        if controller.sync_subpanels(panel, item):
            self.request_repaint()

    def _on_panel_leave(self, panel: "MenuPanel", x: float, y: float):
        """面板 mouseleave：移入更深面板时保留父行高亮，移出全部区域后延迟关闭。"""
        controller = self._overlay
        if controller is None or not self._popup_open:
            return
        if x < 0 or y < 0:
            # 鼠标离开窗口客户区：立即关闭
            self._close_popup()
            return
        level = controller.level_of(panel)
        if level >= 0 and controller.point_in_panels(x, y, min_level=level + 1):
            # 移入本面板展开的子面板：父行保持高亮
            return
        if panel.hovered_index != -1:
            panel.hovered_index = -1
            panel.request_repaint()
        if controller.point_in_panels(x, y) or controller.point_in_bar(x, y):
            # 移入其他面板/菜单栏：由目标组件接管 hover
            return
        controller.schedule_auto_close()

    def _on_popup_outside_press(self, x: float, y: float):
        """根面板外按下：菜单栏内选中/切换，其余区域关闭全部面板。"""
        if not self._popup_open:
            return
        bar_item = self._bar_item_at_window(x, y)
        if bar_item is not None and not bar_item.disabled:
            if bar_item.children:
                controller = self._overlay
                root_panel = controller.root_panel if controller is not None else None
                if root_panel is None or root_panel.parent_item is not bar_item:
                    self._open_popup(bar_item)
                    self._hovered_key = bar_item.key
                    self.request_repaint()
            else:
                self._select_leaf(bar_item.key)
            return
        self._close_popup()

    def _select_key(self, key: str, event=None):
        if self._selected_keys == [key]:
            return
        self._selected_keys = [key]
        if self._on_select:
            self._on_select(
                {
                    "key": key,
                    "selected_keys": [key],
                    "key_path": self._key_path(key),
                    "event": event,
                }
            )
        self._close_popup()
        self.request_repaint()

    def _key_path(self, key: str) -> List[str]:
        path: List[str] = []

        def walk(entries: List[MenuItem], trail: List[str]) -> bool:
            for entry in entries:
                current = trail + [entry.key]
                if entry.key == key:
                    path.extend(current)
                    return True
                if entry.children and walk(entry.children, current):
                    return True
            return False

        walk(self._items, [])
        return path

    def _toggle_open_key(self, key: str):
        if key in self._open_keys:
            self._open_keys = [k for k in self._open_keys if k != key]
        else:
            self._open_keys = self._open_keys + [key]
        if self._on_open_change:
            self._on_open_change(list(self._open_keys))
        self.request_layout()
        self.request_repaint()

    def _select_leaf(self, key: str, event=None):
        """选中叶子项（水平菜单栏与弹层面板通用）"""
        self._select_key(key, event)

    def _render_horizontal(self, context: IGraphicsContext):
        # ✅ theme_manager.current_theme.X 已是 Color 实例，渲染层直接使用
        # 激活文字/指示条用 primary；悬停/展开背景用 fill_tertiary（antd 语义）。
        # 水平菜单激活态不铺底色，仅靠文字色与指示条区分。
        bg_color = theme_manager.current_theme.bg_container
        primary_color = theme_manager.current_theme.primary
        hover_bg = theme_manager.current_theme.fill_tertiary
        item_radius = theme_manager.current_theme.border_radius_sm
        font_size = theme_manager.current_theme.font_size_base
        item_h = self._get_item_height()
        metrics = menu_metrics()
        icon_gap = float(metrics["icon_gap"])
        icon_slot = float(metrics["icon_slot"])
        arrow_size = float(metrics["arrow_size"])
        hover_inset = float(metrics["hover_inset"])

        bg_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(bg_rect, fill_color=bg_color)

        font = Font(size=font_size, weight=400)
        active_font = Font(size=font_size, weight=500)

        for item, bx, bw in self._get_bar_layout():
            is_active = item.key in self._selected_keys or self._is_ancestor_of_active(item)
            controller = self._overlay
            root_panel = controller.root_panel if controller is not None else None
            is_open = (
                self._popup_open
                and root_panel is not None
                and root_panel.parent_item is item
            )
            is_hovered = item.key == self._hovered_key and not item.disabled

            # hover / 展开中：fill_tertiary 圆角背景（内缩自 hover_inset）
            if (is_hovered or is_open) and not item.disabled:
                hover_rect = Rect(
                    bx + hover_inset / 2,
                    hover_inset / 2,
                    bw - hover_inset,
                    item_h - hover_inset,
                )
                context.draw_rectangle(hover_rect, fill_color=hover_bg, radius=item_radius)

            # 激活项（自身或子孙被选中）：文字 primary + 底部 2px 指示条（antd 水平菜单语义）
            if item.disabled:
                color_obj = theme_manager.current_theme.text_disabled
            elif is_active:
                color_obj = primary_color
            elif is_hovered or is_open:
                color_obj = primary_color
            else:
                color_obj = theme_manager.current_theme.text

            if is_active and not item.disabled:
                indicator_rect = Rect(bx, item_h - 2, bw, 2)
                context.draw_rectangle(indicator_rect, fill_color=primary_color)

            content_x = bx + menu_metrics()["item_pad_x"]
            if item.icon and self._show_icon:
                self._render_menu_icon(
                    context,
                    item.icon,
                    content_x,
                    (item_h - font_size) / 2,
                    icon_slot,
                    font_size,
                    active_font if is_active else font,
                    color_obj,
                )
                content_x += icon_slot + icon_gap

            label_rect = Rect(
                content_x,
                (item_h - font_size) / 2,
                self._label_width(item.label) + icon_gap,
                font_size,
            )
            context.draw_text(item.label, label_rect, active_font if is_active else font, color_obj)
            content_x += self._label_width(item.label)

            # 有子菜单的顶级项： Down 箭头提示浮层（独立空间，紧随文字之后）
            if item.children:
                arrow_color = color_obj
                paint_glyph_cached(
                    context,
                    self,
                    "submenu-arrow",
                    lambda: Down(size=arrow_size, color=arrow_color),
                    content_x + 2,
                    (item_h - arrow_size) / 2,
                    arrow_size,
                    color=arrow_color,
                )

    def _render_vertical(self, context: IGraphicsContext):
        # ✅ theme_manager.current_theme.X 已是 Color 实例，渲染层直接使用
        # 激活背景用 primary_bg（T10 后 = AntD colorPrimaryBg）
        bg_color = theme_manager.current_theme.bg_container
        primary_color = theme_manager.current_theme.primary
        active_bg = surface_colors(theme_manager.current_theme).bg
        hover_bg = theme_manager.current_theme.fill_tertiary
        item_radius = theme_manager.current_theme.border_radius_sm
        metrics = menu_metrics()
        indent_px = float(metrics["indent"])
        base_indent = float(metrics["base_indent"])
        hover_inset = float(metrics["hover_inset"])
        arrow_size = float(metrics["arrow_size"])

        bg_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(bg_rect, fill_color=bg_color)

        visible = self._flatten_visible_items()
        font = Font(size=theme_manager.current_theme.font_size_base, weight=400)
        active_font = Font(size=theme_manager.current_theme.font_size_base, weight=500)

        y_offset = 0.0
        for i, (item, depth) in enumerate(visible):
            item_h = self._row_height(item, depth)
            iy = y_offset

            # 独立分割项（空标签 + divided）：整行就是一根线（垂直居中）
            if self._is_divider_item(item):
                context.draw_rectangle(
                    Rect(2 * hover_inset, iy + (item_h - 1) / 2, self.width - 4 * hover_inset, 1),
                    fill_color=theme_manager.current_theme.border_secondary,
                )
                y_offset += item_h
                continue

            is_active = item.key in self._selected_keys
            is_ancestor_active = not is_active and self._is_ancestor_of_active(item)
            is_hovered = item.key == self._hovered_key

            # 分割线（divided 项顶部，首行不画）
            if item.divided and i > 0:
                context.draw_rectangle(
                    Rect(2 * hover_inset, iy, self.width - 4 * hover_inset, 1),
                    fill_color=theme_manager.current_theme.border_secondary,
                )

            # 激活项：primary_bg 圆角背景 + rounded corners
            if is_active:
                active_rect = Rect(
                    hover_inset, iy + 2, self.width - 2 * hover_inset, item_h - 4
                )
                context.draw_rectangle(active_rect, fill_color=active_bg, radius=item_radius)

            # hover：fill_tertiary 圆角背景；danger 项使用 error_bg
            danger = bool(item.extra.get("danger"))
            if is_hovered and not is_active and not item.disabled:
                hover_rect = Rect(
                    hover_inset, iy + 2, self.width - 2 * hover_inset, item_h - 4
                )
                hover_fill = (
                    surface_colors(theme_manager.current_theme, role="error").bg if danger else hover_bg
                )
                context.draw_rectangle(hover_rect, fill_color=hover_fill, radius=item_radius)

            # disabled：text_disabled；danger：error
            if item.disabled:
                color_obj = theme_manager.current_theme.text_disabled
            elif danger:
                color_obj = theme_manager.current_theme.error
            elif is_active:
                color_obj = primary_color
            elif is_ancestor_active:
                color_obj = primary_color
            elif is_hovered:
                color_obj = primary_color  # antd: hover 文字 = colorPrimary
            else:
                color_obj = theme_manager.current_theme.text  # antd: 未选中 = colorText

            # 缩进：base_indent + depth * indent（menu schema indent/base_indent）
            indent: float = depth * indent_px + base_indent
            if self.inline_collapsed:
                indent = (self.collapsed_width - 16) / 2

            if is_active:
                use_font = active_font
            else:
                use_font = font

            if self.inline_collapsed and item.icon and self._show_icon:
                self._render_menu_icon(
                    context,
                    item.icon,
                    indent - 8,
                    iy + (item_h - theme_manager.current_theme.font_size_base) / 2,
                    16,
                    theme_manager.current_theme.font_size_base,
                    use_font,
                    color_obj,
                )
            elif self.inline_collapsed:
                label_rect = Rect(
                    indent - 4,
                    iy + (item_h - theme_manager.current_theme.font_size_base) / 2,
                    8,
                    theme_manager.current_theme.font_size_base,
                )
                context.draw_text(item.label[0], label_rect, use_font, color_obj)
            else:
                label_x = indent
                if item.icon and self._show_icon:
                    self._render_menu_icon(
                        context,
                        item.icon,
                        label_x,
                        iy + (item_h - theme_manager.current_theme.font_size_base) / 2,
                        theme_manager.current_theme.font_size_base + 4,
                        theme_manager.current_theme.font_size_base,
                        use_font,
                        color_obj,
                    )
                    label_x += theme_manager.current_theme.font_size_base + 8
                elif depth > 0 and self._show_icon:
                    # 显示图标时：无图标的子项偏移一个图标宽度，与有图标项的文字对齐
                    # 不显示图标（show_icon=False）：纯文字布局，文字直接从缩进处开始
                    label_x += theme_manager.current_theme.font_size_base + 8
                label_rect = Rect(
                    label_x,
                    iy + (item_h - theme_manager.current_theme.font_size_base) / 2,
                    self.width - label_x - 20,
                    theme_manager.current_theme.font_size_base,
                )
                context.draw_text(item.label, label_rect, use_font, color_obj)

                if item.children and self.mode == MenuMode.INLINE:
                    arrow_s = arrow_size
                    arrow_color = theme_manager.current_theme.text
                    arrow_factory = Down if item.key in self._open_keys else Right
                    paint_glyph_cached(
                        context,
                        self,
                        ("inline-arrow", item.key in self._open_keys),
                        lambda: arrow_factory(size=arrow_s, color=arrow_color),
                        self.width - 20,
                        y_offset + (item_h - arrow_s) / 2,
                        arrow_s,
                        color=arrow_color,
                    )

            y_offset += item_h
