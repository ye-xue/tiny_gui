#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Dynamic 类型响应式切换演示

演示内容：
1. Dynamic(component=..., props=...) 按信号切换组件类（不是显隐，而是重建子树）
2. component=None 隐藏整个子树；再次切换回来会创建新实例（内部状态重置）
3. 每个子组件都收到同一份 props（构造参数 dict）
"""

from tiny_gui import Button, Column, Dynamic, Row, SizedBox, Text, Window, create_memo, create_signal
from tiny_gui.theme import theme_manager
from tiny_gui.ui import Container


class CardView(Container):
    """卡片视图：props.title 由 Dynamic 统一传入"""

    def __init__(self, title="", **kwargs):
        super().__init__(
            padding=16,
            color=theme_manager.current_theme.bg_elevated,
            border_color=theme_manager.current_theme.border_secondary,
            border_width=1,
            border_radius=theme_manager.current_theme.border_radius,
            child=Column(
                children=[
                    Text(text=title, font_size=16, bold=True),
                    SizedBox(height=6),
                    Text(text="卡片视图：适合展示结构化信息", type="info", font_size=13),
                ],
                spacing=0,
            ),
            **kwargs,
        )


class NoticeView(Container):
    """通知视图：同一份 props，不同组件类"""

    def __init__(self, title="", **kwargs):
        super().__init__(
            padding=16,
            color=theme_manager.current_theme.warning_light9,
            border_color=theme_manager.current_theme.warning,
            border_width=1,
            border_radius=theme_manager.current_theme.border_radius,
            child=Column(
                children=[
                    Text(text=title, font_size=16, bold=True, type="warning"),
                    SizedBox(height=6),
                    Text(text="通知视图：强调提示与警示信息", font_size=13),
                ],
                spacing=0,
            ),
            **kwargs,
        )


class CounterView(Container):
    """计数视图：内部状态在离开后销毁（再次切换回来会重建实例）"""

    def __init__(self, title="", **kwargs):
        count, set_count = create_signal(0)
        super().__init__(
            padding=16,
            color=theme_manager.current_theme.success_light9,
            border_color=theme_manager.current_theme.success,
            border_width=1,
            border_radius=theme_manager.current_theme.border_radius,
            child=Column(
                children=[
                    Text(text=title, font_size=16, bold=True, type="success"),
                    SizedBox(height=6),
                    Row(
                        children=[
                            Text(text=create_memo(lambda: f"内部计数：{count()}"), font_size=13),
                            SizedBox(width=12),
                            Button(text="+1", size="small", on_click=lambda: set_count(count() + 1)),
                        ]
                    ),
                ],
                spacing=0,
            ),
            **kwargs,
        )


COMPONENTS = {"card": CardView, "notice": NoticeView, "counter": CounterView}


def create_demo_window():
    variant, set_variant = create_signal("card")

    dynamic = Dynamic(
        component=create_memo(lambda: COMPONENTS.get(variant())),
        props={"title": "Dynamic 子组件标题"},
    )

    def switch(kind):
        set_variant(kind)

    return Window(
        title="Dynamic 类型响应式切换演示",
        width=640,
        height=520,
        children=[
            Column(
                padding=24,
                spacing=14,
                children=[
                    Text(text="Dynamic 类型响应式切换", font_size=24, bold=True),
                    Text(
                        text="component 是 Component 类或工厂；切换时销毁旧子树、创建新实例（不是显隐）",
                        type="info",
                        font_size=13,
                    ),
                    Row(
                        children=[
                            Button(text="卡片视图", type="primary", on_click=lambda: switch("card")),
                            SizedBox(width=8),
                            Button(text="通知视图", type="warning", on_click=lambda: switch("notice")),
                            SizedBox(width=8),
                            Button(text="计数视图", type="success", on_click=lambda: switch("counter")),
                            SizedBox(width=8),
                            Button(text="隐藏（component=None）", on_click=lambda: switch("none")),
                        ]
                    ),
                    dynamic,
                    Text(
                        text="切走再切回计数视图：内部计数归零（旧实例已销毁，新实例重新创建）",
                        type="info",
                        font_size=12,
                    ),
                ],
                cross_axis_align="start",
            )
        ],
    )


if __name__ == "__main__":
    print("=" * 70)
    print("Dynamic 类型响应式切换演示")
    print("=" * 70)
    print("演示内容：")
    print("  1. component 按信号切换组件类（card / notice / counter）")
    print("  2. component=None 隐藏子树")
    print("  3. 切走再切回：内部状态重置（子树重建）")
    print("=" * 70)
    create_demo_window().run()
