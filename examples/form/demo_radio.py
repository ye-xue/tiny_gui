#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Radio 单选按钮组件完整功能演示
展示 RadioGroup 互斥选择、禁用、自定义颜色等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Radio, RadioGroup, SizedBox, Divider, ListView
from tiny_gui.ui.enums import ComponentSize


def create_demo_window():
    group1 = RadioGroup(value="a")
    group2 = RadioGroup(value="x1")

    content = Column(
        children=[
            Text(text="Radio 单选按钮组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示 RadioGroup 互斥选择、禁用等效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础单选组", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="使用 RadioGroup 管理互斥选中", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Radio(label="选项 A", value="a", group=group1),
                    SizedBox(height=8),
                    Radio(label="选项 B", value="b", group=group1),
                    SizedBox(height=8),
                    Radio(label="选项 C", value="c", group=group1),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            Text(text="2  带禁用选项的单选组", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="disabled=True 禁用指定选项", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Radio(label="选项 1（可用）", value="x1", group=group2),
                    SizedBox(height=8),
                    Radio(label="选项 2（禁用）", value="x2", enabled=False, group=group2),
                    SizedBox(height=8),
                    Radio(label="选项 3（可用）", value="x3", group=group2),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            Text(text="3  不同尺寸", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="三种标准尺寸", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Radio(label="小尺寸 (Small)", value="s", size=ComponentSize.SMALL),
                    SizedBox(height=8),
                    Radio(label="默认尺寸 (Default)", value="d", size=ComponentSize.DEFAULT),
                    SizedBox(height=8),
                    Radio(label="大尺寸 (Large)", value="l", size=ComponentSize.LARGE),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            Text(text="4  实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="常见选择场景", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="性别选择：", font_size=14, bold=True),
                    SizedBox(height=8),
                    Column(
                        children=[
                            Radio(label="男", value="male"),
                            SizedBox(height=5),
                            Radio(label="女", value="female"),
                        ],
                        spacing=5,
                    ),
                    SizedBox(height=15),
                    Text(text="支付方式：", font_size=14, bold=True),
                    SizedBox(height=8),
                    Column(
                        children=[
                            Radio(label="微信支付", value="wxpay"),
                            SizedBox(height=5),
                            Radio(label="支付宝", value="alipay"),
                            SizedBox(height=5),
                            Radio(label="银行卡", value="card"),
                        ],
                        spacing=5,
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="Radio 单选按钮组件完整演示",
        width=800,
        height=800,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Radio 单选按钮组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础单选组 - RadioGroup 互斥选择")
    print("  2. 带禁用选项的单选组")
    print("  3. 不同尺寸")
    print("  4. 实际应用场景")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
