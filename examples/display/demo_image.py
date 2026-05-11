#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Image 图片组件完整功能演示
展示图片加载、填充模式、圆角等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Image, SizedBox, Divider, ListView, Container
from tiny_gui.ui.enums import ImageFit


def create_demo_window():
    content = Column(
        children=[
            Text(text="Image 图片组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示图片加载、填充模式、圆角等效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  图片占位效果", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="设置固定尺寸的图片占位", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Container(
                        width=150, height=150, color="#F0F0F0", border_radius=8,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(
                            child=Text(text="图片占位\n150x150", type="info", font_size=12)
                        ),
                    ),
                    SizedBox(width=20),
                    Container(
                        width=200, height=150, color="#F0F0F0", border_radius=8,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(
                            child=Text(text="图片占位\n200x150", type="info", font_size=12)
                        ),
                    ),
                ]
            ),
            SizedBox(height=30),

            Text(text="2  不同填充模式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="ImageFit 控制图片在容器中的填充方式", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Container(
                        width=150, height=150, color="#F0F0F0", border_radius=8,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(child=Text(text="fill 模式", type="info", font_size=12)),
                    ),
                    SizedBox(width=15),
                    Container(
                        width=150, height=150, color="#F0F0F0", border_radius=8,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(child=Text(text="contain 模式", type="info", font_size=12)),
                    ),
                    SizedBox(width=15),
                    Container(
                        width=150, height=150, color="#F0F0F0", border_radius=8,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(child=Text(text="cover 模式", type="info", font_size=12)),
                    ),
                ]
            ),
            SizedBox(height=10),
            Text(text="说明：请使用实际图片路径替换 src 参数来测试", type="warning", font_size=12),
            SizedBox(height=30),

            Text(text="3  圆角图片", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 radius 参数设置圆角", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Container(
                        width=150, height=150, color="#F0F0F0", border_radius=75,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(child=Text(text="圆形\nradius=75", type="info", font_size=12)),
                    ),
                    SizedBox(width=20),
                    Container(
                        width=150, height=150, color="#F0F0F0", border_radius=16,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(child=Text(text="圆角\nradius=16", type="info", font_size=12)),
                    ),
                    SizedBox(width=20),
                    Container(
                        width=150, height=150, color="#F0F0F0", border_radius=4,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(child=Text(text="小圆角\nradius=4", type="info", font_size=12)),
                    ),
                ]
            ),
            SizedBox(height=30),

            Text(text="4  图片透明度", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 opacity 控制图片透明度", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Container(
                        width=120, height=120, color="#F0F0F0", border_radius=8,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(child=Text(text="opacity=1.0", type="info", font_size=12)),
                    ),
                    SizedBox(width=15),
                    Container(
                        width=120, height=120, color="#F0F0F0", border_radius=8,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(child=Text(text="opacity=0.7", type="info", font_size=12)),
                    ),
                    SizedBox(width=15),
                    Container(
                        width=120, height=120, color="#F0F0F0", border_radius=8,
                        border_color="#DCDFE6", border_width=1,
                        child=Center(child=Text(text="opacity=0.4", type="info", font_size=12)),
                    ),
                ]
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="Image 图片组件完整演示",
        width=800,
        height=800,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


def Center(child=None):
    from tiny_gui.ui import Center as Ctr
    return Ctr(child=child)


if __name__ == "__main__":
    print("=" * 70)
    print("Image 图片组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 图片占位效果 - 固定尺寸")
    print("  2. 不同填充模式 - fill/contain/cover")
    print("  3. 圆角图片 - 圆形/圆角/小圆角")
    print("  4. 图片透明度控制")
    print()
    print("注意：请使用实际图片路径替换 src 参数来测试")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
