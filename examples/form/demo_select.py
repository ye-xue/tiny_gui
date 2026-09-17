#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Select 下拉选择组件完整功能演示
展示基础选择、禁用选项、占位文本、不同尺寸等效果
"""

from tiny_gui.ui import Column, ComponentSize, ListView, Row, Select, SelectOption, SizedBox, Text, Window


def create_demo_window():
    content = Column(
        children=[
            Text(text="Select 下拉选择组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示基础选择、禁用选项、占位文本、不同尺寸等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础下拉选择", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="点击展开选项列表", type="info", font_size=12),
            SizedBox(height=15),
            Select(
                options=[
                    SelectOption("选项 A", "a"),
                    SelectOption("选项 B", "b"),
                    SelectOption("选项 C", "c"),
                ],
                placeholder="请选择一个选项",
            ),
            SizedBox(height=30),
            Text(text="2  简单列表选项", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="直接使用字符串列表", type="info", font_size=12),
            SizedBox(height=15),
            Select(
                options=["苹果", "香蕉", "橘子", "西瓜", "草莓"],
                placeholder="请选择水果",
            ),
            SizedBox(height=30),
            Text(text="3  禁用选项", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="disabled=True 禁用指定选项", type="info", font_size=12),
            SizedBox(height=15),
            Select(
                options=[
                    SelectOption("可用选项", "a"),
                    SelectOption("禁用选项", "b", disabled=True),
                    SelectOption("另一个可用选项", "c"),
                    SelectOption("已禁用", "d", disabled=True),
                ],
                placeholder="请选择",
            ),
            SizedBox(height=30),
            Text(text="4  不同尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（height/font_size/option_height）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Column(
                children=[
                    Row(
                        children=[
                            Text(text="Small:", font_size=12),
                            SizedBox(width=10),
                            Select(options=["小尺寸"], size="small"),
                        ]
                    ),
                    SizedBox(height=10),
                    Row(
                        children=[
                            Text(text="Default:"),
                            SizedBox(width=10),
                            Select(options=["默认尺寸"]),
                        ]
                    ),
                    SizedBox(height=10),
                    Row(
                        children=[
                            Text(text="Large:"),
                            SizedBox(width=10),
                            Select(options=["大尺寸"], size=ComponentSize.LARGE),
                        ]
                    ),
                    SizedBox(height=10),
                    Row(
                        children=[
                            Text(text="覆盖:"),
                            SizedBox(width=10),
                            # 具体值优先于 size 档位（§17）：档位 large 的字号 + 覆盖高度 48
                            Select(options=["Large + height=48"], size="large", height=48),
                        ]
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="5  实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="常见下拉选择场景", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="选择城市：", font_size=14, bold=True),
                    SizedBox(height=8),
                    Select(
                        options=["北京", "上海", "广州", "深圳", "杭州"],
                        placeholder="请选择城市",
                    ),
                    SizedBox(height=15),
                    Text(text="选择日期：", font_size=14, bold=True),
                    SizedBox(height=8),
                    Select(
                        options=["2024-01", "2024-02", "2024-03", "2024-04"],
                        placeholder="请选择月份",
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="6  可搜索过滤", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="filterable=True 启用输入文字过滤功能", type="info", font_size=12),
            SizedBox(height=15),
            Select(
                options=[
                    "北京",
                    "上海",
                    "广州",
                    "深圳",
                    "杭州",
                    "南京",
                    "成都",
                    "武汉",
                    "西安",
                    "重庆",
                    "长沙",
                    "郑州",
                    "苏州",
                    "天津",
                    "青岛",
                    "大连",
                    "厦门",
                    "福州",
                    "合肥",
                    "昆明",
                ],
                placeholder="输入关键字过滤城市...",
                filterable=True,
            ),
            SizedBox(height=30),
            Text(text="7  禁用状态", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="enabled=False 禁用整个下拉选择器，无法点击展开", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="禁用的下拉选择器："),
                    SizedBox(height=8),
                    Select(
                        options=["选项 A", "选项 B", "选项 C"],
                        placeholder="已被禁用，无法选择",
                        enabled=False,
                    ),
                    SizedBox(height=15),
                    Text(text="禁用 + 可搜索过滤："),
                    SizedBox(height=8),
                    Select(
                        options=["选项 A", "选项 B", "选项 C"],
                        value="选项 B",
                        placeholder="禁用且不可搜索",
                        filterable=True,
                        enabled=False,
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            Text(text="8  长列表滚动选择", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="选项超过 max_visible_items（默认 6）时面板固定高度，滚动条 + 滚轮 + 键盘上下键可选全部选项",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Select(
                options=[f"城市 {i:02d}" for i in range(1, 21)],
                placeholder="滚动查看 20 个城市",
            ),
            SizedBox(height=15),
            Select(
                options=[f"选项 {i}" for i in range(1, 31)],
                placeholder="max_visible_items=4 的紧凑视口（30 项）",
                max_visible_items=4,
            ),
            SizedBox(height=30),
            Text(text="9  长文本选项（省略号 + 悬停提示）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="选项/选中值超出宽度时单行截断显示「…」，鼠标悬停显示完整文本（对齐 antd 默认行为）",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Select(
                options=[
                    "中华人民共和国北京市海淀区中关村大街一号院",
                    "上海市浦东新区世纪大道某某某某号大厦",
                    "广东省深圳市南山区科技园某某路某某号",
                    "短选项",
                ],
                placeholder="悬停查看完整文本",
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Select 下拉选择组件完整演示",
        width=800,
        height=920,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Select 下拉选择组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础下拉选择")
    print("  2. 简单列表选项")
    print("  3. 禁用选项")
    print("  4. 不同尺寸")
    print("  5. 实际应用场景")
    print("  6. 可搜索过滤（filterable）")
    print("  7. 禁用状态 - enabled=False 整体禁用")
    print("  8. 长列表滚动选择 - 滚动条 / 滚轮 / 键盘上下键")
    print("  9. 长文本选项 - 省略号截断 + 悬停显示完整文本")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
