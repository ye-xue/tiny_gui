#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Switch 开关组件完整功能演示
展示开关切换、标签、禁用、尺寸等效果
"""

from tiny_gui.ui import Column, ComponentSize, ListView, Row, SizedBox, Switch, Text, Window


def create_demo_window():
    content = Column(
        children=[
            Text(text="Switch 开关组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示开关切换、标签、禁用、尺寸等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础开关", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="点击切换开/关状态", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Row(
                        children=[
                            Switch(checked=True),
                            SizedBox(width=15),
                            Text(text="已开启", type="success"),
                        ]
                    ),
                    SizedBox(height=15),
                    Row(
                        children=[
                            Switch(checked=False),
                            SizedBox(width=15),
                            Text(text="已关闭", type="info"),
                        ]
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="2  带标签的开关", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 label 参数添加文字标签", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Switch(checked=True, label="启用通知"),
                    SizedBox(height=15),
                    Switch(checked=False, label="自动更新"),
                    SizedBox(height=15),
                    Switch(checked=True, label="深色模式"),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="3  带文字标签的开关", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="active_text / inactive_text 显示状态文字", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Switch(checked=True, active_text="开", inactive_text="关"),
                    SizedBox(height=15),
                    Switch(checked=False, active_text="ONON", inactive_text="OFF"),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="4  禁用状态", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="disabled=True 禁用开关", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Switch(checked=True, label="已禁用（开启）", enabled=False),
                    SizedBox(height=15),
                    Switch(checked=False, label="已禁用（关闭）", enabled=False),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="5  不同尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（switch_width/height/thumb_size）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Column(
                children=[
                    Row(
                        children=[
                            Switch(checked=True, size="small"),
                            SizedBox(width=15),
                            Text(text="Small", font_size=12),
                        ]
                    ),
                    SizedBox(height=15),
                    Row(
                        children=[
                            Switch(checked=True),
                            SizedBox(width=15),
                            Text(text="Default"),
                        ]
                    ),
                    SizedBox(height=15),
                    Row(
                        children=[
                            Switch(checked=True, size=ComponentSize.LARGE),
                            SizedBox(width=15),
                            Text(text="Large"),
                        ]
                    ),
                    SizedBox(height=15),
                    Row(
                        children=[
                            # 具体值优先于 size 档位（§17）：档位 large 的轨道 + 覆盖滑块
                            Switch(checked=True, size="large", thumb_size=20),
                            SizedBox(width=15),
                            Text(text="Large + thumb_size=20", font_size=12),
                        ]
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Switch 开关组件完整演示",
        width=800,
        height=800,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Switch 开关组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础开关 - 开/关状态")
    print("  2. 带标签的开关")
    print("  3. 带文字标签的开关")
    print("  4. 禁用状态")
    print("  5. 不同尺寸")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
