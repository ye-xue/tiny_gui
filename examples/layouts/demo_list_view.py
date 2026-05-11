#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ListView 列表布局组件完整功能演示
展示普通模式、虚拟滚动模式、滚动效果等
"""
from tiny_gui.ui import Window, Column, Row, Text, ListView, Container, Button, SizedBox, Divider
from tiny_gui.ui.enums import ScrollDirection, ScrollbarMode


def create_demo_window():
    content = Column(
        children=[
            Text(text="ListView 列表布局组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示普通模式、虚拟滚动模式等效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  普通列表模式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="传入 children 列表，所有组件全部创建", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=250, color="#F0F0F0", border_radius=4, border_color="#DCDFE6", border_width=1,
                child=ListView(
                    padding=10,
                    children=[
                        Container(height=40, color="#409EFF", border_radius=4,
                                  child=CenterText("第 1 项")),
                        SizedBox(height=8),
                        Container(height=40, color="#67C23A", border_radius=4,
                                  child=CenterText("第 2 项")),
                        SizedBox(height=8),
                        Container(height=40, color="#E6A23C", border_radius=4,
                                  child=CenterText("第 3 项")),
                        SizedBox(height=8),
                        Container(height=40, color="#409EFF", border_radius=4,
                                  child=CenterText("第 4 项")),
                        SizedBox(height=8),
                        Container(height=40, color="#67C23A", border_radius=4,
                                  child=CenterText("第 5 项")),
                    ],
                ),
            ),
            SizedBox(height=5),
            Text(text="可滚动的列表，包含 5 个彩色项", type="info", font_size=12),
            SizedBox(height=30),

            Text(text="2  虚拟滚动模式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="item_count + item_builder 实现虚拟滚动，高效渲染", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=250, color="#F0F0F0", border_radius=4, border_color="#DCDFE6", border_width=1,
                child=ListView(
                    padding=10,
                    item_count=50,
                    estimated_item_height=48,
                    item_builder=lambda i: Container(
                        height=40, color="#409EFF" if i % 2 == 0 else "#67C23A",
                        border_radius=4,
                        child=CenterText(f"虚拟项 {i + 1}"),
                    ),
                ),
            ),
            SizedBox(height=5),
            Text(text="50 项数据，仅渲染可见区域，滚动流畅", type="info", font_size=12),
            SizedBox(height=30),

            Text(text="3  不同滚动条模式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="scrollbar_mode 控制滚动条显示方式", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=150, color="#F0F0F0", border_radius=4, border_color="#DCDFE6", border_width=1,
                child=ListView(
                    padding=10,
                    children=[
                        Container(height=40, color="#E6A23C", border_radius=4,
                                  child=CenterText(f"模式: ThumbOnly")) for _ in range(5)
                    ],
                    scrollbar_mode=ScrollbarMode.THUMB_ONLY,
                ),
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="ListView 列表布局组件完整演示",
        width=800,
        height=750,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


def CenterText(text):
    from tiny_gui.ui import Center
    return Center(child=Text(text=text, type="info", font_size=12))


if __name__ == "__main__":
    print("=" * 70)
    print("ListView 列表布局组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 普通列表模式")
    print("  2. 虚拟滚动模式")
    print("  3. 不同滚动条模式")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
