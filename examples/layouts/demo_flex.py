#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Ant Design Flex 弹性布局演示

演示内容：
1. justify 主轴对齐（6 种）
2. align 交叉轴对齐（start / center / end / stretch）
3. gap 间距档位与自定义像素
4. vertical 垂直排列
5. wrap 自动换行
"""

from tiny_gui.core import Color
from tiny_gui.ui import (
    Container,
    Flex,
    ListView,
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


def _box(text: str, width: int = 88, height: int = 44, color: str = _BLUE, border_color: str = _BLUE_BORDER):
    return Container(
        width=width,
        height=height,
        padding=8,
        color=Color.from_hex(color),
        border_color=Color.from_hex(border_color),
        border_width=1,
        border_radius=6,
        child=Text(text=text, font_size=12),
    )


def _align_demo(align: str, height: int = 96):
    return Container(
        height=height,
        padding=12,
        color=Color.from_hex("#FFFFFF"),
        border_color=Color.from_hex("#D9D9D9"),
        border_width=1,
        border_radius=6,
        child=Flex(
            align=align,
            gap=12,
            children=[
                _box(align, height=40),
                _box(align, height=72, color=_GREEN, border_color="#B7EB8F"),
                _box(align, height=56, color=_ORANGE, border_color="#FFD591"),
            ],
        ),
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
            Text(text="Ant Design Flex 弹性布局", font_size=24, strong=True),
            Text(
                text="Flex 用 justify / align / gap 描述一维排列；需要换行时设置 wrap=True。",
                color="info",
                font_size=14,
            ),
            _panel(
                "1  justify 主轴对齐（6 种）",
                "start / center / end / space-between / space-around / space-evenly",
                VBox(
                    spacing=10,
                    cross_axis_align="stretch",
                    children=[
                        Flex(
                            justify="start",
                            gap=8,
                            children=[_box("start"), _box("A"), _box("B")],
                        ),
                        Flex(
                            justify="center",
                            gap=8,
                            children=[_box("center"), _box("A"), _box("B")],
                        ),
                        Flex(
                            justify="end",
                            gap=8,
                            children=[_box("end"), _box("A"), _box("B")],
                        ),
                        Flex(
                            justify="space-between",
                            children=[_box("space-between"), _box("A"), _box("B")],
                        ),
                        Flex(
                            justify="space-around",
                            children=[_box("space-around"), _box("A"), _box("B")],
                        ),
                        Flex(
                            justify="space-evenly",
                            children=[_box("space-evenly"), _box("A"), _box("B")],
                        ),
                    ],
                ),
            ),
            _panel(
                "2  align 交叉轴对齐",
                "start / center / end / stretch；需要固定交叉轴高度时把 Flex 放进指定高度的容器",
                VBox(
                    spacing=10,
                    cross_axis_align="stretch",
                    children=[
                        Text(text="align=start", font_size=12),
                        _align_demo("start"),
                        Text(text="align=center", font_size=12),
                        _align_demo("center"),
                        Text(text="align=end", font_size=12),
                        _align_demo("end"),
                        Text(text="align=stretch", font_size=12),
                        _align_demo("stretch"),
                    ],
                ),
            ),
            _panel(
                "3  gap 间距",
                "gap 支持 small(8) / middle·medium(16) / large(24) 或整数像素",
                VBox(
                    spacing=10,
                    cross_axis_align="stretch",
                    children=[
                        Flex(gap="small", children=[_box("small", 64), _box("8", 64), _box("8", 64)]),
                        Flex(gap="middle", children=[_box("middle", 64), _box("16", 64), _box("16", 64)]),
                        Flex(gap="large", children=[_box("large", 64), _box("24", 64), _box("24", 64)]),
                        Flex(gap=40, children=[_box("40", 64), _box("40", 64), _box("40", 64)]),
                    ],
                ),
            ),
            _panel(
                "4  vertical 垂直排列",
                "Flex(vertical=True, gap=12, align='start')",
                Flex(
                    vertical=True,
                    gap=12,
                    align="start",
                    children=[
                        _box("第一行", width=220),
                        _box("第二行", width=220, color=_GREEN, border_color="#B7EB8F"),
                        _box("第三行", width=220, color=_ORANGE, border_color="#FFD591"),
                    ],
                ),
            ),
            _panel(
                "5  wrap 自动换行",
                "wrap=True 时放不下的条目换到下一行；justify 控制每行对齐",
                Flex(
                    wrap=True,
                    justify="start",
                    gap=8,
                    children=[_box(f"item {index}", width=96) for index in range(10)],
                ),
            ),
        ],
    )

    return Window(
        title="Flex 弹性布局演示",
        width=920,
        height=980,
        children=[ListView(padding=24, child=content)],
    )


def main():
    print("=" * 62)
    print("Ant Design Flex 弹性布局演示")
    print("=" * 62)
    print("1. justify 主轴对齐")
    print("2. align 交叉轴对齐")
    print("3. gap 间距")
    print("4. vertical 垂直排列")
    print("5. wrap 自动换行")
    print()
    create_demo_window().run()


if __name__ == "__main__":
    main()
