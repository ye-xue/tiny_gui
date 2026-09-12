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
from ..core import BoxConstraints, Component
from ..display.icons import Down, Right
from ..enums import MenuMode


class MenuItem:
    """菜单项（内部数据类）"""

    def __init__(
        self,
        key: str,
        label: str,
        icon: str = "",
        children: Optional[List["MenuItem"]] = None,
        disabled: bool = False,
        divided: bool = False,
        **extra,
    ):
        self.key = key
        self.label = label
        self.icon = icon
        self.children = children
        self.disabled = disabled
        self.divided = divided
        self.expanded = False
        self.extra = extra

    @classmethod
    def from_dict(
        cls,
        data: dict,
        key_field: str = "key",
        label_field: str = "label",
        icon_field: str = "icon",
        children_field: str = "children",
        disabled_field: str = "disabled",
        divided_field: str = "divided",
    ) -> "MenuItem":
        known_fields = {key_field, label_field, icon_field, children_field, disabled_field, divided_field}
        extra = {k: v for k, v in data.items() if k not in known_fields}

        children = None
        raw_children = data.get(children_field)
        if raw_children:
            children = [
                cls.from_dict(child, key_field, label_field, icon_field, children_field, disabled_field, divided_field)
                for child in raw_children
            ]

        raw_icon = data.get(icon_field, "")
        if hasattr(raw_icon, "_text") and hasattr(raw_icon, "icon_size"):
            icon = raw_icon
        elif raw_icon:
            icon = str(raw_icon)
        else:
            icon = ""

        return cls(
            key=str(data.get(key_field, "")),
            label=str(data.get(label_field, "")),
            icon=icon,
            children=children,
            disabled=bool(data.get(disabled_field, False)),
            divided=bool(data.get(divided_field, False)),
            **extra,
        )

    @classmethod
    def from_list(
        cls,
        data_list: list,
        key_field: str = "key",
        label_field: str = "label",
        icon_field: str = "icon",
        children_field: str = "children",
        disabled_field: str = "disabled",
        divided_field: str = "divided",
    ) -> List["MenuItem"]:
        return [
            cls.from_dict(item, key_field, label_field, icon_field, children_field, disabled_field, divided_field)
            for item in data_list
        ]


# ==================== 水平模式弹出子菜单（浮层） ====================
# 布局常量（逻辑像素）
_BAR_PAD_X = 8.0        # 菜单栏左右内边距
_BAR_GAP = 4.0          # 相邻菜单项间距
_BAR_ITEM_PAD_X = 12.0  # 菜单项左右内边距
_BAR_ITEM_MIN_W = 40.0  # 菜单项最小宽度
_POPUP_GAP = 2.0        # 弹层与触发元素之间的间距
_WINDOW_MARGIN = 4.0    # 弹层距窗口边缘的最小间距
_ARROW_SIZE = 12.0      # 子菜单箭头尺寸
_AUTO_CLOSE_DELAY_MS = 250  # 鼠标移出所有浮层区域后延迟关闭（防面板间隙闪烁）


class _PopupPanel:
    """一层弹出子菜单面板的几何与数据（窗口坐标系）

    Attributes:
        parent_item: 触发本面板的父菜单项（None 仅在异常态出现）
        items: 面板内的菜单项列表
        x/y/width/height: 面板矩形（窗口绝对坐标）
        item_height: 单行高度（构建时从主题快照）
        hovered_index: 当前 hover 的行下标（-1 表示无）
    """

    def __init__(
        self,
        parent_item: "MenuItem",
        items: List["MenuItem"],
        x: float,
        y: float,
        width: float,
        height: float,
        item_height: float,
    ):
        self.parent_item = parent_item
        self.items = items
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.item_height = item_height
        self.hovered_index = -1

    def contains(self, mx: float, my: float) -> bool:
        return self.x <= mx < self.x + self.width and self.y <= my < self.y + self.height

    def index_at(self, mx: float, my: float) -> int:
        """返回窗口坐标 (mx, my) 命中的菜单项下标，未命中返回 -1"""
        if not self.contains(mx, my):
            return -1
        idx = int((my - self.y) // self.item_height)
        if 0 <= idx < len(self.items):
            return idx
        return -1

    def item_anchor(self, item: "MenuItem") -> Rect:
        """返回某个菜单项所在行在窗口坐标中的矩形（下一级面板的锚点）"""
        for i, it in enumerate(self.items):
            if it is item:
                return Rect(self.x, self.y + i * self.item_height, self.width, self.item_height)
        return Rect(self.x, self.y, self.width, self.item_height)


class _MenuPopupOverlay(Component):
    """
    水平菜单弹出子菜单浮层

    参考 ``_SelectOverlay`` 的 dropdown overlay 模式：
    - 打开时由 Menu 注册到 Window 的 OverlayStack（layer_name="dropdown"），覆盖整个窗口
    - 每层子菜单对应一个 _PopupPanel（支持多级级联），面板使用窗口绝对坐标绘制
    - 鼠标事件在浮层上以窗口坐标直接处理
    - 弹出期间接管全窗口鼠标事件（hit_test 恒 True），保证"点击外部先关闭浮层"

    交互模型（对齐主流 GUI 菜单栏，如 antd/Qt）：
    - 悬停菜单栏顶级父项 → 展开浮层；悬停其他父项 → 切换面板
    - 浮层内悬停含子菜单的项 → 级联展开下一层面板
    - 鼠标移出所有面板与菜单栏区域 → 延迟关闭（防面板间隙穿越闪烁）
    - 悬停菜单栏叶子项 / 鼠标离开窗口 / 滚轮滚动 → 立即关闭
    - 点击面板内叶子项 → 选中并收起
    """

    def __init__(self, menu: "Menu"):
        super().__init__()
        self._menu = menu
        self._panels: List[_PopupPanel] = []
        self._auto_close_timer_id: Optional[int] = None
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel)

    # ==================== 面板构建 ====================

    def build_root_panel(self, item: "MenuItem"):
        """为菜单栏顶级项构建第一层面板（重置所有级联面板）"""
        anchor = self._menu._get_popup_anchor_rect(item)
        self._panels = [self._build_panel(item.children or [], item, anchor, placement="below")]

    def _build_panel(
        self,
        items: List["MenuItem"],
        parent_item: "MenuItem",
        anchor: Rect,
        placement: str,
    ) -> _PopupPanel:
        """以 anchor（窗口坐标）为基准构建一层弹出面板，越界时翻转/夹取位置

        Args:
            placement: "below" = 第一层面板，锚点下方展开（放不下向上翻转）；
                       "right" = 级联面板，锚点右侧展开（放不下向左翻转）
        """
        width = self._menu._get_popup_width(items)
        height = len(items) * self._menu._get_item_height()
        root = self._menu.get_root_window()
        if placement == "below":
            x, y = anchor.x, anchor.y + anchor.height + _POPUP_GAP
            if root is not None and y + height > root.height - _WINDOW_MARGIN:
                y = anchor.y - height - _POPUP_GAP
        else:
            x, y = anchor.x + anchor.width + _POPUP_GAP, anchor.y
            if root is not None and x + width > root.width - _WINDOW_MARGIN:
                x = anchor.x - width - _POPUP_GAP
        if root is not None:
            x = max(_WINDOW_MARGIN, min(x, root.width - width - _WINDOW_MARGIN))
            y = max(_WINDOW_MARGIN, min(y, root.height - height - _WINDOW_MARGIN))
        return _PopupPanel(parent_item, items, x, y, width, height, self._menu._get_item_height())

    def _sync_subpanels(self, panel: _PopupPanel, hovered_item: Optional["MenuItem"]) -> bool:
        """hover 同步级联面板：截断更深层，hover 项有子菜单时向右展开

        Returns:
            面板结构是否发生变化（需要重绘）
        """
        level = self._panels.index(panel)
        changed = False
        if level + 1 < len(self._panels):
            self._panels = self._panels[: level + 1]
            changed = True
        if hovered_item is not None and hovered_item.children:
            already_open = level + 1 < len(self._panels) and self._panels[level + 1].parent_item is hovered_item
            if not already_open:
                anchor = panel.item_anchor(hovered_item)
                self._panels.append(self._build_panel(hovered_item.children, hovered_item, anchor, placement="right"))
                changed = True
        return changed

    # ==================== 命中测试 ====================

    def _top_panel_at(self, mx: float, my: float) -> Optional[_PopupPanel]:
        """返回包含窗口坐标的最上层（最后构建的）面板"""
        for panel in reversed(self._panels):
            if panel.contains(mx, my):
                return panel
        return None

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        # 防御：浮层必须覆盖整个窗口，否则事件命中失效（见 _open_popup）
        root = self._menu.get_root_window()
        if root is not None:
            self.width = root.width
            self.height = root.height
        return (self.width, self.height)

    def find_component_at(self, x: float, y: float):
        if not self._menu._popup_open:
            return None
        if not self.visible or not self.contains_point(x, y):
            return None
        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self._menu._popup_open:
            return False
        return True

    # ==================== 延迟关闭 ====================

    def _schedule_auto_close(self):
        """鼠标移出所有浮层区域后延迟关闭（鼠标在面板间隙穿越时不闪烁）"""
        if self._auto_close_timer_id is not None:
            return
        root = self._menu.get_root_window()
        if root is None:
            return
        self._auto_close_timer_id = root.timer_manager.set_timer(self._auto_close_tick, _AUTO_CLOSE_DELAY_MS)

    def _cancel_auto_close(self):
        if self._auto_close_timer_id is not None:
            root = self._menu.get_root_window()
            if root is not None:
                root.timer_manager.kill_timer(self._auto_close_timer_id)
            self._auto_close_timer_id = None

    def _auto_close_tick(self):
        self._auto_close_timer_id = None
        if self._menu._popup_open:
            self._menu._close_popup()

    # ==================== 事件处理 ====================

    def _handle_mouse_move(self, event):
        menu = self._menu
        if not menu._popup_open:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        mx, my = event.mouse.x, event.mouse.y

        changed = False
        panel = self._top_panel_at(mx, my)
        if panel is not None:
            # 在浮层面板内：hover 高亮 + 级联展开
            self._cancel_auto_close()
            idx = panel.index_at(mx, my)
            if idx != panel.hovered_index:
                panel.hovered_index = idx
                changed = True
            item = panel.items[idx] if idx >= 0 else None
            if item is not None and item.disabled:
                item = None
            if self._sync_subpanels(panel, item):
                changed = True
            menu._hovered_key = item.key if item is not None else None
            self.set_cursor(CursorType.HAND if item is not None else CursorType.ARROW)
        else:
            bar_item = menu._bar_item_at_window(mx, my)
            if bar_item is not None and not bar_item.disabled and bar_item.children:
                # 悬停菜单栏父项：切换/保持浮层
                self._cancel_auto_close()
                if menu._hovered_key != bar_item.key:
                    menu._hovered_key = bar_item.key
                    changed = True
                if self._panels and self._panels[0].parent_item is not bar_item:
                    self.build_root_panel(bar_item)
                    if menu._on_open_change:
                        menu._on_open_change(bar_item.key, True)
                    changed = True
                self.set_cursor(CursorType.HAND)
            else:
                # 悬停叶子顶级项 / 菜单栏空白 / 浮层与菜单栏之外：
                # 清除 hover 并延迟关闭（叶子项立即关闭，antd 语义）
                for p in self._panels:
                    if p.hovered_index != -1:
                        p.hovered_index = -1
                        changed = True
                if menu._hovered_key is not None:
                    menu._hovered_key = None
                    changed = True
                if bar_item is not None and not bar_item.disabled:
                    self._menu._close_popup()
                    return
                self._schedule_auto_close()
                self.set_cursor(CursorType.ARROW)

        if changed:
            # 注意：必须通过宿主 Menu 请求重绘——overlay 未走 mount 流程
            # （_is_mounted=False），自身的 request_repaint 会被挂载守卫吞掉，
            # 导致级联面板已构建但窗口不重绘（面板"不显示"）
            self._menu.request_repaint()

    def _handle_mouse_down(self, event):
        menu = self._menu
        if not menu._popup_open:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            menu._close_popup()
            return
        mx, my = event.mouse.x, event.mouse.y

        panel = self._top_panel_at(mx, my)
        if panel is not None:
            event.stop_propagation()
            idx = panel.index_at(mx, my)
            if idx < 0:
                return
            item = panel.items[idx]
            if item.disabled:
                return
            if item.children:
                # 点击面板内父项：toggle 其子面板
                level = self._panels.index(panel)
                self._panels = self._panels[: level + 1]
                self._sync_subpanels(panel, item)
                self._menu.request_repaint()  # 宿主已挂载，见 _handle_mouse_move 注释
            else:
                menu._select_leaf(item.key)
            return

        # 点击落在菜单栏上：叶子直接选中，父项已由悬停展开（无操作），空白关闭
        bar_item = menu._bar_item_at_window(mx, my)
        if bar_item is not None and not bar_item.disabled:
            if not bar_item.children:
                menu._select_leaf(bar_item.key)
            event.stop_propagation()
            return

        # 点击浮层与菜单栏之外：立即关闭
        self._cancel_auto_close()
        menu._close_popup()

    def _handle_mouse_leave(self, event):
        # 鼠标离开窗口客户区：立即关闭
        if self._menu._popup_open:
            self._cancel_auto_close()
            self._menu._close_popup()

    def _handle_mouse_wheel(self, event):
        # 滚轮滚动界面：立即收起浮层（滚动意图明确，不阻塞后续滚动）
        if not self._menu._popup_open:
            return
        self._cancel_auto_close()
        self._menu._close_popup()
        event.stop_propagation()

    # ==================== 渲染 ====================

    def render(self, context: IGraphicsContext):
        menu = self._menu
        if not menu._popup_open:
            return
        t = theme_manager.current_theme
        font_size = t.font_size_base
        font = Font(size=font_size, weight=400)
        active_font = Font(size=font_size, weight=500)
        panel_radius = t.border_radius_sm
        item_h = menu._get_item_height()

        for panel in self._panels:
            panel_rect = Rect(panel.x, panel.y, panel.width, panel.height)
            # antd 语义：浮层用 colorBgElevated + colorBorderSecondary 边框
            context.draw_rectangle(
                panel_rect,
                fill_color=t.bg_elevated,
                border_color=t.border_secondary,
                border_width=1,
                radius=panel_radius,
            )

            has_icon_col = menu._show_icon and any(it.icon for it in panel.items)

            for i, item in enumerate(panel.items):
                row_y = panel.y + i * item_h
                is_active = item.key == menu._active_key
                is_hovered = i == panel.hovered_index and not item.disabled

                # 分割线（divided 项顶部，首行不画）
                if item.divided and i > 0:
                    divider_rect = Rect(panel.x + 8, row_y, panel.width - 16, 1)
                    context.draw_rectangle(divider_rect, fill_color=t.border_secondary)

                # 选中项 primary_light9 背景（EP 语义）/ hover fill_tertiary（antd 语义）
                if is_active or is_hovered:
                    bg_rect = Rect(panel.x + 4, row_y + 1, panel.width - 8, item_h - 2)
                    context.draw_rectangle(
                        bg_rect,
                        fill_color=t.primary_light9 if is_active else t.fill_tertiary,
                        radius=panel_radius,
                    )

                if item.disabled:
                    color_obj = t.text_disabled
                elif is_active or is_hovered:
                    color_obj = t.primary
                else:
                    color_obj = t.text

                content_x = panel.x + _BAR_ITEM_PAD_X
                if item.icon and menu._show_icon:
                    menu._render_menu_icon(
                        context,
                        item.icon,
                        content_x,
                        row_y + (item_h - font_size) / 2,
                        font_size + 4,
                        font_size,
                        font,
                        color_obj,
                    )
                if has_icon_col:
                    # 有图标列时无图标项对齐文字（与垂直模式一致）
                    content_x += font_size + 4 + 6

                label_rect = Rect(
                    content_x,
                    row_y + (item_h - font_size) / 2,
                    menu._label_width(item.label) + 6,
                    font_size,
                )
                context.draw_text(item.label, label_rect, active_font if is_active else font, color_obj)

                if item.children:
                    arrow = Right(
                        size=_ARROW_SIZE,
                        color=t.text_disabled if item.disabled else t.text,
                    )
                    arrow.parent = self
                    arrow.layout(BoxConstraints.tight(_ARROW_SIZE, _ARROW_SIZE))
                    arrow.set_bounds_internal(
                        panel.x + panel.width - _BAR_ITEM_PAD_X - _ARROW_SIZE,
                        row_y + (item_h - _ARROW_SIZE) / 2,
                        _ARROW_SIZE,
                        _ARROW_SIZE,
                    )
                    arrow.update_absolute_position()
                    arrow.paint(context)


class Menu(Component):
    """
    菜单组件

    特性：
    - 支持垂直/水平/内联三种模式
    - 水平模式：顶级项横向排列，子菜单以浮层（OverlayStack dropdown 层）弹出，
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

    @property
    def mode(self) -> MenuMode:
        return self._mode

    @mode.setter
    def mode(self, value):
        self._mode = self.convert_enum(value, MenuMode)
        self.request_layout()

    @property
    def active_key(self) -> str:
        return self._active_key

    @active_key.setter
    def active_key(self, value: str):
        self._active_key = value
        self.request_repaint()

    @property
    def collapsed(self) -> bool:
        return self._collapsed

    @collapsed.setter
    def collapsed(self, value: bool):
        self._collapsed = value
        self.request_layout()

    @property
    def label(self) -> str:
        return self._label

    @label.setter
    def label(self, value: str):
        self._label = value

    @property
    def icon(self) -> str:
        return self._icon

    @icon.setter
    def icon(self, value: str):
        self._icon = value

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
    def disabled(self) -> bool:
        return self._disabled

    @disabled.setter
    def disabled(self, value: bool):
        self._disabled = value

    @property
    def divided(self) -> bool:
        return self._divided

    @divided.setter
    def divided(self, value: bool):
        self._divided = value

    @property
    def collapsed_width(self) -> float:
        return self._collapsed_width

    @collapsed_width.setter
    def collapsed_width(self, value: float):
        self._collapsed_width = value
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
        label: str = "",
        icon: str = "",
        key: str = "",
        children: Optional[List["Menu"]] = None,
        items: Optional[List[MenuItem]] = None,
        data: Optional[List[dict]] = None,
        disabled: bool = False,
        divided: bool = False,
        mode: Union[MenuMode, str] = MenuMode.VERTICAL,
        active_key: str = "",
        collapsed: bool = False,
        collapsed_width: float = 64,
        show_icon: bool = True,
        on_select: Optional[Callable[[str], None]] = None,
        on_open_change: Optional[Callable[[str, bool], None]] = None,
        **kwargs,
    ):
        """
        Args:
            label: 菜单项标签文字
            icon: 菜单项图标（字符串或 SVG 图标对象）
            key: 菜单项唯一标识
            children: 子菜单列表（Menu 嵌套）
            items: MenuItem 对象列表
            data: 字典数据列表（自动转换为 MenuItem）
            disabled: 是否禁用
            divided: 是否显示分割线
            mode: 菜单模式（MenuMode.VERTICAL / HORIZONTAL / INLINE）
            active_key: 当前激活项的 key
            collapsed: 是否折叠（仅垂直模式有效）
            collapsed_width: 折叠后的宽度
            show_icon: 是否显示菜单项图标（False 时不渲染图标，布局按纯文字计算，不为图标预留空间）
            on_select: 选中菜单项的回调，接收 key
            on_open_change: 展开/折叠子菜单的回调，接收 key 和展开状态
            **kwargs: 基类 Component 参数（如 key, id, on_click 等）
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_key: Optional[str] = None
        self._menu_key = key
        self._on_select = on_select
        self._on_open_change = on_open_change
        # 水平模式弹出子菜单浮层状态
        self._popup_open = False
        self._overlay: Optional[_MenuPopupOverlay] = None

        # _children 覆盖基类实例属性（组合式子组件管理，与基类 _children 冲突故直接赋值）
        self._children = list(children) if children else []

        # property 参数走 setter
        self.label = label
        self.icon = icon
        self.disabled = disabled
        self.divided = divided
        self.collapsed_width = collapsed_width
        self.show_icon = show_icon
        self.mode = self.convert_enum(mode, MenuMode)
        self.active_key = active_key
        self.collapsed = collapsed

        if items is not None:
            self._items = items
        elif data is not None:
            self._items = MenuItem.from_list(data)
        elif self._children:
            self._items = [c._to_menu_item() for c in self._children if isinstance(c, Menu)]
        else:
            self._items = []

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _to_menu_item(self) -> MenuItem:
        child_items = None
        if self._children:
            child_items = [c._to_menu_item() for c in self._children if isinstance(c, Menu)]
        return MenuItem(
            key=self._menu_key,
            label=self._label,
            icon=self._icon,
            children=child_items,
            disabled=self._disabled,
            divided=self._divided,
        )

    def _flatten_visible_items(self, items: Optional[List[MenuItem]] = None, depth: int = 0) -> List[Tuple[MenuItem, int]]:
        result = []
        for item in items or self._items:
            result.append((item, depth))
            if self._mode == MenuMode.INLINE and item.expanded and item.children:
                result.extend(self._flatten_visible_items(item.children, depth + 1))
        return result

    def _get_item_height(self) -> float:
        return theme_manager.current_theme.menu_item_height

    def _get_sub_item_height(self) -> float:
        return theme_manager.current_theme.menu_item_height

    def _get_total_height(self) -> float:
        if self._mode == MenuMode.HORIZONTAL:
            return self._get_item_height()
        visible = self._flatten_visible_items()
        total = 0.0
        for item, depth in visible:
            total += self._get_sub_item_height() if depth > 0 else self._get_item_height()
        return total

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
        if not self._active_key or not item.children:
            return False
        return self._find_item_by_key(item.children, self._active_key) is not None

    @staticmethod
    def _get_icon_display(icon) -> str:
        if not icon:
            return ""
        if hasattr(icon, "_text") and hasattr(icon, "_path"):
            return getattr(icon, "_text", "")
        return str(icon)

    def _render_menu_icon(
        self, context: IGraphicsContext, icon, x: float, y: float, w: float, h: float, font: Font, color: Color
    ):
        if not icon:
            return
        if isinstance(icon, str):
            icon_rect = Rect(x, y, w, h)
            context.draw_text(icon, icon_rect, font, color)
        elif hasattr(icon, "_text") and icon._text:
            icon_rect = Rect(x, y, w, h)
            context.draw_text(icon._text, icon_rect, font, color)
        elif hasattr(icon, "_parsed_paths") and icon._parsed_paths:
            scale = w / getattr(icon, "view_box_size", 24.0)
            stroke_w = getattr(icon, "_stroke_width", None)
            if stroke_w is not None:
                stroke = stroke_w * scale
            else:
                stroke = max(1.0, w * 0.052)
            for commands in icon._parsed_paths:
                if not commands:
                    continue
                path_obj = context.create_path()
                icon._replay_commands(path_obj, commands)
                context.save()
                context.translate(x, y)
                if scale != 1.0:
                    context.scale(scale, scale)
                vb_x = getattr(icon, "_view_box_x", 0.0)
                vb_y = getattr(icon, "_view_box_y", 0.0)
                if vb_x != 0 or vb_y != 0:
                    context.translate(-vb_x, -vb_y)
                context.draw_path(
                    path_obj,
                    fill_color=color,
                    border_color=color,
                    border_width=stroke,
                    linecap=getattr(icon, "_stroke_linecap", "round"),
                    linejoin=getattr(icon, "_stroke_linejoin", "round"),
                )
                context.restore()
                path_obj.dispose()

    def _find_item_at_y(self, local_y: float):
        """根据 y 坐标查找对应的菜单项（考虑子项不同高度）"""
        visible = self._flatten_visible_items()
        y_offset = 0.0
        for item, depth in visible:
            item_h = self._get_sub_item_height() if depth > 0 else self._get_item_height()
            if y_offset <= local_y < y_offset + item_h:
                return item, depth
            y_offset += item_h
        return None, None

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_y = event.local_y

        if self._mode == MenuMode.HORIZONTAL:
            found = None
            item = self._bar_item_at_local(event.local_x)
            if item is not None and not item.disabled:
                found = item.key
            if found != self._hovered_key:
                self._hovered_key = found
                self.set_cursor(CursorType.HAND if found else CursorType.ARROW)
                self.request_repaint()
            # 悬停含子菜单的顶级项：直接展开浮层（主流 GUI 菜单栏行为）
            if item is not None and not item.disabled and item.children and not self._popup_open:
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

    def _handle_mouse_down(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return

        if self._mode == MenuMode.HORIZONTAL:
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

        if item.children and self._mode == MenuMode.INLINE:
            item.expanded = not item.expanded
            if self._on_open_change:
                self._on_open_change(item.key, item.expanded)
            self.request_layout()
            self.request_repaint()
        else:
            self._active_key = item.key
            if self._on_select:
                self._on_select(item.key)
            self.request_repaint()

    def on_unmount(self):
        """卸载时关闭子菜单浮层，避免 OverlayStack 残留"""
        self._close_popup()
        super().on_unmount()

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._mode == MenuMode.HORIZONTAL:
            layout = self._get_bar_layout()
            if layout:
                total_w = layout[-1][1] + layout[-1][2] + _BAR_PAD_X
            else:
                total_w = _BAR_PAD_X * 2
            return (total_w, self._get_item_height())
        if self._collapsed:
            return (self._collapsed_width, self._get_total_height())
        else:
            return (240, self._get_total_height())

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._mode == MenuMode.HORIZONTAL:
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
        font_size = theme_manager.current_theme.font_size_base
        x = _BAR_PAD_X
        result: List[Tuple[MenuItem, float, float]] = []
        for item in self._items:
            w = _BAR_ITEM_PAD_X * 2 + self._label_width(item.label)
            if item.icon and self._show_icon:
                w += font_size + 4 + 6
            if item.children:
                w += _ARROW_SIZE + 4
            w = max(w, _BAR_ITEM_MIN_W)
            result.append((item, x, w))
            x += w + _BAR_GAP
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

    def _get_popup_anchor_rect(self, item: MenuItem) -> Rect:
        """顶级项在窗口坐标中的矩形（第一层弹出面板的锚点）"""
        abs_x, abs_y = self.get_absolute_position()
        for it, bx, bw in self._get_bar_layout():
            if it is item:
                return Rect(abs_x + bx, abs_y, bw, self.height)
        return Rect(abs_x, abs_y, 0.0, self.height)

    def _get_popup_width(self, items: List[MenuItem]) -> float:
        """计算弹出面板宽度（容纳最长标签 + 可选图标列 + 可选箭头列）"""
        font_size = theme_manager.current_theme.font_size_base
        has_icon = self._show_icon and any(item.icon for item in items)
        has_arrow = any(item.children for item in items)
        label_w = max((self._label_width(item.label) for item in items), default=0.0)
        width = _BAR_ITEM_PAD_X * 2 + label_w
        if has_icon:
            width += font_size + 4 + 6
        if has_arrow:
            width += _ARROW_SIZE + 8
        return max(width, 120.0)

    def _ensure_popup_overlay(self) -> "_MenuPopupOverlay":
        if self._overlay is None:
            self._overlay = _MenuPopupOverlay(self)
        return self._overlay

    def _open_popup(self, item: MenuItem):
        """打开顶级项的子菜单浮层（已打开时切换到该项）

        悬停顶级父项（推荐）或点击均可触发。
        """
        if not item.children:
            return
        overlay = self._ensure_popup_overlay()
        self._popup_open = True
        # 浮层覆盖整个窗口：必须设置尺寸，否则 contains_point 恒 False，
        # find_component_at 返回 None，所有鼠标事件穿透到下层组件（点击失效）
        root = self.get_root_window()
        if root is not None:
            overlay.width = root.width
            overlay.height = root.height
        overlay.build_root_panel(item)
        if root is not None:
            root.overlay_stack.push(overlay, layer_name="dropdown")
        if self._on_open_change:
            self._on_open_change(item.key, True)
        self.request_repaint()

    def _close_popup(self):
        """关闭子菜单浮层"""
        if not self._popup_open:
            return
        root_item_key = ""
        if self._overlay is not None and self._overlay._panels:
            root_item_key = self._overlay._panels[0].parent_item.key
        self._popup_open = False
        if self._overlay is not None:
            self._overlay._cancel_auto_close()
            self._overlay._panels = []
        root = self.get_root_window()
        if root is not None and self._overlay is not None:
            root.overlay_stack.pop(self._overlay)
        self._hovered_key = None
        if root_item_key and self._on_open_change:
            self._on_open_change(root_item_key, False)
        self.request_repaint()

    def _select_leaf(self, key: str):
        """选中叶子项（水平菜单栏与弹层面板通用）"""
        self._active_key = key
        self._close_popup()
        if self._on_select:
            self._on_select(key)
        self.request_repaint()

    def _render_horizontal(self, context: IGraphicsContext):
        # ✅ theme_manager.current_theme.X 已是 Color 实例，渲染层直接使用
        # 激活文字/指示条用 primary；悬停/展开背景用 fill_tertiary（antd 语义）。
        # 注意不能用 primary_bg 做激活底：它是 HSV 色板浅色端（中饱和蓝），
        # 与 primary 文字对比度不足，文字会"隐形"（如需背景底请用 primary_light9）。
        bg_color = theme_manager.current_theme.bg_container
        primary_color = theme_manager.current_theme.primary
        hover_bg = theme_manager.current_theme.fill_tertiary
        item_radius = theme_manager.current_theme.border_radius_sm
        font_size = theme_manager.current_theme.font_size_base
        item_h = self._get_item_height()

        bg_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(bg_rect, fill_color=bg_color)

        font = Font(size=font_size, weight=400)
        active_font = Font(size=font_size, weight=500)

        for item, bx, bw in self._get_bar_layout():
            is_active = item.key == self._active_key or self._is_ancestor_of_active(item)
            is_open = (
                self._popup_open
                and self._overlay is not None
                and self._overlay._panels
                and self._overlay._panels[0].parent_item is item
            )
            is_hovered = item.key == self._hovered_key and not item.disabled

            # hover / 展开中：fill_tertiary 圆角背景
            if (is_hovered or is_open) and not item.disabled:
                hover_rect = Rect(bx + 2, 2, bw - 4, item_h - 4)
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

            content_x = bx + _BAR_ITEM_PAD_X
            if item.icon and self._show_icon:
                self._render_menu_icon(
                    context,
                    item.icon,
                    content_x,
                    (item_h - font_size) / 2,
                    font_size + 4,
                    font_size,
                    active_font if is_active else font,
                    color_obj,
                )
                content_x += font_size + 4 + 6

            label_rect = Rect(
                content_x,
                (item_h - font_size) / 2,
                self._label_width(item.label) + 6,
                font_size,
            )
            context.draw_text(item.label, label_rect, active_font if is_active else font, color_obj)
            content_x += self._label_width(item.label)

            # 有子菜单的顶级项： Down 箭头提示浮层（独立空间，紧随文字之后）
            if item.children:
                arrow = Down(size=_ARROW_SIZE, color=color_obj)
                arrow.parent = self
                arrow.layout(BoxConstraints.tight(_ARROW_SIZE, _ARROW_SIZE))
                arrow.set_bounds_internal(content_x + 2, (item_h - _ARROW_SIZE) / 2, _ARROW_SIZE, _ARROW_SIZE)
                arrow.update_absolute_position()
                arrow.paint(context)

    def _render_vertical(self, context: IGraphicsContext):
        # ✅ theme_manager.current_theme.X 已是 Color 实例，渲染层直接使用
        # 激活背景用 primary_light9（primary 混 90% 白，对齐 EP/AGENTS.md 选中项底规范）：
        # primary_bg 是 HSV 色板浅色端（中饱和蓝），与 primary 文字对比度不足，文字会"隐形"
        bg_color = theme_manager.current_theme.bg_container
        primary_color = theme_manager.current_theme.primary
        active_bg = theme_manager.current_theme.primary_light9
        hover_bg = theme_manager.current_theme.fill_tertiary
        item_radius = theme_manager.current_theme.border_radius_sm

        bg_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(bg_rect, fill_color=bg_color)

        visible = self._flatten_visible_items()
        font = Font(size=theme_manager.current_theme.font_size_base, weight=400)
        active_font = Font(size=theme_manager.current_theme.font_size_base, weight=500)

        y_offset = 0.0
        for i, (item, depth) in enumerate(visible):
            item_h = self._get_sub_item_height() if depth > 0 else self._get_item_height()
            iy = y_offset
            is_active = item.key == self._active_key
            is_ancestor_active = not is_active and self._is_ancestor_of_active(item)
            is_hovered = item.key == self._hovered_key

            # 激活项：primary_light9 圆角背景 + rounded corners
            if is_active:
                active_rect = Rect(4, iy + 2, self.width - 8, item_h - 4)
                context.draw_rectangle(active_rect, fill_color=active_bg, radius=item_radius)

            # hover：fill_tertiary 圆角背景
            if is_hovered and not is_active and not item.disabled:
                hover_rect = Rect(4, iy + 2, self.width - 8, item_h - 4)
                context.draw_rectangle(hover_rect, fill_color=hover_bg, radius=item_radius)

            # disabled：text_disabled
            if item.disabled:
                color_obj = theme_manager.current_theme.text_disabled
            elif is_active:
                color_obj = primary_color
            elif is_ancestor_active:
                color_obj = primary_color
            elif is_hovered:
                color_obj = primary_color  # antd: hover 文字 = colorPrimary
            else:
                color_obj = theme_manager.current_theme.text  # antd: 未选中 = colorText

            # 缩进：base-level-padding=20, level-padding=20
            indent: float = depth * 20 + 20
            if self._collapsed:
                indent = (self._collapsed_width - 16) / 2

            if is_active:
                use_font = active_font
            else:
                use_font = font

            if self._collapsed and item.icon and self._show_icon:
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
            elif self._collapsed:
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

                if item.children and self._mode == MenuMode.INLINE:
                    arrow_s = 12
                    arrow_x = self.width - 20
                    arrow_y = y_offset + (item_h - arrow_s) / 2
                    if item.expanded:
                        icon = Down(size=arrow_s, color=theme_manager.current_theme.text)
                    else:
                        icon = Right(size=arrow_s, color=theme_manager.current_theme.text)
                    icon.parent = self
                    icon.layout(BoxConstraints.tight(arrow_s, arrow_s))
                    icon.set_bounds_internal(arrow_x, arrow_y, arrow_s, arrow_s)
                    icon.update_absolute_position()
                    icon.paint(context)

            y_offset += item_h

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
