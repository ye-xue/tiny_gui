#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tabs 选项卡组件完整功能演示
展示多个标签页切换、禁用标签、自定义大小等效果
"""

from tiny_gui.ui import Window, Column, Row, Text, Tabs, TabItem, SizedBox, Divider, ListView


def create_demo_window():
    content = Column(
        children=[
            Text(text="Tabs 选项卡组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示多个标签页切换、禁用标签、自定义大小等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础选项卡", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="点击标签切换内容", type="info", font_size=12),
            SizedBox(height=15),
            Tabs(
                items=[
                    TabItem("首页", child=Text(text="首页内容区域")),
                    TabItem("设置", child=Text(text="设置内容区域")),
                    TabItem("关于", child=Text(text="关于内容区域")),
                ],
            ),
            SizedBox(height=30),
            Text(text="2  丰富内容选项卡", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="标签页内容可以是任意组件", type="info", font_size=12),
            SizedBox(height=15),
            Tabs(
                items=[
                    TabItem(
                        "个人信息",
                        child=Column(
                            children=[
                                Text(text="姓名：张三"),
                                Text(text="年龄：25"),
                                Text(text="邮箱：zhangsan@example.com"),
                            ],
                            spacing=5,
                        ),
                    ),
                    TabItem(
                        "统计信息",
                        child=Column(
                            children=[
                                Text(text="访问量：1,234"),
                                Text(text="下载量：567"),
                                Text(text="活跃度：89%"),
                            ],
                            spacing=5,
                        ),
                    ),
                ],
            ),
            SizedBox(height=30),
            Text(text="3  禁用标签", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="disabled=True 禁用标签点击", type="info", font_size=12),
            SizedBox(height=15),
            Tabs(
                items=[
                    TabItem("可用标签", child=Text(text="这个标签可用")),
                    TabItem("禁用标签", child=Text(text="这个标签不可用"), disabled=True),
                    TabItem("另一个可用", child=Text(text="这个标签也可用")),
                ],
            ),
            SizedBox(height=30),
            Text(text="4  不同尺寸", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="使用 tab_height 和 font_size 参数调整尺寸", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="小尺寸 (Small)"),
                    SizedBox(height=8),
                    Tabs(
                        items=[
                            TabItem("标签 A", child=Text(text="内容 A")),
                            TabItem("标签 B", child=Text(text="内容 B")),
                            TabItem("标签 C", child=Text(text="内容 C")),
                        ],
                        tab_height=32,
                        font_size=12,
                    ),
                    SizedBox(height=15),
                    Text(text="默认尺寸 (Default)"),
                    SizedBox(height=8),
                    Tabs(
                        items=[
                            TabItem("标签 A", child=Text(text="内容 A")),
                            TabItem("标签 B", child=Text(text="内容 B")),
                            TabItem("标签 C", child=Text(text="内容 C")),
                        ],
                    ),
                    SizedBox(height=15),
                    Text(text="大尺寸 (Large)"),
                    SizedBox(height=8),
                    Tabs(
                        items=[
                            TabItem("标签 A", child=Text(text="内容 A")),
                            TabItem("标签 B", child=Text(text="内容 B")),
                            TabItem("标签 C", child=Text(text="内容 C")),
                        ],
                        tab_height=48,
                        font_size=16,
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Tabs 选项卡组件完整演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Tabs 选项卡组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础选项卡")
    print("  2. 丰富内容选项卡")
    print("  3. 禁用标签")
    print("  4. 不同尺寸")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
