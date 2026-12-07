# Tiny GUI 开发要求

> 最后校验：2026-12-07（tiny_gui 0.21.0；ComponentToken 全量 / antd parity 6.6.8；后台任务进程载体；
> 本文只保留不可协商的架构契约与禁则；细节见文末「文档索引」）
> 规则与代码冲突时以代码为准，并回来修正本文。
> 文档叙事：用户叙事只用「内容 / 浮层 / 层 / 服务」；`OverlayHost` 等宿主概念只出现在架构 /
> 高级章节（AGENTS、ADR、GUIDE_overlay 的「高级」「内部模型」）；review 用
> `grep -n OverlayHost README.md docs/GUIDE_overlay.md` 逐条核对归属章节。

## 0. 任务路由（先看这里）

| 我要… | 先读 | 配套文档 |
|:---|:---|:---|
| 写 / 改组件 | §5 §6 §10–§12 §17–§19 + 红线 | [CHECKLIST_component.md](docs/CHECKLIST_component.md) |
| 视觉设计 / 视觉评审 | §6 §10 §17 §18 | [GUIDE_design.md](docs/GUIDE_design.md)（antd v6 基准） |
| 布局 / 尺寸 | §5 §19 | [GUIDE_layout.md](docs/GUIDE_layout.md) |
| 主题 / 颜色 / 令牌 | §6 §17 | [GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md) §6 · [GUIDE_design.md](docs/GUIDE_design.md) §2 |
| 事件 / 命中 / 光标 | §9 §18 | [GUIDE_event.md](docs/GUIDE_event.md) |
| 浮层 / 弹窗 / 服务 | §13 | [GUIDE_overlay.md](docs/GUIDE_overlay.md) |
| 动画 | §8 | [GUIDE_animation.md](docs/GUIDE_animation.md) |
| 平台 / 渲染后端 | §7 | [GUIDE_rendering.md](docs/GUIDE_rendering.md) + [ADR 0003](docs/adr/0003-renderer-interface.md) |
| 多窗口 / App · 响应式 | §24 · §4 §21 §23 | [GUIDE_lifecycle.md](docs/GUIDE_lifecycle.md) · [GUIDE_reactive.md](docs/GUIDE_reactive.md) |
| 交付 / 提交前 | 交付与质量门禁 | [CHECKLIST_component.md](docs/CHECKLIST_component.md) §3 |

## 0.1 组件红线 12 条（违反即返工）

1. 布局只走 `layout(constraints)`，出口 `constraints.constrain()`；子组件必须 `layout()` → `set_bounds_internal(x, y, w, h)`（§5 / §19）。
2. 渲染用局部 (0,0) 坐标；绘制范围超出布局矩形必须重写 `paint_bounds()`（§18）。
3. 视觉矩形与命中矩形分离（`_icon_rect()` / `_hit_rect()`）；命中前先做区域守卫，负局部坐标不得 `int()` 截断（§18）。
4. 颜色 / 字号 / 间距 / 圆角只读主题 token 或 `ui/_metrics.py`，禁止硬编码（§6 / §17）。
5. 枚举参数 `Union[Enum, str]` + `convert_enum`；内部只比枚举，不预留未实现成员（§15）。
6. 样式 / 尺寸参数默认 `None`，经 `effective_xxx` 统一出口，具体值优先（§17）。
7. 所有构造参数都有 property；机械样板用 `reactive_attr`（§11 / §12）。
8. 便捷事件回调接收原生 `Event`；容器悬停 / 移出用目标阶段监听（`capture=True` 会收到子组件 LEAVE，§9.2 / §22）。
9. 沿 `logical_parent` 冒泡的面板事件先判 `event.target is not self`（§9.4）。
10. 动画用核心设施；直接 `Animatable` 每帧 `request_repaint()`；浮层显隐只用绘制期属性（§8.4 / §8.5 / §8.7）。
11. 包装 / 效果组件布局透明代理：父约束原样下传，自身尺寸取子组件 `layout()` 返回值（§8.3）。
12. `disabled` 只禁交互，不覆盖语义色（§6 / §10）。

## 架构原则

### 1. 分层架构与职责分离

系统严格划分为三层，各层通过明确接口交互；**严禁反向依赖与跨层业务逻辑**。

| 层级 | 职责 | 示例模块 |
| :--- | :--- | :--- |
| **平台层 (Platform)** | **翻译与转发**：OS API → 统一 `Event` → `Window`；**严禁任何 UI 业务逻辑**。 | `window_manager.py` / `rendering.py` |
| **窗口层 (Window)** | **调度与管理**：生命周期、渲染循环、焦点与浮层宿主；`OverlayHost` 是唯一直接子组件。 | `ui/window/window.py` / `ui/overlay/host.py` |
| **组件层 (Component)** | **自治与表现**：自身布局、事件响应与渲染。 | `ui/core.py` 等 |

- **平台层不感知焦点**：键盘事件交给 `Window`，由 `FocusManager` 决定接收者。
- **一棵声明树，两种父链**：布局 / 绘制 / 命中跟随 `parent`（宿主层），声明 / 事件 / context 跟随 `logical_parent`（§13）。
- **z 序唯一来源**：条目插入序；层名不参与 z 序。

### 2. 逻辑像素与 DPI 缩放

框架全面采用**逻辑像素**：`offset_x/offset_y`（相对）、`x/y`（绝对）、`width/height` 均为逻辑像素（浮点数）；渲染层按窗口 DPI 转为物理像素，组件无感知。**严禁用物理像素做组件布局计算**。

### 3. 组件自治与生命周期

- **自包含渲染**：`render` 独立完成绘制，不依赖外部上下文状态。
- **生命周期**：`before_mount` / `on_mount` / `on_unmount` 负责资源初始化与清理。
- **绑定可重建**：`unmount()` 只清理订阅、保留绑定 getter，再次 `mount()` 自动重建；生命周期 effect（`create_effect`）是销毁语义，需在 `on_mount` 重建。
- **三阶段事件流**：Web DOM 标准；`on()` 在目标 + 冒泡触发，`on(capture=True)` 只在捕获触发；任何阶段可 `stop_propagation()`。

### 4. 响应式数据驱动

- **Signal & Memo**：用 `Signal` / `Memo` 管理组件状态。
- **自动订阅**：property setter 由 `_wrap_property_setter` 自动包装；赋值时识别响应式值并创建订阅，触发 `request_layout()` / `request_repaint()`；组件只接收最终纯值。
- **布局脏组**：`request_layout()` 归因到布局脏组（分层渲染下 `BASE_LAYER` 或条目根，§13.1 / ADR 0008），下一帧只重排该组；结构性变化（resize / 主题 / 建层 / 归因不可靠）回退整窗布局。`request_repaint()` 只标重绘。

#### 响应式属性传递规范

**核心原则：组件不自行解析 callable，所有响应式绑定由 `_wrap_property_setter` 自动处理。**

- 构造器直接对 property 赋值；组件内部（`_get_text()` / `render()`）**不得**判断 `callable()`，否则双重解析。
- 属性只接收**静态值**或**响应式对象**（Signal / Memo getter），不接受普通 `lambda`；包装 setter 自动区分并创建订阅。
- **Demo 规范**：需要响应式更新用 `create_signal()`，派生展示用 `create_memo()` 后传 getter。

> 示例见 [GUIDE_implementation_patterns.md §4](docs/GUIDE_implementation_patterns.md#4-响应式属性传递)。

#### 严禁组件自行处理响应式订阅

**组件不得导入 `is_reactive`，不得在业务逻辑中调用 `create_effect` 处理属性绑定，不得自行判断 / 创建响应式订阅。** 绑定判断只由 `_wrap_property_setter` → `bind()` 完成。

| 禁止行为 | 说明 |
|:---|:---|
| 导入 `is_reactive` / `if is_reactive(value):` | 只有 `_wrap_property_setter` 和 `bind` 可以判断 |
| `create_effect` 用于属性绑定 / 持有原始 signal / 追踪 `_reactive_xxx` | 属性绑定由框架自动处理；控制流组件除外 |

`create_effect()` 只用于**生命周期副作用**（`on_mount` 监听外部数据 / 日志，卸载自动清理）。

### 5. Flutter 风格单次约束驱动布局

> **"Constraints go down. Sizes go up. Parent sets position."**

**Flutter 语义词汇（0.14）**：`Row` / `Column` / `Flexible` / `Expanded` / `Spacer` / `Wrap` / `Stack` / `Align` / `Padding` / `SizedBox` / `Container`；AntD 栅格与 CSS 参数已删除 / 拒绝；**引擎不动**：单趟布局与 `set_bounds_internal` 语义不变。

1. **唯一布局入口**：`layout(constraints)` 是计算尺寸的唯一方法。
2. **约束向下、尺寸向上**：父创建约束调用子 `layout()`，子返回实际尺寸。
3. **父决定位置**：布局完成后用 `set_bounds_internal()` 设置子位置。
4. **单次布局**：每个子组件每帧只 `layout()` 一次，不用返回值做事后尺寸覆盖。
5. **约束闭合**：出口统一 `constraints.constrain(w, h)`。

**必须**：flex STRETCH 第一遍即传 tight 交叉轴约束；固定尺寸容器用 `additional.enforce(constraints)` 取交集；用户尺寸经 `effective_xxx` 在 `get_preferred_size()` 返回。
**严禁**：`render()` 中算尺寸；忽略父约束；`layout()` 中遍历父链；同一子组件每帧 `layout()` 超过一次；改写父分配尺寸。
**尺寸先测内容**：内容驱动容器必须先用 `get_preferred_size()` 测内容宽度，**不得用可用宽度均分代替测量**（均分会把两字标签拉到 250px）；放不下才退等分兜底。

### 6. 主题与令牌契约

> 视觉设计规则（配色 / 字阶字重 / 间距 / 圆角 / 阴影 / 动效 / 暗色·紧凑 / 状态矩阵）以
> [GUIDE_design.md](docs/GUIDE_design.md) §2/§3 为**唯一来源**；本节只保留令牌架构与不可协商的
> 实现禁则。冲突时：ADR 0006（令牌架构）> 本节（令牌契约与禁则）> GUIDE_design（视觉细则）。

**四层模型**：`SeedTokens` → Map → Alias → Component。

- **消费**：组件只读 Alias + Component token；**Map 可覆盖不可读**。颜色走 resolver（`button_colors` / `tag_colors` / `alert_colors`），尺寸 / 间距走 `_metrics.py`；禁止拼 Map token 名。语义色命名固定 `X` / `X_bg` / `X_bg_hover` / `X_border` / `X_border_hover` / `X_hover` / `X_active` / `X_text*`，自定义 `color=` 用 `make_variants(...)` 派生。
- **ComponentToken**：组件经 `resolve_component_tokens()` 读 token；`TOKEN_META` 覆盖每个 schema key，新增 key 补测试；raw style 颜色走 `resolve_style_color()`；antd parity 锁 6.6.8。
- **覆盖与切换**：`SeedTokens` → `Theme(seeds)` → `theme_manager.register`；`overrides` token 级覆盖（未知 key 抛 `ValueError`）；切换一律 `set_theme(注册名)`；优先级 **实例参数 > 组件覆盖 > size 档位 / schema 默认**；尺寸 `int` / `float`（非 bool、有限、≥ 0）；实例颜色与 ThemeScope 见 §6.8
- **动态切换**：render / layout 时动态读取；禁止在类属性 / 模块常量 / `__init__` 默认参数缓存主题值；`effective_xxx` 默认参数一律 `Optional = None`。
- **禁则**：颜色 / 字号 / 行高 / 间距 / 圆角只读 `current_theme` / resolver / `_metrics.py`，**禁止硬编码**，禁止 `_SIZE_CONFIG` / `_TYPE_PREFIX`；`disabled` **只禁交互、不覆盖语义色**；compact 尺寸只读 `theme.*` / `_metrics.py`。状态矩阵与状态色细则见 [GUIDE_design.md](docs/GUIDE_design.md) §3.2 与 [GUIDE §6.3](docs/GUIDE_implementation_patterns.md#63-组件状态矩阵新增改组件必须遵循)。

### 7. 平台无关性目标

平台抽象边界必须保留，**去 hwnd 化的渲染目标抽象按 ADR 0003 暂缓**（由第二个真实后端驱动，不凭猜测提前设计）。

- **抽象接口**：平台功能必须通过 `ISystem` / `IWindow` / `IMessageLoop` / `IRenderer` / `IGraphicsContext` 定义；`WindowManager` 只是各后端内部助手。
- **句柄不透明**：`window_handle` 是**不透明 token**，渲染器之外不得解释；UI 层不得新增 `Window.hwnd` 读取（两个受限逃逸口由 `Window` 持有）。
- **逻辑下沉**：输入法、拖拽选择等复杂交互放组件层 / 窗口层。
- **后端契约**：生产后端仅 Windows（DComp 分层 / D2D 单层，按 `TINY_GUI_RENDERER`）；惰性解析 + 候选链（`TINY_GUI_BACKEND`）；新增后端必须实现四个接口 + `get_backend_capabilities()` 并接入 `tests/platform/conformance/`。

> 现状、能力表与新增后端检查表见 [GUIDE_implementation_patterns.md §7](docs/GUIDE_implementation_patterns.md#7-平台后端现状) 与 [ADR 0003](docs/adr/0003-renderer-interface.md)。

### 8. 帧调度与动画系统

#### 8.1 帧调度

框架采用 **Flutter VSync 驱动模型**：动画不阻塞交互、空闲自动停帧；帧节拍单通道驱动。

- **驱动**：首选 `FrameClock`（`DwmFlush` 对齐垂直同步）；不可用或 `TINY_GUI_FRAME_CLOCK=timer` 时退 `SetTimer` + `WM_TIMER`（受 15.6ms 量化，只作兜底，**不得**作为新平台默认帧时钟）。
- **防重复与挂起**：`_frame_scheduled` / `_frame_timer_active` 保证当前帧未完成不重复调度；不可见窗口 `_suspend_frame_loop()` / `_resume_frame_loop()`。
- **Delta 钳制**：`AnimationManager._MAX_DELTA = 1/15`（~67ms）。

> 时序与实测数据见 [GUIDE_rendering.md](docs/GUIDE_rendering.md) §2.2/§3/§5。

#### 8.2 定时任务与动画的边界

| 变化性质 | 机制 | 空闲开销 |
|:---|:---|:---|
| 每帧连续变化（透明度 / 位移 / 旋转） | 动画系统（`AnimationController` / `AnimatedProps`） | 动画期间 60fps（合理） |
| 定时点触发（N 秒后隐藏 / 切换 / 闪烁） | `window.timer_manager.set_timer` / `set_interval` | **零渲染** |
| 事件驱动瞬时变化（hover / 拖拽 / 滚动） | 单次 `request_repaint()` | 零渲染 |

UI 更新必须在主线程（`set_scheduler()`）。**严禁定时任务借用动画帧循环**：定时用 `timer_manager`，不得让 `is_animation_active()` 恒 True，也不得 `set_interval(cb, 16)` 充当帧循环。

#### 8.3 隐式动画：AnimatedProps

`AnimatedProps`（`ui/display/animated_props.py`）是唯一的属性驱动隐式动画组件：包裹任意组件、逐帧把目标属性 kwargs 写入子组件，**子组件对动画零感知**。

- **失效职责在子组件**：逐帧 `setattr`，不调用 `request_repaint` / `request_layout`。
- **布局透明代理**：`layout()` 把父约束**原样下传**，自身尺寸取子组件 `layout()` 返回值；按自身收缩会让填充型子组件没有动画余量（历史 bug：对齐动画不生效）。
- **属性与触发**：目标属性必须存在且可插值，否则构造 / `update()` 抛 `ValueError`；构造 kwargs 是默认快照，只有 `update()` 启动动画；触发参数 `animate_on_mount` / `repeat` / `auto_reverse` / `keep_repeat_on_update` / `stop()`。
- **动画目标**：配置型属性（`preferred_width` / `preferred_height`），而非布局结果 `width` / `height`。

#### 8.4 核心能力优先（禁止自造轮子）

组件实现机制性能力（动画、定时、焦点、浮层、主线程调度）时**必须使用核心层设施，禁止手写等价机制**：逐帧连续变化 → `AnimationController` + `Tween` / `CurvedAnimation` 或 `AnimatedProps`；定时点 → `window.timer_manager`；焦点 / 鼠标捕获 → `focus_manager`；浮层 → `ui/overlay/` 与 `Window.show_overlay()`；主线程 / 后台 → `event_loop.post_event` / `run_in_background`；属性绑定 → `_wrap_property_setter`（§4）。

**禁止**：`time.time()` / `time.monotonic()` 手工插值；`set_interval(cb, 16)` 当帧循环；`threading.Timer` / 自建线程做 UI 定时；自建 easing / lerp（用 `Curves` / `Tween` / `ColorTween`）。`time.*` 仅允许用于性能统计与平台输入时序守卫（如 IME）。

**动效策略与令牌统一走 `ui/motion.py`**（`should_animate` / `should_animate_status` / `motion_duration` / `motion_curve` / `MotionValue`），浮层显隐用 `ui/overlay/_motion.py`；禁止自建动效开关或快照时长。**装饰动效判 `should_animate()`（`reduced` 停），状态循环（loading / Progress / Skeleton）判 `should_animate_status()`（仅 `off` 停）；偏好须挂载前读取**（GUIDE_animation §8.1）。`dispose()` / `revive()` 须成对（§8.3）。

#### 8.5 直接 Animatable 的逐帧失效义务

**直接实现 `Animatable`（注册到 `AnimationManager`）的组件，必须在 `on_animation_frame`（或 controller listener）中对本帧变化的可视区域调用 `request_repaint()`。**

分层渲染下绘制由脏标记驱动：`paint_layers` 经 `should_paint_layer` 跳过干净视觉组，脏标记只能由 `request_repaint()` / `request_layout()` 上报（`mark_layer_dirty`）。只改内部状态不逐帧失效 → 帧循环空转、所在层永不重绘（历史症状：`demo_loading` 仅滚动时转动）。

- **无需额外处理**：单层 / headless 整窗重绘；setter 驱动的动画（`AnimatedProps` / `Collapse`）由子组件失效。
- **暂停协议（白名单）**：只有"恢复可见后可续播"的循环动画（`_LoadingBase`）实现 `Animatable.is_animation_paused()`；依赖 `on_end` 清理的退场动画**不得**实现。
- **收尾帧**：淡出最后一帧虽已 `visible=False`，`paint_layers` 仍对「隐藏但 `should_paint_layer` 为真」的浮层组绘制一次（清空表面）。

> 机制与已接入清单见 [GUIDE_animation.md](docs/GUIDE_animation.md) §5。

#### 8.6 时间单位约定

| 场景 | 单位 | 命名 | 示例 |
|:---|:---|:---|:---|
| UI 组件 / 服务公开参数（动画、延迟、自动关闭、轮播间隔） | 秒（`float`） | 无后缀，docstring 标注「秒」 | `duration=0.3` / `delay=0.3` / `interval=3.0` |
| `TimerManager`、平台 / OS 接口 | 毫秒（`int`） | `_ms` 后缀 | `set_timer(cb, interval_ms=...)` / `timeout_ms` |
| 内部毫秒常量 | 毫秒 | 大写 `_MS` 后缀 | `_BLINK_INTERVAL_MS` |

- **边界转换**：UI 层调度定时器时显式 `int(seconds * 1000)`；不得把毫秒值直接作组件参数。
- **零值语义**：`duration=0` 表示不自动关闭；新增时间参数必须显式定义零值行为。
- **禁止**同一语义在不同组件混用秒与毫秒。

#### 8.7 浮层动画：绘制期属性优先

**浮层显隐、堆叠让位、淡入淡出只使用绘制期属性（opacity / transform / scale / clip / 内部绘制几何），动画帧禁止 `request_layout()`。**

- **显隐 / 让位**：进度写入内部状态，`render` 读取；堆叠让位用已算出的布局快照在 render / 命中时平移绘制，不逐帧重排。
- **布局动画**（滚动吸附、`Collapse`、`AnimatedProps` 改布局属性）允许 `request_layout()`，但必须落在**条目级布局根**内（ADR 0008）：只重排该条目、只标脏该条目视觉组，不得触发整窗布局 / `mark_all_layers_dirty`。
- **滚动偏移**必须按 §18 在 layout 中烤进子组件 offset；禁止新增绘制期平移 / `get_child_offset()`。
- **验收**：分层渲染下动画稳定帧 tokens 只含条目层、不含 `BASE_LAYER`，`mark_all_layers_dirty` 不增加。

### 9. 事件处理

#### 9.1 消息到事件

```
Windows 消息循环 → window_proc → _handle_special_message（WM_PAINT / WM_TIMER / WM_DESTROY）
  → _convert_message_to_event → IRootHost.dispatch_event → Window.handle_event
  （捕获 Window→目标 → 目标 → 冒泡 目标→Window）
帧节拍线程（FrameClock）→ IRootHost.post_frame_callback → event_loop.post_event
  → Window 帧交付（_deliver_frame → on_animation_timer）
```

- **优先级**：用户输入 > 事件队列帧交付 > `WM_PAINT` > `WM_TIMER`（无 DWM 时兼作帧回退）。
- **特殊消息**：`WM_PAINT` 必须立即处理并 `EndPaint`；`WM_DESTROY` 必须清理资源、释放窗口并发送 `WindowEvent.CLOSED`。

> 消息表与帧节拍细节见 [GUIDE_event_priority.md](docs/GUIDE_event_priority.md)。

#### 9.2 三阶段事件流

事件传播遵循 **Web DOM 标准**：捕获 → 目标 → 冒泡。

| API | 阶段 | 传播方向 | 典型用途 |
|:---|:---|:---|:---|
| `on(event_type, cb)` | 目标 + 冒泡 | 组件自身 + 从内到外 | 组件事件处理、事件委托 |
| `on(event_type, cb, capture=True)` | 捕获 | 从外到内 | 拦截事件、阻止到达子组件 |
| `off(event_type, capture=False)` | — | — | 移除对应阶段监听 |

**拦截两个层面**：hit-testing（重写 `find_component_at` 返回自身：遮罩 / 禁用区域）与事件传播（`on(capture=True)` + `stop_propagation()`）。**拦截子组件交互用 hit-testing，而非 capture。**

**关键规则**：

- 任何阶段 `stop_propagation()` 都会停止后续所有传播。
- **ENTER / LEAVE 沿公共祖先链分发且不冒泡**（对齐 DOM）；移出窗口沿悬停路径逐层派发 LEAVE。
- **容器悬停 / 移出必须用目标阶段监听**：`capture=True` 会收到子组件自身的 LEAVE，把"移入子组件"误判为整体移出（历史 bug：InputNumber 步进按钮悬停消失）；容器自行维护 `_hovered`。
- **CLICK 仅在按下 / 释放命中同一目标时合成**；双击按目标隔离。
- **逻辑鼠标捕获与平台联动**：`request_mouse_capture()` 同步平台 SetCapture。
- **同一组件同一事件类型可注册多个监听器**：`on()` 追加不覆盖，`off(type, callback)` 移除单个。

#### 9.3 坐标系与事件对象

- 鼠标事件坐标（`event.mouse.x/y`）是**窗口客户区逻辑像素**；handler 内用 `event.local_x/local_y`，**禁止**手写 `event.mouse.x - self.x`，**禁止**调 `get_absolute_position()` 换算。
- **禁止修改 `event.mouse` / `mouse_data`**，自行计算本地坐标。
- `event.target`（固定）/ `event.current_target`（当前处理组件）；`stop_propagation()` / `prevent_default()` / `is_stopped`。

#### 9.4 树的双重身份（宿主父 vs 逻辑父）

浮层被宿主 `adopt` 后，**渲染父组件与生命周期父组件分离**：

| 关注点 | 跟随 | 说明 |
|:---|:---|:---|
| 布局 / 绘制 / 命中 / 绝对坐标 / 悬停 ENTER-LEAVE | `parent`（宿主层） | 浮层按条目插入序参与视觉与命中 |
| 事件捕获 / 冒泡 / `use_context` / owner 级联 / 生命周期归属 | `logical_parent`（声明处） | 浮层内部点击可冒泡回页面 handler |

- `logical_children` 是**只读投影**，绝不驱动 layout / mount / unmount。
- 外点关闭由宿主处理（`dismiss_on_outside_click`），**锚点触发器矩形内不算外部**；是否消费该击由 `consume_outside_press` 决定（默认 False 放行）。
- **面板 / 级联菜单事件守卫**：沿 `logical_parent` 冒泡的面板事件处理前必须判 `event.target is not self`，否则父面板按自身局部坐标判 hover 为空、把刚展开的子面板裁掉（历史 bug：ContextMenu）。
- **触发器守卫**：面板开关判定要检查事件坐标是否落在触发器矩形内，否则首击关闭或选完重开（历史 bug：RangePicker）。

> 命中三态与外点关闭细节见 [GUIDE_overlay.md](docs/GUIDE_overlay.md)「命中与焦点协议」。

### 10. 参数三层分类原则

判断标准：**框架代码是否需要读取该属性？** 框架读 → 基类管；框架不读但多组件共享 → 通用规范；框架不读且组件独有 → 私有参数。

- **Layer 1（基类）**：`key` / `id` / `renderer` / `offset_x, offset_y` / `x, y` / `width, height` / `visible` / `disabled` / `parent, _children` / `_position_dirty` / `on_click` 等回调。基类参数必须精简。
- **Layer 2（子类统一规范）**：样式覆盖 `type` / `size` / `color` / `font_size` / `border_radius` / `height` 默认 `None`；行为参数 `on_change` / `on_close` / `child` / `children` / `items` 有默认值，运行期可赋值 / 替换 / 置 `None`。
- **Layer 3（组件私有）**：布局（`padding` / `spacing` / `margin` / 对齐）、内容（`text` / `placeholder` / `checked` / `value`）、外观（`only_text` / `round` / `plain`）。

**规则**：`padding` / `spacing` 不属于基类；子类 `super().__init__(**kwargs)` **禁止传业务参数**；构造器顺序 = 基类 → 通用 → 样式覆盖 → 私有 → 行为 → 子组件；样式默认一律 `None`；`disabled` 用基类属性（`enabled` 只读取反），不重复定义 `_disabled` / `_enabled` / `visible`。

**表单值命名**：值绑定统一 `value`；布尔勾选统一 `checked`；展示文本 `text`；语义子集可用自描述名（`target_keys` / `percent` / `count` / `data_source`）。

### 11. 属性赋值规范

组件属性分两类：**声明式属性**（`reactive_attr`，首选）与**手写 property**（含额外逻辑）；两类都由框架统一处理响应式绑定，构造器直接赋值。

- **声明式**：`reactive_attr` 封装「相等守卫 / 枚举转换 / 失效通知 / 响应式绑定」；`super().__init__()` 后直接赋值，**无需前置字段初始化**。
- **手写 property 保留场景**：setter 含缓存清理、子组件重建、钳制 / 校验、多字段联动、计算默认值 / 只读派生（`effective_xxx`、`Modal.visible`）。

**依赖字段初始化**：setter 在相等守卫中读私有字段时，该字段必须在第一次 setter 调用前初始化，且**禁止在 `super().__init__()` 之前**；统一放在 `super()` 之后并注释。**唯一例外**：基类 kwargs 循环会在 `super()` 期间调用同名 setter（`Window` 的 `title/width/height`、`Modal.visible`、picker 虚拟钩子），须前置初始化并注释。

**赋值顺序与例外**：① 按依赖顺序赋值；② init 阶段 setter 条件不满足时直接赋私有字段；③ 内建同名参数（`max` / `min`）不作 property 名；④ `width` / `height` 是布局结果，用户尺寸走 `preferred_width` / `preferred_height` / `effective_xxx`；⑤ 非 property 状态直接赋私有字段；⑥ 控制流组件（Switch / Match / Show / For / Index / ErrorBoundary）的 `create_effect` / `_is_reactive` 不受本规范约束。

### 12. Property 定义规范

组件必须为所有 `__init__` 参数提供**声明式属性**或**手写 property**。

- **首选 `reactive_attr`**：`default`（惰性默认值）、`invalidates`（`"layout"` / `"repaint"` / `None`）、`enum`（经 `convert_enum`）。
- **invalidates**：尺寸 / 文本 / 内边距 / 换行 / 行列数 / 对齐 / 布局参与项 → `"layout"`；颜色 / 边框 / 透明度 / 纯视觉状态 → `"repaint"`；无渲染影响 → `None`。
- **类型注解**（mypy 0 错误基线）：Optional 具体值与 int 默认值赋 float 必须显式注解；枚举参数构造器保留 `convert_enum`。
- **手写 property 必须**：相等守卫；`request_repaint()` / `request_layout()`；枚举走 `convert_enum`；缓存清理在 setter 内完成。
- **计算默认值走 `effective_xxx`**（§17），render / layout 只读 `effective_xxx`。
- **构造期依赖**：新增 property 前确认子组件是否在构造 / setter 中读取它（如 `preferred_height` 必须先于 `options` / `value` 赋值）；被依赖属性先赋值并注释。

### 13. 浮层宿主（OverlayHost）与浮层组件

浮层模型：**一棵声明树 + `OverlayHost` 组件 + 有序命名层**（ADR 0004）。
浮层不是"栈里的特殊对象"，而是组件树中的真实节点；宿主只负责放置/层级/生命周期。

#### 13.1 目标模型

```
Window
└── OverlayHost                      # 唯一直接子组件（tight 窗口）
    ├── BaseLayer                    # 内容区（多子组件）
    ├── OverlayLayer "loading" / "modal" / "message" / "notification"
    └── OverlayLayer "popover" / "tooltip" / "fullscreen"
```

- **z 序唯一来源**：条目插入序（底 → 顶）；新 adopt / `show()` / 服务新增条目追加到栈顶；**层名与层顺序不参与 z 序**，调整顺序用 `to_front` / `to_back`。
- **层是语义预设**：`layers=` 只决定默认 barrier / focus_trap 与容器归属；`LAYER_ALIASES` 把 `dropdown` / `fixed` / `sticky` 解析为 `popover`。
- **命中三态**：按插入序反向——命中浮层组件 → 该组件；barrier 条目未命中 → `None`（不穿透）；其余 → `BaseLayer` → fallback。
- **视觉组与嵌套**：内容区 → `BASE_LAYER`，每个可见条目一个 token（条目根自身）；嵌套宿主不是独立视觉组；`OverlayHost.of(component)` 沿 `logical_parent` 找最近宿主。
- **浮层动画**：显隐 / 让位 / 淡入淡出只用绘制期属性；布局动画必须落在条目级布局根内（§8.7、ADR 0008）。

#### 13.2 公开 API

| API | 说明 |
|:---|:---|
| `window.overlay_host` · `window.overlays` | 宿主组件（唯一内容根）/ 活动浮层（插入序元组，底 → 顶） |
| `window.show_overlay(component, layer=..., placement=..., barrier=..., owner=..., dismiss_on_outside_click=..., consume_outside_press=...)` | 命令式采用，返回 `OverlayHandle` |
| `OverlayHost.adopt / release / dispose` | 采用 / 隐藏保留层 / 摘层销毁（幂等） |
| `OverlayHost.sync_focus_trap()` | 焦点陷阱协议（进入/延迟进入/归还/嵌套）；组件在 `show`/退场收尾/`on_mount` 后调用 |
| `OverlayHost.set_focus_scope / clear_focus_scope / focus_scope_root` | 非 barrier 焦点作用域：Tab 限制在作用域条目子树（无焦点件 no-op）；Picker 等 popover 使用，barrier trap 优先 |
| `OverlayHandle` | `component` / `is_open` / `is_adopted` / `close` / `dispose` / `to_front` / `to_back` |
| `Overlay` · `OverlayComponent` | 声明式包装器 / 浮层组件基类（显隐语义 + `default_layer`） |
| `window.message / notification / loading / modal / modal_mask / drawer / fullscreen` | 窗口级服务（懒创建；跨页面） |

#### 13.3 生命周期契约

| 层级 | 动词 | 语义 |
|:---|:---|:---|
| 组件 | `show()` / `hide()` / `open=` | 可见性（不提供 `close` / `toggle` / `is_open`） |
| 宿主 / 句柄 | `adopt` | 采用（建 / 复用层并挂载） |
| 宿主 / 句柄 | `release`（= `close()`） | 出层并隐藏，实例与层保留 |
| 宿主 / 句柄 | `dispose` | 摘层 + 卸载（终态） |
| 状态 | `handle.is_open` / `is_adopted` | 组件可见（含退出动画帧）/ 仍在宿主层内 |
| Message | `destroy(id 或 MessageItem)` / `destroy()` | 移除指定条目 / 清空全部（不是出层） |

- **`hide()` ≠ `close()`**：前者只切可见性（条目仍在层内），后者 release 出层但保留实例与层；**release ≠ 销毁**，**dispose 是终态**（再次 adopt 抛 `RuntimeError`）。
- **焦点归属**：barrier + `focus_trap` 条目打开移入焦点（无焦点件时延迟），关闭/release/dispose 归还；Modal / Drawer / Fullscreen 走 `sync_focus_trap()`，Drawer `keyboard=True` 时 ESC；Picker 用 `set_focus_scope()` 限制 Tab。
- **惰性采用 + 显示即置顶**：挂载不建层，首次 `show()` 才 adopt；`show()` / 重复 adopt / 服务新增条目移到全局栈顶。
- **采用即挂载 / owner 级联**：adopt 在调用方 context 内 `mount()`；owner 卸载时 `dispose_owned_by(owner)` 级联销毁名下浮层。
- **窗口销毁统一卸载**：`Window.unmount()` 由组件树统一卸载；`add_child` / `insert_child` / `replace_child` 在父已挂载时自动挂载。

#### 13.4 服务（window 级）

- 窗口级服务：`window.message` / `notification` / `loading` / `modal` / `modal_mask` / `drawer` / `fullscreen`；条目不提供 `owner`，页面级用 `owner=page`；**可复用组件内禁止取 `window.<service>`**。
- **三族返回 / 关闭**：条目族用 `destroy(...)`；单例族用 `hide()` / `exit()`；一次性浮层族返回 `OverlayHandle`，关闭后延迟自动销毁。
- **时长与回调**：`duration` 单位为**秒**，`0` 表示不自动关闭；`on_close` 在条目移除后回调一次。
- **Message / Notification 分工**：service（队列 / 上限 / 定时器）+ view（`append_item` / `add_item` 只做低层增删）。
- **per-window**：不是全局单例；窗口销毁清理其定时器 / 视图 / 层条目；服务条目与自定义浮层共享插入序 z 序。

#### 13.5 禁止项

- 禁止业务代码调用旧栈 / 管理器 API（`content_stack` / `overlay_manager` / `push` / `pop` / `_overlay_layer_name`）；0.8 已删除。
- 禁止依赖层名 / 层顺序推导 z 序——调整顺序用 `to_front` / `to_back`。
- 禁止在浮层内直接读 `get_root_window()` 做手工定位（用 `placement=`）。
- 禁止把服务当全局单例或在可复用组件内取 `window.<service>`。

### 14. 数据节点类的 children 默认值规范

`MenuItem`、`TreeNode` 等数据节点类的 `children` 默认值应为 `None` 而非 `[]`：`None` 表示"未传入"，避免可变默认参数陷阱；`if item.children:` 对两者都是 falsy。

### 15. `convert_enum` 字符串转换规则

`convert_enum` 把字符串自动转为枚举，匹配前统一规范化（小写、去 `_` / `-`），因此 `"topRight"` / `"top_right"` / `"top-right"` / `"TOPRIGHT"` 均可用。组件内枚举成员仍用 Python 大写命名，**不在组件中各写一套转换**。

### 16. 颜色转换工具方法

颜色转换统一用 `Color.from_hex()` / `Color.to_rgb()`，**禁止重复定义 `_hex_to_rgb`**；主题 token 已是 `Color` 实例，**禁止 from_hex/to_rgb 往返**。

### 17. effective_xxx 属性优先级规范

当组件同时支持**枚举语义值**（`type` / `size`）与**具体值**（`color` / `height` / `font_size`）时，必须**具体值优先**，并通过 `effective_xxx` 只读 property 统一暴露最终值。

| 原则 | 说明 |
|:---|:---|
| **具体值优先** | `_xxx is not None` 优先于枚举派生值 |
| **统一出口** | 布局 / 渲染只读 `effective_xxx`，不访问 `_xxx` 或枚举映射表 |
| **命名避冲突** | 不得与基类 `width` / `height` 冲突 |

**优先级链**：具体值 → 组件覆盖 → `type` / `size` 档位 / schema 默认 → 主题 Alias 默认。

**规范**：构造器具体值默认 `None`（枚举值与具体值分开存）；`effective_xxx` 封装解析（`control_metrics(...)` / `resolve_color(...)`）；setter 变化触发对应失效；getter 返回 `Optional`，`effective_xxx` 返回确定类型；**禁止定义与基类同名的 `height` / `width` property**。**`size` 三档**为 `ComponentSize.SMALL/MEDIUM/LARGE`，默认 `MEDIUM`。

> 完整示例见 [GUIDE_implementation_patterns.md §17](docs/GUIDE_implementation_patterns.md#17-effective_xxx-完整示例)。

### 18. 坐标计算与渲染分离原则

**坐标计算在 layout 阶段完成；组件在局部 (0,0) 坐标渲染，定位平移由框架 `paint()` 统一处理。**

- `offset_x/offset_y` 由 `set_bounds_internal()` 在 layout 中设置；`x/y` 是绝对坐标惰性缓存，仅 hit-test / 弹层定位 / 事件换算消费。
- **组件不覆写 `paint()`**，只覆写 `render()`；`paint()` 负责可见性、视口剔除、`save → translate(offset) → render → restore`。
- **在布局矩形外绘制的组件必须重写 `paint_bounds()`** 返回保守边界（Shadow / Transform / Badge / 值文本）；对子树施加绘制期变换的组件置 `_allows_subtree_culling = False`。
- render 用局部 (0,0) 坐标，禁止 x/y 或自行 translate；容器直接 `child.paint(context)`；效果组件自身不 `save/translate/restore`；**严禁** `render` 中 `save/translate(offset)/restore` 或直接 `child.render(context)`。
- **滚动容器**：滚动偏移烤进子组件 offset，不得新增 `get_child_offset()`，也不得在 `find_component_at` 中重复减偏移；效果组件必须同步覆写 `find_component_at()` 保证视觉与点击同源。
- **视觉矩形与命中矩形分离**：小热区拆 `_icon_rect()`（视觉）与 `_hit_rect()`（外扩命中）；命中矩形不得反向挤压布局（历史 bug：Tabs 关闭图标压字）。
- **命中前先做区域守卫**：先判局部坐标是否落在该区域再换算；负偏移 / 输入区内坐标**不得被 `int()` 向零取整**（历史 bug：Tree）。
- **树外绘制对象**：绘制前 `update_absolute_position(force=True)`（历史 bug：Transfer）。
- **事件坐标**：`MouseEvent.x/y` 仅用于 window 首调与弹层定位；handler 用 `event.local_x/local_y`；测试直接调 handler 时必须设 `evt.current_target = comp`。

### 19. 子组件布局完整性原则

**`layout()` 中必须用 `child.set_bounds_internal(x, y, w, h)` 设置完整位置和尺寸，严禁只设 `offset_x` / `offset_y`**——只设 offset 会让依赖父指定尺寸的组件以 0×0 渲染。

- **标准流程**：创建子约束 → `child.layout(child_constraints)` → `child.set_bounds_internal(...)` → 更新自身尺寸 → 返回尺寸。
- **虚拟滚动例外（仅视口外）**：视口外条目只更新主轴 `offset`、尺寸沿用上一帧；视口内或需重新测量的条目必须走标准流程。
- **窄宽内容**：放不下可见文本的元素不绘制，剩余数量计入溢出提示（`+N`），禁止画空白块。

### 20. 模块依赖与导入源原则

框架按"核心层 < 主题层 < 平台层 < UI 层"组织，**严禁反向依赖**，统一资源从核心层导入。

- **纯值类型**（`Rect` / `Color` / `Font`）定义在 `core/graphics.py`，必须 `from ..core import ...`。
- **平台抽象接口**（`IGraphicsContext` / `IRenderer` / `Path`）定义在 `platform/rendering.py`，必须 `from ..platform.rendering import ...`；该模块经 `TYPE_CHECKING` 守卫，运行时**不持有**值类型，`from ..platform.rendering import Rect` 抛 `ImportError`。
- **浮层公开面**：`from tiny_gui.ui import Overlay, OverlayComponent, OverlayHandle, OverlayHost, OverlayPlacement, OverlaySide`。

**禁止**：`core/` 反向 `from ..platform.rendering`；`theme/` 导入 `Color` / `Font` / `Rect`；新代码 `from ..platform.rendering import Rect, Color, Font`；`core/graphics.py` 中 `from ..platform`；导入已删除的 `ContentStack` / `OverlayManager` / `content_stack`。

**新增图形值类型**：`core/graphics.py` 定义 → `core/__init__.py` 的 `__all__` 导出 → `platform/rendering.py` 的 `TYPE_CHECKING` 补导入 → 更新文档。

### 21. store 使用规范

1. **store 不是 getter**：`Text(text=store.x)` 是构造时快照；响应式展示用 `create_memo(lambda: store.x.y)`。
2. **禁止不可变更新 + `set_store` 混写**；除 reconcile 外优先就地更新（路径级通知）。
3. **`For(each=store_list, key=..., builder=...)`** 直接支持 store 列表；行内字段突变不重建行，细粒度更新由 builder 内 memo 承担。
4. **整体替换产生新代理身份**；字段突变保持身份。**`unwrap` 不产生订阅 / 通知**，禁止把结果传回组件属性。
5. **主线程独占**：store 读写含主线程断言；后台线程写值须经 `run_in_background` 回主线程。

**ErrorBoundary**：捕获子树 effect 异常与 builder 构造异常，`reset()` 恢复；**不捕获用户事件回调异常**。

### 22. `on` 双语义与事件注册

| 名称 | 位置 | 签名 | 用途 |
|:---|:---|:---|:---|
| 模块函数 `on` | `core/reactive.py` | `on(deps, fn, *, defer=False)` | 响应式依赖包装：收窄 effect 依赖 + 新旧值回调 |
| 组件方法 `Component.on` | `ui/core.py` | `on(event_type, callback, *, capture=False)` | DOM 事件注册（三阶段事件流） |

1. **事件注册**优先用构造参数（`on_click=` / `on_change=`）或 `component.on(EventType.X, cb)`；捕获阶段拦截用 `capture=True`。
2. **便捷事件回调统一接收原生 `Event`**；业务回调（`on_change` 等）载荷是**值**（不回传 event.target.value）。判定（一个组件 = 一个目标 / N 个逻辑项）与项身份三流派见 [GUIDE_event.md](docs/GUIDE_event.md#列表型组件的项身份与回调载荷)。
3. **所有回调可更新**：运行期赋值 / 替换 / 置 `None` 均生效；未识别的 `on_*` 参数必须报错，不得静默忽略。
4. **响应式监听**用模块函数 `on()`：`self.create_effect(on(count, self._on_count_changed, defer=True))`。
5. 两者互不影响；文档 / 注释写清指代哪一个；事件回调异常**不**被 `ErrorBoundary` 捕获。

### 23. Context 注入与 create_selector 规范

**Context（`core/context.py` + `ui/control_flow/provider.py`）：**

1. **调用契约**：`use_context` 只在 setup 阶段调用（`on_mount` 内 / 控制流 builder 内），返回值一次性捕获；作用域外调用返回 `default`。
2. **响应式 value**：`value` 传 getter 会被解析为当时纯值；需要细粒度响应时把 store 代理 / 含 getter 的容器放进值里（`value=store` / `value={"sig": getter}`），消费侧在 memo 中读取。
3. **作用域机制**：基于「挂载遍历 + builder 执行期作用域链」（`_context_node` / `_run_builder` / `_mount_child`）；新增控制流 / 动态挂载组件必须走 `_run_builder` / `_mount_child`；`Provider` 是控制流组件（单 child builder、布局透传）。

**create_selector（`core/selector.py`）：**

1. 列表选中态优先用 `create_selector`，**禁止全表 memo / 全表重跑**。
2. `source` 直接产出 key；`key_of(item)` 是 **key 提取器**（可哈希），不是比较器；不可哈希抛 `TypeError`。
3. `None` = 未选中；返回谓词只订阅该 key 的布尔节点（O(1) 更新）；无 owner 场景 `selector.dispose()`。

### 24. 多窗口与 App 运行时

**所有权规则（0.10+，ADR 0007）：**

- **循环上提**：`App` 独占唯一 `EventLoop` 与线程级 `IMessageLoop`；`Window` 不得创建 / 启动 / 停止进程循环，`Window.close()` 只注销与清理自身。
- **单 UI 线程**：所有窗口在同一线程创建、布局、绘制、收发事件；跨线程统一 `event_loop.post_event`。
- **注册表与退出**：`App.create_window()` 默认 `open()`；`Window.run()` 是单窗口兼容入口；默认最后窗口关闭退出，托盘 / 后台应用 `App(quit_on_last_window_closed=False)` + `app.quit()`。
- **单活动 App**：一个进程 / 线程只允许一个未 shutdown 的 `App`（第二个抛 `RuntimeError`）；shutdown 后窗口 / 托盘接口拒绝调用。
- **归属与 reparent**：`Component.get_root_window()` 只走 mount 缓存 + 父链；禁止读取 active / current window 全局；已挂载组件跨窗口 `add_child` / `insert_child` 抛 `ValueError`。
- **active window / 托盘 / 位置**：`get_active_window()` 只服务应用级命令（关闭后按 MRU 选择存活窗口）；`App.bind_tray()` 应用级单图标；`create_window(x=..., y=...)` 未指定按 30px 级联。
- **兼容 API**：0.10 已删除 `get_current_window()` / `set_current_window()`（[MIGRATION_0.10.md](docs/MIGRATION_0.10.md)）。

**测试约定**：headless 多窗口用 `HeadlessRunner` + `App.attach_window()` + `pump_once()` / `pump_frame()` 步进。

## Enum 使用规范

所有 UI 组件的枚举统一存放在 `tiny_gui.ui.enums`，通过 `tiny_gui.ui` re-export。

- **导入**：`from tiny_gui.ui import ComponentSize, ButtonType`。顶层 `tiny_gui.Switch` 是**表单开关**；控制流 `Switch` / `Match` 只从 `tiny_gui.ui.control_flow` 成对导入。
- **参数与存储**：组件接受 `Union[Enum, str]`，构造器 / setter 用 `self.convert_enum()`；内部**只用枚举比较**。
- **领域枚举**：按领域拆分（`ButtonType` / `TagVariant` / `TextType` / `AlertType` / `ProgressType` / `InputVariant` / `ModalType` / `MessageType` / `NotificationType` / `ConsoleType` / `NotificationPosition` / `SortOrder` 等）；`ComponentType` 已废弃；**只对应已实现能力，不预留成员**。
- **扩展**：`ui/enums.py` 定义 → `from ..enums import` → 签名 `Union[新枚举, str]` → `convert_enum` → `ui/__init__.py` 导出。
- **尺寸 / 语义色**：尺寸走 `ui/_metrics.py`，颜色走 resolver；禁止 `_SIZE_CONFIG` / `_TYPE_PREFIX`；`size` 优先级 = 具体值 → 组件覆盖 → 档位 / schema 默认。

## 属性 setter 中的缓存清理

setter 只管业务逻辑：相等守卫、`request_repaint()` / `request_layout()`、缓存清理都在 setter 内完成。

## 本地质量门禁

**每次改动后、提交前必须执行以下三条命令，全部通过才算完成：**

```bash
uv run ruff check src tests examples   # 1. lint（0 错误基线）
uv run mypy src                        # 2. 类型检查（0 错误基线）
uv run pytest                          # 3. 测试（headless 默认）
```

基线：ruff 0 / mypy 0（256 文件，仅 D2D / DComp 渲染器 override）/ pytest 全绿（约 80s；真实后端需 `--windows-gui` 或 `TINY_GUI_REAL_WINDOW_TESTS=1`）。所有测试统一 `uv run pytest`，回归 bug 必须带用例。

**示例冒烟**：新增 / 删除演示必须同步 `tests/example_smoke/demo_manifest.py`；窗口型演示提供 `create_demo_window()`；会拉起真实对话框的演示登记 `CLICK_EXCLUDED_DEMOS`（详见 [CHECKLIST_component.md](docs/CHECKLIST_component.md) §5）。

## 日志使用规范

**所有日志必须通过 `tiny_gui.core.logger` 的统一 `logger` 实例**；禁止 `print`、`logging.getLogger(__name__)` / `basicConfig`、模块级 `logging.*`。级别：`debug` < `info` < `warning` < `error` < `exception`（`except` 中记录，自动附堆栈）。

## 文档索引

| 文档 | 内容 |
|:---|:---|
| [README.md](README.md) | 使用指南、组件库、快速开始 |
| [docs/CHECKLIST_component.md](docs/CHECKLIST_component.md) | 45 项检查清单、陷阱速查、交付协议、历史事故回归、示例冒烟 |
| [docs/GUIDE_design.md](docs/GUIDE_design.md) | 全组件视觉设计规范（antd v6 基准）：全局规则、状态契约、自研组件逐项规范、验收矩阵；组件视觉设计与评审依据 |
| [docs/GUIDE_implementation_patterns.md](docs/GUIDE_implementation_patterns.md) | 从本文移出的代码示例、实现细节、Enum / 令牌对照表 |
| [GUIDE_layout.md](docs/GUIDE_layout.md) · [GUIDE_rendering.md](docs/GUIDE_rendering.md) · [GUIDE_animation.md](docs/GUIDE_animation.md) · [GUIDE_event.md](docs/GUIDE_event.md) · [GUIDE_event_priority.md](docs/GUIDE_event_priority.md) · [GUIDE_overlay.md](docs/GUIDE_overlay.md) · [GUIDE_perf_overlay.md](docs/GUIDE_perf_overlay.md) · [GUIDE_reactive.md](docs/GUIDE_reactive.md) · [GUIDE_lifecycle.md](docs/GUIDE_lifecycle.md) | 各主题教程 |
| [CHEATSHEET_*.md](docs/) · [MIGRATION_*.md](docs/) · [adr/](docs/adr/) | 速查表 / 迁移对照 / ADR |
