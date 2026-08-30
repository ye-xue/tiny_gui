#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Rate 评分组件完整功能演示
展示基础评分、半星、只读、自定义数量等效果
"""

from tiny_gui.ui import Column, ComponentSize, ListView, Rate, SizedBox, Text, Window


def create_demo_window():
    content = Column(
        children=[
            Text(text="Rate 评分组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示基础评分、半星、只读、自定义数量等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础评分", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="点击星标进行评分", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="评分：3 星"),
                    Rate(value=3),
                    SizedBox(height=15),
                    Text(text="评分：4 星"),
                    Rate(value=4),
                    SizedBox(height=15),
                    Text(text="评分：0 星（未评分）"),
                    Rate(value=0),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="2  半星评分", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="allow_half=True 支持半星选择", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="评分：3.5 星"),
                    Rate(value=3.5, allow_half=True),
                    SizedBox(height=15),
                    Text(text="评分：2.5 星"),
                    Rate(value=2.5, allow_half=True),
                    SizedBox(height=15),
                    Text(text="评分：4.5 星"),
                    Rate(value=4.5, allow_half=True),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="3  只读模式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="readonly=True 仅展示不可修改", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="用户评分：4 星"),
                    Rate(value=4, readonly=True),
                    SizedBox(height=15),
                    Text(text="默认评分：3 星"),
                    Rate(value=3, readonly=True),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="4  自定义最大分值", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 max 控制星星数量", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="max=10，评分 7"),
                    Rate(value=7, max=10),
                    SizedBox(height=15),
                    Text(text="max=7，评分 5"),
                    Rate(value=5, max=7),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="5  不同尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（rate_star_size/rate_gap）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="Small (size=small)"),
                    Rate(value=3, size="small"),
                    SizedBox(height=15),
                    Text(text="Default（默认档）"),
                    Rate(value=3),
                    SizedBox(height=15),
                    Text(text="Large (size=large)"),
                    Rate(value=3, size=ComponentSize.LARGE),
                    SizedBox(height=15),
                    Text(text="Large + star_size=32（具体值覆盖）"),
                    Rate(value=3, size="large", star_size=32),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="6  禁用状态", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="enabled=False 禁用评分，无法交互且颜色淡化", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="禁用评分：3 星"),
                    Rate(value=3, enabled=False),
                    SizedBox(height=15),
                    Text(text="禁用半星评分：2.5 星"),
                    Rate(value=2.5, allow_half=True, enabled=False),
                    SizedBox(height=15),
                    Text(text="禁用 + 只读：4 星"),
                    Rate(value=4, readonly=True, enabled=False),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Rate 评分组件完整演示",
        width=800,
        height=1000,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Rate 评分组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础评分 - 点击星标")
    print("  2. 半星评分")
    print("  3. 只读模式")
    print("  4. 自定义最大分值")
    print("  5. 不同尺寸")
    print("  6. 禁用状态 - 颜色淡化、不可交互")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
