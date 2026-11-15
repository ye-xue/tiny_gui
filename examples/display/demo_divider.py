#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Divider 分割线组件完整功能演示
展示水平分割线、垂直分割线、带文字分割线等效果
"""

from tiny_gui.core import Color
from tiny_gui.ui import Column, Divider, ListView, Row, SizedBox, Text, Window
from tiny_gui.ui.enums import DividerOrientation


def create_demo_window():
    content = Column(
        children=[
            Text(text="Divider 分割线组件完整演示", font_size=24, strong=True),
            SizedBox(height=5),
            Text(text="展示水平分割线、垂直分割线、带文字分割线等效果", color="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础分割线", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="默认的水平分割线", color="info", font_size=12),
            SizedBox(height=15),
            Text(text="上方内容"),
            SizedBox(height=5),
            Divider(),
            SizedBox(height=5),
            Text(text="下方内容"),
            SizedBox(height=30),
            Text(text="2  带文字的分割线", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="通过 text 参数添加文字标签", color="info", font_size=12),
            SizedBox(height=15),
            Text(text="第一部分内容"),
            Divider(title="分割线"),
            Text(text="第二部分内容"),
            Divider(title="更多信息"),
            Text(text="第三部分内容"),
            SizedBox(height=30),
            Text(text="3  虚线分割线", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text='variant="dashed" 显示虚线效果', color="info", font_size=12),
            SizedBox(height=15),
            Text(text="上方内容"),
            Divider(variant="dashed"),
            Text(text="中间内容"),
            Divider(title="虚线带文字", variant="dashed"),
            Text(text="下方内容"),
            SizedBox(height=30),
            Text(text="4  垂直分割线", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="orientation=VERTICAL 在 Row 中使用", color="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Row(
                    children=[
                        Text(text="首页"),
                        Divider(orientation=DividerOrientation.VERTICAL),
                        Text(text="关于我们"),
                        Divider(orientation=DividerOrientation.VERTICAL),
                        Text(text="产品中心"),
                        Divider(orientation=DividerOrientation.VERTICAL),
                        Text(text="联系我们"),
                    ]
                ),
            ),
            SizedBox(height=30),
            Text(text="5  垂直分割线带文字", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="垂直分割线支持 title 参数，文字竖直排列", color="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Row(
                    children=[
                        Column(
                            children=[
                                Text(text="菜单项 1"),
                                Text(text="菜单项 2"),
                                Text(text="菜单项 3"),
                            ],
                            spacing=6,
                        ),
                        Divider(orientation=DividerOrientation.VERTICAL, title="分割"),
                        Column(
                            children=[
                                Text(text="选项 A"),
                                Text(text="选项 B"),
                                Text(text="选项 C"),
                            ],
                            spacing=6,
                        ),
                    ],
                    padding=0,
                ),
            ),
            SizedBox(height=10),
            Container(
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Row(
                    children=[
                        Column(
                            children=[
                                Text(text="功能一"),
                                Text(text="功能二"),
                                Text(text="功能三"),
                            ],
                            spacing=6,
                        ),
                        Divider(orientation=DividerOrientation.VERTICAL, title="间隔", variant="dashed"),
                        Column(
                            children=[
                                Text(text="设置 1"),
                                Text(text="设置 2"),
                                Text(text="设置 3"),
                            ],
                            spacing=6,
                        ),
                    ],
                    padding=0,
                ),
            ),
            SizedBox(height=30),
            Text(text="6  自定义分割线粗细", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="通过 line_width 控制粗细", color="info", font_size=12),
            SizedBox(height=15),
            Text(text="细分割线 (1px)"),
            Divider(line_width=1),
            SizedBox(height=5),
            Text(text="中分割线 (2px)"),
            Divider(line_width=2),
            SizedBox(height=5),
            Text(text="粗分割线 (3px)"),
            Divider(line_width=3),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Divider 分割线组件完整演示",
        width=800,
        height=800,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


def Container(padding, color=None, border_radius=0, child=None):
    from tiny_gui.ui import Container as C

    return C(padding=padding, color=color, border_radius=border_radius, child=child)


if __name__ == "__main__":
    print("=" * 70)
    print("Divider 分割线组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础分割线 - 默认水平分割线")
    print("  2. 带文字的分割线")
    print("  3. 虚线分割线")
    print("  4. 垂直分割线")
    print("  5. 垂直分割线带文字")
    print("  6. 自定义分割线粗细")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
