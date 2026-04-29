import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.core import create_signal, create_computed
from tiny_gui.ui import Text, Button, Column, Window

# 创建响应式状态（类型安全）
count, set_count = create_signal(0)
double_count = create_computed(lambda: count() * 2)

# 创建响应式文本（使用 Computed 包装）
count_text = create_computed(lambda: f"计数: {count()}")
double_text = create_computed(lambda: f"双倍: {double_count()}")

# UI会自动更新
def increment():
    set_count(count() + 1)  # 自动触发重绘
    print(f"Count: {count()}, Double: {double_count()}")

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

window.run()