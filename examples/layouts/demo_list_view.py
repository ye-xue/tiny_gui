#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ListView 列表布局组件完整功能演示

演示内容：
1. 普通列表模式 - children 列表
2. 滚动条模式 - scrollbar_mode 五种模式对比（ALWAYS/AUTO/HOVER/THUMB_ONLY/NEVER）
3. 间距控制 - spacing
4. 内边距 - padding
5. 水平滚动 - scroll_direction=HORIZONTAL（含水平模式对比）
6. 滚动物理效果 - physics
7. 滚动条交互操作指南
"""

from tiny_gui.core import Color
from tiny_gui.ui import Column, Container, Divider, ListView, Row, SizedBox, Text, Window
from tiny_gui.ui.enums import ScrollbarMode, ScrollDirection, ScrollPhysics


def CenterText(text):
    from tiny_gui.ui import Center

    return Center(child=Text(text=text, type="info", font_size=12))


def _make_mode_demo(mode: str, label: str, description: str):
    return Column(
        children=[
            Text(text=label, font_size=12),
            SizedBox(height=5),
            Container(
                height=150,
                width=200,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=ListView(
                    padding=10,
                    spacing=5,
                    children=[
                        Container(
                            height=40,
                            color=Color.from_hex("#409EFF"),
                            border_radius=4,
                            child=CenterText(f"项 {i + 1}"),
                        )
                        for i in range(8)
                    ],
                    scrollbar_mode=mode,
                ),
            ),
            SizedBox(height=5),
            Text(text=description, type="info", font_size=12),
        ],
        spacing=0,
    )


def _make_horizontal_mode_demo(mode: str, label: str):
    return Column(
        children=[
            Text(text=label, font_size=12),
            SizedBox(height=5),
            Container(
                height=72,
                width=200,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=ListView(
                    padding=10,
                    spacing=10,
                    scroll_direction=ScrollDirection.HORIZONTAL,
                    scrollbar_mode=mode,
                    children=[
                        Container(
                            width=100,
                            height=50,
                            color=Color.from_hex("#409EFF"),
                            border_radius=4,
                            child=CenterText(f"卡片 {i + 1}"),
                        )
                        for i in range(7)
                    ],
                ),
            ),
        ],
        spacing=0,
    )


def create_demo_window():
    content = Column(
        children=[
            Text(text="ListView 列表布局组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示普通模式、水平滚动、滚动物理效果等", type="info", font_size=14),
            SizedBox(height=30),
            # ===== 1. 普通列表模式 =====
            Text(text="1  普通列表模式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="传入 children 列表，所有组件全部创建", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=250,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=ListView(
                    padding=10,
                    children=[
                        Container(height=40, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText("第 1 项")),
                        SizedBox(height=8),
                        Container(height=40, color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText("第 2 项")),
                        SizedBox(height=8),
                        Container(height=40, color=Color.from_hex("#E6A23C"), border_radius=4, child=CenterText("第 3 项")),
                        SizedBox(height=8),
                        Container(height=40, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText("第 4 项")),
                        SizedBox(height=8),
                        Container(height=40, color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText("第 5 项")),
                    ],
                ),
            ),
            SizedBox(height=5),
            Text(text="可滚动的列表，包含 5 个彩色项", type="info", font_size=12),
            SizedBox(height=30),
            # ===== 2. 滚动条模式 =====
            Text(text="2  滚动条模式 (scrollbar_mode)：五种模式对比", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="ScrollbarMode: ALWAYS | AUTO | HOVER | THUMB_ONLY | NEVER", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    _make_mode_demo(ScrollbarMode.ALWAYS, "ALWAYS", "始终显示滑块和轨道"),
                    SizedBox(width=15),
                    _make_mode_demo(ScrollbarMode.AUTO, "AUTO", "滚动时显示，停止后淡出"),
                    SizedBox(width=15),
                    _make_mode_demo(ScrollbarMode.HOVER, "HOVER", "悬停时显示，离开后隐藏"),
                ],
            ),
            SizedBox(height=15),
            Row(
                children=[
                    _make_mode_demo(ScrollbarMode.THUMB_ONLY, "THUMB_ONLY（默认）", "只显示滑块，无轨道"),
                    SizedBox(width=15),
                    _make_mode_demo(ScrollbarMode.NEVER, "NEVER", "完全不显示滚动条"),
                ],
            ),
            SizedBox(height=30),
            # ===== 3. 间距控制 =====
            Text(text="3  间距控制 (spacing)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="spacing 控制子组件之间的间距，无需手动 SizedBox", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="spacing=0", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=180,
                                width=200,
                                color=Color.from_hex("#F0F0F0"),
                                border_radius=4,
                                border_color=Color.from_hex("#DCDFE6"),
                                border_width=1,
                                child=ListView(
                                    padding=10,
                                    spacing=0,
                                    children=[
                                        Container(
                                            height=40, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText("无间距")
                                        ),
                                        Container(
                                            height=40, color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText("无间距")
                                        ),
                                        Container(
                                            height=40, color=Color.from_hex("#E6A23C"), border_radius=4, child=CenterText("无间距")
                                        ),
                                    ],
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="spacing=10", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=180,
                                width=200,
                                color=Color.from_hex("#F0F0F0"),
                                border_radius=4,
                                border_color=Color.from_hex("#DCDFE6"),
                                border_width=1,
                                child=ListView(
                                    padding=10,
                                    spacing=10,
                                    children=[
                                        Container(
                                            height=40, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText("间距10")
                                        ),
                                        Container(
                                            height=40, color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText("间距10")
                                        ),
                                        Container(
                                            height=40, color=Color.from_hex("#E6A23C"), border_radius=4, child=CenterText("间距10")
                                        ),
                                    ],
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                ],
            ),
            SizedBox(height=30),
            # ===== 4. 内边距 =====
            Text(text="4  内边距 (padding)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="padding 控制列表内容区域与边界的距离", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="padding=0", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=150,
                                width=200,
                                color=Color.from_hex("#F0F0F0"),
                                border_radius=4,
                                border_color=Color.from_hex("#DCDFE6"),
                                border_width=1,
                                child=ListView(
                                    padding=0,
                                    spacing=5,
                                    children=[
                                        Container(
                                            height=35, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText("无内边距")
                                        ),
                                        Container(
                                            height=35, color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText("无内边距")
                                        ),
                                        Container(
                                            height=35, color=Color.from_hex("#E6A23C"), border_radius=4, child=CenterText("无内边距")
                                        ),
                                    ],
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="padding=20", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=150,
                                width=200,
                                color=Color.from_hex("#F0F0F0"),
                                border_radius=4,
                                border_color=Color.from_hex("#DCDFE6"),
                                border_width=1,
                                child=ListView(
                                    padding=20,
                                    spacing=5,
                                    children=[
                                        Container(
                                            height=35, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText("内边距20")
                                        ),
                                        Container(
                                            height=35, color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText("内边距20")
                                        ),
                                        Container(
                                            height=35, color=Color.from_hex("#E6A23C"), border_radius=4, child=CenterText("内边距20")
                                        ),
                                    ],
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                ],
            ),
            SizedBox(height=30),
            # ===== 5. shrink_wrap 自适应 =====
            Text(text="5  自适应内容高度 (shrink_wrap)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="shrink_wrap=True 时 ListView 高度 = 子内容高度；False（默认）时填满父容器约束",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="shrink_wrap=False（填满父容器）", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=100,
                                width=220,
                                color=Color.from_hex("#F0F0F0"),
                                border_radius=4,
                                border_color=Color.from_hex("#DCDFE6"),
                                border_width=1,
                                child=ListView(
                                    padding=10,
                                    spacing=5,
                                    shrink_wrap=False,
                                    children=[
                                        Container(
                                            height=30, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText(f"项 {_ + 1}")
                                        )
                                        for _ in range(8)
                                    ],
                                ),
                            ),
                            SizedBox(height=5),
                            Text(text="viewport = 父容器 100px", type="info", font_size=12),
                            Text(text="内容溢出 → max_scroll>0 → 可滚动 + 滚动条", type="info", font_size=12),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=15),
                    Column(
                        children=[
                            Text(text="shrink_wrap=True（包裹内容）", font_size=12),
                            SizedBox(height=5),
                            Container(
                                height=100,
                                width=220,
                                color=Color.from_hex("#F0F0F0"),
                                border_radius=4,
                                border_color=Color.from_hex("#DCDFE6"),
                                border_width=1,
                                child=ListView(
                                    padding=10,
                                    spacing=5,
                                    shrink_wrap=True,
                                    children=[
                                        Container(
                                            height=30, color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText(f"项 {_ + 1}")
                                        )
                                        for _ in range(8)
                                    ],
                                ),
                            ),
                            SizedBox(height=5),
                            Text(text="viewport = 内容高度（~295px）", type="info", font_size=12),
                            Text(text="内容不溢出 → max_scroll=0 → 无滚动", type="info", font_size=12),
                        ],
                        spacing=0,
                    ),
                ],
            ),
            SizedBox(height=30),
            # ===== 6. 水平滚动 =====
            Text(text="6  水平滚动 (scroll_direction)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="scroll_direction=HORIZONTAL 实现水平滚动列表", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                # 滚动条为 overlay 模式：容器高度只需贴合内容（卡片 50 + 上下 padding 20 + 边框 2）
                # 滚动条覆盖在底部 padding 区，不再额外占用布局高度
                height=72,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=ListView(
                    padding=10,
                    spacing=10,
                    scroll_direction=ScrollDirection.HORIZONTAL,
                    children=[
                        Container(width=100, height=50, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText("卡片 1")),
                        Container(width=100, height=50, color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText("卡片 2")),
                        Container(width=100, height=50, color=Color.from_hex("#E6A23C"), border_radius=4, child=CenterText("卡片 3")),
                        Container(width=100, height=50, color=Color.from_hex("#F56C6C"), border_radius=4, child=CenterText("卡片 4")),
                        Container(width=100, height=50, color=Color.from_hex("#909399"), border_radius=4, child=CenterText("卡片 5")),
                        Container(width=100, height=50, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText("卡片 6")),
                        Container(width=100, height=50, color=Color.from_hex("#67C23A"), border_radius=4, child=CenterText("卡片 7")),
                    ],
                ),
            ),
            SizedBox(height=5),
            Text(text="水平方向可滚动，适用于横向卡片列表、图片轮播等场景", type="info", font_size=12),
            SizedBox(height=20),
            Text(text="水平方向同样支持全部滚动条模式", font_size=14, bold=True),
            SizedBox(height=8),
            Row(
                children=[
                    _make_horizontal_mode_demo(ScrollbarMode.ALWAYS, "ALWAYS"),
                    SizedBox(width=15),
                    _make_horizontal_mode_demo(ScrollbarMode.AUTO, "AUTO"),
                    SizedBox(width=15),
                    _make_horizontal_mode_demo(ScrollbarMode.THUMB_ONLY, "THUMB_ONLY"),
                ],
            ),
            SizedBox(height=10),
            Text(text="ALWAYS 始终显示、AUTO 滚动时显示、THUMB_ONLY 只显示滑块", type="info", font_size=12),
            SizedBox(height=30),
            # ===== 7. 滚动物理效果 =====
            Text(text="7  滚动物理效果 (physics)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="physics 控制滚动到边界时的行为", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                height=150,
                width=400,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=ListView(
                    padding=10,
                    spacing=5,
                    physics=ScrollPhysics.CLAMPING,
                    children=[
                        Container(height=35, color=Color.from_hex("#409EFF"), border_radius=4, child=CenterText(f"Clamping {_ + 1}"))
                        for _ in range(5)
                    ],
                ),
            ),
            SizedBox(height=5),
            Text(text="CLAMPING（默认）— 滚动到边界即停止，无回弹效果", type="info", font_size=12),
            SizedBox(height=30),
            # ===== 8. 交互操作指南 =====
            Text(text="8  滚动条交互操作指南", font_size=18, bold=True),
            SizedBox(height=15),
            Container(
                padding=15,
                color=Color.from_hex("#F0F0F0"),
                border_radius=4,
                border_color=Color.from_hex("#DCDFE6"),
                border_width=1,
                child=Column(
                    children=[
                        Text(text="鼠标操作", font_size=14, bold=True),
                        SizedBox(height=8),
                        Text(text="• 鼠标滚轮：上下/左右滚动内容", font_size=12),
                        SizedBox(height=4),
                        Text(text="• 拖拽滑块：拖动滚动条滑块快速定位", font_size=12),
                        SizedBox(height=4),
                        Text(text="• 点击轨道：点击滚动条轨道跳转到指定位置", font_size=12),
                        SizedBox(height=4),
                        Text(text="• 悬停效果：鼠标悬停时滚动条颜色变化", font_size=12),
                        SizedBox(height=15),
                        Divider(),
                        SizedBox(height=15),
                        Text(text="模式说明", font_size=14, bold=True),
                        SizedBox(height=8),
                        Text(text="• ALWAYS：始终显示滑块和轨道，适合需要持续指示位置的场景", font_size=12),
                        SizedBox(height=4),
                        Text(text="• AUTO：滚动时显示，停止 1.5 秒后自动淡出，兼顾美观与可用性", font_size=12),
                        SizedBox(height=4),
                        Text(text="• HOVER：鼠标悬停在滚动区域时才显示，适合内容优先的界面", font_size=12),
                        SizedBox(height=4),
                        Text(text="• THUMB_ONLY：只显示滑块不显示轨道，简洁现代（默认模式）", font_size=12),
                        SizedBox(height=4),
                        Text(text="• NEVER：不显示滚动条，适合自定义滚动交互的场景", font_size=12),
                    ],
                    spacing=5,
                ),
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="ListView / Scrollbar 列表与滚动条完整演示",
        width=800,
        height=1100,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("ListView / Scrollbar 列表与滚动条完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 普通列表模式")
    print("  2. 滚动条模式 (scrollbar_mode) - 五种模式对比")
    print("  3. 间距控制 (spacing)")
    print("  4. 内边距 (padding)")
    print("  5. 自适应内容高度 (shrink_wrap)")
    print("  6. 水平滚动 (scroll_direction) - 含水平滚动条模式对比")
    print("  7. 滚动物理效果 (physics)")
    print("  8. 滚动条交互操作指南")
    print()
    print("=" * 70)
    create_demo_window().run()
