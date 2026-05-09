"""
简单测试 Component.unmount() 方法
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal
from tiny_gui.ui.core import Component


def test_unmount_method_exists():
    """测试 unmount 方法是否存在"""

    print("=" * 60)
    print("测试 Component.unmount() 方法")
    print("=" * 60)

    comp = Component()

    print("[OK] 创建了普通组件")
    print(f"   是否有 unmount 方法: {hasattr(comp, 'unmount')}")
    print(f"   是否有 mount 方法: {hasattr(comp, 'mount')}")

    if hasattr(comp, 'unmount'):
        print("   [OK] unmount 方法存在")

        print("\n[UPDATE] 调用 unmount 方法...")
        try:
            comp.unmount()
            print("   [OK] unmount 方法调用成功")
        except Exception as e:
            print(f"   [FAIL] unmount 方法调用失败: {e}")
    else:
        print("   [FAIL] unmount 方法不存在")

    print("\n" + "=" * 60)


def test_reactive_subscription_cleanup():
    """测试响应式订阅的清理"""

    print("\n" + "=" * 60)
    print("测试响应式订阅清理")
    print("=" * 60)

    from tiny_gui.ui.display.text import Text

    count, set_count = create_signal(0)

    text_comp = Text(text=count)

    print("[OK] 创建了响应式文本组件")
    print(f"   初始文本: {text_comp.text}")
    print(f"   是否有响应式订阅: {hasattr(text_comp, '_reactive_subscriptions')}")

    if hasattr(text_comp, '_reactive_subscriptions'):
        initial_count = len(text_comp._reactive_subscriptions)
        print(f"   初始订阅数量: {initial_count}")

        set_count(1)
        print(f"   更新后文本: {text_comp.text}")

        print("\n[UPDATE] 调用 unmount 方法...")
        text_comp.unmount()

        final_count = len(text_comp._reactive_subscriptions)
        print(f"   清理后订阅数量: {final_count}")

        if final_count == 0:
            print("   [OK] 响应式订阅已正确清理")
        else:
            print("   [FAIL] 响应式订阅未完全清理")

        set_count(2)
        print(f"   再次更新后文本: {text_comp.text} (应该还是 1)")

        if text_comp.text == 1:
            print("   [OK] 响应式订阅已断开，文本未更新")
        else:
            print("   [!] 响应式订阅可能未完全断开")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    test_unmount_method_exists()
    test_reactive_subscription_cleanup()
