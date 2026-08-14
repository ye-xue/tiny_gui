#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tooltip 文字提示组件完整功能演示
展示四个方向弹出、自定义内容、延迟显示、手动模式等效果
"""

from tiny_gui.core import Color
from tiny_gui.ui import Button, Column, ListView, Row, SizedBox, Text, Tooltip, Window
from tiny_gui.ui.enums import TooltipPosition


def create_demo_window():
    # 手动模式 Tooltip（无 child，push 自动置于栈顶）
    tooltip_top = Tooltip(
        content="这是一个手动控制的 Tooltip\n支持多行文本",
        position=TooltipPosition.TOP,
    )
    tooltip_right = Tooltip(
        content="点击按钮触发，箭头指向按钮中心",
        position=TooltipPosition.RIGHT,
    )
    tooltip_bottom = Tooltip(
        content="底部弹出，模拟图表数据点提示",
        position=TooltipPosition.BOTTOM,
    )
    tooltip_left = Tooltip(
        content="左侧弹出",
        position=TooltipPosition.LEFT,
    )
    tooltip_custom = Tooltip(
        content="自定义位置：箭头指向 (400, 300)\n气泡在 (320, 80)",
        position=TooltipPosition.TOP,
    )

    def on_show_top(btn):
        ax, ay = btn.get_absolute_position()
        tooltip_top.show(ax + btn.width / 2, ay)

    def on_show_right(btn):
        ax, ay = btn.get_absolute_position()
        tooltip_right.show(ax + btn.width + 1, ay + btn.height / 2)

    def on_show_bottom(btn):
        ax, ay = btn.get_absolute_position()
        tooltip_bottom.show(ax + btn.width / 2, ay + btn.height)

    def on_show_left(btn):
        ax, ay = btn.get_absolute_position()
        tooltip_left.show(ax, ay + btn.height / 2)

    def on_show_custom():
        tooltip_custom.show(400, 300)

    def make_tooltip_row(btn, tooltip):
        t = tooltip
        hide_btn = Button(text="隐藏", type="info", plain=True, on_click=lambda: t.hide())
        return Row(children=[btn, SizedBox(width=10), hide_btn])

    btn_top = Button(text="上方弹出", type="primary", on_click=lambda: on_show_top(btn_top))
    btn_right = Button(text="右侧弹出", type="primary", on_click=lambda: on_show_right(btn_right))
    btn_bottom = Button(text="底部弹出", type="primary", on_click=lambda: on_show_bottom(btn_bottom))
    btn_left = Button(text="左侧弹出", type="primary", on_click=lambda: on_show_left(btn_left))
    btn_custom = Button(text="弹到指定位置", type="warning", on_click=on_show_custom)

    content = Column(
        children=[
            # 手动模式 Tooltip 必须挂在组件树中，get_root_window() 才能生效
            SizedBox(width=0, height=0, child=tooltip_top),
            SizedBox(width=0, height=0, child=tooltip_right),
            SizedBox(width=0, height=0, child=tooltip_bottom),
            SizedBox(width=0, height=0, child=tooltip_left),
            SizedBox(width=0, height=0, child=tooltip_custom),
            SizedBox(height=5),
            Text(text="Tooltip 文字提示组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示四个方向弹出、自定义内容、延迟显示、手动模式等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  四个方向", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 position 控制弹出方向", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Tooltip(content="顶部提示", position=TooltipPosition.TOP, child=Button(text="上", type="primary")),
                    SizedBox(width=20),
                    Tooltip(
                        content="底部提示", position=TooltipPosition.BOTTOM, child=Button(text="下", type="primary")
                    ),
                    SizedBox(width=20),
                    Tooltip(content="左侧提示", position=TooltipPosition.LEFT, child=Button(text="左", type="primary")),
                    SizedBox(width=20),
                    Tooltip(
                        content="右侧提示", position=TooltipPosition.RIGHT, child=Button(text="右", type="primary")
                    ),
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
                            Tooltip(
                                content="这是一个带图标的按钮提示",
                                child=Button(text="❓ 帮助", type="info", plain=True),
                            ),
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
                        width=80,
                        height=80,
                        color=Color.from_hex("#409EFF"),
                        border_radius=8,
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
                        width=80,
                        height=80,
                        color=Color.from_hex("#67C23A"),
                        border_radius=8,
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
            Text(text="5  手动模式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 show/hide 手动控制，支持箭头位置", type="info", font_size=12),
            SizedBox(height=15),
            make_tooltip_row(btn_top, tooltip_top),
            SizedBox(height=10),
            make_tooltip_row(btn_right, tooltip_right),
            SizedBox(height=10),
            make_tooltip_row(btn_bottom, tooltip_bottom),
            SizedBox(height=10),
            make_tooltip_row(btn_left, tooltip_left),
            SizedBox(height=15),
            Row(
                children=[
                    btn_custom,
                    SizedBox(width=10),
                    Button(text="隐藏", type="info", plain=True, on_click=lambda: tooltip_custom.hide()),
                ]
            ),
            SizedBox(height=10),
            Text(text="「弹到指定位置」箭头指向 (400, 300)，气泡自动计算位置", type="info", font_size=12),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Tooltip 文字提示组件完整演示",
        width=800,
        height=750,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


def Container(*args, **kwargs):
    from tiny_gui.ui import Container as C

    return C(*args, **kwargs)


def Center(child=None):
    from tiny_gui.ui import Center as Ctr

    return Ctr(child=child)


def ContainerDemo(children=None):
    from tiny_gui.ui import Container as C
    from tiny_gui.ui import Row as R

    return C(padding=10, color=Color.from_hex("#F0F0F0"), border_radius=4, child=R(children=children))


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
    print("  5. 手动模式 - show/hide/arrow_target")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
