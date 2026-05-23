"""测试响应式标识功能

验证 Signal 和 Computed getter 是否有正确的标识
"""

from tiny_gui import create_signal, create_computed, is_reactive, get_reactive_type


def test_signal_identifier():
    """测试 Signal getter 的标识"""
    count, set_count = create_signal(0)

    assert is_reactive(count), "Signal getter 应该被识别为响应式"
    assert get_reactive_type(count) == 'signal', "类型应该是 'signal'"


def test_computed_identifier():
    """测试 Computed getter 的标识"""
    count, set_count = create_signal(5)
    double = create_computed(lambda: count() * 2)

    assert is_reactive(double), "Computed getter 应该被识别为响应式"
    assert get_reactive_type(double) == 'computed', "类型应该是 'computed'"


def test_non_reactive_values():
    """测试非响应式值的判断"""
    test_values = [
        ("字符串", "hello"),
        ("整数", 123),
        ("浮点数", 3.14),
        ("列表", [1, 2, 3]),
        ("字典", {"key": "value"}),
        ("普通函数", lambda: 1),
        ("None", None),
    ]

    for name, value in test_values:
        assert not is_reactive(value), f"{name} 不应该被识别为响应式"
        assert get_reactive_type(value) is None, f"{name} 的类型应该是 None"


def test_component_with_reactive_props():
    """测试组件中使用响应式标识"""
    from tiny_gui.ui.display.text import Text

    count, set_count = create_signal(42)
    message = create_computed(lambda: f"Count is {count()}")

    assert is_reactive(count)
    assert get_reactive_type(count) == 'signal'
    assert is_reactive(message)
    assert get_reactive_type(message) == 'computed'

    static_text = "Hello"
    assert not is_reactive(static_text)
