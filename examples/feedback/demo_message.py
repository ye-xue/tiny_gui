#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Message 消息提示组件完整功能演示
展示成功/警告/错误/信息四种类型、自动消失、自定义时长等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Message, Button, SizedBox, Divider, ListView
from tiny_gui.ui.enums import MessageType


def create_demo_window():
    msg = Message(max_count=5)

    content = Column(
        children=[
            Text(text="Message 消息提示组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示成功/警告/错误/信息四种类型", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础消息类型", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="点击按钮显示不同类型的消息", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="成功消息", type="success", on_click=lambda: msg.show("操作成功！", type=MessageType.SUCCESS)),
                    SizedBox(width=10),
                    Button(text="警告消息", type="warning", on_click=lambda: msg.show("请注意风险！", type=MessageType.WARNING)),
                    SizedBox(width=10),
                    Button(text="错误消息", type="danger", on_click=lambda: msg.show("操作失败！", type=MessageType.ERROR)),
                    SizedBox(width=10),
                    Button(text="信息消息", type="info", on_click=lambda: msg.show("这是一条信息", type=MessageType.INFO)),
                ]
            ),
            SizedBox(height=30),

            Text(text="2  快捷方法", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="使用 success/error/warning/info 快捷方法", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="success()", type="success", on_click=lambda: msg.success("成功快捷方法！")),
                    SizedBox(width=10),
                    Button(text="warning()", type="warning", on_click=lambda: msg.warning("警告快捷方法！")),
                    SizedBox(width=10),
                    Button(text="error()", type="danger", on_click=lambda: msg.error("错误快捷方法！")),
                    SizedBox(width=10),
                    Button(text="info()", type="info", on_click=lambda: msg.info("信息快捷方法！")),
                ]
            ),
            SizedBox(height=30),

            Text(text="3  自定义时长", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 duration 控制显示时长（毫秒）", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="2秒消失", type="primary", plain=True, on_click=lambda: msg.show("2秒后消失", duration=2000)),
                    SizedBox(width=10),
                    Button(text="5秒消失", type="primary", plain=True, on_click=lambda: msg.show("5秒后消失", duration=5000)),
                    SizedBox(width=10),
                    Button(text="10秒消失", type="primary", plain=True, on_click=lambda: msg.show("10秒后消失", duration=10000)),
                ]
            ),
            SizedBox(height=30),

            Text(text="4  带关闭按钮", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="closable=True 显示手动关闭按钮", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="可关闭消息", type="primary", on_click=lambda: msg.show("点击 × 关闭", closable=True)),
                    SizedBox(width=10),
                    Button(text="批量消息", type="primary", on_click=lambda: [
                        msg.success("消息 1"),
                        msg.warning("消息 2"),
                        msg.error("消息 3"),
                    ]),
                ]
            ),
            SizedBox(height=30),

            Text(text="💡 提示：点击上方按钮体验消息提示效果", type="info", font_size=12),
            SizedBox(height=10),
        ],
        spacing=10
    )

    window = Window(
        title="Message 消息提示组件完整演示",
        width=800,
        height=450,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    window.add_child(msg)
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Message 消息提示组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础消息类型 - success/warning/error/info")
    print("  2. 快捷方法")
    print("  3. 自定义时长")
    print("  4. 带关闭按钮")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
