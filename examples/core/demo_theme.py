#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
自定义主题演示

演示内容：
1. 内置主题切换：theme_manager.set_theme("light" / "dark")，整窗自动重布局 + 重绘
2. 自定义主题：SeedTokens → Theme(seeds) → theme_manager.register → set_theme
3. token 级最终覆盖：SeedTokens(overrides={...}) 覆盖派生 token（不重算派生链）
4. 组件级覆盖：SeedTokens(components={...}) 覆盖颜色与尺寸/间距
"""

from tiny_gui.core import create_signal
from tiny_gui.theme import SeedTokens, Theme, theme_manager
from tiny_gui.ui import Button, Column, Divider, Row, SizedBox, Tag, Text, Window

CUSTOM_THEME_NAME = "demo-ocean"


def _custom_seeds() -> SeedTokens:
    return SeedTokens(
        name=CUSTOM_THEME_NAME,
        color_primary="#0EA5E9",
        color_success="#10B981",
        color_warning="#F59E0B",
        color_error="#EF4444",
        color_info="#64748B",
        color_bg_base="#F8FAFC",
        color_text_base="#0F172A",
        border_radius=10,
        # overrides 是派生完成后的最终覆盖；覆盖 primary 不会连带重算 primary_bg
        overrides={
            "bg_container": "#F1F5F9",
            "border_radius_sm": 8,
        },
        # 组件级覆盖：颜色 / 尺寸 / 间距统一按组件名声明
        components={
            "Button": {"height": 38, "padding_x": 18},
            "Tag": {"height": 24, "close_size": 12},
        },
    )


def create_demo_window():
    current, set_current = create_signal(f"当前主题：{theme_manager.current_theme.name}")
    info, set_info = create_signal("")

    def _sync_labels():
        theme = theme_manager.current_theme
        set_current(f"当前主题：{theme.name}")
        set_info(
            f"primary={theme.primary.to_hex()}  border_radius={theme.border_radius}  "
            f"bg_container={theme.bg_container.to_hex()}"
        )

    def apply_custom():
        theme_manager.register(Theme(_custom_seeds()))
        theme_manager.set_theme(CUSTOM_THEME_NAME)
        _sync_labels()
        set_info(
            f"自定义主题：种子 + overrides + components 覆盖；"
            f"primary={theme_manager.current_theme.primary.to_hex()}  "
            f"border_radius_sm={theme_manager.current_theme.border_radius_sm}  "
            f"Button.height=38  Tag.height=24"
        )

    def use_builtin(name):
        theme_manager.set_theme(name)
        _sync_labels()

    _sync_labels()

    return Window(
        title="自定义主题演示",
        width=720,
        height=560,
        children=[
            Column(
                padding=24,
                spacing=14,
                children=[
                    Text(text="主题与自定义主题", font_size=24, bold=True),
                    Text(
                        text="组件在 render/layout 时读取 theme_manager.current_theme；切换主题即整窗重布局 + 重绘",
                        type="info",
                        font_size=13,
                    ),
                    Row(
                        children=[
                            Button(text="内置 light", on_click=lambda: use_builtin("light")),
                            SizedBox(width=8),
                            Button(text="内置 dark", on_click=lambda: use_builtin("dark")),
                            SizedBox(width=8),
                            Button(
                                text="自定义主题（SeedTokens + components）",
                                type="primary",
                                on_click=apply_custom,
                            ),
                        ]
                    ),
                    Divider(),
                    Text(text=current, font_size=14, bold=True),
                    Text(text=info, type="info", font_size=12),
                    SizedBox(height=8),
                    Text(text="状态色随主题派生（按钮阅读当前主题 token）", font_size=13),
                    Row(
                        children=[
                            Button(text="primary", type="primary"),
                            SizedBox(width=8),
                            Button(text="success", type="success"),
                            SizedBox(width=8),
                            Button(text="warning", type="warning"),
                            SizedBox(width=8),
                            Button(text="error", type="error"),
                            SizedBox(width=8),
                            Button(text="info", type="info"),
                        ]
                    ),
                    SizedBox(height=8),
                    Row(
                        children=[
                            Tag(text="Tag height=24", closable=True),
                            SizedBox(width=8),
                            Tag(text="success", type="success"),
                            SizedBox(width=8),
                            Tag(text="warning", type="warning"),
                        ]
                    ),
                    SizedBox(height=8),
                    Text(
                        text="SeedTokens 表达种子；overrides 做派生后的 token 级最终覆盖；"
                        "components 按组件覆盖颜色与尺寸（未知 key 会抛 ValueError）",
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
    print("自定义主题演示")
    print("=" * 70)
    print("演示内容：")
    print("  1. 内置 light / dark 切换（整窗重布局 + 重绘）")
    print("  2. SeedTokens -> Theme(seeds) -> theme_manager.register -> set_theme")
    print("  3. overrides 覆盖派生 token（bg_container / border_radius_sm）")
    print("  4. components 覆盖 Button / Tag 的颜色与尺寸")
    print("=" * 70)
    create_demo_window().run()
