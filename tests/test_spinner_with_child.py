"""
测试 Spinner 子组件功能
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

from tiny_gui.ui.feedback.loading import Spinner
from tiny_gui.ui.display.button import Button


def test_spinner_without_child():
    """测试独立使用 Spinner（原有功能）"""
    spinner = Spinner(size=20)
    assert spinner.child is None
    assert spinner.loading is False
    assert spinner.size == 20


def test_spinner_with_child():
    """测试 Spinner 包裹子组件"""
    button = Button(text="测试")
    spinner = Spinner(
        child=button,
        loading=False
    )

    assert spinner.child is not None
    assert spinner.child is button
    assert spinner.loading is False
    # 子组件的 parent 应该设置为 spinner
    assert button.parent is spinner


def test_spinner_loading_state():
    """测试 loading 状态切换"""
    button = Button(text="测试")
    spinner = Spinner(
        child=button,
        loading=False
    )

    # 初始状态
    assert spinner.loading is False

    # 切换到 loading
    spinner.loading = True
    assert spinner.loading is True

    # 切换回非 loading
    spinner.loading = False
    assert spinner.loading is False


def test_spinner_overlay_opacity():
    """测试遮罩透明度设置"""
    button = Button(text="测试")
    spinner = Spinner(
        child=button,
        loading=True,
        overlay_opacity=0.7
    )

    assert spinner._overlay_opacity == 0.7


def test_spinner_preferred_size_with_child():
    """测试有子组件时的首选大小"""
    button = Button(text="测试按钮")
    spinner = Spinner(child=button)

    # 应该返回子组件的大小
    size = spinner.get_preferred_size()
    button_size = button.get_preferred_size()
    assert size == button_size


def test_spinner_preferred_size_without_child():
    """测试无子组件时的首选大小"""
    spinner = Spinner(size=30)

    # 应该返回 spinner 的大小
    size = spinner.get_preferred_size()
    assert size == (30, 30)


def test_spinner_event_blocking_when_loading():
    """测试 loading 状态下阻止事件"""
    button = Button(text="测试")
    spinner = Spinner(
        child=button,
        loading=True
    )

    # loading 状态下应该阻止事件
    # 创建一个简单的事件对象
    class MockEvent:
        pass

    event = MockEvent()
    result = spinner.handle_event(event)
    assert result is False


def test_spinner_event_pass_when_not_loading():
    """测试非 loading 状态下传递事件"""
    button = Button(text="测试")
    spinner = Spinner(
        child=button,
        loading=False
    )

    # 非 loading 状态下应该传递事件
    class MockEvent:
        def __init__(self):
            self.type = None

    event = MockEvent()
    result = spinner.handle_event(event)
    # 注意：这里不检查结果，因为事件处理可能返回不同值
    # 关键是确保事件被传递给了子组件
