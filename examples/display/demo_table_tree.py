#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Table 树形数据行完整功能演示
展示分类树表、默认展开、排序 / 筛选、行选择、详情展开与分页
"""

from tiny_gui.ui import Column, ListView, SizedBox, Table, Text, Window
from tiny_gui.ui.display.virtual_table import TableColumn


def _category_tree():
    return [
        {
            "key": "digital",
            "name": "数码产品",
            "amount": 128000,
            "children": [
                {"key": "phone", "name": "手机", "amount": 86000},
                {"key": "laptop", "name": "笔记本", "amount": 42000},
            ],
        },
        {
            "key": "home",
            "name": "家居用品",
            "amount": 56000,
            "children": [
                {"key": "desk", "name": "桌椅", "amount": 26000},
                {"key": "light", "name": "灯具", "amount": 18000},
                {"key": "bed", "name": "床品", "amount": 12000},
            ],
        },
        {
            "key": "office",
            "name": "办公耗材",
            "amount": 21000,
            "children": [
                {"key": "paper", "name": "纸张", "amount": 9000},
                {"key": "pen", "name": "文具", "amount": 7000},
            ],
        },
        {"key": "other", "name": "其他", "amount": 3000},
    ]


def create_demo_window():
    columns = [
        TableColumn(data_index="name", title="分类", width=260, sorter=True, filterable=True),
        TableColumn(data_index="amount", title="销售额", width=160, align="right", sorter=True),
    ]

    table = Table(
        columns=columns,
        data_source=_category_tree(),
        row_key="key",
        default_expand_all_rows=True,
        row_selection={"type": "checkbox", "check_strictly": False},
        pagination={"page_size": 5},
        expandable=True,
        expand_render=lambda record, index: Text(text=f"{record['name']} 的详情说明", color="info"),
        indent_size=15,
    )

    content = Column(
        children=[
            Text(text="Table 树形数据行完整演示", font_size=24, strong=True),
            SizedBox(height=5),
            Text(
                text="树形数据：展开 / 收起、逐层排序筛选、级联选择（半选）、页内全选含折叠子行、分页",
                color="info",
                font_size=14,
            ),
            SizedBox(height=20),
            Text(
                text="点击箭头展开/收起；勾选父行级联子行；表头全选包含当前页折叠子行",
                color="secondary",
                font_size=12,
            ),
            SizedBox(height=12),
            SizedBox(height=460, child=table),
        ],
        spacing=0,
        main_axis_align="start",
    )

    window = Window(
        title="Table 树形数据行完整演示",
        width=900,
        height=700,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Table 树形数据行完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 分类树表（默认展开全部）")
    print("  2. 逐层排序 / 筛选")
    print("  3. 父子级联选择（check_strictly=False，含半选）")
    print("  4. 页内全选（含折叠子行）")
    print("  5. 分页与详情展开共存")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
