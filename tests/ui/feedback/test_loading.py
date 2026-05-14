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


def test_spinner_capture_callbacks_registered():
    """测试 Spinner 注册了捕获阶段回调"""
    button = Button(text="测试")
    spinner = Spinner(child=button, loading=True)

    assert EventType.MOUSE_DOWN in spinner._capture_callbacks
    assert EventType.MOUSE_UP in spinner._capture_callbacks
    assert EventType.MOUSE_CLICK in spinner._capture_callbacks
    assert EventType.MOUSE_ENTER in spinner._capture_callbacks
    assert EventType.MOUSE_LEAVE in spinner._capture_callbacks
    assert EventType.CONTEXT_MENU in spinner._capture_callbacks


def test_spinner_capture_stops_propagation_when_loading():
    """测试 loading 状态下捕获阶段阻止事件传播"""

    class MockEvent:
        def __init__(self):
            self.type = EventType.MOUSE_DOWN
            self._stopped = False

        def stop_propagation(self):
            self._stopped = True

        @property
        def is_stopped(self):
            return self._stopped

    button = Button(text="测试")
    spinner = Spinner(child=button, loading=True)

    event = MockEvent()
    spinner._capture_callbacks[EventType.MOUSE_DOWN](event)
    assert event.is_stopped is True


def test_spinner_capture_allows_propagation_when_not_loading():
    """测试非 loading 状态下捕获阶段不阻止事件传播"""

    class MockEvent:
        def __init__(self):
            self.type = EventType.MOUSE_DOWN
            self._stopped = False

        def stop_propagation(self):
            self._stopped = True

        @property
        def is_stopped(self):
            return self._stopped

    button = Button(text="测试")
    spinner = Spinner(child=button, loading=False)

    event = MockEvent()
    spinner._capture_callbacks[EventType.MOUSE_DOWN](event)
    assert event.is_stopped is False
