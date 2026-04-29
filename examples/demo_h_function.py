"""
h 函数示例 - SolidJS 风格的声明式 UI

展示如何使用 h 函数构建响应式 UI，自动处理响应式属性的订阅和更新。

核心特性：
1. 自动识别响应式属性（getter 函数）
2. 为每个响应式属性创建独立订阅（细粒度更新）
3. 数据变化时只更新对应的组件属性
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import h
from tiny_gui.core import create_signal, create_computed
from tiny_gui.ui import Window, Column, Row, SizedBox, Text, Button


def example_1_basic_h():
    """示例 1: 基础 h 函数使用"""
    print("=" * 60)
    print("示例 1: 基础 h 函数")
    print("=" * 60)
    
    # 创建响应式状态
    count, set_count = create_signal(0)
    
    # ✅ 使用 h 函数构建 UI
    window = h(Window,
        title="Counter",
        width=450,
        height=350,
        children=[
            h(Column,
                cross_axis_align='start',
                padding=40,
                children=[
                    # 标题
                    h(Text, text="🎯 h 函数示例", font_size=22, bold=True),
                    
                    h(SizedBox, height=40),
                    
                    # ✅ 响应式文本 - 自动订阅 count
                    h(Text, text=count, font_size=24, bold=True),
                    
                    h(SizedBox, height=20),
                    
                    # 按钮
                    h(Row,
                        children=[
                            h(Button, 
                                text="-1", 
                                on_click=lambda: set_count(count() - 1),
                                type="danger"
                            ),
                            h(SizedBox, width=15),
                            h(Button,
                                text="+1",
                                on_click=lambda: set_count(count() + 1),
                                type="success"
                            ),
                            h(SizedBox, width=15),
                            h(Button,
                                text="重置",
                                on_click=lambda: set_count(0)
                            ),
                        ]
                    ),
                    
                    h(SizedBox, height=40),
                    
                    # 提示
                    h(Text, 
                        text="💡 h 函数自动识别响应式属性", 
                        font_size=12, 
                        type="info"
                    ),
                ]
            )
        ]
    )
    
    print("窗口已创建，运行中...")
    window.run()


def example_2_computed_with_h():
    """示例 2: h 函数 + Computed"""
    print("\n" + "=" * 60)
    print("示例 2: h 函数 + Computed")
    print("=" * 60)
    
    # 创建响应式状态
    first_name, set_first = create_signal("John")
    last_name, set_last = create_signal("Doe")
    
    # ✅ 创建计算属性
    full_name = create_computed(lambda: f"{first_name()} {last_name()}")
    name_length = create_computed(lambda: len(full_name()))
    
    # ✅ 使用 h 函数构建 UI
    window = h(Window,
        title="Name Editor",
        width=500,
        height=400,
        children=[
            h(Column,
                cross_axis_align='start',
                padding=40,
                children=[
                    h(Text, text="✏️ 姓名编辑器", font_size=22, bold=True),
                    
                    h(SizedBox, height=30),
                    
                    # ✅ 响应式显示 - 自动追踪 computed
                    h(Text, text=full_name, font_size=24, type="primary"),
                    h(Text, 
                        text=lambda: f"长度: {name_length()} 字符",
                        font_size=16,
                        type="info"
                    ),
                    
                    h(SizedBox, height=30),
                    
                    # 输入提示（简化版，实际应该用 Input 组件）
                    h(Text, text="点击按钮修改姓名:", font_size=14),
                    
                    h(SizedBox, height=15),
                    
                    h(Row,
                        children=[
                            h(Button,
                                text="Jane Doe",
                                on_click=lambda: (set_first("Jane"), set_last("Doe"))
                            ),
                            h(SizedBox, width=10),
                            h(Button,
                                text="Alice Smith",
                                on_click=lambda: (set_first("Alice"), set_last("Smith"))
                            ),
                        ]
                    ),
                ]
            )
        ]
    )
    
    print("窗口已创建，运行中...")
    window.run()


def example_3_conditional_rendering():
    """示例 3: h 函数 + 条件渲染"""
    print("\n" + "=" * 60)
    print("示例 3: h 函数 + 条件渲染")
    print("=" * 60)
    
    # 创建响应式状态
    show_details, toggle_details = create_signal(False)
    count, set_count = create_signal(0)
    
    # ✅ 条件文本
    status_text = create_computed(lambda: 
        "详情已显示" if show_details() else "详情已隐藏"
    )
    
    # ✅ 根据条件返回不同的颜色类型
    status_type = create_computed(lambda: 
        "success" if show_details() else "warning"
    )
    
    window = h(Window,
        title="Conditional Rendering",
        width=500,
        height=400,
        children=[
            h(Column,
                cross_axis_align='start',
                padding=40,
                children=[
                    h(Text, text="🔀 条件渲染示例", font_size=22, bold=True),
                    
                    h(SizedBox, height=30),
                    
                    # ✅ 响应式状态文本
                    h(Text, text=status_text, font_size=18, type=status_type),
                    
                    h(SizedBox, height=20),
                    
                    # ✅ 条件显示的内容
                    h(Text, 
                        text=lambda: f"Count: {count()}" if show_details() else "",
                        font_size=24,
                        type="primary"
                    ),
                    
                    h(SizedBox, height=20),
                    
                    # 控制按钮
                    h(Row,
                        children=[
                            h(Button,
                                text="切换详情",
                                on_click=lambda: toggle_details(not show_details())
                            ),
                            h(SizedBox, width=10),
                            h(Button,
                                text="+1",
                                on_click=lambda: set_count(count() + 1)
                            ),
                        ]
                    ),
                ]
            )
        ]
    )
    
    print("窗口已创建，运行中...")
    window.run()


def main():
    """主函数 - 选择要运行的示例"""
    print("\n" + "=" * 60)
    print("h 函数示例 - SolidJS 风格声明式 UI")
    print("=" * 60)
    print("\n请选择示例：")
    print("1. 基础 h 函数")
    print("2. h 函数 + Computed")
    print("3. h 函数 + 条件渲染")
    print("\n提示：关闭窗口后可以选择下一个示例\n")
    
    choice = input("请输入选项 (1/2/3，默认1): ").strip()
    
    if choice == "2":
        example_2_computed_with_h()
    elif choice == "3":
        example_3_conditional_rendering()
    else:
        example_1_basic_h()


if __name__ == "__main__":
    main()
