#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Menu 菜单组件完整功能演示
展示垂直/水平/内联模式、多级嵌套、图标等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Menu, MenuItem, SizedBox, Divider, ListView
from tiny_gui.ui.enums import MenuMode


def create_demo_window():
    content = Column(
        children=[
            Text(text="Menu 菜单组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示垂直/水平/内联模式、多级嵌套等效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  垂直菜单", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="mode=VERTICAL 显示垂直菜单", type="info", font_size=12),
            SizedBox(height=15),
            Menu(
                items=[
                    MenuItem("home", "首页", icon="🏠"),
                    MenuItem("user", "用户管理", icon="👤"),
                    MenuItem("settings", "系统设置", icon="⚙"),
                ],
                mode=MenuMode.VERTICAL,
            ),
            SizedBox(height=30),

            Text(text="2  水平菜单", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="mode=HORIZONTAL 显示水平菜单", type="info", font_size=12),
            SizedBox(height=15),
            Menu(
                items=[
                    MenuItem("home", "首页", icon="🏠"),
                    MenuItem("products", "产品", icon="📦"),
                    MenuItem("about", "关于", icon="ℹ"),
                    MenuItem("contact", "联系", icon="📧"),
                ],
                mode=MenuMode.HORIZONTAL,
            ),
            SizedBox(height=30),

            Text(text="3  内联菜单（可折叠子菜单）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="mode=INLINE 支持展开/折叠子菜单", type="info", font_size=12),
            SizedBox(height=15),
            Menu(
                items=[
                    MenuItem("home", "首页", icon="🏠"),
                    MenuItem("user", "用户管理", icon="👤", children=[
                        MenuItem("user-list", "用户列表"),
                        MenuItem("user-role", "角色管理"),
                        MenuItem("user-auth", "权限设置"),
                    ]),
                    MenuItem("products", "产品管理", icon="📦", children=[
                        MenuItem("prod-list", "产品列表"),
                        MenuItem("prod-add", "添加产品"),
                        MenuItem("prod-cat", "产品分类"),
                    ]),
                    MenuItem("settings", "系统设置", icon="⚙"),
                ],
                mode=MenuMode.INLINE,
            ),
            SizedBox(height=30),

            Text(text="4  带禁用项和分割线的菜单", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="disabled 和 divided 控制禁用和分割线", type="info", font_size=12),
            SizedBox(height=15),
            Menu(
                items=[
                    MenuItem("edit", "编辑"),
                    MenuItem("copy", "复制"),
                    MenuItem("paste", "粘贴", disabled=True),
                    MenuItem("", "", divided=True),
                    MenuItem("delete", "删除"),
                    MenuItem("rename", "重命名"),
                ],
                mode=MenuMode.VERTICAL,
            ),
            SizedBox(height=30),
        ],
        spacing=10
    )

    window = Window(
        title="Menu 菜单组件完整演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Menu 菜单组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 垂直菜单")
    print("  2. 水平菜单")
    print("  3. 内联菜单（可折叠）")
    print("  4. 带禁用项和分割线的菜单")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
