#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
compact 紧凑主题完整功能演示
注册 default / compact / dark / dark-compact 四套主题，运行时切换对比密度
"""

from tiny_gui import create_signal
from tiny_gui.theme import SeedTokens, Theme, theme_manager
from tiny_gui.ui import (
    Button,
    Column,
    Input,
    ListView,
    Menu,
    MenuItem,
    Row,
    SizedBox,
    TabItem,
    Table,
    Tabs,
    Tag,
    Text,
    Window,
)
from tiny_gui.ui.display.virtual_table import TableColumn


def _ensure_themes():
    theme_manager.register(Theme(SeedTokens(name="light-compact", compact=True)))
    # 暗色中性基色（#000000 / #FFFFFF）由 SeedTokens(is_dark=True) 自动派生
    theme_manager.register(Theme(SeedTokens(name="dark-compact", is_dark=True, compact=True)))
    theme_manager.set_theme("light")


def create_demo_window():
    _ensure_themes()
    current, set_current = create_signal("light")
    density, set_density = create_signal("紧凑 21 / 28 / 35；字号 10 / 12 / 14 / 16")

    def switch(name):
        theme_manager.set_theme(name)
        set_current(name)
        if "compact" in name:
            set_density("紧凑 21 / 28 / 35；字号 10 / 12 / 14 / 16")
        else:
            set_density("默认 24 / 32 / 40；字号 10 / 12 / 14 / 18")

    buttons = Row(
        children=[
            Button(text="默认", on_click=lambda e: switch("light")),
            Button(text="紧凑", on_click=lambda e: switch("light-compact")),
            Button(text="暗色", on_click=lambda e: switch("dark")),
            Button(text="暗色紧凑", on_click=lambda e: switch("dark-compact")),
        ],
        spacing=12,
    )

    table = Table(
        columns=[
            TableColumn(data_index="name", title="名称", width=180),
            TableColumn(data_index="amount", title="数量", width=120, align="right"),
        ],
        data_source=[{"key": i, "name": f"条目 {i}", "amount": i * 10} for i in range(1, 6)],
        pagination=False,
    )

    content = Column(
        children=[
            Text(text="compact 紧凑主题完整演示", font_size=24, strong=True),
            SizedBox(height=5),
            Text(text="AntD compactAlgorithm 等价：字号 10/12/14/16，三档高度 21/28/35", color="info", font_size=14),
            SizedBox(height=20),
            buttons,
            SizedBox(height=10),
            Text(text="当前主题：", color="info"),
            Text(text=current),
            Text(text=density, color="secondary"),
            SizedBox(height=24),
            Text(text="Button / Tag / Input 密度对比", font_size=16, strong=True),
            SizedBox(height=8),
            Row(
                children=[
                    Button(text="主要按钮", type="primary"),
                    Button(text="默认按钮"),
                    Tag(text="标签一"),
                    Tag(text="标签二", color="success"),
                    SizedBox(width=160, child=Input(placeholder="输入框")),
                ],
                spacing=12,
            ),
            SizedBox(height=24),
            Text(text="Tabs / Menu", font_size=16, strong=True),
            SizedBox(height=8),
            Tabs(
                items=[
                    TabItem(key="a", label="选项一", children=Text(text="内容一")),
                    TabItem(key="b", label="选项二", children=Text(text="内容二")),
                ],
                active_key="a",
            ),
            SizedBox(height=12),
            Menu(items=[MenuItem(key="m1", label="菜单项一"), MenuItem(key="m2", label="菜单项二")], mode="inline"),
            SizedBox(height=24),
            Text(text="Table 行密度", font_size=16, strong=True),
            SizedBox(height=8),
            SizedBox(height=260, child=table),
        ],
        spacing=0,
        main_axis_align="start",
    )

    window = Window(
        title="compact 紧凑主题完整演示",
        width=900,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("compact 紧凑主题完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 四套主题：默认 / 紧凑 / 暗色 / 暗色紧凑")
    print("  2. Button / Tag / Input 密度变化")
    print("  3. Tabs / Menu / Table 行密度变化")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
