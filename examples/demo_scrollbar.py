#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Scrollbar 滚动条组件完整功能演示
展示垂直和水平滚动条的使用，以及拖拽、悬停等交互效果
"""

import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui import Window, Column, Row, Text, Button, Padding, SizedBox, Divider, ListView, Container
from tiny_gui.ui.scrollbar import Scrollbar


def create_test_items(count=50):
    """创建测试列表项"""
    items = []
    for i in range(1, count + 1):
        items.append(
            Container(
                child=Text(text=f"📋 列表项 {i} - 这是第 {i} 个测试项目", font_size=14),
                padding=10
            )
        )
    return items


def create_vertical_scrollbar_demo():
    """创建垂直滚动条演示"""
    return Column(
        children=[
            Text(text="1️⃣  垂直滚动条（ListView）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="使用 ListView 内置的垂直滚动条，支持鼠标滚轮和拖拽", type="info", font_size=12),
            SizedBox(height=15),
            
            # 垂直滚动列表
            Container(
                child=ListView(
                    children=create_test_items(30),
                    show_scrollbar=True,
                    scroll_direction='vertical',
                    padding=10
                ),
                width=400,
                height=300
            ),
            
            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),
        ]
    )


def create_horizontal_scrollbar_demo():
    """创建水平滚动条演示"""
    # 创建水平滚动的内容
    horizontal_items = Row(
        children=[
            Container(
                child=Text(text=f"卡片 {i}", font_size=16, bold=True),
                width=150,
                height=100,
                padding=10
            )
            for i in range(1, 21)
        ],
        spacing=10
    )
    
    return Column(
        children=[
            Text(text="2️⃣  水平滚动条", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="水平方向的滚动条，适合横向内容展示", type="info", font_size=12),
            SizedBox(height=15),
            
            # 水平滚动容器
            Container(
                child=ListView(
                    child=horizontal_items,
                    show_scrollbar=True,
                    scroll_direction='horizontal',
                    padding=10
                ),
                width=500,
                height=150
            ),
            
            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),
        ]
    )


def create_custom_scrollbar_demo():
    """创建自定义滚动条演示"""
    return Column(
        children=[
            Text(text="3️⃣  独立 Scrollbar 组件", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="直接使用 Scrollbar 组件，可以自定义位置和样式", type="info", font_size=12),
            SizedBox(height=15),
            
            # 说明文本
            Text(text="💡 提示：通常不需要单独使用 Scrollbar，ListView 已内置滚动条", 
                 type="warning", font_size=12),
            SizedBox(height=10),
            
            # 示例：显示滚动条的外观
            Container(
                child=Column(
                    children=[
                        Text(text="这是一个独立的垂直滚动条示例", font_size=14),
                        SizedBox(height=10),
                        Row(
                            children=[
                                Container(
                                    child=Text(text="内容区域", font_size=12),
                                    width=200,
                                    height=200,
                                    padding=10
                                ),
                                SizedBox(width=10),
                                # 独立的滚动条
                                Scrollbar(
                                    orientation='vertical',
                                    scroll_offset=50,
                                    max_scroll=500,
                                    viewport_size=200,
                                    content_size=700
                                )
                            ]
                        )
                    ]
                ),
                padding=15
            ),
            
            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),
        ]
    )


def create_interaction_demo():
    """创建交互演示"""
    return Column(
        children=[
            Text(text="4️⃣  滚动条交互功能", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="测试滚动条的各种交互方式", type="info", font_size=12),
            SizedBox(height=15),
            
            # 交互说明
            Container(
                child=Column(
                    children=[
                        Text(text="🖱️  支持的交互操作：", font_size=14, bold=True),
                        SizedBox(height=10),
                        Text(text="• 鼠标滚轮：上下滚动内容", font_size=12),
                        SizedBox(height=5),
                        Text(text="• 拖拽滑块：拖动滚动条滑块快速定位", font_size=12),
                        SizedBox(height=5),
                        Text(text="• 点击轨道：点击滚动条轨道跳转到指定位置", font_size=12),
                        SizedBox(height=5),
                        Text(text="• 悬停效果：鼠标悬停时滚动条更明显", font_size=12),
                        SizedBox(height=10),
                        
                        Divider(),
                        SizedBox(height=10),
                        
                        Text(text="🎨 视觉特性：", font_size=14, bold=True),
                        SizedBox(height=10),
                        Text(text="• 现代设计：默认透明，悬停时显示", font_size=12),
                        SizedBox(height=5),
                        Text(text="• 圆角滑块：美观的圆角设计", font_size=12),
                        SizedBox(height=5),
                        Text(text="• 颜色反馈：悬停和拖拽时有不同颜色", font_size=12),
                    ],
                    spacing=5
                ),
                padding=15
            ),
            
            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),
        ]
    )


def create_comparison_demo():
    """创建对比演示"""
    return Column(
        children=[
            Text(text="5️⃣  滚动条对比", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="对比有滚动条和无滚动条的效果", type="info", font_size=12),
            SizedBox(height=15),
            
            Row(
                children=[
                    # 无滚动条
                    Column(
                        children=[
                            Text(text="❌ 无滚动条", font_size=14, bold=True),
                            SizedBox(height=10),
                            Container(
                                child=ListView(
                                    children=create_test_items(20),
                                    show_scrollbar=False,
                                    padding=10
                                ),
                                width=250,
                                height=200
                            )
                        ]
                    ),
                    SizedBox(width=20),
                    
                    # 有滚动条
                    Column(
                        children=[
                            Text(text="✅ 有滚动条", font_size=14, bold=True),
                            SizedBox(height=10),
                            Container(
                                child=ListView(
                                    children=create_test_items(20),
                                    show_scrollbar=True,
                                    padding=10
                                ),
                                width=250,
                                height=200
                            )
                        ]
                    ),
                ]
            ),
            
            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),
        ]
    )


def create_demo_window():
    """创建完整的滚动条演示窗口"""
    
    # 构建UI
    content = ListView(
        children=[
            # ========== 标题 ==========
            Text(text="📜 Scrollbar 滚动条组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示垂直/水平滚动条、交互效果和实际应用场景", type="info", font_size=14),
            SizedBox(height=30),
            
            # ========== 各部分演示 ==========
            create_vertical_scrollbar_demo(),
            create_horizontal_scrollbar_demo(),
            create_custom_scrollbar_demo(),
            create_interaction_demo(),
            create_comparison_demo(),
            
            # ========== 底部提示 ==========
            SizedBox(height=20),
            Text(text="💡 提示：尝试使用鼠标滚轮、拖拽滑块、点击轨道等方式与滚动条交互", 
                 type="info", font_size=12),
            SizedBox(height=20),
        ],
        spacing=10
    )
    
    # 创建窗口
    window = Window(
        title="Scrollbar 滚动条组件演示",
        width=900,
        height=1400,
        children=[
            Padding(padding=20, child=content),
        ]
    )
    
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("📜 Scrollbar 滚动条组件完整演示")
    print("=" * 70)
    print()
    print("📋 演示内容：")
    print("  1. 垂直滚动条 - ListView 内置垂直滚动")
    print("  2. 水平滚动条 - 横向内容滚动展示")
    print("  3. 独立 Scrollbar 组件 - 自定义使用方式")
    print("  4. 交互功能说明 - 支持的交互操作和视觉特性")
    print("  5. 对比演示 - 有/无滚动条的效果对比")
    print()
    print("🎯 交互说明：")
    print("  • 鼠标滚轮：上下/左右滚动内容")
    print("  • 拖拽滑块：快速定位到任意位置")
    print("  • 点击轨道：跳转到指定位置")
    print("  • 悬停查看：滚动条悬停效果")
    print()
    print("💡 提示：如果滚动不工作，请确保鼠标在列表区域内")
    print("=" * 70)
    print()
    
    window = create_demo_window()
    window.run()
