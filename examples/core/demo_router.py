"""
路由系统完整示例

演示内容：
1. 基础路由导航
2. 参数化路由
3. 查询参数
4. 路由守卫
5. 命名路由
6. 嵌套路由（RouterView 嵌套）
7. 历史记录管理
"""


# 添加src目录到路径

from tiny_gui.core import Router, RouteRecord
from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Container, 
    Expanded, Padding, Divider, SizedBox, RouterView
)
from tiny_gui.theme import DesignTokens


# ==================== 页面组件定义 ====================

class HomePage(Column):
    """首页"""
    
    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="🏠 首页", font_size=28, bold=True),
                SizedBox(height=20),
                
                Text(text="欢迎使用 Tiny GUI 路由系统！", font_size=16),
                SizedBox(height=30),
                
                Text(text="功能演示：", font_size=18, bold=True),
                SizedBox(height=10),
                
                # 导航按钮组
                Column(
                    children=[
                        Button(
                            text="📄 关于页面",
                            type="primary",
                            height=40,
                            on_click=lambda: self.get_router().push('/about')
                        ),
                        SizedBox(height=10),
                        
                        Button(
                            text="👤 用户列表",
                            type="success",
                            height=40,
                            on_click=lambda: self.get_router().push('/users')
                        ),
                        SizedBox(height=10),
                        
                        Button(
                            text="🔍 搜索页面（带查询参数）",
                            type="info",
                            height=40,
                            on_click=lambda: self.get_router().push('/search?q=tiny+gui&page=1')
                        ),
                        SizedBox(height=10),
                        
                        Button(
                            text="🪆 嵌套路由（RouterView 嵌套）",
                            type="primary",
                            height=40,
                            on_click=lambda: self.get_router().push('/nested/1')
                        ),
                        SizedBox(height=10),
                        
                        Button(
                            text="🔐 受保护页面（需要登录）",
                            type="warning",
                            height=40,
                            on_click=lambda: self.get_router().push('/protected')
                        ),
                        SizedBox(height=10),
                        
                        Button(
                            text="🎨 主题切换",
                            height=40,
                            on_click=self.toggle_theme
                        ),
                    ],
                    spacing=0
                )
            ],
            spacing=20,
            padding=40
        )
    
    def toggle_theme(self):
        from tiny_gui.theme import toggle_dark_mode
        toggle_dark_mode()


class AboutPage(Column):
    """关于页面"""
    
    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="ℹ️ 关于页面", font_size=28, bold=True),
                SizedBox(height=20),
                
                Text(text="Tiny GUI v0.2.0", font_size=18),
                SizedBox(height=10),
                
                Text(text="一个基于 Element Plus 风格的现代化 Python GUI 框架"),
                SizedBox(height=30),
                
                Text(text="特性：", font_size=16, bold=True),
                SizedBox(height=10),
                
                Column(
                    children=[
                        Text(text="✓ 响应式数据系统"),
                        Text(text="✓ Flutter 风格布局"),
                        Text(text="✓ 设计令牌体系"),
                        Text(text="✓ 主题切换"),
                        Text(text="✓ 生命周期管理"),
                        Text(text="✓ 路由系统"),
                    ],
                    spacing=8
                ),
                
                SizedBox(height=30),
                
                Button(
                    text="← 返回首页",
                    type="default",
                    height=40,
                    on_click=lambda: self.get_router().back()
                )
            ],
            spacing=20,
            padding=40
        )


class UsersPage(Column):
    """用户列表页 - 演示参数化路由"""
    
    def __init__(self, **kwargs):
        # 模拟用户数据
        self.users = [
            {'id': 1, 'name': 'Alice', 'email': 'alice@example.com'},
            {'id': 2, 'name': 'Bob', 'email': 'bob@example.com'},
            {'id': 3, 'name': 'Charlie', 'email': 'charlie@example.com'},
        ]
        
        user_buttons = []
        for user in self.users:
            btn = Button(
                text=f"👤 {user['name']} (ID: {user['id']})",
                type="primary",
                height=40,
                on_click=lambda uid=user['id']: self.get_router().push(f'/user/{uid}')
            )
            user_buttons.append(btn)
            user_buttons.append(SizedBox(height=10))
        
        super().__init__(
            children=[
                Text(text="👥 用户列表", font_size=28, bold=True),
                SizedBox(height=20),
                
                Text(text="点击用户查看详情：", font_size=16),
                SizedBox(height=20),
                
                Column(children=user_buttons, spacing=0),
                
                SizedBox(height=30),
                
                Button(
                    text="← 返回首页",
                    type="default",
                    height=40,
                    on_click=lambda: self.get_router().back()
                )
            ],
            spacing=20,
            padding=40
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
                Text(text=f"🪆 嵌套路由 - 用户 {id}", font_size=24, bold=True),
                SizedBox(height=6),
                Text(text="下方为嵌套 RouterView（深度=1）渲染的子页面", font_size=12),
                SizedBox(height=16),

                Row(
                    children=[
                        Button(
                            text="资料",
                            type="primary",
                            height=32,
                            on_click=lambda: self.get_router().push(f'/nested/{id}/profile')
                        ),
                        SizedBox(width=8),
                        Button(
                            text="设置",
                            height=32,
                            on_click=lambda: self.get_router().push(f'/nested/{id}/settings')
                        ),
                        SizedBox(width=8),
                        Button(
                            text="文章",
                            type="success",
                            height=32,
                            on_click=lambda: self.get_router().push(f'/nested/{id}/posts')
                        ),
                    ]
                ),

                SizedBox(height=12),
                Divider(),
                SizedBox(height=12),

                # 嵌套路由视图（深度=1，渲染子路由）
                Container(
                    padding=Padding.all(12),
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

                Row(
                    children=[
                        Button(
                            text="← 返回首页",
                            height=32,
                            on_click=lambda: self.get_router().push('/')
                        ),
                        SizedBox(width=8),
                        Button(
                            text="订阅",
                            height=32,
                            on_click=lambda: self.get_router().push(f'/nested/{id}/profile')
                        ),
                    ]
                ),
            ],
            spacing=0,
            padding=Padding.all(24),
        )


class UserNestedProfilePage(Column):
    """用户资料页（子路由 /nested/:id/profile，由嵌套 RouterView 渲染）"""

    def __init__(self, id=None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"👤 用户 {id} 的资料", font_size=18, bold=True, type="primary"),
                SizedBox(height=12),
                Text(text=f"  姓名: User{id}", font_size=14),
                Text(text=f"  邮箱: user{id}@example.com", font_size=14),
                Text(text=f"  简介: 这是嵌套路由的子页面", font_size=14),
                SizedBox(height=8),
                Text(text="(此页面由嵌套 RouterView 渲染，depth=1)", font_size=10),
            ],
            spacing=4,
            padding=Padding.all(12),
        )


class UserNestedSettingsPage(Column):
    """用户设置页（子路由 /nested/:id/settings）"""

    def __init__(self, id=None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"⚙ 用户 {id} 的设置", font_size=18, bold=True, type="warning"),
                SizedBox(height=12),
                Text(text="  主题: 暗色", font_size=14),
                Text(text="  通知: 开启", font_size=14),
                Text(text="  语言: 中文", font_size=14),
                SizedBox(height=8),
                Text(text="(此页面由嵌套 RouterView 渲染，depth=1)", font_size=10),
            ],
            spacing=4,
            padding=Padding.all(12),
        )


class UserNestedPostsPage(Column):
    """用户文章页（子路由 /nested/:id/posts）"""

    def __init__(self, id=None, **kwargs):
        super().__init__(
            children=[
                Text(text=f"📝 用户 {id} 的文章", font_size=18, bold=True, type="success"),
                SizedBox(height=12),
                Text(text="  • 文章 1: Python GUI 开发指南", font_size=14),
                Text(text="  • 文章 2: 响应式布局入门", font_size=14),
                Text(text="  • 文章 3: 自定义组件教程", font_size=14),
                SizedBox(height=8),
                Text(text="(此页面由嵌套 RouterView 渲染，depth=1)", font_size=10),
            ],
            spacing=4,
            padding=Padding.all(12),
        )


# ==================== 其他页面 ====================

class UserProfilePage(Column):
    """用户详情页 - 演示路由参数"""
    
    def __init__(self, id=None, **kwargs):
        self.user_id = id
        
        # 模拟从API获取用户数据
        user_data = {
            '1': {'name': 'Alice', 'email': 'alice@example.com', 'role': 'Admin'},
            '2': {'name': 'Bob', 'email': 'bob@example.com', 'role': 'User'},
            '3': {'name': 'Charlie', 'email': 'charlie@example.com', 'role': 'Editor'},
        }
        
        user = user_data.get(str(id), {'name': 'Unknown', 'email': 'N/A', 'role': 'N/A'})
        
        super().__init__(
            children=[
                Text(text="👤 用户详情", font_size=28, bold=True),
                SizedBox(height=20),
                
                Container(
                    child=Column(
                        children=[
                            Text(text=f"姓名: {user['name']}", font_size=18),
                            SizedBox(height=10),
                            Text(text=f"邮箱: {user['email']}", font_size=16),
                            SizedBox(height=10),
                            Text(text=f"角色: {user['role']}", font_size=16),
                            SizedBox(height=10),
                            Text(text=f"用户ID: {self.user_id}", font_size=14, type="secondary"),
                        ],
                        spacing=10
                    ),
                    padding=20,
                ),
                
                SizedBox(height=30),
                
                Row(
                    children=[
                        Button(
                            text="← 返回用户列表",
                            type="default",
                            height=40,
                            on_click=lambda: self.get_router().back()
                        ),
                        SizedBox(width=10),
                        Button(
                            text="🏠 返回首页",
                            type="primary",
                            height=40,
                            on_click=lambda: self.get_router().push('/')
                        ),
                    ]
                )
            ],
            spacing=20,
            padding=40
        )


class SearchPage(Column):
    """搜索页面 - 演示查询参数"""
    
    def __init__(self, q='', page='1', **kwargs):
        search_query = q
        page_num = page
        
        super().__init__(
            children=[
                Text(text="🔍 搜索结果", font_size=28, bold=True),
                SizedBox(height=20),
                
                Text(text=f"搜索关键词: {search_query}", font_size=18, bold=True),
                SizedBox(height=10),
                Text(text=f"当前页码: {page_num}", font_size=16),
                SizedBox(height=30),
                
                Text(text="模拟搜索结果：", font_size=16, bold=True),
                SizedBox(height=10),
                
                Column(
                    children=[
                        Text(text=f"• 结果 1: 关于 '{search_query}' 的内容"),
                        Text(text=f"• 结果 2: 更多 '{search_query}' 相关信息"),
                        Text(text=f"• 结果 3: '{search_query}' 的最佳实践"),
                    ],
                    spacing=8
                ),
                
                SizedBox(height=30),
                
                Row(
                    children=[
                        Button(
                            text="上一页",
                            type="default" if int(page_num) <= 1 else "primary",
                            height=40,
                            enabled=int(page_num) > 1,
                            on_click=lambda: self._change_page(int(page_num) - 1) if int(page_num) > 1 else None
                        ),
                        SizedBox(width=10),
                        Button(
                            text=f"第 {page_num} 页",
                            type="default",
                            height=40,
                            enabled=False
                        ),
                        SizedBox(width=10),
                        Button(
                            text="下一页",
                            type="primary",
                            height=40,
                            on_click=lambda: self._change_page(int(page_num) + 1)
                        ),
                    ]
                ),
                
                SizedBox(height=30),
                
                Button(
                    text="← 返回上一页",
                    type="default",
                    height=40,
                    on_click=lambda: self.get_router().back() if self.get_router() else None
                )
            ],
            spacing=20,
            padding=40
        )
    
    def _change_page(self, new_page):
        """改变页码"""
        router = self.get_router()
        if not router:
            return
        
        current_route = router.get_current_route()
        if not current_route:
            return
            
        search_query = current_route.query.get('q', '')
        router.push(f'/search?q={search_query}&page={new_page}')


class ProtectedPage(Column):
    """受保护页面 - 演示路由守卫"""
    
    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="🔐 受保护页面", font_size=28, bold=True, type="success"),
                SizedBox(height=20),
                
                Text(text="✅ 您已成功通过身份验证！", font_size=18),
                SizedBox(height=20),
                
                Text(text="这是一个需要登录才能访问的页面。"),
                Text(text="路由守卫在导航前进行了权限检查。"),
                SizedBox(height=30),
                
                Button(
                    text="← 返回首页",
                    type="default",
                    height=40,
                    on_click=lambda: self.get_router().back()
                )
            ],
            spacing=20,
            padding=40
        )


class LoginPage(Column):
    """登录页面"""
    
    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="🔑 登录页面", font_size=28, bold=True),
                SizedBox(height=20),
                
                Text(text="模拟登录界面"),
                SizedBox(height=30),
                
                Button(
                    text="登录（模拟）",
                    type="primary",
                    height=40,
                    on_click=self.login
                ),
                SizedBox(height=10),
                
                Button(
                    text="取消",
                    type="default",
                    height=40,
                    on_click=lambda: self.get_router().back()
                )
            ],
            spacing=20,
            padding=40
        )
    
    def login(self):
        """模拟登录"""
        print("✅ 登录成功")
        router = self.get_router()
        if router:
            router.replace('/protected')


class NotFoundPage(Column):
    """404 页面"""
    
    def __init__(self, path="", **kwargs):
        self.path = path
        
        super().__init__(
            children=[
                Text(text="❌ 404 - 页面未找到", font_size=28, bold=True, type="danger"),
                SizedBox(height=20),
                
                Text(text=f"请求的路径: {path}", font_size=16),
                SizedBox(height=30),
                
                Button(
                    text="🏠 返回首页",
                    type="primary",
                    height=40,
                    on_click=lambda: self.get_router().push('/')
                )
            ],
            spacing=20,
            padding=40
        )


# ==================== 路由守卫 ====================

def auth_guard(route_record: RouteRecord, from_route):
    """认证守卫 - 检查是否已登录"""
    print(f"\n[Auth Guard] 检查权限: {route_record.path}")
    
    # 模拟：检查是否需要认证
    if route_record.config.meta.get('requires_auth'):
        print("[Auth Guard] 此页面需要认证")
        
        # 模拟：检查是否已登录（这里简化为总是未登录）
        is_logged_in = False  # 实际应用中应该检查全局状态
        
        if not is_logged_in:
            print("[Auth Guard] 用户未登录，重定向到登录页")
            return False  # 阻止导航
    
    print("[Auth Guard] 允许访问")
    return True  # 允许导航


def log_guard(route_record: RouteRecord, from_route):
    """日志守卫 - 记录导航历史"""
    from_path = from_route.path if from_route else "None"
    print(f"[Log Guard] 导航: {from_path} → {route_record.path}")
    return True


# ==================== 主应用 ====================

def create_app():
    """创建应用程序"""
    
    print("=" * 60)
    print("Tiny GUI 路由系统完整示例")
    print("=" * 60)
    
    # 1. 创建路由器
    router = Router()
    
    # 2. 注册路由
    print("\n注册路由...")
    
    # 公共路由
    router.add_route('/', HomePage, name='home')
    router.add_route('/about', AboutPage, name='about')
    
    # 参数化路由
    router.add_route('/users', UsersPage, name='users')
    router.add_route('/user/:id', UserProfilePage, name='user_profile')
    
    # 带查询参数的路由
    router.add_route('/search', SearchPage, name='search')
    
    # 受保护的路由（带守卫）
    router.add_route(
        '/protected',
        ProtectedPage,
        name='protected',
        meta={'requires_auth': True},
        before_enter=auth_guard
    )
    
    # 登录页
    router.add_route('/login', LoginPage, name='login')
    
    # 嵌套路由（演示 RouterView 深度渲染）
    router.add_route('/nested/:id', UserNestedPage, name='nested_user', children=[
        ('profile', UserNestedProfilePage),
        ('settings', UserNestedSettingsPage),
        ('posts', UserNestedPostsPage),
    ])
    
    # 日志守卫（应用到所有路由）
    router.on_navigate(log_guard)
    
    print(f"✅ 已注册 {len(router._routes)} 个路由")
    
    # 3. 创建路由视图
    router_view = RouterView(router)
    
    # 4. 设置导航回调
    def on_navigate(route_record):
        print(f"\n[Navigation] 更新视图: {route_record.path}")
        router_view.update_route(route_record)
    
    router.on_navigate(on_navigate)
    
    # 5. 创建窗口
    window = Window(
        title="Tiny GUI 路由示例",
        width=900,
        height=700,
        child=router_view
    )
    
    # 6. 导航到初始页面
    print("\n导航到首页...")
    router.push('/')
    
    print("\n" + "=" * 60)
    print("应用启动完成！")
    print("=" * 60)
    print("\n提示：")
    print("- 点击按钮体验各种路由功能")
    print("- 查看控制台输出的路由日志")
    print("- 尝试浏览器的前进/后退按钮（如果支持）")
    print("=" * 60)
    
    return window


def main():
    """主函数"""
    window = create_app()
    window.run()


if __name__ == "__main__":
    main()
