"""测试 Window 类"""

from tiny_gui.ui import Window, Component, Column, Text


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
    win = Window(title="Test", width=400, height=300, start_minimized=True)
    assert win._start_minimized is True
