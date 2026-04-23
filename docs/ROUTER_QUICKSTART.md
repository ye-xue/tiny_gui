# 路由系统快速入门

## 🚀 5分钟快速上手

### 1. 导入模块

```python
from tiny_gui.core import Router
from tiny_gui.ui import RouterView, Window, Column, Text, Button
```

### 2. 创建页面组件

```python
class HomePage(Column):
    def __init__(self, router=None, **kwargs):
        super().__init__(
            children=[
                Text(text="首页", font_size=24),
                Button(text="去关于页", on_click=lambda: router.push('/about'))
            ],
            spacing=20,
            padding=40
        )

class AboutPage(Column):
    def __init__(self, router=None, **kwargs):
        super().__init__(
            children=[
                Text(text="关于页面", font_size=24),
                Button(text="返回首页", on_click=lambda: router.back())
            ],
            spacing=20,
            padding=40
        )
```

### 3. 配置路由

```python
# 创建路由器
router = Router()

# 注册路由
router.add_route('/', HomePage)
router.add_route('/about', AboutPage)
```

### 4. 创建路由视图

```python
# 创建路由视图组件
router_view = RouterView(router)

# 设置导航回调
def on_navigate(route_record):
    router_view.update_route(route_record)

router.on_navigate(on_navigate)
```

### 5. 启动应用

```python
# 导航到初始页面
router.push('/')

# 创建窗口并运行
window = Window(
    title="我的应用",
    width=800,
    height=600,
    child=router_view
)

window.run()
```

---

## 📖 常用功能

### 参数化路由

```python
# 注册
router.add_route('/user/:id', UserProfilePage)

# 导航
router.push('/user/123')

# 获取参数
class UserProfilePage(Column):
    def __init__(self, id=None, **kwargs):
        self.user_id = id  # '123'
```

### 查询参数

```python
# 导航
router.push('/search?q=python&page=2')

# 获取参数
route = router.get_current_route()
query = route.query.get('q', '')  # 'python'
page = route.query.get('page', '1')  # '2'
```

### 路由守卫

```python
def auth_guard(route, from_route):
    if not is_logged_in():
        router.push('/login')
        return False
    return True

router.add_route('/dashboard', DashboardPage, before_enter=auth_guard)
```

### 命名路由

```python
# 注册
router.add_route('/user/:id', UserProfilePage, name='user_profile')

# 导航
router.push_by_name('user_profile', params={'id': '123'})
```

---

## 🎯 下一步

- 📚 阅读 [完整指南](GUIDE_router.md)
- 📋 查看 [速查表](CHEATSHEET_router.md)
- 💻 运行 [完整示例](../examples/demo_router.py)
- 🧪 查看 [测试代码](../tests/test_router.py)

---

## ❓ 常见问题

**Q: 如何在组件中获取当前路由？**
```python
current_route = router.get_current_route()
params = current_route.params
query = current_route.query
```

**Q: 如何阻止用户返回？**
```python
# 使用 replace 而不是 push
router.replace('/dashboard')  # 不添加到历史
```

**Q: 如何实现404页面？**
```python
# 检查路由是否匹配
if not router.push('/unknown'):
    router.push('/404')
```

---

祝你使用愉快！🎉
