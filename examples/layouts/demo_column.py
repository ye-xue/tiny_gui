#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Column 垂直布局组件完整功能演示
展示垂直排列、主轴对齐、交叉轴对齐、间距等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox, Container, Divider, ListView
from tiny_gui.ui.enums import MainAxisAlignment, CrossAxisAlignment, MainAxisSize


def create_demo_window():
    content = Column(
        children=[
            Text(text="Column 垂直布局组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示垂直排列、主轴对齐、交叉轴对齐等效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础垂直排列", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="子组件从上到下垂直排列", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=10, color="#F0F0F0", border_radius=4,
                child=Column(
                    children=[
                        Container(width=200, height=30, color="#409EFF", border_radius=4),
                        SizedBox(height=8),
                        Container(width=200, height=30, color="#67C23A", border_radius=4),
                        SizedBox(height=8),
                        Container(width=200, height=30, color="#E6A23C", border_radius=4),
                    ],
                ),
            ),
            SizedBox(height=30),

            Text(text="2  主轴对齐方式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="main_axis_align 控制垂直方向对齐", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="MainAxisAlignment.START（默认）", font_size=12),
                    SizedBox(height=5),
                    Container(
                        padding=10, color="#F0F0F0", border_radius=4,
                        child=Column(
                            children=[
                                Container(width=150, height=30, color="#409EFF", border_radius=4),
                                Container(width=150, height=30, color="#67C23A", border_radius=4),
                                Container(width=150, height=30, color="#E6A23C", border_radius=4),
                            ],
                            main_axis_align=MainAxisAlignment.START,
                            main_axis_size=MainAxisSize.MAX,
                        ),
                    ),
                    SizedBox(height=10),
                    Text(text="MainAxisAlignment.CENTER", font_size=12),
                    SizedBox(height=5),
                    Container(
                        padding=10, color="#F0F0F0", border_radius=4,
                        child=Column(
                            children=[
                                Container(width=150, height=30, color="#409EFF", border_radius=4),
                                Container(width=150, height=30, color="#67C23A", border_radius=4),
                                Container(width=150, height=30, color="#E6A23C", border_radius=4),
                            ],
                            main_axis_align=MainAxisAlignment.CENTER,
                            main_axis_size=MainAxisSize.MAX,
                        ),
                    ),
                    SizedBox(height=10),
                    Text(text="MainAxisAlignment.END", font_size=12),
                    SizedBox(height=5),
                    Container(
                        padding=10, color="#F0F0F0", border_radius=4,
                        child=Column(
                            children=[
                                Container(width=150, height=30, color="#409EFF", border_radius=4),
                                Container(width=150, height=30, color="#67C23A", border_radius=4),
                                Container(width=150, height=30, color="#E6A23C", border_radius=4),
                            ],
                            main_axis_align=MainAxisAlignment.END,
                            main_axis_size=MainAxisSize.MAX,
                        ),
                    ),
                    SizedBox(height=10),
                    Text(text="MainAxisAlignment.SPACE_BETWEEN", font_size=12),
                    SizedBox(height=5),
                    Container(
                        padding=10, color="#F0F0F0", border_radius=4,
                        child=Column(
                            children=[
                                Container(width=150, height=30, color="#409EFF", border_radius=4),
                                Container(width=150, height=30, color="#67C23A", border_radius=4),
                                Container(width=150, height=30, color="#E6A23C", border_radius=4),
                            ],
                            main_axis_align=MainAxisAlignment.SPACE_BETWEEN,
                            main_axis_size=MainAxisSize.MAX,
                        ),
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            Text(text="3  交叉轴对齐", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="cross_axis_align 控制水平方向对齐", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="CrossAxisAlignment.START（左对齐）", font_size=12),
                    SizedBox(height=5),
                    Container(
                        padding=10, color="#F0F0F0", border_radius=4,
                        child=Column(
                            children=[
                                Container(width=150, height=30, color="#409EFF", border_radius=4),
                                Container(width=100, height=30, color="#67C23A", border_radius=4),
                                Container(width=180, height=30, color="#E6A23C", border_radius=4),
                            ],
                            cross_axis_align=CrossAxisAlignment.START,
                        ),
                    ),
                    SizedBox(height=10),
                    Text(text="CrossAxisAlignment.CENTER（居中）", font_size=12),
                    SizedBox(height=5),
                    Container(
                        padding=10, color="#F0F0F0", border_radius=4,
                        child=Column(
                            children=[
                                Container(width=150, height=30, color="#409EFF", border_radius=4),
                                Container(width=100, height=30, color="#67C23A", border_radius=4),
                                Container(width=180, height=30, color="#E6A23C", border_radius=4),
                            ],
                            cross_axis_align=CrossAxisAlignment.CENTER,
                        ),
                    ),
                    SizedBox(height=10),
                    Text(text="CrossAxisAlignment.END（右对齐）", font_size=12),
                    SizedBox(height=5),
                    Container(
                        padding=10, color="#F0F0F0", border_radius=4,
                        child=Column(
                            children=[
                                Container(width=150, height=30, color="#409EFF", border_radius=4),
                                Container(width=100, height=30, color="#67C23A", border_radius=4),
                                Container(width=180, height=30, color="#E6A23C", border_radius=4),
                            ],
                            cross_axis_align=CrossAxisAlignment.END,
                        ),
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            Text(text="4  间距控制", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 spacing 控制子组件间距", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=10, color="#F0F0F0", border_radius=4,
                child=Column(
                    children=[
                        Container(width=150, height=25, color="#409EFF", border_radius=4),
                        Container(width=150, height=25, color="#67C23A", border_radius=4),
                        Container(width=150, height=25, color="#E6A23C", border_radius=4),
                    ],
                    spacing=20,
                ),
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="Column 垂直布局组件完整演示",
        width=800,
        height=1000,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Column 垂直布局组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础垂直排列")
    print("  2. 主轴对齐方式")
    print("  3. 交叉轴对齐")
    print("  4. 间距控制")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
