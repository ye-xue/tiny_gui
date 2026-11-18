# Tiny GUI 后续 TODO：浮层布局边界与动画生命周期

> **状态：已完成（2026-11-18，5 项全部落地）。**
>
> - 设计记录：[ADR 0008](docs/adr/0008-overlay-entry-layout-root.md)（条目级布局根 + 回退条件 + A/B 数据）；
> - 代码：`ui/window/window_pipeline.py`（布局脏 token / 归因助手 / 部分布局）、
>   `ui/overlay/host.py`（`layout_base` / `layout_entry` / `relayout_anchored_entries`）、
>   `core/animation.py`（暂停协议 / 帧调度不标脏视觉组）、`ui/feedback/_loading_base.py`、
>   `ui/form/_time_panel.py`；
> - 测试：`tests/ui/_layered.py`（共享分层桩，§5）、
>   `tests/ui/test_window_layers.py::TestEntryLevelLayoutRoot` / `TestPickerPanelFade` / 嵌套归因用例、
>   `tests/core/test_animation.py::TestAnimationPauseProtocol`、
>   `tests/ui/services/test_loading_service.py::TestHiddenAnimationPause`；
> - 文档：`AGENTS.md` §4/§8.1/§8.7/§13.1、`docs/GUIDE_{layout,rendering,animation,overlay}.md`；
> - 门禁（2026-11-18）：`ruff check src tests examples` ✅、`mypy src` ✅（254 files）、
>   `pytest` **8054 passed / 23 skipped**。
>
> 以下内容保留为执行前的计划与复核记录（含背景、边界与验收标准）。
>
> 背景：视觉组（base 层 + 每个浮层条目）已实现绘制脏区归因：`Component.request_repaint()`
> 经 `WindowRenderPipeline.layer_dirty_reports()` 自动落到条目根 token；Message/Notification
> 动画已改为只重绘浮层。但 `request_layout()` 仍是整窗布局，布局帧会
> `mark_all_layers_dirty`；浮层内部滚动/布局动画会重演全窗重绘；隐藏浮层中的动画不暂停。
>
> 2026-11-18 复核（代码 + headless 探针）：
> - `_TimeColumn` 吸附动画每帧触发整窗布局与 `mark_all_layers_dirty`，帧 token 含 `BASE_LAYER`；
> - `win.loading.hide()` 后 `has_active_animations()` 仍为 True，缓存的 `Spin` 仍注册；
> - 嵌套宿主的 **base 内容**重绘被错误归因到根 `BASE_LAYER`；嵌套宿主的**浮层条目**已能正确
>   归因到外层条目根；
> - 基线 8025 passed / 23 skipped（2026-11-17）；2026-11-18 `pytest --collect-only`
>   收集 8048 项，与基线一致（未跑全量）。
>
> 复核方式：headless 窗口 + 分层测试渲染器统计 `mark_all_layers_dirty` / frame tokens；
> loading 与隐藏 Modal 用 headless 探针复现（临时脚本未入库）。
>
> **执行顺序（按依赖与收益，不是章节号）：**
>
> | 顺序 | 任务 | 规模（粗估） | 依赖 |
> |:---:|:---|:---|:---|
> | 1 | §3 嵌套宿主归因修复（原 3.1） | 小（单文件归因 + 测试 + 文档） | — |
> | 2 | §2 隐藏条目暂停动画 | 中（动画协议 + loading 服务 + 测试） | — |
> | 3 | §1 条目级布局根 | 大（布局引擎 + ADR + 测试） | §3 |
> | 4 | §4 动画约定与 TimePicker | 小（文档）/ 中（分层测试） | §1（文档部分可先做） |
> | 并行 | §5 测试基建 | 小 | 可随 1/3/4 顺手做 |
>
> 明确不做：`OverlayHandle.repaint()`、绘制期滚动偏移、跨树自动重绘、通用 TickerMode。
> 建议每项用独立会话执行；完成后跑 `uv run ruff check src tests examples`、
> `uv run mypy src`、`uv run pytest`。

## 1. 可见浮层条目成为独立布局根（relayout boundary）✅ 已完成

> 依赖：先完成 §3，或在本任务内一并修正嵌套归因（两者共用归因助手）。

### 现状

- `request_layout_from()` 置窗口 `_needs_layout`，并把请求归因到的视觉组整组标脏
  （`rect=None`）；下一帧 `paint_layers()` 在 `layout_ran` 时无条件
  `mark_all_layers_dirty`，整窗布局 + base/全部可见浮层重绘
  （`ui/window/window_pipeline.py`）。
- 已复现：`_TimeColumn.set_selected(..., animate=True)` 的吸附帧每帧
  `mark_all_layers_dirty` 计数 +1，帧 token 为 `[BASE_LAYER, 选择器条目]`
  （`TimePanel.value` 走同一路径）。
- 现状只有窗口级 `_needs_layout`，没有 token 级布局脏组；每次布局后
  `update_absolute_position(force=True)` 遍历整棵树。

### 目标

- 根宿主的 **base 层**与**每个可见浮层条目**各自成为布局根：条目内失效只重排该条目、
  只标脏该条目层；base 布局完成后重算 anchored 浮层 placement；窗口尺寸、主题、DPI、
  条目增删等结构变化仍走全量布局。
- 范围收敛：v1 不把 base 层内部再拆细（页面内布局动画仍整 base 重排）；嵌套宿主不单独
  成根，其内容随外层条目布局（归因按 §3 修正）。

### 拆分

- **1a 布局脏 token 跟踪**：`Window` 增加 `_layout_dirty_tokens` / `_pending_layout_tokens`；
  `request_layout_from()` 记录归因 token；`_ensure_layout()` 优先处理 token 级脏组。
  归因不可靠（路径含 `_allows_subtree_culling=False`、组件未挂载、隐藏条目、自定义根）
  时回退全量布局。
- **1b 条目级布局 + 锚定重定位**：`OverlayHost` / `OverlayLayer` 增加单条目布局入口
  （`layout_base()` / `layout_entry(component)`，可私有）；条目布局后重新
  `placement.resolve()` 并 `set_bounds_internal()`；base 布局后重定位所有 anchored 条目。
- **1c 绝对坐标与性能验证**：确认部分布局后的 `_position_dirty` /
  `update_absolute_position` 一致性；用 `Window.enable_perf_stats(True)` 记录布局耗时与
  重绘组数。

### 必须处理的边界

- **隐藏条目的布局请求不能丢**：`layer_dirty_reports()` 对隐藏条目返回 `[]` 是重绘语义；
  布局脏组必须单独保留，待条目再次可见时重排。
- **不可归因 / 自定义根**：`OverlayHost` 不在窗口根（被 `SizedBox` 等包裹、嵌套宿主）时，
  无法保证祖先几何 → 回退全量布局；嵌套宿主内容随外层条目布局，不单独成根。
- **锚点跨组**：锚点位于 base → base 布局后重定位 anchored 条目；锚点位于其他条目 →
  按插入序处理脏组，锚点组本帧也脏时需在其后重新解析，或直接回退全量，避免一帧陈旧位置。
- **单层渲染器**：先保持全量布局（行为不变）；是否启用部分布局作为后续独立验证项。
- **直接写 `_needs_layout` 的路径**（resize / maximize / DPI / 主题切换）继续全量布局，
  不得改成 token 级。
- **文档/ADR**：更新 `request_layout_from` docstring、`AGENTS.md` §5 的“从根组件单次遍历
  布局”、`GUIDE_rendering.md` 的层协议、`GUIDE_layout.md`；新增 ADR（建议 0008
  「浮层条目布局根」）。
- **与 §3 的耦合**：若任务 1 先于 §3 落地，必须共用修正后的归因助手；否则嵌套宿主的
  base 内容布局请求会被记到 `BASE` 组，导致该条目永不重排。

### 参考

WPF Popup 独立视觉树；Flutter `RenderObject` relayout boundary / `markNeedsLayout`；
Chromium relayout boundary；Qt `updateGeometry()` 只通知父布局链；GTK `queue_resize` /
`queue_allocate`。

### 验收

- `TimePanel.value`（公开组件）触发的吸附动画稳定帧：`mark_all_layers_dirty` 不增加，
  帧 token 仅含选择器条目层，不含 `BASE_LAYER`。
- 条目内 `request_layout()` 只重排该条目；base 内容尺寸/位置不变时 base 不重绘。
- 窗口 resize / 主题切换 / 条目增删后仍全量布局；现有窗口/浮层/布局测试全绿。
- 新增测试：不可归因回退全量、隐藏条目布局请求保留、anchored 条目在 base 布局后重定位、
  单层/headless 行为不变。
- 性能：`perf_stats` 中布局耗时/重绘组数相对基线下降（记录修改前后数据）。

### 入口

`ui/window/window_pipeline.py`（`_ensure_layout` / `paint_layers` / `request_layout_from` /
`layer_dirty_reports`）、`ui/window/window.py`（`layout` / `_notify_resize` / 布局脏字段）、
`ui/overlay/{host,layer,placement}.py`、`ui/form/_time_panel.py`、`AGENTS.md`、
`docs/adr/`、`docs/GUIDE_rendering.md`、`docs/GUIDE_layout.md`。

## 2. 隐藏条目暂停动画（先只做 loading 指标）✅ 已完成

### 现状（已复现）

- `win.loading.hide()` 后 `win.animation_manager.has_active_animations()` 仍为 True；
  缓存的 `_LoadingView` 内 `Spin` 仍注册在 `AnimationManager._animatables`。
- 隐藏 Modal 内的 `Spin` 同样保持 `is_animation_active() == True`。
- 根因：
  - `_LoadingBase.is_animation_active()` 只看自身 `visible`，不感知父链/浮层条目；
  - `AnimationManager._process_frame()` 每帧剪掉 `is_animation_active() == False` 的
    animatable；
  - `LoadingService.show()` 只设 `view.visible = True`，不会重新触发
    `spinning = True` 的注册路径。

### 目标

- 动画活跃性纳入**有效可见性**（组件父链与所属浮层条目）：隐藏即暂停、显示续播；
  `win.loading.hide()` 后 `has_active_animations()` 为 False；再次 `show()` 后 Spin 角度
  继续推进。
- 先只覆盖 `_LoadingBase`（Spin / SimpleLoading / DotLoading）与 loading 服务视图；
  通用 TickerMode 等组件级可见性变更通知成熟后再评估。

### 方案要点

- 新增暂停协议（如 `Animatable.is_animation_paused()`）：
  - `_LoadingBase` 在有效可见性为 False 时返回 True；
  - `AnimationManager` 剪枝保留暂停项，其余保持原语义；`_process_frame` 跳过暂停项；
  - `has_active_animations()` 不计暂停项（否则隐藏 loading 仍调度帧）。
- **不要只让 `is_animation_active()` 返回 False**：隐藏期间若有其他动画驱动帧，该 Spin
  会被剪枝；而 `LoadingService.show()` 不会重新注册，导致再次 show 偶发静止。
- 有效可见性实现：父链 `visible` + 所属浮层条目可见性。建议按帧遍历父链（动画对象少），
  或缓存并在 `visible` 变化时失效；不要在 `Component.visible` 上直接改变全局语义。
- **退出动画不得被暂停**：`_AnimatedOverlayBase` 淡出、Message/Notification/NoticeMotion
  退场依赖 controller 的 `on_end` 完成移除；白名单式暂停，不要泛化到所有
  `AnimationController`。

### 验收

- `win.loading.hide()` → `has_active_animations()` False；`win.loading.show()` 后角度继续推进。
- 隐藏期间由其他动画推进若干帧后再 `show()`，Spin 仍继续（覆盖剪枝路径）。
- 隐藏 Modal 内 Spin 不触发帧循环；Modal 退出动画仍能完成并移除。
- 窗口最小化/恢复：恢复后有可见动画才重新调度帧；只有隐藏 loading 时保持空闲。
- 补 headless 测试，覆盖上述路径。

### 入口

`ui/feedback/_loading_base.py`、`core/animation.py`、`ui/services/loading.py`、
`ui/overlay/component.py`、`tests/ui/feedback/`、`tests/core/test_animation.py`。

## 3. 嵌套宿主脏区归因修复（原 3.1；原 3.2 / 3.3 见「明确不做」）✅ 已完成

### 现状（已复现）

- 嵌套宿主位于浮层条目内时：
  - 嵌套宿主的**浮层条目**内组件 `request_repaint()` 已能正确归因到外层条目根
    （沿父链越过嵌套层/宿主）；
  - 嵌套宿主的**base 内容**会命中 `isinstance(node, BaseLayer)` 提前归到根
    `BASE_LAYER`，导致外层条目不重绘、base 层被多余重绘。
- 现有测试只覆盖“嵌套宿主位于根 base 内容中 → `BASE_LAYER`”，见
  `tests/ui/test_window_layers.py::test_nested_host_layer_attributes_to_base_group`。

### 目标

- 区分根宿主 `BASE_LAYER` 与嵌套 `BaseLayer`：根宿主 base 内容 → `BASE_LAYER`；
  嵌套宿主的 base 内容 → 继续上溯到外层条目根；嵌套宿主的浮层条目同样归外层条目根。
- 不要复用 `OverlayHost._entry_root_of()`：它对嵌套宿主返回 `None` 是命中/遮挡语义，
  不是绘制归因语义。

### 验收

- 嵌套宿主在根 base 内容中：内容重绘 → `BASE_LAYER`（保持现有测试）。
- 嵌套宿主在浮层条目内、内容在其 base 层：重绘 → 外层条目 token；base 不被标脏。
- 嵌套宿主在浮层条目内、内容在其浮层条目中：重绘 → 外层条目 token（防回归）。
- 补分层窗口测试；更新 `layer_dirty_reports` docstring、`AGENTS.md` §13.1 的嵌套宿主
  归因表述、`GUIDE_overlay.md` / `GUIDE_rendering.md` 相关段落。

### 入口

`ui/window/window_pipeline.py`、`ui/overlay/host.py`、
`tests/ui/test_window_layers.py`、`AGENTS.md`、`docs/GUIDE_overlay.md`、
`docs/GUIDE_rendering.md`。

## 4. 动画约定固化与 TimePicker 滚动 ✅ 已完成

> 依赖：§1（条目级布局根）。无 §1 时只能完成文档部分。

### 现状（已复现）

- `_TimeColumn._on_scroll_anim()` 每帧写 `self._list.scroll_offset`，并显式
  `request_layout()` + `request_repaint()`；`ScrollView.scroll_offset` setter 本身已经
  `request_layout()` + `request_repaint()`，所以显式两行是冗余的，**删除它们不能消除
  整窗布局**。
- 吸附动画帧仍触发 `_needs_layout`，下一帧整窗布局 + `mark_all_layers_dirty`。

### 目标

- 浮层显隐、堆叠让位、淡入淡出只使用绘制期属性（opacity / transform / scale / clip），
  动画帧禁止 `request_layout()`。
- TimePicker/时间滚轮吸附**只保留**“由 §1 的条目级布局根承载”这一实现路径；
  **不做**“绘制期偏移”方案：滚动偏移必须按 AGENTS §18 在 layout 中烤进子组件 offset，
  不得为动画新增 `get_child_offset()` / 绘制期平移。
- Collapse / AnimatedProps 等布局动画若在浮层内使用，必须落在 §1 的条目布局根内；
  该能力落地前新增此类浮层动画需先补 ADR/性能验证。
- 文档约定：
  - `AGENTS.md` §8 新增「浮层动画：绘制期属性优先」（建议编号 §8.7）：禁止动画帧
    `request_layout()`；布局动画需条目级布局根；滚动不得用绘制期偏移；验收为分层帧 token
    不含 `BASE_LAYER` 且不触发 `mark_all_layers_dirty`。
  - 同步 `AGENTS.md` 检查清单/陷阱表、§13.1 交叉引用。
  - `docs/GUIDE_animation.md` 增补原理、正反例与测试写法；`docs/GUIDE_rendering.md`
    更新布局帧脏区协议；`docs/GUIDE_overlay.md` 补浮层动画约束。
- 存量例外：§1 落地前，`_time_panel` 滚动吸附是已登记例外；落地后删除例外并补回归测试。

### 验收

- 通过公开组件触发吸附动画（`TimePanel.value` 或 `TimePicker` 面板点选，不直接构造私有
  `_TimeColumn`）：动画稳定帧的 frame tokens 只含选择器条目层，不含 `BASE_LAYER`；
  `mark_all_layers_dirty` 不增加。
- 面板进出场淡入淡出帧同样不含 `BASE_LAYER`（现状已满足，补回归）。
- 文档：AGENTS §8.7、检查清单/陷阱表、GUIDE_animation / GUIDE_rendering / GUIDE_overlay
  更新完成。
- 全量测试通过。

### 入口

`ui/form/_time_panel.py`、`ui/layouts/scroll_view.py`、`ui/display/collapse.py`、
`ui/display/animated_props.py`、`AGENTS.md`、`docs/GUIDE_animation.md`、
`docs/GUIDE_rendering.md`、`docs/GUIDE_overlay.md`、`tests/ui/test_window_layers.py`。

## 5. 测试基建（可并行）✅ 已完成

- 现状：分层渲染测试桩 `LayeredHeadlessRenderer` 只定义在
  `tests/ui/test_window_layers.py`。
- 目标：提升为共享 fixture/辅助模块（`tests/conftest.py` 或 `tests/ui/_layered.py`），提供：
  - 声明 token / 实际绘制帧 / `mark_all_layers_dirty` 计数 / `mark_layer_dirty` 记录；
  - 便捷断言：`frames == [entry]`、`BASE_LAYER not in frames`、`all_dirty_calls == 0`。
- 验收：§1 / §3 / §4 新增测试复用同一套桩，不复制现有测试桩代码。
- 入口：`tests/ui/test_window_layers.py`、`tests/conftest.py`。

## 明确不做 / 降级

- **`OverlayHandle.repaint()`：不做。** 句柄负责生命周期与排序（`close` / `dispose` /
  `to_front` / `to_back`），绘制失效是组件职责；`handle.component.request_repaint()` 已可用。
  若未来确实需要，应命名为 `request_repaint()` 并明确为纯转发，同时更新
  `GUIDE_overlay.md` 句柄动词表。
- **绘制期滚动偏移：不做。** 与 AGENTS §18 冲突；滚动动画统一走条目级布局根。
- **跨树自动重绘：不做。** 触发器/owner 驱动浮层更新保持显式（参照 Popover
  `_request_bubble_update`、Popconfirm 同名实现）；不引入跨树自动失效。
- **通用 TickerMode：暂缓。** §2 先只覆盖 loading 指标；退出动画、NoticeMotion 等
  有限时长动画不纳入暂停语义，避免无法完成移除。
