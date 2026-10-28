#!/usr/bin/env python
"""
声明式路由完整示例

演示内容：
1. 声明式路由配置（routes 参数）
2. 初始路由自动导航（initial 参数）
3. RouterView 自动绑定（无需手动 on_navigate）
4. bind_active_key 路由激活状态同步
5. 嵌套路由
6. 命名路由
7. 路由守卫
8. 404 回退页面（fallback）
"""

from tiny_gui.core import Router, RouteRecord
from tiny_gui.theme import theme_manager
from tiny_gui.ui import (
    Button,
    Column,
    Container,
    Divider,
    Expanded,
    Menu,
    RouterView,
    Row,
    SizedBox,
    Text,
    Window,
)
from tiny_gui.ui.enums import MenuMode

# ==================== 页面组件 ====================


class HomePage(Column):
    """首页"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="首页", font_size=24, bold=True),
                SizedBox(height=20),
                Text(text="欢迎使用声明式路由系统！", font_size=16),
                SizedBox(height=30),
                Text(text="导航按钮：", font_size=16, bold=True),
                SizedBox(height=10),
                Row(
                    children=[
                        Button(
                            text="关于我们",
                            type="primary",
                            height=36,
                            on_click=lambda: self.get_router().push("/about"),
                        ),
                        SizedBox(width=10),
                        Button(
                            text="用户列表",
                            type="primary",
                            height=36,
                            on_click=lambda: self.get_router().push("/users"),
                        ),
                        SizedBox(width=10),
                        Button(
                            text="搜索",
                            type="primary",
                            height=36,
                            on_click=lambda: self.get_router().push("/search?q=gui&page=1"),
                        ),
                        SizedBox(width=10),
                        Button(
                            text="受保护页面",
                            type="warning",
                            height=36,
                            on_click=lambda: self.get_router().push("/protected"),
                        ),
                    ]
                ),
                SizedBox(height=30),
                Text(text="更多导航：", font_size=16, bold=True),
                SizedBox(height=10),
                Row(
                    children=[
                        Button(
                            text="嵌套路由",
                            type="primary",
                            height=36,
                            on_click=lambda: self.get_router().push("/nested/1"),
                        ),
                        SizedBox(width=10),
                        Button(
                            text="命名路由",
                            type="success",
                            height=36,
                            on_click=lambda: self.get_router().push_by_name("user_profile", params={"id": "42"}),
                        ),
                    ]
                ),
            ],
            spacing=10,
            padding=30,
        )


class AboutPage(Column):
    """关于页面"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="关于页面", font_size=24, bold=True),
                SizedBox(height=20),
                Text(text="Tiny GUI - 声明式路由示例", font_size=18),
                SizedBox(height=10),
                Text(text="此示例展示了声明式路由的完整功能："),
                SizedBox(height=10),
                Column(
                    children=[
                        Text(text="  - routes 参数声明路由表"),
                        Text(text="  - initial 自动导航到首页"),
                        Text(text="  - RouterView 自动绑定 Router"),
                        Text(text="  - bind_active_key 激活状态同步"),
                        Text(text="  - fallback 404 回退"),
                    ],
                    spacing=6,
                ),
                SizedBox(height=20),
                Button(
                    text="返回首页",
                    height=36,
                    on_click=lambda: self.get_router().push("/"),
                ),
            ],
            spacing=10,
            padding=30,
        )


class UsersPage(Column):
    """用户列表页"""

    def __init__(self, **kwargs):
        users = [
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
            {"id": 3, "name": "Charlie"},
        ]

        user_buttons = []
        for u in users:
            user_buttons.append(
                Button(
                    text=f"{u['name']} (ID: {u['id']})",
                    type="primary",
                    height=36,
                    on_click=lambda uid=u["id"]: self.get_router().push(f"/user/{uid}"),
                )
            )
            user_buttons.append(SizedBox(height=8))

        super().__init__(
            children=[
                Text(text="用户列表", font_size=24, bold=True),
                SizedBox(height=20),
                Text(text="点击查看用户详情：", font_size=16),
                SizedBox(height=10),
                Column(children=user_buttons, spacing=0),
                SizedBox(height=20),
                Button(
                    text="返回首页",
                    height=36,
                    on_click=lambda: self.get_router().push("/"),
                ),
            ],
            spacing=10,
            padding=30,
        )


class UserProfilePage(Column):
    """用户详情页 - 参数化路由"""

    def __init__(self, id=None, **kwargs):
        user_data = {
            "1": {"name": "Alice", "role": "Admin"},
            "2": {"name": "Bob", "role": "User"},
            "3": {"name": "Charlie", "role": "Editor"},
        }
        user = user_data.get(str(id), {"name": f"User {id}", "role": "Unknown"})

        super().__init__(
            children=[
                Text(text=f"用户详情 - {user['name']}", font_size=24, bold=True),
                SizedBox(height=16),
                Text(text=f"ID: {id}", font_size=16),
                Text(text=f"角色: {user['role']}", font_size=16),
                SizedBox(height=20),
                Row(
                    children=[
                        Button(
                            text="返回列表",
                            height=36,
                            on_click=lambda: self.get_router().push("/users"),
                        ),
                        SizedBox(width=10),
                        Button(
                            text="返回首页",
                            type="primary",
                            height=36,
                            on_click=lambda: self.get_router().push("/"),
                        ),
                    ]
                ),
            ],
            spacing=8,
            padding=30,
        )


# ==================== 嵌套路由页面 ====================


class NestedUserPage(Column):
    """嵌套路由父页面 - 内含子 RouterView"""

    _child_view: RouterView

    def __init__(self, id=None, **kwargs):
        self._child_view = RouterView()

        super().__init__(
            children=[
                Text(text=f"嵌套路由 - 用户 {id}", font_size=24, bold=True),
                SizedBox(height=6),
                Text(text="下方为嵌套 RouterView（depth=1）", font_size=12),
                SizedBox(height=12),
                Row(
                    children=[
                        Button(
                            text="资料",
                            type="primary",
                            height=32,
                            on_click=lambda: self.get_router().push(f"/nested/{id}/profile"),
                        ),
                        SizedBox(width=8),
                        Button(
                            text="设置",
                            height=32,
                            on_click=lambda: self.get_router().push(f"/nested/{id}/settings"),
                        ),
                        SizedBox(width=8),
                        Button(
                            text="文章",
                            type="success",
                            height=32,
                            on_click=lambda: self.get_router().push(f"/nested/{id}/posts"),
                        ),
                    ]
                ),
                SizedBox(height=12),
                Divider(),
                SizedBox(height=8),
                Container(
                    padding=10,
                    child=self._child_view,
                ),
                SizedBox(height=8),
                Button(
                    text="返回首页",
                    height=32,
                    on_click=lambda: self.get_router().push("/"),
                ),
            ],
            spacing=0,
            padding=20,
        )


class NestedProfilePage(Column):
    """嵌套子页面 - 资料"""

    def __init__(self, id=None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"用户 {id} 的资料", font_size=18, bold=True),
                SizedBox(height=8),
                Text(text=f"  姓名: User{id}"),
                Text(text=f"  邮箱: user{id}@example.com"),
                SizedBox(height=6),
                Text(text="(嵌套 RouterView 渲染, depth=1)", font_size=10),
            ],
            spacing=4,
            padding=10,
        )


class NestedSettingsPage(Column):
    """嵌套子页面 - 设置"""

    def __init__(self, id=None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"用户 {id} 的设置", font_size=18, bold=True),
                SizedBox(height=8),
                Text(text="  主题: 暗色"),
                Text(text="  通知: 开启"),
                SizedBox(height=6),
                Text(text="(嵌套 RouterView 渲染, depth=1)", font_size=10),
            ],
            spacing=4,
            padding=10,
        )


class NestedPostsPage(Column):
    """嵌套子页面 - 文章"""

    def __init__(self, id=None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"用户 {id} 的文章", font_size=18, bold=True),
                SizedBox(height=8),
                Text(text="  - Python GUI 开发指南"),
                Text(text="  - 响应式布局入门"),
                SizedBox(height=6),
                Text(text="(嵌套 RouterView 渲染, depth=1)", font_size=10),
            ],
            spacing=4,
            padding=10,
        )


# ==================== 其他页面 ====================


class SearchPage(Column):
    """搜索页 - 查询参数"""

    def __init__(self, q="", page="1", **kwargs):
        super().__init__(
            children=[
                Text(text="搜索结果", font_size=24, bold=True),
                SizedBox(height=16),
                Text(text=f"关键词: {q}", font_size=18, bold=True),
                Text(text=f"页码: {page}", font_size=16),
                SizedBox(height=20),
                Row(
                    children=[
                        Button(
                            text="上一页",
                            height=36,
                            on_click=lambda: self._change_page(int(page) - 1) if int(page) > 1 else None,
                        ),
                        SizedBox(width=10),
                        Button(
                            text="下一页",
                            type="primary",
                            height=36,
                            on_click=lambda: self._change_page(int(page) + 1),
                        ),
                    ]
                ),
                SizedBox(height=20),
                Button(
                    text="返回首页",
                    height=36,
                    on_click=lambda: self.get_router().push("/"),
                ),
            ],
            spacing=8,
            padding=30,
        )

    def _change_page(self, new_page):
        router = self.get_router()
        if router and new_page >= 1:
            current = router.get_current_route()
            q = current.query.get("q", "") if current else ""
            router.push(f"/search?q={q}&page={new_page}")


class ProtectedPage(Column):
    """受保护页面 - 路由守卫"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="受保护页面", font_size=24, bold=True),
                SizedBox(height=20),
                Text(text="您已通过身份验证！", font_size=18),
                SizedBox(height=20),
                Button(
                    text="返回首页",
                    type="primary",
                    height=36,
                    on_click=lambda: self.get_router().push("/"),
                ),
            ],
            spacing=10,
            padding=30,
        )


class LoginPage(Column):
    """登录页面"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="登录", font_size=24, bold=True),
                SizedBox(height=20),
                Text(text="模拟登录 - 点击登录后跳转到受保护页面"),
                SizedBox(height=20),
                Button(
                    text="登录（模拟）",
                    type="primary",
                    height=40,
                    on_click=lambda: self.get_router().replace("/protected"),
                ),
                SizedBox(height=10),
                Button(
                    text="取消",
                    height=36,
                    on_click=lambda: self.get_router().push("/"),
                ),
            ],
            spacing=10,
            padding=30,
        )


class NotFoundPage(Column):
    """404 回退页面"""

    def __init__(self, path="", **kwargs):
        super().__init__(
            children=[
                Text(text="404 - 页面未找到", font_size=24, bold=True, color=theme_manager.current_theme.error),
                SizedBox(height=20),
                Text(text=f"请求路径: {path}", font_size=16),
                SizedBox(height=20),
                Button(
                    text="返回首页",
                    type="primary",
                    height=36,
                    on_click=lambda: self.get_router().push("/"),
                ),
            ],
            spacing=10,
            padding=30,
        )


# ==================== 路由守卫 ====================


def auth_guard(route_record: RouteRecord, from_route):
    """认证守卫"""
    if route_record.config.meta.get("requires_auth"):
        print(f"[Auth Guard] {route_record.path} 需要认证，跳转登录页")
        return "/login"
    return True


# ==================== 主程序 ====================


def create_demo_window():
    # 声明式路由配置
    router = Router(
        routes=[
            # 基础路由
            {"path": "/", "component": HomePage, "name": "home"},
            {"path": "/about", "component": AboutPage, "name": "about"},
            {"path": "/users", "component": UsersPage, "name": "users"},
            # 参数化路由
            {"path": "/user/:id", "component": UserProfilePage, "name": "user_profile"},
            # 查询参数
            {"path": "/search", "component": SearchPage, "name": "search"},
            # 受保护路由（带守卫）
            {
                "path": "/protected",
                "component": ProtectedPage,
                "name": "protected",
                "meta": {"requires_auth": True},
                "before_enter": auth_guard,
            },
            # 登录页
            {"path": "/login", "component": LoginPage, "name": "login"},
            # 嵌套路由
            {
                "path": "/nested/:id",
                "component": NestedUserPage,
                "name": "nested_user",
                "children": [
                    {"path": "profile", "component": NestedProfilePage},
                    {"path": "settings", "component": NestedSettingsPage},
                    {"path": "posts", "component": NestedPostsPage},
                ],
            },
        ],
        initial="/",
        fallback=NotFoundPage,
    )

    # 侧边导航菜单 - key 与路由路径一致
    nav_menu = Menu(
        children=[
            Menu(label="首页", key="/", icon="🏠"),
            Menu(label="关于", key="/about", icon="ℹ️"),
            Menu(label="用户", key="/users", icon="👤"),
            Menu(label="搜索", key="/search", icon="🔍"),
        ],
        mode=MenuMode.VERTICAL,
        on_select=lambda key: router.push(key),
    )

    # 路由激活状态同步 - 菜单 active_key 自动跟随路由
    router.bind_active_key(nav_menu)

    # 创建窗口 - RouterView 自动绑定 Router，无需手动 on_navigate
    window = Window(
        title="声明式路由示例",
        width=900,
        height=600,
        child=Row(
            children=[
                # 左侧导航
                Container(
                    width=160,
                    padding=10,
                    child=nav_menu,
                ),
                # 右侧内容区
                Expanded(
                    child=Container(
                        padding=10,
                        child=RouterView(),
                    ),
                ),
            ],
        ),
        router=router,
    )
    return window


def main():
    create_demo_window().run()


if __name__ == "__main__":
    main()
