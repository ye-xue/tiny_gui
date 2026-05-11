#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Card 卡片组件完整功能演示
展示标题、副标题、阴影、自定义内容等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Card, Button, SizedBox, Divider, ListView, Container


def create_demo_window():
    content = Column(
        children=[
            Text(text="Card 卡片组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示标题、阴影、自定义内容等效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础卡片", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="带标题和内容的简单卡片", type="info", font_size=12),
            SizedBox(height=15),
            Card(
                header="基础卡片",
                child=Text(text="这是卡片内容区域，可以放置任意组件"),
            ),
            SizedBox(height=30),

            Text(text="2  带副标题的卡片", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 sub_header 添加副标题", type="info", font_size=12),
            SizedBox(height=15),
            Card(
                header="用户信息",
                sub_header="基本信息",
                child=Column(
                    children=[
                        Text(text="姓名：张三"),
                        Text(text="年龄：25"),
                        Text(text="职业：工程师"),
                    ],
                    spacing=5,
                ),
            ),
            SizedBox(height=30),

            Text(text="3  无阴影卡片", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="shadow=False 去除阴影效果", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Card(
                        header="有阴影",
                        shadow=True,
                        child=Text(text="带阴影的卡片"),
                    ),
                    SizedBox(width=20),
                    Card(
                        header="无阴影",
                        shadow=False,
                        child=Text(text="无阴影的卡片"),
                    ),
                ]
            ),
            SizedBox(height=30),

            Text(text="4  卡片内容区域", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="卡片中可以放置任意组件", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Card(
                        header="操作卡片",
                        child=Column(
                            children=[
                                Text(text="确认执行此操作吗？"),
                                SizedBox(height=15),
                                Row(
                                    children=[
                                        Button(text="取消", type="default", plain=True),
                                        SizedBox(width=10),
                                        Button(text="确认", type="primary"),
                                    ]
                                ),
                            ],
                            spacing=0,
                        ),
                    ),
                    SizedBox(width=20),
                    Card(
                        header="统计卡片",
                        child=Column(
                            children=[
                                Text(text="今日访问", type="info", font_size=12),
                                SizedBox(height=5),
                                Text(text="1,234", font_size=28, bold=True, type="primary"),
                                SizedBox(height=5),
                                Text(text="较昨日增长 12%", type="success", font_size=12),
                            ],
                            spacing=0,
                        ),
                    ),
                ]
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="Card 卡片组件完整演示",
        width=800,
        height=700,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Card 卡片组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础卡片 - 标题和内容")
    print("  2. 带副标题的卡片")
    print("  3. 无阴影卡片")
    print("  4. 卡片内容区域 - 放置任意组件")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
