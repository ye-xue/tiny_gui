"""
测试 Spin 子组件功能
"""

from tiny_gui.ui.display.button import Button
from tiny_gui.ui.feedback.loading import Spin


def test_spinner_without_child():
    """测试独立使用 Spin（原有功能）"""
    spinner = Spin()
    assert spinner.child is None
    assert spinner.spinning is True


def test_spinner_with_child():
    """测试 Spin 包裹子组件"""
    button = Button(text="测试")
    spinner = Spin(child=button, spinning=False)

    assert spinner.child is not None
    assert spinner.child is button
    assert spinner.spinning is False
    assert button.parent is spinner


def test_spinner_loading_state():
    """测试 loading 状态切换"""
    button = Button(text="测试")
    spinner = Spin(child=button, spinning=False)

    assert spinner.spinning is False

    spinner.spinning = True
    assert spinner.spinning is True

    spinner.spinning = False
    assert spinner.spinning is False


def test_spinner_overlay_opacity():
    """测试遮罩透明度设置"""
    button = Button(text="测试")
    spinner = Spin(child=button, spinning=True, overlay_opacity=0.7)

    assert spinner._overlay_opacity == 0.7


def test_spinner_preferred_size_with_child():
    """测试有子组件时的首选大小"""
    button = Button(text="测试按钮")
    spinner = Spin(child=button)

    size = spinner.get_preferred_size()
    button_size = button.get_preferred_size()
    assert size == button_size


def test_spinner_preferred_size_without_child():
    """测试无子组件时的首选大小"""
    spinner = Spin()

    size = spinner.get_preferred_size()
    expected = spinner.effective_size
    assert size == (expected, expected)


def test_spinner_hit_test_blocks_when_loading():
    """测试 loading 状态下 find_component_at 返回自身，阻止事件到达子组件"""
    button = Button(text="测试")
    button.set_bounds_internal(0, 0, 100, 30)
    spinner = Spin(child=button, spinning=True)
    spinner.set_bounds_internal(0, 0, 100, 30)

    result = spinner.find_component_at(50, 15)
    assert result is spinner


def test_spinner_hit_test_passes_when_not_loading():
    """测试非 loading 状态下 find_component_at 正常传递到子组件"""
    button = Button(text="测试")
    button.set_bounds_internal(0, 0, 100, 30)
    spinner = Spin(child=button, spinning=False)
    spinner.set_bounds_internal(0, 0, 100, 30)

    result = spinner.find_component_at(50, 15)
    assert result is button
