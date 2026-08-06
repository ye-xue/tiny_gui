"""测试 Window 类"""

from tiny_gui.ui import Text, Window


def test_window_default_construction():
    """Window 需要正确初始化基础属性"""
    win = Window(title="Test", width=400, height=300)
    assert win.title == "Test"
    assert win.width == 400
    assert win.height == 300


def test_window_with_child():
    """Window 接受 child 参数"""
    child = Text(text="Hello")
    win = Window(title="Test", width=400, height=300, child=child)
    assert win is not None


def test_window_with_children_list():
    """Window 接受 children 列表参数"""
    children = [Text(text="A"), Text(text="B")]
    win = Window(title="Test", width=400, height=300, children=children)
    assert win is not None


def test_window_title():
    win = Window(title="MyApp", width=400, height=300)
    assert win.title == "MyApp"
    win.title = "NewTitle"
    assert win.title == "NewTitle"


def test_window_title_bar():
    win = Window(title="Test", width=400, height=300, title_bar=True)
    # Window stores title_bar as _title_bar; accessible via is_title_bar_visible() on real window
    assert win._title_bar is True
    win = Window(title="Test", width=400, height=300, title_bar=False)
    assert win._title_bar is False


def test_window_start_minimized():
    win = Window(title="Test", width=400, height=300)
    assert win._start_minimized is False


class TestWindowStateForwarding:
    """Window 窗口状态方法必须转发到平台窗口（minimize/maximize/restore/is_*）"""

    @staticmethod
    def _make_window():
        from unittest.mock import MagicMock

        win = Window(title="Test", width=400, height=300)
        win._platform_window = MagicMock()
        return win

    def test_maximize_forwards(self):
        win = self._make_window()
        win.maximize()
        win._platform_window.maximize.assert_called_once()

    def test_minimize_forwards(self):
        win = self._make_window()
        win.minimize()
        win._platform_window.minimize.assert_called_once()

    def test_restore_forwards(self):
        win = self._make_window()
        win.restore()
        win._platform_window.restore.assert_called_once()

    def test_is_maximized_forwards(self):
        win = self._make_window()
        win._platform_window.is_maximized.return_value = True
        assert win.is_maximized() is True
        win._platform_window.is_maximized.assert_called_once()

    def test_no_platform_window_no_crash(self):
        win = Window(title="Test", width=400, height=300)  # _platform_window 为 None
        win.maximize()
        win.minimize()
        win.restore()
        assert win.is_maximized() is False
