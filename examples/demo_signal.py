"""
Signal 响应式示例

展示如何使用 Signal 和 Computed 实现响应式 UI
特点：
- 代码简洁，无需手动订阅
- Text 组件直接接收 Signal/Computed 对象
- 值变化时自动更新 UI
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.ui import Window, Column, Row, SizedBox, Text, Button
from tiny_gui.core import Signal, Computed


def main():
    """Signal 响应式示例"""
    
    # 创建响应式状态
    count = Signal[int](0)
    
    # 创建 Computed（自动追踪 count 依赖）
    double_count = Computed(lambda: f"Double: {count.value * 2}")
    is_even = Computed(lambda: f"Is Even: {count.value % 2 == 0}")
    
    print("=" * 60)
    print("Signal 响应式示例")
    print("=" * 60)
    print("\n提示:")
    print("- 点击按钮修改 count.value")
    print("- Text 组件会自动更新显示")
    print("- 关闭窗口退出程序\n")
    
    # 创建窗口
    window = Window(
        title="Signal 响应式示例",
        width=450,
        height=350,
        children=[
            Column(
                cross_axis_align='start',  # ✅ 不拉伸子组件，使用首选宽度
                children=[
                    # 标题
                    Text(text="🎯 Signal 响应式计数器", font_size=22, bold=True),
                    
                    SizedBox(height=40),
                    
                    # 显示计数（直接使用 Signal/Computed，自动更新）
                    Text(text=count, font_size=24, bold=True),
                    SizedBox(height=10),
                    Text(text=double_count, font_size=18, type="info"),
                    SizedBox(height=10),
                    Text(text=is_even, font_size=16, type="success"),
                    
                    SizedBox(height=40),
                    
                    # 按钮
                    Row(
                        children=[
                            Button(text="-1", on_click=lambda: count.set(count.value - 1), type="danger"),
                            SizedBox(width=15),
                            Button(text="+1", on_click=lambda: count.set(count.value + 1), type="success"),
                            SizedBox(width=15),
                            Button(text="重置", on_click=lambda: count.set(0)),
                        ],
                    ),
                    
                    SizedBox(height=40),
                    
                    # 提示
                    Text(text="💡 Text 组件直接接收 Computed 对象", font_size=12, type="warning"),
                    SizedBox(height=5),
                    Text(text="无需手动订阅，自动更新 UI", font_size=12, type="warning"),
                ],
                padding=40
            )
        ]
    )
    
    # 运行窗口
    window.run()


if __name__ == "__main__":
    main()
