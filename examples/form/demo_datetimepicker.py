#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
DateTimePicker 日期时间选择器组件完整功能演示
展示左日历 + 右时间列的组合选择、格式定制、不同尺寸等效果
"""

from tiny_gui.ui import Column, ComponentSize, DateTimePicker, ListView, Row, SizedBox, Text, Window


def create_demo_window():
    content = Column(
        children=[
            Text(text="DateTimePicker 日期时间选择器组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示日历 + 时间列组合选择、格式定制、不同尺寸等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础日期时间选择", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="点击打开面板选择；也可直接键入完整日期时间后回车（支持输入法）",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            DateTimePicker(placeholder="选择日期时间"),
            SizedBox(height=30),
            Text(text="2  带默认值的日期时间选择", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 value 设置默认值（YYYY-MM-DD HH:mm:ss）", type="info", font_size=12),
            SizedBox(height=15),
            DateTimePicker(value="2024-06-15 13:45:30"),
            SizedBox(height=30),
            Text(text="3  格式定制（format 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text='format="YYYY-MM-DD HH:mm" 不显示秒列；含 A 时显示 AM/PM 列', type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Row(
                        children=[
                            Text(text="到分钟:", font_size=12),
                            SizedBox(width=10),
                            DateTimePicker(value="2024-06-15 13:45", format="YYYY-MM-DD HH:mm"),
                        ]
                    ),
                    SizedBox(height=10),
                    Row(
                        children=[
                            Text(text="12 小时制:", font_size=12),
                            SizedBox(width=10),
                            DateTimePicker(value="2024-06-15 13:45", format="YYYY-MM-DD hh:mm A"),
                        ]
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="4  不同尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="size 三档尺寸由主题 token 驱动（height/font_size/列宽/行高）", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Row(
                        children=[
                            Text(text="Small:", font_size=12),
                            SizedBox(width=10),
                            DateTimePicker(value="2024-06-15 09:00:00", size="small"),
                        ]
                    ),
                    SizedBox(height=10),
                    Row(
                        children=[
                            Text(text="Default:"),
                            SizedBox(width=10),
                            DateTimePicker(value="2024-06-15 09:00:00"),
                        ]
                    ),
                    SizedBox(height=10),
                    Row(
                        children=[
                            Text(text="Large:"),
                            SizedBox(width=10),
                            DateTimePicker(value="2024-06-15 09:00:00", size=ComponentSize.LARGE),
                        ]
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="5  实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="活动开始时间 / 定时任务 / 预约时间", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="活动开始：", font_size=14, bold=True),
                    SizedBox(height=8),
                    DateTimePicker(value="2024-07-01 09:30:00"),
                    SizedBox(height=15),
                    Text(text="预约时间：", font_size=14, bold=True),
                    SizedBox(height=8),
                    DateTimePicker(placeholder="选择预约日期时间"),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="6  禁用状态", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="enabled=False 禁用日期时间选择器，无法打开面板", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="禁用的日期时间选择器："),
                    SizedBox(height=8),
                    DateTimePicker(placeholder="已被禁用，无法选择", enabled=False),
                    SizedBox(height=15),
                    Text(text="带默认值的禁用日期时间选择器："),
                    SizedBox(height=8),
                    DateTimePicker(value="2024-06-15 13:45:30", enabled=False),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="DateTimePicker 日期时间选择器组件完整演示",
        width=800,
        height=820,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("DateTimePicker 日期时间选择器组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础日期时间选择 - 日历 + 时间列")
    print("  2. 带默认值的日期时间选择")
    print("  3. 格式定制 - 不显示秒 / 12 小时制")
    print("  4. 不同尺寸 - small/default/large")
    print("  5. 实际应用场景")
    print("  6. 禁用状态 - 不可打开面板")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
