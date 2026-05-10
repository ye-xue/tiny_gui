from tiny_gui.ui import Component, BoxConstraints, Drawer
from tiny_gui.ui.enums import DrawerDirection


class TestDrawer:

    def test_default(self):
        d = Drawer()
        assert d.visible is False
        assert d.direction == DrawerDirection.RIGHT

    def test_direction(self):
        d = Drawer(direction="left")
        assert d.direction == DrawerDirection.LEFT

    def test_with_title(self):
        d = Drawer(title="抽屉")
        assert d.title == "抽屉"

    def test_show(self):
        d = Drawer(title="测试")
        d.show()
        assert d.visible is True

    def test_close(self):
        d = Drawer(title="测试")
        d.show()
        d.close()
        assert d.visible is False

    def test_layout(self):
        d = Drawer(title="测试")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w >= 0
        assert h >= 0
