#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
VirtualTable 虚拟滚动表格演示

演示内容：
1. 大数据量虚拟滚动 - data 模式
2. row_builder 延迟构建 - 万级数据
3. 排序交互
4. 斑马纹与边框
"""

from tiny_gui.ui import (
    Window, Column, Row, Text, SizedBox,
    Container, VirtualTable, Divider,
)
from tiny_gui.ui.display.table import TableColumn
from tiny_gui.ui.enums import TableColumnAlign, ScrollbarMode


def create_demo_window():
    # ===== 列定义 =====
    columns = [
        TableColumn(key="id", title="ID", width=60, align=TableColumnAlign.CENTER),
        TableColumn(key="name", title="姓名", width=120),
        TableColumn(key="age", title="年龄", width=80, align=TableColumnAlign.CENTER),
        TableColumn(key="city", title="城市", width=120),
        TableColumn(key="score", title="分数", width=80, align=TableColumnAlign.CENTER, sortable=True),
        TableColumn(key="grade", title="等级", width=80, align=TableColumnAlign.CENTER),
    ]

    # ===== 1. data 模式 =====
    import random
    random.seed(42)
    cities = ["北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "南京"]
    names = ["张三", "李四", "王五", "赵六", "孙七", "周八", "吴九", "郑十"]
    grades = ["A", "B", "C", "D"]

    data = []
    for i in range(500):
        score = random.randint(50, 100)
        data.append({
            "id": str(i + 1),
            "name": random.choice(names),
            "age": str(random.randint(20, 45)),
            "city": random.choice(cities),
            "score": str(score),
            "grade": grades[min(score // 10 - 5, 3)] if score >= 60 else "D",
        })

    # ===== 2. row_builder 模式 =====
    def row_builder(i):
        score = (i * 37 + 13) % 51 + 50
        return {
            "id": str(i + 1),
            "name": names[i % len(names)],
            "age": str(20 + i % 26),
            "city": cities[i % len(cities)],
            "score": str(score),
            "grade": "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D",
        }

    content = Column(
        children=[
            Text(text="VirtualTable 虚拟滚动表格演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="仅渲染可见行，支持万级数据量流畅滚动", type="info", font_size=14),
            SizedBox(height=30),

            # ===== 1. data 模式 (500 行) =====
            Text(text="1  data 模式 (500 行)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="直接传入数据列表，适合已知数据集", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=250, color="#FFFFFF", border_radius=8,
                border_color="#DCDFE6", border_width=1,
                child=VirtualTable(
                    columns=columns,
                    data=data,
                    stripe=True,
                    border=True,
                    row_height=36,
                    header_height=40,
                ),
            ),
            SizedBox(height=5),
            Text(text="500 行数据，仅渲染可见行，点击表头可排序", type="info", font_size=12),
            SizedBox(height=30),

            # ===== 2. row_builder 模式 (10000 行) =====
            Text(text="2  row_builder 模式 (10000 行)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="延迟构建行数据，适合超大数据集", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=250, color="#FFFFFF", border_radius=8,
                border_color="#DCDFE6", border_width=1,
                child=VirtualTable(
                    columns=columns,
                    row_count=10000,
                    row_builder=row_builder,
                    stripe=True,
                    border=True,
                    row_height=36,
                    header_height=40,
                ),
            ),
            SizedBox(height=5),
            Text(text="10000 行数据，按需构建行数据，内存占用极低", type="info", font_size=12),
            SizedBox(height=30),

            # ===== 3. 无斑马纹 =====
            Text(text="3  无斑马纹 (stripe=False)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="简洁风格，适合信息密度低的场景", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=200, color="#FFFFFF", border_radius=8,
                border_color="#DCDFE6", border_width=1,
                child=VirtualTable(
                    columns=columns[:4],  # 只显示前4列
                    data=data[:100],
                    stripe=False,
                    border=True,
                    row_height=40,
                    header_height=44,
                ),
            ),
        ],
        spacing=0,
    )

    return Window(
        title="VirtualTable 虚拟滚动表格演示",
        width=700,
        height=900,
        child=content,
    )


if __name__ == "__main__":
    print("=" * 60)
    print("VirtualTable 虚拟滚动表格演示")
    print("=" * 60)
    print()
    print("  1. data 模式 (500 行)")
    print("  2. row_builder 模式 (10000 行)")
    print("  3. 无斑马纹 (stripe=False)")
    print()
    print("  提示：使用鼠标滚轮滚动表格，点击表头排序")
    print("=" * 60)

    window = create_demo_window()
    window.run()
