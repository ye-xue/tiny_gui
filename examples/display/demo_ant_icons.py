#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Ant Design Outlined 图标库完整展示
展示所有 447 个 Ant Design 线框风格图标
"""
from tiny_gui.ui import Window, Column, Text, SizedBox, ListView, Wrap
from tiny_gui.ui.display import icons as _icons


def _make_icon_grid_with_labels(class_names, icon_size=20, spacing=6):
    children = []
    for name in class_names:
        fn = getattr(_icons, name, None)
        if fn:
            children.append(
                Column(
                    children=[
                        fn(size=icon_size, color="#333333"),
                        SizedBox(height=2),
                        Text(text=name, font_size=8, type="info"),
                    ],
                    spacing=0,
                )
            )
    return Wrap(children=children, spacing=spacing, run_spacing=spacing + 2)


def create_demo_window():
    icon_count = len(_icons.__all__)

    content = Column(
        children=[
            Text(text="Ant Design Outlined 图标库", font_size=24, bold=True),
            SizedBox(height=5),
            Text(
                text=f"共 {icon_count} 个线框风格图标  |  基于 @ant-design/icons-svg v4.4.2",
                type="info", font_size=14,
            ),
            SizedBox(height=5),
            Text(
                text="按类名导入：from tiny_gui.ui.display.icons import Home, Search, User",
                type="info", font_size=12,
            ),
            SizedBox(height=20),
            _make_icon_grid_with_labels(
                sorted(_icons.__all__),
                icon_size=18,
                spacing=4,
            ),
        ],
        spacing=10,
    )

    window = Window(
        title="Ant Design Outlined 图标库",
        width=960,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    window = create_demo_window()
    window.run()
