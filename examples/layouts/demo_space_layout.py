#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Space / Layout 演示
- Space：水平/垂直/换行间距容器
- Layout：Header / Sider / Content / Footer 页面骨架
"""

from tiny_gui.core import Color
from tiny_gui.ui import (
    Button,
    Container,
    Content,
    Footer,
    Header,
    Layout,
    ListView,
    Sider,
    SizedBox,
    Space,
    Text,
    VBox,
    Window,
)


def create_demo_window():
    space_section = VBox(
        children=[
            Text(text="1  Space 间距容器", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="size 支持 small/middle/medium/large（8/16/16/24）或整数像素", color="info", font_size=12),
            SizedBox(height=10),
            Space(
                size="small",
                children=[
                    Button(text="取消"),
                    Button(text="保存草稿", variant="filled"),
                    Button(text="提交", type="primary"),
                ],
            ),
            SizedBox(height=14),
            Text(text="size=middle（等价 medium=16）", color="info", font_size=12),
            SizedBox(height=8),
            Space(
                size="middle",
                children=[Button(text="上一页"), Button(text="下一页", type="primary")],
            ),
            SizedBox(height=14),
            Text(text="align=baseline：按首行文本基线对齐", color="info", font_size=12),
            SizedBox(height=8),
            Space(
                align="baseline",
                size=12,
                children=[
                    Text("14px 文本"),
                    Text("24px 文本", font_size=24),
                    Button(text="按钮"),
                ],
            ),
            SizedBox(height=14),
            Text(text="separator：相邻项之间插入分隔（组件或字符串）", color="info", font_size=12),
            SizedBox(height=8),
            Space(
                size=8,
                separator="|",
                children=[Text("编辑"), Text("复制"), Text("删除")],
            ),
            SizedBox(height=14),
            Text(text="垂直间距（direction=vertical, size=12）", color="info", font_size=12),
            SizedBox(height=8),
            Space(
                direction="vertical",
                size=12,
                align="start",
                children=[Text("第一行"), Text("第二行"), Text("第三行")],
            ),
            SizedBox(height=14),
            Text(text="自动换行（wrap=True）", color="info", font_size=12),
            SizedBox(height=8),
            Container(
                width=420,
                child=Space(
                    wrap=True,
                    size=8,
                    children=[Button(text=f"标签 {i}") for i in range(8)],
                ),
            ),
            SizedBox(height=28),
        ],
        spacing=0,
        cross_axis_align="start",
    )

    layout_section = Layout(
        children=[
            Header(child=Text(text="Header：应用标题 / 全局操作", strong=True)),
            Layout(
                children=[
                    Sider(
                        width=180,
                        collapsible=True,
                        collapsed_width=64,
                        child=VBox(
                            children=[Text(text="Sider"), Text(text="导航项 A"), Text(text="导航项 B")],
                            spacing=8,
                        ),
                    ),
                    Content(
                        child=VBox(
                            children=[
                                Text(text="Content", strong=True),
                                Text(text="Header 固定 64px，Footer 固定 64px，Content 自动填满剩余空间。", color="info", font_size=12),
                                Text(text="Sider 固定宽度，右侧嵌套 Layout 自动占用剩余宽度。", color="info", font_size=12),
                                Text(text="Sider collapsible：点击底部触发区折叠/展开（宽度带动画），支持 breakpoint 自动折叠。", color="info", font_size=12),
                            ],
                            spacing=8,
                        )
                    ),
                ]
            ),
            Footer(child=Text(text="Footer：版权与辅助链接", color="info", font_size=12)),
        ]
    )

    content = VBox(
        children=[
            Text(text="Space / Layout", font_size=24, strong=True),
            SizedBox(height=5),
            Text(text="Ant Design Space 与 Layout 骨架", color="info", font_size=14),
            SizedBox(height=24),
            space_section,
            Text(text="2  Layout 页面骨架", font_size=18, strong=True),
            SizedBox(height=10),
            Container(
                width=760,
                height=360,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                border_radius=8,
                child=layout_section,
            ),
            SizedBox(height=30),
        ],
        spacing=8,
        cross_axis_align="start",
    )

    window = Window(
        title="Space / Layout",
        width=820,
        height=760,
        children=[ListView(padding=20, child=content)],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Space / Layout 演示")
    print("=" * 70)
    print("  1. Space：水平 / 垂直 / 换行间距")
    print("  2. Layout：Header / Sider / Content / Footer")
    print("=" * 70)
    create_demo_window().run()
