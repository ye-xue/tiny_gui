#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Ant Design 24 栅格演示（Row / Col）

演示内容：
1. 基础栅格：span=12 两列、span=8 三列
2. offset 占位与 span+offset 截断
3. gutter 水平/垂直间距
4. 响应式断点：xs / md / lg（拖动窗口宽度观察）
5. 响应式 gutter：断点字典按视口解析
6. justify 与 align
"""

from tiny_gui.core import Color
from tiny_gui.ui import (
    Col,
    Container,
    ListView,
    Row,
    SizedBox,
    Text,
    VBox,
    Window,
)

_BLUE = "#E6F4FF"
_BLUE_BORDER = "#91CAFF"
_GREEN = "#F6FFED"
_ORANGE = "#FFF7E6"
_GRAY = "#FAFAFA"


def _cell(text: str, color: str = _BLUE, border_color: str = _BLUE_BORDER, height: int = 64):
    return Container(
        height=height,
        padding=12,
        color=Color.from_hex(color),
        border_color=Color.from_hex(border_color),
        border_width=1,
        border_radius=6,
        child=Text(text=text, strong=True),
    )


def _panel(title: str, description: str, child):
    return Container(
        padding=16,
        color=Color.from_hex(_GRAY),
        border_radius=8,
        child=VBox(
            spacing=8,
            cross_axis_align="stretch",
            children=[
                Text(text=title, font_size=16, strong=True),
                Text(text=description, color="info", font_size=12),
                SizedBox(height=4),
                child,
            ],
        ),
    )


def create_demo_window():
    content = VBox(
        spacing=24,
        cross_axis_align="stretch",
        children=[
            Text(text="Ant Design 24 栅格（Row / Col）", font_size=24, strong=True),
            Text(
                text="Row 把一行分成 24 份；Col 用 span 占位，offset 留白，gutter 控制列间距。",
                color="info",
                font_size=14,
            ),
            _panel(
                "1  基础栅格",
                "span=12 两列等宽；span=8 三列等宽",
                VBox(
                    spacing=12,
                    cross_axis_align="stretch",
                    children=[
                        Row(
                            gutter=16,
                            children=[
                                Col(span=12, child=_cell("span=12")),
                                Col(span=12, child=_cell("span=12", _GREEN, "#B7EB8F")),
                            ],
                        ),
                        Row(
                            gutter=16,
                            children=[
                                Col(span=8, child=_cell("span=8")),
                                Col(span=8, child=_cell("span=8", _GREEN, "#B7EB8F")),
                                Col(span=8, child=_cell("span=8", _ORANGE, "#FFD591")),
                            ],
                        ),
                    ],
                ),
            ),
            _panel(
                "2  offset 占位",
                "offset 在列左侧留出栅格；span + offset 超过 24 时 span 截断到剩余栅格",
                VBox(
                    spacing=12,
                    cross_axis_align="stretch",
                    children=[
                        Row(
                            gutter=16,
                            children=[
                                Col(span=8, offset=4, child=_cell("offset=4", _ORANGE, "#FFD591")),
                                Col(span=8, offset=4, child=_cell("offset=4", _GREEN, "#B7EB8F")),
                            ],
                        ),
                        Row(
                            gutter=16,
                            children=[
                                Col(span=20, offset=8, child=_cell("span=20 + offset=8（截断为 span=16）")),
                            ],
                        ),
                    ],
                ),
            ),
            _panel(
                "3  gutter 间距",
                "gutter=16 水平列间距；gutter=(16, 12) 同时设置水平与行间垂直间距",
                VBox(
                    spacing=12,
                    cross_axis_align="stretch",
                    children=[
                        Row(
                            gutter=16,
                            children=[
                                Col(span=6, child=_cell("6")),
                                Col(span=6, child=_cell("6", _GREEN, "#B7EB8F")),
                                Col(span=6, child=_cell("6", _ORANGE, "#FFD591")),
                                Col(span=6, child=_cell("6")),
                            ],
                        ),
                        Row(
                            gutter=(16, 12),
                            children=[
                                Col(span=12, child=_cell("span=12")),
                                Col(span=12, child=_cell("span=12", _GREEN, "#B7EB8F")),
                                Col(span=12, child=_cell("第二行，垂直间距 12", _ORANGE, "#FFD591")),
                                Col(span=12, child=_cell("第二行，垂直间距 12")),
                            ],
                        ),
                    ],
                ),
            ),
            _panel(
                "4  响应式断点",
                "xs=24 / md=12 / lg=8：窗口宽度 >= 768 两列，>= 992 三列；拖动窗口观察重排",
                Row(
                    gutter=16,
                    children=[
                        Col(xs=24, md=12, lg=8, child=_cell("卡片 A", _BLUE, _BLUE_BORDER, 88)),
                        Col(xs=24, md=12, lg=8, child=_cell("卡片 B", _GREEN, "#B7EB8F", 88)),
                        Col(xs=24, md=12, lg=8, child=_cell("卡片 C", _ORANGE, "#FFD591", 88)),
                    ],
                ),
            ),
            _panel(
                "5  响应式 gutter",
                "gutter 接受断点字典：{xs: 8, md: 16, lg: 24}；拖动窗口观察列间距变化",
                Row(
                    gutter={"xs": 8, "md": 16, "lg": 24},
                    children=[
                        Col(span=8, child=_cell("xs=8 / md=16 / lg=24", _BLUE, _BLUE_BORDER, 56)),
                        Col(span=8, child=_cell("gutter 响应式", _GREEN, "#B7EB8F", 56)),
                        Col(span=8, child=_cell("按视口断点解析", _ORANGE, "#FFD591", 56)),
                    ],
                ),
            ),
            _panel(
                "6  justify 与 align",
                "justify 控制整行剩余空间分配；align 控制行内交叉轴对齐",
                VBox(
                    spacing=12,
                    cross_axis_align="stretch",
                    children=[
                        Row(
                            justify="space-between",
                            children=[
                                Col(span=4, child=_cell("space-between", height=48)),
                                Col(span=4, child=_cell("space-between", _GREEN, "#B7EB8F", 48)),
                            ],
                        ),
                        Row(
                            justify="center",
                            children=[
                                Col(span=6, child=_cell("center", height=48)),
                                Col(span=6, child=_cell("center", _ORANGE, "#FFD591", 48)),
                            ],
                        ),
                        Row(
                            align="middle",
                            gutter=16,
                            children=[
                                Col(span=8, child=_cell("height=48", height=48)),
                                Col(span=8, child=_cell("height=96", _GREEN, "#B7EB8F", 96)),
                                Col(span=8, child=_cell("height=64", _ORANGE, "#FFD591", 64)),
                            ],
                        ),
                    ],
                ),
            ),
        ],
    )

    return Window(
        title="Row / Col 24 栅格演示",
        width=960,
        height=980,
        children=[ListView(padding=24, child=content)],
    )


def main():
    print("=" * 66)
    print("Row / Col 24 栅格演示")
    print("=" * 66)
    print("1. 基础栅格：span=12 / span=8")
    print("2. offset 占位与截断")
    print("3. gutter 水平/垂直间距")
    print("4. 响应式断点：xs / md / lg")
    print("5. 响应式 gutter（断点字典）")
    print("6. justify 与 align")
    print()
    create_demo_window().run()


if __name__ == "__main__":
    main()
