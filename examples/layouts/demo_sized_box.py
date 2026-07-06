#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SizedBox 固定尺寸容器组件完整功能演示
展示固定尺寸、间距使用、包裹子组件等效果
"""

from tiny_gui.ui import Window, Column, Row, Text, SizedBox, Button, Container, Divider, ListView
from tiny_gui.core import Color


def create_demo_window():
    content = Column(
        children=[
            Text(text="SizedBox 固定尺寸容器组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示固定尺寸、间距使用、包裹子组件等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  固定尺寸盒子", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 width/height 控制固定尺寸", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Container(color=Color.from_hex("#409EFF"), border_radius=4, child=SizedBox(width=60, height=60)),
                    SizedBox(width=15),
                    Container(color=Color.from_hex("#67C23A"), border_radius=4, child=SizedBox(width=80, height=50)),
                    SizedBox(width=15),
                    Container(color=Color.from_hex("#E6A23C"), border_radius=4, child=SizedBox(width=100, height=40)),
                ]
            ),
            SizedBox(height=30),
            Text(text="2  作为间距使用", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="SizedBox 作为空白间距", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Container(width=50, height=50, color=Color.from_hex("#409EFF"), border_radius=4),
                    SizedBox(width=30),
                    Container(width=50, height=50, color=Color.from_hex("#67C23A"), border_radius=4),
                    SizedBox(width=30),
                    Container(width=50, height=50, color=Color.from_hex("#E6A23C"), border_radius=4),
                ]
            ),
            SizedBox(height=5),
            Text(text="水平间距：SizedBox(width=30)", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Container(width=200, height=40, color=Color.from_hex("#409EFF"), border_radius=4),
                    SizedBox(height=20),
                    Container(width=200, height=40, color=Color.from_hex("#67C23A"), border_radius=4),
                    SizedBox(height=20),
                    Container(width=200, height=40, color=Color.from_hex("#E6A23C"), border_radius=4),
                ],
                spacing=0,
            ),
            SizedBox(height=5),
            Text(text="垂直间距：SizedBox(height=20)", type="info", font_size=12),
            SizedBox(height=30),
            Text(text="3  包裹子组件", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="SizedBox 可以包裹子组件并限制其尺寸", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    SizedBox(
                        width=120,
                        height=80,
                        child=Container(color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText("120x80")),
                    ),
                    SizedBox(width=15),
                    SizedBox(
                        width=80,
                        height=80,
                        child=Container(color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText("80x80")),
                    ),
                    SizedBox(width=15),
                    SizedBox(
                        width=100,
                        height=100,
                        child=Container(color=Color.from_hex("#E6A23C"), border_radius=4, child=CenterText("100x100")),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="4  约束 Button 尺寸", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="SizedBox 强制约束子组件（如 Button）的尺寸", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    SizedBox(
                        width=200,
                        height=48,
                        child=Button(text="200x48 宽按钮"),
                    ),
                    SizedBox(width=15),
                    SizedBox(
                        width=100,
                        height=32,
                        child=Button(text="100x32"),
                    ),
                    SizedBox(width=15),
                    SizedBox(
                        width=80,
                        height=80,
                        child=Button(text="80x80"),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="5  仅固定宽度或高度", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="只设置 width 或 height 实现单方向限制", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="仅固定宽度：SizedBox(width=300)"),
                    SizedBox(height=8),
                    SizedBox(
                        width=300,
                        child=Container(height=40, color=Color.from_hex("#409EFF"), border_radius=4),
                    ),
                    SizedBox(height=15),
                    Text(text="仅固定高度：SizedBox(height=60)"),
                    SizedBox(height=8),
                    SizedBox(
                        height=60,
                        child=Container(width=200, color=Color.from_hex("#67C23A"), border_radius=4),
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="SizedBox 固定尺寸容器组件完整演示",
        width=800,
        height=800,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


def CenterText(text):
    from tiny_gui.ui import Center

    return Center(child=Text(text=text, font_size=12, type="info"))


if __name__ == "__main__":
    print("=" * 70)
    print("SizedBox 固定尺寸容器组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 固定尺寸盒子")
    print("  2. 作为间距使用")
    print("  3. 包裹子组件")
    print("  4. 约束 Button 尺寸")
    print("  5. 仅固定宽度或高度")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
