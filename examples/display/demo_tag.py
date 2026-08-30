#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tag 标签组件完整功能演示
展示多种类型、尺寸、可关闭、自定义颜色等效果
"""

from tiny_gui.ui import Column, ComponentSize, ListView, Row, SizedBox, Tag, Text, Window
from tiny_gui.ui.enums import ComponentType


def create_demo_window():
    content = Column(
        children=[
            Text(text="Tag 标签组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示多种类型、尺寸、可关闭、自定义颜色等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础标签类型", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="六种预设类型", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Tag(text="Default", type=ComponentType.DEFAULT),
                    SizedBox(width=10),
                    Tag(text="Primary", type=ComponentType.PRIMARY),
                    SizedBox(width=10),
                    Tag(text="Success", type=ComponentType.SUCCESS),
                    SizedBox(width=10),
                    Tag(text="Warning", type=ComponentType.WARNING),
                    SizedBox(width=10),
                    Tag(text="Danger", type=ComponentType.DANGER),
                    SizedBox(width=10),
                    Tag(text="Info", type=ComponentType.INFO),
                ]
            ),
            SizedBox(height=30),
            Text(text="2  不同尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（tag_height/font_size/padding_x）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Row(
                children=[
                    Tag(text="Small", type=ComponentType.PRIMARY, size="small"),
                    SizedBox(width=10),
                    Tag(text="Default", type=ComponentType.PRIMARY),
                    SizedBox(width=10),
                    Tag(text="Large", type=ComponentType.PRIMARY, size=ComponentSize.LARGE),
                    SizedBox(width=10),
                    # 具体值优先于 size 档位（§17）：档位 large 的字号 + 覆盖高度
                    Tag(text="Large + height=32", type=ComponentType.PRIMARY, size="large", height=32),
                ]
            ),
            SizedBox(height=30),
            Text(text="3  可关闭标签", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="closable=True 显示关闭按钮", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Tag(text="可关闭", type=ComponentType.PRIMARY, closable=True),
                    SizedBox(width=10),
                    Tag(text="可关闭", type=ComponentType.SUCCESS, closable=True),
                    SizedBox(width=10),
                    Tag(text="可关闭", type=ComponentType.WARNING, closable=True),
                    SizedBox(width=10),
                    Tag(text="可关闭", type=ComponentType.DANGER, closable=True),
                ]
            ),
            SizedBox(height=30),
            Text(text="4  标签组合场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="常见使用场景", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="文章标签：", font_size=14, bold=True),
                    SizedBox(height=8),
                    Row(
                        children=[
                            Tag(text="Python", type=ComponentType.PRIMARY),
                            SizedBox(width=6),
                            Tag(text="GUI", type=ComponentType.SUCCESS),
                            SizedBox(width=6),
                            Tag(text="教程", type=ComponentType.WARNING),
                            SizedBox(width=6),
                            Tag(text="开源", type=ComponentType.INFO),
                        ]
                    ),
                    SizedBox(height=15),
                    Text(text="状态标签：", font_size=14, bold=True),
                    SizedBox(height=8),
                    Row(
                        children=[
                            Tag(text="进行中", type=ComponentType.PRIMARY),
                            SizedBox(width=6),
                            Tag(text="已完成", type=ComponentType.SUCCESS),
                            SizedBox(width=6),
                            Tag(text="待审核", type=ComponentType.WARNING),
                            SizedBox(width=6),
                            Tag(text="已拒绝", type=ComponentType.DANGER),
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
        title="Tag 标签组件完整演示",
        width=800,
        height=700,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Tag 标签组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础标签类型 - 六种预设类型")
    print("  2. 不同尺寸 - Small/Default/Large")
    print("  3. 可关闭标签")
    print("  4. 标签组合场景")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
