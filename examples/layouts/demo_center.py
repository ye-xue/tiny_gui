#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Center 居中布局示例

演示内容：
1. 基本居中 - 子组件在水平和垂直方向同时居中
2. 在 Row/Column 中使用 Center
3. Center 嵌套 Center
"""

from tiny_gui.core import Color
from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox, Container, Center, ListView


def create_demo_window():
    content = Column(
        children=[
            Text(text="Center 居中布局演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="将子组件在水平和垂直方向同时居中", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基本居中", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Center 包裹子组件，使其在父容器分配的区域内居中", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                width=600,
                height=120,
                color=Color.from_hex("#F0F0F0"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=Center(
                    child=Container(width=200, height=60, color=Color.from_hex("#409EFF"), border_radius=8),
                ),
            ),
            SizedBox(height=10),
            Text(text="蓝色方块在灰色容器中水平和垂直居中", type="info", font_size=12),
            SizedBox(height=30),
            Text(text="2  居中不同类型的子组件", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="居中按钮", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                width=600,
                height=80,
                color=Color.from_hex("#F0F0F0"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=Center(
                    child=Button(text="居中按钮", type="primary"),
                ),
            ),
            SizedBox(height=20),
            Text(text="居中文本", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                width=600,
                height=80,
                color=Color.from_hex("#F0F0F0"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=Center(
                    child=Text(text="这段文字在容器中水平和垂直居中", font_size=16),
                ),
            ),
            SizedBox(height=20),
            Text(text="居中多个组件（通过 Column）", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                width=600,
                height=150,
                color=Color.from_hex("#F0F0F0"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=Center(
                    child=Column(
                        children=[
                            Text(text="标题文本", font_size=18, bold=True),
                            SizedBox(height=10),
                            Text(text="描述文本内容", type="info", font_size=14),
                            SizedBox(height=15),
                            Button(text="操作按钮", type="primary"),
                        ],
                        spacing=0,
                        cross_axis_align="center",
                    ),
                ),
            ),
            SizedBox(height=10),
            Text(text="一组组件整体在容器中居中", type="info", font_size=12),
            SizedBox(height=30),
            Text(text="3  Center 在 Row/Column 中混合使用", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Row 中包含 Center，仅影响 Center 内部的子组件", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Row(
                    children=[
                        Container(width=80, height=60, color=Color.from_hex("#409EFF"), border_radius=4),
                        SizedBox(width=10),
                        Center(
                            child=Container(width=100, height=40, color=Color.from_hex("#67C23A"), border_radius=4),
                        ),
                        SizedBox(width=10),
                        Container(width=80, height=60, color=Color.from_hex("#E6A23C"), border_radius=4),
                    ],
                ),
            ),
            SizedBox(height=10),
            Text(text="绿色方块在 Row 的交叉轴方向居中，其他方块顶部对齐", type="info", font_size=12),
        ],
        spacing=0,
    )

    window = Window(
        title="Center 居中布局演示",
        width=700,
        height=800,
        children=[ListView(padding=20, child=content)],
    )
    return window


if __name__ == "__main__":
    print("=" * 60)
    print("Center 居中布局演示")
    print("=" * 60)
    print()
    print("  1. 基本居中 - 水平和垂直方向")
    print("  2. 居中不同类型的子组件")
    print("  3. Center 在 Row/Column 中混合使用")
    print()
    print("=" * 60)

    window = create_demo_window()
    window.run()
