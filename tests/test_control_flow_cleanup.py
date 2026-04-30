"""
测试控制流组件在切换时是否正确清理子组件
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from tiny_gui import create_signal, Component
from tiny_gui.ui.control_flow import Show, Switch, ForEach
from tiny_gui.ui.display.text import Text


class TestComponent(Component):
    """用于测试的组件，记录生命周期调用"""
    
    cleanup_count = 0
    mount_count = 0
    unmount_count = 0
    
    def __init__(self, name="Test"):
        super().__init__()
        self.name = name
        print(f"  📦 创建组件: {self.name}")
    
    def on_mount(self):
        TestComponent.mount_count += 1
        print(f"  ✅ 挂载组件: {self.name} (总挂载次数: {TestComponent.mount_count})")
    
    def on_unmount(self):
        TestComponent.unmount_count += 1
        print(f"  ❌ 卸载组件: {self.name} (总卸载次数: {TestComponent.unmount_count})")
    
    def unmount(self):
        TestComponent.cleanup_count += 1
        print(f"  🗑️  清理组件: {self.name} (总清理次数: {TestComponent.cleanup_count})")
        super().unmount()


def test_show_cleanup():
    """测试 Show 组件切换时的清理"""
    print("=" * 70)
    print("测试1: Show 组件切换时的清理")
    print("=" * 70)
    
    # 重置计数器
    TestComponent.cleanup_count = 0
    TestComponent.mount_count = 0
    TestComponent.unmount_count = 0
    
    # 创建响应式信号
    show_flag, set_show = create_signal(True)
    
    # 创建 Show 组件
    print("\n🔹 初始状态: show=True")
    show_comp = Show(
        when=lambda: show_flag(),
        child=TestComponent(name="Child1")
    )
    
    # 模拟挂载
    show_comp.mount()
    print(f"   当前子组件数量: {len(show_comp._current_children)}")
    
    # 切换为 false
    print("\n🔹 切换为 show=False")
    set_show(False)
    print(f"   当前子组件数量: {len(show_comp._current_children)}")
    print(f"   清理次数: {TestComponent.cleanup_count}")
    
    assert TestComponent.cleanup_count == 1, "应该清理1次"
    assert TestComponent.unmount_count == 1, "应该卸载1次"
    assert len(show_comp._current_children) == 0, "应该没有子组件"
    
    # 再次切换为 true（创建新组件）
    print("\n🔹 再次切换为 show=True")
    set_show(True)
    print(f"   当前子组件数量: {len(show_comp._current_children)}")
    print(f"   挂载次数: {TestComponent.mount_count}")
    
    assert TestComponent.mount_count == 2, "应该挂载2次（初始+重新显示）"
    assert len(show_comp._current_children) == 1, "应该有1个子组件"
    
    print("\n✅ Show 组件清理测试通过\n")


def test_switch_cleanup():
    """测试 Switch 组件切换时的清理"""
    print("=" * 70)
    print("测试2: Switch 组件切换时的清理")
    print("=" * 70)
    
    # 重置计数器
    TestComponent.cleanup_count = 0
    TestComponent.mount_count = 0
    TestComponent.unmount_count = 0
    
    # 创建响应式信号
    status, set_status = create_signal("A")
    
    # 创建 Switch 组件
    print("\n🔹 初始状态: status='A'")
    switch_comp = Switch(
        cases=[
            (lambda: status() == "A", [TestComponent(name="CaseA")]),
            (lambda: status() == "B", [TestComponent(name="CaseB")]),
            (None, [TestComponent(name="Default")]),
        ]
    )
    
    # 模拟挂载
    switch_comp.mount()
    print(f"   当前子组件数量: {len(switch_comp._current_children)}")
    
    # 切换到 B
    print("\n🔹 切换为 status='B'")
    set_status("B")
    print(f"   当前子组件数量: {len(switch_comp._current_children)}")
    print(f"   清理次数: {TestComponent.cleanup_count}")
    
    assert TestComponent.cleanup_count == 1, "应该清理1次（CaseA）"
    assert len(switch_comp._current_children) == 1, "应该有1个子组件"
    
    # 切换到默认分支
    print("\n🔹 切换为 status='C' (默认分支)")
    set_status("C")
    print(f"   当前子组件数量: {len(switch_comp._current_children)}")
    print(f"   清理次数: {TestComponent.cleanup_count}")
    
    assert TestComponent.cleanup_count == 2, "应该清理2次（CaseA + CaseB）"
    assert len(switch_comp._current_children) == 1, "应该有1个子组件"
    
    print("\n✅ Switch 组件清理测试通过\n")


def test_foreach_cleanup():
    """测试 ForEach 组件移除项时的清理"""
    print("=" * 70)
    print("测试3: ForEach 组件移除项时的清理")
    print("=" * 70)
    
    # 重置计数器
    TestComponent.cleanup_count = 0
    TestComponent.mount_count = 0
    TestComponent.unmount_count = 0
    
    # 创建响应式列表
    items, set_items = create_signal(["item1", "item2", "item3"])
    
    # 创建 ForEach 组件
    print("\n🔹 初始状态: 3个项")
    foreach_comp = ForEach(
        each=lambda: items(),
        render=lambda item: TestComponent(name=item),
        key=lambda item: item
    )
    
    # 模拟挂载
    foreach_comp.mount()
    print(f"   当前子组件数量: {len(foreach_comp.children)}")
    
    # 移除一个项
    print("\n🔹 移除 'item2'")
    set_items(["item1", "item3"])
    print(f"   当前子组件数量: {len(foreach_comp.children)}")
    print(f"   清理次数: {TestComponent.cleanup_count}")
    
    assert TestComponent.cleanup_count == 1, "应该清理1次（item2）"
    assert len(foreach_comp.children) == 2, "应该有2个子组件"
    
    # 清空列表
    print("\n🔹 清空列表")
    set_items([])
    print(f"   当前子组件数量: {len(foreach_comp.children)}")
    print(f"   清理次数: {TestComponent.cleanup_count}")
    
    assert TestComponent.cleanup_count == 3, "应该清理3次（item1 + item2 + item3）"
    assert len(foreach_comp.children) == 0, "应该没有子组件"
    
    print("\n✅ ForEach 组件清理测试通过\n")


def test_reactive_subscription_cleanup():
    """测试响应式订阅在组件清理时是否正确取消"""
    print("=" * 70)
    print("测试4: 响应式订阅清理")
    print("=" * 70)
    
    # 创建响应式信号
    text_signal, set_text = create_signal("初始文本")
    
    # 创建带响应式属性的组件
    print("\n🔹 创建带响应式属性的 Text 组件")
    text_comp = Text(text=text_signal, font_size=16)
    
    # 检查订阅数量
    subscription_count = len(text_comp._reactive_subscriptions)
    print(f"   订阅数量: {subscription_count}")
    assert subscription_count > 0, "应该有响应式订阅"
    
    # 更新 Signal，验证组件会响应
    print("\n🔹 更新 Signal")
    set_text("更新后的文本")
    print(f"   组件文本: {text_comp.text}")
    assert text_comp.text == "更新后的文本", "组件应该响应 Signal 变化"
    
    # 清理组件
    print("\n🔹 清理组件")
    text_comp.unmount()
    print(f"   清理后订阅数量: {len(text_comp._reactive_subscriptions)}")
    assert len(text_comp._reactive_subscriptions) == 0, "订阅应该被清理"
    
    # 再次更新 Signal，验证组件不再响应
    print("\n🔹 再次更新 Signal（组件已清理）")
    old_value = text_comp.text
    set_text("新的文本")
    print(f"   组件文本保持不变: {text_comp.text}")
    assert text_comp.text == old_value, "清理后组件不应再响应 Signal"
    
    print("\n✅ 响应式订阅清理测试通过\n")


if __name__ == "__main__":
    try:
        test_show_cleanup()
        test_switch_cleanup()
        test_foreach_cleanup()
        test_reactive_subscription_cleanup()
        
        print("=" * 70)
        print("🎉 所有测试通过！")
        print("=" * 70)
        print("\n结论:")
        print("  ✅ Show 组件在切换时会正确清理子组件")
        print("  ✅ Switch 组件在切换分支时会正确清理旧分支的子组件")
        print("  ✅ ForEach 组件在移除项时会正确清理被移除的组件")
        print("  ✅ 响应式订阅在组件清理时会正确取消")
        print("=" * 70)
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
