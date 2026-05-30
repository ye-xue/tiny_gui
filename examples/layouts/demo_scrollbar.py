#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Scrollbar 滚动条组件完整功能演示
展示所有滚动条模式（ALWAYS / AUTO / HOVER / THUMB_ONLY / NEVER）和方向（垂直/水平）
"""

from tiny_gui.ui import Window, Column, Row, Text, SizedBox, Divider, ListView, Container
from tiny_gui.ui.enums import ScrollbarMode, ScrollDirection


def create_test_items(count=30):
    items = []
    for i in range(1, count + 1):
        items.append(
            Container(
                child=Text(text=f"列表项 {i} - 这是第 {i} 个测试项目", font_size=14),
                padding=10
            )
        )
    return items


def create_mode_demo(mode: str, title: str, description: str):
    return Column(
        children=[
            Text(text=title, font_size=16, bold=True),
            SizedBox(height=5),
            Text(text=description, type="info", font_size=12),
            SizedBox(height=10),
            Container(
                child=ListView(
                    children=create_test_items(30),
                    scrollbar_mode=mode,
                    scroll_direction='vertical',
                    padding=10
                ),
                width=300,
                height=200
            ),
        ]
    )


def create_vertical_modes_demo():
    return Column(
        children=[
            Text(text="1️⃣  垂直滚动条 — 五种模式对比", font_size=20, bold=True),
            SizedBox(height=5),
            Text(text="ScrollbarMode: ALWAYS | AUTO | HOVER | THUMB_ONLY | NEVER", type="info", font_size=12),
            SizedBox(height=20),

            Row(
                children=[
                    create_mode_demo(
                        ScrollbarMode.ALWAYS,
                        "ALWAYS",
                        "始终显示滑块和轨道"
                    ),
                    SizedBox(width=15),
                    create_mode_demo(
                        ScrollbarMode.AUTO,
                        "AUTO",
                        "滚动时显示，停止后淡出"
                    ),
                    SizedBox(width=15),
                    create_mode_demo(
                        ScrollbarMode.HOVER,
                        "HOVER",
                        "悬停时显示，离开后隐藏"
                    ),
                ]
            ),

            SizedBox(height=20),

            Row(
                children=[
                    create_mode_demo(
                        ScrollbarMode.THUMB_ONLY,
                        "THUMB_ONLY",
                        "只显示滑块，无轨道（默认）"
                    ),
                    SizedBox(width=15),
                    create_mode_demo(
                        ScrollbarMode.NEVER,
                        "NEVER",
                        "完全不显示滚动条"
                    ),
                ]
            ),

            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),
        ]
    )


def create_horizontal_items():
    return Row(
        children=[
            Container(
                child=Text(text=f"卡片 {i}", font_size=16, bold=True),
                width=150,
                height=100,
                padding=10
            )
            for i in range(1, 21)
        ],
        spacing=10,
        padding=0
    )

def create_horizontal_modes_demo():
    return Column(
        children=[
            Text(text="2️⃣  水平滚动条 — 三种模式对比", font_size=20, bold=True),
            SizedBox(height=5),
            Text(text="水平方向的滚动条同样支持所有模式", type="info", font_size=12),
            SizedBox(height=20),

            Row(
                children=[
                    Column(
                        children=[
                            Text(text="ALWAYS", font_size=14, bold=True),
                            SizedBox(height=5),
                            Text(text="始终显示", type="info", font_size=11),
                            SizedBox(height=10),
                            Container(
                                child=ListView(
                                    child=create_horizontal_items(),
                                    scrollbar_mode=ScrollbarMode.ALWAYS,
                                    scroll_direction='horizontal',
                                    padding=10
                                ),
                                width=300,
                                height=130
                            ),
                        ]
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="AUTO", font_size=14, bold=True),
                            SizedBox(height=5),
                            Text(text="滚动时显示", type="info", font_size=11),
                            SizedBox(height=10),
                            Container(
                                child=ListView(
                                    child=create_horizontal_items(),
                                    scrollbar_mode=ScrollbarMode.AUTO,
                                    scroll_direction='horizontal',
                                    padding=10
                                ),
                                width=300,
                                height=130
                            ),
                        ]
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="THUMB_ONLY", font_size=14, bold=True),
                            SizedBox(height=5),
                            Text(text="只显示滑块", type="info", font_size=11),
                            SizedBox(height=10),
                            Container(
                                child=ListView(
                                    child=create_horizontal_items(),
                                    scrollbar_mode=ScrollbarMode.THUMB_ONLY,
                                    scroll_direction='horizontal',
                                    padding=10
                                ),
                                width=300,
                                height=130
                            ),
                        ]
                    ),
                ]
            ),

            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),
        ]
    )


def create_interaction_guide():
    return Column(
        children=[
            Text(text="3️⃣  交互操作指南", font_size=20, bold=True),
            SizedBox(height=15),

            Container(
                child=Column(
                    children=[
                        Text(text="鼠标操作", font_size=14, bold=True),
                        SizedBox(height=8),
                        Text(text="• 鼠标滚轮：上下/左右滚动内容", font_size=12),
                        SizedBox(height=4),
                        Text(text="• 拖拽滑块：拖动滚动条滑块快速定位", font_size=12),
                        SizedBox(height=4),
                        Text(text="• 点击轨道：点击滚动条轨道跳转到指定位置", font_size=12),
                        SizedBox(height=4),
                        Text(text="• 悬停效果：鼠标悬停时滚动条颜色变化", font_size=12),

                        SizedBox(height=15),
                        Divider(),
                        SizedBox(height=15),

                        Text(text="模式说明", font_size=14, bold=True),
                        SizedBox(height=8),
                        Text(text="• ALWAYS：始终显示滑块和轨道，适合需要持续指示位置的场景", font_size=12),
                        SizedBox(height=4),
                        Text(text="• AUTO：滚动时显示，停止 1.5 秒后自动淡出，兼顾美观与可用性", font_size=12),
                        SizedBox(height=4),
                        Text(text="• HOVER：鼠标悬停在滚动区域时才显示，适合内容优先的界面", font_size=12),
                        SizedBox(height=4),
                        Text(text="• THUMB_ONLY：只显示滑块不显示轨道，简洁现代（默认模式）", font_size=12),
                        SizedBox(height=4),
                        Text(text="• NEVER：不显示滚动条，适合自定义滚动交互的场景", font_size=12),
                    ],
                    spacing=5
                ),
                padding=15
            ),

            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),
        ]
    )


def create_demo_window():
    content = ListView(
        children=[
            Text(text="Scrollbar 滚动条组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示所有滚动条模式（ALWAYS / AUTO / HOVER / THUMB_ONLY / NEVER）和方向", type="info", font_size=14),
            SizedBox(height=30),

            create_vertical_modes_demo(),
            create_horizontal_modes_demo(),
            create_interaction_guide(),

            SizedBox(height=20),
            Text(text="提示：尝试使用鼠标滚轮、拖拽滑块、点击轨道等方式与滚动条交互",
                 type="info", font_size=12),
            SizedBox(height=20),
        ],
        spacing=10
    )

    window = Window(
        title="Scrollbar 滚动条组件演示",
        width=1000,
        height=900,
        child=content,
    )

    return window


if __name__ == "__main__":
    window = create_demo_window()
    window.run()
