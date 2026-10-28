#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Notification 通知提醒框组件完整功能演示
展示四种类型、标题描述、自动关闭等效果
"""

from tiny_gui.ui import Button, Column, ListView, Row, SizedBox, Text, Window
from tiny_gui.ui.enums import ComponentType
from tiny_gui.ui.feedback import NotificationItem


def create_demo_window():
    # 0.8：全局通知用窗口服务；闭包在点击时读取 window
    notif = None

    content = Column(
        children=[
            Text(text="Notification 通知提醒框组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示四种类型、标题描述、自动关闭等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础通知类型", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="四种预设类型的通知", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(
                        text="成功",
                        type="success",
                        on_click=lambda: notif.add_item(
                            NotificationItem("成功通知", "操作已成功完成", type=ComponentType.SUCCESS)
                        ),
                    ),
                    SizedBox(width=10),
                    Button(
                        text="警告",
                        type="warning",
                        on_click=lambda: notif.add_item(
                            NotificationItem("警告通知", "请注意此项操作的风险", type=ComponentType.WARNING)
                        ),
                    ),
                    SizedBox(width=10),
                    Button(
                        text="错误",
                        type="error",
                        on_click=lambda: notif.add_item(
                            NotificationItem("错误通知", "操作执行失败，请重试", type=ComponentType.ERROR)
                        ),
                    ),
                    SizedBox(width=10),
                    Button(
                        text="信息",
                        type="info",
                        on_click=lambda: notif.add_item(
                            NotificationItem("信息通知", "这是一条信息通知", type=ComponentType.INFO)
                        ),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="2  自定义时长", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 duration 控制显示时长（秒）", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(
                        text="3秒",
                        type="primary",
                        plain=True,
                        on_click=lambda: notif.add_item(NotificationItem("短时通知", "3 秒后自动关闭", duration=3)),
                    ),
                    SizedBox(width=10),
                    Button(
                        text="8秒",
                        type="primary",
                        plain=True,
                        on_click=lambda: notif.add_item(NotificationItem("长时通知", "8 秒后自动关闭", duration=8)),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="3  批量通知", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="连续添加多条通知", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text="发送批量通知",
                type="primary",
                on_click=lambda: [
                    notif.add_item(NotificationItem("消息 1", "第一条通知", type=ComponentType.SUCCESS)),
                    notif.add_item(NotificationItem("消息 2", "第二条通知", type=ComponentType.WARNING)),
                    notif.add_item(NotificationItem("消息 3", "第三条通知", type=ComponentType.INFO)),
                ],
            ),
            SizedBox(height=30),
            Text(text="💡 提示：点击按钮体验通知弹出效果", type="info", font_size=12),
            SizedBox(height=10),
        ],
        spacing=10,
    )

    window = Window(
        title="Notification 通知提醒框组件完整演示",
        width=800,
        height=450,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    notif = window.notification  # 0.8 服务：条目由宿主 notification 层承载
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Notification 通知提醒框组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础通知类型 - success/warning/error/info")
    print("  2. 自定义时长")
    print("  3. 批量通知")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
