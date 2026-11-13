#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Dropdown 下拉菜单演示
展示点击/悬停触发、危险项/禁用项/分割线、受控 open 与 placement
"""

from tiny_gui import create_signal
from tiny_gui.ui import (
    Button,
    Column,
    Dropdown,
    ListView,
    MenuItem,
    Row,
    SizedBox,
    Text,
    Window,
)


def create_demo_window():
    selected, set_selected = create_signal("尚未选择菜单项")

    def report(key: str):
        set_selected(f"选中的菜单项：{key}")

    items = [
        MenuItem("edit", "编辑"),
        MenuItem("copy", "复制"),
        MenuItem("rename", "重命名"),
        MenuItem("delete", "删除", divided=True, danger=True),
        MenuItem("archive", "归档（禁用）", disabled=True),
    ]

    controlled, set_controlled = create_signal(False)
    controlled_dropdown = Dropdown(
        trigger=Button(text="受控 Dropdown"),
        items=[
            MenuItem("profile", "个人资料"),
            MenuItem("settings", "设置"),
            MenuItem("logout", "退出登录", divided=True, danger=True),
        ],
        open=controlled,
        on_open_change=set_controlled,
        placement="bottomLeft",
        on_select=lambda key, item: report(key),
    )

    content = Column(
        children=[
            Text(text="Dropdown 下拉菜单", font_size=24, strong=True),
            SizedBox(height=5),
            Text(text="点击/悬停触发 + danger/disabled/divided + 受控 open + placement", color="info", font_size=14),
            SizedBox(height=24),
            Text(text="1  点击触发（danger / disabled / divided）", font_size=18, strong=True),
            SizedBox(height=12),
            Row(
                children=[
                    Dropdown(
                        trigger=Button(text="更多操作"),
                        items=items,
                        placement="bottomLeft",
                        on_select=lambda key, item: report(key),
                    ),
                    SizedBox(width=12),
                    Dropdown(
                        trigger=Button(text="右对齐弹出", variant="filled"),
                        items=items,
                        placement="bottomRight",
                        on_select=lambda key, item: report(key),
                    ),
                ],
                spacing=0,
            ),
            SizedBox(height=30),
            Text(text="2  悬停触发", font_size=18, strong=True),
            SizedBox(height=12),
            Dropdown(
                trigger=Button(text="悬停展开菜单"),
                items=items,
                trigger_mode="hover",
                placement="bottom",
                on_select=lambda key, item: report(key),
            ),
            SizedBox(height=30),
            Text(text="3  受控 open（open / on_open_change）", font_size=18, strong=True),
            SizedBox(height=12),
            Row(
                children=[
                    controlled_dropdown,
                    SizedBox(width=12),
                    Button(text="打开菜单", on_click=lambda e: set_controlled(True)),
                    SizedBox(width=8),
                    Button(text="关闭菜单", on_click=lambda e: set_controlled(False)),
                ],
                spacing=0,
            ),
            SizedBox(height=30),
            Text(text=selected, color="info", font_size=12),
            SizedBox(height=30),
        ],
        spacing=8,
        cross_axis_align="start",
    )

    window = Window(
        title="Dropdown 下拉菜单",
        width=760,
        height=560,
        children=[ListView(padding=20, child=content)],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Dropdown 下拉菜单演示")
    print("=" * 70)
    print("演示内容：")
    print("  1. 点击触发：danger / disabled / divided 菜单项")
    print("  2. 悬停触发（移出后延迟关闭）")
    print("  3. 受控 open + placement")
    print("=" * 70)
    create_demo_window().run()
