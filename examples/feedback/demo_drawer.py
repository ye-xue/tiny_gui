#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Drawer 抽屉面板组件完整功能演示
展示四个方向滑出、标题、自定义内容等效果
"""

from tiny_gui.ui import Button, Column, Drawer, ListView, Row, SizedBox, Text, Window
from tiny_gui.ui.enums import DrawerDirection


def create_demo_window():
    drawer_right = Drawer(
        title="右侧抽屉",
        child=Column(
            children=[
                Text(text="这是右侧抽屉的内容区域"),
                SizedBox(height=15),
                Text(text="可以放置任意组件", type="info"),
                SizedBox(height=15),
                Button(text="关闭", type="primary", on_click=lambda: drawer_right.hide()),
            ],
            spacing=0,
        ),
        direction=DrawerDirection.RIGHT,
        on_close=lambda: print("右侧抽屉已关闭"),
    )

    drawer_left = Drawer(
        title="左侧抽屉",
        child=Column(
            children=[
                Text(text="这是左侧抽屉的内容"),
                SizedBox(height=15),
                Text(text="可以放置导航菜单等", type="info"),
                SizedBox(height=15),
                Button(text="关闭", type="primary", on_click=lambda: drawer_left.hide()),
            ],
            spacing=0,
        ),
        direction=DrawerDirection.LEFT,
    )

    drawer_top = Drawer(
        title="顶部抽屉",
        child=Column(
            children=[
                Text(text="这是顶部滑出的抽屉"),
                SizedBox(height=15),
                Button(text="关闭", type="primary", on_click=lambda: drawer_top.hide()),
            ],
            spacing=0,
        ),
        direction=DrawerDirection.TOP,
    )

    drawer_bottom = Drawer(
        title="底部抽屉",
        child=Column(
            children=[
                Text(text="这是底部滑出的抽屉"),
                SizedBox(height=15),
                Button(text="关闭", type="primary", on_click=lambda: drawer_bottom.hide()),
            ],
            spacing=0,
        ),
        direction=DrawerDirection.BOTTOM,
    )

    drawer_narrow = Drawer(
        title="窄抽屉",
        child=Column(
            children=[
                Text(text="宽度为 300px 的抽屉"),
                SizedBox(height=10),
                Text(text="适合简单的设置面板", type="info"),
            ],
            spacing=0,
        ),
        on_close=lambda: print("窄抽屉已关闭"),
    )

    service_holder = {}

    def close_service_drawer():
        handle = service_holder.get("handle")
        if handle is not None and handle.is_open:
            handle.close()

    def open_service_drawer():
        service_holder["handle"] = window.drawer.open(
            title="命令式抽屉",
            direction="right",
            child=Column(
                children=[
                    Text(text="window.drawer.open 打开的抽屉"),
                    SizedBox(height=15),
                    Text(text="每次调用新建实例，关闭后自动销毁", type="info"),
                    SizedBox(height=15),
                    Button(text="关闭", type="primary", on_click=close_service_drawer),
                ],
                spacing=0,
            ),
        )

    content = Column(
        children=[
            Text(text="Drawer 抽屉面板组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示四个方向滑出、标题、自定义内容等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  四个方向", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 direction 控制滑出方向", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="右侧抽屉", type="primary", on_click=lambda: drawer_right.show()),
                    SizedBox(width=10),
                    Button(text="左侧抽屉", type="primary", on_click=lambda: drawer_left.show()),
                    SizedBox(width=10),
                    Button(text="顶部抽屉", type="primary", on_click=lambda: drawer_top.show()),
                    SizedBox(width=10),
                    Button(text="底部抽屉", type="primary", on_click=lambda: drawer_bottom.show()),
                ]
            ),
            SizedBox(height=30),
            Text(text="2  自定义尺寸", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 width/height 自定义抽屉大小", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text="窄抽屉 (300px)",
                type="primary",
                plain=True,
                on_click=lambda: drawer_narrow.show(),
            ),
            SizedBox(height=30),
            Text(text="3  命令式（window.drawer.open）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="无需预先创建组件；每次调用新建实例，关闭后自动销毁", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text="window.drawer.open 打开抽屉",
                type="primary",
                plain=True,
                on_click=open_service_drawer,
            ),
            SizedBox(height=30),
            Text(text="💡 提示：点击按钮体验抽屉滑出效果", type="info", font_size=12),
            SizedBox(height=10),
        ],
        spacing=10,
    )

    window = Window(
        title="Drawer 抽屉面板组件完整演示",
        width=800,
        height=500,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    window.add_child(drawer_right)
    window.add_child(drawer_left)
    window.add_child(drawer_top)
    window.add_child(drawer_bottom)
    window.add_child(drawer_narrow)
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Drawer 抽屉面板组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 四个方向 - right/left/top/bottom")
    print("  2. 自定义尺寸")
    print("  3. 命令式 - window.drawer.open(child=...)")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
