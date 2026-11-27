#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
综合演示：垂直菜单 + 路由 + 控制台 + 表单

布局结构：
┌──────────────────────────────────────────┐
│  左侧垂直菜单  │   右侧路由视图（页面区）  │
├────────────────┴─────────────────────────┤
│  底部控制台（输出导航和操作日志）          │
└──────────────────────────────────────────┘

每个菜单项对应一个路由，页面包含不同的组件内容。
所有导航和操作变化实时输出到底部控制台。
表单页面演示全部表单组件（Input / Select / Checkbox / Radio /
Switch / Slider / Rate / DatePicker（含 show_time）/ TimePicker / Transfer）。
"""

from tiny_gui.core import Router
from tiny_gui.theme import theme_manager
from tiny_gui.ui import (
    Button,
    Card,
    Checkbox,
    CheckboxGroup,
    Column,
    Console,
    Container,
    DatePicker,
    Divider,
    Expanded,
    Input,
    ListView,
    Menu,
    MenuItem,
    Padding,
    Progress,
    Radio,
    RadioGroup,
    Rate,
    RouterView,
    Row,
    Select,
    SelectOption,
    SizedBox,
    Slider,
    Switch,
    Table,
    TableColumn,
    Tag,
    Text,
    Timeline,
    TimelineItem,
    TimePicker,
    Transfer,
    TransferItem,
    Window,
)
from tiny_gui.ui.display.icons import (
    Appstore,
    BgColors,
    Dashboard,
    Form,
    Home,
    InfoCircle,
    Setting,
    Team,
    Thunderbolt,
)
from tiny_gui.ui.enums import CrossAxisAlignment, MenuMode, ScrollbarMode


def _timestamp():
    from datetime import datetime

    return datetime.now().strftime("%H:%M:%S")


def create_console():
    return Console(
        max_lines=500,
        selectable=True,
        scrollbar_mode=ScrollbarMode.THUMB_ONLY,
        # 代码/终端表面令牌：两个主题下均为深色（终端语义，不随主题变亮）
        bg_color=theme_manager.current_theme.bg_code,
        border_radius=4,
    )


def _page_title(icon, title: str) -> Row:
    """页面标题行：SVG 图标 + 标题文字（图标默认色随主题，行内垂直居中）。"""
    return Row(
        children=[
            icon,
            SizedBox(width=8),
            Text(text=title, font_size=20, strong=True),
        ],
    )


def _page_body(content: Column) -> Expanded:
    """页面主体：统一 24px 内边距 + 垂直滚动，避免长页面底部被裁掉。"""
    return Expanded(child=ListView(padding=24, child=content))


class HomePage(Column):
    def __init__(self, console=None, **kwargs):
        self.console = console
        super().__init__(
            children=[
                _page_body(
                    Column(
                        cross_axis_align=CrossAxisAlignment.START,
                        children=[
                            _page_title(Home(size=22), "首页"),
                            SizedBox(height=8),
                            Text(text="欢迎使用 Tiny GUI 框架综合演示", font_size=14),
                            SizedBox(height=24),
                            Row(
                                children=[
                                    Expanded(
                                        child=self._feature_card(
                                            Appstore(size=15), "组件数量", "50+", "布局、表单、展示、导航、反馈"
                                        )
                                    ),
                                    SizedBox(width=12),
                                    Expanded(
                                        child=self._feature_card(
                                            BgColors(size=15), "主题系统", "亮色/暗色", "设计令牌 + Ant Design 风格"
                                        )
                                    ),
                                    SizedBox(width=12),
                                    Expanded(
                                        child=self._feature_card(
                                            Thunderbolt(size=15), "响应式", "Signal", "类似 SolidJS 的细粒度响应式"
                                        )
                                    ),
                                ],
                            ),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="快速导航", font_size=16, strong=True),
                                        SizedBox(height=12),
                                        Row(
                                            children=[
                                                Button(
                                                    text="仪表盘",
                                                    type="primary",
                                                    on_click=lambda e: self._nav("/dashboard"),
                                                ),
                                                SizedBox(width=10),
                                                Button(text="用户管理", on_click=lambda e: self._nav("/users")),
                                                SizedBox(width=10),
                                                Button(text="系统设置", on_click=lambda e: self._nav("/settings")),
                                                SizedBox(width=10),
                                                Button(text="表单组件", on_click=lambda e: self._nav("/form")),
                                                SizedBox(width=10),
                                                Button(text="关于", on_click=lambda e: self._nav("/about")),
                                            ],
                                        ),
                                    ],
                                    padding=16,
                                ),
                            ),
                        ],
                    )
                ),
            ],
            spacing=0,
        )

    @staticmethod
    def _feature_card(icon, label: str, value: str, caption: str) -> Card:
        """框架特性卡片：图标 + 标签（次级）+ 指标值（主色）+ 说明（12px 辅助）。"""
        return Card(
            child=Column(
                cross_axis_align=CrossAxisAlignment.START,
                children=[
                    Row(children=[icon, SizedBox(width=6), Text(text=label, font_size=14)]),
                    SizedBox(height=8),
                    Text(text=value, font_size=24, strong=True, color="primary"),
                    SizedBox(height=4),
                    Text(text=caption, font_size=12),
                ],
                padding=16,
            ),
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [导航] 从首页前往 {path}",
                type="info",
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
                _page_body(
                    Column(
                        cross_axis_align=CrossAxisAlignment.START,
                        children=[
                            _page_title(Dashboard(size=22), "仪表盘"),
                            SizedBox(height=8),
                            Text(text="数据概览与统计信息", font_size=14),
                            SizedBox(height=20),
                            Row(
                                children=[
                                    Expanded(
                                        child=Card(
                                            child=Column(
                                                cross_axis_align=CrossAxisAlignment.START,
                                                children=[
                                                    Text(text="总用户数", font_size=14),
                                                    SizedBox(height=4),
                                                    Row(
                                                        children=[
                                                            Text(
                                                                text="12,846",
                                                                font_size=24,
                                                                strong=True,
                                                                color="primary",
                                                            ),
                                                            SizedBox(width=8),
                                                            Tag(text="+12%", color="success"),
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
                                                cross_axis_align=CrossAxisAlignment.START,
                                                children=[
                                                    Text(text="今日活跃", font_size=14),
                                                    SizedBox(height=4),
                                                    Row(
                                                        children=[
                                                            Text(
                                                                text="3,421", font_size=24, strong=True, color="primary"
                                                            ),
                                                            SizedBox(width=8),
                                                            Tag(text="+5%", color="success"),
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
                                                cross_axis_align=CrossAxisAlignment.START,
                                                children=[
                                                    Text(text="系统负载", font_size=14),
                                                    SizedBox(height=4),
                                                    Row(
                                                        children=[
                                                            Text(
                                                                text="42%", font_size=24, strong=True, color="primary"
                                                            ),
                                                            SizedBox(width=8),
                                                            Tag(text="正常", color="success"),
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
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="项目进度", font_size=16, strong=True),
                                        SizedBox(height=14),
                                        Row(
                                            children=[
                                                Text(text="核心模块", font_size=14),
                                                SizedBox(width=8),
                                                Expanded(
                                                    child=Progress(percent=92, stroke_width=16),
                                                ),
                                                SizedBox(width=8),
                                                Text(text="92%", font_size=14, strong=True),
                                            ],
                                        ),
                                        SizedBox(height=10),
                                        Row(
                                            children=[
                                                Text(text="路由系统", font_size=14),
                                                SizedBox(width=8),
                                                Expanded(
                                                    child=Progress(percent=85, stroke_width=16),
                                                ),
                                                SizedBox(width=8),
                                                Text(text="85%", font_size=14, strong=True),
                                            ],
                                        ),
                                        SizedBox(height=10),
                                        Row(
                                            children=[
                                                Text(text="UI 组件库", font_size=14),
                                                SizedBox(width=8),
                                                Expanded(
                                                    child=Progress(percent=self._progress_val, stroke_width=16),
                                                ),
                                                SizedBox(width=8),
                                                Text(text=f"{self._progress_val}%", font_size=14, strong=True),
                                            ],
                                        ),
                                    ],
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="系统标签", font_size=16, strong=True),
                                        SizedBox(height=12),
                                        Row(
                                            children=[
                                                Tag(text="响应式", color="primary"),
                                                SizedBox(width=8),
                                                Tag(text="Router", color="success"),
                                                SizedBox(width=8),
                                                Tag(text="Win32", color="warning"),
                                                SizedBox(width=8),
                                                Tag(text="无依赖", color="danger"),
                                                SizedBox(width=8),
                                                Tag(text="Flutter 风格", color="info"),
                                            ],
                                        ),
                                    ],
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Row(
                                children=[
                                    Button(
                                        text="← 返回首页",
                                        type="default",
                                        on_click=lambda e: self._nav("/"),
                                    ),
                                    SizedBox(width=10),
                                    Button(
                                        text="刷新数据",
                                        type="primary",
                                        on_click=lambda e: self._refresh(),
                                    ),
                                ],
                            ),
                        ],
                        spacing=0,
                    )
                ),
            ],
            spacing=0,
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [导航] 从仪表盘前往 {path}",
                type="info",
            )
        router = self.get_router()
        if router:
            router.push(path)

    def _refresh(self):
        self._progress_val = (self._progress_val + 3) % 101
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [仪表盘] 数据已刷新，UI 组件库进度: {self._progress_val}%",
                type="success",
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
            _page_body(
                Column(
                    cross_axis_align=CrossAxisAlignment.START,
                    children=[
                        _page_title(Team(size=22), "用户管理"),
                        SizedBox(height=8),
                        Text(text="用户列表与操作管理", font_size=14),
                        SizedBox(height=20),
                        Row(
                            children=[
                                Button(
                                    text="添加用户",
                                    type="primary",
                                    on_click=lambda event: self._add_user(),
                                ),
                                SizedBox(width=8),
                                Button(
                                    color="danger",
                                    variant="solid",
                                    text="删除最后一个",
                                    on_click=lambda event: self._remove_last(),
                                ),
                                SizedBox(width=8),
                                Button(
                                    text="重置列表",
                                    type="default",
                                    on_click=lambda event: self._reset_list(),
                                ),
                                SizedBox(width=8),
                                Button(
                                    text="← 返回首页",
                                    type="default",
                                    on_click=lambda event: self._nav("/"),
                                ),
                            ],
                        ),
                        SizedBox(height=16),
                        Table(
                            columns=[
                                TableColumn(data_index="id", title="ID", width=50),
                                TableColumn(data_index="name", title="姓名", width=100),
                                TableColumn(data_index="email", title="邮箱", width=180),
                                TableColumn(data_index="role", title="角色", width=80),
                                TableColumn(data_index="status", title="状态", width=70),
                                TableColumn(data_index="action", title="操作", width=160),
                            ],
                            data_source=[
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
                )
            ),
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [导航] 从用户管理前往 {path}",
                type="info",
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
                text=f"[{_timestamp()}] [用户] 添加 {new_user['name']} (ID: {new_user['id']})",
                type="success",
                bold=True,
            )

    def _remove_last(self):
        if not self._users:
            if self.console:
                self.console.write(
                    text=f"[{_timestamp()}] [警告] 用户列表为空，无法删除",
                    type="warning",
                )
            return
        removed = self._users.pop()
        self._build_content()
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [用户] 删除 {removed['name']} (ID: {removed['id']})",
                type="danger",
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
                text=f"[{_timestamp()}] [用户] 列表已重置为默认数据",
                type="warning",
                bold=True,
            )


class SettingsPage(Column):
    def __init__(self, console=None, **kwargs):
        self.console = console
        self._notify_on = True
        self._sound_on = False
        self._lang = "zh-CN"
        self._dark_mode = theme_manager.current_theme.is_dark

        super().__init__(
            children=[
                _page_body(
                    Column(
                        cross_axis_align=CrossAxisAlignment.START,
                        children=[
                            _page_title(Setting(size=22), "系统设置"),
                            SizedBox(height=8),
                            Text(text="修改系统偏好和配置", font_size=14),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="外观", font_size=16, strong=True),
                                        SizedBox(height=14),
                                        Row(
                                            children=[
                                                Text(text="暗色主题", font_size=14),
                                                SizedBox(width=16),
                                                Switch(
                                                    checked=self._dark_mode,
                                                    on_change=self._on_theme_change,
                                                ),
                                            ],
                                        ),
                                    ],
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Card(
                                child=Column(
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="通知设置", font_size=16, strong=True),
                                        SizedBox(height=14),
                                        Row(
                                            children=[
                                                Text(text="启用通知", font_size=14),
                                                SizedBox(width=16),
                                                Switch(
                                                    checked=self._notify_on,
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
                                                    checked=self._sound_on,
                                                    on_change=self._on_sound_change,
                                                ),
                                            ],
                                        ),
                                    ],
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Card(
                                child=Column(
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="语言与区域", font_size=16, strong=True),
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
                                                            SelectOption("简体中文", "zh-CN"),
                                                            SelectOption("English (US)", "en-US"),
                                                            SelectOption("日本語", "ja-JP"),
                                                        ],
                                                        on_change=self._on_lang_change,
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
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="偏好设置", font_size=16, strong=True),
                                        SizedBox(height=14),
                                        Text(text="字体大小", font_size=14),
                                        SizedBox(height=6),
                                        Slider(
                                            value=14,
                                            min=10,
                                            max=24,
                                            step=1,
                                            on_change=self._on_font_size_change,
                                        ),
                                        SizedBox(height=10),
                                        Text(text="透明度", font_size=14),
                                        SizedBox(height=6),
                                        Slider(
                                            value=90,
                                            min=30,
                                            max=100,
                                            step=5,
                                            on_change=self._on_opacity_change,
                                        ),
                                    ],
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Card(
                                child=Column(
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="用户信息", font_size=16, strong=True),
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
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Row(
                                children=[
                                    Button(
                                        text="← 返回首页",
                                        type="default",
                                        on_click=lambda e: self._nav("/"),
                                    ),
                                    SizedBox(width=10),
                                    Button(
                                        text="保存设置",
                                        type="primary",
                                        on_click=lambda e: self._save_settings(),
                                    ),
                                ],
                            ),
                        ],
                        spacing=0,
                    )
                ),
            ],
            spacing=0,
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [导航] 从设置前往 {path}",
                type="info",
            )
        router = self.get_router()
        if router:
            router.push(path)

    def _on_theme_change(self, value):
        """主题切换演示：按注册名切换（Window 已注册监听，自动整窗重布局 + 重绘）。"""
        theme_manager.set_theme("dark" if value else "light")
        self._dark_mode = bool(value)
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [主题] 已切换为{'暗色' if value else '亮色'}主题",
                type="primary",
                bold=True,
            )

    def _on_notify_change(self, value):
        self._notify_on = value
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [设置] 通知已{'开启' if value else '关闭'}",
                type="success" if value else "warning",
            )

    def _on_sound_change(self, value):
        self._sound_on = value
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [设置] 声音提醒已{'开启' if value else '关闭'}",
                type="success" if value else "warning",
            )

    def _on_lang_change(self, value, option=None):
        self._lang = value
        lang_map = {"zh-CN": "简体中文", "en-US": "English (US)", "ja-JP": "日本語"}
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [设置] 界面语言切换为: {lang_map.get(value, value)}",
                type="primary",
                bold=True,
            )

    def _on_font_size_change(self, value):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [设置] 字体大小调整为: {value}px",
                type="info",
            )

    def _on_opacity_change(self, value):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [设置] 透明度调整为: {value}%",
                type="info",
            )

    def _on_name_input(self, value):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [输入] 用户名: {value}",
                type="info",
            )

    def _log(self, label, value):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [输入] {label}: {value}",
                type="info",
            )

    def _save_settings(self):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [设置] 保存成功！通知:{'开' if self._notify_on else '关'} "
                f"声音:{'开' if self._sound_on else '关'} 语言:{self._lang}",
                type="success",
                bold=True,
            )


class FormPage(Column):
    """表单功能综合页面：演示全部表单组件。"""

    def __init__(self, console=None, **kwargs):
        self.console = console
        self._form_data = {
            "username": "",
            "city": None,
            "hobbies": [],
            "gender": "male",
            "notify": True,
            "volume": 60,
            "score": 3,
            "birthday": "",
            "permissions": ["read"],
        }

        self._username_input = Input(
            placeholder="请输入用户名...",
            allow_clear=True,
            on_change=self._on_username,
        )
        self._city_select = Select(
            options=[
                {"label": "北京", "value": "北京"},
                {"label": "上海", "value": "上海"},
                {"label": "广州", "value": "广州"},
                {"label": "深圳", "value": "深圳"},
                {"label": "杭州", "value": "杭州"},
            ],
            placeholder="请选择城市",
            on_change=self._on_city,
        )
        self._hobby_group = CheckboxGroup(
            value=[],
            show_select_all=True,
            on_change=self._on_hobbies,
            children=[
                Checkbox(text="阅读", value="阅读"),
                Checkbox(text="音乐", value="音乐"),
                Checkbox(text="运动", value="运动"),
                Checkbox(text="旅行", value="旅行"),
            ],
        )
        self._gender_group = RadioGroup(
            value="male",
            children=[
                Radio(text="男", value="male"),
                SizedBox(height=8),
                Radio(text="女", value="female"),
            ],
            on_change=self._on_gender,
        )
        self._notify_switch = Switch(
            checked=True,
            text="启用通知",
            on_change=self._on_notify,
        )
        self._volume_slider = Slider(
            value=60,
            min=0,
            max=100,
            step=5,
            show_value=True,
            on_change=self._on_volume,
        )
        self._score_rate = Rate(value=3, on_change=self._on_score)
        self._birthday_picker = DatePicker(
            placeholder="选择出生日期",
            on_change=self._on_birthday,
        )
        self._permission_transfer = Transfer(
            data_source=[
                TransferItem("read", "查看权限"),
                TransferItem("write", "编辑权限"),
                TransferItem("delete", "删除权限"),
                TransferItem("admin", "管理权限", disabled=True),
                TransferItem("export", "导出权限"),
            ],
            target_keys=["read"],
            titles=("可选权限", "已选权限"),
            on_change=self._on_permissions,
        )

        super().__init__(
            children=[
                Expanded(
                    child=ListView(
                        padding=24,
                        child=Column(
                            cross_axis_align=CrossAxisAlignment.START,
                            children=[
                                _page_title(Form(size=22), "表单组件"),
                                SizedBox(height=8),
                                Text(
                                    text="涵盖输入框、下拉选择、复选框、单选框、开关、滑块、评分、日期选择、穿梭框等全部表单功能",
                                    font_size=14,
                                ),
                                SizedBox(height=20),
                                Card(
                                    child=Column(
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(text="文本输入 Input", font_size=16, strong=True),
                                            SizedBox(height=14),
                                            Row(
                                                children=[
                                                    SizedBox(
                                                        width=80,
                                                        child=Text(text="用户名", font_size=14),
                                                    ),
                                                    SizedBox(width=280, child=self._username_input),
                                                ],
                                            ),
                                            SizedBox(height=10),
                                            Row(
                                                children=[
                                                    SizedBox(
                                                        width=80,
                                                        child=Text(text="密码", font_size=14),
                                                    ),
                                                    SizedBox(
                                                        width=280,
                                                        child=Input(
                                                            placeholder="请输入密码...",
                                                            type="password",
                                                            visibility_toggle=True,
                                                            on_change=lambda t: self._log("密码输入", "*" * len(t)),
                                                        ),
                                                    ),
                                                ],
                                            ),
                                            SizedBox(height=10),
                                            Row(
                                                children=[
                                                    SizedBox(
                                                        width=80,
                                                        child=Text(text="备注", font_size=14),
                                                    ),
                                                    SizedBox(
                                                        width=280,
                                                        child=Input(
                                                            placeholder="请输入多行备注...",
                                                            type="textarea",
                                                            auto_size={"min_rows": 2, "max_rows": 4},
                                                            on_change=lambda t: self._log(
                                                                "备注输入", f"{len(t)} 个字符"
                                                            ),
                                                        ),
                                                    ),
                                                ],
                                            ),
                                            SizedBox(height=10),
                                            Row(
                                                children=[
                                                    SizedBox(
                                                        width=80,
                                                        child=Text(text="回车提交", font_size=14),
                                                    ),
                                                    SizedBox(
                                                        width=280,
                                                        child=Input(
                                                            placeholder="输入后按 Enter 提交...",
                                                            on_press_enter=lambda e: self._log(
                                                                "回车提交", e.current_target.value
                                                            ),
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
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(text="下拉选择 Select", font_size=16, strong=True),
                                            SizedBox(height=14),
                                            Row(
                                                children=[
                                                    SizedBox(
                                                        width=80,
                                                        child=Text(text="城市", font_size=14),
                                                    ),
                                                    SizedBox(width=280, child=self._city_select),
                                                ],
                                            ),
                                            SizedBox(height=10),
                                            Row(
                                                children=[
                                                    SizedBox(
                                                        width=80,
                                                        child=Text(text="可搜索", font_size=14),
                                                    ),
                                                    SizedBox(
                                                        width=280,
                                                        child=Select(
                                                            options=[
                                                                {"label": "北京", "value": "北京"},
                                                                {"label": "上海", "value": "上海"},
                                                                {"label": "广州", "value": "广州"},
                                                                {"label": "深圳", "value": "深圳"},
                                                                {"label": "杭州", "value": "杭州"},
                                                                {"label": "南京", "value": "南京"},
                                                                {"label": "成都", "value": "成都"},
                                                                {"label": "武汉", "value": "武汉"},
                                                            ],
                                                            placeholder="输入关键字过滤城市...",
                                                            show_search=True,
                                                            on_change=lambda v, option: self._log("搜索选择", v),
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
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(text="复选框 Checkbox / CheckboxGroup", font_size=16, strong=True),
                                            SizedBox(height=14),
                                            Text(text="兴趣爱好（可多选，组自动管理全选/半选联动）", font_size=14),
                                            SizedBox(height=8),
                                            self._hobby_group,
                                            SizedBox(height=12),
                                            Row(
                                                children=[
                                                    Checkbox(text="禁用选项", checked=True, disabled=True),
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
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(text="单选框 Radio", font_size=16, strong=True),
                                            SizedBox(height=14),
                                            Text(text="性别", font_size=14),
                                            SizedBox(height=8),
                                            self._gender_group,
                                            SizedBox(height=12),
                                            Text(text="支付方式", font_size=14),
                                            SizedBox(height=8),
                                            RadioGroup(
                                                value="wxpay",
                                                children=[
                                                    Radio(text="微信支付", value="wxpay"),
                                                    SizedBox(height=8),
                                                    Radio(text="支付宝", value="alipay"),
                                                    SizedBox(height=8),
                                                    Radio(text="银行卡", value="card", disabled=True),
                                                ],
                                                on_change=lambda v: self._log("支付方式", v),
                                            ),
                                        ],
                                        spacing=0,
                                        padding=16,
                                    ),
                                ),
                                SizedBox(height=16),
                                Card(
                                    child=Column(
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(text="开关 Switch", font_size=16, strong=True),
                                            SizedBox(height=14),
                                            Row(
                                                children=[
                                                    self._notify_switch,
                                                    SizedBox(width=24),
                                                    Switch(
                                                        checked=False,
                                                        text="声音提醒",
                                                        checked_children="开",
                                                        un_checked_children="关",
                                                        on_change=lambda v: self._log(
                                                            "声音提醒", "开启" if v else "关闭"
                                                        ),
                                                    ),
                                                    SizedBox(width=24),
                                                    Switch(checked=True, text="禁用开关", disabled=True),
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
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(text="滑块 Slider", font_size=16, strong=True),
                                            SizedBox(height=14),
                                            Text(text="音量（0-100，步长 5）", font_size=14),
                                            SizedBox(height=6),
                                            self._volume_slider,
                                            SizedBox(height=12),
                                            Text(text="评分系数（0-5，步长 0.5）", font_size=14),
                                            SizedBox(height=6),
                                            Slider(
                                                value=3,
                                                min=0,
                                                max=5,
                                                step=0.5,
                                                show_value=True,
                                                on_change=lambda v: self._log("评分系数", v),
                                            ),
                                        ],
                                        spacing=0,
                                        padding=16,
                                    ),
                                ),
                                SizedBox(height=16),
                                Card(
                                    child=Column(
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(text="评分 Rate", font_size=16, strong=True),
                                            SizedBox(height=14),
                                            Row(
                                                children=[
                                                    Text(text="服务评分", font_size=14),
                                                    SizedBox(width=12),
                                                    self._score_rate,
                                                ],
                                            ),
                                            SizedBox(height=10),
                                            Row(
                                                children=[
                                                    Text(text="半星评分", font_size=14),
                                                    SizedBox(width=12),
                                                    Rate(
                                                        value=2.5,
                                                        allow_half=True,
                                                        on_change=lambda v: self._log("半星评分", f"{v} 星"),
                                                    ),
                                                ],
                                            ),
                                            SizedBox(height=10),
                                            Row(
                                                children=[
                                                    Text(text="只读评分", font_size=14),
                                                    SizedBox(width=12),
                                                    Rate(value=4, read_only=True),
                                                    SizedBox(width=24),
                                                    Text(text="满分 10 星", font_size=14),
                                                    SizedBox(width=12),
                                                    Rate(value=7, count=10, on_change=lambda v: self._log("十分制", v)),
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
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(text="日期选择 DatePicker", font_size=16, strong=True),
                                            SizedBox(height=14),
                                            Row(
                                                children=[
                                                    SizedBox(
                                                        width=80,
                                                        child=Text(text="出生日期", font_size=14),
                                                    ),
                                                    SizedBox(width=200, child=self._birthday_picker),
                                                    SizedBox(width=24),
                                                    DatePicker(placeholder="禁用日期选择", disabled=True),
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
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(
                                                text="时间选择 TimePicker / DatePicker(show_time)",
                                                font_size=16,
                                                strong=True,
                                            ),
                                            SizedBox(height=14),
                                            Row(
                                                children=[
                                                    SizedBox(
                                                        width=80,
                                                        child=Text(text="上班时间", font_size=14),
                                                    ),
                                                    TimePicker(
                                                        value="09:00:00",
                                                        on_change=lambda v: self._log("上班时间", v),
                                                    ),
                                                    SizedBox(width=24),
                                                    SizedBox(
                                                        width=80,
                                                        child=Text(text="会议时间", font_size=14),
                                                    ),
                                                    DatePicker(
                                                        show_time=True,
                                                        value="2024-06-15 14:30:00",
                                                        on_change=lambda v: self._log("会议时间", v),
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
                                        cross_axis_align=CrossAxisAlignment.START,
                                        children=[
                                            Text(text="穿梭框 Transfer", font_size=16, strong=True),
                                            SizedBox(height=14),
                                            self._permission_transfer,
                                        ],
                                        spacing=0,
                                        padding=16,
                                    ),
                                ),
                                SizedBox(height=16),
                                Row(
                                    children=[
                                        Button(text="保存表单", type="primary", on_click=lambda e: self._save_form()),
                                        SizedBox(width=10),
                                        Button(text="重置表单", type="default", on_click=lambda e: self._reset_form()),
                                        SizedBox(width=10),
                                        Button(text="← 返回首页", type="default", on_click=lambda e: self._nav("/")),
                                    ],
                                ),
                            ],
                            spacing=0,
                        ),
                    ),
                ),
            ],
            spacing=0,
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [导航] 从表单页面前往 {path}",
                type="info",
            )
        router = self.get_router()
        if router:
            router.push(path)

    def _log(self, label, value):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [表单] {label}: {value}",
                type="info",
            )

    def _on_username(self, text):
        self._form_data["username"] = text
        self._log("用户名", text or "(空)")

    def _on_city(self, value, option=None):
        self._form_data["city"] = value
        self._log("城市", value)

    def _on_gender(self, value):
        self._form_data["gender"] = value
        self._log("性别", value)

    def _on_notify(self, value):
        self._form_data["notify"] = value
        self._log("启用通知", "开启" if value else "关闭")

    def _on_volume(self, value):
        self._form_data["volume"] = value
        self._log("音量", value)

    def _on_score(self, value):
        self._form_data["score"] = value
        self._log("服务评分", f"{value} 星")

    def _on_birthday(self, value):
        self._form_data["birthday"] = value
        self._log("出生日期", value)

    def _on_permissions(self, keys, direction, moved):
        self._form_data["permissions"] = keys
        self._log("权限变更", "、".join(keys) or "(无)")

    def _on_hobbies(self, values):
        self._form_data["hobbies"] = list(values)
        self._log("爱好选择", "、".join(values) or "(无)")

    def _save_form(self):
        if self.console:
            data = self._form_data
            self.console.write(
                text=f"[{_timestamp()}] [表单] 保存成功",
                type="success",
                bold=True,
            )
            self.console.write(
                text=f"    用户名:{data['username'] or '(空)'} 城市:{data['city'] or '(未选)'} "
                f"爱好:{'、'.join(data['hobbies']) or '(无)'} 性别:{data['gender']}",
                type="info",
            )
            self.console.write(
                text=f"    通知:{'开' if data['notify'] else '关'} 音量:{data['volume']} "
                f"评分:{data['score']} 生日:{data['birthday'] or '(未选)'} "
                f"权限:{'、'.join(data['permissions']) or '(无)'}",
                type="info",
            )

    def _reset_form(self):
        self._form_data = {
            "username": "",
            "city": None,
            "hobbies": [],
            "gender": "male",
            "notify": True,
            "volume": 60,
            "score": 3,
            "birthday": "",
            "permissions": ["read"],
        }
        self._username_input.value = ""
        self._city_select.value = None
        self._hobby_group.value = []
        self._gender_group.value = "male"
        self._notify_switch.checked = True
        self._volume_slider.value = 60
        self._score_rate.value = 3
        self._birthday_picker.value = ""
        self._permission_transfer.value = ["read"]
        self.request_layout()
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [表单] 已重置为默认值",
                type="warning",
                bold=True,
            )


class AboutPage(Column):
    def __init__(self, console=None, **kwargs):
        self.console = console

        super().__init__(
            children=[
                _page_body(
                    Column(
                        cross_axis_align=CrossAxisAlignment.START,
                        children=[
                            _page_title(InfoCircle(size=22), "关于"),
                            SizedBox(height=8),
                            Text(text="Tiny GUI 框架信息", font_size=14),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="Tiny GUI", font_size=20, strong=True, color="primary"),
                                        SizedBox(height=6),
                                        Text(text="版本 v0.13.0", font_size=14),
                                        SizedBox(height=6),
                                        Text(
                                            text="基于 Python + Windows 原生后端的 GUI 框架，"
                                            "提供 Ant Design v6 主题与 Flutter 约束布局内核。",
                                            font_size=14,
                                            color="info",
                                        ),
                                    ],
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="开发历程", font_size=16, strong=True),
                                        SizedBox(height=12),
                                        Timeline(
                                            items=[
                                                TimelineItem(
                                                    title="v0.1.0",
                                                    content="核心框架搭建，Window/布局系统",
                                                    timestamp="2025 Q1",
                                                    color="primary",
                                                ),
                                                TimelineItem(
                                                    title="v0.1.5",
                                                    content="展示组件：Button/Text/Table/Progress",
                                                    timestamp="2025 Q2",
                                                    color="success",
                                                ),
                                                TimelineItem(
                                                    title="v0.2.0",
                                                    content="路由系统、菜单导航、控制台组件",
                                                    timestamp="2025 Q3",
                                                    color="warning",
                                                ),
                                                TimelineItem(
                                                    title="v0.3.0",
                                                    content="表单组件完善、动画系统",
                                                    timestamp="2025 Q4",
                                                    color="info",
                                                ),
                                                TimelineItem(
                                                    title="v0.13.0",
                                                    content="Ant Design 6 公共 API 收口、App 多窗口运行时",
                                                    timestamp="2026 Q4",
                                                    color="success",
                                                ),
                                            ],
                                        ),
                                    ],
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=20),
                            Card(
                                child=Column(
                                    cross_axis_align=CrossAxisAlignment.START,
                                    children=[
                                        Text(text="技术特性", font_size=16, strong=True),
                                        SizedBox(height=12),
                                        Row(
                                            children=[
                                                Tag(text="纯 Python", color="primary"),
                                                SizedBox(width=8),
                                                Tag(text="零第三方依赖", color="success"),
                                                SizedBox(width=8),
                                                Tag(text="Windows 原生", color="warning"),
                                                SizedBox(width=8),
                                                Tag(text="响应式数据", color="danger"),
                                            ],
                                        ),
                                        SizedBox(height=8),
                                        Row(
                                            children=[
                                                Tag(text="Flutter 布局", color="info"),
                                                SizedBox(width=8),
                                                Tag(text="设计令牌", color="primary"),
                                                SizedBox(width=8),
                                                Tag(text="路由系统", color="success"),
                                                SizedBox(width=8),
                                                Tag(text="事件驱动", color="warning"),
                                            ],
                                        ),
                                    ],
                                    padding=16,
                                ),
                            ),
                            SizedBox(height=16),
                            Row(
                                children=[
                                    Button(
                                        text="← 返回首页",
                                        type="default",
                                        on_click=lambda e: self._nav("/"),
                                    ),
                                    SizedBox(width=10),
                                    Button(
                                        text="GitHub",
                                        type="primary",
                                        on_click=lambda e: self._open_github(),
                                    ),
                                ],
                            ),
                        ],
                        spacing=0,
                    )
                ),
            ],
            spacing=0,
        )

    def _nav(self, path):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [导航] 从关于页面前往 {path}",
                type="info",
            )
        router = self.get_router()
        if router:
            router.push(path)

    def _open_github(self):
        if self.console:
            self.console.write(
                text=f"[{_timestamp()}] [关于] 打开 GitHub 仓库链接",
                type="primary",
                bold=True,
            )


def create_app():
    console = create_console()
    router = Router()

    router.add_route("/", lambda: HomePage(console=console), name="home")
    router.add_route("/dashboard", lambda: DashboardPage(console=console), name="dashboard")
    router.add_route("/users", lambda: UsersPage(console=console), name="users")
    router.add_route("/settings", lambda: SettingsPage(console=console), name="settings")
    router.add_route("/form", lambda: FormPage(console=console), name="form")
    router.add_route("/about", lambda: AboutPage(console=console), name="about")

    router_view = RouterView()

    def on_navigate(route_record):
        route_path = route_record.path
        console.write(
            text=f"[{_timestamp()}] [路由] 切换: {route_path}",
            type="primary",
            bold=True,
        )
        router_view.update_route(route_record)

    router.on_navigate(on_navigate)

    menu = Menu(
        items=[
            MenuItem("/", "首页", icon=Home(size=16)),
            MenuItem("/dashboard", "仪表盘", icon=Dashboard(size=16)),
            MenuItem("/users", "用户管理", icon=Team(size=16)),
            MenuItem("/settings", "系统设置", icon=Setting(size=16)),
            MenuItem("/form", "表单组件", icon=Form(size=16)),
            MenuItem("/about", "关于", icon=InfoCircle(size=16)),
        ],
        mode=MenuMode.INLINE,
        selected_keys=["/"],
        on_select=lambda info: router.push(info["key"]),
    )
    router.bind_active_key(menu, attr="selected_keys")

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
                            child=Text(text="Tiny GUI", font_size=18, strong=True, color="primary"),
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
                child=Divider(orientation="vertical"),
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
        text="Tiny GUI 综合演示已启动",
        type="primary",
        bold=True,
    )
    console.write(
        text="  左侧菜单导航 → 右侧页面切换 → 底部控制台输出日志",
        type="info",
    )
    console.write(
        text="  表单页面演示 Input / Select / Checkbox / Radio / Switch / Slider / Rate / DatePicker（show_time）/ TimePicker / Transfer",
        type="info",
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
    print("  8. 表单组件 — 全部表单组件综合演示（Input/Select/Checkbox/Radio/")
    print("     Switch/Slider/Rate/DatePicker(show_time)/TimePicker/Transfer + 保存/重置）")
    print("  9. 关于 — 版本信息、时间线、技术标签")
    print()
    print("=" * 70)
    print()

    main()
