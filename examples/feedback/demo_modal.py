#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Modal 模态遮罩组件完整功能演示
展示全屏遮罩、点击关闭、自定义内容等效果
"""

from tiny_gui.ui import Window, Column, Row, Text, Modal, Button, SizedBox, Divider, ListView, Container
from tiny_gui.core import Color


def create_demo_window():
    modal = Modal(
        child=Container(
            width=300,
            height=200,
            color=Color.from_hex("#ffffff"),
            border_radius=8,
            child=Column(
                children=[
                    Text(text="模态弹窗", font_size=18, bold=True),
                    SizedBox(height=15),
                    Text(text="这是一个模态遮罩示例"),
                    Text(text="点击遮罩或按钮关闭", type="info"),
                    SizedBox(height=20),
                    Button(text="关闭", type="primary", on_click=lambda: modal.hide()),
                ],
                spacing=0,
                cross_axis_align="center",
            ),
        ),
        close_on_click=True,
    )

    light_modal = Modal(
        child=Container(
            width=300,
            height=150,
            color=Color.from_hex("#ffffff"),
            border_radius=8,
            child=Column(
                children=[
                    Text(text="浅色遮罩", font_size=16, bold=True),
                    SizedBox(height=10),
                    Text(text="遮罩透明度 0.2"),
                    SizedBox(height=15),
                    Button(text="关闭", type="primary", on_click=lambda: light_modal.hide()),
                ],
                spacing=0,
                cross_axis_align="center",
            ),
        ),
        mask_opacity=0.2,
        close_on_click=True,
    )

    dark_modal = Modal(
        child=Container(
            width=300,
            height=150,
            color=Color.from_hex("#ffffff"),
            border_radius=8,
            child=Column(
                children=[
                    Text(text="深色遮罩", font_size=16, bold=True),
                    SizedBox(height=10),
                    Text(text="遮罩透明度 0.8"),
                    SizedBox(height=15),
                    Button(text="关闭", type="primary", on_click=lambda: dark_modal.hide()),
                ],
                spacing=0,
                cross_axis_align="center",
            ),
        ),
        mask_opacity=0.8,
        close_on_click=True,
    )

    content = Column(
        children=[
            Text(text="Modal 模态遮罩组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示全屏遮罩、点击关闭、自定义内容等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础模态遮罩", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="全屏半透明遮罩，阻止底层交互", type="info", font_size=12),
            SizedBox(height=15),
            Button(text="显示模态遮罩", type="primary", on_click=lambda: modal.show()),
            SizedBox(height=30),
            Text(text="2  自定义遮罩透明度", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 mask_opacity 控制遮罩透明度", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text="浅色遮罩 (0.2)",
                type="primary",
                plain=True,
                on_click=lambda: light_modal.show(),
            ),
            SizedBox(width=10),
            Button(
                text="深色遮罩 (0.8)",
                type="primary",
                plain=True,
                on_click=lambda: dark_modal.show(),
            ),
            SizedBox(height=30),
            Text(text="💡 提示：点击按钮体验模态遮罩效果", type="info", font_size=12),
            SizedBox(height=10),
        ],
        spacing=10,
    )

    window = Window(
        title="Modal 模态遮罩组件完整演示",
        width=800,
        height=400,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    window.add_child(modal)
    window.add_child(light_modal)
    window.add_child(dark_modal)
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Modal 模态遮罩组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础模态遮罩 - 全屏遮罩")
    print("  2. 自定义遮罩透明度")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
