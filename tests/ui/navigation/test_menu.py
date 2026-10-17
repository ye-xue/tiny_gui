from tiny_gui.ui import BoxConstraints, Menu
from tiny_gui.ui.display.icon import Icon
from tiny_gui.ui.enums import MenuMode
from tiny_gui.ui.navigation.menu import MenuItem


class _FakeMouse:
    """带鼠标坐标的最小事件桩（window 坐标）"""

    def __init__(self, x, y):
        self.x = x
        self.y = y


class _FakeEvent:
    """带 mouse 数据的鼠标事件桩"""

    def __init__(self, x=0.0, y=0.0, local_x=None):
        self.mouse = _FakeMouse(x, y)
        self.local_x = local_x if local_x is not None else x
        self.local_y = y
        self.stopped = False

    def stop_propagation(self):
        self.stopped = True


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

    def test_open_popup(self):
        m = self._make_menu()
        parent = m._items[1]
        m._open_popup(parent)
        assert m.popup_open is True
        assert m._overlay is not None
        panels = m._overlay._panels
        assert len(panels) == 1
        assert panels[0].parent_item is parent
        assert [it.key for it in panels[0].items] == ["p-web", "p-mobile", "p-disabled", "p-divided"]
        # 面板尺寸：宽度不小于最小值，高度 = 项数 * 行高
        assert panels[0].width >= 120
        assert panels[0].height == 4 * panels[0].item_height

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

    def test_subpanel_cascade(self):
        m = self._make_menu()
        m._open_popup(m._items[1])
        overlay = m._overlay
        root_panel = overlay._panels[0]
        # hover 带子菜单的"移动端" → 级联出第二层面板
        changed = overlay._sync_subpanels(root_panel, root_panel.items[1])
        assert changed is True
        assert len(overlay._panels) == 2
        assert overlay._panels[1].parent_item.key == "p-mobile"
        # hover 无子菜单项 → 收起深层面板
        changed = overlay._sync_subpanels(root_panel, root_panel.items[0])
        assert changed is True
        assert len(overlay._panels) == 1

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

    def test_panel_index_at(self):
        m = self._make_menu()
        m._open_popup(m._items[1])
        panel = m._overlay._panels[0]
        assert panel.index_at(panel.x + 1, panel.y + panel.item_height + 1) == 1
        assert panel.index_at(panel.x + 1, panel.y - 5) == -1

    def test_overlay_hit_after_size_set(self):
        """浮层必须设置窗口尺寸后才能命中（否则 contains_point 恒 False，点击穿透）"""
        m = self._make_menu()
        m._open_popup(m._items[1])
        ov = m._overlay
        # 无 root（未挂载）时 _open_popup 无法设置尺寸，模拟挂载后效果
        ov.width, ov.height = 800, 600
        assert ov.find_component_at(300, 200) is ov
        assert ov.find_component_at(-1, 200) is None
        assert ov.hit_test(300, 200) is True

    def test_hover_bar_parent_opens_popup(self):
        """a) 悬停含子菜单的顶级项直接展开浮层"""
        m = self._make_menu()
        layout = m._get_bar_layout()
        ev = _FakeEvent(local_x=layout[1][1] + 5)
        m._handle_mouse_move(ev)
        assert m.popup_open is True
        assert m._overlay._panels[0].parent_item.key == "products"

    def test_hover_bar_leaf_closes_popup(self):
        """c) 弹出期间悬停菜单栏叶子顶级项 → 浮层立即关闭"""
        m = self._make_menu()
        m.layout(BoxConstraints(0, 800, 0, 600))
        m._open_popup(m._items[1])
        layout = m._get_bar_layout()
        # "首页"为叶子项，窗口坐标 (x, y=5) 落在菜单栏内（未挂载时绝对位置为原点）
        ev = _FakeEvent(x=layout[0][1] + 5, y=5)
        m._overlay._handle_mouse_move(ev)
        assert m.popup_open is False

    def test_move_outside_schedules_auto_close(self):
        """c) 移出所有面板与菜单栏区域 → 调度延迟关闭（无 root 时仅记录，不报错）"""
        m = self._make_menu()
        m._open_popup(m._items[1])
        ev = _FakeEvent(x=500, y=400)
        m._overlay._handle_mouse_move(ev)
        # 无 root（未挂载）时不创建定时器，浮层保持打开（由调用方决定关闭时机）
        assert m._overlay._auto_close_timer_id is None
        assert m.popup_open is True

    def test_mouse_leave_closes_popup(self):
        """c) 鼠标离开窗口客户区 → 浮层立即关闭"""
        m = self._make_menu()
        m._open_popup(m._items[1])
        m._overlay._handle_mouse_leave(object())
        assert m.popup_open is False

    def test_wheel_closes_popup(self):
        """滚动界面时浮层收起"""
        m = self._make_menu()
        m._open_popup(m._items[1])
        ev = _FakeEvent()
        m._overlay._handle_mouse_wheel(ev)
        assert m.popup_open is False
        assert ev.stopped is True

    def test_click_panel_leaf_selects(self):
        """d) 点击浮层中的子菜单项激活对应菜单项"""
        selected = []
        m = self._make_menu(on_select=selected.append)
        m._open_popup(m._items[1])
        panel = m._overlay._panels[0]
        # 点击第一项"Web 应用"的中心
        ev = _FakeEvent(x=panel.x + 10, y=panel.y + panel.item_height / 2)
        m._overlay._handle_mouse_down(ev)
        assert m.active_key == "p-web"
        assert selected == ["p-web"]
        assert m.popup_open is False
