#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Stack + Positioned 堆叠布局示例

演示内容：
1. 基础堆叠 - 多个子组件重叠放置
2. Positioned 精确定位 - top/left/right/bottom
3. 对齐方式 - 9种对齐模式
4. 裁剪行为 - clip_behavior 控制溢出裁剪
"""

import sys
import os
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'src'
))

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, SizedBox,
    Stack, Positioned, Container, Divider, ListView
)


def create_demo_window():
    content = Column(
        children=[
            Text(text="Stack + Positioned 堆叠布局演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="Z 轴堆叠子组件，精确控制每个组件的位置", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础堆叠 - 多个子组件叠放", font_size=18, bold=True),
            SizedBox(height=10),
            Stack(
                children=[
                    Container(width=200, height=200, color="#409EFF", border_radius=8),
                    Container(width=150, height=150, color="#67C23A", border_radius=8),
                    Container(width=100, height=100, color="#E6A23C", border_radius=8),
                ],
                alignment='center',
            ),
            SizedBox(height=10),
            Text(text="三个彩色方块依次叠加，后添加的在上层", type="info", font_size=12),
            SizedBox(height=30),

            Text(text="2  Positioned 精确定位", font_size=18, bold=True),
            SizedBox(height=10),
            Stack(
                children=[
                    Container(width=300, height=200, color="#F0F0F0", border_radius=8,
                              border_color="#DCDFE6", border_width=1),
                    Positioned(
                        child=Container(width=60, height=60, color="#409EFF", border_radius=4),
                        top=10, left=10,
                    ),
                    Positioned(
                        child=Container(width=60, height=60, color="#67C23A", border_radius=4),
                        top=10, right=10,
                    ),
                    Positioned(
                        child=Container(width=60, height=60, color="#E6A23C", border_radius=4),
                        bottom=10, left=10,
                    ),
                    Positioned(
                        child=Container(width=60, height=60, color="#F56C6C", border_radius=4),
                        bottom=10, right=10,
                    ),
                    Positioned(
                        child=Container(width=80, height=40, color="#909399", border_radius=4,
                                        child=Text(text="居中", font_size=14,
                                                   type="primary")),
                        top=80, left=110,
                    ),
                ],
                alignment='topLeft',
            ),
            SizedBox(height=10),
            Text(text="Positioned 通过 top/left/right/bottom 精确控制每个角的位置", type="info", font_size=12),
            SizedBox(height=30),

            Text(text="3  对齐方式演示", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="9 种对齐方式控制非定位子组件的排列", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Row(
                        children=[
                            _make_alignment_demo('topLeft'),
                            SizedBox(width=10),
                            _make_alignment_demo('topCenter'),
                            SizedBox(width=10),
                            _make_alignment_demo('topRight'),
                        ],
                    ),
                    SizedBox(height=10),
                    Row(
                        children=[
                            _make_alignment_demo('centerLeft'),
                            SizedBox(width=10),
                            _make_alignment_demo('center'),
                            SizedBox(width=10),
                            _make_alignment_demo('centerRight'),
                        ],
                    ),
                    SizedBox(height=10),
                    Row(
                        children=[
                            _make_alignment_demo('bottomLeft'),
                            SizedBox(width=10),
                            _make_alignment_demo('bottomCenter'),
                            SizedBox(width=10),
                            _make_alignment_demo('bottomRight'),
                        ],
                    ),
                ],
                spacing=0,
            ),
            SizedBox(height=30),

            Text(text="4  实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="徽标（Badge）效果 - 右上角小红点", type="info", font_size=12),
            SizedBox(height=15),
            Stack(
                children=[
                    Button(text="消息", type="primary", width=120),
                    Positioned(
                        child=Container(width=16, height=16, color="#F56C6C", border_radius=8),
                        top=-4, right=-4,
                    ),
                ],
                alignment='center',
            ),
            SizedBox(height=20),
            Text(text="自定义 Tooltip 效果", type="info", font_size=12),
            SizedBox(height=15),
            Stack(
                children=[
                    Button(text="Hover 我", type="success"),
                    Positioned(
                        child=Container(
                            padding=8, color="#303133", border_radius=4,
                            child=Text(text="Tooltip 提示文字", font_size=12,
                                       type="primary"),
                        ),
                        top=-40, left=10,
                    ),
                ],
                alignment='center',
            ),
        ],
        spacing=0,
    )

    window = Window(
        title="Stack + Positioned 堆叠布局演示",
        width=800,
        height=1100,
        children=[ListView(padding=20, child=content)],
    )
    return window


def _make_alignment_demo(alignment: str):
    return Stack(
        children=[
            Container(width=120, height=80, color="#ECF5FF",
                      border_color="#DCDFE6", border_width=1, border_radius=4),
            Container(width=30, height=20, color="#409EFF", border_radius=2),
        ],
        alignment=alignment,
    )


if __name__ == "__main__":
    print("=" * 60)
    print("Stack + Positioned 堆叠布局演示")
    print("=" * 60)
    print()
    print("  1. 基础堆叠 - Z 轴叠放")
    print("  2. Positioned 精确定位")
    print("  3. 9 种对齐方式")
    print("  4. 实际应用场景（徽标、Tooltip）")
    print()
    print("=" * 60)

    window = create_demo_window()
    window.run()
