#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
EmptyState 空状态组件演示

展示 ListView / Tree 在数据为空时复用统一空状态。
"""

from tiny_gui.ui import (
    Button,
    Column,
    EmptyState,
    ListView,
    SizedBox,
    Text,
    Tree,
    Window,
)


def create_demo_window():
    status = Text(text="点击“新建项目”按钮查看回调")

    def on_create():
        status.text = "已触发新建项目回调"

    empty_state = EmptyState(
        text="暂无项目",
        description="创建第一个项目开始使用",
        action=Button(text="新建项目", type="primary", on_click=on_create),
    )

    content = Column(
        children=[
            Text(text="EmptyState 空状态演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(
                text="ListView / Tree 在数据为空时显示统一空状态，支持图标、描述与操作按钮",
                type="info",
                font_size=14,
            ),
            SizedBox(height=30),
            Text(text="1  ListView 空状态", font_size=18, bold=True),
            SizedBox(height=10),
            SizedBox(height=240, child=ListView(empty=empty_state)),
            SizedBox(height=8),
            status,
            SizedBox(height=30),
            Text(text="2  Tree 空状态", font_size=18, bold=True),
            SizedBox(height=10),
            SizedBox(height=160, child=Tree(nodes=[], empty=EmptyState(text="暂无树节点"))),
        ]
    )

    return Window(
        title="EmptyState 演示",
        width=760,
        height=620,
        children=[ListView(padding=20, child=content)],
    )


if __name__ == "__main__":
    print("=" * 70)
    print("-> EmptyState 空状态组件演示")
    print("=" * 70)
    create_demo_window().run()
