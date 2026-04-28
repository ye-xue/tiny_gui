import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from tiny_gui.core.reactive import create_signal, create_computed

# 测试基本的响应式功能
print("测试1: 基本Signal功能")
count = Signal[int](0)
print(f"初始值: {count.value}")

def on_change(v):
    print(f"Signal值变化为: {v}")

count.subscribe(on_change)
count.value = 1
count.value = 2

print("\n测试2: Computed功能")
double_count = Computed(lambda: count.value * 2)
print(f"Computed初始值: {double_count.value}")

def on_computed_change(v):
    print(f"Computed值变化为: {v}")

double_count.subscribe(on_computed_change)
count.value = 3
print(f"更新后Computed值: {double_count.value}")

print("\n测试3: 嵌套Computed")
triple_count = Computed(lambda: double_count.value + count.value)
print(f"嵌套Computed初始值: {triple_count.value}")

def on_triple_change(v):
    print(f"嵌套Computed值变化为: {v}")

triple_count.subscribe(on_triple_change)
count.value = 4
print(f"更新后嵌套Computed值: {triple_count.value}")

print("\n所有测试完成!")