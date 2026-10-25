# Tiny GUI 架构整改 TODO

> 生成日期：2026-10-24
> 来源：整体架构评估（分层 / 布局 / 响应式 / 浮层 / 平台层 / 测试）
> 用途：后续由其他 AI 或开发者**按任务逐项执行**，不要一次性全部改动。

---

## 0. 执行协议（每个 AI 必须先读）

### 0.1 基本规则

1. **一次只做一个任务**。完成、验证、更新本文件后再开始下一个。
2. **先复现，后修复**。缺陷类任务必须先写失败测试；重构类任务必须先记录基线指标。
3. **行号会漂移**。本文件中的 `文件:行号` 只是初始定位，执行前用符号名 / `grep` 重新确认。
4. **不要顺手重构**。发现新问题写入本文件“待补充问题”，不要扩大当前任务范围。
5. **公开 API 变更必须谨慎**。0.x 阶段可以改，但需在任务中写明迁移方式；不得静默破坏。
6. **保持约束**：
   - Python >= 3.8；
   - 运行时零第三方依赖；
   - 单窗口架构（多窗口需单独 ADR）；
   - `core < theme < platform < ui` 依赖方向不变。
7. **每个任务独立提交**。提交信息使用中文，前缀遵循仓库习惯：`修复：` / `重构：` / `测试：` / `文档：`。

### 0.2 每个任务的完成定义（DoD）

- [ ] 失败测试 / 基线数据已记录；
- [ ] 最小实现完成，未引入无关改动；
- [ ] `uv run ruff check src tests examples` 通过；
- [ ] `uv run mypy src` 通过（若任务涉及 platform / virtual_table，需额外说明基线）；
- [ ] `uv run pytest` 全量通过；
- [ ] 必要时跑性能基线且无显著回归；
- [ ] 本文件状态更新，并记录实现方案 / 偏差 / 遗留问题；
- [ ] 用户可见变更更新 `CHANGELOG.md`。

### 0.3 质量门禁命令

```bash
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

当前基线（2026-10-25 实测，T5 完成）：

```text
ruff:  0 错误
mypy:  0 错误（195 文件；platform 非渲染模块与 virtual_table 已摘除 ignore_errors，
       仅 D2D/DComp 渲染器实现保留基线）
pytest: 5257 passed, 18 skipped（约 25s；windows_gui 7 用例默认 skip，可用
       --windows-gui / TINY_GUI_REAL_WINDOW_TESTS=1 运行）
```

性能基线（涉及布局 / 事件 / 生命周期时执行）：

```bash
uv run python -m benchmarks.bench_headless --scenarios S1_flat_1000,S3_layout_churn_500,S9_event_deep
uv run python -m benchmarks.compare --current benchmarks/results/headless_XXXX.json
```

### 0.4 任务状态图例

- `[ ]` 待开始
- `[~]` 进行中
- `[x]` 已完成
- `[!]` 前提不成立 / 阻塞，需在任务下写清原因

---

## 1. 任务总览

| ID | 优先级 | 任务 | 依赖 | 状态 |
|:---|:---|:---|:---|:---|
| T1.1 | P0 | 响应式节点所有权闭环 | — | [x] |
| T1.2 | P0 | 动态子树重建统一走挂载/卸载 API | T1.1 | [x] |
| T1.3 | P1 | 控制流 `virtual_children` 与 `_children` 去重 | T1.2 | [x] |
| T1.4 | P0 | `unmount` 异常安全 + TimerManager 清理语义 | T1.1 | [x] |
| T1.5 | P1 | 生命周期回归测试套件（mount/unmount/remount/leak） | T1.1–T1.4 | [x] |
| T2.1 | P1 | 浮层职责与入口收敛 ADR | T1.2 | [x] |
| T2.2 | P1 | 锚定浮层布局协议与基类 | T2.1 | [x] |
| T2.3 | P1 | Select 迁移为锚定浮层样板 | T2.2 | [x] |
| T2.4 | P1 | Menu / Picker / Tooltip / Popover 迁移 | T2.3 | [x] |
| T2.5 | P2 | 删除浮层死代码与重复状态 | T2.2–T2.4 | [x] |
| T2.6 | P1 | 浮层 resize / scroll / DPI 回归测试 | T2.3–T2.4 | [x] |
| T3.1 | P2 | 渲染接口去 hwnd 化 ADR（可暂不实现） | T2 完成 | [x] |
| T3.2 | P1 | D2D 进程级工厂引用计数 / 所有权 | — | [x] |
| T3.3 | P1 | DComp 设备丢失恢复 | — | [x] |
| T3.4 | P2 | COM / 线程亲和性守卫；移除 `time.sleep` 时序 workaround | — | [x] |
| T3.5 | P2 | headless 一致性测试增强（DPI / 分层协议） | — | [x] |
| T4.1 | P2 | 拆分 Window | T1 完成 | [x] |
| T4.2 | P2 | 拆分 Input（IME / 选区 / 撤销状态机） | T1 完成 | [x] |
| T4.3 | P2 | 拆分 D2D / DComp 渲染器 | T3.2–T3.3 | [x] |
| T4.4 | P2 | 主题快照收口 + 值对象不可变 | — | [x] |
| T4.5 | P2 | 属性模型收敛（property 包装 / reactive_attr） | — | [x] |
| T4.6 | P2 | core 设施边角语义（store / selector / scheduler） | — | [x] |
| T5.1 | P1 | mypy 收敛 platform（分模块摘除 ignore_errors） | T3 | [x] |
| T5.2 | P2 | mypy 收敛 virtual_table mixin | T4.3 或独立 | [x] |
| T5.3 | P1 | 真实后端测试：设备丢失 / DPI / 窗口重建 | T3.2–T3.4 | [x] |
| T5.4 | P2 | 文档同步与 `agents.md` 收敛 | — | [x] |
| T5.5 | P2 | 测试稳定性：替换 `time.sleep` / 全局状态隔离 | — | [x] |

**执行顺序建议**：T1 全部完成 → T1.5 → T2 → T3 → T4 → T5。  
T4 的拆分任务与 T5 可与 T2/T3 并行，但不要跨越 T1 的生命周期修复。

---

# Phase 1：生命周期与正确性（P0）

## T1.1 响应式节点所有权闭环

**优先级**：P0  
**依赖**：无  
**建议改动面**：`src/tiny_gui/core/reactive.py`、`src/tiny_gui/core/binding.py`、`src/tiny_gui/core/resource.py`、`src/tiny_gui/ui/control_flow/*`、`src/tiny_gui/ui/core.py`

### 背景与证据

- `create_memo()` 只返回 getter，节点仅注册到创建时的 `_current_owner`（`core/reactive.py` 的 `MemoNode.__init__`、`create_memo`）。
- 控制流组件在 `untrack(...)` 中重建子组件（如 `ui/control_flow/for_each.py` 的 `_rebuild_children`），此时 `_current_owner is None`。
- 在 builder 中创建的 memo 会被 signal 的 `_owned` 强引用；组件 unmount 时只清理绑定 effect，memo 自身订阅与闭包永不释放。
- 反向问题：在 `on_mount` 中创建的 memo 随组件 lifecycle owner 被 dispose；unmount 后绑定 getter 被保留，remount 时重新绑定到已 dispose 的 memo。`Owner.dispose()` 会清空 sources，而 `MemoNode.get_value()` 不检查 `_disposed`，结果值永久冻结。
- `create_resource()` 依赖 `_current_owner` 自动 `dispose`；在无 owner 的 builder 中创建时不会自动清理，后台结果可能写回已移除的行。

### 实施步骤

1. **先写 ADR**：`docs/adr/0001-reactive-ownership.md`，比较至少三种方案：
   - A. **owner-scoped builder**：控制流为每次重建的子树创建 owner，memo/resource 随行销毁（推荐作为主路径）。
   - B. **binding-owned scope**：`bind()` 收养无主 getter，组件 unmount 时释放；remount 时从保存的 compute_fn 重建。
   - C. **显式句柄 API**：`create_memo` 返回带 `dispose()` 的句柄（破坏现有 getter API，除非有迁移方案，否则不选）。
2. 推荐采用 **A + B 混合**：
   - 控制流 builder 统一在 `owner_scope(...)` 中执行，行/分支移除时 `dispose` 该 owner；
   - `bind()` 对“无主 memo getter”建立组件级作用域；
   - remount 时若 getter 已被 dispose，则从 compute_fn 重建 memo，或明确丢弃该绑定并重建（二选一，写入 ADR）。
3. 给 `create_memo` 的 getter 增加私有元数据（如 `_memo_node` / `_memo_compute_fn`），供绑定层识别与重建；不要改变 getter 的可调用接口。
4. `create_resource` 在无 owner 时：
   - 要么抛错并要求显式 `dispose`；
   - 要么登记到当前组件作用域；
   - 不得继续“静默无主”。
5. 覆盖控制流：`For`、`Show`、`Switch`、`Index`、`Dynamic`、`Provider`、`Suspense`、`ErrorBoundary`。

### 验收标准

- [x] 反复增删 1000 行后，相关 signal 的 `_owned` 数量 / weakref 存活数不随行数增长。
- [x] `on_mount` 中创建 memo 并绑定属性，unmount → remount 后值仍能随源信号更新（或 ADR 明确声明不支持，但必须报错而非静默冻结）。
- [x] 行删除后，该行 resource 的后台结果不再写值。
- [x] 不改变 `create_memo()` 返回 getter 的公开用法。
- [x] 全量门禁 + 基准通过。

### 测试建议

- 新增 `tests/core/test_reactive_ownership.py`；
- 新增 `tests/ui/test_control_flow_lifecycle.py`；
- 用 `weakref` / `gc.collect()` 检查 memo 与闭包可回收；
- 用可控 scheduler 验证 resource 的过期结果丢弃。

### 风险 / 边界

- 不要为了修泄漏而引入全局 memo 缓存；
- 不要在 `unmount` 中无条件 dispose 所有 memo（会破坏 remount 语义）；
- 需要同时照顾 `store` / `selector` 的订阅关系，避免新的 owner 树与 store 路径信号冲突。

### 实现方案与落地（2026-10-24）

- ADR：`docs/adr/0001-reactive-ownership.md`（A+B 混合，含不支持边界）。
- **owner-scoped builder（A）**：`For` / `Index` / `Show` / `Switch` / `Dynamic` / `Provider` / `Suspense` / `ErrorBoundary` 每次重建子树时创建 owner（`Component._create_subtree_owner()`，挂到组件 lifecycle owner 下），builder 经 `Component._run_builder(..., _owner=owner)` 在该 owner 作用域内执行；行/分支移除时 `_release_subtree_owner()` 立即 dispose（先从父 chain 摘除，避免同一 owner 被级联二次 dispose）。`Provider` 因需保留自身派生的 context 节点，使用显式 `context_scope` + `owner_scope` 而不是 `_run_builder`。
- **remount 重建（B）**：`create_memo` getter 增加私有元数据 `_memo_node` / `_memo_compute_fn`；`revive_memo_getter()` 在绑定重建时若发现 memo 已被 dispose，则用 `compute_fn` 重建 memo。`Component.mount()` 先创建 lifecycle owner，再在 `owner_scope` 内重建 detached 绑定并执行 `on_mount`。
- **销毁后读取**：`MemoNode.get_value()` 对已 dispose 的 memo 抛 `RuntimeError`（不再静默冻结）。
- **诊断元数据**：`create_signal` getter 增加 `_is_reactive_getter` / `_signal_node`，供测试与泄漏排查观察订阅规模（不改变公开调用方式）。

### 方案偏差与理由

- **未让 `bind()` 无条件收养无主 memo**：现有语义允许同一 memo getter 被多个组件共享（`test_switch_memoized_builder_binding_survives_rerun`），无条件收养会在首个组件 unmount 时销毁共享 memo。采用 A 路径从创建侧闭环，B 只用于「lifecycle owner 名下的 memo」在 remount 时重建。
- **`create_resource` 无 owner 时记 warning 而非抛错**：现有测试/示例大量在无 owner 上下文创建 resource（约 28 处），抛错会大面积破坏；改为 `logger.warning` + 要求显式 `controls.dispose()`，并在 ADR 中记录。T1.5 可补充静态检查/文档指引。

### 遗留问题

- `binding.py` 的 `bind()` 仍不区分「无主共享 memo」与「组件生命周期 memo」；后续如需更严格的所有权诊断，可在 getter 上登记创建 owner 身份。
- 无 owner resource 目前只有运行期 warning，无静态检查。

---

## T1.2 动态子树重建统一走挂载/卸载 API

**优先级**：P0  
**依赖**：无  
**建议改动面**：`src/tiny_gui/ui/display/card.py`、`src/tiny_gui/ui/form/select.py`、`src/tiny_gui/ui/navigation/tabs.py`，以及全仓直接操作 `_children` 的组件

### 背景与证据

框架已提供 `add_child` / `remove_child` / `replace_child`，父组件已挂载时会自动挂载新子组件、卸载旧子组件（`ui/core.py`）。但以下路径直接改 `_children`：

- `Card._build()`：主题切换时裸移除旧 root、裸追加新 root；
- `Select` 重建下拉面板与 trigger；
- `Tabs` 重建标题；
- 其他组件（`Badge`、`Carousel`、`Tag`、`AnimatedProps` 等）存在构造期直接 append。

后果：

- 新节点 `_is_mounted=False`，`create_effect` 不注册，`request_layout()` 被 mounted 守卫吞掉；
- 旧节点不执行 `on_unmount`，定时器 / 全局监听 / owner 残留；
- 组件树状态与生命周期状态不一致。

### 实施步骤

1. 全仓审计直接写 `_children` 的位置：

   ```bash
   grep -rn "_children\.\(append\|remove\|insert\|clear\)\|_children\s*=" src/tiny_gui/ui --include=*.py
   ```

2. 区分两类：
   - **构造期**（父组件尚未挂载）：直接 append 可接受，但优先改用 `add_child` 保持一致性；
   - **运行期重建**（父组件可能已挂载）：必须使用 `replace_child` / `remove_child` / `add_child`。
3. 修复 `Card`：新增 `_replace_root(new_root)`，内部 `replace_child(self._root, new_root)`；构造期走 `add_child`。
4. 修复 `Tabs`：标题重建逐项 `replace_child` 或 `remove_child` + `add_child`。
5. 修复 `Select`：
   - 避免每次过滤/选项变化重建整个面板；
   - 若必须重建，先把复用的 filter input **转移**出旧面板（不 unmount），再 unmount 旧面板其余子树；
   - trigger 重建用 `replace_child`。
6. 增加防回归检查：可用一个简单的自定义组件记录 `on_mount/on_unmount` 次数，断言重建后平衡。

### 验收标准

- [x] Card 切主题后，新子树全部已挂载，旧子树全部已卸载。
- [x] Select 过滤/选项变化后，filter input 的绑定仍有效，旧选项行全部卸载。
- [x] Tabs 标题重建后，旧标题卸载、新标题挂载。
- [x] 运行期不再出现直接 `_children.remove/append`（构造期除外，并在代码注释说明）。
- [x] 全量门禁通过。

### 测试建议

- `tests/ui/display/test_card_theme_rebuild.py`
- `tests/ui/form/test_select_rebuild_lifecycle.py`
- `tests/ui/navigation/test_tabs_lifecycle.py`
- 统一断言工具：`assert_subtree_mounted(component)` / `assert_subtree_unmounted(component)`。

### 实现方案与落地（2026-10-24）

- **`Component.detach_child(child)`（新增）**：从 `_children` 摘除并把 `parent` 置空，但**不卸载**（不清绑定、不触发 `on_unmount`）。用于跨子树转移仍存活的子组件（Select 下拉重建时保留 filter input）。
- **运行期整树替换**：`Card._build()`、`Alert._rebuild()`、`Breadcrumb._rebuild()` 统一为「构造新 root → `replace_child(old_root, new_root)`（旧 root 已挂载时）/ `add_child(new_root)`（首次）」。旧 root 走完整 `unmount`，新 root 由父组件自动挂载。
- **Tabs**：`_rebuild_tab_titles()` 先对旧标题逐项 `remove_child`（卸载），再按索引 `insert_child` 新标题。
- **Tag**：`closable` setter 由裸 `append`/`remove` 改为 `add_child` / `remove_child`。
- **Select trigger**：`_rebuild_trigger()` 用 `replace_child(old_trigger, new_trigger)` 替换。
- **Select 下拉面板**：`_SelectOverlay._rebuild()` 先把复用的 filter input 从旧面板 `detach_child`（保持已挂载、文本/焦点/绑定不变），再 `replace_child(old_panel, new_panel)`；关闭态用 `clear_children()` 统一卸载。
- **VirtualTable 编辑器**：挂载/移除编辑器改走 `add_child` / `remove_child`。
- **测试**：`tests/ui/_lifecycle_probe.py` 提供记录 mount/unmount 次数的探针；新增 6 个测试文件（Card、Tag、Alert、Breadcrumb、Tabs、Select），共 8 个用例，先失败后修复。

### 方案偏差与理由

- **保留控制流组件与 `OverlayManager` 的直接 `_children` 写入**：控制流（`For` / `Index` / `Show` / `Switch` / `Dynamic` / `Provider` / `Suspense` / `ErrorBoundary`）维护 `_current_children` 平行列表与 `virtual_children`，属于 T1.3 的去重范围；`OverlayManager` 的 layer 列表是宿主内部结构，属于 T2 范围。两者均不在运行期普通组件重建路径上。
- **构造期直接 `self._children.append(...)` 未全部改写**：`effects/*`、`Badge`、`Carousel`、`Drawer`、`Tooltip`、`Popover`、`Shortcuts`、`Actions` 等在 `__init__` 中挂子组件时父组件必然未挂载，直接 append 无生命周期风险；改写为 `add_child` 会引入无收益的构造期调用。保持原状并在审计中归类为构造期。
- **未新增 `_replace_root` 辅助方法**：三个组件的替换逻辑只有 5 行，直接内联 `replace_child` / `add_child` 分支，避免为三处调用引入抽象。

### 性能基准说明

- `S5_list_1000_plain`（1000 项 ListView 全量布局）当前实测 `perf_avg ≈ 8.2–8.7ms`，基线 `6.07ms`。用临时 worktree 在 **T1.1 提交 `cbff623`** 与 **T1 之前提交 `c5d33da`** 上以相同命令复测，分别为 `8.48ms` / `8.27ms`，证明偏差来自机器状态（基线记录于 2026-09-20），与 T1.2 改动无关。未修改 `benchmarks/baseline.json`。
- `S1_flat_1000` 无功能回归（仅内存 `-7.5%`）。

### 遗留问题

- 控制流组件的 `_children` 直接写入与 `virtual_children` 双份存储移交 T1.3。
- `OverlayManager` 的 layer 列表增删移交 T2。
- `assert_subtree_mounted` / `assert_subtree_unmounted` 通用断言工具移交 T1.5（本任务测试使用本地探针）。

---

## T1.3 控制流 `virtual_children` 与 `_children` 去重

**优先级**：P1  
**依赖**：T1.2  
**建议改动面**：`src/tiny_gui/ui/core.py`、`src/tiny_gui/ui/control_flow/*`、`src/tiny_gui/ui/effects/visible.py`

### 背景与证据

`virtual_children` 的契约是“不在 `_children` 中、但参与布局/事件的组件”（`ui/core.py` 的 docstring）。但：

- `For.virtual_children` 直接返回 `_children`；
- `Visible.virtual_children` 返回 `_children`；
- `Show/Switch/Provider/Suspense/ErrorBoundary/Dynamic/Index` 同时把子组件写入 `_children` 和 `_current_children`；
- `all_children` 直接拼接 `_children + virtual_children`。

结果：同一子树在 `mount`、`unmount`、`find_component_at`、窗口 resize 通知中被遍历两次；`on_window_resize` 会被调用两次。

### 推荐方案

**统一使用 `_children` 作为唯一存储**：

1. 删除 `For` / `Visible` 的 `virtual_children` 覆写，layout/render 改用 `_children`。
2. 控制流基类 `_SingleChildControlFlow` 改用 `_children`，删除 `_current_children` 并行列表；各子类同步改写。
3. 仅保留真正的“额外子组件”使用 `virtual_children`（如 `RouterView`、`_LoadingBase`，它们不把 child 放入 `_children`）。
4. 若短期无法统一，至少在 `all_children` 中按对象身份去重，并加注释说明临时性。

### 验收标准

- [x] `all_children` 返回的列表无重复身份。
- [x] 控制流组件中子组件的 `mount` / `unmount` / `on_window_resize` 各只调用一次。
- [x] 现有控制流测试全部通过。
- [x] 新增测试覆盖 Show/Switch/For/Visible 的重复调用。

### 风险 / 边界

- 不要在 `all_children` 中去重而保留两套存储作为长期方案；
- 检查是否有外部代码依赖 `virtual_children` 的旧行为（尤其 RouterView / Loading）。

### 实现方案与落地（2026-10-24）

- **单一存储**：`_SingleChildControlFlow` 删除 `_current_children` 并行列表，`layout` / `render` / 销毁统一基于 `_children`；`Show` / `Switch` / `Dynamic` / `Provider` / `Suspense` / `ErrorBoundary` 的子组件一律经 `add_child` 挂载、`remove_child` 卸载。
- **For / Index**：删除 `virtual_children` 覆写，行列表即 `_children`；For 保留按 key 复用与最终顺序赋值，Index 收缩时 `remove_child(self._children[-1])`，两者 layout/render 改读 `_children`。
- **Visible**：删除 `virtual_children` 覆写；构造期改用 `add_child`（建立 parent），`mount()` 只调 `super().mount()` 后同步 `visible`，删除手工 mount/unmount——修复 `_is_mounted` 永不置真与潜在二次卸载。
- **Provider**：新增 `_effective_context_node()` 返回自身 context 节点，`_run_builder` 与 `_mount_child` 均在正确作用域执行（builder 直接读 context 与子树挂载期读取一致）。
- **保留真实额外子组件**：`RouterView.virtual_children`、`_LoadingBase.virtual_children`、`Message.all_children` 不改（它们确实不把 child 放入 `_children`）。
- **测试**：新增 `tests/ui/control_flow/test_child_storage.py`（Show / Switch / For / Index / Visible / Dynamic / Provider / Suspense / ErrorBoundary 的身份唯一性与 resize 单次通知 + Show 存储断言）；12 个既有测试文件从 `_current_children` / 控制流 `virtual_children` 迁移到 `.children`。
- **门禁**：ruff 0 错误 / mypy 0 错误（176 文件）/ pytest 5087 passed, 6 skipped（2026-10-24 实测）。

### 方案偏差与理由

- **Suspense 保留直接 `_children.append` + `_mount_child`**：挂载必须包在 `suspense_scope(self)` 内，使子树 `on_mount` / 首帧读取的 resource 也注册到本边界；`add_child` 会在父已挂载时立即挂载，无法插入该作用域。
- **ErrorBoundary 先释放 boundary owner 再 `remove_child`**：boundary owner 持有子树的 error_handler 挂载点，先级联清理可避免卸载路径重复释放。

### 性能基准说明

- 控制流组件不参与基准场景；为验证遍历路径无回归，以同机临时 worktree（T1.3 前提交 `ce64b14`）对照 S1/S5/S9（60 帧）：S1 avg `2.97ms` vs `2.73ms`、S5 avg `9.20ms` vs `8.89ms`、S9 avg `0.37ms` vs `0.41ms`，差值处于机器噪声范围。
- S5 相对 2026-09-20 基线的偏差沿用 T1.2 已确认的机器漂移结论（T1 前后提交同机复测均为 8.2–8.5ms），未修改 `benchmarks/baseline.json`。

---

## T1.4 `unmount` 异常安全 + TimerManager 清理语义

**优先级**：P0  
**依赖**：无  
**建议改动面**：`src/tiny_gui/ui/core.py`、`src/tiny_gui/core/timer_manager.py`

### 背景与证据

- `Component.unmount()` 先递归卸载子组件、调用 `on_unmount()`，然后才清理绑定 / lifecycle owner / effect。任一子组件 `on_unmount` 抛错，后续清理全部跳过，留下半销毁状态。
- `TimerManager.clear_all_timers()` 只取消当前已排队的 Timer 并清空 `_timers` / `_interval_holders`，没有把 interval holder 置空；已在事件循环中排队的 wrapper 执行后仍会重新 `set_interval`，导致“清空后定时器复活”。

### 实施步骤

1. `unmount()` 使用 `try/finally` 保证清理段一定执行；异常记录日志，不要让单个组件阻断整棵树卸载。
2. 明确 `on_unmount` 异常策略：记录后继续，或收集后统一抛出（写入注释/测试）。
3. `clear_all_timers()`：
   - 遍历 `_interval_holders` 把所有 holder[0] 置 `None`；
   - 或引入 generation counter，wrapper 检查 generation 后不再重排。
4. 检查 `kill_timer` 对 interval 链的语义，确保能停止整个链而不是单个 Timer。
5. 不要用 `time.sleep` 测试定时器；使用可注入的 scheduler / 手动 `_process_frame`。

### 验收标准

- [x] 子组件 `on_unmount` 抛错时，父组件仍完成绑定/effect/timer 清理。
- [x] `clear_all_timers()` 后等待超过 interval，回调不再触发。
- [x] 全量测试通过。

### 测试建议

- `tests/ui/test_unmount_error_isolation.py`
- `tests/core/test_timer_manager.py` 增补 clear / kill interval 链用例。

### 实现方案与落地（2026-10-24）

- **`Component.unmount()` 异常隔离**：递归卸载子组件与 `on_unmount()` 均逐项 `try/except` + `logger.exception`；状态翻转（`_is_mounted = False`）、焦点/鼠标捕获释放、owner 级联销毁放入 `finally`，保证一定执行。
- **清理段拆分为 `_detach_from_window()` / `_cleanup_after_unmount()`**：绑定订阅、lifecycle owner、effect cleanup、动画停止各自独立捕获异常；owner 先置空再从局部引用 `dispose()`，避免重复释放。
- **异常策略（写入 docstring）**：子组件 / 自身 `on_unmount` 异常只记录日志、不向调用方传播，单个组件失败不阻断整棵树卸载。
- **`TimerManager.clear_all_timers()`**：取消底层线程并清空表后，把每个 `_interval_holders` 的 `holder[0]` 置 `None`；已在事件循环中排队的 wrapper 直接返回，不执行回调也不重新排期。`kill_timer` 沿用同一 neutralization 语义。
- **测试**：新增 `tests/ui/test_unmount_error_isolation.py`（4 用例：子组件抛错仍完成绑定/effect/动画清理、兄弟组件继续卸载、父组件 `on_unmount` 抛错仍清理、重复卸载状态一致）；`tests/core/test_timer_manager.py` 增补 3 个无 `sleep` 用例（clear / kill 后已排队 wrapper 不执行、不复活；多间隔链同时清空）。
- **门禁**：ruff 0 错误 / mypy 0 错误（176 文件）/ pytest 5094 passed, 6 skipped（2026-10-24 实测）。

### 性能基准说明

- 卸载/定时器不在帧循环内；为排除遍历路径影响，同机临时 worktree（T1.4 前提交 `2987b79`）对照 S1/S5/S9（60 帧）：S1 avg `2.57ms` vs `2.64ms`、S5 avg `8.36ms` vs `8.51ms`、S9 avg `0.34ms` vs `0.36ms`，无回归。未修改 `benchmarks/baseline.json`。

---

## T1.5 生命周期回归测试套件

**优先级**：P1  
**依赖**：T1.1–T1.4

### 目标

建立一套可复用的生命周期断言工具，防止后续重构退化。

### 内容

1. 工具函数：
   - `assert_subtree_mounted(comp)`
   - `assert_subtree_unmounted(comp)`
   - `count_lifecycle(comp)`（返回 mount/unmount 次数）
   - `assert_no_orphan_subscriptions(signal)`（检查 `_owned` 数量）
2. 场景：
   - 构造 → 挂载 → 卸载 → 重新挂载；
   - 父组件运行期替换子树；
   - 控制流条件翻转 / 列表增删；
   - 浮层 show → hide → dispose → 重新 show；
   - 窗口关闭时所有子组件卸载。
3. 将测试放在 `tests/ui/lifecycle/`，供后续任务复用。

### 验收标准

- [x] 覆盖上述场景；
- [x] 在 T1.1–T1.4 修复前至少有一个用例失败；
- [x] 修复后全部通过。

### 实现方案与落地（2026-10-24）

- **可复用工具**：新增 `tests/ui/lifecycle/lifecycle_asserts.py`，提供 `LifecycleProbe`（记录 mount/unmount 次数）、`count_lifecycle`、`assert_subtree_mounted`、`assert_subtree_unmounted`、`assert_no_orphan_subscriptions`（检查 signal 的 `_signal_node._owned` 订阅数）。
- **探针统一**：T1.2 的临时探针 `tests/ui/_lifecycle_probe.py` 已删除，`tests/ui/display/test_card_theme_rebuild.py` 迁移到共享工具。
- **场景覆盖（11 用例）**：
  - 构造 → 挂载 → 卸载 → 重挂载：订阅回收、remount 同步最新值并继续响应、卸载期间冻结；
  - 父组件运行期 `replace_child`：旧子树卸载且订阅释放，新子树挂载；
  - 控制流：`Show` 条件翻转、`Switch` 分支切换、`For` 列表增删与 key 复用、100 行 × 10 轮 churn 后 signal 订阅数不增长（T1.1 回归）；
  - 浮层：`Window.show_overlay` → `hide_overlay`（保留实例）→ `dispose_overlay`（卸载）→ 重新 show（重挂载）；
  - 窗口 `close()`：内容区与浮层统一卸载；
  - `unmount` 异常隔离（T1.4 回归）与断言工具自检。
- **修复前失败验证**：
  - 临时 worktree 检出 `2987b79`（T1.4 前）：`test_unmount_error_does_not_block_siblings` 失败（`RuntimeError` 传播），1 failed / 10 passed；
  - 临时 worktree 检出 `c5d33da`（T1 前）：5 failed / 6 passed（订阅诊断元数据、remount/churn 用例失败，异常隔离用例同样失败）。
- **门禁**：ruff 0 错误 / mypy 0 错误（176 文件）/ pytest 5105 passed, 6 skipped（2026-10-24 实测）。
- **偏差**：仅新增/调整测试代码与测试文档，无运行时改动；不涉及布局/事件/生命周期热路径，未跑性能基准。

---

# Phase 2：浮层与布局（P1）

## T2.1 浮层职责与入口收敛 ADR

**优先级**：P1  
**依赖**：T1.2  
**产出**：`docs/adr/0002-overlay-consolidation.md`

### 需要回答的问题

1. `ContentStack`、`OverlayManager`、`OverlayLayer`、`Portal`、`_OverlayComponentBase` 各自保留什么职责？
2. `ContentStack.entries`、`OverlayManager._layers`、`layer.children` 三份状态能否收敛为一份权威状态？
3. `Portal` 与 `_OverlayComponentBase` 自注册是否重复？保留哪一个入口？
4. 消费者 API 统一为哪些？例如：
   - `Window.show_overlay(component, ...)`
   - `ContentStack.push(component, owner=...)`
   - 基类 `show()/hide()`
5. owner 级联销毁的唯一实现路径是什么？如何避免 `ContentStack.dispose_owned_by` 与 `OverlayManager._dispose_component` 的双重销毁窗口？

### 验收标准

- [x] ADR 明确“唯一权威状态”与“唯一入口”；
- [x] 列出需要删除的类/方法/字段；
- [x] 给出迁移顺序与兼容策略；
- [x] 经维护者确认后再进入 T2.2。

### 实现方案与落地（2026-10-24）

- **产出**：`docs/adr/0002-overlay-consolidation.md`，回答 TODO 的 5 个问题并给出删除清单/迁移顺序/兼容策略。
- **唯一权威状态**：`ContentStack._entries`（z 序 / barrier / layer_name / owner / placement）；`OverlayManager._layers` 是 `component → OverlayLayer` 派生索引（含出栈保留层），`layer._children` 仅结构归属不参与排序；`_host_added` / `_owners` 为生命周期派生视图（T2.5 评估合并 `_host_added`）。
- **职责边界**：`ContentStack` 纯模型 + 宿主协议（不布局/不命中）；`OverlayManager` 宿主/布局/命中/销毁；`OverlayLayer` 单条目视觉层（T2.2 负责锚定落位）；`Portal` 声明式生命周期适配器；`_OverlayComponentBase` 显隐语义 + 自注册。`Portal` 与基类职责不重复，二者保留并统一委托 `ContentStack.push`。
- **入口分层**：业务优先 `Window.show_overlay/hide_overlay/dispose_overlay`（+ `OverlayHandle`）；基类 `show/hide` 只切可见性；`ContentStack.push/pop/dispose` 为底层宿主协议；`Portal` 为声明式入口。T2.2 新增 keyword-only `placement=`。
- **owner 级联唯一路径**：`Component.unmount` → `OverlayManager.dispose_owned_by` → `ContentStack.dispose_owned_by` → `ContentStack.dispose` → `OverlayManager._dispose_overlay_entry` → `_dispose_component`（`_layers.pop` 幂等门）。窗口销毁走 `ContentStack.clear` → `_clear_overlay_entries`。
- **待删清单**：`ContentStack.hit_test/find_component_at/content_entries`、`OverlayManager._detach_from_old_parent`（改 `old_parent.detach_child`，并先修 `Component.detach_child` 清空单子组件 `_child`）；各弹层的 `_layout_panel` / root 尺寸写死 / 全屏命中随 T2.3–T2.4 删除。
- **维护者确认**：2026-10-24 维护者指令「按 TODO.md 依次执行所有 T2 任务」视为确认，ADR 已记录并批准进入 T2.2。
- **偏差**：本任务仅新增 ADR 与状态记录，无运行时改动；不涉及热路径，未跑性能基准。删除项均未在本任务执行，避免跨越 T2.5。

---

## T2.2 锚定浮层布局协议与基类

**优先级**：P1  
**依赖**：T2.1  
**建议改动面**：`src/tiny_gui/ui/overlay/`、`src/tiny_gui/ui/feedback/_overlay_base.py`

### 目标

让下拉/菜单/选择器面板参与正常 layout pass，而不是在打开时手工量算并写死位置。

### 推荐设计

新增（或扩展）锚定浮层描述：

```text
OverlayPlacement(
    anchor: Component,          # 锚点组件
    preferred_side: top/bottom/left/right,
    offset: (dx, dy),
    match_anchor_width: bool,
    flip: bool,                 # 空间不足时翻转
    clamp: bool,                # 超出窗口时夹取
)
```

布局职责：

1. 浮层层在 `OverlayManager` 的 layout 中正常参与约束链；
2. 面板尺寸由内容 + 约束决定，不由 `root.width/height` 写死；
3. 窗口 resize / 内容滚动 / DPI 变化时重新计算锚点；
4. 命中测试只覆盖面板实际矩形 + 必要的 barrier 区域，不再全屏 `hit_test=True`。

### 验收标准

- [x] 面板在窗口 resize 后仍贴合锚点；
- [x] 面板在靠近窗口边缘时自动翻转/夹取；
- [x] 不再需要 `_layout_panel()` 手工重排；
- [x] 点击面板外仍按 barrier 语义关闭/穿透。

### 实现方案与落地（2026-10-24）

- **放置协议**：新增 `src/tiny_gui/ui/overlay/placement.py`：
  - `OverlaySide`（top/bottom/left/right，含 `coerce` 字符串转换与 `opposite`）；
  - `OverlayPlacement(anchor, preferred_side, offset, match_anchor_width, flip, clamp, margin)`；
  - `resolve_overlay_position(...)` 纯函数：首选方向空间不足且反向更宽裕时翻转（`flip` 只考虑反向），最终位置夹取到窗口内并保留 `margin`；锚点未挂载/不可见时回退 `(margin, margin)`；
  - `offset=(dx, dy)` 统一为“沿放置方向外扩 + 交叉轴平移”，正值在四个方向上都表示远离锚点；
  - 锚点矩形由父链累加 `offset_x/offset_y` 得到，不依赖绝对坐标缓存，因此滚动/嵌套容器移动后下一帧自然跟随。
- **层内布局**：`OverlayLayer` 新增 `placement`。锚定条目用 loose 窗口约束（`match_anchor_width` 时 tight 宽度）布局面板，尺寸由内容 + 约束决定；`OverlayManager.layout` 每帧重算锚点并 `set_bounds_internal` 落位。非锚定条目保持 loose + `(0, 0)`，兼容存量浮层。
- **命中裁剪**：`OverlayManager.find_component_at` 改为经 `OverlayLayer.find_component_at` 命中；锚定条目强制裁剪到面板实际矩形（组件自身不裁剪也无法扩大命中区），barrier 的全窗拦截仍由 manager 负责。删除对全屏 `hit_test=True` 的依赖路径。
- **外点关闭**：新增 `OverlayManager.handle_overlay_outside_press(x, y)`，在 `Window._route_event` 解析 MOUSE_DOWN 目标前调用。面板内 / barrier → 不触发；条目声明 `dismiss_on_outside_click` → 调用组件 `_on_overlay_outside_press`（基类缺省 `hide()`）并消费事件（`clear_down` 防 CLICK 合成）；其余穿透。`_OverlayComponentBase` 新增 `overlay_placement` / `overlay_dismiss_on_outside_click` 类属性与默认钩子。
- **入口透传**：`ContentEntry` 新增 `placement` / `dismiss_on_outside_click`；`ContentStack.push` 与 `Window.show_overlay` 新增 keyword-only 参数（None = 保留既有），`OverlayManager._attach_overlay_entry` 以条目为权威同步 `layer.placement`（T2.1 决策二）。
- **测试**：新增 `tests/ui/overlay/test_overlay_placement.py`（24 用例）：四方向 / 翻转 / 夹取 / offset / 锚点缺失、面板尺寸由内容决定、resize 重算、match_anchor_width、锚点移动跟随、命中裁剪（含不自我裁剪组件）、外点关闭四态、placement 透传（`show_overlay` / `ContentStack.push`）。
- **门禁**：ruff 0 错误 / mypy 0 错误（177 文件）/ pytest 5129 passed, 6 skipped（2026-10-24 实测）。
- **偏差**：T2.2 只交付协议与基类；Select / Menu / Picker 存量的 `_layout_panel`、root 尺寸写死与全屏命中按 ADR 留给 T2.3 / T2.4 删除。DPI 专项回归留 T2.6（逻辑像素下 resize 路径已覆盖）。

---

## T2.3 Select 迁移为锚定浮层样板

**优先级**：P1  
**依赖**：T2.2

### 目标

把 `Select._SelectOverlay` 作为第一个迁移样板，验证协议可行性。

### 要求

- 删除 `_SelectOverlay.layout()` 中“取 root 尺寸 + 不返回约束闭合”的实现；
- 删除 `_layout_panel()` 手工重排；
- 删除 `hit_test() -> True` 的全屏命中；
- 保留：过滤框复用、键盘导航、hover、滚动、tooltip、无障碍焦点顺序；
- 面板打开/关闭、滚动、窗口 resize、方向翻转均有测试。

### 验收标准

- [x] Select 现有测试全通过；
- [x] 新增 resize / 边缘翻转 / 滚动后位置测试；
- [x] 代码中不再有“浮层不走 Window 布局”的注释与实现。

### 实现方案与落地（2026-10-24）

- **overlay 组件**：`_SelectOverlay` 改为 `_OverlayComponentBase` 子类（`_overlay_layer_name = None`，保持显式 push/pop 与过滤框/焦点联动）。构造器声明 `overlay_placement = OverlayPlacement(anchor=select, preferred_side=BOTTOM, offset=(0, GAP), match_anchor_width=True)`，并设置 `overlay_dismiss_on_outside_click = True`。
- **删除手工定位**：移除 `_SelectOverlay.layout()` 中 root 尺寸写死、`_layout_panel()`、全屏 `find_component_at()` / `hit_test() -> True`、`Select._get_dropdown_offset()`。`layout()` 改为按内容高度 + 约束闭合（`constraints.constrain`），宽度由 `match_anchor_width` 的 tight 约束决定；面板布局与落位由 `OverlayLayer` 统一完成。
- **面板结构**：`SizedBox` 手工视口改为 `Column(MainAxisSize.MAX, STRETCH) + Expanded(ListView)`，列表视口随面板 tight 高度自适应（窗口 resize / 底部夹取时自动收缩，无需重算视口高度）。
- **事件坐标**：hover / 滚轮 / 按下统一读 `event.local_x/local_y`；新增 `_to_local()` 沿父链换算到 ListView / 过滤框 / 面板局部坐标，`_last_local` 保存 overlay 局部坐标供滚动后 hover 重算；`_last_mouse` 保留窗口坐标供 tooltip 锚点。
- **外点关闭**：`_open_dropdown` 显式传 `placement=` / `dismiss_on_outside_click=True`；`_on_overlay_outside_press` 走 `_close_dropdown()`（含过滤框/焦点/tooltip 清理），点击触发器或其他组件时事件被消费，不再依赖全屏浮层命中。
- **测试**：`tests/ui/form/test_select.py` 迁移 `_layout_panel()` → `request_layout() + pump_frame()`，坐标改用绝对位置 / overlay 局部坐标；新增 `TestSelectAnchoredOverlay` 7 用例：锚定位置/等宽/内容高度、overlay 尺寸等于面板而非窗口、resize 夹取 + 视口收缩、底部空间不足翻转、页面滚动跟随、面板外点击关闭且不穿透、点击触发器关闭。
- **门禁**：ruff 0 错误 / mypy 0 错误（177 文件）/ pytest 5136 passed, 6 skipped（2026-10-24 实测）。
- **偏差**：`_SelectOverlay` 不自动注册浮层栈（`_overlay_layer_name=None`），因下拉需要与过滤框可见性、焦点注册/注销严格联动；owner 仍为 `Select`，卸载经 `dispose_owned_by` 级联。

---

## T2.4 Menu / Picker / Tooltip / Popover 迁移

**优先级**：P1  
**依赖**：T2.3

### 要求

按以下顺序逐个迁移，每个组件独立提交，避免一次改五个：

1. `Menu`（与 Select 最接近，先做）
2. `_PickerOverlay`
3. `Tooltip`
4. `Popover`

每个组件：

- 改用 T2.2 的锚定协议与基类；
- 删除重复的面板布局代码；
- 保留各自特殊行为（Menu 子菜单、Picker 三列、Tooltip 仅展示、Popover 自定义内容）；
- 补对应测试。

### 进度

- [x] Menu（已完成并提交）
- [x] `_PickerOverlay`
- [x] Tooltip
- [x] Popover

### 验收标准

- [x] 五个弹层共享同一套定位/翻转/夹取逻辑；
- [x] 每个组件有 resize + 边缘场景测试；
- [x] `grep` 不再出现各自手写的 `_layout_panel` / root 尺寸定位。

### 实现记录（Menu，2026-10-24）

- **多面板条目**：删除全屏 `_MenuPopupOverlay` / `_PopupPanel` / 手写 flip-clamp / `_get_popup_anchor_rect`，改为每个级联面板一个 `_MenuPanelOverlay` 浮层条目；根面板 `OverlayPlacement(anchor=Menu, BOTTOM, offset=(顶级项 x, _POPUP_GAP))`，级联面板 `OverlayPlacement(anchor=父面板, RIGHT, offset=(_POPUP_GAP, 行号*行高))`。
- **控制器保留**：`_MenuPopupController`（非组件）继续承载 `_panels` / `sync_subpanels` / `build_root_panel` / `close_all` / 延迟关闭；`Menu._overlay` 仍指向控制器，测试与调试入口不变。
- **命中/外点**：面板经 `OverlayLayer` 裁剪到自身矩形；仅根面板 `dismiss_on_outside_click=True`；外点钩子先判断菜单栏（叶子选中 / 父项切换），否则关闭全部面板并消费事件。
- **hover/滚轮/离开**：面板 MOUSE_MOVE 同步级联与菜单栏高亮；移入更深面板保留父行高亮，移出全部区域调度 250ms 延迟关闭，窗口外坐标立即关闭；滚轮监听改挂 `OverlayManager` 捕获阶段（`Window` 是分发边界，自身 `on()` 不参与派发），任意组件目标上滚轮均收起面板。
- **测试**：`tests/ui/navigation/test_menu.py` 水平模式改为 headless 真实事件驱动（删除旧 `_MenuPopupOverlay` 内部 API 调用）；新增根面板锚定/内容尺寸、非全屏命中、resize 夹取、底部翻转、级联锚定 hover 行、右边缘翻转、面板/级联点击、外点关闭不穿透、菜单栏叶子点击、父项切换回调、内容区滚轮、窗口离开、延迟关闭触发/取消、滚动跟随、卸载级联销毁等用例（54 passed）。
- **门禁**：ruff 0 错误 / mypy 0 错误（177 文件）/ pytest 5146 passed, 6 skipped（2026-10-24 实测）。

### 实现记录（_PickerOverlay / Tooltip / Popover，2026-10-25）

- **`_PickerOverlay`**：改为 `_OverlayComponentBase` 子类（`_overlay_layer_name=None`，显式 push/pop 与触发器焦点联动），`OverlayPlacement(anchor=picker, BOTTOM, offset=(0, GAP), margin=PANEL_MARGIN)` + `dismiss_on_outside_click=True`。删除 `_layout_panel()` / `_get_panel_position()` / root 尺寸读取 / 全屏 `find_component_at` / `hit_test`；`layout()` 只做「内容布局 → 约束闭合 → 面板铺满 overlay」，面板尺寸由 CalendarPanel / TimePanel / Row 内容决定（`_panel_size()` 钩子及三个子类实现一并删除）。
- **Tooltip**：`_TooltipOverlay`（0×0 全窗坐标绘制代理）→ `_TooltipBubble`（真实锚定气泡）。尺寸由 `_measure_tooltip()` + OverlayLayer 约束决定；位置由 `OverlayPlacement(anchor=Tooltip, TOP/BOTTOM/LEFT/RIGHT, offset=(0, BUBBLE_GAP), margin=8, cross_axis_align="center")` 解析；手动 `show(x, y)` 通过 `OverlayPlacement.anchor_rect_provider` 使用零尺寸点锚点。删除 `_compute_bubble_rect` / `_get_bubble_paint_bounds` / root 读取与手工 flip-clamp；箭头方向读取 `on_overlay_side_resolved`（翻转后仍指向锚点），绘制改为局部坐标 + `paint_bounds()` 声明箭头/阴影溢出。
- **Popover**：`_PopoverOverlay` → `_PopoverBubble`，同套 placement 协议（`position` 运行期变化会重新入栈刷新放置）；标题/正文高度由气泡 `_measure(max_width)` 计算，删除宿主侧 `_get_popover_size` / `_compute_bubble_rect` / `_compute_arrow_tip` / `_render_popover` / `_get_bubble_paint_bounds`；补上 `dismiss_on_outside_click=True`（此前文档承诺但未实现的外点关闭）。
- **放置协议扩展**：`OverlayPlacement` 新增 `cross_axis_align`（start/center/end，气泡类用 center）与 `anchor_rect_provider`（点锚点/自定义矩形）；新增 `anchor_edge_point()`；`OverlayLayer` 记录 `resolved_side` 并在锚定布局后回调 `child.on_overlay_side_resolved(side)`。
- **测试**：新增 `tests/ui/form/test_picker_anchored_overlay.py`（6 用例：内容尺寸/锚定/resize 翻转/夹取/跟随/外点关闭）、`tests/ui/feedback/test_tooltip_anchored_overlay.py`（9 用例）、`tests/ui/feedback/test_popover_anchored_overlay.py`（11 用例）与 `test_overlay_placement.py` 补充用例（交叉轴 / 点锚点 / 方向回调）；`test_window_layers.py` 的 Tooltip/Popover 脏区用例迁移为「布局移动 → 全组重绘」语义。
- **偏差**：Tooltip/Popover 保留原有文本测量与自绘气泡（内容尺寸测量属于叶子组件职责），只把定位/翻转/夹取/root 读取收口到共享协议；`cross_axis_align` / 点锚点是 T2.2 协议的必要扩展（三项剩余迁移均需要），已补协议层测试。
- **性能说明**：浮层组件不在基准场景内；同机对照 HEAD（T2.4 前提交 `833991a`）跑 S1/S3/S9，当前 `perf_avg` 3.09/6.32/0.43ms vs 基线 3.07/6.23/0.40ms，处于机器噪声范围。`benchmarks.compare` 相对 2026-09-20 旧基线报出的 S3/S9 回归在同机 HEAD 上同样出现（机器漂移），未修改 `benchmarks/baseline.json`。
- **门禁**：ruff 0 错误 / mypy 0 错误（177 文件）/ pytest 5178 passed, 6 skipped（2026-10-25 实测）。

---

## T2.5 删除浮层死代码与重复状态

**优先级**：P2  
**依赖**：T2.2–T2.4

### 已知死代码

- `ContentStack.hit_test()` / `ContentStack.find_component_at()`：全仓无调用；
- `OverlayManager._detach_from_old_parent` 直接修改父指针，绕过父组件 API；
- `ContentStack.content_entries` 已标记废弃；
- 检查 `Portal` / `OverlayHost` 是否在迁移后仍有独立职责，无则删除或合并。

### 验收标准

- [x] 删除前用 `grep` 确认无调用；
- [x] 删除后全量测试通过；
- [x] 更新 `docs/GUIDE_content_stack.md` 的架构图。

### 实现方案与落地（2026-10-25）

- **删除死代码**：`ContentStack.hit_test()` / `find_component_at()` / `content_entries`（`grep` 确认仅测试引用）；对应测试 `TestContentStackHitTest` / `test_content_entries_is_empty_legacy_property` 与多浮层文件中的 `TestMultiPanelEventIsolation` 同步删除（命中/barrier 语义由 `tests/ui/overlay/test_overlay_placement.py` 与 `test_overlay_manager.py` 覆盖）。
- **`_detach_from_old_parent` 收敛**：删除 `OverlayManager._detach_from_old_parent`，浮层提升改调 `component.parent.detach_child(component)`。
- **`Component.detach_child` 修复**：除 `_children` / `parent` 外，同步清空单子组件包装器的 `_child`（Opacity / Transform / ClipRect 等）；新增 `TestDetachChildContract` 两个用例（摘除后包装器不再持有/绘制已转移子树）。
- **`Portal` / `OverlayHost` 复核**：`Portal` 仍是声明式生命周期适配器（拥有 child、随自身装卸）；`OverlayHost` 是 `Window` 结构化实现的公开协议，均保留。
- **`_host_added` 评估**：保留。`ContentStack.dispose()` 依赖它区分「已出栈但仍保留层」的组件，`_layers` 只存在于 UI 宿主（core 不能反向依赖），无法无损合并。
- **文档**：`docs/GUIDE_content_stack.md` 更新约束表（锚定/非锚定）、新增「锚定浮层（OverlayPlacement）」章节、外点关闭与命中裁剪说明、测试索引。
- **门禁**：ruff 0 错误 / mypy 0 错误（177 文件）/ pytest 5178 passed, 6 skipped（2026-10-25 实测）。

---

## T2.6 浮层 resize / scroll / DPI 回归测试

**优先级**：P1  
**依赖**：T2.3–T2.4

### 内容

- 窗口 resize 时浮层跟随锚点；
- 页面滚动时浮层跟随（或按设计关闭）；
- DPI 变化后浮层位置/尺寸正确；
- 多浮层叠加时的 z 序、barrier、焦点；
- 浮层打开时父组件卸载，浮层被 owner 级联销毁。

### 验收标准

- [x] 覆盖上述场景；
- [x] headless 与真实窗口（可选）各一组（真实窗口为可选，本次仅 headless）；
- [x] 不依赖 `time.sleep`。

### 实现方案与落地（2026-10-25）

- **新增** `tests/ui/overlay/test_overlay_regressions.py`（10 用例，全部 headless 驱动）：
  - **resize**：锚定面板跟随锚点；窗口高度收缩时翻转到上方并夹取到 margin；宽度不足时夹取；
  - **页面滚动**：`ListView.scroll_offset` 变化后锚点与面板同步上移；
  - **DPI**：`runner.set_dpi_scale(2.0 → 1.0)` 后面板逻辑位置/尺寸与锚点逻辑尺寸不变（逻辑像素契约）；
  - **多浮层**：z 序 = push 顺序；上层 barrier 同时遮挡下层浮层与内容区；隐藏上层后下层恢复命中；焦点请求在 barrier 期被拒绝、隐藏后恢复；
  - **owner 级联**：Select 下拉 / Picker 面板 / Tooltip 气泡 / Popover 气泡在宿主 `remove_child` 后对应 `OverlayLayer` 被销毁。
- **真实窗口**：本任务未新增（可选），真实后端场景由 T5.3 统一覆盖。
- **门禁**：ruff 0 错误 / mypy 0 错误（177 文件）/ pytest 5180 passed, 6 skipped（2026-10-25 实测）。

---

# Phase 3：平台层健壮性（P1）

## T3.1 渲染接口去 hwnd 化 ADR

**优先级**：P2（仅 ADR，实现可延后）  
**依赖**：T2 完成  
**产出**：`docs/adr/0003-renderer-interface.md`

### 背景

`IRenderer` 以裸 `window_handle` 寻址，而 `IWindow` 已是每窗口对象；UI 层仍直接访问 `window.hwnd`。如果跨平台是长期目标，这是硬阻塞；如果确定长期 Windows-only，则明确记录并停止为此增加抽象成本。

### 需要回答

1. 是否引入 `RenderTargetHandle` / `WindowRenderContext` 抽象？
2. 兼容策略：保留 hwnd 参数作为 Windows 实现细节，还是改接口？
3. headless 如何表达“无窗口句柄”的渲染目标？
4. 分层渲染协议是否随接口一起抽象？

### 验收标准

- [x] ADR 明确“做 / 不做”；
- [x] 若做，给出分阶段迁移路径；
- [x] 若不做，更新 `agents.md` 的跨平台目标表述。

### 实现方案与落地（2026-10-25）

- **产出**：`docs/adr/0003-renderer-interface.md`，回答 TODO 的 4 个问题并给出触发条件/迁移路径。
- **决策：本轮不做完整去 hwnd 化**。`IRenderer` / `IRootHost` 保留 `window_handle` 参数，但契约化为**不透明渲染目标 token**（Windows = `HWND`、headless = 合成整数）；不引入 `RenderTargetHandle` / `WindowRenderContext`，由第二个真实后端驱动（rule of two）。
- **纪律**：UI 层不得新增 `Window.hwnd` 读取；`ui/core.py` 的测量上下文与 `ui/window.py` 的渲染器透传为受限逃逸口，由 `Window` 统一持有；接口层禁止出现 `HWND` / `ctypes` 类型。
- **headless**：维持现状（`HeadlessWindow.handle` 合成整数 + `HeadlessRenderer` 忽略该参数），即"无窗口句柄"的现有表达；引入抽象时只需包装 token。
- **分层协议**：与基础渲染方法保持一致，暂不随接口抽象；触发条件同时覆盖两套协议。
- **迁移路径**：阶段 0（本次：契约 + 纪律 + ADR）→ 阶段 1（后端驱动：token 类型化 + `Window.attach_platform` 持有）→ 阶段 2（可选：`bind_target` 门面消除 UI 逃逸口）→ 阶段 3（可选：`IWindow.handle` 降级）。
- **文档**：`agents.md` §7 改为「平台抽象边界保留 + 渲染目标句柄为不透明 token + 去 hwnd 化按 ADR 暂缓」，保留 `ISystem` / `IWindow` / `IRenderer` 抽象要求。
- **偏差**：本任务按 TODO 允许的"仅 ADR、实现延后"交付，无运行时改动；不涉及热路径，未跑性能基准。

---

## T3.2 D2D 进程级工厂引用计数 / 所有权

**优先级**：P1  
**依赖**：无  
**建议改动面**：`src/tiny_gui/platform/windows/d2d_renderer.py`、`src/tiny_gui/platform/windows/dcomp_renderer.py`、`src/tiny_gui/platform/windows/system.py`

### 背景

`D2DRenderer.shutdown()` 无条件调用 `shutdown_direct2d()`，释放进程级 `_d2d_factory` / `_dwrite_factory`；`initialize_direct2d()` 没有引用计数。两个渲染器实例共存时，先销毁者会让后者持有悬空指针。`DCompRenderer.shutdown()` 还会调用 `super().shutdown()`。

### 实施步骤

1. 给进程级工厂增加 `acquire()/release()` 引用计数，或把工厂生命周期上移到后端/系统单例。
2. `D2DRenderer.shutdown()` 只释放本实例资源，最后一个实例释放时才关闭工厂。
3. 明确 `Window.run()` 退出、后端 `shutdown()`、测试 fixture 三条销毁路径的所有权。
4. 增加“两个 renderer 任意顺序创建/销毁”的测试（可用 headless 模拟或 D2D 真实 fixture）。

### 验收标准

- [x] 两实例场景下先销毁一个，另一个仍可 `measure_text` / 绘制；
- [x] 工厂只被释放一次；
- [x] 无重复 `CoUninitialize` / 悬空 COM 指针；
- [x] 全量测试通过。

### 实现方案与落地（2026-10-25）

- **引用计数**：`d2d_renderer.py` 新增 `_d2d_factory_refcount` + `_factory_lock`（`threading.Lock`），提供 `acquire_direct2d_factories()` / `release_direct2d_factories()`；最后一个引用释放时才销毁 D2D/DWrite 工厂。`initialize_direct2d()` 收敛为 **ensure-only**（不持有引用，兼容 DComp 设备链创建与测试直接构造 `D2DPath`）；`shutdown_direct2d()` 保留为测试/进程退出**强制兜底**并重置计数。
- **初始化失败回滚**：D2D 工厂创建成功但 DWrite 失败时释放已创建工厂（原实现会残留并导致下次初始化泄漏）；创建/释放逻辑拆为 `_create_direct2d_factories_locked` / `_destroy_direct2d_factories_locked`。
- **D2DRenderer**：`__init__` 改为 acquire 并记录 `_factories_acquired`；`shutdown()` 新增 `_shutdown_done` 幂等门，释放完实例资源（RT / brush / 共享 stroke/text 缓存）后经 `_release_process_factories()` 归还一次引用。
- **DCompRenderer**：构造失败（DComp 不可用 / 设备链创建失败）时归还父类已持有的工厂引用，避免工厂计数泄漏；`shutdown()` 幂等并沿用父类引用归还；进程级设备链仍由 `shutdown_dcomp_shared()` 在 `shutdown_window_manager()` 中统一释放。
- **销毁路径收口**：`Window.run()` finally → `renderer.shutdown()`（归还实例引用）；`platform.shutdown_system()` → `_bundle.shutdown()` → `shutdown_window_manager()`（窗口管理器 COM + 共享 DComp 设备链）；测试 fixture（conformance / 新增用例）显式 `shutdown()`。
- **测试**：新增 `tests/platform/test_d2d_factory_ownership.py`（6 用例：两实例先销毁一个另一实例仍可测量+绘制、shutdown 幂等、ensure-only 不改计数、无配对 release 安全忽略、假工厂验证最后一次 release 只销毁一次、DComp 构造失败归还引用）。
- **门禁**：ruff 0 错误 / mypy 0 错误（177 文件，platform 仍在既定 ignore_errors 基线内）/ pytest 5186 passed, 6 skipped（2026-10-25 实测）。真实窗口绘制路径由 T5.3 覆盖。

---

## T3.3 DComp 设备丢失恢复

**优先级**：P1  
**依赖**：T3.2  
**建议改动面**：`src/tiny_gui/platform/windows/dcomp_renderer.py`、`d2d_renderer.py`

### 背景

- D2D 只处理 `D2DERR_RECREATE_TARGET` / `D2DERR_WRONG_RESOURCE_DOMAIN`；
- DComp 的 `EndDraw` 失败仅记录 warning 并销毁单层；
- 全仓没有 `DXGI_ERROR_DEVICE_REMOVED` / `DXGI_ERROR_DEVICE_LOST` 处理；
- `_device_bundle` 创建后没有重建路径。

GPU 重置 / TDR 后，合成器会永久失效。

### 实施步骤

1. 在 `EndDraw` / `Commit` / `Present` 失败处识别设备丢失 HRESULT。
2. 定义恢复流程：
   - 释放 device / swap chain / layers / bitmaps；
   - 下一帧重新创建 device bundle 与层表面；
   - 标记所有层脏并请求重绘。
3. 恢复失败时降级到 D2D 单层（若可用）或记录致命错误。
4. 增加可注入的失败测试（fake HRESULT），不要依赖真实 GPU 重置。

### 验收标准

- [x] 注入设备丢失后，下一帧能恢复并继续绘制；
- [x] 不崩溃、不无限重建；
- [x] 有日志与测试覆盖。

### 实现方案与落地（2026-10-25）

- **设备丢失识别**：`d2d_renderer.py` 新增 `DXGI_ERROR_DEVICE_REMOVED/HUNG/RESET/DRIVER_INTERNAL_ERROR` 与 `is_device_lost_hresult()`（`D2DERR_RECREATE_TARGET` 等窗口缩放的预期状态**不**视为设备丢失）。
- **D2D 单层路径**：`end_paint` 识别设备丢失后释放 RT、brush 与位图缓存，记录 error 并 `InvalidateRect` 请求整窗重绘（下一帧硬件失败自动回退 WARP）。
- **DComp 恢复入口**：新增 `DCompRenderer._handle_device_lost()`：丢弃全部窗口合成资源（`_drop_all_compositions`）、清空位图缓存、释放本地设备链引用并经 `invalidate_shared_device_bundle()` 丢弃进程级共享 bundle（仅当全局仍指向该 bundle）、请求整窗重绘。
- **触发点**：`end_paint_layer`（表面 EndDraw）、`end_layered_frame`（Commit）识别设备丢失走统一入口；Commit 的恢复延后到 `EndPaint` 之后执行。
- **下一帧重建**：`begin_layered_frame` 先 `_ensure_device_bundle()`（`_shared_device_bundle` 为空时重新创建设备链）；`_ensure_composition` / `_create_layer` 重建 target / root visual / 每层表面，新层天然 `pending`（全部重绘）。共享 bundle 被其他实例失效时，本实例自动丢弃陈旧合成资源并重新获取。
- **EndPaint 收尾**：`_discard_composition(preserve_paint_state=True)` 在设备丢失期间保留当前帧 paint struct 与 `_frame_active`，避免恢复清理导致 `EndPaint` 被跳过而触发 WM_PAINT 风暴。
- **有界恢复**：10 秒窗口内最多恢复 3 次；超过后 `_layers_disabled=True`，`supports_layers` 返回 False，Window 自动切换到父类 `D2DRenderer` 单层路径（`begin_paint`/`end_paint`），不再无限重新创建设备链。
- **测试**：新增 `tests/platform/test_dcomp_device_lost.py`（6 用例，注入假 HRESULT / 假 bundle）：EndDraw 与 Commit 设备丢失路由、恢复释放设备链与全部层并保留 EndPaint 状态、下一帧重建后层全部 pending、连续丢失降级单层、正常 HRESULT 不误判、D2D end_paint 丢弃 RT 并请求重绘。
- **门禁**：ruff 0 错误 / mypy 0 错误（177 文件）/ pytest 5192 passed, 6 skipped（2026-10-25 实测）。真实 GPU 重置场景由 T5.3 覆盖。

---

## T3.4 COM / 线程亲和性守卫；移除 `time.sleep` workaround

**优先级**：P2  
**依赖**：T3.2  
**建议改动面**：`platform/windows/*`

### 内容

1. 渲染器与窗口关键方法增加 UI 线程断言（至少 debug 模式）。
2. 集中 COM 初始化/反初始化：
   - `window_manager.py`、`d2d_renderer.py`、`system.py` 当前各自 CoInitialize；
   - 明确线程边界，避免在错误线程 CoUninitialize。
3. `exit_fullscreen` 中的 `time.sleep(0.05)` 改为等待窗口状态事件 / 消息确认。
4. 检查 `WindowsWindow.destroy()` 的幂等性（文档称幂等但无守卫、不清 `_hwnd`）。

### 验收标准

- [x] 跨线程误用能被断言捕获；
- [x] 全屏切换不阻塞消息循环；
- [x] 重复 destroy 不向失效句柄发消息；
- [x] 真实窗口冒烟测试通过。

### 实现方案与落地（2026-10-25）

- **新增 `platform/windows/threading_support.py`**：
  - `assert_ui_thread(owner, method)`：仅 `__debug__` 构建启用，校验关键平台方法在对象记录的 `_ui_thread_id` 线程调用（`-O` 零开销；无 `_ui_thread_id` 的测试桩自动跳过）。
  - `acquire_com_apartment()` / `release_com_apartment()`：进程内唯一的 `CoInitializeEx` / `CoUninitialize` 入口，按**线程**引用计数（S_OK / S_FALSE 均配对释放）；`release` 只作用于调用线程，不会在其他线程反初始化 COM。
- **COM 集中化**：`window_manager`（任务栏 COM）、`d2d_renderer._get_wic_factory`（WIC，进程级工厂持套间引用直到退出）、`system.open_folder`（文件对话框）全部改走上述入口，移除各自的直接 `CoInitializeEx` / `CoUninitialize`。
- **线程边界**：`WindowsWindowManager` 记录 `_com_thread_id`；`cleanup()` 在错误线程时跳过 taskbar COM Release 与 `CoUninitialize` 并记录 warning（避免跨线程直接调用 COM vtable）。
- **渲染器断言**：`D2DRenderer.__init__` 记录 UI 线程；`begin_paint` / `end_paint` / `invalidate` / `cleanup` / `shutdown` 校验；`DCompRenderer` 的 `mark_layer_dirty` / `mark_all_layers_dirty` / `begin_layered_frame` / `begin_paint_layer` / `end_paint_layer` / `end_layered_frame` / `cleanup` / `shutdown` 校验。
- **窗口断言与销毁幂等**：`WindowsWindow` 记录 `_ui_thread_id`；`show/hide/destroy/set_position/set_size/set_bounds/invalidate_rect/update/schedule_repaint/stop_animation_timer/minimize/maximize/restore/enter_fullscreen/exit_fullscreen` 校验。`destroy()` 新增 `_destroyed` 守卫，重复调用直接返回，销毁完成后清空 `_hwnd`（`WM_DESTROY` 期间句柄仍有效，路由注销正常）。
- **移除 `time.sleep(0.05)`**：`exit_fullscreen` 改为 `ShowWindow(SW_RESTORE)` 后直接 `SetWindowPos`（同步发送 `WM_WINDOWPOSCHANGING/CHANGED`），不再阻塞消息循环。
- **测试**：新增 `tests/platform/test_windows_thread_affinity.py`（6 用例：渲染器跨线程断言、窗口跨线程断言、无 UI 线程 id 的桩跳过、COM 套间引用计数（假 ole32，独立线程）、exit_fullscreen 不调用 sleep、真实窗口重复 destroy 冒烟）；`test_windows_resource_lifecycle.py` 的 COM 清理用例迁移到 `release_com_apartment` 并新增错误线程跳过用例。
- **门禁**：ruff 0 错误 / mypy 0 错误（178 文件）/ pytest 5199 passed, 6 skipped（2026-10-25 实测，含真实窗口冒烟）。

---

## T3.5 headless 一致性测试增强

**优先级**：P2  
**依赖**：无

### 背景

- `HeadlessRunner.set_dpi_scale` 只改 runner 字段，不更新 window/renderer/context；
- `HeadlessRenderer` 未覆写分层协议，DComp 相关一致性不在矩阵内；
- conformance 的 D2D context 使用 `D2DGraphicsContext(None)`，draw 实际是 no-op。

### 内容

1. DPI 缩放贯穿 runner → window → renderer → context，并增加断言。
2. 增加 headless 分层协议模拟（可选），或明确“分层协议仅 DComp 测试”的边界。
3. conformance 增加真实绘制断言（可用 headless 记录调用序列，而不是 no-op）。
4. 为 `HeadlessRenderer.get_performance_stats` 返回真实统计（当前把刷新率当 fps）。

### 验收标准

- [x] DPI 测试能观察到实际缩放；
- [x] conformance 对绘制的断言不再是 no-op；
- [x] 文档说明哪些协议 headless 不覆盖。

### 实现方案与落地（2026-10-25）

- **DPI 贯穿**：`HeadlessWindow.set_dpi_scale()` 更新 DPI/物理尺寸来源；`HeadlessRenderer.set_dpi_scale()` 同步绘制/测量 context；`HeadlessGraphicsContext` 新增 `dpi_scale` / `set_dpi_scale()` / `to_physical()`；`HeadlessRunner.setup` 同步已有 renderer 的 DPI，`set_dpi_scale` 依次更新 window → renderer → context 再派发 `DPI_CHANGED`。
- **物理/逻辑口径**：`HeadlessRenderer.get_client_rect` 改为返回**物理像素**（`逻辑尺寸 × dpi_scale`），与 D2D `GetClientRect` 一致；UI 层按 DPI 换算后逻辑布局尺寸保持稳定（测试断言 400×300 在 DPI 1→2 后不变，物理尺寸 800×600）。`IRenderer.get_client_rect` 文档同步修正为物理像素。
- **分层协议模拟**：新增 `HeadlessLayeredRenderer`（`supports_layers=True`）：每视觉组独立记录 context、新建组首帧 pending、干净组跳过、`mark_layer_dirty` / `mark_all_layers_dirty` 驱动重绘、`end_layered_frame` 记录提交、组集合 diff 销毁旧组；不模拟表面合成/脏区局部更新/设备丢失（文档明确边界）。
- **conformance 矩阵**：后端参数化扩展为 `headless` / `headless_layered` / `d2d`；契约测试按能力分支（单层回退 vs 真分层语义）；新增绘制可观察断言（记录后端断言 rect/text 参数，D2D 无 RT 上下文显式 skip 并注明由 T5.3 真实窗口覆盖）、DPI 传播断言、帧统计断言。
- **真实统计**：`HeadlessRenderer.get_performance_stats` 返回 begin/end_paint 实测的 `frame_time_ms` / `fps` 与本帧 `draw_calls`（不再把 refresh_rate 当 fps）；既有测试同步更新。
- **测试**：`tests/headless/test_headless_rendering.py` 更新统计用例并新增 DPI 客户区用例；`tests/headless/test_headless_events.py` 新增 runner → window → renderer → context 的 DPI 传播与逻辑尺寸稳定用例；conformance 覆盖三种后端。
- **文档**：`docs/RENDERING_QUICK_REFERENCE.md` 更新后端说明与已知限制（headless 无像素输出 / 分层仅模拟 / DPI 只传播不缩放记录坐标）；`platform/headless/__init__.py` 补充模块结构与覆盖边界。
- **门禁**：ruff 0 错误 / mypy 0 错误（178 文件）/ pytest 5225 passed, 11 skipped（2026-10-25 实测）。

---

# Phase 4：结构与一致性（P2）

## T4.1 拆分 Window

**优先级**：P2  
**依赖**：T1 完成  
**建议改动面**：`src/tiny_gui/ui/window.py`

### 当前问题

约 2601 行 / 140 个方法，混合：平台转发、事件路由、焦点、overlay host、托盘、帧调度、关闭销毁。

### 推荐拆分

1. `WindowEventRouter`：事件分发 / 捕获冒泡 / 悬停追踪（可复用 `EventDispatcher`）。
2. `WindowPlatformFacade`：平台窗口 API 转发（当前大量直接委托）。
3. `WindowTrayController`：托盘相关（可下沉到 platform）。
4. `WindowRenderPipeline`：分层视觉组声明、脏区上报、绘制循环。
5. `Window` 保留：生命周期、公开 API、依赖组装。

### 验收标准

- [x] `window.py` 行数显著下降（目标 < 1500，分阶段）；
- [x] 公开 API 不变；
- [x] 事件 / 浮层 / 帧调度测试全通过；
- [x] 性能基线无显著回归。

### 实现方案与落地（2026-10-25）

- **拆分结果**：`ui/window.py` 2620 → 1222 行；新增 4 个协作模块：
  - `ui/window_platform.py` — `WindowPlatformFacade`：位置/尺寸查询、透明度/置顶、标题栏、状态约束、显示状态、全屏、任务栏、刷新/客户端矩形、显示器、状态持久化、文件拖放、无边框拖拽、IME 控制、关闭处理器。`Window` **继承**该门面，公开方法/MRO 语义不变。
  - `ui/window_events.py` — `WindowEventRouter`：`handle_event` / 三阶段路由 / 鼠标目标解析与点击合成 / 键盘/字符/IME 路由 / 浮层外点关闭拦截 / 交互态校正 / 捕获与悬停清理 / 事件注册。`EventDispatcher` 与 `ClickSynthesizer` 仍由 `Window` 持有。
  - `ui/window_pipeline.py` — `WindowRenderPipeline`：视觉组脏区归因、`request_repaint_from` / `request_layout_from`、帧绘制主流程（TRANSIENT/PERSISTENT/POST_FRAME）、单层与分层绘制循环、帧循环挂起/恢复。
  - `ui/window_tray.py` — `WindowTrayController`：托盘绑定状态与「关闭隐藏到托盘」流程；托盘默认菜单/双击回调指向 `Window.show_from_tray`（保持回调身份与既有测试一致）。
- **兼容入口**：`_on_paint` / `_dispatch_event` / `_route_event` / `_layer_dirty_reports` / `_suspend_frame_loop` / `_resume_frame_loop` / `bind_tray` 等保留为薄委托；`_tray_bound` / `_start_minimized` / `_hidden_to_tray` 变为只读兼容属性。
- **状态归属**：帧调度标志（`_needs_layout` / `_painting` / `_frame_scheduled` / `_pending_*`）仍存放在 `Window`（组件层直接读写），管线只做编排；托盘状态归控制器。
- **性能**：与同一台机器重测的 HEAD 基线对比（`S1/S3/S9`），无 >20% 回归（S3 布局抖动 +7.8%，其余场景持平或更快；原 07:12 基线文件与当前 demo 绘制数不一致，已弃用）。
- **门禁**：ruff 0 错误 / mypy 0 错误（182 文件）/ pytest 5225 passed, 11 skipped（2026-10-25 实测）。

---

## T4.2 拆分 Input（IME / 选区 / 撤销状态机）

**优先级**：P2  
**依赖**：T1 完成  
**建议改动面**：`src/tiny_gui/ui/form/input.py`

### 当前问题

约 2543 行，属性、布局、渲染、IME、撤销、剪贴板、选区全部在一个类。

### 推荐拆分

1. `InputTextModel`：文本、光标、选区、行/列映射；
2. `InputImeController`：IME 组合、候选窗口位置、事件；
3. `InputHistory`：撤销/重做栈；
4. `Input`：布局、渲染、事件编排、公开 API。

### 验收标准

- [x] 输入 / IME / 撤销 / 选区测试全通过；
- [x] 行为不变；
- [x] 每一步独立提交，避免大爆炸式重写。

### 实现方案与落地（2026-10-25）

- **`InputTextModel`**（`ui/form/input_text_model.py`）：文本内容、光标、选区与纯编辑/移动逻辑（按簇退格/删除、词边界移动、选区扩展/折叠、全选/选词、逻辑与视觉行列映射、快照）。方法只改自身状态并返回新文本，通知/历史/重绘由 `Input` 编排；`Input.cursor_pos` / `selection_start` / `selection_end` 变成模型代理 property。
- **`InputHistory`**（`ui/form/input_history.py`）：撤销/重做双栈与容量上限，快照格式 `(text, cursor_pos, sel_start, sel_end)` 不变。
- **`InputImeController`**（`ui/form/input_ime.py`）：组合态（`composing` / `composition_text` / `end_time`）、组合开始/提交/取消、WM_CHAR 100ms 去重窗口、IME 设置应用；候选窗口位置计算仍由 `Input._set_ime_window_position` 负责（依赖测量与布局）。
- **兼容性**：`_handle_ime_composition*` / `_set_ime_window_position` / `_insert_text` / `_handle_backspace` / `_undo` / `_redo` 等内部入口保留（委托或薄包装）；`_ime_composing` / `_ime_composition_text` / `_ime_end_time` 变为兼容 property，`Window` 的通用 IME 清理路径行为不变。
- **门禁**：ruff 0 错误 / mypy 0 错误（185 文件）/ pytest 5225 passed, 11 skipped（2026-10-25 实测）。

---

## T4.3 拆分 D2D / DComp 渲染器

**优先级**：P2  
**依赖**：T3.2–T3.3  
**建议改动面**：`platform/windows/d2d_renderer.py`、`dcomp_renderer.py`

### 推荐拆分

- COM/vtable/封装基础设施；
- Path 实现；
- WIC / 图像解码；
- `D2DGraphicsContext`；
- `D2DRenderer`；
- DComp 层状态 / 设备 bundle / 合成器。

### 验收标准

- [x] 行为不变；
- [x] 真实窗口冒烟 + conformance 通过；
- [x] 每个子模块有独立测试或至少直接覆盖。

### 实现方案与落地（2026-10-25）

- **D2D 拆分**（`d2d_renderer.py` 3532 → 73 行门面）：
  - `d2d_com.py`（1577 行）：DLL 加载、GUID/结构体/vtable 槽位、COM 调用封装、D2D/DWrite/WIC 扁平 API、DXGI 错误码、进程级工厂引用计数；
  - `d2d_path.py`（254 行）：`D2DPath`；
  - `d2d_image.py`（308 行）：WIC 解码、BMP 回退、`_ImageKeyCache`；
  - `d2d_context.py`（1077 行）：`D2DGraphicsContext`（绘制/测量/缓存/变换/位图缓存）；
  - `d2d_renderer_impl.py`（538 行）：`D2DRenderer`（DC RT 生命周期、WARP 回退、设备丢失处理）；
  - `d2d_renderer.py`：兼容门面，显式导出公开名字，`__getattr__` 回退子模块。
- **DComp 拆分**（`dcomp_renderer.py` 1129 → 74 行门面）：
  - `dcomp_com.py`（117 行）：dcomp/d3d11 DLL、IID、vtable 槽位、能力探测、QueryInterface；
  - `dcomp_device.py`（201 行）：进程级 D3D11/D2D/DComp 设备链（共享/重建/失效）；
  - `dcomp_layers.py`（64 行）：`_LayerState` / `_WindowComposition`；
  - `dcomp_renderer_impl.py`（783 行）：`DCompRenderer` 分层协议主体；
  - `dcomp_renderer.py`：兼容门面。
- **兼容机制**：门面模块使用自定义 `ModuleType.__getattr__` 读取回退到子模块；`__setattr__` 把写入（测试 monkeypatch 私有函数/可变状态，如 `_d2d_factory_refcount` / `_wic_failed` / `_shared_device_bundle`）同步到所有持有同名属性的子模块，且门面不保留副本，保证内部实现读取到补丁值、内部状态更新后读取不陈旧。既有测试（WIC / 文本装饰 / 工厂所有权 / DComp 设备丢失 / 帧调度）无需修改。
- **覆盖**：`tests/platform/test_windows_resource_lifecycle.py`（真实窗口创建/销毁/重建冒烟）与 `tests/platform/conformance/`（headless / headless_layered / d2d）全部通过。
- **门禁**：ruff 0 错误 / mypy 0 错误（194 文件）/ pytest 5225 passed, 11 skipped（2026-10-25 实测）。

---

## T4.4 主题快照收口 + 值对象不可变

**优先级**：P2  
**依赖**：无  
**建议改动面**：`src/tiny_gui/theme/*`、`src/tiny_gui/core/graphics.py`、`ui/display/card.py`、`ui/chart/chart.py`

### 问题

1. `theme_manager` 是进程级可变单例；`Card`/`Chart` 在构造期烘焙主题值，只在 `on_mount` 注册监听，构造后/卸载期间切主题会导致重新挂载仍是旧色。
2. `Theme.overrides` 在派生之后覆盖，覆盖 `primary` 不会重算 `primary_light9` 等派生 token。
3. `Color` / `Rect` 文档称不可变，但可被赋值；`Color.from_hex` 的 LRU 返回共享实例。

### 实施步骤

1. 冻结 `Color` / `Rect` / `Font`（禁止 `__setattr__`，缓存字段在构造期完成），修复受影响的测试。
2. 组件不要在 `__init__` / `_build` 中缓存主题值；统一在 render/layout 读取，或挂载时强制刷新。
3. Card/Chart 在 `on_mount` 时主动重建一次，确保构造后切主题也能生效。
4. 明确 `overrides` 语义：
   - 方案 A：只允许 seed 级覆盖，派生 token 由 seeds 重算；
   - 方案 B：保留最终覆盖，但在文档中明确“不重算派生 token”，并加测试。
5. 若未来需要 per-window 主题，单独 ADR（当前单窗口可暂不做）。

### 验收标准

- [x] `Color` / `Rect` 不可变；
- [x] 构造后切主题、卸载期间切主题、重新挂载后颜色正确；
- [x] `overrides` 行为有文档与测试；
- [x] 无硬编码颜色。

### 实现方案与落地（2026-10-25）

- **值对象冻结**：`Rect` / `Color` / `Font` 覆写 `__setattr__` / `__delattr__`（赋值/删除抛 `AttributeError`），字段在 `__init__` 用 `object.__setattr__` 写入；`Rect` 的 `right/bottom`、`Color` 的 `_rgb` 改为构造期预计算（不可变对象无法惰性写回缓存）。新增 `tests/core/test_value_objects_immutable.py`；`test_perf_optimizations.py` 的 `_rgb` 惰性缓存断言更新为构造期填充。
- **Card 主题快照**：记录 `_built_theme`（构建时主题实例）；`on_mount` 在主题已变化时重建内部子树（复用用户 `child`，不丢组件状态）；主题监听改在 `on_unmount` 注销（原为覆写 `unmount`）。构造后切主题 → 挂载生效；挂载中切主题 → 监听重建；卸载期间切主题 → 重新挂载生效。
- **Chart 主题快照**：`on_mount` 新增 `_refresh_theme_colors()`（非显式配色时按当前主题重算默认配色），主题监听复用同一方法；构造后切主题再挂载也能生效。
- **overrides 语义（方案 B）**：明确为“派生后最终覆盖、不重算派生 token”，写入 `SeedTokens` / `_apply_overrides` 文档；新增测试（覆盖 `primary` 不改变 `primary_light9` / `default_hover_bg`；改种子 `color_primary` 才会一致重算）。
- **门禁**：ruff 0 错误 / mypy 0 错误（194 文件）/ pytest 5242 passed, 11 skipped；性能基线无 >20% 回归（2026-10-25 实测）。

---

## T4.5 属性模型收敛

**优先级**：P2  
**依赖**：无  
**建议改动面**：`ui/core.py`、`ui/attributes.py`、`ui/form/input.py`、`core/binding.py`

### 问题

- 同时存在 `_wrap_property_setter` 包装 property 与 `reactive_attr` descriptor；
- `Component.__init__` 对两类属性分别特殊处理；
- `binding._get_original_setter` 需要识别 `_original_fset` 与 `_raw_setter`；
- `Input.padding_x` 的 getter 返回 `effective_padding_x`，读到的不是写入值。

### 实施步骤

1. 盘点手写 property，按 `agents.md` §12 决策树标记可迁移项。
2. 逐步迁移到 `reactive_attr`；保留有额外逻辑的 property。
3. 修正 `Input.padding_x/padding_y`：getter 返回原始值，另设 `effective_padding_x/y` 只读属性。
4. 统一 `__init__` kwargs 的属性识别逻辑，减少两套分支。
5. 加属性行为测试：赋静态值 / 响应式值 / 运行时切换 / unmount-remount。

### 验收标准

- [x] 不改变组件公开属性语义；
- [x] `padding_x` 读写一致；
- [x] 两套机制的识别逻辑集中到一处；
- [x] 全量测试通过。

### 实现方案与落地（2026-10-25）

- **识别逻辑集中**：`core/binding.py` 新增公开 `get_attr_setter(owner, name)`（走 MRO，识别 `property` → `_original_fset`/`fset` 与 `ReactiveAttr` → `_raw_setter`，鸭子类型避免 core → ui 反向依赖）。`_get_original_setter` 与 `Component.__init__` 的 kwargs 校验/赋值共用该函数，删除原来的「property / descriptor」两套分支。
- **属性盘点**：用 AST 扫描全部组件的「getter 直接返回字段 + setter 带 setter 装饰器」模式；剩余手写 property 绝大多数仍含额外逻辑（缓存清理、钳制、`_rebuild`、clamp、子组件重建、多字段联动），按 `agents.md` §12 决策树**保留手写 property**；机械样板属性在 M5-2 已全量迁移 `reactive_attr`，无需再次迁移。
- **Input.padding_x/padding_y**：getter 改为返回用户写入的原始值（未设置为 `None`），生效值统一读 `effective_padding_x/y`（与其内部 layout 口径一致）；新增读写一致测试。
- **测试**：`test_attributes.py` 新增「手写 property 走同一 kwargs 通道」「get_attr_setter 识别两种机制」；`test_input.py` 新增 padding 原始值/生效值测试。
- **门禁**：ruff 0 错误 / mypy 0 错误（194 文件）/ pytest 5245 passed, 11 skipped（2026-10-25 实测）。

---

## T4.6 core 设施边角语义

**优先级**：P2  
**依赖**：无

### 子项（每项独立提交）

1. **Store 子代理陈旧**：父容器替换后，已持有的子代理仍指向旧 raw；明确 `reconcile` / 整表替换的失效边界并加测试。
2. **Store 键与方法名冲突**：`__getattr__` 只在常规查找失败时触发，键名 `items/keys/get` 会被方法遮蔽；文档说明或提供 `store["items"]` 统一入口。
3. **Selector 节点无淘汰**：`_nodes` 对见过的 key 永久保留；流式 id 场景增加淘汰/重置 API。
4. **Scheduler transient 去重**：`add_transient_callback` 同一回调重复注册会执行多次；确认是否需要去重。
5. **AnimationManager 死字段/状态自洽**：`_target_fps` / `_frame_interval` 是否仍有意义；暂停时 `has_active_animations()` 的语义。

### 验收标准

- [x] 每项有明确行为文档与测试；
- [x] 不引入全局可变状态的新问题。

### 实现方案与落地（2026-10-25）

1. **Store 子代理失效边界**：`StoreNode` 增加 `_detached` / `is_detached`；父容器整体替换、删除或列表结构性插入/删除/重排时旧子代理标记失效：
   - 读取返回**脱离树的快照**（旧 raw，不再跟随 store；避免触发既有行内 memo 的异常噪声）；
   - 写入/结构操作（赋值、删除、append/insert/remove/pop/clear、路径下钻、produce/reconcile）抛 `RuntimeError`；
   - `reconcile` 在容器类型不变且未重排时原地更新，子代理保持有效；整体 `set_store(new)` 保留根代理、失效旧子代理；`unwrap` 为显式逃逸口。
2. **Store 键名冲突**：模块/类文档明确「属性读取优先命中代理方法，同名键用 `store[key]` / `store.get(...)`；`store.items = ...` 仍按键写入」，新增测试锁定。
3. **Selector 节点淘汰**：新增 `node_count` / `discard(key)` / `clear()`；淘汰后再次读取按当前选中态重建节点；文档说明订阅关系需重建。
4. **Scheduler transient 去重**：`add_transient_callback` 对同一回调去重（含等值 bound method），每帧最多执行一次；ticker 回调内重注册无需先移除。新增 `tests/core/test_scheduler.py`（去重 / 自动清空 / 重注册 / 相位流转 / reset）。
5. **AnimationManager 死字段**：删除从未参与调度的 `_target_fps` / `_frame_interval` 与 `set_target_fps()`（帧率由显示器刷新率驱动）；`has_active_animations()` 文档明确「逻辑活跃状态，与最小化暂停无关」并加测试。既有测试同步更新。
- **门禁**：ruff 0 错误 / mypy 0 错误（194 文件）/ pytest 5257 passed, 11 skipped（2026-10-25 实测）。

---

# Phase 5：验证与文档（P1/P2）

## T5.1 mypy 收敛 platform

**优先级**：P1  
**依赖**：T3 主要任务完成后  
**建议改动面**：`pyproject.toml`、`src/tiny_gui/platform/*`

### 背景

`mypy` 对 `tiny_gui.platform.*` 整体 `ignore_errors = true`，而这是 ctypes / COM / 生命周期风险最高的区域。

### 实施步骤

1. 先摘除 `platform.headless.*`；
2. 再按子模块摘除 `platform.windows`（建议顺序：`renderer_factory`、`capabilities`、`window.py`、`system.py`、`d2d_renderer.py`、`dcomp_renderer.py`）；
3. 为 ctypes 调用补最小类型注解 / `Protocol` / `cast`；
4. 每个模块独立提交，保持 `mypy src` 0 错误。

### 验收标准

- [x] 至少 `platform.headless` 与 `platform.windows` 的非渲染模块摘除 `ignore_errors`；
- [x] 全量 mypy 0 错误；
- [x] 不通过 `# type: ignore` 大面积压制（需统计新增 ignore 数量）。

### 实现方案与落地（2026-10-25）

- **override 拆分**：`pyproject.toml` 的 `tiny_gui.platform.*` 只保留 `ignore_missing_imports`（ctypes 无存根），删除整体 `ignore_errors`；新增 D2D/DComp 渲染器实现（11 个模块：`d2d_com` / `d2d_context` / `d2d_image` / `d2d_path` / `d2d_renderer` / `d2d_renderer_impl` / `dcomp_com` / `dcomp_device` / `dcomp_layers` / `dcomp_renderer` / `dcomp_renderer_impl`）的显式 `ignore_errors` 基线。
- **纳入检查**：`platform.headless.*` 全部、`platform.windows` 的 `coordinates` / `font_fallback` / `renderer_factory` / `system` / `threading_support` / `window` / `window_manager`，以及 `platform` 根模块（`__init__` / `rendering` / `system`）均已接受 mypy 检查。
- **修复方式**：补最小类型注解（`Optional[...]` 默认值、`Dict` / `List` 容器变量、`Callable` 字段），ctypes `Any` 返回值用 `int()` / `bool()` / `str()` 显式收窄；`sys.platform` 分支改为条件表达式避免“不可达”误报；文件对话框返回类型改为 `Optional[Union[str, List[str]]]` 并按保存/打开语义收窄。未新增任何 `# type: ignore`。
- **门禁**：ruff 0 错误 / mypy 0 错误（194 文件，platform 渲染器基线保留）/ pytest 全量通过（2026-10-25 实测）。

---

## T5.2 mypy 收敛 virtual_table mixin

**优先级**：P2  
**依赖**：可与 T4.3 并行

### 实施步骤

1. 为各 mixin 方法标注 `self: "VirtualTable"`；
2. 使用 `TYPE_CHECKING` 导入宿主类，避免运行时循环；
3. 逐个 mixin 摘除 `ignore_errors`；
4. 修复暴露出的真实类型问题（不要只加 ignore）。

### 验收标准

- [x] `pyproject.toml` 中 virtual_table 的 `ignore_errors` 被移除；
- [x] mypy 0 错误；
- [x] virtual_table 测试全通过。

### 实现方案与落地（2026-10-25）

> **方案偏差与理由**：任务建议的 `self: "VirtualTable"` 会被 mypy 拒绝（“The erased type of self is not a supertype of its class”，mixin 并非宿主类的父类）。实际改用 **Protocol + 直接 self 标注**：`self: "VirtualTableHost"`（mypy 允许 self 标注为 Protocol）。契约与目标一致，只增加一个纯类型声明模块。

- **`_typing.py`（仅 TYPE_CHECKING）**：新增 `VirtualTableHost(Protocol)`，声明 121 个宿主属性与 173 个方法签名；覆盖 `VirtualTable` 类级常量、`__init__` 状态、跨 mixin 方法与基类（`Component` / `_VirtualScrollContainer`）成员。运行期零开销。
- **mixin 标注**：10 个 mixin 共 200+ 方法/属性改为 `self: "VirtualTableHost"`；`TYPE_CHECKING` 导入宿主契约，无运行时循环。属性 getter/setter 与事件回调（`_handle_*`、`_on_h_scrollbar_scroll`、`_invalidate_*`）改用 `self: Any`：这些成员由 `VirtualTable.__init__` 直接访问，mypy 对“Protocol self 的结构性检查 + 宿主非显式实现 Protocol”存在误报；边界处保留返回值/参数注解，避免 `Invalid self argument`。
- **真实类型修复**：
  - 补 `Optional[...]` 可空状态声明（`_row_heights_cache` / `_editing_cell` / `_key_index_cache` / `_clipboard` / `_dragged_col_idx` 等）；
  - `TableColumn` 补 `sortable` / `editable` / `visible` / `filter_func` 类级声明，消除跨模块 `has-type`；
  - 默认值 `X = None` 统一为 `Optional[X]`；`data_mixin` 删除 `_rebuild_key_index` 后不可能为 None 的死分支；`clipboard_mixin._cells` 的 `line_parts` 显式 `List[str]`；
  - 方法回调注册用 `cast(Callable[..., Any], ...)` 收窄（仅 3 处解释性 cast，不是 ignore）。
  - **新增 `# type: ignore` 数量：0**。
- **基线摘除**：`pyproject.toml` 删除 `tiny_gui.ui.display.virtual_table.*` 的 `ignore_errors`，仅保留 `ctypes.*` 缺失存根放宽。
- **门禁**：ruff 0 错误 / mypy 0 错误（195 文件，D2D/DComp 渲染器实现仍为独立基线）/ virtual_table 相关 220 用例通过 / 全量 5257 passed, 18 skipped（2026-10-25 实测）。

---

## T5.3 真实后端测试

**优先级**：P1  
**依赖**：T3.2–T3.4

### 内容

1. 真实窗口创建 → 绘制 → resize → 最小化 → 恢复 → 关闭 → 重建；
2. DComp 分层渲染：脏层局部重绘、隐藏层清屏；
3. D2D / DComp 设备丢失注入；
4. DPI 切换 / 多显示器；
5. 窗口销毁后 COM / 工厂资源无泄漏。

### 执行策略

- CI 默认仍跑 headless；
- Windows 真实后端测试可用 marker（如 `@pytest.mark.windows_gui`）按需运行；
- 无法自动化的场景写入 `docs/` 手动验证清单。

### 验收标准

- [x] 至少覆盖真实窗口生命周期、DComp 分层、设备丢失注入；
- [x] 手动验证清单可执行；
- [x] 不把 `time.sleep` 当作同步手段。

### 实现方案与落地（2026-10-25）

- **新增 `tests/platform/test_real_backend.py`**（7 用例，`pytest.mark.windows_gui`）：
  - `TestRealWindowLifecycle`：真实 HWND 创建 → 绘制 → resize（层表面尺寸随客户区重建）→ 显示/最小化/恢复 → 关闭（路由表/HWND/渲染器窗口资源释放）→ 同进程重建新窗口；
  - `TestRealDpiSwitch`：直接投递 `WM_DPICHANGED`（不依赖双显示器），验证 `_current_dpi`、`DpiChangedEvent(old,new,scale)`、`_needs_layout`，并固定 `get_dpi_scale=1.5` 验证逻辑尺寸 = 物理客户区 / 总缩放；另测 `get_monitor` / `move_to_monitor`；
  - `TestRealLayeredRendering`：DComp 脏层局部重绘（仅浮层组产生一次表面更新，base 层保持干净）、浮层移除后组表面释放；`_call_com` 注入 `DXGI_ERROR_DEVICE_REMOVED` 后释放共享设备链/全部层，下一帧重新获取并重建；
  - `TestRealResourceLifecycle`：关闭后窗口路由表 / HWND / `_compositions` / `_render_targets` 清理，`renderer.shutdown()` 后 D2D 工厂引用计数回到基线；
  - 全部同步驱动：`on_paint_requested` + `event_loop.process_events()`，**不使用 `time.sleep`**。
- **opt-in 机制**：`tests/conftest.py` 新增 `--windows-gui` 选项与 `pytest_collection_modifyitems`（默认跳过 `windows_gui`，兼容 `TINY_GUI_REAL_WINDOW_TESTS=1`）；`pyproject.toml` 注册 marker。CI/headless 默认执行时 7 个用例显示 skipped（全量 18 skipped）。
- **手动清单**：新增 `docs/MANUAL_VERIFICATION_WINDOWS.md`，覆盖 DComp 分层隔离、真实驱动重置（Win+Ctrl+Shift+B）、逐显示器 DPI、多显示器、20 次窗口生命周期、D2D 回退、GDI/USER 句柄与工厂引用泄漏；含自动命令、判定标准与“最后校验”。
- **门禁**：真实后端 7 passed（本机交互式桌面，连续 5 次稳定）；默认全量 5257 passed / 18 skipped（2026-10-25 实测）。

---

## T5.4 文档同步与 `agents.md` 收敛

**优先级**：P2  
**依赖**：T1–T4 主要行为稳定后

### 已知漂移

- `docs/GUIDE_rendering.md` 仍描述内存 DC + BitBlt，实际是 D2D DC Render Target；
- `docs/GUIDE_event_priority.md` / `docs/GUIDE_animation.md` 仍写 `WindowManager.schedule_repaint(hwnd)`；
- `README.md` 仍有旧坐标转换 / WindowManager 表述；
- `agents.md` 已约 149KB，包含大量实现细节，存在“第二份规范”漂移风险。

### 实施步骤

1. 全仓检索过时术语：`BitBlt`、`memory_dc`、`WindowManager.schedule_repaint`、`WindowManager 转换坐标`；
2. 更新文档，确保与当前代码一致；
3. 把 `agents.md` 拆为：
   - 不可协商的架构规则 / 禁则；
   - 指向 `docs/GUIDE_*` 的实现细节；
4. 在文档中加入“最后校验日期 / 对应版本”。

### 验收标准

- [x] 上述过时表述清零；
- [x] `agents.md` 明显瘦身，规则与教程分离；
- [x] 文档中的类名/方法名可被 `grep` 验证存在。

### 实现方案与落地（2026-10-25）

- **过时术语清零**：全仓 `BitBlt` / `memory_dc` / `WindowManager.schedule_repaint` / `WindowManager 坐标转换` 0 命中；额外清理 `_memory_dc` / `_dirty_components` / `flush_layout_updates` / `get_dpi_scale` / “双缓冲” 等旧架构表述。
- **`GUIDE_rendering.md` 整篇重写**（441 行）：按当前代码描述 D2D DC Render Target / DComp 分层表面、两条入帧通道（交互 `request_repaint_from → invalidate → WM_PAINT`；动画 `IWindow.schedule_repaint → WM_TIMER`）、`paint_single_layer` / `paint_layers`、脏区并集/局部更新/隐藏层表面回收、DComp `_handle_device_lost`（10s 内 >3 次降级）与 D2D 内联 `EndDraw` 处理、性能统计与 FAQ。
- **`agents.md` 收敛**：149,809 bytes / 2,648 行 → 66,065 bytes / 885 行（-56%）；保留 §1–§23 全部 23 条规则与检查清单/陷阱/Enum/门禁/日志规范，删除示例与实现细节；新建 `docs/GUIDE_implementation_patterns.md`（115,837 bytes）承接移出内容，各节保留锚点链接；顶部与末尾统一“最后校验：2026-10-25（tiny_gui 0.7.0）”。
- **其他同步**：README 坐标系表述与“双缓冲渲染”改为平台层逻辑坐标转换 / DComp 分层 + D2D 单层；`GUIDE_animation.md`、`GUIDE_event_priority.md` 改为 `IWindow.schedule_repaint()`；`RENDERING_QUICK_REFERENCE.md` 后端默认改为 DComp、D2D 回退；`GUIDE_cursor.md` 修正“委托 WindowsWindowManager”为 `WindowsWindow` / `WM_SETCURSOR`。
- **规则不丢校验**：明确规则词总数前后一致（必须/禁止/严禁/不得 合计 120）；符号抽查 20+ 个均能在 `src/` 命中（唯一“不存在”项为文档明确标注已删除的 `Component.to_local_position`）。

---

## T5.5 测试稳定性

**优先级**：P2  
**依赖**：无

### 内容

1. 替换 `time.sleep`（当前约 44 处）为可注入 scheduler / 手动推进 / 事件等待；
2. 清理 `monkeypatch` + `object.__new__` 造半初始化对象的测试，尽量走真实构造；
3. 统一重置全局状态（`_current_window`、`_system_instance`、共享工厂、measure cache）的 fixture；
4. 标记慢测试，避免无意义地拉长全量回归。

### 验收标准

- [x] 全量测试在 30s 内稳定通过；
- [x] 连续跑 10 次无随机失败；
- [x] `time.sleep` 数量显著下降（目标 < 10）。

### 实现方案与落地（2026-10-25）

- **`time.sleep` 清零（46 → 0，仅文档提及）**：
  - `tests/core/test_background.py`：完成等待改 `Thread.join(timeout)`；取消/阻塞用 `threading.Event`（started/release/blocker），移除所有固定 sleep（含 2.5s/10s 长等待）；
  - `tests/core/test_timer_manager.py` / `test_timer_priority.py`：定时器触发用 `threading.Event.wait()`；优先级测试用自定义 scheduler 计数后再 `EventLoop.process_events()`，不再靠 sleep 等待线程；
  - `tests/core/test_resource.py`：后台结果回主线程改为包装 `EventLoop.post_event` 置位 Event，再显式排空队列。
- **全局状态隔离**：`tests/conftest.py` autouse fixture 扩展为 `_reset_global_state`：每个测试前后清 `_current_window`，测试后 `shutdown_system()`（托盘/隐藏窗口/COM 套间/进程级后端资源），并清空 D2D 进程级文本测量缓存 `d2d_com._measure_cache`。
- **半初始化对象清理**：保留 13 处 `object.__new__`（D2D/DComp COM vtable、HWND 消息解码、唤醒窗口测试桩），这些场景需要绕过真实 GPU/窗口构造，属受控测试替身；未新增此类用法。
- **慢测试标记**：当前最慢用例 < 0.7s（`test_backend_selection` 的渲染器/子进程探测），全量约 26s，无需按慢测试拆分；`windows_gui` 真实后端用例默认 skip，不拉长 CI 回归。
- **稳定性**：背景/定时器/资源相关 60 用例连续 5 次通过；全量连续 10 次均为 `5257 passed, 18 skipped`（24.2–25.0s，无随机失败）；单次全量约 24–26s（2026-10-25 实测）。

---

# 6. 已知但暂不处理

以下问题已确认，但优先级低于上述任务，避免扩大范围：

| 问题 | 原因 / 处理建议 |
|:---|:---|
| GridView STRETCH 事后改写 bounds | 需要先复现具体错位场景，再决定是否重构；可另开任务 |
| 虚拟表格 3 轮迭代收敛 | 与虚拟表格 mixin 类型收敛一起做，避免双重改动 |
| 组件硬编码尺寸（Select 160、Menu 240、Tabs 300/50、Component 默认 100×30） | 低风险，逐步迁移到 metrics/token |
| 单窗口架构限制 | 已在 `agents.md` 记录；多窗口需独立 ADR |
| Store `unwrap` / 路径订阅的高级语义 | 属于 API 设计问题，非当前架构阻塞 |
| 主题 per-window 隔离 | 依赖多窗口决策，暂不做 |

---

# 7. 证据索引（执行前请重新确认）

> 行号为评估时定位，代码变动后可能漂移；用符号名重新搜索。

| 主题 | 位置 |
|:---|:---|
| memo 注册到当前 owner | `src/tiny_gui/core/reactive.py`：`MemoNode.__init__`、`create_memo` |
| 控制流 untrack 重建 | `src/tiny_gui/ui/control_flow/for_each.py`：`_rebuild_children` |
| 绑定只清理 effect | `src/tiny_gui/core/binding.py`：`bind()` |
| Owner.dispose 清空 sources | `src/tiny_gui/core/reactive.py`：`Owner.dispose` |
| `all_children` 拼接 | `src/tiny_gui/ui/core.py`：`all_children` |
| `virtual_children` 契约 | `src/tiny_gui/ui/core.py`：`virtual_children` docstring |
| For 返回 `_children` | `src/tiny_gui/ui/control_flow/for_each.py`：`virtual_children` |
| Visible 返回 `_children` | `src/tiny_gui/ui/effects/visible.py`：`virtual_children` |
| Show 双列表 | `src/tiny_gui/ui/control_flow/show.py`：`_rebuild_children` |
| Card 裸改子列表 | `src/tiny_gui/ui/display/card.py`：`_build` |
| Select 裸移除 / 手工布局 | `src/tiny_gui/ui/form/select.py`：`_rebuild`、`layout`、`hit_test` |
| Tabs 裸改标题 | `src/tiny_gui/ui/navigation/tabs.py`：`_rebuild_tabs` |
| 浮层 push/dispose | `ui/form/select.py`、`ui/navigation/menu.py`、`ui/form/_picker_base.py`、`ui/feedback/tooltip.py`、`ui/feedback/popover.py` |
| ContentStack 死方法 | `src/tiny_gui/core/content_stack.py`：`hit_test`、`find_component_at` |
| OverlayManager 改父指针 | `src/tiny_gui/ui/overlay/overlay_manager.py`：`_detach_from_old_parent` |
| 主题单例 | `src/tiny_gui/theme/manager.py`：`theme_manager` |
| overrides 后置 | `src/tiny_gui/theme/theme.py`：`_apply_overrides` |
| Color 可变 / 缓存 | `src/tiny_gui/core/graphics.py`：`Color.__slots__`、`from_hex` |
| 渲染接口 hwnd | `src/tiny_gui/platform/rendering.py`：`begin_paint`、`mark_layer_dirty` |
| UI 直接用 hwnd | `src/tiny_gui/ui/core.py`：测量上下文相关方法 |
| D2D 工厂释放 | `src/tiny_gui/platform/windows/d2d_renderer.py`：`shutdown` |
| DComp EndDraw | `src/tiny_gui/platform/windows/dcomp_renderer.py`：`end_paint_layer` |
| unmount 顺序 | `src/tiny_gui/ui/core.py`：`unmount` |
| Timer 清空 | `src/tiny_gui/core/timer_manager.py`：`clear_all_timers`、`set_interval` |
| mypy 忽略 | `pyproject.toml`：`tiny_gui.platform.*`、`virtual_table.*` |
| conformance 空上下文 | `tests/platform/conformance/conftest.py`：`D2DGraphicsContext(None)` |
| 文档漂移 | `docs/GUIDE_rendering.md`、`docs/GUIDE_event_priority.md`、`docs/GUIDE_animation.md` |

---

# 8. 变更记录

| 日期 | 变更 | 执行者 |
|:---|:---|:---|
| 2026-10-25 | T5.1 完成：platform 非渲染模块摘除 `ignore_errors`，覆盖 headless 全部 + Windows 非渲染 7 模块 + platform 根模块；D2D/DComp 渲染器保留显式基线 | — |
| 2026-10-25 | T5.2 完成：`VirtualTableHost` Protocol + `self` 直接 Protocol 标注（偏差：mypy 拒绝具体宿主类 self）；摘除 virtual_table override，mypy 195 文件 0 错误、0 新增 ignore | — |
| 2026-10-25 | T5.3 完成：新增 `windows_gui` opt-in 真实后端 7 用例（生命周期/重建、DComp 分层、设备丢失注入、DPI、显示器、资源回收）与 `docs/MANUAL_VERIFICATION_WINDOWS.md`；默认 skip，不占用 headless 回归 | — |
| 2026-10-25 | T5.4 完成：渲染/事件文档同步 + `AGENTS.md` 149.8KB→66.1KB（规则/教程分离，示例移入 `GUIDE_implementation_patterns.md`）；四类过时术语清零 | — |
| 2026-10-25 | T5.5 完成：`time.sleep` 实际调用 46→0（join/Event/显式事件循环）；autouse 全局状态 reset；全量 10 次连续 `5257 passed, 18 skipped`（24.2–25.0s） | — |
| 2026-10-25 | T3.1 完成：新增 ADR 0003（渲染接口去 hwnd 化暂缓，window_handle 契约化为不透明 token + UI 访问纪律 + 四阶段迁移路径）；同步 agents.md §7 | — |
| 2026-10-25 | T3.2 完成：D2D/DWrite 进程级工厂按渲染器引用计数，最后一个实例释放时销毁；初始化失败回滚、DComp 构造失败归还引用、shutdown 幂等 | — |
| 2026-10-25 | T3.3 完成：DComp EndDraw/Commit 识别 DXGI 设备丢失，释放设备链/层/位图后下一帧重建；10 秒内超过 3 次恢复降级 D2D 单层；D2D 路径同步识别 | — |
| 2026-10-25 | T3.4 完成：新增 threading_support 集中 COM 套间与 UI 线程断言；窗口重复 destroy 幂等；exit_fullscreen 移除 time.sleep | — |
| 2026-10-25 | T3.5 完成：headless DPI 贯穿与物理客户区口径；新增 HeadlessLayeredRenderer；conformance 三后端矩阵 + 可观察绘制/统计断言 + 覆盖边界文档 | — |
| 2026-10-25 | T2.4 完成：Picker / Tooltip / Popover 迁移为锚定浮层，放置协议新增交叉轴对齐 / 点锚点 / 方向回调；5 个弹层共享同一套定位逻辑 | — |
| 2026-10-25 | T2.5 完成：删除 ContentStack 死方法与 content_entries，_detach_from_old_parent 收敛到 detach_child（并修复单子组件 _child 清理）；更新浮层指南 | — |
| 2026-10-25 | T2.6 完成：新增 10 个无 sleep 回归用例（resize / scroll / DPI / 多浮层 z 序与焦点 / owner 级联） | — |
| 2026-10-24 | T1.5 完成：新增 `tests/ui/lifecycle/` 可复用生命周期断言工具与 11 个回归场景（remount/子树替换/控制流/浮层/窗口关闭/异常隔离/订阅泄漏），统一 T1.2 临时探针；T1 全部任务收口 | — |
| 2026-10-24 | T1.4 完成：unmount 子组件/on_unmount 异常记录后继续且清理段必达；clear_all_timers/kill_timer 置空 interval holder，排队 wrapper 不再执行或复活；新增 7 个无 sleep 用例 | — |
| 2026-10-24 | T1.3 完成：控制流子组件统一存 `_children`，删除 `_current_children` 与 For/Visible 的 `virtual_children` 覆写；新增 1 个测试文件（9 类控制流），12 个既有测试迁移 | — |
| 2026-10-24 | T1.2 完成：运行期子树重建统一走 add/remove/replace_child，新增 detach_child 保留 Select filter input；6 个测试文件 8 用例；基准偏差经三提交对比确认与改动无关 | — |
| 2026-10-24 | T1.1 完成：控制流 owner-scoped builder + memo remount 重建 + resource 无主警告；修复总览表 T1 行缺失 | — |
| 2026-10-24 | 初始版本：基于整体架构评估生成 | — |

---

## 9. 给执行 AI 的最后提醒

- **不要一次性修完所有问题**。每个任务都有失败模式和测试要求，按顺序做。
- **不要用 `--no-verify` 或跳过测试**。
- **不要删除未知文件或覆盖用户未提交的改动**。
- 如果任务前提与代码现状不符，标记 `[!]`，写清证据，不要强行修改。
- 如果实现方案与本文推荐不同，在任务下补充“方案偏差与理由”，并确保验收标准仍满足。
