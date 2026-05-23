"""测试响应式组件的生命周期管理和清理机制"""

from tiny_gui import create_signal
from tiny_gui.ui import Window, Column, Text, Button


def test_reactive_cleanup():
    """测试响应式组件的清理机制"""
    count, set_count = create_signal(0)
    text_comp = Text(text=count)

    assert text_comp.text == 0

    set_count(1)
    assert text_comp.text == 1

    if hasattr(text_comp, 'unmount'):
        text_comp.unmount()
        if hasattr(text_comp, '_reactive_subscriptions'):
            assert len(text_comp._reactive_subscriptions) == 0, "清理后订阅应为0"

    set_count(2)
    assert text_comp.text == 1, "unmount 后不应再更新"


def test_window_with_reactive_components():
    """测试 Window 中使用响应式组件"""
    count, set_count = create_signal(0)

    window = Window(
        title="响应式测试",
        width=400,
        height=300,
        children=[
            Column(
                padding=20,
                children=[
                    Text(text=count),
                    Button(
                        text="+1",
                        on_click=lambda: set_count(count() + 1)
                    )
                ]
            )
        ]
    )

    assert window.title == "响应式测试"
    assert len(window.children) > 0

    column = window.children[0]
    assert len(column.children) == 2

    text_comp = column.children[0]
    if hasattr(text_comp, '_reactive_subscriptions'):
        assert len(text_comp._reactive_subscriptions) > 0, "应有响应式订阅"
