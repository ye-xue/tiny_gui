# Tiny GUI 开发要求

> 最后校验：2026-11-23（tiny_gui 0.17.0；AGENTS 重构：完整检查清单/陷阱/Enum 全量下沉 docs，
> 本文只保留不可协商的架构契约与禁则；示例与实现细节见文末「文档索引」）
> 规则与代码冲突时以代码为准，并回来修正本文。
> 文档叙事：用户叙事只用「内容 / 浮层 / 层 / 服务」；`OverlayHost` 等宿主概念只出现在架构 /
> 高级章节（AGENTS、ADR、GUIDE_overlay 的「高级」「内部模型」）；review 用
> `grep -n OverlayHost README.md docs/GUIDE_overlay.md` 逐条核对归属章节。

## 0. 任务路由（先看这里）

| 我要… | 先读 | 配套文档 |
|:---|:---|:---|
| 写 / 改一个组件 | §5 §6 §10–§12 §17–§19 + 组件红线 12 条 | [CHECKLIST_component.md](docs/CHECKLIST_component.md) |
| 改布局 / 尺寸 | §5 §19 | [GUIDE_layout.md](docs/GUIDE_layout.md) |
| 改主题 / 颜色 / 尺寸令牌 | §6 §17 | [GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md) §6 |
| 改事件 / 命中 / 光标 | §9 §18 | [GUIDE_event.md](docs/GUIDE_event.md) |
| 加浮层 / 弹窗 / 服务 | §13 | [GUIDE_overlay.md](docs/GUIDE_overlay.md) |
| 加动画 | §8 | [GUIDE_animation.md](docs/GUIDE_animation.md) |
| 改平台 / 渲染后端 | §7 | [GUIDE_rendering.md](docs/GUIDE_rendering.md) + [ADR 0003](docs/adr/0003-renderer-interface.md) |
| 多窗口 / App / 托盘 | §24 | [GUIDE_lifecycle.md](docs/GUIDE_lifecycle.md) |
| 响应式 / store / context | §4 §21 §23 | [GUIDE_reactive.md](docs/GUIDE_reactive.md) |
| 交付 / 提交前 | 「交付与质量门禁」 | [CHECKLIST_component.md](docs/CHECKLIST_component.md) §3 |

## 0.1 组件红线 12 条（违反即返工）

1. 布局只走 `layout(constraints)`，出口 `constraints.constrain()`；子组件必须 `layout()` → `set_bounds_internal(x, y, w, h)`（§5 / §19）。
2. 渲染用局部 (0,0) 坐标；绘制范围超出布局矩形必须重写 `paint_bounds()`（§18）。
3. 视觉矩形与命中矩形分离（`_icon_rect()` / `_hit_rect()`）；命中前先做区域守卫，负局部坐标不得 `int()` 截断（§18）。
4. 颜色 / 字号 / 间距 / 圆角只读主题 token 或 `ui/_metrics.py`，禁止硬编码（§6 / §17）。
5. 枚举参数 `Union[Enum, str]` + `convert_enum`；内部只比枚举，不预留未实现成员（§15）。
6. 样式 / 尺寸参数默认 `None`，经 `effective_xxx` 统一出口，具体值优先（§17）。
7. 所有构造参数都有 property；机械样板用 `reactive_attr`（§11 / §12）。
8. 便捷事件回调接收原生 `Event`；容器悬停 / 移出用目标阶段监听——`capture=True` 会收到子组件 LEAVE（§9.2 / §22）。
9. 沿 `logical_parent` 冒泡的面板事件先判 `event.target is not self`（§9.4）。
10. 动画用核心设施；直接 `Animatable` 每帧 `request_repaint()`；浮层显隐只用绘制期属性（§8.4 / §8.5 / §8.7）。
11. 包装 / 效果组件布局透明代理：父约束原样下传，自身尺寸取子组件 `layout()` 返回值（§8.3）。
12. `disabled` 只禁交互，不覆盖语义色（§6 / §10）。

---

## 架构原则

### 1. 分层架构与职责分离

系统严格划分为三层，各层通过明确接口交互；**严禁反向依赖与跨层业务逻辑**。

| 层级 | 职责 | 示例模块 |
| :--- | :--- | :--- |
| **平台层 (Platform)** | **翻译与转发**：调用 OS API，把底层消息转为统一 `Event` 分发给 `Window`；**严禁任何 UI 业务逻辑**。 | `window_manager.py` / `rendering.py` |
| **窗口层 (Window)** | **调度与管理**：根组件，管理生命周期、渲染循环、焦点（`FocusManager`）与浮层宿主；`OverlayHost` 是 Window 唯一直接子组件。 | `ui/window/window.py` / `ui/overlay/host.py` |
| **组件层 (Component)** | **自治与表现**：组件负责自身布局、事件响应与渲染；尽可能无状态或状态内聚。 | `input.py` / `button.py` / `core.py` |

- **平台层不感知焦点**：只把键盘事件交给 `Window`，由 `FocusManager` 决定接收者。
- **一棵声明树，两种父链**：浮层是组件树真实节点；布局 / 绘制 / 命中跟随 `parent`（宿主层），声明 / 事件 / context 跟随 `logical_parent`（声明处，§13）。
- **z 序唯一来源**：条目插入序；层名只提供默认 barrier / focus_trap 与布局约束，**不得依赖层名或层顺序推导 z 序**。

> 分层细节见 [GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md)。

### 2. 逻辑像素与 DPI 缩放

框架全面采用**逻辑像素**：`offset_x/offset_y`（相对）、`x/y`（绝对）、`width/height` 均为逻辑像素（浮点数）；渲染层按窗口 DPI 转为物理像素，组件无感知。**严禁用物理像素做组件布局计算**。

### 3. 组件自治与生命周期

- **自包含渲染**：`render` 独立完成绘制，不依赖外部上下文状态。
- **生命周期钩子**：`before_mount` / `on_mount` / `on_unmount` 负责资源初始化与清理。
- **绑定可重建**：`unmount()` 只清理订阅、保留属性绑定 getter；再次 `mount()` 自动重建（实例可安全"移除 → 重新加入"组件树）。生命周期 effect（`create_effect`）是销毁语义，需在 `on_mount` 重建。
- **三阶段事件流**：遵循 Web DOM；`on()` 在目标 + 冒泡触发，`on(capture=True)` 只在捕获触发；任何阶段可 `stop_propagation()`。

### 4. 响应式数据驱动

- **Signal & Memo**：用 `Signal` / `Memo` 管理组件状态。
- **自动订阅**：property setter 由 `_wrap_property_setter` 自动包装；赋值时识别响应式值并创建订阅，触发 `request_layout()` / `request_repaint()`；组件只接收最终纯值。
- **布局脏组**：`request_layout()` 归因到布局脏组（分层渲染下 `BASE_LAYER` 或条目根，§13.1 / ADR 0008），下一帧只重排该组；结构性变化（resize / 主题 / 建层 / 归因不可靠）回退整窗布局。`request_repaint()` 只标重绘。

#### 响应式属性传递规范

**核心原则：组件不自行解析 callable，所有响应式绑定由 `_wrap_property_setter` 自动处理。**

- 构造器直接对 property 赋值（`self.text = text`）；组件内部（`_get_text()` / `render()`）**不得**判断 `callable()`，否则双重解析。
- 属性只接收**静态值**或**响应式对象**（Signal / Memo getter）；不接受普通 `lambda` 作动态值。包装 setter 自动区分：响应式值创建订阅并同步初始值，静态值直接走原 setter。
- **Demo 规范**：需要响应式更新用 `create_signal()`，派生展示用 `create_memo()` 后传 getter；不要把 `lambda` 当动态属性值。

> 完整示例见 [GUIDE_implementation_patterns.md §4](docs/GUIDE_implementation_patterns.md#4-响应式属性传递)。

#### 严禁组件自行处理响应式订阅

**组件不得导入 `is_reactive`，不得在业务逻辑中调用 `create_effect` 处理属性绑定，不得自行判断 / 创建响应式订阅。** 绑定判断只由 `_wrap_property_setter`（`ui/core.py`）→ `bind()`（`core/binding.py`）完成。

| 禁止行为 | 说明 |
|:---|:---|
| 导入 `is_reactive` / `if is_reactive(value):` | 只有 `_wrap_property_setter` 和 `bind` 可以判断 |
| `self.create_effect(...)` 用于属性绑定 | 属性绑定由框架自动处理 |
| `self._raw_xxx_signal = signal` / `self._reactive_xxx = True` | 组件不应持有信号引用或追踪"是否响应式"（控制流组件除外） |

`create_effect()` 只用于**生命周期副作用**（`on_mount` 中监听外部数据 / 日志，卸载自动清理）；控制流组件（Switch / Match / Show / For）的响应式子组件重建与 `_is_reactive` 标记属框架级例外。

### 5. Flutter 风格单次约束驱动布局

> **"Constraints go down. Sizes go up. Parent sets position."**

**公共词汇为 Flutter 语义（0.14）**：`Row` / `Column`（`spacing` / `main_axis_align` / `cross_axis_align` / `main_axis_size`）、`Flexible` / `Expanded` / `Spacer` / `Wrap` / `Stack` / `Align` / `Padding` / `SizedBox` / `Container`；AntD 栅格（`Row` / `Col` 24 栅格、`Flex`、`Space`）已于 0.14 删除（[MIGRATION_0.14.md](docs/MIGRATION_0.14.md)）；CSS 参数（`flex` 简写、`gutter`、`order`）不进入签名，传入抛 `TypeError`；`Container(margin=...)` 保留；百分比字符串仅限明确支持的组件（如 `Splitter` 的 `size="40%"`）。**引擎不动**：单趟布局与 `set_bounds_internal` 语义不变。

**核心原则**：

1. **唯一布局入口**：`layout(constraints)` 是计算尺寸的唯一方法。
2. **约束向下、尺寸向上**：父创建约束并调用子 `layout()`，子返回实际尺寸。
3. **父决定位置**：布局完成后用 `set_bounds_internal()` 设置子位置。
4. **单次布局**：每个子组件每帧只 `layout()` 一次，不用返回值做事后尺寸覆盖。
5. **约束闭合**：出口统一 `self.width, self.height = constraints.constrain(w, h)`。

**必须**：在 `layout()` 中按约束与内容算尺寸；flex 容器 STRETCH 第一遍即传 tight 交叉轴约束，子尺寸 = `layout()` 返回值；固定尺寸容器（`SizedBox`）的子约束用 `additional.enforce(constraints)` 与父约束取交集；用户设定的 `width` / `height` 经 `effective_xxx` 在 `get_preferred_size()` 返回。

**严禁**：在 `render()` 中计算尺寸；忽略父约束；在 `layout()` 中遍历父链；对同一子组件每帧 `layout()` 超过一次（击穿测量缓存）；在 `set_bounds_internal()` 中改写父分配的 `width/height`。

**尺寸先测内容**：内容驱动尺寸的容器（Tabs / 标签栏 / 按钮组）必须先用 `get_preferred_size()` 测量内容宽度再排布，**不得用可用宽度均分代替测量**（均分会把两字标签拉到 250px）；放不下时才退回等分兜底。

> 布局阶段图、`BoxConstraints` API 与示例见 [GUIDE_layout.md](docs/GUIDE_layout.md) 与 [GUIDE_implementation_patterns.md §5](docs/GUIDE_implementation_patterns.md#5-单次约束驱动布局)。

### 6. 主题与设计令牌

**四层模型（ADR 0006）**：`SeedTokens` → Map（AntD map token）→ Alias（`Theme` 公开集合）→ Component（颜色 `ui/_component_tokens.py` + 尺寸 / 间距 `ui/_metrics.py`）。

- **消费规则**：组件只读 Alias + Component token；**Map 可覆盖不可读**。颜色走 resolver（`button_colors` / `tag_colors` / `alert_colors`），尺寸 / 间距走 `_metrics.py`；`_semantic_colors.py` 只负责基色 / 类型 / 自定义色变体。禁止 `getattr(theme, f"{prefix}_...")` 拼 Map token 名。
- **自定义主题**：`SeedTokens` → `Theme(seeds)` → `theme_manager.register(theme)`；`overrides` 做 token 级覆盖（未知 key 抛 `ValueError`）；切换一律 `set_theme(注册名)`（纯命名注册表，不做 `is_dark` 智能切换）。
- **组件级覆盖**：`SeedTokens(components={"Button": {"bg": "#1677ff", "height": 40}})`；优先级 **实例参数 > 组件覆盖 > size 档位 / 组件 schema 默认**；颜色接受 `Color` / `"#RRGGBB"`，尺寸接受 `int` / `float`（非 bool、有限、≥ 0）；未知组件 / key / 类型抛 `ValueError`。
- **统一调色板**：颜色、间距、圆角必须通过 `theme_manager.current_theme` / resolver / metrics 获取，**禁止硬编码十六进制颜色**，禁止 `_SIZE_CONFIG` / `_TYPE_PREFIX` 映射表。
- **动态切换**：`set_theme()` 触发整窗重布局 + 重绘；组件**必须在 render / layout 时动态读取**（`effective_xxx`），**禁止在类属性、模块常量或 `__init__` 默认参数中缓存主题值**；需要 `effective_xxx` 的默认参数一律 `Optional = None`；组件尺寸 / 间距在 `ui/_metrics.py` schema，缓存按 `Theme` identity 失效。

#### 状态色与语义色纪律

- **AntD map roles**：语义色 X 使用 `X` / `X_bg` / `X_bg_hover` / `X_border` / `X_border_hover` / `X_hover` / `X_active` / `X_text*`；自定义 `color=` 用 `make_variants(base, theme=...)` 按同一色板派生。
- **组件状态矩阵**：Button / Tag / Alert / Select / Menu / Tree / Tabs / Pagination / Checkbox / Radio / Switch / Slider / Input / DatePicker / Message / Notification / Modal 必须遵循 [GUIDE §6.3](docs/GUIDE_implementation_patterns.md#63-组件状态矩阵新增改组件必须遵循) 与 ADR 0006；Button / Tag / Alert 状态色走各自 resolver，组件内不拼 token 名。
- **语义色只表达状态与意图**：一屏主操作至多一个 `primary`；红色仅用于危险 / 破坏性操作；同级指标统一字号与颜色；中性文本用默认 `Text`。
- **`disabled` 只禁交互，不覆盖语义色**：禁用态不得把选中 / 填充色统一换成中性色（历史 bug：Rate 禁用后五颗星同色、分值不可辨）；只禁用响应并降低可交互提示。

#### 排版令牌

- 字号家族 `font_size_xs/sm/base/lg/xl/xxl`（10/12/14/16/18/24），界面只用 5-6 档，**禁止一次性字号（如 11px）**；`xxl` 用于 Statistic 值 / 大标题。
- 行高家族 `line_height_sm/base/lg/xl/xxl`（20/22/24/26/32）；多行文本用 `Text(line_height=...)`，未指定时用渲染器实测行高。
- 代码 / 终端表面用 `bg_code`（两主题均深色）。
- **紧凑主题**：`SeedTokens(compact=True)`（与 `is_dark` 正交）派生字号 10/12/14/16、高度档 21/28/35；组件尺寸只读 `theme.height_*` / `font_size_*` / `_metrics.py`，**禁止硬编码**（见 [GUIDE §6.7](docs/GUIDE_implementation_patterns.md#67-compact-紧凑主题antd-compactalgorithm-等价)）。

### 7. 平台无关性目标

平台抽象边界必须保留，**去 hwnd 化的渲染目标抽象按 ADR 0003 暂缓**（由第二个真实后端驱动，不凭猜测提前设计）。

- **抽象接口**：平台功能必须通过 `ISystem` / `IWindow` / `IMessageLoop` / `IRenderer` / `IGraphicsContext` 定义；`WindowManager` 只是各后端内部助手，不是公开接口。
- **渲染目标句柄**：`window_handle` 是**不透明 token**（Windows `HWND` / headless 合成整数），渲染器之外不得解释其类型；UI 层不得新增 `Window.hwnd` 读取（`ui/core.py` 测量上下文与 `ui/window/window.py` 渲染器透传是受限逃逸口）。
- **逻辑下沉**：输入法、拖拽选择等复杂交互尽量放组件层 / 窗口层，不绑定平台消息处理。
- **后端现状**：生产后端仅 Windows（`DCompRenderer` 分层合成 / `D2DRenderer` 单层，`renderer_factory` 按 `TINY_GUI_RENDERER` 选择）；分层机制、表面生命周期、脏区并集与局部重绘全在渲染器内部，UI 层只做视觉组归因与保守脏区提示。
- **后端选择**：惰性解析（PEP 562 + `_BACKEND_SPECS`）；`TINY_GUI_BACKEND` 支持候选链，未知名字 `ValueError`；配置走 `platform/hints.py`。
- **新增后端**：实现 `ISystem` / `IWindow` / `IMessageLoop` / `IRenderer` + `get_backend_capabilities()`（能力 False 的 API 降级：查询返回安全默认值、操作 no-op + 日志），注册表登记并接入 `tests/platform/conformance/`。

> 完整现状、能力表与迁移路径见 [GUIDE_implementation_patterns.md §7](docs/GUIDE_implementation_patterns.md#7-平台后端现状) 与 [ADR 0003](docs/adr/0003-renderer-interface.md)。

### 8. 帧调度与动画系统

#### 8.1 帧调度

框架采用 **Flutter VSync 驱动模型**：动画不阻塞交互、空闲自动停帧；帧节拍单通道驱动。

- **驱动路径**：动画请求帧 → `Window._on_paint()`（TRANSIENT 推进动画 → PERSISTENT 布局 / 绘制）→ 有活跃动画才 `schedule_repaint()`；首选 `FrameClock`（`DwmFlush` 对齐垂直同步，经 `IRootHost.post_frame_callback` → `event_loop.post_event` 投递）。
- **回退**：`DwmFlush` 不可用或 `TINY_GUI_FRAME_CLOCK=timer` 时退 `SetTimer` + `WM_TIMER`（受 15.6ms 节拍量化，只作兜底，**不得**作为新平台默认帧时钟）。
- **防重复**：`_frame_scheduled` / `_frame_timer_active` 保证当前帧未完成不重复调度；`FrameClock.cancel()` 可撤销未投递帧。
- **最小化挂起**：`_suspend_frame_loop()` / `_resume_frame_loop()`；不可见窗口不持续渲染。
- **Delta 钳制**：`AnimationManager._MAX_DELTA = 1/15`（~67ms）。

> 端到端时序图与实测数据见 [GUIDE_rendering.md](docs/GUIDE_rendering.md) §3/§5。

#### 8.2 定时任务与动画的边界

| 变化性质 | 机制 | 空闲开销 |
|:---|:---|:---|
| 每帧连续变化（透明度 / 位移 / 旋转） | 动画系统（`AnimationController` / `AnimatedProps`） | 动画期间 60fps（合理） |
| 定时点触发（N 秒后隐藏 / 切换 / 闪烁） | `window.timer_manager.set_timer` / `set_interval` | **零渲染** |
| 事件驱动瞬时变化（hover / 拖拽 / 滚动） | 单次 `request_repaint()` | 零渲染 |

- UI 更新必须在主线程（`set_scheduler()`）。
- **严禁定时任务借用动画帧循环**：定时用 `timer_manager`，不得让 `is_animation_active()` 恒 True，也不得 `set_interval(cb, 16)` 充当帧循环。

#### 8.3 隐式动画：AnimatedProps

`AnimatedProps`（`ui/display/animated_props.py`）是唯一的属性驱动隐式动画组件：包裹任意组件，逐帧把目标属性 kwargs 写入子组件，**子组件对动画零感知**。

1. **失效职责在子组件**：`AnimatedProps` 逐帧 `setattr`，不调用 `request_repaint` / `request_layout`；由子组件 setter 自行失效。
2. **布局透明代理**：`AnimatedProps` 及效果器基类的 `layout()` 必须把父约束**原样下传**，自身尺寸取子组件 `layout()` 返回值；按自身尺寸收缩会让 `Align` 等填充型子组件没有动画余量（历史 bug：AnimatedProps 对齐动画不生效）。
3. **属性校验**：目标属性必须存在于子组件（`hasattr`）且值可插值，否则构造 / `update()` 抛 `ValueError`；构造 kwargs 是默认快照，只有 `update()` 启动动画。
4. **触发时机**：`animate_on_mount` / `repeat` / `auto_reverse` / `keep_repeat_on_update` / `stop()`。
5. **响应式组合**：不处理响应式绑定；在 `create_effect` 中调用 `update()`。
6. **动画目标**：作用于"配置型"属性（`preferred_width` / `preferred_height`），而非布局引擎写入的 `width` / `height`。

> 支持类型与触发时机表见 [GUIDE_animation.md](docs/GUIDE_animation.md) §3。

#### 8.4 核心能力优先（禁止自造轮子）

组件实现机制性能力（动画、定时、焦点、浮层、主线程调度）时**必须使用核心层设施，禁止手写等价机制**：

| 能力 | 核心模块 | 标准接入 |
|:---|:---|:---|
| 逐帧连续变化 | `core/animation.py` | `AnimationController` + `Tween` / `CurvedAnimation`，或 `AnimatedProps` |
| 定时点触发 | `core/timer_manager.py` | `set_timer` / `set_interval`，用毕 `kill_timer`，`on_unmount` 兜底 |
| 焦点 / 鼠标捕获 | `core/focus_manager.py` | `request_focus` / `request_mouse_capture` / `release_mouse_capture` |
| 浮层展示 | `ui/overlay/` | `layer=` / `OverlayComponent` / `Window.show_overlay()` |
| 主线程 / 后台 | `core/event_loop.py` / `scheduler.py` / `background.py` | `event_loop.post_event` / `run_in_background` |
| 属性绑定 | `core/reactive.py` + `binding.py` | 直接赋值，由 `_wrap_property_setter` 处理（§4） |

**禁止**：`time.time()` / `time.monotonic()` 手工插值（连续值一律 `AnimationController` + `Tween`）；`set_interval(cb, 16)` 当帧循环；`threading.Timer` / 自建线程做 UI 定时；自建 easing / lerp（用 `Curves` / `Tween` / `ColorTween`）。

> `time.*` 仅允许用于性能统计与平台输入时序守卫（如 IME）。**"能力未用 ≠ 违规"**：组件缺过渡动画是功能缺口，补齐时必须用核心能力。

#### 8.5 直接 Animatable 的逐帧失效义务

**直接实现 `Animatable`（注册到 `AnimationManager`）的组件，必须在 `on_animation_frame`（或 controller listener）中对本帧变化的可视区域调用 `request_repaint()`。**

分层渲染（DComp）下绘制完全由脏标记驱动：`paint_layers` 经 `should_paint_layer` 跳过干净视觉组，脏标记只能由 `request_repaint()` / `request_layout()` 上报（`mark_layer_dirty`）。只改内部状态不逐帧失效 → 帧循环空转、所在层永不重绘、视觉冻结（历史症状：`demo_loading` 指示器仅在滚动 ListView 时转动）。

- **单层渲染 / headless**：整窗重绘语义下该调用被 `_painting` 守卫吞掉，零额外开销。
- **属性 setter 驱动的动画**（`AnimatedProps` / `Collapse`）：子组件 setter 已自动失效，不受此约束。
- **暂停协议（白名单）**：只有"恢复可见后可继续播放"的循环动画（`_LoadingBase`）实现 `Animatable.is_animation_paused()`；暂停项保留注册、不推进、不计入 `has_active_animations()`。依赖 `on_end` 完成移除的退场动画（Modal 遮罩 / Message / Notification）**不得**实现。
- **时序**：TRANSIENT 阶段 `_painting=True`，`request_repaint_from` 只 `mark_layer_dirty` + 挂起 `_pending_repaint`，不立即 invalidate。
- **淡出收尾帧**：最后一帧 `visible` 已转 False，但 `paint_layers` 对「隐藏但 `should_paint_layer` 为真」的浮层组仍绘制一次（清空表面、避免残影），不能跳过。
- **已接入**：`Spin` / `SimpleLoading` / `DotLoading`、`Progress`（indeterminate）、`Message` 入场、`_AnimatedOverlayBase`、`Scrollbar`、`_PickerOverlay`。

> 分层渲染细节见 [GUIDE_rendering.md](docs/GUIDE_rendering.md)；动画教程见 [GUIDE_animation.md](docs/GUIDE_animation.md) §5。

#### 8.6 时间单位约定

| 场景 | 单位 | 命名 | 示例 |
|:---|:---|:---|:---|
| UI 组件 / 服务公开参数（动画、延迟、自动关闭、轮播间隔） | 秒（`float`） | 无后缀，docstring 标注「秒」 | `duration=0.3` / `delay=0.3` / `interval=3.0` |
| `TimerManager`、平台 / OS 接口 | 毫秒（`int`） | `_ms` 后缀 | `set_timer(cb, interval_ms=...)` / `timeout_ms` |
| 内部毫秒常量 | 毫秒 | 大写 `_MS` 后缀 | `_BLINK_INTERVAL_MS` |

- **边界转换**：UI 层调度定时器时显式 `int(seconds * 1000)`；不得把毫秒值直接作组件参数。
- **零值语义**：`Message` / `Notification` 的 `duration=0` 表示不自动关闭；新增时间参数必须显式定义零值行为。
- **禁止**同一语义在不同组件混用秒与毫秒。

#### 8.7 浮层动画：绘制期属性优先

**浮层显隐、堆叠让位、淡入淡出只使用绘制期属性（opacity / transform / scale / clip / 内部绘制几何），动画帧禁止 `request_layout()`。**

- **显隐动画**：进度写入内部状态（如 `_anim_tween.value`），`render` 读取；不改子组件布局属性。
- **堆叠让位**（Message / Notification 上边距、关闭补位、hover 展开）：用已算出的布局快照在 render / 命中时平移绘制，不逐帧重排。
- **布局动画**（滚动吸附、`Collapse`、`AnimatedProps` 改布局属性）允许 `request_layout()`，但必须落在**条目级布局根**内（ADR 0008）：只重排该条目、只标脏该条目视觉组，不得触发整窗布局 / `mark_all_layers_dirty`。
- **滚动偏移**必须按 §18 在 layout 中烤进子组件 offset；禁止新增绘制期平移 / `get_child_offset()`。
- **验收**：分层渲染下动画稳定帧的 frame tokens 只含条目层、不含 `BASE_LAYER`，`mark_all_layers_dirty` 不增加（`tests/ui/test_window_layers.py`）。

### 9. 事件处理

#### 9.1 消息到事件

```
Windows 消息循环 → window_proc → _handle_special_message（WM_PAINT / WM_TIMER / WM_DESTROY）
  → _convert_message_to_event → IRootHost.dispatch_event → Window.handle_event
  （捕获 Window→目标 → 目标 → 冒泡 目标→Window）

帧节拍线程（FrameClock）→ IRootHost.post_frame_callback → event_loop.post_event
  → Window 帧交付（_deliver_frame → on_animation_timer）
```

- **优先级**：用户输入（`WM_KEYDOWN` / `WM_CHAR` / `WM_MOUSEMOVE`）> 事件队列中的帧交付 > `WM_PAINT` > `WM_TIMER`（无 DWM 时兼作帧回退）。
- **特殊消息**：`WM_PAINT` 必须立即处理并 `EndPaint`；`WM_DESTROY` 必须清理资源、释放窗口并发送 `WindowEvent.CLOSED`。
- **事件类型**：`MouseEvent`（移动 / 点击 / 滚轮）、`KeyEvent`（按下 / 释放）、`WindowEvent`（大小变化 / 关闭）、`PaintEvent`（需要重绘）。

> 事件循环与帧调度细节见 [GUIDE_event_priority.md](docs/GUIDE_event_priority.md)。

#### 9.2 三阶段事件流

事件传播遵循 **Web DOM 标准**：捕获 → 目标 → 冒泡。

| API | 阶段 | 传播方向 | 典型用途 |
|:---|:---|:---|:---|
| `on(event_type, cb)` | 目标 + 冒泡 | 组件自身 + 从内到外 | 组件事件处理、事件委托 |
| `on(event_type, cb, capture=True)` | 捕获 | 从外到内 | 拦截事件、阻止到达子组件 |
| `off(event_type, capture=False)` | — | — | 移除对应阶段监听 |

`event_type` 支持单个 `EventType` 或 `Sequence[EventType]`。

**事件拦截两个层面**：hit-testing（重写 `find_component_at` 返回自身：Spin 遮罩 / Modal 蒙层 / 禁用区域）与事件传播（`on(capture=True)` + `stop_propagation()`）。**拦截子组件交互应用 hit-testing，而非 `on(capture=True)`。**

**关键规则**：

- 任何阶段 `stop_propagation()` 都会停止后续所有传播。
- **MOUSE_ENTER / MOUSE_LEAVE 沿公共祖先链分发且不冒泡**：从 A 移到 B 时，对旧路径公共祖先之外的组件（叶子优先）派发 LEAVE，对新路径公共祖先之外的组件（根优先）派发 ENTER；父容器在子组件间移动不产生回声；鼠标移出窗口沿悬停路径逐层派发 LEAVE。
- **容器悬停 / 移出必须用目标阶段监听**：`capture=True` 会收到子组件自身的 LEAVE，把"移入子组件"误判为整体移出（历史 bug：InputNumber 步进按钮悬停消失）；容器自行维护 `_hovered` 状态。
- **CLICK 仅在按下 / 释放命中同一目标时合成**；双击计数按目标隔离。
- **逻辑鼠标捕获与平台层联动**：`request_mouse_capture()` 同步平台 SetCapture，WM_CAPTURECHANGED 自动清理。
- **同一组件同一事件类型可注册多个监听器**：`on()` 追加不覆盖，`off(type, callback)` 移除单个。

#### 9.3 坐标系与事件对象

- 鼠标事件坐标（`event.mouse.x/y`）是**窗口客户区逻辑像素**；handler 内用 `event.local_x/local_y`（相对 current_target），**禁止**手写 `event.mouse.x - self.x`，**禁止**在 handler 中调 `get_absolute_position()` 换算局部坐标（`to_local_position()` 已删除）。
- **禁止修改 `event.mouse` / `mouse_data`**，自行计算本地坐标。
- `event.target`：最初触发组件（固定）；`event.current_target`：当前处理组件；`stop_propagation()`：停止传播（不可逆）；`prevent_default()`：阻止默认行为（不影响传播）；`is_stopped`：是否已停止传播。

#### 9.4 树的双重身份（宿主父 vs 逻辑父）

浮层被宿主 `adopt` 后，**渲染父组件与生命周期父组件分离**：

| 关注点 | 跟随 | 说明 |
|:---|:---|:---|
| 布局 / 绘制 / 命中 / 绝对坐标 / 悬停 ENTER-LEAVE | `parent`（宿主层） | 浮层按条目插入序参与视觉与命中 |
| 事件捕获 / 冒泡 / `use_context` / owner 级联 / 生命周期归属 | `logical_parent`（声明处） | 浮层内部点击可冒泡回页面 handler；晚到子组件读到声明处 Provider |

- `logical_children` 是**只读投影**，绝不驱动 layout / mount / unmount。
- 命中与焦点遮挡按条目插入序：上方 **barrier 条目**未命中 → 返回 `None`（不穿透），被遮挡的焦点自动校正；可交互性 / Tab 遍历按插入序过滤，`focus_trap` 条目（modal）把 Tab 限制在该条目及其上方条目内。
- 浮层外点关闭由宿主在目标解析前处理（`dismiss_on_outside_click`），组件不得自行监听窗口事件；**锚点（触发器）矩形内不算外部**，事件继续正常路由到触发器。
- 外点关闭后是否消费该点击由 `consume_outside_press` 决定：**默认 False（放行）**，同一击继续路由到下层（对齐 Flutter `consumeOutsideTap=false`）；barrier 条目仍按命中协议拦截下层。
- **面板 / 级联菜单事件守卫**：浮层内部事件沿 `logical_parent` 冒泡回声明者，父面板会收到子面板的 MOUSE_MOVE / MOUSE_DOWN；处理前必须判 `event.target is not self`（只处理直接命中本面板的事件），否则父面板按自身局部坐标判 hover 为空、把刚展开的子面板裁掉（历史 bug：ContextMenu 子菜单移入即消失）。
- **触发器守卫**：面板的开关判定要检查事件坐标是否落在触发器矩形内（锚点内点击不算外部），否则首击关闭面板或选完又被重开（历史 bug：RangePicker）。

### 10. 参数三层分类原则

判断标准：**框架代码是否需要读取该属性？** 框架读 → 基类管；框架不读但多组件共享 → 通用规范；框架不读且组件独有 → 私有参数。

- **Layer 1（基类）**：`key` / `id` / `renderer` / `offset_x, offset_y` / `x, y` / `width, height` / `visible` / `disabled` / `parent, _children` / `_position_dirty` / `on_click` 等事件回调。基类参数必须精简，只放框架要读的。
- **Layer 2（子类统一规范）**：样式覆盖 `type` / `size` / `color` / `font_size` / `border_radius` / `height` 默认 `None`；行为参数 `on_change` / `on_close` / `child` / `children` / `items` 有明确默认值，运行期可赋值 / 替换 / 置 `None`（内部始终读当前值）。
- **Layer 3（组件私有）**：布局私有（`padding` / `spacing` / `margin` / 对齐）、内容私有（`text` / `placeholder` / `checked` / `value`）、外观私有（`only_text` / `round` / `plain`）。

**规则**：`padding` / `spacing` 不属于基类；子类 `super().__init__(**kwargs)` **禁止传业务参数**；构造器顺序 = 基类 → 通用（`text` / `type` / `size`）→ 样式覆盖 → 私有 → 行为 → 子组件；样式默认值一律 `None`；`disabled` 用基类属性（`enabled` 只读取反），子类不重复定义 `_disabled` / `_enabled` / `visible`。

**表单绑定值命名**：任意值绑定统一 `value`（Input / Select / CheckboxGroup / RadioGroup / Slider / Rate / DatePicker / TimePicker）；布尔勾选统一 `checked`（Checkbox / Radio / Switch）；展示文本用 `text`；语义子集可用自描述名（`Transfer.target_keys` / `Progress.percent` / `Badge.count` / `data_source`），但不得 text / value 混用。

### 11. 属性赋值规范

组件属性分两类：**声明式属性**（`reactive_attr`，首选）与**手写 property**（含额外逻辑）；两类都由框架统一处理响应式绑定，构造器直接赋值。

- **声明式**：`ui/attributes.py` 的 `reactive_attr` 封装「相等守卫 / 枚举转换 / 失效通知 / 响应式绑定」；`super().__init__()` 后直接赋值，**无需前置字段初始化**。
- **手写 property 保留场景**：setter 含缓存清理（`Text.text`）、子组件重建（`Tag.closable` / `Select.value`）、钳制 / 校验（`Progress.percent`）、多字段联动（`Carousel.interval`）、计算默认值 / 只读派生（`effective_xxx`、`Modal.visible`）。

**依赖字段初始化**：setter 在相等守卫中读私有字段（`if self._x == value`）时，该字段必须在第一次 setter 调用前初始化，且**禁止在 `super().__init__()` 之前**；统一放在 `super()` 之后、相关 setter 之前并注释。**唯一例外**：基类 kwargs 循环会在 `super()` 期间调用同名 setter（`Window` 的 `title/width/height`、`Modal.visible`、picker 虚拟钩子），此时必须前置初始化并注释原因。

**赋值顺序与合法例外**：

1. 有依赖关系的属性按依赖顺序赋值。
2. setter 有条件判断且 init 阶段不满足时，直接赋私有字段（`self._active_index = active_index`）。
3. 与内建同名参数（`max` / `min`）不作 property 名，用私有字段存储。
4. 与基类实例属性冲突：`width` / `height` 是布局结果；用户尺寸走 `preferred_width` / `preferred_height` / `effective_xxx`。
5. 非 property 内部状态直接赋私有字段（`_pressed` / `_hovered`）。
6. 控制流组件（Switch / Match / Show / For / Index / ErrorBoundary）的 `create_effect` / `_is_reactive` 不受本规范约束（§4 例外）。

### 12. Property 定义规范

组件必须为所有 `__init__` 参数提供对应的**声明式属性**或**手写 property**（外部可经 `obj.prop` 访问）。

- **首选 `reactive_attr`**：`default`（惰性默认值）、`invalidates`（`"layout"` / `"repaint"` / `None`）、`enum`（赋值经 `convert_enum`）。
- **invalidates 判定**：尺寸 / 文本 / 内边距 / 换行 / 行列数 / 对齐 / 布局参与项 → `"layout"`；颜色 / 边框 / 透明度 / 纯视觉状态 → `"repaint"`；与渲染无关的纯状态 → `None`。
- **类型注解**（mypy 0 错误基线）：Optional 具体值与 int 默认值赋 float 必须显式注解。
- **枚举参数**：构造器赋值保留 `self.convert_enum(value, XxxEnum)`；getter 由 `convert_enum` 原样透传。
- **手写 property 必须**：相等守卫；`request_repaint()` / `request_layout()`；枚举走 `convert_enum`；缓存清理在 setter 内完成（非单独钩子）。
- **计算默认值走 `effective_xxx` 只读 property**（§17），render / layout 只读 `effective_xxx`。
- **构造期依赖**：新增 property 前确认子组件是否在构造 / setter 中读取它（如 `preferred_height` 必须先于 `options` / `value` 赋值，否则子组件按旧值建框）；被依赖属性必须先赋值并加注释。

**决策树**：只有「相等守卫 + 存储 + 失效」→ `reactive_attr`（枚举带 `enum=`）；含缓存清理 / 子组件重建 / 钳制 / 回调 / 计算默认值 / 代理 → 手写 property。

> 完整参数表与示例见 [GUIDE_implementation_patterns.md §12](docs/GUIDE_implementation_patterns.md#12-property-定义模式)。

### 13. 浮层宿主（OverlayHost）与浮层组件

浮层模型：**一棵声明树 + `OverlayHost` 组件 + 有序命名层**（ADR 0004）。
浮层不是"栈里的特殊对象"，而是组件树中的真实节点；宿主只负责放置/层级/生命周期。

#### 13.1 目标模型

```
Window
└── OverlayHost                      # 唯一直接子组件（tight 窗口）
    ├── BaseLayer                    # 内容区（多子组件）
    ├── OverlayLayer "loading" / "modal" / "message" / "notification"
    ├── OverlayLayer "popover" / "tooltip" / "fullscreen"
```

- **z 序唯一来源**：条目插入序（`_records._entries`，底 → 顶）；新 adopt / `show()` / 服务新增条目追加到栈顶（显示即置顶），**层名与层顺序不参与 z 序**；换层不改变 z 序，调整顺序用 `to_front` / `to_back`（全局）。
- **层是语义预设**：`layers=` 只决定默认 barrier / focus_trap 与布局容器归属；`DEFAULT_LAYERS` 顺序无 z 语义；`LAYER_ALIASES` 把 `dropdown` / `fixed` / `sticky` 解析为 `popover`（共享同一层与全部预设）。
- **约束**：host / layer tight 窗口；层内未锚定 child 收到 loose 窗口约束并定位 (0,0)；锚定 child 由 `OverlayPlacement` 解析（翻转 / 夹取 / resize 跟随）。
- **命中三态**：按插入序反向——命中浮层组件 → 返回该组件；barrier 条目未命中 → `None`（不穿透）；其余未命中 → `BaseLayer` → fallback。
- **焦点遮挡**：内容组件看所有可见 barrier 条目；条目内组件只看其上方条目的 barrier；`focus_trap` 条目（modal / loading / fullscreen 预设）把 Tab 限制在该条目及其上方条目内。
- **视觉组**：内容区 → `BASE_LAYER`；每个可见条目一个 token（条目根组件自身）；隐藏 / release 条目不声明 token（表面回收）。**嵌套宿主不是独立视觉组**：其内容与条目归因到外层条目根；嵌套 `BaseLayer` 不截断归因。
- **嵌套宿主**：`OverlayHost.of(component)` 沿 `logical_parent` 找最近宿主；内层浮层只在自身作用域绘制 / 命中。
- **浮层动画**：显隐 / 让位 / 淡入淡出只用绘制期属性；布局动画必须落在条目级布局根内（§8.7、ADR 0008）。

#### 13.2 公开 API

| API | 说明 |
|:---|:---|
| `window.overlay_host` | 宿主组件（唯一内容根）；可嵌套、可配置层 |
| `window.show_overlay(component, layer=..., placement=..., barrier=..., owner=..., dismiss_on_outside_click=..., consume_outside_press=...)` | 命令式采用，返回 `OverlayHandle` |
| `OverlayHost.adopt / release / dispose` | 采用 / 隐藏保留层 / 摘层销毁（幂等） |
| `OverlayHandle` | `component` / `is_open` / `is_adopted` / `close` / `dispose` / `to_front` / `to_back` |
| `Overlay(child=..., layer=...)` | 声明式包装器（`tiny_gui.Overlay`；`layer=None` 内联） |
| `OverlayComponent` | 浮层组件基类：显隐语义 + `default_layer` |
| `window.overlays` | 活动浮层组件（插入序元组，底 → 顶） |
| `window.message / notification / loading / modal / modal_mask / drawer / fullscreen` | 窗口级服务（懒创建；跨页面） |

声明式 `page.add_child(panel)` 后 `panel.show()` 惰性 adopt；命令式 `window.show_overlay(...)` 返回 `OverlayHandle`。

#### 13.3 生命周期契约

**动词表（一个概念一个动词）：**

| 层级 | 动词 | 语义 |
|:---|:---|:---|
| 组件 | `show()` / `hide()` / `open=` | 可见性（`OverlayComponent` 不提供 `close` / `toggle` / `is_open`） |
| 宿主 / 句柄 | `adopt` | 采用（建 / 复用层并挂载） |
| 宿主 / 句柄 | `release`（= `handle.close()`） | 出层并隐藏，实例与层保留 |
| 宿主 / 句柄 | `dispose`（= `handle.dispose()`） | 摘层 + 卸载（终态） |
| 状态 | `handle.is_open` / `is_adopted` | 组件可见（含退出动画帧）/ 仍在宿主层内 |
| Message | `destroy(id 或 MessageItem)` / `destroy()` | 移除指定条目 / 清空全部（不是出层） |

- **组件级 `hide()` ≠ 句柄级 `close()`**：前者只切可见性（条目仍在层内，`is_adopted=True`）；后者 release 出层但保留实例与层。
- **惰性采用**：`OverlayComponent` 挂载不建层，首次 `show()`（或显式 adopt）才采用；默认可见的容器型浮层（服务视图）挂载时采用。
- **显示即置顶**：`show()` / 重复 adopt / `append_item` / `add_item` / `LoadingService.show` 把条目移到全局栈顶；release 后再次 adopt 重新置顶。
- **采用即挂载**：adopt 在调用方 context 作用域内 `mount()`；已属于内容区 / 旧父组件的组件被摘下改由层持有（不卸载）。
- **release ≠ 销毁**（实例与层保留可复用）；**dispose 是终态**（再次 adopt 抛 `RuntimeError`）。
- **owner 级联**：条目记录声明者（已有声明 > 采用前父组件 > 显式 owner > Window）；owner 卸载时 `dispose_owned_by(owner)` 级联销毁名下全部浮层（含 release 后的隐藏条目）。
- **窗口销毁统一卸载**：浮层是树子组件，`Window.unmount()` 由组件树统一卸载；`Window.close()` 清理宿主条目。
- **动态子组件自动挂载**：`add_child` / `insert_child` / `replace_child` 在父组件已挂载时自动挂载，浮层内重建子树无需手动 `mount()`。

#### 13.4 服务（window 级）

```python
window.message.success("保存成功")                  # message（时长 / 上限策略）
window.notification.open(title="完成")               # notification（角落堆叠）
window.loading.show("加载中"); window.loading.hide() # 引用计数，默认阻塞（blocking=False 穿透）
window.modal.confirm("确认删除？", on_ok=fn)          # modal 层确认框
window.modal_mask.show(child=panel)                  # 裸模态遮罩（关闭后自动销毁）
window.drawer.open(child=panel, placement="right")   # 抽屉（modal 层）
window.fullscreen.enter(child=player); window.fullscreen.exit()  # 单实例复用
```

- **per-window facade**，不是全局单例；窗口销毁清理其定时器 / 视图 / 层条目；服务条目与自定义浮层共享插入序 z 序（后触发者在上）。
- **三族返回 / 关闭**：条目族（`message` / `notification`）返回 id / 条目，用 `destroy(...)` / `destroy()`；单例族（`loading` / `fullscreen`）返回服务 / 组件，用 `hide()` / `exit()`；一次性浮层族（`modal` / `modal_mask` / `drawer`）返回 `OverlayHandle`，关闭后延迟自动销毁（`handle.component` / `handle.close()`）。
- **时长与回调**：`duration` 单位为**秒**，`0` 表示不自动关闭；`on_close` 在条目真正移除后回调一次。
- **归属**：条目服务固定窗口级、不提供 `owner`；页面级浮层用 `owner=page`；可复用组件内**禁止**取 `window.<service>`。
- **Message / Notification 分工**：service（队列 / 上限 / 自动关闭定时器）+ view（`append_item` / `add_item` 只做低层增删，不调度定时器）；直接用视图需自行管理关闭时机。

> 完整契约见 [GUIDE_overlay.md](docs/GUIDE_overlay.md)「服务契约」。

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

`convert_enum` 把字符串自动转为枚举，匹配前统一规范化（小写、去 `_` / `-`），因此同一枚举值的大小写与分隔符写法都可用：`"topRight"` / `"top_right"` / `"top-right"` / `"TOPRIGHT"`。

组件内枚举成员仍用 Python 大写命名（`NotificationPosition.TOP_RIGHT`），**不在组件中各写一套转换**。

### 16. 颜色转换工具方法

- 颜色转换统一用 `Color.from_hex()` / `Color.to_rgb()`，**禁止在组件中重复定义 `_hex_to_rgb`**。
- 主题 token（`theme_manager.current_theme.X`）**已是 `Color` 实例**，可直接使用；**禁止做 from_hex/to_rgb 往返**。

### 17. effective_xxx 属性优先级规范

当组件同时支持**枚举语义值**（`type` / `size`）与**具体值**（`color` / `height` / `font_size`）时，必须**具体值优先**，并通过 `effective_xxx` 只读 property 统一暴露最终值。

| 原则 | 说明 |
|:---|:---|
| **具体值优先** | 显式传入的具体值（`_xxx is not None`）优先于枚举派生值 |
| **统一出口** | 布局 / 渲染只读 `effective_xxx`，不直接访问 `_xxx` 或枚举映射表 |
| **语义分离** | `type` / `size` 是意图，具体值是精确覆盖，`effective_xxx` 是最终结果 |
| **命名避冲突** | 不得与基类 `width` / `height` 冲突 |

**优先级链**：具体值 → 组件覆盖（`components={"<组件>": {...}}`）→ `type` / `size` 档位 / 组件 schema 默认（`ui/_component_tokens.py` / `ui/_metrics.py`）→ 主题 Alias 默认。

**规范**：构造器具体值默认 `None`（`self._color` / `self._height` / `self._font_size` 分开存）；`effective_xxx` 封装解析（`control_metrics(self._size)` / `resolve_color(...)`）；具体值 setter 变化触发对应失效；getter 返回 `Optional`，`effective_xxx` 返回确定类型；**禁止定义与基类同名的 `height` / `width` property**（用 `preferred_height` / `preferred_width`）。**`size` 三档**为 `ComponentSize.SMALL/MEDIUM/LARGE`（`small` / `medium` / `large`），默认 `MEDIUM`，无 `DEFAULT`。

> 完整示例见 [GUIDE_implementation_patterns.md §17](docs/GUIDE_implementation_patterns.md#17-effective_xxx-完整示例)。

### 18. 坐标计算与渲染分离原则

**坐标计算在 layout 阶段完成；组件在局部 (0,0) 坐标渲染，定位平移由框架 `paint()` 统一处理。**

- `offset_x/offset_y`：相对父组件的局部坐标，由 `set_bounds_internal()` 在 layout 中设置。
- `x/y`：窗口绝对坐标惰性缓存，由 `update_absolute_position()` 按需递归计算（仅 hit-test / 弹层定位 / 事件换算）。
- **组件不覆写 `paint()`**，只覆写 `render()`；`paint()` 负责可见性检查、视口剔除、`save → translate(offset) → render → restore`。

**视口剔除与 `paint_bounds`**：Window 每帧把可见区写入 `_paint_clip_size`，`paint()` 跳过完全在窗口外的**叶子组件**（64px 余量）；容器始终递归。**在布局矩形外绘制的组件必须重写 `paint_bounds()`** 返回保守边界（Shadow / Transform / Badge / 值文本等）；对子树施加绘制期变换的组件置 `_allows_subtree_culling = False`。剔除只跳过绘制，不影响命中。

**render 规范**：叶子组件以局部 (0,0) 绘制，禁止用 x/y 或自行 translate；容器直接 `child.paint(context)`；裁剪用局部坐标；`offset_x/offset_y` 只在 layout 中设置；效果组件（Opacity / Transform / ClipRect）自身不 `save/translate/restore`（外层 paint 兜底），ClipRect 用 `save_clip()` / `clip_rect(0,0,w,h)` / `restore_clip()`。

**错误模式（严禁）**：在 `render` 中自行 `save/translate(offset)/restore`（双重平移）；用 `x/y` 渲染；在 `render` 中直接 `child.render(context)`（跳过 `paint()` 定位）。

**效果组件命中**：必须同步覆写 `find_component_at()`，保证视觉位置与点击区域同源；只覆写局部坐标接口 `find_component_at`，`hit_test`（窗口坐标）保持基类；命中边界 = 效果组件自身尺寸。

**滚动容器**：滚动偏移直接烤进子组件 offset（`set_bounds_internal(current_y - scroll_offset, ...)`），**不得新增 `get_child_offset()` 钩子**，也不得在 `find_component_at` 中重复减偏移。

**事件坐标与命中**：

- `MouseEvent.x/y`：窗口客户区坐标，仅用于 window 的 `find_component_at` 首调与弹层绝对定位。
- `event.local_x/local_y`：相对 current_target 的局部坐标，handler 内直接用；**禁止**手写 `event.mouse.x - self.x`。
- 命中接口：`find_component_at(x,y)` / `contains_point(x,y)` 用局部坐标；`hit_test(wx,wy)` 用窗口坐标；测试直接调 handler 时必须手动设 `evt.current_target = comp`。
- **视觉矩形与命中矩形分离**：小热区（关闭 ×、图标按钮）拆成 `_icon_rect()`（视觉）与 `_hit_rect()`（外扩命中）两个函数；命中矩形不得反向挤压布局（历史 bug：Tabs 关闭图标压字 2px）。
- **命中前先做区域守卫**：分区域组件（搜索框 + 行列表等）先判局部坐标是否落在该区域，再做换算；负偏移或落在输入区的坐标**不得被 `int()` 向零取整**（历史 bug：Tree 搜索框下半部分选中第 0 行）。
- **树外绘制对象**：不在组件树中的字形 / 图标绘制前 `update_absolute_position(force=True)`，否则滚动后沿用旧绝对坐标被视口剔除（历史 bug：Transfer 箭头消失）。

> 完整示例与适用范围见 [GUIDE_implementation_patterns.md §18](docs/GUIDE_implementation_patterns.md#18-坐标绘制与命中测试)。

### 19. 子组件布局完整性原则

**`layout()` 中必须用 `child.set_bounds_internal(x, y, w, h)` 设置完整位置和尺寸，严禁只设 `offset_x` / `offset_y`**——只设 offset 会让依赖父指定尺寸的组件（如 `Container`）以 0×0 渲染。

- **标准流程**：创建子约束 → `child.layout(child_constraints)` → `child.set_bounds_internal(x, y, child_w, child_h)` → 更新自身尺寸 → 返回尺寸。
- **虚拟滚动例外（仅视口外）**：`ListView` / `GridView` 对当前帧未布局的视口外条目只更新主轴 `offset`、尺寸沿用上一帧；该例外不得用于视口内或需重新测量的条目，进入视口后必须走标准流程。
- **窄宽内容**：可用宽度放不下可见文本的元素（多选标签等）不绘制，剩余数量计入溢出提示（`+N`），禁止画空白块。
- 检查方法：搜索只设 offset 不设 bounds 的模式（`rg "_child\.offset_x = 0"`）。

> 正误示例与已修复组件清单见 [GUIDE_implementation_patterns.md §19](docs/GUIDE_implementation_patterns.md#19-子组件布局完整性)。

### 20. 模块依赖与导入源原则

框架按"核心层 < 主题层 < 平台层 < UI 层"组织，**严禁反向依赖**，统一资源必须从核心层导入。

- **纯值类型**（`Rect` / `Color` / `Font` / `DEFAULT_FALLBACK_FAMILIES`）定义在 `core/graphics.py`，必须 `from ..core import ...`。
- **平台抽象接口**（`IGraphicsContext` / `IRenderer` / `Path`）定义在 `platform/rendering.py`，必须 `from ..platform.rendering import ...`；该模块经 `TYPE_CHECKING` 守卫，运行时**不持有**值类型，`from ..platform.rendering import Rect` 抛 `ImportError`。
- **浮层公开面**：`from tiny_gui.ui import Overlay, OverlayComponent, OverlayHandle, OverlayHost, OverlayPlacement, OverlaySide`；条目记录（`ui/overlay/_records.py`）与旧栈 / 管理器 API 为私有 / 已删除。

**禁止**：`core/` 反向 `from ..platform.rendering`；`theme/` 导入 `Color` / `Font` / `Rect`；新代码 `from ..platform.rendering import Rect, Color, Font`；`core/graphics.py` 中 `from ..platform`（循环导入）；导入已删除的 `ContentStack` / `OverlayManager` / `content_stack`。

**新增图形值类型**：`core/graphics.py` 定义 → `core/__init__.py` 的 `__all__` 导出 → `platform/rendering.py` 的 `TYPE_CHECKING` 块补导入 → 更新文档。

> 依赖图与各层导入速查见 [GUIDE_implementation_patterns.md §20](docs/GUIDE_implementation_patterns.md#20-模块依赖与导入源)。

### 21. store 使用规范

**createStore（`core/store.py`）规则：**

1. **store 不是 getter**（`is_reactive(store)` 为 False）：`Text(text=store.x)` 是构造时快照；响应式展示用 `create_memo(lambda: store.x.y)`。
2. **禁止不可变更新 + `set_store` 混写**同一份数据；除 reconcile 外优先就地更新（路径级通知）。
3. **`For(each=store_list, key=..., builder=...)`** 直接支持 store 列表；行内字段突变不重建行，细粒度更新由 builder 内 memo 承担。
4. **整体替换产生新代理身份**（`todos[0] = {...}` 重建该行）；字段突变保持身份。
5. **`unwrap` 不产生订阅 / 通知**，禁止把 `unwrap` 结果传回组件属性充当响应式数据。
6. **主线程独占**：store 读写含主线程断言；后台线程写值须经 `run_in_background` 回主线程。

**ErrorBoundary**：捕获子树 effect 异常与 builder 构造异常，`reset()` 恢复；**不捕获用户事件回调异常**。

> 用法示例见 [GUIDE_implementation_patterns.md §21](docs/GUIDE_implementation_patterns.md#21-store-使用规范)。

### 22. `on` 双语义与事件注册

框架有两个同名 `on`，用途完全不同：

| 名称 | 位置 | 签名 | 用途 |
|:---|:---|:---|:---|
| 模块函数 `on` | `core/reactive.py` | `on(deps, fn, *, defer=False)` | 响应式依赖包装：收窄 effect 依赖 + 新旧值回调 |
| 组件方法 `Component.on` | `ui/core.py` | `on(event_type, callback, *, capture=False)` | DOM 事件注册（三阶段事件流） |

1. **事件注册**优先用构造参数（`on_click=` / `on_change=`）或 `component.on(EventType.X, cb)`；捕获阶段拦截用 `capture=True`。
2. **便捷事件回调统一接收原生 `Event`**：`on_click(event)` / `on_focus(event)` / `on_blur(event)` / `on_hover_enter(event)` 由基类统一注册转发；业务回调（`on_change` 等）载荷是**值**（不回传 event.target.value）。
3. **所有回调可更新**：构造时可为 `None`，运行期赋值 / 替换 / 置 `None` 均生效；内部只在触发时读取，不得缓存旧函数。未识别的 `on_*` 参数必须报错（`**kwargs` 校验抛 `ValueError`；无 `**kwargs` 由 Python 抛 `TypeError`），不得静默忽略。
4. **响应式监听**用模块函数 `on()`：`self.create_effect(on(count, self._on_count_changed, defer=True))`。
5. 两者互不影响；文档 / 注释必须写清指代哪一个。
6. 事件回调异常**不**被 `ErrorBoundary` 捕获（与 Solid 一致），需业务自行处理。

### 23. Context 注入与 create_selector 规范

**Context（`core/context.py` + `ui/control_flow/provider.py`）**：

1. **调用契约**：`use_context` 只在 setup 阶段调用（类组件 `on_mount` 内 / 控制流 builder 内），返回值一次性捕获；render / 事件回调等作用域外调用返回 `default`（显式契约，不做 owner 链回退猜测）。
2. **响应式 value**：`value` 传 Signal getter 会被解析为当时纯值，已捕获的消费方不自动更新；需要细粒度响应时把 store 代理 / 含 getter 的容器放进值里（`value=store` 或 `value={"sig": getter}`），消费侧在 memo 中读取。
3. **作用域机制**：基于「挂载遍历 + builder 执行期作用域链」（`_context_node` / `_run_builder` / `_mount_child`），不依赖 owner 链；新增控制流 / 动态挂载组件必须走 `_run_builder` / `_mount_child`。
4. **嵌套**：沿链查找最近 Provider，内层覆盖外层；`Provider` 是控制流组件（单 child builder、布局透传）。

**create_selector（`core/selector.py`）**：

1. 列表选中态（Menu 高亮 / Tabs 激活 / 表格行选中）优先用 `create_selector`，**禁止全表 memo / 全表重跑**。
2. `source` 直接产出 key；`key_of(item)` 是 **key 提取器**（返回可哈希 key），不是比较器；key 不可哈希抛 `TypeError`。
3. `None` = 未选中任何 key；返回谓词在 tracking scope 内只订阅该 key 的布尔节点（O(1) 更新）；无 owner 场景用 `selector.dispose()`。

> 示例见 [GUIDE_implementation_patterns.md §23](docs/GUIDE_implementation_patterns.md#23-context-与-create_selector)。

### 24. 多窗口与 App 运行时

**所有权规则（0.10+，ADR 0007）：**

1. **循环上提**：`App` 独占唯一 `EventLoop` 与线程级 `IMessageLoop`；`Window` 不得创建 / 启动 / 停止进程循环，`Window.close()` 只注销与清理自身。
2. **单 UI 线程**：所有窗口在同一线程创建、布局、绘制、收发事件；跨线程统一 `event_loop.post_event`。
3. **窗口注册表**：`App.create_window()` 默认立即 `open()`；`Window.open()` 建平台窗口 + mount + `on_ready` + show + 登记；`Window.run()` 是单窗口兼容入口（隐式 App，不弃用）。
4. **退出策略**：默认最后窗口关闭退出；托盘 / 后台应用 `App(quit_on_last_window_closed=False)` + 显式 `app.quit()`；`shutdown_system()` 由 App 退出路径调用一次；运行中 `App.close_all()` 与逐个关闭语义一致。
5. **单活动 App**：一个进程 / 线程只允许一个未 shutdown 的 `App`，构造第二个抛 `RuntimeError`；shutdown 后 `create_window` / `attach_window` / `bind_tray` / `show_tray` / `hide_tray` 拒绝调用。
6. **归属与 reparent**：`Component.get_root_window()` 只走 mount 缓存 + `parent` / `logical_parent` 链（未挂载返回 `None`）；禁止读取 active / current window 全局；已挂载组件跨窗口 `add_child` / `insert_child` 抛 `ValueError`。
7. **active window**：`get_active_window()` 只服务应用级命令（托盘恢复、未声明归属的命令式浮层）；窗口关闭后按 MRU 选择下一个存活窗口。
8. **托盘与位置**：应用级单图标 `App.bind_tray()`（`Window.bind_tray()` 复用同一图标）；`App.create_window(x=..., y=...)` 指定初始位置，未指定按 30px 步长级联。
9. **兼容 API**：0.10 已删除 `get_current_window()` / `set_current_window()`（迁移见 [MIGRATION_0.10.md](docs/MIGRATION_0.10.md)）。

**测试约定**：headless 多窗口用 `App(message_loop=HeadlessMessageLoop())` + `App.create_window(open=False)` + `HeadlessRunner` + `App.attach_window()`，用 `pump_once()` / `pump_frame()` 步进，不对 headless 调 `App.run()`。

> 逐条细则（资源所有权、托盘菜单、窗口位置）见 [GUIDE_lifecycle.md](docs/GUIDE_lifecycle.md)「多窗口所有权与生命周期细则」。

## Enum 使用规范

所有 UI 组件的枚举统一存放在 `tiny_gui.ui.enums`，通过 `tiny_gui.ui` re-export；枚举与设计令牌（`theme_manager`）分离。

- **导入**：`from tiny_gui.ui import ComponentSize, ButtonType`（或 `tiny_gui.ui.enums`）。顶层 `tiny_gui.Switch` 是**表单开关**；控制流 `Switch` / `Match` 只从 `tiny_gui.ui.control_flow` 成对导入（0.17 起顶层不导出）。
- **参数与存储**：组件接受 `Union[Enum, str]`；构造器与 setter 用 `self.convert_enum()` 转换；内部**只用枚举比较**，不得字符串比较。
- **领域枚举**：按领域拆分（`ButtonType` / `ButtonVariant` / `ButtonColor` / `ButtonShape` / `TagVariant` / `TextType` / `AlertType` / `ProgressType` / `InputVariant` / `ModalType` / `MessageType` / `NotificationType` / `ConsoleType` / `NotificationPosition` / `SortOrder` 等）；`ComponentType` 已废弃，不得用于新组件参数；**枚举成员只对应已实现能力，不预留未实现取值**。
- **扩展新枚举**：`ui/enums.py` 定义 → 组件 `from ..enums import` 引用 → 签名标 `Union[新枚举, str]` → `convert_enum` 转换 → `ui/__init__.py` 导出。
- **尺寸 / 语义色解析**：尺寸走 `ui/_metrics.py`（`control_metrics` / `text_metrics` / `tag_metrics`…），颜色走 `ui/_component_tokens.py` resolver；组件**不得**维护 `_SIZE_CONFIG` / `_TYPE_PREFIX` 映射表。`size` 优先级：具体值 → 组件覆盖 → `size` 档位 / 组件 schema 默认。

> 全部枚举一览、控件三档映射值、token 家族与 metrics 函数表见 [GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md#enum-全量与尺寸语义色解析)。

## 属性 setter 中的缓存清理

响应式属性更新时，property setter 负责清理缓存并触发重绘 / 重布局（`_wrap_property_setter` 已处理绑定，setter 只管业务逻辑）：

- setter 必须做相等守卫（`if self._xxx != value`），避免不必要的重绘。
- setter 必须调用 `request_repaint()` 或 `request_layout()` 保证视觉更新。
- 缓存清理（如 `_measured_size = None`、`_lines = []`）在 setter 中完成，而非单独钩子方法。

```python
@text.setter
def text(self, value):
    if self._text != value:
        self._text = value
        self._measured_size = None
        self._lines = []
        self.request_layout()
```

## 测试原则

**所有测试必须通过 `uv run pytest` 执行**，禁止全局 `pytest` / `python -m pytest`（依赖隔离、可复现、与 CI 一致）。

- 单文件：`uv run pytest tests/ui/display/test_button.py`；全量：`uv run pytest`。
- 回归 bug 必须带用例；新增组件测试要求（默认值 / 枚举字符串 / 尺寸档位 / 布局约束 / 命中 / 事件 / 主题切换）见 [CHECKLIST_component.md](docs/CHECKLIST_component.md) §3。

## 本地质量门禁

**每次改动后、提交前必须执行以下三条命令，全部通过才算完成：**

```bash
uv run ruff check src tests examples   # 1. lint（0 错误基线）
uv run mypy src                        # 2. 类型检查（0 错误基线）
uv run pytest                          # 3. 测试（headless 默认）
```

| 检查项 | 基线 |
|:---|:---|
| `ruff check src tests examples` | 0 错误 |
| `mypy src` | 0 错误（256 文件；仅 D2D / DComp 渲染器保留 override） |
| `pytest` | 全绿（约 80s；`windows_gui` 真实后端需 `--windows-gui` 或 `TINY_GUI_REAL_WINDOW_TESTS=1`） |

**示例冒烟**：`tests/example_smoke/` 覆盖 `examples/**/demo_*.py`；新增 / 删除演示必须同步 `tests/example_smoke/demo_manifest.py`；窗口型演示提供 `create_demo_window()`（或 `create_app()`）；会拉起真实系统对话框的演示登记到 `CLICK_EXCLUDED_DEMOS`；可用 `-m "not demo_click_smoke"` 跳过点击 smoke。

**修复顺序**：`ruff --fix` → `mypy` → `pytest` 全量回归。

## 日志使用规范

**所有日志必须通过 `tiny_gui.core.logger` 的统一 `logger` 实例**；禁止 `print`、`logging.getLogger(__name__)` / `basicConfig`、模块级 `logging.warning/info/error`（会绕过统一配置）。

| 级别 | 场景 |
|:---|:---|
| `debug` | 详细调试信息 |
| `info` | 关键流程节点 |
| `warning` | 可恢复异常、降级行为、不推荐用法 |
| `error` | 影响功能但可继续运行 |
| `exception` | `except` 块中记录（自动附堆栈） |

> 各层导入路径表与示例见 [GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md#日志使用示例)。

## 文档索引

| 文档 | 内容 |
|:---|:---|
| [README.md](README.md) | 使用指南、组件库、快速开始 |
| [docs/CHECKLIST_component.md](docs/CHECKLIST_component.md) | 43 项检查清单、陷阱速查、新建组件交付协议、历史事故回归 |
| [docs/GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md) | 从本文移出的代码示例、实现细节、Enum / 令牌对照表 |
| [docs/GUIDE_layout.md](docs/GUIDE_layout.md) · [GUIDE_rendering.md](docs/GUIDE_rendering.md) · [GUIDE_animation.md](docs/GUIDE_animation.md) · [GUIDE_event.md](docs/GUIDE_event.md) · [GUIDE_overlay.md](docs/GUIDE_overlay.md) · [GUIDE_reactive.md](docs/GUIDE_reactive.md) · [GUIDE_lifecycle.md](docs/GUIDE_lifecycle.md) | 各主题教程 |
| [docs/CHEATSHEET_*.md](docs/) · [docs/MIGRATION_*.md](docs/) · [docs/adr/](docs/adr/) | 速查表 / 迁移对照 / 架构决策记录 |

> 新增文档时同步本表；文档叙事纪律见文首。
