"""
测试完整的生命周期管理和响应式清理
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal, h
from tiny_gui.ui import Window, Column, Text, Button


class TestComponent(Text):
    """测试组件 - 跟踪生命周期调用"""
    
    def __init__(self, name: str, **kwargs):
        # 移除 text 参数，让 h 函数处理
        super().__init__(**kwargs)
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
    
    # 创建响应式信号
    count, set_count = create_signal(0)
    
    # 创建测试组件
    comp = h(TestComponent, 
             name="TestComp",
             text=count)
    
    print(f"✅ 创建了测试组件")
    print(f"   初始文本: {comp.text}")
    print(f"   是否有响应式订阅: {hasattr(comp, '_reactive_subscriptions')}")
    
    if hasattr(comp, '_reactive_subscriptions'):
        print(f"   订阅数量: {len(comp._reactive_subscriptions)}")
    
    # 测试挂载
    print("\n🔄 挂载组件...")
    comp.mount()
    print(f"   生命周期调用: {comp.lifecycle_calls}")
    print(f"   _is_mounted: {comp._is_mounted}")
    
    # 验证生命周期顺序
    expected_mount = ["before_mount", "on_mount"]
    if comp.lifecycle_calls == expected_mount:
        print(f"   ✅ 挂载生命周期正确")
    else:
        print(f"   ❌ 挂载生命周期错误，期望: {expected_mount}, 实际: {comp.lifecycle_calls}")
    
    # 更新响应式值
    print("\n🔄 更新响应式值...")
    set_count(1)
    print(f"   更新后文本: {comp.text}")
    
    # 测试清理
    print("\n🔄 清理组件...")
    comp.cleanup()
    print(f"   生命周期调用: {comp.lifecycle_calls}")
    print(f"   _is_mounted: {comp._is_mounted}")
    
    if hasattr(comp, '_reactive_subscriptions'):
        print(f"   清理后订阅数量: {len(comp._reactive_subscriptions)}")
    
    # 验证完整生命周期
    expected_full = ["before_mount", "on_mount", "on_unmount"]
    if comp.lifecycle_calls == expected_full:
        print(f"   ✅ 完整生命周期正确")
    else:
        print(f"   ❌ 完整生命周期错误，期望: {expected_full}, 实际: {comp.lifecycle_calls}")
    
    print("\n" + "=" * 60)


def test_nested_components():
    """测试嵌套组件的生命周期"""
    
    print("\n" + "=" * 60)
    print("测试嵌套组件的生命周期")
    print("=" * 60)
    
    count, set_count = create_signal(0)
    
    # 创建嵌套组件结构
    parent = h(TestComponent, name="Parent", text=count)
    child1 = h(TestComponent, name="Child1", text=lambda: f"Child1: {count()}")
    child2 = h(TestComponent, name="Child2", text=lambda: f"Child2: {count()}")
    
    # 构建组件树
    parent.add_child(child1)
    parent.add_child(child2)
    
    print(f"✅ 创建了嵌套组件结构")
    print(f"   父组件: {parent.name}")
    print(f"   子组件数量: {len(parent.children)}")
    
    # 测试递归挂载
    print("\n🔄 递归挂载组件树...")
    parent.mount()
    
    print(f"   父组件生命周期: {parent.lifecycle_calls}")
    print(f"   子组件1生命周期: {child1.lifecycle_calls}")
    print(f"   子组件2生命周期: {child2.lifecycle_calls}")
    
    # 测试递归清理
    print("\n🔄 递归清理组件树...")
    parent.cleanup()
    
    print(f"   父组件生命周期: {parent.lifecycle_calls}")
    print(f"   子组件1生命周期: {child1.lifecycle_calls}")
    print(f"   子组件2生命周期: {child2.lifecycle_calls}")
    
    # 验证所有组件都被正确清理
    all_cleaned = (
        parent._is_mounted == False and
        child1._is_mounted == False and
        child2._is_mounted == False
    )
    
    if all_cleaned:
        print(f"   ✅ 所有组件都被正确清理")
    else:
        print(f"   ❌ 部分组件未被正确清理")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    test_complete_lifecycle()
    test_nested_components()