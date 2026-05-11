#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Avatar 头像组件完整功能演示
展示文字头像、尺寸、圆形/方形等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Avatar, SizedBox, Divider, ListView
from tiny_gui.ui.enums import ComponentSize


def create_demo_window():
    content = Column(
        children=[
            Text(text="Avatar 头像组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示文字头像、尺寸和样式效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础文字头像", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="显示文字首字作为头像", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Avatar(text="张三"),
                    SizedBox(width=15),
                    Avatar(text="李四", color="#67C23A"),
                    SizedBox(width=15),
                    Avatar(text="王五", color="#E6A23C"),
                    SizedBox(width=15),
                    Avatar(text="赵六", color="#F56C6C"),
                    SizedBox(width=15),
                    Avatar(text="孙七", color="#909399"),
                ]
            ),
            SizedBox(height=30),

            Text(text="2  头像尺寸", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="三种标准尺寸", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Avatar(text="S", size=ComponentSize.SMALL),
                    SizedBox(width=15),
                    Avatar(text="M", size=ComponentSize.DEFAULT),
                    SizedBox(width=15),
                    Avatar(text="L", size=ComponentSize.LARGE),
                ]
            ),
            SizedBox(height=30),

            Text(text="3  方形头像", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 circle=False 设置为方形", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Avatar(text="方", circle=False),
                    SizedBox(width=15),
                    Avatar(text="形", color="#67C23A", circle=False),
                    SizedBox(width=15),
                    Avatar(text="头", color="#E6A23C", circle=False),
                    SizedBox(width=15),
                    Avatar(text="像", color="#F56C6C", circle=False),
                ]
            ),
            SizedBox(height=30),

            Text(text="4  自定义颜色", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="自定义背景色和文字颜色", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Avatar(text="红", color="#F56C6C", text_color="#ffffff"),
                    SizedBox(width=15),
                    Avatar(text="蓝", color="#409EFF", text_color="#ffffff"),
                    SizedBox(width=15),
                    Avatar(text="绿", color="#67C23A", text_color="#ffffff"),
                    SizedBox(width=15),
                    Avatar(text="紫", color="#9B59B6", text_color="#ffffff"),
                ]
            ),
            SizedBox(height=30),

            Text(text="5  组合展示", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="不同尺寸和样式的组合", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Avatar(text="U", size=ComponentSize.SMALL, color="#409EFF"),
                    SizedBox(width=10),
                    Avatar(text="S", size=ComponentSize.SMALL, color="#67C23A", circle=False),
                    SizedBox(width=10),
                    Avatar(text="E", size=ComponentSize.DEFAULT, color="#E6A23C"),
                    SizedBox(width=10),
                    Avatar(text="R", size=ComponentSize.DEFAULT, color="#F56C6C", circle=False),
                    SizedBox(width=10),
                    Avatar(text="小", size=ComponentSize.LARGE, color="#909399"),
                    SizedBox(width=10),
                    Avatar(text="大", size=ComponentSize.LARGE, color="#9B59B6", circle=False),
                ]
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="Avatar 头像组件完整演示",
        width=800,
        height=700,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Avatar 头像组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础文字头像 - 显示文字首字")
    print("  2. 头像尺寸 - 三种标准尺寸")
    print("  3. 方形头像 - 非圆形模式")
    print("  4. 自定义颜色 - 背景色和文字颜色")
    print("  5. 组合展示 - 不同样式组合")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
