#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Padding 内边距容器组件完整功能演示
展示统一内边距、分别设置四边、嵌套使用等效果
"""

from tiny_gui.ui import Window, Column, Row, Text, Padding, Container, Button, SizedBox, Divider, ListView
from tiny_gui.core import Color


def create_demo_window():
    content = Column(
        children=[
            Text(text="Padding 内边距容器组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示统一内边距、分别设置四边等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  统一内边距", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="padding=int 四边统一边距", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                color=Color.from_hex("#F0F0F0"),
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                border_radius=4,
                child=Padding(
                    padding=20,
                    child=Container(width=200, height=80, color=Color.from_hex("#409EFF"), border_radius=4),
                ),
            ),
            SizedBox(height=5),
            Text(text="padding=20，蓝色方块四周各有 20px 内边距", type="info", font_size=12),
            SizedBox(height=30),
            Text(text="2  分别设置四边", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="padding=(left, top, right, bottom) 分别设置", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                color=Color.from_hex("#F0F0F0"),
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                border_radius=4,
                child=Padding(
                    padding=(10, 20, 30, 40),
                    child=Container(width=200, height=60, color=Color.from_hex("#67C23A"), border_radius=4),
                ),
            ),
            SizedBox(height=5),
            Text(text="padding=(10, 20, 30, 40) 上下内边距更大", type="info", font_size=12),
            SizedBox(height=30),
            Text(text="3  不同内边距对比", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="内边距大小对比效果", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="padding=5", font_size=12),
                            SizedBox(height=5),
                            Container(
                                color=Color.from_hex("#F0F0F0"),
                                border_color=Color.from_hex("#DCDFE6"),
                                border_width=1,
                                border_radius=4,
                                child=Padding(
                                    padding=5,
                                    child=Container(width=60, height=40, color=Color.from_hex("#409EFF"), border_radius=4),
                                ),
                            ),
                        ],
                        spacing=0,
                        cross_axis_align="center",
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="padding=15", font_size=12),
                            SizedBox(height=5),
                            Container(
                                color=Color.from_hex("#F0F0F0"),
                                border_color=Color.from_hex("#DCDFE6"),
                                border_width=1,
                                border_radius=4,
                                child=Padding(
                                    padding=15,
                                    child=Container(width=60, height=40, color=Color.from_hex("#67C23A"), border_radius=4),
                                ),
                            ),
                        ],
                        spacing=0,
                        cross_axis_align="center",
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="padding=25", font_size=12),
                            SizedBox(height=5),
                            Container(
                                color=Color.from_hex("#F0F0F0"),
                                border_color=Color.from_hex("#DCDFE6"),
                                border_width=1,
                                border_radius=4,
                                child=Padding(
                                    padding=25,
                                    child=Container(width=60, height=40, color=Color.from_hex("#E6A23C"), border_radius=4),
                                ),
                            ),
                        ],
                        spacing=0,
                        cross_axis_align="center",
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="4  嵌套使用", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Padding 可以嵌套使用实现多层间距", type="info", font_size=12),
            SizedBox(height=15),
            Padding(
                padding=15,
                child=Container(
                    color=Color.from_hex("#F0F0F0"),
                    border_color=Color.from_hex("#DCDFE6"),
                    border_width=1,
                    border_radius=4,
                    child=Padding(
                        padding=15,
                        child=Container(
                            color=Color.from_hex("#E8F4FD"),
                            border_color=Color.from_hex("#409EFF"),
                            border_width=1,
                            border_radius=4,
                            child=Padding(
                                padding=15,
                                child=Text(text="多层 Padding 嵌套", font_size=14),
                            ),
                        ),
                    ),
                ),
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Padding 内边距容器组件完整演示",
        width=800,
        height=750,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Padding 内边距容器组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 统一内边距")
    print("  2. 分别设置四边")
    print("  3. 不同内边距对比")
    print("  4. 嵌套使用")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
