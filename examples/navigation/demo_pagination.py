#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Pagination 分页器组件完整功能演示
展示页码导航、上一页/下一页、每页条数等效果
"""

from tiny_gui.ui import Column, ComponentSize, ListView, Pagination, SizedBox, Text, Window


def create_demo_window():
    content = Column(
        children=[
            Text(text="Pagination 分页器组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示页码导航、上一页/下一页、总条数等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础分页", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="简单分页导航", type="info", font_size=12),
            SizedBox(height=15),
            Pagination(total=100, page_size=10),
            SizedBox(height=30),
            Text(text="2  大量数据分页", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="总条数较多时显示页码省略", type="info", font_size=12),
            SizedBox(height=15),
            Pagination(total=500, page_size=10),
            SizedBox(height=30),
            Text(text="3  当前页码高亮", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 current 设置当前页", type="info", font_size=12),
            SizedBox(height=15),
            Pagination(total=200, page_size=20, current=5),
            SizedBox(height=30),
            Text(text="4  不显示总条数", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="show_total=False 隐藏总条数", type="info", font_size=12),
            SizedBox(height=15),
            Pagination(total=150, page_size=10, show_total=False),
            SizedBox(height=30),
            Text(text="5  不同尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（pagination_item_size/font_size）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="Small (size=small)"),
                    SizedBox(height=8),
                    Pagination(total=100, page_size=10, size="small"),
                    SizedBox(height=15),
                    Text(text="Default（默认档）"),
                    SizedBox(height=8),
                    Pagination(total=100, page_size=10),
                    SizedBox(height=15),
                    Text(text="Large (size=large)"),
                    SizedBox(height=8),
                    Pagination(total=100, page_size=10, size=ComponentSize.LARGE),
                    SizedBox(height=15),
                    Text(text="Large + btn_size=36（具体值覆盖）"),
                    SizedBox(height=8),
                    Pagination(total=100, page_size=10, size="large", btn_size=36),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Pagination 分页器组件完整演示",
        width=800,
        height=850,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Pagination 分页器组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础分页")
    print("  2. 大量数据分页（页码省略）")
    print("  3. 当前页码高亮")
    print("  4. 不显示总条数")
    print("  5. 不同尺寸")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
