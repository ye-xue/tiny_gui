#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Popover 气泡卡片组件完整功能演示
展示点击/悬停触发、四个方向弹出、标题内容等效果
"""

from tiny_gui.ui import Window, Column, Row, Text, Popover, Button, SizedBox, Divider, ListView
from tiny_gui.ui.enums import PopoverPosition, TriggerMode


def create_demo_window():
    content = Column(
        children=[
            Text(text="Popover 气泡卡片组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示点击/悬停触发、四个方向弹出等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  四个方向", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 position 控制弹出方向", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Popover(
                        title="顶部提示",
                        content="这是顶部弹出的气泡卡片",
                        position=PopoverPosition.TOP,
                        child=Button(text="上", type="primary"),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="底部提示",
                        content="这是底部弹出的气泡卡片",
                        position=PopoverPosition.BOTTOM,
                        child=Button(text="下", type="primary"),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="左侧提示",
                        content="这是左侧弹出的气泡卡片",
                        position=PopoverPosition.LEFT,
                        child=Button(text="左", type="primary"),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="右侧提示",
                        content="这是右侧弹出的气泡卡片",
                        position=PopoverPosition.RIGHT,
                        child=Button(text="右", type="primary"),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="2  悬停触发", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="trigger=HOVER 鼠标悬停时显示", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Popover(
                        title="悬停提示",
                        content="鼠标悬停即可显示",
                        trigger=TriggerMode.HOVER,
                        child=Button(text="悬停我", type="primary", plain=True),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="长内容",
                        content="这是一段较长的气泡卡片内容，用于测试长文本的显示效果。",
                        trigger=TriggerMode.HOVER,
                        child=Button(text="悬停查看详情", type="primary", plain=True),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="3  点击触发", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="trigger=CLICK（默认）点击时切换显示", type="info", font_size=12),
            SizedBox(height=15),
            Popover(
                title="点击提示",
                content="点击按钮切换气泡的显示和隐藏",
                child=Button(text="点击我", type="primary"),
            ),
            SizedBox(height=30),
            Text(text="4  应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="气泡卡片在常见场景中的使用", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Popover(
                        title="帮助",
                        content="这里是该功能的详细说明和帮助信息。",
                        position=PopoverPosition.TOP,
                        trigger=TriggerMode.HOVER,
                        child=Button(text="❓ 帮助", type="info", only_text=True),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="操作确认",
                        content="确定要执行此操作吗？",
                        position=PopoverPosition.TOP,
                        child=Button(text="删除", type="danger", only_text=True),
                    ),
                ]
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Popover 气泡卡片组件完整演示",
        width=800,
        height=700,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Popover 气泡卡片组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 四个方向 - top/bottom/left/right")
    print("  2. 悬停触发")
    print("  3. 点击触发")
    print("  4. 应用场景")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
