#!/usr/bin/env python3
"""
测试响应式系统是否正确工作
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from tiny_gui.core.reactive import create_signal, create_computed

print("=" * 50)
print("测试响应式系统")
print("=" * 50)

# 创建Signal
count = Signal[int](0)
print(f"1. 初始 count.value = {count.value}")

# 创建Computed
double_count = Computed(lambda: count.value * 2)
print(f"2. 初始 double_count.value = {double_count.value}")

# 订阅Computed变化
change_log = []
def on_change(v):
    change_log.append(v)
    print(f"3. Computed变化回调: {v}")

unsubscribe = double_count.subscribe(on_change)
print(f"4. 已订阅Computed变化")

# 改变Signal值
print("\n5. 设置 count.value = 5")
count.value = 5
print(f"6. 现在 double_count.value = {double_count.value}")

# 再次改变
print("\n7. 设置 count.value = 10")
count.value = 10
print(f"8. 现在 double_count.value = {double_count.value}")

print(f"\n9. 变化日志: {change_log}")
print(f"10. 预期日志: [10, 20]")

if change_log == [10, 20]:
    print("\n✅ 测试通过！响应式系统工作正常")
else:
    print(f"\n❌ 测试失败！期望 [10, 20]，实际 {change_log}")

# 清理
unsubscribe()
print("\n11. 已取消订阅")