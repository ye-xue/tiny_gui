#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tooltip 文字提示组件完整功能演示
展示四个方向弹出、自定义内容、延迟显示等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Tooltip, Button, SizedBox, Divider, ListView
from tiny_gui.ui.enums import TooltipPosition


def create_demo_window():
    content = Column(
        children=[
            Text(text="Tooltip 文字提示组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示四个方向弹出、自定义内容、延迟显示等效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  四个方向", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 position 控制弹出方向", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Tooltip(content="顶部提示", position=TooltipPosition.TOP, child=Button(text="上", type="primary")),
                    SizedBox(width=20),
                    Tooltip(content="底部提示", position=TooltipPosition.BOTTOM, child=Button(text="下", type="primary")),
                    SizedBox(width=20),
                    Tooltip(content="左侧提示", position=TooltipPosition.LEFT, child=Button(text="左", type="primary")),
                    SizedBox(width=20),
                    Tooltip(content="右侧提示", position=TooltipPosition.RIGHT, child=Button(text="右", type="primary")),
                ]
            ),
            SizedBox(height=30),

            Text(text="2  长文本提示", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="提示内容支持长文本", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Tooltip(
                        content="这是一段较长的提示文字，用于测试 Tooltip 组件在处理长文本时的显示效果",
                        child=Button(text="长文本提示", type="primary", plain=True),
                    ),
                    SizedBox(width=20),
                    Tooltip(
                        content="短提示",
                        child=Button(text="短文本提示", type="primary", plain=True),
                    ),
                ]
            ),
            SizedBox(height=30),

            Text(text="3  不同文本类型的提示", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Tooltip 可用于各种组件", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Row(
                        children=[
                            Tooltip(content="返回首页", child=Button(text="首页", type="primary", only_text=True)),
                            SizedBox(width=15),
                            Tooltip(content="查看消息通知", child=Button(text="消息", type="primary", only_text=True)),
                            SizedBox(width=15),
                            Tooltip(content="系统设置", child=Button(text="设置", type="primary", only_text=True)),
                            SizedBox(width=15),
                            Tooltip(content="退出登录", child=Button(text="退出", type="danger", only_text=True)),
                        ]
                    ),
                    SizedBox(height=15),
                    Row(
                        children=[
                            Tooltip(content="这是一个带图标的按钮提示", child=Button(text="❓ 帮助", type="info", plain=True)),
                            SizedBox(width=15),
                            Tooltip(content="点击下载文件", child=Button(text="📥 下载", type="primary", plain=True)),
                        ]
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            Text(text="4  底部提示示例", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="底部方向的应用场景", type="info", font_size=12),
            SizedBox(height=15),
            ContainerDemo(
                children=[
                    Container(
                        width=80, height=80, color="#409EFF", border_radius=8,
                        child=Center(
                            child=Tooltip(
                                content="这是一个图标",
                                position=TooltipPosition.BOTTOM,
                                child=Text(text="🔍", font_size=24),
                            ),
                        ),
                    ),
                    SizedBox(width=20),
                    Container(
                        width=80, height=80, color="#67C23A", border_radius=8,
                        child=Center(
                            child=Tooltip(
                                content="文件操作",
                                position=TooltipPosition.BOTTOM,
                                child=Text(text="📁", font_size=24),
                            ),
                        ),
                    ),
                ]
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="Tooltip 文字提示组件完整演示",
        width=800,
        height=700,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


def Container(*args, **kwargs):
    from tiny_gui.ui import Container as C
    return C(*args, **kwargs)


def Center(child=None):
    from tiny_gui.ui import Center as Ctr
    return Ctr(child=child)


def ContainerDemo(children=None):
    from tiny_gui.ui import Container as C, Row as R
    return C(padding=10, color="#F0F0F0", border_radius=4, child=R(children=children))


if __name__ == "__main__":
    print("=" * 70)
    print("Tooltip 文字提示组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 四个方向 - top/bottom/left/right")
    print("  2. 长文本提示")
    print("  3. 不同文本类型的提示")
    print("  4. 底部提示示例")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
