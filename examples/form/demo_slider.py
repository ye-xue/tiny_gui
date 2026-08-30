#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Slider 滑块组件完整功能演示
展示基础滑块、范围、步长、禁用、自定义颜色等效果
"""

from tiny_gui.ui import Column, ComponentSize, ListView, SizedBox, Slider, Text, Window


def create_demo_window():
    content = Column(
        children=[
            Text(text="Slider 滑块组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示基础滑块、范围、步长、禁用等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础滑块", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="拖拽或点击调整数值", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="值: 50 (0-100)"),
                    Slider(min_val=0, max_val=100, value=50),
                    SizedBox(height=15),
                    Text(text="值: 30 (0-100)"),
                    Slider(min_val=0, max_val=100, value=30),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="2  自定义范围", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="自定义最小值和最大值", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="范围 0-200，值 120"),
                    Slider(min_val=0, max_val=200, value=120),
                    SizedBox(height=15),
                    Text(text="范围 0-10，值 3"),
                    Slider(min_val=0, max_val=10, value=3),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="3  带步长的滑块", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="step 控制最小变化单位", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="步长 10 (0-100)"),
                    Slider(min_val=0, max_val=100, value=50, step=10),
                    SizedBox(height=15),
                    Text(text="步长 0.1 (0-1)"),
                    Slider(min_val=0, max_val=1, value=0.5, step=0.1),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="4  禁用状态", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="enabled=False 禁用滑块", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="已禁用"),
                    Slider(min_val=0, max_val=100, value=60, enabled=False),
                    SizedBox(height=15),
                    Text(text="已禁用（带值）"),
                    Slider(min_val=0, max_val=100, value=80, enabled=False),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="5  不同尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（slider_rail_size/slider_handle_size）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="Small (size=small)"),
                    Slider(min_val=0, max_val=100, value=50, size="small"),
                    SizedBox(height=15),
                    Text(text="Default（默认档）"),
                    Slider(min_val=0, max_val=100, value=50),
                    SizedBox(height=15),
                    Text(text="Large (size=large)"),
                    Slider(min_val=0, max_val=100, value=50, size=ComponentSize.LARGE),
                    SizedBox(height=15),
                    Text(text="Large + track_height=8 / thumb_size=22（具体值覆盖）"),
                    Slider(min_val=0, max_val=100, value=50, size="large", track_height=8, thumb_size=22),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Slider 滑块组件完整演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Slider 滑块组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础滑块 - 拖拽调整数值")
    print("  2. 自定义范围")
    print("  3. 带步长的滑块")
    print("  4. 禁用状态")
    print("  5. 不同尺寸")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
