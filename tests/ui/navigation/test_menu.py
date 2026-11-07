from tiny_gui.core.events import EventType
from tiny_gui.ui import (
    BoxConstraints,
    Button,
    Column,
    ListView,
    Menu,
    Padding,
    Row,
    SizedBox,
    Window,
)
from tiny_gui.ui.display.icon import Icon
from tiny_gui.ui.enums import MenuMode
from tiny_gui.ui.navigation._menu_items import DIVIDER_HEIGHT
from tiny_gui.ui.navigation.menu import (
    _AUTO_CLOSE_DELAY_MS,
    _POPUP_GAP,
    _WINDOW_MARGIN,
    MenuItem,
)

from ..display._spy_context import SpyContext


class TestMenuItem:
    def test_default(self):
        item = MenuItem(key="1", label="菜单项")
        assert item.key == "1"
        assert item.label == "菜单项"
        assert item.children is None
        assert item.disabled is False
        assert item.divided is False

    def test_with_children(self):
        child = MenuItem(key="1-1", label="子菜单")
        parent = MenuItem(key="1", label="父菜单", children=[child])
        assert len(parent.children) == 1

    def test_disabled(self):
        item = MenuItem(key="1", label="禁用", disabled=True)
        assert item.disabled is True


class TestMenu:
    def test_default(self):
        m = Menu()
        assert m.mode == MenuMode.VERTICAL
        assert m.active_key == ""

    def test_with_items(self):
        items = [
            MenuItem(key="1", label="首页"),
            MenuItem(key="2", label="关于"),
        ]
        m = Menu(items=items)
        assert len(m._items) == 2

    def test_mode_string(self):
        m = Menu(mode="vertical")
        assert m.mode == MenuMode.VERTICAL

    def test_mode_inline(self):
        m = Menu(mode=MenuMode.INLINE)
        assert m.mode == MenuMode.INLINE

    def test_active_key(self):
        m = Menu(active_key="1")
        assert m.active_key == "1"

    def test_collapsed(self):
        m = Menu(collapsed=True)
        assert m.collapsed is True

    def test_show_icon_default(self):
        m = Menu()
        assert m.show_icon is True

    def test_show_icon_false(self):
        m = Menu(show_icon=False)
        assert m.show_icon is False

    def test_show_icon_setter(self):
        m = Menu()
        m.show_icon = False
        assert m.show_icon is False
        m.show_icon = True
        assert m.show_icon is True

    def test_layout(self):
        items = [
            MenuItem(key="1", label="首页"),
            MenuItem(key="2", label="关于"),
        ]
        m = Menu(items=items)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = m.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_children_nested(self):
        m = Menu(
            children=[
                Menu(label="首页", key="home"),
                Menu(
                    label="用户管理",
                    key="user",
                    children=[
                        Menu(label="用户列表", key="user-list"),
                        Menu(label="角色管理", key="user-role"),
                    ],
                ),
                Menu(label="系统设置", key="settings"),
            ],
            mode=MenuMode.INLINE,
        )
        assert m.mode == MenuMode.INLINE
        assert len(m._items) == 3
        assert m._items[0].key == "home"
        assert m._items[0].label == "首页"
        assert m._items[0].children is None
        assert m._items[1].key == "user"
        assert m._items[1].label == "用户管理"
        assert m._items[1].children is not None
        assert len(m._items[1].children) == 2
        assert m._items[1].children[0].key == "user-list"
        assert m._items[1].children[1].key == "user-role"
        assert m._items[2].key == "settings"
        assert m._items[2].children is None

    def test_children_flatten_collapsed(self):
        m = Menu(
            children=[
                Menu(label="首页", key="home"),
                Menu(
                    label="用户管理",
                    key="user",
                    children=[
                        Menu(label="用户列表", key="user-list"),
                    ],
                ),
            ],
            mode=MenuMode.INLINE,
        )
        visible = m._flatten_visible_items()
        assert len(visible) == 2
        assert visible[0][0].key == "home"
        assert visible[1][0].key == "user"

    def test_children_flatten_expanded(self):
        m = Menu(
            children=[
                Menu(label="首页", key="home"),
                Menu(
                    label="用户管理",
                    key="user",
                    children=[
                        Menu(label="用户列表", key="user-list"),
                    ],
                ),
            ],
            mode=MenuMode.INLINE,
        )
        m._items[1].expanded = True
        visible = m._flatten_visible_items()
        assert len(visible) == 3
        assert visible[0][0].key == "home"
        assert visible[0][1] == 0
        assert visible[1][0].key == "user"
        assert visible[1][1] == 0
        assert visible[2][0].key == "user-list"
        assert visible[2][1] == 1

    def test_data_with_label_key(self):
        m = Menu(
            data=[
                {
                    "label": "计划管理",
                    "key": "plan",
                    "icon": "I",
                    "children": [
                        {"label": "排产明细", "key": "schedule"},
                        {"label": "主件配置", "key": "config"},
                    ],
                },
                {"label": "系统设置", "key": "settings"},
            ],
            mode=MenuMode.INLINE,
        )
        assert len(m._items) == 2
        assert m._items[0].key == "plan"
        assert m._items[0].label == "计划管理"
        assert m._items[0].icon == "I"
        assert len(m._items[0].children) == 2
        assert m._items[0].children[0].key == "schedule"
        assert m._items[0].children[0].label == "排产明细"
        assert m._items[1].key == "settings"
        assert m._items[1].children is None

    def test_data_with_icon_component_text(self):
        icon = Icon(text="X")
        m = Menu(
            data=[
                {"label": "测试", "key": "test", "icon": icon},
            ],
            mode=MenuMode.VERTICAL,
        )
        item = m._items[0]
        assert hasattr(item.icon, "_text")
        assert item.icon._text == "X"

    def test_on_select_callback(self):
        selected_keys = []

        def on_select(key):
            selected_keys.append(key)

        m = Menu(
            children=[
                Menu(label="首页", key="home"),
            ],
            mode=MenuMode.VERTICAL,
            on_select=on_select,
        )
        m.active_key = "home"
        m._on_select(m.active_key)
        assert selected_keys == ["home"]

    def test_on_open_change_callback(self):
        events = []

        def on_open_change(key, expanded):
            events.append((key, expanded))

        m = Menu(
            children=[
                Menu(
                    label="用户管理",
                    key="user",
                    children=[
                        Menu(label="用户列表", key="user-list"),
                    ],
                ),
            ],
            mode=MenuMode.INLINE,
            on_open_change=on_open_change,
        )
        m._items[0].expanded = True
        m._on_open_change("user", True)
        assert events == [("user", True)]

    def test_nested_deep(self):
        m = Menu(
            children=[
                Menu(
                    label="A",
                    key="a",
                    children=[
                        Menu(
                            label="A1",
                            key="a1",
                            children=[
                                Menu(label="A1a", key="a1a"),
                            ],
                        ),
                    ],
                ),
            ],
            mode=MenuMode.INLINE,
        )
        assert len(m._items) == 1
        assert m._items[0].children[0].children[0].key == "a1a"

        m._items[0].expanded = True
        m._items[0].children[0].expanded = True
        visible = m._flatten_visible_items()
        assert len(visible) == 3
        assert visible[0][1] == 0
        assert visible[1][1] == 1
        assert visible[2][1] == 2


class TestMenuIconComponent:
    """组件形态图标（Icon / Svg 组件实例）：布局到菜单槽位并绘制，颜色跟随项状态。"""

    def _make_window(self, headless_runner, icon, active_key):
        from tiny_gui.ui import Window

        menu = Menu(
            children=[Menu(label="首页", icon=icon, key="/")],
            mode=MenuMode.VERTICAL,
            active_key=active_key,
        )
        win = Window(title="T", width=400, height=300, child=menu)
        runner = headless_runner(win)
        assert runner.pump_frame() is not None
        return icon

    def test_active_item_icon_laid_out_and_tinted_primary(self, headless_runner):
        from tiny_gui.theme import theme_manager
        from tiny_gui.ui.display.icons import Home

        icon = self._make_window(headless_runner, Home(size=16), active_key="/")
        # 图标按菜单槽位内最大正方形布局（槽位高 = font_size_base）
        assert icon.width == icon.height > 0
        # 选中项：图标颜色由菜单状态接管（primary）
        assert icon.color == theme_manager.current_theme.primary

    def test_inactive_item_icon_color_is_text(self, headless_runner):
        from tiny_gui.theme import theme_manager
        from tiny_gui.ui.display.icons import Home

        icon = self._make_window(headless_runner, Home(size=16), active_key="")
        assert icon.color == theme_manager.current_theme.text

    def test_disabled_item_icon_color_is_text_disabled(self, headless_runner):
        from tiny_gui.theme import theme_manager
        from tiny_gui.ui.display.icons import Home

        icon = Home(size=16)
        menu = Menu(
            children=[Menu(label="禁用项", icon=icon, key="/disabled", disabled=True)],
            mode=MenuMode.VERTICAL,
            active_key="",
        )
        from tiny_gui.ui import Window

        win = Window(title="T", width=400, height=300, child=menu)
        runner = headless_runner(win)
        assert runner.pump_frame() is not None
        assert icon.color == theme_manager.current_theme.text_disabled


class TestMenuDivider:
    """空标签 + divided 的项渲染为单根分割线（antd Menu.Divider 语义）。"""

    @staticmethod
    def _make_menu(**kwargs):
        return Menu(
            items=[
                MenuItem(key="edit", label="编辑"),
                MenuItem(key="divider", label="", divided=True),
                MenuItem(key="delete", label="删除"),
            ],
            **kwargs,
        )

    def test_divider_row_is_thin(self):
        menu = self._make_menu()
        item_h = menu._get_item_height()
        assert menu._get_total_height() == 2 * item_h + DIVIDER_HEIGHT

    def test_labeled_divided_item_keeps_full_row(self):
        menu = Menu(items=[MenuItem(key="a", label="A"), MenuItem(key="b", label="B", divided=True)])
        assert menu._get_total_height() == 2 * menu._get_item_height()

    def test_divider_row_not_hittable(self):
        menu = self._make_menu()
        item_h = menu._get_item_height()
        assert menu._find_item_at_y(item_h + DIVIDER_HEIGHT / 2) == (None, None)
        item, depth = menu._find_item_at_y(item_h + DIVIDER_HEIGHT + 1)
        assert item is not None and item.key == "delete" and depth == 0

    def test_divider_renders_single_line(self):
        menu = self._make_menu()
        menu.layout(BoxConstraints(0, 300, 0, 300))
        ctx = SpyContext()
        menu.render(ctx)

        item_h = menu._get_item_height()
        lines = [c["rect"] for c in ctx.calls if c["method"] == "draw_rectangle" and c["rect"].height == 1]
        assert len(lines) == 1
        assert lines[0].x == 8
        assert lines[0].y == item_h + (DIVIDER_HEIGHT - 1) / 2
        assert lines[0].width == menu.width - 16
        # 分割项只画线，不画文字
        assert ctx.texts() == ["编辑", "删除"]

    def test_click_divider_does_not_select(self, headless_runner):
        selected = []
        menu = self._make_menu(on_select=selected.append)
        window = Window(title="T", width=300, height=200, child=menu)
        runner = headless_runner(window)
        runner.pump_frame()

        mx, my = menu.get_absolute_position()
        item_h = menu._get_item_height()
        runner.click(int(mx + 20), int(my + item_h + DIVIDER_HEIGHT / 2))

        assert menu.active_key == ""
        assert selected == []

    def test_popup_panel_divider_is_thin(self, headless_runner):
        menu = Menu(
            items=[
                MenuItem(
                    key="products",
                    label="产品",
                    children=[
                        MenuItem(key="p1", label="产品一"),
                        MenuItem(key="divider", label="", divided=True),
                        MenuItem(key="p2", label="产品二"),
                    ],
                ),
            ],
            mode=MenuMode.HORIZONTAL,
        )
        window = Window(title="T", width=400, height=300, child=menu)
        runner = headless_runner(window)
        runner.pump_frame()
        menu._open_popup(menu._items[0])
        runner.pump_frame()

        panel = menu._overlay.root_panel
        item_h = menu._get_item_height()
        assert panel.height == 2 * item_h + DIVIDER_HEIGHT

        ax, ay = panel.get_absolute_position()
        assert panel.index_at(ax + 1, ay + item_h + 1) == 1
        assert panel._item_at_local(1, item_h + 1) == (None, -1)

        # 分割线下方叶子仍可点击选中（行偏移按细线行累计）
        runner.click(int(ax + panel.width / 2), int(ay + item_h + DIVIDER_HEIGHT + item_h / 2))
        assert menu.active_key == "p2"


class TestMenuHorizontal:
    """水平模式：顶级项横排，子菜单以浮层（窗口内容栈）弹出"""

    def _make_menu(self, **kwargs) -> Menu:
        items = [
            MenuItem(key="home", label="首页"),
            MenuItem(
                key="products",
                label="产品",
                children=[
                    MenuItem(key="p-web", label="Web 应用"),
                    MenuItem(
                        key="p-mobile",
                        label="移动端",
                        children=[MenuItem(key="p-ios", label="iOS")],
                    ),
                    MenuItem(key="p-disabled", label="禁用项", disabled=True),
                    MenuItem(key="p-divided", label="分割项", divided=True),
                ],
            ),
            MenuItem(key="about", label="关于"),
        ]
        return Menu(items=items, mode=MenuMode.HORIZONTAL, **kwargs)

    def test_mode_horizontal(self):
        m = Menu(mode="horizontal")
        assert m.mode == MenuMode.HORIZONTAL

    def test_preferred_size(self):
        m = self._make_menu()
        w, h = m.get_preferred_size()
        assert w > 0
        assert h == m._get_item_height()

    def test_bar_layout_covers_items(self):
        m = self._make_menu()
        layout = m._get_bar_layout()
        assert len(layout) == 3
        # 项依次向右排列，无重叠
        for (_i1, x1, w1), (_i2, x2, _w2) in zip(layout, layout[1:]):
            assert x2 >= x1 + w1
        # 宽度含内边距与 CJK 全角文字估算宽度
        assert layout[0][2] >= 12 * 2 + m._label_width("首页")
        # 含子菜单的项为箭头预留独立空间（不被文字挤压）
        assert layout[1][2] >= 12 * 2 + m._label_width("产品") + 12 + 4

    def test_bar_item_hit(self):
        m = self._make_menu()
        layout = m._get_bar_layout()
        item, x, w = layout[1]
        assert m._bar_item_at_local(x + w / 2) is item
        assert m._bar_item_at_local(-10) is None

    # ==================== 挂载 / 事件驱动（锚定浮层协议） ====================

    @staticmethod
    def _mount(headless_runner, menu, *, width=400, height=300, children=None):
        if children is None:
            window = Window(title="T", width=width, height=height, child=menu)
        else:
            window = Window(title="T", width=width, height=height, children=children)
        runner = headless_runner(window)
        runner.pump_frame()
        return window, runner

    def _open(self, headless_runner, menu, **kwargs):
        window, runner = self._mount(headless_runner, menu, **kwargs)
        menu._open_popup(menu._items[1])
        runner.pump_frame()
        return window, runner

    @staticmethod
    def _row_center(panel, row):
        """面板第 row 行的窗口中心坐标。"""
        ax, ay = panel.get_absolute_position()
        return int(ax + panel.width / 2), int(ay + (row + 0.5) * panel.item_height)

    def test_open_popup_on_leaf_noop(self):
        m = self._make_menu()
        m._open_popup(m._items[0])
        assert m.popup_open is False

    def test_close_popup(self):
        m = self._make_menu()
        m._open_popup(m._items[1])
        m._close_popup()
        assert m.popup_open is False
        assert m._overlay._panels == []

    def test_select_leaf(self):
        selected = []
        m = self._make_menu(on_select=selected.append)
        m._select_leaf("p-web")
        assert m.active_key == "p-web"
        assert selected == ["p-web"]
        assert m.popup_open is False

    def test_ancestor_highlight(self):
        m = self._make_menu()
        m._select_leaf("p-web")
        # 顶级项"产品"应视为激活（子孙被选中）
        assert m._is_ancestor_of_active(m._items[1]) is True

    def test_open_change_callback(self):
        events = []
        m = self._make_menu(on_open_change=lambda k, v: events.append((k, v)))
        m._open_popup(m._items[1])
        m._close_popup()
        assert events == [("products", True), ("products", False)]

    def test_popup_width_respects_show_icon(self):
        m = self._make_menu()
        # 追加长标签项，使宽度超过 120 下限，能体现图标列宽度差异
        m._items[1].children.append(MenuItem(key="p-long", label="超长菜单项标签用于测试宽度估算", icon="X"))
        w_with = m._get_popup_width(m._items[1].children)
        m.show_icon = False
        w_without = m._get_popup_width(m._items[1].children)
        assert w_without < w_with

    def test_root_panel_anchored_below_bar(self, headless_runner):
        """根面板锚定菜单栏顶级项：位置 = 项 x / 菜单栏下方，尺寸由内容决定。"""
        menu = self._make_menu()
        window, _runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel

        mx, my = menu.get_absolute_position()
        px, py = panel.get_absolute_position()
        assert panel.parent_item is menu._items[1]
        assert [it.key for it in panel.items] == ["p-web", "p-mobile", "p-disabled", "p-divided"]
        assert px == mx + menu._get_popup_anchor_offset(menu._items[1])
        assert py == my + menu.height + _POPUP_GAP
        assert panel.width == menu._get_popup_width(menu._items[1].children)
        assert panel.height == 4 * menu._get_item_height()
        assert panel.width < window.width

    def test_root_panel_is_not_fullscreen_hit_area(self, headless_runner):
        """面板只占自身矩形：层贴合窗口，但窗口空白区不属于浮层命中范围。"""
        menu = self._make_menu()
        window, _runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel
        layer = window.overlay_host.layer_for(panel)

        assert layer is not None
        assert (layer.width, layer.height) == (window.width, window.height)
        assert panel.hit_test(399, 299) is False
        assert window.find_component_at(399, 299) is window
        entry = window.overlay_host._get_entry(panel)
        assert entry is not None and entry.barrier is False

    def test_resize_reclamps_panel_inside_window(self, headless_runner):
        menu = self._make_menu()
        window, runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel
        assert panel.height == 4 * menu._get_item_height()

        runner.resize(400, 120)
        runner.pump_frame()

        px, py = panel.get_absolute_position()
        assert panel.height == 120 - 2 * _WINDOW_MARGIN
        assert py >= _WINDOW_MARGIN
        assert py + panel.height <= 120 - _WINDOW_MARGIN
        assert px + panel.width <= 400 - _WINDOW_MARGIN

    def test_flip_above_when_no_space_below(self, headless_runner):
        menu = self._make_menu()
        window = Window(
            title="T",
            width=400,
            height=300,
            children=[Column(children=[SizedBox(height=200), menu])],
        )
        runner = headless_runner(window)
        runner.pump_frame()
        menu._open_popup(menu._items[1])
        runner.pump_frame()

        panel = menu._overlay.root_panel
        _mx, my = menu.get_absolute_position()
        _px, py = panel.get_absolute_position()
        # 下方空间不足 → 翻转到菜单栏上方（offset 正值表示远离锚点）
        assert py + panel.height == my - _POPUP_GAP
        assert py >= _WINDOW_MARGIN

    def test_subpanel_anchored_to_hovered_row(self, headless_runner):
        menu = self._make_menu()
        window, runner = self._open(headless_runner, menu)
        root_panel = menu._overlay.root_panel
        rx, ry = root_panel.get_absolute_position()

        runner.move_mouse(*self._row_center(root_panel, 1))
        runner.pump_frame()

        panels = menu._overlay._panels
        assert len(panels) == 2
        sub = panels[1]
        assert sub.parent_item.key == "p-mobile"
        sx, sy = sub.get_absolute_position()
        assert sx == rx + root_panel.width + _POPUP_GAP
        assert sy == ry + menu._get_item_height()

        # hover 回无子菜单的行 → 收起更深层
        runner.move_mouse(*self._row_center(root_panel, 0))
        runner.pump_frame()
        assert len(menu._overlay._panels) == 1

    def test_subpanel_flips_left_near_right_edge(self, headless_runner):
        menu = self._make_menu()
        window = Window(
            title="T",
            width=400,
            height=300,
            children=[Padding(padding=(200, 0, 0, 0), child=menu)],
        )
        runner = headless_runner(window)
        runner.pump_frame()
        menu._open_popup(menu._items[1])
        runner.pump_frame()

        root_panel = menu._overlay.root_panel
        rx, ry = root_panel.get_absolute_position()
        # 右侧空间不足（面板右缘贴近窗口右边），级联面板翻转到左侧
        assert rx + root_panel.width + _POPUP_GAP + 120 > window.width

        runner.move_mouse(*self._row_center(root_panel, 1))
        runner.pump_frame()

        sub = menu._overlay._panels[1]
        sx, sy = sub.get_absolute_position()
        assert sx == rx - sub.width - _POPUP_GAP
        assert sy == ry + menu._get_item_height()
        assert sx >= _WINDOW_MARGIN

    def test_panel_index_at(self, headless_runner):
        menu = self._make_menu()
        _window, _runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel
        ax, ay = panel.get_absolute_position()
        assert panel.index_at(ax + 1, ay + panel.item_height + 1) == 1
        assert panel.index_at(ax + 1, ay - 5) == -1

    def test_panel_click_selects_leaf(self, headless_runner):
        selected = []
        menu = self._make_menu(on_select=selected.append)
        _window, runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel

        runner.click(*self._row_center(panel, 0))

        assert menu.active_key == "p-web"
        assert selected == ["p-web"]
        assert menu.popup_open is False
        assert menu._overlay._panels == []

    def test_subpanel_click_selects_leaf(self, headless_runner):
        selected = []
        menu = self._make_menu(on_select=selected.append)
        _window, runner = self._open(headless_runner, menu)
        root_panel = menu._overlay.root_panel

        runner.move_mouse(*self._row_center(root_panel, 1))
        runner.pump_frame()
        sub = menu._overlay._panels[1]
        runner.click(*self._row_center(sub, 0))

        assert menu.active_key == "p-ios"
        assert selected == ["p-ios"]
        assert menu.popup_open is False

    def test_outside_click_closes_and_passes_to_underlying(self, headless_runner):
        clicks = []
        button = Button(text="B", on_click=lambda: clicks.append(1))
        menu = self._make_menu()
        window = Window(
            title="T",
            width=400,
            height=300,
            children=[Row(children=[menu, SizedBox(width=100), button])],
        )
        runner = headless_runner(window)
        runner.pump_frame()
        menu._open_popup(menu._items[1])
        runner.pump_frame()
        assert menu.popup_open is True

        bx, by = button.get_absolute_position()
        runner.click(int(bx + button.width / 2), int(by + button.height / 2))

        # 默认放行（Flutter consumeOutsideTap=false）：同一击关闭面板并触发下层按钮
        assert menu.popup_open is False
        assert clicks == [1]

    def test_bar_leaf_click_while_popup_open(self, headless_runner):
        selected = []
        menu = self._make_menu(on_select=selected.append)
        _window, runner = self._open(headless_runner, menu)
        _item, bx, bw = menu._get_bar_layout()[0]

        runner.click(int(bx + bw / 2), int(menu.height / 2))

        assert menu.active_key == "home"
        assert selected == ["home"]
        assert menu.popup_open is False

    def test_hover_bar_parent_opens_popup(self, headless_runner):
        menu = self._make_menu()
        window, runner = self._mount(headless_runner, menu)
        _item, bx, bw = menu._get_bar_layout()[1]

        runner.move_mouse(int(bx + bw / 2), int(menu.height / 2))
        runner.pump_frame()

        assert menu.popup_open is True
        assert menu._overlay.root_panel.parent_item.key == "products"

    def test_hover_bar_leaf_closes_popup(self, headless_runner):
        menu = self._make_menu()
        _window, runner = self._open(headless_runner, menu)
        _item, bx, bw = menu._get_bar_layout()[0]

        runner.move_mouse(int(bx + bw / 2), int(menu.height / 2))

        assert menu.popup_open is False

    def test_hover_other_parent_switches_panel(self, headless_runner):
        events = []
        items = [
            MenuItem(key="home", label="首页"),
            MenuItem(key="products", label="产品", children=[MenuItem(key="p-web", label="Web")]),
            MenuItem(key="services", label="服务", children=[MenuItem(key="s-api", label="API")]),
        ]
        menu = Menu(
            items=items,
            mode=MenuMode.HORIZONTAL,
            on_open_change=lambda k, v: events.append((k, v)),
        )
        _window, runner = self._open(headless_runner, menu)
        assert events == [("products", True)]

        _item, bx, bw = menu._get_bar_layout()[2]
        runner.move_mouse(int(bx + bw / 2), int(menu.height / 2))
        runner.pump_frame()

        assert menu._overlay.root_panel.parent_item.key == "services"
        assert events == [
            ("products", True),
            ("products", False),
            ("services", True),
        ]

    def test_wheel_closes_popup_from_content(self, headless_runner):
        """弹出期间滚轮在任意组件上（含下层内容）都收起面板。"""
        button = Button(text="B")
        menu = self._make_menu()
        window = Window(
            title="T",
            width=400,
            height=300,
            children=[Row(children=[menu, SizedBox(width=100), button])],
        )
        runner = headless_runner(window)
        runner.pump_frame()
        menu._open_popup(menu._items[1])
        runner.pump_frame()

        bx, by = button.get_absolute_position()
        runner.move_mouse(int(bx + button.width / 2), int(by + button.height / 2))
        runner.dispatch_mouse(
            EventType.MOUSE_WHEEL,
            int(bx + button.width / 2),
            int(by + button.height / 2),
            wheel_delta=-120,
        )

        assert menu.popup_open is False

    def test_mouse_leave_window_closes_popup(self, headless_runner):
        menu = self._make_menu()
        window, runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel
        runner.move_mouse(*self._row_center(panel, 0))

        window.handle_mouse_leave()

        assert menu.popup_open is False

    def test_auto_close_timer_fires_after_leaving_panels(self, headless_runner, monkeypatch):
        menu = self._make_menu()
        window, runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel
        runner.move_mouse(*self._row_center(panel, 0))

        scheduled = {}

        def fake_set_timer(callback, interval_ms, priority=None):
            scheduled["callback"] = callback
            scheduled["interval"] = interval_ms
            return 999

        monkeypatch.setattr(window.timer_manager, "set_timer", fake_set_timer)
        # 移到面板与菜单栏之外的空白区域 → 调度延迟关闭
        runner.move_mouse(350, 250)

        assert menu.popup_open is True
        assert scheduled["interval"] == _AUTO_CLOSE_DELAY_MS
        assert menu._overlay._auto_close_timer_id == 999

        scheduled["callback"]()
        assert menu.popup_open is False
        assert menu._overlay._panels == []

    def test_auto_close_cancelled_when_reentering_panel(self, headless_runner, monkeypatch):
        menu = self._make_menu()
        window, runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel
        runner.move_mouse(*self._row_center(panel, 0))

        monkeypatch.setattr(
            window.timer_manager,
            "set_timer",
            lambda callback, interval_ms, priority=None: 999,
        )
        runner.move_mouse(350, 250)
        assert menu._overlay._auto_close_timer_id == 999

        runner.move_mouse(*self._row_center(panel, 0))

        assert menu._overlay._auto_close_timer_id is None
        assert menu.popup_open is True

    def test_panel_hover_ignores_bubbled_move_from_panel(self, headless_runner):
        """面板 MOUSE_MOVE 冒泡回 Menu 不应被当作菜单栏悬停（同 x 落在其他顶级项）。"""
        menu = self._make_menu()
        _window, runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel
        px, py = panel.get_absolute_position()
        # 面板右缘的窗口 x 落在菜单栏"关于"区间内：面板内移动不应关闭/切换根面板
        runner.move_mouse(int(px + panel.width - 2), int(py + 0.5 * panel.item_height))
        runner.pump_frame()

        assert menu.popup_open is True
        assert menu._overlay.root_panel.parent_item.key == "products"
        assert menu._overlay._auto_close_timer_id is None

    def test_subpanel_hover_keeps_popup_open_across_gap(self, headless_runner, monkeypatch):
        """穿过父/子面板间隙进入级联面板后，自动关闭计时器应被取消。"""
        menu = self._make_menu()
        window, runner = self._open(headless_runner, menu)
        monkeypatch.setattr(
            window.timer_manager,
            "set_timer",
            lambda callback, interval_ms, priority=None: 999,
        )
        monkeypatch.setattr(window.timer_manager, "kill_timer", lambda timer_id: None)

        root_panel = menu._overlay.root_panel
        runner.move_mouse(*self._row_center(root_panel, 1))
        runner.pump_frame()
        sub = menu._overlay._panels[1]

        rx, ry = root_panel.get_absolute_position()
        runner.move_mouse(int(rx + root_panel.width + 1), int(ry + 1.5 * root_panel.item_height))
        runner.pump_frame()
        assert menu._overlay._auto_close_timer_id == 999

        runner.move_mouse(*self._row_center(sub, 0))
        runner.pump_frame()

        assert menu._overlay._auto_close_timer_id is None
        assert menu.popup_open is True
        assert len(menu._overlay._panels) == 2

    def test_panel_scroll_follows_anchor(self, headless_runner):
        menu = self._make_menu()
        list_view = ListView(children=[SizedBox(height=100), menu, SizedBox(height=800)])
        window = Window(title="T", width=400, height=400, children=[list_view])
        runner = headless_runner(window)
        runner.pump_frame()
        menu._open_popup(menu._items[1])
        runner.pump_frame()
        panel = menu._overlay.root_panel
        _px, before_y = panel.get_absolute_position()

        list_view.scroll_offset = 50
        list_view.request_layout()
        runner.pump_frame()

        _mx, my = menu.get_absolute_position()
        _px, after_y = panel.get_absolute_position()
        assert my == 100 - 50
        assert after_y == before_y - 50
        assert after_y == my + menu.height + _POPUP_GAP

    def test_unmount_disposes_panels(self, headless_runner):
        menu = self._make_menu()
        window, runner = self._open(headless_runner, menu)
        controller = menu._overlay
        assert len(controller._panels) == 1

        window.remove_child(menu)

        assert controller._panels == []
        assert window.overlay_host._entries == []

    # ==================== 键盘导航 ====================

    def test_keyboard_moves_and_skips_disabled(self, headless_runner):
        menu = self._make_menu()
        _window, runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel

        runner.press_key(40)  # ArrowDown -> p-web
        assert panel.hovered_index == 0
        runner.press_key(40)  # p-mobile
        assert panel.hovered_index == 1
        runner.press_key(40)  # 跳过 disabled，落到 p-divided（带分割线的普通项）
        assert panel.hovered_index == 3
        runner.press_key(40)  # 回绕到 p-web
        assert panel.hovered_index == 0
        runner.press_key(38)  # ArrowUp -> 回绕到 p-divided
        assert panel.hovered_index == 3

    def test_keyboard_submenu_and_select(self, headless_runner):
        selected = []
        menu = self._make_menu(on_select=selected.append)
        _window, runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel

        runner.press_key(40)
        runner.press_key(40)
        assert panel.hovered_index == 1
        runner.press_key(39)  # ArrowRight -> 展开 p-mobile 子菜单
        sub = menu._overlay.deepest_panel
        assert sub is not panel
        assert sub.hovered_index == 0
        assert len(menu._overlay.panels) == 2

        runner.press_key(13)  # Enter -> 选中子项 p-ios
        assert selected == ["p-ios"]
        assert menu.popup_open is False
        assert menu._overlay.panels == ()

    def test_keyboard_escape_and_close_deepest(self, headless_runner):
        menu = self._make_menu()
        _window, runner = self._open(headless_runner, menu)
        panel = menu._overlay.root_panel

        runner.press_key(40)
        runner.press_key(40)
        runner.press_key(13)  # Enter -> 展开父项子菜单
        assert len(menu._overlay.panels) == 2

        runner.press_key(37)  # ArrowLeft -> 收起子菜单，保留根面板
        assert len(menu._overlay.panels) == 1
        assert menu._overlay.deepest_panel is panel

        runner.press_key(27)  # Escape -> 关闭全部
        assert menu.popup_open is False
        assert menu._overlay.panels == ()
