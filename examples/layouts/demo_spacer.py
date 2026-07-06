#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Spacer 弹性间距组件完整功能演示
展示在 Row/Column 中占据弹性空间、flex 比例等效果
"""

from tiny_gui.ui import Window, Column, Row, Text, Spacer, Container, Button, SizedBox, Divider, ListView
from tiny_gui.core import Color


def create_demo_window():
    content = Column(
        children=[
            Text(text="Spacer 弹性间距组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示在 Row/Column 中占据弹性空间、flex 比例等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  Spacer 基本使用", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="在 Row 中 Spacer 占据剩余空间，将按钮推到右侧", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Row(
                    children=[
                        Container(width=60, height=40, color=Color.from_hex("#409EFF"), border_radius=4),
                        Spacer(),
                        Container(width=80, height=40, color=Color.from_hex("#67C23A"), border_radius=4),
                    ],
                ),
            ),
            SizedBox(height=10),
            Text(text="左侧固定，Spacer 占据中间，右侧固定", type="info", font_size=12),
            SizedBox(height=30),
            Text(text="2  多个 Spacer 比例分配", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 flex 控制多个 Spacer 的比例", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Row(
                    children=[
                        Container(width=50, height=40, color=Color.from_hex("#409EFF"), border_radius=4),
                        Spacer(flex=1),
                        Container(width=50, height=40, color=Color.from_hex("#67C23A"), border_radius=4),
                        Spacer(flex=2),
                        Container(width=50, height=40, color=Color.from_hex("#E6A23C"), border_radius=4),
                    ],
                ),
            ),
            SizedBox(height=10),
            Text(text="flex 比例 1:2，中间两个 Spacer 按比例分配空间", type="info", font_size=12),
            SizedBox(height=30),
            Text(text="3  Spacer 在 Column 中使用", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Column 中使用 Spacer 实现垂直弹性", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=200,
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Column(
                    children=[
                        Container(height=40, color=Color.from_hex("#409EFF"), border_radius=4),
                        Spacer(),
                        Container(height=40, color=Color.from_hex("#67C23A"), border_radius=4),
                        Spacer(flex=2),
                        Container(height=40, color=Color.from_hex("#E6A23C"), border_radius=4),
                    ],
                    main_axis_size="max",
                ),
            ),
            SizedBox(height=10),
            Text(text="三个容器之间有两个 Spacer，比例 1:2", type="info", font_size=12),
            SizedBox(height=30),
            Text(text="4  实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="工具栏中 Spacer 分隔左右两组按钮", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Row(
                    children=[
                        Container(width=40, height=40, color=Color.from_hex("#409EFF"), border_radius=4),
                        SizedBox(width=10),
                        Container(width=40, height=40, color=Color.from_hex("#409EFF"), border_radius=4),
                        Spacer(),
                        Container(width=60, height=40, color=Color.from_hex("#F56C6C"), border_radius=4),
                        SizedBox(width=10),
                        Container(width=60, height=40, color=Color.from_hex("#67C23A"), border_radius=4),
                    ],
                ),
            ),
            SizedBox(height=10),
            Text(text="左侧工具按钮组，右侧操作按钮组，Spacer 自动分隔", type="info", font_size=12),
            SizedBox(height=30),
            # ===== 5. Spacer min_size =====
            Text(text="5  Spacer 最小尺寸 (min_size)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="min_size 设置 Spacer 的最小尺寸，当剩余空间不足时保留该尺寸", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Row(
                    children=[
                        Container(width=50, height=40, color=Color.from_hex("#409EFF"), border_radius=4),
                        Spacer(min_size=30),
                        Container(width=50, height=40, color=Color.from_hex("#67C23A"), border_radius=4),
                        Spacer(min_size=30),
                        Container(width=50, height=40, color=Color.from_hex("#E6A23C"), border_radius=4),
                    ],
                ),
            ),
            SizedBox(height=10),
            Text(text="两个 Spacer 各保留至少 30px 最小宽度，即使容器很窄也不会消失", type="info", font_size=12),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Spacer 弹性间距组件完整演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Spacer 弹性间距组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. Spacer 基本使用")
    print("  2. 多个 Spacer 比例分配")
    print("  3. Spacer 在 Column 中使用")
    print("  4. 实际应用场景")
    print("  5. Spacer 最小尺寸 (min_size)")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
