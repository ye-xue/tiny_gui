#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ListView 列表布局组件完整功能演示

演示内容：
1. 普通列表模式 - children 列表
2. 虚拟滚动模式 - item_count + item_builder
3. 滚动条模式 - scrollbar_mode
4. 间距控制 - spacing
5. 内边距 - padding
6. 水平滚动 - scroll_direction=HORIZONTAL
7. 滚动物理效果 - physics
8. estimated_item_height - 虚拟滚动估算高度
"""
from tiny_gui.ui import Window, Column, Row, Text, ListView, Container, Button, SizedBox, Divider
from tiny_gui.ui.enums import ScrollDirection, ScrollbarMode, ScrollPhysics


def CenterText(text):
    from tiny_gui.ui import Center
    return Center(child=Text(text=text, type="info", font_size=12))


def create_demo_window():
    content = Column(
        children=[
            Text(text="ListView 列表布局组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示普通模式、虚拟滚动、水平滚动、滚动物理效果等", type="info", font_size=14),
            SizedBox(height=30),

            # ===== 1. 普通列表模式 =====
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

            # ===== 2. 虚拟滚动模式 =====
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

            # ===== 3. 滚动条模式 =====
            Text(text="3  滚动条模式 (scrollbar_mode)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="scrollbar_mode 控制滚动条显示方式", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="THUMB_ONLY（默认）", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=150, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=10,
                                    children=[
                                        Container(height=40, color="#E6A23C", border_radius=4,
                                                  child=CenterText(f"项 {_+1}")) for _ in range(5)
                                    ],
                                    scrollbar_mode=ScrollbarMode.THUMB_ONLY,
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="FULL", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=150, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=10,
                                    children=[
                                        Container(height=40, color="#409EFF", border_radius=4,
                                                  child=CenterText(f"项 {_+1}")) for _ in range(5)
                                    ],
                                    scrollbar_mode=ScrollbarMode.ALWAYS,
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                ],
            ),
            SizedBox(height=30),

            # ===== 4. 间距控制 =====
            Text(text="4  间距控制 (spacing)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="spacing 控制子组件之间的间距，无需手动 SizedBox", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="spacing=0", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=180, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=10, spacing=0,
                                    children=[
                                        Container(height=40, color="#409EFF", border_radius=4,
                                                  child=CenterText("无间距")),
                                        Container(height=40, color="#67C23A", border_radius=4,
                                                  child=CenterText("无间距")),
                                        Container(height=40, color="#E6A23C", border_radius=4,
                                                  child=CenterText("无间距")),
                                    ],
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="spacing=10", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=180, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=10, spacing=10,
                                    children=[
                                        Container(height=40, color="#409EFF", border_radius=4,
                                                  child=CenterText("间距10")),
                                        Container(height=40, color="#67C23A", border_radius=4,
                                                  child=CenterText("间距10")),
                                        Container(height=40, color="#E6A23C", border_radius=4,
                                                  child=CenterText("间距10")),
                                    ],
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                ],
            ),
            SizedBox(height=30),

            # ===== 5. 内边距 =====
            Text(text="5  内边距 (padding)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="padding 控制列表内容区域与边界的距离", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="padding=0", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=150, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=0, spacing=5,
                                    children=[
                                        Container(height=35, color="#409EFF", border_radius=4,
                                                  child=CenterText("无内边距")),
                                        Container(height=35, color="#67C23A", border_radius=4,
                                                  child=CenterText("无内边距")),
                                        Container(height=35, color="#E6A23C", border_radius=4,
                                                  child=CenterText("无内边距")),
                                    ],
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="padding=20", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=150, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=20, spacing=5,
                                    children=[
                                        Container(height=35, color="#409EFF", border_radius=4,
                                                  child=CenterText("内边距20")),
                                        Container(height=35, color="#67C23A", border_radius=4,
                                                  child=CenterText("内边距20")),
                                        Container(height=35, color="#E6A23C", border_radius=4,
                                                  child=CenterText("内边距20")),
                                    ],
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                ],
            ),
            SizedBox(height=30),

            # ===== 6. 水平滚动 =====
            Text(text="6  水平滚动 (scroll_direction)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="scroll_direction=HORIZONTAL 实现水平滚动列表", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=80, color="#F0F0F0", border_radius=4, border_color="#DCDFE6", border_width=1,
                child=ListView(
                    padding=10, spacing=10,
                    scroll_direction=ScrollDirection.HORIZONTAL,
                    children=[
                        Container(width=100, height=50, color="#409EFF", border_radius=4,
                                  child=CenterText("卡片 1")),
                        Container(width=100, height=50, color="#67C23A", border_radius=4,
                                  child=CenterText("卡片 2")),
                        Container(width=100, height=50, color="#E6A23C", border_radius=4,
                                  child=CenterText("卡片 3")),
                        Container(width=100, height=50, color="#F56C6C", border_radius=4,
                                  child=CenterText("卡片 4")),
                        Container(width=100, height=50, color="#909399", border_radius=4,
                                  child=CenterText("卡片 5")),
                        Container(width=100, height=50, color="#409EFF", border_radius=4,
                                  child=CenterText("卡片 6")),
                        Container(width=100, height=50, color="#67C23A", border_radius=4,
                                  child=CenterText("卡片 7")),
                    ],
                ),
            ),
            SizedBox(height=5),
            Text(text="水平方向可滚动，适用于横向卡片列表、图片轮播等场景", type="info", font_size=12),
            SizedBox(height=30),

            # ===== 7. 滚动物理效果 =====
            Text(text="7  滚动物理效果 (physics)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="physics 控制滚动到边界时的行为", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="CLAMPING（默认）", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=150, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=10, spacing=5,
                                    physics=ScrollPhysics.CLAMPING,
                                    children=[
                                        Container(height=35, color="#409EFF", border_radius=4,
                                                  child=CenterText(f"Clamping {_+1}")) for _ in range(5)
                                    ],
                                ),
                            ),
                            SizedBox(height=5),
                            Text(text="到边界即停止", type="info", font_size=11),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="BOUNCING", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=150, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=10, spacing=5,
                                    physics=ScrollPhysics.CLAMPING,
                                    children=[
                                        Container(height=35, color="#67C23A", border_radius=4,
                                                  child=CenterText(f"Bouncing {_+1}")) for _ in range(5)
                                    ],
                                ),
                            ),
                            SizedBox(height=5),
                            Text(text="到边界有回弹效果", type="info", font_size=11),
                        ],
                        spacing=0,
                    ),
                ],
            ),
            SizedBox(height=30),

            # ===== 8. estimated_item_height =====
            Text(text="8  虚拟滚动估算高度 (estimated_item_height)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="虚拟滚动模式下，estimated_item_height 影响滚动条比例和预渲染数量", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="estimated_item_height=30", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=180, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=10,
                                    item_count=100,
                                    estimated_item_height=30,
                                    item_builder=lambda i: Container(
                                        height=40, color="#409EFF" if i % 2 == 0 else "#67C23A",
                                        border_radius=4,
                                        child=CenterText(f"项 {i+1}"),
                                    ),
                                ),
                            ),
                            SizedBox(height=5),
                            Text(text="估算偏小，滚动条偏长", type="info", font_size=11),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="estimated_item_height=60", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=180, width=200, color="#F0F0F0", border_radius=4,
                                border_color="#DCDFE6", border_width=1,
                                child=ListView(
                                    padding=10,
                                    item_count=100,
                                    estimated_item_height=60,
                                    item_builder=lambda i: Container(
                                        height=40, color="#E6A23C" if i % 2 == 0 else "#F56C6C",
                                        border_radius=4,
                                        child=CenterText(f"项 {i+1}"),
                                    ),
                                ),
                            ),
                            SizedBox(height=5),
                            Text(text="估算偏大，滚动条偏短", type="info", font_size=11),
                        ],
                        spacing=0,
                    ),
                ],
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="ListView 列表布局组件完整演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("ListView 列表布局组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 普通列表模式")
    print("  2. 虚拟滚动模式")
    print("  3. 滚动条模式 (scrollbar_mode)")
    print("  4. 间距控制 (spacing)")
    print("  5. 内边距 (padding)")
    print("  6. 水平滚动 (scroll_direction)")
    print("  7. 滚动物理效果 (physics)")
    print("  8. 虚拟滚动估算高度 (estimated_item_height)")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
