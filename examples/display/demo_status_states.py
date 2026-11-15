#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
小型状态能力演示
Badge.status / Spin.tip·delay / Switch.loading / Alert.banner·action /
CheckableTag / Progress.status / Collapse.expand_icon
"""

from tiny_gui.ui import (
    Alert,
    Badge,
    Button,
    CheckableTag,
    Collapse,
    CollapseItem,
    Column,
    ListView,
    Progress,
    Row,
    SizedBox,
    Spin,
    Switch,
    Text,
    Window,
)


def create_demo_window():
    content = Column(
        children=[
            Text(text="小型状态能力演示", font_size=24, strong=True),
            SizedBox(height=5),
            Text(text="Badge / Spin / Switch / Alert / Tag / Progress / Collapse", color="info", font_size=14),
            SizedBox(height=24),
            Text(text="1  Badge.status", font_size=18, strong=True),
            SizedBox(height=10),
            Row(
                children=[
                    Badge(status="success", text="成功"),
                    SizedBox(width=16),
                    Badge(status="processing", text="进行中"),
                    SizedBox(width=16),
                    Badge(status="default", text="默认"),
                    SizedBox(width=16),
                    Badge(status="warning", text="警告"),
                    SizedBox(width=16),
                    Badge(status="error", text="错误"),
                ]
            ),
            SizedBox(height=30),
            Text(text="2  Spin tip / delay", font_size=18, strong=True),
            SizedBox(height=10),
            Row(
                children=[
                    Spin(tip="加载中..."),
                    SizedBox(width=24),
                    Spin(tip="延迟 2 秒后出现动画", delay=2.0),
                ]
            ),
            SizedBox(height=30),
            Text(text="3  Switch.loading（禁止切换）", font_size=18, strong=True),
            SizedBox(height=10),
            Row(
                children=[
                    Switch(checked=True, loading=True),
                    SizedBox(width=16),
                    Switch(checked=False, loading=True),
                ]
            ),
            SizedBox(height=30),
            Text(text="4  Alert banner / action", font_size=18, strong=True),
            SizedBox(height=10),
            Alert(
                title="横幅提示",
                description="banner=True 无圆角/边框，适合页面顶部提示。",
                banner=True,
                type="warning",
            ),
            SizedBox(height=10),
            Alert(
                title="带操作",
                description="右侧可放置操作按钮。",
                type="info",
                action=Button(text="查看详情", size="small", type="primary"),
            ),
            SizedBox(height=30),
            Text(text="5  CheckableTag", font_size=18, strong=True),
            SizedBox(height=10),
            Row(
                children=[
                    CheckableTag(text="已选中", checked=True),
                    SizedBox(width=10),
                    CheckableTag(text="可点击切换", checked=False),
                ]
            ),
            SizedBox(height=30),
            Text(text="6  Progress.status", font_size=18, strong=True),
            SizedBox(height=10),
            Column(
                children=[
                    Progress(percent=100, status="success"),
                    Progress(percent=60, status="exception"),
                    Progress(percent=40),
                ],
                spacing=8,
                cross_axis_align="stretch",
            ),
            SizedBox(height=30),
            Text(text="7  Collapse.expand_icon", font_size=18, strong=True),
            SizedBox(height=10),
            Collapse(
                active_key=["a"],
                expand_icon=lambda expanded: Text("-" if expanded else "+", color="primary"),
                items=[
                    CollapseItem(key="a", label="自定义展开图标", children=Text("当前是展开状态")),
                    CollapseItem(key="b", label="第二个面板", children=Text("面板内容")),
                ],
            ),
            SizedBox(height=30),
        ],
        spacing=8,
        cross_axis_align="start",
    )

    window = Window(
        title="小型状态能力演示",
        width=780,
        height=900,
        children=[ListView(padding=20, child=content)],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("小型状态能力演示")
    print("=" * 70)
    print("Badge.status / Spin.tip·delay / Switch.loading / Alert.banner·action")
    print("CheckableTag / Progress.status / Collapse.expand_icon")
    print("=" * 70)
    create_demo_window().run()
