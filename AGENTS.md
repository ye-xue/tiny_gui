# Tiny GUI 开发要求

## 文档分工原则

本项目维护两份核心文档，面向不同读者，职责严格分离：

| | README.md | AGENTS.md |
|:---|:---|:---|
| **读者** | **使用者**（用框架开发应用的人） | **开发者**（给框架写代码的人 / AI Agent） |
| **核心问题** | "怎么用？" | "怎么写？" |
| **语气** | 推销式、展示特性 | 约束式、规定规范 |
| **内容性质** | API 用法、示例代码 | 架构原则、编码规范、禁止事项 |

### README.md 应放的内容

- 项目介绍、核心特性列表
- 快速开始（安装、Hello World）
- 组件库一览（有哪些可用）
- API 用法示例（每个功能 3-5 行简洁示例）
- 项目结构概览
- 文档/示例链接

**关键原则：告诉用户"能做什么"和"怎么用"，保持精简。**

### AGENTS.md 应放的内容

- 架构原则（分层约束、职责边界）
- 编码规范（命名、参数顺序、property 定义）
- 禁止事项（"严禁"、"不要"、"禁止"）
- 设计决策（为什么这样设计）
- 常见陷阱（容易犯的错和正确做法）
- 内部约定（init_props 规范、Enum 内部存储规范、visible 代理模式）

**关键原则：告诉开发者"必须怎么做"和"不能怎么做"，必须详尽。**

### 不属于任何一份文档的内容

- 详细教程（如响应式系统完整教程）→ 放 `docs/GUIDE_*.md`
- 速查表（如路由 API 速查）→ 放 `docs/CHEATSHEET_*.md`
- 内部实现细节（如 `_SIZE_CONFIG` 映射表）→ 只放 AGENTS.md，不放 README

### 判断标准

> **"用户需要知道这个才能用框架吗？"**
> - 是 → README.md
> - 否，但开发者需要知道才能写对代码 → AGENTS.md
> - 都不需要，是深入教程 → docs/GUIDE_*.md

---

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
- **三阶段事件流**：事件遵循 Web DOM 标准，与 `addEventListener` 行为一致。`on()` 注册的回调在目标阶段和冒泡阶段都会触发；`on(capture=True)` 注册的回调只在捕获阶段触发。任何阶段可通过 `event.stop_propagation()` 停止传播。

### 4. 响应式数据驱动

- **Signal & Computed**：推荐使用 `Signal` 和 `Computed` 管理组件状态。
- **自动订阅**：组件通过 `subscribe_reactive` 订阅数据变化，当数据更新时自动触发 `request_layout()` 或 `request_repaint()`。
- **Flutter 风格布局**：每帧从根组件开始单次遍历布局，无需脏标记系统。

#### 响应式属性传递规范

**核心原则：组件不自行解析 callable，所有响应式绑定统一走 `init_props`。**

- 组件构造器中需要响应式变化的属性，**必须**通过 `init_props()` 传递，由框架的 `_setup_reactive_subscriptions` → `bind()` 统一处理。
- 组件内部实现（如 `_get_text()`、`render()`）**不得**自行判断 `callable()` 并调用，这会导致双重解析和不可预期的行为。
- 组件属性只接收两种值：**普通静态值**（如 `str`、`int`）或**响应式对象**（Signal/Computed getter）。不接受普通 `lambda` 作为动态值。
- `init_props` 内部会自动区分：响应式值创建订阅并同步，非响应式值直接 `setattr` 赋值。

```python
# ✅ 正确：text 走 init_props，框架自动处理响应式绑定
class Input(Component):
    def __init__(self, text="", ...):
        ...
        super().__init__(**kwargs)
        self.init_props(text=text, ...)

# ❌ 错误：直接赋值绕过响应式系统，signal getter 被当作普通函数存储
class Input(Component):
    def __init__(self, text="", ...):
        self.text = text  # 如果是 signal，self.text 变成函数对象

# ❌ 错误：组件内部自行判断 callable
def _get_text(self):
    if callable(self.text):
        return str(self.text())  # 组件不应关心这个
    return str(self.text)
```

**Demo 代码规范：**

- Demo 中需要响应式更新的属性，使用 `create_signal()` 创建，将 getter 传给组件。
- 需要响应信号变化的展示，使用 `Text(text=lambda: f"值: {signal()}")` 或 Computed。
- 不要在 demo 中将普通 `lambda` 作为组件的动态属性值。

### 5. Flutter 风格两阶段约束驱动布局

采用 **纯 Flutter 风格的约束驱动布局系统**，遵循黄金规则：

> **"Constraints go down. Sizes go up. Parent sets position."**
> （约束向下传递，尺寸向上传递，父组件设置位置）

#### 核心原则

1. **唯一的布局入口**：`layout(constraints)` 是组件计算尺寸的唯一方法
2. **约束向下传递**：父组件为子组件创建约束并调用其 `layout()` 方法
3. **尺寸向上传递**：子组件返回自己的实际尺寸给父组件
4. **父组件决定位置**：父组件在布局完成后通过 `set_bounds_internal()` 设置子组件位置

#### 两阶段布局（Row / Column）

Flex 容器（Row、Column）采用与 Flutter `RenderFlex.performLayout()` 相同的两阶段策略：

```
┌─ Phase 1: 测量（Measure）────────────────────────────┐
│  对所有非 flexible 子组件：                             │
│    child.layout(loose_cross_axis_constraints)          │
│      → max_height/width 可能是 inf（交叉轴尚未确定）     │
│      → 子组件返回自身首选尺寸                             │
│                                                        │
│  max_child_height = max(所有子组件高度)                  │
├───────────────────────────────────────────────────────┤
│  Phase 2: 再布局（Re-layout with tight cross-axis）    │
│  对所有非 flexible 子组件：                             │
│    child.layout(max_height = max_child_height)          │
│      → 交叉轴约束 now tight（已知 max_child_height）     │
│      → Divider/VerticalDivider 可以填满交叉轴 ✅          │
│      → 返回的尺寸作为最终尺寸                             │
├───────────────────────────────────────────────────────┤
│  Phase 3: 定位（Position）                             │
│  对所有子组件：                                         │
│    根据 cross_axis_align 计算交叉轴位置                  │
│    child.set_bounds_internal(x, y, w, h)               │
│      → 设置最终位置和尺寸                                │
└───────────────────────────────────────────────────────┘
```

**关键规则：**
- Phase 2 **跳过 Flexible 子组件**——它们的尺寸已在 Phase 1 中按 flex 比例精确分配
- 组件在 `layout()` 中根据 `constraints.max_height` 决定交叉轴尺寸，不依赖父容器状态
- `set_bounds_internal()` 只用于设置位置，**不应在其中修改子组件尺寸**（Divider 的水平模式除外）

#### 组件布局行为分类

| 分类 | 典型组件 | 布局策略 |
|:---|:---|:---|
| **Flex 容器** | Row, Column | 两阶段：测量 → tight re-layout → 定位 |
| **约束传递** | Container, Padding | 减少约束 → 布局子组件 → 加回 margin/padding |
| **叠加布局** | Stack | 统一约束 → 先布局非 Positioned → 再布局 Positioned |
| **流式布局** | Wrap | 单阶段：测量子组件 → 分行 → 定位 |
| **网格布局** | GridView | 单阶段：tight 列宽 → 测量子组件 → 定位 |
| **滚动容器** | ListView | 虚拟/普通：按主轴排列，交叉轴宽度固定 |
| **叶子组件** | Text, Button, Divider | 根据约束和内容直接计算尺寸 |

#### BoxConstraints 类型

```python
class BoxConstraints:
    tight(w, h)     # min==max，子组件必须精确为此尺寸
    loose(w, h)     # min==0, max==N，子组件最大不超过 N
    expand()        # min==0, max==inf，子组件可以任意大
    constrain(w, h) # 将尺寸 clamp 到约束范围内
```

#### 布局调用链

```
Window._on_paint()
  → window.layout(BoxConstraints.tight(window_w, window_h))
    → child.layout(child_constraints)
      → Row.layout()                      ← Phase 1: 测量
      → child.layout(tight_cross_axis)    ← Phase 2: tight re-layout
      → child.set_bounds_internal(x,y,w,h) ← Phase 3: 定位
    → update_absolute_position()
    → render()
```

#### 开发规范

✅ **必须**：
- 直接在 `layout()` 中根据约束和内容计算尺寸，设置 `self.width` 和 `self.height`
- Flex 容器必须执行 Phase 2 re-layout（跳过 Flexible 子组件）
- 使用 `set_bounds_internal()` 设置子组件位置，**不修改子组件尺寸**（除非子组件自身约定如此，如水平 Divider）
- 详细布局流程请参阅 `docs/GUIDE_layout.md`

❌ **严禁**：
- 在 `render()` 中计算尺寸
- 忽略父组件传递的约束
- 在 `layout()` 中手动遍历父组件链
- 在 `set_bounds_internal()` 中越权修改子组件尺寸（Divider 水平模式是唯一例外）

### 6. 主题与设计令牌

- **统一调色板**：所有颜色、间距、圆角必须通过 `DesignTokens` 获取，禁止在组件中硬编码十六进制颜色值。
- **动态切换**：框架支持运行时切换主题（Light/Dark），组件应通过监听主题变更或引用 Token 自动适配。

### 7. 平台无关性目标

虽然目前主要实现为 Windows 平台，但架构设计需为跨平台预留空间：
- **抽象接口**：平台功能（如窗口管理、渲染）必须通过 `IWindowManager`, `IGraphicsContext` 等接口定义。
- **逻辑下沉**：复杂的 UI 交互逻辑（如输入法处理、拖拽选择）应尽量在组件层或窗口层实现，而非绑定在特定平台的消息处理中。

### 8. 帧调度与动画系统

框架采用 **Flutter VSync 驱动模型** 实现动画与渲染的帧调度，确保动画流畅的同时不阻塞用户交互。

#### 8.1 整体架构

```
┌──────────────────────────────────────────────────────────────────┐
│                    Windows 消息循环                               │
│                                                                  │
│  WM_MOUSEMOVE / WM_KEYDOWN / ...   ← 高优先级：用户输入先处理     │
│       ↓                                                          │
│  WM_TIMER (0x0113)                 ← 最低优先级：动画帧后处理     │
│       ↓                                                          │
│  WM_PAINT (0x000F)                 ← 渲染                       │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

#### 8.2 帧调度流程（模拟 Flutter scheduleFrame）

```
AnimationController.forward()
       ↓
AnimationManager.register(animatable)
       ↓
AnimationManager._ensure_running() → Window.request_repaint()
       ↓
┌─────────────────────────────────────────────────────┐
│ Window._on_paint()                                  │
│                                                     │
│  1. AnimationManager._process_frame(delta)          │
│     → 遍历所有活跃 Animatable.on_animation_frame()  │
│     → 更新动画进度                                   │
│                                                     │
│  2. Layout → Paint (组件渲染)                        │
│                                                     │
│  3. if has_active_animations:                       │
│       if not _frame_scheduled:                      │
│         _frame_scheduled = True                     │
│         wm.schedule_repaint(hwnd)  ← 请求下一帧     │
│     else:                                           │
│       _frame_scheduled = False                      │
│       wm.stop_animation_timer(hwnd) ← 停止定时器    │
└─────────────────────────────────────────────────────┘
       ↓
┌─────────────────────────────────────────────────────┐
│ WindowManager.schedule_repaint(hwnd)                │
│                                                     │
│  refresh_rate = GetDeviceCaps(VREFRESH)  ← 显示器   │
│  frame_interval = 1000 / refresh_rate    ← 动态帧率 │
│  SetTimer(hwnd, TIMER_ID, frame_interval) ← 模拟VSync│
│                                                     │
│  60Hz → 16ms | 120Hz → 8ms | 144Hz → 7ms           │
└─────────────────────────────────────────────────────┘
       ↓
┌─────────────────────────────────────────────────────┐
│ WM_TIMER 到达（模拟 VSync 信号）                     │
│                                                     │
│  KillTimer(hwnd, TIMER_ID)  ← One-shot：立即停止    │
│  _frame_scheduled = False    ← 重置调度标志          │
│  InvalidateRect(hwnd)        ← 触发 WM_PAINT        │
└─────────────────────────────────────────────────────┘
```

#### 8.3 与 Flutter 的对照

| Flutter 概念 | tiny_gui 实现 | 作用 |
|---|---|---|
| `SchedulerBinding.scheduleFrame()` | `WindowManager.schedule_repaint(hwnd)` | 请求下一帧 |
| `_hasScheduledFrame` | `Window._frame_scheduled` | 防止重复调度 |
| VSync 信号 | `SetTimer` + `WM_TIMER` | 模拟 VSync 时序 |
| `handleBeginFrame()` | `WM_TIMER` → `InvalidateRect` → `WM_PAINT` | 帧回调 |
| 显示器刷新率 | `GetDeviceCaps(VREFRESH)` | 动态帧间隔 |
| `Ticker` | `Animatable` | 动画驱动接口 |
| `AnimationController` | `AnimationController` | 进度控制器 |

#### 8.4 关键设计原则

- **VSync 驱动**：不立即重绘，而是等待下一个"VSync"（`WM_TIMER`），帧率由显示器刷新率决定
- **先处理输入，再渲染**：`WM_TIMER` 是 Windows 最低优先级消息，用户输入事件（鼠标/键盘）总是先于动画帧处理
- **One-shot 定时器**：`WM_TIMER` 触发后立即 `KillTimer`，在 `_on_paint` 中按需重新 `SetTimer`，避免定时器堆积
- **`_frame_scheduled` 防重复**：当前帧未完成时不会重复调度，类似 Flutter 的 `_hasScheduledFrame`
- **动态帧间隔**：通过 `GetDeviceCaps(VREFRESH)` 查询显示器实际刷新率，自动适配 60Hz/120Hz/144Hz 等不同显示器
- **Delta 钳制**：`AnimationManager._MAX_DELTA = 1/15`（~67ms），防止窗口拖拽/挂起恢复后的动画大跳跃

#### 8.5 动画系统类图

```
Animatable (接口)
  ├── on_animation_frame(frame: AnimationFrame)
  └── is_animation_active() -> bool

AnimationController (Animatable)
  ├── forward() / reverse() / stop() / reset()
  ├── repeat(times, auto_reverse)
  ├── value -> float  (缓动后进度 0~1)
  ├── raw_value -> float  (线性进度 0~1)
  └── on_start / on_end / on_repeat 回调

AnimationGroup (Animatable)
  ├── ParallelAnimationGroup  — 并行播放
  └── SequentialAnimationGroup — 顺序播放

AnimationManager (窗口级)
  ├── register(animatable) / unregister(animatable)
  ├── _process_frame(delta) -> bool
  ├── has_active_animations() -> bool
  └── cleanup()  — 窗口关闭时调用

Curve (缓动曲线)
  ├── LinearCurve / EaseInCurve / EaseOutCurve / EaseInOutCurve
  └── CubicBezierCurve(x1, y1, x2, y2)

Tween (补间)
  ├── Tween(begin, end) — 数值插值
  └── ColorTween(begin, end) — 颜色插值
```

#### 8.6 动画使用示例

```python
from tiny_gui.core.animation import AnimationController, Curves, Tween

class Spinner(Component, Animatable):
    def __init__(self):
        self.controller = AnimationController(duration=1.0, curve=Curves.linear)
        self.controller.repeat(times=0, auto_reverse=False)  # 无限重复

    def on_mount(self):
        window = self.get_root_window()
        if window:
            window.animation_manager.register(self)
        self.controller.forward()

    def is_animation_active(self) -> bool:
        return self.controller.is_animation_active()

    def on_animation_frame(self, frame):
        self.controller.on_animation_frame(frame)
        self.request_repaint()

    def render(self, ctx):
        progress = self.controller.value  # 0.0 ~ 1.0
        angle = progress * 360
        # 使用 angle 绘制旋转动画...
```

#### 8.7 一次性/重复定时器

对于非动画的定时任务（如延迟操作、轮询），仍使用 `timer_manager`：

- **一次性定时器**：`timer_manager.set_timer(callback, interval_ms)`
- **重复定时器**：`timer_manager.set_interval(callback, interval_ms)`
- **主线程调度**：通过 `set_scheduler()` 将回调调度到主线程执行，避免 UI 更新的线程安全问题

#### 8.8 隐式动画组件（Implicit Animations）

隐式动画是 Flutter 风格的核心动画模式：**属性变化时自动执行动画过渡，子组件对动画零感知**。

与显式动画（需手动管理 `AnimationController`、实现 `Animatable` 接口）不同，隐式动画只需修改组件属性，动画自动触发。

##### 8.8.1 可用组件

| 组件 | 动画属性 | 内部机制 | 帧回调 |
|------|---------|---------|--------|
| `AnimatedOpacity` | `opacity` (0.0~1.0) | `Tween` 插值透明度 | `request_repaint()` |
| `AnimatedPositioned` | `left`, `top` | `Tween` 插值位移 | `request_repaint()` |
| `AnimatedScale` | `scale` | `Tween` 插值缩放 | `request_repaint()` |
| `AnimatedContainer` | `width`, `height`, `color` | `Tween` + `ColorTween` | `request_layout()` |

##### 8.8.2 使用示例

```python
from tiny_gui.ui.display.implicit_animations import (
    AnimatedOpacity, AnimatedPositioned, AnimatedScale, AnimatedContainer,
)

# 透明度动画 — 子组件对动画零感知
anim_opacity = AnimatedOpacity(
    opacity=1.0, duration=0.5,
    child=Text("Hello"),
)
anim_opacity.opacity = 0.3  # 自动从 1.0 动画过渡到 0.3

# 位置动画
anim_position = AnimatedPositioned(
    left=0, top=0, duration=0.5,
    child=Text("World"),
)
anim_position.left = 80  # 自动从 0 动画过渡到 80

# 缩放动画
anim_scale = AnimatedScale(
    scale=1.0, duration=0.5,
    child=Text("Scale"),
)
anim_scale.scale = 1.5  # 自动从 1.0 动画过渡到 1.5

# 容器动画 — 尺寸变化时子组件每帧重新布局
anim_container = AnimatedContainer(
    width=100, height=40, color=(64, 158, 255), duration=0.5,
    child=Text("Container"),
)
anim_container.width = 200   # 尺寸 + 颜色同时动画过渡
anim_container.height = 60
anim_container.color = (230, 162, 60)
```

##### 8.8.3 内部工作原理

```
属性 setter 被调用（如 anim.opacity = 0.3）
       ↓
比较新旧值，不同则：
  1. 获取当前动画插值作为 Tween.begin
  2. 新属性值作为 Tween.end
  3. 创建新 Tween，绑定到 CurvedAnimation
  4. AnimationController.reset() + forward()
  5. AnimationManager 接管帧调度
       ↓
每帧 AnimationManager._process_frame(delta)：
  → AnimationController 推进进度
  → Tween 计算当前插值
  → _on_animation_changed() 回调
       ↓
┌──────────────────────────────────────────────┐
│ _on_animation_changed():                     │
│                                              │
│  AnimatedOpacity    → request_repaint()      │
│  AnimatedPositioned → request_repaint()      │
│  AnimatedScale      → request_repaint()      │
│  AnimatedContainer  → request_layout()  ← ！ │
│                                              │
│  只有尺寸变化才需要重新布局子组件              │
└──────────────────────────────────────────────┘
       ↓
render() 使用 _xxx_anim.value（当前帧插值）绘制
```

##### 8.8.4 设计原则

**原则 1：子组件零感知**

子组件不需要实现任何动画接口、不需要持有 `AnimationController`、不需要知道自己在被动画化。动画完全由父级 `Animated*` 组件负责。

```python
# ✅ 正确：子组件是普通组件，对动画一无所知
AnimatedOpacity(opacity=0.5, child=Text("Hello"))

# ❌ 错误：不要在子组件中写动画逻辑
class MyAnimatedText(Text, Animatable):  # 不需要这样
    ...
```

**原则 2：`request_repaint()` vs `request_layout()` 的选择**

| 动画类型 | 回调 | 原因 |
|---------|------|------|
| 透明度、位移、缩放 | `request_repaint()` | 只影响渲染变换，子组件布局不变 |
| 尺寸变化 | `request_layout()` | 子组件需要新的布局约束，必须重新 layout |

这是与 Flutter 行为一致的关键设计：Flutter 的 `AnimatedContainer` 在 `build()` 中用新尺寸创建 `Container`，子 widget 自然拿到新约束重新 layout。我们用 `request_layout()` 达到同样效果。

**原则 3：`_layout_flag` 防止布局期间误触发动画**

`AnimatedContainer` 的 `width`/`height` 是 Python property。框架在 `layout()` 和 `set_bounds_internal()` 中也会设置这些属性，但不应触发动画。通过 `_layout_flag` 标记区分：

```python
# layout() 中：只更新目标值，不触发动画
self._layout_flag = True
self.width, self.height = self._intrinsic_size
self._layout_flag = False

# 用户代码中：触发动画
anim_container.width = 200  # _layout_flag=False → 创建 Tween → 启动动画
```

**原则 4：`set_bounds_internal` 使用动画值而非父容器强加值**

`AnimatedContainer` 重写 `set_bounds_internal`，忽略父容器传入的 width/height，改用自身动画插值：

```python
def set_bounds_internal(self, x, y, width, height):
    anim_w = self._width_anim.value   # 用自己的动画值
    anim_h = self._height_anim.value  # 不用父容器强加的值
    self._layout_flag = True
    super().set_bounds_internal(x, y, anim_w, anim_h)
    self._layout_flag = False
```

**原则 5：`render()` 使用动画插值而非目标值**

绘制时必须使用 `_xxx_anim.value`（当前帧插值），而非 `self.width`/`self.height`（property 返回目标终值）。否则动画会瞬间跳到终点，没有平滑过渡。

```python
# ✅ 正确：使用动画当前帧插值
w = self._width_anim.value
ctx.draw_rectangle(Rect(self.x, self.y, w, h), ...)

# ❌ 错误：使用目标终值，动画无过渡
ctx.draw_rectangle(Rect(self.x, self.y, self.width, self.height), ...)
```

##### 8.8.5 与 Flutter 对照

| 概念 | Flutter | tiny_gui |
|------|---------|----------|
| 动画触发 | `didUpdateWidget` 比较新旧属性 | property setter 比较新旧值 |
| 值插值 | `Tween` / `ColorTween` | `Tween` / `ColorTween` |
| 每帧更新 | `setState` → `build` → `layout` | `request_layout()` / `request_repaint()` |
| 子组件感知 | 零感知 | 零感知 |
| 布局期间防触发 | Widget 不可变，重建时自然区分 | `_layout_flag` 标记 |
| 容器尺寸动画 | `Container` 用新约束 rebuild | `request_layout()` 重新布局子组件 |

### 9. 事件处理流程

#### 9.1 Windows 消息到事件的转换

```
┌──────────────────────────────────────────────────────────────┐
│ Windows 消息循环 (GetMessage → TranslateMessage → Dispatch)  │
│                                                              │
│  window_proc(hwnd, msg, wparam, lparam)                      │
│       ↓                                                      │
│  _handle_special_message()  ← 处理特殊消息（WM_PAINT,        │
│       ↓                        WM_TIMER, WM_DESTROY 等）      │
│  _convert_message_to_event() ← 将消息转换为 Event 对象        │
│       ↓                                                      │
│  Window._dispatch_event(event) ← 分发给 Window               │
│       ↓                                                      │
│  事件流：捕获(Window→目标) → 目标 → 冒泡(目标→Window)       │
└──────────────────────────────────────────────────────────────┘
```

#### 9.2 消息处理优先级

Windows 消息循环天然保证了事件处理的优先级：

| 优先级 | 消息类型 | 说明 |
|--------|---------|------|
| 最高 | `WM_KEYDOWN`, `WM_CHAR`, `WM_MOUSEMOVE` 等 | 用户输入，始终先于其他消息处理 |
| 中 | `WM_PAINT` | 渲染，在用户输入处理完后处理 |
| 最低 | `WM_TIMER` | 动画帧，只有在所有用户事件处理完后才触发 |

这确保了 **"先处理输入，再渲染"** 的 Flutter 风格行为。

#### 9.3 特殊消息处理

| 消息 | 处理方式 | 原因 |
|------|---------|------|
| `WM_PAINT` (0x000F) | 直接调用 `Window._on_paint()` | 必须立即处理并调用 `EndPaint`，否则 Windows 会不断生成新的 `WM_PAINT` |
| `WM_TIMER` (0x0113) | `KillTimer` + `InvalidateRect` | One-shot 设计，触发后立即停止定时器 |
| `WM_DESTROY` (0x0002) | 清理资源、发送 `WindowEvent.CLOSED` | 窗口销毁时必须释放所有资源 |

#### 9.4 事件类型

| 事件类型 | 触发时机 | 典型用途 |
|---------|---------|---------|
| `MouseEvent` | 鼠标移动、点击、滚轮 | 按钮点击、拖拽、悬停效果 |
| `KeyEvent` | 键盘按下、释放 | 文本输入、快捷键 |
| `WindowEvent` | 窗口大小变化、关闭 | 响应式布局、资源清理 |
| `PaintEvent` | 需要重绘时 | 触发渲染 |

#### 9.5 三阶段事件流

事件传播遵循 **Web DOM 标准**，分为捕获、目标、冒泡三个阶段：

```
用户点击 Button
       ↓
① 捕获阶段：Window → Container → Spinner → Button
       ↓ (每层执行 capture=True 注册的回调，可 stop_propagation 拦截)
② 目标阶段：Button → 执行 on() 注册的回调
       ↓ (如果未 stop_propagation)
③ 冒泡阶段：Button → Spinner → Container → Window
       (每层执行 on() 注册的回调，与 Web addEventListener 一致)
```

**语义化 API：**

| API | 阶段 | 传播方向 | 典型用途 |
|-----|------|---------|---------|
| `on(event_type, cb)` | 目标+冒泡 | 组件自身+从内到外 | 组件事件处理、事件委托 |
| `on(event_type, cb, capture=True)` | 捕获 | 从外到内 | 拦截事件、阻止到达子组件 |
| `off(event_type, capture=False)` | — | — | 移除对应阶段监听 |

> `event_type` 支持单个 `EventType` 或 `Sequence[EventType]`（list/tuple），批量注册同一回调到多个事件类型。

**关键规则：**
- 任何阶段调用 `event.stop_propagation()` 都会停止后续所有传播
- **MOUSE_ENTER / MOUSE_LEAVE 也遵循三阶段**（`handle_mouse_tracking` 已接入捕获/冒泡流程）
- **拦截子组件交互应使用 `find_component_at`（hit-testing 层面）**，而非 `on(capture=True)`
- `on()` 注册的回调在目标阶段和冒泡阶段都会触发，与 Web `addEventListener` 行为一致

**事件拦截的两个层面：**

| 拦截层面 | 机制 | 适用场景 | 对应框架 |
|---------|------|---------|---------|
| **hit-testing** | 重写 `find_component_at` 返回自身 | Loading 遮罩、Modal 蒙层、禁用区域 | CSS `pointer-events`、Flutter `AbsorbPointer` |
| **事件传播** | `on(capture=True)` + `stop_propagation()` | 全局快捷键、事件委托、条件性拦截 | DOM `addEventListener(capture:true)` |

**实际应用 — Spinner 在 loading 时拦截子组件交互：**

```python
# ✅ 正确：hit-testing 层面拦截（与 Flutter AbsorbPointer / CSS pointer-events 一致）
def find_component_at(self, x, y):
    if not self.visible or not self.contains_point(x, y):
        return None
    if self._loading and self._child:
        return self  # 事件不到达子组件
    # 正常传递给子组件
    if self._child:
        child_x = x - self._child.x
        child_y = y - self._child.y
        result = self._child.find_component_at(child_x, child_y)
        if result:
            return result
    return self

# ❌ 不推荐：用 on(capture=True) 拦截 Loading 交互
# on(capture=True) 在事件传播阶段拦截，事件已经进入传播流程，效率更低
self.on([EventType.MOUSE_DOWN, ...], lambda e: e.stop_propagation(), capture=True)
```

### 10. Web 标准事件处理

事件系统遵循 **Web DOM 事件标准**：

#### 核心原则

1. **三阶段事件流**
   - **捕获阶段**：Window → 父组件 → ... → 目标组件（`on(capture=True)` 注册）
   - **目标阶段**：触发目标组件的事件回调（`on()` 注册）
   - **冒泡阶段**：目标组件 → ... → 父组件 → Window（`on()` 注册，与 Web 一致）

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
   - `event.current_target`：当前正在处理事件的组件（随传播变化）
   - `event.stop_propagation()`：停止事件传播（不可逆）
   - `event.prevent_default()`：阻止默认行为（不影响传播）
   - `event.is_stopped`：事件是否已被停止传播

4. **最佳实践**
   - 不要在组件中手动计算绝对坐标，使用 `get_absolute_position()`
   - **禁止修改 `event.mouse` 或 `mouse_data`**，使用 `event.mouse.x/y` 配合 `get_absolute_position()` 自行计算本地坐标
   - **拦截子组件交互应重写 `find_component_at`（hit-testing 层面）**，`on(capture=True)` 适用于事件拦截、全局快捷键等事件传播阶段需求
   - 合理使用 `stop_propagation()`，只在确实需要时停止传播
   - 捕获阶段用于拦截，`on()` 在目标阶段和冒泡阶段都会触发

5. **相关文件**
   - `src/tiny_gui/ui/core.py` — Component 基类，`on()` API 定义
   - `src/tiny_gui/ui/window.py` — Window 事件分发，`_dispatch_capturing` / `_dispatch_bubbling` 实现
   - `src/tiny_gui/platform/events.py` — Event 基类，`stop_propagation` / `prevent_default` 定义
   - `docs/GUIDE_event.md` — 事件处理完整教程

### 11. 参数三层分类原则

组件参数按照**管理职责**分为三层，判断标准是：**框架代码是否需要读取该属性？**

> **"框架读 → 基类管；框架不读但多组件共享 → 通用规范；框架不读且组件独有 → 私有参数"**

#### Layer 1：框架基础设施（基类管理）

**判断标准**：框架的 layout 引擎、事件分发器、渲染管线会主动读取这些属性。

| 参数 | 类型 | 说明 |
| :--- | :--- | :--- |
| `key` | `str/Key` | 框架 diff 用 |
| `id` | `str` | 框架查找用 |
| `renderer` | `PlatformRenderer` | 框架渲染用 |
| `x, y, width, height` | `float` | 布局引擎写入，渲染管线读取 |
| `visible` | `bool` | 渲染管线跳过不可见组件 |
| `enabled` | `bool` | 事件分发器跳过禁用组件 |
| `parent, _children` | — | 树遍历用 |
| `_absolute_x, _absolute_y` | `float` | hit_test 用 |
| `on_click` | `Callable` | on() 注册的回调 |
| `on_hover_enter / on_hover_leave` | `Callable` | on() 注册的回调 |
| `on_focus / on_blur` | `Callable` | on() 注册的回调 |
| `on_key_down / on_key_up` | `Callable` | on() 注册的回调 |

**关键规则：**
- 基类参数必须精简，只放框架代码需要读取的属性
- **`padding`、`spacing` 不属于基类** — 框架代码从不读取这两个属性，它们是组件布局的内部细节
- 子类通过 `super().__init__(**kwargs)` 调用基类，**禁止将业务参数传给基类**

#### Layer 2：组件通用参数（子类管理，统一规范）

**判断标准**：多个组件共享，需要统一命名和用法，但框架代码不直接读取。

分为两类：

**2A. 样式覆盖参数**（`None` = 使用 DesignTokens 默认值）

| 参数 | 适用组件 | 统一规范 |
| :--- | :--- | :--- |
| `type` | Button, Text, Tag, Steps | `Union[ComponentType, str]`，`self._type = self.convert_enum(type, ComponentType)` |
| `size` | Button, Text, Tag, Avatar, Checkbox, Radio, Switch, Select, Slider, Rate, Progress, Tabs | `Union[ComponentSize, str]`，`self._size = self.convert_enum(size, ComponentSize)` |
| `color` | Badge, Avatar, Checkbox, Radio, Select, Slider, Progress | 主色，`None` 时从 `type` 或 DesignTokens 推导 |
| `font_size` | Button, Text, Input, Tag, Avatar, Checkbox, Radio | `None` 时从 `_SIZE_CONFIG` 取 |
| `border_radius` | Button, Input, Card, Tag | `None` 时从 DesignTokens 取 |
| `height` | Button, Input, Select | `None` 时从 `_SIZE_CONFIG` 取 |

**2B. 行为参数**（有明确的默认值）

| 参数 | 适用组件 | 统一规范 |
| :--- | :--- | :--- |
| `on_change` | Input, Checkbox, Radio, Switch, Select, Slider, Rate | 值变化回调，`None` |
| `on_close` | Tag, Modal, Drawer | 关闭回调，`None` |
| `child` | Badge, Card, Collapse, Carousel, Modal, Drawer, Container | 单子组件 |
| `children` | Row, Column, Wrap, Stack | 多子组件 |
| `items` | Collapse, Carousel, Table, Tree, Menu, Tabs, Steps, Breadcrumb, Pagination | 数据列表 |

#### Layer 3：组件私有参数（子类独有）

**判断标准**：只属于特定组件或特定类别组件的参数。

| 类别 | 示例参数 | 适用组件 |
| :--- | :--- | :--- |
| 布局私有 | `padding`, `spacing`, `margin`, `main_axis_align`, `cross_axis_align`, `alignment` | Row, Column, Container, Stack |
| 内容私有 | `text`, `placeholder`, `checked`, `value`, `max_length`, `input_type` | Button, Text, Input, Checkbox, Radio, Switch |
| 外观私有 | `only_text`, `round`, `plain`, `bold`, `wrap`, `closable`, `light`, `dot`, `circle` | Button, Text, Tag, Badge, Avatar |

#### 参数定义示例

```python
class Button(Component):
    def __init__(
        self,
        # Layer 2: 通用参数
        text: str = "Button",
        type: Union[ComponentType, str] = ComponentType.DEFAULT,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        # Layer 2A: 样式覆盖参数（None = 使用默认值）
        color: str = None,
        font_size: int = None,
        border_radius: int = None,
        height: int = None,
        # Layer 3: 私有参数
        only_text: bool = False,
        round: bool = False,
        plain: bool = False,
        # Layer 2B: 行为参数
        on_click: Optional[Callable] = None,
        **kwargs,
    ):
        # ✅ 只传基类参数，不传业务参数
        super().__init__(**kwargs)

        # 子类自己管理自己的参数
        self._text = text
        self._type = self.convert_enum(type, ComponentType)
        self._size = self.convert_enum(size, ComponentSize)
        self._color = color
        self._font_size = font_size
        self._border_radius = border_radius
        self._height = height
        self._only_text = only_text
        self._round = round
        self._plain = plain
        self._on_click = on_click
```

#### 构造器参数顺序约定

参考 Flutter 的约定（key 在前，child 在后），统一参数顺序：

1. **基类参数**：`key`, `id`（通过 `**kwargs` 传递）
2. **通用参数**：`text`, `type`, `size`
3. **样式覆盖参数**：`color`, `font_size`, `border_radius`, `height`
4. **私有参数**：组件独有参数
5. **行为参数**：`on_click`, `on_change`, `on_close`
6. **子组件参数**：`child`, `children`, `items`（在最后）

#### 样式参数默认值策略

**`None` 表示"使用 DesignTokens / `_SIZE_CONFIG` 默认值"**，禁止硬编码默认值：

```python
# ✅ 正确：None 时从配置取默认值
@property
def font_size(self):
    if self._font_size is not None:
        return self._font_size
    return self._SIZE_CONFIG[self._size]['font_size']

# ❌ 错误：硬编码默认值
def __init__(self, font_size: int = 14):
```

#### `super().__init__()` 调用规范

```python
# ✅ 正确：只传基类参数
super().__init__(**kwargs)

# ❌ 错误：把业务参数传给基类
super().__init__(text=text, type=type, size=size, enabled=enabled, height=height)
```

#### `enabled` 属性规范

基类已提供 `self.enabled = True`，子类直接使用基类属性，不再定义 `_enabled`：

```python
# ✅ 正确：使用基类属性
self.enabled = enabled

# ❌ 错误：子类重复定义
self._enabled = enabled
```

#### 最佳实践

✅ **推荐做法**：
- 基类参数精简，只放框架需要读取的属性
- 子类业务参数绝不传给基类
- 样式参数默认值为 `None`，由 property 从 DesignTokens / `_SIZE_CONFIG` 取
- 构造器参数按约定顺序排列
- `padding` / `spacing` 由需要的组件自己管理，不放基类

❌ **避免做法**：
- 不要把子类业务参数传给 `super().__init__()`
- 不要在基类中添加只有部分组件使用的属性（如 `padding`、`spacing`）
- 不要在 `_SIZE_CONFIG` 中硬编码数值，应使用 DesignTokens
- 不要在子类中重复定义 `enabled` / `visible`

---

### 12. `init_props` 方法规范

`init_props` 是基类提供的统一属性初始化入口，子类在 `super().__init__()` 之后调用。

#### 工作原理

```python
def init_props(self, **kwargs):
    self._setup_reactive_subscriptions(kwargs)
```

- **响应式值（Signal/Computed getter）** → 创建订阅，自动同步
- **非响应式值** → 通过 `setattr` 赋值（触发 property setter）
- **事件处理器（`on_` 开头）** → 跳过

#### 使用规则

**1. `init_props` 只传有 property 的参数**

`init_props` 内部通过 `setattr(self, key, value)` 赋值，会触发 property setter。如果子类没有定义对应的 property，`setattr` 会直接创建实例属性（如 `self.size` 而非 `self._size`），导致后续 property 访问失败。

```python
# ✅ 正确：Rate 有 size property，可以传
self.init_props(size=size)

# ❌ 错误：Rate 没有 max property（max 与内建冲突），传了会创建 self.max 而非 self._max
self.init_props(max=max_count, value=value)
```

**2. 有依赖关系的属性不通过 `init_props` 传递**

当属性 setter 依赖其他属性时（如 `value` setter 依赖 `_max`），必须确保依赖属性先初始化。`init_props` 的参数顺序不可控，因此有依赖的属性应直接赋值：

```python
# ✅ 正确：先初始化 _max，再设置 _value
self._max = builtins.max(1, max_count)
self._value = builtins.max(0, min(value, self._max))
self.init_props(size=size)

# ❌ 错误：value setter 依赖 self._max，但 max 可能还没设置
self.init_props(value=value, max=max_count, size=size)
```

**3. setter 中有条件判断的属性不通过 `init_props` 传递**

当 property setter 有条件判断（如 `Tabs.active_index` 检查 `0 <= idx < len(self._items)`），在初始化阶段条件可能不满足，导致属性未被设置：

```python
# ✅ 正确：直接赋值 _active_index
self._active_index = active_index
self.init_props(size=size)

# ❌ 错误：items 为空时，active_index=0 会被 setter 拒绝（0 < 0 为 False）
self.init_props(active_index=active_index, size=size)
```

**4. 与 Python 内建同名的参数不通过 `init_props` 传递**

`max`、`min`、`type`、`id` 等参数名在 `init_props` 的 `**kwargs` 中会覆盖 Python 内建函数，导致后续代码无法调用内建：

```python
# ✅ 正确：直接赋值，使用 builtins.max 避免歧义
import builtins
self._max = builtins.max(1, max_count)

# ❌ 错误：init_props 内部 max 不再是内建函数
self.init_props(max=max(1, max_count))
```

#### 完整示例

```python
class Rate(Component):
    def __init__(self, value=0, max_count=5, allow_half=False,
                 readonly=False, size=ComponentSize.DEFAULT, **kwargs):
        # 私有状态（不需要 property）
        self._hovered_value = -1
        self._color = '#f7ba2a'

        super().__init__(**kwargs)

        # 有依赖关系 & 与内建同名 → 直接赋值
        import builtins
        self._max = builtins.max(1, max_count)
        self._allow_half = allow_half
        self._readonly = readonly
        self._value = builtins.max(0, min(value, self._max))

        # 无依赖 & 有 property → 通过 init_props
        self.init_props(size=size)
```

### 13. Property 定义规范

组件必须为所有 `__init__` 参数提供对应的 property getter/setter，确保外部可以通过 `obj.prop` 访问。

#### 规则

1. **每个构造器参数必须有对应的 property**（除了 `**kwargs` 中的基类参数）
2. **property setter 应调用 `request_repaint()` 或 `request_layout()`** 触发更新
3. **枚举类型 property 使用 `convert_enum` 统一转换**

```python
@property
def size(self) -> ComponentSize:
    return self._size

@size.setter
def size(self, val):
    self._size = self.convert_enum(val, ComponentSize)
    self.request_layout()
```

4. **样式覆盖 property 使用 `None` 表示"使用默认值"**

```python
@property
def font_size(self) -> int:
    if self._font_size is not None:
        return self._font_size
    return self._SIZE_CONFIG[self._size]['font_size']
```

### 14. 反馈组件的 visible 代理模式

Dialog、Drawer 等反馈组件内部持有 Modal/面板状态，需要将基类的 `visible` property 代理到内部状态：

#### 模式

```python
class Drawer(Component):
    def __init__(self, ...):
        super().__init__(**kwargs)
        self._drawer_visible = False  # 内部状态

    @property
    def visible(self) -> bool:
        """代理：返回内部面板的可见状态"""
        return self._drawer_visible

    @visible.setter
    def visible(self, value: bool):
        """代理：同步到内部状态，避免初始化阶段调用 request_repaint"""
        if hasattr(self, '_drawer_visible') and self._drawer_visible != value:
            self._drawer_visible = value
            if hasattr(self, '_root_window'):
                self.request_repaint()
        elif not hasattr(self, '_drawer_visible'):
            self._drawer_visible = value
```

#### 关键点

- **基类 `__init__` 中会执行 `self.visible = True`**，此时子类的 `_drawer_visible` 等内部状态可能还未初始化
- **setter 中必须用 `hasattr` 检查**避免 `AttributeError`
- **setter 中必须检查 `_root_window` 是否存在**避免在初始化阶段调用 `request_repaint()` 失败
- **`show()`/`hide()`/`close()` 方法**是语义化的操作入口，内部修改内部状态

### 15. 数据节点类的 children 默认值规范

MenuItem、TreeNode 等数据节点类的 `children` 参数，默认值应为 `None` 而非 `[]`：

```python
# ✅ 正确：默认 None，显式传入时才创建列表
class MenuItem:
    def __init__(self, key: str, label: str, children: List['MenuItem'] = None):
        self.children = children  # None 或传入的列表

# ❌ 错误：默认 [] 会导致所有实例共享同一个列表（如果用 [] 做默认值）
# 且测试通常期望未传入时为 None
self.children = children or []
```

**原因**：
- `None` 明确表示"未传入"，与"传入了空列表"语义不同
- 避免可变默认参数陷阱
- 使用 `if item.children:` 判断时，`None` 和 `[]` 都是 falsy，行为一致

### 16. `convert_enum` 字符串转换规则

`convert_enum` 支持以下字符串格式自动转换为枚举值：

| 格式 | 示例 | 说明 |
|:---|:---|:---|
| 枚举值原样 | `"primary"` | 直接匹配枚举的 value |
| kebab-case | `"top-right"` | 自动转换为 `top_right` 再匹配 |
| 大写 | `"PRIMARY"` | 转换为小写后匹配 |

```python
# 以下写法等价
Notification(position="top-right")   # kebab-case
Notification(position="top_right")   # snake_case
Notification(position=NotificationPosition.TOP_RIGHT)  # 枚举
```

### 17. `DesignTokens.hex_to_rgb` 工具方法

颜色转换统一使用 `DesignTokens.hex_to_rgb()`，禁止在组件中重复定义 `_hex_to_rgb`：

```python
# ✅ 正确：使用 DesignTokens 工具方法
rgb = DesignTokens.hex_to_rgb('#409EFF')

# ✅ 正确：非 # 开头的颜色名使用 ColorAccessor
rgb = DesignTokens.colors.to_rgb('primary')

# ❌ 错误：在组件中重复定义 _hex_to_rgb
@staticmethod
def _hex_to_rgb(hex_color: str) -> tuple:
    hex_color = hex_color.lstrip('#')
    return (int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16))
```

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
- [ ] **禁止修改 `event.mouse` 或 `mouse_data`**，应自行计算本地坐标

### Enum 枚举使用
- [ ] 所有文本型参数使用 `Union[Enum, str]` 类型标注
- [ ] 组件内部使用 `self._xxx` 存储枚举，通过 property 暴露
- [ ] 构造器和 setter 中使用 `self.convert_enum()` 统一转换
- [ ] 组件内部比较使用枚举（如 `self._type == ComponentType.PRIMARY`），不使用字符串
- [ ] 新的枚举统一添加到 `src/tiny_gui/ui/enums.py`

### 参数三层分类
- [ ] `super().__init__(**kwargs)` 不传递业务参数
- [ ] `padding` / `spacing` 由组件自己管理，不在基类中
- [ ] `enabled` 使用基类属性，不在子类中定义 `_enabled`
- [ ] 样式覆盖参数默认值为 `None`，由 property 从 DesignTokens / `_SIZE_CONFIG` 取
- [ ] `_SIZE_CONFIG` 中不硬编码数值，使用 DesignTokens
- [ ] 构造器参数按约定顺序排列（基类 → 通用 → 样式 → 私有 → 行为 → 子组件）

### init_props 使用
- [ ] `init_props` 只传有 property 定义的参数
- [ ] 有依赖关系的属性直接赋值，不通过 `init_props`
- [ ] setter 中有条件判断的属性直接赋值内部变量，不通过 `init_props`
- [ ] 与 Python 内建同名的参数（`max`、`min`、`type`）直接赋值，不通过 `init_props`

### Property 定义
- [ ] 每个构造器参数都有对应的 property getter/setter
- [ ] property setter 调用 `request_repaint()` 或 `request_layout()` 触发更新
- [ ] 枚举类型 property 使用 `convert_enum` 统一转换
- [ ] 样式覆盖 property 使用 `None` 表示"使用默认值"

### 颜色转换
- [ ] 使用 `DesignTokens.hex_to_rgb()` 转换十六进制颜色
- [ ] 使用 `DesignTokens.colors.to_rgb()` 转换颜色名称
- [ ] 不在组件中重复定义 `_hex_to_rgb` 方法

### 数据节点类
- [ ] `children` 参数默认值为 `None`，不是 `[]`
- [ ] 使用 `if item.children:` 判断时，`None` 和 `[]` 行为一致

### 反馈组件 visible
- [ ] 重写 `visible` property 代理到内部面板状态
- [ ] `visible` setter 中用 `hasattr` 检查避免初始化阶段 `AttributeError`
- [ ] `visible` setter 中检查 `_root_window` 存在后才调用 `request_repaint()`
- [ ] 提供 `show()`/`hide()`/`close()` 语义化方法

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

### init_props 传了没有 property 的参数

```python
# 错误：Rate 没有 max property，setattr 会创建 self.max 而非 self._max
self.init_props(max=max_count, value=value)
# 后续 self._max → AttributeError

# 正确：直接赋值内部变量
import builtins
self._max = builtins.max(1, max_count)
self._value = builtins.max(0, min(value, self._max))
self.init_props(size=size)
```

### init_props 中参数名覆盖 Python 内建

```python
# 错误：init_props(max=...) 中 max 覆盖了内建 max()
self.init_props(max=max(1, max_count))  # NameError: max is not callable

# 正确：直接赋值，用 builtins.max
import builtins
self._max = builtins.max(1, max_count)
```

### 反馈组件初始化阶段调用 request_repaint

```python
# 错误：基类 __init__ 执行 self.visible = True，触发 setter 调用 request_repaint
# 但此时 _root_window 还未初始化 → AttributeError
@visible.setter
def visible(self, value):
    self._drawer_visible = value
    self.request_repaint()  # AttributeError: '_root_window' not set

# 正确：setter 中检查 _root_window 是否存在
@visible.setter
def visible(self, value):
    if hasattr(self, '_drawer_visible') and self._drawer_visible != value:
        self._drawer_visible = value
        if hasattr(self, '_root_window'):
            self.request_repaint()
    elif not hasattr(self, '_drawer_visible'):
        self._drawer_visible = value
```

### 组件中重复定义 _hex_to_rgb

```python
# 错误：每个组件都定义自己的 _hex_to_rgb
@staticmethod
def _hex_to_rgb(hex_color: str) -> tuple:
    hex_color = hex_color.lstrip('#')
    return (int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16))

# 正确：使用 DesignTokens 统一工具方法
rgb = DesignTokens.hex_to_rgb('#409EFF')
```

---

## Enum 使用规范

所有 UI 组件的枚举统一存放在 `tiny_gui.ui.enums`，通过 `tiny_gui.ui` 对外 re-export。
枚举与设计令牌（`DesignTokens`）分离，互不依赖。

### 统一导入路径

```python
from tiny_gui.ui.enums import ComponentType, ComponentSize, DividerDirection
from tiny_gui.ui.enums import MainAxisAlignment, CrossAxisAlignment, ScrollDirection
from tiny_gui.ui.enums import MessageType, MessagePosition, InputType

# 或者通过 tiny_gui.ui 导入（已 re-export）
from tiny_gui.ui import ComponentType, ComponentSize

# ❌ 错误路径（已移除）
# from tiny_gui.theme import ComponentType       # 不再可用
# from tiny_gui.theme.tokens import ComponentSize  # 不再可用
```

### 全部可用枚举一览

| 类别 | 枚举 | 取值 | 适用组件 |
|:---|:---|:---|:---|
| 组件类型 | `ComponentType` | `DEFAULT`, `PRIMARY`, `SUCCESS`, `WARNING`, `DANGER`, `INFO` | Button, Text 等 |
| 组件尺寸 | `ComponentSize` | `SMALL`, `DEFAULT`, `LARGE` | Button, Input, Text 等 |
| 分割线方向 | `DividerDirection` | `HORIZONTAL`, `VERTICAL` | Divider |
| 消息类型 | `MessageType` | `SUCCESS`, `WARNING`, `ERROR`, `INFO` | Message |
| 消息位置 | `MessagePosition` | `TOP`, `BOTTOM` | Message |
| 输入类型 | `InputType` | `TEXT`, `PASSWORD`, `TEXTAREA` | Input |
| 主轴对齐 | `MainAxisAlignment` | `START`, `CENTER`, `END`, `SPACE_BETWEEN`, `SPACE_AROUND`, `SPACE_EVENLY` | Row, Column |
| 交叉轴对齐 | `CrossAxisAlignment` | `START`, `CENTER`, `END`, `STRETCH` | Row, Column, Wrap |
| 主轴尺寸 | `MainAxisSize` | `MIN`, `MAX` | Row, Column |
| Stack 适配 | `StackFit` | `LOOSE`, `EXPAND` | Stack |
| Stack 对齐 | `StackAlignment` | `TOP_LEFT`, `TOP_CENTER`, `TOP_RIGHT`, `CENTER_LEFT`, `CENTER`, `CENTER_RIGHT`, `BOTTOM_LEFT`, `BOTTOM_CENTER`, `BOTTOM_RIGHT` | Stack |
| Wrap 对齐 | `WrapAlignment` | `START`, `CENTER`, `END`, `SPACE_BETWEEN`, `SPACE_AROUND`, `SPACE_EVENLY` | Wrap |
| Flexible 适配 | `FlexFit` | `LOOSE`, `FILL` | Flexible, Expanded |
| Container 对齐 | `ContainerAlignment` | `TOP_LEFT`, `TOP_CENTER`, `TOP_RIGHT`, `CENTER_LEFT`, `CENTER`, `CENTER_RIGHT`, `BOTTOM_LEFT`, `BOTTOM_CENTER`, `BOTTOM_RIGHT` | Container |
| 滚动方向 | `ScrollDirection` | `VERTICAL`, `HORIZONTAL` | ListView, Scrollbar |
| 滚动效果 | `ScrollPhysics` | `CLAMPING` | ListView |

### 使用方式

组件接受 `Union[Enum, str]` 类型，既支持直接传 Enum，也支持传字符串（自动转换）。

```python
from tiny_gui.ui.enums import ComponentType, ComponentSize, DividerDirection, InputType

# ✅ 推荐：直接传 Enum（类型安全，IDE 自动补全）
Button(text="确认", type=ComponentType.PRIMARY)
Button(text="小按钮", size=ComponentSize.SMALL)
Divider(direction=DividerDirection.VERTICAL)
Input(input_type=InputType.PASSWORD)

# ✅ 兼容：传字符串（自动转换）
Button(text="确认", type="primary")
Divider(direction="vertical")
Input(input_type="password")

# ❌ 避免：传拼写错误的字符串
Button(text="确认", type="primay")  # 拼写错误！
```

### 内部存储规范

组件内部统一使用枚举进行比较，不再使用字符串比较。

```python
# ✅ 正确：组件内部用枚举比较
self._type = self.convert_enum(type, ComponentType)
if self._type == ComponentType.PRIMARY:
    # 处理主要类型逻辑

# ❌ 错误：组件内部用字符串比较
if type == 'primary':  # 容易拼写错误
```

### 扩展新枚举的规则

当新增组件需要枚举参数时：

1. **定义位置**：在 `src/tiny_gui/ui/enums.py` 中添加新的 `Enum` 类
2. **导入方式**：组件通过 `from ..enums import 新枚举` 引用
3. **参数签名**：类型标注为 `Union[新枚举, str]`，默认值为枚举常量
4. **内部转换**：在构造器和 setter 中使用 `self.convert_enum()` 统一转换
5. **导出**：在 `src/tiny_gui/ui/__init__.py` 的 imports 和 `__all__` 中添加新枚举

### Enum 使用优势

1. **类型安全**：编译时检查，避免运行时错误
2. **IDE 自动补全**：输入 `ComponentType.` 后自动提示所有可用选项
3. **防止拼写错误**：不需要记忆字符串，减少人为错误
4. **重构友好**：修改枚举名称会同步更新所有引用
5. **代码可读性**：`ComponentType.DANGER` 比 `'danger'` 更有语义
6. **内部存储一致**：组件内部也存储 Enum，方便比较和判断

### _SIZE_CONFIG 映射规范

组件内部通过 `_SIZE_CONFIG` 字典将 `ComponentSize` 映射到具体尺寸值，**必须基于 DesignTokens**，禁止硬编码：

```python
_SIZE_CONFIG = {
    ComponentSize.SMALL: {
        'height': DesignTokens.size.HEIGHT_SMALL,
        'font_size': DesignTokens.typography.FONT_SIZE_SM,
        'padding_x': DesignTokens.spacing.SPACING_2
    },
    ComponentSize.DEFAULT: {
        'height': DesignTokens.size.HEIGHT_DEFAULT,
        'font_size': DesignTokens.typography.FONT_SIZE_BASE,
        'padding_x': DesignTokens.spacing.SPACING_3
    },
    ComponentSize.LARGE: {
        'height': DesignTokens.size.HEIGHT_LARGE,
        'font_size': DesignTokens.typography.FONT_SIZE_MD,
        'padding_x': DesignTokens.spacing.SPACING_4
    }
}
```

**当前映射值：**

| ComponentSize | height | font_size | padding_x |
|:---|:---|:---|:---|
| `SMALL` | 24px | 13px | 8px |
| `DEFAULT` | 32px | 14px | 12px |
| `LARGE` | 40px | 16px | 16px |

---

## 响应式组件内部实现规范

### on_property_update 钩子

当响应式属性更新时，基类自动调用 `on_property_update(prop_name, old_value, new_value)`。子类可重写此方法处理缓存清理：

```python
class Text(Component):
    def on_property_update(self, prop_name, old_value, new_value):
        if prop_name == 'text':
            self._measured_size = None
            self._lines = []
        super().on_property_update(prop_name, old_value, new_value)
```

**规则：**
- 必须调用 `super().on_property_update()` 确保基类逻辑（`request_repaint`/`request_layout`）正常执行
- 只在需要清理缓存时重写，不要在 `on_property_update` 中执行副作用

---

## 重构记录

### 焦点管理重构 (v0.2.0)

- **变更前**：使用全局单例 `FocusManager`，平台层直接操作焦点状态
- **变更后**：每个 `Window` 实例拥有独立的 `FocusManager`
- **收益**：
  1. 解耦了平台层与 UI 逻辑
  2. 为多窗口应用奠定了基础
  3. 提高了单元测试的可执行性（可独立测试 Window 的焦点行为）

### 帧调度重构 (v0.3.0)

- **变更前**：`schedule_repaint` 使用 `PostMessage` 发送自定义消息，动画帧与用户事件在消息队列中竞争，导致界面卡死
- **变更后**：采用 Flutter VSync 驱动模型，使用 `SetTimer` + `WM_TIMER` 模拟 VSync
- **收益**：
  1. 动画不再阻塞用户交互（`WM_TIMER` 最低优先级）
  2. 帧率自动适配显示器刷新率（60Hz/120Hz/144Hz）
  3. One-shot 定时器防止帧堆积
  4. `_frame_scheduled` 标志防止重复调度