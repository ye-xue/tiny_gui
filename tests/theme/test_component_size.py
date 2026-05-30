"""测试 ComponentSize 枚举"""

from tiny_gui.ui.enums import ComponentSize
from tiny_gui.ui import Button


def test_component_size_enum_values():
    """测试 ComponentSize 枚举值"""
    assert ComponentSize.SMALL is not None
    assert ComponentSize.DEFAULT is not None
    assert ComponentSize.LARGE is not None


def test_button_with_size():
    """测试使用 Enum 创建按钮"""
    buttons = [
        Button(text="小按钮", size=ComponentSize.SMALL),
        Button(text="默认按钮", size=ComponentSize.DEFAULT),
        Button(text="大按钮", size=ComponentSize.LARGE),
    ]

    for btn in buttons:
        assert btn.size is not None
        assert btn.effective_height is not None
        assert btn.effective_font_size is not None


def test_size_internal_storage():
    """测试内部存储"""
    btn = Button(text="测试", size=ComponentSize.LARGE)
    assert btn.size == ComponentSize.LARGE


def test_size_comparison():
    """测试使用 Enum 进行比较"""
    sizes_check = [
        (ComponentSize.SMALL, Button(text="按钮1", size=ComponentSize.SMALL)),
        (ComponentSize.DEFAULT, Button(text="按钮2", size=ComponentSize.DEFAULT)),
        (ComponentSize.LARGE, Button(text="按钮3", size=ComponentSize.LARGE)),
    ]

    for expected_size, btn in sizes_check:
        assert btn.size == expected_size
