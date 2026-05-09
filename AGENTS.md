# Tiny GUI 开发要求

## 架构原则

### 1. 分层架构与职责分离

系统严格划分为三层，各层之间通过明确的接口交互：

| 层级 | 职责 | 示例模块 |
| :--- | :--- | :--- |
| **平台层 (Platform)** | **翻译与转发**。负责调用操作系统 API，将底层消息转换为框架统一的 `Event` 对象，并分发给对应的 `Window`。**严禁包含任何 UI 业务逻辑。** | `windows_window_manager.py`, `rendering.py` |
| **窗口层 (Window)** | **调度与管理**。作为根组件，管理其内部的生命周期、渲染循环、焦点状态 (`FocusManager`) 和 Z轴顺序 (`ZIndexManager`)。它是 UI 逻辑的入口。 | `window.py` |
| **组件层 (Component)** | **自治与表现**。每个组件负责自身的布局计算、事件响应和视觉渲染。组件应尽可能保持无状态或状态内聚。 | `input.py`, `button.py`, `core.py` |

**关键规则：**
- **平台层不感知焦点**：`PlatformWindowManager` 不知道谁是焦点，它只负责把键盘事件扔给 `Window`。
- **窗口层统一管理**：`Window` 拥有独立的 `FocusManager` 实例，负责决定谁该接收键盘输入。

### 2. 逻辑像素与 DPI 缩放

为了保证在不同分辨率屏幕下的显示一致性，框架全面采用**逻辑像素**体系：

- **组件坐标**：所有组件的 `x, y, width, height` 均使用逻辑像素（浮点数）。
- **自动转换**：渲染层在调用底层绘图 API 时，自动根据当前窗口的 DPI 缩放比例将逻辑像素转换为物理像素。
- **禁止硬编码**：组件开发中严禁直接使用物理像素值进行布局计算。

### 3. 组件自治与生命周期

- **自包含渲染**：组件的 `render` 方法应独立完成绘制，不依赖外部上下文的状态。
- **生命周期钩子**：提供 `before_mount`, `on_mount`, `on_unmount` 等标准钩子，用于资源初始化与清理。
- **事件冒泡**：事件从目标组件开始，沿 `parent` 链向上传播。组件可以通过 `event.stop_propagation()` 拦截事件。

### 4. 响应式数据驱动

- **Signal & Computed**：推荐使用 `Signal` 和 `Computed` 管理组件状态。
- **自动订阅**：组件通过 `subscribe_reactive` 订阅数据变化，当数据更新时自动触发 `request_layout()` 或 `request_repaint()`。
- **Flutter 风格布局**：每帧从根组件开始单次遍历布局，无需脏标记系统。

### 5. Flutter 风格布局系统

采用 **纯 Flutter 风格的约束驱动布局系统**，遵循黄金规则：

> **"Constraints go down. Sizes go up. Parent sets position."**
> （约束向下传递，尺寸向上传递，父组件设置位置）

#### 核心原则

1. **唯一的布局入口**：`layout(constraints)` 是组件计算尺寸的唯一方法
2. **约束向下传递**：父组件为子组件创建约束并调用其 `layout()` 方法
3. **尺寸向上传递**：子组件返回自己的实际尺寸给父组件
4. **父组件决定位置**：父组件在布局完成后设置子组件的位置

#### 布局流程

```python
def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
    """
    Flutter 风格布局 - 唯一的布局入口

    流程：
    1. 接收父组件的约束
    2. 如果有子组件，为它们创建约束并调用它们的 layout()
    3. 根据自身内容和子组件尺寸计算自己的大小
    4. 设置 self.width 和 self.height
    5. 返回 (width, height)
    """
    self.width = min(100, constraints.max_width)
    self.height = 30
    return (self.width, self.height)
```

#### 三种典型的布局行为

**1. 尽可能大的组件**（如 Window、某些 Container）
```python
def layout(self, constraints):
    self.width = constraints.max_width
    self.height = constraints.max_height
    return (self.width, self.height)
```

**2. 和子组件一样大的组件**（如 Transform、Opacity）
```python
def layout(self, constraints):
    if self.child:
        child_w, child_h = self.child.layout(constraints)
        self.width = child_w + padding * 2
        self.height = child_h + padding * 2
    else:
        self.width = 0
        self.height = 0
    return (self.width, self.height)
```

**3. 特定尺寸的组件**（如 Text、Button、Image）
```python
def layout(self, constraints):
    content_size = self.calculate_content_size()
    self.width = min(content_size.width, constraints.max_width)
    self.height = content_size.height
    return (self.width, self.height)
```

#### 容器组件示例（Column）

```python
class Column(Component):
    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self.children:
            self.width = 0
            self.height = 0
            return (0, 0)

        max_width = 0
        total_height = 0

        for child in self.children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width - self.padding * 2,
                min_height=0,
                max_height=float('inf')
            )

            child_w, child_h = child.layout(child_constraints)

            max_width = max(max_width, child_w)
            total_height += child_h + self.spacing

        self.width = max_width + self.padding * 2
        self.height = total_height - self.spacing + self.padding * 2

        current_y = self.padding
        for child in self.children:
            child.set_bounds_internal(
                self.padding,
                current_y,
                child.width,
                child.height
            )
            current_y += child.height + self.spacing

        return (self.width, self.height)
```

#### 最佳实践

✅ **推荐做法**：
- 直接在 `layout()` 中根据约束和内容计算尺寸
- 容器组件先布局子组件，再计算自己的尺寸
- 使用 `set_bounds_internal()` 设置子组件位置（不触发重新布局）

❌ **避免做法**：
- 不要在 `render()` 中计算尺寸
- 不要忽略父组件传递的约束
- 不要在 `layout()` 中手动遍历父组件链

### 6. 主题与设计令牌

- **统一调色板**：所有颜色、间距、圆角必须通过 `DesignTokens` 获取，禁止在组件中硬编码十六进制颜色值。
- **动态切换**：框架支持运行时切换主题（Light/Dark），组件应通过监听主题变更或引用 Token 自动适配。

### 7. 平台无关性目标

虽然目前主要实现为 Windows 平台，但架构设计需为跨平台预留空间：
- **抽象接口**：平台功能（如窗口管理、渲染）必须通过 `IWindowManager`, `IGraphicsContext` 等接口定义。
- **逻辑下沉**：复杂的 UI 交互逻辑（如输入法处理、拖拽选择）应尽量在组件层或窗口层实现，而非绑定在特定平台的消息处理中。

### 8. Web 标准事件处理

事件系统遵循 **Web DOM 事件标准**：

#### 核心原则

1. **三阶段事件流**
   - **捕获阶段**：Window → 父组件 → ... → 目标父组件
   - **目标阶段**：触发目标组件的事件处理器
   - **冒泡阶段**：目标父组件 → ... → Window

2. **统一坐标系**
   - 所有鼠标事件的坐标（`event.mouse.x/y`）都是**相对于窗口客户区的逻辑像素**
   - 组件使用 `get_absolute_position()` 获取绝对位置，然后计算相对坐标

   ```python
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

## 开发规范检查清单

### 平台无关性
- [ ] 组件中没有 `import ctypes` 等平台特定导入
- [ ] 使用 `self.request_repaint()` 而非直接调用平台 API
- [ ] 通过 renderer 或 window_manager 的抽象接口访问平台功能

### 职责分离
- [ ] 文本对齐由组件计算，不是渲染器
- [ ] 组件测量文本并计算精确位置
- [ ] 渲染器只负责绘制到指定位置

### 逻辑像素
- [ ] 所有坐标和尺寸使用浮点数
- [ ] 不在组件中进行 DPI 转换
- [ ] 字体大小使用逻辑像素

### 设计令牌
- [ ] 颜色使用 `DesignTokens.colors.xxx` 属性访问
- [ ] 字体大小使用 `DesignTokens.typography.FONT_SIZE_*`
- [ ] 间距使用 `DesignTokens.spacing.SPACING_*`
- [ ] 没有硬编码的颜色值、字体大小、间距等

### 组件自治
- [ ] 组件自己管理定时器（如果有）
- [ ] 组件自己处理事件
- [ ] Window 不依赖组件的具体实现

### 鼠标坐标
- [ ] 使用 `get_absolute_position()` 获取组件绝对位置
- [ ] 将窗口坐标转换为本地坐标：`local_x = event.mouse.x - abs_x`
- [ ] 不在组件中手动遍历父组件链计算绝对坐标
- [ ] 如果修改了 `mouse_data`，必须立即恢复原始值

---

## 常见错误

### 坐标系不匹配

```python
# 错误：self.x/y 是相对于父组件的坐标，event.mouse.x/y 是窗口坐标
rel_x = event.mouse.x - self.x  # 坐标系不匹配！

# 正确：使用 get_absolute_position() 获取绝对位置
abs_x, abs_y = self.get_absolute_position()
rel_x = event.mouse.x - abs_x  # 都是窗口坐标，可以相减
```

### 硬编码颜色

```python
# 错误
color = Color.from_rgb(64, 158, 255)

# 正确
color_hex = DesignTokens.colors.primary
rgb = DesignTokens.colors.to_rgb(color_hex)
color = Color.from_tuple(rgb)
```

### 平台相关代码

```python
# 错误
import ctypes
user32.InvalidateRect(hwnd, None, False)

# 正确
self.request_repaint()
```

---

## Enum 使用规范

### 组件类型枚举 (ComponentType)

使用 `ComponentType` 枚举来定义组件的类型，避免字符串拼写错误。

```python
from tiny_gui.theme import ComponentType

# ✅ 推荐方式：直接使用 Enum
Button(text="确认", type=ComponentType.PRIMARY)
Button(text="取消", type=ComponentType.DEFAULT)
Button(text="删除", type=ComponentType.DANGER)

# ❌ 避免：使用字符串（容易拼写错误）
Button(text="确认", type="primay")  # 拼写错误！
```

**可用的组件类型：** `ComponentType.DEFAULT`, `ComponentType.PRIMARY`, `ComponentType.SUCCESS`, `ComponentType.WARNING`, `ComponentType.DANGER`, `ComponentType.INFO`

### 组件尺寸枚举 (ComponentSize)

使用 `ComponentSize` 枚举来定义组件的尺寸，确保尺寸一致性。

```python
from tiny_gui.theme import ComponentSize

# ✅ 推荐方式：直接使用 Enum
Button(text="小按钮", size=ComponentSize.SMALL)
Button(text="默认按钮", size=ComponentSize.DEFAULT)
Button(text="大按钮", size=ComponentSize.LARGE)

# ❌ 避免：使用字符串（容易拼写错误）
Button(text="小按钮", size="smal")  # 拼写错误！
```

**可用的组件尺寸：** `ComponentSize.SMALL` (24px), `ComponentSize.DEFAULT` (32px), `ComponentSize.LARGE` (40px)

### Enum 使用优势

1. **类型安全**：编译时检查，避免运行时错误
2. **IDE 自动补全**：输入 `ComponentType.` 后自动提示所有可用选项
3. **防止拼写错误**：不需要记忆字符串，减少人为错误
4. **重构友好**：修改枚举名称会同步更新所有引用
5. **代码可读性**：`ComponentType.DANGER` 比 `'danger'` 更有语义
6. **内部存储一致**：组件内部也存储 Enum，方便比较和判断