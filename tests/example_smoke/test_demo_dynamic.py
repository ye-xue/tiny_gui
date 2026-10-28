"""E10b：demo_dynamic 的组件类切换 / 隐藏 / 子树重建。"""

import pytest

from examples.control_flow import demo_dynamic
from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Button, Dynamic, Text


def _find_button(root, text):
    stack = [root]
    while stack:
        node = stack.pop()
        if isinstance(node, Button) and node.text == text:
            return node
        stack.extend(getattr(node, "_children", []))
    return None


def _find_texts(root):
    stack = [root]
    texts = []
    while stack:
        node = stack.pop()
        if isinstance(node, Text) and isinstance(node.text, str):
            texts.append(node.text)
        stack.extend(getattr(node, "_children", []))
    return texts


@pytest.fixture
def demo_window():
    window = demo_dynamic.create_demo_window()
    runner = HeadlessRunner(window)
    runner.setup()
    runner.pump_frame()
    dynamic = _find_dynamic(window)
    assert dynamic is not None

    def click(text):
        button = _find_button(window, text)
        assert button is not None, f"button {text!r} not found"
        button.on_click()
        runner.pump_frame()

    yield window, dynamic, click

    window.overlay_host.clear()
    window.unmount()
    runner.teardown()


def _find_dynamic(root):
    stack = [root]
    while stack:
        node = stack.pop()
        if isinstance(node, Dynamic):
            return node
        stack.extend(getattr(node, "_children", []))
    return None


def test_switching_component_class_rebuilds_subtree(demo_window):
    _, dynamic, click = demo_window

    assert [type(child).__name__ for child in dynamic._children] == ["CardView"]
    first = dynamic._children[0]

    click("通知视图")
    assert [type(child).__name__ for child in dynamic._children] == ["NoticeView"]
    assert dynamic._children[0] is not first

    click("隐藏（component=None）")
    assert dynamic._children == []
    assert dynamic.visible is False

    click("卡片视图")
    assert dynamic.visible is True
    assert [type(child).__name__ for child in dynamic._children] == ["CardView"]


def test_switching_away_resets_child_state(demo_window):
    window, _, click = demo_window

    click("计数视图")
    click("+1")
    click("+1")
    assert "内部计数：2" in _find_texts(window)

    click("卡片视图")
    click("计数视图")
    assert "内部计数：0" in _find_texts(window)
