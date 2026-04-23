# 路由系统使用指南

## 📚 目录

- [快速开始](#快速开始)
- [基础路由](#基础路由)
- [参数化路由](#参数化路由)
- [查询参数](#查询参数)
- [命名路由](#命名路由)
- [路由守卫](#路由守卫)
- [导航方法](#导航方法)
- [RouterView 组件](#routerview-组件)
- [高级用法](#高级用法)
- [最佳实践](#最佳实践)
- [常见问题](#常见问题)

---

## 快速开始

### 导入路由模块

```python
from tiny_gui.core import Router, RouteConfig, RouteRecord
from tiny_gui.ui import RouterView, Window, Column, Text, Button
```

### 最简示例

```python
from tiny_gui.core import Router
from tiny_gui.ui import RouterView, Window, Column, Text, Button

# 1. 创建路由器
router = Router()

# 2. 定义页面组件
class HomePage(Column):
    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="首页", font_size=24),
                Button(text="去关于页", on_click=lambda: router.push('/about'))
            ],
            spacing=20,
            padding=40
        )

class AboutPage(Column):
    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="关于页面", font_size=24),
                Button(text="返回首页", on_click=lambda: router.push('/home'))
            ],
            spacing=20,
            padding=40
        )

# 3. 注册路由
router.add_route('/home', HomePage)
router.add_route('/about', AboutPage)

# 4. 创建路由视图
router_view = RouterView(router)

# 5. 设置导航回调
def on_navigate(route_record):
    router_view.update_route(route_record)

router.on_navigate(on_navigate)

# 6. 导航到初始页面
router.push('/home')

# 7. 创建窗口并运行
window = Window(
    title="路由示例",
    width=800,
    height=600,
    child=router_view
)

window.run()
```

---

## 基础路由

### 注册路由

```python
router = Router()

# 方式1: 基本注册
router.add_route('/home', HomePage)

# 方式2: 带名称
router.add_route('/about', AboutPage, name='about')

# 方式3: 带元数据
router.add_route(
    '/dashboard', 
    DashboardPage,
    name='dashboard',
    meta={'requires_auth': True, 'title': '仪表盘'}
)
```

### 路由配置参数

```python
router.add_route(
    path='/user/profile',          # 路由路径
    component=UserProfilePage,     # 组件类或工厂函数
    name='profile',                # 路由名称（可选）
    meta={'icon': 'user'},         # 元数据（可选）
    before_enter=auth_guard,       # 进入前守卫（可选）
    before_leave=save_changes      # 离开前守卫（可选）
)
```

---

## 参数化路由

### 定义参数化路由

```python
# :id 表示参数
router.add_route('/user/:id', UserProfilePage)
router.add_route('/article/:category/:id', ArticlePage)
```

### 访问路由参数

```python
class UserProfilePage(Column):
    def __init__(self, id=None, router=None, **kwargs):
        self.user_id = id  # 从路由参数获取
        
        super().__init__(
            children=[
                Text(text=f"用户ID: {self.user_id}", font_size=20),
                Button(text="返回", on_click=lambda: router.back())
            ],
            spacing=20,
            padding=40
        )
```

### 导航到参数化路由

```python
# 直接拼接路径
router.push('/user/123')
router.push('/user/456')

# 或者使用命名路由（推荐）
router.push_by_name('user_profile', params={'id': '789'})
```

---

## 查询参数

### 带查询参数导航

```python
# 方式1: 在路径中直接包含
router.push('/search?q=python&page=2')

# 方式2: 使用query参数
router.push('/search', query={'q': 'python', 'page': '2'})
```

### 访问查询参数

```python
class SearchPage(Column):
    def __init__(self, router=None, **kwargs):
        # 从当前路由获取查询参数
        current_route = router.get_current_route()
        search_query = current_route.query.get('q', '')
        page = current_route.query.get('page', '1')
        
        super().__init__(
            children=[
                Text(text=f"搜索: {search_query}"),
                Text(text=f"页码: {page}")
            ],
            spacing=20,
            padding=40
        )
```

---

## 命名路由

### 注册命名路由

```python
router.add_route('/user/:id', UserProfilePage, name='user_profile')
router.add_route('/article/:category/:id', ArticlePage, name='article_detail')
```

### 使用命名路由导航

```python
# 通过名称导航，更安全且易于维护
router.push_by_name('user_profile', params={'id': '123'})
router.push_by_name('article_detail', params={
    'category': 'tech',
    'id': '456'
})

# 带查询参数
router.push_by_name('search', query={'q': 'python'})
```

**优势：**
- ✅ 路径变更时无需修改所有导航代码
- ✅ 类型安全（参数名明确）
- ✅ 更易读和维护

---

## 路由守卫

### 全局守卫

```python
# 进入前守卫 - 权限验证
def auth_guard(to_route, from_route):
    """检查用户是否已登录"""
    if to_route.config.meta.get('requires_auth'):
        if not is_user_logged_in():
            print("请先登录")
            router.push('/login')
            return False  # 阻止导航
    return True  # 允许导航

# 注册守卫
router.add_route('/dashboard', DashboardPage, before_enter=auth_guard)
```

### 离开前守卫

```python
def save_changes_guard(to_route, from_route):
    """离开前提示保存更改"""
    if has_unsaved_changes():
        result = show_confirm_dialog("有未保存的更改，确定要离开吗？")
        return result  # True=允许离开，False=阻止离开
    return True

router.add_route('/editor', EditorPage, before_leave=save_changes_guard)
```

### 守卫函数签名

```python
def before_enter(to_route: RouteRecord, from_route: Optional[RouteRecord]) -> bool:
    """
    进入前守卫
    
    Args:
        to_route: 目标路由
        from_route: 来源路由（可能为None）
    
    Returns:
        True=允许导航，False=阻止导航
    """
    pass

def before_leave(to_route: RouteRecord, from_route: Optional[RouteRecord]) -> bool:
    """
    离开前守卫
    
    Args:
        to_route: 目标路由
        from_route: 来源路由
    
    Returns:
        True=允许离开，False=阻止离开
    """
    pass
```

---

## 导航方法

### push - 推入新路由

```python
# 添加到历史记录，可以返回
router.push('/home')
router.push('/user/123')
```

### replace - 替换当前路由

```python
# 不添加到历史记录，无法返回
router.replace('/login')  # 登录后替换为首页
router.replace('/dashboard')
```

### back - 返回上一页

```python
# 返回历史记录中的上一页
router.back()

# 检查是否可以返回
if router.can_go_back():
    router.back()
```

### push_by_name - 通过名称导航

```python
# 推荐使用命名路由
router.push_by_name('user_profile', params={'id': '123'})
router.push_by_name('search', query={'q': 'keyword'})
```

---

## RouterView 组件

### 基本用法

```python
# 1. 创建路由器和路由视图
router = Router()
router_view = RouterView(router)

# 2. 注册导航回调
def on_navigate(route_record):
    router_view.update_route(route_record)

router.on_navigate(on_navigate)

# 3. 在窗口中使用
window = Window(
    title="应用",
    child=router_view
)
```

### 与布局组件结合

```python
from tiny_gui.ui import Column, Row, Container

# 带侧边栏的布局
class AppLayout(Column):
    def __init__(self, router, **kwargs):
        self.router = router
        self.router_view = RouterView(router)
        
        # 注册导航回调
        router.on_navigate(lambda route: self.router_view.update_route(route))
        
        sidebar = self.create_sidebar()
        
        super().__init__(
            children=[
                Row(
                    children=[
                        sidebar,
                        Expanded(child=self.router_view)
                    ]
                )
            ]
        )
    
    def create_sidebar(self):
        return Column(
            children=[
                Button(text="首页", on_click=lambda: self.router.push('/home')),
                Button(text="关于", on_click=lambda: self.router.push('/about')),
            ],
            spacing=10,
            padding=20
        )
```

### 生命周期管理

```python
class PageWithLifecycle(Column):
    def on_mount(self):
        """页面挂载时执行"""
        print("页面已加载")
        self.load_data()
    
    def on_unmount(self):
        """页面卸载时执行"""
        print("页面即将卸载")
        self.cleanup()
    
    def load_data(self):
        # 加载数据逻辑
        pass
    
    def cleanup(self):
        # 清理资源逻辑
        pass
```

---

## 高级用法

### 嵌套路由

```python
# 父路由
router.add_route('/admin', AdminLayout)

# 子路由（需要在AdminLayout内部处理）
class AdminLayout(Column):
    def __init__(self, router=None, **kwargs):
        self.router = router
        self.child_router = Router()
        
        # 注册子路由
        self.child_router.add_route('/users', UserManagementPage)
        self.child_router.add_route('/settings', SettingsPage)
        
        # 创建子路由视图
        self.child_view = RouterView(self.child_router)
        self.child_router.on_navigate(lambda r: self.child_view.update_route(r))
        
        # 默认导航到子路由
        self.child_router.push('/users')
        
        super().__init__(
            children=[
                Text(text="管理后台", font_size=20),
                Row(
                    children=[
                        Button(text="用户管理", 
                              on_click=lambda: self.child_router.push('/users')),
                        Button(text="系统设置", 
                              on_click=lambda: self.child_router.push('/settings')),
                    ],
                    spacing=10
                ),
                Expanded(child=self.child_view)
            ],
            spacing=20,
            padding=20
        )
```

### 默认路由

```python
# 启动时导航到默认页面
router.push('/home')

# 或者在RouterView初始化时设置
router_view = RouterView(router, default_route='/home')
```

### 404 页面

```python
class NotFoundPage(Column):
    def __init__(self, **kwargs):
        super().__init__(
            children=[
                Text(text="404 - 页面未找到", font_size=24, type="danger"),
                Button(text="返回首页", on_click=lambda: router.push('/home'))
            ],
            spacing=20,
            padding=40
        )

# 注册通配符路由（需要自定义匹配逻辑）
def match_any_route(path):
    """匹配所有未定义的路由"""
    return NotFoundPage

# 在Router中添加fallback机制
router.set_fallback(match_any_route)
```

### 路由元数据

```python
# 注册带元数据的路由
router.add_route(
    '/dashboard',
    DashboardPage,
    meta={
        'title': '仪表盘',
        'icon': 'dashboard',
        'requires_auth': True,
        'permissions': ['admin', 'manager']
    }
)

# 在守卫中使用元数据
def permission_guard(to_route, from_route):
    required_perms = to_route.config.meta.get('permissions', [])
    if required_perms and not user_has_permissions(required_perms):
        router.push('/forbidden')
        return False
    return True
```

### 路由动画

```python
class AnimatedRouterView(RouterView):
    def update_route(self, route_record):
        # 添加过渡动画
        old_component = self.current_component
        
        # 先淡出旧组件
        if old_component:
            self.animate_out(old_component)
        
        # 更新路由
        super().update_route(route_record)
        
        # 再淡入新组件
        if self.current_component:
            self.animate_in(self.current_component)
    
    def animate_out(self, component):
        # 实现淡出动画
        pass
    
    def animate_in(self, component):
        # 实现淡入动画
        pass
```

---

## 最佳实践

### 1. 使用命名路由

```python
# ❌ 不好：硬编码路径
router.push('/user/123/profile')

# ✅ 好：使用命名路由
router.push_by_name('user_profile', params={'id': '123'})
```

### 2. 集中管理路由配置

```python
# routes.py
from tiny_gui.core import Router

def create_router():
    router = Router()
    
    # 公共路由
    router.add_route('/home', HomePage, name='home')
    router.add_route('/about', AboutPage, name='about')
    router.add_route('/login', LoginPage, name='login')
    
    # 需要认证的路由
    router.add_route(
        '/dashboard', 
        DashboardPage, 
        name='dashboard',
        before_enter=auth_guard
    )
    router.add_route(
        '/user/:id', 
        UserProfilePage, 
        name='user_profile',
        before_enter=auth_guard
    )
    
    return router
```

### 3. 路由守卫复用

```python
# guards.py
def auth_guard(to_route, from_route):
    """认证守卫"""
    if to_route.config.meta.get('requires_auth'):
        if not is_authenticated():
            router.replace('/login')
            return False
    return True

def role_guard(roles):
    """角色守卫工厂"""
    def guard(to_route, from_route):
        if not user_has_role(roles):
            router.replace('/forbidden')
            return False
        return True
    return guard

# 使用
router.add_route(
    '/admin',
    AdminPage,
    before_enter=role_guard(['admin'])
)
```

### 4. 错误处理

```python
try:
    success = router.push('/some-page')
    if not success:
        print("导航失败，可能是守卫阻止")
except Exception as e:
    print(f"路由错误: {e}")
    router.push('/error')
```

### 5. 性能优化

```python
# 懒加载组件
def lazy_load_dashboard():
    from .pages import DashboardPage  # 延迟导入
    return DashboardPage

router.add_route('/dashboard', lazy_load_dashboard)
```

---

## 常见问题

### Q: 如何在组件中获取当前路由信息？

A: 通过注入的router实例获取：

```python
class MyPage(Column):
    def __init__(self, router=None, **kwargs):
        self.router = router
        current_route = router.get_current_route()
        params = current_route.params
        query = current_route.query
```

### Q: 如何阻止用户返回到某个页面？

A: 使用replace而不是push：

```python
# 登录后替换登录页，无法返回
router.replace('/dashboard')
```

### Q: 如何实现路由过渡动画？

A: 继承RouterView并重写update_route方法（见高级用法）。

### Q: 路由参数类型是什么？

A: 所有参数都是字符串类型，需要手动转换：

```python
user_id = int(route.params.get('id', '0'))
page = int(route.query.get('page', '1'))
```

### Q: 如何处理异步路由守卫？

A: 当前版本不支持异步守卫，可以在守卫中触发异步操作并立即返回True，在操作完成后手动导航：

```python
def async_auth_guard(to_route, from_route):
    # 立即返回，异步验证
    verify_token_async(lambda is_valid: 
        router.push('/dashboard') if is_valid else router.push('/login')
    )
    return False  # 暂时阻止，等待异步结果
```

---

## API 参考

### Router 类

```python
class Router:
    # 注册路由
    def add_route(path, component, name="", meta=None, 
                  before_enter=None, before_leave=None)
    
    # 导航方法
    def push(path, query=None) -> bool
    def replace(path, query=None) -> bool
    def back() -> bool
    def push_by_name(name, params=None, query=None) -> bool
    
    # 查询方法
    def get_current_route() -> Optional[RouteRecord]
    def get_current_component() -> Optional[Any]
    def can_go_back() -> bool
    
    # 回调
    def on_navigate(callback)
    
    # 其他
    def clear_history()
```

### RouteRecord 类

```python
@dataclass
class RouteRecord:
    path: str                      # 实际路径
    params: Dict[str, str]         # 路由参数
    query: Dict[str, str]          # 查询参数
    config: Optional[RouteConfig]  # 路由配置
```

### RouteConfig 类

```python
@dataclass
class RouteConfig:
    path: str                      # 路由路径
    component: Any                 # 组件
    name: str                      # 路由名称
    meta: Dict[str, Any]           # 元数据
    before_enter: Optional[Callable]  # 进入前守卫
    before_leave: Optional[Callable]  # 离开前守卫
```

---

## 总结

Tiny GUI 的路由系统提供了：

✅ **基础路由** - 简单直观的路径映射  
✅ **参数化路由** - 支持动态参数 `/user/:id`  
✅ **查询参数** - URL查询字符串支持  
✅ **命名路由** - 更安全易用的导航方式  
✅ **路由守卫** - 权限控制和数据验证  
✅ **历史记录** - push/back/replace导航  
✅ **灵活集成** - RouterView组件轻松嵌入  

开始构建多页面应用吧！🚀
