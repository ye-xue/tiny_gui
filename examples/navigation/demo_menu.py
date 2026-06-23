#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Menu 菜单组件完整功能演示
展示垂直/水平/内联模式、多级嵌套、图标、Menu嵌套Menu等效果
"""

from tiny_gui.ui import Window, Column, Text, Menu, MenuItem, SizedBox, Divider, ListView
from tiny_gui.ui.enums import MenuMode


def create_demo_window():
    content = Column(
        children=[
            Text(text="Menu 菜单组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示垂直/水平/内联模式、多级嵌套、Menu嵌套Menu等效果", type="info", font_size=14),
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
            Text(text="3  Menu 嵌套 Menu（内联可折叠，推荐方式）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="children= 使用 Menu 嵌套 Menu，结构统一一致", type="info", font_size=12),
            SizedBox(height=15),
            Menu(
                children=[
                    Menu(label="首页", icon="🏠", key="home"),
                    Menu(
                        label="用户管理",
                        icon="👤",
                        key="user",
                        children=[
                            Menu(label="用户列表", key="user-list"),
                            Menu(label="角色管理", key="user-role"),
                            Menu(label="权限设置", key="user-auth"),
                        ],
                    ),
                    Menu(
                        label="产品管理",
                        icon="📦",
                        key="products",
                        children=[
                            Menu(label="产品列表", key="prod-list"),
                            Menu(label="添加产品", key="prod-add"),
                            Menu(label="产品分类", key="prod-cat"),
                        ],
                    ),
                    Menu(label="系统设置", icon="⚙", key="settings"),
                ],
                mode=MenuMode.INLINE,
                on_select=lambda key: print(f"[on_select] 选中: {key}"),
                on_open_change=lambda key, expanded: print(
                    f"[on_open_change] {key} -> {'展开' if expanded else '折叠'}"
                ),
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
            Text(text="5  Menu 嵌套 Menu（多层级深度）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Menu 嵌套 Menu 支持任意层级深度", type="info", font_size=12),
            SizedBox(height=15),
            Menu(
                children=[
                    Menu(
                        label="计划管理",
                        icon="📅",
                        key="plan_manage",
                        children=[
                            Menu(
                                label="OTIS排产",
                                icon="📊",
                                key="otis_scheduling",
                                children=[
                                    Menu(label="客户序号", icon="📋", key="client_serial_number"),
                                    Menu(label="排产明细", icon="📝", key="schedule_detail"),
                                    Menu(label="主件配置", icon="⚙", key="master_config"),
                                    Menu(label="件号配置", icon="🔩", key="part_number_config"),
                                    Menu(label="主类型排产配置", icon="🔧", key="master_type_schedule_config"),
                                ],
                            ),
                            Menu(
                                label="OTIS装箱完工",
                                icon="📦",
                                key="otis_packing_finished",
                                children=[
                                    Menu(label="扫描", icon="�", key="scan"),
                                    Menu(label="明细", icon="📄", key="detail"),
                                ],
                            ),
                        ],
                    ),
                    Menu(
                        label="生产管理",
                        icon="🏭",
                        key="production_manage",
                        children=[
                            Menu(label="工单管理", icon="📑", key="work_order"),
                            Menu(label="报工记录", icon="✅", key="report_record"),
                        ],
                    ),
                    Menu(label="系统设置", icon="⚙", key="system_settings"),
                ],
                mode=MenuMode.INLINE,
                on_select=lambda key: print(f"[on_select] 选中: {key}"),
                on_open_change=lambda key, expanded: print(
                    f"[on_open_change] {key} -> {'展开' if expanded else '折叠'}"
                ),
            ),
            SizedBox(height=30),
            Text(text="6  Menu 嵌套 Menu（带禁用和分割线）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="使用 disabled 和 divided 参数控制", type="info", font_size=12),
            SizedBox(height=15),
            Menu(
                children=[
                    Menu(
                        label="数据管理",
                        icon="💾",
                        key="data_manage",
                        children=[
                            Menu(label="数据导入", key="import"),
                            Menu(label="数据导出", key="export"),
                            Menu(label="数据备份", key="backup", disabled=True),
                        ],
                    ),
                ],
                mode=MenuMode.INLINE,
                on_select=lambda key: print(f"[on_select] 选中: {key}"),
            ),
            SizedBox(height=30),
            Text(text="7  兼容方式：items= 和 data=（向后兼容）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="旧的 MenuItem 和 dict 方式仍然可用", type="info", font_size=12),
            SizedBox(height=15),
            Menu(
                data=[
                    {
                        "label": "计划管理",
                        "key": "plan_manage_v2",
                        "icon": "📅",
                        "children": [
                            {"label": "排产明细", "key": "schedule_detail_v2"},
                            {"label": "主件配置", "key": "master_config_v2"},
                        ],
                    },
                    {
                        "label": "系统设置",
                        "key": "system_settings_v2",
                        "icon": "⚙",
                    },
                ],
                mode=MenuMode.INLINE,
                on_select=lambda key: print(f"选中: {key}"),
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Menu 菜单组件完整演示",
        width=800,
        height=1150,
        children=[
            ListView(padding=20, child=content),
        ],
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
    print("  3. Menu 嵌套 Menu（推荐方式）")
    print("  4. 带禁用项和分割线的菜单")
    print("  5. Menu 嵌套 Menu（多层级深度）")
    print("  6. Menu 嵌套 Menu（带禁用和分割线）")
    print("  7. 兼容方式：items= 和 data=（向后兼容）")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
