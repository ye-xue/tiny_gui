# TODO — 核心设计整改清单

> 来源：核心设计审查（布局 / 分层 / 生命周期 / 响应式 / 上帝对象）
> 状态：`[ ]` 未开始 · `[~]` 进行中 · `[x]` 已完成
> 每项完成后必须通过质量门禁：
> `uv run ruff check src tests examples` → `uv run mypy src` → `uv run pytest`

---

## P0 — 正确性（优先修复）

### [x] P0-1 Flex 改为 Flutter 单次布局，删除二次布局补丁

> 完成：`_FlexContainer.layout` 单次布局（STRETCH 第一遍 tight 交叉轴），删除 Phase 2 re-layout 与 Phase 3 bounds 覆盖；Divider 自行处理约束；新增 `TestRowSinglePassLayout` 计数测试；AGENTS.md §5 / docs/GUIDE_layout.md 同步为单次布局语义。

- **问题**：非 flex 子组件被 `layout()` 两遍（约束不同），深层嵌套成本 O(2^depth)，
  且击穿 Text/Button 的全部测量缓存；STRETCH 在布局后篡改子组件 bounds，
  容器尺寸与内容不一致（Row 500×20 装 100 高子组件）。
- **位置**：
  - `src/tiny_gui/ui/layouts/_flex_container.py:284-308`（Phase 2 无条件二次布局）
  - `src/tiny_gui/ui/layouts/_flex_container.py:282`（`final_cross` 不含拉伸量）
  - `src/tiny_gui/ui/layouts/_flex_container.py:365-367`（STRETCH 事后改 bounds）
  - `src/tiny_gui/ui/display/divider.py:185-192`（依赖二次布局填满交叉轴的实现）
- **修复方向**：
  1. 非 flex 子组件第一遍即按 `constraints.maxWidth/maxHeight` 决定交叉轴约束
     （Flutter `RenderFlex.performLayout` 做法）；STRETCH 时交叉轴直接 tight。
  2. 删除 Phase 2 re-layout 与 Phase 4 的 bounds 覆盖，子组件尺寸 = `layout()` 返回值。
  3. Divider 改为自行处理 `constraints`，不再依赖"父容器会 re-layout 我"。
- **验收标准**：
  - `Row(cross_axis_align=STRETCH)` 在 500×100 约束下容器高度 = 100，子组件 100。
  - 记录 `child.layout` 调用次数：每个子组件每帧 ≤ 1 次（新增计数测试）。
  - 现有 `tests/ui/layouts/` 全绿，且补充"容器尺寸与子组件尺寸一致"断言。

### [x] P0-2 布局约束闭合（layout 返回值必须落在约束内）

> 完成：Text 高度 clamp、SizedBox 子约束 `enforce(parent)`（BoxConstraints.enforce 改为 Flutter clamp 语义）、
> Stack 尺寸 = `constrain(max(children))` 并写入自身尺寸、Divider 出口统一 constrain、
> Scrollbar 出口 constrain、Container `is not None` 判断；新增 `tests/ui/layouts/test_constraint_closure.py`。

- **问题**：多个组件 layout 返回值超出父约束，破坏"父组件按 layout 返回值分配空间"的基石。
- **位置**：
  - `src/tiny_gui/ui/display/text.py:390`（高度不 clamp `max_height/min_height`）
  - `src/tiny_gui/ui/layouts/sized_box.py:64-79`（tight 约束不与父约束 `enforce` 取交集）
  - `src/tiny_gui/ui/layouts/stack.py:244-247`（无条件膨胀到 `constraints.max`）、`:277`（不写自身尺寸）
  - `src/tiny_gui/ui/display/divider.py:185-192`（垂直高度可超 `max_height`）
  - `src/tiny_gui/ui/layouts/scrollbar.py:236-255`（返回前不 `constrain`、忽略 min）
  - `src/tiny_gui/ui/layouts/container.py:292-293`（`if self.preferred_width` 真值判断，0 视为未设置）
- **修复方向**：所有 layout 出口统一 `self.width, self.height = constraints.constrain(w, h)`；
  SizedBox 子约束用 `additional.enforce(constraints)`；Stack 尺寸 = `constraints.constrain(max(children))`。
- **验收标准**：新增参数化测试：任意组件在 `max=200×150` 约束下返回值 ≤ 200×150；
  SizedBox 超父约束时子组件约束与父约束一致。

### [x] P0-3 平台坐标解码统一（修负坐标 / 右键菜单真实 bug）

> 完成：新增 `platform/windows/coordinates.py`（GET_X/Y_LPARAM 有符号语义）；
> 所有鼠标/滚轮/WM_MOVE/WM_NCHITTEST 分支统一走 `_client_point_from_lparam` /
> `_screen_point_from_lparam`；WM_CONTEXTMENU `(-1,-1)` 键盘唤出改取当前光标位置；
> 新增 `tests/platform/test_message_coordinates.py`（负坐标 / 多屏 / 拖拽出窗口）。

- **问题**：`lparam & 0xFFFF` 无符号扩展导致负 client 坐标变 6 万+；键盘唤出右键菜单的
  `(-1,-1)` 判断恒假；同一文件两种符号扩展做法；15+ 分支复制粘贴。
- **位置**：
  - `src/tiny_gui/platform/windows/window.py:2004-2098`（鼠标 client 坐标）
  - `src/tiny_gui/platform/windows/window.py:2203-2222`（WM_MOVE / 滚轮屏幕坐标）
  - `src/tiny_gui/platform/windows/window.py:2080-2083`（`x_screen == -1` 恒假）
  - `src/tiny_gui/platform/windows/window.py:1885-1891`（对照组：已做符号扩展）
- **修复方向**：新增 helper（GET_X_LPARAM 语义的 16 位有符号扩展 + 屏幕/客户区转换 + total scale 换算），
  所有消息分支只调 helper；WM_CONTEXTMENU 的 `(-1,-1)` 用扩展后值判断。
- **验收标准**：新增测试覆盖 `0xFFFF`（-1）、多屏负坐标、拖拽出窗口的坐标换算；
  平台文件中不再出现裸 `& 0xFFFF` 坐标解码。

### [x] P0-4 销毁路径收敛为单一 owner + 修复 close handler

> 完成：`close()` 成为唯一销毁入口（`_closed` 幂等），只做窗口级 `renderer.cleanup(hwnd)`；
> 进程级 `renderer.shutdown()` / `shutdown_system()` 移到 `run()` 退出路径各调用一次；
> `_on_destroy` 幂等且只做平台侧清理；`on_close` handler 由 `handle_event` 的
> WINDOW_CLOSE 分支同步调用（False 阻止关闭，真实/headless 路径一致）；
> 新增 `tests/ui/test_window_close_lifecycle.py`。

- **问题**：
  1. `close()` / `_on_destroy()` / `run()` 三重清理，`renderer.shutdown()` 调两次；
     `D2DRenderer.shutdown()` 释放的是**模块级** D2D/DWrite 工厂，而 renderer 是每窗口实例。
  2. `set_close_handler` 只存不调，对外承诺的"返回 False 阻止关闭"完全无效（死 API）。
  3. `_on_destroy` 直接 `shutdown_system()` 销毁全局单例。
- **位置**：
  - `src/tiny_gui/ui/window.py:2033-2111`（close）、`:2113-2152`（_on_destroy）、`:470-472`（run 后 unmount）
  - `src/tiny_gui/platform/windows/window.py:1074-1095`（`_close_handler` 只写不读）
  - `src/tiny_gui/ui/window.py:766-779`（`on_close` API）
  - `src/tiny_gui/platform/windows/d2d_renderer.py`（`shutdown()` → 全局 `shutdown_direct2d()`）
- **修复方向**：
  1. 定义销毁 owner（建议：`close()` 是唯一入口，`_on_destroy` 只做平台侧清理），
     `shutdown()` 拆分窗口级 `cleanup(hwnd)` 与进程级 `shutdown()`，进程级只在应用退出调用一次。
  2. WM_CLOSE 分支调用 `_close_handler()`，返回 False 则忽略关闭（headless 同步实现）。
  3. `shutdown_system()` 移出 `_on_destroy`，由应用退出路径统一负责。
- **验收标准**：重复 `close()` 幂等；`on_close` 返回 False 时窗口不关闭（补测试）；
  `renderer.shutdown` 在单次窗口生命周期内只调用一次。

---

## P1 — 性能与分层

### [x] P1-1 ListView / GridView 虚拟化

> 完成（opt-in 固定主轴尺寸模式，未开启时保持全量布局，向后兼容）：
> - `_virtual_scroll_container.py` 新增共享虚拟视口计算 `fixed_extent_content_size` /
>   `fixed_extent_visible_range`（含 overscan）
> - `ListView(item_extent=...)`：只布局视口可见项 + `overscan_count` 缓冲；
>   滚动改为平移已布局项 offset + 懒布局进入项，不触发 request_layout；
>   垂直/水平两个方向均修复 `bbox` 与 hit/render 一致
> - `GridView(item_extent=...)`：新增垂直滚动（滚轮/滚动条/CLAMPING/clamp）、
>   行虚拟化、`clip_rect` 裁剪渲染与裁剪范围命中测试
> - 新增 `tests/ui/layouts/test_list_view_virtual.py`（14）与
>   `test_grid_view_virtual.py`（10）：1000 项布局调用数断言、滚动不置 layout、
>   平移定位、裁剪/命中/渲染一致性

- **问题**：`ListView` 自述全量创建布局（`list_view.py:3`），滚动一像素触发全树重布局
  （`list_view.py:61` → `Window._needs_layout`）；`GridView` 无滚动、不裁剪、命中与渲染不一致。
- **位置**：
  - `src/tiny_gui/ui/layouts/list_view.py:3,61,246-287,418-431`
  - `src/tiny_gui/ui/layouts/grid_view.py:170-172,199,237-239`
  - `src/tiny_gui/ui/layouts/_virtual_scroll_container.py:150`（裁剪硬编码纵向）
- **修复方向**：基于 `_VirtualScrollContainer` 提取通用虚拟滚动容器，ListView/GridView 接入；
  滚动改为平移（烤进 offset）+ 视口内子项重建，不触发整树 layout。
- **验收标准**：1000 项列表滚动一帧布局的子项数 ≤ 视口可见数 + 缓冲；
  滚动不置 `_needs_layout`；裁剪/命中/渲染三者在水平与垂直方向均一致。

### [x] P1-2 平台层与 UI 根组件解耦（IRootHost 接口）

> 完成：`platform/window.py` 定义 `IRootHost`（on_paint_requested / on_animation_timer /
> on_timer / on_pointer_leave / on_capture_lost），`Window` 实现该接口；platform/windows/
> 与 headless 只走公开接口（源码扫描测试保证无 `_on_paint`/`_frame_scheduled`/`_on_timer` 引用）；
> `Window.attach_platform()/detach_platform()` 公开接入点替代 HeadlessRunner 私有注入；
> 删除 EventType.PAINT 死分支。新增 `tests/ui/test_root_host_interface.py`（13）。

- **问题**：平台层直接调用 UI 私有协议（`_on_paint`、写 `_frame_scheduled`、`_on_timer`、
  `handle_mouse_leave`、`handle_capture_lost`），换后端需复制私有协议，headless 只能猴子补丁接入。
- **位置**：
  - `src/tiny_gui/platform/windows/window.py:1689,1727-1728,1748-1755,1759-1765,1770-1776`
  - `src/tiny_gui/ui/window.py:1351-1356`（PAINT 事件分支为死代码）、`:1975-1983`
  - `src/tiny_gui/platform/headless/runner.py:92-135`
- **修复方向**：定义窄接口（如 `IRootHost.on_paint_requested() / on_frame_timer() / on_pointer_leave()`），
  Window 实现；平台层只依赖接口，不触碰 `_frame_scheduled` 等状态；PAINT 统一走事件或接口一条路径。
- **验收标准**：`platform/windows/` 不再出现 `_on_paint`/`_frame_scheduled`/`_on_timer` 等私有名；
  headless 通过公开接口接入，无私有属性注入。

### [x] P1-3 唤醒窗口实例化 + 资源泄漏清理

> 完成：唤醒窗口每实例唯一类名（`TinyGUIWakeWindow_{id}`）+ 注册/建窗失败记录 error +
> 窗口销毁时 DestroyWindow/UnregisterClass；`_release_window_resources` 释放 IME caret
> （DestroyCaret，CreateCaret 失败时删除位图）与自有 HICON（替换/set_icon 时释放）；
> `WindowsWindowManager.cleanup()` Release 任务栏 COM + CoUninitialize，由
> `shutdown_system()` 与 atexit 调用。新增 `tests/platform/test_windows_resource_lifecycle.py`（9）。

- **问题**：唤醒窗口类名进程级固定（`"TinyGUIWakeWindow"`），第二次 run/多窗口时
  `RegisterClassExW` 失败被静默忽略 → `wake_func` 永久 no-op，定时器回调停摆；
  IME caret、HICON、COM（CoInitializeEx / ITaskbarList3）均有泄漏。
- **位置**：
  - `src/tiny_gui/platform/windows/window.py:1536-1564,1566-1574`
  - `src/tiny_gui/platform/windows/window.py:623-636`（CreateCaret 无 DestroyCaret）、`:1195-1213`（HICON）
  - `src/tiny_gui/platform/windows/window_manager.py`（CoInitializeEx、`_taskbar_list`）
- **修复方向**：唤醒窗口每实例创建 + 窗口销毁时 `DestroyWindow`；注册失败记录 error 不静默；
  caret/HICON 在销毁与替换时释放；补 `CoUninitialize` / COM Release（或明确进程级生命周期）。
- **验收标准**：连续创建→关闭→再 `run()` 两个窗口，定时器回调不依赖鼠标移动；
  句柄计数在反复 set_icon / 输入法切换后不持续增长（可用 perf 统计或手动验证）。

### [x] P1-4 渲染阶段测量移出 + 文本缓存失效策略

> 完成：Text 行高/选择高亮几何、Button 文本尺寸、Divider 文字度量均在 layout 阶段缓存，
> render 只读缓存（新增测试断言 render 的 `measure_text` 调用为 0）；选择变更时重建几何缓存；
> `_force_remeasure` 接入 `Window._clear_measure_caches()`（DPI/主题/scale 路径），
> 在 `_on_paint` 中消费并清理。新增 `tests/ui/display/test_render_measure_cache.py`（10）。

- **问题**：Text/Button/Divider 在 `render()` 中做文本测量（每帧平台调用）；
  `_force_remeasure` 是死标记（无读取点）；DPI/主题切换不清理测量缓存；
  `get_preferred_size` 返回上次约束下的测量值（混淆固有尺寸与实测尺寸）。
- **位置**：
  - `src/tiny_gui/ui/display/text.py:1035,1071`、`src/tiny_gui/ui/display/button.py:528-532`、`divider.py:238,320`
  - `src/tiny_gui/ui/window.py:203,393,1309,1826`（`_force_remeasure`）
  - `src/tiny_gui/ui/display/text.py:532-555`（get_preferred_size 返回实测缓存）
- **修复方向**：测量结果在 layout 阶段缓存（行宽/行高），render 只读缓存；
  `_force_remeasure` 要么接入缓存清理（含 DPI/主题/scale 路径），要么删除；
  preferred size 与实测缓存分离（新增固有尺寸计算或明确文档化）。
- **验收标准**：render 调用 `context.measure_text` 次数为 0（Text/Button）；
  DPI 变化后文本尺寸正确重算（补测试）；`_force_remeasure` 无死引用。

### [x] P1-5 帧调度旁路收敛

> 完成：`schedule_repaint` 增加 `_frame_timer_active` 防重复（避免同 ID SetTimer 重置倒计时）；
> `show` / `invalidate_rect` / `enter_fullscreen` / `exit_fullscreen` / `D2DRenderer.invalidate`
> 全部改为异步（不调用 UpdateWindow）；`update()` 明确标记为内部调试用同步接口。
> 新增 `tests/platform/test_frame_scheduling.py`（7）。

- **问题**：除 SetTimer→WM_TIMER→WM_PAINT 主链路外，`Window.update()`、`show()`、
  `exit_fullscreen`、`IRenderer.invalidate` 都带同步 `UpdateWindow`，帧率不可控；
  `schedule_repaint` 无重复调度守卫（同 ID SetTimer 重置倒计时）。
- **位置**：
  - `src/tiny_gui/ui/window.py:1002-1005`、`src/tiny_gui/platform/windows/window.py:222-225,390-395,878-879`
  - `src/tiny_gui/platform/windows/d2d_renderer.py`（`IRenderer.invalidate`）
- **修复方向**：明确 `update()` 语义（改名为 `paint_now()` 或标记内部调试用）；
  统一帧请求走 `schedule_repaint` + `_frame_scheduled` 守卫；`IRenderer.invalidate` 只做异步。
- **验收标准**：动画期间不存在 WM_PAINT 重入；帧间隔稳定（perf_stats 验证）；
  `schedule_repaint` 连续调用不产生多个定时器。

---

## P2 — 架构与清理

### [x] P2-1 生命周期模型定调（绑定可重建 vs 终态）

> 定调：**方案 A 绑定可重建**。unmount 只清理订阅、getter 保留到 `_detached_bindings`；
> mount 时按 getter 重建订阅并同步最新值；卸载期间切静态值丢弃 getter，切新响应式值用新 getter。
> 更新 AGENTS.md §3/§13 与 Component docstring；行为锁定测试 `test_remount_restores_bindings`
> 改为重建语义，新增 `tests/ui/test_lifecycle_rebind.py`（5）。

- **问题**：`unmount()` 永久清空响应式绑定，组件再次 mount 变成"可见但永不更新"的僵尸；
  但 `add_child`/`mount` 幂等语义暗示可复用，是明确 footgun。
- **位置**：`src/tiny_gui/ui/core.py:885-965`（mount/unmount）、`src/tiny_gui/core/binding.py`
- **修复方向**（二选一，需先定调）：
  - A. 绑定随挂载态重建：保存 getter，mount 时重新 `bind()`（接近 Flutter element 复用）；
  - B. 保持终态语义：`mount()` 对已卸载过的实例抛错/断言，文档与 API 明确禁止复用。
- **验收标准**：选定方案后更新 AGENTS.md 与 docstring；补"移除→重新加入"的行为测试。

### [x] P2-2 死代码/死状态清理

> 完成：删除只写不读的 `_reactive_props`（含 `__init_subclass__` 计算与 Window 声明）、
> `children_list` getattr 兜底（2 处）、无调用方的 `handle_timer_event` 死方法；
> `Key`/`Component.key` 保留为**用户侧标识元数据**（公开 API，测试依赖）并更新 docstring
> 明确其不参与 diff（ForEach 复用由自身 `key=` 驱动）。新增守卫测试
> `tests/ui/test_dead_code_cleanup.py`。双 switch（`_handle_special_message` /
> `_convert_message_to_event`）为"同步系统处理 + 事件转换"两阶段管道，职责不同，
> 评估后保留。

- **问题**：
  - `Component.key` / `Key` 类框架从不消费（ForEach 自带 key 机制）
  - `_reactive_props` 只写不读
  - `children_list` 仅存在于 `getattr` 兜底（无任何组件定义）
  - `_handle_special_message` 与 `_convert_message_to_event` 双 switch（IME 等重复处理）
- **位置**：
  - `src/tiny_gui/ui/core.py:181-214,271-292`
  - `src/tiny_gui/ui/window.py:369,1514,2026`
  - `src/tiny_gui/platform/windows/window.py:1707-1949,1987-2384`
- **修复方向**：删除或落地（key 若保留则接入 ForEach/diff）；消息处理合并为单一路由表。
- **验收标准**：全库 grep 无死引用；删除后质量门禁全绿。

### [x] P2-3 单窗口定位明确化

> 定调：**方案 A 明确单窗口**。README「平台支持现状」新增单窗口限制说明；
> AGENTS.md §13 单窗口章节标注定调与多窗口前提（WindowContext，未实现）；
> `core/current_window.py` docstring 明确进程级全局状态与 conftest 清理约定；
> `platform/__init__.py` 单窗口设计说明；GUIDE_overlay「多窗口」措辞修正。
> 新增 `tests/core/test_current_window.py`（4）。

- **问题**：全局 `set_current_window` + 进程级 manager/唤醒窗口 + 全局 D2D 工厂，
  多窗口架构不可行；但 IWindow 每窗口实例、renderer 每窗口新建等设计又暗示多窗口。
- **位置**：`src/tiny_gui/core/current_window.py`、`src/tiny_gui/platform/windows/window.py:111-119`
- **修复方向**：二选一：
  - A. 明确单窗口：文档化限制，删除伪多窗口入口（`run_in_background` 的显式 event_loop 保留）；
  - B. 支持多窗口：引入 `WindowContext` 隔离全局状态，平台单例按窗口实例化。
- **验收标准**：选定方向后更新 README/AGENTS.md；测试不再依赖 conftest 手工清理全局状态（或明确标注）。

### [x] P2-4 上帝对象拆分（渐进）

> 完成（渐进第一批，优先点击合成与事件分发）：
> - 新增 `ui/event_dispatcher.py`：`EventDispatcher`（三阶段事件流 + 悬停追踪），
>   Window 保留 `_dispatch_event` / `handle_mouse_tracking` 兼容委托入口
> - 新增 `ui/click_synthesizer.py`：`ClickSynthesizer`（CLICK/DOUBLE/TRIPLE 合成），
>   Window 删除点击状态字段与 `_synthesize_click_event` 实现体
> - `ui/window.py` 2316 → 2028 行（−288，约 12%）；公开 API 无破坏
> - 独立单测：`tests/ui/test_event_dispatcher.py`（13）、`tests/ui/test_click_synthesizer.py`（7）
> - 其余候选（FrameScheduler / WindowPlatformProxy）留待后续迭代（渐进拆分）

- **问题**：`ui/window.py` 2259 行、`ui/core.py` 1387 行、`_FlexContainer.layout` 135 行；
  Window 混合根组件/平台代理/焦点/浮层/动画/主题/托盘/IME/点击合成/帧调度。
- **修复方向**：按职责抽取（EventDispatcher、ClickSynthesizer、WindowPlatformProxy、
  FrameScheduler 委托类），保持公开 API 兼容；优先抽取点击合成与事件分发。
- **验收标准**：`ui/window.py` 行数显著下降；新模块有独立单测；公开 API 无破坏。

---

## 验收与回归

- 每个 P0 项附带至少一个"能复现原 bug"的测试，修复后转绿。
- 全部改动以质量门禁为准：
  ```bash
  uv run ruff check src tests examples
  uv run mypy src
  uv run pytest
  ```
- 涉及行为/架构调整（P2）时同步更新 `AGENTS.md` 对应章节。
