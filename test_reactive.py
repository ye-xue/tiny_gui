import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.core import Signal, Computed
from tiny_gui.ui import Text, Button, Column, Window

# 创建响应式状态（类型安全）
count = Signal[int](0)
double_count = Computed(lambda: count.value * 2)

# 创建响应式文本（使用 Computed 包装）
count_text = Computed(lambda: f"计数: {count.value}")
double_text = Computed(lambda: f"双倍: {double_count.value}")

# UI会自动更新
def increment():
    count.value += 1  # 自动触发重绘
    print(f"Count: {count.value}, Double: {double_count.value}")

window = Window(
    title="响应式示例",
    child=Column(
        children=[
            Text(text=count_text),  # 响应式文本
            Text(text=double_text),  # 自动计算
            Button(text="增加", on_click=increment)
        ]
    )
)

print("窗口已创建，准备运行...")
window.run()