"""
测试完整的生命周期管理和响应式清理
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal
from tiny_gui.ui import Window, Column, Text, Button


class _TestComponent(Text):
    """测试组件 - 跟踪生命周期调用"""

    def __init__(self, name: str, text="", **kwargs):
        super().__init__(text=text, **kwargs)
        self.name = name
        self.lifecycle_calls = []

    def before_mount(self):
        self.lifecycle_calls.append("before_mount")
        print(f"[{self.name}] before_mount() called")

    def on_mount(self):
        self.lifecycle_calls.append("on_mount")
        print(f"[{self.name}] on_mount() called")

    def on_unmount(self):
        self.lifecycle_calls.append("on_unmount")
        print(f"[{self.name}] on_unmount() called")


def test_complete_lifecycle():
    """测试完整的生命周期流程"""

    print("=" * 60)
    print("测试完整的生命周期管理")
    print("=" * 60)

    count, set_count = create_signal(0)

    comp = _TestComponent(name="TestComp", text=count)

    print("[OK] 创建了测试组件")
    print(f"   初始文本: {comp.text}")
    print(f"   是否有响应式订阅: {hasattr(comp, '_reactive_subscriptions')}")

    if hasattr(comp, '_reactive_subscriptions'):
        print(f"   订阅数量: {len(comp._reactive_subscriptions)}")

    print("\n[UPDATE] 挂载组件...")
    comp.mount()
    print(f"   生命周期调用: {comp.lifecycle_calls}")
    print(f"   _is_mounted: {comp._is_mounted}")

    expected_mount = ["before_mount", "on_mount"]
    if comp.lifecycle_calls == expected_mount:
        print("   [OK] 挂载生命周期正确")
    else:
        print(f"   [FAIL] 挂载生命周期错误，期望: {expected_mount}, 实际: {comp.lifecycle_calls}")

    print("\n[UPDATE] 更新响应式值...")
    set_count(1)
    print(f"   更新后文本: {comp.text}")

    print("\n[CLEAN] 清理组件...")
    comp.unmount()
    print(f"   生命周期调用: {comp.lifecycle_calls}")
    print(f"   _is_mounted: {comp._is_mounted}")

    if hasattr(comp, '_reactive_subscriptions'):
        print(f"   清理后订阅数量: {len(comp._reactive_subscriptions)}")

    expected_full = ["before_mount", "on_mount", "on_unmount"]
    if comp.lifecycle_calls == expected_full:
        print("   [OK] 完整生命周期正确")
    else:
        print(f"   [FAIL] 完整生命周期错误，期望: {expected_full}, 实际: {comp.lifecycle_calls}")

    print("\n" + "=" * 60)


def test_nested_components():
    """测试嵌套组件的生命周期"""

    print("\n" + "=" * 60)
    print("测试嵌套组件的生命周期")
    print("=" * 60)

    count, set_count = create_signal(0)

    parent = _TestComponent(name="Parent", text=count)
    child1 = _TestComponent(name="Child1", text=lambda: f"Child1: {count()}")
    child2 = _TestComponent(name="Child2", text=lambda: f"Child2: {count()}")

    parent.add_child(child1)
    parent.add_child(child2)

    print("[OK] 创建了嵌套组件结构")
    print(f"   父组件: {parent.name}")
    print(f"   子组件数量: {len(parent.children)}")

    print("\n[UPDATE] 递归挂载组件树...")
    parent.mount()

    print(f"   父组件生命周期: {parent.lifecycle_calls}")
    print(f"   子组件1生命周期: {child1.lifecycle_calls}")
    print(f"   子组件2生命周期: {child2.lifecycle_calls}")

    print("\n[CLEAN] 递归清理组件树...")
    parent.unmount()

    print(f"   父组件生命周期: {parent.lifecycle_calls}")
    print(f"   子组件1生命周期: {child1.lifecycle_calls}")
    print(f"   子组件2生命周期: {child2.lifecycle_calls}")

    all_cleaned = (
        parent._is_mounted == False and
        child1._is_mounted == False and
        child2._is_mounted == False
    )

    if all_cleaned:
        print("   [OK] 所有组件都被正确清理")
    else:
        print("   [FAIL] 部分组件未被正确清理")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    test_complete_lifecycle()
    test_nested_components()
