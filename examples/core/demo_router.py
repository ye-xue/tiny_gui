"""
路由系统示例（命令式 API）

演示内容：
1. 基础路由导航（add_route + push / replace / back）
2. 参数化路由（/user/:id）
3. 查询参数（push(path, query=...)）
4. 命名路由（push_by_name）
5. 路由守卫（未登录重定向到登录页）
6. 嵌套路由（父页面内嵌 RouterView）
7. 404 回退（Router(fallback=...)）
8. 历史记录管理

声明式路由（routes=[...] / initial / bind_active_key）见 demo_router_declarative.py。
"""

import logging
from importlib.metadata import version

from tiny_gui.core import Router, RouteRecord
from tiny_gui.core.logger import logger
from tiny_gui.theme import theme_manager
from tiny_gui.ui import Button, Column, Container, Divider, RouterView, Row, SizedBox, Text, Window


class _Session:
    """演示用登录状态（真实应用可用 Signal / store 管理）。"""

    logged_in = False


# ==================== 页面组件定义 ====================


class HomePage(Column):
    """首页"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="🏠 首页", font_size=24, strong=True),
                SizedBox(height=16),
                Text(text="欢迎使用 Tiny GUI 路由系统！", font_size=16),
                SizedBox(height=24),
                Text(text="功能演示：", font_size=16, strong=True),
                SizedBox(height=10),
                Column(
                    children=[
                        Button(
                            text="📄 关于页面",
                            type="primary",
                            height=40,
                            on_click=lambda e: self.get_router().push("/about"),
                        ),
                        SizedBox(height=8),
                        Button(
                            color="success",
                            variant="solid",
                            text="👤 用户列表",
                            height=40,
                            on_click=lambda e: self.get_router().push("/users"),
                        ),
                        SizedBox(height=8),
                        Button(
                            color="info",
                            variant="solid",
                            text="🔍 搜索页面（查询参数）",
                            height=40,
                            on_click=lambda e: self.get_router().push(
                                "/search", query={"q": "tiny gui", "page": "1"}
                            ),
                        ),
                        SizedBox(height=8),
                        Button(
                            color="success",
                            variant="solid",
                            text="🏷 命名路由：Alice",
                            height=40,
                            on_click=lambda e: self.get_router().push_by_name(
                                "user_profile", params={"id": "1"}
                            ),
                        ),
                        SizedBox(height=8),
                        Button(
                            text="🪆 嵌套路由（RouterView 嵌套）",
                            type="primary",
                            height=40,
                            on_click=lambda e: self.get_router().push("/nested/1"),
                        ),
                        SizedBox(height=8),
                        Button(
                            color="warning",
                            variant="solid",
                            text="🔐 受保护页面（需要登录）",
                            height=40,
                            on_click=lambda e: self.get_router().push("/protected"),
                        ),
                        SizedBox(height=8),
                        Button(
                            text="❓ 未知路径（404 回退）",
                            height=40,
                            on_click=lambda e: self.get_router().push("/missing-page"),
                        ),
                        SizedBox(height=8),
                        Button(text="🎨 主题切换", height=40, on_click=self.toggle_theme),
                    ],
                    spacing=0,
                ),
            ],
            spacing=0,
            padding=40,
        )

    @staticmethod
    def toggle_theme(event):
        theme_manager.set_theme(
            "light" if theme_manager.current_theme.name == "dark" else "dark"
        )


class AboutPage(Column):
    """关于页面"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="ℹ️ 关于页面", font_size=24, strong=True),
                SizedBox(height=16),
                Text(text=f"Tiny GUI {version('tiny_gui')}", font_size=18),
                SizedBox(height=8),
                Text(text="基于 Flutter 约束布局与 Ant Design 6 主题令牌的 Python GUI 框架"),
                SizedBox(height=24),
                Text(text="特性：", font_size=16, strong=True),
                SizedBox(height=8),
                Column(
                    children=[
                        Text(text="✓ 响应式数据系统"),
                        Text(text="✓ Flutter 风格单趟布局"),
                        Text(text="✓ 设计令牌体系"),
                        Text(text="✓ 主题切换"),
                        Text(text="✓ 生命周期管理"),
                        Text(text="✓ 路由系统"),
                    ],
                    spacing=6,
                ),
                SizedBox(height=24),
                Button(
                    text="← 返回上一页",
                    height=40,
                    on_click=lambda e: self.get_router().back(),
                ),
            ],
            spacing=0,
            padding=40,
        )


class UsersPage(Column):
    """用户列表页 - 演示参数化路由"""

    def __init__(self, **kwargs):
        users = [
            {"id": 1, "name": "Alice", "email": "alice@example.com"},
            {"id": 2, "name": "Bob", "email": "bob@example.com"},
            {"id": 3, "name": "Charlie", "email": "charlie@example.com"},
        ]

        user_buttons = []
        for user in users:
            user_buttons.append(
                Button(
                    text=f"👤 {user['name']} (ID: {user['id']})",
                    type="primary",
                    height=40,
                    on_click=lambda e, uid=user["id"]: self.get_router().push(f"/user/{uid}"),
                )
            )

        super().__init__(
            children=[
                Text(text="👥 用户列表", font_size=24, strong=True),
                SizedBox(height=16),
                Text(text="点击用户查看详情（参数化路由 /user/:id）：", font_size=16),
                SizedBox(height=12),
                Column(children=user_buttons, spacing=8),
                SizedBox(height=24),
                Button(
                    text="← 返回上一页",
                    height=40,
                    on_click=lambda e: self.get_router().back(),
                ),
            ],
            spacing=0,
            padding=40,
        )


# ==================== 嵌套路由页面 ====================


class UserNestedPage(Column):
    """
    用户页面（嵌套路由父级 /nested/:id）

    内部包含一个 RouterView（深度=1），用于渲染子路由。
    嵌套 RouterView 不需要传 router 参数，自动从父 RouterView 继承。
    """

    _child_view: RouterView

    def __init__(self, id=None, **kwargs):
        self._child_view = RouterView()

        super().__init__(
            children=[
                Text(text=f"🪆 嵌套路由 - 用户 {id}", font_size=24, strong=True),
                SizedBox(height=6),
                Text(text="下方为嵌套 RouterView（深度=1）渲染的子页面", font_size=12),
                SizedBox(height=16),
                Row(
                    children=[
                        Button(
                            text="资料",
                            type="primary",
                            height=32,
                            on_click=lambda e: self.get_router().push(f"/nested/{id}/profile"),
                        ),
                        SizedBox(width=8),
                        Button(
                            text="设置",
                            height=32,
                            on_click=lambda e: self.get_router().push(f"/nested/{id}/settings"),
                        ),
                        SizedBox(width=8),
                        Button(
                            color="success",
                            variant="solid",
                            text="文章",
                            height=32,
                            on_click=lambda e: self.get_router().push(f"/nested/{id}/posts"),
                        ),
                    ]
                ),
                SizedBox(height=12),
                Divider(),
                SizedBox(height=8),
                # 嵌套路由视图（深度=1，渲染子路由）
                Container(
                    padding=10,
                    child=Column(
                        children=[
                            Text(text="[嵌套 RouterView 区域]", font_size=10),
                            SizedBox(height=4),
                            self._child_view,
                        ],
                        spacing=4,
                    ),
                ),
                SizedBox(height=12),
                Divider(),
                SizedBox(height=8),
                Button(
                    text="← 返回首页",
                    height=32,
                    on_click=lambda e: self.get_router().push("/"),
                ),
            ],
            spacing=0,
            padding=20,
        )


class UserNestedProfilePage(Column):
    """用户资料页（子路由 /nested/:id/profile，由嵌套 RouterView 渲染）"""

    def __init__(self, id=None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"👤 用户 {id} 的资料", font_size=18, strong=True, color="primary"),
                SizedBox(height=10),
                Text(text=f"  姓名: User{id}", font_size=14),
                Text(text=f"  邮箱: user{id}@example.com", font_size=14),
                Text(text="  简介: 这是嵌套路由的子页面", font_size=14),
                SizedBox(height=8),
                Text(text="(此页面由嵌套 RouterView 渲染，depth=1)", font_size=10),
            ],
            spacing=4,
            padding=12,
        )


class UserNestedSettingsPage(Column):
    """用户设置页（子路由 /nested/:id/settings）"""

    def __init__(self, id=None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"⚙ 用户 {id} 的设置", font_size=18, strong=True, type="warning"),
                SizedBox(height=10),
                Text(text="  主题: 暗色", font_size=14),
                Text(text="  通知: 开启", font_size=14),
                Text(text="  语言: 中文", font_size=14),
                SizedBox(height=8),
                Text(text="(此页面由嵌套 RouterView 渲染，depth=1)", font_size=10),
            ],
            spacing=4,
            padding=12,
        )


class UserNestedPostsPage(Column):
    """用户文章页（子路由 /nested/:id/posts）"""

    def __init__(self, id=None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"📝 用户 {id} 的文章", font_size=18, strong=True, type="success"),
                SizedBox(height=10),
                Text(text="  • 文章 1: Python GUI 开发指南", font_size=14),
                Text(text="  • 文章 2: 响应式布局入门", font_size=14),
                Text(text="  • 文章 3: 自定义组件教程", font_size=14),
                SizedBox(height=8),
                Text(text="(此页面由嵌套 RouterView 渲染，depth=1)", font_size=10),
            ],
            spacing=4,
            padding=12,
        )


# ==================== 其他页面 ====================


class UserProfilePage(Column):
    """用户详情页 - 演示路由参数"""

    def __init__(self, id=None, **kwargs):
        user_data = {
            "1": {"name": "Alice", "email": "alice@example.com", "role": "Admin"},
            "2": {"name": "Bob", "email": "bob@example.com", "role": "User"},
            "3": {"name": "Charlie", "email": "charlie@example.com", "role": "Editor"},
        }
        user = user_data.get(str(id), {"name": "Unknown", "email": "N/A", "role": "N/A"})

        super().__init__(
            children=[
                Text(text="👤 用户详情", font_size=24, strong=True),
                SizedBox(height=16),
                Container(
                    child=Column(
                        children=[
                            Text(text=f"姓名: {user['name']}", font_size=18),
                            SizedBox(height=8),
                            Text(text=f"邮箱: {user['email']}", font_size=16),
                            SizedBox(height=8),
                            Text(text=f"角色: {user['role']}", font_size=16),
                            SizedBox(height=8),
                            Text(text=f"用户ID: {id}", font_size=14),
                        ],
                        spacing=0,
                    ),
                    padding=20,
                ),
                SizedBox(height=24),
                Row(
                    children=[
                        Button(
                            text="← 返回上一页",
                            height=40,
                            on_click=lambda e: self.get_router().back(),
                        ),
                        SizedBox(width=8),
                        Button(
                            text="🏠 返回首页",
                            type="primary",
                            height=40,
                            on_click=lambda e: self.get_router().push("/"),
                        ),
                    ]
                ),
            ],
            spacing=0,
            padding=40,
        )


class SearchPage(Column):
    """搜索页面 - 演示查询参数"""

    def __init__(self, q="", page="1", **kwargs):
        super().__init__(
            children=[
                Text(text="🔍 搜索结果", font_size=24, strong=True),
                SizedBox(height=16),
                Text(text=f"搜索关键词: {q}", font_size=18, strong=True),
                SizedBox(height=8),
                Text(text=f"当前页码: {page}", font_size=16),
                SizedBox(height=24),
                Text(text="模拟搜索结果：", font_size=16, strong=True),
                SizedBox(height=8),
                Column(
                    children=[
                        Text(text=f"• 结果 1: 关于 '{q}' 的内容"),
                        Text(text=f"• 结果 2: 更多 '{q}' 相关信息"),
                        Text(text=f"• 结果 3: '{q}' 的最佳实践"),
                    ],
                    spacing=6,
                ),
                SizedBox(height=24),
                Row(
                    children=[
                        Button(
                            text="上一页",
                            height=40,
                            disabled=int(page) <= 1,
                            on_click=lambda e: self._change_page(int(page) - 1),
                        ),
                        SizedBox(width=8),
                        Button(text=f"第 {page} 页", height=40, disabled=True),
                        SizedBox(width=8),
                        Button(
                            text="下一页",
                            type="primary",
                            height=40,
                            on_click=lambda e: self._change_page(int(page) + 1),
                        ),
                    ]
                ),
                SizedBox(height=24),
                Button(
                    text="← 返回上一页",
                    height=40,
                    on_click=lambda e: self.get_router().back(),
                ),
            ],
            spacing=0,
            padding=40,
        )

    def _change_page(self, new_page):
        """改变页码（query 字典方式导航）"""
        router = self.get_router()
        if not router or new_page < 1:
            return

        current = router.get_current_route()
        query = dict(current.query) if current else {}
        query["page"] = str(new_page)
        router.push("/search", query=query)


class ProtectedPage(Column):
    """受保护页面 - 演示路由守卫"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="🔐 受保护页面", font_size=24, strong=True, type="success"),
                SizedBox(height=16),
                Text(text="✅ 您已登录，路由守卫放行了本次导航", font_size=16),
                SizedBox(height=8),
                Text(text="未登录时访问此页会被重定向到登录页"),
                SizedBox(height=24),
                Row(
                    children=[
                        Button(text="退出登录", height=40, on_click=self._logout),
                        SizedBox(width=8),
                        Button(
                            text="🏠 返回首页",
                            type="primary",
                            height=40,
                            on_click=lambda e: self.get_router().push("/"),
                        ),
                    ]
                ),
            ],
            spacing=0,
            padding=40,
        )

    def _logout(self, event):
        _Session.logged_in = False
        logger.info("[Auth] 已退出登录")
        self.get_router().push("/")


class LoginPage(Column):
    """登录页面"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="🔑 登录页面", font_size=24, strong=True),
                SizedBox(height=16),
                Text(text="受保护页面需要登录，模拟登录后自动跳转"),
                SizedBox(height=24),
                Button(text="登录（模拟）", type="primary", height=40, on_click=self.login),
                SizedBox(height=8),
                Button(
                    text="取消",
                    height=40,
                    on_click=lambda e: self.get_router().back(),
                ),
            ],
            spacing=0,
            padding=40,
        )

    def login(self, event):
        """模拟登录：成功后 replace 到受保护页面（不额外增加历史记录）"""
        _Session.logged_in = True
        logger.info("[Auth] 模拟登录成功")
        self.get_router().replace("/protected")


class NotFoundPage(Column):
    """404 回退页面（Router(fallback=...)）"""

    def __init__(self, path="", **kwargs):
        self._path_text = Text(text=path, font_size=16)

        super().__init__(
            children=[
                Text(text="❌ 404 - 页面未找到", font_size=24, strong=True, type="danger"),
                SizedBox(height=16),
                self._path_text,
                SizedBox(height=24),
                Button(
                    text="🏠 返回首页",
                    type="primary",
                    height=40,
                    on_click=lambda e: self.get_router().push("/"),
                ),
            ],
            spacing=0,
            padding=40,
        )

    def on_mount(self):
        # fallback 记录不注入 path 参数，挂载后从当前路由读取
        router = self.get_router()
        current = router.get_current_route() if router else None
        if current:
            self._path_text.text = current.path


# ==================== 路由守卫 ====================


def make_auth_guard(router: Router):
    """认证守卫：未登录时重定向到登录页并阻止本次导航"""

    def auth_guard(route_record: RouteRecord, from_route):
        requires_auth = bool(
            route_record.config and route_record.config.meta.get("requires_auth")
        )
        if requires_auth and not _Session.logged_in:
            logger.info("[Auth Guard] %s 需要登录，重定向到 /login", route_record.path)
            router.push("/login")
            return False
        return True

    return auth_guard


def log_guard(route_record: RouteRecord):
    """日志守卫 - 记录导航历史（全局 on_navigate 回调）"""
    logger.info("[Router] 导航到 %s", route_record.path)


# ==================== 主应用 ====================


def create_demo_window() -> Window:
    """创建演示窗口（命令式注册路由）"""
    router = Router(initial="/", fallback=NotFoundPage)

    # 基础路由
    router.add_route("/", HomePage, name="home")
    router.add_route("/about", AboutPage, name="about")

    # 参数化路由
    router.add_route("/users", UsersPage, name="users")
    router.add_route("/user/:id", UserProfilePage, name="user_profile")

    # 带查询参数的路由
    router.add_route("/search", SearchPage, name="search")

    # 受保护的路由（带守卫）
    router.add_route(
        "/protected",
        ProtectedPage,
        name="protected",
        meta={"requires_auth": True},
        before_enter=make_auth_guard(router),
    )

    # 登录页
    router.add_route("/login", LoginPage, name="login")

    # 嵌套路由（演示 RouterView 深度渲染）
    router.add_route(
        "/nested/:id",
        UserNestedPage,
        name="nested_user",
        children=[
            ("profile", UserNestedProfilePage),
            ("settings", UserNestedSettingsPage),
            ("posts", UserNestedPostsPage),
        ],
    )

    # 全局导航日志
    router.on_navigate(log_guard)

    # RouterView 挂载后自动绑定 router；initial="/" 在首次布局时自动导航
    return Window(
        title="Tiny GUI 路由示例",
        width=900,
        height=700,
        child=RouterView(),
        router=router,
    )


def main():
    logger.setLevel(logging.INFO)  # 让导航 / 守卫日志在控制台可见
    logger.info("点击按钮体验路由导航，查看控制台输出的导航日志")
    create_demo_window().run()


if __name__ == "__main__":
    main()
