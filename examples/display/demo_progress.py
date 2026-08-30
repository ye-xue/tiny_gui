#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Progress 进度条组件完整功能演示
展示线性进度条、环形进度条、不确定进度、自定义颜色等效果
"""

from tiny_gui.core import Color
from tiny_gui.ui import Column, ComponentSize, ListView, Progress, Row, SizedBox, Text, Window


def create_demo_window():
    content = Column(
        children=[
            Text(text="Progress 进度条组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示线性进度条、环形进度条、自定义颜色等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础线性进度条", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="显示百分比进度", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="完成度 0%"),
                    Progress(value=0),
                    SizedBox(height=10),
                    Text(text="完成度 25%"),
                    Progress(value=25),
                    SizedBox(height=10),
                    Text(text="完成度 50%"),
                    Progress(value=50),
                    SizedBox(height=10),
                    Text(text="完成度 75%"),
                    Progress(value=75),
                    SizedBox(height=10),
                    Text(text="完成度 100%"),
                    Progress(value=100),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="2  带百分比文字的进度条", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="show_text=True 显示百分比文字", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Progress(value=30, show_text=True),
                    SizedBox(height=10),
                    Progress(value=60, show_text=True),
                    SizedBox(height=10),
                    Progress(value=90, show_text=True),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="3  不同尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（progress_bar_height/progress_circle_size）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="Small (size=small)", font_size=12),
                    Progress(value=50, size="small"),
                    SizedBox(height=10),
                    Text(text="Default（默认档）", font_size=12),
                    Progress(value=50),
                    SizedBox(height=10),
                    Text(text="Large (size=large)", font_size=12),
                    Progress(value=50, size=ComponentSize.LARGE),
                    SizedBox(height=10),
                    Text(text="Large + bar_height=14（具体值覆盖）", font_size=12),
                    Progress(value=50, size="large", bar_height=14),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="4  自定义颜色", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 color 和 track_color 自定义颜色", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Progress(value=60, color=Color.from_hex("#409EFF"), show_text=True),
                    SizedBox(height=10),
                    Progress(value=60, color=Color.from_hex("#67C23A"), show_text=True),
                    SizedBox(height=10),
                    Progress(value=60, color=Color.from_hex("#E6A23C"), show_text=True),
                    SizedBox(height=10),
                    Progress(value=60, color=Color.from_hex("#F56C6C"), show_text=True),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="5  环形进度条", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="circle=True 切换为环形模式", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Progress(value=25, circle=True, show_text=True),
                    SizedBox(width=20),
                    Progress(value=50, circle=True, show_text=True),
                    SizedBox(width=20),
                    Progress(value=75, circle=True, show_text=True),
                    SizedBox(width=20),
                    Progress(value=100, circle=True, show_text=True),
                ]
            ),
            SizedBox(height=30),
            Text(text="6  环形进度条 - 不同尺寸和颜色", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="size 三档联动环形尺寸；circle_size 具体值优先于 size", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Progress(value=60, circle=True, show_text=True, size="small", color=Color.from_hex("#409EFF")),
                    SizedBox(width=20),
                    Progress(value=60, circle=True, show_text=True, color=Color.from_hex("#67C23A")),
                    SizedBox(width=20),
                    Progress(value=60, circle=True, show_text=True, size="large", color=Color.from_hex("#E6A23C")),
                ]
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Progress 进度条组件完整演示",
        width=800,
        height=1000,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Progress 进度条组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础线性进度条 - 不同百分比")
    print("  2. 带百分比文字的进度条")
    print("  3. 不同尺寸的进度条")
    print("  4. 自定义颜色")
    print("  5. 环形进度条")
    print("  6. 环形进度条 - 尺寸和颜色")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
