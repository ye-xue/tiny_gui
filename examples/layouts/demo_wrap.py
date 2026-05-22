#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Wrap 自动换行布局示例

演示内容：
1. 基础换行 - 子组件超出宽度自动换行
2. 主轴对齐 - 5种对齐方式（start/center/end/spaceBetween/spaceEvenly）
3. 交叉轴对齐 - start/center/end
4. 动态标签列表 - 模拟标签组件
"""

from tiny_gui.ui import (
    Window, Column, Text, SizedBox,
    Container, Wrap, Divider, ListView
)


def _make_tag(text: str, color: str):
    return Container(
        width=20, height=20, padding=4, margin=2, color=color, border_radius=4,
    )


def create_demo_window():
    content = Column(
        children=[
            Text(text="Wrap 自动换行布局演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="子组件超出可用宽度时自动换行，适合标签、按钮组等场景", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础换行", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="默认 start 对齐，超出宽度自动换行", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                width=500, padding=10, color="#F0F0F0", border_radius=4,
                child=Wrap(
                    children=[
                        _make_tag("标签 1", "#409EFF"),
                        _make_tag("标签 2", "#67C23A"),
                        _make_tag("标签 3", "#E6A23C"),
                        _make_tag("标签 4", "#F56C6C"),
                        _make_tag("标签 5", "#909399"),
                        _make_tag("标签 6", "#409EFF"),
                        _make_tag("标签 7", "#67C23A"),
                        _make_tag("标签 8", "#E6A23C"),
                        _make_tag("标签 9", "#F56C6C"),
                        _make_tag("标签 10", "#909399"),
                    ],
                    spacing=8,
                    run_spacing=8,
                ),
            ),
            SizedBox(height=30),

            Text(text="2  主轴对齐方式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="center 对齐", type="info", font_size=12),
            SizedBox(height=10),
            Container(
                width=500, padding=10, color="#F0F0F0", border_radius=4,
                child=Wrap(
                    children=[
                        _make_tag("短标签", "#409EFF"),
                        _make_tag("中等长度标签", "#67C23A"),
                        _make_tag("长标签内容示例", "#E6A23C"),
                        _make_tag("短", "#F56C6C"),
                        _make_tag("另一个中等标签", "#909399"),
                        _make_tag("末标签", "#409EFF"),
                    ],
                    spacing=8, run_spacing=8,
                    alignment='center',
                ),
            ),
            SizedBox(height=10),
            Text(text="end 对齐", type="info", font_size=12),
            SizedBox(height=10),
            Container(
                width=500, padding=10, color="#F0F0F0", border_radius=4,
                child=Wrap(
                    children=[
                        _make_tag("短标签", "#409EFF"),
                        _make_tag("中等长度标签", "#67C23A"),
                        _make_tag("长标签内容示例", "#E6A23C"),
                        _make_tag("短", "#F56C6C"),
                        _make_tag("另一个中等标签", "#909399"),
                        _make_tag("末标签", "#409EFF"),
                    ],
                    spacing=8, run_spacing=8,
                    alignment='end',
                ),
            ),
            SizedBox(height=10),
            Text(text="spaceEvenly 对齐", type="info", font_size=12),
            SizedBox(height=10),
            Container(
                width=500, padding=10, color="#F0F0F0", border_radius=4,
                child=Wrap(
                    children=[
                        _make_tag("短标签", "#409EFF"),
                        _make_tag("中等长度标签", "#67C23A"),
                        _make_tag("长标签内容示例", "#E6A23C"),
                        _make_tag("短", "#F56C6C"),
                        _make_tag("另一个中等标签", "#909399"),
                    ],
                    spacing=8, run_spacing=8,
                    alignment='space_evenly',
                ),
            ),
            SizedBox(height=30),

            Text(text="3  交叉轴对齐方式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="不同行高的标签组，交叉轴 center 对齐", type="info", font_size=12),
            SizedBox(height=10),
            Container(
                width=500, padding=10, color="#F0F0F0", border_radius=4,
                child=Wrap(
                    children=[
                        Container(width=20, height=30, padding=4, color="#409EFF", border_radius=4),
                        Container(width=22, height=40, padding=4, color="#67C23A", border_radius=4),
                        Container(width=26, height=24, padding=4, color="#E6A23C", border_radius=4),
                        Container(width=20, height=36, padding=4, color="#F56C6C", border_radius=4),
                        Container(width=20, height=28, padding=4, color="#909399", border_radius=4),
                        Container(width=24, height=44, padding=4, color="#409EFF", border_radius=4),
                        Container(width=28, height=32, padding=4, color="#67C23A", border_radius=4),
                        Container(width=24, height=26, padding=4, color="#E6A23C", border_radius=4),
                    ],
                    spacing=8, run_spacing=8,
                    cross_axis_align='center',
                ),
            ),
            SizedBox(height=10),
            Text(text="交叉轴 end 对齐", type="info", font_size=12),
            SizedBox(height=10),
            Container(
                width=500, padding=10, color="#F0F0F0", border_radius=4,
                child=Wrap(
                    children=[
                        Container(width=20, height=30, padding=4, color="#409EFF", border_radius=4),
                        Container(width=22, height=40, padding=4, color="#67C23A", border_radius=4),
                        Container(width=24, height=24, padding=4, color="#E6A23C", border_radius=4),
                        Container(width=20, height=36, padding=4, color="#F56C6C", border_radius=4),
                        Container(width=20, height=28, padding=4, color="#909399", border_radius=4),
                    ],
                    spacing=8, run_spacing=8,
                    cross_axis_align='end',
                ),
            ),
            SizedBox(height=30),

            Text(text="4  实际应用 - 标签列表", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="模拟博客文章标签", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                width=500, padding=15, color="#FAFAFA", border_radius=8,
                border_color="#DCDFE6", border_width=1,
                child=Column(
                    children=[
                        Text(text="文章标题：Python GUI 框架开发实践", font_size=16, bold=True),
                        SizedBox(height=10),
                        Text(text="发布于 2026-05-08  |  阅读 1024 次", type="info", font_size=12),
                        SizedBox(height=15),
                        Divider(),
                        SizedBox(height=10),
                        Text(text="标签：", font_size=13, bold=True),
                        SizedBox(height=8),
                        Wrap(
                            children=[
                                _make_tag("Python", "#409EFF"),
                                _make_tag("GUI", "#67C23A"),
                                _make_tag("桌面开发", "#E6A23C"),
                                _make_tag("Flutter", "#F56C6C"),
                                _make_tag("开源项目", "#909399"),
                                _make_tag("设计模式", "#409EFF"),
                            ],
                            spacing=6, run_spacing=6,
                        ),
                    ],
                    spacing=0,
                ),
            ),
        ],
        spacing=0,
    )

    window = Window(
        title="Wrap 自动换行布局演示",
        width=700,
        height=1000,
        children=[ListView(padding=20, child=content)],
    )
    return window


if __name__ == "__main__":
    print("=" * 60)
    print("Wrap 自动换行布局演示")
    print("=" * 60)
    print()
    print("  1. 基础换行 - 超出自动换行")
    print("  2. 主轴对齐方式 (center/end/spaceEvenly)")
    print("  3. 交叉轴对齐方式 (center/end)")
    print("  4. 实际应用 - 博客标签列表")
    print()
    print("=" * 60)

    window = create_demo_window()
    window.run()
