#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tooltip / Popover 锚定气泡组件完整演示

Tooltip 与 Popover 共享同一套锚定浮层放置协议：四方向 + 自动翻转/夹取避免溢出。
- Tooltip：轻量文字提示，悬停延迟显示，也支持手动 show(x, y)
- Popover：带标题的气泡卡片，支持点击/悬停触发

演示内容：
一、Tooltip
  1. 四个方向 - top/bottom/left/right
  2. 长/短文本与触发组件
  3. 自定义样式与延迟 - color/text_color/font_size/delay
  4. 手动模式 - show(x, y) / hide()
二、Popover
  5. 四个方向 - top/bottom/left/right
  6. 悬停触发 vs 点击触发
  7. 应用场景 - 帮助 / 操作确认
"""

from tiny_gui.core import Color
from tiny_gui.ui import Button, Center, Column, Container, ListView, Popover, Row, SizedBox, Text, Tooltip, Window
from tiny_gui.ui.enums import OverlaySide, TriggerMode


def create_demo_window():
    # 手动模式 Tooltip 必须挂在组件树中，get_absolute_position() 才能生效
    tooltip_top = Tooltip(content="这是一个手动控制的 Tooltip\n支持多行文本", position=OverlaySide.TOP)
    tooltip_right = Tooltip(content="点击按钮触发，箭头指向按钮中心", position=OverlaySide.RIGHT)
    tooltip_bottom = Tooltip(content="底部弹出，模拟图表数据点提示", position=OverlaySide.BOTTOM)
    tooltip_left = Tooltip(content="左侧弹出", position=OverlaySide.LEFT)
    tooltip_custom = Tooltip(content="自定义位置：箭头指向 (400, 300)", position=OverlaySide.TOP)

    def show_at(btn, tooltip, side):
        ax, ay = btn.get_absolute_position()
        if side == OverlaySide.TOP:
            tooltip.show(ax + btn.width / 2, ay)
        elif side == OverlaySide.RIGHT:
            tooltip.show(ax + btn.width + 1, ay + btn.height / 2)
        elif side == OverlaySide.BOTTOM:
            tooltip.show(ax + btn.width / 2, ay + btn.height)
        else:
            tooltip.show(ax, ay + btn.height / 2)

    btn_top = Button(
        text="上方弹出", type="primary", on_click=lambda: show_at(btn_top, tooltip_top, OverlaySide.TOP)
    )
    btn_right = Button(
        text="右侧弹出", type="primary", on_click=lambda: show_at(btn_right, tooltip_right, OverlaySide.RIGHT)
    )
    btn_bottom = Button(
        text="底部弹出", type="primary", on_click=lambda: show_at(btn_bottom, tooltip_bottom, OverlaySide.BOTTOM)
    )
    btn_left = Button(
        text="左侧弹出", type="primary", on_click=lambda: show_at(btn_left, tooltip_left, OverlaySide.LEFT)
    )
    btn_custom = Button(text="弹到指定位置", type="warning", on_click=lambda: tooltip_custom.show(400, 300))

    def manual_row(button: Button, tooltip: Tooltip) -> Row:
        return Row(
            children=[
                button,
                SizedBox(width=10),
                Button(text="隐藏", type="info", plain=True, on_click=lambda: tooltip.hide()),
            ]
        )

    content = Column(
        children=[
            # 手动模式 Tooltip 的零尺寸挂载点
            SizedBox(width=0, height=0, child=tooltip_top),
            SizedBox(width=0, height=0, child=tooltip_right),
            SizedBox(width=0, height=0, child=tooltip_bottom),
            SizedBox(width=0, height=0, child=tooltip_left),
            SizedBox(width=0, height=0, child=tooltip_custom),
            SizedBox(height=5),
            Text(text="Tooltip / Popover 锚定气泡组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(
                text="两者共享锚定浮层放置协议：四方向 + 自动翻转/夹取；Tooltip 轻量文字，Popover 带标题卡片",
                type="info",
                font_size=14,
            ),
            SizedBox(height=30),
            # ==================== 一、Tooltip ====================
            Text(text="一、Tooltip 文字提示", font_size=20, bold=True),
            SizedBox(height=10),
            Text(text="1  四个方向", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 position 控制弹出方向，悬停延迟显示", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Tooltip(content="顶部提示", position=OverlaySide.TOP, child=Button(text="上", type="primary")),
                    SizedBox(width=20),
                    Tooltip(content="底部提示", position=OverlaySide.BOTTOM, child=Button(text="下", type="primary")),
                    SizedBox(width=20),
                    Tooltip(content="左侧提示", position=OverlaySide.LEFT, child=Button(text="左", type="primary")),
                    SizedBox(width=20),
                    Tooltip(content="右侧提示", position=OverlaySide.RIGHT, child=Button(text="右", type="primary")),
                ]
            ),
            SizedBox(height=30),
            Text(text="2  长/短文本与触发组件", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="提示内容支持长文本；可包裹各种组件作为触发目标", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Tooltip(
                        content="这是一段较长的提示文字，用于测试 Tooltip 组件在处理长文本时的显示效果",
                        child=Button(text="长文本提示", type="primary", plain=True),
                    ),
                    SizedBox(width=20),
                    Tooltip(content="短提示", child=Button(text="短文本提示", type="primary", plain=True)),
                ]
            ),
            SizedBox(height=15),
            Row(
                children=[
                    Tooltip(content="返回首页", child=Button(text="首页", type="primary", only_text=True)),
                    SizedBox(width=15),
                    Tooltip(content="查看消息通知", child=Button(text="消息", type="primary", only_text=True)),
                    SizedBox(width=15),
                    Tooltip(content="系统设置", child=Button(text="设置", type="primary", only_text=True)),
                    SizedBox(width=15),
                    Tooltip(content="退出登录", child=Button(text="退出", type="error", only_text=True)),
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
            SizedBox(height=15),
            Container(
                padding=10,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                child=Row(
                    children=[
                        Container(
                            width=80,
                            height=80,
                            color=Color.from_hex("#409EFF"),
                            border_radius=8,
                            child=Center(
                                child=Tooltip(
                                    content="这是一个图标",
                                    position=OverlaySide.BOTTOM,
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
                                    position=OverlaySide.BOTTOM,
                                    child=Text(text="📁", font_size=24),
                                ),
                            ),
                        ),
                    ]
                ),
            ),
            SizedBox(height=30),
            Text(text="3  自定义样式与延迟", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="color/text_color/font_size 调整气泡样式，delay 控制悬停显示延迟", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Tooltip(
                        content="绿色气泡 + 白色文字",
                        color=Color.from_hex("#67C23A"),
                        text_color=Color.from_hex("#FFFFFF"),
                        child=Button(text="自定义颜色", type="success"),
                    ),
                    SizedBox(width=20),
                    Tooltip(
                        content="字号 16 的提示",
                        font_size=16,
                        child=Button(text="大字号提示", type="primary", plain=True),
                    ),
                    SizedBox(width=20),
                    Tooltip(
                        content="悬停 1 秒后才显示",
                        delay=1.0,
                        child=Button(text="延迟 1s 显示", type="info", plain=True),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="4  手动模式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 show(x, y) / hide() 手动控制，支持箭头位置与任意锚点", type="info", font_size=12),
            SizedBox(height=15),
            manual_row(btn_top, tooltip_top),
            SizedBox(height=10),
            manual_row(btn_right, tooltip_right),
            SizedBox(height=10),
            manual_row(btn_bottom, tooltip_bottom),
            SizedBox(height=10),
            manual_row(btn_left, tooltip_left),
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
            # ==================== 二、Popover ====================
            Text(text="二、Popover 气泡卡片", font_size=20, bold=True),
            SizedBox(height=10),
            Text(text="5  四个方向", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 position 控制弹出方向，默认 click 触发", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Popover(
                        title="顶部提示",
                        content="这是顶部弹出的气泡卡片",
                        position=OverlaySide.TOP,
                        child=Button(text="上", type="primary"),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="底部提示",
                        content="这是底部弹出的气泡卡片",
                        position=OverlaySide.BOTTOM,
                        child=Button(text="下", type="primary"),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="左侧提示",
                        content="这是左侧弹出的气泡卡片",
                        position=OverlaySide.LEFT,
                        child=Button(text="左", type="primary"),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="右侧提示",
                        content="这是右侧弹出的气泡卡片",
                        position=OverlaySide.RIGHT,
                        child=Button(text="右", type="primary"),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="6  悬停触发 vs 点击触发", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="trigger=HOVER 悬停显示；trigger=CLICK（默认）点击切换显示", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Popover(
                        title="悬停提示",
                        content="鼠标悬停即可显示",
                        trigger=TriggerMode.HOVER,
                        child=Button(text="悬停我", type="primary", plain=True),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="长内容",
                        content="这是一段较长的气泡卡片内容，用于测试长文本的显示效果。",
                        trigger=TriggerMode.HOVER,
                        child=Button(text="悬停查看详情", type="primary", plain=True),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="点击提示",
                        content="点击按钮切换气泡的显示和隐藏",
                        child=Button(text="点击我", type="primary"),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="7  应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="气泡卡片在常见场景中的使用", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Popover(
                        title="帮助",
                        content="这里是该功能的详细说明和帮助信息。",
                        position=OverlaySide.TOP,
                        trigger=TriggerMode.HOVER,
                        child=Button(text="❓ 帮助", type="info", only_text=True),
                    ),
                    SizedBox(width=20),
                    Popover(
                        title="操作确认",
                        content="确定要执行此操作吗？",
                        position=OverlaySide.TOP,
                        child=Button(text="删除", type="error", only_text=True),
                    ),
                ]
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Tooltip / Popover 锚定气泡组件完整演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Tooltip / Popover 锚定气泡组件完整演示")
    print("=" * 70)
    print()
    print("一、Tooltip 文字提示：")
    print("  1. 四个方向 - top/bottom/left/right")
    print("  2. 长/短文本与触发组件")
    print("  3. 自定义样式与延迟 - color/text_color/font_size/delay")
    print("  4. 手动模式 - show(x, y) / hide()")
    print()
    print("二、Popover 气泡卡片：")
    print("  5. 四个方向 - top/bottom/left/right")
    print("  6. 悬停触发 vs 点击触发")
    print("  7. 应用场景 - 帮助 / 操作确认")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
