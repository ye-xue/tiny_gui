# GUI框架

> 基于Element Plus风格的现代化Python GUI框架

> **版本：** 0.2.0  
> **更新日期：** 2026-04-22  
> **设计风格：** Element Plus风格  
> **DPI架构：** Flutter风格（逻辑像素）
> **主题系统：** 完整的设计令牌体系（Design Tokens）
> **架构特性：** 组件自治、零耦合、模块化
> **新增功能：** 响应式系统(Signal/Computed)、生命周期管理(before_mount/on_mount/on_unmount)

---

## ✨ 核心特性

- 🎨 **Element Plus设计** - 现代化的UI风格，美观大方
- 📐 **Flutter风格布局** - 约束布局系统，逻辑像素自适应
- 🎯 **设计令牌体系** - 8大令牌系统，100+设计变量，支持IDE智能提示
- 🔄 **响应式数据** - Signal类型安全支持，数据驱动UI更新
- 🌱 **生命周期管理** - before_mount/on_mount/on_unmount，资源自动清理
- 🚀 **声明式开发** - ForEach、Conditional等控制流组件
- 🎭 **主题切换** - 浅色/深色/自定义主题动态切换
- 🔌 **零耦合架构** - Window不依赖具体组件，易于扩展
- 🖱️ **统一坐标系统** - WindowManager自动转换鼠标坐标，组件直接使用
- 📊 **Z轴分层管理** - 统一的组件堆叠层级，渲染与事件一致

---

## 🏛️ 架构原则

### 1. 平台无关性原则 ⭐⭐⭐

**核心规则：组件中不应该包含任何平台相关代码**

```python
# ❌ 错误：组件直接调用平台API
class MyComponent(Component):
    def update(self):
        import ctypes
        user32 = ctypes.windll.user32
        user32.InvalidateRect(hwnd, None, False)  # Windows API

# ✅ 正确：使用抽象接口
class MyComponent(Component):
    def update(self):
        self._trigger_repaint()  # 通过renderer抽象接口
```

**实现方式：**
- 组件层 → 调用 `self.renderer.invalidate(hwnd, rect)`
- 抽象层 → `IRenderer.invalidate()` 定义接口
- 平台层 → `WindowsRenderer` / `MacOSRenderer` / `LinuxRenderer` 实现

**优势：**
- ✅ 组件可以在任何平台运行
- ✅ 添加新平台只需实现IRenderer接口
- ✅ 职责清晰，易于测试和维护

---

### 2. 职责分离原则

**组件负责布局，渲染器负责绘制**

```python
# ✅ 组件计算文本位置
text_width, text_height = context.measure_text(text, font)
text_x = self.x + (self.width - text_width) / 2
text_y = self.y + (self.height - text_height) / 2
text_rect = Rect(text_x, text_y, text_width, text_height)

# ✅ 渲染器只负责绘制
context.draw_text(text, text_rect, font, color)
```

**关键点：**
- 组件测量文本并计算精确位置
- 渲染器接收已计算的rect，直接绘制
- `draw_text`没有align_center参数，由组件控制对齐

---

### 3. 逻辑像素架构

**所有坐标和尺寸使用逻辑像素，渲染层自动转换**

```python
# ✅ 组件使用逻辑像素
rect = Rect(10.5, 20.3, 100.7, 30.2)  # 浮点数
font = Font(size=14)  # 逻辑像素

# ✅ 渲染层转换为物理像素
def _scale(self, value: float) -> int:
    return int(value * self.dpi_scale)
```

**优势：**
- 组件代码简洁，不需要关心DPI
- 自动适配不同分辨率屏幕
- 支持浮点数，保持精度

---

### 4. 组件自治原则

**Window不管理组件的生命周期和状态**

```python
# ✅ 组件自己管理定时器
class Loading(Component):
    def start_animation(self):
        self._timer_id = wm.set_timer(hwnd, timer_id, 17)
    
    def on_timer(self, timer_id):
        if timer_id == self._timer_id:
            self.update_animation()
            self._trigger_repaint()
```

**特点：**
- 组件自己启动/停止定时器
- 组件自己处理事件
- Window只负责转发消息

---

### 5. Z轴分层渲染原则 ⭐⭐⭐

**核心规则：渲染顺序和事件查找顺序必须一致，都按照Z-Index层级排序**

```python
# ✅ Window的render()和find_component_at()使用相同逻辑
sorted_children = self.zindex_manager.get_sorted_components()
unregistered_children = [
    child for child in self.all_children 
    if child.visible and child not in self.zindex_manager._component_layers
]
render_list = unregistered_children + sorted_children

# 渲染时从前往后（底层先渲染）
for child in render_list:
    child.render(context)

# 事件查找时从后往前（顶层优先）
for child in reversed(render_list):
    result = child.find_component_at(child_x, child_y)
    if result:
        return result
```

**关键点：**
- 未注册组件在基础层级（z=0）
- 已注册组件按Z-Index排序
- 渲染和事件使用相同的组件列表和排序
- 确保视觉层级和交互层级一致

**优势：**
- ✅ Message等反馈组件始终在最顶层
- ✅ 消息区域阻挡下方按钮点击（符合直觉）
- ✅ 多消息自动排队和重排
- ✅ 支持10个预定义层级

---

### 6. 鼠标事件坐标系统 ⭐⭐⭐

**核心规则：组件接收到的鼠标坐标已经是相对于自身的逻辑像素，禁止再次转换**

```python
# ❌ 错误：重复转换坐标
def _handle_mouse_down(self, event):
    if hasattr(event, 'mouse') and event.mouse:
        abs_x, abs_y = self.get_absolute_position()
        rel_x = event.mouse.x - abs_x  # ❌ 重复转换！
        rel_y = event.mouse.y - abs_y
        
        if self.contains_point(rel_x, rel_y):
            # 处理点击...

# ✅ 正确：直接使用相对坐标
def _handle_mouse_down(self, event):
    if hasattr(event, 'mouse') and event.mouse:
        rel_x = event.mouse.x  # ✅ 已经是相对坐标
        rel_y = event.mouse.y
        
        if self.contains_point(rel_x, rel_y):
            # 处理点击...
```

**坐标转换流程：**

```
Windows物理像素 (WM_LBUTTONDOWN)
    ↓ DPI转换 (WindowsRenderer._scale)
逻辑像素（相对于窗口）
    ↓ 坐标转换 (WindowManager._find_target_component)
逻辑像素（相对于目标组件） ← event.mouse.x/y
    ↓ 直接使用（组件事件处理）
rel_x = event.mouse.x  ✅ 正确
```

**为什么不能重复转换？**

1. **WindowManager统一负责坐标转换**
   - 在 `windows_window_manager.py` 中，事件分发前已经调用 `get_absolute_position()`
   - 将鼠标坐标转换为相对于目标组件的坐标
   - 确保所有组件接收到一致的坐标系

2. **重复转换导致坐标错误**
   - 如果组件再次减去绝对位置，坐标会被转换两次
   - 计算出的相对坐标经常是负数
   - `contains_point()` 检查失败，点击无法识别

3. **保持架构一致性**
   - WindowManager是唯一的坐标转换点
   - 组件层不应该关心坐标系统的细节
   - 简化组件开发，降低出错概率

**适用场景：**
- 所有接收鼠标事件的组件（Button, Text, Input, Checkbox, Radio, Slider, Switch等）
- 特别是嵌套在Container、Column、Row、ListView等布局组件中的子组件
- `_handle_mouse_down`, `_handle_mouse_up`, `_handle_mouse_move` 等所有鼠标事件处理方法

**历史教训：**

> 曾经有7个组件（Button, Text, Input, Checkbox, Radio, Slider, Switch）都存在重复转换的问题，导致点击检测失败。修复后建立了这个设计原则，确保后续开发不再犯同样的错误。

---

### 7. 设计令牌优先

**所有样式使用DesignTokens统一属性访问接口，避免硬编码和字符串查找**

```python
# ❌ 错误：硬编码颜色
bg_color = Color.from_rgb(64, 158, 255)

# ❌ 错误：字符串查找（已废弃）
from tiny_gui.theme import get_color
bg_color_hex = get_color('primary')

# ✅ 正确：使用DesignTokens统一属性访问（有IDE提示）
from tiny_gui.theme import DesignTokens
bg_color_hex = DesignTokens.colors.primary  # 动态令牌，支持主题切换
font_size = DesignTokens.typography.FONT_SIZE_BASE  # 静态令牌，固定值
spacing = DesignTokens.spacing.SPACING_2  # 静态令牌，固定值
bg_color_rgb = DesignTokens.colors.to_rgb(bg_color_hex)
bg_color = Color.from_tuple(bg_color_rgb)
```

**统一接口特性：**
- 🎯 **一致的访问方式** - 所有令牌都使用 `DesignTokens.xxx.yyy` 属性访问
- 🔄 **动态令牌** - `DesignTokens.colors` 支持主题切换，自动返回当前主题的颜色
- 📦 **静态令牌** - `DesignTokens.typography`, `spacing`, `border_radius` 等为固定值
- 💡 **IDE智能提示** - 输入 `DesignTokens.colors.` 后IDE会列出所有可用属性
- 🔒 **类型安全** - 拼写错误会在编码时发现，而不是运行时

**可用的令牌：**
- `DesignTokens.colors` - 颜色系统（属性访问，有IDE提示）
  - `DesignTokens.colors.primary` - 主色
  - `DesignTokens.colors.success` - 成功色
  - `DesignTokens.colors.warning` - 警告色
  - `DesignTokens.colors.danger` - 危险色
  - `DesignTokens.colors.info` - 信息色
  - `DesignTokens.colors.text_primary` - 主要文本颜色
  - `DesignTokens.colors.text_regular` - 常规文本颜色
  - `DesignTokens.colors.bg_white` - 白色背景
  - `DesignTokens.colors.bg_page` - 页面背景
  - `DesignTokens.colors.border_base` - 基础边框颜色
  - `DesignTokens.colors.white` - 纯白色
- `DesignTokens.typography` - 字体系统
  - `DesignTokens.typography.FONT_SIZE_BASE` - 基础字体大小 (14px)
  - `DesignTokens.typography.FONT_SIZE_LG` - 大字体 (18px)
- `DesignTokens.spacing` - 间距系统
  - `DesignTokens.spacing.SPACING_2` - 小间距 (8px)
  - `DesignTokens.spacing.SPACING_4` - 大间距 (16px)
- `DesignTokens.border_radius` - 圆角系统
  - `DesignTokens.border_radius.RADIUS_SM` - 小圆角 (4px)
  - `DesignTokens.border_radius.RADIUS_MD` - 中圆角 (8px)
- `DesignTokens.size` - 尺寸系统
  - `DesignTokens.size.HEIGHT_LARGE` - 大高度 (40px)

---

---

## 🚀 快速开始

### 安装

```bash
# 克隆项目
git clone <your-repo-url>
cd python_test

# 安装依赖
pipenv install
# 或
pip install -r requirements.txt
```

### 运行示例

```bash
# 运行完整组件演示
python examples/demo_all_components.py

# 运行响应式系统示例（推荐学习）
python examples/demo_reactive.py

# 运行组件生命周期示例（推荐学习）
python examples/demo_lifecycle.py

# 快速测试
python examples/quick_test.py
```

**示例说明：**
- `demo_all_components.py` - 展示所有UI组件的用法
- `demo_reactive.py` - 完整的响应式系统示例（Signal、Computed、Effect、StateManager）
- `quick_test.py` - 快速测试框架基本功能

创建一个简单的窗口：

```python
from tiny_gui.ui import Window, Text, Button, Column

def on_click():
    print("按钮被点击！")

# 创建窗口
window = Window(
    title="Hello World",
    width=400,
    height=300,
    child=Column(
        children=[
            Text(text="欢迎使用GUI框架！", font_size=18),
            Button(text="点击我", on_click=on_click, type="primary")
        ],
        spacing=20,
        padding=40
    )
)

# 运行应用
window.run()
```

**运行效果：**
- 显示一个400x300的窗口
- 标题为"Hello World"
- 包含文本和按钮
- 点击按钮会在控制台输出消息

### 5分钟上手指南

#### 1. 理解核心概念

```python
# Component - 所有组件的基类
# Window - 顶层窗口容器
# Layouts - 布局组件（Column, Row, Container等）
# Display - 展示组件（Button, Text, Tag等）
# Form - 表单组件（Input, Checkbox等）
```

#### 2. 使用布局组件

```python
from tiny_gui.ui import Column, Row, Container, Text

# Column - 垂直排列
vertical = Column(
    children=[
        Text(text="第一行"),
        Text(text="第二行")
    ],
    spacing=10  # 间距
)

# Row - 水平排列
horizontal = Row(
    children=[
        Text(text="左"),
        Text(text="右")
    ],
    spacing=10
)

# Container - 容器
container = Container(
    child=Text(text="内容"),
    padding=20,
    bg_color="#f5f5f5"
)
```

#### 3. 使用主题系统

```python
from tiny_gui.theme import DesignTokens, ThemeManager

# 获取颜色（新方式 - 推荐，有IDE提示）
primary_color = DesignTokens.colors.primary  # '#409EFF'
text_color = DesignTokens.colors.text_primary

# 获取字体大小
font_size = DesignTokens.typography.FONT_SIZE_BASE  # 14
spacing = DesignTokens.spacing.SPACING_2  # 8

# 切换主题
ThemeManager.set_theme('dark')  # 切换到深色主题
ThemeManager.set_theme('light')  # 切换到浅色主题
```

#### 4. 响应式数据

```python
from tiny_gui.core import Signal, Computed
from tiny_gui.ui import Text, Button, Column

# 创建响应式状态（类型安全）
count = Signal[int](0)
double_count = Computed(lambda: count.value * 2)

# UI会自动更新
def increment():
    count.value += 1  # 自动触发重绘
    print(f"Count: {count.value}, Double: {double_count.value}")

window = Window(
    title="响应式示例",
    child=Column(
        children=[
            Text(text=Computed(lambda: f"计数: {count.value}")),  # 响应式文本
            Text(text=double_count),  # 自动计算
            Button(text="增加", on_click=increment)
        ]
    )
)
```

**核心特性：**
- ✅ **类型安全** - `Signal[int](0)` 提供完整的IDE类型提示
- ✅ **计算属性** - `Computed` 自动追踪依赖并缓存结果
- ✅ **副作用管理** - `effect()` 自动追踪依赖的信号
- ✅ **批量更新** - `StateManager.batch()` 合并多次更新为一次通知
- ✅ **统一接口** - `ReactiveValue` 抽象基类，Signal和Computed都继承它
- ✅ **简化类型标注** - 组件参数使用 `Union[str, ReactiveValue]`

**响应式架构：**
```python
# ReactiveValue 抽象基类（统一接口）
class ReactiveValue(ABC, Generic[T]):
    @property
    @abstractmethod
    def value(self) -> T: ...
    
    @abstractmethod
    def subscribe(self, callback) -> Callable[[], None]: ...

# Signal - 可写的响应式状态
class Signal(ReactiveValue[T]):
    count = Signal[int](0)
    count.value = 10  # 可写

# Computed - 只读的计算属性
class Computed(ReactiveValue[T]):
    double = Computed(lambda: count.value * 2)
    # double.value = 20  # 只读，不能赋值
```

**组件中的使用：**
```python
from typing import Union
from tiny_gui.core import ReactiveValue

class Text(Component):
    def __init__(
        self,
        text: Union[str, ReactiveValue] = "",  # 统一类型标注
        ...
    ):
        # 统一的类型检查
        if isinstance(text, ReactiveValue):
            self.subscribe_reactive(text, lambda v: self._trigger_repaint())
```

详细文档请查看：
- [响应式系统使用指南](docs/reactive_guide.md)
- [快速参考卡片](docs/REACTIVE_CHEATSHEET.md)
- [完整示例代码](examples/demo_reactive.py) ⭐
- [Signal示例](examples/demo_signal.py) - 类型安全演示

**⚠️ 重要提示：**
```python
# ❌ 错误：直接使用lambda（不支持）
Text(text=lambda: f"Count: {count.value}")

# ✅ 正确：使用Computed包装
Text(text=Computed(lambda: f"Count: {count.value}"))

# ✅ 或者：直接使用Signal
Text(text=count)
```

#### 5. 组件生命周期

tiny_gui提供三阶段生命周期管理，帮助你更好地管理组件资源和副作用：

```python
from tiny_gui.ui import Window, Column, Text
from tiny_gui.core import Signal, timer_manager

class TimerComponent(Text):
    """定时器组件示例"""
    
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
            self._trigger_repaint()
            
            if self._is_mounted:
                self._timer_id = timer_manager.set_timer(on_tick, 1000)
        
        self._timer_id = timer_manager.set_timer(on_tick, 1000)
    
    def on_unmount(self):
        """卸载前：清理资源"""
        if self._timer_id:
            timer_manager.kill_timer(self._timer_id)
            self._timer_id = None

window = Window(
    title="生命周期示例",
    children=[TimerComponent()]
)
window.run()  # 自动调用 mount/cleanup
```

**生命周期顺序：**
```
mount() 被调用
   ↓
before_mount() - 数据预加载、验证、初始化
   ↓
_is_mounted = True
   ↓
on_mount() - 启动定时器、建立连接等副作用
   ↓
递归挂载子组件
   ↓
组件运行中...
   ↓
cleanup() 被调用
   ↓
递归卸载子组件
   ↓
on_unmount() - 清理副作用
   ↓
响应式订阅取消
   ↓
动画/定时器停止
```

**优势：**
- ✅ 自动资源清理，防止内存泄漏
- ✅ 清晰的职责分离（准备/启动/清理）
- ✅ 支持异步初始化（before_mount中启动异步任务）
- ✅ 递归处理组件树，无需手动管理

详细文档请查看：
- [生命周期管理指南](docs/lifecycle.md)
- [完整示例代码](examples/demo_lifecycle.py) ⭐
- [单元测试](tests/test_before_mount.py)

---

## 📋 目录

1. [主题系统](#1-主题系统)
2. [布局计算](#2-布局计算)
3. [渲染机制](#3-渲染机制)
4. [事件系统](#4-事件系统)
5. [路由系统](#5-路由系统)
6. [组件开发指南](#6-组件开发指南)

---

## 📦 组件库速查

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

### 控制流组件 (control_flow.py)

| 组件 | 用途 | 示例 |
|------|------|------|
| ForEach | 循环渲染 | `ForEach(data=list, builder=func)` |
| Conditional | 条件渲染 | `Conditional(condition=bool, child=...)` |
| SwitchCase | 多分支 | `SwitchCase(value=x, cases={...})` |

### 其他组件

| 组件 | 文件 | 用途 |
|------|------|------|
| Window | window.py | 顶层窗口 |
| RouterView | router_view.py | 路由视图 |
| Scrollbar | scrollbar.py | 滚动条 |

---

## 1. 主题系统

### 1.1 设计理念

采用**Element Plus风格**的设计规范，使用完整的**设计令牌（Design Tokens）**体系。

**核心原则：**
- ✅ **系统化设计** - 8大令牌系统，100+个设计变量
- ✅ **先定义后使用** - 所有样式在`gui/theme/tokens.py`中统一定义
- ✅ **主题切换** - 支持浅色/深色/自定义主题的动态切换
- ✅ **灵活配置** - 组件参数默认为None，自动使用主题配置
- ✅ **显示属性统一** - 颜色、字体、间距、圆角、尺寸全部使用主题配置

### 1.2 主题文件结构

```
gui/theme/
├── __init__.py              # 导出模块
├── tokens.py                # 设计令牌系统 ⭐
├── manager.py               # 主题管理器 ⭐
└── styles.py                # 样式导入入口
```

### 1.3 设计令牌系统（Design Tokens）

设计令牌是设计系统的最小单位，包含8大系统。所有组件应使用令牌而非硬编码值。

#### 核心令牌示例

```python
from tiny_gui.theme import DesignTokens

# 颜色 - 使用属性访问（有IDE提示）
DesignTokens.colors.primary            # 主色
DesignTokens.colors.text_primary       # 主要文本
DesignTokens.colors.bg_white           # 白色背景

# 字体大小
DesignTokens.typography.FONT_SIZE_BASE  # 14px (基础)
DesignTokens.typography.FONT_SIZE_LG    # 18px (大文本)

# 间距 - 4px网格系统
DesignTokens.spacing.SPACING_2  # 8px (sm)
DesignTokens.spacing.SPACING_4  # 16px (lg)

# 尺寸
DesignTokens.size.HEIGHT_LARGE   # 40px (Button高度)

# 圆角
DesignTokens.border_radius.RADIUS_SM  # 4px (Button, Input)
```

**完整令牌列表：**
- **颜色** - 品牌色(10色阶)、功能色、中性色(text_*, bg_*, border_*)
- **字体** - FONT_SIZE_XS/SM/BASE/LG/XL/2XL, FONT_WEIGHT_NORMAL/BOLD
- **间距** - SPACING_1~SPACING_8 (4px~32px)
- **尺寸** - HEIGHT_SMALL/DEFAULT/LARGE, AVATAR_SIZE_*
- **圆角** - RADIUS_NONE/SM/MD/LG/FULL
- **阴影** - SHADOW_LIGHT/MEDIUM/HEAVY
- **动画** - DURATION_FAST/BASE/SLOW
- **断点** - BREAKPOINT_SM/MD/LG
- **Z-Index** - Z_INDEX_NORMAL/MODAL/TOOLTIP

### 1.4 主题管理器（Theme Manager）

主题管理器支持浅色/深色/自定义主题的动态切换。

```python
from tiny_gui.theme import theme_manager, toggle_dark_mode

# 获取当前主题
print(theme_manager.current_theme.name)  # 'light' or 'dark'

# 切换主题
theme_manager.set_theme('light')    # 切换到浅色主题
theme_manager.set_theme('dark')     # 切换到深色主题
toggle_dark_mode()                   # 切换深色/浅色模式

# 创建自定义主题
custom_theme = theme_manager.create_custom_theme(
    name='my_theme',
    base_theme='light',
    overrides={
        'primary': '#FF5722',  # 自定义主色
        'success': '#4CAF50',  # 自定义成功色
    }
)
theme_manager.set_theme('my_theme')

# 从主题获取颜色
color_hex = theme_manager.get_color('primary')  # 根据当前主题返回颜色
```

**全局便捷函数：**

```python
from tiny_gui.theme import get_color

# 直接从当前主题获取颜色
color = DesignTokens.colors.primary      # 主色
color = DesignTokens.colors.text_primary # 主要文本颜色
color = DesignTokens.colors.bg_white     # 白色背景
```

### 1.5 Z轴管理器（Z-Index Manager）

Z轴管理器提供统一的组件堆叠层级管理，确保视觉层级和事件处理的一致性。

#### 1.5.1 Z-Index层级结构

框架预定义了10个标准层级（从低到高）：

```python
from tiny_gui.theme import DesignTokens

# Z-Index令牌
DesignTokens.z_index.Z_INDEX_BASE         # 2000 - 基础层级
DesignTokens.z_index.Z_INDEX_DROPDOWN     # 2100 - 下拉菜单
DesignTokens.z_index.Z_INDEX_STICKY       # 2200 - 吸顶元素
DesignTokens.z_index.Z_INDEX_FIXED        # 2300 - 固定定位
DesignTokens.z_index.Z_INDEX_MODAL        # 2400 - 模态框
DesignTokens.z_index.Z_INDEX_POPOVER      # 2500 - 气泡卡片
DesignTokens.z_index.Z_INDEX_TOOLTIP      # 2600 - 文字提示
DesignTokens.z_index.Z_INDEX_NOTIFICATION # 2700 - 通知
DesignTokens.z_index.Z_INDEX_LOADING      # 2800 - 加载遮罩
DesignTokens.z_index.Z_INDEX_MESSAGE      # 2900 - 消息提示
```

#### 1.5.2 工作原理

**渲染流程：**
1. Window收集所有子组件
2. 区分未注册组件（基础UI）和已注册组件（反馈组件）
3. 按Z-Index排序已注册组件
4. 合并渲染列表：`unregistered + sorted_registered`
5. 按顺序渲染（底层先渲染，顶层后渲染）

**事件查找流程：**
1. 使用相同的组件列表和排序逻辑
2. 从后往前遍历（顶层优先）
3. 找到第一个包含坐标的组件
4. 确保事件处理和视觉层级一致

```python
# Window.render() 和 Window.find_component_at() 使用相同逻辑
sorted_children = self.zindex_manager.get_sorted_components()
unregistered_children = [
    child for child in self.all_children 
    if child.visible and child not in self.zindex_manager._component_layers
]
render_list = unregistered_children + sorted_children
```

#### 1.5.3 使用方法

**方法一：自动注册（推荐）**

带有`zindex_manager`属性的组件添加到Window时会自动注册：

```python
from tiny_gui.ui.feedback import Message, Notification, Dialog

window = Window(title="示例", width=800, height=600)

# 创建反馈组件（自带Z轴管理）
message = Message(duration=3000)  # 自动注册到 Z_INDEX_MESSAGE (2900)
notification = Notification()     # 自动注册到 Z_INDEX_NOTIFICATION (2700)
dialog = Dialog()                 # 自动注册到 Z_INDEX_MODAL (2400)

# 添加到窗口（自动注册到Z轴管理器）
window.add_child(message)
window.add_child(notification)
window.add_child(dialog)
```

**方法二：手动注册**

对于自定义组件，可以手动指定Z-Index：

```python
from tiny_gui.core import ZIndexManager
from tiny_gui.theme import DesignTokens

# 创建Z轴管理器
zindex_manager = ZIndexManager()

# 注册组件到指定层级
my_component = MyCustomComponent()
zindex_manager.register_component(
    my_component, 
    z_index=DesignTokens.z_index.Z_INDEX_POPOVER  # 2500
)

# 或者使用层级名称
zindex_manager.register_component(
    my_component,
    layer_name='popover'
)
```

**方法三：动态调整**

运行时可以调整组件的Z-Index：

```python
# 将组件移到最前面（同层级内）
zindex_manager.move_to_front(component)

# 将组件移到最后面（同层级内）
zindex_manager.move_to_back(component)

# 注销组件
zindex_manager.unregister_component(component)
```

#### 1.5.4 Message多消息示例

Message组件支持同时显示多条消息，新消息排列在旧消息下方：

```python
from tiny_gui.ui.feedback import Message

# 创建消息组件（最多同时显示5条）
message = Message(max_count=5, duration=3000)

# 显示多条消息
message.success("操作成功！")           # y=20
message.warning("请注意！")             # y=104
message.error("发生错误！")             # y=188
message.info("提示信息")                # y=272
message.info("第五条消息")              # y=356

# 第六条消息会进入等待队列
message.info("排队中...")               # 等待前面的消息关闭

# 当第一条消息自动关闭后，第六条消息会自动显示
```

**布局效果：**
```
┌─────────────────────────┐
│   ✅ 操作成功！          │  ← y=20  (Z=2900)
│   ⚠️ 请注意！            │  ← y=104 (Z=2900)
│   ❌ 发生错误！          │  ← y=188 (Z=2900)
│                         │
│   [按钮1] [按钮2]       │  ← 被遮挡，无法点击
│                         │
│   Message区域外         │  ← 可以点击
│   [按钮3] ✓            │
└─────────────────────────┘
```

#### 1.5.5 交互规则

**"不可视即不可操作"原则：**

- ✅ 消息区域阻挡鼠标事件
- ✅ 只有消息区域外的地方才能点击
- ✅ 符合用户直觉：看到消息时应该先处理消息

```python
def hit_test(self, x: float, y: float):
    """
    消息组件的命中测试
    
    消息区域会阻挡鼠标事件，符合"不可视即不可操作"的直觉。
    只有消息区域外的地方才能点击下层组件。
    """
    if self.x <= x < self.x + self.width and self.y <= y < self.y + self.height:
        # 在消息区域内，检查是否点击了某个子组件
        for child in self.children:
            if child.visible:
                rel_x = x - child.x
                rel_y = y - child.y
                result = child.hit_test(rel_x, rel_y)
                if result:
                    return result
        # 如果没点到子组件，返回自己（阻挡事件）
        return self
    
    # 不在消息区域内，不处理
    return None
```

#### 1.5.6 最佳实践

1. **使用预定义层级**
   ```python
   # ✅ 推荐：使用主题令牌
   zindex_manager.register_component(comp, layer_name='modal')
   
   # ❌ 避免：硬编码数字
   zindex_manager.register_component(comp, z_index=2400)
   ```

2. **让反馈组件自动管理**
   ```python
   # ✅ Message、Notification等自带Z轴管理
   message = Message()  # 自动注册到Z_INDEX_MESSAGE
   
   # ❌ 不需要手动注册
   # zindex_manager.register_component(message, ...)
   ```

3. **保持渲染和事件一致**
   ```python
   # ✅ Window已经处理好一致性
   # render() 和 find_component_at() 使用相同逻辑
   
   # ❌ 不要在其他容器中重复实现
   ```

4. **合理设置max_count**
   ```python
   # ✅ 根据场景设置合理的最大数量
   message = Message(max_count=5)   # 消息提示：5条
   notification = Notification(max_count=3)  # 通知：3条
   ```

---

### 1.6 组件中使用主题

**核心原则：所有显示属性（颜色、字体、间距、圆角、尺寸）都使用设计令牌，参数默认为None，自动使用主题配置。**

```python
from tiny_gui.theme import DesignTokens

class Button(Component):
    """按钮组件 - Element Plus风格（普通按钮）"""
    
    def __init__(
        self, 
        text="按钮", 
        type="default",
        on_click=None,
        # ✅ 所有主题参数都可以自定义，默认为None使用主题配置
        height=None,           # 默认使用 DesignTokens.size.HEIGHT_LARGE
        padding_x=None,        # 默认使用 DesignTokens.spacing.SPACING_5
        font_size=None,        # 默认使用 DesignTokens.typography.FONT_SIZE_BASE
        border_radius=None,    # 默认使用 DesignTokens.border_radius.RADIUS_BUTTON
    ):
        super().__init__()
        self.text = text
        self.button_type = type
        
        # ✅ 使用传入的参数或主题默认值（逻辑像素）
        self.height = height if height is not None else DesignTokens.size.HEIGHT_LARGE
        self.padding_x = padding_x if padding_x is not None else DesignTokens.spacing.SPACING_5
        self.font_size = font_size if font_size is not None else DesignTokens.typography.FONT_SIZE_BASE
        self.border_radius = border_radius if border_radius is not None else DesignTokens.border_radius.RADIUS_BUTTON
    
    def render(self, context):
        # ✅ 根据按钮类型获取颜色
        color_map = {
            'default': 'bg_white',
            'primary': 'primary',
            'success': 'success',
            'warning': 'warning',
            'danger': 'danger',
            'info': 'info',
        }
        
        color_key = color_map.get(self.button_type, 'primary')
        bg_color_hex = get_color(color_key)
        text_color_hex = '#FFFFFF' if self.button_type != 'default' else get_color('text_regular')
        border_color_hex = get_color(color_key) if self.button_type != 'default' else get_color('border_base')
        
        # 转换为RGB元组
        bg_color = DesignTokens.colors.to_rgb(bg_color_hex)
        text_color = DesignTokens.colors.to_rgb(text_color_hex)
        border_color = DesignTokens.colors.to_rgb(border_color_hex)
        
        # ✅ 使用实例属性（逻辑像素）
        font = Font(size=self.font_size)
        
        # 绘制按钮
        rect = Rect(self.x, self.y, self.width, self.height)
        context.draw_rectangle(
            rect,
            fill_color=Color.from_tuple(bg_color),
            border_width=1,
            radius=self.border_radius  # ✅ 使用实例属性
        )
        
        # 绘制文字
        context.draw_text(str(self.text), rect, font, Color.from_tuple(text_color))
```

**使用示例：**

```python
# 使用默认主题参数
btn1 = Button(text="默认按钮")  # height=40, font_size=14, padding_x=20

# 自定义部分参数
btn2 = Button(
    text="大按钮",
    height=50,              # 覆盖默认高度 40→50
    font_size=16,           # 覆盖默认字体 14→16
    padding_x=30            # 覆盖默认内边距 20→30
)

# 完全自定义
btn3 = Button(
    text="特殊按钮",
    type="primary",
    height=60,
    padding_x=40,
    font_size=18,
    border_radius=8
)
```

### 1.7 添加新设计令牌

#### 添加新颜色

```python
# 在 gui/theme/tokens.py 的 ColorTokens 类中添加
class ColorTokens:
    # 品牌色
    NEW_COLOR_50 = '#XXXXXX'
    NEW_COLOR_500 = '#XXXXXX'  # 主色
    NEW_COLOR_900 = '#XXXXXX'
```

#### 添加新尺寸

```python
# 在 SizeTokens 类中添加
class SizeTokens:
    HEIGHT_NEW = 50  # 新的高度
```

#### 添加新间距

```python
# 在 SpacingTokens 类中添加（遵循4px网格）
class SpacingTokens:
    SPACING_7 = 28  # 7 * 4 = 28px
```

**注意：** 添加新令牌后，组件可以直接使用，无需修改其他代码。

---

## 2. 布局计算

### 2.1 布局系统架构

采用**Flutter风格的约束布局系统**：
- **向下传递约束** - 父组件告诉子组件可用的空间范围
- **向上传递尺寸** - 子组件告诉父组件自己需要的大小
- **逻辑像素** - 所有布局计算使用逻辑像素

### 2.2 BoxConstraints约束系统

```python
class BoxConstraints:
    """盒模型约束（Flutter 风格）"""
    
    def __init__(self, min_width: int = 0, max_width: int = float('inf'),
                 min_height: int = 0, max_height: int = float('inf')):
        self.min_width = min_width
        self.max_width = max_width
        self.min_height = min_height
        self.max_height = max_height
    
    def constrain(self, width: int, height: int) -> Tuple[int, int]:
        """根据约束限制尺寸"""
        constrained_width = max(self.min_width, min(width, self.max_width))
        constrained_height = max(self.min_height, min(height, self.max_height))
        return (constrained_width, constrained_height)
    
    @staticmethod
    def tight(width: int, height: int) -> 'BoxConstraints':
        """创建严格约束（min == max）"""
        return BoxConstraints(
            min_width=width, max_width=width,
            min_height=height, max_height=height
        )
    
    @staticmethod
    def loose(width: int, height: int) -> 'BoxConstraints':
        """创建宽松约束（min=0, max=指定值）"""
        return BoxConstraints(
            min_width=0, max_width=width,
            min_height=0, max_height=height
        )
    
    @staticmethod
    def expand() -> 'BoxConstraints':
        """创建无限扩展约束"""
        return BoxConstraints(
            min_width=0, max_width=float('inf'),
            min_height=0, max_height=float('inf')
        )
```

### 2.3 组件布局协议

每个组件必须实现两个方法：

#### 2.3.1 get_preferred_size()

```python
def get_preferred_size(self) -> Tuple[int, int]:
    """获取首选大小（逻辑像素）
    
    Returns:
        (宽度, 高度) 组件希望的大小
    """
    # 示例：Text组件
    return (100, 30)
```

**规则：**
- ✅ 返回**逻辑像素**
- ✅ 不考虑父组件约束，只考虑自身内容
- ✅ 可以调用子组件的`get_preferred_size()`

#### 2.3.2 layout(constraints)

```python
def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
    """执行布局计算（逻辑像素）
    
    Args:
        constraints: 父组件传递的约束条件
    
    Returns:
        (实际宽度, 实际高度) 组件最终占用的空间
    """
    # 布局流程：
    # 1. 测量子组件
    # 2. 根据约束计算自己的尺寸
    # 3. 放置子组件
    # 4. 返回自己的尺寸
```

**规则：**
- ✅ 接收的constraints是**逻辑像素**
- ✅ 返回的尺寸是**逻辑像素**
- ✅ 必须调用子组件的`layout()`方法
- ✅ 使用`child.set_bounds_internal(x, y, w, h)`设置子组件位置

### 2.4 布局示例

#### 示例1：Column垂直布局

```python
class Column(Component):
    def __init__(self, children=None, spacing=10, padding=20):
        super().__init__()
        self.children = children or []
        self.spacing = spacing  # 逻辑像素
        self.padding = padding  # 逻辑像素
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """计算首选大小"""
        if not self.children:
            return (100, 50)
        
        max_width = 0
        total_height = 0
        
        for child in self.children:
            w, h = child.get_preferred_size()
            max_width = max(max_width, w)
            total_height += h + self.spacing
        
        total_height += self.padding * 2 - self.spacing
        return (max_width + self.padding * 2, total_height)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """执行布局"""
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        # 第一步：测量所有子组件
        child_sizes = []
        total_children_height = 0
        max_child_width = 0
        
        for child in self.children:
            # 给子组件传递约束
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width - 2 * self.padding,
                min_height=0,
                max_height=float('inf')
            )
            child_width, child_height = child.layout(child_constraints)
            child_sizes.append((child_width, child_height))
            total_children_height += child_height
            max_child_width = max(max_child_width, child_width)
        
        # 第二步：计算Column自己的尺寸
        content_width = max_child_width + 2 * self.padding
        content_height = total_children_height + (len(self.children) - 1) * self.spacing + 2 * self.padding
        
        final_width, final_height = constraints.constrain(content_width, content_height)
        
        # 第三步：放置子组件
        current_y = self.padding
        for i, child in enumerate(self.children):
            child_width, child_height = child_sizes[i]
            
            # 水平居中
            child_x = self.padding + (final_width - 2 * self.padding - child_width) // 2
            
            child.set_bounds_internal(child_x, current_y, child_width, child_height)
            current_y += child_height + self.spacing
        
        self.width = final_width
        self.height = final_height
        return (final_width, final_height)
```

#### 示例2：Container容器

```python
class Container(Component):
    def __init__(self, child=None, padding=0, margin=0, bg_color=None):
        super().__init__()
        self.child = child
        self.padding = padding  # 逻辑像素
        self.margin = margin    # 逻辑像素
        self.bg_color = bg_color
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """Container布局：先减去padding，再传递给子组件"""
        if not self.child:
            # 没有子组件，使用约束的最大值
            result = constraints.constrain(0, 0)
            self.width = int(result[0])
            self.height = int(result[1])
            return (self.width, self.height)
        
        # 减去padding后的可用空间
        inner_constraints = BoxConstraints(
            min_width=max(0, constraints.min_width - 2 * self.padding),
            max_width=max(0, constraints.max_width - 2 * self.padding),
            min_height=max(0, constraints.min_height - 2 * self.padding),
            max_height=max(0, constraints.max_height - 2 * self.padding)
        )
        
        # 子组件布局
        child_width, child_height = self.child.layout(inner_constraints)
        
        # Container的实际尺寸 = 子组件尺寸 + padding
        content_width = child_width + 2 * self.padding
        content_height = child_height + 2 * self.padding
        
        final_width, final_height = constraints.constrain(content_width, content_height)
        
        # 放置子组件（相对于Container的左上角）
        self.child.set_bounds_internal(
            self.padding,
            self.padding,
            child_width,
            child_height
        )
        
        self.width = final_width
        self.height = final_height
        return (final_width, final_height)
```

### 2.5 布局脏标记系统

```python
class Component:
    def __init__(self):
        # ...
        self._layout_dirty = False  # 布局脏标记
    
    def mark_layout_dirty(self):
        """标记布局为脏，需要重新计算"""
        self._layout_dirty = True
        if self.parent:
            self.parent.mark_layout_dirty()  # 向上传播
    
    def update_layout(self):
        """如果布局是脏的，则重新计算"""
        if self._layout_dirty:
            parent = self.parent
            while parent and hasattr(parent, 'layout'):
                if hasattr(parent, '_layout_dirty') and parent._layout_dirty:
                    parent._do_layout()
                parent = parent.parent
            self._do_layout()
    
    def _do_layout(self):
        """执行实际的布局计算"""
        if self.parent:
            # 从父组件获取约束并布局
            constraints = BoxConstraints.expand()
            self.layout(constraints)
        self._layout_dirty = False
```

---

## 3. 渲染机制

### 3.1 渲染架构

采用**三层渲染架构**：

```
组件层 (Component Layer)
  ↓ 传递逻辑像素
窗口管理器 (Window Manager)
  ↓ 转换逻辑↔物理
渲染层 (Renderer Layer)
  ↓ 调用平台API
平台层 (Platform API)
```

### 3.2 DPI缩放策略

**核心原则：**
- ✅ 组件层：所有数据使用**逻辑像素**
- ✅ 窗口管理器：负责**双向转换**（物理↔逻辑）
- ✅ 渲染层：统一将**逻辑→物理**转换

#### 3.2.1 鼠标事件坐标系统

**重要原则：所有鼠标事件的坐标都必须是逻辑像素**

```python
# ❌ 错误：组件中使用绝对坐标
def _handle_mouse_down(self, event):
    abs_x, abs_y = self.get_absolute_position()  # 不需要！
    rel_x = event.mouse.x - abs_x  # 错误！

# ✅ 正确：直接使用相对坐标
def _handle_mouse_down(self, event):
    rel_x = event.mouse.x  # 已经是相对于组件的坐标
    rel_y = event.mouse.y
```

**坐标转换流程：**

1. **Windows消息层** → 物理像素
   ```python
   # WM_LBUTTONDOWN: lparam 包含物理像素坐标
   x_physical = lparam & 0xFFFF
   y_physical = (lparam >> 16) & 0xFFFF
   ```

2. **窗口管理器** → 转换为逻辑像素
   ```python
   dpi_scale = self.get_dpi_scale(hwnd)
   x_logical = int(x_physical / dpi_scale)
   y_logical = int(y_physical / dpi_scale)
   
   # 创建事件时使用逻辑像素
   MouseEvent(x=x_logical, y=y_logical, ...)
   ```

3. **父容器** → 转换为相对于子组件的坐标
   ```python
   # ListView 传递给 Input
   relative_mouse_x = mouse_x - self.x
   relative_mouse_y = mouse_y - self.y
   
   child_rel_x = child.x
   child_rel_y = child.y
   
   if child_rel_x <= relative_mouse_x < child_rel_x + child.width:
       # 转换为相对于子组件的坐标
       mouse_data.x = relative_mouse_x - child_rel_x
       mouse_data.y = relative_mouse_y - child_rel_y
       child.handle_event(event)
   ```

4. **子组件** → 直接使用相对坐标
   ```python
   # Input 接收到的 event.mouse.x/y 已经是相对于自己的坐标
   def _handle_mouse_down(self, event):
       rel_x = event.mouse.x  # 相对于Input左上角(0,0)
       rel_y = event.mouse.y
       
       if self.contains_point(rel_x, rel_y):
           # 处理点击
   ```

**架构优势：**
- ✅ 组件代码简洁，不需要关心DPI和绝对位置
- ✅ 自动适配不同分辨率屏幕
- ✅ 父容器负责坐标转换，职责清晰
- ✅ 支持浮点数，保持精度

#### 3.2.2 窗口管理器的转换

```python
class WindowsWindowManager:
    def get_client_rect(self, window_handle) -> Rect:
        """获取客户区矩形 - 物理→逻辑转换"""
        rect = wintypes.RECT()
        user32.GetClientRect(window_handle, byref(rect))
        
        # 物理像素 → 逻辑像素
        physical_width = rect.right - rect.left
        dpi_scale = self.get_dpi_scale(window_handle)
        logical_width = int(physical_width / dpi_scale)
        
        return Rect(rect.left, rect.top, logical_width, logical_height)
    
    def invalidate_rect(self, window_handle, rect: Optional[Rect] = None):
        """使区域无效 - 逻辑→物理转换"""
        if rect:
            # 逻辑像素 → 物理像素
            dpi_scale = self.get_dpi_scale(window_handle)
            physical_x = int(rect.x * dpi_scale)
            physical_width = int(rect.width * dpi_scale)
            
            win_rect = wintypes.RECT(
                physical_x, physical_y,
                physical_x + physical_width,
                physical_y + physical_height
            )
            user32.InvalidateRect(window_handle, byref(win_rect), False)
```

#### 3.2.3 渲染层的转换

```python
class WindowsGraphicsContext:
    def __init__(self, hdc, dpi_scale=1.0):
        self.hdc = hdc
        self.dpi_scale = dpi_scale
    
    def _scale(self, value: int) -> int:
        """逻辑像素 → 物理像素"""
        return int(value * self.dpi_scale)
    
    def draw_rectangle(self, rect: Rect, fill_color=None, 
                      border_color=None, border_width=1, radius=0):
        """绘制矩形 - 接收逻辑像素，自动转换为物理像素"""
        # 统一转换
        win_rect = self._to_win_rect(rect)
        scaled_bw = self._scale(border_width)
        scaled_r = self._scale(radius)
        
        # 使用物理像素绘制
        # ... GDI绘图代码
```

### 3.3 渲染流程

```python
class Component:
    def render(self, context: IGraphicsContext):
        """渲染组件
        
        Args:
            context: 图形上下文（已设置好DPI缩放）
        """
        # 1. 更新布局（如果需要）
        self.update_layout()
        
        # 2. 从主题获取样式
        styles = theme.get_button_style(self.button_type)
        
        # 3. 准备绘制参数（全部使用逻辑像素）
        rect = Rect(self.x, self.y, self.width, self.height)
        font = Font(size=ThemeSizes.BUTTON_FONT_SIZE)
        fill_color = Color.from_tuple(ThemeColors.to_rgb(styles['color']))
        
        # 4. 调用渲染API（渲染层会自动转换为物理像素）
        context.draw_rectangle(
            rect,
            fill_color=fill_color,
            border_width=1,
            radius=ThemeSizes.BUTTON_BORDER_RADIUS
        )
        
        # 5. 渲染子组件
        for child in self.children:
            if child.visible:
                child.render(context)
```

### 3.4 渲染API列表

```python
class IGraphicsContext:
    """图形上下文接口"""
    
    def draw_rectangle(self, rect: Rect, fill_color=None, 
                      border_color=None, border_width=1, radius=0):
        """绘制矩形 - 所有参数都是逻辑像素"""
        pass
    
    def draw_text(self, text: str, rect: Rect, font: Font, 
                 color: Color, align_center=False):
        """绘制文本 - 所有参数都是逻辑像素"""
        pass
    
    def measure_text(self, text: str, font: Font) -> Tuple[int, int]:
        """测量文本大小 - 返回逻辑像素"""
        pass
    
    def draw_ellipse(self, rect: Rect, fill_color: Color, 
                    border_color=None):
        """绘制椭圆 - 所有参数都是逻辑像素"""
        pass
    
    def draw_line(self, x1: int, y1: int, x2: int, y2: int,
                 color: Color, width: int = 1):
        """绘制直线 - 所有参数都是逻辑像素"""
        pass
```

### 3.5 渲染优化

#### 3.5.1 脏矩形优化

```python
class Component:
    def render(self, context):
        # 只在必要时重绘
        if not self._render_dirty:
            return
        
        # 渲染...
        self._render_dirty = False
    
    def mark_render_dirty(self):
        """标记需要重绘"""
        self._render_dirty = True
        if self.parent:
            self.parent.invalidate_rect(Rect(self.x, self.y, self.width, self.height))
```

#### 3.5.2 批量更新

```python
class Component:
    _dirty_components = set()
    
    @classmethod
    def schedule_update(cls):
        """调度批量更新"""
        if not cls._layout_update_scheduled:
            cls._layout_update_scheduled = True
            # 在下一帧执行更新
            # wm.schedule_callback(cls._perform_batch_update)
    
    @classmethod
    def _perform_batch_update(cls):
        """执行批量更新"""
        for component in cls._dirty_components:
            component.update_layout()
        cls._dirty_components.clear()
        cls._layout_update_scheduled = False
```

---

## 4. 事件系统

### 4.1 事件架构

采用**冒泡机制**的事件传播系统：

```
鼠标点击 (x=50, y=100)
  ↓
窗口管理器定位目标组件
  ↓
从叶子节点向上冒泡
  ↓
每个组件的handle_event()处理
  ↓
可以阻止冒泡（return True）
```

### 4.2 事件数据结构

```python
class EventType(Enum):
    """事件类型枚举"""
    MOUSE_CLICK = auto()
    MOUSE_DOUBLE_CLICK = auto()
    MOUSE_DOWN = auto()
    MOUSE_UP = auto()
    MOUSE_MOVE = auto()
    MOUSE_ENTER = auto()
    MOUSE_LEAVE = auto()
    KEY_DOWN = auto()
    KEY_UP = auto()
    WINDOW_CLOSE = auto()
    WINDOW_RESIZE = auto()


@dataclass
class MouseEvent:
    """鼠标事件数据"""
    x: int          # 逻辑像素
    y: int          # 逻辑像素
    button: str = "left"
    click_count: int = 1
    shift: bool = False
    ctrl: bool = False


class Event:
    """事件基类"""
    
    def __init__(self, event_type: EventType, source=None, target=None):
        self.type = event_type
        self.source = source      # 事件来源（窗口句柄）
        self.target = target      # 事件目标组件
        self.data = None          # 事件数据（MouseEvent/KeyEvent等）
        self._propagation_stopped = False
    
    def stop_propagation(self):
        """停止事件冒泡"""
        self._propagation_stopped = True
    
    def is_propagation_stopped(self) -> bool:
        return self._propagation_stopped
```

### 4.3 事件定位

窗口管理器负责将平台消息转换为组件事件：

```python
class WindowsWindowManager:
    def _convert_message_to_event(self, hwnd, msg, wparam, lparam):
        """将Windows消息转换为Event对象"""
        dpi_scale = self.get_dpi_scale(hwnd)
        
        if msg == 0x0201:  # WM_LBUTTONDOWN
            x_physical = lparam & 0xFFFF
            y_physical = (lparam >> 16) & 0xFFFF
            
            # ✅ 物理像素 → 逻辑像素
            x = int(x_physical / dpi_scale)
            y = int(y_physical / dpi_scale)
            
            mouse_data = MouseEvent(x=x, y=y, button="left")
            return Event(EventType.MOUSE_DOWN, source=hwnd, data=mouse_data)
        
        # ... 其他消息
```

### 4.4 事件传播

```python
class Component:
    def handle_event(self, event: Event) -> bool:
        """处理事件（冒泡机制）
        
        Args:
            event: 事件对象
        
        Returns:
            True = 阻止冒泡，False = 继续冒泡
        """
        # 1. 检查事件是否在组件范围内
        if not self._contains_point(event.data.x, event.data.y):
            return False
        
        # 2. 先让子组件处理（从后往前，最上面的优先）
        for child in reversed(self.children):
            if child.visible and child.enabled:
                if child.handle_event(event):
                    return True  # 子组件阻止了冒泡
        
        # 3. 自己处理事件
        return self._on_event(event)
    
    def _contains_point(self, x: int, y: int) -> bool:
        """检查点是否在组件范围内（逻辑像素）"""
        return (self.x <= x < self.x + self.width and
                self.y <= y < self.y + self.height)
    
    def _on_event(self, event: Event) -> bool:
        """组件自己的事件处理逻辑
        
        Returns:
            True = 阻止冒泡
        """
        # 默认不处理，继续冒泡
        return False
```

### 4.5 事件回调注册

```python
class Component:
    def __init__(self):
        # 事件回调字典 {event_type: callback}
        self._event_callbacks = {}
    
    def on(self, event_type: EventType, callback: Callable):
        """注册事件回调
        
        Args:
            event_type: 事件类型
            callback: 回调函数 callback(event) -> None
        """
        self._event_callbacks[event_type] = callback
    
    def off(self, event_type: EventType):
        """移除事件回调"""
        if event_type in self._event_callbacks:
            del self._event_callbacks[event_type]
    
    def _on_event(self, event: Event) -> bool:
        """触发事件回调"""
        if event.type in self._event_callbacks:
            callback = self._event_callbacks[event.type]
            callback(event)
            return True  # 有回调则阻止冒泡
        return False
```

### 4.6 使用示例

```python
# 创建按钮
button = Button(text="点击我", button_type="primary")

# 注册点击事件
button.on(EventType.MOUSE_CLICK, lambda e: print(f"按钮被点击！位置: ({e.data.x}, {e.data.y})"))

# 或者使用更详细的回调
def on_button_click(event):
    print(f"按钮被点击")
    print(f"鼠标位置: ({event.data.x}, {event.data.y})")
    print(f"是否按住Ctrl: {event.data.ctrl}")
    event.stop_propagation()  # 阻止冒泡

button.on(EventType.MOUSE_CLICK, on_button_click)
```

---


## 5. 路由系统

### 5.1 设计理念

路由系统提供类似Web应用的页面导航功能，支持：
- ✅ **声明式路由** - 通过路径注册页面
- ✅ **参数化路由** - 支持动态参数（如 `/user/:id`）
- ✅ **查询参数** - 支持URL查询字符串（如 `/search?q=keyword`）
- ✅ **路由守卫** - 支持进入/离开前的拦截
- ✅ **历史记录** - 支持后退功能
- ✅ **动态页面切换** - RouterView组件自动渲染当前路由

### 5.2 核心组件

#### Router类

路由器核心类，管理所有路由和导航逻辑。

**位置：** `gui/core/router.py`

**主要方法：**
```python
# 创建路由器
router = Router()

# 注册路由
router.add_route('/home', HomePage)
router.add_route('/user/:id', UserProfilePage)
router.add_route('/search', SearchPage)

# 导航
router.push('/home')                    # 基本导航
router.push('/user/123')                # 参数化路由
router.push('/search?q=python')         # 查询参数
router.back()                           # 返回上一页
router.replace('/home')                 # 替换当前路由（不添加到历史）

# 注册导航回调
router.on_navigate(lambda route: print(f"Navigated to {route.path}"))
```

#### RouteConfig

路由配置数据类，包含路由的所有元信息。

**属性：**
- `path`: 路由路径（支持参数如 `:id`）
- `component`: 组件类或工厂函数
- `name`: 路由名称（可选）
- `meta`: 元数据字典
- `before_enter`: 进入前守卫函数
- `before_leave`: 离开前守卫函数

#### RouteRecord

匹配后的路由记录，包含实际的路由信息。

**属性：**
- `path`: 实际访问的路径
- `params`: 路由参数字典（如 `{'id': '123'}`）
- `query`: 查询参数字典（如 `{'q': 'python'}`）
- `config`: 对应的RouteConfig

#### RouterView组件

路由视图组件，根据当前路由动态渲染对应的页面。

**位置：** `gui/ui/router_view.py`

**使用方式：**
```python
from tiny_gui.ui import RouterView

# 创建路由视图
router_view = RouterView(router)

# 在窗口中使用
window = Window(title="App", width=800, height=600, child=router_view)

# 注册导航回调，更新视图
def on_navigate(route_record):
    router_view.update_route(route_record)

router.on_navigate(on_navigate)
```

### 5.3 路由定义

#### 基本路由

```python
# 使用组件类
router.add_route('/home', HomePage)

# 使用工厂函数
def create_home_page(router):
    return Column(children=[...])

router.add_route('/home', create_home_page)
```

#### 参数化路由

路径中使用 `:param_name` 定义参数：

```python
# 定义路由
router.add_route('/user/:id', UserProfilePage)

# 导航时传递参数
router.push('/user/123')

# 在组件中接收参数
def create_user_profile(router, id):
    return Column([
        Text(f"用户ID: {id}")
    ])
```

#### 查询参数

查询参数通过URL的query string传递：

```python
# 导航时添加查询参数
router.push('/search?q=python&page=1')

# 或者使用字典
router.push('/search', query={'q': 'python', 'page': '1'})

# 在组件中接收参数
def create_search_page(router, q, page):
    return Column([
        Text(f"搜索: {q}, 页码: {page}")
    ])
```

### 5.4 路由守卫

路由守卫可以在导航前后执行自定义逻辑，如权限检查、数据预加载等。

#### before_enter（进入前守卫）

```python
def check_auth(route_record, previous_route):
    """检查用户是否登录"""
    if not is_logged_in():
        # 返回False阻止导航
        router.push('/login')
        return False
    return True

router.add_route(
    '/dashboard',
    DashboardPage,
    before_enter=check_auth
)
```

#### before_leave（离开前守卫）

```python
def confirm_leave(route_record, next_route):
    """离开前确认"""
    if has_unsaved_changes():
        result = show_confirm_dialog("有未保存的更改，确定要离开吗？")
        return result
    return True

router.add_route(
    '/editor',
    EditorPage,
    before_leave=confirm_leave
)
```

### 5.5 完整示例

```python
from tiny_gui.core import Router, RouteRecord
from tiny_gui.ui import Window, Column, Text, Button, RouterView

# 1. 创建页面工厂函数
def create_home_page(router):
    return Column([
        Text("首页", font_size=24),
        Button(
            text="前往用户页",
            on_click=lambda: router.push('/user/123')
        )
    ])

def create_user_page(router, id):
    return Column([
        Text(f"用户资料 - ID: {id}", font_size=24),
        Button(
            text="返回首页",
            on_click=lambda: router.back()
        )
    ])

# 2. 创建路由器
router = Router()
router.add_route('/home', create_home_page)
router.add_route('/user/:id', create_user_page)

# 3. 创建路由视图
router_view = RouterView(router)

# 4. 注册导航回调
def on_navigate(route_record: RouteRecord):
    print(f"导航到: {route_record.path}")
    print(f"参数: {route_record.params}")
    print(f"查询: {route_record.query}")
    router_view.update_route(route_record)

router.on_navigate(on_navigate)

# 5. 设置初始路由
initial_route = router._match_route('/home', {})
if initial_route:
    router._current_route = initial_route
    router_view.update_route(initial_route)

# 6. 创建窗口
window = Window(title="路由示例", width=800, height=600, child=router_view)
window.run()
```

### 5.6 注意事项

1. **事件注册时机**
   - RouterView在首次渲染时会自动注册子组件事件
   - 确保在Window.run()之后才触发导航

2. **参数命名**
   - 路由参数名必须与函数参数名一致
   - 例如：`/user/:id` 对应 `def create_user(router, id)`

3. **RouterView的特殊性**
   - RouterView重写了`find_component_at`方法以支持动态内容
   - RouterView的current_component不是通过children管理的

4. **历史记录管理**
   - 使用`push()`会添加到历史记录
   - 使用`replace()`不会添加到历史记录
   - 使用`back()`可以返回上一页

---

## 6. 组件开发指南

### 6.1 组件开发流程

在`gui/theme/tokens.py`中确认所需的设计令牌已存在，如不存在则添加。

```python
# 检查是否有需要的令牌
DesignTokens.typography.FONT_SIZE_BASE  # 字体大小
DesignTokens.spacing.SPACING_2          # 间距
DesignTokens.size.HEIGHT_LARGE          # 高度
DesignTokens.border_radius.RADIUS_SM    # 圆角
```

#### Step 2: 创建组件类

**核心原则：所有显示属性（颜色、字体、间距、圆角、尺寸）都使用设计令牌，参数默认为None。**

```python
from tiny_gui.theme import DesignTokens

class MyComponent(Component):
    """我的组件 - 支持主题参数自定义"""
    
    def __init__(
        self, 
        text="默认文本",
        # ✅ 所有主题参数都可以自定义，默认为None使用主题配置
        height=None,           # 默认使用 DesignTokens.size.HEIGHT_LARGE
        padding_x=None,        # 默认使用 DesignTokens.spacing.SPACING_5
        font_size=None,        # 默认使用 DesignTokens.typography.FONT_SIZE_BASE
        border_radius=None,    # 默认使用 DesignTokens.border_radius.RADIUS_BUTTON
        bg_color=None,         # 默认使用 get_color('bg_white')
        text_color=None,       # 默认使用 get_color('text_primary')
        **kwargs
    ):
        super().__init__(**kwargs)
        self.text = text
        self.hovered = False
        self.pressed = False
        
        # ✅ 使用传入的参数或主题默认值（逻辑像素）
        self.height = height if height is not None else DesignTokens.size.HEIGHT_LARGE
        self.padding_x = padding_x if padding_x is not None else DesignTokens.spacing.SPACING_5
        self.font_size = font_size if font_size is not None else DesignTokens.typography.FONT_SIZE_BASE
        self.border_radius = border_radius if border_radius is not None else DesignTokens.border_radius.RADIUS_BUTTON
        self.bg_color = bg_color if bg_color is not None else get_color('bg_white')
        self.text_color = text_color if text_color is not None else get_color('text_primary')
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """计算首选大小（逻辑像素）"""
        # 估算文本宽度
        estimated_width = len(str(self.text)) * 8 + 2 * self.padding_x
        return (estimated_width, self.height)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """执行布局"""
        preferred_w, preferred_h = self.get_preferred_size()
        
        # 根据约束调整尺寸
        final_w, final_h = constraints.constrain(preferred_w, preferred_h)
        
        self.width = final_w
        self.height = final_h
        return (final_w, final_h)
    
    def render(self, context):
        """渲染组件"""
        # 1. 获取样式（优先使用实例属性）
        bg_color = self.bg_color
        if self.hovered:
            bg_color = DesignTokens.colors.bg_page  # 悬停时使用主题色
        
        text_color_rgb = DesignTokens.colors.to_rgb(self.text_color)
        
        # 2. 准备绘制参数（全部逻辑像素）
        rect = Rect(self.x, self.y, self.width, self.height)
        font = Font(size=self.font_size)
        
        # 3. 绘制背景
        context.draw_rectangle(
            rect,
            fill_color=Color.from_tuple(DesignTokens.colors.to_rgb(bg_color)),
            border_width=1,
            radius=self.border_radius
        )
        
        # 4. 绘制文本
        context.draw_text(
            str(self.text),
            rect,
            font,
            Color.from_tuple(text_color_rgb),
            align_center=True
        )
    
    def handle_event(self, event: Event) -> bool:
        """处理事件"""
        if not self._contains_point(event.data.x, event.data.y):
            return False
        
        if event.type == EventType.MOUSE_ENTER:
            self.hovered = True
            self.mark_render_dirty()
            return True
        
        elif event.type == EventType.MOUSE_LEAVE:
            self.hovered = False
            self.mark_render_dirty()
            return True
        
        elif event.type == EventType.MOUSE_DOWN:
            self.pressed = True
            self.mark_render_dirty()
            return True
        
        elif event.type == EventType.MOUSE_UP:
            self.pressed = False
            self.mark_render_dirty()
            
            # 触发点击事件
            if self._contains_point(event.data.x, event.data.y):
                click_event = Event(EventType.MOUSE_CLICK, target=self, data=event.data)
                self._on_event(click_event)
            
            return True
        
        return False
```

**使用示例：**

```python
# 使用默认主题参数
comp1 = MyComponent(text="默认组件")  # height=40, font_size=14, padding_x=20

# 自定义部分参数
comp2 = MyComponent(
    text="大组件",
    height=50,              # 覆盖默认高度
    font_size=16,           # 覆盖默认字体大小
    padding_x=25            # 覆盖默认内边距
)

# 完全自定义
comp3 = MyComponent(
    text="特殊组件",
    height=60,
    padding_x=30,
    font_size=18,
    border_radius=8,
    bg_color='#FF5722',     # 自定义背景色
    text_color='#FFFFFF'    # 自定义文字颜色
)
```

#### Step 3: 测试组件

```python
# 在gui_test.py中测试
from tiny_gui.ui.display import MyComponent

column = Column(children=[
    MyComponent(text="测试组件1"),
    MyComponent(text="测试组件2"),
])

window = Window(title="测试", width=400, height=300)
window.set_content(column)
window.show()
```

### 7.2 组件开发最佳实践

#### ✅ 正确做法

```python
# 1. 所有尺寸使用逻辑像素
padding = DesignTokens.spacing.SPACING_2  # ✅ 8px (逻辑像素)
font_size = DesignTokens.typography.FONT_SIZE_BASE  # ✅ 14px (逻辑像素)

# 2. 从主题获取颜色
bg_color = DesignTokens.colors.primary  # ✅ 从当前主题获取主色
text_color = DesignTokens.colors.text_primary  # ✅ 从当前主题获取文本颜色

# 3. 使用设计令牌常量
height = DesignTokens.size.HEIGHT_LARGE  # ✅ 40px
radius = DesignTokens.border_radius.RADIUS_BUTTON  # ✅ 4px
spacing = DesignTokens.spacing.SPACING_2  # ✅ 8px

# 4. 直接传递逻辑像素给渲染API
context.draw_rectangle(rect, border_width=1, radius=DesignTokens.border_radius.RADIUS_BUTTON)

# 5. 事件坐标已经是逻辑像素
if self._contains_point(event.data.x, event.data.y):
    # 直接使用，不需要转换
```

#### ❌ 错误做法

```python
# 1. 手动缩放尺寸
dpi_scale = self.get_dpi_scale()
padding = ThemeSizes.scale(10, dpi_scale)  # ❌ 不要这样做

# 2. 硬编码颜色
bg_color = '#409EFF'  # ❌ 应该从主题获取
bg_color = (64, 158, 255)  # ❌ 应该从主题获取

# 3. 硬编码尺寸
height = 40  # ❌ 应该使用 DesignTokens.size.HEIGHT_LARGE
font_size = 14  # ❌ 应该使用 DesignTokens.typography.FONT_SIZE_BASE

# 4. 混合使用逻辑和物理像素
x_logical = self.x
y_physical = ThemeSizes.scale(10, dpi_scale)
rect = Rect(x_logical, y_physical, ...)  # ❌ 单位不一致
```

### 6.3 常见组件模式

#### 模式1：带子组件的容器

```python
class Card(Component):
    def __init__(self, child=None, **kwargs):
        super().__init__(**kwargs)
        self.child = child
        self.padding = 20
    
    def layout(self, constraints):
        if not self.child:
            return constraints.constrain(0, 0)
        
        # 减去padding
        inner = BoxConstraints(
            max_width=constraints.max_width - 2*self.padding,
            max_height=constraints.max_height - 2*self.padding
        )
        
        child_w, child_h = self.child.layout(inner)
        
        # 放置子组件
        self.child.set_bounds_internal(self.padding, self.padding, child_w, child_h)
        
        # 计算自己的尺寸
        final_w = child_w + 2*self.padding
        final_h = child_h + 2*self.padding
        
        self.width, self.height = constraints.constrain(final_w, final_h)
        return (self.width, self.height)
    
    def render(self, context):
        # 绘制卡片背景
        rect = Rect(self.x, self.y, self.width, self.height)
        context.draw_rectangle(rect, fill_color=Color(255,255,255), radius=8)
        
        # 渲染子组件
        if self.child:
            self.child.render(context)
```

#### 模式2：状态组件

```python
class ToggleButton(Component):
    def __init__(self, text="切换"):
        super().__init__()
        self.text = text
        self.toggled = False
    
    def handle_event(self, event):
        if event.type == EventType.MOUSE_CLICK:
            self.toggled = not self.toggled  # 切换状态
            self.mark_render_dirty()
            
            # 触发自定义事件
            if hasattr(self, 'on_toggle'):
                self.on_toggle(self.toggled)
            
            return True
        return False
    
    def render(self, context):
        # 根据状态选择颜色
        bg_color = ThemeColors.PRIMARY if self.toggled else ThemeColors.BORDER_BASE
        
        rect = Rect(self.x, self.y, self.width, self.height)
        context.draw_rectangle(rect, fill_color=Color.from_tuple(
            ThemeColors.to_rgb(bg_color)
        ))
        
        context.draw_text(str(self.text), rect, Font(14), Color(255,255,255))
```

### 6.4 调试技巧

#### 打印布局信息

```python
class Component:
    def render(self, context):
        # 首次渲染时打印调试信息
        if not hasattr(self, '_debug_printed'):
            print(f"[{type(self).__name__}] pos=({self.x},{self.y}) "
                  f"size=({self.width}x{self.height})")
            self._debug_printed = True
        
        # ... 正常渲染
```

#### 绘制调试边框

```python
def render_debug_border(self, context, color=(255, 0, 0)):
    """绘制调试边框"""
    rect = Rect(self.x, self.y, self.width, self.height)
    context.draw_rectangle(
        rect,
        fill_color=None,
        border_color=Color(*color),
        border_width=1
    )
```

---

## 📚 附录

### A. 完整项目结构

```
gui/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── reactive.py          # 响应式数据系统（已废弃，请使用Signal）
│   └── reactive_enhanced.py # 增强响应式系统（Signal/Computed/Effect）⭐
├── platform/
│   ├── __init__.py
│   ├── events.py            # 事件系统
│   ├── rendering.py         # 渲染接口
│   ├── windowing.py         # 窗口接口
│   ├── windows_renderer.py  # Windows渲染实现
│   └── windows_window_manager.py  # Windows窗口管理
├── theme/
│   ├── __init__.py          # 主题模块导出
│   ├── tokens.py            # 设计令牌系统 ⭐
│   ├── manager.py           # 主题管理器 ⭐
│   └── styles.py            # 样式导入入口
└── ui/
    ├── __init__.py          # UI组件统一导出
    ├── core.py              # Component基类 ⭐
    ├── window.py            # Window窗口组件
    ├── scrollbar.py         # 滚动条组件
    ├── router_view.py       # 路由视图组件
    ├── control_flow.py      # 控制流组件（ForEach等）
    ├── form/                # 表单组件文件夹 ⭐
    │   ├── input.py         # Input输入框
    │   ├── checkbox.py      # Checkbox复选框
    │   ├── radio.py         # Radio单选按钮
    │   ├── slider.py        # Slider滑块
    │   └── switch.py        # Switch开关
    ├── layouts/             # 布局组件文件夹 ⭐
    │   ├── column.py
    │   ├── row.py
    │   ├── stack.py
    │   └── ...
    ├── display/             # 展示组件文件夹 ⭐
    │   ├── button.py
    │   ├── text.py
    │   ├── tag.py
    │   └── ...
    └── feedback/            # 反馈组件文件夹 ⭐
        ├── dialog.py        # 对话框
        ├── message.py       # 消息提示
        ├── notification.py  # 通知提醒
        ├── tooltip.py       # 文字提示
        └── loading.py       # 加载动画
```

### B. 关键类关系图

```
Component (基类)
  ├─ Button, Text, Tag, Badge, ... (显示组件 - display/)
  ├─ Input, Checkbox, Radio, Slider, Switch (表单组件 - form/)
  ├─ Column, Row, Stack, Container, ... (布局组件 - layouts/)
  ├─ Dialog, Message, Notification, Tooltip, Loading (反馈组件 - feedback/)
  └─ ForEach, Conditional, SwitchCase (控制流组件 - control_flow.py)

BoxConstraints
  └─ 用于Component.layout()

响应式系统 ⭐
  ├─ ReactiveValue[T]    # 抽象基类（统一接口）
  ├─ Signal[T]           # 类型安全的响应式原语
  ├─ Computed[T]         # 计算属性（自动追踪依赖）
  ├─ effect()            # 副作用管理
  └─ StateManager        # 状态管理器 + 批量更新

生命周期管理 ⭐
  ├─ before_mount()      # 挂载前（数据预加载、验证）
  ├─ on_mount()          # 挂载后（启动定时器、建立连接）
  ├─ on_unmount()        # 卸载前（清理资源）
  ├─ mount()             # 触发挂载生命周期
  ├─ unmount()           # 触发卸载生命周期
  └─ cleanup()           # 自动清理（调用unmount + 取消订阅 + 停止动画）

DesignTokens (设计令牌系统) ⭐
  ├─ ColorTokens          # 颜色令牌
  ├─ TypographyTokens     # 字体令牌
  ├─ SpacingTokens        # 间距令牌
  ├─ SizeTokens           # 尺寸令牌
  ├─ BorderRadiusTokens   # 圆角令牌
  ├─ ShadowTokens         # 阴影令牌
  ├─ AnimationTokens      # 动画令牌
  ├─ BreakpointTokens     # 断点令牌
  └─ ZIndexTokens         # Z-Index令牌

ThemeManager (主题管理器) ⭐
  ├─ light theme          # 浅色主题
  ├─ dark theme           # 深色主题
  └─ custom themes        # 自定义主题

WindowsWindowManager
  ├─ 物理↔逻辑像素转换
  └─ 事件分发

WindowsGraphicsContext
  ├─ 逻辑→物理像素转换
  └─ GDI绘图
```

### C. 常用API速查

#### 响应式API

```python
from tiny_gui.core import Signal, Computed, effect, StateManager, ReactiveValue

# ReactiveValue - 抽象基类（统一接口）
# Signal和Computed都继承ReactiveValue，提供统一的类型检查

# 创建响应式状态

count = Signal[int](0)
name = Signal[str]("Alice")
items = Signal[list]([])

# 订阅变化
unsubscribe = count.subscribe(lambda v: print(f"New value: {v}"))
count.value = 10  # 输出: New value: 10
unsubscribe()     # 取消订阅

# 计算属性（自动追踪依赖）
double_count = Computed(lambda: count.value * 2)
print(double_count.value)  # 20

# 副作用管理
effect(lambda: print(f"Count changed to: {count.value}"))

# 状态管理器 + 批量更新
class AppState(StateManager):
    def __init__(self):
        super().__init__()
        self.count = Signal(0)
        self.name = Signal("Counter")
        self.double = Computed(lambda: self.count.value * 2)

state = AppState()
with state.batch():
    state.count.value = 10
    state.name.value = "Updated"
# 只触发一次通知
```

**响应式架构层次：**
```
ReactiveValue (抽象基类)
  ├─ Signal[T]          # 可写的响应式状态
  └─ Computed[T]        # 只读的计算属性
  
组件中的使用：
  ├─ text: Union[str, ReactiveValue]  # 统一类型标注
  └─ isinstance(text, ReactiveValue)   # 简化类型检查
```

# 在组件中使用
class MyComponent(Component):
    def __init__(self):
        super().__init__()
        self.count = Signal[int](0)
        
        # 订阅信号，自动标记布局脏
        self.subscribe_reactive(self.count, lambda v: self.update())
    
    def cleanup(self):
        super().cleanup()  # 自动取消所有订阅
```

#### 主题API

```python
from tiny_gui.theme import DesignTokens, theme_manager, toggle_dark_mode

# 获取颜色（从当前主题）
color = DesignTokens.colors.primary           # 主色
color = DesignTokens.colors.text_primary      # 主要文本颜色
color = DesignTokens.colors.bg_white          # 白色背景

# 使用设计令牌
height = DesignTokens.size.HEIGHT_LARGE              # 40px
font_size = DesignTokens.typography.FONT_SIZE_BASE   # 14px
spacing = DesignTokens.spacing.SPACING_2             # 8px
radius = DesignTokens.border_radius.RADIUS_BUTTON    # 4px

# 切换主题
theme_manager.set_theme('light')       # 切换到浅色主题
theme_manager.set_theme('dark')        # 切换到深色主题
toggle_dark_mode()                      # 切换深色/浅色模式

# 创建自定义主题
custom_theme = theme_manager.create_custom_theme(
    name='my_theme',
    base_theme='light',
    overrides={'primary': '#FF5722'}
)
```

#### 组件API

```python
# 布局
component.layout(BoxConstraints.expand())
component.get_preferred_size()

# 渲染
component.render(context)

# 事件
component.on(EventType.MOUSE_CLICK, callback)
component.handle_event(event)

# 脏标记
component.mark_layout_dirty()
component.mark_render_dirty()
```

#### 渲染API

```python
# 绘制矩形
context.draw_rectangle(rect, fill_color, border_color, border_width, radius)

# 绘制文本
context.draw_text(text, rect, font, color, align_center)

# 测量文本
width, height = context.measure_text(text, font)
```

---

## 🎯 总结

本GUI框架采用现代化的架构设计：

1. **主题系统** - Element Plus风格，完整的设计令牌体系（Design Tokens）
2. **布局系统** - Flutter风格约束布局，逻辑像素
3. **渲染系统** - 三层架构，自动DPI缩放
4. **事件系统** - 冒泡机制，逻辑像素坐标
5. **路由系统** - Web风格的页面导航，支持参数化路由和路由守卫
6. **响应式系统** - Signal类型安全支持，Computed自动计算，Effect副作用管理

**核心原则：**
- ✅ 组件层只关心业务逻辑，使用逻辑像素
- ✅ 所有显示属性（颜色、字体、间距、圆角、尺寸）统一使用设计令牌
- ✅ 样式统一定义在主题系统，支持动态切换
- ✅ 渲染层负责平台适配和DPI转换
- ✅ 事件从叶子节点向上冒泡
- ✅ 路由系统提供声明式的页面导航
- ✅ **响应式数据** - Signal类型安全，Computed自动追踪，Effect副作用管理
- ✅ **组件自治** - 每个组件管理自己的状态和定时器
- ✅ **零耦合** - Window不依赖任何具体组件
- ✅ **通用机制** - 通过钩子方法实现扩展

**主题系统特性：**
- ✅ 8大设计令牌系统，100+个设计变量
- ✅ 支持浅色/深色/自定义主题的动态切换
- ✅ 组件参数默认为None，自动使用主题配置
- ✅ 灵活的自定义覆盖机制
- ✅ 语义化的命名规范

**架构优势：**
- ✅ **模块化** - feedback/、display/、layouts/ 清晰分离
- ✅ **可扩展** - 添加新组件无需修改Window
- ✅ **易维护** - 职责清晰，代码简洁
- ✅ **高性能** - 批量布局更新，双缓冲渲染

---

## ✅ 开发规范检查清单

在开发新组件时，请遵循以下检查清单：

### 平台无关性检查

- [ ] 组件中没有 `import ctypes` 或 `import win32api` 等平台特定导入
- [ ] 没有直接调用平台API（如 `user32.InvalidateRect`）
- [ ] 使用 `self.renderer.invalidate()` 触发重绘
- [ ] 使用 `self._trigger_repaint()` 而不是自己实现
- [ ] 需要平台功能时，通过renderer或window_manager的抽象接口

### 职责分离检查

- [ ] 文本对齐由组件计算，不是渲染器
- [ ] `draw_text` 调用时不传 `align_center` 参数
- [ ] 组件测量文本并计算精确位置
- [ ] 渲染器只负责绘制到指定位置

### 逻辑像素检查

- [ ] 所有坐标和尺寸使用浮点数（float）
- [ ] Rect的参数可以是小数（如 `Rect(10.5, 20.3, ...)`）
- [ ] 字体大小使用逻辑像素
- [ ] 不在组件中进行DPI转换

### 设计令牌检查

- [ ] 颜色使用 `DesignTokens.colors.xxx` 属性访问（如 `DesignTokens.colors.primary`）
- [ ] 避免使用 `get_color('xxx')` 字符串查找（已废弃）
- [ ] 字体大小使用 `DesignTokens.typography.FONT_SIZE_*`
- [ ] 间距使用 `DesignTokens.spacing.SPACING_*`
- [ ] 圆角使用 `DesignTokens.border_radius.RADIUS_*`
- [ ] 尺寸使用 `DesignTokens.size.HEIGHT_*`
- [ ] 没有硬编码的颜色值、字体大小、间距等

### 组件自治检查

- [ ] 组件自己管理定时器（如果有）
- [ ] 组件自己处理事件
- [ ] Window不依赖组件的具体实现
- [ ] 使用通用钩子方法（如 `on_timer`）

### 代码质量检查

- [ ] 组件文档完整（docstring）
- [ ] 关键逻辑有注释
- [ ] 参数有默认值（从DesignTokens获取）
- [ ] 支持响应式数据（Signal/Computed）
- [ ] 有适当的错误处理

---

遵循本文档的规范，可以快速开发出风格统一、DPI自适应、支持主题切换的高质量UI组件！