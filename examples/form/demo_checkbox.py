#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Checkbox 复选框组件完整功能演示
展示选中/未选中、半选状态、禁用、自定义标签等效果
"""

from tiny_gui.ui import Checkbox, Column, ComponentSize, ListView, SizedBox, Text, Window


def create_demo_window():
    content = Column(
        children=[
            Text(text="Checkbox 复选框组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示选中/未选中、半选状态、禁用、自定义标签等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础复选框", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="选中和未选中状态", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Checkbox(label="未选中", checked=False),
                    SizedBox(height=8),
                    Checkbox(label="已选中", checked=True),
                    SizedBox(height=8),
                    Checkbox(label="半选状态", indeterminate=True),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="2  禁用状态", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="disabled=True 禁用复选框", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Checkbox(label="禁用未选中", checked=False, enabled=False),
                    SizedBox(height=8),
                    Checkbox(label="禁用已选中", checked=True, enabled=False),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="3  不同尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（checkbox_size/font_size）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Column(
                children=[
                    Checkbox(label="Small (size=small)", checked=True, size="small"),
                    SizedBox(height=8),
                    Checkbox(label="Default（默认档）", checked=True),
                    SizedBox(height=8),
                    Checkbox(label="Large (size=large)", checked=True, size=ComponentSize.LARGE),
                    SizedBox(height=8),
                    # 具体值优先于 size 档位（§17）：档位 small + 覆盖方框尺寸
                    Checkbox(label="Small + box_size=18", checked=True, size="small", box_size=18),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="4  实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="常见使用场景", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="选择兴趣爱好：", font_size=14, bold=True),
                    SizedBox(height=8),
                    Checkbox(label="阅读", checked=True),
                    SizedBox(height=5),
                    Checkbox(label="音乐"),
                    SizedBox(height=5),
                    Checkbox(label="运动", checked=True),
                    SizedBox(height=5),
                    Checkbox(label="旅行"),
                    SizedBox(height=5),
                    Checkbox(label="摄影"),
                    SizedBox(height=15),
                    Text(text="全选/反选：", font_size=14, bold=True),
                    SizedBox(height=8),
                    Checkbox(label="全选", indeterminate=True),
                    SizedBox(height=5),
                    Checkbox(label="选项 A", checked=True),
                    SizedBox(height=5),
                    Checkbox(label="选项 B", checked=True),
                    SizedBox(height=5),
                    Checkbox(label="选项 C"),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Checkbox 复选框组件完整演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Checkbox 复选框组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础复选框 - 选中/未选中/半选")
    print("  2. 禁用状态")
    print("  3. 不同尺寸")
    print("  4. 实际应用场景")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
