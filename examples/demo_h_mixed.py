"""
h 函数混合使用示例 - 支持普通组件对象

这个示例展示了：
1. h 函数可以接受普通组件对象作为 children
2. 不需要每个子组件都用 h 函数创建
3. 响应式属性仍然可以正常工作
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import h
from tiny_gui.core import create_signal
from tiny_gui.ui import Window, Column, Row, SizedBox, Text, Button


def main():
    """混合使用 h 函数和普通组件"""
    
    # ✅ 创建响应式状态
    count, set_count = create_signal(0)
    
    print("=" * 60)
    print("h 函数混合使用示例")
    print("=" * 60)
    print("\n提示:")
    print("- 点击按钮修改计数")
    print("- 混合使用 h() 和普通组件")
    print("- 关闭窗口退出程序\n")
    
    # ✅ 方式 1: 全部使用 h 函数（传统方式）
    window_h_only = h(Window,
        title="方式1: 全部使用 h 函数",
        width=450,
        height=350,
        children=[
            h(Column,
                cross_axis_align='start',
                padding=40,
                children=[
                    h(Text, text="🎯 全部使用 h 函数", font_size=20, bold=True),
                    h(SizedBox, height=30),
                    h(Text, text=count, font_size=32, bold=True, type="primary"),
                    h(SizedBox, height=20),
                    h(Row,
                        children=[
                            h(Button, text="-1", on_click=lambda: set_count(count() - 1), type="danger"),
                            h(SizedBox, width=10),
                            h(Button, text="+1", on_click=lambda: set_count(count() + 1), type="success"),
                        ]
                    ),
                ]
            )
        ]
    )
    
    # ✅ 方式 2: 混合使用 h 函数和普通组件（推荐）
    # 外层用 h，内层直接用普通组件
    window_mixed = h(Window,
        title="方式2: 混合使用（推荐）",
        width=450,
        height=350,
        children=[
            # ✅ 这里直接使用 Column 组件对象，不用 h(Column, ...)
            Column(
                cross_axis_align='start',
                padding=40,
                children=[
                    # ✅ 标题用普通 Text
                    Text(text="🎯 混合使用 h 和普通组件", font_size=20, bold=True),
                    
                    SizedBox(height=30),
                    
                    # ✅ 响应式文本用 h 函数包装（需要响应式订阅）
                    h(Text, text=count, font_size=32, bold=True, type="primary"),
                    
                    SizedBox(height=20),
                    
                    # ✅ 按钮行用普通 Row
                    Row(
                        children=[
                            # 按钮用普通 Button
                            Button(text="-1", on_click=lambda: set_count(count() - 1), type="danger"),
                            SizedBox(width=10),
                            Button(text="+1", on_click=lambda: set_count(count() + 1), type="success"),
                        ]
                    ),
                    
                    SizedBox(height=30),
                    
                    # ✅ 提示信息用普通 Text
                    Text(text="💡 只有需要响应式的组件才用 h()", font_size=12, type="info"),
                ]
            )
        ]
    )
    
    # ✅ 方式 3: 更简洁的写法 - 只在需要的地方用 h
    window_minimal = h(Window,
        title="方式3: 最小化 h 使用",
        width=450,
        height=350,
        children=[
            Column(
                cross_axis_align='start',
                padding=40,
                children=[
                    Text(text="🎯 最小化 h 使用", font_size=20, bold=True),
                    SizedBox(height=30),
                    
                    # ✅ 只需要对响应式属性用 h
                    h(Text, text=count, font_size=32, bold=True, type="primary"),
                    
                    SizedBox(height=20),
                    
                    Row(
                        children=[
                            Button(text="-1", on_click=lambda: set_count(count() - 1), type="danger"),
                            SizedBox(width=10),
                            Button(text="+1", on_click=lambda: set_count(count() + 1), type="success"),
                            SizedBox(width=10),
                            Button(text="重置", on_click=lambda: set_count(0)),
                        ]
                    ),
                ]
            )
        ]
    )
    
    # 选择运行哪个窗口
    print("请选择要运行的示例：")
    print("1. 全部使用 h 函数")
    print("2. 混合使用（推荐）")
    print("3. 最小化 h 使用")
    
    choice = input("\n请输入选项 (1/2/3，默认2): ").strip()
    
    if choice == "1":
        window_h_only.run()
    elif choice == "3":
        window_minimal.run()
    else:
        window_mixed.run()


if __name__ == "__main__":
    main()
