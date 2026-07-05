#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Badge 徽标组件完整功能演示
展示数字徽标、小红点、自定义颜色等效果
"""

from tiny_gui.core import Color
from tiny_gui.ui import Window, Column, Row, Text, Badge, Button, SizedBox, Divider, ListView


def create_demo_window():
    content = Column(
        children=[
            Text(text="Badge 徽标组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示数字徽标、小红点、自定义颜色等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  数字徽标", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="在子组件右上角显示数字", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Badge(value=5, child=Button(text="消息", type="primary", plain=True)),
                    SizedBox(width=30),
                    Badge(value=12, child=Button(text="评论", type="success", plain=True)),
                    SizedBox(width=30),
                    Badge(value=99, child=Button(text="通知", type="warning", plain=True)),
                ]
            ),
            SizedBox(height=30),
            Text(text="2  数字上限", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="超过 max 值显示为 max+", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Badge(value=100, max=99, child=Button(text="邮件", type="primary", plain=True)),
                    SizedBox(width=30),
                    Badge(value=200, max=99, child=Button(text="待办", type="danger", plain=True)),
                ]
            ),
            SizedBox(height=30),
            Text(text="3  小红点模式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="dot=True 仅显示小红点，不显示数字", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Badge(dot=True, child=Button(text="首页", type="primary", only_text=True)),
                    SizedBox(width=30),
                    Badge(dot=True, child=Button(text="动态", type="primary", only_text=True)),
                    SizedBox(width=30),
                    Badge(dot=True, child=Button(text="设置", type="primary", only_text=True)),
                ]
            ),
            SizedBox(height=30),
            Text(text="4  隐藏徽标", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="hidden=True 隐藏徽标", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Badge(value=5, child=Button(text="显示", type="primary", plain=True)),
                    SizedBox(width=30),
                    Badge(value=5, hidden=True, child=Button(text="隐藏", type="info", plain=True)),
                ]
            ),
            SizedBox(height=30),
            Text(text="5  自定义颜色", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="自定义徽标背景色", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Badge(value=5, color=Color.from_hex("#409EFF"), child=Button(text="蓝色", type="primary", plain=True)),
                    SizedBox(width=30),
                    Badge(value=5, color=Color.from_hex("#67C23A"), child=Button(text="绿色", type="success", plain=True)),
                    SizedBox(width=30),
                    Badge(value=5, color=Color.from_hex("#E6A23C"), child=Button(text="橙色", type="warning", plain=True)),
                ]
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Badge 徽标组件完整演示",
        width=800,
        height=600,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Badge 徽标组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 数字徽标 - 右上角数字显示")
    print("  2. 数字上限 - 超过 max 显示 max+")
    print("  3. 小红点模式 - 仅显示小圆点")
    print("  4. 隐藏徽标 - 控制显示隐藏")
    print("  5. 自定义颜色 - 徽标背景色")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
