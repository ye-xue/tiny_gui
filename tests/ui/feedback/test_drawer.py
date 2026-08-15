from unittest.mock import MagicMock

from tiny_gui.ui import BoxConstraints, Drawer
from tiny_gui.ui.enums import DrawerDirection


class _MockRoot:
    _is_window = True

    def __init__(self):
        self.animation_manager = MagicMock()
        self.timer_manager = MagicMock()
        self.focus_manager = MagicMock()
        self.wm = MagicMock()
        self.hwnd = 12345

    def __bool__(self):
        return True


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

    def test_show_starts_slide_in_animation(self):
        root = _MockRoot()
        d = Drawer(title="测试", direction="right")
        d.parent = root
        d.show()
        assert d._anim_ctrl.is_running is True
        assert root.animation_manager.register.called
        assert d.visible is True

    def test_hide_without_window_snaps(self):
        d = Drawer(title="测试")
        d.show()
        d.hide()
        assert d.visible is False
