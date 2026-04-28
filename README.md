# Tiny GUI

> 基于 Element Plus 风格的现代化 Python GUI 框架  
> **版本：** 0.3.0 | **更新日期：** 2026-04-28

## ✨ 核心特性

- 🎨 **Element Plus 设计** - 现代化 UI 风格，美观大方
- 📐 **Flutter 风格布局** - 约束布局系统，逻辑像素自适应
- 🎯 **设计令牌体系** - 8 大令牌系统，100+ 设计变量，IDE 智能提示
- ⚡ **SolidJS 风格响应式** - 函数式 API，细粒度更新，自动依赖追踪
- 🔧 **h 函数声明式 UI** - 自动识别响应式属性，混合使用普通组件
- 🌱 **生命周期管理** - before_mount/on_mount/on_unmount，资源自动清理
- 🚀 **声明式开发** - ForEach、Conditional 等控制流组件
- 🎭 **主题切换** - 浅色/深色/自定义主题动态切换
- 🔌 **零耦合架构** - Window 不依赖具体组件，易于扩展
- 🖱️ **统一坐标系统** - WindowManager 自动转换鼠标坐标
- 📊 **Z 轴分层管理** - 统一的组件堆叠层级，渲染与事件一致
- 🧭 **路由系统** - 页面导航、参数传递、路由守卫、历史记录

---

## 📑 目录

- [🚀 快速开始](#-快速开始)
- [🏛️ 架构原则](#️-架构原则)
- [📦 组件库](#-组件库)
- [🎨 主题系统](#-主题系统)
  - [设计令牌系统](#设计令牌系统)
  - [主题切换](#主题切换)
  - [Z 轴管理器](#z-轴管理器)
  - [组件类型枚举 (ComponentType)](#组件类型枚举-componenttype-)
  - [组件尺寸枚举 (ComponentSize)](#组件尺寸枚举-componentsize-)
- [⚡ 响应式系统](#-响应式系统)
  - [SolidJS 风格 API](#solidjs-风格-api)
  - [h 函数声明式 UI](#h-函数声明式-ui)
- [🌱 生命周期](#-生命周期)
- [🧭 路由系统](#-路由系统)
- [📚 API 参考](#-api-参考)
- [✅ 开发规范](#-开发规范)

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
# 完整组件演示
python examples/demo_all_components.py

# SolidJS 风格响应式示例（推荐）⭐
python examples/demo_solidjs_style.py

# h 函数示例（推荐）⭐
python examples/demo_h_simple.py
python examples/demo_h_mixed.py

# 生命周期示例（推荐）
python examples/demo_lifecycle.py

# 路由系统示例（推荐）⭐
python examples/demo_router.py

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

## 🏛️ 架构原则

Tiny GUI 遵循严格的设计原则，确保代码的可维护性、扩展性和跨平台潜力。详细的设计文档请参考 [ARCHITECTURE.md](docs/ARCHITECTURE.md)。

### 1. 分层架构与职责分离 (Layered Architecture)

系统严格划分为三层，各层之间通过明确的接口交互：

| 层级 | 职责 | 示例模块 |
| :--- | :--- | :--- |
| **平台层 (Platform)** | **翻译与转发**。负责调用操作系统 API，将底层消息转换为框架统一的 `Event` 对象，并分发给对应的 `Window`。**严禁包含任何 UI 业务逻辑。** | `windows_window_manager.py`, `rendering.py` |
| **窗口层 (Window)** | **调度与管理**。作为根组件，管理其内部的生命周期、渲染循环、焦点状态 (`FocusManager`) 和 Z轴顺序 (`ZIndexManager`)。它是 UI 逻辑的入口。 | `window.py` |
| **组件层 (Component)** | **自治与表现**。每个组件负责自身的布局计算、事件响应和视觉渲染。组件应尽可能保持无状态或状态内聚。 | `input.py`, `button.py`, `core.py` |

**关键规则：**
*   **平台层不感知焦点**：`PlatformWindowManager` 不知道谁是焦点，它只负责把键盘事件扔给 `Window`。
*   **窗口层统一管理**：`Window` 拥有独立的 `FocusManager` 实例，负责决定谁该接收键盘输入。

### 2. 逻辑像素与 DPI 缩放 (Logical Pixels & DPI Scaling)

为了保证在不同分辨率屏幕下的显示一致性，框架全面采用**逻辑像素**体系：

*   **组件坐标**：所有组件的 `x, y, width, height` 均使用逻辑像素（浮点数）。
*   **自动转换**：渲染层在调用底层绘图 API 时，自动根据当前窗口的 DPI 缩放比例将逻辑像素转换为物理像素。
*   **禁止硬编码**：组件开发中严禁直接使用物理像素值进行布局计算。

### 3. 组件自治与生命周期 (Component Autonomy)

*   **自包含渲染**：组件的 `render` 方法应独立完成绘制，不依赖外部上下文的状态。
*   **生命周期钩子**：提供 `before_mount`, `on_mount`, `on_unmount` 等标准钩子，用于资源初始化与清理。
*   **事件冒泡**：事件从目标组件开始，沿 `parent` 链向上传播。组件可以通过 `event.stop_propagation()` 拦截事件。

### 4. 响应式数据驱动 (Reactive Data Flow)

*   **Signal & Computed**：推荐使用 `Signal` 和 `Computed` 管理组件状态。
*   **自动订阅**：组件通过 `subscribe_reactive` 订阅数据变化，当数据更新时自动触发 `mark_layout_dirty()` 和重绘。
*   **避免手动刷新**：尽量减少直接调用 `_trigger_repaint()`，优先通过响应式系统驱动 UI 更新。

### 5. 主题与设计令牌 (Theming & Design Tokens)

*   **统一调色板**：所有颜色、间距、圆角必须通过 `DesignTokens` 获取，禁止在组件中硬编码十六进制颜色值。
*   **动态切换**：框架支持运行时切换主题（Light/Dark），组件应通过监听主题变更或引用 Token 自动适配。

### 6. 平台无关性目标 (Platform Agnostic Goal)

虽然目前主要实现为 Windows 平台，但架构设计需为跨平台预留空间：
*   **抽象接口**：平台功能（如窗口管理、渲染）必须通过 `IWindowManager`, `IGraphicsContext` 等接口定义。
*   **逻辑下沉**：复杂的 UI 交互逻辑（如输入法处理、拖拽选择）应尽量在组件层或窗口层实现，而非绑定在特定平台的消息处理中。

### 7. Web 标准事件处理 (Web-Standard Event Handling) ⭐

Tiny GUI 的事件系统遵循 **Web DOM 事件标准**：

#### 核心原则

1. **三阶段事件流**
   - **捕获阶段**：Window → 父组件 → ... → 目标父组件
   - **目标阶段**：触发目标组件的事件处理器
   - **冒泡阶段**：目标父组件 → ... → Window

2. **统一坐标系**
   - 所有鼠标事件的坐标（`event.mouse.x/y`）都是**相对于窗口客户区的逻辑像素**
   - 组件使用 `get_absolute_position()` 获取绝对位置，然后计算相对坐标
   
   ```python
   # ✅ 正确方式
   abs_x, abs_y = self.get_absolute_position()
   local_x = event.mouse.x - abs_x
   local_y = event.mouse.y - abs_y
   ```

3. **事件对象属性**
   - `event.target`：最初触发事件的组件（固定不变）
   - `event.current_target`：当前正在处理事件的组件（随冒泡变化）
   - `event.stop_propagation()`：停止事件传播

4. **最佳实践**
   - 不要在组件中手动计算绝对坐标，使用 `get_absolute_position()`
   - 如果修改了 `mouse_data`，必须立即恢复原始值
   - 合理使用 `stop_propagation()`，只在确实需要时停止冒泡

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

### h 函数声明式 UI

`h` 函数是 Tiny GUI 提供的声明式 UI 构建工具，能够**自动识别响应式属性**并建立细粒度订阅。

#### 基础用法

```python
from tiny_gui import h, create_signal
from tiny_gui.ui import Window, Column, Text, Button

count, set_count = create_signal(0)

window = h(Window,
    title="Counter",
    width=400,
    height=300,
    children=[
        h(Column,
            padding=20,
            children=[
                # ✅ 响应式属性 - 自动订阅 count
                h(Text, text=count, font_size=24),
                
                # ✅ 普通属性 - 直接设置
                h(Button,
                    text="+1",
                    on_click=lambda: set_count(count() + 1)
                )
            ]
        )
    ]
)

window.run()
```

#### 混合使用（推荐）⭐

h 函数支持**混合使用普通组件对象**，不需要每个子组件都用 h() 包裹：

```python
from tiny_gui import h, create_signal
from tiny_gui.ui import Window, Column, Text, Button, SizedBox

count, set_count = create_signal(0)

window = h(Window,
    title="Mixed Usage",
    width=400,
    height=300,
    children=[
        # ✅ 直接使用普通 Column 组件
        Column(
            padding=20,
            children=[
                # ✅ 普通文本不需要 h
                Text(text="计数器", font_size=18),
                
                SizedBox(height=10),
                
                # ✅ 只有需要响应式的才用 h
                h(Text, text=count, font_size=32, bold=True),
                
                SizedBox(height=10),
                
                # ✅ 普通按钮不需要 h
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
   - h 函数检测哪些属性是 callable（getter 函数）
   - 排除事件处理器（`on_*` 开头的属性）

2. **创建细粒度订阅**：
   - 为每个响应式属性创建独立的 effect
   - 数据变化时只更新对应的组件属性

3. **调用组件的属性更新钩子**：
   - h 函数调用组件的 `on_property_update(prop_name, old_value, new_value)` 方法
   - 组件自己决定如何处理属性更新（清除缓存、标记布局脏、触发重绘等）
   - **h 函数不依赖具体组件的实现细节**，符合组件自治原则

4. **组件自治设计**：
   ```python
   # Component 基类提供统一接口
   class Component:
       def on_property_update(self, prop_name, old_value, new_value):
           # 默认实现：标记布局脏并触发重绘
           if hasattr(self, 'mark_layout_dirty'):
               self.mark_layout_dirty()
           if hasattr(self, '_trigger_repaint'):
               self._trigger_repaint()
   
   # Text 组件重写以处理缓存
   class Text(Component):
       def on_property_update(self, prop_name, old_value, new_value):
           if prop_name == 'text':
               self._measured_size = None  # 清除测量缓存
               self._lines = []
           super().on_property_update(prop_name, old_value, new_value)
   ```

#### 最佳实践

✅ **需要用 h 的情况**：
- 组件有响应式属性（getter 函数）
- 需要自动订阅数据变化

❌ **不需要用 h 的情况**：
- 组件所有属性都是静态值
- 组件没有响应式数据

```python
# ❌ 不推荐：不必要的 h 调用
h(Column,
    children=[
        h(Text, text="Hello"),  # 静态文本，不需要 h
        h(SizedBox, height=10),  # 静态尺寸，不需要 h
    ]
)

# ✅ 推荐：只在需要的地方用 h
Column(
    children=[
        Text(text="Hello"),      # 静态文本
        SizedBox(height=10),     # 静态尺寸
        h(Text, text=count),     # ✅ 响应式文本，需要 h
    ]
)
```

**详细文档：**
- [SolidJS 风格响应式示例](examples/demo_solidjs_style.py) ⭐
- [h 函数简单示例](examples/demo_h_simple.py) ⭐
- [h 函数混合使用示例](examples/demo_h_mixed.py) ⭐
- [h 函数完整指南](docs/GUIDE_h_function.md)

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
            self._trigger_repaint()
        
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
    
    # 脏标记
    def mark_layout_dirty(self): ...
    def mark_render_dirty(self): ...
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
```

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
from tiny_gui import create_signal, create_computed, create_effect, h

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

# h 函数 - 声明式 UI
window = h(Window,
    title="App",
    children=[
        h(Text, text=count)  # 自动订阅响应式属性
    ]
)
```

---

## ✅ 开发规范

### 检查清单

开发新组件时，请遵循以下规范：

#### 平台无关性
- [ ] 组件中没有 `import ctypes` 等平台特定导入
- [ ] 使用 `self._trigger_repaint()` 而非直接调用平台 API
- [ ] 通过 renderer 或 window_manager 的抽象接口访问平台功能

#### 职责分离
- [ ] 文本对齐由组件计算，不是渲染器
- [ ] 组件测量文本并计算精确位置
- [ ] 渲染器只负责绘制到指定位置

#### 逻辑像素
- [ ] 所有坐标和尺寸使用浮点数
- [ ] 不在组件中进行 DPI 转换
- [ ] 字体大小使用逻辑像素

#### 设计令牌
- [ ] 颜色使用 `DesignTokens.colors.xxx` 属性访问
- [ ] 字体大小使用 `DesignTokens.typography.FONT_SIZE_*`
- [ ] 间距使用 `DesignTokens.spacing.SPACING_*`
- [ ] 没有硬编码的颜色值、字体大小、间距等

#### 组件自治
- [ ] 组件自己管理定时器（如果有）
- [ ] 组件自己处理事件
- [ ] Window 不依赖组件的具体实现

#### 鼠标坐标
- [ ] 使用 `get_absolute_position()` 获取组件绝对位置
- [ ] 将窗口坐标转换为本地坐标：`local_x = event.mouse.x - abs_x`
- [ ] 不在组件中手动遍历父组件链计算绝对坐标
- [ ] 如果修改了 `mouse_data`，必须立即恢复原始值

### 常见错误

#### ❌ 错误 1：坐标系不匹配

```python
# 错误：self.x/y 是相对于父组件的坐标，event.mouse.x/y 是窗口坐标
rel_x = event.mouse.x - self.x  # 坐标系不匹配！

# 正确：使用 get_absolute_position() 获取绝对位置
abs_x, abs_y = self.get_absolute_position()
rel_x = event.mouse.x - abs_x  # 都是窗口坐标，可以相减
```

#### ❌ 错误 2：硬编码颜色

```python
# 错误
color = Color.from_rgb(64, 158, 255)

# 正确
color_hex = DesignTokens.colors.primary
rgb = DesignTokens.colors.to_rgb(color_hex)
color = Color.from_tuple(rgb)
```

#### ❌ 错误 3：平台相关代码

```python
# 错误
import ctypes
user32.InvalidateRect(hwnd, None, False)

# 正确
self._trigger_repaint()
```

---

## 📂 项目结构

```
tiny_gui/
├── src/tiny_gui/
│   ├── core/              # 核心模块
│   │   ├── reactive.py           # SolidJS 风格响应式系统 ⭐
│   │   ├── h_function.py         # h 函数声明式 UI ⭐
│   │   ├── router.py             # 路由系统
│   │   ├── timer_manager.py      # 定时器管理
│   │   └── zindex.py             # Z 轴管理
│   ├── platform/          # 平台适配层
│   │   ├── windows_renderer.py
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
│   ├── demo_h_simple.py       # h 函数简单示例 ⭐
│   ├── demo_h_mixed.py        # h 函数混合使用示例 ⭐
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
6. **h 函数** - 声明式 UI 构建，自动识别响应式属性 ⭐
7. **生命周期** - 三阶段管理，资源自动清理
8. **路由系统** - 页面导航、参数传递、路由守卫、历史记录

**核心优势：**
- ✅ **模块化** - 清晰的目录结构，职责分离
- ✅ **可扩展** - 添加新组件无需修改 Window
- ✅ **易维护** - 零耦合架构，组件自治
- ✅ **高性能** - 批量布局更新，双缓冲渲染
- ✅ **类型安全** - 完整的类型提示，IDE 智能提示
- ✅ **现代 API** - SolidJS 风格响应式，h 函数声明式 UI

---

**遵循本文档的规范，可以快速开发出风格统一、DPI 自适应、支持主题切换的高质量 UI 组件！**
