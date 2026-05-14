"""
测试 Spinner 子组件功能
"""


from tiny_gui.ui.feedback.loading import Spinner
from tiny_gui.ui.display.button import Button
from tiny_gui.platform.events import EventType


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
    assert button.parent is spinner


def test_spinner_loading_state():
    """测试 loading 状态切换"""
    button = Button(text="测试")
    spinner = Spinner(
        child=button,
        loading=False
    )

    assert spinner.loading is False

    spinner.loading = True
    assert spinner.loading is True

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

    size = spinner.get_preferred_size()
    button_size = button.get_preferred_size()
    assert size == button_size


def test_spinner_preferred_size_without_child():
    """测试无子组件时的首选大小"""
    spinner = Spinner(size=30)

    size = spinner.get_preferred_size()
    assert size == (30, 30)


def test_spinner_hit_test_blocks_when_loading():
    """测试 loading 状态下 find_component_at 返回自身，阻止事件到达子组件"""
    button = Button(text="测试")
    button.set_bounds_internal(0, 0, 100, 30)
    spinner = Spinner(child=button, loading=True)
    spinner.set_bounds_internal(0, 0, 100, 30)

    result = spinner.find_component_at(50, 15)
    assert result is spinner


def test_spinner_hit_test_passes_when_not_loading():
    """测试非 loading 状态下 find_component_at 正常传递到子组件"""
    button = Button(text="测试")
    button.set_bounds_internal(0, 0, 100, 30)
    spinner = Spinner(child=button, loading=False)
    spinner.set_bounds_internal(0, 0, 100, 30)

    result = spinner.find_component_at(50, 15)
    assert result is button
