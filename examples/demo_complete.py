#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
综合演示：垂直菜单 + 路由 + 控制台

布局结构：
┌──────────────────────────────────────────┐
│  左侧垂直菜单  │   右侧路由视图（页面区）  │
├────────────────┴─────────────────────────┤
│  底部控制台（输出导航和操作日志）          │
└──────────────────────────────────────────┘

每个菜单项对应一个路由，页面包含不同的组件内容。
所有导航和操作变化实时输出到底部控制台。
"""

from tiny_gui.core import Router
from tiny_gui.ui import (
    Window,
    Column,
    Row,
    Text,
    Button,
    Container,
    SizedBox,
    Divider,
    RouterView,
    Menu,
    Console,
    Card,
    Tag,
    Progress,
    TableColumn,
    VirtualTable,
    Switch,
    Slider,
    Select,
    SelectOption,
    Input,
    ListView,
    Padding,
    Expanded,
    Timeline,
    TimelineItem,
)
from tiny_gui.ui.enums import MenuMode, ComponentType, ScrollbarMode


_SUCCESS_COLOR = "#67C23A"
_PRIMARY_COLOR = "#409EFF"
_WARNING_COLOR = "#E6A23C"
_DANGER_COLOR = "#F56C6C"
_INFO_COLOR = "#909399"


def _timestamp():
    from datetime import datetime

    return datetime.now().strftime("%H:%M:%S")


def create_console():
    return Console(
        max_lines=500,
        selectable=True,
        scrollbar_mode=ScrollbarMode.THUMB_ONLY,
        bg_color="#1E1E1E",
        border_radius=4,
    )


class HomePage(Column):
    def __init__(self, console=None, **kwargs):
        self.console = console
        super().__init__(
            children=[
                Padding(
                    padding=24,
                    child=Column(
                        children=[
                            Text(text="🏠 首页", font_size=26, bold=True),
                            SizedBox(height=8),
                            Text(text="欢迎使用 Tiny GUI 框架综合演示", type="info", font_size=14),
                            SizedBox(height=24),
                            Row(
                                children=[
                                    Expanded(
                                        child=Card(
                                            child=Column(
                                                children=[
                                                    Text(text="📦 组件数量", font_size=13, type="info"),
                                                    SizedBox(height=6),
                                                    Text(text="50+", font_size=28, bold=True, type="primary"),
                                                    SizedBox(height=4),
                                                    Text(
                                                        text="涵盖布局、表单、展示、导航、反馈",
                                                        font_size=11,
                                                        type="info",
                                                    ),
                                                ],
                                                spacing=4,
                                                padding=16,
                                            ),
                                        ),
                                    ),
                                    SizedBox(width=12),
                                    Expanded(
                                        child=Card(
                                            child=Column(
                                                children=[
                                                    Text(text="🎨 主题系统", font_size=13, type="info"),
                                                    SizedBox(height=6),
                                                    Text(text="亮色/暗色", font_size=20, bold=True, type="success"),
                                                    SizedBox(height=4),
                                                    Text(
                                                        text="设计令牌 + Element Plus 风格", font_size=11, type="info"
                                                    ),
                                                ],
                                                spacing=4,
                                                padding=16,
                                            ),
                                        ),
                                    ),
                                    SizedBox(width=12),
                                    Expanded(
                                        child=Card(
                                            child=Column(
                                                children=[
                                                    Text(text="⚡ 响应式", font_size=13, type="info"),
                                                    SizedBox(height=6),
                                                    Text(text="Signal", font_size=20, bold=True, type="warning"),
                                                    SizedBox(height=4),
                                                    Text(text="类似 SolidJS 的细粒度响应式", font_size=11, type="info"),
                                                ],
                                                spacing=4,
                                                padding=16,
                                            ),
                                        ),
                                    ),
                                ],
                            ),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="🚀 快速导航", font_size=16, bold=True),
                                        SizedBox(height=12),
                                        Row(
                                            children=[
                                                Button(
                                                    text="📊 仪表盘",
                                                    type="primary",
                                                    on_click=lambda: self._nav("/dashboard"),
                                                ),
                                                SizedBox(width=10),
                                                Button(
                                                    text="👥 用户管理",
                                                    type="success",
                                                    on_click=lambda: self._nav("/users"),
                                                ),
                                                SizedBox(width=10),
                                                Button(
                                                    text="⚙ 系统设置",
                                                    type="warning",
                                                    on_click=lambda: self._nav("/settings"),
                                                ),
                                                SizedBox(width=10),
                                                Button(
                                                    text="ℹ 关于",
                                                    type="info",
                                                    on_click=lambda: self._nav("/about"),
                                                ),
                                            ],
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                        ],
                        spacing=0,
                    ),
                ),
            ],
            spacing=0,
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🧭 从首页导航到 {path}",
                type=ComponentType.INFO,
            )
        router = self.get_router()
        if router:
            router.push(path)


class DashboardPage(Column):
    def __init__(self, console=None, **kwargs):
        self.console = console
        self._progress_val = 68

        super().__init__(
            children=[
                Padding(
                    padding=24,
                    child=Column(
                        children=[
                            Text(text="📊 仪表盘", font_size=26, bold=True),
                            SizedBox(height=8),
                            Text(text="数据概览与统计信息", type="info", font_size=14),
                            SizedBox(height=20),
                            Row(
                                children=[
                                    Expanded(
                                        child=Card(
                                            child=Column(
                                                children=[
                                                    Text(text="总用户数", font_size=12, type="info"),
                                                    SizedBox(height=4),
                                                    Row(
                                                        children=[
                                                            Text(
                                                                text="12,846", font_size=24, bold=True, type="primary"
                                                            ),
                                                            SizedBox(width=8),
                                                            Tag(text="+12%", type="success", size="small"),
                                                        ],
                                                    ),
                                                ],
                                                spacing=0,
                                                padding=16,
                                            ),
                                        ),
                                    ),
                                    SizedBox(width=12),
                                    Expanded(
                                        child=Card(
                                            child=Column(
                                                children=[
                                                    Text(text="今日活跃", font_size=12, type="info"),
                                                    SizedBox(height=4),
                                                    Row(
                                                        children=[
                                                            Text(text="3,421", font_size=24, bold=True, type="success"),
                                                            SizedBox(width=8),
                                                            Tag(text="+5%", type="warning", size="small"),
                                                        ],
                                                    ),
                                                ],
                                                spacing=0,
                                                padding=16,
                                            ),
                                        ),
                                    ),
                                    SizedBox(width=12),
                                    Expanded(
                                        child=Card(
                                            child=Column(
                                                children=[
                                                    Text(text="系统负载", font_size=12, type="info"),
                                                    SizedBox(height=4),
                                                    Row(
                                                        children=[
                                                            Text(text="42%", font_size=24, bold=True, type="warning"),
                                                            SizedBox(width=8),
                                                            Tag(text="正常", type="success", size="small"),
                                                        ],
                                                    ),
                                                ],
                                                spacing=0,
                                                padding=16,
                                            ),
                                        ),
                                    ),
                                ],
                            ),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="📈 项目进度", font_size=16, bold=True),
                                        SizedBox(height=14),
                                        Row(
                                            children=[
                                                Text(text="核心模块", font_size=13),
                                                SizedBox(width=8),
                                                Expanded(
                                                    child=Progress(
                                                        value=92,
                                                        color=_SUCCESS_COLOR,
                                                        stroke_width=16,
                                                    ),
                                                ),
                                                SizedBox(width=8),
                                                Text(text="92%", font_size=13, bold=True),
                                            ],
                                        ),
                                        SizedBox(height=10),
                                        Row(
                                            children=[
                                                Text(text="路由系统", font_size=13),
                                                SizedBox(width=8),
                                                Expanded(
                                                    child=Progress(
                                                        value=85,
                                                        color=_PRIMARY_COLOR,
                                                        stroke_width=16,
                                                    ),
                                                ),
                                                SizedBox(width=8),
                                                Text(text="85%", font_size=13, bold=True),
                                            ],
                                        ),
                                        SizedBox(height=10),
                                        Row(
                                            children=[
                                                Text(text="UI 组件库", font_size=13),
                                                SizedBox(width=8),
                                                Expanded(
                                                    child=Progress(
                                                        value=self._progress_val,
                                                        color=_WARNING_COLOR,
                                                        stroke_width=16,
                                                    ),
                                                ),
                                                SizedBox(width=8),
                                                Text(text=f"{self._progress_val}%", font_size=13, bold=True),
                                            ],
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="🏷 系统标签", font_size=16, bold=True),
                                        SizedBox(height=12),
                                        Row(
                                            children=[
                                                Tag(text="响应式", type="primary"),
                                                SizedBox(width=8),
                                                Tag(text="Router", type="success"),
                                                SizedBox(width=8),
                                                Tag(text="Win32", type="warning"),
                                                SizedBox(width=8),
                                                Tag(text="无依赖", type="danger"),
                                                SizedBox(width=8),
                                                Tag(text="Flutter 风格", type="info"),
                                            ],
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Row(
                                children=[
                                    Button(
                                        text="← 返回首页",
                                        type="default",
                                        size="small",
                                        on_click=lambda: self._nav("/"),
                                    ),
                                    SizedBox(width=10),
                                    Button(
                                        text="🔄 刷新数据",
                                        type="primary",
                                        size="small",
                                        on_click=self._refresh,
                                    ),
                                ],
                            ),
                        ],
                        spacing=0,
                    ),
                ),
            ],
            spacing=0,
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🧭 从仪表盘导航到 {path}",
                type=ComponentType.INFO,
            )
        router = self.get_router()
        if router:
            router.push(path)

    def _refresh(self):
        self._progress_val = (self._progress_val + 3) % 101
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🔄 仪表盘数据已刷新，UI 组件库进度: {self._progress_val}%",
                type=ComponentType.SUCCESS,
                bold=True,
            )


class UsersPage(Column):
    def __init__(self, console=None, **kwargs):
        self.console = console
        self._users = [
            {"id": 1, "name": "张三", "email": "zhangsan@example.com", "role": "管理员", "status": "启用"},
            {"id": 2, "name": "李四", "email": "lisi@example.com", "role": "编辑者", "status": "启用"},
            {"id": 3, "name": "王五", "email": "wangwu@example.com", "role": "用户", "status": "禁用"},
            {"id": 4, "name": "赵六", "email": "zhaoliu@example.com", "role": "用户", "status": "启用"},
            {"id": 5, "name": "孙七", "email": "sunqi@example.com", "role": "编辑者", "status": "启用"},
        ]
        self._counter = len(self._users)
        super().__init__(children=[], spacing=0)
        self._build_content()

    def _build_content(self):
        self._children.clear()
        self.add_child(
            Padding(
                padding=24,
                child=Column(
                    children=[
                        Text(text="👥 用户管理", font_size=26, bold=True),
                        SizedBox(height=8),
                        Text(text="用户列表与操作管理", type="info", font_size=14),
                        SizedBox(height=20),
                        Row(
                            children=[
                                Button(
                                    text="➕ 添加用户",
                                    type="primary",
                                    size="small",
                                    on_click=self._add_user,
                                ),
                                SizedBox(width=8),
                                Button(
                                    text="🗑 删除最后一个",
                                    type="danger",
                                    size="small",
                                    on_click=self._remove_last,
                                ),
                                SizedBox(width=8),
                                Button(
                                    text="🔄 重置列表",
                                    type="warning",
                                    size="small",
                                    on_click=self._reset_list,
                                ),
                                SizedBox(width=8),
                                Button(
                                    text="← 返回首页",
                                    type="default",
                                    size="small",
                                    on_click=lambda: self._nav("/"),
                                ),
                            ],
                        ),
                        SizedBox(height=16),
                        VirtualTable(
                            columns=[
                                TableColumn(key="id", title="ID", width=50),
                                TableColumn(key="name", title="姓名", width=100),
                                TableColumn(key="email", title="邮箱", width=180),
                                TableColumn(key="role", title="角色", width=80),
                                TableColumn(key="status", title="状态", width=70),
                                TableColumn(key="action", title="操作", width=160),
                            ],
                            records=[
                                {
                                    "id": u["id"],
                                    "name": u["name"],
                                    "email": u["email"],
                                    "role": u["role"],
                                    "status": u["status"],
                                    "action": "[编辑] [删除]",
                                }
                                for u in self._users
                            ],
                            row_height=36,
                            header_height=40,
                        ),
                    ],
                    spacing=0,
                ),
            ),
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🧭 从用户管理导航到 {path}",
                type=ComponentType.INFO,
            )
        router = self.get_router()
        if router:
            router.push(path)

    def _add_user(self):
        names = ["陈八", "周九", "吴十", "郑十一", "王十二"]
        self._counter += 1
        idx = self._counter % len(names)
        new_user = {
            "id": self._counter,
            "name": f"{names[idx]}_{self._counter}",
            "email": f"user{self._counter}@example.com",
            "role": "用户",
            "status": "启用",
        }
        self._users.append(new_user)
        self._build_content()
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] ➕ 添加用户: {new_user['name']} (ID: {new_user['id']})",
                type=ComponentType.SUCCESS,
                bold=True,
            )

    def _remove_last(self):
        if not self._users:
            if self.console:
                self.console.write(
                    text=f"[{_timestamp()}] ⚠ 用户列表为空，无法删除",
                    type=ComponentType.WARNING,
                )
            return
        removed = self._users.pop()
        self._build_content()
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🗑 删除用户: {removed['name']} (ID: {removed['id']})",
                type=ComponentType.DANGER,
                bold=True,
            )

    def _reset_list(self):
        self._users = [
            {"id": 1, "name": "张三", "email": "zhangsan@example.com", "role": "管理员", "status": "启用"},
            {"id": 2, "name": "李四", "email": "lisi@example.com", "role": "编辑者", "status": "启用"},
            {"id": 3, "name": "王五", "email": "wangwu@example.com", "role": "用户", "status": "禁用"},
            {"id": 4, "name": "赵六", "email": "zhaoliu@example.com", "role": "用户", "status": "启用"},
            {"id": 5, "name": "孙七", "email": "sunqi@example.com", "role": "编辑者", "status": "启用"},
        ]
        self._counter = len(self._users)
        self._build_content()
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🔄 用户列表已重置为默认数据",
                type=ComponentType.WARNING,
                bold=True,
            )


class SettingsPage(Column):
    def __init__(self, console=None, **kwargs):
        self.console = console
        self._notify_on = True
        self._sound_on = False
        self._lang = "zh-CN"

        super().__init__(
            children=[
                Padding(
                    padding=24,
                    child=Column(
                        children=[
                            Text(text="⚙ 系统设置", font_size=26, bold=True),
                            SizedBox(height=8),
                            Text(text="修改系统偏好和配置", type="info", font_size=14),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="🔔 通知设置", font_size=16, bold=True),
                                        SizedBox(height=14),
                                        Row(
                                            children=[
                                                Text(text="启用通知", font_size=14),
                                                SizedBox(width=16),
                                                Switch(
                                                    value=self._notify_on,
                                                    on_change=self._on_notify_change,
                                                ),
                                            ],
                                        ),
                                        SizedBox(height=10),
                                        Row(
                                            children=[
                                                Text(text="声音提醒", font_size=14),
                                                SizedBox(width=16),
                                                Switch(
                                                    value=self._sound_on,
                                                    on_change=self._on_sound_change,
                                                ),
                                            ],
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="🌐 语言与区域", font_size=16, bold=True),
                                        SizedBox(height=14),
                                        Row(
                                            children=[
                                                Text(text="界面语言", font_size=14),
                                                SizedBox(width=12),
                                                SizedBox(
                                                    width=200,
                                                    child=Select(
                                                        value=self._lang,
                                                        options=[
                                                            SelectOption("zh-CN", "简体中文"),
                                                            SelectOption("en-US", "English (US)"),
                                                            SelectOption("ja-JP", "日本語"),
                                                        ],
                                                        on_change=lambda val: self._on_lang_change(val),
                                                    ),
                                                ),
                                            ],
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="🎚 偏好设置", font_size=16, bold=True),
                                        SizedBox(height=14),
                                        Text(text="字体大小", font_size=13),
                                        SizedBox(height=6),
                                        Slider(
                                            value=14,
                                            min_val=10,
                                            max_val=24,
                                            step=1,
                                            on_change=self._on_font_size_change,
                                        ),
                                        SizedBox(height=10),
                                        Text(text="透明度", font_size=13),
                                        SizedBox(height=6),
                                        Slider(
                                            value=90,
                                            min_val=30,
                                            max_val=100,
                                            step=5,
                                            on_change=self._on_opacity_change,
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="📝 用户信息", font_size=16, bold=True),
                                        SizedBox(height=14),
                                        SizedBox(
                                            width=260,
                                            child=Input(
                                                placeholder="请输入用户名",
                                                on_change=self._on_name_input,
                                            ),
                                        ),
                                        SizedBox(height=10),
                                        SizedBox(
                                            width=260,
                                            child=Input(
                                                placeholder="请输入邮箱地址",
                                                on_change=lambda val: self._log("邮箱输入", val),
                                            ),
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Row(
                                children=[
                                    Button(
                                        text="← 返回首页",
                                        type="default",
                                        size="small",
                                        on_click=lambda: self._nav("/"),
                                    ),
                                    SizedBox(width=10),
                                    Button(
                                        text="💾 保存设置",
                                        type="primary",
                                        size="small",
                                        on_click=self._save_settings,
                                    ),
                                ],
                            ),
                        ],
                        spacing=0,
                    ),
                ),
            ],
            spacing=0,
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🧭 从设置导航到 {path}",
                type=ComponentType.INFO,
            )
        router = self.get_router()
        if router:
            router.push(path)

    def _on_notify_change(self, value):
        self._notify_on = value
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🔔 通知设置已{'开启' if value else '关闭'}",
                type=ComponentType.SUCCESS if value else ComponentType.WARNING,
            )

    def _on_sound_change(self, value):
        self._sound_on = value
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🔊 声音提醒已{'开启' if value else '关闭'}",
                type=ComponentType.SUCCESS if value else ComponentType.WARNING,
            )

    def _on_lang_change(self, value):
        self._lang = value
        lang_map = {"zh-CN": "简体中文", "en-US": "English (US)", "ja-JP": "日本語"}
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🌐 界面语言切换为: {lang_map.get(value, value)}",
                type=ComponentType.PRIMARY,
                bold=True,
            )

    def _on_font_size_change(self, value):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🔤 字体大小调整为: {value}px",
                type=ComponentType.INFO,
            )

    def _on_opacity_change(self, value):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 💧 透明度调整为: {value}%",
                type=ComponentType.INFO,
            )

    def _on_name_input(self, value):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 📝 用户名输入: {value}",
                type=ComponentType.INFO,
            )

    def _log(self, label, value):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 📝 {label}: {value}",
                type=ComponentType.INFO,
            )

    def _save_settings(self):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] ✅ 设置保存成功！通知:{'开' if self._notify_on else '关'} "
                f"声音:{'开' if self._sound_on else '关'} 语言:{self._lang}",
                type=ComponentType.SUCCESS,
                bold=True,
            )


class AboutPage(Column):
    def __init__(self, console=None, **kwargs):
        self.console = console

        super().__init__(
            children=[
                Padding(
                    padding=24,
                    child=Column(
                        children=[
                            Text(text="ℹ 关于", font_size=26, bold=True),
                            SizedBox(height=8),
                            Text(text="Tiny GUI 框架信息", type="info", font_size=14),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="Tiny GUI", font_size=22, bold=True, type="primary"),
                                        SizedBox(height=6),
                                        Text(text="版本 v0.2.0", font_size=14),
                                        SizedBox(height=6),
                                        Text(
                                            text="基于 ctypes 的 Windows 原生 GUI 框架，"
                                            "提供 Element Plus 风格 + Flutter 风格的现代化组件系统。",
                                            font_size=13,
                                            type="info",
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="📅 开发历程", font_size=16, bold=True),
                                        SizedBox(height=12),
                                        Timeline(
                                            items=[
                                                TimelineItem(
                                                    title="v0.1.0",
                                                    content="核心框架搭建，Window/布局系统",
                                                    timestamp="2025 Q1",
                                                    type="primary",
                                                ),
                                                TimelineItem(
                                                    title="v0.1.5",
                                                    content="展示组件：Button/Text/Table/Progress",
                                                    timestamp="2025 Q2",
                                                    type="success",
                                                ),
                                                TimelineItem(
                                                    title="v0.2.0",
                                                    content="路由系统、菜单导航、控制台组件",
                                                    timestamp="2025 Q3",
                                                    type="warning",
                                                ),
                                                TimelineItem(
                                                    title="v0.3.0",
                                                    content="表单组件完善、动画系统（规划中）",
                                                    timestamp="2025 Q4",
                                                    type="info",
                                                ),
                                            ],
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    children=[
                                        Text(text="✨ 技术特性", font_size=16, bold=True),
                                        SizedBox(height=12),
                                        Row(
                                            children=[
                                                Tag(text="纯 Python", type="primary"),
                                                SizedBox(width=8),
                                                Tag(text="零第三方依赖", type="success"),
                                                SizedBox(width=8),
                                                Tag(text="Windows 原生", type="warning"),
                                                SizedBox(width=8),
                                                Tag(text="响应式数据", type="danger"),
                                            ],
                                        ),
                                        SizedBox(height=8),
                                        Row(
                                            children=[
                                                Tag(text="Flutter 布局", type="info"),
                                                SizedBox(width=8),
                                                Tag(text="设计令牌", type="primary"),
                                                SizedBox(width=8),
                                                Tag(text="路由系统", type="success"),
                                                SizedBox(width=8),
                                                Tag(text="事件驱动", type="warning"),
                                            ],
                                        ),
                                    ],
                                    spacing=0,
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Row(
                                children=[
                                    Button(
                                        text="← 返回首页",
                                        type="default",
                                        size="small",
                                        on_click=lambda: self._nav("/"),
                                    ),
                                    SizedBox(width=10),
                                    Button(
                                        text="🌐 GitHub",
                                        type="primary",
                                        size="small",
                                        on_click=self._open_github,
                                    ),
                                ],
                            ),
                        ],
                        spacing=0,
                    ),
                ),
            ],
            spacing=0,
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🧭 从关于页面导航到 {path}",
                type=ComponentType.INFO,
            )
        router = self.get_router()
        if router:
            router.push(path)

    def _open_github(self):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] 🌐 打开 GitHub 仓库链接",
                type=ComponentType.PRIMARY,
                bold=True,
            )


def create_app():
    console = create_console()
    router = Router()

    router.add_route("/", lambda: HomePage(console=console), name="home")
    router.add_route("/dashboard", lambda: DashboardPage(console=console), name="dashboard")
    router.add_route("/users", lambda: UsersPage(console=console), name="users")
    router.add_route("/settings", lambda: SettingsPage(console=console), name="settings")
    router.add_route("/about", lambda: AboutPage(console=console), name="about")

    router_view = RouterView()

    def on_navigate(route_record):
        route_path = route_record.path
        console.write(
            text=f"[{_timestamp()}] 🧭 路由切换: {route_path}",
            type=ComponentType.PRIMARY,
            bold=True,
        )
        router_view.update_route(route_record)

    router.on_navigate(on_navigate)

    menu = Menu(
        children=[
            Menu(label="🏠  首页", key="/"),
            Menu(label="📊  仪表盘", key="/dashboard"),
            Menu(label="👥  用户管理", key="/users"),
            Menu(label="⚙  系统设置", key="/settings"),
            Menu(label="ℹ  关于", key="/about"),
        ],
        mode=MenuMode.VERTICAL,
        active_key="/",
        on_select=lambda key: router.push(key),
    )

    menu_container = Container(
        child=Padding(padding=8, child=menu),
        width=210,
        color=None,
    )

    right_area = Column(
        children=[
            Expanded(
                child=Container(
                    child=router_view,
                    color=None,
                ),
            ),
            Divider(),
            Container(
                child=console,
                height=160,
            ),
        ],
        spacing=0,
    )

    main_row = Row(
        children=[
            Container(
                child=Column(
                    children=[
                        Padding(
                            padding=12,
                            child=Text(
                                text="Tiny GUI",
                                font_size=18,
                                bold=True,
                                type="primary",
                            ),
                        ),
                        Divider(),
                        Expanded(child=menu_container),
                    ],
                    spacing=0,
                ),
                width=210,
                color=None,
            ),
            Container(
                child=Divider(direction="vertical"),
                width=1,
            ),
            Expanded(child=right_area),
        ],
        spacing=0,
    )

    window = Window(
        title="Tiny GUI 综合演示 — 菜单 + 路由 + 控制台", width=960, height=680, child=main_row, router=router
    )

    console.write(
        text="━" * 50,
        type=ComponentType.INFO,
    )
    console.write(
        text="🚀 Tiny GUI 综合演示已启动",
        type=ComponentType.PRIMARY,
        bold=True,
    )
    console.write(
        text="  左侧菜单导航 → 右侧页面切换 → 底部控制台输出日志",
        type=ComponentType.INFO,
    )
    console.write(
        text="━" * 50,
        type=ComponentType.INFO,
    )

    router.push("/")
    return window


def main():
    window = create_app()
    window.run()


if __name__ == "__main__":
    print("=" * 70)
    print("Tiny GUI 综合演示 — 菜单 + 路由 + 控制台")
    print("=" * 70)
    print()
    print("功能说明：")
    print("  1. 左侧垂直菜单 — 点击菜单项切换页面")
    print("  2. 路由系统 — 每个菜单项对应一个路由")
    print("  3. 底部控制台 — 实时输出导航和操作日志")
    print("  4. 首页 — 快速导航卡片 + 框架特性介绍")
    print("  5. 仪表盘 — 数据概览、进度条、标签")
    print("  6. 用户管理 — 表格 + 增删操作")
    print("  7. 系统设置 — Switch、Select、Slider、Input")
    print("  8. 关于 — 版本信息、时间线、技术标签")
    print()
    print("=" * 70)
    print()

    main()
