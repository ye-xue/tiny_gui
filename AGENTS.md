# Tiny GUI 开发要求

## 目录

- [文档分工原则](#文档分工原则)
- [架构原则](#架构原则)
  - [§1 分层架构与职责分离](#1-分层架构与职责分离)
  - [§2 逻辑像素与 DPI 缩放](#2-逻辑像素与-dpi-缩放)
  - [§3 组件自治与生命周期](#3-组件自治与生命周期)
  - [§4 响应式数据驱动](#4-响应式数据驱动)
  - [§5 Flutter 风格单次约束驱动布局](#5-flutter-风格单次约束驱动布局)
  - [§6 主题与设计令牌](#6-主题与设计令牌)
  - [§7 平台无关性目标](#7-平台无关性目标)
  - [§8 帧调度与动画系统](#8-帧调度与动画系统)
  - [§9 事件处理](#9-事件处理)
  - [§10 参数三层分类原则](#10-参数三层分类原则)
  - [§11 属性赋值规范](#11-属性赋值规范)
  - [§12 Property 定义规范](#12-property-定义规范)
  - [§13 浮层组件基类 _OverlayComponentBase](#13-浮层组件基类-_overlaycomponentbase)
  - [§14 数据节点类的 children 默认值规范](#14-数据节点类的-children-默认值规范)
  - [§15 convert_enum 字符串转换规则](#15-convert_enum-字符串转换规则)
  - [§16 颜色转换工具方法](#16-颜色转换工具方法)
  - [§17 effective_xxx 属性优先级规范](#17-effective_xxx-属性优先级规范)
  - [§18 坐标计算与渲染分离原则](#18-坐标计算与渲染分离原则)
  - [§19 子组件布局完整性原则](#19-子组件布局完整性原则)
  - [§20 模块依赖与导入源原则](#20-模块依赖与导入源原则)
  - [§21 store 与 resource 使用规范](#21-store-与-resource-使用规范)
  - [§22 `on` 双语义与事件注册](#22-on-双语义与事件注册)
  - [§23 Context 注入与 create_selector 规范](#23-context-注入与-create_selector-规范)
- [开发规范检查清单](#开发规范检查清单)
- [常见陷阱速查](#常见陷阱速查)
- [Enum 使用规范](#enum-使用规范)
- [响应式组件内部实现规范](#响应式组件内部实现规范)
- [测试原则](#测试原则)
- [本地质量门禁](#本地质量门禁)
- [日志使用规范](#日志使用规范)

---

## 文档分工原则

| | README.md | AGENTS.md | docs/ |
|:---|:---|:---|:---|
| **读者** | 使用者 | 开发者 / AI Agent | 深入学习者 |
| **核心问题** | "怎么用？" | "怎么写？不能怎么写？" | "为什么这样设计？" |
| **判断标准** | 用户需要知道才能用框架 | 开发者需要知道才能写对代码 | 详细教程和实现细节 |

> 详细教程 → `docs/GUIDE_*.md` | 速查表 → `docs/CHEATSHEET_*.md`

---

## 架构原则

### 1. 分层架构与职责分离

系统严格划分为三层，各层之间通过明确的接口交互：

| 层级 | 职责 | 示例模块 |
| :--- | :--- | :--- |
| **平台层 (Platform)** | **翻译与转发**。负责调用操作系统 API，将底层消息转换为框架统一的 `Event` 对象，并分发给对应的 `Window`。**严禁包含任何 UI 业务逻辑。** | `window_manager.py`, `rendering.py` |
| **窗口层 (Window)** | **调度与管理**。作为根组件，管理其内部的生命周期、渲染循环、焦点状态 (`FocusManager`) 与浮层宿主职责（`OverlayHost`：唯一内容根为 `OverlayManager`，内容挂 `BaseLayer`、每个浮层条目挂独立 `OverlayLayer`；`ContentStack` 只记录浮层顺序/barrier）。它是 UI 逻辑的入口。 | `window.py` |
| **组件层 (Component)** | **自治与表现**。每个组件负责自身的布局计算、事件响应和视觉渲染。组件应尽可能保持无状态或状态内聚。 | `input.py`, `button.py`, `core.py` |

**关键规则：**
- **平台层不感知焦点**：平台层（各后端的内部窗口管理器）不知道谁是焦点，它只负责把键盘事件扔给 `Window`。
- **窗口层统一管理**：`Window` 拥有独立的 `FocusManager` 实例，负责决定谁该接收键盘输入。

### 2. 逻辑像素与 DPI 缩放

为了保证在不同分辨率屏幕下的显示一致性，框架全面采用**逻辑像素**体系：

- **组件坐标**：所有组件的 `offset_x, offset_y`（相对坐标）、`x, y`（绝对坐标）、`width, height` 均使用逻辑像素（浮点数）。
- **自动转换**：渲染层在调用底层绘图 API 时，自动根据当前窗口的 DPI 缩放比例将逻辑像素转换为物理像素。
- **禁止硬编码**：组件开发中严禁直接使用物理像素值进行布局计算。

### 3. 组件自治与生命周期

- **自包含渲染**：组件的 `render` 方法应独立完成绘制，不依赖外部上下文的状态。
- **生命周期钩子**：提供 `before_mount`, `on_mount`, `on_unmount` 等标准钩子，用于资源初始化与清理。
- **绑定可重建（P2-1 定调）**：`unmount()` 只清理订阅、保留属性绑定的 getter；再次 `mount()` 时按保留的 getter 自动重建订阅。同一实例可安全"移除→重新加入"组件树并继续响应数据变化（无"可见但永不更新"的僵尸状态）。生命周期 effect（`create_effect`）仍为销毁语义，由组件在 `on_mount` 中按需重新创建。
- **三阶段事件流**：事件遵循 Web DOM 标准，与 `addEventListener` 行为一致。`on()` 注册的回调在目标阶段和冒泡阶段都会触发；`on(capture=True)` 注册的回调只在捕获阶段触发。任何阶段可通过 `event.stop_propagation()` 停止传播。

### 4. 响应式数据驱动

- **Signal & Memo**：推荐使用 `Signal` 和 `Memo` 管理组件状态。
- **自动订阅**：组件的 property setter 被 `_wrap_property_setter` 自动包装，赋值时自动检测响应式值并创建订阅，数据更新时自动触发 `request_layout()` 或 `request_repaint()`。
- **Flutter 风格布局**：约束驱动、按需布局。`request_layout()` 设置窗口 `_needs_layout` 脏标记，下一帧 `_on_paint` 仅在标记为 True 时从根组件开始单次遍历布局；`request_repaint()` 只标记重绘、跳过布局计算。

#### 响应式属性传递规范

**核心原则：组件不自行解析 callable，所有响应式绑定由 `_wrap_property_setter` 自动处理。**

框架通过 `__init_subclass__` 元类机制，在组件类定义时自动包装所有带 setter 的 property。包装后的 setter 在赋值时自动检测值是否为响应式（Signal/Memo getter），如果是则创建订阅，否则直接调用原始 setter。

- 组件构造器中直接对 property 赋值即可（如 `self.text = text`），无需调用额外方法。
- 组件内部实现（如 `_get_text()`、`render()`）**不得**自行判断 `callable()` 并调用，这会导致双重解析和不可预期的行为。
- 组件属性只接收两种值：**普通静态值**（如 `str`、`int`）或**响应式对象**（Signal/Memo getter）。不接受普通 `lambda` 作为动态值。
- 包装后的 setter 自动区分：响应式值创建订阅并同步初始值，非响应式值直接调用原始 setter。

```python
# ✅ 正确：直接赋值，_wrap_property_setter 自动处理响应式绑定
class Input(Component):
    def __init__(self, text="", ...):
        ...
        super().__init__(**kwargs)
        self.text = text  # 如果 text 是 Signal getter，自动创建订阅
        self.size = size  # 如果 size 是普通值，直接调用原始 setter

# ❌ 错误：组件内部自行判断 callable
def _get_text(self):
    if callable(self.text):
        return str(self.text())  # 组件不应关心这个
    return str(self.text)
```

**自动包装机制原理：**

```
__init_subclass__(cls)                        ← 类定义时自动调用
  → 遍历 cls 所有带 setter 的 property
  → _wrap_property_setter(cls, prop_name, prop_obj)
    → 将原始 setter 替换为包装 setter
    → 包装 setter 逻辑：
      if is_reactive(value):                  ← 自动检测
        旧绑定清理()
        bind(self, prop=value)                ← 创建订阅 + 同步初始值
      else:
        原始 setter(self, value)              ← 普通值直接赋值
```

**运行时动态切换：** 包装 setter 支持运行时在静态值和响应式值之间切换（如 `comp.text = "静态"` → `comp.text = signal_getter`），旧绑定自动清理，新绑定自动创建。

**Demo 代码规范：**

- Demo 中需要响应式更新的属性，使用 `create_signal()` 创建，将 getter 传给组件。
- 需要响应信号变化的展示，使用 `create_memo()` 派生后把 getter 传给组件（如 `Text(text=display)`）。普通 `lambda` 不是响应式值（`is_reactive` 为 False），会按静态值存储。
- 不要在 demo 中将普通 `lambda` 作为组件的动态属性值。

#### 严禁组件自行处理响应式订阅

**核心原则：组件不得导入 `is_reactive` 或在业务逻辑中调用 `create_effect` 处理属性绑定，不得自行判断和创建响应式订阅。**

所有响应式绑定的判断和处理**必须**只由框架的 `_wrap_property_setter`（在 `ui/core.py` 中）→ `bind()`（在 `core/binding.py` 中）管道自动完成。组件内部只接收最终解析后的普通值。

```
                      ┌─── 框架自动处理，组件无需关心 ────┐
                      │                                    │
self.text = signal_getter                                 │
  → 包装 setter 被触发（由 __init_subclass__ 自动安装）   │
    → is_reactive(value)?  ← 只在包装 setter 中判断       │
      Yes → 旧绑定清理()                                  │
           bind(self, prop=value)  ← create_effect 订阅   │
      No  → 原始 setter(self, value)  → property setter   │
                      │                                    │
                      └────────────────────────────────────┘
                              ↓
          组件 property setter 收到的是纯值（list / bool / str）
          无需关心它来自信号还是静态赋值
```

```python
# ✅ 正确：组件零感知，直接赋值，响应式逻辑由包装 setter 自动处理
class Select(Component):
    def __init__(self, options=None, value=None, **kwargs):
        super().__init__(**kwargs)
        self._selected_label = ""
        self._on_change = on_change
        # 直接赋值，包装 setter 自动处理响应式绑定
        self.options = options
        self.value = value
        self.placeholder = placeholder

    @options.setter
    def options(self, val):
        self._options = self._normalize_options(val)  # val 已是纯 list
        self.request_layout()

# ❌ 错误：组件自行 import is_reactive 并判断
from ...core.reactive import is_reactive

class Select(Component):
    def __init__(self, options=None, **kwargs):
        if is_reactive(options):              # ❌ 组件不应做这个判断
            self._options = options()
            self._raw_signal = options         # ❌ 组件不应持有信号引用
            self.create_effect(lambda: ...)    # ❌ 组件不应在属性绑定中调用 create_effect
        else:
            self._options = options

    @options.setter
    def options(self, val):
        if is_reactive(val):                  # ❌ setter 也不应做此判断
            ...
```

**禁止清单：**

| 禁止行为 | 说明 |
|:---|:---|
| `from ...core.reactive import is_reactive` | 组件不应导入响应式判断函数 |
| `if is_reactive(value):` | 只有 `ui/core.py` 的 `_wrap_property_setter` 和 `core/binding.py` 的 `bind` 可以做这个判断 |
| `self.create_effect(...)` 用于属性绑定 | 属性绑定由框架自动处理；但 `on_mount` 中创建生命周期副作用是允许的（见下方说明） |
| `self._raw_xxx_signal = signal` | 组件不应持有原始信号引用 |
| `self._reactive_xxx = True` | 普通组件不应追踪"是否响应式"的状态（控制流组件除外） |

**`self.create_effect()` 的两种使用场景：**

| 场景 | 是否允许 | 说明 |
|:---|:---|:---|
| **属性绑定**（替代 `_wrap_property_setter` 的功能） | ❌ 禁止 | 框架已自动处理，组件不应重复创建 |
| **生命周期副作用**（`on_mount` 中监听外部数据、日志等） | ✅ 允许 | `Component.create_effect()` 会自动绑定到组件生命周期，卸载时自动清理 |

```python
# ✅ 正确：on_mount 中创建生命周期副作用
class CounterComponent(Column):
    def on_mount(self):
        self.create_effect(lambda: self._on_count_change())
```

**例外：控制流组件（Switch / Match / Show / For）**

控制流组件的直接子组件列表随响应式条件变化而**增删重建**，这是框架级的行为，不属于普通组件的属性绑定范畴。这些组件的响应式子组件重建使用 `create_effect` 是正确的。它们也使用 `self._is_reactive` 标记自身状态，这是合理的框架内部实现。

### 5. Flutter 风格单次约束驱动布局

采用 **纯 Flutter 风格的约束驱动布局系统**，遵循黄金规则：

> **"Constraints go down. Sizes go up. Parent sets position."**
> （约束向下传递，尺寸向上传递，父组件设置位置）

#### 核心原则

1. **唯一的布局入口**：`layout(constraints)` 是组件计算尺寸的唯一方法
2. **约束向下传递**：父组件为子组件创建约束并调用其 `layout()` 方法
3. **尺寸向上传递**：子组件返回自己的实际尺寸给父组件
4. **父组件决定位置**：父组件在布局完成后通过 `set_bounds_internal()` 设置子组件位置
5. **单次布局**：每个子组件每帧只 `layout()` 一次，父组件不使用子组件的返回值做事后尺寸覆盖
6. **约束闭合**：`layout()` 返回值必须落在父约束内（出口统一 `constraints.constrain(w, h)`）

#### 单次布局（Row / Column）

Flex 容器（Row、Column）采用与 Flutter `RenderFlex.performLayout()` 相同的单次策略：

```
┌─ Phase 1: 测量（Measure）────────────────────────────┐
│  对所有非 flex 子组件：                                 │
│    child.layout(loose_cross_axis_constraints)          │
│      → 交叉轴约束第一遍即为最终约束：                     │
│        STRETCH：cross_min == cross_max（tight）         │
│        其他对齐：cross_min = 0（loose）                 │
│      → 子组件返回的尺寸即最终尺寸                         │
│                                                        │
│  max_child_cross = max(所有子组件交叉轴尺寸)             │
├───────────────────────────────────────────────────────┤
│  Phase 2: 布局 flex 子组件（单次）                      │
│  按 flex 比例分配剩余主轴空间，每个子组件 layout 一次      │
├───────────────────────────────────────────────────────┤
│  Phase 3: 定位（Position）                             │
│  根据 cross_axis_align 计算交叉轴位置                   │
│  child.set_bounds_internal(x, y, w, h)                 │
│    → 位置 = 父组件决定；尺寸 = layout() 返回值            │
└───────────────────────────────────────────────────────┘
```

**关键规则：**
- 每个子组件每帧只 `layout()` 一次，深层嵌套成本 O(depth) 而非 O(2^depth)
- STRETCH 在 Phase 1 直接传 tight 交叉轴约束，**不做任何事后 bounds 覆盖**（`set_bounds_internal` 的尺寸恒等于 `layout()` 返回值）
- 交叉轴无限（`max == inf`）时 STRETCH 退化为 loose（无法 tight）
- 组件在 `layout()` 中根据 `constraints.max_height` 决定交叉轴尺寸，不依赖父容器状态
- 需要"撑满兄弟组件高度"的组件（如 `Divider`）必须自行处理约束：有限交叉轴时填满可用空间，无限约束时使用自身首选尺寸，**不得依赖父容器二次布局**

#### 组件布局行为分类

| 分类 | 典型组件 | 布局策略 |
|:---|:---|:---|
| **Flex 容器** | Row, Column | 单次：测量 → flex 分配 → 定位 |
| **约束传递** | Container, Padding | 减少约束 → 布局子组件 → 加回 margin/padding |
| **叠加布局** | Stack | 统一约束 → 先布局非 Positioned → 再布局 Positioned；LOOSE 尺寸取子组件最大值，EXPAND 填满约束 |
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
    enforce(other)  # 将自身 min/max 各自 clamp 到 another 约束范围（交集）
```

#### 布局调用链

```
Window._on_paint()
  → window.layout(BoxConstraints.tight(window_w, window_h))
    → child.layout(child_constraints)
      → Row.layout()                        ← Phase 1/2: 每个子组件 layout 一次
      → child.set_bounds_internal(x,y,w,h)  ← Phase 3: 定位（尺寸 = layout 返回值）
    → update_absolute_position()
    → render()
```

#### 尺寸计算优先级（Flutter 约束驱动模型）

用户显式设置的 `width`/`height` 通过 `get_preferred_size()` 在 `layout` 阶段参与约束计算，而非在 `set_bounds_internal` 中事后覆盖。这遵循 Flutter 的核心原则：

> **组件的尺寸由约束（Constraints）和首选尺寸（Preferred Size）共同决定，而非由组件自身单方面决定。**

##### 尺寸决策流程

```
用户设置 width/height
       ↓
get_preferred_size()  ← 返回用户设定值（通过 effective_xxx 属性）
       ↓
layout(constraints)   ← 在约束范围内选择尺寸：
│                      final = max(min_constraint, min(pref, max_constraint))
│                      self.width = final_w
│                      self.height = final_h
       ↓
set_bounds_internal(offset_x, offset_y, width, height)
                       ← 父组件分配的位置和尺寸
                       ← 子组件直接接受，不做任何修改
```

##### `set_bounds_internal` 原则

**核心原则：`set_bounds_internal` 由父组件调用，子组件直接接受父组件给定的位置和尺寸，不做任何修改。**

布局流程中尺寸的确定完全在 `layout()` 阶段完成：

1. 子组件通过 `get_preferred_size()` 告诉父组件"我想要多大"
2. 父组件根据首选尺寸和约束，调用 `child.layout(constraints)` → 子组件在约束范围内确定自己的尺寸
3. 父组件将 `layout` 返回的尺寸传给 `child.set_bounds_internal(x, y, w, h)`
4. 子组件直接接受，不做任何修改

```python
# ✅ 正确：子组件不重写 set_bounds_internal，直接使用基类实现
# （无需重写，基类 Component.set_bounds_internal 已正确实现）

# ❌ 错误：子组件在 set_bounds_internal 中修改父组件的决定
def set_bounds_internal(self, offset_x, offset_y, width, height):
    pref_width, pref_height = self.get_preferred_size()
    final_width = min(pref_width, width)  # 子组件否决了父组件的分配
    super().set_bounds_internal(offset_x, offset_y, final_width, final_height)
```

**为什么子组件不能修改 `set_bounds_internal` 的参数？**

在 Flutter 的约束驱动模型中，父组件根据子组件的 `layout()` 返回值来分配空间。所有父组件（Column、Row、SizedBox 等）都是将 `layout` 返回的尺寸传给 `set_bounds_internal`。如果子组件在 `set_bounds_internal` 中修改了尺寸，会导致：
1. 父组件的布局计算失效（如 Row/Column 的对齐逻辑）
2. 组件无法被 SizedBox 等容器强制约束
3. 嵌套布局中的尺寸不一致

**用户设定的 `width`/`height` 如何生效？**

用户设定的尺寸通过 `effective_xxx` 属性在 `get_preferred_size()` 中返回，然后在 `layout()` 中参与约束计算：

```python
# Button 的 effective_height 优先返回用户设定值
@property
def effective_height(self) -> int:
    if self._height is not None:
        return self._height  # 用户设定值
    return control_metrics(self._size)['height']  # 共享三档映射（§10）

# get_preferred_size 使用 effective_height
def get_preferred_size(self):
    button_height = self.effective_height  # 已包含用户设定值
    return (button_width, button_height)

# layout 在约束范围内选择尺寸
def layout(self, constraints):
    pref_w, pref_h = self.get_preferred_size()
    self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
    self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
    return (self.width, self.height)
```

这与 Flutter 的 `SizedBox` → `BoxConstraints.tightFor(...)` → `additional.enforce(parentConstraints)` → `child.layout(...)` 机制一致：用户设定的尺寸转化为约束并与父约束取交集，由布局系统统一处理。

#### 开发规范

✅ **必须**：
- 直接在 `layout()` 中根据约束和内容计算尺寸，设置 `self.width` 和 `self.height`
- 所有 layout 出口统一 `self.width, self.height = constraints.constrain(w, h)`（约束闭合）
- Flex 容器必须单次布局：STRETCH 时第一遍即传 tight 交叉轴约束，子组件尺寸 = `layout()` 返回值
- SizedBox 等固定尺寸组件的子约束用 `additional.enforce(constraints)` 与父约束取交集
- 使用 `set_bounds_internal()` 设置子组件位置和尺寸
- 子组件不得重写 `set_bounds_internal()` 来修改父组件给定的尺寸
- 用户设定的 `width`/`height` 通过 `effective_xxx` 属性在 `get_preferred_size()` 中返回
- 详细布局流程请参阅 `docs/GUIDE_layout.md`

❌ **严禁**：
- 在 `render()` 中计算尺寸
- 忽略父组件传递的约束
- 在 `layout()` 中手动遍历父组件链
- 对同一子组件每帧调用 `layout()` 超过一次（二次 re-layout 会击穿测量缓存并导致尺寸不一致）
- 在 `set_bounds_internal()` 中修改父组件传入的 `width/height`（子组件应通过 `get_preferred_size()` → `layout()` 表达尺寸需求）

### 6. 主题与设计令牌

- **Theme 系统**：基于 Ant Design 5.x 设计，`Theme` 持有所有属性（扁平），从 `SeedTokens` 自动生成。组件通过 `theme_manager.current_theme` 获取当前主题属性。**种子默认值与状态派生公式对齐 Element Plus**（primary `#409EFF` / success `#67C23A` / warning `#E6A23C` / error `#F56C6C` / info `#909399`）。
- **自定义主题**：构造 `SeedTokens` → `Theme(seeds)` → `theme_manager.register(theme)`。种子表达不了的定制用 `overrides` 做 token 级最终覆盖（如 `SeedTokens(overrides={"font_size_sm": 13})`；key 必须是派生 token 名，未知 key 抛 `ValueError`，`"#RRGGBB"` 字符串自动转 `Color`）。主题管理器是纯命名注册表，切换一律 `set_theme(注册名)`，不做基于 `is_dark` 的智能切换（后续可添加其他类型的主题）。
- **统一调色板**：所有颜色、间距、圆角必须通过 `theme_manager.current_theme` 获取，禁止在组件中硬编码十六进制颜色值。
- **动态切换**：框架支持运行时切换主题（`theme_manager.set_theme(主题名)`，按注册名切换），`Window` 已注册主题监听（切换时自动整窗重布局 + 重绘）。**组件规范**：
  - 颜色/尺寸**在 render/layout 时从 `theme_manager.current_theme` 动态读取**（如 `effective_xxx` 属性），禁止在类属性、模块级常量或 `__init__` 默认参数中缓存主题值（导入时冻结，切主题不更新）
  - 尺寸映射统一走 `ui/_metrics.py`，语义色解析统一走 `ui/_semantic_colors.py`；两者都按当前 `Theme` 实例缓存，**禁止在类属性、模块级常量或 `__init__` 默认参数中缓存主题值**
  - 组件只声明「我消费哪个 metric / DEFAULT 的 token 角色」，不得再各自维护 `_SIZE_CONFIG` / `_TYPE_PREFIX` 映射表
  - 需要 `effective_xxx` 的默认参数一律 `Optional = None`，由 `effective_xxx` 在访问时解析

#### EP 状态变体 token 与组件状态色（对齐 Element Plus）

**状态变体 token**（每个语义色 X ∈ primary/success/warning/error/info 各 6 个，`_derive()` 循环生成）：

| token | 公式 | 典型用途（EP 变量） |
|:---|:---|:---|
| `X_light3` | 基色混入 30% 白 | 实底按钮悬停底/边框（`--el-color-X-light-3`） |
| `X_light5` | 50% 白 | plain 边框、实底禁用底/边框 |
| `X_light7` | 70% 白 | default 按钮悬停边框 |
| `X_light8` | 80% 白 | plain 禁用边框、Alert 边框 |
| `X_light9` | 90% 白 | plain 底、default 按钮悬停底、Alert/选中项底 |
| `X_dark2` | 混入 20% 黑 | 实底/plain 点击（active）底/边框 |

亮色主题向白色混合；暗色主题（`is_dark`）light-N 向 `color_bg_base` 混合、dark-2 向白色混合（对齐 EP 暗色主题行为）。

**default 类型专属系列**（EP 默认按钮：中性底/边框/文字 + primary 着色的悬停/点击态）：`default_color`/`default_bg`/`default_border`、`default_hover_color/bg/border`、`default_active_color/bg/border`、`default_disabled_color/bg/border`。另有中性 token `border_light`（≈ EP border-color-light）。

**组件状态矩阵**（已按 EP 对齐，新增/改组件必须遵循）：

| 组件 | 常规 | 悬停 | 点击 | 禁用 |
|:---|:---|:---|:---|:---|
| Button 实底 DEFAULT | default_bg / default_border / default_color | default_hover_* | default_active_* | default_disabled_* |
| Button 实底 类型X | X / X / white | X_light3 / X_light3 / white | X_dark2 / X_dark2 / white | X_light5 / X_light5 / white |
| Button plain 类型X | X_light9 / X_light5 / X | X / X / white | X_dark2 / X_dark2 / white | X_light9 / X_light8 / X_light5 |
| Button only_text | 无底 / 类型色 | 灰底 fill_tertiary / 文字不变 | 灰底 fill_secondary / 文字不变 | 无底 / text_disabled |
| Tag（默认 light 效果） | bg=X_light9 / border=X_light8 / text=X（DEFAULT 跟随 EP = primary 系列） | 关闭钮：类型色圆底 + 白图标 | 按下 = 圆底加深 | — |
| Tag light=True（EP plain） | bg_container / X_light5 / X | 同左 | 同左 | — |
| Text | DEFAULT → `default_color`，类型 → 语义色 | — | — | — |
| Checkbox/Radio | 未选中悬停边框 = `primary` | | | |

按钮的状态色解析统一走 `Button._get_state_colors()`（返回 `(bg, border, text)`，bg/border 可为 None）；自定义 `color` 时按同一比例用 `Color.mix` 现算。

#### 语义色使用纪律（Demo / 业务页面同样适用）

语义色**只表达状态与意图**，不做装饰性着色：

| 规则 | ✅ 正确 | ❌ 错误 |
|:---|:---|:---|
| 主操作唯一：一屏主操作至多一个 `primary`，其余操作 `default`（或 `plain`） | 快速导航卡第一项 `primary` + 其余 `default` | 五个导航按钮用满 primary/success/warning/error/info 五种色 |
| 红色（error）仅表达危险/破坏性操作 | "删除最后一个" 用 `type="error"` | "表单组件"（普通导航）用 `type="error"` |
| 同级指标统一字号与颜色，用尺寸/字重拉层级 | 三张统计卡指标值同为 24px bold `primary` | 三张卡分别 28/20/20px 蓝/绿/橙 |
| 多色仅用于「类型展示」场景（Tags/状态示例），或由数据状态决定 | 标签展示卡遍历全部类型色 | 进度条三条分别绿/蓝/橙装饰 |
| 中性文本用默认 `Text`（`default_color`），`type="info"` 留给「信息提示」语义 | 页面副标题用默认色 | 所有灰色小字都写 `type="info"` |

#### 排版令牌：字号与行高

- 字号家族：`font_size_xs/sm/base/lg/xl`（10/12/14/16/18，由 `font_size_base` 派生）。界面只用 5-6 档，**不要为单个页面发明一次性字号**（如 11px 低于最小档，禁止使用）。
- 行高家族：`line_height_sm/base/lg/xl`（20/22/24/26，与字号配对，比例对齐 antd）。多行文本用 `Text(line_height=...)` 显式控制节奏；未指定时使用渲染器实测行高。
- 代码/终端表面：`bg_code`（两个主题下均为深色表面，Console / 代码块消费）。

### 7. 平台无关性目标

平台抽象边界必须保留，但**去 hwnd 化的渲染目标抽象按 ADR 0003 暂缓**（由第二个真实后端驱动，不凭猜测提前设计）：
- **抽象接口**：平台功能必须通过 `ISystem`（系统服务）/`IWindow`（每窗口）/`IRenderer`（渲染）/`IGraphicsContext`（绘制上下文）等接口定义。`WindowManager` 不是公开抽象接口，而是各后端内部的助手（如 `WindowsWindowManager`：窗口类注册/WndProc 路由/共享 COM/进程级显示器方法）。
- **渲染目标句柄**：`IRenderer` / `IRootHost` 的 `window_handle` 是**不透明 token**（Windows 为 `HWND`、headless 为合成整数），渲染器之外不得解释其类型。UI 层不得新增对 `Window.hwnd` 的读取：`ui/core.py` 的测量上下文与 `ui/window.py` 的渲染器透传是受限逃逸口，由 `Window` 统一持有。完整 `RenderTargetHandle` 抽象的触发条件与迁移路径见 `docs/adr/0003-renderer-interface.md`。
- **逻辑下沉**：复杂的 UI 交互逻辑（如输入法处理、拖拽选择）应尽量在组件层或窗口层实现，而非绑定在特定平台的消息处理中。

> **现状说明**：生产后端当前仅 Windows 平台可用，含两个渲染器实现：`DCompRenderer`（DirectComposition 分层合成，Win8.1+，`IRenderer.supports_layers=True`，按脏层局部重绘）与 `D2DRenderer`（DC Render Target 单层渲染，Win7 兼容）。两者由 `windows/renderer_factory.py` 按 `TINY_GUI_RENDERER`（auto/dcomp/d2d，默认 auto 探测 + 失败回退）选择，共享同一套文本测量/图像解码基础设施与进程级 DComp 设备链；分层协议（`mark_layer_dirty` / `begin_layered_frame` / `should_paint_layer` / `begin_paint_layer` / `end_paint_layer` / `end_layered_frame`）默认单层回退，headless/D2D 零感知。**分层机制与脏区处理由平台层（渲染器）统一管理**：层的表面生命周期、脏状态、脏区并集合并、部分更新（`BeginDraw(updateRect)`，经实测 updateRect 版 RT 使用完整表面坐标系、绝对坐标绘制即可）、重绘调度、尺寸重建均在渲染器内部；UI 层只做组件→视觉组归因与保守脏区提示（`Window._layer_dirty_reports`，脏区为可选提示）并声明/上报，组件层完全无感知。后端选择为**惰性解析**（PEP 562 模块级 `__getattr__` + 注册表 `_BACKEND_SPECS`）：`import tiny_gui` 不触发解析，首次平台使用（别名访问 / `get_platform_backend()` / `get_system()` / 创建 Window）才按候选链解析——`TINY_GUI_BACKEND` 支持逗号分隔候选链（如 `windows,headless`，从左到右尝试；`auto`/未设置为平台默认候选，非 Windows 无默认候选则报 `NotImplementedError` 并提示 headless），未知名字立即 `ValueError`；`list_platform_backends()` 枚举可用后端；配置读取统一走 `platform/hints.py`（程序化覆盖 > 环境变量，`set_hint` 可在首次使用前程序化设置）。新增后端需实现 `ISystem`/`IWindow`/`IRenderer`、提供 `get_backend_capabilities()` 能力声明（`platform/capabilities.py`：显式声明全部字段；能力为 False 的 API 遵循降级契约——查询返回安全默认值、操作返回 False/no-op + 日志；`tray` 需与 `ISystemTray.is_available()` 一致，`taskbar_*` 需与 IWindow 查询一致），并在注册表中登记、接入 `tests/platform/conformance/` 一致性矩阵（已覆盖 `IGraphicsContext`/`IRenderer`/`ISystem`/`IWindow`/能力声明契约）。

### 8. 帧调度与动画系统

框架采用 **Flutter VSync 驱动模型** 实现动画与渲染的帧调度，确保动画流畅的同时不阻塞用户交互。

> 完整教程（含代码示例、Flutter 对照、隐式动画内部原理）见 `docs/GUIDE_animation.md`。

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

#### 8.3 关键设计原则

- **VSync 驱动**：不立即重绘，而是等待下一个"VSync"（`WM_TIMER`），帧率由显示器刷新率决定
- **先处理输入，再渲染**：`WM_TIMER` 是 Windows 最低优先级消息，用户输入事件（鼠标/键盘）总是先于动画帧处理
- **One-shot 定时器**：`WM_TIMER` 触发后立即 `KillTimer`，在 `_on_paint` 中按需重新 `SetTimer`，避免定时器堆积
- **`_frame_scheduled` 防重复**：当前帧未完成时不会重复调度，类似 Flutter 的 `_hasScheduledFrame`
- **最小化挂起帧循环**：窗口最小化（`WINDOW_MINIMIZE`）时停止动画帧定时器（`_suspend_frame_loop`），恢复/最大化时若有活跃动画则重新调度（`_resume_frame_loop`）；不可见窗口不再持续渲染
- **动态帧间隔**：通过 `GetDeviceCaps(VREFRESH)` 查询显示器实际刷新率，自动适配 60Hz/120Hz/144Hz 等不同显示器
- **Delta 钳制**：`AnimationManager._MAX_DELTA = 1/15`（~67ms），防止窗口拖拽/挂起恢复后的动画大跳跃

#### 8.4 动画系统类图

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

#### 8.5 一次性/重复定时器

对于非动画的定时任务（如延迟操作、轮询），仍使用 `timer_manager`：

- **一次性定时器**：`timer_manager.set_timer(callback, interval_ms)`
- **重复定时器**：`timer_manager.set_interval(callback, interval_ms)`
- **主线程调度**：通过 `set_scheduler()` 将回调调度到主线程执行，避免 UI 更新的线程安全问题

**按时变化性质选择机制（严禁"定时任务借用动画帧循环"）：**

| 变化性质 | 机制 | 空闲开销 |
|:---|:---|:---|
| 每帧值连续变化（透明度/位移/旋转等） | 动画系统帧循环（AnimationManager/Scheduler） | 动画期间 60fps（合理） |
| 定时点触发（N 秒后隐藏/切换/闪烁） | `timer_manager`（set_timer / set_interval） | **零渲染** |
| 事件驱动瞬时变化（hover/拖拽/滚动） | `request_repaint()` 单次 | 零渲染 |

```python
# ✅ 正确：定时任务用 timer_manager（空闲零渲染）
window.timer_manager.set_interval(self._on_autoplay_tick, self._interval)

# ❌ 错误：用动画帧循环实现定时任务
# is_animation_active() 恒 True + on_animation_frame 里检查时间
# → 帧循环持续 60fps 渲染，只为定时点变化，空闲也烧 CPU
```

> 已统一改造的先例：Carousel 自动轮播、Input 光标闪烁、Notification 自动关闭（原借用帧循环 → timer_manager）；Scrollbar 自动隐藏（50ms 轮询 → 延迟 timer + 淡出动画（AnimationController））。

#### 8.6 隐式动画组件（Implicit Animations）

隐式动画是 Flutter 风格的核心动画模式：**属性变化时自动执行动画过渡，子组件对动画零感知**。

与显式动画（需手动管理 `AnimationController`、实现 `Animatable` 接口）不同，隐式动画只需修改组件属性（或调用 `update()`），动画自动触发。

##### 8.6.1 统一范式：`AnimatedProps` 属性驱动

**`AnimatedProps` 是唯一的属性驱动隐式动画组件**（`ui/display/animated_props.py`）。它包裹任意组件（效果组件或其他组件），把目标属性 kwargs 逐帧写入子组件，子组件对动画零感知：

```python
from tiny_gui.ui.display.animated_props import AnimatedProps

# 初始目标 kwargs 为快照（直接赋值，不触发动画）
anim = AnimatedProps(
    opacity=0.2, rotation=360,              # 目标属性：数值 / Color / 颜色字符串 / 数值元组 / Alignment
    duration=1.2, curve=Curves.ease_in_out,
    child=Opacity(opacity=1.0, child=box),
)

# 目标变化 → 从当前插值自动 tween 到新目标
anim.update(opacity=0.8, rotation=0)
```

**支持的目标值类型与 Tween 对应：**

| 目标值类型 | Tween | 典型属性 |
|:---|:---|:---|
| 数值（int/float） | `Tween` | `opacity`, `rotation`, `scale_x/y`, `dx/dy`, `reveal`, `preferred_width/height` |
| `Color` / 十六进制字符串 / rgb 元组 | `ColorTween` | `bg_color`, `border_color`, `shadow_color` |
| 数值元组 | 逐分量插值 | `padding`, `margin` |
| `Alignment(x, y)` | 逐分量插值 | `Align.alignment` |

**关键规则：**

1. **子组件零感知**：子组件不需要实现任何动画接口、不需要持有 `AnimationController`、不需要知道自己在被动画化。动画完全由父级 `AnimatedProps` 组件负责。
2. **失效职责在子组件**：`AnimatedProps` 逐帧 `setattr` 子组件属性，不调用 `request_repaint`/`request_layout`——由子组件 property setter 自行失效（效果组件 `request_repaint`、布局组件 `request_layout`），符合组件自治原则。动画期间的持续重绘由 AnimationManager 帧循环驱动。
3. **属性校验**：目标属性必须在子组件上存在（`hasattr`），目标值类型必须可插值，否则构造或 `update()` 时抛 `ValueError`（防拼写错误静默失败）。
4. **默认快照不触发动画**：构造时 kwargs 直接赋给子组件（初始状态）；只有 `update()` 才启动动画。
5. **触发时机参数**（见 8.6.5）：`animate_on_mount` 挂载播放一次；`repeat`/`auto_reverse` 循环或往返（呼吸）；`keep_repeat_on_update` 控制 update 是否保留循环；`stop()` 停止推进。
6. **响应式组合**：`AnimatedProps` 不处理响应式绑定（响应式属性由目标组件自身 setter 瞬时响应，无动画）；用户可在自己的 `create_effect` 中调用 `update()` 响应信号变化。
7. **命中测试零改动**：子组件属性就是当前动画值（单状态语义），`find_component_at` 无需读取插值。

```python
# ✅ 正确：子组件是普通组件，对动画一无所知
AnimatedProps(opacity=0.5, child=Opacity(child=Text("Hello")))

# ❌ 错误：不要在子组件中写动画逻辑
class MyAnimatedText(Text, Animatable):  # 不需要这样
    ...
```

##### 8.6.2 与效果组件配合（合成层动画）

效果组件（`Opacity`/`Transform`/`ClipRect`/`Shadow`/`Border`/`Background`）保持纯静态，由 `AnimatedProps` 包裹驱动：

```python
# 透明度：0.2 → 1.0（update 驱动）
fade = AnimatedProps(opacity=0.2, duration=1.2, child=Opacity(opacity=0.2, child=box))
fade.update(opacity=1.0)

# 透明度呼吸：1.0 ↔ 0.2 无限往返（挂载即自动播放）
breath = AnimatedProps(
    opacity=0.2, duration=1.2, repeat=0, auto_reverse=True,
    child=Opacity(opacity=1.0, child=box),
)
breath.stop()  # 停止呼吸，保留当前值

# 旋转：0° → 360°（Transform 旋转枢轴为局部中心）
spin = AnimatedProps(rotation=360, duration=2.0, child=Transform(rotation=0, child=box))

# ClipRect 水平揭示：新增 reveal 属性（0.0~1.0，默认 1.0 完全显示）
reveal = AnimatedProps(reveal=0.0, duration=1.0, child=ClipRect(reveal=1.0, child=content))
reveal.update(reveal=1.0)
```

> `ClipRect.reveal` 是唯一为此新增的可动画属性：`render` 的裁剪宽度与 `find_component_at` 的命中范围均按揭示比例收窄，动画期间天然一致。

##### 8.6.3 布局动画

`AnimatedProps` 逐帧赋布局属性同样生效——布局组件 setter 自带 `request_layout()`，动画帧循环驱动每帧重新布局：

```python
# 尺寸/背景色动画：Container 用基类 preferred_width/height 与 bg_color
box = AnimatedProps(
    preferred_width=200, preferred_height=60, bg_color=Color(230, 162, 60),
    duration=0.5,
    child=Container(width=100, height=40, bg_color=Color(64, 158, 255), child=Text("Box")),
)

# 对齐动画：Align 的 alignment 属性
align = AnimatedProps(
    alignment=Alignment(1.0, 1.0), duration=0.5,
    child=Align(alignment=Alignment(-1.0, -1.0), child=box),
)

# 内边距动画：Padding 的 padding 属性
pad = AnimatedProps(
    padding=(30, 20, 30, 20), duration=0.5,
    child=Padding(padding=(5, 5, 5, 5), child=content),
)
```

**注意**：动画应作用于"配置型"属性（`preferred_width`/`preferred_height` 等），而非布局引擎写入的 `width`/`height`。配置属性变化触发 `request_layout()`，布局引擎在下一帧按新配置重新布局——不需要任何 `_layout_flag` 之类的保护机制。

##### 8.6.4 内部原理

```
AnimatedProps.update(opacity=0.8)
       ↓
  属性变化？ target == 当前目标 → no-op
       ↓
  每属性：Tween(当前插值, 新目标).animate(curved)   ← 从当前值续接
       ↓
  controller.reset() + forward() + AnimationManager.register
       ↓
┌──────────────────────────────────────────────────────────┐
│ Window._on_paint()                                       │
│   1. AnimationManager._process_frame(delta)              │
│      → controller.on_animation_frame()                   │
│      → controller 通知 AnimatedProps._on_animation_changed│
│        → 逐属性 setattr(child, name, anim.value)         │
│          → 子组件 setter 自行 request_repaint/layout      │
│   2. Layout → Paint                                     │
└──────────────────────────────────────────────────────────┘
```

- listener 挂在 **controller** 上（每帧无条件通知），而非各 Animation（Animation 仅值变化时通知，完成帧可能因缓存值相同而静默）
- 多属性共享单个 controller：任一属性 `update()` 会重启所有进行中的属性动画（与历史 AnimatedContainer 行为一致）
- 帧循环驱动重绘，`_on_animation_changed` 无需调用 `request_repaint`

##### 8.6.5 触发时机

`AnimatedProps` 提供动画触发时机配置（均为构造参数）：

| 参数 | 默认 | 说明 |
|:---|:---|:---|
| `animate_on_mount` | `False` | 挂载时从子组件初值动画到目标值（播放一次）。`False` 时构造 kwargs 直接快照 |
| `repeat` | `None` | 到达目标后的循环次数：`None` 不循环 / `0` 无限循环 / `N` 重复 N 次。非 `None` 时**隐含挂载启动**（循环需要 begin = 子组件初值） |
| `auto_reverse` | `False` | 循环时是否往返（`True` 呼吸效果 / `False` 从头重播）。仅配合 `repeat` 使用 |
| `keep_repeat_on_update` | `True` | `update()` 重启动画时是否保留循环配置（`False` 则本次更新后不再循环） |

```python
# 挂载播放一次（fade-in）：构造时不快照，mount 时 0.0 → 1.0
fade_in = AnimatedProps(opacity=0.0, duration=0.5, animate_on_mount=True, child=box)

# 无限呼吸：挂载即播放，1.0 ↔ 0.2 往返（repeat 非 None 隐含挂载启动）
breath = AnimatedProps(
    opacity=0.2, duration=1.2, repeat=0, auto_reverse=True,
    child=Opacity(opacity=1.0, child=box),
)
breath.stop()                # 停止推进，保留当前值
breath.update(opacity=0.5)   # 默认保留循环配置 → 继续呼吸（幅度 0.2↔0.5 区间外会变化）
```

- **mount 播放语义**：构造时记录子组件初值（`begin`），`mount()` 时创建 `Tween(begin→target)` 并启动；`begin == target` 的属性跳过
- **循环机制**：透传 `AnimationController.repeat(times, auto_reverse)`；`reset()`/`forward()` 不清循环标志，`update()` 重启后循环配置天然持久
- **`keep_repeat_on_update=False`**：`update()` 时清除循环标志（`AnimationController` 无公开"取消循环"API，内部直接操作私有标志）
- **循环停止**：`stop()` → `controller.stop()` → `is_animation_active()=False` → AnimationManager 自动清理帧循环

#### 8.7 核心能力优先原则（禁止自造轮子）

**核心原则：组件实现机制性能力（动画、定时、焦点、浮层、主线程调度等）时，必须使用核心层提供的设施，禁止手写等价机制。**

| 能力 | 核心模块 | 组件标准接入方式 |
|:---|:---|:---|
| 逐帧连续变化（透明度/位移/旋转/尺寸等） | `core/animation.py` | `AnimationController` + `Tween`/`CurvedAnimation` 自驱动（参考 `Collapse`/`_overlay_base`），或 `AnimatedProps` 包裹子组件隐式动画 |
| 定时点触发（N 秒后隐藏/切换/闪烁） | `core/timer_manager.py`（经 `window.timer_manager`） | `set_timer` / `set_interval`，用毕 `kill_timer` 清理，组件 `on_unmount` 兜底 |
| 焦点与鼠标捕获 | `core/focus_manager.py` | `window.focus_manager.request_focus` / `request_mouse_capture` / `release_mouse_capture` |
| 浮层展示 | `core/content_stack.py`（ContentStack）+ `ui/overlay/overlay_manager.py`（OverlayManager / OverlayLayer） | 继承 `_OverlayComponentBase`、`Window.show_overlay()` 或 `Portal`；每个浮层条目由独立 `OverlayLayer` 承载，布局/生命周期归树 |
| 主线程调度 / 后台任务 | `core/event_loop.py`、`core/scheduler.py`、`core/background.py` | `event_loop.post_event` / `run_in_background` 回主线程写值 |
| 属性响应式绑定 | `core/reactive.py` + `core/binding.py` | 直接赋值，由 `_wrap_property_setter` 自动处理（见 §4），组件不得自行订阅 |

**禁止清单：**

| 禁止行为 | 说明 |
|:---|:---|
| `time.time()` / `time.monotonic()` 手工计算进度并线性插值 | 连续值变化一律 `AnimationController` + `Tween`；手工计时无帧同步、无 delta 钳制 |
| 用 `set_interval(cb, 16)` 充当帧循环驱动连续变化 | 定时器只用于定时点触发；连续变化由 AnimationManager 帧循环驱动（空闲自动停帧） |
| `threading.Timer` / 自建线程做 UI 定时 | UI 更新必须回主线程；统一走 `timer_manager`（已接 scheduler） |
| 后台任务自建线程 | 用 `run_in_background`（结果自动回主线程） |
| 自建 easing/lerp 函数 | 使用 `Curves` / `Tween` / `ColorTween`（`core/animation.py`） |

```python
# ✅ 正确：定时点用 timer_manager，连续淡出用动画系统（停留期零渲染，淡出期帧循环驱动）
def notify_scroll_active(self):
    self._auto_visible = True
    self._auto_hide_timer_id = window.timer_manager.set_timer(self._on_hold_end, 900)

def _on_hold_end(self):
    window = self.get_root_window()
    am = getattr(window, "animation_manager", None)
    self._fade_ctrl.reset()
    self._fade_ctrl.forward()          # 连续值变化由动画系统推进
    am.register(self._fade_ctrl)

# ❌ 错误：16ms interval 手工计时 + 手工插值（绕开动画系统自造帧循环）
self._fade_timer_id = timer_manager.set_interval(self._on_fade_tick, 16)

def _on_fade_tick(self):
    elapsed = time.time() - self._last_scroll_time
    self._opacity = max(0.0, 1.0 - (elapsed - 0.9) / 0.6)
```

> 判定标准见 §8.5 选择表：**"值随时间连续变化"用动画系统；"某个时间点发生一次"用 timer_manager**。`time.*` 仅允许用于性能统计（`perf_stats`）和平台输入时序守卫（如 IME），不得用于动画进度计算。

> **"能力未用 ≠ 违规"**：组件缺失过渡动画（如 Carousel 切换、Tabs 指示条当前为硬切）属于功能缺口而非违规；补齐时必须按本原则用核心能力实现，不得手写插值。

#### 8.8 直接 Animatable 的逐帧失效义务（分层渲染）

**核心原则：直接实现 `Animatable` 接口（注册到 `AnimationManager`）的组件，必须在 `on_animation_frame`（或 controller listener）中对本帧变化的可视区域调用 `request_repaint()`。**

帧循环（`schedule_repaint` → WM_TIMER → `invalidate_rect`）只驱动 WM_PAINT；**分层渲染（DComp）下绘制完全由脏标记驱动**：`_paint_layers` 经 `should_paint_layer` 跳过干净视觉组，脏标记只能由组件主动调用 `request_repaint()` / `request_layout()` 上报（`mark_layer_dirty`）。若动画组件只改内部状态而不逐帧失效，则帧循环空转（CPU 白烧）、所在层永不重绘，视觉冻结——只有其他操作（滚动/悬停等）恰好弄脏该层时才跳变（历史症状：`demo_loading` 的指示器仅在滚动 ListView 时转动）。

```python
# ✅ 正确：动画推进后逐帧声明失效（绘制周期内被 _painting 守卫挂起，仅上报渲染器脏标记）
def on_animation_frame(self, frame: AnimationFrame):
    self._angle = (self._angle + frame.delta_time * 360) % 360
    self.request_repaint()

# ❌ 错误：只改内部状态，依赖"帧循环会重绘"的假设
def on_animation_frame(self, frame: AnimationFrame):
    self._angle = (self._angle + frame.delta_time * 360) % 360
    # 分层渲染下所在层永远干净 → 视觉冻结
```

- 单层渲染（D2D）/headless 后端不受影响：整窗重绘语义下该调用被 `_painting` 守卫吞掉（只挂起补帧标记），零额外开销。
- 属性 setter 驱动的动画（`AnimatedProps` / `Collapse` 等经 `setattr` 逐帧写子组件属性）不受此约束：子组件 setter 已自动 `request_repaint()` / `request_layout()`。
- 时序保证（无自激循环）：TRANSIENT 阶段 `_painting=True` → `request_repaint_from` 只 `mark_layer_dirty` + `_pending_repaint=True`，不立即 invalidate；同帧 `begin_layered_frame` 快照脏状态后按脏区重绘，下一帧仍由 WM_TIMER 单通道驱动。
- 淡出收尾清屏：动画最后一帧 `visible` 已转为 False，但其脏标记驱动的那次绘制**不能跳过**（`_paint_layers` 对「隐藏但 `should_paint_layer` 为真」的浮层组仍绘制一次）——这正是清空表面、避免残影的收尾帧。
- 已按本规范接入：`Spinner` / `SimpleLoading` / `DotLoading`（`_LoadingBase` 子类）、`Progress`（indeterminate）、`Message` 入场动画（controller listener）、`_AnimatedOverlayBase`（Modal/Dialog/Drawer 淡入淡出 listener）、`Scrollbar` 自动隐藏淡出（listener）。

### 9. 事件处理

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

**事件拦截的两个层面：**

| 拦截层面 | 机制 | 适用场景 | 对应框架 |
|---------|------|---------|---------|
| **hit-testing** | 重写 `find_component_at` 返回自身 | Loading 遮罩、Modal 蒙层、禁用区域 | CSS `pointer-events`、Flutter `AbsorbPointer` |
| **事件传播** | `on(capture=True)` + `stop_propagation()` | 全局快捷键、事件委托、条件性拦截 | DOM `addEventListener(capture:true)` |

```python
# ✅ 正确：hit-testing 层面拦截（与 Flutter AbsorbPointer / CSS pointer-events 一致）
def find_component_at(self, x, y):
    if not self.visible or not self.contains_point(x, y):
        return None
    if self._loading and self._child:
        return self
    if self._child:
        child_x = x - self._child.x
        child_y = y - self._child.y
        result = self._child.find_component_at(child_x, child_y)
        if result:
            return result
    return self

# ❌ 不推荐：用 on(capture=True) 拦截 Loading 交互
self.on([EventType.MOUSE_DOWN, ...], lambda e: e.stop_propagation(), capture=True)
```

**关键规则：**
- 任何阶段调用 `event.stop_propagation()` 都会停止后续所有传播
- **MOUSE_ENTER / MOUSE_LEAVE 沿公共祖先链分发，且不冒泡**（对齐 DOM `mouseenter`/`mouseleave`）：
  从 A 移到 B 时，对旧路径公共祖先之外的组件（叶子优先）派发 LEAVE，对新路径公共祖先之外的组件（根优先）派发 ENTER；
  父容器在子组件间移动不会收到 LEAVE/ENTER 回声，悬停状态不抖动；鼠标移出窗口（WM_MOUSELEAVE）时沿悬停路径逐层派发 LEAVE
- **CLICK 仅在按下/释放命中同一目标时合成**（在 A 上按下拖到 B 上释放、空白按下后按钮上释放均不产生 CLICK）；
  双击计数按目标隔离
- **逻辑鼠标捕获与平台层联动**：`request_mouse_capture()` 自动同步平台 SetCapture（拖拽出窗口仍能收到事件），
  WM_CAPTURECHANGED（如 Alt+Tab）自动清理逻辑捕获
- **同一组件同一事件类型可注册多个监听器**：`on()` 追加不覆盖（与 Web `addEventListener` 一致），`off(type, callback)` 移除单个
- **拦截子组件交互应使用 `find_component_at`（hit-testing 层面）**，而非 `on(capture=True)`
- `on()` 注册的回调在目标阶段和冒泡阶段都会触发，与 Web `addEventListener` 行为一致

#### 9.6 坐标系与事件对象

**统一坐标系：**
- 所有鼠标事件的坐标（`event.mouse.x/y`）都是**相对于窗口客户区的逻辑像素**
- 组件使用 `get_absolute_position()` 获取绝对位置，然后计算相对坐标

```python
# ✅ 正确
abs_x, abs_y = self.get_absolute_position()
local_x = event.mouse.x - abs_x

# ❌ 错误：self.offset_x/offset_y 是相对父组件的坐标，与 event.mouse 坐标系不匹配
rel_x = event.mouse.x - self.offset_x
```

- **禁止修改 `event.mouse` 或 `mouse_data`**，应自行计算本地坐标

**事件对象属性：**
- `event.target`：最初触发事件的组件（固定不变）
- `event.current_target`：当前正在处理事件的组件（随传播变化）
- `event.stop_propagation()`：停止事件传播（不可逆）
- `event.prevent_default()`：阻止默认行为（不影响传播）
- `event.is_stopped`：事件是否已被停止传播

#### 9.7 相关文件

- `src/tiny_gui/ui/core.py` — Component 基类，`on()` API 定义
- `src/tiny_gui/ui/event_dispatcher.py` — 三阶段事件流与悬停追踪（`EventDispatcher`，P2-4 抽取）
- `src/tiny_gui/ui/click_synthesizer.py` — CLICK/DOUBLE_CLICK/TRIPLE_CLICK 合成（`ClickSynthesizer`，P2-4 抽取）
- `src/tiny_gui/ui/window.py` — Window 持有分发器/合成器并提供兼容委托入口
- `src/tiny_gui/core/events.py` — Event 基类，`stop_propagation` / `prevent_default` 定义
- `docs/GUIDE_event.md` — 事件处理完整教程

### 10. 参数三层分类原则

组件参数按照**管理职责**分为三层，判断标准是：**框架代码是否需要读取该属性？**

> **"框架读 → 基类管；框架不读但多组件共享 → 通用规范；框架不读且组件独有 → 私有参数"**

#### Layer 1：框架基础设施（基类管理）

**判断标准**：框架的 layout 引擎、事件分发器、渲染管线会主动读取这些属性。

| 参数 | 类型 | 说明 |
| :--- | :--- | :--- |
| `key` | `str/Key` | 框架 diff 用 |
| `id` | `str` | 框架查找用 |
| `renderer` | `PlatformRenderer` | 框架渲染用 |
| `offset_x, offset_y` | `float` | 相对父组件的坐标，布局引擎写入 |
| `x, y` | `float` | 窗口绝对坐标，update_absolute_position() 计算 |
| `width, height` | `float` | 布局引擎写入，渲染管线读取 |
| `visible` | `bool` | 渲染管线跳过不可见组件 |
| `enabled` | `bool` | 事件分发器跳过禁用组件 |
| `parent, _children` | — | 树遍历用 |
| `_position_dirty` | `bool` | 绝对坐标缓存脏标记 |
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

**2A. 样式覆盖参数**（`None` = 使用主题 token（`theme_manager.current_theme`）默认值）

| 参数 | 适用组件 | 统一规范 |
| :--- | :--- | :--- |
| `type` | Button, Text, Tag, Steps | `Union[ComponentType, str]`，`self._type = self.convert_enum(type, ComponentType)` |
| `size` | Button, Text, Tag, Avatar, Checkbox, Radio, Switch, Select, Slider, Rate, Progress, Tabs, Input, Pagination, DatePicker/TimePicker/DateTimePicker | `Union[ComponentSize, str]`，`self._size = self.convert_enum(size, ComponentSize)` |
| `color` | Badge, Avatar, Button, Checkbox, Radio, Select, Slider, Progress, Tag, Text, Alert, Tabs | 主色，`None` 时从 `type` 或主题 token 推导（统一走 `ui/_semantic_colors.resolve_color`） |
| `font_size` | Button, Text, Input, Tag, Avatar, Checkbox, Radio | `None` 时从共享 metrics（`ui/_metrics.py`）取 |
| `border_radius` | Button, Input, Card, Tag | `None` 时从主题 token 取 |
| `height` | Button, Input, Select | `None` 时从共享 metrics（`ui/_metrics.py`）取 |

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

**`None` 表示"使用主题 token / 共享 metrics 默认值"**，禁止硬编码默认值：

```python
from .._metrics import control_metrics

# ✅ 正确：None 时从共享三档映射取默认值
@property
def font_size(self):
    if self._font_size is not None:
        return self._font_size
    return control_metrics(self._size)['font_size']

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
- 样式参数默认值为 `None`，由 property 从主题 token / 共享 metrics 取
- 构造器参数按约定顺序排列
- `padding` / `spacing` 由需要的组件自己管理，不放基类

❌ **避免做法**：
- 不要把子类业务参数传给 `super().__init__()`
- 不要在基类中添加只有部分组件使用的属性（如 `padding`、`spacing`）
- 不要在组件内硬编码尺寸/颜色映射；统一走 `ui/_metrics.py` / `ui/_semantic_colors.py`（值仍来自主题 token）
- 不要在子类中重复定义 `enabled` / `visible`

---

### 11. 属性赋值规范

组件的属性分为两类：**声明式属性**（`reactive_attr`，首选）与**手写 property**（含额外逻辑时保留）。两类属性都由框架统一处理响应式绑定，构造器中直接赋值即可。

#### 声明式属性（首选）

`ui/attributes.py` 的 `reactive_attr` 把「相等守卫 / 枚举转换 / 失效通知 / 响应式绑定」移进 descriptor。构造器在 `super().__init__()` 之后直接赋值，**无需任何前置字段初始化**：

```python
from ..attributes import reactive_attr

class Tag(Component):
    text = reactive_attr(default="", invalidates="layout")
    type = reactive_attr(default=ComponentType.DEFAULT, invalidates="repaint", enum=ComponentType)
    color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")

    def __init__(self, text="", type=ComponentType.DEFAULT, color=None, **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self.type = self.convert_enum(type, ComponentType)  # 静态值转枚举；响应式 getter 原样透传由 descriptor 绑定
        self.color = color
```

- **惰性存储**：未赋值时读取返回 `default`，因此不存在"setter 依赖字段未初始化"问题。
- **响应式绑定**：赋响应式 getter（Signal/Memo）时自动建立订阅（unmount 清理、mount 重建、运行时切换静态值自动解绑），与手写 property 包装 setter 同一套语义。
- **运行时切换**：静态值 ⇄ 响应式 getter 可自由切换。

#### 手写 property（含额外逻辑时保留）

以下场景保留手写 property（`reactive_attr` 不追求 100% 覆盖）：

| 场景 | 示例 |
|:---|:---|
| setter 含缓存清理 | `Text.text`（清分行/测量缓存） |
| setter 含子组件重建 / 条件构造 | `Tag.closable`、`Select.value`（`_rebuild_trigger`） |
| setter 含钳制 / 校验 | `Progress.value`（0~100 钳制） |
| setter 含回调 / 多字段联动 | `Carousel.interval`（重启定时器） |
| getter 为计算默认值（`effective_xxx` 层，见 §17） | `Button.effective_font_size`、`Divider.line_width` |
| 只读派生 / 代理属性 | `Text.is_truncated`、`Dialog.visible`（代理 `_modal`） |

#### 手写 property 的依赖字段初始化位置

手写 property 的 setter 若在相等守卫中读取私有字段（`if self._x == value`），该字段必须在**第一次 setter 调用之前**初始化：

- **禁止 `super().__init__()` 之前初始化**；统一放在 `super().__init__()` 之后、相关 setter 调用之前，并注释说明哪个 setter 依赖它。
- **唯一例外**：基类 `Component.__init__` 的 kwargs 循环会在 `super().__init__()` 期间调用同名 property setter（如 `Window` 的 `title/width/height`、`Dialog` 的 `visible`，以及 picker 的虚拟钩子读取字段），此时必须前置初始化，并注释说明原因。

```python
def __init__(self, bar="", **kwargs):
    super().__init__(**kwargs)

    # bar setter 有相等性守卫（守卫会先读字段），super 后、setter 前初始化
    self._bar = ""
    self.bar = bar
```

#### 赋值顺序与合法例外

**1. 有依赖关系的属性按依赖顺序赋值**（先初始化被依赖字段，再赋依赖它的属性）

```python
import builtins
self._max = builtins.max(1, max_count)
self._value = builtins.max(0, min(value, self._max))
self.size = size
```

**2. setter 有条件判断且 init 阶段条件不满足时，直接赋值私有字段**

```python
# ✅ items 为空时 active_index setter 会拒绝，直接写私有字段
self._active_index = active_index
self.size = size
```

**3. 与 Python 内建同名的参数**（`max`/`min` 等）不作为 property 名，用私有字段存储：

```python
import builtins
self._max = builtins.max(1, max_count)   # ✅
# self.max = max(1, max_count)           # ❌ property 名遮蔽内建函数
```

**4. 与基类实例属性冲突**：`width`/`height` 是基类布局结果实例属性；用户可配置尺寸走 `preferred_width`/`preferred_height` 或 `effective_xxx` 出口（见 §17），不定义同名 property。

**5. 非 property 内部状态直接赋私有字段**：如 `self._pressed = False`、`self._hovered = False`、`self._drag_start_pos = 0`。

**6. 控制流组件例外**：`Switch` / `Match` / `Show` / `For` / `Index` / `Dynamic` / `Suspense` / `ErrorBoundary` 的直接子组件列表随响应式条件增删重建，属于框架级行为；其 `create_effect` / `_is_reactive` 用法不受本规范约束（见 §4 例外说明）。

### 12. Property 定义规范

组件必须为所有 `__init__` 参数提供对应的**声明式属性**或**手写 property**，确保外部可以通过 `obj.prop` 访问。

#### 首选：reactive_attr 声明

setter 只需「相等守卫 + 存储 + 单一失效调用」的属性，一律用 `reactive_attr` 声明：

```python
from ..attributes import reactive_attr

class Button(Component):
    type = reactive_attr(default=ComponentType.DEFAULT, invalidates="repaint", enum=ComponentType)
    padding_x: Optional[int] = reactive_attr(default=None, invalidates="layout")
    only_text = reactive_attr(default=False, invalidates="repaint")
```

| 参数 | 说明 |
|:---|:---|
| `default` | 未赋值时的默认值（惰性存储，读取时返回） |
| `invalidates` | `"layout"` / `"repaint"` / `None`（见下表） |
| `enum` | 可选枚举类型；赋值时经 `instance.convert_enum(value, enum)` 转换 |

**invalidates 判定**：

| 属性影响 | invalidates |
|:---|:---|
| 尺寸 / 文本 / 内边距 / 换行 / 行列数 / 对齐 / 布局参与项 | `"layout"` |
| 颜色 / 边框 / 透明度 / 纯视觉状态 | `"repaint"` |
| 与渲染无关的纯状态（行为开关） | `None` |

**类型注解**（mypy 0 错误基线所需）：

```python
color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")  # Optional 具体值必须注解
radius: float = reactive_attr(default=0, invalidates="repaint")             # int 默认值赋 float 需注解
```

**枚举参数**：构造器赋值保留 `self.convert_enum(value, XxxEnum)`（静态值转枚举、mypy 友好；响应式 getter 由 `convert_enum` 原样透传，descriptor 完成绑定后以解析值再转换）。

#### 手写 property 规范

见 §11 保留场景表。手写 property 必须满足：

1. **setter 做相等守卫**（避免不必要的失效 / 重建）
2. **setter 调用 `request_repaint()` 或 `request_layout()`** 触发更新
3. **枚举类型使用 `convert_enum` 统一转换**
4. **缓存清理在 setter 中完成**，而非单独的钩子方法

```python
@text.setter
def text(self, value: str):
    if self._text == value:
        return
    self._text = value
    self._measured_size = None      # 缓存清理
    self.request_layout()
```

#### 计算默认值：effective_xxx 出口

用户显式值与 `type`/`size` 枚举派生值并存时，getter 实现为 `effective_xxx` 只读 property，render/layout 只读 `effective_xxx`（优先级链见 §17）：

```python
from .._metrics import control_metrics

@property
def effective_font_size(self) -> int:
    if self._font_size is not None:
        return int(self._font_size)
    return control_metrics(self._size)["font_size"]
```

> 尺寸映射由 `ui/_metrics.py` 按当前 `Theme` 实例缓存；组件不再维护私有映射表（见 §6 / §10）。

#### 新增属性决策树

```
setter 需要做什么？
├─ 只有「相等守卫 + 存储 + request_layout/request_repaint」
│    → reactive_attr（枚举带 enum=；Optional/float 显式注解）
└─ 含额外逻辑（缓存清理 / 子组件重建 / 钳制 / 回调 / 计算默认值 / 代理）
     → 手写 property（守卫 + 存储 + 失效；依赖字段 super 后初始化并注释）
```

> 存量 widget 已按本规范全量迁移（M5-2 结束态：无**违规**的「super 前置字段初始化」——仅存 §11 明确允许的例外（Window / Dialog / Fullscreen / CheckboxGroup / RadioGroup / picker 等，因基类初始化期触发同名 setter 或虚拟钩子所需，代码均带注释说明）；`virtual_table` mixins 待专项重构）。

### 13. 浮层组件基类 _OverlayComponentBase

Modal、Dialog、Drawer、Message、Notification、Fullscreen 等浮层组件统一继承 `_OverlayComponentBase`（位于 `ui/feedback/_overlay_base.py`），由基类管理以下共性：

#### 基类提供的功能

1. **浮层栈自动注册/注销**：子类通过类属性 `_overlay_layer_name` 声明语义层级（如 `"modal"`/`"message"`/`"notification"`/`"fullscreen"`），`on_mount`/`on_unmount` 自动注册/注销到所属 Window 的浮层栈（`content_stack`）。`None` 表示不注册（如 Dialog 通过内部 Modal 间接注册、Drawer 作为普通子组件渲染）。

2. **show/hide/close/toggle/is_open 语义**：基于基类 `visible` 属性，提供标准方法 + `_on_show`/`_on_hide` 扩展钩子。

3. **visible 代理**：直接复用 `Component.visible`（`_visible` + `request_layout`）。`request_layout` 内部已有 `_is_mounted` 守卫，初始化阶段调用是安全的 no-op，**无需 `hasattr` 检查**。

#### 模式

```python
class Modal(_OverlayComponentBase):
    _overlay_layer_name = "modal"  # 注册到窗口浮层栈的 modal 层级

    def __init__(self, ..., on_open=None, on_close=None):
        self._on_open = on_open
        self._on_close = on_close
        super().__init__(**kwargs)
        self._visible = False  # Modal 默认不可见

    def _on_show(self):
        if self._on_open:
            self._on_open()

    def _on_hide(self):
        if self._on_close:
            self._on_close()
```

#### 子类可重写

- **`visible` getter/setter**：代理到内部子组件状态（如 Dialog → `self._modal.visible`）
- **`show()` / `hide()`**：自定义显示/隐藏逻辑（如 Dialog 代理到 `self._modal.show()`）
- **`show()` 签名**：Message 重写 `show(content, type, duration, closable)` 为"显示一条消息"

#### 关键点

- **`request_layout`/`request_repaint` 已有 `_is_mounted` 守卫**，初始化阶段调用是安全的 no-op，不再需要 `hasattr(self, '_root_window')` 检查
- **`_on_show`/`_on_hide` 钩子**替代在 `show()`/`hide()` 中直接调用回调，保持基类方法的一致性
- **property 赋值必须在 `super().__init__()` 之后**：`_wrap_property_setter` 包装后的 setter 需要 `_reactive_bindings` 已初始化

#### 浮层宿主模型（C 方案：Window → OverlayManager → BaseLayer / OverlayLayer）

窗口树形固定为：

```text
Window（平台根：平台窗口 / 事件 / 焦点 / 渲染器 / 定时器 / 动画）
└── OverlayManager（内容根，唯一直接子组件，tight = 窗口）
    ├── BaseLayer（内容区，tight = 窗口，多 child）
    ├── OverlayLayer(entry#1)（tight = 窗口，单 child）
    └── OverlayLayer(entry#2) ...
```

| 组件 | 职责 |
|:---|:---|
| `Window` | 平台窗口、事件循环、`FocusManager`、`TimerManager`、`AnimationManager`、renderer、主题监听、帧调度；内容/浮层职责全部委托 manager（`ui/window.py`） |
| `OverlayManager` | 内容根；持有 `ContentStack`；维护 `BaseLayer` + `OverlayLayer` 列表；统一 layout / paint / hit-test；`visual_layers()` 声明视觉组（`ui/overlay/overlay_manager.py`） |
| `BaseLayer` | 内容区视觉层：多个子组件按树序布局/绘制；对命中透明 |
| `OverlayLayer` | 单个浮层条目的视觉层：一个 child，loose 窗口约束 + `(0, 0)`；`visual_token` 返回层自身；对命中透明 |
| `ContentStack` | 留在 `core/` 的纯模型：entry 顺序、barrier、宿主协调（宿主改为 `OverlayManager`） |

关键不变量：

- **单根**：`Window._children == [OverlayManager]`；内容与浮层都在 manager 子树内。
- **单层单 entry**：一个 `ContentEntry` 对应一个 `OverlayLayer`，`ContentStack.entries` 顺序即 z 序（渲染/命中/视觉组声明一致）。
- **约束**：manager / layer 自身 tight 窗口尺寸；layer 的 child 收到 **loose** 窗口约束并定位 `(0, 0)`（坐标系与重构前一致，浮层仍按窗口坐标绘制）。
- **命中三态**（`OverlayManager.find_component_at(x, y, fallback)`）：命中浮层组件 → 返回该组件；barrier 条目未命中 → 返回 `None`（不穿透）；其余未命中 → `BaseLayer`，再到 fallback（通常为 Window）。
- **焦点遮挡按 layer index**：内容组件看所有可见 barrier 条目；浮层组件只看其上方条目的 barrier（浮层子树不被自身 barrier 挡住）。
- **视觉组**：内容区 → `BASE_LAYER`；浮层子树 → 最近的 `OverlayLayer`（`Window._layer_dirty_reports` 沿父链归因，隐藏但仍在栈中的层照常归一）。
- **公开 API 兼容**：`Window.add_child` / `children` / `insert_child` / `remove_child` / `show_overlay` / `hide_overlay` / `dispose_overlay` / `content_stack` / `overlays` 行为不变；`Window.children` 是兼容扁平视图（内容 + 活动浮层），`Window._children` 内部只有 manager。
- **Dialog 是控制器**（§13 下）：`Modal` 是 layer entry，`Dialog` 自身 0×0、不注册、不转发布局/绘制/命中；`on_mount` 把 Modal `push(show=False)` 入栈，`on_unmount` 时 `dispose`。

#### 浮层生命周期契约（OverlayHost / C 方案）

所有浮层（含不继承本基类、直接 push 的自定义浮层，如 `_SelectOverlay` / `_MenuPopupOverlay`）遵循统一契约：

- **入栈即建层挂载**：`ContentStack.insert()` / `push()` 经 `OverlayManager._attach_overlay_entry()` 确保组件已挂载在独立 `OverlayLayer` 中（组件在调用方 context 作用域内 `mount()`，Portal/Provider 语义不变）；已属于内容区/旧父组件的组件会被摘下改由层持有（不卸载）
- **出栈不销毁**：`pop()` / `remove()` 出栈并隐藏组件（`visible=False`），**layer 保留**（实例与层表面可复用）；不调用 `unmount()`
- **销毁走 `dispose`**：`ContentStack.dispose(component)` 出栈并卸载层子树、从 manager 移除。组件所有者（Select/Menu/Tooltip/Popover/Picker/Message 等）在 `on_unmount` 中调用 `dispose`，避免隐藏层残留
- **`added` 语义**：`ContentEntry.added=True` 表示层子树由 manager 拥有（stack-only 浮层）；出栈后仍保留在 `stack.host_added` 中，`dispose` 可继续清理
- **生命周期所有权（owner）**：每个条目记录声明者（`ContentEntry.owner`，登记在 `ContentStack._owners`，覆盖栈内与出栈保留条目）。浮层被移入独立 `OverlayLayer` 后渲染父组件与生命周期父组件分离；`Component.unmount()` 调用 `owner_manager.dispose_owned_by(self)`，级联销毁 owner 名下全部浮层（含出栈后仍保留层的隐藏条目）。`_OverlayComponentBase` 自注册时以挂载期的 `parent`（声明者）为 owner；`Window.show_overlay()` 默认归 Window（全局浮层），显式传 `owner=` 则为页面/局部浮层；重复 show 保留既有 owner。`owner=None` 的条目不参与级联，只能显式 `dispose`
- **`dispose_owned_by` 与重入**：owner 销毁浮层会从 `OverlayManager._children` 摘层，`Component.unmount()` 递归子组件必须遍历 `list(self.all_children)` 快照（原地迭代会跳过/遗漏节点）
- **动态子组件自动挂载**：`Component.add_child()` / `insert_child()` / `replace_child()` 在父组件已挂载时自动挂载新子组件（与 `remove_child` 自动卸载对称），浮层内重建子树（选项面板等）无需手动 `mount()`
- **窗口销毁统一卸载**：浮层是树子组件，`Window.unmount()` 通过组件树统一卸载（含隐藏层；未挂载窗口也会闭合已主动挂载后代的生命周期）；`Window.close()` 清理浮层栈元数据。不存在“扫描栈内非树组件”的兜底路径

#### 单窗口架构：get_root_window O(1) 查找（P2-3 定调方案 A）

**框架当前只支持单窗口**：`Window.__init__` 通过 `set_current_window(self)` 注册进程级全局引用（实现于 `core/current_window.py`，为保持 "core < ui" 依赖方向放在核心层）。`Component.get_root_window()` 优先返回 `_current_window`（O(1)），回退到父链遍历（测试/嵌入式场景）。进程级 `WindowsWindowManager`、隐藏唤醒窗口、模块级 Direct2D 共享工厂均按单窗口设计；多窗口需引入 `WindowContext` 隔离全局状态（当前未实现）。

```python
# core/current_window.py
_current_window = None

def set_current_window(window):
    global _current_window
    _current_window = window

# ui/core.py 的 Component.get_root_window() 优先使用 _current_window
```

测试中通过 `conftest.py` 的 autouse fixture 在每个测试前后清理 `_current_window`，避免测试间泄漏。

#### 响应式状态统一管理

组件的响应式属性绑定统一存储在 `_reactive_bindings: Dict[str, ReactiveBinding]` 中（取代原先的 `_reactive_binding_map` + `_reactive_subscriptions` + `_reactive_getter_map` 三个数据结构）。`ReactiveBinding` 是 dataclass，包含 `cleanup` 和 `getter` 两个字段。`create_effect` 创建的副作用清理函数存储在 `_effect_cleanups` 列表中。

`unmount()` 时属性绑定的订阅被清理，getter 保留到 `_detached_bindings: Dict[str, Callable]`；再次 `mount()` 时按保留的 getter 逐个重建订阅（绑定可重建语义，见 §3）。运行时将属性切换为静态值时，对应 `_detached_bindings` 条目同步移除。

#### 组件首选尺寸：preferred_width / preferred_height

基类 `Component` 预留 `preferred_width`/`preferred_height` property（默认 `None` 表示自适应）。所有需要指定固定宽高的组件（SizedBox、Container、Positioned 等）统一使用此属性，不再各自定义 `fixed_width`/`fixed_height`。

### 14. 数据节点类的 children 默认值规范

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

### 15. `convert_enum` 字符串转换规则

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

### 16. 颜色转换工具方法

颜色转换统一使用 `Color.from_hex()` / `Color.to_rgb()`，禁止在组件中重复定义 `_hex_to_rgb`。主题 token（`theme_manager.current_theme.X`）**已是 `Color` 实例**，可直接使用，无需任何转换：

```python
# ✅ 正确：使用 Color 工具方法解析用户传入的颜色字符串
rgb = Color.from_hex('#1677FF').to_rgb()

# ✅ 正确：主题 token 直接就是 Color 实例，无需转换
color = theme_manager.current_theme.primary  # 直接传给渲染层 / Color.mix / with_alpha

# ❌ 错误：对主题 token 做 from_hex/to_rgb 往返（主题 token 已是 Color）
hex_str = f"#{theme_manager.current_theme.primary.r:02x}..."

# ❌ 错误：在组件中重复定义 _hex_to_rgb
@staticmethod
def _hex_to_rgb(hex_color: str) -> tuple:
    hex_color = hex_color.lstrip('#')
    return (int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16))
```

### 17. effective_xxx 属性优先级规范

当组件同时支持**枚举语义值**（`type`/`size`）和**具体值**（`color`/`height`/`font_size` 等）来控制同一视觉属性时，必须遵循**具体值优先**原则，并通过 `effective_xxx` 只读 property 统一暴露最终生效值。

#### 核心原则

| 原则 | 说明 |
|:-----|:-----|
| **具体值优先** | 用户显式传入的具体值（`_xxx is not None`）优先于从 `type`/`size` 枚举派生的值 |
| **effective_xxx 统一出口** | 布局和渲染代码只读取 `effective_xxx`，不直接访问 `_xxx` 或枚举映射表 |
| **语义分离** | `type`/`size` 是「意图」，具体值是「精确覆盖」，`effective_xxx` 是「最终结果」 |
| **命名避免冲突** | `effective_xxx` 避免与基类属性（`width`/`height`）冲突，明确表达"这是最终生效的值" |

#### 优先级链

```
用户显式传入的具体值（_xxx is not None）
        ↓ 有则使用
从 type/size 枚举派生的值（共享 metrics / 语义色 helper）
        ↓ 有则使用
主题 token 默认值
```

#### 规范定义

**1. 构造器参数：具体值默认为 `None`**

```python
def __init__(
    self,
    type: Union[ComponentType, str] = ComponentType.DEFAULT,
    size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
    color: str = None,
    height: int = None,
    font_size: int = None,
    **kwargs
):
```

**2. 私有存储：枚举值和具体值分开存储**

```python
self._type = ...
self._size = ...
self._color = color          # None 表示"未指定，使用枚举派生"
self._height = height        # None 表示"未指定，使用枚举派生"
self._font_size = font_size  # None 表示"未指定，使用枚举派生"
```

**3. effective_xxx 只读 property：封装优先级解析逻辑**

```python
from .._metrics import control_metrics
from .._semantic_colors import resolve_color

@property
def effective_height(self) -> int:
    if self._height is not None:
        return self._height
    return control_metrics(self._size)['height']

@property
def effective_font_size(self) -> int:
    if self._font_size is not None:
        return self._font_size
    return control_metrics(self._size)['font_size']

@property
def effective_color(self) -> Color:
    return resolve_color(self._color, self._type, default_token="text_secondary")
```

**4. 渲染和布局代码只使用 effective_xxx**

```python
# ✅ 正确：render/layout 中使用 effective_xxx
def render(self, context):
    color_hex = self.effective_color
    h = self.effective_height
    fs = self.effective_font_size
    ...

# ❌ 错误：render/layout 中直接访问枚举映射或私有字段
def render(self, context):
    color_map = {ComponentType.PRIMARY: theme_manager.current_theme.primary, ...}
    color_hex = color_map.get(self.type, ...)  # 忽略了 self._color
    h = control_metrics(self.size)['height']  # 忽略了 self._height
```

#### 具体值 setter 规范

具体值的 setter 应在值变化时触发 `request_repaint()` 或 `request_layout()`：

```python
@property
def color(self) -> Optional[str]:
    return self._color

@color.setter
def color(self, value: Optional[str]):
    if self._color != value:
        self._color = value
        self.request_repaint()

@property
def height(self) -> Optional[int]:
    return self._height

@height.setter
def height(self, value: Optional[int]):
    if self._height != value:
        self._height = value
        self.request_layout()
```

> **注意**：具体值的 getter 返回 `Optional`（可能为 `None`），而 `effective_xxx` 返回确定类型（`int`/`str`），两者职责不同。

#### 与基类属性冲突的处理

基类 `Component` 已有 `width`/`height` 属性（布局后的实际尺寸），组件不应再用同名 property 表示「用户可配置的语义尺寸」：

```python
# ✅ 正确：使用 effective_height 避免与基类 self.height 冲突
@property
def effective_height(self) -> int:
    if self._height is not None:
        return self._height
    return control_metrics(self._size)['height']

# ❌ 错误：与基类 Component.height 冲突，setter 会覆盖布局后的实际高度
@property
def height(self) -> int:
    if self._height is not None:
        return self._height
    return control_metrics(self._size)['height']
```

#### 完整示例

以 Tag 组件为例，改造前后对比：

**改造前**（只读 property 直接返回枚举派生值，无法覆盖）：

```python
from .._metrics import tag_metrics

@property
def tag_height(self) -> int:
    return tag_metrics(self._size)['height']

@property
def font_size(self) -> int:
    return tag_metrics(self._size)['font_size']
```

**改造后**（具体值优先 + effective_xxx）：

```python
def __init__(self, text="", type=ComponentType.DEFAULT, size=ComponentSize.DEFAULT,
             color: str = None, height: int = None, font_size: int = None, ...):
    self._color = color
    self._height = height
    self._font_size = font_size
    ...
    self.text = text
    self.type = type
    self.size = size

@property
def effective_height(self) -> int:
    if self._height is not None:
        return self._height
    return tag_metrics(self._size)['height']

@property
def effective_font_size(self) -> int:
    if self._font_size is not None:
        return self._font_size
    return tag_metrics(self._size)['font_size']

@property
def effective_color(self) -> str:
    if self._color is not None:
        return self._color
    colors = self._get_colors()
    return colors['text']

def render(self, context):
    h = self.effective_height
    fs = self.effective_font_size
    color_hex = self.effective_color
    ...
```

#### 适用范围

| 属性类别 | 枚举参数 | 具体值参数 | effective_xxx | 适用组件 |
|:---------|:---------|:-----------|:--------------|:---------|
| 颜色 | `type` | `color` | `effective_color` | Tag, Badge, Progress, Alert, Button |
| 高度 | `size` | `height` | `effective_height` | Button, Tag, Input, Avatar |
| 字体大小 | `size` | `font_size` | `effective_font_size` | Button, Tag, Input, Avatar, Badge |
| 内边距 | `size` | `padding_x` | `effective_padding_x` | Button, Tag, Input |
| 头像尺寸 | `size` | `avatar_size` | `effective_avatar_size` | Avatar |
| 进度条高度 | `size` | `bar_height` | `effective_bar_height` | Progress |

---

### 18. 坐标计算与渲染分离原则

**核心原则：坐标计算在 layout 阶段完成；组件在局部 (0,0) 坐标系渲染，定位平移由框架 `paint()` 统一处理。**

组件的坐标系统分为两层：
- `offset_x, offset_y`：相对于父组件的**局部坐标**，由 `set_bounds_internal()` 在 layout 阶段设置
- `x, y`：相对于窗口的**绝对坐标惰性缓存**，由 `update_absolute_position()` 按需递归计算（仅在 hit-test、弹层定位、事件坐标换算等场景消费）

#### 坐标命名规范

| 属性 | 含义 | 设置时机 |
|------|------|----------|
| `offset_x, offset_y` | 相对父组件的偏移量 | `set_bounds_internal()` 在 layout 中设置 |
| `x, y` | 窗口绝对坐标（惰性缓存） | `update_absolute_position()` 按需递归计算 |
| `_position_dirty` | 绝对坐标缓存脏标记 | 父组件位置变化时置 True |

#### 渲染生命周期

```
layout(constraints)                        ← 计算尺寸和局部坐标
  → child.set_bounds_internal(offset_x, offset_y, w, h)  ← 设置子组件相对位置
paint(context)                             ← 框架级绘制入口（由 Window / 父组件调用）
  → save → translate(offset_x, offset_y) → render → restore
  → 递归调用 child.paint()
update_absolute_position()                 ← 按需递归计算绝对坐标（hit-test / 弹层 / 事件消费）
```

#### paint() 框架入口

基类 `Component.paint()` 是框架统一的绘制入口：负责可见性检查、视口剔除、定位平移与状态保存。组件**不覆写 paint()**，而是覆写 `render()` 实现局部坐标下的绘制内容：

```python
def paint(self, context: IGraphicsContext):
    """框架级绘制入口：负责组件定位，render 只绘制局部坐标。"""
    if not self.visible:
        return
    if self._is_outside_viewport():   # 视口剔除（见下节）
        return
    context.save()
    context.translate(self.offset_x, self.offset_y)
    self.render(context)
    context.restore()
```

#### 视口剔除与 paint_bounds 契约

Window 每帧绘制前把可见区（逻辑像素）写入 `_paint_clip_size`，`paint()` 据此跳过**完全在窗口外**的**叶子组件**（渲染目标本就裁剪不可见内容，跳过的是纯开销；64px 保守余量兼容小幅溢出）。规则：

| 规则 | 说明 |
|:---|:---|
| **只有叶子被剔除** | 容器始终递归（`_children` / `virtual_children` 非空不剔除），子组件可能在父容器边界之外绘制（Badge 角标、Stack 定位等），由子节点各自判断 |
| **`paint_bounds()` 声明溢出** | 默认返回布局矩形 `(0, 0, width, height)`；在布局矩形外绘制的组件必须重写并返回保守边界（`Shadow` = 布局矩形 ∪ 阴影矩形；`Transform` = 平移精确 / 旋转缩放取外接圆；`Badge` = 布局矩形 ∪ 角标矩形） |
| **绘制期变换禁用子树剔除** | 对子树施加绘制期变换的组件（`Transform`）置 `_allows_subtree_culling = False`：子组件布局坐标不再代表实际绘制位置 |
| **不影响命中测试** | 剔除只跳过绘制；`find_component_at` / `contains_point` 语义不变 |

```python
# ✅ 正确：组件在布局矩形外绘制（如角标、阴影、光晕）时重写 paint_bounds
def paint_bounds(self) -> Tuple[float, float, float, float]:
    """布局矩形 ∪ 溢出区域（局部坐标 x, y, w, h）。"""
    return (0.0, -4.0, self.width + 8.0, self.height + 4.0)

# ❌ 错误：在布局矩形外绘制但不重写 paint_bounds → 贴近窗口边缘时被误剔除
def render(self, context):
    context.draw_ellipse(Rect(self.width, -6, 12, 12), fill_color=red)
```

#### 叶子组件 render 规范

叶子组件（无子组件）在 `render()` 中**全部以局部坐标 (0,0) 为原点**绘制，不得使用 x/y 或自行 translate：

```python
def render(self, context: IGraphicsContext):
    rect = Rect(0, 0, self.width, self.height)
    context.draw_rectangle(rect, fill_color=bg_color)
    text_x = (self.width - text_width) // 2
    text_y = (self.height - text_height) // 2
    context.draw_text(self.label, Rect(text_x, text_y, ...), font, color)
```

#### 容器组件 render 规范

容器组件在 `render()` 中**直接调用 `child.paint(context)`**，不做任何坐标操作：

```python
def render(self, context: IGraphicsContext):
    # 渲染自身装饰（背景、边框等）使用局部坐标
    bg_rect = Rect(0, 0, self.width, self.height)
    context.draw_rectangle(bg_rect, fill_color=bg_color)

    # 子组件定位由各层 paint() 的 translate(offset) 完成
    for child in self._children:
        if child.visible:
            child.paint(context)
```

#### 效果组件 render 规范

Opacity / Transform / ClipRect 等包装器覆写 render() 叠加效果，再调用 `child.paint()`：
- 自身**不再** save/translate(offset)/restore（外层 paint() 的 restore 会兜底清除 opacity/transform 状态）
- ClipRect 仍使用 `save_clip() / clip_rect(0, 0, w, h) / restore_clip()`

```python
class Opacity(Component):
    def render(self, ctx: IGraphicsContext):
        if not self._child or self.opacity <= 0:
            return
        if self.opacity < 1.0:
            ctx.set_opacity(self.opacity)
        self._child.paint(ctx)

class Transform(Component):
    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return
        w, h = self.width, self.height  # 变换枢轴为局部中心
        if self.dx or self.dy:
            ctx.translate(self.dx, self.dy)
        if self.rotation:
            ctx.rotate(self.rotation, w / 2, h / 2)
        self._child.paint(ctx)
```

#### 效果组件命中测试规范

效果组件覆写 render() 叠加渲染变换，**必须同步覆写 find_component_at()**，
保证视觉位置与可点击区域一致（渲染变换与命中测试同源）：

```python
class Transform(Component):
    def find_component_at(self, x, y):
        # 命中点逆变换到子组件局部坐标再递归（render 变换序列 p' = S(R(T(p))) 的镜像）
        # 1. 逆缩放（围绕局部中心缩放 1/sx, 1/sy；sx/sy 为 0 时仅命中自身）
        # 2. 逆旋转（围绕局部中心取反角度，y 向下顺时针约定与渲染层一致）
        # 3. 逆平移（减去 dx/dy）
        # 命中边界 = Transform 自身尺寸（contains_point），子组件溢出部分不可命中
        if not self.visible or not self.contains_point(x, y):
            return None
        ...
        return child.find_component_at(px - child.offset_x, py - child.offset_y) or self

class Opacity(Component):
    def find_component_at(self, x, y):
        if not self.visible or self.opacity <= 0:
            return None  # 透明不可见也不可命中（与 render 跳过子树一致）
        return super().find_component_at(x, y)

class ClipRect(Component):
    def find_component_at(self, x, y):
        if not self.visible or not self.contains_point(x, y):
            return None  # 命中限制在裁剪矩形内，裁剪区外不可命中
        ...
```

要点：
- 只覆写 `find_component_at`（局部坐标接口）；`hit_test`（窗口坐标矩形判定）保持基类
- 命中边界 = 效果组件自身尺寸（与 Flutter 的 Transform 一致），不做子组件溢出扩展
- 旋转/缩放约定与渲染层 `d2d_renderer` 一致：正角为 y 向下顺时针、围绕局部中心

#### 滚动容器的偏移处理

可滚动容器（如 ListView）在 layout 时把滚动偏移**直接烤进子组件的 offset**
（`set_bounds_internal(current_y - self.scroll_offset, ...)`），渲染（paint 的
translate(offset)）与命中测试（find_component_at 的 `x - child.offset_x`）天然一致。
**不要**新增独立的 `get_child_offset()` 钩子，也**不要**在 find_component_at 中重复
减去滚动偏移。

#### 事件坐标与命中测试契约

事件系统的坐标约定：

- `MouseEvent.x / y`：**窗口客户区坐标**。仅用于 window 的 find_component_at 首调
  与弹层绝对定位（如 tooltip.show(abs_x, abs_y)）
- `event.local_x / event.local_y`：**相对 current_target 的局部坐标**，handler 内直接使用。
  底层经 `current_target.get_absolute_position()` 按需刷新绝对坐标，不依赖惰性缓存 x/y。
  三阶段分发（capture / target / bubble）都会设置 current_target，因此 handler 中
  `event.local_x` 恒等于相对当前处理组件的坐标
- 组件内**禁止**手写 `event.mouse.x - self.x`（会读到惰性缓存脏值），也**禁止**在
  handler 中调用 `get_absolute_position()` 换算局部坐标（`Component.to_local_position()`
  已废弃删除）；一律读 `event.local_x / event.local_y`
- 测试直接调用 handler 时必须手动设置 `evt.current_target = comp`，模拟分发系统行为

命中测试接口的坐标系契约：

| 接口 | 参数坐标系 | 说明 |
|------|-----------|------|
| `find_component_at(x, y)` | 相对当前组件的局部坐标 | 命中的主干；递归时 `child_x = x - child.offset_x` |
| `contains_point(x, y)` | 相对当前组件的局部坐标 | 矩形区域判定 |
| `hit_test(wx, wy)` | 窗口坐标 | 自身窗口矩形判定（opaque 拦截、光标重置等） |

效果组件（Transform / Opacity / ClipRect）已覆写 `find_component_at` 使渲染变换
参与命中，新增效果包装器时须遵循上方「效果组件命中测试规范」。

#### 错误模式

```python
# ❌ 错误1：在 render 中自行 save/translate(offset)/restore —— paint() 已处理定位，会造成双重平移
def render(self, context):
    context.save()
    context.translate(self.offset_x, self.offset_y)
    # ... 绘制
    context.restore()

# ❌ 错误2：用 x/y（绝对坐标）渲染 —— render 只接受局部坐标
def render(self, context):
    rect = Rect(self.x, self.y, self.width, self.height)
    context.draw_rectangle(rect, fill_color=bg_color)

# ❌ 错误3：在 render 中直接调用 child.render(context) —— 会跳过子组件的 paint() 定位平移
def render(self, context):
    for child in self._children:
        if child.visible:
            child.render(context)
```

#### 关键要点

1. **render 不计算坐标、不平移**：定位统一由 `paint()` 的 `translate(offset_x, offset_y)` 完成
2. **叶子组件用局部坐标 (0,0)**：所有绘制操作（Rect、draw_text、draw_line 等）以 (0,0) 为原点
3. **容器组件调 `child.paint()`**：不要直接调 `child.render()`，否则子组件丢失定位平移
4. **滚动偏移烤进 offset**：可滚动容器在 `set_bounds_internal` 中直接减 `scroll_offset`，无独立 `get_child_offset()` 钩子
5. **clip_rect 用局部坐标**：如 `context.clip_rect(0, 0, self.width, self.height)`
6. **`offset_x/offset_y` 只在 layout 中设置**：render 中不应修改 `offset_x/offset_y`
7. **x/y 是惰性绝对坐标缓存**：仅在 hit-test、弹层定位时经 `get_absolute_position()` / `update_absolute_position()` 消费
8. **事件坐标统一走 `event.local_x/local_y`**：handler 读事件对象局部坐标，禁止手写 `event.mouse.x - self.x` 换算
9. **效果组件命中与渲染同步**：Transform 逆变换递归、Opacity(opacity<=0) 不命中、ClipRect 限裁剪区

#### 适用范围

此规范适用于所有组件，包括但不限于：
- 叶子组件：Button, Text, Icon, Image, Avatar, Tag, Progress, Divider, Switch, Slider, Rate, Radio, Checkbox, Select, Transfer, Input
- 布局组件：Column, Row, ListView, Wrap, Stack, GridView, Align, Padding, Center, SizedBox, Flexible, Scrollbar
- 显示组件：Card, Badge, Collapse, Carousel, Tree, Table, Timeline
- 反馈组件：Tooltip, Popover, Alert, Loading, Notification, Drawer, Console
- 控制流组件：Switch, Match, Show, For
- 导航组件：Tabs, Menu, Breadcrumb, Pagination, Steps
- 动画组件：AnimatedProps
- 效果组件（包装器）：Opacity, Transform, ClipRect, ClipPath, Shadow, Border, Background, Visible, Disabled
- 其他组件：Shortcuts, Actions, MediaQuery, RouterView

---

### 19. 子组件布局完整性原则

**核心原则：在 `layout()` 中布局子组件时，必须使用 `child.set_bounds_internal(x, y, w, h)` 设置子组件的完整位置和尺寸，严禁只设置 `child.offset_x` / `child.offset_y`。**

#### 问题背景

`set_bounds_internal()` 会同时设置 `offset_x`、`offset_y`、`width`、`height` 四个属性，并递归更新子组件的绝对坐标。如果只手动设置 `offset_x` / `offset_y` 而不设 `width` / `height`，依赖父组件指定尺寸的组件（如 `Container`）将以 0×0 渲染，导致内容不可见。

#### 标准布局流程

```
父组件 layout(constraints):
  1. 为子组件创建子约束 child_constraints
  2. child_w, child_h = child.layout(child_constraints)    ← 子组件计算尺寸
  3. child.set_bounds_internal(x, y, child_w, child_h)    ← 设置位置 + 尺寸 + 绝对坐标
  4. 更新自身 width / height
  5. return (width, height)
```

#### ✅ 正确示例

```python
def layout(self, constraints: BoxConstraints):
    if self._child:
        size = self._child.layout(constraints)
        self._child.set_bounds_internal(0, 0, size[0], size[1])
        self.width = size[0]
        self.height = size[1]
        return size
    ...

# 或者带偏移的定位
def layout(self, constraints: BoxConstraints):
    if self._child:
        child_w, child_h = self._child.layout(constraints)
        child_x = (self.width - child_w) // 2      # 居中对齐
        child_y = (self.height - child_h) // 2
        self._child.set_bounds_internal(child_x, child_y, child_w, child_h)
        return (self.width, self.height)
```

#### ❌ 错误模式

```python
# ❌ 错误：只设 offset，不设 width/height
# Container 等组件的 width/height 为 0，导致渲染不可见
def layout(self, constraints: BoxConstraints):
    if self._child:
        size = self._child.layout(constraints)
        self._child.offset_x = 0      # ❌ 子组件 width 仍为 0
        self._child.offset_y = 0      # ❌ 子组件 height 仍为 0
        self.width = size[0]
        self.height = size[1]
        return size
```

**为什么只设 `offset_x`/`offset_y` 不够？**

- `layout()` 返回的是一个尺寸元组 `(w, h)`，但这只是返回值，不会自动赋值给子组件的 `width`/`height`
- 框架中有些组件的 `layout()` 不设置 `self.width`/`self.height`（如 `Container`），它们依赖父组件通过 `set_bounds_internal()` 来指定最终尺寸
- `Button` 等组件之所以能"正常显示"，是因为它们的 `layout()` 内部自己设了 `self.width`/`self.height`，但这不意味着所有组件都如此

#### 已修复的违规组件（参考范例）

| 文件 | 组件 |
|:---|:---|
| `ui/feedback/loading.py` | `Spinner` |
| `ui/feedback/simple_loading.py` | `SimpleLoading`, `DotLoading` |
| `ui/effects/opacity.py`, `ui/effects/transform.py`, `ui/effects/clip_rect.py` | `Opacity`, `Transform`, `ClipRect` |
| `ui/display/animated_props.py` | `AnimatedProps` |

#### 检查方法

在代码库中搜索以下模式即可找到违规代码：

```bash
# 搜索只设 offset 不设 bounds 的模式
rg "_child\.offset_x = 0" --glob "*.py"
rg "_child\.offset_y = 0" --glob "*.py"
```

**新增组件时必须遵守：布局子组件 → `set_bounds_internal()`。**

### 20. 模块依赖与导入源原则

框架按"核心层 < 主题层 < 平台层 < UI 层"的依赖方向组织代码。**严禁反向依赖**，且**统一资源必须从核心层导入**。

#### 依赖方向图

```
core/graphics.py (Rect, Color, Font, DEFAULT_FALLBACK_FAMILIES)  ← 最底层，无依赖
    ↑
core/animation.py, core/reactive.py, ...                         ← 核心层其他模块
    ↑
theme/ (theme.py, palette.py, manager.py)                         ← 主题层，从 core 导入值类型
    ↑
platform/rendering.py (IGraphicsContext, IRenderer, Path)         ← 平台抽象层
    ↑
platform/windows/ (d2d_renderer.py, system.py, window.py, ...)    ← 平台实现层
    ↑
ui/ (所有组件)                                                    ← UI 层，从 core 导入值类型，从 platform 导入接口
```

> `libs/` 为独立基础工具层（如 `lru_cache.py`），仅依赖 `core`（`core.logger`），供 `platform` / `ui` 使用，不参与上述主题/平台依赖链。

#### 纯值类型 vs 平台抽象

| 类型分类 | 定义位置 | 导入源 | 说明 |
|:---|:---|:---|:---|
| **纯值类型**（`Rect`、`Color`、`Font`、`DEFAULT_FALLBACK_FAMILIES`） | `core/graphics.py` | `from ..core import Rect, Color, Font` | 只描述"是什么"，不涉及"怎么画"，平台无关 |
| **平台抽象接口**（`IGraphicsContext`、`IRenderer`、`Path`） | `platform/rendering.py` | `from ..platform.rendering import IGraphicsContext` | 定义"怎么画"，依赖具体后端实现 |

#### 导入源规范

**核心规则：值类型必须从 `core` 导入，平台接口从 `platform.rendering` 导入。**

```python
# ✅ 正确：值类型从 core 导入，平台接口从 platform.rendering 导入
from ..core import Rect, Color, Font
from ..platform.rendering import IGraphicsContext

# ❌ 错误：值类型从 platform.rendering 导入（运行时会失败）
from ..platform.rendering import IGraphicsContext, Rect, Color, Font
```

**为什么值类型必须从 `core` 导入？**

1. **依赖方向正确**：`core` 是最底层，不应反向依赖 `platform`。历史上 `core/animation.py` 的 `ColorTween` 曾因 `Color` 定义在 `platform/rendering.py` 而形成反向依赖。
2. **可测试性**：`Color`、`Font` 的解析逻辑可脱离任何渲染后端独立测试。
3. **主题层解耦**：`theme/` 可直接使用 `Color` 类型，无需绕道 `platform`。
4. **框架惯例**：符合 Flutter（`painting/`）、Element 等框架将值类型置于核心层的惯例。

**强制机制**：`platform/rendering.py` 通过 `TYPE_CHECKING` 守卫引用值类型（仅用于类型注解），运行时该模块**不持有** `Rect`/`Color`/`Font`/`DEFAULT_FALLBACK_FAMILIES` 这些名字。因此 `from ..platform.rendering import Rect` 在运行时会抛出 `ImportError`，从机制上杜绝了错误导入源。

#### 各层导入规范速查

| 所在层 | 导入值类型 | 导入平台接口 | 示例 |
|:---|:---|:---|:---|
| `core/` 内部 | `from .graphics import Rect, Color, Font` | 不允许导入 platform | `core/animation.py` 的 `ColorTween` |
| `theme/` | `from ..core import Color` | 不允许导入 platform | `theme/tokens.py` 的 `get_lighter_color` |
| `platform/` 内部 | `from ..core import Rect, Color, Font` | `from .rendering import IGraphicsContext` | `platform/windows/d2d_renderer.py`, `platform/windows/window_manager.py` |
| `ui/` 二级目录（`ui/core.py`） | `from ..core import Rect, Color, Font` | `from ..platform.rendering import IGraphicsContext` | `ui/core.py`, `ui/window.py` |
| `ui/` 三级目录（`ui/display/button.py`） | `from ...core import Rect, Color, Font` | `from ...platform.rendering import IGraphicsContext` | `ui/display/button.py` |
| `ui/` 四级目录（`ui/display/virtual_table/`） | `from ....core import Rect, Color, Font` | `from ....platform.rendering import IGraphicsContext` | `ui/display/virtual_table/__init__.py` |
| `tests/` | `from tiny_gui.core import Rect, Color, Font` | `from tiny_gui.platform.rendering import IGraphicsContext` | `tests/platform/test_rendering.py` |
| `examples/` | `from tiny_gui.core import Rect, Color, Font` | `from tiny_gui.platform.rendering import IGraphicsContext` | `examples/core/demo_animation_explicit.py` |

#### 禁止清单

| 禁止行为 | 说明 |
|:---|:---|
| `core/` 模块 `from ..platform.rendering import ...` | 核心层禁止反向依赖平台层 |
| `theme/` 模块 `from ..platform.rendering import Color/Font/Rect` | 主题层应从 `core` 导入值类型 |
| 新代码 `from ..platform.rendering import Rect, Color, Font` | 值类型应从 `core` 导入 |
| 在 `core/graphics.py` 中 `from ..platform import ...` | 会形成循环导入 |

#### 新增图形值类型时的流程

如果未来需要新增平台无关的图形值类型（如 `Offset`、`Size`、`EdgeInsets`）：

1. **定义在 `core/graphics.py`**，保持纯值类型语义。
2. **在 `core/__init__.py` 的 `__all__` 中导出**。
3. **在 `platform/rendering.py` 的 `TYPE_CHECKING` 块中添加导入**（仅供该模块类型注解使用）。
4. **更新本章节的导入规范速查表**。

---

### 21. store 与 resource 使用规范

#### createStore（`core/store.py`）

```python
todos, set_todos = create_store([{"id": 1, "text": "学习", "done": False}])

todos[0]["done"] = True                     # ✅ 就地更新（路径级通知）
set_todos(0, "done", False)                 # ✅ 路径 setter
set_todos(produce(lambda d: d.append(item)))  # ✅ draft 批量突变
set_todos(reconcile(new_list))              # ✅ 引用保留式整体替换
raw = unwrap(todos)                         # ⚠️ 仅序列化/调试（写它不通知）
```

规则：

1. **store 不是 getter**（`is_reactive(store)` 为 False）。`Text(text=store.x)` 是构造时快照；响应式展示一律用 memo 绑定模式（D5）：
   `Text(text=create_memo(lambda: store.x.y))`。
2. **禁止用不可变更新 + `set_store` 混写**同一份数据；store 的错误用法是"替换整表"而丢失细粒度（除 reconcile 场景外优先就地更新）。
3. **`For` 集成**：`For(each=store_list, key=..., builder=...)` 直接支持 store 列表；行内字段突变不重建行，细粒度更新由 builder 内 memo 承担：
   `builder=lambda item: Text(text=create_memo(lambda: item["text"]))`。
4. **整体替换产生新代理身份**：`todos[0] = {...}` 会重建该行；字段突变保持身份。
5. **`unwrap` 不产生订阅/通知**，禁止把 `unwrap` 结果传回组件属性充当响应式数据。
6. **主线程独占**：store 读写含主线程断言；后台线程写值须经 `run_in_background` 回主线程。

#### createResource（`core/resource.py`）

```python
data, controls = create_resource(fetch_fn, source=selected, initial=[])
data()            # 当前值（信号 getter 读取；pending 期间注册 Suspense 边界）
data.loading()    # 信号 getter
controls.refetch() / controls.mutate(v)
```

规则：

1. **fetcher 在后台线程执行**，结果经事件循环回主线程写入；不要在 fetcher 内触碰 UI/响应式写路径。
2. **创建时机**：需要事件循环可用（Window 已创建）。在 `render()` 的 root 工厂内创建，或测试中注入 `scheduler=` / `event_loop=`。
3. **并发语义**：后发请求胜出，过期结果丢弃；`mutate` 作废在途结果。
4. **异常不吞**：fetcher 异常写入 `error` 信号并沿 owner 链路由到 `ErrorBoundary`。
5. **dispose 防泄漏**：resource 随创建时 owner 自动 dispose（`on_cleanup`）；dispose 后后台完成结果不再写值。

#### 异步 UI 边界

- `Suspense`：子树内 pending resource → fallback；child/fallback 均为 builder thunk。
- `ErrorBoundary`：捕获子树 effect 异常（owner 链 error_handler）与 builder 构造异常；`reset()` 恢复；**不捕获用户事件回调异常**。

---

### 22. `on` 双语义与事件注册

框架存在两个同名 `on`，用途完全不同（D3）：

| 名称 | 位置 | 签名 | 用途 |
|:---|:---|:---|:---|
| 模块函数 `on` | `core/reactive.py` | `on(deps, fn, *, defer=False)` | 响应式依赖包装：收窄 effect 依赖 + 新旧值回调（配合 `create_effect`/`create_memo`） |
| 组件方法 `Component.on` | `ui/core.py` | `on(event_type, callback, *, capture=False)` | DOM 事件注册（三阶段事件流，与 `addEventListener` 一致） |

规则：

1. **事件注册**优先使用构造参数（`on_click=`、`on_change=` 等）或 `component.on(EventType.X, cb)`；捕获阶段拦截用 `capture=True`。
2. **响应式监听**使用模块函数 `on()`：`self.create_effect(on(count, self._on_count_changed, defer=True))`。
3. 两者互不影响（一个是模块函数、一个是实例方法），文档/注释中必须写清指代哪一个。
4. 事件回调中的异常**不**被 `ErrorBoundary` 捕获（与 Solid 一致），需业务自行处理。

---

### 23. Context 注入与 create_selector 规范

#### Context（`core/context.py` + `ui/control_flow/provider.py`）

```python
ThemeContext = create_context("light", name="Theme")

Provider(context=ThemeContext, value=theme_store, child=lambda: Page())  # 提供
theme = use_context(ThemeContext)                                       # 读取（setup 阶段）
```

规则：

1. **调用契约**：`use_context` 只在 setup 阶段调用——类组件 `on_mount` 内 / 控制流 builder 内。返回值一次性捕获；render / 事件回调等作用域外调用返回 `default`（显式契约，不做 owner 链回退猜测）。
2. **响应式 value**：`value` 传 Signal getter 会被属性绑定解析为当时纯值，已捕获的消费方不自动更新；需要细粒度响应时把 store 代理 / 含 getter 的容器放进值里（`value=store` / `value={"sig": getter}`），消费侧在 memo 中读取。
3. **作用域机制**：基于「挂载遍历 + builder 执行期的作用域链」（`Component._context_node` / `_run_builder` / `_mount_child`），不依赖 owner 链（owner 树不镜像组件树）。新增控制流 / 动态挂载组件时，builder 调用与子组件挂载必须走 `_run_builder` / `_mount_child`，保证晚到重建仍读到正确 context。
4. **嵌套**：沿链查找最近 Provider，内层覆盖外层；`Provider` 是控制流组件（单 child builder、布局透传）。

#### create_selector（`core/selector.py`）

```python
is_selected = create_selector(selected_id, key_of=lambda item: item["id"])
Text(text=create_memo(lambda: "✓" if is_selected(item) else ""))
```

规则：

1. 列表选中态（Menu 高亮、Tabs 激活、表格行选中）优先用 `create_selector`，禁止把选中项做成「全表 memo / 全表重跑」。
2. `source` 直接产出 key；`key_of(item)` 是 **key 提取器**（返回可哈希 key，对齐 dict 语义），不是比较器。key 不可哈希抛 `TypeError`。
3. `None` = 未选中任何 key。返回的谓词在 tracking scope 内只订阅该 key 的布尔节点（O(1) 更新）；无 owner 场景用 `selector.dispose()` 清理。

---

## 开发规范检查清单

> 以下每项的详细规则和 ✅/❌ 示例见对应章节，此处仅列关键词供快速核对。

| 类别 | 检查项 | 详见 |
|:-----|:-------|:-----|
| 平台无关性 | 无平台特定导入；通过抽象接口访问平台功能；用 `request_repaint()` | §7 |
| 职责分离 | 组件计算对齐和位置，渲染器只负责绘制 | §1 |
| 逻辑像素 | 所有坐标/尺寸使用浮点数，不在组件中做 DPI 转换 | §2 |
| 设计令牌 | 颜色/字体/间距通过 `theme_manager.current_theme` 获取，无硬编码值 | §6 |
| 组件自治 | 组件自管理定时器和事件，Window 不依赖组件具体实现 | §3 |
| 核心能力优先 | 动画用 AnimationController/AnimatedProps（连续值），定时用 timer_manager（定时点）；禁止 `time.time()` 手工插值 / 16ms interval 充当帧循环 / `threading.Timer` | §8.5、§8.7 |
| 动画逐帧失效 | 直接 `Animatable` 的 `on_animation_frame`（或动画 listener）必须调用 `request_repaint()` 标脏所在视觉组；帧循环只驱动 WM_PAINT，分层渲染下不驱动脏标记 | §8.8 |
| 鼠标坐标 | 用 `get_absolute_position()` 计算本地坐标；**禁止修改 `event.mouse`** | §9 |
| Enum 枚举 | 参数用 `Union[Enum, str]`，内部用 `convert_enum()` 转换，比较用枚举 | §15 + Enum 规范章 |
| 参数三层分类 | `super().__init__(**kwargs)` 不传业务参数；`enabled` 用基类属性；样式默认 `None` | §10 |
| 属性赋值 | 声明式属性直接赋值；手写 property 的依赖字段 super 后初始化（禁 super 前置）；有依赖/条件判断/内建同名的参数直接赋值私有字段 | §11 |
| Property 定义 | 机械样板属性用 `reactive_attr`（枚举带 `enum=`、Optional/float 显式注解）；含额外逻辑保留手写 property | §12 |
| 颜色转换 | 用 `Color.from_hex()` / `Color.to_rgb()`，禁止重复定义 `_hex_to_rgb` | §16 |
| 子组件布局 | `layout()` 中必须用 `child.set_bounds_internal(x, y, w, h)`，禁止只设 `offset_x`/`offset_y` | §19 |
| effective_xxx | 枚举+具体值双通道属性用 `effective_xxx` 统一出口；具体值优先；render/layout 只读 effective_xxx | §17 |
| 数据节点类 | `children` 默认 `None`，不是 `[]` | §14 |
| 反馈组件 visible | 重写 `visible` property 代理内部状态；`request_layout` 已有 `_is_mounted` 守卫，无需 `hasattr` 检查 | §13 |
| 窗口内容 | 基础内容走 `add_child`/`insert_child`/`replace_child`（落在 `BaseLayer`，无栈条目）；浮层声明 `_overlay_layer_name` 自注册，或用 `Window.show_overlay()` / `Portal`；每个浮层条目由独立 `OverlayLayer` 承载（布局/生命周期归 manager 子树） | §13 |
| 导入源 | 值类型（`Rect`/`Color`/`Font`）必须从 `core` 导入；平台接口（`IGraphicsContext`）从 `platform.rendering` 导入；从 `platform.rendering` 导入值类型会 `ImportError` | §20 |
| 视口剔除 | 布局矩形外绘制的组件（角标/阴影/光晕等）必须重写 `paint_bounds()` 声明溢出；对子树施加绘制期变换的组件置 `_allows_subtree_culling = False` | §18 |
| 语义色纪律 | 语义色只表达状态与意图：主操作唯一（其余 default）、红色仅破坏性操作、同级指标统一字号颜色、禁止装饰性多色 | §6 |
| 排版令牌 | 字号只用 5-6 档（禁 11px 等一次性字号）；多行文本行高用 `Text(line_height=...)` / `line_height_*` 令牌；深色表面用 `bg_code` | §6 |
| Context 注入 | `use_context` 仅 setup 阶段调用；响应式值放 store/容器；builder 与子组件挂载走 `_run_builder`/`_mount_child` | §23 |
| 列表选中态 | 用 `create_selector`（key 提取器 + 可哈希），禁止全表 memo / 全表重跑 | §23 |

---

## 常见陷阱速查

> 以下陷阱在各架构原则章节中已有 ✅/❌ 示例，此处仅列关键词便于快速检索。

| 陷阱 | 关键词 | 详见 |
|:-----|:-------|:-----|
| 坐标系不匹配 | `self.offset_x/offset_y` 是相对坐标，`event.mouse.x/y` 是窗口坐标，必须用 `get_absolute_position()` | §9 |
| 硬编码颜色 | 禁止 `Color.from_rgb(64, 158, 255)`，用 `theme_manager.current_theme` | §6、§16 |
| 平台相关代码 | 禁止 `import ctypes` 直接调用系统 API，用 `request_repaint()` | §7 |
| 手写动画/定时 | “连续值变化”用动画系统（AnimationController/Tween/AnimatedProps），“定时点”用 timer_manager；禁止 `time.time()` 手工插值、16ms interval 当帧循环、`threading.Timer` | §8.5、§8.7 |
| 动画帧不标脏 | 直接 `Animatable` 只改内部状态不调 `request_repaint()`：分层渲染下所在层永远干净 → 视觉冻结（仅其他操作弄脏该层时跳变） | §8.8 |
| 对无 property/descriptor 属性赋值 | 直接赋值创建实例属性而非触发 setter → 后续 property 访问失败 | §11 |
| 内建同名参数赋值 | `max`/`min`/`type` 覆盖 Python 内建函数 → `NameError` | §11 |
| super 前置字段初始化 | 手写 property 的依赖字段应在 super 后、setter 前初始化；唯一例外是基类 kwargs 循环触发 setter（必须注释说明） | §11 |
| 初始化阶段 request_repaint | `_root_window` 未初始化时调用 → `AttributeError` | §13 |
| 重复定义 _hex_to_rgb | 使用 `Color.from_hex()` / `Color.to_rgb()`，禁止组件内重复定义 | §16 |
| render 中直接访问枚举映射 | 应使用 `effective_xxx` 统一出口，具体值优先于枚举派生值 | §17 |
| 具体值 property 与基类冲突 | `height`/`width` 与基类 `Component` 属性冲突，应使用 `effective_height`/`effective_width` | §17 |
| render 中用 self.offset_x/offset_y 累加定位子组件 | render 不应计算坐标或平移，统一用局部坐标 (0,0) 绘制，定位由 `paint()` 的 translate(offset) 完成，容器组件直接调用 `child.paint()` | §18 |
| 值类型从 platform.rendering 导入 | `Rect`/`Color`/`Font` 必须从 `core` 导入；`platform.rendering` 用 `TYPE_CHECKING` 守卫，运行时 `from ..platform.rendering import Rect` 会 `ImportError` | §20 |

---

## Enum 使用规范

所有 UI 组件的枚举统一存放在 `tiny_gui.ui.enums`，通过 `tiny_gui.ui` 对外 re-export。
枚举与设计令牌（`theme_manager`）分离，互不依赖。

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

> ⚠️ 以下列表可能滞后，以 `src/tiny_gui/ui/enums.py` 源码为准。

| 类别 | 枚举 | 取值 | 适用组件 |
|:---|:---|:---|:---|
| 组件类型 | `ComponentType` | `DEFAULT`, `PRIMARY`, `SUCCESS`, `WARNING`, `ERROR`, `INFO` | Button, Text 等 |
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
5. **代码可读性**：`ComponentType.ERROR` 比 `'error'` 更有语义
6. **内部存储一致**：组件内部也存储 Enum，方便比较和判断

### 组件尺寸与语义色解析规范（`ui/_metrics.py` / `ui/_semantic_colors.py`）

**尺寸映射**统一在 `src/tiny_gui/ui/_metrics.py`，组件不再维护私有的 `_SIZE_CONFIG`。
该模块按当前 `Theme` 实例 identity 缓存，切主题自动重建（§6 禁止导入时冻结）：

```python
from .._metrics import control_metrics

@property
def effective_height(self) -> int:
    if self.preferred_height is not None:
        return int(self.preferred_height)
    return control_metrics(self.size)["height"]
```

可用入口（每个都返回 `Dict[str, int]`）：

| 函数 | 适用组件 | 键 |
|:---|:---|:---|
| `control_metrics` | Button / Input | `height` / `font_size` / `padding_x` |
| `text_metrics` | Text | `font_size` |
| `tag_metrics` | Tag | `height` / `font_size` / `padding_x` |
| `select_metrics` | Select | `height` / `font_size` / `item_height` |
| `picker_metrics` | DatePicker / TimePicker / DateTimePicker | `height` / `font_size` / `option_height` / `column_width` |
| `checkbox_metrics` / `radio_metrics` | Checkbox / Radio（含 Group 继承） | `box_size` 或 `dot_size` + `font_size` |
| `switch_metrics` | Switch | `width` / `height` / `thumb_size` / `font_size` |
| `slider_metrics` | Slider | `thumb_size` / `track_height` |
| `rate_metrics` | Rate | `star_size` / `gap` |
| `progress_metrics` | Progress | `bar_height` / `circle_size` |
| `avatar_metrics` | Avatar | `size` |
| `pagination_metrics` / `tabs_metrics` | Pagination / Tabs | 按钮/字号 或 选项卡高度/字号 |

**语义色**统一在 `src/tiny_gui/ui/_semantic_colors.py`，组件不再维护 `_TYPE_PREFIX` 或
`ComponentType → 颜色` 映射表：

```python
from .._semantic_colors import make_variants, resolve_color

@property
def effective_color(self) -> Color:
    # 实例具体值 > type 语义色 > default_token（DEFAULT 的组件语义）
    return resolve_color(self.color, self.type, default_token="bg_container")
```

- `type_token(type, default_token=...)`：类型 → 主题 token 前缀；`DEFAULT` 的语义由组件声明
  （Button → `bg_container`、Tag → `primary`、Alert → `info`、Text → `default_color`）。
- `resolve_type_color`：类型 → 当前主题基色。
- `resolve_color`：实例 `color` 优先，其次类型语义色，最后默认 token。
- `make_variants(base)`：按 EP 规则派生 `light3/5/7/8/9` + `dark2`，亮色向白、暗色向
  `bg_container` 混合，与 `Theme._derive()` 完全一致；自定义 `color` 也走同一规则。
- 组件专有语义色（Switch 的 on/off、Rate 的空星、Progress 的轨道）保留为明确的语义角色，
  但仍通过 `resolve_color` / `make_variants` 解析，不新开任意色板参数。

**控件三档映射值（height / font_size / padding_x，以 theme.py 源码为准）：**

| ComponentSize | height | font_size | padding_x |
|:---|:---|:---|:---|
| `SMALL` | 24px | 12px | 8px |
| `DEFAULT` | 32px | 14px | 12px |
| `LARGE` | 40px | 16px | 16px |

#### size 三档主题 token 家族（命名规范：裸名 = DEFAULT 档，新增 `*_small` / `*_large`）

| token 家族 | _small | 裸名(DEFAULT) | _large | 消费组件 |
|:---|:---|:---|:---|:---|
| `height_*`（控件高度） | 24 | 32 | 40 | Button, Input, Select |
| `font_size_sm/base/lg` | 12 | 14 | 16 | Button, Input, Select, Tag, Text, Checkbox, Radio, Switch, Slider, Tabs |
| `control_padding_horizontal*` | 8 | 12 | 16 | Button, Input, Tag |
| `tag_height` | 20 | 22 | 28 | Tag |
| `checkbox_size` | 14 | 16 | 20 | Checkbox / CheckboxGroup |
| `radio_size` | 14 | 16 | 20 | Radio（支持 RadioGroup 组级 size 继承） |
| `switch_width / switch_height / switch_thumb_size` | 32/16/12 | 44/22/18 | 56/28/24 | Switch |
| `avatar_size` | 24 | 40 | 56 | Avatar（`size: int` 为具体值，优先于档位） |
| `pagination_item_size` | 24 | 32 | 40 | Pagination |
| `option_height` | 24 | 32 | 40 | Select（下拉选项行高） |
| `rate_star_size / rate_gap` | 16/4 | 20/8 | 24/12 | Rate |
| `slider_rail_size / slider_handle_size` | 3/12 | 4/14 | 6/16 | Slider |
| `progress_bar_height / progress_circle_size` | 6/80 | 8/120 | 12/160 | Progress |
| `tabs_tab_height` | 32 | 40 | 48 | Tabs（指示条 `tabs_indicator_height=2` 不分档） |

#### size 生效优先级与实现要点

```
具体值参数（默认 None，如 Button.height / Checkbox.box_size / Avatar.size=int）
        ↓ 为 None 时
size 档位（ui/_metrics.py 的 control_metrics(self.size) 等）
        ↓ 档位映射
主题 token（DEFAULT 档 = 裸名 token，与历史默认视觉一致）
```

- **构造器**：`self.size = self.convert_enum(size, ComponentSize)`（mypy 按属性 getter 类型检查赋值；setter 内部同样走 `convert_enum`，运行时传字符串依然有效）
- **setter**：变化时 `request_layout()`（首选尺寸随档位变化）；若子组件快照了字号/尺寸（如 Select `_rebuild_trigger`、Tabs `_rebuild_tab_titles`），setter 需重建
- **具体值参数与基类冲突时**用 `preferred_height` 通道（如 Select 的 `height` 构造参数 → `self.preferred_height`），**禁止**定义 `height` property（与 `Component.height` 布局结果冲突，见 §17）
- **Radio 继承链**：自身 size > RadioGroup 组级 size（`RadioGroup(size=...)`）> DEFAULT 档；具体值（dot_size/font_size）仍优先于档位
- **Checkbox 继承链**：自身 size > CheckboxGroup 组级 size（`CheckboxGroup(size=...)`）> DEFAULT 档；具体值（box_size/font_size）仍优先于档位
- 已接入 `size` 的组件：Button、Input、Select、Tag、Text、Checkbox/CheckboxGroup、Radio/RadioGroup、Switch、Slider、Rate、Progress、Avatar、Tabs、Pagination、DatePicker/TimePicker/DateTimePicker

---

## 响应式组件内部实现规范

### 属性 setter 中的缓存清理

当响应式属性更新时，property setter 负责清理缓存并触发重绘/重布局。由于 `_wrap_property_setter` 的包装机制，setter 中只需处理业务逻辑（缓存清理 + `request_repaint`/`request_layout`），无需关心值来自信号还是静态赋值。

```python
class Text(Component):
    @text.setter
    def text(self, value):
        if self._text != value:
            self._text = value
            self._measured_size = None
            self._lines = []
            self.request_layout()
```

**规则：**
- setter 中必须检查值是否变化（`if self._xxx != value`），避免不必要的重绘
- setter 中必须调用 `request_repaint()` 或 `request_layout()`，确保视觉更新
- 缓存清理（如 `_measured_size = None`）应在 setter 中完成，而非单独的钩子方法

---

## 测试原则

### 必须使用 `uv run pytest` 运行测试

**核心原则：所有测试必须通过 `uv run pytest` 执行，禁止使用全局安装的 `pytest`。**

- **使用 `uv run pytest`**：通过 `uv run` 在项目虚拟环境中运行 pytest，确保依赖版本与 `pyproject.toml` / `uv.lock` 一致
- **禁止 `pytest`**：直接调用全局 pytest 可能使用错误的依赖版本，导致测试结果不可复现
- **禁止 `python -m pytest`**：同理，可能使用非项目虚拟环境的 Python 解释器

```bash
# ✅ 正确：通过 uv run 在项目虚拟环境中运行
uv run pytest
uv run pytest tests/ui/display/test_button.py
uv run pytest tests/ -v

# ❌ 错误：使用全局 pytest
pytest
pytest tests/ui/display/test_button.py

# ❌ 错误：使用非项目虚拟环境的 Python
python -m pytest
```

### 原因

1. **依赖隔离**：`uv run` 自动使用 `uv.lock` 锁定的依赖版本，避免全局环境差异
2. **可复现性**：确保所有开发者在相同依赖下运行测试，消除"我这里能跑"的问题
3. **一致性**：与 CI/CD 环境保持一致，CI 中也应使用 `uv run pytest`

---

## 本地质量门禁

**核心原则：每次改动后，提交前必须执行以下三条命令，全部通过才算完成。** 三者任一失败都应修复后再继续。

```bash
# 1. lint：ruff 检查 src/tests/examples（导入排序、未使用导入、风格）
uv run ruff check src tests examples

# 2. 类型检查：mypy 检查 src（当前基线为 0 错误）
uv run mypy src

# 3. 测试：全量回归
uv run pytest
```

**门禁状态：**

| 检查项 | 当前基线 | 说明 |
|:---|:---|:---|
| `ruff check src tests examples` | 0 错误 | 所有历史错误已清零，新增错误必须修复 |
| `mypy src` | 0 错误 | core/theme 与全部 ui 模块已收敛；`tiny_gui.ui.display.virtual_table.*` 暂以 override 基线化（Mixin 宿主属性专项重构后再摘除），其余模块禁止新增错误 |
| `pytest` | 全部通过 | 5018 collected / 5012 passed, 6 skipped（2026-10-23 实测） |

**修复建议顺序**（当门禁失败时）：

1. 运行 `uv run ruff check src tests examples --fix` 自动修复可修复项
2. 运行 `uv run mypy src` 查看剩余类型错误，按文件逐个修复
3. 运行 `uv run pytest` 全量回归，确保修复未破坏行为

---

## 日志使用规范

### 必须使用统一 logger，禁止 print

**核心原则：所有日志输出必须通过 `tiny_gui.core.logger` 提供的统一 `logger` 实例，禁止使用 `print`、`logging.getLogger(__name__)` 或自建日志器。**

- **统一导入**：从 `core.logger` 导入 `logger`，导入路径根据当前模块层级使用正确的相对导入
- **禁止 `print`**：调试输出、错误提示、运行时信息一律走 `logger`
- **禁止自建 logger**：不得调用 `logging.getLogger()`、`logging.basicConfig()` 自行配置日志器
- **禁止 `logging.warning/info/error` 等模块级函数**：这些会使用 root logger，绕过框架统一配置

### 导入路径

根据当前模块在 `src/tiny_gui/` 下的层级，使用对应的相对导入：

| 模块位置 | 导入语句 |
|:---|:---|
| `core/*.py` | `from .logger import logger` |
| `platform/*.py` | `from ..core.logger import logger` |
| `theme/*.py` | `from ..core.logger import logger` |
| `libs/*.py` | `from ..core.logger import logger` |
| `ui/*.py` | `from ..core.logger import logger` |
| `ui/display/*.py` | `from ...core.logger import logger` |
| `ui/layouts/*.py` | `from ...core.logger import logger` |
| `ui/feedback/*.py` | `from ...core.logger import logger` |
| `ui/form/*.py` | `from ...core.logger import logger` |
| `ui/control_flow/*.py` | `from ...core.logger import logger` |
| `ui/navigation/*.py` | `from ...core.logger import logger` |
| `ui/display/virtual_table/*.py` | `from ....core.logger import logger` |

### 使用示例

```python
# ✅ 正确：导入统一 logger
from ..core.logger import logger

class Button(Component):
    def on_click(self):
        logger.info("Button clicked")
        try:
            self._do_something()
        except ValueError as e:
            logger.warning("Invalid value: %s", e)
        except Exception as e:
            logger.exception("Unexpected error in Button")  # 自动带堆栈

# ❌ 错误：使用 print
def on_click(self):
    print("Button clicked")

# ❌ 错误：自建 logger
import logging
logger = logging.getLogger(__name__)

# ❌ 错误：使用模块级 logging 函数
import logging
logging.warning("something happened")
```

### 日志级别使用约定

| 级别 | 适用场景 |
|:---|:---|
| `logger.debug` | 详细调试信息，仅开发时关心 |
| `logger.info` | 关键流程节点，正常运行时可选关注 |
| `logger.warning` | 可恢复的异常情况、降级行为、不推荐用法 |
| `logger.error` | 影响功能的错误，但程序继续运行 |
| `logger.exception` | 捕获异常时记录（自动附带堆栈），在 `except` 块中使用 |

### 原因

1. **统一配置**：`core/logger.py` 统一配置 handler、格式、级别，避免各模块自行配置导致输出混乱
2. **可控性**：通过修改 `core/logger.py` 一处即可调整全局日志级别和输出目标
3. **一致性**：所有日志输出格式统一 `[tiny_gui] LEVEL: message`，便于排查问题
4. **可定位**：`print` 输出无法按级别过滤，无法关闭，无法定位来源模块

---
