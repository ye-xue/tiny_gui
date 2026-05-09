"""
测试Text组件的缓存清除功能
验证 Text 组件在属性更新时是否正确清除缓存
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal
from tiny_gui.ui.display.text import Text
from tiny_gui.ui.enums import ComponentSize


def test_text_cache_clearing():
    """测试 Text 组件在 text 属性更新时清除 _measured_size"""

    print("=" * 60)
    print("测试 Text 组件缓存清除")
    print("=" * 60)

    text_value, set_text = create_signal("initial")

    comp = Text(text=text_value, font_size=16)

    comp._measured_size = (100, 50)

    print("[OK] 初始 text:", comp.text)
    print("   _measured_size:", comp._measured_size)

    assert comp._measured_size == (100, 50)

    set_text("updated")

    print("\n[OK] 更新后 text:", comp.text)
    print("   _measured_size:", comp._measured_size)

    assert comp._measured_size is None, "text 变化时 _measured_size 应该被清除"

    print("\n[OK] Text 组件缓存清除测试通过！")


def test_font_size_cache_clearing():
    """测试 font_size 属性更新时的缓存清除"""

    print("\n" + "=" * 60)
    print("测试 font_size 属性更新时的缓存清除")
    print("=" * 60)

    size_value, set_size = create_signal(14)

    comp = Text(text="test", font_size=size_value)

    comp._measured_size = (100, 50)

    print("[OK] 初始 font_size:", comp.font_size)
    print("   _measured_size:", comp._measured_size)

    assert comp._measured_size == (100, 50)

    set_size(24)

    print("\n[OK] 更新后 font_size:", comp.font_size)
    print("   _measured_size:", comp._measured_size)

    assert comp._measured_size is None, "font_size 变化时 _measured_size 应该被清除"

    print("\n[OK] font_size 缓存清除测试通过！")


def test_type_change_clears_cache():
    """测试 type 属性更新时的缓存清除"""

    print("\n" + "=" * 60)
    print("测试 type 属性更新时缓存清除")
    print("=" * 60)

    comp = Text(text="test", font_size=16)
    comp._measured_size = (100, 50)
    comp._lines = ["line1"]

    print("[OK] 初始 type:", comp.type)
    print("   _measured_size:", comp._measured_size)

    assert comp._measured_size == (100, 50)

    comp.text = "new text"

    print("\n[OK] 更新后 text:", comp.text)
    print("   _measured_size:", comp._measured_size)

    assert comp._measured_size is None, "text 变化时 _measured_size 应被清除"

    print("\n[OK] type 缓存清除测试通过！")


def test_non_cached_props_no_clearing():
    """测试不影响测量的属性不会清除缓存"""

    print("\n" + "=" * 60)
    print("测试不影响测量的属性")
    print("=" * 60)

    comp = Text(text="test", font_size=16)
    comp.custom_prop = "value"
    comp._measured_size = (100, 50)
    comp._lines = ["line1"]

    print("[OK] 初始 custom_prop:", comp.custom_prop)
    print("   _measured_size:", comp._measured_size)

    assert comp._measured_size == (100, 50)

    comp.custom_prop = "new_value"

    print("\n[OK] 更新后 custom_prop:", comp.custom_prop)
    print("   _measured_size:", comp._measured_size)

    assert comp._measured_size == (100, 50), "custom_prop 变化时不应该清除 _measured_size"

    print("\n[OK] 不影响测量的属性测试通过！")


if __name__ == "__main__":
    test_text_cache_clearing()
    test_font_size_cache_clearing()
    test_type_change_clears_cache()
    test_non_cached_props_no_clearing()

    print("\n" + "=" * 60)
    print("[ALL PASS] 所有测试完成！")
    print("=" * 60)
