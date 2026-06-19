#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
VirtualTable 入门演示
展示基础表格、斑马纹、边框等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, VirtualTable, TableColumn, SizedBox, Divider, ListView
from tiny_gui.ui.enums import TableColumnAlign


def create_demo_window():
    columns = [
        TableColumn(key="name", title="姓名", width=120),
        TableColumn(key="age", title="年龄", width=80, align=TableColumnAlign.CENTER),
        TableColumn(key="city", title="城市", width=120),
        TableColumn(key="score", title="分数", width=80, align=TableColumnAlign.CENTER, sortable=True),
        TableColumn(key="grade", title="等级", width=80, align=TableColumnAlign.CENTER),
    ]

    data = [
        {"name": "张三", "age": 25, "city": "北京", "score": 95, "grade": "A"},
        {"name": "李四", "age": 30, "city": "上海", "score": 88, "grade": "B"},
        {"name": "王五", "age": 22, "city": "广州", "score": 92, "grade": "A"},
        {"name": "赵六", "age": 28, "city": "深圳", "score": 78, "grade": "C"},
        {"name": "孙七", "age": 35, "city": "杭州", "score": 85, "grade": "B"},
    ]

    more_data = [
        {"name": "张三", "age": 25, "city": "北京", "score": 95, "grade": "A"},
        {"name": "李四", "age": 30, "city": "上海", "score": 88, "grade": "B"},
        {"name": "王五", "age": 22, "city": "广州", "score": 92, "grade": "A"},
        {"name": "赵六", "age": 28, "city": "深圳", "score": 78, "grade": "C"},
        {"name": "孙七", "age": 35, "city": "杭州", "score": 85, "grade": "B"},
        {"name": "周八", "age": 27, "city": "成都", "score": 91, "grade": "A"},
        {"name": "吴九", "age": 32, "city": "武汉", "score": 76, "grade": "C"},
        {"name": "郑十", "age": 26, "city": "南京", "score": 89, "grade": "B"},
    ]

    content = Column(
        children=[
            Text(text="VirtualTable 入门演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示基础表格、斑马纹、排序等效果（使用 VirtualTable）", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础表格", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="展示行列结构的数据", type="info", font_size=12),
            SizedBox(height=15),
            VirtualTable(columns=columns, records=data, row_height=36, header_height=40),
            SizedBox(height=30),

            Text(text="2  斑马纹表格", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="stripe=True 启用斑马纹", type="info", font_size=12),
            SizedBox(height=15),
            VirtualTable(columns=columns, records=data, stripe=True, row_height=36, header_height=40),
            SizedBox(height=30),

            Text(text="3  带边框表格", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="border=True 显示单元格边框", type="info", font_size=12),
            SizedBox(height=15),
            VirtualTable(columns=columns, records=data, border=True, row_height=36, header_height=40),
            SizedBox(height=30),

            Text(text="4  大数据量表格（虚拟滚动）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="支持虚拟滚动，高效渲染大量数据", type="info", font_size=12),
            SizedBox(height=15),
            VirtualTable(columns=columns, records=more_data, stripe=True, border=True, row_height=36, header_height=40),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="VirtualTable 入门演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("VirtualTable 入门演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础表格 - 行列数据展示")
    print("  2. 斑马纹表格")
    print("  3. 带边框表格")
    print("  4. 大数据量表格（虚拟滚动）")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
