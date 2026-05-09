"""测试独立的 bind() 函数和组件响应式绑定"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal, Component
from tiny_gui.core.binding import bind
from tiny_gui.ui.display.text import Text


def test_bind_basic():
    print("=" * 60)
    print("Test 1: bind() basic")
    print("=" * 60)

    count, set_count = create_signal(42)
    comp = Text(text="hello")
    cleanup = bind(comp, text=count)

    assert comp.text == 42, f"expected 42, got {comp.text} (type={type(comp.text)})"
    set_count(99)
    assert comp.text == 99, f"expected 99, got {comp.text}"
    print("PASSED: bind() basic")


def test_unbind():
    print()
    print("=" * 60)
    print("Test 2: unbind()")
    print("=" * 60)

    count, set_count = create_signal(42)
    comp = Text(text="hello")
    cleanup = bind(comp, text=count)

    assert comp.text == 42
    cleanup()
    set_count(50)
    assert comp.text == 42, "unbind should prevent further updates"
    print("PASSED: unbind()")


def test_convenience_init():
    print()
    print("=" * 60)
    print("Test 3: convenience init syntax")
    print("=" * 60)

    name, set_name = create_signal("Alice")
    comp = Text(text=name)
    assert comp.text == "Alice"
    set_name("Bob")
    assert comp.text == "Bob"
    print("PASSED: convenience init syntax")


def test_static_values():
    print()
    print("=" * 60)
    print("Test 4: static values still work")
    print("=" * 60)

    comp = Text(text="static")
    assert comp.text == "static"
    print("PASSED: static values")


def test_multiple_reactive_props():
    print()
    print("=" * 60)
    print("Test 5: multiple reactive props")
    print("=" * 60)

    a, set_a = create_signal("Hello")
    b, set_b = create_signal(14)

    comp = Text(text=a, font_size=b)
    assert comp.text == "Hello"
    assert comp.font_size == 14

    set_a("World")
    set_b(20)
    assert comp.text == "World"
    assert comp.font_size == 20
    print("PASSED: multiple reactive props")


def test_mixed_reactive_static():
    print()
    print("=" * 60)
    print("Test 6: mixed reactive + static")
    print("=" * 60)

    a, set_a = create_signal("Mixed")
    comp = Text(text=a, font_size=16)
    assert comp.font_size == 16
    set_a("Changed")
    assert comp.text == "Changed"
    print("PASSED: mixed reactive + static")


def test_plain_attr_reactive():
    print()
    print("=" * 60)
    print("Test 7: plain attribute reactive")
    print("=" * 60)

    show, set_show = create_signal(True)
    comp = Component(visible=show)
    assert comp.visible == True
    set_show(False)
    assert comp.visible == False
    print("PASSED: plain attribute reactive")


def test_cleanup_on_unmount():
    print()
    print("=" * 60)
    print("Test 8: cleanup on unmount")
    print("=" * 60)

    size_sig, set_size_sig = create_signal(12)
    comp = Text(font_size=size_sig)
    assert comp.font_size == 12

    comp.unmount()
    set_size_sig(24)
    assert comp.font_size == 12, "should not change after unmount"
    print("PASSED: cleanup on unmount")


def test_bind_static_value():
    print()
    print("=" * 60)
    print("Test 9: bind() with static value")
    print("=" * 60)

    comp = Text(text="hello")
    cleanup = bind(comp, text="world")
    assert comp.text == "world"
    cleanup()
    print("PASSED: bind() with static value")


def test_bind_multiple_attrs():
    print()
    print("=" * 60)
    print("Test 10: bind() multiple attributes at once")
    print("=" * 60)

    a, set_a = create_signal("Hello")
    b, set_b = create_signal(18)

    comp = Text(text="", font_size=10)
    cleanup = bind(comp, text=a, font_size=b)

    assert comp.text == "Hello"
    assert comp.font_size == 18

    set_a("World")
    set_b(24)
    assert comp.text == "World"
    assert comp.font_size == 24
    print("PASSED: bind() multiple attributes at once")


def test_bind_runtime_switch():
    print()
    print("=" * 60)
    print("Test 11: runtime signal switch")
    print("=" * 60)

    sig_a, set_a = create_signal("A")
    sig_b, set_b = create_signal("B")

    comp = Text(text="temp")
    cleanup_a = bind(comp, text=sig_a)
    assert comp.text == "A"

    set_a("A2")
    assert comp.text == "A2"

    cleanup_a()
    bind(comp, text=sig_b)
    assert comp.text == "B"

    set_a("A3")
    assert comp.text == "B", "should follow sig_b, not sig_a"

    set_b("B2")
    assert comp.text == "B2"
    print("PASSED: runtime signal switch")


def main():
    print()
    print("=" * 60)
    print("bind() function tests")
    print("=" * 60)

    tests = [
        test_bind_basic,
        test_unbind,
        test_convenience_init,
        test_static_values,
        test_multiple_reactive_props,
        test_mixed_reactive_static,
        test_plain_attr_reactive,
        test_cleanup_on_unmount,
        test_bind_static_value,
        test_bind_multiple_attrs,
        test_bind_runtime_switch,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"FAILED: {test.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"ERROR: {test.__name__}: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print()
    print("=" * 60)
    if failed == 0:
        print(f"ALL {passed} TESTS PASSED")
    else:
        print(f"PASSED {passed}, FAILED {failed}")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
