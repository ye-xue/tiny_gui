#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Alert 警告横幅组件完整功能演示
展示成功/警告/危险/信息四种类型、标题描述、可关闭等效果
"""

from tiny_gui.ui import Window, Column, Row, Text, Alert, SizedBox, Divider, ListView
from tiny_gui.ui.enums import ComponentType


def create_demo_window():
    content = Column(
        children=[
            Text(text="Alert 警告横幅组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示成功/警告/危险/信息四种类型", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础警告", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="四种预设类型的警告横幅", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Alert(title="成功提示", message="操作已成功完成", type=ComponentType.SUCCESS),
                    SizedBox(height=10),
                    Alert(title="警告提示", message="请注意此项操作的风险", type=ComponentType.WARNING),
                    SizedBox(height=10),
                    Alert(title="错误提示", message="操作执行失败，请重试", type=ComponentType.DANGER),
                    SizedBox(height=10),
                    Alert(title="信息提示", message="这是一条信息说明", type=ComponentType.INFO),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="2  可关闭的警告", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="closable=True 显示关闭按钮", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Alert(
                        title="可关闭的成功提示", message="点击右侧 × 关闭", type=ComponentType.SUCCESS, closable=True
                    ),
                    SizedBox(height=10),
                    Alert(
                        title="可关闭的警告提示", message="点击右侧 × 关闭", type=ComponentType.WARNING, closable=True
                    ),
                    SizedBox(height=10),
                    Alert(
                        title="可关闭的错误提示", message="点击右侧 × 关闭", type=ComponentType.DANGER, closable=True
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="3  仅标题的警告", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="不设置 message 仅显示标题", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Alert(title="仅标题 - 成功", type=ComponentType.SUCCESS),
                    SizedBox(height=10),
                    Alert(title="仅标题 - 警告", type=ComponentType.WARNING),
                    SizedBox(height=10),
                    Alert(title="仅标题 - 危险", type=ComponentType.DANGER),
                    SizedBox(height=10),
                    Alert(title="仅标题 - 信息", type=ComponentType.INFO),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="4  居中显示", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="center=True 居中文字", type="info", font_size=12),
            SizedBox(height=15),
            Alert(title="居中显示的成功提示", message="文字居中显示效果", type=ComponentType.SUCCESS, center=True),
            SizedBox(height=10),
            Alert(title="居中警告信息", message="请谨慎操作", type=ComponentType.WARNING, center=True),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Alert 警告横幅组件完整演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Alert 警告横幅组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础警告 - 四种类型")
    print("  2. 可关闭的警告")
    print("  3. 仅标题的警告")
    print("  4. 居中显示")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
