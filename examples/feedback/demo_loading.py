#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Spinner 加载动画组件完整功能演示
展示独立使用、包裹子组件、不同尺寸等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Spinner, Button, SizedBox, Divider, ListView, Container
from tiny_gui import create_signal, create_computed


def create_demo_window():
    loading_signal, set_loading = create_signal(False)

    content = Column(
        children=[
            Text(text="Spinner 加载动画组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示独立使用、包裹子组件、不同尺寸等效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  独立 Spinner", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="独立使用的加载动画", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="SizedBox(20)", font_size=12),
                            SizedBox(height=5),
                            SizedBox(width=20, height=20, child=Spinner()),
                        ],
                        spacing=0,
                        cross_axis_align='center',
                    ),
                    SizedBox(width=30),
                    Column(
                        children=[
                            Text(text="SizedBox(30)", font_size=12),
                            SizedBox(height=5),
                            SizedBox(width=30, height=30, child=Spinner()),
                        ],
                        spacing=0,
                        cross_axis_align='center',
                    ),
                    SizedBox(width=30),
                    Column(
                        children=[
                            Text(text="SizedBox(40)", font_size=12),
                            SizedBox(height=5),
                            SizedBox(width=40, height=40, child=Spinner()),
                        ],
                        spacing=0,
                        cross_axis_align='center',
                    ),
                ]
            ),
            SizedBox(height=30),

            Text(text="2  包裹子组件", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Spinner 包裹按钮，loading 时显示遮罩", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="加载中状态：", font_size=12),
                            SizedBox(height=8),
                            Spinner(
                                child=Button(text="提交", type="primary"),
                                loading=True,
                            ),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=40),
                    Column(
                        children=[
                            Text(text="正常状态：", font_size=12),
                            SizedBox(height=8),
                            Spinner(
                                child=Button(text="提交", type="primary"),
                                loading=False,
                            ),
                        ],
                        spacing=0,
                    ),
                ]
            ),
            SizedBox(height=30),

            Text(text="3  自定义颜色", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 color 参数自定义动画颜色", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    SizedBox(width=30, height=30, child=Spinner(color="#409EFF")),
                    SizedBox(width=20),
                    SizedBox(width=30, height=30, child=Spinner(color="#67C23A")),
                    SizedBox(width=20),
                    SizedBox(width=30, height=30, child=Spinner(color="#E6A23C")),
                    SizedBox(width=20),
                    SizedBox(width=30, height=30, child=Spinner(color="#F56C6C")),
                ]
            ),
            SizedBox(height=30),

            Text(text="4  不同透明度遮罩", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="overlay_opacity 控制遮罩透明度", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Column(
                        children=[
                            Text(text="opacity=0.3", font_size=12),
                            SizedBox(height=5),
                            Spinner(
                                child=Container(width=80, height=60, color="#409EFF", border_radius=4),
                                loading=True, overlay_opacity=0.3,
                            ),
                        ],
                        spacing=0,
                        cross_axis_align='center',
                    ),
                    SizedBox(width=20),
                    Column(
                        children=[
                            Text(text="opacity=0.5", font_size=12),
                            SizedBox(height=5),
                            Spinner(
                                child=Container(width=80, height=60, color="#409EFF", border_radius=4),
                                loading=True, overlay_opacity=0.5,
                            ),
                        ],
                        spacing=0,
                        cross_axis_align='center',
                    ),
                    SizedBox(width=20),
                    Column(
                        children=[
                            Text(text="opacity=0.8", font_size=12),
                            SizedBox(height=5),
                            Spinner(
                                child=Container(width=80, height=60, color="#409EFF", border_radius=4),
                                loading=True, overlay_opacity=0.8,
                            ),
                        ],
                        spacing=0,
                        cross_axis_align='center',
                    ),
                ]
            ),
            SizedBox(height=30),

            Text(text="5  响应式切换 loading 状态", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="点击按钮切换 loading，演示响应式数据绑定", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Spinner(
                        child=Button(text="点击切换加载状态", type="primary",
                                     on_click= lambda : set_loading(not loading_signal()) ),
                        loading=loading_signal,
                    ),
                    SizedBox(width=30),
                    Column(
                        children=[
                            Text(text="当前状态：", font_size=12),
                            SizedBox(height=4),
                            Text(text=create_computed(lambda: f"{' 加载中' if loading_signal() else ' 正常'}"),
                                 font_size=12, bold=True),
                        ],
                        spacing=2,
                    ),
                ],
                cross_axis_align='center',
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="Spinner 加载动画组件完整演示",
        width=800,
        height=700,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Spinner 加载动画组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 独立 Spinner - 不同尺寸")
    print("  2. 包裹子组件 - 加载遮罩")
    print("  3. 自定义颜色")
    print("  4. 不同透明度遮罩")
    print("  5. 响应式切换 loading 状态")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
