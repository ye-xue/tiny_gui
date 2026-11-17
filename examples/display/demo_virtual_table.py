#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Table 虚拟滚动表格完整演示

参考: https://visactor.com/vtable

演示内容：
1. 入门 - 基础表格 + 斑马纹 + 边框 + 组合表格
2. 基础特性 - 列类型系统(text/link/progress/checkbox/radio/sequence/image) + 冻结列 + 排序
3. 列宽模式 - fixed/auto/min/max + 手动拖拽调整列宽
4. 响应式数据源 API - create_signal + setter（set_table3_records/set_table4_records）
5. 行键与选择 - row_key + get_select_records/get_select_keys/get_record_by_key
6. 提示与空数据 - tooltip(超长省略提示) + empty_tip(空数据提示)
7. 自定义渲染 - field_format + custom_style + custom_render
8. 单元格编辑 - 双击编辑 + 校验 + 撤销/重做
9. 列筛选 - 表头筛选图标 + filterable + filter_options + filter_func
10. 条件格式化 - 数据条/色阶/图标集
11. 表尾汇总 - summary auto_sum
12. 密度切换 - compact/comfortable/spacious
13. 自定义渲染 + 冻结列 - custom_render + frozen_col_count
14. 分页 + 多列排序 + 行冻结 + scrollbar_mode - pagination/multiple_sort/frozen_row/scrollbar_mode
15. row_count + row_builder 延迟构建 - 超大数据集虚拟滚动
16. 树形数据行 - children 嵌套 + 展开/收起 + 级联选择 + 折叠全选 + 逐层排序筛选 + 分页
"""

from tiny_gui import (
    Button,
    Column,
    ListView,
    Row,
    SizedBox,
    Text,
    Window,
    create_signal,
)
from tiny_gui.core import Color
from tiny_gui.ui import Container, Divider, Table
from tiny_gui.ui.display.virtual_table import TableColumn
from tiny_gui.ui.enums import (
    TableCellType,
    TableColumnAlign,
    TableColumnWidthMode,
)


def create_demo_window():
    import random

    random.seed(42)
    cities = ["北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "南京"]
    names = ["张三", "李四", "王五", "赵六", "孙七", "周八", "吴九", "郑十"]
    statuses = ["进行中", "已完成", "待审核", "已取消"]
    departments = ["研发部", "市场部", "财务部", "人事部", "运营部"]

    # ===== 生成数据 =====
    def make_data(count=200):
        data = []
        for i in range(count):
            score = random.randint(50, 100)
            data.append(
                {
                    "id": 1000 + i,
                    "name": random.choice(names),
                    "age": random.randint(20, 45),
                    "city": random.choice(cities),
                    "department": random.choice(departments),
                    "score": score,
                    "progress": random.randint(10, 100),
                    "active": random.choice([True, False]),
                    "primary": (i % 5 == 0),
                    "status": random.choice(statuses),
                    "link": "查看详情",
                    "avatar": f"U{i + 1}",
                    "description": f"这是第 {i + 1} 位员工的详细描述信息，内容可能很长很长很长很长很长",
                }
            )
        return data

    data = make_data(200)

    # ===== 状态信号 =====
    select_info, set_select_info = create_signal("未选择")
    api_info, set_api_info = create_signal("点击按钮调用响应式数据源 API")
    sort_info, set_sort_info = create_signal("未排序")

    # ===== 自定义样式回调 =====
    def status_style(value, row_data, row_idx):
        """根据状态返回不同颜色"""
        color_map = {
            "进行中": "#E6A23C",
            "已完成": "#67C23A",
            "待审核": "#909399",
            "已取消": "#F56C6C",
        }
        return {"color": color_map.get(value, "#303133")}

    def score_style(value, row_data, row_idx):
        """分数低于60显示红色"""
        if value < 60:
            return {"color": "#F56C6C"}
        elif value >= 90:
            return {"color": "#67C23A"}
        return {"color": "#303133"}

    # ===== 自定义格式化回调 =====
    def format_score(value, row_data, row_idx):
        return f"{value}分"

    def format_description(value, row_data, row_idx):
        """长文本截断显示"""
        if len(str(value)) > 20:
            return str(value)[:20] + "..."
        return str(value)

    # ===== 列定义 =====
    full_columns = [
        TableColumn(
            data_index="seq",
            title="序号",
            width=60,
            align=TableColumnAlign.CENTER,
            cell_type=TableCellType.SEQUENCE,
            resizable=False,
        ),
        TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER, sorter=True),
        TableColumn(data_index="avatar", title="头像", width=60, align=TableColumnAlign.CENTER, cell_type=TableCellType.IMAGE),
        TableColumn(data_index="name", title="姓名", width=80, sorter=True),
        TableColumn(data_index="age", title="年龄", width=60, align=TableColumnAlign.CENTER, sorter=True),
        TableColumn(data_index="city", title="城市", width=80),
        TableColumn(data_index="department", title="部门", width=90),
        TableColumn(
            data_index="score",
            title="分数",
            width=70,
            align=TableColumnAlign.CENTER,
            sorter=True,
            render=format_score,
            cell_style=score_style,
        ),
        TableColumn(data_index="progress", title="完成度", width=110, cell_type=TableCellType.PROGRESS),
        TableColumn(
            data_index="active", title="激活", width=50, align=TableColumnAlign.CENTER, cell_type=TableCellType.CHECKBOX
        ),
        TableColumn(
            data_index="primary", title="主选", width=50, align=TableColumnAlign.CENTER, cell_type=TableCellType.RADIO
        ),
        TableColumn(data_index="status", title="状态", width=80, align=TableColumnAlign.CENTER, cell_style=status_style),
        TableColumn(
            data_index="description",
            title="描述",
            width_mode=TableColumnWidthMode.MIN,
            width=150,
            min_width=120,
            render=format_description,
        ),
        TableColumn(
            data_index="link",
            title="操作",
            width=80,
            align=TableColumnAlign.CENTER,
            cell_type=TableCellType.LINK,
            resizable=False,
        ),
    ]

    # ===== 回调 =====
    def on_select(keys, rows):
        if rows:
            set_select_info(f"已选中 {len(rows)} 行, keys: {list(keys)[:3]}{'...' if len(keys) > 3 else ''}")
        else:
            set_select_info("未选择")

    def on_table_change(pagination, filters, sorter, extra):
        if extra.get("action") != "sort":
            return
        if isinstance(sorter, list):
            sorter = sorter[-1] if sorter else None
        if sorter is None:
            set_sort_info("取消排序")
            return
        order_text = "升序" if sorter["order"] == "ascend" else "降序"
        set_sort_info(f"按 [{sorter['field']}] {order_text}")

    # ===== 1. 完整特性演示 =====
    table1 = Table(
        columns=full_columns,
        data_source=data,
        row_key="id",
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=40,
        default_column_width=100,
        empty_tip={"text": "暂无数据", "icon": "📭"},
        tooltip_enabled=True,
        row_selection={"type": "checkbox", "on_change": lambda keys, rows: on_select(keys, rows)},
        on_change=on_table_change,
    )

    # ===== 2. 列宽模式演示 =====
    width_columns = [
        TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER),
        TableColumn(data_index="name", title="姓名", width=80),
        TableColumn(
            data_index="city", title="城市(自适应)", width_mode=TableColumnWidthMode.AUTO, min_width=80, max_width=150
        ),
        TableColumn(
            data_index="description", title="描述(吸收剩余)", width_mode=TableColumnWidthMode.MIN, width=150, min_width=120
        ),
    ]

    table2 = Table(
        columns=width_columns,
        data_source=data[:50],
        row_key="id",
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=40,
        default_column_width=100,
        tooltip_enabled=True,
    )

    # ===== 3. 响应式数据源 API 演示（create_signal + setter）=====
    api_columns = [
        TableColumn(data_index="seq", title="序号", width=60, align=TableColumnAlign.CENTER, cell_type=TableCellType.SEQUENCE),
        TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER),
        TableColumn(data_index="name", title="姓名", width=80),
        TableColumn(data_index="age", title="年龄", width=60, align=TableColumnAlign.CENTER),
        TableColumn(data_index="city", title="城市", width=80),
    ]

    # 响应式数据源：通过 setter 更新（setter 自动触发表格刷新）
    table3_records, set_table3_records = create_signal(data[:20].copy())

    table3 = Table(
        columns=api_columns,
        data_source=table3_records,
        row_key="id",
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=40,
        row_selection={"type": "checkbox", "on_change": lambda keys, rows: on_select(keys, rows)},
        empty_tip={"text": "点击按钮添加数据", "icon": "📋"},
    )

    # ===== 4. 空数据提示演示 =====
    table4_records, set_table4_records = create_signal([])

    table4 = Table(
        columns=[
            TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER),
            TableColumn(data_index="name", title="姓名", width=120),
        ],
        data_source=table4_records,
        row_key="id",
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=40,
        empty_tip={"text": "暂无数据，请点击下方按钮添加", "icon": "🗂️"},
    )

    # ===== 5. 单元格编辑 + 列筛选 + 条件格式化 + 表尾汇总 =====
    def validate_age(value, row_data, row_idx):
        """年龄校验：18-65"""
        try:
            v = int(value)
            if 18 <= v <= 65:
                return True
            return "年龄必须在 18-65 之间"
        except ValueError:
            return "请输入有效数字"

    def age_filter_func(cell_value, filter_value):
        """年龄筛选函数"""
        if filter_value == "all":
            return True
        elif filter_value == "young":
            return cell_value < 30
        elif filter_value == "middle":
            return 30 <= cell_value < 40
        elif filter_value == "old":
            return cell_value >= 40
        return True

    edit_columns = [
        TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER),
        TableColumn(data_index="name", title="姓名(可编辑)", width=100, editable=True, editor="text"),
        TableColumn(
            data_index="age",
            title="年龄(可编辑)",
            width=90,
            align=TableColumnAlign.CENTER,
            editable=True,
            editor="number",
            validator=validate_age,
            filterable=True,
            filters=[
                {"label": "全部", "value": "all"},
                {"label": "<30", "value": "young"},
                {"label": "30-40", "value": "middle"},
                {"label": ">=40", "value": "old"},
            ],
            on_filter=age_filter_func,
        ),
        TableColumn(
            data_index="score",
            title="分数(数据条)",
            width=120,
            align=TableColumnAlign.CENTER,
            conditional_format={"type": "data_bar", "min": 0, "max": 100, "color": "#4CAF50", "bg_color": "#E0E0E0"},
        ),
        TableColumn(
            data_index="progress",
            title="进度(色阶)",
            width=120,
            align=TableColumnAlign.CENTER,
            conditional_format={
                "type": "color_scale",
                "min": 0,
                "max": 100,
                "min_color": "#FF6B6B",
                "max_color": "#4CAF50",
            },
        ),
        TableColumn(data_index="city", title="城市", width=80),
    ]

    table5 = Table(
        columns=edit_columns,
        data_source=data[:100].copy(),
        row_key="id",
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=40,
        summary={"height": 40, "auto_sum": True, "cells": {"name": {"text": "合计"}}},
    )

    # ===== 6. 多级表头 + 密度切换演示 =====
    group_columns = [
        TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER),
        TableColumn(data_index="name", title="姓名", width=80),
        TableColumn(data_index="age", title="年龄", width=60, align=TableColumnAlign.CENTER),
        TableColumn(data_index="chinese", title="语文", width=70, align=TableColumnAlign.CENTER),
        TableColumn(data_index="math", title="数学", width=70, align=TableColumnAlign.CENTER),
        TableColumn(data_index="english", title="英语", width=70, align=TableColumnAlign.CENTER),
    ]

    header_groups = [
        {"title": "基本信息", "cols": ["id", "name", "age"]},
        {"title": "成绩", "cols": ["chinese", "math", "english"]},
    ]

    # 生成成绩数据
    score_data = []
    for i in range(50):
        score_data.append(
            {
                "id": 100 + i,
                "name": random.choice(names),
                "age": random.randint(18, 25),
                "chinese": random.randint(60, 100),
                "math": random.randint(60, 100),
                "english": random.randint(60, 100),
            }
        )

    table6 = Table(
        columns=group_columns,
        data_source=score_data,
        row_key="id",
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=80,  # 双层表头需要更高
        header_groups=header_groups,
    )

    # ===== 8. 水平滚动 + 动态行高 =====
    h_columns = [TableColumn(data_index=f"c{i}", title=f"第{i}列", width=100) for i in range(25)]
    h_data = []
    for i in range(30):
        row = {f"c{j}": f"数据{i}-{j}" for j in range(25)}
        h_data.append(row)

    table7 = Table(
        columns=h_columns,
        data_source=h_data,
        row_key="",
        row_height=36,
        header_height=40,
        row_height_func=lambda r, i: 30 if i % 3 == 0 else (50 if i % 3 == 1 else 40),
        stripe=True,
        bordered=True,
    )

    # ===== 7. 列拖拽 + 列显示隐藏 + CSV (独立表格，不复用 table3) =====
    drag_columns = [
        TableColumn(
            data_index="seq", title="序号", width=60, align=TableColumnAlign.CENTER, cell_type=TableCellType.SEQUENCE,
            draggable=True,
        ),
        TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER, draggable=True),
        TableColumn(data_index="name", title="姓名", width=80, draggable=True),
        TableColumn(data_index="age", title="年龄", width=60, align=TableColumnAlign.CENTER, draggable=True),
        TableColumn(data_index="city", title="城市", width=80, draggable=True),
    ]

    table8 = Table(
        columns=drag_columns,
        data_source=data[:20].copy(),
        row_key="id",
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=40,
        empty_tip={"text": "点击按钮操作", "icon": "📋"},
    )

    # ===== 9. 自定义渲染 + 冻结列 =====
    # 自定义渲染示例：返回一个带颜色的 Text 组件
    def custom_score_render(value, row_data, row_idx):
        """自定义渲染分数单元格"""
        return f"[{value}分]"  # 返回字符串，会被绘制为文本

    custom_columns = [
        TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER),
        TableColumn(data_index="name", title="姓名", width=80),
        TableColumn(
            data_index="score",
            title="分数(自定义渲染)",
            width=130,
            align=TableColumnAlign.CENTER,
            render=lambda v, r, i: (
                f"⭐ {v}分" if int(v or 0) >= 90 else (f"❌ {v}分" if int(v or 0) < 60 else f"✓ {v}分")
            ),
        ),
        TableColumn(data_index="city", title="城市", width=80),
        TableColumn(data_index="extra", title="扩展", width=100),
    ]

    custom_data = []
    for i in range(15):
        custom_data.append(
            {
                "id": 200 + i,
                "name": random.choice(names),
                "score": random.randint(40, 100),
                "city": random.choice(cities),
                "extra": f"数据{i + 1}",
            }
        )

    table9 = Table(
        columns=custom_columns,
        data_source=custom_data,
        row_key="id",
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=40,
        frozen_col_count=2,  # 冻结前2列
    )

    # ===== 10. 分页 + 多列排序 + 延迟构建 + scrollbar_mode + on_row_click + frozen_row =====
    def cell_click_handler(row_idx, col_idx, value):
        set_api_info(f"单元格点击: row={row_idx}, col={col_idx}, val={value}")

    def row_click_handler(row_idx, row_data):
        set_api_info(f"行点击: row={row_idx}, name={row_data.get('name')}")

    page_columns = [
        TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER),
        TableColumn(data_index="name", title="姓名", width=100, sorter=True),
        TableColumn(data_index="age", title="年龄", width=60, align=TableColumnAlign.CENTER, sorter=True),
        TableColumn(data_index="city", title="城市", width=80, sorter=True),
    ]
    page_data = []
    for i in range(25):
        page_data.append(
            {
                "id": 500 + i,
                "name": random.choice(names),
                "age": random.randint(20, 45),
                "city": random.choice(cities),
            }
        )

    table10 = Table(
        columns=page_columns,
        data_source=page_data,
        row_key="id",
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=40,
        on_row_click=row_click_handler,
        on_cell_click=cell_click_handler,
        on_change=on_table_change,
        multiple_sort=True,  # 多列排序
        scrollbar_mode="always",  # 滚动条始终显示
        ellipsis=True,  # 显式启用省略号
    )

    # ===== 11. row_count + row_builder 延迟构建 =====
    def lazy_row_builder(idx):
        """延迟构建行数据：只在渲染时才构建该行"""
        return {
            "id": 800 + idx,
            "name": names[idx % len(names)],
            "age": 20 + (idx % 30),
            "city": cities[idx % len(cities)],
        }

    lazy_columns = [
        TableColumn(data_index="id", title="ID", width=70, align=TableColumnAlign.CENTER),
        TableColumn(data_index="name", title="姓名", width=80),
        TableColumn(data_index="age", title="年龄", width=60, align=TableColumnAlign.CENTER),
        TableColumn(data_index="city", title="城市", width=80),
    ]

    table11 = Table(
        columns=lazy_columns,
        row_count=500,  # 总共500行
        row_builder=lazy_row_builder,  # 延迟构建
        stripe=True,
        bordered=True,
        row_height=36,
        header_height=40,
        empty_tip={"text": "演示 row_count + row_builder 延迟构建"},
    )

    # ===== 按钮回调 =====
    def clear_selection(event):
        table1.clear_selected()
        table3.clear_selected()
        set_select_info("已清除选择")

    def get_select_records_demo(event):
        records = table1.get_select_records()
        keys = table1.get_select_keys()
        if records:
            set_api_info(f"get_select_records: {len(records)} 条, keys={keys[:3]}{'...' if len(keys) > 3 else ''}")
        else:
            set_api_info("未选中任何记录")

    def get_record_by_key_demo(event):
        # 获取第一条记录的 key
        if data:
            key = data[0]["id"]
            record = table1.get_record_by_key(key)
            if record:
                set_api_info(f"get_record_by_key({key}) = {{name: {record.get('name')}, city: {record.get('city')}}}")

    def append_records_demo(event):
        new_records = [
            {
                "id": 9999,
                "name": "新员工A",
                "age": 28,
                "city": "北京",
                "department": "研发部",
                "score": 85,
                "progress": 60,
                "active": True,
                "primary": False,
                "status": "进行中",
                "link": "查看",
                "avatar": "NA",
                "description": "新追加的员工A",
            },
            {
                "id": 10000,
                "name": "新员工B",
                "age": 32,
                "city": "上海",
                "department": "市场部",
                "score": 92,
                "progress": 80,
                "active": True,
                "primary": True,
                "status": "已完成",
                "link": "查看",
                "avatar": "NB",
                "description": "新追加的员工B",
            },
        ]
        set_table3_records(table3_records() + new_records)  # setter 追加多条
        set_api_info(f"extend: 追加 2 条, 当前共 {len(table3_records())} 条")

    def insert_record_demo(event):
        new_record = {
            "id": 5000,
            "name": "插入员工",
            "age": 25,
            "city": "深圳",
            "department": "运营部",
            "score": 75,
            "progress": 50,
            "active": False,
            "primary": False,
            "status": "待审核",
            "link": "查看",
            "avatar": "IN",
            "description": "插入到位置2的员工",
        }
        set_table3_records(table3_records()[:2] + [new_record] + table3_records()[2:])
        set_api_info(f"insert(2, ...): 已插入, 当前共 {len(table3_records())} 条")

    def delete_records_demo(event):
        # 删除前2条记录
        if len(table3_records()) >= 2:
            first_two = table3_records()[:2]
            set_table3_records([r for r in table3_records() if r not in first_two])
            set_api_info(f"remove: 已删除 2 条, 剩余 {len(table3_records())} 条")

    def update_record_demo(event):
        if table3_records():
            # 下标赋值（整行替换，配合不可变更新模式）
            current = table3_records()
            set_table3_records([{**current[0], "name": "已更新", "age": 99}] + current[1:])
            updated = table3_records()
            set_api_info(f"records[0] = {{...}}: name={updated[0]['name']}, age={updated[0]['age']}")

    def set_records_demo(event):
        # 整表替换
        new_data = [{"id": 2000 + i, "name": f"重置{i}", "age": 20 + i, "city": "杭州"} for i in range(5)]
        set_table3_records(new_data)
        set_api_info(f"records[:] = [...]: 重置为 {len(new_data)} 条")

    def clear_demo(event):
        set_table3_records([])  # clear
        set_api_info("clear(): 已清空所有数据")

    def add_to_empty_table(event):
        if not table4_records():
            new_data = [{"id": 3000 + i, "name": f"数据{i + 1}"} for i in range(3)]
            set_table4_records(table4_records() + new_data)
            set_api_info(f"空表已添加 {len(new_data)} 条数据")
        else:
            set_table4_records([])
            set_api_info("已清空, 可再次添加")

    # ===== 入门示例数据 =====
    basic_columns = [
        TableColumn(data_index="name", title="姓名", width=120),
        TableColumn(data_index="age", title="年龄", width=80, align=TableColumnAlign.CENTER),
        TableColumn(data_index="city", title="城市", width=120),
        TableColumn(data_index="score", title="分数", width=80, align=TableColumnAlign.CENTER, sorter=True),
        TableColumn(data_index="grade", title="等级", width=80, align=TableColumnAlign.CENTER),
    ]

    basic_data = [
        {"name": "张三", "age": 25, "city": "北京", "score": 95, "grade": "A"},
        {"name": "李四", "age": 30, "city": "上海", "score": 88, "grade": "B"},
        {"name": "王五", "age": 22, "city": "广州", "score": 92, "grade": "A"},
        {"name": "赵六", "age": 28, "city": "深圳", "score": 78, "grade": "C"},
        {"name": "孙七", "age": 35, "city": "杭州", "score": 85, "grade": "B"},
    ]

    basic_more_data = basic_data + [
        {"name": "周八", "age": 27, "city": "成都", "score": 91, "grade": "A"},
        {"name": "吴九", "age": 32, "city": "武汉", "score": 76, "grade": "C"},
        {"name": "郑十", "age": 26, "city": "南京", "score": 89, "grade": "B"},
    ]

    # ===== 分页 + loading 示例 =====
    paged_columns = [
        TableColumn(data_index="name", title="员工"),
        TableColumn(data_index="department", title="部门"),
        TableColumn(data_index="score", title="绩效", align=TableColumnAlign.CENTER, sorter=True),
    ]
    paged_data = [
        {
            "name": f"员工{i + 1:02d}",
            "department": ["研发", "设计", "运营", "市场"][i % 4],
            "score": 60 + (i * 7) % 40,
        }
        for i in range(23)
    ]
    paged_table = Table(
        columns=paged_columns,
        data_source=paged_data,
        pagination={"current": 1, "page_size": 5},
        row_height=38,
        header_height=40,
    )
    loading_table = Table(
        columns=paged_columns,
        data_source=paged_data[:6],
        loading=True,
        row_height=38,
        header_height=40,
    )
    p1_columns = [
        TableColumn(data_index="name", title="员工"),
        TableColumn(data_index="department", title="部门"),
        TableColumn(data_index="score", title="绩效", align=TableColumnAlign.CENTER, sorter=True),
        TableColumn(data_index="level", title="等级", align=TableColumnAlign.CENTER),
    ]
    p1_data = [
        {
            "key": str(i),
            "name": f"员工{i + 1:02d}",
            "department": ["研发", "设计", "运营", "市场"][i % 4],
            "score": 60 + (i * 7) % 40,
            "level": "A" if (60 + (i * 7) % 40) >= 85 else "B",
        }
        for i in range(10)
    ]
    p1_table = Table(
        columns=p1_columns,
        data_source=p1_data,
        size="small",
        expandable=True,
        expand_render=lambda record, index: Container(
            padding=12,
            color=Color.from_hex("#F6FFED"),
            child=Text(
                text=f"{record['name']} 的详情：部门 {record['department']}，绩效 {record['score']} 分",
                font_size=12,
                color="success",
            ),
        ),
        expand_height=48,
        row_class_name=lambda record, index: {"bg_color": "#FFF7E6"} if record["level"] == "A" else None,
        on_row=lambda record, index: {"on_click": lambda event: print(f"onRow click: {record['name']}")},
        right_frozen_col_count=1,
        on_change=lambda pagination, filters, sorter, extra: print(f"table change: {extra}"),
    )

    # ===== 16. 树形数据行（treeData）=====
    def category_tree():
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

    tree_columns = [
        TableColumn(data_index="name", title="分类", width=260, sorter=True, filterable=True),
        TableColumn(data_index="amount", title="销售额", width=160, align="right", sorter=True),
    ]

    tree_table = Table(
        columns=tree_columns,
        data_source=category_tree(),
        row_key="key",
        default_expand_all_rows=True,
        row_selection={"type": "checkbox", "check_strictly": False},
        pagination={"page_size": 5},
        expandable=True,
        expand_render=lambda record, index: Text(text=f"{record['name']} 的详情说明", color="info"),
        indent_size=15,
    )

    # ===== 构建界面 =====
    content = Column(
        children=[
            Text(text="Table 虚拟滚动表格完整演示", font_size=24, strong=True),
            SizedBox(height=5),
            Text(text="参考: https://visactor.com/vtable", color="info", font_size=12),
            SizedBox(height=5),
            Text(text="列类型 | 列宽模式 | 手动调整列宽 | 排序 | 行键 | 选择 | Tooltip | 空提示 | 自定义渲染", color="info", font_size=12),
            SizedBox(height=25),
            # ===== 1. 入门 =====
            Text(text="1  入门：基础表格 / 斑马纹 / 边框", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="columns + records 的最简用法", color="info", font_size=12),
            SizedBox(height=10),
            Table(columns=basic_columns, data_source=basic_data, row_height=36, header_height=40),
            SizedBox(height=20),
            Text(text="stripe=True 启用斑马纹", color="info", font_size=12),
            SizedBox(height=10),
            Table(columns=basic_columns, data_source=basic_data, stripe=True, row_height=36, header_height=40),
            SizedBox(height=20),
            Text(text="bordered=True 显示单元格边框", color="info", font_size=12),
            SizedBox(height=10),
            Table(columns=basic_columns, data_source=basic_data, bordered=True, row_height=36, header_height=40),
            SizedBox(height=20),
            Text(text="组合使用：斑马纹 + 边框 + 更多数据（虚拟滚动）", color="info", font_size=12),
            SizedBox(height=10),
            Table(
                columns=basic_columns, data_source=basic_more_data, stripe=True, bordered=True, row_height=36, header_height=40
            ),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 2. 完整特性 =====
            Text(text="2  完整特性演示", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="cell_type: sequence/image/checkbox/radio/progress/link | field_format | custom_style | sortable | resizeable | tooltip | row_key", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=280,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table1,
            ),
            SizedBox(height=6),
            Row(
                children=[
                    Text(text="选择: ", font_size=12, strong=True),
                    Text(text=select_info, font_size=12, color="info"),
                    SizedBox(width=20),
                    Text(text="排序: ", font_size=12, strong=True),
                    Text(text=sort_info, font_size=12, color="info"),
                ],
            ),
            SizedBox(height=5),
            Row(
                children=[
                    Button(text="清除选择", on_click=clear_selection),
                    SizedBox(width=10),
                    Button(text="获取选中记录", on_click=get_select_records_demo),
                    SizedBox(width=10),
                    Button(text="按key获取记录", on_click=get_record_by_key_demo),
                ],
            ),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 3. 列宽模式 =====
            Text(text="3  列宽模式 + 手动调整", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="width_mode: auto(自适应)/min(吸收剩余)/fixed(固定) | 鼠标拖动标题分割线调整列宽", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=200,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table2,
            ),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 4. 响应式数据源 API =====
            Text(text="4  响应式数据源 API（setter 接口）", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="set_table3_records(setter) 追加/插入/删除/更新/替换/清空", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=220,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table3,
            ),
            SizedBox(height=6),
            Row(
                children=[
                    Text(text=api_info, font_size=12, color="info"),
                ],
            ),
            SizedBox(height=6),
            Row(
                children=[
                    Button(text="append", on_click=append_records_demo),
                    SizedBox(width=8),
                    Button(text="insert(2)", on_click=insert_record_demo),
                    SizedBox(width=8),
                    Button(text="delete前2条", on_click=delete_records_demo),
                    SizedBox(width=8),
                    Button(text="update首条", on_click=update_record_demo),
                    SizedBox(width=8),
                    Button(text="切片替换", on_click=set_records_demo),
                    SizedBox(width=8),
                    Button(text="clear", on_click=clear_demo),
                ],
            ),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 5. 空数据提示 =====
            Text(text="5  空数据提示 empty_tip", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="empty_tip 配置文字和图标, 无数据时居中显示", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=180,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table4,
            ),
            SizedBox(height=6),
            Row(
                children=[
                    Button(text="添加/清空数据", on_click=add_to_empty_table),
                ],
            ),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 6. 单元格编辑 + 列筛选 + 条件格式化 + 表尾汇总 =====
            Text(text="6  单元格编辑 + 列筛选 + 条件格式化 + 表尾汇总", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="双击姓名/年龄单元格编辑 | 点击年龄表头筛选图标筛选 | 分数数据条 | 进度色阶 | 表尾自动求和", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=260,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table5,
            ),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 7. 多级表头 =====
            Text(text="7  多级表头", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="header_groups 列分组表头", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=240,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table6,
            ),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 8. 列拖拽排序 + 列显示隐藏 + 导出CSV =====
            Text(text="8  列拖拽排序 + 列显示隐藏 + 导出CSV", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="拖拽列标题改变列顺序 | 切换列显示/隐藏 | 导出CSV数据", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=240,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table8,
            ),
            SizedBox(height=6),
            Row(
                children=[
                    Button(
                        text="隐藏ID列",
                        on_click=lambda e: (table8.set_column_visible("id", False), set_api_info("隐藏 ID 列")),
                    ),
                    SizedBox(width=8),
                    Button(
                        text="显示ID列",
                        on_click=lambda e: (table8.set_column_visible("id", True), set_api_info("显示 ID 列")),
                    ),
                    SizedBox(width=8),
                    Button(
                        text="姓名列移到最前", on_click=lambda e: (table8.move_column(2, 0), set_api_info("列已移动"))
                    ),
                    SizedBox(width=8),
                    Button(
                        text="重置列顺序",
                        on_click=lambda e: (
                            table8.set_column_order(["seq", "id", "name", "age", "city"]),
                            set_api_info("列顺序已重置"),
                        ),
                    ),
                    SizedBox(width=8),
                    Button(
                        text="导出CSV",
                        on_click=lambda e: (
                            set_api_info(f"CSV导出成功，共{len(table8.export_csv().split(chr(10))) - 1}行"),
                        ),
                    ),
                    SizedBox(width=8),
                    Button(
                        text="重置数据",
                        on_click=lambda e: (setattr(table8, "records", data[:20].copy()), set_api_info("数据已重置")),
                    ),
                ],
            ),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 9. 水平滚动 + 动态行高 =====
            Text(text="9  水平滚动 + 动态行高", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="Shift+滚轮水平滚动多列表格(25列) | row_height_func 动态行高(隔行高低) | 30行数据", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=300,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table7,
            ),
            SizedBox(height=6),
            Text(text="技巧: Shift + 鼠标滚轮可水平滚动 | 行高交替为 30/50/40px", color="info", font_size=12),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 10. 自定义渲染 + 冻结列 =====
            Text(text="10  自定义渲染 + 冻结列", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="custom_render 返回自定义组件 | frozen_col_count 冻结左侧列 | 可横向滚动查看冻结效果", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=220,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table9,
            ),
            SizedBox(height=6),
            Text(text="前2列(ID/姓名)已冻结, 向右滚动时保持可见 | 分数列使用 custom_render 显示 ⭐/✓/❌ 图标", color="info", font_size=12),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 11. 多列排序 + scrollbar_mode + on_click =====
            Text(text="11  多列排序 + scrollbar_mode + on_click", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="multiple_sort 多列排序 | scrollbar_mode='always' | on_row_click/on_cell_click", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=200,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table10,
            ),
            SizedBox(height=6),
            Row(
                children=[
                    Text(text=api_info, font_size=12, color="info"),
                ],
            ),
            SizedBox(height=25),
            Divider(),
            SizedBox(height=10),
            # ===== 12. row_count + row_builder 延迟构建 =====
            Text(text="12  row_count + row_builder 延迟构建", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="row_count=500 + row_builder 延迟构建: 只渲染可见行, 适合超大数据集 | 虚拟滚动高效渲染", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=220,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=table11,
            ),
            SizedBox(height=6),
            Text(text="500行数据仅通过 row_builder 按需构建, 内存占用极低", color="info", font_size=12),
            Divider(),
            SizedBox(height=10),
            # ===== 13. 分页 =====
            Text(text="13  分页 pagination（与虚拟滚动共存）", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="pagination={current, page_size, total}；翻页沿用 on_change(pagination, filters, sorter, extra)", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=360,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=paged_table,
            ),
            SizedBox(height=10),
            # ===== 14. loading =====
            Text(text="14  loading 遮罩", font_size=18, strong=True),
            SizedBox(height=8),
            Text(text="loading=True 显示半透明遮罩 + 呼吸指示器；数据区交互挂起，分页栏保持可交互", color="info", font_size=12),
            SizedBox(height=10),
            Container(
                height=280,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=loading_table,
            ),
            SizedBox(height=8),
            Button(
                text="切换 loading",
                on_click=lambda e: setattr(loading_table, "loading", not loading_table.loading),
            ),
            Divider(),
            SizedBox(height=10),
            # ===== 15. 展开行 + 行样式 + 右侧冻结 =====
            Text(text="15  展开行 + 行样式 + 右侧冻结 + size", font_size=18, strong=True),
            SizedBox(height=8),
            Text(
                text="点击首列左侧三角展开详情；row_class_name 高亮 A 级行；最后一列冻结在右侧；size=small 紧凑密度",
                color="info",
                font_size=12,
            ),
            SizedBox(height=10),
            Container(
                height=360,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=p1_table,
            ),
            Divider(),
            SizedBox(height=10),
            # ===== 16. 树形数据行 =====
            Text(text="16  树形数据行（treeData）", font_size=18, strong=True),
            SizedBox(height=8),
            Text(
                text="children 嵌套记录 | 默认展开全部 | 逐层排序/筛选 | 级联选择（check_strictly=False，含半选）| 页内全选含折叠子行 | 分页",
                color="info",
                font_size=12,
            ),
            SizedBox(height=10),
            Container(
                height=460,
                color=Color.from_hex("#FFFFFF"),
                border_radius=8,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=tree_table,
            ),
            SizedBox(height=6),
            Text(
                text="点击箭头展开/收起；勾选父行级联子行；表头全选包含当前页折叠子行",
                color="secondary",
                font_size=12,
            ),
        ],
        spacing=0,
    )

    return Window(
        title="Table 虚拟滚动表格完整演示",
        width=900,
        height=1000,
        children=[
            ListView(padding=20, child=content),
        ],
    )


if __name__ == "__main__":
    print("=" * 60)
    print("Table 虚拟滚动表格完整演示")
    print("参考: https://visactor.com/vtable")
    print("=" * 60)
    print()
    print("  1. 入门 - 基础表格 / 斑马纹 / 边框 / 组合表格")
    print("     - columns + records 最简用法")
    print("     - stripe 斑马纹 / border 单元格边框")
    print()
    print("  2. 完整特性演示")
    print("     - cell_type: sequence/image/checkbox/radio/progress/link")
    print("     - field_format / custom_style 自定义格式化和样式")
    print("     - sortable 三态排序")
    print("     - resizeable 手动调整列宽")
    print("     - tooltip 超长省略提示")
    print("     - row_key 行唯一键")
    print()
    print("  3. 列宽模式")
    print("     - width_mode: auto/min/max/fixed")
    print("     - 拖动标题分割线调整列宽")
    print()
    print("  4. 响应式数据源 API")
    print("     - set_table3_records / set_table4_records setter")
    print("     - get_select_records / get_select_keys / get_record_by_key")
    print()
    print("  5. 空数据提示")
    print("     - empty_tip 配置文字和图标")
    print()
    print("  6. 单元格编辑 + 列筛选 + 条件格式化 + 表尾汇总")
    print("     - 双击编辑 + 校验 + 撤销/重做")
    print("     - 点击表头筛选图标：filterable + filter_options + filter_func")
    print("     - 条件格式化: 数据条/色阶/图标集")
    print("     - 表尾汇总 summary auto_sum")
    print()
    print("  7. 多级表头")
    print("     - header_groups 列分组表头")
    print()
    print("  8. 列拖拽排序 + 列显示隐藏 + 导出CSV")
    print("     - move_column 拖拽改变列顺序")
    print("     - set_column_visible 切换列显示/隐藏")
    print("     - export_csv 导出CSV数据")
    print()
    print("  9. 水平滚动 + 动态行高")
    print("     - Shift+滚轮水平滚动多列表格")
    print("     - row_height_func 动态行高")
    print()
    print("  10. 自定义渲染 + 冻结列")
    print("     - custom_render 自定义单元格内容")
    print("     - frozen_col_count 冻结前列")
    print()
    print("  11. 多列排序 + scrollbar_mode + on_click")
    print("     - multiple_sort 多列排序")
    print("     - scrollbar_mode='always'")
    print("     - on_row_click / on_cell_click")
    print()
    print("  12. row_count + row_builder 延迟构建")
    print("     - row_count=500 row_builder 按需构建")
    print("     - 超大数据集虚拟滚动")
    print()
    print("  13. 分页 pagination")
    print("     - current / page_size / total，与虚拟滚动共存")
    print()
    print("  14. loading 遮罩")
    print("     - 半透明遮罩 + 呼吸指示器，分页栏保持可交互")
    print()
    print("  15. 展开行 + 行样式 + 右侧冻结 + size")
    print("     - 展开行 / row_class_name / 右侧冻结列 / size=small")
    print()
    print("  16. 树形数据行（treeData）")
    print("     - children 嵌套 + default_expand_all_rows")
    print("     - check_strictly=False 级联选择 / 半选")
    print("     - 逐层排序/筛选 + 折叠子行全选 + 分页")
    print()
    print("=" * 60)

    window = create_demo_window()
    window.run()
