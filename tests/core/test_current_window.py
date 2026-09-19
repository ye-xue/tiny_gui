"""P2-3: 单窗口定位（方案 A）测试

- `set_current_window` / `get_current_window` 为进程级 O(1) 全局引用
- `Window` 构造时注册自身为当前窗口；`get_root_window()` 优先返回该引用
- 测试间清理依赖 conftest autouse fixture（已明确标注）
"""

from tiny_gui.core import get_current_window, set_current_window
from tiny_gui.ui import Component, Text, Window


def test_default_current_window_is_none():
    assert get_current_window() is None


def test_set_and_get_current_window_round_trip():
    win = Window(title="T", width=100, height=100)
    assert get_current_window() is win

    set_current_window(None)
    assert get_current_window() is None


def test_component_get_root_window_prefers_current_window():
    win = Window(title="T", width=100, height=100)
    inner = Text(text="hi")

    # 未挂载到任何树：仍可通过进程级当前窗口 O(1) 找到根窗口
    assert inner.get_root_window() is win


def test_get_root_window_falls_back_to_parent_chain():
    """未注册全局窗口时，回退父链遍历（测试/嵌入式场景）"""
    set_current_window(None)
    root = Component()
    root._is_window = True  # type: ignore[misc]
    child = Text(text="hi")
    root.add_child(child)

    assert child.get_root_window() is root
