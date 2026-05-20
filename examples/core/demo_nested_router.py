"""
嵌套路由示例

演示内容：
1. 父子路由配置（RouteConfig.children）
2. RouterView 深度渲染
3. 嵌套 RouterView 自动继承父 RouterView 的路由器
4. 参数化嵌套路由
"""

from tiny_gui.core import Router, RouteRecord
from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Container,
    Expanded, Padding, Divider, SizedBox, RouterView
)
from tiny_gui.theme import DesignTokens


# ==================== 页面组件定义 ====================

class HomePage(Column):
    """首页 - 入口页面"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="Home", font_size=28, bold=True),
                SizedBox(height=20),
                Text(text="Welcome! Click below to see nested routing.", font_size=14),
                SizedBox(height=20),
                Button(
                    text="User 1 (Alice)",
                    type="primary",
                    height=40,
                    on_click=lambda: self.get_router().push('/user/1')
                ),
                SizedBox(height=10),
                Button(
                    text="User 2 (Bob)",
                    type="primary",
                    height=40,
                    on_click=lambda: self.get_router().push('/user/2')
                ),
            ],
            padding=Padding.all(20),
        )


class UserPage(Column):
    """
    用户页面（父级路由 /user/:id）

    包含嵌套的 RouterView，不需要传 router 参数，自动从父 RouterView 继承。
    嵌套 RouterView 的深度为 1，渲染 /user/:id 的子路由。
    """
    _router_view: RouterView  # 类型提示

    def __init__(self, id: str = None, **kwargs):
        self._router_view = RouterView()  # 嵌套 RouterView，不需要传 router

        super().__init__(
            children=[
                Text(text=f"User: {id}", font_size=24, bold=True),
                SizedBox(height=10),

                # 子路由导航
                Row(
                    children=[
                        Button(
                            text="Profile",
                            type="primary",
                            height=36,
                            on_click=lambda: self.get_router().push(f'/user/{id}/profile')
                        ),
                        SizedBox(width=10),
                        Button(
                            text="Settings",
                            type="primary",
                            height=36,
                            on_click=lambda: self.get_router().push(f'/user/{id}/settings')
                        ),
                    ]
                ),

                SizedBox(height=10),
                Divider(),
                SizedBox(height=10),

                # 嵌套路由视图（深度 1）
                Padding(
                    padding=Padding.only(left=10),
                    child=Container(
                        bg_color=DesignTokens.surface,
                        padding=Padding.all(10),
                        child=self._router_view,
                    ),
                ),

                SizedBox(height=20),
                Button(
                    text="Back to Home",
                    height=36,
                    on_click=lambda: self.get_router().push('/')
                ),
            ],
            padding=Padding.all(20),
        )


class UserProfilePage(Column):
    """用户资料页（子路由 /user/:id/profile）"""

    def __init__(self, id: str = None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"Profile: User {id}", font_size=18, bold=True),
                SizedBox(height=10),
                Text(text=f"  Name: User{id}", font_size=14),
                Text(text=f"  Email: user{id}@example.com", font_size=14),
                Text(text=f"  Bio: Hello, I'm user {id}!", font_size=14),
                SizedBox(height=10),
                Text(text="(This is rendered by a nested RouterView at depth 1)", font_size=11),
            ],
            padding=Padding.all(10),
        )


class UserSettingsPage(Column):
    """用户设置页（子路由 /user/:id/settings）"""

    def __init__(self, id: str = None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"Settings: User {id}", font_size=18, bold=True),
                SizedBox(height=10),
                Text(text="  Theme: Dark", font_size=14),
                Text(text="  Notifications: On", font_size=14),
                Text(text="  Language: English", font_size=14),
                SizedBox(height=10),
                Text(text="(This is rendered by a nested RouterView at depth 1)", font_size=11),
            ],
            padding=Padding.all(10),
        )


class NotFoundPage(Column):
    """404 页面"""

    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="404 - Page Not Found", font_size=24, bold=True),
                SizedBox(height=20),
                Button(
                    text="Back to Home",
                    type="primary",
                    on_click=lambda: self.get_router().push('/')
                ),
            ],
            padding=Padding.all(20),
        )


# ==================== 主程序 ====================

def main():
    print("=" * 60)
    print("Tiny GUI - 嵌套路由示例")
    print("=" * 60)

    # 1. 创建路由器
    router = Router()

    # 2. 注册路由（带嵌套子路由）
    print("\n注册嵌套路由...")

    router.add_route('/', HomePage, name='home')

    router.add_route('/user/:id', UserPage, name='user', children=[
        ('profile', UserProfilePage),
        ('settings', UserSettingsPage),
    ])

    # 通配路由应在最后
    router.add_route('/:catchall', NotFoundPage, name='not_found')

    print(f"  Registered routes:")
    print(f"    /             -> HomePage")
    print(f"    /user/:id     -> UserPage")
    print(f"      /profile    -> UserProfilePage (child)")
    print(f"      /settings   -> UserSettingsPage (child)")
    print(f"    /*            -> NotFoundPage")

    # 3. 创建路由视图（只创建一个顶层 RouterView）
    router_view = RouterView(router)

    # 4. 设置导航回调
    def on_navigate(route_record):
        print(f"\n[Navigation] {route_record.path}"
              f"{' (params: ' + str(route_record.params) + ')' if route_record.params else ''}")
        router_view.update_route(route_record)

    router.on_navigate(on_navigate)

    # 5. 创建窗口
    window = Window(
        title="Tiny GUI - 嵌套路由示例",
        width=800,
        height=600,
        child=router_view
    )
    window.run()
    # 6. 导航到初始页面
    print("\n导航到首页...")
    router.push('/')

    print("\n" + "=" * 60)
    print("应用启动完成！")
    print("=" * 60)
    print("\n使用说明：")
    print("  - 点击 User 1 或 User 2 进入用户页")
    print("  - 在用户页点击 Profile / Settings 切换子路由")
    print("  - 子页面由嵌套的 RouterView 渲染（深度 1）")
    print("  - 嵌套 RouterView 无需传 router 参数，自动继承")


if __name__ == '__main__':
    main()