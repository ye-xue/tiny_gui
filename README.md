# Tiny GUI

> 基于 Element Plus 风格的现代化 Python GUI 框架  
> **版本：** 0.4.0 | **更新日期：** 2026-05-06

## ✨ 核心特性

- 🎨 **Element Plus 设计** - 现代化 UI 风格，美观大方
- 📐 **Flutter 风格布局** - 约束布局系统，逻辑像素自适应
- 🎯 **设计令牌体系** - 8 大令牌系统，100+ 设计变量，IDE 智能提示
- ⚡ **SolidJS 风格响应式** - 函数式 API，细粒度更新，自动依赖追踪
- 🔧 **响应式组件** - 直接传入 Signal getter，自动订阅和更新
- 🌱 **生命周期管理** - before_mount/on_mount/on_unmount，资源自动清理
- 🚀 **声明式开发** - ForEach、Show、Switch 等控制流组件
- 🎭 **主题切换** - 浅色/深色/自定义主题动态切换
- 🔌 **零耦合架构** - Window 不依赖具体组件，易于扩展
- 🖱️ **统一坐标系统** - WindowManager 自动转换鼠标坐标
- 📊 **Z 轴分层管理** - 统一的组件堆叠层级，渲染与事件一致
- 🧭 **路由系统** - 页面导航、参数传递、路由守卫、历史记录
- 🔄 **后台任务** - Web Worker 风格，后台执行耗时操作，结果安全回主线程

---

## 📑 目录

- [🚀 快速开始](#-快速开始)
- [📦 组件库](#-组件库)
- [🎨 主题系统](#-主题系统)
  - [设计令牌系统](#设计令牌系统)
  - [主题切换](#主题切换)
  - [Z 轴管理器](#z-轴管理器)
  - [组件类型枚举 (ComponentType)](#组件类型枚举-componenttype-)
  - [组件尺寸枚举 (ComponentSize)](#组件尺寸枚举-componentsize-)
- [⚡ 响应式系统](#-响应式系统)
  - [SolidJS 风格 API](#solidjs-风格-api)
  - [响应式组件](#响应式组件)
- [🌱 生命周期](#-生命周期)
- [🧭 路由系统](#-路由系统)
- [📚 API 参考](#-api-参考)
- [📂 项目结构](#-项目结构)

---

## 🚀 快速开始

### 安装

```bash
git clone <your-repo-url>
cd tiny_gui
pip install -e .
```

### 运行示例

```bash
# SolidJS 风格响应式示例（推荐）⭐
python examples/demo_solidjs_style.py

# 生命周期示例（推荐）
python examples/demo_lifecycle.py

# 路由系统示例（推荐）⭐
python examples/demo_router.py

# 按钮组件演示（包含滚动条测试）
python examples/demo_button.py

# 文本组件演示（支持多行、对齐、省略）
python examples/demo_text.py

# 输入框组件演示（支持验证、错误提示）
python examples/demo_input.py

# 控制流组件演示（If/Show/For/Switch）
python examples/demo_control_flow.py

# 后台任务演示（run_in_background）⭐
python examples/core/demo_background.py

# 快速测试
python examples/quick_test.py
```

### Hello World

```python
from tiny_gui.ui import Window, Text, Button, Column
from tiny_gui.theme import ComponentType

def on_click():
    print("按钮被点击！")

window = Window(
    title="Hello World",
    width=400,
    height=300,
    child=Column(
        children=[
            Text(text="欢迎使用 Tiny GUI！", font_size=18),
            Button(text="点击我", on_click=on_click, type=ComponentType.PRIMARY)
        ],
        spacing=20,
        padding=40
    )
)

window.run()
```

---

## 📦 组件库

### 展示组件 (display/)

| 组件 | 用途 | 示例 |
|------|------|------|
| Button | 按钮 | `Button(text="点击", type="primary")` |
| Text | 文本 | `Text(text="Hello", font_size=14)` |
| Tag | 标签 | `Tag(text="标签", type="success")` |
| Badge | 徽章 | `Badge(count=5)` |
| Avatar | 头像 | `Avatar(text="A", size=40)` |
| Divider | 分割线 | `Divider(text="标题")` |
| Progress | 进度条 | `Progress(value=50)` |

### 表单组件 (form/)

| 组件 | 用途 | 示例 |
|------|------|------|
| Input | 文本输入 | `Input(placeholder="请输入")` |
| Checkbox | 复选框 | `Checkbox(label="选项", checked=True)` |
| Radio | 单选框 | `Radio(label="选项", value="a")` |
| Slider | 滑块 | `Slider(value=50, on_change=func)` |
| Switch | 开关 | `Switch(checked=True)` |

### 布局组件 (layouts/)

| 组件 | 用途 | 示例 |
|------|------|------|
| Column | 垂直布局 | `Column(children=[...], spacing=10)` |
| Row | 水平布局 | `Row(children=[...], spacing=10)` |
| Container | 容器 | `Container(child=..., padding=10)` |
| Stack | 堆叠布局 | `Stack(children=[...])` |
| GridView | 网格布局 | `GridView(children=[...], columns=3)` |
| Wrap | 换行布局 | `Wrap(children=[...], spacing=10)` |
| ListView | 列表视图 | `ListView(children=[...])` |
| Center | 居中 | `Center(child=...)` |
| Align | 对齐 | `Align(child=..., alignment="center")` |
| Padding | 内边距 | `Padding(child=..., padding=20)` |
| SizedBox | 固定尺寸 | `SizedBox(width=100, height=50)` |
| Expanded | 扩展 | `Expanded(child=..., flex=1)` |

### 反馈组件 (feedback/)

| 组件 | 用途 | 示例 |
|------|------|------|
| Dialog | 对话框 | `Dialog(title="确认", content="...")` |
| Message | 消息提示 | `Message().success("成功")` |
| Notification | 通知 | `Notification().info("消息")` |
| Tooltip | 文字提示 | `Tooltip(target=btn, content="提示")` |
| Loading | 加载动画 | `Loading(loading=is_loading)` |

### 控制流组件

| 组件 | 用途 | 示例 |
|------|------|------|
| ForEach | 循环渲染 | `ForEach(data=list, builder=func)` |
| Conditional | 条件渲染 | `Conditional(condition=bool, child=...)` |
| SwitchCase | 多分支 | `SwitchCase(value=x, cases={...})` |

---

## 🎨 主题系统

### 设计令牌系统

Tiny GUI 采用完整的**设计令牌（Design Tokens）**体系，包含 8 大系统、100+ 设计变量。

```python
from tiny_gui.theme import DesignTokens

# 颜色系统（属性访问，有 IDE 提示）
DesignTokens.colors.primary           # 主色
DesignTokens.colors.success           # 成功色
DesignTokens.colors.text_primary      # 主要文本
DesignTokens.colors.bg_white          # 白色背景

# 字体系统
DesignTokens.typography.FONT_SIZE_BASE   # 14px
DesignTokens.typography.FONT_SIZE_LG     # 18px

# 间距系统（4px 网格）
DesignTokens.spacing.SPACING_2    # 8px
DesignTokens.spacing.SPACING_4    # 16px

# 圆角系统
DesignTokens.border_radius.RADIUS_SM   # 4px
DesignTokens.border_radius.RADIUS_MD   # 8px

# 尺寸系统
DesignTokens.size.HEIGHT_LARGE    # 40px
```

### 主题切换

```python
from tiny_gui.theme import theme_manager, toggle_dark_mode

# 切换主题
theme_manager.set_theme('light')    # 浅色主题
theme_manager.set_theme('dark')     # 深色主题
toggle_dark_mode()                   # 切换深色/浅色

# 创建自定义主题
custom_theme = theme_manager.create_custom_theme(
    name='my_theme',
    base_theme='light',
    overrides={'primary': '#FF5722'}
)
```

### Z 轴管理器

提供统一的组件堆叠层级管理，预定义 10 个标准层级：

```python
from tiny_gui.theme import DesignTokens

# Z-Index 层级（从低到高）
DesignTokens.z_index.Z_INDEX_BASE         # 2000 - 基础层级
DesignTokens.z_index.Z_INDEX_DROPDOWN     # 2100 - 下拉菜单
DesignTokens.z_index.Z_INDEX_MODAL        # 2400 - 模态框
DesignTokens.z_index.Z_INDEX_TOOLTIP      # 2600 - 文字提示
DesignTokens.z_index.Z_INDEX_NOTIFICATION # 2700 - 通知
DesignTokens.z_index.Z_INDEX_MESSAGE      # 2900 - 消息提示
```

**Message 多消息示例：**

```python
from tiny_gui.ui.feedback import Message

message = Message(max_count=5, duration=3000)

# 显示多条消息（自动排队）
message.success("操作成功！")     # y=20
message.warning("请注意！")       # y=104
message.error("发生错误！")       # y=188
```

### 组件类型枚举 (ComponentType) ⭐

使用 `ComponentType` 枚举来定义组件的类型，避免字符串拼写错误，提供更好的 IDE 支持。

```python
from tiny_gui.theme import ComponentType
from tiny_gui.ui import Button

# ✅ 推荐方式：直接使用 Enum
Button(text="确认", type=ComponentType.PRIMARY)
Button(text="取消", type=ComponentType.DEFAULT)
Button(text="删除", type=ComponentType.DANGER)

# ❌ 避免：使用字符串（容易拼写错误）
Button(text="确认", type="primay")  # 拼写错误！
```

**可用的组件类型：**

| 枚举值 | 说明 | 用途 |
|--------|------|------|
| `ComponentType.DEFAULT` | 默认类型 | 普通按钮、中性操作 |
| `ComponentType.PRIMARY` | 主要类型 | 主要操作、强调按钮 |
| `ComponentType.SUCCESS` | 成功类型 | 成功状态、确认操作 |
| `ComponentType.WARNING` | 警告类型 | 警告提示、谨慎操作 |
| `ComponentType.DANGER` | 危险类型 | 危险操作、删除按钮 |
| `ComponentType.INFO` | 信息类型 | 信息提示、辅助操作 |

**类型比较示例：**

```python
btn = Button(text="测试", type=ComponentType.DANGER)

# ✅ 直接使用 Enum 进行比较
if btn.button_type == ComponentType.DANGER:
    print("这是危险操作按钮，需要二次确认")
```

### 组件尺寸枚举 (ComponentSize) ⭐

使用 `ComponentSize` 枚举来定义组件的尺寸，确保尺寸一致性，避免硬编码。

```python
from tiny_gui.theme import ComponentSize
from tiny_gui.ui import Button

# ✅ 推荐方式：直接使用 Enum
Button(text="小按钮", size=ComponentSize.SMALL)
Button(text="默认按钮", size=ComponentSize.DEFAULT)
Button(text="大按钮", size=ComponentSize.LARGE)

# ❌ 避免：使用字符串（容易拼写错误）
Button(text="小按钮", size="smal")  # 拼写错误！
```

**可用的组件尺寸：**

| 枚举值 | 高度 | 字体大小 | 内边距 | 说明 |
|--------|------|----------|--------|------|
| `ComponentSize.SMALL` | 24px | 13px | 8px | 小尺寸，紧凑布局 |
| `ComponentSize.DEFAULT` | 32px | 14px | 12px | 默认尺寸，标准布局 |
| `ComponentSize.LARGE` | 40px | 16px | 16px | 大尺寸，突出显示 |

**尺寸配置基于设计令牌：**

```python
# 内部自动使用 DesignTokens 配置
size_config = {
    ComponentSize.SMALL: {
        'height': DesignTokens.size.HEIGHT_SMALL,    # 24px
        'font_size': DesignTokens.typography.FONT_SIZE_SM,  # 13px
        'padding_x': DesignTokens.spacing.SPACING_2   # 8px
    },
    ComponentSize.DEFAULT: {
        'height': DesignTokens.size.HEIGHT_DEFAULT,   # 32px
        'font_size': DesignTokens.typography.FONT_SIZE_BASE,  # 14px
        'padding_x': DesignTokens.spacing.SPACING_3   # 12px
    },
    ComponentSize.LARGE: {
        'height': DesignTokens.size.HEIGHT_LARGE,     # 40px
        'font_size': DesignTokens.typography.FONT_SIZE_MD,  # 16px
        'padding_x': DesignTokens.spacing.SPACING_4   # 16px
    }
}
```

**尺寸比较示例：**

```python
btn = Button(text="测试", size=ComponentSize.LARGE)

# ✅ 直接使用 Enum 进行比较
if btn.size == ComponentSize.LARGE:
    print("这是大尺寸按钮")
```

### Enum 使用优势

1. **类型安全**：编译时检查，避免运行时错误
2. **IDE 自动补全**：输入 `ComponentType.` 后自动提示所有可用选项
3. **防止拼写错误**：不需要记忆字符串，减少人为错误
4. **重构友好**：修改枚举名称会同步更新所有引用
5. **代码可读性**：`ComponentType.DANGER` 比 `'danger'` 更有语义
6. **内部存储一致**：组件内部也存储 Enum，方便比较和判断

### 最佳实践

```python
from tiny_gui.theme import ComponentType, ComponentSize
from tiny_gui.ui import Button

# ✅ 推荐：同时使用类型和尺寸 Enum
Button(
    text="确认删除",
    type=ComponentType.DANGER,
    size=ComponentSize.LARGE
)

# ✅ 推荐：在条件判断中使用 Enum
def get_button_style(btn):
    if btn.button_type == ComponentType.DANGER:
        return "danger-style"
    elif btn.button_type == ComponentType.PRIMARY:
        return "primary-style"
    else:
        return "default-style"

# ✅ 推荐：遍历所有类型创建按钮
for comp_type in ComponentType:
    Button(text=comp_type.name, type=comp_type)

# ❌ 避免：混合使用字符串和 Enum
Button(text="按钮", type="primary")  # 虽然兼容，但不推荐
```

---

## ⚡ 响应式系统

Tiny GUI 采用 **SolidJS 风格的响应式系统**，提供函数式 API、细粒度更新和自动依赖追踪。

### SolidJS 风格 API

#### create_signal - 创建响应式信号

```python
from tiny_gui import create_signal

# 创建信号（返回 getter, setter）
count, set_count = create_signal(0)
name, set_name = create_signal("Alice")

# 读取值（调用 getter）
print(count())  # 0
print(name())   # "Alice"

# 设置值（调用 setter）
set_count(10)
set_name("Bob")

# 使用 updater 函数
set_count(lambda c: c + 5)  # count() => 15
```

#### create_computed - 计算属性

```python
from tiny_gui import create_signal, create_computed

count, set_count = create_signal(5)

# ✅ 自动追踪依赖
double = create_computed(lambda: count() * 2)
message = create_computed(lambda: f"Count is {count()}")

print(double())    # 10
print(message())   # "Count is 5"

# 修改源信号，computed 自动更新
set_count(7)
print(double())    # 14
print(message())   # "Count is 7"
```

#### create_effect - 副作用管理

```python
from tiny_gui import create_signal, create_effect

count, set_count = create_signal(0)

# ✅ 自动追踪依赖的信号
# effect 会立即执行一次，并在依赖变化时重新执行
cleanup = create_effect(lambda: print(f"Count changed to: {count()}"))
# 输出: Count changed to: 0

set_count(1)  # 输出: Count changed to: 1
set_count(2)  # 输出: Count changed to: 2

# 清理 effect（停止监听）
cleanup()
set_count(3)  # 不会输出
```

#### 链式计算属性

```python
from tiny_gui import create_signal, create_computed

count, set_count = create_signal(2)

# ✅ 链式 computed，自动追踪多层依赖
double = create_computed(lambda: count() * 2)
quadruple = create_computed(lambda: double() * 2)

print(quadruple())  # 8

set_count(3)
print(quadruple())  # 12 (3 * 2 * 2)
```

### 响应式 UI

Tiny GUI 的组件**直接支持响应式属性**，只需将 Signal getter 传给组件即可：

```python
from tiny_gui import create_signal
from tiny_gui.ui import Window, Column, Text, Button

count, set_count = create_signal(0)

window = Window(
    title="Counter",
    width=400,
    height=300,
    children=[
        Column(
            padding=20,
            children=[
                # ✅ 响应式文本 - 直接传入 Signal getter
                Text(text=count, font_size=24),
                
                # ✅ 普通按钮
                Button(
                    text="+1",
                    on_click=lambda: set_count(count() + 1)
                )
            ]
        )
    ]
)

window.run()
```

#### 工作原理

1. **自动识别响应式属性**：
   - 组件在初始化时检测哪些属性传入了 callable（Signal/Computed getter）
   - 排除事件处理器（`on_*` 开头的属性）

2. **创建细粒度订阅**：
   - 为每个响应式属性创建独立的 effect
   - 数据变化时只更新对应的组件属性

3. **自动触发重绘**：
   - 属性更新时自动调用 `request_repaint()`
   - 布局相关属性更新时自动调用 `request_layout()`
   
   # Text 组件重写以处理缓存
   class Text(Component):
       def on_property_update(self, prop_name, old_value, new_value):
           if prop_name == 'text':
               self._measured_size = None  # 清除测量缓存
               self._lines = []
           super().on_property_update(prop_name, old_value, new_value)
   ```

#### 最佳实践

✅ **推荐使用响应式组件的情况**：
- 组件有响应式属性（Signal/Computed getter）
- 需要自动订阅数据变化

```python
# ✅ 推荐：直接传入 Signal getter，自动订阅
Column(
    children=[
        Text(text="Hello"),      # 静态文本
        SizedBox(height=10),     # 静态尺寸
        Text(text=count),        # ✅ 响应式文本，自动订阅
    ]
)
```

**详细文档：**
- [SolidJS 风格响应式示例](examples/demo_solidjs_style.py) ⭐
- [简单响应式示例](examples/demo_reactive_simple.py)

---

## 🌱 生命周期

Tiny GUI 提供三阶段生命周期管理：

```python
from tiny_gui.ui import Window, Column, Text
from tiny_gui.core import timer_manager

class TimerComponent(Text):
    def __init__(self, **kwargs):
        super().__init__(text="Timer: 0", **kwargs)
        self.counter = 0
        self._timer_id = None
    
    def before_mount(self):
        """挂载前：数据预加载、验证"""
        print("准备启动定时器...")
    
    def on_mount(self):
        """挂载后：启动定时器/建立连接"""
        def on_tick():
            self.counter += 1
            self.text = f"Timer: {self.counter}"
            self.request_repaint()
        
        self._timer_id = timer_manager.set_timer(on_tick, 1000)
    
    def on_unmount(self):
        """卸载前：清理资源"""
        if self._timer_id:
            timer_manager.kill_timer(self._timer_id)
            self._timer_id = None

window = Window(
    title="生命周期示例",
    child=TimerComponent()
)
window.run()  # 自动调用 mount/cleanup
```

**生命周期顺序：**

```
mount() 被调用
   ↓
before_mount() - 数据预加载、验证
   ↓
_is_mounted = True
   ↓
on_mount() - 启动定时器、建立连接
   ↓
组件运行中...
   ↓
cleanup() 被调用
   ↓
on_unmount() - 清理资源
   ↓
响应式订阅取消
```

**详细文档：**
- [生命周期管理完整指南](docs/GUIDE_lifecycle.md)
- [完整示例代码](examples/demo_lifecycle.py) ⭐

---

## 🧭 路由系统

Tiny GUI 提供完整的路由系统，支持多页面应用的导航管理。

### 基础用法

```python
from tiny_gui.core import Router
from tiny_gui.ui import RouterView, Window, Column, Text, Button

# 1. 创建路由器
router = Router()

# 2. 定义页面组件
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

# 3. 注册路由
router.add_route('/', HomePage)
router.add_route('/about', AboutPage)

# 4. 创建路由视图
router_view = RouterView(router)

# 5. 设置导航回调
def on_navigate(route_record):
    router_view.update_route(route_record)

router.on_navigate(on_navigate)

# 6. 导航到初始页面
router.push('/')

# 7. 创建窗口并运行
window = Window(
    title="路由示例",
    width=800,
    height=600,
    child=router_view
)

window.run()
```

### 参数化路由

```python
# 注册带参数的路由
router.add_route('/user/:id', UserProfilePage)

# 导航时传递参数
router.push('/user/123')

# 在组件中获取参数
class UserProfilePage(Column):
    def __init__(self, id=None, router=None, **kwargs):
        self.user_id = id  # 从路由参数获取
        # ...
```

### 查询参数

```python
# 带查询参数导航
router.push('/search?q=python&page=2')

# 在组件中获取查询参数
current_route = router.get_current_route()
search_query = current_route.query.get('q', '')
page = current_route.query.get('page', '1')
```

### 路由守卫

```python
# 定义守卫函数
def auth_guard(route_record, from_route):
    """检查用户是否已登录"""
    if not is_user_logged_in():
        router.push('/login')
        return False  # 阻止导航
    return True  # 允许导航

# 注册带守卫的路由
router.add_route(
    '/dashboard',
    DashboardPage,
    before_enter=auth_guard  # 进入前守卫
)
```

### 命名路由

```python
# 注册命名路由
router.add_route('/user/:id', UserProfilePage, name='user_profile')

# 通过名称导航（推荐）
router.push_by_name('user_profile', params={'id': '123'})
```

### 导航方法

```python
# push - 推入新路由（添加到历史记录）
router.push('/home')

# replace - 替换当前路由（不添加到历史记录）
router.replace('/login')

# back - 返回上一页
router.back()

# 检查是否可以返回
if router.can_go_back():
    router.back()
```

**详细文档：**
- [路由系统完整指南](docs/GUIDE_router.md)
- [路由系统速查表](docs/CHEATSHEET_router.md)
- [完整示例代码](examples/demo_router.py) ⭐

---

## 📚 API 参考

### 核心类

#### Component（组件基类）

```python
class Component:
    # 布局
    def get_preferred_size(self) -> Tuple[int, int]: ...
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]: ...
    
    # 渲染
    def render(self, context: IGraphicsContext): ...
    
    # 事件
    def handle_event(self, event: Event) -> bool: ...
    def on(self, event_type: EventType, callback: Callable): ...
    
    # 生命周期
    def before_mount(self): ...
    def on_mount(self): ...
    def on_unmount(self): ...
    
    # 请求更新
    def request_layout(self): ...      # 重新布局 + 重绘
    def request_repaint(self): ...     # 仅重绘
```

#### Window（窗口）

```python
window = Window(
    title="标题",
    width=800,
    height=600,
    child=Column(...)  # 或 children=[...]
)
window.run()  # 启动应用

# 关闭窗口并清理资源
window.close()  # 手动关闭窗口，清理所有相关资源
```

**Window.close() 方法功能：**
- 触发组件卸载生命周期 (`unmount`)
- 清理动画管理器、焦点管理器等内部资源
- 停止事件循环和定时器
- 销毁窗口句柄
- 释放渲染器资源

**注意：** 点击窗口标题栏的关闭按钮（X）也会自动调用 `close()` 方法，确保资源被正确清理。

#### BoxConstraints（布局约束）

```python
# 创建约束
constraints = BoxConstraints(
    min_width=0, max_width=800,
    min_height=0, max_height=600
)

# 便捷方法
BoxConstraints.tight(100, 50)   # 严格约束
BoxConstraints.loose(100, 50)   # 宽松约束
BoxConstraints.expand()          # 无限扩展
```

### 主题 API

```python
from tiny_gui.theme import DesignTokens, theme_manager

# 获取设计令牌
color = DesignTokens.colors.primary
font_size = DesignTokens.typography.FONT_SIZE_BASE
spacing = DesignTokens.spacing.SPACING_2
radius = DesignTokens.border_radius.RADIUS_MD

# 主题管理
theme_manager.set_theme('dark')
toggle_dark_mode()
```

### 响应式 API

```python
from tiny_gui import create_signal, create_computed, create_effect

# 创建信号（返回 getter, setter）
count, set_count = create_signal(0)

# 读取值
current = count()

# 设置值
set_count(10)
set_count(lambda c: c + 5)  # updater 函数

# 计算属性（自动追踪依赖）
double = create_computed(lambda: count() * 2)

# 副作用（自动追踪依赖）
cleanup = create_effect(lambda: print(count()))

# 响应式 UI - 直接传入 Signal getter
window = Window(
    title="App",
    children=[
        Text(text=count)  # 自动订阅响应式属性
    ]
)
```

### 后台任务 API

```python
from tiny_gui import run_in_background, BackgroundTask, TaskPriority

# 基本用法：后台执行耗时操作，结果回主线程
run_in_background(
    fn=lambda: fetch_data_from_api(),
    on_complete=lambda data: update_ui(data)
)

# 带错误处理
run_in_background(
    fn=lambda: requests.get(url).json(),
    on_complete=lambda data: show_data(data),
    on_error=lambda e: show_error(str(e))
)

# 支持取消
def long_task(task):
    results = []
    for item in large_list:
        if task.is_cancelled():
            return None
        results.append(process(item))
    return results

task = run_in_background(
    fn=lambda t: long_task(t),
    on_complete=lambda r: update_ui(r),
    pass_task=True
)
task.cancel()  # 请求取消

# 多窗口场景：指定事件循环
run_in_background(
    fn=fetch_data,
    on_complete=update_ui,
    event_loop=self.event_loop
)

# 指定优先级
run_in_background(
    fn=lambda: preload_data(),
    on_complete=lambda d: cache_data(d),
    priority=TaskPriority.LOW
)
```

---

## 📂 项目结构

```
tiny_gui/
├── src/tiny_gui/
│   ├── core/              # 核心模块
│   │   ├── reactive.py           # SolidJS 风格响应式系统 ⭐
│   │   ├── background.py          # 后台任务管理 ⭐
│   │   ├── router.py             # 路由系统
│   │   ├── timer_manager.py      # 定时器管理
│   │   └── zindex.py             # Z 轴管理
│   ├── platform/          # 平台适配层
│   │   ├── gdiplus_renderer.py  # GDI+ 渲染器 ⭐
│   │   └── windows_window_manager.py
│   ├── theme/             # 主题系统
│   │   ├── tokens.py      # 设计令牌
│   │   └── manager.py     # 主题管理器
│   └── ui/                # UI 组件
│       ├── display/       # 展示组件
│       ├── form/          # 表单组件
│       ├── layouts/       # 布局组件
│       ├── feedback/      # 反馈组件
│       └── router_view.py # 路由视图组件
├── examples/              # 示例代码
│   ├── demo_solidjs_style.py  # SolidJS 响应式示例 ⭐
│   ├── demo_background.py     # 后台任务示例 ⭐
│   ├── demo_reactive_simple.py # 简单响应式示例
│   ├── demo_router.py         # 路由系统完整示例 ⭐
│   ├── demo_lifecycle.py      # 生命周期示例
│   └── demo_reactive.py       # 旧版响应式示例（兼容）
├── docs/                  # 文档
│   ├── GUIDE_*.md         # 完整指南（详细教程）
│   └── CHEATSHEET_*.md    # 速查表（快速参考）
└── tests/                 # 单元测试
```

### 📚 文档命名规范

Tiny GUI 采用**类型前缀 + 主题名称**的文档命名规范，便于快速识别文档类型：

#### 文档类型前缀

| 前缀 | 用途 | 示例 |
|------|------|------|
| `GUIDE_` | 完整指南 - 详细的教程和说明 | `GUIDE_reactive.md` |
| `CHEATSHEET_` | 速查表 - 快速参考和常用 API | `CHEATSHEET_reactive.md` |
| `API_` | API 参考 - 完整的接口文档（预留） | `API_components.md` |
| `TUTORIAL_` | 入门教程 - 逐步学习指南（预留） | `TUTORIAL_getting_started.md` |

#### 命名规则

1. **使用前缀分类** - 相同类型的文档排在一起，便于查找
2. **主题名称小写** - 使用小写字母和下划线（如 `reactive`、`lifecycle`）
3. **保持简洁** - 文件名清晰表达内容，避免冗余
4. **统一格式** - 所有文档使用 `.md` 扩展名

#### 示例

```
docs/
├── GUIDE_reactive.md          # 响应式系统完整指南
├── CHEATSHEET_reactive.md     # 响应式系统速查表
├── GUIDE_lifecycle.md         # 生命周期管理完整指南
├── GUIDE_router.md            # 路由系统完整指南 ⭐
├── CHEATSHEET_router.md       # 路由系统速查表 ⭐
└── GUIDE_zindex.md            # Z 轴管理完整指南
```

**优势：**
- ✅ 一眼识别文档类型（完整指南 vs 速查表）
- ✅ 相同类型的文件自动分组
- ✅ 易于扩展新的文档类型
- ✅ 符合 Python 项目命名规范

---

## 🎯 总结

Tiny GUI 采用现代化的架构设计：

1. **主题系统** - Element Plus 风格，完整的设计令牌体系
2. **布局系统** - Flutter 风格约束布局，逻辑像素
3. **渲染系统** - 三层架构，自动 DPI 缩放
4. **事件系统** - 冒泡机制，逻辑像素坐标
5. **响应式系统** - SolidJS 风格函数式 API，细粒度更新 ⭐
6. **响应式组件** - 直接传入 Signal getter，自动订阅和更新 ⭐
7. **生命周期** - 三阶段管理，资源自动清理
8. **路由系统** - 页面导航、参数传递、路由守卫、历史记录
9. **后台任务** - Web Worker 风格后台执行，结果安全回主线程

**核心优势：**
- ✅ **模块化** - 清晰的目录结构，职责分离
- ✅ **可扩展** - 添加新组件无需修改 Window
- ✅ **易维护** - 零耦合架构，组件自治
- ✅ **高性能** - Flutter 风格单次遍历布局，双缓冲渲染
- ✅ **类型安全** - 完整的类型提示，IDE 智能提示
- ✅ **现代 API** - SolidJS 风格响应式，简洁直观的组件用法

---

> 💡 **开发者？** 查看 [AGENTS.md](AGENTS.md) 了解架构原则、开发规范和贡献指南。
