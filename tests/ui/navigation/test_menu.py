from tiny_gui.ui import Component, BoxConstraints, Menu
from tiny_gui.ui.navigation.menu import MenuItem
from tiny_gui.ui.enums import MenuMode
from tiny_gui.ui.display.icon import Icon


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
        m = Menu(mode="horizontal")
        assert m.mode == MenuMode.HORIZONTAL

    def test_mode_inline(self):
        m = Menu(mode=MenuMode.INLINE)
        assert m.mode == MenuMode.INLINE

    def test_active_key(self):
        m = Menu(active_key="1")
        assert m.active_key == "1"

    def test_collapsed(self):
        m = Menu(collapsed=True)
        assert m.collapsed is True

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
        m._active_key = "home"
        m._on_select(m._active_key)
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
