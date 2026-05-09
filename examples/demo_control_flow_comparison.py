"""
对比 Show (v-if) 和 Visible (v-show) 的区别

这个示例展示了两种条件渲染方式的不同行为。
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal, Text
from tiny_gui.ui.control_flow import Show, Visible


class TrackedText(Text):
    """用于追踪生命周期的文本组件"""
    
    instance_count = 0
    mount_count = 0
    unmount_count = 0
    
    def __init__(self, text="", **kwargs):
        TrackedText.instance_count += 1
        self.instance_id = TrackedText.instance_count
        print(f"  📦 创建 TrackedText 实例 #{self.instance_id}: '{text}'")
        super().__init__(text=text, **kwargs)
    
    def on_mount(self):
        TrackedText.mount_count += 1
        print(f"  ✅ 挂载 TrackedText #{self.instance_id} (总挂载: {TrackedText.mount_count})")
        super().on_mount()
    
    def on_unmount(self):
        TrackedText.unmount_count += 1
        print(f"  ❌ 卸载 TrackedText #{self.instance_id} (总卸载: {TrackedText.unmount_count})")
        super().on_unmount()


def reset_counters():
    """重置计数器"""
    TrackedText.instance_count = 0
    TrackedText.mount_count = 0
    TrackedText.unmount_count = 0


def demo_show_v_if():
    """演示 Show 组件 (类似 v-if)"""
    print("=" * 70)
    print("演示1: Show 组件 (类似 Vue 的 v-if)")
    print("=" * 70)
    
    reset_counters()
    
    # 创建响应式信号
    show_flag, set_show = create_signal(True)
    
    print("\n🔹 初始状态: show=True")
    show_comp = Show(
        when=lambda: show_flag(),
        child=TrackedText(text="Show 组件的内容")
    )
    
    # 模拟挂载
    show_comp.mount()
    print(f"   当前实例数: {TrackedText.instance_count}")
    print(f"   挂载次数: {TrackedText.mount_count}")
    print(f"   卸载次数: {TrackedText.unmount_count}")
    
    # 切换为 false
    print("\n🔹 切换为 show=False")
    set_show(False)
    print(f"   当前实例数: {TrackedText.instance_count}")
    print(f"   挂载次数: {TrackedText.mount_count}")
    print(f"   卸载次数: {TrackedText.unmount_count}")
    print(f"   ⚠️  注意：组件被销毁（调用 unmount）")
    
    # 再次切换为 true
    print("\n🔹 再次切换为 show=True")
    set_show(True)
    print(f"   当前实例数: {TrackedText.instance_count}")
    print(f"   挂载次数: {TrackedText.mount_count}")
    print(f"   卸载次数: {TrackedText.unmount_count}")
    print(f"   ⚠️  注意：创建了新的组件实例（重新 mount）")
    
    print("\n✅ Show (v-if) 特点:")
    print("   - 每次切换都会销毁/重建组件")
    print("   - 触发完整的生命周期 (mount/unmount)")
    print("   - 适合条件很少变化的场景")
    print()


def demo_visible_v_show():
    """演示 Visible 组件 (类似 v-show)"""
    print("=" * 70)
    print("演示2: Visible 组件 (类似 Vue 的 v-show)")
    print("=" * 70)
    
    reset_counters()
    
    # 创建响应式信号
    show_flag, set_show = create_signal(True)
    
    print("\n🔹 初始状态: show=True")
    visible_comp = Visible(
        when=lambda: show_flag(),
        child=TrackedText(text="Visible 组件的内容")
    )
    
    # 模拟挂载
    visible_comp.mount()
    print(f"   当前实例数: {TrackedText.instance_count}")
    print(f"   挂载次数: {TrackedText.mount_count}")
    print(f"   卸载次数: {TrackedText.unmount_count}")
    
    # 切换为 false
    print("\n🔹 切换为 show=False")
    set_show(False)
    print(f"   当前实例数: {TrackedText.instance_count}")
    print(f"   挂载次数: {TrackedText.mount_count}")
    print(f"   卸载次数: {TrackedText.unmount_count}")
    print(f"   ✅ 注意：组件仍然存在，只是 visible=False")
    
    # 再次切换为 true
    print("\n🔹 再次切换为 show=True")
    set_show(True)
    print(f"   当前实例数: {TrackedText.instance_count}")
    print(f"   挂载次数: {TrackedText.mount_count}")
    print(f"   卸载次数: {TrackedText.unmount_count}")
    print(f"   ✅ 注意：没有创建新实例，只是 visible=True")
    
    print("\n✅ Visible (v-show) 特点:")
    print("   - 组件始终存在，只切换 visible 属性")
    print("   - 不触发额外的 mount/unmount")
    print("   - 适合频繁切换显示/隐藏的场景")
    print()


def demo_comparison():
    """对比总结"""
    print("=" * 70)
    print("对比总结")
    print("=" * 70)
    print()
    print("┌─────────────┬──────────────────┬──────────────────┐")
    print("│   特性       │ Show (v-if)      │ Visible (v-show) │")
    print("├─────────────┼──────────────────┼──────────────────┤")
    print("│ DOM 操作     │ 添加/移除节点     │ 切换 display     │")
    print("│ 生命周期     │ 每次切换都触发    │ 只触发一次       │")
    print("│ 性能         │ 切换开销大       │ 初始开销大       │")
    print("│ 适用场景     │ 条件很少变化     │ 频繁切换         │")
    print("│ 响应式订阅   │ 每次重新创建     │ 保持不变         │")
    print("└─────────────┴──────────────────┴──────────────────┘")
    print()
    print("选择建议:")
    print("  - 如果条件很少变化 → 使用 Show (v-if)")
    print("  - 如果需要频繁切换 → 使用 Visible (v-show)")
    print("  - 如果组件有昂贵的初始化 → 使用 Visible (v-show)")
    print("  - 如果需要完全销毁资源 → 使用 Show (v-if)")
    print()


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("🚀 Tiny GUI 控制流组件对比演示")
    print("=" * 70 + "\n")
    
    demo_show_v_if()
    demo_visible_v_show()
    demo_comparison()
    
    print("=" * 70)
    print("✨ 演示完成！")
    print("=" * 70 + "\n")
