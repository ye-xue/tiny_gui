from tiny_gui.ui import Component, BoxConstraints, Menu
from tiny_gui.ui.navigation.menu import MenuItem
from tiny_gui.ui.enums import MenuMode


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
