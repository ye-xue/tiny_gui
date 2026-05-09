"""
测试控制流组件在切换时是否正确清理子组件
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal, Component
from tiny_gui.ui.control_flow import Show, Switch, ForEach
from tiny_gui.ui.display.text import Text


class _TestComponent(Component):
    """用于测试的组件，记录生命周期调用"""

    def __init__(self, name="Test"):
        super().__init__()
        self.name = name
        self.cleanup_count = 0
        self.mount_count = 0
        self.unmount_count = 0
        print(f"  [CREATE] 创建组件: {self.name}")

    def on_mount(self):
        self.mount_count += 1
        print(f"  [MOUNT] 挂载组件: {self.name} (总挂载次数: {self.mount_count})")

    def on_unmount(self):
        self.unmount_count += 1
        print(f"  [UNMOUNT] 卸载组件: {self.name} (总卸载次数: {self.unmount_count})")

    def unmount(self):
        self.cleanup_count += 1
        print(f"  [CLEAN] 清理组件: {self.name} (总清理次数: {self.cleanup_count})")
        super().unmount()


def get_total_cleanup(comp):
    """获取组件及其所有子组件的清理次数"""
    total = comp.cleanup_count
    for child in comp.children:
        if hasattr(child, 'cleanup_count'):
            total += child.cleanup_count
    return total


def get_total_unmount(comp):
    """获取组件及其所有子组件的卸载次数"""
    total = comp.unmount_count
    for child in comp.children:
        if hasattr(child, 'unmount_count'):
            total += child.unmount_count
    return total


def test_show_cleanup():
    """测试 Show 组件切换时的清理"""
    print("=" * 70)
    print("测试1: Show 组件切换时的清理")
    print("=" * 70)

    show_flag, set_show = create_signal(True)

    print("\n[*] 初始状态: show=True")
    child = _TestComponent(name="Child1")
    show_comp = Show(when=show_flag, child=child)

    show_comp.mount()
    # Show 使用 deepcopy 创建子组件，实际管理的实例在 _current_children 中
    mounted_child = show_comp._current_children[0] if show_comp._current_children else None
    print(f"   当前子组件数量: {len(show_comp._current_children)}")
    print(f"   子组件类型: {type(mounted_child).__name__}")

    print("\n[*] 切换为 show=False")
    set_show(False)
    print(f"   当前子组件数量: {len(show_comp._current_children)}")
    if mounted_child:
        print(f"   清理次数: {mounted_child.cleanup_count}")
        assert mounted_child.cleanup_count == 1, "应该清理1次"
        assert mounted_child.unmount_count == 1, "应该卸载1次"
    assert len(show_comp._current_children) == 0, "应该没有子组件"

    print("\n[*] 再次切换为 show=True")
    set_show(True)
    print(f"   当前子组件数量: {len(show_comp._current_children)}")

    assert len(show_comp._current_children) == 1, "应该有1个子组件"

    print("\n[OK] Show 组件清理测试通过\n")


def test_switch_cleanup():
    """测试 Switch 组件切换时的清理"""
    print("=" * 70)
    print("测试2: Switch 组件切换时的清理")
    print("=" * 70)

    status, set_status = create_signal("A")

    print("\n[*] 初始状态: status='A'")
    case_a = _TestComponent(name="CaseA")
    case_b = _TestComponent(name="CaseB")
    case_default = _TestComponent(name="Default")

    switch_comp = Switch(
        cases=[
            (lambda: status() == "A", [case_a]),
            (lambda: status() == "B", [case_b]),
            (None, [case_default]),
        ]
    )

    switch_comp.mount()
    print(f"   当前子组件数量: {len(switch_comp._current_children)}")

    print("\n[*] 切换为 status='B'")
    set_status("B")
    print(f"   当前子组件数量: {len(switch_comp._current_children)}")
    print(f"   CaseA 清理次数: {case_a.cleanup_count}")

    assert case_a.cleanup_count == 1, "CaseA 应该清理1次"
    assert len(switch_comp._current_children) == 1, "应该有1个子组件"

    print("\n[*] 切换为 status='C' (默认分支)")
    set_status("C")
    print(f"   当前子组件数量: {len(switch_comp._current_children)}")
    print(f"   CaseB 清理次数: {case_b.cleanup_count}")

    assert case_b.cleanup_count == 1, "CaseB 应该清理1次"
    assert len(switch_comp._current_children) == 1, "应该有1个子组件"

    print("\n[OK] Switch 组件清理测试通过\n")


def test_foreach_cleanup():
    """测试 ForEach 组件移除项时的清理"""
    print("=" * 70)
    print("测试3: ForEach 组件移除项时的清理")
    print("=" * 70)

    items, set_items = create_signal(["item1", "item2", "item3"])

    created_items = []

    def render_item(item):
        c = _TestComponent(name=item)
        created_items.append(c)
        return c

    print("\n[*] 初始状态: 3个项")
    foreach_comp = ForEach(
        each=items,
        render=render_item,
        key=lambda item: item
    )

    foreach_comp.mount()
    print(f"   当前子组件数量: {len(foreach_comp.children)}")

    print("\n[*] 移除 'item2'")
    set_items(["item1", "item3"])
    print(f"   当前子组件数量: {len(foreach_comp.children)}")

    removed = [c for c in created_items if c.name == "item2"]
    if removed:
        print(f"   item2 清理次数: {removed[0].cleanup_count}")
        assert removed[0].cleanup_count == 1, "item2 应该清理1次"
    assert len(foreach_comp.children) == 2, "应该有2个子组件"

    print("\n[*] 清空列表")
    set_items([])
    print(f"   当前子组件数量: {len(foreach_comp.children)}")

    for c in created_items:
        assert c.cleanup_count == 1, f"{c.name} 应该清理1次"
    assert len(foreach_comp.children) == 0, "应该没有子组件"

    print("\n[OK] ForEach 组件清理测试通过\n")


def test_reactive_subscription_cleanup():
    """测试响应式订阅在组件清理时是否正确取消"""
    print("=" * 70)
    print("测试4: 响应式订阅清理")
    print("=" * 70)

    text_signal, set_text = create_signal("初始文本")

    print("\n[*] 创建带响应式属性的 Text 组件")
    text_comp = Text(text=text_signal, font_size=16)

    subscription_count = len(text_comp._reactive_subscriptions)
    print(f"   订阅数量: {subscription_count}")
    assert subscription_count > 0, "应该有响应式订阅"

    print("\n[*] 更新 Signal")
    set_text("更新后的文本")
    print(f"   组件文本: {text_comp.text}")
    assert text_comp.text == "更新后的文本", "组件应该响应 Signal 变化"

    print("\n[*] 清理组件")
    text_comp.unmount()
    print(f"   清理后订阅数量: {len(text_comp._reactive_subscriptions)}")
    assert len(text_comp._reactive_subscriptions) == 0, "订阅应该被清理"

    print("\n[*] 再次更新 Signal（组件已清理）")
    old_value = text_comp.text
    set_text("新的文本")
    print(f"   组件文本保持不变: {text_comp.text}")
    assert text_comp.text == old_value, "清理后组件不应再响应 Signal"

    print("\n[OK] 响应式订阅清理测试通过\n")


if __name__ == "__main__":
    try:
        test_show_cleanup()
        test_switch_cleanup()
        test_foreach_cleanup()
        test_reactive_subscription_cleanup()

        print("=" * 70)
        print("[ALL PASS] 所有测试通过！")
        print("=" * 70)
        print("\n结论:")
        print("  [OK] Show 组件在切换时会正确清理子组件")
        print("  [OK] Switch 组件在切换分支时会正确清理旧分支的子组件")
        print("  [OK] ForEach 组件在移除项时会正确清理被移除的组件")
        print("  [OK] 响应式订阅在组件清理时会正确取消")
        print("=" * 70)
    except AssertionError as e:
        print(f"\n[FAIL] 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print(f"\n[FAIL] 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
