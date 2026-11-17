#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Empty 空状态组件演示

展示 ListView / Tree 在数据为空时复用统一空状态。
ListView 的“新建项目”按钮会真实添加项目，验证有数据时空状态自动消失。
"""

from tiny_gui.ui import (
    Button,
    Column,
    Empty,
    ListView,
    Row,
    SizedBox,
    Spacer,
    Tag,
    Text,
    Tree,
    Window,
)


def create_demo_window():
    projects = []
    next_index = 0
    holder = {}

    status = Text(text="当前 0 个项目，列表显示空状态", font_size=14)

    def on_create(event):
        nonlocal next_index
        project_list = holder["list"]
        next_index += 1
        row = Row(
            padding=8,
            children=[
                Text(text=f"项目 {next_index:02d}", strong=True),
                Spacer(),
                Tag(text="进行中", color="success"),
            ],
        )
        projects.append(row)
        project_list.add_child(row)
        project_list.request_layout()
        status.text = f"已新建 {len(projects)} 个项目，空状态已隐藏"

    def on_clear(event):
        nonlocal next_index
        project_list = holder["list"]
        if not projects:
            status.text = "当前没有项目，无需清空"
            return
        for row in projects:
            project_list.remove_child(row)
        projects.clear()
        next_index = 0
        project_list.request_layout()
        status.text = "项目已清空，空状态重新出现"

    empty_state = Empty(
        description="暂无项目",
        details="创建第一个项目开始使用",
        children=[Button(text="新建项目", type="primary", on_click=on_create)],
    )

    project_list = ListView(spacing=4, empty=empty_state)
    holder["list"] = project_list

    content = Column(
        children=[
            Text(text="Empty 空状态演示", font_size=24, strong=True),
            SizedBox(height=5),
            Text(text="ListView / Tree 在数据为空时显示统一空状态，支持图标、描述与操作按钮", color="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  ListView 空状态", font_size=18, strong=True),
            SizedBox(height=10),
            SizedBox(height=240, child=project_list),
            SizedBox(height=8),
            Row(
                spacing=12,
                children=[
                    status,
                    Button(text="清空项目", on_click=on_clear),
                ],
            ),
            SizedBox(height=30),
            Text(text="2  Tree 空状态", font_size=18, strong=True),
            SizedBox(height=10),
            SizedBox(height=160, child=Tree(tree_data=[], empty=Empty(description="暂无树节点"))),
        ]
    )

    return Window(
        title="Empty 演示",
        width=760,
        height=620,
        children=[ListView(padding=20, child=content)],
    )


if __name__ == "__main__":
    print("=" * 70)
    print("-> Empty 空状态组件演示")
    print("=" * 70)
    create_demo_window().run()
