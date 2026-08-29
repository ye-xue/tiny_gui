"""测试响应式组件的生命周期管理和清理机制"""

from tiny_gui import create_signal
from tiny_gui.ui import Button, Column, Text, Window


def test_reactive_cleanup():
    """测试响应式组件的清理机制"""
    count, set_count = create_signal(0)
    text_comp = Text(text=count)

    assert text_comp.text == 0

    set_count(1)
    assert text_comp.text == 1

    if hasattr(text_comp, "unmount"):
        text_comp.unmount()
        if hasattr(text_comp, "_reactive_bindings"):
            assert len(text_comp._reactive_bindings) == 0, "清理后订阅应为0"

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
            Column(padding=20, children=[Text(text=count), Button(text="+1", on_click=lambda: set_count(count() + 1))])
        ],
    )

    assert window.title == "响应式测试"
    assert len(window.children) > 0

    column = window.children[0]
    assert len(column.children) == 2

    text_comp = column.children[0]
    if hasattr(text_comp, "_reactive_subscriptions"):
        assert len(text_comp._reactive_subscriptions) > 0, "应有响应式订阅"


def test_remount_does_not_restore_bindings():
    """【行为锁定】unmount 清空绑定后，重新 mount 不重建响应式绑定

    unmount 对响应式绑定是终止操作（见 Component.unmount docstring）。
    "隐藏后重新显示"应使用 Show / ForEach / Match 的 builder 模式
    重建新实例，而非对同一实例反复 mount/unmount。
    """
    count, set_count = create_signal(0)
    comp = Text(text=count)
    comp.mount()
    assert comp.text == 0

    comp.unmount()
    comp.mount()

    set_count(1)
    assert comp.text == 0, "unmount 清空的绑定不会在 remount 时重建（终止语义）"

    # 但重新赋值属性会建立全新绑定（包装 setter 仍然生效）
    comp.text = count
    set_count(2)
    assert comp.text == 2, "remount 后重新赋值可建立新绑定"
