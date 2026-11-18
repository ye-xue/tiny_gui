# Tiny GUI 开发要求

> 最后校验：2026-11-18（tiny_gui 0.17.0；移除顶层 Match，控制流 Switch/Match 成对从 tiny_gui.ui.control_flow 导入）
> 本文只保留**不可协商的架构规则与禁则**。代码示例、实现细节与对照表已移到
> [docs/GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md)；
> 教程见 `docs/GUIDE_*.md`，速查见 `docs/CHEATSHEET_*.md`。
> 规则与代码冲突时以代码为准，并回来修正本文。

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
  - [§13 浮层宿主（OverlayHost）与浮层组件](#13-浮层宿主overlayhost与浮层组件)
  - [§14 数据节点类的 children 默认值规范](#14-数据节点类的-children-默认值规范)
  - [§15 convert_enum 字符串转换规则](#15-convert_enum-字符串转换规则)
  - [§16 颜色转换工具方法](#16-颜色转换工具方法)
  - [§17 effective_xxx 属性优先级规范](#17-effective_xxx-属性优先级规范)
  - [§18 坐标计算与渲染分离原则](#18-坐标计算与渲染分离原则)
  - [§19 子组件布局完整性原则](#19-子组件布局完整性原则)
  - [§20 模块依赖与导入源原则](#20-模块依赖与导入源原则)
  - [§21 store 使用规范](#21-store-使用规范)
  - [§22 `on` 双语义与事件注册](#22-on-双语义与事件注册)
  - [§23 Context 注入与 create_selector 规范](#23-context-注入与-create_selector-规范)
  - [§24 多窗口与 App 运行时](#24-多窗口与-app-运行时)
- [开发规范检查清单](#开发规范检查清单)
- [常见陷阱速查](#常见陷阱速查)
- [Enum 使用规范](#enum-使用规范)
- [响应式组件内部实现规范](#响应式组件内部实现规范)
- [测试原则](#测试原则)
- [本地质量门禁](#本地质量门禁)
- [日志使用规范](#日志使用规范)
- [文档索引](#文档索引)

---

## 文档分工原则

| | README.md | AGENTS.md | docs/ |
|:---|:---|:---|:---|
| **读者** | 使用者 | 开发者 / AI Agent | 深入学习者 |
| **核心问题** | "怎么用？" | "怎么写？不能怎么写？" | "为什么这样设计？" |
| **判断标准** | 用户需要知道才能用框架 | 开发者需要知道才能写对代码 | 详细教程和实现细节 |

> 详细教程 → `docs/GUIDE_*.md` | 速查表 → `docs/CHEATSHEET_*.md`
> 从本文移出的示例与实现细节 → [docs/GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md)

**叙事分层规则：**

- **用户叙事只用「内容 / 浮层 / 层 / 服务」**。`OverlayHost`、`BaseLayer`、条目记录等
  宿主实现概念，只允许出现在架构/高级叙事（AGENTS.md、ADR、`GUIDE_overlay.md` 的
  「高级」「内部模型」章节）；README、GUIDE 教程段落、示例 docstring 的入门路径
  不得以宿主为中心叙述。
- 文档 review 时执行 `grep -n OverlayHost README.md docs/GUIDE_overlay.md`，
  每次命中都必须能指出所属的高级/内部章节（如「高级：嵌套宿主」「内部模型」）。

---

## 架构原则

### 1. 分层架构与职责分离

系统严格划分为三层，各层之间通过明确的接口交互：

| 层级 | 职责 | 示例模块 |
| :--- | :--- | :--- |
| **平台层 (Platform)** | **翻译与转发**。调用操作系统 API，把底层消息转换为框架统一的 `Event` 对象并分发给 `Window`。**严禁包含任何 UI 业务逻辑。** | `window_manager.py`, `rendering.py` |
| **窗口层 (Window)** | **调度与管理**。根组件，管理生命周期、渲染循环、焦点 (`FocusManager`) 与浮层宿主。`OverlayHost` 是 Window **唯一的直接子组件**；内容区 / 浮层命名层 / z 序规则见 §13。 | `ui/window/window.py`, `ui/overlay/host.py` |
| **组件层 (Component)** | **自治与表现**。每个组件负责自身布局计算、事件响应和视觉渲染；尽可能无状态或状态内聚。 | `input.py`, `button.py`, `core.py` |

**关键规则：**

- **平台层不感知焦点**：平台层只把键盘事件扔给 `Window`，不知道谁是焦点。
- **窗口层统一管理**：`Window` 拥有独立 `FocusManager`，决定谁接收键盘输入。
- **一棵声明树，两种父链**：浮层仍是组件树中的真实节点；布局/绘制/命中的 `parent` 是宿主层，声明/事件/context 的 `logical_parent` 是声明处（见 §13）。
- **z 序唯一来源**：条目插入序（后 adopt / show / 服务新增条目在上）；层名只提供默认 barrier / focus_trap 与布局约束，**不得依赖层名或层顺序推导 z 序**。

> 分层细节见 [GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md)。

### 2. 逻辑像素与 DPI 缩放

框架全面采用**逻辑像素**体系：

- **组件坐标**：`offset_x/offset_y`（相对）、`x/y`（绝对）、`width/height` 均为逻辑像素（浮点数）。
- **自动转换**：渲染层调用底层绘图 API 时按当前窗口 DPI 缩放把逻辑像素转为物理像素，组件无感知。
- **禁止硬编码**：组件开发中严禁直接使用物理像素值进行布局计算。

### 3. 组件自治与生命周期

- **自包含渲染**：`render` 独立完成绘制，不依赖外部上下文状态。
- **生命周期钩子**：`before_mount` / `on_mount` / `on_unmount` 用于资源初始化与清理。
- **绑定可重建（P2-1 定调）**：`unmount()` 只清理订阅、保留属性绑定 getter；再次 `mount()` 时按 getter 自动重建订阅。同一实例可安全"移除→重新加入"组件树（无"可见但永不更新"的僵尸状态）。生命周期 effect（`create_effect`）仍为销毁语义，由组件在 `on_mount` 中按需重建。
- **三阶段事件流**：遵循 Web DOM 标准。`on()` 回调在目标+冒泡阶段触发，`on(capture=True)` 只在捕获阶段触发；任何阶段可 `stop_propagation()`。

### 4. 响应式数据驱动

- **Signal & Memo**：推荐用 `Signal` / `Memo` 管理组件状态。
- **自动订阅**：property setter 被 `_wrap_property_setter` 自动包装，赋值时自动检测响应式值并创建订阅，数据更新自动触发 `request_layout()` 或 `request_repaint()`。
- **Flutter 风格布局**：`request_layout()` 归因到**布局脏组**（分层渲染下：`BASE_LAYER` 或条目根，见 §13.1 / ADR 0008），下一帧只重排该组；结构性变化（resize / 主题 / 建层 / 归因不可靠）回退整窗单次遍历布局。`request_repaint()` 只标重绘、跳过布局。

#### 响应式属性传递规范

**核心原则：组件不自行解析 callable，所有响应式绑定由 `_wrap_property_setter` 自动处理。**

- 构造器中直接对 property 赋值（如 `self.text = text`），无需额外方法。
- 组件内部（`_get_text()`、`render()` 等）**不得**判断 `callable()` 并调用，否则双重解析。
- 属性只接收**普通静态值**或**响应式对象**（Signal/Memo getter）；不接受普通 `lambda` 作动态值。
- 包装 setter 自动区分：响应式值创建订阅并同步初始值，非响应式值直接调用原始 setter。
- **Demo 规范**：需要响应式更新的属性用 `create_signal()`，派生展示用 `create_memo()` 后把 getter 传给组件；不要把普通 `lambda` 当动态属性值。

#### 严禁组件自行处理响应式订阅

**组件不得导入 `is_reactive`，不得在业务逻辑中调用 `create_effect` 处理属性绑定，不得自行判断/创建响应式订阅。**

所有绑定判断**必须**只由 `_wrap_property_setter`（`ui/core.py`）→ `bind()`（`core/binding.py`）管道完成；组件内部只接收最终纯值。

| 禁止行为 | 说明 |
|:---|:---|
| `from ...core.reactive import is_reactive` | 组件不应导入响应式判断函数 |
| `if is_reactive(value):` | 只有 `_wrap_property_setter` 和 `bind` 可以做这个判断 |
| `self.create_effect(...)` 用于属性绑定 | 属性绑定由框架自动处理 |
| `self._raw_xxx_signal = signal` | 组件不应持有原始信号引用 |
| `self._reactive_xxx = True` | 普通组件不应追踪"是否响应式"（控制流组件除外） |

`self.create_effect()` 只允许用于**生命周期副作用**（`on_mount` 中监听外部数据/日志等，卸载自动清理）；控制流组件（Switch/Match/Show/For）的响应式子组件重建与 `_is_reactive` 标记属框架级例外。

> 完整示例与机制图见 [GUIDE_implementation_patterns.md §4](docs/GUIDE_implementation_patterns.md#4-响应式属性传递)。

### 5. Flutter 风格单次约束驱动布局

> **"Constraints go down. Sizes go up. Parent sets position."**

**公共词汇为 Flutter 语义（0.14）**：布局声明使用 `Row` / `Column`（`spacing` /
`main_axis_align` / `cross_axis_align` / `main_axis_size`）、`Flexible` / `Expanded` /
`Spacer` / `Wrap` / `Stack` / `Align` / `Padding` / `SizedBox` / `Container`；AntD 栅格与
布局词汇（`Row` / `Col` 24 栅格、`Flex`、`Space`、`Layout` 族）已于 0.14 删除，见
[MIGRATION_0.14.md](docs/MIGRATION_0.14.md)。CSS 风格参数（`flex` 简写、`gutter` /
`order` 等）不进入公开签名，传入由显式签名抛 `TypeError`；`Container(margin=...)`
属 Flutter 语义、保留。百分比字符串仅在明确支持的组件中接受（如 `Splitter` 的
`size="40%"`）。
**引擎不动**：单趟布局、`set_bounds_internal` 定位语义不变；任何「为对齐外部布局词汇而放宽单趟约束」
的提案必须先改本文。

**核心原则：**

1. **唯一布局入口**：`layout(constraints)` 是组件计算尺寸的唯一方法。
2. **约束向下、尺寸向上**：父组件创建约束并调用子组件 `layout()`，子组件返回实际尺寸。
3. **父组件决定位置**：布局完成后通过 `set_bounds_internal()` 设置子组件位置。
4. **单次布局**：每个子组件每帧只 `layout()` 一次，父组件不用返回值做事后尺寸覆盖。
5. **约束闭合**：`layout()` 返回值必须落在父约束内（出口统一 `constraints.constrain(w, h)`）。

**关键规则：**

- 每子组件每帧只 `layout()` 一次，深层嵌套成本 O(depth) 而非 O(2^depth)。
- STRETCH 在测量阶段直接传 tight 交叉轴约束，**不做任何事后 bounds 覆盖**。
- 交叉轴无限（`max == inf`）时 STRETCH 退化为 loose。
- 组件在 `layout()` 中根据 `constraints.max_height` 决定交叉轴尺寸，不依赖父容器状态。
- 需要"撑满兄弟高度"的组件（如 `Divider`）必须自行处理约束：有限交叉轴填满、无限约束用首选尺寸，**不得依赖父容器二次布局**。

**必须：**

- 在 `layout()` 中根据约束和内容计算尺寸，设置 `self.width` / `self.height`。
- 所有 layout 出口 `self.width, self.height = constraints.constrain(w, h)`。
- flex 容器（`Row` / `Column`）必须单次布局：STRETCH 第一遍即传 tight 交叉轴约束，子组件尺寸 = `layout()` 返回值。
- SizedBox 等固定尺寸组件的子约束用 `additional.enforce(constraints)` 与父约束取交集。
- 用 `set_bounds_internal()` 设置子组件位置和尺寸。
- 用户设定的 `width`/`height` 通过 `effective_xxx` 在 `get_preferred_size()` 返回。

**严禁：**

- 在 `render()` 中计算尺寸。
- 忽略父组件传递的约束。
- 在 `layout()` 中手动遍历父组件链。
- 对同一子组件每帧调用 `layout()` 超过一次（会击穿测量缓存并导致尺寸不一致）。
- 在 `set_bounds_internal()` 中修改父组件传入的 `width/height`（应通过 `get_preferred_size()` → `layout()` 表达需求）；子组件不得重写 `set_bounds_internal()` 来修改父组件的分配。

> 布局阶段图、`BoxConstraints` API、`set_bounds_internal` 示例见
> [GUIDE_implementation_patterns.md §5](docs/GUIDE_implementation_patterns.md#5-单次约束驱动布局) 与 [GUIDE_layout.md](docs/GUIDE_layout.md)。

### 6. 主题与设计令牌

**四层模型（ADR 0006）**：`SeedTokens` → Map（AntD map token）→ Alias（`Theme` 公开集合）→ Component（颜色 `ui/_component_tokens.py` + 尺寸/间距 `ui/_metrics.py`）。

- **Theme 系统**：默认种子采用 Ant Design v6（`#1677ff` / `#52c41a` / `#faad14` / `#ff4d4f`，`info` 同 `primary`）；`SeedTokens` 生成 Map token（`X_bg` / `X_bg_hover` / `X_border` / `X_border_hover` / `X_hover` / `X_active` / `X_text*`）与 Alias token（基色 / 中性语义 / 字号 / 行高 / 圆角 / `spacing_*` / 阴影）。色板算法移植 `@ant-design/colors` v8 与 `darkAlgorithm`（`theme/palette.py`）。
- **消费规则**：组件实现只读 Alias + Component token；**Map 可覆盖不可读**（应用代码可直接读取 Map token）。颜色走 `_component_tokens.py` 的 resolver（`button_colors` / `tag_colors` / `alert_colors`），尺寸/间距走 `_metrics.py`（`control_metrics` / `tag_metrics` / 标量 metrics）；`_semantic_colors.py` 只负责基色 / 类型 / 自定义色变体解析。禁止组件 `getattr(theme, f"{prefix}_...")` 拼 Map token 名。
- **自定义主题**：`SeedTokens` → `Theme(seeds)` → `theme_manager.register(theme)`；`overrides` 做 token 级最终覆盖（未知 key 抛 `ValueError`，`"#RRGGBB"` 自动转 `Color`）。主题管理器是纯命名注册表，切换一律 `set_theme(注册名)`，不做基于 `is_dark` 的智能切换。
- **组件级覆盖**：`SeedTokens(components={"Button": {"bg": "#1677ff", "height": 40}})`；优先级 **实例参数 > 组件覆盖 > size 档位 / 组件 schema 默认**；颜色接受 `Color` / `"#RRGGBB"`，尺寸接受 `int` / `float`（非 bool、有限、≥ 0）；未知组件 / key / 类型抛 `ValueError`（`theme_manager.set_component_validator` + resolver 兜底）。
- **统一调色板**：所有颜色、间距、圆角必须通过 `theme_manager.current_theme` / resolver / metrics 获取，**禁止硬编码十六进制颜色**，禁止组件维护 `_SIZE_CONFIG` / `_TYPE_PREFIX` 映射表。
- **动态切换**：`theme_manager.set_theme(注册名)` 时 `Window` 自动整窗重布局 + 重绘。组件必须：
  - 颜色/尺寸**在 render/layout 时动态读取**（如 `effective_xxx`），**禁止在类属性、模块级常量或 `__init__` 默认参数中缓存主题值**（导入时冻结，切主题不更新）。
  - 需要 `effective_xxx` 的默认参数一律 `Optional = None`，由 `effective_xxx` 访问时解析。
  - 组件专属尺寸/间距在 `ui/_metrics.py` schema 中；主题切换后 metrics 缓存按 `Theme` identity 自动失效。

#### 状态色与语义色纪律

- **AntD map roles**：每个语义色 X 使用 `X` / `X_bg` / `X_bg_hover` / `X_border` / `X_border_hover` / `X_hover` / `X_active` / `X_text*`；`primary_bg` = AntD `colorPrimaryBg`（暗色 = `primary_border`）。自定义 `color=` 用 `make_variants(base, theme=...)` 按同一 AntD 色板派生。
- **组件状态矩阵**（Button/Tag/Alert/Select/Menu/Tree/Tabs/Pagination/Checkbox/Radio/Switch/Slider/Input/DatePicker/Message/Notification/Modal）见 [GUIDE §6.3](docs/GUIDE_implementation_patterns.md#63-组件状态矩阵新增改组件必须遵循) 与 ADR 0006；**新增/改组件必须遵循**。Button 状态色统一走 `button_colors`，Tag/Alert 同理，组件内不拼 token 名。
- **语义色只表达状态与意图**：一屏主操作至多一个 `primary`（其余 `default`/`plain`）；红色仅表达危险/破坏性操作；同级指标统一字号与颜色；多色只用于「类型展示」或由数据状态决定；中性文本用默认 `Text`（`text`），`type="info"` 留给信息提示。

#### 排版令牌

- 字号家族 `font_size_xs/sm/base/lg/xl/xxl`（10/12/14/16/18/24），界面只用 5-6 档，**禁止为单页发明一次性字号（如 11px）**；`xxl` 用于 Statistic 值、Result 标题等大数字 / 大标题。
- 行高家族 `line_height_sm/base/lg/xl/xxl`（20/22/24/26/32）；多行文本用 `Text(line_height=...)` 显式控制，未指定时用渲染器实测行高。
- 代码/终端表面用 `bg_code`（两个主题下均为深色）。
- **紧凑主题**：`SeedTokens(compact=True)`（与 `is_dark` 正交）派生字号 10/12/14/16、三档高度 21/28/35；组件尺寸只读 `theme.height_*` / `font_size_*` / `_metrics.py`，**禁止硬编码尺寸**，否则 compact 切换不生效。派生规则见 [GUIDE_implementation_patterns.md §6.7](docs/GUIDE_implementation_patterns.md#67-compact-紧凑主题antd-compactalgorithm-等价)。

> 四层模型、AntD map token 表、状态矩阵、resolver/metrics 示例与覆盖 API 见
> [GUIDE_implementation_patterns.md §6](docs/GUIDE_implementation_patterns.md#6-主题令牌与组件状态色)；
> 迁移对照见 [MIGRATION_0.9.md](docs/MIGRATION_0.9.md)。

### 7. 平台无关性目标

平台抽象边界必须保留，但**去 hwnd 化的渲染目标抽象按 ADR 0003 暂缓**（由第二个真实后端驱动，不凭猜测提前设计）。

- **抽象接口**：平台功能必须通过 `ISystem` / `IWindow` / `IRenderer` / `IGraphicsContext` 定义。`WindowManager` 不是公开抽象接口，而是各后端内部助手（如 `WindowsWindowManager`：窗口类注册/WndProc 路由/共享 COM/进程级显示器方法）。
- **渲染目标句柄**：`IRenderer` / `IRootHost` 的 `window_handle` 是**不透明 token**（Windows 为 `HWND`、headless 为合成整数），渲染器之外不得解释其类型。UI 层不得新增对 `Window.hwnd` 的读取；`ui/core.py` 的测量上下文与 `ui/window/window.py` 的渲染器透传是受限逃逸口，由 `Window` 统一持有。
- **逻辑下沉**：复杂 UI 交互逻辑（输入法处理、拖拽选择等）尽量在组件层或窗口层实现，不绑定在特定平台的消息处理中。

**后端现状**：生产后端仅 Windows，含 `DCompRenderer`（DirectComposition 分层合成，Win8.1+，`IRenderer.supports_layers=True`，按脏层局部重绘）与 `D2DRenderer`（DC Render Target 单层，Win7 兼容）。两者由 `windows/renderer_factory.py` 按 `TINY_GUI_RENDERER`（auto/dcomp/d2d，默认 auto 探测 + 失败回退）选择，共享文本测量/图像解码基础设施与进程级 DComp 设备链；分层协议默认单层回退，headless/D2D 零感知。**分层机制与脏区处理由平台层统一管理**：表面生命周期、脏状态、脏区并集、部分更新、重绘调度、尺寸重建均在渲染器内部；UI 层只做组件→视觉组归因与保守脏区提示并声明/上报，组件层无感知。

后端选择为**惰性解析**（PEP 562 模块级 `__getattr__` + 注册表 `_BACKEND_SPECS`）：`import tiny_gui` 不触发解析，首次平台使用才按候选链解析。`TINY_GUI_BACKEND` 支持逗号分隔候选链（如 `windows,headless`；`auto`/未设置为平台默认候选，非 Windows 无默认候选则 `NotImplementedError` 并提示 headless），未知名字立即 `ValueError`；`list_platform_backends()` 枚举可用后端。配置读取统一走 `platform/hints.py`（程序化覆盖 > 环境变量，`set_hint` 可在首次使用前设置）。

新增后端需实现 `ISystem`/`IWindow`/`IMessageLoop`/`IRenderer`、提供 `get_backend_capabilities()` 能力声明（`platform/capabilities.py` 显式声明全部字段；能力为 False 的 API 遵循降级契约——查询返回安全默认值、操作返回 False/no-op + 日志；`tray` 与 `ISystemTray.is_available()` 一致，`taskbar_*` 与 IWindow 查询一致），并在注册表登记、接入 `tests/platform/conformance/` 一致性矩阵。

> 完整现状、能力表与迁移路径见
> [GUIDE_implementation_patterns.md §7](docs/GUIDE_implementation_patterns.md#7-平台后端现状) 与 [docs/adr/0003-renderer-interface.md](docs/adr/0003-renderer-interface.md)。

### 8. 帧调度与动画系统

框架采用 **Flutter VSync 驱动模型**：动画不阻塞用户交互，空闲时自动停帧。

#### 8.1 帧调度

```
AnimationController.forward() → AnimationManager.register()
    → 帧循环请求一帧（invalidate；不按组件归因标脏视觉组）
    → Window._on_paint()
        1. scheduler.handle_begin_frame(delta)  # TRANSIENT：推进动画
        2. Layout → Paint                        # PERSISTENT
        3. 有活跃动画 → _frame_scheduled=True → IWindow.schedule_repaint()
    → WindowsWindow.schedule_repaint()
        首选：FrameClock.request()（core/frame_clock.py，DWM 合成时钟）
    节拍线程：DwmFlush()（对齐垂直同步）→ IRootHost.post_frame_callback
    → 事件循环：event_loop.post_event（wake）→ WindowsWindow._deliver_frame()
        → _frame_timer_active=False → Window.on_animation_timer()
        → _frame_scheduled=False → invalidate_rect() → UpdateWindow → WM_PAINT
```

**关键设计原则：**

- **VSync 驱动**：不立即重绘，等待下一个垂直同步，帧率由显示器刷新率决定。
  首选 `FrameClock`（`core/frame_clock.py`）：请求 / 合并 / 取消 / 线程 / 状态机
  平台无关；Windows 只提供 `wait_vsync` 钩子（`DwmFlush`）与投递钩子
  （`IRootHost.post_frame_callback` → `event_loop.post_event`，线程安全且自带
  `wake()`），不再使用私有窗口消息；随后 `UpdateWindow` 同步出帧。
  `TINY_GUI_FRAME_CLOCK=auto|vsync|timer` 可强制回退 `SetTimer`（远程桌面逃生口）。
- **绘制耗时不叠加到帧周期**：帧交付在垂直同步时刻唤醒消息循环，绘制只要落在刷新周期内
  （实测 6 条通知展开 3.6~4.1ms / 60Hz 预算 16.7ms）就不掉帧；实测帧间隔稳定
  16.5~16.8ms。
- **回退路径**：`DwmFlush` 不可用或 `TINY_GUI_FRAME_CLOCK=timer` 时退回 `SetTimer` +
  `WM_TIMER`（最低优先级）。该路径受系统时钟节拍（默认 15.6ms）量化，16ms 定时器
  实际在 15.6/31.2ms 跳变，只作降级兜底，**不得**作为新平台的默认帧时钟。
- **`_frame_scheduled` / `_frame_timer_active` 防重复**：当前帧未完成时不重复调度
  （对齐 Flutter `_hasScheduledFrame`）；节拍器按「请求 → 待 vsync → 投递」状态机
  合并重复请求，`cancel()` 可撤销尚未投递的一帧；`stop_animation_timer()` 之后
  残留的帧交付按 `_frame_timer_active` 丢弃。
- **最小化挂起帧循环**：`_suspend_frame_loop()` / `_resume_frame_loop()`；不可见窗口不持续渲染。
- **Delta 钳制**：`AnimationManager._MAX_DELTA = 1/15`（~67ms），防拖拽/挂起恢复后大跳跃。

#### 8.2 定时任务与动画的边界

- **一次性定时器**：`timer_manager.set_timer(callback, interval_ms)`。
- **重复定时器**：`timer_manager.set_interval(callback, interval_ms)`。
- **主线程调度**：`set_scheduler()` 把回调调度到主线程，避免 UI 更新线程安全问题；**UI 更新必须在主线程执行**。

| 变化性质 | 机制 | 空闲开销 |
|:---|:---|:---|
| 每帧值连续变化（透明度/位移/旋转等） | 动画系统帧循环（AnimationManager/Scheduler） | 动画期间 60fps（合理） |
| 定时点触发（N 秒后隐藏/切换/闪烁） | `timer_manager`（set_timer / set_interval） | **零渲染** |
| 事件驱动瞬时变化（hover/拖拽/滚动） | `request_repaint()` 单次 | 零渲染 |

**严禁"定时任务借用动画帧循环"**：定时任务用 `timer_manager`，不得让 `is_animation_active()` 恒 True，也不得用 `set_interval(cb, 16)` 充当帧循环。

#### 8.3 隐式动画：AnimatedProps

`AnimatedProps`（`ui/display/animated_props.py`）是唯一的属性驱动隐式动画组件：包裹任意组件，逐帧把目标属性 kwargs 写入子组件，**子组件对动画零感知**。

**关键规则：**

1. **子组件零感知**：子组件不实现动画接口、不持有 `AnimationController`。
2. **失效职责在子组件**：`AnimatedProps` 逐帧 `setattr`，不调用 `request_repaint`/`request_layout`；由子组件 setter 自行失效，动画期间重绘由帧循环驱动。
3. **属性校验**：目标属性必须存在于子组件（`hasattr`），目标值必须可插值，否则构造/`update()` 抛 `ValueError`。
4. **默认快照不触发动画**：构造 kwargs 直接赋值；只有 `update()` 启动动画。
5. **触发时机**：`animate_on_mount`（挂载播放一次）、`repeat`/`auto_reverse`（循环/往返）、`keep_repeat_on_update`（update 是否保留循环）、`stop()`（停止推进）。
6. **响应式组合**：不处理响应式绑定；在 `create_effect` 中调用 `update()` 响应信号。
7. **命中测试零改动**：子组件属性就是当前动画值（单状态语义）。

**注意**：动画应作用于"配置型"属性（`preferred_width`/`preferred_height` 等），而非布局引擎写入的 `width`/`height`；配置属性变化触发 `request_layout()`，无需 `_layout_flag` 保护。

> 支持的目标值类型、效果/布局动画示例、内部原理与触发时机表见
> [GUIDE_implementation_patterns.md §8.6](docs/GUIDE_implementation_patterns.md#86-隐式动画animatedprops) 与 [GUIDE_animation.md](docs/GUIDE_animation.md)。

#### 8.4 核心能力优先（禁止自造轮子）

组件实现机制性能力（动画、定时、焦点、浮层、主线程调度等）时，**必须使用核心层设施，禁止手写等价机制**。

| 能力 | 核心模块 | 标准接入方式 |
|:---|:---|:---|
| 逐帧连续变化 | `core/animation.py` | `AnimationController` + `Tween`/`CurvedAnimation`，或 `AnimatedProps` |
| 定时点触发 | `core/timer_manager.py`（`window.timer_manager`） | `set_timer` / `set_interval`，用毕 `kill_timer`，`on_unmount` 兜底 |
| 焦点与鼠标捕获 | `core/focus_manager.py` | `window.focus_manager.request_focus` / `request_mouse_capture` / `release_mouse_capture` |
| 浮层展示 | `ui/overlay/host.py` + `ui/overlay/overlay.py` | `layer=` / `OverlayComponent` / `Overlay` / `Window.show_overlay()`；窗口级反馈用 `window.message` 等服务 |
| 主线程调度 / 后台任务 | `core/event_loop.py`、`core/scheduler.py`、`core/background.py` | `event_loop.post_event` / `run_in_background` |
| 属性响应式绑定 | `core/reactive.py` + `core/binding.py` | 直接赋值，由 `_wrap_property_setter` 处理（§4） |

**禁止清单：**

- `time.time()` / `time.monotonic()` 手工计算进度并线性插值（连续值变化一律 `AnimationController` + `Tween`）。
- 用 `set_interval(cb, 16)` 充当帧循环。
- `threading.Timer` / 自建线程做 UI 定时；后台任务自建线程（用 `run_in_background`）。
- 自建 easing/lerp 函数（用 `Curves` / `Tween` / `ColorTween`）。

> `time.*` 仅允许用于性能统计（`perf_stats`）和平台输入时序守卫（如 IME），不得用于动画进度计算。
> **"能力未用 ≠ 违规"**：组件缺失过渡动画属于功能缺口而非违规；补齐时必须用核心能力实现。

#### 8.5 直接 Animatable 的逐帧失效义务

**直接实现 `Animatable`（注册到 `AnimationManager`）的组件，必须在 `on_animation_frame`（或 controller listener）中对本帧变化的可视区域调用 `request_repaint()`。**

帧循环只驱动 `WM_PAINT`；**分层渲染（DComp）下绘制完全由脏标记驱动**：`paint_layers` 经 `should_paint_layer` 跳过干净视觉组，脏标记只能由组件主动 `request_repaint()` / `request_layout()` 上报（`mark_layer_dirty`）。只改内部状态而不逐帧失效 → 帧循环空转、所在层永不重绘、视觉冻结（历史症状：`demo_loading` 指示器仅在滚动 ListView 时转动）。

- 单层渲染（D2D）/headless 不受影响：整窗重绘语义下该调用被 `_painting` 守卫吞掉，零额外开销。
- 属性 setter 驱动的动画（`AnimatedProps` / `Collapse` 等）不受此约束：子组件 setter 已自动失效。
- **暂停协议（白名单）**：只有"有效可见性恢复后能继续播放"的循环动画（`_LoadingBase`：有效可见性 = 自身及全部祖先可见）实现 `Animatable.is_animation_paused()`。暂停项保留在 `AnimationManager` 注册表中、不推进、不计入 `has_active_animations()`（隐藏期间帧循环空闲）；依赖 `on_end` 完成移除的退场动画（`_AnimatedOverlayBase` / Message / Notification）**不得**实现，避免暂停后永远无法完成清理。
- 时序保证（无自激循环）：TRANSIENT 阶段 `_painting=True` → `request_repaint_from` 只 `mark_layer_dirty` + `_pending_repaint=True`，不立即 invalidate；下一帧仍由帧节拍单通道驱动（`FrameClock` 优先，`WM_TIMER` 仅回退）。
- 淡出收尾帧：最后一帧 `visible` 已转 False，但 `paint_layers` 对「隐藏但 `should_paint_layer` 为真」的浮层组仍绘制一次——这是清空表面、避免残影的收尾帧，不能跳过。
- 已接入：`Spin` / `SimpleLoading` / `DotLoading`、`Progress`（indeterminate）、`Message` 入场、`_AnimatedOverlayBase`（ModalMask/Modal/Drawer）、`Scrollbar` 自动隐藏淡出、`_PickerOverlay`（选择器面板淡入/淡出）。

> 分层渲染与脏区细节见 [GUIDE_rendering.md](docs/GUIDE_rendering.md)；动画教程见 [GUIDE_animation.md](docs/GUIDE_animation.md)。

#### 8.6 时间单位约定

时间参数按层统一单位与命名，禁止出现「无后缀且单位不明」的公开参数：

| 场景 | 单位 | 命名 | 示例 |
|:---|:---|:---|:---|
| UI 组件 / 服务公开参数（动画、延迟、自动关闭、轮播间隔） | 秒（`float`） | 无后缀，docstring 标注「秒」 | `duration=0.3` / `delay=0.3` / `interval=3.0` |
| `TimerManager`、平台 / OS 接口 | 毫秒（`int`） | `_ms` 后缀 | `set_timer(cb, interval_ms=...)` / `timeout_ms` |
| 内部毫秒常量 | 毫秒 | 大写 `_MS` 后缀 | `_BLINK_INTERVAL_MS` / `COMMAND_DESTROY_DELAY_MS` |

- **边界转换**：UI 层调度定时器时显式 `int(seconds * 1000)`，不得把毫秒值直接作为组件参数，也不得让组件参数隐式承担毫秒语义。
- **零值语义**：`Message` / `Notification` 的 `duration=0` 表示不自动关闭；新增时间参数必须显式定义零值行为。
- **禁止**：同一语义（如「自动关闭时长」）在不同组件里混用秒与毫秒。

#### 8.7 浮层动画：绘制期属性优先

**浮层显隐、堆叠让位、淡入淡出只使用绘制期属性（opacity / transform / scale / clip / 内部绘制几何），动画帧禁止 `request_layout()`。**

- **显隐动画**：进度写入组件内部状态（如 `_anim_tween.value`），`render` 读取；不改子组件布局属性。
- **堆叠让位**（Message / Notification 上边距、关闭补位、hover 展开）：用已算出的布局快照在 render / 命中时平移绘制，不逐帧重排。
- **布局动画**（滚动吸附、`Collapse`、`AnimatedProps` 改布局属性）允许 `request_layout()`，但必须落在**条目级布局根**内（ADR 0008）：动画帧只重排该条目、只标脏该条目视觉组，不得触发整窗布局 / `mark_all_layers_dirty`。
- **滚动偏移**必须按 §18 在 layout 中烤进子组件 offset；禁止为动画新增绘制期平移 / `get_child_offset()`。
- **验收**：分层渲染下动画稳定帧的 frame tokens 只含条目层、不含 `BASE_LAYER`，`mark_all_layers_dirty` 不增加（测试见 `tests/ui/test_window_layers.py` 的 `TestEntryLevelLayoutRoot` / `TestAnimationFrameInvalidation`）。
- **存量例外**：条目级布局根落地前，时间滚轮吸附是已登记例外；落地后按条目布局根验收，文档与测试不再保留例外。

### 9. 事件处理

#### 9.1 消息到事件

```
Windows 消息循环 → window_proc(hwnd, msg, ...)
  → _handle_special_message()（WM_PAINT / WM_TIMER / WM_DESTROY）
  → _convert_message_to_event() → IRootHost.dispatch_event()
  → Window.handle_event() → 捕获(Window→目标) → 目标 → 冒泡(目标→Window)

帧节拍线程（FrameClock）→ IRootHost.post_frame_callback → event_loop.post_event
  → Window 帧交付（_deliver_frame → Window.on_animation_timer）
```

**消息优先级**（Windows 消息循环天然保证）：

| 优先级 | 消息 | 说明 |
|:---|:---|:---|
| 最高 | `WM_KEYDOWN` / `WM_CHAR` / `WM_MOUSEMOVE` 等 | 用户输入，先于合成消息 |
| 高 | 事件队列中的帧交付（`event_loop.post_event`） | VSync 帧节拍，与输入同队列 FIFO |
| 中 | `WM_PAINT` | 渲染 |
| 最低 | `WM_TIMER` | 无 DWM 时的回退帧 / 通用定时器 |

**特殊消息：**

- `WM_PAINT` (0x000F)：直接调用 `Window._on_paint()`，必须立即处理并 `EndPaint`。
- `WM_TIMER` (0x0113)：通用定时器；无 DWM 时兼作帧回退（`KillTimer` + `on_animation_timer`；仅在存在在途帧请求时回调）。
- 帧交付：VSync 帧节拍不再使用私有窗口消息，节拍线程经 `IRootHost.post_frame_callback`
  → `event_loop.post_event` 投递到 UI 事件队列（见 §8.1）。
- `WM_DESTROY` (0x0002)：**必须**清理资源、释放窗口资源并发送 `WindowEvent.CLOSED`。

**事件类型**：`MouseEvent`（移动/点击/滚轮）、`KeyEvent`（按下/释放）、`WindowEvent`（大小变化/关闭）、`PaintEvent`（需要重绘）。

#### 9.2 三阶段事件流

事件传播遵循 **Web DOM 标准**：捕获 → 目标 → 冒泡。

| API | 阶段 | 传播方向 | 典型用途 |
|:---|:---|:---|:---|
| `on(event_type, cb)` | 目标+冒泡 | 组件自身+从内到外 | 组件事件处理、事件委托 |
| `on(event_type, cb, capture=True)` | 捕获 | 从外到内 | 拦截事件、阻止到达子组件 |
| `off(event_type, capture=False)` | — | — | 移除对应阶段监听 |

`event_type` 支持单个 `EventType` 或 `Sequence[EventType]`。

**事件拦截的两个层面：**

| 层面 | 机制 | 适用场景 |
|:---|:---|:---|
| **hit-testing** | 重写 `find_component_at` 返回自身 | Spin 遮罩、Modal 蒙层、禁用区域 |
| **事件传播** | `on(capture=True)` + `stop_propagation()` | 全局快捷键、事件委托、条件性拦截 |

**关键规则：**

- 任何阶段 `stop_propagation()` 都会停止后续所有传播。
- **MOUSE_ENTER / MOUSE_LEAVE 沿公共祖先链分发且不冒泡**（对齐 DOM）：从 A 移到 B 时，对旧路径公共祖先之外的组件（叶子优先）派发 LEAVE，对新路径公共祖先之外的组件（根优先）派发 ENTER；父容器在子组件间移动不产生回声；鼠标移出窗口（WM_MOUSELEAVE）沿悬停路径逐层派发 LEAVE。
- **CLICK 仅在按下/释放命中同一目标时合成**；双击计数按目标隔离。
- **逻辑鼠标捕获与平台层联动**：`request_mouse_capture()` 同步平台 SetCapture，WM_CAPTURECHANGED 自动清理逻辑捕获。
- **同一组件同一事件类型可注册多个监听器**：`on()` 追加不覆盖，`off(type, callback)` 移除单个。
- **拦截子组件交互应用 `find_component_at`（hit-testing 层面）**，而非 `on(capture=True)`。

#### 9.3 坐标系与事件对象

- 所有鼠标事件坐标（`event.mouse.x/y`）都是**相对于窗口客户区的逻辑像素**；组件用 `get_absolute_position()` 获取绝对位置后计算相对坐标。
- **禁止修改 `event.mouse` / `mouse_data`**，应自行计算本地坐标。
- `event.target`：最初触发事件的组件（固定）；`event.current_target`：当前处理事件的组件；`event.stop_propagation()`：停止传播（不可逆）；`event.prevent_default()`：阻止默认行为（不影响传播）；`event.is_stopped`：是否已停止传播。

> 完整流程图、拦截示例、事件对象细节见
> [GUIDE_implementation_patterns.md §9](docs/GUIDE_implementation_patterns.md#9-事件处理实现) 与 [GUIDE_event.md](docs/GUIDE_event.md)。

#### 9.4 树的双重身份（宿主父 vs 逻辑父）

浮层被宿主 `adopt` 后，**渲染父组件与生命周期父组件分离**：

| 关注点 | 跟随 | 说明 |
|:---|:---|:---|
| 布局 / 绘制 / 命中 / 绝对坐标 / 悬停 ENTER-LEAVE | `parent`（宿主层） | 浮层按条目插入序参与视觉与命中 |
| 事件捕获/冒泡 / `use_context` / owner 级联 / 生命周期归属 | `logical_parent`（声明处） | 浮层内部点击可冒泡回页面 handler；晚到子组件读到声明处 Provider |

- `logical_children` 是**只读投影**，绝不驱动 layout / mount / unmount。
- 命中与焦点遮挡按条目插入序：上方 **barrier 条目**未命中 → 返回 `None`（不穿透），被遮挡的焦点自动校正。
- 可交互性 / Tab 遍历按插入序过滤：被 barrier 条目覆盖的内容不接收焦点；`focus_trap` 条目（如 modal）把 Tab 限制在该条目及其上方条目内。
- 浮层外部点击关闭由宿主在目标解析前处理（`dismiss_on_outside_click`），不依赖组件自己监听窗口事件；**锚点（触发器）矩形内不算外部**，事件继续正常路由到触发器（与 rc-trigger 的 trigger ∪ popup 语义一致）。
- 外点关闭后是否消费该点击由 `consume_outside_press` 决定：**默认 False（放行）**，同一击继续路由到下层组件（对齐 Flutter `consumeOutsideTap=false`）；barrier 条目仍按命中协议拦截下层。

```python
# 浮层内部事件沿 logical_parent 冒泡回页面
page.on(EventType.MOUSE_DOWN, handler)      # 页面声明处
page.add_child(Modal(...))                  # 声明在 page 里
dialog.show()                               # adopt 后 parent=modal 层，logical_parent=page
```

### 10. 参数三层分类原则

判断标准：**框架代码是否需要读取该属性？**
"框架读 → 基类管；框架不读但多组件共享 → 通用规范；框架不读且组件独有 → 私有参数"。

- **Layer 1（基类管理）**：`key` / `id` / `renderer` / `offset_x, offset_y` / `x, y` / `width, height` / `visible` / `disabled` / `parent, _children` / `_position_dirty` / `on_click` 等事件回调。基类参数必须精简，只放框架需要读取的属性。
- **Layer 2（子类管理，统一规范）**：
  - 样式覆盖参数：`type` / `size` / `color` / `font_size` / `border_radius` / `height`，默认 `None`（= 用主题 token 或共享 metrics）。
  - 行为参数：`on_change` / `on_close` / `child` / `children` / `items`，有明确默认值；所有回调参数在运行期可赋值、替换、置 `None`（内部始终读取当前值）。
- **Layer 3（组件私有）**：布局私有（`padding`/`spacing`/`margin`/对齐等）、内容私有（`text`/`placeholder`/`checked`/`value` 等）、外观私有（`only_text`/`round`/`plain` 等）。

**关键规则：**

- **`padding`、`spacing` 不属于基类**——框架代码从不读取这两个属性。
- 子类通过 `super().__init__(**kwargs)` 调用基类，**禁止将业务参数传给基类**。
- 构造器参数顺序：基类参数（`key`/`id`）→ 通用参数（`text`/`type`/`size`）→ 样式覆盖 → 私有 → 行为 → 子组件（`child`/`children`/`items` 最后）。
- 样式参数默认值一律 `None`，由 property 从主题 token / 共享 metrics 取；禁止硬编码。
- `disabled` 用基类属性（默认 `False`），`enabled` 是只读取反查询；子类不重复定义 `_disabled`/`_enabled`；同理不重复定义 `visible`。
- **表单绑定值命名**：任意值绑定统一 `value`（`Input` / `Select` / `CheckboxGroup` / `RadioGroup` / `Slider` / `Rate` / `DatePicker` / `TimePicker`）；布尔勾选状态统一 `checked`（`Checkbox` / `Radio` / `Switch`）；纯展示文本用 `text`（`Text` / `Button` / `Tag` 等）。明确语义的子集参数可自描述命名（`Transfer.target_keys` / `Progress.percent` / `Badge.count` / 表格 `data_source`），但不得为同一语义另造 `text`/`value` 混用名。

> 三层参数完整表、`Button` 构造器示例见
> [GUIDE_implementation_patterns.md §10](docs/GUIDE_implementation_patterns.md#10-参数三层定义示例)。

### 11. 属性赋值规范

组件属性分两类：**声明式属性**（`reactive_attr`，首选）与**手写 property**（含额外逻辑时保留）。两类都由框架统一处理响应式绑定，构造器中直接赋值即可。

- **声明式属性**：`ui/attributes.py` 的 `reactive_attr` 把「相等守卫 / 枚举转换 / 失效通知 / 响应式绑定」移进 descriptor；构造器在 `super().__init__()` 之后直接赋值，**无需前置字段初始化**。惰性存储、响应式绑定、运行时静态值 ⇄ getter 切换语义与手写 property 一致。
- **手写 property 保留场景**：setter 含缓存清理（`Text.text`）、子组件重建/条件构造（`Tag.closable`、`Select.value`）、钳制/校验（`Progress.percent`）、回调/多字段联动（`Carousel.interval`）、getter 为计算默认值（`effective_xxx`）、只读派生/代理（`Text.is_truncated`、`Modal.visible`）。

**手写 property 的依赖字段初始化位置：**

- 若 setter 在相等守卫中读取私有字段（`if self._x == value`），该字段必须在**第一次 setter 调用之前**初始化。
- **禁止 `super().__init__()` 之前初始化**；统一放在 `super().__init__()` 之后、相关 setter 调用之前，并注释说明哪个 setter 依赖它。
- **唯一例外**：基类 `Component.__init__` 的 kwargs 循环会在 `super().__init__()` 期间调用同名 property setter（如 `Window` 的 `title/width/height`、`Modal` 的 `visible`、picker 虚拟钩子），此时必须前置初始化并注释原因。

**赋值顺序与合法例外：**

1. 有依赖关系的属性按依赖顺序赋值（先初始化被依赖字段）。
2. setter 有条件判断且 init 阶段条件不满足时，直接赋值私有字段（如 `self._active_index = active_index`）。
3. 与 Python 内建同名的参数（`max`/`min` 等）不作为 property 名，用私有字段存储（`self._max = builtins.max(...)`）。
4. 与基类实例属性冲突：`width`/`height` 是布局结果；用户可配置尺寸走 `preferred_width`/`preferred_height` 或 `effective_xxx`，不定义同名 property。
5. 非 property 内部状态直接赋私有字段（`self._pressed` / `self._hovered` 等）。
6. 控制流组件（`Switch`/`Match`/`Show`/`For`/`Index`/`ErrorBoundary`）的 `create_effect` / `_is_reactive` 用法不受本规范约束（§4 例外）。

> 完整赋值示例见 [GUIDE_implementation_patterns.md §11](docs/GUIDE_implementation_patterns.md#11-属性赋值模式)。

### 12. Property 定义规范

组件必须为所有 `__init__` 参数提供对应的**声明式属性**或**手写 property**，确保外部可通过 `obj.prop` 访问。

- **首选 `reactive_attr`**：`default`（惰性默认值）、`invalidates`（`"layout"` / `"repaint"` / `None`）、`enum`（赋值时经 `convert_enum` 转换）。
- **invalidates 判定**：尺寸/文本/内边距/换行/行列数/对齐/布局参与项 → `"layout"`；颜色/边框/透明度/纯视觉状态 → `"repaint"`；与渲染无关的纯状态 → `None`。
- **类型注解**（mypy 0 错误基线）：Optional 具体值与 int 默认值赋 float 必须显式注解。
- **枚举参数**：构造器赋值保留 `self.convert_enum(value, XxxEnum)`；响应式 getter 由 `convert_enum` 原样透传。
- **手写 property 必须**：setter 做相等守卫；调用 `request_repaint()` 或 `request_layout()`；枚举用 `convert_enum`；缓存清理在 setter 中完成（而非单独钩子）。
- **计算默认值走 `effective_xxx` 只读 property**（见 §17），render/layout 只读 `effective_xxx`。

**新增属性决策树：**

```
setter 需要做什么？
├─ 只有「相等守卫 + 存储 + request_layout/request_repaint」
│    → reactive_attr（枚举带 enum=；Optional/float 显式注解）
└─ 含额外逻辑（缓存清理 / 子组件重建 / 钳制 / 回调 / 计算默认值 / 代理）
     → 手写 property（守卫 + 存储 + 失效；依赖字段 super 后初始化并注释）
```

> `reactive_attr` 完整参数表、`invalidates` 表与示例见
> [GUIDE_implementation_patterns.md §12](docs/GUIDE_implementation_patterns.md#12-property-定义模式)。

### 13. 浮层宿主（OverlayHost）与浮层组件

浮层模型：**一棵声明树 + `OverlayHost` 组件 + 有序命名层**（ADR 0004）。
浮层不是"栈里的特殊对象"，而是组件树中的真实节点；宿主只负责放置/层级/生命周期。

#### 13.1 目标模型

```
Window
└── OverlayHost                      # 唯一直接子组件（tight 窗口）
    ├── BaseLayer                    # 内容区（多子组件）
    ├── OverlayLayer "loading"
    ├── OverlayLayer "modal"
    ├── OverlayLayer "message"
    ├── OverlayLayer "notification"
    ├── OverlayLayer "popover"
    ├── OverlayLayer "tooltip"
    └── OverlayLayer "fullscreen"
```

- **z 序唯一来源**：条目插入序（`_records._entries`，底 → 顶）。新 adopt / `show()` /
  服务新增条目追加到栈顶（显示即置顶）；层名与层顺序不参与 z 序。
- **层是语义预设**：`layers=` 名单只决定默认 barrier / focus_trap 与布局容器归属；
  `DEFAULT_LAYERS` 顺序无 z 语义；`LAYER_ALIASES` 把 0.7 层名 `dropdown` / `fixed` /
  `sticky` 解析为规范层 `popover`（共享同一层与全部预设，不产生独立层）；
  换层不改变 z 序，调整顺序用 `to_front` / `to_back`（全局）。
- **约束**：host / layer tight 窗口；层内未锚定 child 收到 loose 窗口约束并定位 `(0,0)`；
  锚定 child 由 `OverlayPlacement` 解析（翻转/夹取/resize 跟随）。
- **命中三态**：按插入序反向；命中浮层组件 → 返回该组件；barrier 条目未命中 →
  `None`（不穿透）；其余未命中 → `BaseLayer`，再到 fallback。
- **焦点遮挡**：内容组件看所有可见 barrier 条目；条目内组件只看其上方条目的 barrier；
  `focus_trap` 条目（modal / loading / fullscreen 预设）把 Tab 限制在该条目及其上方条目内。
- **视觉组**：内容区 → `BASE_LAYER`；每个**可见**条目一个 token（条目根组件自身）；
  隐藏 / release 条目不声明 token（表面回收）。**嵌套宿主不是独立视觉组**：其内容与
  条目都随外层内容绘制，归因到外层条目根；嵌套宿主位于根内容区时归 `BASE_LAYER`。
  嵌套 `BaseLayer` 不截断归因（那是命中/遮挡语义，不是绘制归因语义）。
- **嵌套宿主**：`OverlayHost.of(component)` 沿 `logical_parent` 找最近宿主；内层浮层只在
  自身作用域绘制/命中。
- **浮层动画**：显隐/让位/淡入淡出只用绘制期属性；布局动画必须落在条目级布局根内
  （条目布局根 / 动画约定见 §8.7、ADR 0008）。

#### 13.2 公开 API

| API | 说明 |
|:---|:---|
| `window.overlay_host` | 宿主组件（唯一内容根）；可嵌套、可配置层 |
| `window.show_overlay(component, layer=..., placement=..., barrier=..., owner=..., dismiss_on_outside_click=..., consume_outside_press=...)` | 命令式采用，返回 `OverlayHandle` |
| `OverlayHost.adopt / release / dispose` | 统一动词：采用 / 隐藏保留层 / 摘层销毁（幂等） |
| `OverlayHandle` | `component` / `is_open` / `is_adopted` / `close`（release）/ `dispose` / `to_front` / `to_back` |
| `Overlay(child=..., layer=...)` | 声明式包装器（顶层 `tiny_gui.Overlay` 可用；`layer=None` 内联） |
| `OverlayComponent` | 浮层组件基类：显隐语义 + `default_layer`，不负责排序/布局/命中 |
| `window.overlays` | 活动浮层组件（插入序元组，底 → 顶） |
| `window.overlay_host.contains / layer_for / active_overlay_components` | 宿主查询（用户面；`window.overlays` 即 `active_overlay_components`）。条目/视觉组等调试查询为下划线内部方法 |
| `window.message / notification / loading / modal / modal_mask / drawer / fullscreen` | 窗口级服务（懒创建；跨页面） |

放置声明：

```python
class MyPanel(OverlayComponent):
    default_layer = "modal"        # 或构造参数 layer="modal"；None = 内联

panel = MyPanel()
page.add_child(panel)              # 声明在页面里（logical_parent=page）
panel.show()                       # 首次 show() 惰性 adopt

panel2 = Container(width=200, height=120)
handle = window.show_overlay(panel2, layer="popover", owner=page)
```

#### 13.3 生命周期契约

**动词表（一个概念一个动词）：**

| 层级 | 动词 | 语义 |
|:---|:---|:---|
| 组件 | `show()` / `hide()` / `open=` | 可见性（`OverlayComponent` 不提供 `close` / `toggle` / `is_open`） |
| 宿主/句柄 | `adopt` | 采用（建/复用层并挂载） |
| 宿主/句柄 | `release`（= `handle.close()`） | 出层并隐藏，实例与层保留 |
| 宿主/句柄 | `dispose`（= `handle.dispose()`） | 摘层 + 卸载（终态） |
| 状态 | `handle.is_open` / `handle.is_adopted` | 组件可见（含退出动画帧）/ 仍在宿主层内 |
| Message | `window.message.destroy(id 或 MessageItem)` / `destroy()` | 移除指定条目 / 清空全部（不是出层；视图不提供该策略方法） |

- **组件级 `hide()` ≠ 句柄级 `close()`**：前者只切可见性，条目仍在层内（`is_adopted=True`）；
  后者 release，出层但保留实例与层。
- **惰性采用**：`OverlayComponent` 挂载不建层；首次 `show()`（或显式 adopt）才采用；
  默认可见的容器型浮层（服务视图）在挂载时采用。
- **显示即置顶**：`show()` / 已采用条目重复 adopt / `Message.append_item` /
  `Notification.add_item` / `LoadingService.show` 把条目移到全局栈顶（已在栈顶零开销）；
  release 后再次 adopt 重新入栈顶。
- **采用即挂载**：adopt 在调用方 context 作用域内 `mount()`；已属于内容区/旧父组件的组件
  会被摘下改由层持有（不卸载）。
- **release ≠ 销毁**：release 只隐藏（`visible=False`）并出层，**实例与层保留**可复用。
- **销毁走 dispose**：出层并卸载层子树、从宿主移除；`dispose` 是**终态**
  （再次 adopt 抛 `RuntimeError`）。
- **owner 级联**：每个条目记录声明者（已有声明 > 采用前父组件 > 显式 owner > Window）；
  owner 卸载时 `dispose_owned_by(owner)` 级联销毁名下全部浮层（含 release 后的隐藏条目）。
- **窗口销毁统一卸载**：浮层是树子组件，`Window.unmount()` 由组件树统一卸载；
  `Window.close()` 清理宿主条目。不存在"扫描栈外组件"的兜底路径。
- **动态子组件自动挂载**：`add_child` / `insert_child` / `replace_child` 在父组件已挂载时
  自动挂载新子组件，浮层内重建子树无需手动 `mount()`。

#### 13.4 服务（window 级）

```python
window.message.success("保存成功")          # message（时长/上限策略）
window.notification.open(title="完成")       # notification（角落堆叠）
window.loading.show("加载中"); window.loading.hide()   # 引用计数，默认阻塞交互（blocking=False 穿透）
window.modal.confirm("确认删除？", on_ok=fn)            # modal 层完整确认框
window.modal.success("保存成功")                        # info/success/warning/error/create
window.modal_mask.show(child=panel)                     # 裸模态遮罩（关闭后自动销毁）
window.drawer.open(child=panel, placement="right")      # 抽屉（modal 层）
window.fullscreen.enter(child=player); window.fullscreen.exit()   # 单实例复用
```

- 服务是 **per-window** facade，不是全局单例；窗口销毁清理定时器/视图/层条目。
- 服务创建的条目就是宿主命名层里的普通组件，与自定义浮层共享插入序 z 序
  （后触发的服务条目在上，message / notification 可互相覆盖）。
- **三族返回/关闭契约**：条目族（`message` / `notification`）打开返回 id / 条目，
  关闭用 `destroy(...)` / `destroy()`；单例族（`loading` / `fullscreen`）打开返回服务 /
  组件，关闭用 `hide()` / `exit()`；一次性浮层族（`modal` / `modal_mask` / `drawer`）
  返回 `OverlayHandle`，关闭后延迟自动销毁。
- **Message / Notification 采用 service/view 分工**：服务持有队列 / 上限 / 自动关闭定时器
  策略；组件是纯视图（`Message.append_item` / `Notification.add_item` 只做低层增删，
  不调度定时器）。直接使用视图时需自行管理关闭时机。
- **时长与关闭回调**：`message` / `notification` 的 `duration` 单位为**秒**，`0` 表示
  不自动关闭；`message.open(..., on_close=...)` 与 `notification.open(...,
  on_close=...)` 在条目真正移除后回调一次。`window.message.destroy(id 或 MessageItem)`
  返回是否命中；无参数 `destroy()` 清空全部。
- 条目服务（`message` / `notification` / `loading`）固定窗口级，不提供 `owner`；
  页面级浮层用 `owner=page`；可复用组件内部**禁止**取窗口级服务（`window.message` 等）。
- **命令式浮层统一返回 `OverlayHandle`**：`window.modal.*`、`window.modal_mask.show`、
  `window.drawer.open` 均返回句柄；组件用 `handle.component`，关闭用 `handle.close()`
  或 `component.hide()`（均触发延迟自动销毁）。`window.fullscreen.enter` 返回
  `Fullscreen` 实例（单实例复用，`exit()` 不销毁）。

#### 13.5 禁止项

- 禁止业务代码调用旧栈/管理器 API（`content_stack` / `overlay_manager` /
  `push` / `pop` / `_overlay_layer_name` 自注册）；0.8 已删除。
- 禁止依赖层名 / 层顺序推导 z 序（层序不参与 z）：需要调整顺序用 `to_front` / `to_back`。
- 禁止在浮层内直接读 `get_root_window()` 做手工定位（用 `placement=`）。
- 禁止把服务当全局单例或在可复用组件内取 `window.<service>`。

> 基类模式、宿主表、生命周期契约全文见
> [GUIDE_overlay.md](docs/GUIDE_overlay.md) 与
> [GUIDE_implementation_patterns.md §13](docs/GUIDE_implementation_patterns.md#13-浮层宿主模型与生命周期)；
> 旧 → 新对照见 [MIGRATION_0.8.md](docs/MIGRATION_0.8.md)。

### 14. 数据节点类的 children 默认值规范

`MenuItem`、`TreeNode` 等数据节点类的 `children` 参数默认值应为 `None` 而非 `[]`：

- `None` 明确表示"未传入"，与"传入了空列表"语义不同；避免可变默认参数陷阱；`if item.children:` 对两者都是 falsy。

### 15. `convert_enum` 字符串转换规则

`convert_enum` 自动把字符串转为枚举值，匹配前统一规范化（小写、去 `_`/`-`），因此同一枚举值的大小写与分隔符写法都可用：

| 写法 | 示例（value=`topRight`） | 说明 |
|:---|:---|:---|
| 枚举值原样 | `"topRight"` | 直接匹配 value（AntD 风格 camelCase） |
| snake_case | `"top_right"` | 去分隔符后匹配 |
| kebab-case | `"top-right"` | 去分隔符后匹配 |
| 大写 | `"TOPRIGHT"` / `"TOP_RIGHT"` | 统一小写后匹配 |

组件内的枚举成员仍用 Python 大写命名（`NotificationPosition.TOP_RIGHT`），**不在组件中各写一套转换**。

### 16. 颜色转换工具方法

- 颜色转换统一用 `Color.from_hex()` / `Color.to_rgb()`，**禁止在组件中重复定义 `_hex_to_rgb`**。
- 主题 token（`theme_manager.current_theme.X`）**已是 `Color` 实例**，可直接使用；**禁止做 from_hex/to_rgb 往返**。

### 17. effective_xxx 属性优先级规范

当组件同时支持**枚举语义值**（`type`/`size`）和**具体值**（`color`/`height`/`font_size` 等）控制同一视觉属性时，必须遵循**具体值优先**，并通过 `effective_xxx` 只读 property 统一暴露最终值。

| 原则 | 说明 |
|:---|:---|
| **具体值优先** | 用户显式传入的具体值（`_xxx is not None`）优先于枚举派生值 |
| **effective_xxx 统一出口** | 布局/渲染只读 `effective_xxx`，不直接访问 `_xxx` 或枚举映射表 |
| **语义分离** | `type`/`size` 是意图，具体值是精确覆盖，`effective_xxx` 是最终结果 |
| **命名避免冲突** | 不得与基类 `width`/`height` 冲突 |

**优先级链**：具体值 → 组件覆盖（`components={"<组件>": {...}}`）→ `type`/`size` 档位 / 组件 schema 默认（`ui/_component_tokens.py` / `ui/_metrics.py`）→ 主题 Alias 默认值。

**规范：**

- 构造器具体值参数默认 `None`；私有存储把枚举值与具体值分开（`self._color` / `self._height` / `self._font_size`）。
- `effective_xxx` 封装解析逻辑（`control_metrics(self._size)` / `resolve_color(self._color, self._type, ...)`）。
- render/layout **只使用 `effective_xxx`**，禁止直接访问枚举映射或私有字段。
- 具体值 setter 变化时 `request_repaint()` 或 `request_layout()`；具体值 getter 返回 `Optional`，`effective_xxx` 返回确定类型。
- **禁止定义与基类同名的 `height`/`width` property**；需要用户可配置尺寸时用 `preferred_height` / `preferred_width` 或 `effective_xxx`。
- **`size` 三档**为 `ComponentSize.SMALL/MEDIUM/LARGE`（值 `small`/`medium`/`large`），默认档是 `MEDIUM`；不保留 `DEFAULT`。`type` 的 `default` 字面值（如 `ButtonType.DEFAULT`）与尺寸档位无关，不得混用。

> 完整示例（Tag 改造前后）与适用范围表见
> [GUIDE_implementation_patterns.md §17](docs/GUIDE_implementation_patterns.md#17-effective_xxx-完整示例)。

### 18. 坐标计算与渲染分离原则

**坐标计算在 layout 阶段完成；组件在局部 (0,0) 坐标系渲染，定位平移由框架 `paint()` 统一处理。**

- `offset_x/offset_y`：相对父组件的局部坐标，由 `set_bounds_internal()` 在 layout 中设置。
- `x/y`：窗口绝对坐标惰性缓存，由 `update_absolute_position()` 按需递归计算（仅 hit-test、弹层定位、事件坐标换算等场景消费）。
- **组件不覆写 `paint()`**，只覆写 `render()`；`paint()` 负责可见性检查、视口剔除、`save → translate(offset) → render → restore`。

**视口剔除与 `paint_bounds` 契约：**

- Window 每帧绘制前把可见区（逻辑像素）写入 `_paint_clip_size`；`paint()` 跳过**完全在窗口外**的**叶子组件**（64px 保守余量）。
- **只有叶子被剔除**：容器始终递归，子组件可能在父容器边界外绘制（Badge 角标、Stack 定位等）。
- **在布局矩形外绘制的组件必须重写 `paint_bounds()`** 返回保守边界（Shadow / Transform / Badge 等）；对子树施加绘制期变换的组件置 `_allows_subtree_culling = False`。
- 剔除只跳过绘制，不影响 `find_component_at` / `contains_point`。

**render 规范：**

- **叶子组件**：全部以局部 (0,0) 为原点绘制，禁止用 x/y 或自行 translate。
- **容器组件**：直接调用 `child.paint(context)`，不做坐标操作。
- **裁剪用局部坐标**：如 `context.clip_rect(0, 0, self.width, self.height)`。
- **`offset_x/offset_y` 只在 layout 中设置**：render 中不得修改。
- **效果组件**（Opacity/Transform/ClipRect 等）：自身不再 `save/translate(offset)/restore`（外层 paint 兜底）；ClipRect 使用 `save_clip()` / `clip_rect(0,0,w,h)` / `restore_clip()`。
- **效果组件必须同步覆写 `find_component_at()`**，保证视觉位置与点击区域一致（渲染变换与命中测试同源）；只覆写 `find_component_at`，`hit_test`（窗口坐标）保持基类；命中边界 = 效果组件自身尺寸。
- **滚动容器**：滚动偏移直接烤进子组件 offset（`set_bounds_internal(current_y - scroll_offset, ...)`），**不得新增 `get_child_offset()` 钩子**，也不得在 `find_component_at` 中重复减偏移。

**错误模式（严禁）：**

- 在 `render` 中自行 `save/translate(offset)/restore`（`paint()` 已处理，双重平移）。
- 用 `x/y`（绝对坐标）渲染。
- 在 `render` 中直接调用 `child.render(context)`（跳过 `paint()` 定位）。

**事件坐标与命中测试契约：**

- `MouseEvent.x/y`：窗口客户区坐标，仅用于 window 的 `find_component_at` 首调与弹层绝对定位。
- `event.local_x/local_y`：相对 current_target 的局部坐标，handler 内直接使用；**禁止**手写 `event.mouse.x - self.x`，**禁止**在 handler 中调用 `get_absolute_position()` 换算局部坐标（`Component.to_local_position()` 已删除）。
- 命中接口：`find_component_at(x,y)` / `contains_point(x,y)` 用相对当前组件的局部坐标；`hit_test(wx,wy)` 用窗口坐标。
- 测试直接调用 handler 时必须手动设置 `evt.current_target = comp`。

> 完整 render/hit-test 示例、错误模式与适用范围见
> [GUIDE_implementation_patterns.md §18](docs/GUIDE_implementation_patterns.md#18-坐标绘制与命中测试)。

### 19. 子组件布局完整性原则

**在 `layout()` 中布局子组件时，必须使用 `child.set_bounds_internal(x, y, w, h)` 设置完整位置和尺寸，严禁只设置 `child.offset_x` / `child.offset_y`。**

- `set_bounds_internal()` 同时设置 `offset_x/offset_y/width/height` 并递归更新绝对坐标；只设 offset 会让依赖父组件指定尺寸的组件（如 `Container`）以 0×0 渲染。
- 标准流程：创建子约束 → `child.layout(child_constraints)` → `child.set_bounds_internal(x, y, child_w, child_h)` → 更新自身尺寸 → 返回尺寸。
- **新增组件必须遵守：布局子组件 → `set_bounds_internal()`。**
- **唯一例外（虚拟滚动视口外条目）**：`ListView` / `GridView` 等虚拟滚动容器对**当前帧未布局的视口外条目**只更新主轴 `offset_x` / `offset_y`，尺寸沿用上一帧，避免为不可见条目调用 `layout()`。该例外不得用于视口内条目或需要重新测量的条目；条目进入视口后必须走标准 `layout()` → `set_bounds_internal()` 流程。
- 检查方法：搜索只设 offset 不设 bounds 的模式（`rg "_child\.offset_x = 0"` 等）。

> 正确/错误示例与已修复组件清单见
> [GUIDE_implementation_patterns.md §19](docs/GUIDE_implementation_patterns.md#19-子组件布局完整性)。

### 20. 模块依赖与导入源原则

框架按"核心层 < 主题层 < 平台层 < UI 层"组织代码。**严禁反向依赖**，且**统一资源必须从核心层导入**。

- **纯值类型**（`Rect` / `Color` / `Font` / `DEFAULT_FALLBACK_FAMILIES`）定义在 `core/graphics.py`，必须 `from ..core import ...`。
- **平台抽象接口**（`IGraphicsContext` / `IRenderer` / `Path`）定义在 `platform/rendering.py`，必须 `from ..platform.rendering import ...`。
- **浮层公开面**：`from tiny_gui.ui import Overlay, OverlayComponent, OverlayHandle, OverlayHost, OverlayPlacement, OverlaySide`；`window.overlay_host` 是宿主组件。条目记录（`ui/overlay/_records.py`）与旧栈/管理器 API 均为私有/已删除，业务代码不得导入。
- **强制机制**：`platform/rendering.py` 通过 `TYPE_CHECKING` 守卫引用值类型，运行时**不持有**这些名字；`from ..platform.rendering import Rect` 会抛 `ImportError`。

**禁止清单：**

- `core/` 模块 `from ..platform.rendering import ...`（反向依赖）。
- `theme/` 模块 `from ..platform.rendering import Color/Font/Rect`。
- 新代码 `from ..platform.rendering import Rect, Color, Font`。
- 在 `core/graphics.py` 中 `from ..platform import ...`（循环导入）。
- 导入已删除的浮层栈/管理器符号（`ContentStack` / `OverlayManager` / `content_stack`）。

**新增图形值类型**：定义在 `core/graphics.py` → 在 `core/__init__.py` 的 `__all__` 导出 → 在 `platform/rendering.py` 的 `TYPE_CHECKING` 块添加导入 → 更新文档。

> 依赖图、各层导入速查表见
> [GUIDE_implementation_patterns.md §20](docs/GUIDE_implementation_patterns.md#20-模块依赖与导入源)。

### 21. store 使用规范

**createStore（`core/store.py`）规则：**

1. **store 不是 getter**（`is_reactive(store)` 为 False）。`Text(text=store.x)` 是构造时快照；响应式展示用 memo：`Text(text=create_memo(lambda: store.x.y))`。
2. **禁止用不可变更新 + `set_store` 混写**同一份数据；除 reconcile 场景外优先就地更新（路径级通知）。
3. **`For` 集成**：`For(each=store_list, key=..., builder=...)` 直接支持 store 列表；行内字段突变不重建行，细粒度更新由 builder 内 memo 承担。
4. **整体替换产生新代理身份**：`todos[0] = {...}` 重建该行；字段突变保持身份。
5. **`unwrap` 不产生订阅/通知**，禁止把 `unwrap` 结果传回组件属性充当响应式数据。
6. **主线程独占**：store 读写含主线程断言；后台线程写值须经 `run_in_background` 回主线程。

**ErrorBoundary**：捕获子树 effect 异常与 builder 构造异常，`reset()` 恢复；**不捕获用户事件回调异常**。

> 用法示例见 [GUIDE_implementation_patterns.md §21](docs/GUIDE_implementation_patterns.md#21-store-使用规范)。

### 22. `on` 双语义与事件注册

框架存在两个同名 `on`，用途完全不同：

| 名称 | 位置 | 签名 | 用途 |
|:---|:---|:---|:---|
| 模块函数 `on` | `core/reactive.py` | `on(deps, fn, *, defer=False)` | 响应式依赖包装：收窄 effect 依赖 + 新旧值回调 |
| 组件方法 `Component.on` | `ui/core.py` | `on(event_type, callback, *, capture=False)` | DOM 事件注册（三阶段事件流） |

**规则：**

1. **事件注册**优先用构造参数（`on_click=`、`on_change=` 等）或 `component.on(EventType.X, cb)`；捕获阶段拦截用 `capture=True`。
2. **便捷事件回调统一接收原生 `Event`**：`on_click(event)` / `on_focus(event)` / `on_blur(event)` / `on_hover_enter(event)` 等由基类统一注册转发；业务回调（`on_change` 等）载荷由各组件定义（值是值，不回传 DOM 式 event.target.value）。
3. **所有回调可更新**：构造时可为 `None`，运行期赋值、替换、再置 `None` 均生效；内部只在触发时读取当前属性，不得缓存旧函数。未识别的 `on_*` 参数在公开边界必须报错（走 `**kwargs` 校验的组件抛 `ValueError`；不接受 `**kwargs` 的组件由 Python 抛 `TypeError`），不得静默忽略。
4. **响应式监听**用模块函数 `on()`：`self.create_effect(on(count, self._on_count_changed, defer=True))`。
5. 两者互不影响；文档/注释中必须写清指代哪一个。
6. 事件回调中的异常**不**被 `ErrorBoundary` 捕获（与 Solid 一致），需业务自行处理。

### 23. Context 注入与 create_selector 规范

**Context（`core/context.py` + `ui/control_flow/provider.py`）规则：**

1. **调用契约**：`use_context` 只在 setup 阶段调用——类组件 `on_mount` 内 / 控制流 builder 内；返回值一次性捕获。render / 事件回调等作用域外调用返回 `default`（显式契约，不做 owner 链回退猜测）。
2. **响应式 value**：`value` 传 Signal getter 会被属性绑定解析为当时纯值，已捕获的消费方不自动更新；需要细粒度响应时把 store 代理 / 含 getter 的容器放进值里（`value=store` / `value={"sig": getter}`），消费侧在 memo 中读取。
3. **作用域机制**：基于「挂载遍历 + builder 执行期作用域链」（`Component._context_node` / `_run_builder` / `_mount_child`），不依赖 owner 链。新增控制流/动态挂载组件时必须走 `_run_builder` / `_mount_child`。
4. **嵌套**：沿链查找最近 Provider，内层覆盖外层；`Provider` 是控制流组件（单 child builder、布局透传）。

**create_selector（`core/selector.py`）规则：**

1. 列表选中态（Menu 高亮、Tabs 激活、表格行选中）优先用 `create_selector`，**禁止把选中项做成「全表 memo / 全表重跑」**。
2. `source` 直接产出 key；`key_of(item)` 是 **key 提取器**（返回可哈希 key，对齐 dict 语义），不是比较器；key 不可哈希抛 `TypeError`。
3. `None` = 未选中任何 key；返回谓词在 tracking scope 内只订阅该 key 的布尔节点（O(1) 更新）；无 owner 场景用 `selector.dispose()` 清理。

> 示例见 [GUIDE_implementation_patterns.md §23](docs/GUIDE_implementation_patterns.md#23-context-与-create_selector)。

### 24. 多窗口与 App 运行时

**所有权规则（0.10+，ADR 0007）：**

1. **循环上提**：`App` 独占唯一 `EventLoop` 与线程级 `IMessageLoop`。`Window` 不得创建/启动/停止进程循环；`Window.close()` 只注销与清理自身。
2. **单 UI 线程**：所有窗口在同一线程创建、布局、绘制、收发事件；跨线程统一 `event_loop.post_event`。
3. **窗口注册表**：`App.create_window()` 默认立即 `open()`；`Window.open()` 建平台窗口 + mount + on_ready + show + 登记；`Window.run()` 是单窗口兼容入口（隐式 App，不弃用）。
4. **退出策略**：默认最后窗口关闭退出；托盘/后台应用 `App(quit_on_last_window_closed=False)` + 显式 `app.quit()`。`shutdown_system()` 由 App 退出路径调用一次。运行中 `App.close_all()` 与逐个关闭窗口语义一致（同样触发退出策略）。
5. **单活动 App**：一个进程/线程只允许一个未 `shutdown` 的 `App`；构造第二个抛 `RuntimeError`。shutdown 后的 `create_window` / `attach_window` / `bind_tray` / `show_tray` / `hide_tray` 均拒绝调用。
6. **组件归属**：`Component.get_root_window()` 只走 mount 缓存 + `parent` / `logical_parent` 链；未挂载返回 `None`。禁止读取 active/current window 全局。
7. **active window**：`get_active_window()` 只服务应用级命令（托盘恢复、未声明归属的命令式浮层）；不得用于组件归属。窗口关闭后 active 按 MRU 选择下一个存活窗口（不是最后注册窗口）。
8. **兼容 API**：0.10 已删除 `get_current_window()` / `set_current_window()`；迁移见 [MIGRATION_0.10.md](docs/MIGRATION_0.10.md)。
9. **跨窗口 reparent**：已挂载组件跨窗口 `add_child` / `insert_child` 抛 `ValueError`，需卸载后重建。
10. **资源所有权**：renderer 默认归 Window（注入归调用方）；close 顺序 `cleanup(hwnd)` → 平台窗口销毁 → 自有 renderer `shutdown()`；D2D 工厂引用计数、DComp 设备链/system 由 App 退出统一释放。
11. **托盘**：应用级单图标（`App.bind_tray()`）；`Window.bind_tray()` 复用同一图标；多窗口菜单默认按插入序恢复窗口；`bind_tray(show=False)` 后用 `show_tray()` / `hide_tray()` 控制图标，激活最小化窗口先 `restore()`。
12. **窗口位置**：`App.create_window(x=..., y=...)` 指定初始位置；未指定按级联策略放置（30px 步长）。

**测试约定**：headless 多窗口用 `App(message_loop=HeadlessMessageLoop())` + `App.create_window(open=False)` + `HeadlessRunner` + `App.attach_window()`；用 `pump_once()` / `pump_frame()` 步进，不对 headless 调 `App.run()`。

---

## 开发规范检查清单

> 每项的详细规则与 ✅/❌ 示例见对应章节；此处仅列关键词供快速核对。

| 类别 | 检查项 | 详见 |
|:-----|:-------|:-----|
| 平台无关性 | 无平台特定导入；通过抽象接口访问平台功能；用 `request_repaint()` | §7 |
| 职责分离 | 组件计算对齐和位置，渲染器只负责绘制 | §1 |
| 逻辑像素 | 所有坐标/尺寸使用浮点数，不在组件中做 DPI 转换 | §2 |
| 设计令牌 | 颜色/字体/间距通过 `theme_manager.current_theme` 获取，无硬编码值 | §6 |
| 组件自治 | 组件自管理定时器和事件，Window 不依赖组件具体实现 | §3 |
| 核心能力优先 | 动画用 AnimationController/AnimatedProps（连续值），定时用 timer_manager（定时点）；禁止 `time.time()` 手工插值 / 16ms interval 充当帧循环 / `threading.Timer` | §8.4 |
| 动画逐帧失效 | 直接 `Animatable` 的 `on_animation_frame`（或动画 listener）必须调用 `request_repaint()` 标脏所在视觉组 | §8.5 |
| 时间单位 | UI 公开参数用秒（无后缀、docstring 标注）；TimerManager/平台用毫秒（`_ms`）；调度边界显式 ×1000 | §8.6 |
| 浮层动画 | 显隐/堆叠让位/淡入淡出只用绘制期属性，动画帧禁 `request_layout()`；布局动画必须落在条目级布局根（ADR 0008） | §8.7 |
| 鼠标坐标 | 用 `get_absolute_position()` 计算本地坐标；**禁止修改 `event.mouse`** | §9 |
| Enum 枚举 | 参数用 `Union[Enum, str]`，内部用 `convert_enum()` 转换，比较用枚举；`size` 三档为 `small`/`medium`/`large` | §15、§17 |
| 禁用状态 | 公开参数是 `disabled=False`（基类唯一状态源），`enabled` 只读取反；子类不另建禁用字段 | §10 |
| 事件回调 | 便捷事件回调统一接收原生 `Event`；业务 `on_change` 载荷是值；未识别 `on_*` 参数报错 | §22 |
| 回调可更新 | 回调可构造时为 None、运行期赋值/替换/置 None；内部读取当前值，不缓存旧函数 | §10、§22 |
| 参数三层分类 | `super().__init__(**kwargs)` 不传业务参数；`disabled` 用基类属性；样式默认 `None` | §10 |
| 表单绑定值命名 | 值绑定统一 `value`，布尔勾选态统一 `checked`，展示文本用 `text`；语义子集参数用自描述名（`target_keys`/`percent`/`count`/`data_source`） | §10 |
| 属性赋值 | 声明式属性直接赋值；手写 property 的依赖字段 super 后初始化（禁 super 前置）；有依赖/条件判断/内建同名的参数直接赋值私有字段 | §11 |
| Property 定义 | 机械样板属性用 `reactive_attr`（枚举带 `enum=`、Optional/float 显式注解）；含额外逻辑保留手写 property | §12 |
| 尺寸参数命名 | 用户可配置尺寸用 `preferred_width` / `preferred_height` 或专用名（如 `Modal(panel_width=...)`），禁止与基类 `width`/`height` 同名 | §11、§17 |
| 颜色转换 | 用 `Color.from_hex()` / `Color.to_rgb()`，禁止重复定义 `_hex_to_rgb` | §16 |
| 子组件布局 | `layout()` 中必须用 `child.set_bounds_internal(x, y, w, h)`，禁止只设 `offset_x`/`offset_y`（虚拟滚动视口外未布局条目例外，见 §19） | §19 |
| effective_xxx | 枚举+具体值双通道属性用 `effective_xxx` 统一出口；具体值优先；render/layout 只读 effective_xxx | §17 |
| 数据节点类 | `children` 默认 `None`，不是 `[]` | §14 |
| 反馈组件 visible | 重写 `visible` property 代理内部状态；`request_layout` 已有 `_is_mounted` 守卫，无需 `hasattr` 检查 | §13 |
| 窗口内容 | 基础内容走 `add_child`/`insert_child`/`replace_child`（落在 `BaseLayer`，无条目）；浮层用 `default_layer` / `layer=` / `Overlay` / `Window.show_overlay()`；z 序 = 条目插入序（后显示者在上），层只提供预设 | §13 |
| 浮层服务 | 全局反馈用 `window.message` / `notification` / `loading` / `modal` / `modal_mask` / `drawer`；页面级浮层传 `owner=page`；可复用组件内禁止取窗口级服务 | §13 |
| 多窗口归属 | 组件归属只走 mount 缓存 + 父链；禁止 active/current window 全局；跨窗口 reparent 报错 | §24 |
| 导入源 | 值类型（`Rect`/`Color`/`Font`）必须从 `core` 导入；平台接口（`IGraphicsContext`）从 `platform.rendering` 导入 | §20 |
| 视口剔除 | 布局矩形外绘制的组件（角标/阴影/光晕等）必须重写 `paint_bounds()` 声明溢出；对子树施加绘制期变换的组件置 `_allows_subtree_culling = False` | §18 |
| 语义色纪律 | 语义色只表达状态与意图：主操作唯一（其余 default）、红色仅破坏性操作、同级指标统一字号颜色、禁止装饰性多色 | §6 |
| 排版令牌 | 字号只用 5-6 档（禁 11px 等一次性字号）；多行文本行高用 `Text(line_height=...)` / `line_height_*` 令牌；深色表面用 `bg_code` | §6 |
| 紧凑主题 | 尺寸/字号只走 `theme.height_*` / `font_size_*` / `_metrics.py`；`SeedTokens(compact=True)` 切换后组件自动收缩；禁硬编码尺寸 | §6 |
| Context 注入 | `use_context` 仅 setup 阶段调用；响应式值放 store/容器；builder 与子组件挂载走 `_run_builder`/`_mount_child` | §23 |
| 列表选中态 | 用 `create_selector`（key 提取器 + 可哈希），禁止全表 memo / 全表重跑 | §23 |
| 示例冒烟 | 新增/删除 `examples/**/demo_*.py` 必须同步 `tests/example_smoke/demo_manifest.py`；窗口型演示提供 `create_demo_window()` / `create_app()`；演示 `print` 字面量须 GBK 可编码 | §测试原则 |

---

## 常见陷阱速查

> 详细说明见对应章节；✅/❌ 示例见 [GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md)。

| 陷阱 | 关键词 | 详见 |
|:-----|:-------|:-----|
| 坐标系不匹配 | `self.offset_x/offset_y` 是相对坐标，`event.mouse.x/y` 是窗口坐标，必须用 `get_absolute_position()` | §9 |
| 硬编码颜色 | 禁止 `Color.from_rgb(64, 158, 255)`，用 `theme_manager.current_theme` | §6、§16 |
| 平台相关代码 | 禁止 `import ctypes` 直接调用系统 API，用 `request_repaint()` | §7 |
| 手写动画/定时 | "连续值变化"用动画系统，"定时点"用 timer_manager；禁止 `time.time()` 手工插值、16ms interval 当帧循环、`threading.Timer` | §8.4 |
| 动画帧不标脏 | 直接 `Animatable` 只改内部状态不调 `request_repaint()`：分层渲染下所在层永远干净 → 视觉冻结 | §8.5 |
| 浮层动画整窗重排 | 显隐/让位/淡入淡出动画帧调用 `request_layout()`：整窗布局 + 全层重绘；应改用绘制期属性，布局动画落在条目级布局根 | §8.7 |
| 对无 property/descriptor 属性赋值 | 直接赋值创建实例属性而非触发 setter → 后续 property 访问失败 | §11 |
| 内建同名参数赋值 | `max`/`min`/`type` 覆盖 Python 内建函数 → `NameError` | §11 |
| super 前置字段初始化 | 手写 property 的依赖字段应在 super 后、setter 前初始化；唯一例外是基类 kwargs 循环触发 setter（必须注释说明） | §11 |
| 初始化阶段 request_repaint | `_root_window` 未初始化时调用 → `AttributeError` | §13 |
| 重复定义 _hex_to_rgb | 使用 `Color.from_hex()` / `Color.to_rgb()` | §16 |
| render 中直接访问枚举映射 | 应使用 `effective_xxx` 统一出口，具体值优先 | §17 |
| 具体值 property 与基类冲突 | `height`/`width` 与基类 `Component` 属性冲突，应使用 `effective_height`/`effective_width` | §17 |
| render 中用 self.offset_x/offset_y 累加定位子组件 | render 不计算坐标或平移，统一用局部坐标 (0,0)，定位由 `paint()` 完成，容器直接调 `child.paint()` | §18 |
| 值类型从 platform.rendering 导入 | `Rect`/`Color`/`Font` 必须从 `core` 导入；`platform.rendering` 运行时 `ImportError` | §20 |
| 手工浮层入栈 | 禁止 `content_stack.push/pop`、`_overlay_layer_name`、`overlay_manager`；用 `layer=` / `adopt/release/dispose` / `show_overlay` | §13 |
| 依赖层名推导 z 序 | 层序不参与 z；z 序 = 条目插入序，调整顺序用 `to_front` / `to_back` | §13 |
| 服务当全局单例 | `window.message` 等是 per-window；可复用组件内禁止取 `window.<service>` | §13 |
| 组件归属读全局窗口 | `get_current_window` 已删除；组件必须走 `get_root_window()` 树解析 | §24 |

---

## Enum 使用规范

所有 UI 组件的枚举统一存放在 `tiny_gui.ui.enums`，通过 `tiny_gui.ui` 对外 re-export；枚举与设计令牌（`theme_manager`）分离，互不依赖。

**统一导入路径：**

```python
from tiny_gui.ui.enums import ComponentSize, DividerOrientation, ButtonType
from tiny_gui.ui import ComponentSize, DividerOrientation, ButtonType   # 已 re-export

# ❌ 已移除：from tiny_gui.theme import ComponentType
# ❌ 已移除：from tiny_gui.theme.tokens import ComponentSize
# ❌ 已移除（0.11）：DividerDirection / DialogType / DrawerDirection / StepsDirection 别名
```

**重名组件**：顶层 `tiny_gui.Switch` 是**表单开关**（与 `tiny_gui.ui.Switch` 相同）；
控制流 `Switch` 只从 `tiny_gui.ui.control_flow` 导入；`Match` 与 `Switch` 成对从该子包导入，
顶层不导出（0.17 起）。

**使用方式：** 组件接受 `Union[Enum, str]`，既支持直接传 Enum（类型安全、IDE 补全），也支持字符串（自动转换）；**避免拼写错误的字符串**。

**内部存储：** 组件内部统一用枚举比较（如 `self._type == ButtonType.PRIMARY`），**不得用字符串比较**。

**状态枚举按领域拆分（0.11）：** 不再用一个 `ComponentType` 兼表所有语义，组件公开参数使用各自领域枚举：
`ButtonType` / `ButtonVariant` / `ButtonColor` / `ButtonShape`、`TagVariant`、`TextType`、`AlertType`、`ProgressType`、`InputVariant`、`ModalType`、`MessageType`、`NotificationType`、`ConsoleType`、`AvatarShape`、`DividerOrientation` / `DividerVariant` / `DividerTitlePlacement`、`DrawerPlacement`、`StepsOrientation`、`NotificationPosition`、`SortOrder`。
`ComponentType` 已无组件使用（0.16 起 `Console` 改用 `ConsoleType`），不得用于新组件参数。枚举成员全部对应已实现能力，不预留未实现取值（如 `MenuMode` 只有 `horizontal`/`inline`，`TriggerMode` 只有 `click`/`hover`/`focus`）。

**扩展新枚举：**

1. 在 `src/tiny_gui/ui/enums.py` 添加 `Enum` 类。
2. 组件通过 `from ..enums import 新枚举` 引用。
3. 参数签名标注 `Union[新枚举, str]`，默认值为枚举常量。
4. 构造器和 setter 用 `self.convert_enum()` 统一转换。
5. 在 `src/tiny_gui/ui/__init__.py` 的 imports 和 `__all__` 中导出。

**尺寸与语义色解析：**

- 尺寸映射统一在 `ui/_metrics.py`（`control_metrics` / `text_metrics` / `tag_metrics` 等，按当前 `Theme` 实例缓存）；组件**不得**维护私有 `_SIZE_CONFIG`。
- 组件颜色统一在 `ui/_component_tokens.py`（`button_colors(theme, color, variant, custom_color)` / `tag_colors(...)` / `alert_colors(...)` 等 resolver）；`ui/_semantic_colors.py` 只负责基色 / 类型 / 自定义色变体解析（`resolve_color` / `type_token` / `make_variants`，接受枚举或字符串）。组件**不得**维护 `_TYPE_PREFIX`、`枚举 → 颜色` 映射表，也不得直接读取 Map token。
- `size` 生效优先级：具体值参数 → 组件覆盖 → `size` 档位 / 组件 schema 默认（`control_metrics` / `tag_metrics` / 标量 metrics）。
- 具体值参数与基类冲突时用 `preferred_height` 通道，**禁止**定义 `height` property。
- Radio / Checkbox 继承链：自身 size > Group 组级 size > MEDIUM 档；具体值仍优先于档位。
- 已接入 `size` 的组件：Button、Input、Select、Tag、Text、Checkbox/CheckboxGroup、Radio/RadioGroup、Switch、Slider、Rate、Progress、Avatar、Tabs、Pagination、DatePicker/TimePicker。

> 全部枚举一览、控件三档映射值、token 家族与 `metrics` 函数表见
> [GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md#enum-全量与尺寸语义色解析)。

---

## 响应式组件内部实现规范

### 属性 setter 中的缓存清理

响应式属性更新时，property setter 负责清理缓存并触发重绘/重布局。由于 `_wrap_property_setter` 的包装机制，setter 只需处理业务逻辑（缓存清理 + `request_repaint`/`request_layout`），无需关心值来自信号还是静态赋值。

**规则：**

- setter 中必须检查值是否变化（`if self._xxx != value`），避免不必要的重绘。
- setter 中必须调用 `request_repaint()` 或 `request_layout()`，确保视觉更新。
- 缓存清理（如 `_measured_size = None`）应在 setter 中完成，而非单独的钩子方法。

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

---

## 测试原则

**核心原则：所有测试必须通过 `uv run pytest` 执行，禁止使用全局安装的 `pytest`。**

- **使用 `uv run pytest`**：通过 `uv run` 在项目虚拟环境中运行，确保依赖版本与 `pyproject.toml` / `uv.lock` 一致。
- **禁止 `pytest`**：直接调用全局 pytest 可能使用错误依赖版本，结果不可复现。
- **禁止 `python -m pytest`**：可能使用非项目虚拟环境的 Python 解释器。

```bash
# ✅ 正确
uv run pytest
uv run pytest tests/ui/display/test_button.py
uv run pytest tests/ -v

# ❌ 错误
pytest
python -m pytest
```

**原因**：依赖隔离（`uv.lock` 锁定版本）、可复现性（所有人相同依赖）、一致性（与 CI 相同）。

---

## 本地质量门禁

**每次改动后、提交前必须执行以下三条命令，全部通过才算完成。** 三者任一失败都应修复后再继续。

```bash
# 1. lint
uv run ruff check src tests examples

# 2. 类型检查
uv run mypy src

# 3. 测试（headless 默认）
uv run pytest
```

**门禁状态：**

| 检查项 | 当前基线 | 说明 |
|:---|:---|:---|
| `ruff check src tests examples` | 0 错误 | 历史错误已清零，新增错误必须修复 |
| `mypy src` | 0 错误（256 文件） | platform 非渲染模块已全部纳入检查；仅 D2D/DComp 渲染器实现保留 override 基线；`virtual_table` 已摘除 override（T5.2） |
| `pytest` | 8151 passed, 23 skipped（约 79s） | headless 默认（2026-11-18，含示例冒烟矩阵、帧契约 conformance 与 `test_antd_api_surface(_015).py`）；`windows_gui` 真实后端 12 用例需 `--windows-gui` 或 `TINY_GUI_REAL_WINDOW_TESTS=1` |

**示例冒烟（E9 起纳入 pytest）：**

- `tests/example_smoke/` 覆盖 `examples/**/demo_*.py`：101 个模块导入、95 个窗口型演示 headless 构建、94 个演示逐按钮点击（`demo_click_smoke` 标记）。
- 新增/删除演示必须同步 `tests/example_smoke/demo_manifest.py`（`test_manifest_covers_every_demo_file` 会校验清单与磁盘一致）。
- 窗口型演示需提供 `create_demo_window()`（或 `create_app()`）返回 `Window`，不得只在 `main()` 中内联构造。
- 按钮点击会打开真实系统对话框的演示（如 `demo_shortcuts`）不参与点击 smoke，需登记到 `CLICK_EXCLUDED_DEMOS`。
- 点击 smoke 较慢，可用 `-m "not demo_click_smoke"` 跳过。

**修复建议顺序：**

1. `uv run ruff check src tests examples --fix` 自动修复可修复项。
2. `uv run mypy src` 查看剩余类型错误，按文件逐个修复。
3. `uv run pytest` 全量回归，确保修复未破坏行为。

---

## 日志使用规范

**核心原则：所有日志输出必须通过 `tiny_gui.core.logger` 提供的统一 `logger` 实例，禁止 `print`、`logging.getLogger(__name__)` 或自建日志器。**

- **统一导入**：从 `core.logger` 导入 `logger`，按模块层级使用正确相对导入。
- **禁止 `print`**：调试输出、错误提示、运行时信息一律走 `logger`。
- **禁止自建 logger**：不得调用 `logging.getLogger()` / `logging.basicConfig()` 自行配置。
- **禁止 `logging.warning/info/error` 等模块级函数**：会使用 root logger，绕过统一配置。

**日志级别：**

| 级别 | 适用场景 |
|:---|:---|
| `logger.debug` | 详细调试信息，仅开发时关心 |
| `logger.info` | 关键流程节点，正常运行时可选关注 |
| `logger.warning` | 可恢复的异常、降级行为、不推荐用法 |
| `logger.error` | 影响功能的错误，但程序继续运行 |
| `logger.exception` | 捕获异常时记录（自动附堆栈），在 `except` 块中使用 |

**原因**：统一配置（避免各模块自行配置导致输出混乱）、可控性（一处调整全局级别/目标）、一致性（统一格式 `[tiny_gui] LEVEL: message`）、可定位（`print` 无法按级别过滤/关闭/定位来源）。

> 各层导入路径表与示例见
> [GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md#日志使用示例)。

---

## 文档索引

| 文档 | 内容 |
|:---|:---|
| [README.md](README.md) | 使用指南、组件库、快速开始 |
| [docs/GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md) | 从本文移出的代码示例、实现细节、对照表 |
| [docs/GUIDE_rendering.md](docs/GUIDE_rendering.md) | 渲染管线、D2D/DComp、帧调度、设备丢失恢复 |
| [docs/GUIDE_layout.md](docs/GUIDE_layout.md) | 布局指南：Flutter 约束协议（BoxConstraints / 单次布局 / Row / Column） |
| [docs/GUIDE_animation.md](docs/GUIDE_animation.md) | 动画系统与逐帧失效义务 |
| [docs/GUIDE_event.md](docs/GUIDE_event.md) | 事件处理与三阶段事件流 |
| [docs/GUIDE_event_priority.md](docs/GUIDE_event_priority.md) | 事件循环与帧调度 |
| [docs/GUIDE_overlay.md](docs/GUIDE_overlay.md) | 浮层（命名层 / 句柄 / 服务 / 内部模型）完整指南 |
| [docs/MIGRATION_0.8.md](docs/MIGRATION_0.8.md) | 0.7 → 0.8 破坏性变更与迁移对照 |
| [docs/MIGRATION_0.9.md](docs/MIGRATION_0.9.md) | 0.8 → 0.9 主题 token 四层模型与 AntD v6 迁移 |
| [docs/MIGRATION_0.10.md](docs/MIGRATION_0.10.md) | 0.9 → 0.10 App 多窗口运行时与 current_window 删除 |
| [docs/MIGRATION_0.12.md](docs/MIGRATION_0.12.md) | 0.11 → 0.12 布局词汇收敛（Row/Column → HBox/VBox、Row/Col 栅格） |
| [docs/MIGRATION_0.13.md](docs/MIGRATION_0.13.md) | 0.12 → 0.13 AntD 6 公共 API 收口（A1–A10 / B1–B9） |
| [docs/MIGRATION_0.14.md](docs/MIGRATION_0.14.md) | 0.13 → 0.14 布局词汇恢复 Flutter 语义（Row/Column，删除 AntD 栅格 / 布局） |
| [docs/MIGRATION_0.16.md](docs/MIGRATION_0.16.md) | 0.15 → 0.16 选择器对齐 antd，DateTimePicker 并入 DatePicker(show_time=True) |
| [docs/MIGRATION_0.17.md](docs/MIGRATION_0.17.md) | 0.16 → 0.17 移除顶层 Match，控制流 Switch/Match 成对从 control_flow 导入 |
| [docs/adr/README.md](docs/adr/README.md) | 架构决策记录（ADR）索引与状态 |
| [docs/GUIDE_reactive.md](docs/GUIDE_reactive.md) | 响应式系统教程 |
| [docs/GUIDE_lifecycle.md](docs/GUIDE_lifecycle.md) | 组件生命周期 |
| [docs/GUIDE_router.md](docs/GUIDE_router.md) | 路由系统 |
| [docs/GUIDE_control_flow.md](docs/GUIDE_control_flow.md) | 控制流组件（Show / For / Switch / Match / Index / Provider） |
| [docs/GUIDE_cursor.md](docs/GUIDE_cursor.md) | 鼠标光标与命中 |
| [docs/GUIDE_windows_gdi_emoji.md](docs/GUIDE_windows_gdi_emoji.md) | Windows GDI emoji 渲染说明 |
| [docs/GUIDE_solid_style.md](docs/GUIDE_solid_style.md) | Solid 风格用法 |
| [docs/CHEATSHEET_*.md](docs/) | 速查表 |
| [docs/adr/](docs/adr/) | 架构决策记录（ADR 0003 渲染接口 / 0004 浮层宿主 / 0005 条目插入序 / 0006 主题 token 四层模型 / 0007 App 多窗口运行时） |

---

**最后校验：** 2026-11-18（tiny_gui 0.17.0；移除顶层 Match，控制流 Switch/Match 成对从 `tiny_gui.ui.control_flow` 导入；DatePicker / TimePicker 对齐 antd + DateTimePicker 合并；帧时钟抽到 `core/frame_clock.py`（`FrameClock` + `wait_vsync` 钩子）与帧交付改走 `event_loop.post_event`；Notification/Message 动画对齐 antd 0.3s；质量门禁 8151 passed / 23 skipped）
