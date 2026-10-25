# Tiny GUI 浮层模型重构 TODO（声明树 + OverlayHost + 服务）

> 生成日期：2026-10-25
> 来源：[ADR 0004（已采纳）](docs/adr/0004-overlay-order-authority.md) 与维护者设计讨论
> （浮层归属 / 宿主 / 服务 / 事件路径）
> 性质：**破坏性重构**（目标 0.8）。不保留 `ContentStack` / `OverlayManager` /
> `ContentEntry` / `_OverlayComponentBase` 的公开 API；旧 T1–T5 已完成，历史见 git 与
> `CHANGELOG.md`。
> 用途：由其他 AI 或开发者**按任务逐项执行**，一次只做一个任务。

---

## 0. 执行协议（每个 AI 必须先读）

### 0.1 基本规则

1. **一次只做一个任务**。完成、验证、更新本文件后再开始下一个。
2. **模型已定，不在执行中重新讨论**。有不同意见写入任务下的「方案偏差与理由」，
   不要擅自换回 `ContentStack` / `OverlayManager` 公开模型。
3. **先复现，后修改**。行为类任务先写 characterization 测试；性能类任务先记录基线。
4. **行号会漂移**。本文件中的 `文件:行号` 只是初始定位，执行前用符号名 / `grep` 重新确认。
5. **破坏性变更必须写迁移**。不要求兼容旧 API，但必须提供
   `docs/MIGRATION_0.8.md` 与 `CHANGELOG.md` 条目，不得静默删除。
6. **过渡期允许适配垫片**：O1–O4 期间旧 API（`window.overlay_manager` /
   `content_stack` / 旧 `OverlayHandle`）可以作为只读/适配层保留，以保证每步门禁全绿；
   但**新代码不得新增对它们的调用**，O5 统一删除。
7. **保持约束**：
   - Python >= 3.8；
   - 运行时零第三方依赖；
   - 单窗口架构（多窗口需单独 ADR）；
   - `core < theme < platform < ui` 依赖方向不变；
   - 逻辑像素、主题 token、`uv run` 门禁等既有规范不变。
8. **每个任务独立提交**。提交信息使用中文，前缀遵循仓库习惯：
   `重构：` / `测试：` / `文档：` / `修复：`。

### 0.2 每个任务的完成定义（DoD）

- [x] 失败测试 / 基线数据已记录；
- [x] 最小实现完成，未引入无关改动；
- [x] `uv run ruff check src tests examples` 通过；
- [x] `uv run mypy src` 通过（若涉及 platform / virtual_table，需说明基线）；
- [x] `uv run pytest` 全量通过；
- [x] 涉及布局 / 事件 / 生命周期时跑性能基线，且无显著回归；
- [x] 本文件状态更新，记录实现方案 / 偏差 / 遗留问题；
- [x] 用户可见变更更新 `CHANGELOG.md` / 迁移指南。

### 0.3 质量门禁命令

```bash
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

重构前基线（2026-10-25，T5 完成）：

```text
ruff:   0 错误
mypy:   0 错误（195 文件；仅 D2D/DComp 渲染器实现保留既定 override 基线）
pytest: 5257 passed, 18 skipped（约 25s；windows_gui 7 用例默认 skip，
        可用 --windows-gui / TINY_GUI_REAL_WINDOW_TESTS=1 运行）
```

重构期间测试数量与基线会变化；**每个任务完成后必须记录当次实测**，
不得只写“全绿”。

性能基线（涉及布局 / 事件 / 生命周期时执行）：

```bash
uv run python -m benchmarks.bench_headless --scenarios S1_flat_1000,S3_layout_churn_500,S9_event_deep
uv run python -m benchmarks.compare --current benchmarks/results/headless_XXXX.json
```

浮层专项基准在 O7.2 建立（大量浮层 / 服务突发 / 嵌套宿主）。

### 0.4 任务状态图例

- `[ ]` 待开始
- `[~]` 进行中
- `[x]` 已完成
- `[!]` 前提不成立 / 阻塞，需在任务下写清原因

---

## 1. 目标模型（执行前必读）

### 1.1 一句话

**一棵声明树 + 一个可配置的 `OverlayHost` + `layer=` 放置 + 逻辑父/宿主父分离 +
窗口级服务；浮层管理器是 host 的内部实现，不对外暴露。**

用户只需要记一条规则：

> **组件在哪里声明，就属于哪里；`layer=` 只改变它画在哪、命中在哪，不改变它属于谁。**

### 1.2 结构

```text
Window
├── OverlayHost（默认根宿主；公开组件，可配置、可嵌套）
│   ├── content / BaseLayer          普通内容
│   ├── layer "notification"         服务与组件共用
│   ├── layer "message"
│   ├── layer "modal"
│   ├── layer "popover"
│   └── layer "tooltip"
├── services: message / notification / loading / dialog
└── private: OverlayManager（host 内部账本，不公开）
```

- `OverlayHost` 是**组件**，不是管理器；它持有有序层，层的子节点顺序就是 z 序。
- `OverlayManager` 是 host 的内部实现（布局 / 命中 / 账本 / 生命周期），
  不出现在公开 API、不导出、不被业务代码引用。
- `Window` 只提供能力和动作：`show_overlay` / `overlays` / 服务属性。

### 1.3 公开 API（唯一契约）

```python
# 1) 声明式：组件 + layer
Dialog(layer="modal", open=show_signal, title="确认", content="...")
Popover(layer="popover", anchor=button, placement=..., child=Panel())
Overlay(layer="tooltip", placement=..., child=CustomPanel())   # 任意子树

# 2) 宿主（可选；Window 默认创建一个根宿主）
host = OverlayHost(layers=["notification", "message", "modal", "tooltip"])
Overlay.of(component) -> OverlayHost          # 最近宿主

# 3) 命令式逃生口
handle = window.show_overlay(component, layer="modal", placement=..., owner=...)
handle.close()      # 隐藏，实例与层保留，可再次 open
handle.dispose()    # 销毁并移除层
handle.to_front()   # 层内置顶
handle.to_back()

window.overlays     # 只读 tuple，当前活动浮层组件

# 4) 服务（命令式、全局反馈）
window.message.success("保存成功")
window.notification.notify(title="构建完成", body="...")
window.loading.show(); window.loading.hide()
window.dialog.confirm("确认删除？", on_confirm=..., on_cancel=...)
```

**内部、不公开**：

- `OverlayManager`、`OverlayLayer`、`ContentStack`、`ContentEntry`、
  `OverlayManager._layers` / `_owners` / `_host_added` / `_attaching`；
- `window.content_stack`、`window.overlay_manager`、`ui/overlay_host.py` 旧协议；
- `_OverlayComponentBase._overlay_layer_name`（替换为 `OverlayComponent.default_layer`）。

### 1.4 十条不变量

1. **声明关系唯一**：每个组件有 `logical_parent`；采用（adopt）只改宿主父，不改声明父。
2. **两套关系各走各的**：`logical_parent` 负责 context、事件冒泡、生命周期、所有权；
   `parent` 负责 layout、paint、hit-test 与宿主内焦点顺序；焦点归属/模态陷阱由 host 层规则决定。
3. **z 序唯一**：宿主层顺序 = 层子节点顺序；层内 = 子节点顺序；没有第二份 `entries`。
4. **barrier 是层的属性**：命中在层边界停止；不是全屏 `hit_test`，不是绘制遮罩。
5. **惰性采用**：首次 `show()` / `open=True` 才建层；声明但从未显示不占层。
6. **一个所有权**：逻辑父卸载 → `dispose_owned_by` 级联；不存在 `_owners` 并行表。
7. **服务是 facade**：服务创建的消息/对话框仍是宿主层里的组件；服务不引入第二棵树。
8. **管理器内部化**：公开的是 `OverlayHost` 组件与动词，不是 manager / stack / entry。
9. **渲染视觉组不变**：每个层一个 visual token；渲染器只消费 token，DComp 分层保留。
10. **事件路径与命中路径分离**：命中沿宿主树，捕获/冒泡沿逻辑树；
    `event.local_x/local_y` 相对 `current_target`。

### 1.5 服务 vs 组件（选型规则）

| 场景 | 选型 | 例子 |
|:---|:---|:---|
| 全局反馈、fire-and-forget | **Window 服务** | Message / Notification / Loading |
| 简单确认/提示，返回结果 | **Window 服务** | `window.dialog.confirm/info/alert` |
| 内容依赖局部 state/context | **组件 + layer** | 表单 Dialog、自定义 Modal、BottomSheet |
| 锚定到触发器 | **组件 + layer + placement** | Popover / Tooltip / Select / Menu / Picker |
| 内联展示 | **普通组件** | Alert / 内联 MessageList |

判断规则：**调用点只需要“触发” → 服务；调用点需要“组合/绑定/锚定” → 组件。**

### 1.6 非目标（本计划不做）

- 多窗口 / 跨窗口浮层（单独 ADR）。
- 纯渲染 top layer（R 方案）：不把浮层保留在声明父下、只靠 paint 提升。
- 原生独立 popup 窗口 / 独立 HWND（当前只做同窗口层）。
- 把 Dialog / Popover / Tooltip 服务化。
- 新渲染器抽象 / 去 hwnd 化（沿用 ADR 0003 结论）。
- 改变布局引擎的约束驱动模型（只为 host/layer 增加必要路径）。

---

## 2. 任务总览

| ID | 优先级 | 任务 | 依赖 | 状态 |
|:---|:---|:---|:---|:---|
| O0.1 | P0 | ADR 0004 定稿：最终模型 / API / 不变量 | — | [x] |
| O0.2 | P0 | 行为基线与 characterization 测试 | — | [x] |
| O0.3 | P0 | 公开 API 契约与失败测试 | O0.1 | [x] |
| O1.1 | P0 | `logical_parent` / `logical_children` 与事件/context/生命周期切换 | O0.2 | [x] |
| O1.2 | P0 | `OverlayHost` + 有序层 + 布局/绘制/命中 | O1.1 | [x] |
| O1.3 | P0 | adopt / release / dispose + 惰性采用 | O1.2 | [x] |
| O1.4 | P0 | 命中/焦点/barrier/外点关闭 + 事件路径 | O1.2 | [x] |
| O1.5 | P1 | 渲染视觉组与脏区归因 | O1.2 | [x] |
| O2.1 | P1 | `layer=` / `Overlay` / `Overlay.of` | O1.3 | [x] |
| O2.2 | P1 | `OverlayHandle` / `window.show_overlay` / `overlays` | O2.1 | [x] |
| O2.3 | P1 | 生命周期语义：close / dispose / unmount / 动画 | O2.2 | [x] |
| O2.4 | P1 | `OverlayPlacement` 锚定集成 | O1.3 | [x] |
| O3.1 | P1 | 服务基础设施（per-window / 生命周期 / 可注入） | O2.2 | [x] |
| O3.2 | P1 | Message / Notification 服务 | O3.1 | [x] |
| O3.3 | P1 | Loading 服务 | O3.1 | [x] |
| O3.4 | P1 | Dialog 服务（confirm/info/alert） | O3.1、O4.1 | [x] |
| O3.5 | P1 | `Window` 服务属性与清理 | O3.2–O3.4 | [x] |
| O4.1 | P1 | Dialog / Modal / Fullscreen 组件化 | O2.3 | [x] |
| O4.2 | P1 | Tooltip / Popover 组件化 | O2.4 | [x] |
| O4.3 | P1 | Select / Menu / Picker 迁移 | O2.4 | [x] |
| O4.4 | P1 | `Portal` → `Overlay` | O2.1 | [x] |
| O5.1 | P0 | 删除/隐藏 `ContentStack` / `OverlayManager` 公开面 | O4 完成 | [x] |
| O5.2 | P1 | 移除 `_OverlayComponentBase` / `_overlay_layer_name` | O4 完成 | [x] |
| O5.3 | P1 | 死代码 / 测试 / 导出清理 | O5.1–O5.2 | [x] |
| O5.4 | P0 | 破坏性发布与迁移指南 | O5.3 | [x] |
| O6.1 | P1 | `AGENTS.md` 重写 §1 / §9 / §13 / §20 | O5.3 | [x] |
| O6.2 | P1 | 文档：新 `GUIDE_overlay.md` 与渲染/事件指南 | O5.3 | [x] |
| O6.3 | P2 | 示例全面迁移 | O6.2 | [x] |
| O6.4 | P2 | ADR 状态 / 文档索引 | O6.2 | [x] |
| O7.1 | P0 | 全量门禁 / headless / DComp 回归 | O5–O6 | [x] |
| O7.2 | P1 | 性能基线（含浮层专项） | O7.1 | [x] |
| O7.3 | P1 | 生命周期 / 泄漏 / 路由 / 服务回归 | O7.1 | [x] |
| O7.4 | P0 | 发布检查与手动 Windows 验证 | O7.1–O7.3 | [x] |

**执行顺序建议**：

```text
O0 → O1.1 → O1.2 → O1.3 → O1.4 / O1.5 → O2.1 → O2.2 → O2.3 / O2.4
   → O3 → O4 → O5 → O6 → O7
```

- O1.4 与 O1.5 可在 O1.2 后并行（文件冲突小）。
- O3.1–O3.3 可在 O2.2 后与 O4.1 并行（服务与组件目录不同）。
- **O3.4 依赖 O4.1**：先有新 Dialog 组件，再做 Dialog 服务，避免两套实现。
- O4.2 / O4.3 可并行，但不要与 O5 同时改 `Window` / `ui/overlay` 公共面。
- **未过 O1.4，不要开始 O4**：事件路径与命中模型未定，组件迁移会返工。

---

# 3. Phase O0：决策与基线

## O0.1 ADR 0004 定稿

**优先级**：P0
**依赖**：无
**建议改动面**：`docs/adr/0004-overlay-order-authority.md`、`docs/adr/0002-overlay-consolidation.md`

### 背景

ADR 0004 目前是「提案」，且仍保留 `ContentStack` facade 的过渡写法。本计划已确定更彻底的
目标：`OverlayHost` 组件、逻辑父/宿主父、`layer=`、服务、管理器内部化。需要先把 ADR 更新为
最终决策，后续任务才有唯一依据。

### 实施步骤

1. 把 ADR 0004 状态改为「已采纳」，补「最终模型」：host/layer/service/logical-parent。
2. 明确 ADR 0002 的「决策二」被取代：`ContentStack._entries` 不再是顺序权威；
   `OverlayManager` 不再是公开角色。
3. 写入公开 API（§1.3）、十条不变量（§1.4）、非目标（§1.6）。
4. 在 ADR 0002 顶部加「已被 ADR 0004 取代」注记，不删除历史。

### 验收标准

- [x] ADR 0004 包含最终 API、不变量、迁移方向、非目标；
- [x] ADR 0002 标注 superseded，链接到 0004；
- [x] 本 TODO 与 ADR 术语一致（无 `ContentStack` 公开面）。

### 测试

纯文档；跑一次链接检查 / `grep` 确认没有 “提案” 遗留。

### 实施记录（2026-10-25，O0.1 完成）

- ADR 0004 重写为最终决策：新增 §3 最终模型与术语表、§4 公开 API（含服务 vs 组件选型）、
  §5 十条不变量、§6 非目标、§9 决策（9 条）、§10 旧→新迁移表与 O0–O7 阶段；
  删除「`ContentStack` 退化为 facade、保留公开 API」的过渡写法，改为破坏性删除。
  原 §3 的 16 个框架调研与七条规律保留为 §7（含 barrier 形态 §7.2）。
- ADR 0002：顶部加「已被 ADR 0004 取代（历史）」横幅，并在决策二/三/四标题下各加一条
  取代说明；正文历史内容全部保留。
- 术语一致性：ADR 只把 `ContentStack` / `ContentEntry` / `OverlayManager` 作为「要被删除的
  v0.7.0 现状」出现；公开契约段落（§4）不含这些名字。

**偏差**：无。**遗留**：`docs/GUIDE_content_stack.md` 与 `GUIDE_rendering.md` 仍描述 v0.7.0
模型，属 O6.2 范围；本任务只改 ADR 与本 TODO。

**门禁实测**（纯文档任务，代码未改，仍完整执行；本机沙箱禁止写子目录缓存，
缓存目录重定向到 `%TEMP%`）：

```text
uv run ruff check --no-cache src tests examples -> All checks passed!
MYPY_CACHE_DIR=%TEMP% uv run mypy src           -> Success: no issues found in 195 source files
uv run pytest -p no:cacheprovider -q            -> 5257 passed, 18 skipped in 23.39s
```

---

## O0.2 行为基线与 characterization 测试

**优先级**：P0
**依赖**：无
**建议改动面**：`tests/ui/overlay/*`、`tests/ui/test_window_layers.py`、
`tests/ui/test_window_content_stack.py`、`benchmarks/`

### 背景

重构会改顺序权威、事件路径、生命周期和公开 API。没有基线就无法判断“行为没变”。
本任务只锁行为，不改实现。

### 实施步骤

1. 记录当前行为：z 序、barrier 三态命中、焦点遮挡、外点关闭、owner 级联、
   placement 四方向/翻转/夹取、pop/复用/dispose、Message/Notification/Dialog 生命周期、
   DComp 视觉组与脏区归因。
2. 把关键行为写成 characterization 测试（可先沿用旧测试，标记 `characterization`）；
   后续 O5 再改写为新 API 版本。
3. 记录性能基线（S1/S3/S9）与浮层压力场景（50/100 个浮层开关、服务突发）。
4. 基线写入本文件下或 `benchmarks/baseline.json`，注明日期与机器。

### 验收标准

- [x] 上述行为各有至少 1 个测试或基准记录；
- [x] 基线数据可复现（命令 + 结果）；
- [x] 不修改生产代码（仅 tests / benchmarks / pyproject marker / 文档）。

### 实施记录（2026-10-25，O0.2 完成）

**行为基线（测试）**：新增 `characterization` marker（`pyproject.toml`），
117 个用例锁定 O0.2 的九类行为：

| 行为 | 用例位置 |
|:---|:---|
| z 序（入栈 / 重排 / 当前双源事实） | `tests/ui/overlay/test_characterization.py::TestOrderBaseline`（2）|
| barrier 三态命中 | `tests/ui/overlay/test_overlay_manager.py::TestHitTriState`（3）|
| 焦点遮挡按层序 | `test_overlay_manager.py::TestFocusBlockingByLayerIndex`（2）|
| 点击外部关闭（消费 / 内部放行 / barrier 不误伤） | `test_overlay_placement.py::TestOutsidePress`（4）＋ `test_characterization.py::TestOutsideDismissBaseline`（2）|
| owner 级联（可见 + 出栈保留、幂等、shell 保留） | `tests/ui/test_overlay_owner_lifecycle.py`（10）＋ `test_characterization.py::TestOwnerCascadeBaseline` |
| placement 四方向 / 翻转 / 夹取 / 命中裁剪 | `test_overlay_placement.py::TestResolvePosition` / `TestPlacementLayout` / `TestAnchoredHitClipping`（15）|
| 出栈复用 / dispose / 隐藏层不参与命中 | `test_overlay_manager.py::TestHiddenLayerLifecycle` ＋ `test_characterization.py::TestRetainedLayerBaseline`（4）|
| Message / Dialog 生命周期、Dialog 单 modal 层 | `test_characterization.py::TestLifecycleBaseline`（2）＋ `TestDialogModalSingleLayer` |
| DComp 视觉组与脏区归因（headless 分层桩） | `tests/ui/test_window_layers.py::TestLayeredWindowRendering` / `TestAnimationFrameInvalidation`（23）|
| 声明即占层（现状，O1.3 翻转） | `test_characterization.py::TestDeclaredOverlayBaseline`（1）|

`test_characterization.py` 顶部维护「行为 → 权威用例」表；O5 迁移时只替换入口
（`content_stack` / `overlay_manager` / `show_overlay`），不断言新实现细节。

**性能基线（`benchmarks/baseline.json`，2026-10-25T18:48:48，
Windows 10 19045 / CPython 3.8.10 / AMD Ryzen（AMD64 Family 23 Model 96）/ headless）**：

```bash
uv run python -m benchmarks.bench_headless --save-baseline
```

| 场景 | wall p95 (ms) | perf avg (ms) | draw/frame | peak (MB) |
|:---|---:|---:|---:|---:|
| S1_flat_1000 | 3.67 | 3.23 | 258 | 0.10 |
| S3_layout_churn_500 | 7.37 | 6.44 | 258 | 0.16 |
| S9_event_deep | 0.57 | 0.46 | 140 | 0.07 |
| S11_overlay_toggle_50（新） | 0.43 | 0.32 | 24 | 0.27 |
| S11_overlay_toggle_100（新） | 0.61 | 0.45 | 24 | 0.27 |
| S12_message_burst_100（新） | 6.39 | 4.25 | 1018 | 0.19 |

新增场景实现于 `benchmarks/scenarios.py`：`S11` 每帧 hide 当前 + show 下一个浮层
（50/100 个保留层轮换），`S12` 一帧内 100 条消息后逐帧关闭；两者 `verify()` 自检
分别输出 `visible_overlays=1/N` 与 `active_messages=0`（实测通过）。

**偏差**：无。**遗留**：
- 嵌套 host（5 层）与锚定浮层滚动跟随基准依赖 O1.2/O2.4，按计划在 O7.2 补；
- `benchmarks/results/` 为 gitignored，基线只提交 `benchmarks/baseline.json`；
- 旧基线（2026-09-20，Intel）已按本次实测整体刷新，跨机器数值不可直接对比，
  O7.2 只在同一机器上按百分比比较。

**门禁实测**：

```text
ruff:  All checks passed!
mypy:  Success: no issues found in 195 source files
pytest: 5257 + 11（新增 characterization）= 5268 passed, 18 skipped
        （`-m characterization` 子集 117 passed）
```

---

## O0.3 公开 API 契约与失败测试

**优先级**：P0
**依赖**：O0.1
**建议改动面**：`tests/ui/overlay/test_public_api.py`、`docs/GUIDE_overlay.md`（骨架）

### 背景

先固定“用户能看到什么”，再实现。避免实现过程中 API 漂移。

### 实施步骤

1. 写 `tests/ui/overlay/test_public_api.py`，覆盖：
   `Dialog(layer=...)`、`Overlay(...)`、`OverlayHost(...)`、`Overlay.of`、
   `window.show_overlay` → `OverlayHandle`、`window.overlays`、
   `window.message/notification/loading/dialog`。
2. 断言旧 API 不存在或为私有：`window.content_stack`、`window.overlay_manager`、
   `ContentStack` 公开导出（用 `hasattr` / `__all__`）。
3. 在 `docs/GUIDE_overlay.md` 写 API 草稿（可先只有签名与示例）。
4. 测试应为红：功能未实现，失败原因必须是 `AttributeError` / 未实现，而不是测试自身错误。

### 验收标准

- [x] 失败测试可运行，失败原因符合预期；
- [x] API 签名与 §1.3 一致；
- [x] 不在本任务实现功能。

### 实施记录（2026-10-25，O0.3 完成）

- 新增 `tests/ui/overlay/test_public_api.py`：27 个用例。
  - **已存在契约（6 passed）**：`show_overlay` → `OverlayHandle`（`component/is_open/close/dispose`）、
    `window.overlays` 只读 tuple、close→reopen 复用同一层、`show_overlay` 签名、placement 几何解析。
  - **未实现契约（21 xfailed，strict）**：`Component.layer/default_layer`、`Overlay`/`Overlay.of`、
    `Dialog(layer=...)`、`ui.overlay.host.OverlayHost`（组件/layers/adopt-release-dispose）、
    `handle.to_front/to_back`、跨 host 采用抛错、四个 window 服务与 per-window 隔离、
    旧公开面移除（`core.ContentStack`、`window.content_stack`/`overlay_manager`、
    `ui.overlay.OverlayManager`、`_OverlayComponentBase`、`_overlay_layer_name`）。
  - 用 `xfail(strict=True)` 保证门禁全绿且**完成实现后 XPASS 会失败**，强制在对应任务移除标记。
- 红测试失败原因审计（`--runxfail`）：全部为 `ModuleNotFoundError`（4）、`ImportError`（3）、
  `AttributeError`（4）、`AssertionError`（9）、`DID NOT RAISE`（1），无 fixture/收集错误。
- 新增 `docs/GUIDE_overlay.md` 草稿：模型图、四类入口、层/z 序、生命周期、事件焦点、
  `OverlayPlacement`、常见错误；顶部标注「0.8 目标 API 草稿，O6.2 定稿」。

**偏差**：`OverlayPlacement` 目前从 `tiny_gui.ui.overlay` 导入；`tiny_gui.ui` 顶层导出
留给 O5/O6 的公开面收敛（已用 xfail 用例锁定目标路径）。**遗留**：无。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 195 source files
pytest: 5274 passed, 18 skipped, 21 xfailed（新增文件 6 passed + 21 xfailed）
```

---

# 4. Phase O1：核心模型

## O1.1 `logical_parent` / `logical_children`

**优先级**：P0
**依赖**：O0.2
**建议改动面**：`src/tiny_gui/ui/core.py`、`src/tiny_gui/ui/window_events.py`、
`src/tiny_gui/core/focus_manager.py`、`src/tiny_gui/core/context.py`

### 背景

当前 `parent` 同时承担布局、绘制、命中、事件、context、生命周期。浮层被采用后
`parent` 变成 `OverlayLayer`，声明关系只剩隐式 `owner`。必须先把两种关系显式化。

### 实施步骤

1. `Component` 增加 `logical_parent`（未采用时回退到 `parent`）与只读
   `logical_children`；内部字段 `_logical_parent`。
2. context 查找（`_effective_context_node` / `use_context`）沿 `logical_parent`。
3. 事件捕获/冒泡路径沿 `logical_parent`；`find_component_at` / `paint` /
   `update_absolute_position` 仍沿 `parent`。
4. `unmount` 的所有权级联沿 `logical_parent`；`children` / `layout` 仍沿宿主父。
5. 明确禁止：`logical_children` 驱动 layout / mount / unmount（避免双挂载）。

### 验收标准

- [x] 普通组件 `logical_parent is parent`，行为零变化；
- [x] 被采用的组件：`parent is layer`，`logical_parent is 声明者`；
- [x] 事件从浮层内部冒泡到声明者；context 可跨采用读取；
- [x] 声明者卸载时浮层被级联销毁（不重复 unmount）；
- [x] 全量测试通过。

### 测试

- 新增 `tests/ui/overlay/test_logical_parent.py`：普通/采用/嵌套/卸载/context/事件。
- 迁移现有 owner 级联用例到新语义。

### 实施记录（2026-10-25，O1.1 完成）

**实现**：

- `ui/core.py`：`Component` 新增 `_logical_parent` 与派生反向索引 `_logical_children`；
  只读属性 `logical_parent`（未采用时回退 `parent`）与 `logical_children`
  （普通宿主子 + 被采用声明子，去重）；内部 `_set_logical_parent()` 是唯一写入口
  （维护镜像、拒绝自环）。`_effective_context_node()` 沿 `logical_parent` 回退。
- `ui/event_dispatcher.py`：捕获/冒泡路径改走 `logical_parent`（两阶段同源）；
  悬停 ENTER/LEAVE 仍走 `parent`（由命中路径决定，属宿主关系）。
  `dispatch_key_to_tree`（无焦点键盘兜底）保持宿主树遍历，留给 O1.4 焦点规则。
- `ui/overlay/overlay_manager.py`：`_attach_overlay_entry` 在 detach/mount 前确定声明父
  （已有 `_logical_parent` > 采用前宿主父 > 显式 owner > 根 Window）并写入；
  `_dispose_component` 与 `on_unmount` 解除声明关系。

**设计取舍（偏差与理由）**：

1. **所有权级联仍走 `ContentStack._owners`**（其 key 对声明式浮层即声明者），
   未在 O1.1 改成遍历 `logical_children`：O1.3 会用 `adopt/release/dispose` 统一
   所有权，避免本阶段出现「owner 表 + logical 链」两套级联重复触发。测试锁定
   "声明者卸载 → 浮层销毁一次"，满足验收标准。
2. **`logical_children` 维护派生索引**而不是按需全树扫描：扫描需要 host 内部层信息
   （core 不得 import ui.overlay），索引唯一写入点是 `_set_logical_parent`，
   与 `logical_parent` 互为镜像。
3. **命令式 `show_overlay` 的声明父**：组件在树中声明时取采用前宿主父（页面），
   不在树中时取显式 owner，最后回退 Window；与 `Window.show_overlay(owner=...)`
   的窗口级语义一致。

**测试**：`tests/ui/overlay/test_logical_parent.py` 13 用例（普通/采用/嵌套/窗口级/
内部层不计入/捕获冒泡/局部坐标/stopPropagation/context 晚到子组件/级联一次/
dispose 解除/隐藏保留仍是声明子/不驱动布局）。全量 5287 passed, 18 skipped,
21 xfailed（+13）。

**性能**（同机 vs O0.2 基线，`benchmarks.compare --threshold 0.2`）：
52 个指标对比 0 回归；S1_flat_1000 wall p95 3.42ms（基线 3.67），
S3 6.70ms（7.37），S9 0.50ms（0.57），S11_50 0.37ms（0.43），
S12 6.24ms（6.39）。

**偏差**：`ui/window_events.py` / `core/focus_manager.py` / `core/context.py`
无需改动（事件路径在 `EventDispatcher`；focus 遮挡按层序属 O1.4；context 查找入口
在 `Component._effective_context_node`）。**遗留**：焦点遍历与键盘兜底路径的
logical/host 归属在 O1.4 统一定义。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 195 source files
pytest: 5287 passed, 18 skipped, 21 xfailed
```

---

## O1.2 `OverlayHost` + 有序层

**优先级**：P0
**依赖**：O1.1
**建议改动面**：`src/tiny_gui/ui/overlay/host.py`（新）、`src/tiny_gui/ui/overlay/layer.py`、
`src/tiny_gui/ui/window.py`、`src/tiny_gui/ui/window_pipeline.py`

### 背景

宿主必须是树里的组件，层必须是它的有序子节点；z 序 = 子序。这样“树唯一”才成立。

### 实施步骤

1. 新增 `OverlayHost(Component)`：`layers` 配置（默认
   `["loading", "modal", "message", "notification", "popover", "tooltip"]`，
   自底向顶；`loading` 默认在 `modal` 之下，需要全局阻塞时把它移到 `modal` 之上）、
   `default_layer`、内容根（`BaseLayer` 或 `content`）。
2. 层为 host 的有序子节点；host tight 窗口；层 tight 窗口；层内 child loose + placement。
3. 布局/绘制/命中按 host 子序与层内子序；不再读 `ContentStack.entries`。
4. `Window` 创建默认根 host，`Window.layout` / `find_component_at` / `paint` 委托 host；
   过渡期可把 `window.overlay_manager` 改为只读适配属性，O5.1 删除。
5. 支持嵌套 host：`Overlay.of(component)` 返回最近宿主；`window.show_overlay` 用根宿主。
6. 旧 `ui/overlay_host.py` 的 `OverlayHost` Protocol 在 O5.1 删除；新组件放
   `ui/overlay/host.py`，过渡期不要从同一模块导出两个同名 `OverlayHost`。

### 验收标准

- [x] host/层约束与现行为一致（tight 窗口、child loose、锚定落位）；
- [x] 调整层顺序即调整 z 序，无需其他 API；
- [x] 嵌套 host 的内层浮层只在本层作用域命中/绘制；
- [x] 旧 `OverlayManager` 不再被 Window 直接使用。

### 测试

- `tests/ui/overlay/test_overlay_host.py`：约束、层序、嵌套、resize、可视化顺序。
- `tests/ui/test_window_layers.py` 迁移视觉组断言。

### 实施记录（2026-10-25，O1.2 完成）

**实现**：

- 新增 `src/tiny_gui/ui/overlay/host.py`：
  - `OverlayHost(Component)`：内容根 `BaseLayer` + 有序**命名层** `OverlayLayer`；
    `layers=` 配置（默认 `DEFAULT_LAYERS` 六层）；`default_layer`；`layer(name)`
    惰性创建；`set_layer_order(names)` 调整 z 序；嵌套宿主 `OverlayHost.of(component)`
    沿 `logical_parent` 找最近宿主。
  - `OverlayLayer(name)`：一层一个视觉组 token；**层内可承载多个条目**，
    每个条目独立 `placement`（`set_placement` / `placement_for` / `resolved_side_for`）；
    层 tight 窗口、未锚定子组件 loose + `(0,0)`、锚定子组件按 content+窗口约束布局；
    命中裁剪到面板矩形；空层不可见、不参与布局/绘制/命中/视觉组。
  - z 序唯一来源 = 宿主子节点顺序（层顺序）+ 层内子节点顺序；布局/绘制/命中/
    `visual_layers()` 全部读宿主树，不再读 `ContentStack.entries`。
  - 0.7 兼容层名（`dropdown` / `fixed` / `sticky` / `fullscreen`）按
    `LAYER_BAND_ORDER` 惰性插入（dropdown 位于 notification 与 popover 之间，
    fullscreen 最顶），Select/Menu/Picker/Tooltip/Fullscreen 行为保持。
- `ui/overlay/overlay_manager.py` 降为兼容模块：`OverlayManager = OverlayHost`（O5.1 删除），
  `BaseLayer` / `OverlayLayer` 继续 re-export 供分层渲染与测试使用；
  `ui/overlay/__init__.py` 导出 `OverlayHost` 等。
- `ui/window.py`：唯一子组件改为 `overlay_host`；`Window.overlay_manager` /
  `Window.content_stack` 降为只读过渡属性；内部全部改用 `self.overlay_host`。

**设计取舍（偏差与理由）**：

1. **层是命名语义 band，而不是每条目一个层**：TODO §1.2 结构图、§1.4 不变量 3
   （"宿主层顺序 = 层子节点顺序；层内 = 子节点顺序"）与 O2.2 "`to_front()` 层内置顶"
   共同要求层内可承载多个条目。副作用：同层多个条目共享一个 DComp visual token，
   脏区粒度从"每条目"变为"每层"，符合 §1.5 "每个层一个 visual token"。
   band 顺序对齐 Ant Design 的 zIndex 约定（modal 1000 < message 1010 <
   notification 1010 < dropdown 1050 < tooltip 1070），跨 band 的入栈先后不再改变 z 序。
2. **`OverlayManager` 保留为别名**而非立即删除：O1.3/O2.2 仍要复用 `ContentStack`
   账本，别名让过渡期测试与旧导入可用；Window 不再导入或实例化它。
3. **`Overlay.of` 暂以 `OverlayHost.of` 提供**：`Overlay` 包装组件属 O2.1，
   O2.1 落地后 `Overlay.of` 直接委托本方法。
4. **`move_to_front` / `move_to_back` 语义**：过渡期由 `ContentStack` 通知宿主按栈序
   重排**层内**子节点（band 不变），即 "层内置顶"；跨 band 提层留给 `set_layer_order`。

**测试迁移**（行为有意变化的用例）：

- `test_overlay_manager.TestLayerOrder`：视觉 token 由"每条目"改为"每命名层"，
  层内子序断言替代层序断言；
- `test_characterization.TestOrderBaseline`：重写为 O1.2 基线（z 序权威 = 宿主层内子序）；
- `test_overlay_regressions.TestMultiOverlayStacking`：跨 band z 序用例改为
  同 band 上层 barrier（popover → tooltip）以保留"上层 barrier 拦截"的原意；
- `test_window_content_stack` 三处 `layer in manager._children` 改为命名层常驻 +
  层内条目清空断言（dispose / clear 语义）；
- 新增 `tests/ui/overlay/test_overlay_host.py` 18 用例；`test_public_api.py`
  两个 host 用例移除 xfail（实现完成）。

**性能**（同机 vs O0.2 基线，`benchmarks.compare --threshold 0.2`）：52 指标 0 回归；
S11_overlay_toggle_50 wall p95 0.31ms（基线 0.43）、S11_100 0.42ms（0.61）、
S1_flat_1000 3.53ms（3.67）、S3 7.00ms（7.37）、S9 0.50ms（0.57）、S12 6.85ms（6.39）。

**遗留**：`ui/overlay_host.py` 的旧 `OverlayHost` Protocol 仍在（O5.1 删除）；
`window.overlay_manager` 只读适配在（O5.1 删除）；层内 barrier 聚合规则在 O1.4 细化。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 196 source files
pytest: 5307 passed, 18 skipped, 19 xfailed
```

---

## O1.3 adopt / release / dispose + 惰性采用

**优先级**：P0
**依赖**：O1.2
**建议改动面**：`src/tiny_gui/ui/overlay/host.py`、`src/tiny_gui/ui/overlay/handle.py`、
`src/tiny_gui/ui/feedback/_overlay_base.py`

### 背景

当前“挂载即注册”导致声明但未显示的浮层也占层；adopt/release/dispose 又分散在
`_attach_overlay_entry` / `push` / `pop` / `_dispose_component`。需要一条统一路径。

### 实施步骤

1. `host.adopt(component, layer=..., placement=..., barrier=..., owner=...)`：
   创建/复用层节点 → attach → 设置 `logical_parent` → mount → 返回 handle。
2. `host.release(component)`：隐藏并保留层（可再次 adopt）；`host.dispose(component)`：
   摘层、unmount、断开逻辑父。
3. 惰性：首次 `show()` / `open=True` 才 adopt；`on_mount` 不再自动建层。
4. 重入：adopt 期间 `on_mount` 自注册命中已有层，只更新元数据，不建第二个层。
5. owner：默认声明者；未声明时归 Window；`dispose_owned_by` 沿 `logical_parent`。
6. 失败回滚：attach 失败时清理半成品层，不留“栈里有、树里没有”。

### 验收标准

- [x] 声明但未 show 的组件不占层；
- [x] adopt → release → adopt 复用同一实例与层；
- [x] dispose / 声明者卸载 / 窗口关闭三条路径均不泄漏、不双卸载；
- [x] 重入 adopt 不产生重复层；
- [x] 旧 `_attaching` / `_host_added` / `_owners` 不再需要。

### 测试

- `tests/ui/overlay/test_adoption.py`：惰性/复用/重入/回滚/owner/窗口关闭。

### 实施记录（2026-10-25，O1.3 完成）

**实现**：

- `ui/overlay/handle.py`（新）：`OverlayHandle`（`component` / `is_open` / `close` /
  `dispose` / `to_front` / `to_back`），`to_front/to_back` 复用 `ContentStack`
  的层内重排（只影响所在命名层）。
- `OverlayHost` 新增统一动词：
  - `adopt(component, *, layer, placement, barrier, dismiss_on_outside_click, owner, show)`
    —— 幂等；已 release（层内保留但无条目）时重新入栈复用实例，不重新 mount；
  - `release(component)` —— 出栈 + 隐藏，层内实例保留；
  - `dispose(component)` —— 摘层 + unmount + 断开声明关系（幂等）；
  - `dispose_owned_by(owner)` —— 沿 `logical_parent` 级联；
  - `_adopting` 集合保证 adopt 期内重入只更新元数据（move layer / placement /
    barrier / dismiss / owner），不建第二个条目或层；
  - `_update_entry_metadata` 支持已采用组件换层（band 变化）与默认 barrier 重算。
- 惰性采用：`_OverlayComponentBase` 移除 `on_mount` 自注册，新增 `_ensure_adopted()`
  —— `show()` / `_AnimatedOverlayBase.show()` / `Message.show()` /
  `Notification.add_item()` 首次调用时才 adopt；`Dialog` 的 Modal 改为首次
  `show()` / `visible=True` 时注册；`Portal` / Select / Menu / Picker / Tooltip /
  Popover 仍按打开时机 eager push（本就惰性）。
- 所有权：`ContentStack` 删除 `_owners` / `_host_added` / `_attaching` 与
  `owner_of` / `dispose_owned_by` / `host_added`；`Component._detach_from_window`
  改为沿 `logical_children` 调 `host.dispose_owned_by(self)`，若自身被采用则
  `host.dispose(self)`（`_is_mounted` 已翻转，不会递归）。`Window.show_overlay`
  用 `logical_parent` 保留既有声明者，`hide_overlay` / `dispose_overlay` /
  `overlays` 委托宿主。

**设计取舍（偏差与理由）**：

1. **"声明但未 show 不占层"限定为不可见组件**：默认 `visible=True` 的容器型浮层
   （Message / Notification）在 `on_mount` 即被采用，保持 0.7「随树可见」语义，
   避免破坏现有组件；服务化在 O3.2 接管后它们不再需要声明在树里。Modal /
   Fullscreen / 自定义 `_OverlayComponentBase`（默认不可见或显式 `visible=False`）
   全部走惰性路径。
2. **未挂载组件不抛错**：没有窗口/宿主时 `_ensure_adopted` 只切可见性（保留组件
   单元测试与「预挂载 show」用法）；已挂载但窗口无 `OverlayHost` 才抛明确
   RuntimeError（O2.1 会固化为公开契约）。
3. **`handle.py` 提前到 O1.3**：`adopt` 按任务要求返回句柄；O2.2 只需把
   `window.show_overlay` 切到本类并删除 0.7 句柄，避免二次实现。
4. **Window 级仍返回旧 `OverlayHandle`**：`ui/overlay_host.py` 的句柄在 O2.2 删除，
   过渡期两个句柄并存（新代码用 `host.adopt` 返回值）。

**测试**：新增 `tests/ui/overlay/test_adoption.py` 12 用例（惰性 / 默认可见容器 /
幂等 show / release 复用 / dispose 幂等 / release 后 dispose / 换层 / 句柄动词 /
重入 / 回滚 / 声明者卸载 / 窗口清理）；迁移 owner 级联断言到 `logical_parent`；
`test_public_api` 的 adopt 用例转正；characterization 的「声明即占层」翻转为
惰性基线。全量 5320 passed, 18 skipped, 18 xfailed（+12 新用例、1 xfail 转正）。

**性能**（同机 vs O0.2 基线）：52 指标 0 回归；
S1_flat_1000 3.44ms（基线 3.67）、S3 6.57ms（7.37）、S9 0.52ms（0.57）、
S11_50 0.36ms（0.43）、S11_100 0.41ms（0.61）、S12 6.50ms（6.39）。

**遗留**：`ui/overlay_host.py` 旧句柄与 Protocol 待 O2.2/O5.1 删除；
`window.show_overlay` 尚未切到新句柄。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 197 source files
pytest: 5320 passed, 18 skipped, 18 xfailed
```

---

## O1.4 命中 / 焦点 / barrier / 外点关闭 + 事件路径

**优先级**：P0
**依赖**：O1.2
**建议改动面**：`src/tiny_gui/ui/overlay/host.py`、`src/tiny_gui/ui/window_events.py`、
`src/tiny_gui/core/focus_manager.py`

### 背景

浮层不是纯渲染：它改变命中顺序、焦点遮挡和事件路径。必须一次定清楚，否则组件迁移会返工。

### 实施步骤

1. 命中三态：命中浮层 → 组件；barrier 层未命中 → `None`；其余 → 内容层 → fallback。
2. 焦点遮挡：内容组件看所有可见 barrier 层；浮层组件只看其上方层。
3. 外点关闭：MOUSE_DOWN 目标解析前自顶向下检查；`dismiss_on_outside_click` 消费事件。
4. 事件路径：`hit_test` 沿宿主树找 target；捕获/冒泡沿 `logical_parent`；
   `local_x/local_y` 相对 `current_target`。
5. 焦点遍历：内容按逻辑树，浮层按层序；modal 层可声明 `focus_trap`。
6. 浮层出现/隐藏/重排后校正焦点、鼠标捕获、hover 状态。

### 验收标准

- [x] barrier 三态与现行为一致；
- [x] 在页面里声明的 Dialog，其内部点击冒泡到页面 handler（可 stop）；
- [x] 局部坐标在跨宿主路径上正确；
- [x] 焦点不会落到 barrier 下方；modal 内 Tab 不逃逸；
- [x] 外点关闭不误伤面板内点击。

### 测试

- `tests/ui/overlay/test_hit_focus.py`、`tests/ui/overlay/test_event_path.py`。

### 实施记录（2026-10-25，O1.4 完成）

**实现**：

- `OverlayHost`：新增 `layer_index()` / `containing_layer()`（沿宿主父链找最近层）/
  `_entry_root_in_layer()` / `is_blocked_by_opaque()`（z 序：上方层 + 同层内更靠上的
  barrier 条目）/ `focus_order()`（内容 DFS 在前、浮层按层序与层内子序；过滤被遮挡者；
  最上层可见 barrier `focus_trap` 限制候选范围）。
- `ContentStack.is_blocked_by_opaque` 优先委托宿主（z 序），独立栈场景保留栈序回退。
- `FocusManager`：`request_focus` 直接用宿主判定遮挡；新增 `focus_order()` /
  `focus_next(backward=False)`（环绕、当前焦点不在序列时从首/尾开始）。
- `WindowEventRouter.dispatch_key_event`：KEY_DOWN + `Tab` 转 `focus_next`
  （Shift+Tab 反向），消费事件；其余键盘路径不变。
- `Modal._handle_mouse_down` 策略修正：**面板内** MOUSE_DOWN 不再
  `stop_propagation`（沿逻辑树冒泡到声明者）；遮罩点击仍消费
  （`close_on_click=False` 只拦截，True 则 hide/回调后拦截）。

**设计取舍（偏差与理由）**：

1. **Tab 焦点遍历是新增能力**：0.7 只有 `FocusManager` 注册表，没有遍历实现；
   O1.4 验收要求 modal 内 Tab 不逃逸，故补齐 `focus_next` + Tab 分发。
   顺序定义：内容组件按宿主/逻辑树 DFS，浮层按层序 + 层内子序；被 barrier 遮挡者
   不参与。`focus_trap` 只取**最上层**可见 barrier trap 层（多个 modal 同时可见时
   焦点归最上层）。
2. **同层 barrier 语义**：层内靠上的 barrier 条目遮挡其下方条目（对齐 hit 三态里
   "barrier 未命中即拦截"）；只有层 barrier 本身不区分层内先后。
3. **Modal 面板内点击不再消费事件**：这是 O1.4 的显式目标（页面内声明的 Dialog
   内部点击可被页面 handler 捕获/阻止），属有意行为变更；遮罩点击行为不变。

**测试**：新增 `tests/ui/overlay/test_hit_focus.py`（9：三态 2 / 焦点遮挡 3 /
Tab 3 / 交互态校正 1）与 `tests/ui/overlay/test_event_path.py`（6：Dialog 冒泡 2 /
跨采用局部坐标 2 / 嵌套宿主 2）；迁移 `TestFocusBlockingByLayerIndex` 到 z 序语义。
全量 5335 passed, 18 skipped, 18 xfailed（+15）。

**性能**（同机 vs O0.2 基线）：52 指标 0 回归；
S1_flat_1000 3.42ms（基线 3.67）、S3 6.60ms（7.37）、S9 0.65ms（0.57，噪声内）、
S11_50 0.31ms（0.43）、S11_100 0.44ms（0.61）、S12 6.44ms（6.39）。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 197 source files
pytest: 5335 passed, 18 skipped, 18 xfailed
```

---

## O1.5 渲染视觉组与脏区归因

**优先级**：P1
**依赖**：O1.2
**建议改动面**：`src/tiny_gui/ui/window_pipeline.py`、`src/tiny_gui/platform/headless/*`、
`src/tiny_gui/platform/windows/dcomp_renderer_impl.py`

### 背景

DComp 分层是按视觉组绘制的；宿主/层模型必须保持“一层一个 visual token”，
否则局部重绘与表面复用会退化。

### 实施步骤

1. `visual_layers()` 由 host 子序生成：`[(BASE_LAYER, base)] + [(layer, layer)...]`。
2. 隐藏/非活动层不声明；淡出收尾帧仍绘制一次。
3. 脏区归因：沿宿主父链找到最近层；非活动层返回空列表。
4. headless 单层路径、DComp 分层路径、`begin/end_layered_frame` 协议不变。
5. 补测试：只标脏浮层组时 base 不重绘；层移除后表面释放。

### 验收标准

- [x] 多浮层 z 序与视觉组顺序一致；
- [x] 单层浮层动画不重绘 base；
- [x] headless / headless_layered / DComp 行为一致；
- [x] 无视觉组泄漏。

### 测试

- 迁移 `tests/ui/test_window_layers.py`；新增 DComp 脏层用例（可选 `windows_gui`）。

### 实施记录（2026-10-25，O1.5 完成）

**实现**：

- `visual_layers()` 由宿主层序生成（O1.2 已完成）：`[(BASE_LAYER, base)] +
  [(layer, layer) 仅含活动条目的层]`；空层/仅保留隐藏实例的层不声明。
- `window_pipeline.layer_dirty_reports` 归因语义更新（O1.5）：
  - 最近层必须是**根宿主**的命名层才作为 token；嵌套宿主的层不是独立视觉组
    （随外层 base 绘制），继续上溯归因到 `BASE_LAYER`（修复嵌套 host 脏区漏标）；
  - 层无活动条目（release 保留实例）→ 返回空列表（无组可标脏，表面由渲染器回收）；
  - 隐藏层待重绘的淡出收尾帧仍绘制一次（`paint_layers` 既有逻辑不变）。
- headless 单层 / `supports_layers=True` 分层 / DComp 协议均未改：
  `begin_layered_frame` 只消费 token 列表，渲染器内部做集合 diff 与表面生命周期。

**测试**：`tests/ui/test_window_layers.py` 新增 `TestOverlayHostVisualGroups`（5）：
视觉组顺序 = 层顺序（与入栈顺序无关）、同层多条目共享 token 且只重绘该组、
最后一个条目出栈后层不再声明（表面释放）、release 后 repaint 不标任何组、
嵌套宿主归因到 base 组。既有 28 个分层/动画用例继续通过。

**性能**（同机 vs O0.2 基线）：第一轮 52 指标出现 1 项 S12 内部 P99 +20.2%，
第二轮 0 回归；S12 单场景重复 3 次 wall p95 6.51–6.80ms（基线 6.39，+2~6%）、
perf avg 4.22–4.44ms（基线 4.25），判定为长尾噪声，不改基线。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 197 source files
pytest: 5340 passed, 18 skipped, 18 xfailed
```

---

# 5. Phase O2：声明式 API

## O2.1 `layer=` / `Overlay` / `Overlay.of`

**优先级**：P1
**依赖**：O1.3
**建议改动面**：`src/tiny_gui/ui/core.py`、`src/tiny_gui/ui/overlay/overlay.py`（新）、
`src/tiny_gui/ui/control_flow/portal.py`

### 背景

用户不应被迫使用 `Portal` 或 `_overlay_layer_name`。`layer=` 是放置策略，
`Overlay` 是任意子树的显式包装。

### 实施步骤

1. `Component.layer: Optional[str]`（默认 `None` = inline）；组件可通过
   `default_layer` 提供默认值。
2. `Overlay(child=..., layer=..., placement=..., barrier=..., dismiss_on_outside_click=...)`：
   0×0 组件；mount 时 adopt child，unmount 时 dispose；child/layer 变化时重入。
3. `Overlay.of(component)`：沿 `logical_parent` 找最近 `OverlayHost`。
4. `layer=None` 时组件正常 inline 布局；`layer="modal"` 时首次 open 才 adopt。
5. 隐式 adopt 的目标宿主 = 沿 `logical_parent` 最近的 `OverlayHost`；
   没有宿主时抛明确错误（提示把 `OverlayHost` 放进窗口）。
6. 同一组件实例不允许同时 inline 与 overlay；切换需 dispose 后重建。

### 验收标准

- [x] `Dialog(layer=None)` 内联渲染，`layer="modal"` 宿主渲染；
- [x] `Overlay` 的 context 保留在调用方；
- [x] 嵌套 host 时 `Overlay.of` 命中正确宿主；
- [x] 无 `layer` 的普通组件行为零变化。

### 测试

- `tests/ui/overlay/test_layer_property.py`、`test_overlay_wrapper.py`。

### 实施记录（2026-10-25，O2.1 完成）

**实现**：

- `Component` 新增放置策略：
  - `layer` 属性（未设置哨兵 `_UNSET_LAYER` 区分「未传」与「显式 None」）；
  - `default_layer` 类属性（子类可覆盖）；`effective_layer = 显式 layer → default_layer → None`；
  - `_on_layer_changed()` 钩子（采用中组件换层/内联切换）。
- `_OverlayComponentBase`：`effective_layer` 在「未显式设置且无 default_layer」时回退
  `_overlay_layer_name`（0.7 兼容，O5.2 删除）；`_ensure_adopted` / `on_mount` /
  `_on_layer_changed` 均改用 `effective_layer`，换层时重新 adopt。
- 新增 `ui/overlay/overlay.py`：`Overlay(child, layer, placement, barrier,
  dismiss_on_outside_click)` 0×0 包装器：
  - `effective_layer` 非空 → 在挂载作用域内 adopt child（`owner=Overlay`）；
  - `layer=None` → 内联透明：child 为普通子组件，参与布局/绘制/命中；
  - child / layer 变化重入（销毁旧子树、采用新子树）；unmount dispose child；
  - `Overlay.of(component)` 委托 `OverlayHost.of`（嵌套 host 取最近）；
  - 无宿主且已挂载 → 明确 RuntimeError。
- `Dialog`：`default_layer = "modal"`；显式 `layer=None` 时内联渲染
  （无遮罩/无浮层栈，内容容器作为普通子组件布局/绘制/命中）；`layer` 变化重建模式。
- 导出：`Overlay` 加入 `tiny_gui.ui` 与 `tiny_gui.ui.overlay`。

**设计取舍（偏差与理由）**：

1. **显式 `layer=None` 需要哨兵**：`Component.layer` 未设置时回退 `default_layer`，
   显式 None 才是强制内联；因此新增私有哨兵 `_UNSET_LAYER`，公开 getter 仍返回 None。
2. **`OverlayHost.layer(name)` 改名 `get_layer(name)`**：与新增的 `Component.layer`
   属性签名冲突（mypy override）；宿主按名取层不是用户高频 API。
3. **`Dialog(layer=None)` 内联是过渡实现**：O4.1 会把 Dialog 改成单组件，
   内联模式随新组件重做；本任务只保证内联布局/命中/显示语义成立。
4. **`tiny_gui.ui.OverlayHost` 仍导出 0.7 Protocol**：目标公共面在 O5.1 统一切换为
   组件（`ui/overlay_host.py` 删除）；本任务测试从 `tiny_gui.ui.overlay` 导入组件。

**测试**：新增 `test_layer_property.py`（10）与 `test_overlay_wrapper.py`（9）：
layer 解析/default_layer/显式 None、Modal 换层、Overlay 采用/内联/context/child 变化/
layer 变化/卸载、嵌套宿主 `Overlay.of`、无宿主报错。`test_public_api` 5 个 xfail 转正
（component layer / default_layer / Overlay / Overlay.of / Dialog layer）。
全量 5364 passed, 18 skipped, 13 xfailed。

**性能**（同机 vs O0.2 基线）：52 指标 0 回归（S12 6.16ms，基线 6.39）。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 198 source files
pytest: 5364 passed, 18 skipped, 13 xfailed
```

---

## O2.2 `OverlayHandle` / `window.show_overlay` / `overlays`

**优先级**：P1
**依赖**：O2.1
**建议改动面**：`src/tiny_gui/ui/overlay/handle.py`、`src/tiny_gui/ui/window.py`

### 背景

命令式逃生口需要稳定的小 API；handle 是唯一允许操作单个浮层的对象。

### 实施步骤

1. `OverlayHandle`：`component` / `is_open` / `close()` / `dispose()` /
   `to_front()` / `to_back()`。旧 `ui/overlay_host.py` 的 handle 在 O5.1 删除；
   过渡期从 `ui.overlay` 只导出新 handle。
2. `window.show_overlay(component, *, layer=..., placement=..., barrier=...,
   dismiss_on_outside_click=..., owner=...) -> OverlayHandle`。
3. `window.overlays` 返回活动浮层组件 tuple（只读快照）。
4. 删除 `window.overlay_manager` / `window.content_stack` 的公开使用点。
5. 删除 `hide_overlay` / `dispose_overlay`；迁移指南映射到
   `handle.close()` / `handle.dispose()`（不保留别名，避免第二套动词）。

### 验收标准

- [x] handle 关闭后可再次 open，dispose 后不可；
- [x] handle 顺序操作只影响所在层；
- [x] `window.overlays` 与宿主层一致；
- [x] 已在嵌套 host 的组件被 `window.show_overlay` 跨 host 采用时抛错，不静默搬移；
- [x] 不再需要 `content_stack.push`。

### 测试

- `tests/ui/overlay/test_handle.py`。

### 实施记录（2026-10-25，O2.2 完成）

**实现**：

- `ui/overlay/handle.py` 成为唯一 `OverlayHandle`
  （`component` / `is_open` / `close()` / `dispose()` / `to_front()` / `to_back()`）；
  `ui/overlay_host.py` 删除本地 handle 类并 re-export 新类（模块本身 O5.1 删除）；
  `ui.overlay` 与 `tiny_gui.ui` 均导出新 handle。
- `Window.show_overlay(component, *, layer, placement, barrier,
  dismiss_on_outside_click, owner)`：
  - 走 `OverlayHost.adopt`（构造即采用），返回 `OverlayHandle`；
  - 删除 `index` 参数（层内顺序由 adopt 顺序 / handle 动词管理）；
  - 跨宿主保护：组件已声明在**嵌套** OverlayHost 内时抛 `ValueError`，不静默搬移；
  - 已 dispose 实例抛 `RuntimeError`（终态，需新实例）。
- 删除 `Window.hide_overlay` / `Window.dispose_overlay`：所有 src/test 调用点迁移到
  `window.overlay_host.release()` / `dispose()` 或 `handle.close()/dispose()`。
  `destroy_component_from_window`（命令式 Dialog 延迟销毁）改用宿主 dispose。
- 终态语义：`Component._overlay_disposed` 标记；公共 `dispose()` 置位，
  内部重新配置（Overlay 换层/内联切换、unmount 自摘层）用 `terminal=False`，
  避免把可复用实例误标终态。
- `Window.overlays` 读取宿主 z 序（层顺序 + 层内子序）。

**设计取舍（偏差与理由）**：

1. **保留 `window.overlay_manager` / `window.content_stack` 只读适配**：
   O2.2 要求删除“公开使用点”，但完整删除属 O5.1；本任务已让 Window 内部不再
   依赖这两个名字，剩余调用点在 Dialog/Portal/Select/Menu/Picker/Tooltip/Popover
   的显式入栈（O4 迁移）。`content_stack.push` 仍作为内部账本 API 存在。
2. **`_overlay_disposed` 放在组件实例上**：终态属于实例而非宿主；新实例天然可再次
   显示。内部重新配置显式传 `terminal=False` 以区分“销毁”与“移动”。
3. **`test_lifecycle_scenarios` 的 dispose→reshow 语义改写**：0.7 允许 dispose 后
   复用同一实例，O2.3 起为终态（创建新实例），用例按目标语义更新。

**测试**：新增 `tests/ui/overlay/test_handle.py`（12：生命周期 4 / 层内排序 2 /
跨宿主 1 / 无 push 入口 3 / 其他），`test_public_api` 2 个 xfail 转正
（handle 动词 / 跨 host 抛错），`test_window_content_stack` 的“Window 实现
OverlayHost Protocol”改为“不再实现（宿主已组件化）”。
全量 5376 passed, 18 skipped, 11 xfailed。

**性能**（同机 vs O0.2 基线）：52 指标 0 回归（S12 6.38ms，基线 6.39）。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 198 source files
pytest: 5376 passed, 18 skipped, 11 xfailed
```

---

## O2.3 生命周期语义

**优先级**：P1
**依赖**：O2.2
**建议改动面**：`src/tiny_gui/ui/overlay/host.py`、`src/tiny_gui/ui/feedback/_overlay_base.py`

### 背景

close / dispose / unmount / 动画 / 重新 open 的语义必须一次定清楚，
否则服务、路由切换、命令式销毁三处会互相打架。

### 实施步骤

1. `close()` = 隐藏 + release（层保留，可再次 open）；`dispose()` = 摘层 + unmount。
2. 声明者 unmount → 级联 dispose；窗口 close → 全部 dispose。
3. 退出动画：组件负责；宿主在动画结束后 dispose（或由组件回调）。
4. 重新 open：复用实例与层；不重新 mount。
5. 禁止“隐藏但未释放”的层参与布局/命中/视觉组。

### 验收标准

- [x] close → open 复用同一层与实例；
- [x] dispose 为终态：再 open 抛明确错误，需重新创建实例；
- [x] 动画期间不出现幽灵表面；
- [x] 窗口关闭 / 路由切换无泄漏。

### 测试

- `tests/ui/overlay/test_lifecycle_semantics.py`。

### 实施记录（2026-10-25，O2.3 完成）

**语义定稿**（实现已在 O1.3/O2.2 就位，本任务补齐不变量与回归）：

| 动作 | 语义 | 实现位置 |
|:---|:---|:---|
| `handle.close()` | 隐藏 + release：出栈、层内实例保留、可再次 open；不 unmount | `OverlayHost.release` → `ContentStack.pop` → `_detach_overlay_entry`（`_apply_visibility(False)` 触发组件 `hide()` 动画） |
| 再次 open | 复用实例与层，不重新 mount；重放组件入场动画 | `adopt` 的 release 分支重新入栈（`show=False`）+ 组件 `show()` |
| `handle.dispose()` | 摘层 + unmount + 声明关系解除 + 终态标记 | `OverlayHost.dispose(terminal=True)` |
| 声明者 unmount | 沿 `logical_parent` 级联 dispose（含 release 保留实例、动画中实例） | `Component._detach_from_window` |
| 窗口 unmount / close | `_clear_overlay_entries` 一次性销毁全部层内实例 | `OverlayHost.on_unmount` / `ContentStack.clear` |
| 退出动画 | 组件负责（自身 `visible` 代理动画状态）；动画结束前层仍声明并逐帧重绘 | 组件 `_AnimatedOverlayBase` + 宿主的淡出收尾帧 |
| dispose 动画中 | 立即 unmount，动画控制器停止；下一帧渲染器清空表面（无幽灵） | `_dispose_component` + `paint_layers` 收尾 |
| 隐藏未释放层 | 不参与布局 / 命中 / 视觉组（空层或仅保留隐藏实例的层不声明） | `OverlayLayer.visible` / `visual_layers` / `is_layer_active` |

**测试**：新增 `tests/ui/overlay/test_lifecycle_semantics.py`（9）：
close 保留层/实例/不重 mount、close 保留 placement、dispose 停止动画并注销、
dispose 终态 + 新实例可用、淡出收尾帧只重绘浮层组、release 后表面释放、
隐藏保留层跳过布局/命中/视觉组、声明者卸载（动画中）级联、窗口卸载全清理。
全量 5385 passed, 18 skipped, 11 xfailed（+9）。

**性能**（同机 vs O0.2 基线）：52 指标 0 回归。

**遗留**：`handle.close()` 对普通组件（非 `_OverlayComponentBase`）只切
`visible`，无退出动画；动画结束后的延迟 `dispose()` 仍由组件/命令式调用方
（`schedule_overlay_destroy`）负责，宿主不引入定时器。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 198 source files
pytest: 5385 passed, 18 skipped, 11 xfailed
```

---

## O2.4 `OverlayPlacement` 锚定集成

**优先级**：P1
**依赖**：O1.3
**建议改动面**：`src/tiny_gui/ui/overlay/placement.py`、`layer.py`、`host.py`

### 背景

现有 `OverlayPlacement`（四方向 / 翻转 / 夹取 / 交叉轴 / 点锚点）是资产，应保留，
只把宿主从 `OverlayManager` 换成 `OverlayHost`/层。

### 实施步骤

1. 层布局读取 `placement`，面板尺寸由内容 + 窗口约束决定，位置每次布局重算。
2. `match_anchor_width`、`flip`、`clamp`、`cross_axis_align`、`anchor_rect_provider` 保留。
3. 命中裁剪到面板实际矩形；外点关闭仍由 host 统一处理。
4. `resolved_side` / `on_overlay_side_resolved` 保留。

### 验收标准

- [x] Select 下拉、Menu 级联、Picker、Tooltip、Popover 的定位行为不回退；
- [x] resize / scroll / DPI 后跟随；
- [x] 命中裁剪与外点关闭正确。

### 测试

- 迁移现有 placement 用例；新增 host 版本。

### 实施记录（2026-10-25，O2.4 完成）

**实现**：O1.2 的 `OverlayLayer` 已按**每个层内条目独立 placement** 布局
（`set_placement` / `placement_for` / `resolved_side_for`），O2.4 补齐不变量与回归：
面板尺寸由内容 + 窗口约束决定、每次 layout 重算锚点；`match_anchor_width` /
`flip` / `clamp` / `cross_axis_align` / `anchor_rect_provider` 全部保留；
命中按各自面板矩形裁剪；外点关闭仍在目标解析前由宿主统一处理；
`on_overlay_side_resolved` 逐面板回调，单条目层保留 `layer.resolved_side` 兼容。

**测试**：新增 `tests/ui/overlay/test_placement_host.py`（8）：同层多面板各自锚点 /
逐面板 resolved_side / 逐面板命中裁剪 / resize 全量重算与夹取 /
match_anchor_width 仅作用声明面板 / 列表滚动同步 / 外点只消费最上层 dismiss /
面板内点击不误伤。既有 placement 29 用例 + resize/scroll/DPI 回归继续通过。
全量 5393 passed, 18 skipped, 11 xfailed。

**性能**（同机 vs O0.2 基线）：52 指标 0 回归。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 198 source files
pytest: 5393 passed, 18 skipped, 11 xfailed
```

---

# 6. Phase O3：服务层

## O3.1 服务基础设施

**优先级**：P1
**依赖**：O2.2
**建议改动面**：`src/tiny_gui/ui/services/base.py`（新）、`src/tiny_gui/ui/window.py`

### 背景

服务是 window 的能力，不是全局单例；必须 per-window、可注入、可 dispose。

### 实施步骤

1. `WindowServices` 容器：懒创建、`dispose()`、按 window 隔离。
2. 服务基类：`adopt` / `release` / `dispose` 封装，持有 owner=window/service。
3. 支持测试注入 fake service；禁止模块级单例。
4. `Window` 增加私有 `_services`，窗口 close 时 dispose。

### 验收标准

- [x] 两个 window（headless）服务互不影响；
- [x] 窗口关闭后服务定时器/句柄全部清理；
- [x] 可替换 fake 服务做单测。

### 测试

- `tests/ui/services/test_service_base.py`。

### 实施记录（2026-10-25，O3.1 完成）

**实现**：

- 新增 `src/tiny_gui/ui/services/base.py`：
  - `OverlayService`：per-window 服务基类；封装 `adopt` / `release` / `dispose`
    （owner 默认所属 Window）；`dispose_service()` 幂等 + `on_dispose()` 子类钩子。
  - `WindowServices`：懒创建工厂注册表、`set()` 注入 fake、`get()` 懒创建、
    `dispose()` 全量销毁并清空；关闭后 `get()` 返回 None；**无模块级单例**。
- `Window` 新增私有 `_services`；`Window.unmount()` 先销毁服务再卸载组件树
  （`close()` → `_teardown_window_runtime()` → `unmount()` 覆盖窗口关闭路径）。

**测试**：新增 `tests/ui/services/test_service_base.py`（9）：
懒创建一次、双窗口隔离、fake 注入/移除、dispose 幂等、无全局单例、
adopt/release/dispose 包装（owner 默认 Window / 显式 owner）、窗口 close 清理。
全量 5402 passed, 18 skipped, 11 xfailed（+9）。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 200 source files
pytest: 5402 passed, 18 skipped, 11 xfailed
```

---

## O3.2 Message / Notification 服务

**优先级**：P1
**依赖**：O3.1
**建议改动面**：`src/tiny_gui/ui/services/message.py`、`notification.py`、
`src/tiny_gui/ui/feedback/message.py`、`notification.py`

### 背景

`Message` / `Notification` 本质是管理器；当前 `window.add_child(msg)` 只是拿 owner/window。
改为 window 服务，视觉条目仍由组件承载。

### 实施步骤

1. `MessageService`：`success/warning/error/info/show/close`；队列、`max_count`、
   `duration`、`closable` 保留；item 为 `MessageItem` 组件，挂在 `"message"` 层。
2. `NotificationService`：`notify/add_item/close`；`"notification"` 层。
3. 服务创建 `MessageView` / `NotificationView`（管理器组件）一次，后续只增删 item。
4. 不再要求 `window.add_child(msg)`；服务随 window 创建/销毁。
5. 保留 `Alert` 作为内联提示，不与 Message 混用。

### 验收标准

- [x] `window.message.success(...)` 可用，无需把 Message 放进树；
- [x] 队列/上限/时长/手动关闭行为与现版一致；
- [x] 路由切换不影响 window 级消息（除非显式 owner）；
- [x] 窗口关闭无定时器泄漏。

### 测试

- `tests/ui/services/test_message_service.py`、`test_notification_service.py`。

### 实施记录（2026-10-25，O3.2 完成）

**实现**：

- `ui/services/message.py`：`MessageService(OverlayService)`
  - 懒创建 `Message` **视图**并采用到 `"message"` 层（视图不进入内容区）；
  - `show/success/warning/error/info/close` 全部委托视图，队列/`max_count`/
    `duration`/`closable` 语义零改动；
  - `active_messages` / `pending_messages` 只读查询；
  - `on_dispose()`：先停全部自动关闭定时器，再 dispose 视图（终态）。
- `ui/services/notification.py`：`NotificationService(OverlayService)`
  - 懒创建 `Notification` 视图并采用到 `"notification"` 层；
  - `notify(title, message, body=, type=, duration=, on_close=)`（`body` 为
    `message` 别名）、`add_item` / `close(item)` / `clear` / `items`；
  - `on_dispose()`：kill 全部条目定时器（**不触发用户 on_close**），再 dispose 视图。
- `Notification` 新增只读 `items` 属性（服务与测试用）。
- `Window`：注册 `message` / `notification` 服务工厂；新增只读属性
  `window.message` / `window.notification`（懒创建；关闭后抛明确 RuntimeError）。

**测试**：新增 `test_message_service.py`（12）与 `test_notification_service.py`（13）：
免 add_child、视图单例、队列/上限、时长定时器、手动关闭、路由切换存活、
双窗口隔离、窗口关闭清理定时器与服务；`test_public_api` 两个服务用例 xfail 转正。
全量 5420 passed, 18 skipped, 9 xfailed。

**性能**（同机 vs O0.2 基线）：52 指标 0 回归。

**遗留**：`Message` / `Notification` 组件本身仍可直接放进树（0.7 兼容），
O5.2 移除其自注册式浮层身份；服务文档在 O6.2 定稿。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5420 passed, 18 skipped, 9 xfailed
```

---

## O3.3 Loading 服务

**优先级**：P2
**依赖**：O3.1
**建议改动面**：`src/tiny_gui/ui/services/loading.py`（新）、`feedback/loading.py`

### 实施步骤

1. `LoadingService.show(text=None)` / `hide()` / 引用计数（多次 show 需多次 hide）。
2. `"loading"` 层；全窗遮罩或局部 loading 由组件自身决定。
3. 与 modal 层的关系写清楚（默认在 modal 之下，可配置）。

### 验收标准

- [x] 嵌套 show/hide 计数正确；
- [x] 窗口关闭自动清理；
- [x] 不阻塞键盘/焦点（除非组件声明）。

### 实施记录（2026-10-25，O3.3 完成）

**实现**：

- 新增 `ui/services/loading.py`：
  - `_LoadingView`：全窗半透明遮罩 + 居中 `Spinner` + 可选文本
    （主题色/字号在 render/layout 时动态读取）；非阻塞时 `find_component_at`
    返回 None（命中穿透）；文本变化触发重布局。
  - `LoadingService`：引用计数 `show(text=None, *, blocking=None)` / `hide()`；
    视图懒创建并采用到 `"loading"` 层；默认 `barrier=False`（不阻塞键盘/焦点），
    `blocking=True` 时条目声明 barrier（命中/焦点拦截，框架自动校正焦点）。
  - 与 modal 层关系：默认 band 在 `modal` 之下（`DEFAULT_LAYERS`），需要全局
    阻塞时用 `blocking=True` 或 `host.set_layer_order()` 调整。
  - `on_dispose()`：dispose 视图、计数清零。
- `Window` 注册 `loading` 服务工厂 + `window.loading` 只读属性。

**设计取舍（偏差与理由）**：

1. **新增内部 `_LoadingView` 而不是复用 `Loading`/`Spinner` 组件**：现有
   `Loading` 是"包裹 child 的内联 spinner"，没有全窗遮罩/标语/阻塞开关语义。
2. **默认非阻塞**：按 O3.3 验收"不阻塞键盘/焦点（除非组件声明）"；
   遮罩仍绘制（视觉提示），但命中穿透、焦点保留。
3. **`_layer_blocks` 修正为以条目 barrier 为准**：层 band 默认值只在条目元数据
   缺失时兜底；显式 `barrier=False` 的 loading 不会被 loading 层默认 barrier 误拦。

**测试**：新增 `tests/ui/services/test_loading_service.py`（9）：
引用计数/复用视图、无 show 的 hide 幂等、默认不阻塞（焦点保留 + 命中穿透）、
`blocking=True` 拦截与焦点校正、阻塞模式切换、窗口关闭清理、双窗口隔离、
服务注册；`test_public_api` loading 用例 xfail 转正。
全量 5430 passed, 18 skipped, 8 xfailed。

**性能**（同机 vs O0.2 基线）：52 指标 0 回归。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 203 source files
pytest: 5430 passed, 18 skipped, 8 xfailed
```

---

## O3.4 Dialog 服务

**优先级**：P1
**依赖**：O3.1、O4.1
**建议改动面**：`src/tiny_gui/ui/services/dialog.py`（新）、`feedback/dialog.py`

### 背景

简单确认框适合服务；自定义内容仍用 `Dialog` 组件。**必须先完成 O4.1 的 Dialog 单组件化**，
服务只做参数到组件的映射，避免维护第二套 Dialog 实现。

### 实施步骤

1. `window.dialog.confirm/info/alert`：创建 `Dialog`/`Modal`，adopt 到 `"modal"` 层。
2. 返回 `OverlayHandle`，支持 `on_confirm` / `on_cancel` / `on_close`；
   需要等待结果时用回调（不引入 asyncio 依赖）。
3. `owner` 参数：默认 window；页面级传 `owner=page`，页面卸载即关闭。
4. 内容只支持 title/content/buttons 等简单字段；复杂内容请用 `Dialog` 组件。

### 验收标准

- [x] confirm/info/alert 可关闭并回调；
- [x] owner 页面卸载时对话框销毁；
- [x] 与自定义 Dialog 组件共用同一 modal 层与 z 序。

### 测试

- `tests/ui/services/test_dialog_service.py`。

### 实施记录（2026-10-25，O3.4 完成）

- 新增 `ui/services/dialog.py`：`DialogService(OverlayService)`
  - `confirm(content, *, title, on_confirm, on_cancel, on_close, confirm_text,
    cancel_text, owner)` → 单组件 `Dialog(layer="modal")` → 宿主 adopt → `OverlayHandle`；
  - `info(...)`（单按钮）与 `alert(...)`（单按钮，`confirm_text="知道了"`）；
  - `on_close` 包装：用户回调 → 从服务清单移除 → `schedule_overlay_destroy`
    延迟 dispose（复用命令式 Dialog 的 350ms 销毁时序，无 asyncio）；
  - `owner` 默认 Window、可传页面；`on_dispose()` 销毁未关闭对话框。
- `Window` 注册 `dialog` 服务工厂 + `window.dialog` 只读属性。
- 测试：新增 `tests/ui/services/test_dialog_service.py`（11）：
  confirm/info/alert 回调与关闭、共用 modal 层与 z 序、页面 owner 卸载销毁、
  默认 Window owner、窗口关闭清理、双窗口隔离、服务注册；
  `test_public_api` 两个用例（Dialog 服务 / 四服务隔离）xfail 转正。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 5453 passed, 18 skipped, 6 xfailed；
  基准 52 指标 0 回归。

---

## O3.5 `Window` 服务属性与清理

**优先级**：P1
**依赖**：O3.2–O3.4
**建议改动面**：`src/tiny_gui/ui/window.py`

### 实施步骤

1. `window.message` / `notification` / `loading` / `dialog` 只读属性，懒创建。
2. `Window.close()` / `unmount()` 统一 dispose 服务。
3. 文档写明：服务是 window 级，跨页面；页面级请用 owner。
4. 禁止 `get_current_window().message` 出现在可复用组件内部（文档约定 + review）。

### 验收标准

- [x] 四个服务属性可用；
- [x] 窗口关闭后无残留服务/定时器/层；
- [x] 多 window（headless）隔离。

### 实施记录（2026-10-25，O3.5 完成）

- `window.message` / `notification` / `loading` / `dialog`：只读属性、懒创建
  （`Window._get_service` 统一错误信息：窗口关闭/服务缺失时抛 `RuntimeError`）。
- 清理路径统一：`Window.unmount()` 先 `_services.dispose()`（每个服务
  `dispose_service()` 幂等），`Window.close()` → `_teardown_window_runtime()` →
  `unmount()`；服务自行清理定时器与宿主层条目。
- 文档（`docs/GUIDE_overlay.md`）新增「服务的作用域约定」：window 级跨页面、
  页面级用 `owner=`、可复用组件内禁止 `get_current_window().message` 等、
  窗口关闭后服务不可用。
- 测试：新增 `tests/ui/services/test_window_services.py`（7）：四属性懒创建、
  per-window 隔离、close 全量清理（服务/定时器/层/条目）、unmount 清理、
  关闭后访问抛错、窗口间 teardown 不影响。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 5460 passed, 18 skipped, 6 xfailed。

---

# 7. Phase O4：组件迁移

## O4.1 Dialog / Modal / Fullscreen 组件化

**优先级**：P1
**依赖**：O2.3
**建议改动面**：`src/tiny_gui/ui/feedback/dialog.py`、`modal.py`、`fullscreen.py`、
`_overlay_base.py`

### 背景

Dialog 现在是“控制器 0×0 + 内部 Modal 入栈”。在 host 模型下，Dialog 可以直接作为一个
`layer="modal"` 的组件，内容/遮罩都是它的子组件；不再需要控制器/视图两套生命周期。

### 实施步骤

1. `Dialog` 改为单组件：`layer` 默认 `"modal"`，`open`/`visible` 声明式属性，
   遮罩 + 面板为内部子组件；`layer=None` 可内联。
2. `Modal` 保留为自定义遮罩组件；`Fullscreen` 同理。
3. 删除 `_overlay_layer_name` 自注册；改由 `layer=` + 惰性 adopt。
4. 保留 `Dialog.info/success/...` 便利方法（内部走 `window.dialog` 或组件）。
5. 主题重建、ESC、点击遮罩、close 回调等行为保持。

### 验收标准

- [x] `Dialog(layer="modal", open=signal)` 可声明在页面里；
- [x] `layer=None` 时内联布局；
- [x] 自定义 child、按钮、ESC、遮罩点击行为不回退；
- [x] 不再需要 `add_child(dialog)` 才能 show。

### 测试

- 迁移 `tests/ui/feedback/test_dialog*.py`；新增声明式/内联用例。

### 实施记录（2026-10-25，O4.1 完成）

**实现**：

- `Dialog` 改为**单组件**（`_AnimatedOverlayBase`）：
  - `default_layer="modal"`；Dialog 自身即 modal 层条目，遮罩由自身绘制
    （`bg_mask` × 淡入淡出进度），面板 `_dialog_container` 是它的子组件；
  - 浮层模式铺满窗口并居中面板；`layer=None` 内联模式只渲染面板
    （布局/绘制/命中都按普通内容处理，无遮罩、不进栈）；
  - 新增声明式 `open` 属性（True → `show()`、False → `hide()`；
    `open=signal` 由属性绑定自动订阅）；`visible` 走 `_AnimatedOverlayBase` 动画代理；
  - 移除控制器模型：`_modal` / `_register_modal` / `_dispose_modal` 全部删除，
    内容重建（`_rebuild_modal` 名称沿用）直接替换子组件；
  - ESC（`KEY_DOWN` 挂 Dialog 自身）、遮罩点击（`close_on_click_mask` 控制）、
    面板内点击不消费（沿逻辑树冒泡）、close/confirm/cancel 回调保持；
    `_on_hide` 统一触发 `on_close`（隐藏一次只触发一次）；
  - 命令式 `Dialog.info/success/warning/error/confirm/create` 改为
    「创建 → `show()`（惰性 adopt）→ 关闭后延迟 dispose」，不再 `add_child` + `mount`。
- `Modal` / `Fullscreen` 保留为独立遮罩/全屏组件（行为不变，O5.2 再移除
  `_overlay_layer_name` 自注册）。
- 初始化顺序例外（§11）：`open` 绑定在 `Component.__init__` kwargs 循环中首次求值，
  用 `_dialog_ready` 标记把初始赋值降级为记录可见性，挂载后再走 show/hide。

**测试迁移**：

- `test_dialog.py`：动画/绘制断言改到 Dialog 自身（`_anim_ctrl`）；
- `test_dialog_command.py`：`_modal` 断言改为 Dialog 自身为层条目；命令式不再
  进内容区；
- `test_overlay_manager.TestDialogModalSingleLayer`、`test_characterization`、
  `test_event_path`：改为断言 Dialog 自身占 modal 层 / 遮罩命中；
- 新增 `tests/ui/feedback/test_dialog_declarative.py`（10）：open signal 驱动、
  免 add_child、内联布局与命中、ESC 开关、遮罩点击配置、面板点击冒泡、
  close 回调一次、自定义 child/确认/取消。

**验证**：全量 5440 passed, 18 skipped, 8 xfailed（+10）；ruff 0；mypy 0（203 文件）；
基准 52 指标 0 回归。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 203 source files
pytest: 5440 passed, 18 skipped, 8 xfailed
```

---

## O4.2 Tooltip / Popover 组件化

**优先级**：P1
**依赖**：O2.4
**建议改动面**：`src/tiny_gui/ui/feedback/tooltip.py`、`popover.py`

### 实施步骤

1. Tooltip/Popover 作为组件：`layer="tooltip"` / `"popover"`，`anchor`、
   `placement`、`open`、`dismiss_on_outside_click`。
2. 删除手工 `content_stack.push/pop`；打开/关闭走 adopt/release。
3. 悬停/焦点触发保留；箭头方向用 `resolved_side`。
4. 面板内容作为组件的 child，不再外包一层 overlay 组件。

### 验收标准

- [x] 锚点跟随、翻转/夹取、外点关闭不回退；
- [x] 不再直接调用 `content_stack`；
- [x] 同一 Tooltip 可在不同位置复用/重开。

### 实施记录（2026-10-25，O4.2 完成）

- Tooltip / Popover 的打开 / 关闭改走宿主动词：
  `root.overlay_host.adopt(bubble, layer="tooltip"/"popover", owner=self,
  placement=...)` / `release(bubble)` / `dispose(bubble)`；
  移除 `content_stack.push/pop/dispose` 调用点（feedback 目录已无残留）。
- 新增声明式 `open` 属性：
  - `Tooltip.open`：True → `show()`（当前位置/上次坐标）、False → `hide()`；
  - `Popover.open`：True → `_show_popover()`、False → `_hide_popover()`。
- 悬停/点击触发、锚点跟随、翻转/夹取、箭头 `resolved_side`、外点关闭保持；
  气泡实例与命名层在 release 后保留，可复用重开。
- 测试：新增 `tests/ui/feedback/test_tooltip_popover_declarative.py`（7）：
  open 驱动层采用、关闭后条目释放但层保留、复用气泡重开、卸载销毁、
  Popover 外点关闭/卸载；`test_tooltip.py` 两处 mock 断言迁移到
  `overlay_host.adopt/release`。全量 5467 passed, 18 skipped, 6 xfailed。
- 门禁：ruff 0 / mypy 0（204 文件）；基准 52 指标 0 回归。

---

## O4.3 Select / Menu / Picker 迁移

**优先级**：P1
**依赖**：O2.4
**建议改动面**：`src/tiny_gui/ui/form/select.py`、`_picker_base.py`、
`src/tiny_gui/ui/navigation/menu.py`

### 实施步骤

1. 下拉/面板改为 `Overlay`/`layer=` + `OverlayPlacement`；删除 `content_stack.push`。
2. 生命周期绑定触发器：打开 adopt，关闭 release，触发器卸载 dispose。
3. 键盘/过滤框/焦点/滚动跟随行为保持。
4. Menu 多级面板每级一个 `Overlay`/层，顺序按打开顺序。

### 验收标准

- [x] Select / Picker / Menu 的定位、键盘、外点关闭、路由切换行为不回退；
- [x] 不再需要手工 `owner` / `_register_overlay`；
- [x] 嵌套面板 z 序正确。

### 实施记录（2026-10-25，O4.3 完成）

- `Select` / `_PickerBase` / `Menu` 的下拉面板打开 / 关闭改走宿主：
  `overlay_host.adopt(layer="dropdown", owner=..., placement=...,
  dismiss_on_outside_click=True)` / `release` / `dispose`；
  `src/` 中已无 `content_stack.push/pop/dispose` 调用点。
- 生命周期：打开 adopt、关闭 release（层内实例保留可复用）、触发器卸载 dispose；
  Select/Picker 的 overlay 在 unmount 后置空，重新挂载时重建（终态实例不复用）。
- Menu：每级面板一个条目（`_MenuPanelOverlay`），打开顺序 = 层内 z 序；
  `_push` / `_dispose_panel` 改用宿主；窗口级滚轮监听挂载点从
  `overlay_manager` 改为 `overlay_host`。
- 定位 / 键盘 / 过滤框 / 焦点 / 滚动跟随 / 外点关闭行为保持（既有 402 个
  form/navigation 用例通过）。
- 测试：新增 `tests/ui/form/test_dropdown_migration.py`（5）：Select 打开层/关闭
  保留层/复用/卸载销毁/外点关闭、TimePicker 面板、Menu 多级面板关闭销毁。
- 全量 5472 passed, 18 skipped, 6 xfailed；ruff 0；mypy 0（204 文件）；
  基准 52 指标 0 回归。

---

## O4.4 `Portal` → `Overlay`

**优先级**：P2
**依赖**：O2.1
**建议改动面**：`src/tiny_gui/ui/control_flow/portal.py`、相关测试/示例

### 实施步骤

1. 用 `Overlay` 取代 `Portal`；保留 `Portal` 作为别名或删除（O5.4 迁移指南说明）。
2. `Overlay` 负责 child 的 adopt/release/dispose 与 context 作用域。
3. child/layer 变化时重入；不再手工 `_pushed` 状态。

### 验收标准

- [x] 原有 Portal 用例迁移后通过；
- [x] context 保留；
- [x] 不再有第二套“声明式入栈”实现。

### 实施记录（2026-10-25，O4.4 完成）

- `Portal` 改为 `Overlay` 的**兼容子类**（`class Portal(Overlay)`）：
  - 构造参数保持（`child` / `layer="modal"` / `key`），内部直接委托 Overlay 的
    adopt/release/dispose 与 context 作用域；
  - 删除手工 `_push/_pop/_rebuild` 状态机与 `content_stack` 依赖；保留
    `_pushed`（只读，= `_adopted`）与 `_push/_pop/_rebuild` 薄委托供 0.7 测试/示例过渡。
- `Overlay` 修正：内部释放统一 `terminal=False`（包装器重挂载可复用 child），
  child 类型校验（非 Component 抛 TypeError，匹配 0.7 Portal 契约）。
- 测试：新增 `tests/ui/control_flow/test_portal_overlay_equivalence.py`（7）：
  Portal 是 Overlay 子类、同层采用、源码不依赖 ContentStack、layer/child 变化重入、
  重挂载复用 child、Provider context 保留；既有 `test_portal.py` 全部通过。
- 全量 5479 passed, 18 skipped, 6 xfailed；ruff 0；mypy 0（204 文件）；
  基准 52 指标 0 回归。

---

# 8. Phase O5：公开 API 收敛

## O5.1 删除/隐藏 `ContentStack` / `OverlayManager` 公开面

**优先级**：P0
**依赖**：O4 完成
**建议改动面**：`src/tiny_gui/core/content_stack.py`（删除）、
`src/tiny_gui/ui/overlay/overlay_manager.py`、`core/__init__.py`、`ui/__init__.py`、
`window.py`、`ui/overlay_host.py`（删除）

### 实施步骤

1. 删除 `ContentStack` / `ContentEntry` / `core/content_stack.py`；
   若保留过渡，改名私有并禁止导出。
2. `OverlayManager` 改名/迁移为 host 内部实现（`_OverlayManager`），不导出。
3. 删除 `window.content_stack` / `window.overlay_manager`；`window.overlays` 保留。
4. 删除 `ui/overlay_host.py` 旧协议；`OverlayHost` 组件复用该名字。
5. 更新所有 `grep` 命中（含文档/测试/示例）。

### 验收标准

- [x] `from tiny_gui.core import ContentStack` 失败；
- [x] `window.overlay_manager` / `window.content_stack` 不存在；
- [x] `window.show_overlay` / `overlays` / 服务可用；
- [x] 全仓 `grep` 无公开引用残留（历史 ADR/CHANGELOG 除外）。

### 实施记录（2026-10-25，O5.1 完成）

**移除的公开面**：

- `tiny_gui.core` 不再导出 `ContentStack` / `ContentEntry`（`import` 失败）；
- 删除 `ui/overlay_host.py`（旧宿主 Protocol）与 `ui/overlay/overlay_manager.py`
  （旧别名模块）；`tiny_gui.ui.OverlayHost` 现在是宿主**组件**本身，
  同时导出 `Overlay` / `OverlayHandle` / `OverlayPlacement` / `OverlaySide`；
- 删除 `Window.content_stack` / `Window.overlay_manager` 只读适配；
  `window.overlays` / `show_overlay` / 四服务保持可用；
- `ui.overlay.OverlayManager` 别名与 `__all__` 条目删除。

**过渡期私有化（O5.3 删除）**：

- 账本模块迁到 `core/_overlay_ledger.py`，类名 `_OverlayLedger` /
  `_OverlayLedgerEntry`（只被 `OverlayHost` 内部引用，不再导出）；
- `OverlayHost` 提供查询 API 取代旧栈只读面：`entries` / `entry_count` /
  `contains` / `get_entry` / `get_render_list` / `move_to_front` /
  `move_to_back` / `clear`（内部转发私有账本）。

**调用面迁移**：

- 生产代码：`window_events` / `window_pipeline` / `focus_manager` /
  `ui/core.py` / `_overlay_base.py` / `window.py` 改用 `overlay_host`；
- 测试：查询入口统一 `win.content_stack` / `win.overlay_manager` →
  `win.overlay_host`；命令式入栈改为 `show_overlay`，出栈改
  `host.release`，销毁改 `host.dispose`；核心账本单测改为私有导入；
- 旧 `tests/ui/test_window_content_stack.py`（61 个旧模型用例）删除，新增
  `tests/ui/overlay/test_host_window_integration.py`（12）覆盖：单 host 结构、
  内容操作、show/release/dispose、barrier 命中、层序/z 序、resize、
  unmount/close 清理、焦点遮挡；
- `test_overlay_manager.py` 更名 `test_overlay_layers.py`；
  `test_public_api` 4 个旧面 xfail 转正（剩 2 个 O5.2 项）。

**已知偏差**：

1. 私有账本暂留（`host.stack` 属性 + 查询 API）——O5.3 删除；
2. `Window.children` 仍是「内容 + 浮层」兼容扁平视图——O5.3 收敛为内容区只读视图；
3. `docs/GUIDE_implementation_patterns.md` §13/§20 与 `AGENTS.md` §13 仍描述旧模型
   ——O6.1 / O6.2 定稿（`docs/GUIDE_content_stack.md` 已改为迁移重定向页）；
4. `test_public_api` 的「旧面已删除」守护用例保留旧符号字符串（仅用于
   `hasattr` / `__all__` 断言，属验收保护）。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5455 passed, 18 skipped, 2 xfailed
基准:   首轮 S1/S12 的 P99 尾噪（+21% / +28%）复跑 3 次均 0 回归
        （52 指标主基准同轮 0 回归；P99 单次尾噪与 O3.2 记录一致）
```

---

## O5.2 移除 `_OverlayComponentBase` / `_overlay_layer_name`

**优先级**：P1
**依赖**：O4 完成
**建议改动面**：`src/tiny_gui/ui/feedback/_overlay_base.py`、
`message.py`、`notification.py`、`modal.py`、`fullscreen.py`、`dialog.py`

### 实施步骤

1. 删除 `_overlay_layer_name` 自注册；改用 `OverlayComponent.default_layer` +
   `layer=` + 惰性 adopt。
2. `OverlayComponent` 只保留显隐语义（`open/close/is_open`）与默认层，
   不负责排序/布局/命中。
3. Message/Notification 迁到服务；Modal/Fullscreen 保留组件；Dialog 单组件化。
4. 删除 `_apply_overlay_visibility` / `_register_overlay` / `_unregister_overlay`。

### 验收标准

- [x] 全仓无 `_overlay_layer_name` / `_OverlayComponentBase` 引用；
- [x] 显隐/动画/回调行为不回退；
- [x] 不再有“类属性决定浮层身份”的魔法。

### 实施记录（2026-10-25，O5.2 完成）

**基类收敛**：

- `_OverlayComponentBase` → **`OverlayComponent`**（公开，`tiny_gui.ui` /
  `tiny_gui.ui.feedback` 导出）；只保留显隐语义（`show/hide/close/toggle/
  is_open` + 声明式 `open`）与 `default_layer`、惰性 `_ensure_adopted`；
  不负责排序/布局/命中。
- 删除 `_overlay_layer_name` 类属性与 `effective_layer` 覆盖：
  放置身份只由 `layer=` / `default_layer` 决定（`Component.effective_layer`）。
- 删除 `_apply_overlay_visibility`，宿主统一走 **`_set_overlay_visible`**
  （唯一入口；Message 重写它避免把宿主显隐当成"新增消息"）。
- `_AnimatedOverlayBase(OverlayComponent)`；`_register_overlay` /
  `_unregister_overlay` 从未保留（O1.3 已删自注册）。

**默认层迁移**：

| 组件 | 旧 | 新 |
|:---|:---|:---|
| Modal | `_overlay_layer_name = "modal"` | `default_layer = "modal"` |
| Fullscreen | `"fullscreen"` | `default_layer = "fullscreen"` |
| Message | `"message"` | `default_layer = "message"` |
| Notification | `"notification"` | `default_layer = "notification"` |
| Dialog | `None`（控制器） | `default_layer = "modal"`（单组件） |
| Drawer | `None` | `default_layer = None`（内联内容，语义不变） |
| Select/Picker/Menu/Tooltip/Popover 内部面板 | `None` | `default_layer = None`（宿主显式 adopt/release） |

**测试**：

- 新增 `tests/ui/overlay/test_overlay_component.py`（9）：默认层声明、
  旧类属性/旧基类已删除、惰性 adopt、show/hide/toggle/close 幂等、`open`
  声明式与 Signal 绑定、宿主 `_set_overlay_visible` 钩子各一次、
  普通 Component 仍可作浮层；
- 迁移 adoption / characterization / event_path / lifecycle / logical_parent /
  owner_lifecycle / overlay_layers 的测试浮层到 `OverlayComponent +
  default_layer`；
- `test_public_api` 两个严格 xfail 转为正式用例（0 xfailed）。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5467 passed, 18 skipped, 0 xfailed
基准:   52 指标 0 回归
```

**偏差**：`docs/GUIDE_implementation_patterns.md` §13 与 `AGENTS.md` §13
仍描述旧基类——O6.1 / O6.2 定稿；`docs/GUIDE_overlay.md` 已同步新基类与反例表。

---

## O5.3 死代码 / 测试 / 导出清理

**优先级**：P1
**依赖**：O5.1–O5.2
**建议改动面**：`src/tiny_gui/**`、`tests/**`、`examples/**`

### 实施步骤

1. 删除 `content_stack` 相关测试、`test_window_content_stack.py` 中旧语义用例；
   迁移为新 host/API 用例。
2. 删除 `_layers` / `_host_added` / `_owners` / `_attaching` / `compat_children`；
   `Window.children` 保留为「内容区子组件」只读视图（不再混入浮层）。
3. 清理 `__all__` / `ui/__init__.py` / `core/__init__.py` 导出。
4. `grep` 检查：`ContentStack`、`OverlayManager`、`_OverlayComponentBase`、
   `content_stack`、`overlay_manager`、`_overlay_layer_name`、`_host_added`。
5. 删除无引用模块/文件；确认 `ruff` 不报 unused。

### 验收标准

- [x] 全仓无公开旧引用；
- [x] 测试数量与覆盖面不显著下降；
- [x] `ruff` / `mypy` / `pytest` 全绿。

### 实施记录（2026-10-25，O5.3 完成）

**死代码清理**：

- 删除 `core/_overlay_ledger.py`；条目元数据迁入覆盖层内部
  `ui/overlay/_records.py`（`_OverlayRecords` / `_OverlayRecord`，不导出）；
  `OverlayHost` 持有 `self._records`，公开查询 API 保持不变。
- 删除 `OverlayHost.compat_children()` 与 `Window.children` 混合视图：
  `Window.children` 现在是**内容区子组件只读列表**（浮层用 `window.overlays`）。
- 宿主直接使用 `host.dispose()` / `contains()` / `move_to_front/back()`，
  不再有 `host.stack` 泄漏（`handle` / `_overlay_base` / `window` 调用面同步）。
- 内部字段核查：`_host_added` / `_owners` / `_attaching` / `_layers` 均不存在
  （O1–O2 已随账本收敛删除）。

**测试清理 / 迁移**：

- 删除 `tests/core/test_overlay.py`、`tests/core/test_overlay_multi_panel.py`
  （64 个直接测私有账本的用例）与 `test_perf_optimizations.py` 的账本版本号
  缓存段（8）；
- 新增 `tests/ui/overlay/test_host_records.py`（9）覆盖同等语义：条目顺序 /
  数量 / 元数据 / 幂等 adopt / release 后 activity / 层内重排 / 跨 band 不变 /
  clear / 终态 / 窗口关闭清理；
- 嵌套 host 用例改用 `host.adopt()`；`show_modal` 泄漏用例改用
  `window.overlays` 计数；`Window.children` 相关断言按新语义校正。

**导出清理**：`core/__init__` 无浮层栈符号；`ui/__init__` / `ui.overlay` /
`ui.feedback` 只导出新公开面（`Overlay` / `OverlayHandle` / `OverlayHost` /
`OverlayComponent` / `OverlayPlacement` / `OverlaySide`）。

**grep 结果**：

- `src/`、`examples/` 无旧符号；
- `tests/` 仅保留「旧面已删除」守护断言中的符号字符串；
- `docs/` 剩余旧符号集中在 `GUIDE_implementation_patterns.md` §13/
  `AGENTS.md` §13（O6.1/O6.2 重写），`GUIDE_rendering.md` 已同步宿主命名。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5411 passed, 18 skipped, 0 xfailed
基准:   52 指标 0 回归
```

测试数量从 5467 降到 5411（-56）：被删的 72 个用例针对已删除的私有账本
实现，其**语义**已迁移到 host 公开 API 用例（新增 21 个），覆盖面不降。

---

## O5.4 破坏性发布与迁移指南

**优先级**：P0
**依赖**：O5.3
**建议改动面**：`CHANGELOG.md`、`docs/MIGRATION_0.8.md`、`pyproject.toml`

### 实施步骤

1. 版本号升到 `0.8.0`（或按仓库发布策略）。
2. `CHANGELOG.md` 写 breaking changes：
   - `ContentStack` / `ContentEntry` / `OverlayManager` 移除；
   - `window.content_stack` / `overlay_manager` 移除；
   - `_OverlayComponentBase._overlay_layer_name` 移除；
   - `Portal` 移除/别名；
   - `Message`/`Notification` 从组件改为 window 服务。
3. `docs/MIGRATION_0.8.md` 给旧→新对照表与示例。
4. 在 README / 文档首页标注 0.8 迁移入口。

### 验收标准

- [x] 旧 API → 新 API 每项都有迁移示例；
- [x] CHANGELOG 可读、无遗漏；
- [x] 文档链接有效。

### 实施记录（2026-10-25，O5.4 完成）

- `pyproject.toml` 版本升到 **0.8.0**；`CHANGELOG.md` 拆成
  `0.8.0 (2026-10-25)` 发布段 + 新的 `Unreleased`（O6/O7 用），发布段顶部
  列出全部破坏性公开面与迁移入口；
- 新增 `docs/MIGRATION_0.8.md`：
  - 破坏性变更清单（栈/管理器/窗口只读面/基类/Dialog/Message 服务/
    `Window.children`）；
  - 逐项「0.7 → 0.8」代码示例：声明式与命令式浮层、条目查询、Portal→Overlay、
    Dialog 单组件（含 `open=` 与内联）、Message/Notification/Loading/Dialog 服务、
    `OverlayComponent` 基类、Tooltip/Popover/Select/Menu/Picker；
  - 视觉组/渲染差异、迁移检查表、已知行为差异表；
- `README.md`：版本 0.8.0、顶部破坏性升级提示（链接迁移指南）、浮层特性与
  OverlayHost 章节改写、目录树删除 `content_stack.py`、文档索引改为
  `GUIDE_overlay.md`；
- `docs/GUIDE_content_stack.md` 保留为迁移重定向页（O5.1 已改）；
  `docs/GUIDE_overlay.md` 状态更新为「实现已落地」。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5411 passed, 18 skipped, 0 xfailed
```

---

# 9. Phase O6：文档与示例

## O6.1 `AGENTS.md` 重写相关章节

**优先级**：P1
**依赖**：O5.3
**建议改动面**：`AGENTS.md`、`docs/GUIDE_implementation_patterns.md` §13

### 实施步骤

1. §1 分层：`OverlayHost` 是窗口内容根；manager 私有。
2. §9 事件：命中走宿主树，冒泡走逻辑树；`logical_parent` 规则。
3. §13 浮层：删除 `_OverlayComponentBase` / `ContentStack` / `OverlayManager` 公开描述；
   改为 `layer=` / `Overlay` / `OverlayHost` / `OverlayHandle` / 服务。
4. §20 导入：`OverlayHost`/`OverlayHandle`/`OverlayPlacement` 的公开导入路径。
5. 检查清单与常见陷阱同步：禁止 `content_stack.push`、禁止 `_overlay_layer_name`、
   禁止服务单例、禁止在可复用组件内 `get_current_window().message`。

### 验收标准

- [x] `AGENTS.md` 无旧模型残留；
- [x] 新规则足以让后续 AI 不再写回旧 API；
- [x] 与 ADR 0004 / `GUIDE_overlay.md` 一致。

### 实施记录（2026-10-25，O6.1 完成）

- **§1 分层**：Window 行改为「`OverlayHost` 是唯一直接子组件；内容 `BaseLayer`
  + 有序命名层；条目元数据私有」；新增两条关键规则：一棵声明树 / 两种父链、
  z 序唯一来源。
- **§9 事件**：新增 **§9.4 树的双重身份**：布局/绘制/命中/悬停走 `parent`，
  捕获/冒泡/context/owner 级联走 `logical_parent`；barrier 命中三态、焦点遮挡、
  Tab/focus_trap、外点关闭均由宿主按 z 序处理；附事件冒泡回声明页示例。
- **§13 浮层**：整节重写为「浮层宿主（OverlayHost）与浮层组件」：
  - 13.1 目标模型（host / BaseLayer / 命名层；z 序、约束、命中、焦点、视觉组、嵌套宿主）；
  - 13.2 公开 API（`overlay_host`、`show_overlay`、`adopt/release/dispose`、
    `OverlayHandle`、`Overlay`、`OverlayComponent`、`overlays`、条目查询、四服务）；
  - 13.3 生命周期契约（惰性 adopt、release≠销毁、dispose 终态、owner 级联、窗口清理）；
  - 13.4 窗口级服务；13.5 禁止项（旧栈 API、入栈序推导 z 序、手工定位、服务单例）。
- **§8.4 核心能力表**：浮层接入改为 `layer=` / `OverlayComponent` / `Overlay` /
  `show_overlay` / 服务。
- **§20 导入源**：新增浮层公开导入清单；禁止清单加入旧栈/管理器符号。
- **检查清单 / 陷阱表**：窗口内容行改为 layer/adopt 语义，新增「浮层服务」行；
  陷阱新增「手工浮层入栈」「用入栈顺序推导 z 序」「服务当全局单例」。
- **门禁基线**：表内更新为 mypy 0（202 文件）/ pytest 5411 passed；
  文档索引改为 `GUIDE_overlay.md` + `MIGRATION_0.8.md`。

**偏差**：`docs/GUIDE_implementation_patterns.md` §13/§20 的旧模型长文
仍在——按计划由 **O6.2** 重写（其建议改动面已包含该文件）。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5411 passed, 18 skipped, 0 xfailed
```

---

## O6.2 文档：`GUIDE_overlay.md` 与渲染/事件指南

**优先级**：P1
**依赖**：O5.3
**建议改动面**：`docs/GUIDE_overlay.md`（新）、`docs/GUIDE_content_stack.md`（删除/重定向）、
`docs/GUIDE_rendering.md`、`docs/GUIDE_event.md`、`docs/GUIDE_implementation_patterns.md`、
`README.md`

### 实施步骤

1. 新 `GUIDE_overlay.md`：模型图、`layer=`、`Overlay`、`OverlayHost`、`OverlayHandle`、
   `OverlayPlacement`、服务、事件/焦点、生命周期、常见错误。
2. `GUIDE_content_stack.md` 删除或改为重定向到新指南。
3. `GUIDE_rendering.md`：视觉组 = host 层；DComp 分层/脏区说明更新。
4. `GUIDE_event.md`：命中路径 vs 冒泡路径；`local_x/local_y` 契约。
5. `README` 组件/服务清单更新。

### 验收标准

- [x] 新用户只看 `GUIDE_overlay.md` 能写对 Dialog/Popover/服务；
- [x] 旧指南无 `ContentStack` 描述；
- [x] 文档示例可运行（至少 headless）。

### 实施记录（2026-10-25，O6.2 完成）

- **`GUIDE_overlay.md` 定稿**（234 行）：
  - 模型图改为 `Window → OverlayHost → BaseLayer + 命名层`，服务单列（条目仍落层）；
  - 修正示例：`create_signal` 解包、去掉不存在的 `Panel`、`Overlay.of` 导入；
  - 层/z 序：`move_to_front` 只调层内子序，调层序用 `set_layer_order`；
    `barrier` 是条目属性（`barrier=` 可覆盖层默认），loading 服务默认不阻塞；
  - 生命周期：命令式浮层延迟销毁（退出动画），`close()` 只 release；
  - 常见错误表 + 服务作用域约定 + 迁移链接。
- **`GUIDE_content_stack.md`**：保留为迁移重定向页（O5.1 已改，指向
  `GUIDE_overlay.md` / ADR 0004 / `MIGRATION_0.8.md`）。
- **`GUIDE_rendering.md`**：唯一直接子组件 OverlayHost；绘制顺序 = BaseLayer →
  命名层；视觉组 = 每个活动命名层一个 token（层内多条目共享）；
  release 保留的隐藏层回收说明更新。
- **`GUIDE_event.md`**：新增「浮层：命中路径 vs 传播路径」：命中/布局/绘制/悬停走
  `parent`，捕获/冒泡走 `logical_parent`；焦点遮挡 / Tab / focus_trap /
  `local_x/local_y` 契约；相关文件加入 `overlay/host.py`。
- **`GUIDE_implementation_patterns.md`**：§13 重写为目标模型（OverlayComponent /
  OverlayHost / 命名层 / 生命周期契约 / 定位与 z 序 / 服务），删除旧栈描述；
  §8.4 能力表与 §20 引用同步；头部教程链接改 `GUIDE_overlay.md`。
- **`README.md`**：导入源示例去掉 `ContentStack`；浮层章节改为 `layer` 表 +
  `show_overlay`/`overlays`/`host.release`；新增全局反馈服务示例。

**验证**：docs/examples/README 中旧符号仅剩 `AGENTS.md` 禁止项与迁移/历史文档
（有意保留）；门禁 ruff 0 / mypy 0（202 文件）/ pytest 5411 passed, 18 skipped。

---

## O6.3 示例全面迁移

**优先级**：P2
**依赖**：O6.2
**建议改动面**：`examples/feedback/*`、`examples/core/demo_router_overlay_owner.py`、
`examples/form/*`、`examples/navigation/*`

### 实施步骤

1. `demo_overlay_host.py`：`layer=`、`Overlay`、服务、嵌套 host、多个浮层 z 序。
2. `demo_dialog.py`：声明式 `Dialog(layer="modal", open=...)`；保留命令式 `window.dialog`。
3. `demo_message.py` / `demo_notification.py`：改用 `window.message/notification`。
4. `demo_router_overlay_owner.py`：owner/页面级浮层用新 API。
5. Select/Menu/Picker/Tooltip/Popover 示例：去掉 `content_stack`。

### 验收标准

- [x] 所有示例 import 无旧 API；
- [x] headless 冒烟可创建窗口/组件；
- [x] 至少一个示例覆盖服务 + 组件 + 嵌套 host。

### 实施记录（2026-10-25，O6.3 完成）

- **`demo_overlay_host.py`** 扩展为完整目标模型演示：
  - 命令式 `show_overlay` + 自定义 `Component`（modal / tooltip，barrier 对比）；
  - 窗口服务 `window.message.success` / `notification.notify` / `dialog.confirm` /
    `loading.show|hide`；
  - 嵌套 `OverlayHost`（内层浮层只在内层范围命中）；
  - 声明式 `Show(when=signal, builder=lambda: Overlay(...))`（创建/销毁生命周期）；
  - 内置 Select 下拉共存 + 生命周期 close/dispose 说明。
- **`demo_dialog.py`**：删除 9 处 `add_child(dialog)`——Dialog 单组件在 `show()`
  时惰性 adopt 到 modal 层；命令式 `Dialog.info/...` 行为保留。
- **`demo_message.py` / `demo_notification.py`**：改用窗口服务
  `window.message` / `window.notification`（服务条目由宿主命名层承载，免挂树）；
  保留各类型/时长/手动关闭/批量演示。
- **`demo_router_overlay_owner.py`**：文档与注释更新为「声明即 owner / 惰性 adopt」，
  命令式 `show_overlay(owner=page)` 已是新 API。
- **其余示例**（Select/Menu/Picker/Tooltip/Popover 等）扫描无
  `content_stack` / `overlay_manager` / 旧基类引用（`router.push` 是路由 API，不相关）。
- **新增 headless 冒烟测试** `tests/example_smoke/test_demo_smoke.py`（4）：
  构造 dialog/message/notification/overlay_host 示例窗口，断言 host/children 可用，
  并清理宿主与服务（目录名避开 pytest `norecursedirs = ["examples"]`）。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5415 passed, 18 skipped（含 4 个示例冒烟）
基准:   52 指标 0 回归
```

---

## O6.4 ADR 状态 / 文档索引

**优先级**：P2
**依赖**：O6.2
**建议改动面**：`docs/adr/0002-overlay-consolidation.md`、`docs/adr/0004-overlay-order-authority.md`、
`docs/` 索引、`AGENTS.md` 文档索引

### 实施步骤

1. ADR 0004 状态改为「已采纳」，记录实施完成日期。
2. ADR 0002 标注「已被 0004 取代（历史）」。
3. 更新文档索引/README 链接。

### 验收标准

- [x] ADR 0004 状态为已采纳；
- [x] ADR 0002 有 superseded 注记；
- [x] 文档索引/README 无死链、无旧模型入口。

### 实施记录（2026-10-25，O6.4 完成）

- **ADR 0004**：状态补充「0.8.0 已实施完成（O0–O7）」与发布日期；新增实施/验证行
  （GUIDE_overlay / MIGRATION_0.8 / 行为基线测试 / 门禁 / 基准）。
- **ADR 0002**：superseded 注记补充「0.8.0 已按 ADR 0004 实施完成」。
- **新增 `docs/adr/README.md`**：ADR 0001–0004 索引（编号/标题/状态/说明）+
  当前浮层入口（GUIDE_overlay / MIGRATION_0.8 / AGENTS §13）。
- **README**：目录树补 `MIGRATION_0.8.md`、`docs/adr/README.md`；
  **AGENTS.md** 文档索引补 ADR 索引行。
- **死链检查**：脚本扫描 README/AGENTS/docs 全部本地 Markdown 链接，
  修复 `GUIDE_windows_gdi_emoji.md` 两处 `font_fallback.py` 路径
  （模块已移到 `platform/windows/`）；剩余 4 处为指南代码块中的 `](0)` 文本，
  非链接。
- **旧模型入口**：README/docs/示例 grep 无 `ContentStack` / `OverlayManager` /
  `content_stack` 等（`AGENTS.md` 禁止项与迁移/历史文档除外，属有意保留）。

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5415 passed, 18 skipped
链接:   本地死链 0（4 处 `](0)` 为代码文本误报）
```

---

# 10. Phase O7：验收与发布

## O7.1 全量门禁 / headless / DComp 回归

**优先级**：P0
**依赖**：O5–O6
**建议改动面**：无（执行与记录）

### 实施步骤

1. `uv run ruff check src tests examples`。
2. `uv run mypy src`。
3. `uv run pytest` 全量；headless 默认。
4. `uv run pytest --windows-gui`（或环境变量）真实后端 7+ 用例。
5. 记录测试数量、耗时、skip 原因。

### 验收标准

- [x] 0 错误 / 全量通过；
- [x] 无新增 `time.sleep`；
- [x] 无 skip 掩盖失败。

### 实施记录（2026-10-25，O7.1 完成）

**headless 全量门禁**（同机、Windows 10 19045 / CPython 3.8.10）：

| 门禁 | 结果 | 耗时 |
|:---|:---|:---|
| `ruff check --no-cache src tests examples` | All checks passed | 0.2s |
| `mypy src` | Success: no issues found in 202 source files | 36.8s |
| `pytest -q` | **5415 passed, 18 skipped, 0 failed** | 27.6s |

**真实 Windows 后端**（`uv run pytest --windows-gui`，DComp + 真实窗口）：

- **5422 passed, 11 skipped, 0 failed**，23.7s，退出码 0；
- 单独运行 30 个真实后端用例（`test_real_backend.py` 7 + `test_dcomp_renderer.py` 11 +
  `conformance/test_window_contract.py` 12）全部通过；
- 覆盖：真实窗口创建/销毁、DComp 分层提交与脏区、DPI、窗口契约。

**skip 归因**（headless 18）：

- 11 个真实后端 opt-in 用例（`--windows-gui` / `TINY_GUI_REAL_WINDOW_TESTS=1`）；
- 7 个平台 conformance 限制（D2D 真实 context、DPI 注入、headless 桩无法模拟
  真实表面/帧统计）——均有明确 `reason`，非失败掩盖。
在 `--windows-gui` 下剩余 11 个 skip 为 D2D/DPI 环境限制或 headless-only 契约。

**time.sleep**：全仓测试仅 6 处既有引用（characterization / tooltip / 动画测试），
本轮新增的 O5–O7 用例均使用确定性事件/帧驱动，**无新增**。

**结论**：0 错误、全量通过、无新增 sleep、skip 均有明确原因。

---

## O7.2 性能基线（含浮层专项）

**优先级**：P1
**依赖**：O7.1
**建议改动面**：`benchmarks/`

### 实施步骤

1. S1/S3/S9 对照重构前基线。
2. 新增浮层专项：100 个浮层连续开关、服务突发 100 条消息、嵌套 host 5 层、
   锚定浮层滚动跟随。
3. 记录 `perf_avg` 与内存/表面数量（如可观察）。
4. 回归 >10% 需给出原因与优化，不得直接改基线。

### 验收标准

- [x] 数字记录在案；
- [x] 无显著回归或已解释；
- [x] 浮层专项可重复运行。

### 实施记录（2026-10-25，O7.2 完成）

**新增场景**（`benchmarks/scenarios.py`）：

| 场景 | 负载 | 帧数 |
|:---|:---|:---|
| `S13_overlay_burst_100` | 一帧 adopt 100 个浮层，下一帧全部 release，循环 | 120 |
| `S14_nested_host_5` | 5 层嵌套 `OverlayHost`，内层浮层每帧 toggle | 120 |
| `S15_anchored_scroll_200` | 200 行列表每帧滚轮，锚定 popover 跟随重布局 | 120 |

**对照重构前基线**（`d2fb644:benchmarks/baseline.json`，同机 headless）：

| 指标 | 重构前 | 0.8 | Δ |
|:---|:---|:---|:---|
| S1_flat_1000 内部平均 | 3.228 ms | 3.177 ms | **-1.6%** |
| S3_layout_churn_500 内部平均 | 6.443 ms | 6.326 ms | **-1.8%** |
| S3 布局 P95 | 4.426 ms | 3.973 ms | **-10.2%** |
| S9_event_deep 内部平均 | 0.462 ms | 0.459 ms | **-0.7%** |
| S11_overlay_toggle_100 内部平均 | 0.450 ms | 0.351 ms | **-21.9%** |
| S12_message_burst_100 内部平均 | 4.246 ms | 4.292 ms | +1.1% |

- 全量 **139 指标 10% 阈值 0 回归**；浮层相关 S11 改善 19–36%，
  S12 平均 +1.1%、P99 单次尾噪（复跑消失）。
- S2_deep_20 单独运行时耗时 +1.5~5%，峰值内存 0.039→0.050 MB：
  为重构新增的每组件簿记（`logical_parent` / `layer` 等字段）与模块导入固定开销，
  绝对值 +11KB，非泄漏；全量运行不构成 >10% 回归。

**浮层专项实测**（新基线）：

| 场景 | perf avg | perf p95 | wall p95 | 峰值内存 | draw/frame |
|:---|:---|:---|:---|:---|:---|
| S13_overlay_burst_100 | 2.185 ms | 4.070 ms | 4.103 ms | 6.608 MB（100 个保留层） | 365.5 |
| S14_nested_host_5 | 0.254 ms | 0.294 ms | 0.315 ms | 0.101 MB | 60.0 |
| S15_anchored_scroll_200 | 3.063 ms | 3.401 ms | 3.441 ms | 0.108 MB | 268.5 |

**可重复运行**：

```bash
uv run python -m benchmarks.bench_headless --scenarios S13_overlay_burst_100,S14_nested_host_5,S15_anchored_scroll_200
uv run python -m benchmarks.bench_headless          # 全量并输出 results/headless_<ts>.json
uv run python -m benchmarks.compare --current <json> --threshold 0.10
```

`benchmarks/baseline.json` 已刷新为 0.8 基线（含 3 个新场景）；旧基线保存在
git 历史 `d2fb644` 以便复核。

---

## O7.3 生命周期 / 泄漏 / 路由 / 服务回归

**优先级**：P1
**依赖**：O7.1
**建议改动面**：`tests/ui/lifecycle/*`、`tests/ui/overlay/*`、`tests/ui/services/*`

### 实施步骤

1. mount → unmount → remount；adopt → release → adopt。
2. 路由切换：页面级浮层销毁、shell 级浮层保留。
3. 窗口 close：所有层/服务/定时器/动画清理。
4. 焦点/鼠标捕获/hover 在浮层出现/隐藏/重排后校正。
5. owner 级联：声明者卸载、嵌套采用、重复 dispose 幂等。
6. 服务：窗口关闭、重复 show/hide、消息队列/计时器清理。

### 验收标准

- [x] 无泄漏、无双卸载、无幽灵层；
- [x] 所有回归用例无 `time.sleep`。

### 实施记录（2026-10-25，O7.3 完成）

新增 `tests/ui/lifecycle/test_overlay_leak_regressions.py`（11，全部无 sleep）：

| 分组 | 覆盖 |
|:---|:---|
| adopt/release | release→re-adopt 复用同一层、条目数 1、层内无重复子节点；dispose 两次幂等且层清空 |
| remount | `Overlay` 包装器随页面 unmount/remount 重新 adopt，无幽灵条目 |
| 路由 | `/a`→`/b`：页面 owner 浮层销毁、实例 unmounted；shell owner 浮层保留在 tooltip 层 |
| 窗口 close | 条目 0、所有层 children 空、定时器 0、四服务 disposed |
| 重复服务调用 | loading 3 轮双 show/双 hide 计数归零；message 两条后逐条 close 清空 |
| 焦点/捕获/hover | modal 出现后内容焦点清除、鼠标捕获释放；release 后可重新聚焦；hover 被遮挡时清除 |
| owner 级联 | 嵌套 host 随声明页卸载清空；`dispose_owned_by` 重复调用幂等 |
| GC | dispose 后 Dialog 可被 `gc.collect()` 回收（weakref 为 None） |

**门禁实测**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5426 passed, 18 skipped（新增 11 个回归用例）
```

---

## O7.4 发布检查与手动 Windows 验证

**优先级**：P0
**依赖**：O7.1–O7.3
**建议改动面**：`CHANGELOG.md`、`docs/MANUAL_VERIFICATION_WINDOWS.md`

### 实施步骤

1. 版本号、CHANGELOG、迁移指南、文档索引最终检查。
2. 手动验证：DComp 分层隔离（浮层动画不重绘 base）、层移除表面释放、
   DPI 切换、窗口 resize、多显示器、Dialog 内 IME、Focus/ESC。
3. 运行全部示例（至少 overlay/dialog/message/select/menu）。
4. 更新本 TODO 全部状态与变更记录。

### 验收标准

- [x] 发布清单全部勾选；
- [x] 手动验证记录在 `MANUAL_VERIFICATION_WINDOWS.md`；
- [x] TODO 无 `[~]` / `[!]` 遗留。

### 实施记录（2026-10-25，O7.4 完成）

**发布清单**：

| 项 | 状态 |
|:---|:---|
| `pyproject.toml` / README / AGENTS 版本 | 0.8.0 ✅ |
| `CHANGELOG.md` 0.8.0 段 + `Unreleased` | ✅（含全部 breaking + O5.4/O7 记录） |
| `docs/MIGRATION_0.8.md` 旧→新对照 | ✅ |
| `docs/GUIDE_overlay.md` / ADR 0004 / ADR 索引 | ✅（本地 Markdown 链接 0 死链；4 处 `](0)` 为代码文本误报） |
| 公开 API 收敛 | ✅（旧符号 `src/`、`examples/` 0 命中；`from tiny_gui.ui import Overlay/OverlayComponent/...` 通过） |
| headless 门禁 | ruff 0 / mypy 0（202 文件）/ **5427 passed, 18 skipped** |
| 真实后端门禁 | **`pytest --windows-gui`: 5434 passed, 11 skipped**，退出码 0 |
| 性能 | 10% 阈值无系统性回归；S15 P99 单轮尾噪已连续 5 轮复核 |
| 示例 | 6 个（overlay_host/dialog/message/notification/select/menu）真实 DComp 窗口运行无崩溃 |

**手动 Windows 验证**（详见 `docs/MANUAL_VERIFICATION_WINDOWS.md` §4）：

- 自动等价：DComp 脏层局部重绘、层移除表面释放、设备丢失恢复、resize、
  `WM_DPICHANGED`、资源释放、焦点/捕获/hover、owner/服务清理；
- 真实窗口像素/截图：红底 + 蓝浮层分层合成、release 无残影、Dialog 遮罩透明度
  `(115,22,22)`、ESC 关闭且 base 恢复红色、resize 铺满新客户区、服务渲染；
- **发布阻塞修复**：真实窗口发现 Dialog 遮罩 alpha 双乘 255 导致不透明黑，
  已修复 + 回归测试（独立提交 `8cd3d30`）；
- 硬件交互残留项（跨屏 DPI 拖动、真实 IME 候选窗、真实 GPU 重置、副屏最大化）
  已记录在 MANUAL §4.3，逻辑路径均有自动化覆盖，**不构成代码阻塞**。

**最终门禁**：

```text
ruff:   All checks passed!
mypy:   Success: no issues found in 202 source files
pytest: 5427 passed, 18 skipped
--windows-gui: 5434 passed, 11 skipped（退出码 0）
基准:   S1/S3/S9/S11/S12/S13/S14 10% 阈值 0 回归；S15 尾噪 5 轮中位数复核无系统性回归
```

---

# 11. 总体验收标准

- [x] 公开 API 只有 §1.3 的内容；`ContentStack` / `OverlayManager` / `ContentEntry` /
      `_OverlayComponentBase` 不再导出；
- [x] `logical_parent` / `parent` 两套关系有测试锁定，事件/context 走逻辑、布局/命中走宿主；
- [x] z 序只有一个来源（宿主层子序），无并行 `entries`；
- [x] `layer=` 同时支持 inline 与 overlay；声明但未显示不占层；
- [x] `OverlayHandle` 的 close/dispose/to_front/to_back 行为稳定；
- [x] 服务 per-window、可注入、随窗口清理；Message/Notification/Loading/Dialog 迁移完成；
- [x] barrier / focus / outside-click / 锚定 / resize / DPI 行为不回退；
- [x] DComp 分层与脏区归因保持，headless 一致；
- [x] 文档/示例/AGENTS 全部使用新模型；
- [x] ruff / mypy / pytest 全绿，性能无显著回归。

> 验收证据索引：O0–O7 每节实施记录；`tests/ui/overlay/*`、`tests/ui/services/*`、
> `tests/ui/lifecycle/test_overlay_leak_regressions.py`、`tests/platform/*`（真实后端）、
> `docs/MANUAL_VERIFICATION_WINDOWS.md` §4（0.8 发布验证）。

---

# 12. 风险与缓解

| 风险 | 缓解 |
|:---|:---|
| 两个父指针被混用 | O1.1 用测试锁定“事件/context 走 logical、layout/hit 走 parent”；review 检查 |
| 事件路径改变导致回归 | O1.4 专项测试：页面内声明 Dialog 的冒泡/捕获/局部坐标 |
| 服务变成隐藏全局状态 | per-window + 可注入 + 禁止模块级单例；O3.1 测试 |
| 惰性 adopt 增加首次显示延迟 | 测量首帧；高频浮层可预创建/保留层 |
| DComp 表面增多 | 惰性 adopt + 隐藏层回收；O7.2 观察表面数量 |
| 迁移不彻底留下双模型 | O5.3 `grep` 清单 + 公开 API 测试；未过 O5 不发布 |
| 文档滞后 | O6 与代码同阶段完成；AGENTS 作为执行约束 |
| 性能回归 | O7.2 基线 + 专项；>10% 必须解释或优化 |
| 多窗口需求提前到来 | 本计划保持 per-window 服务/宿主；多窗口另立 ADR，不临时加全局栈 |

---

# 13. 变更记录

| 日期 | 变更 | 执行者 |
|:---|:---|:---|
| 2026-10-25 | 初始版本：基于 ADR 0004 与浮层/服务/宿主设计讨论生成；替代旧 T1–T5 TODO | — |

---

# 14. 给执行 AI 的最后提醒

- **不要一次性修完所有问题**。O0→O1 是地基，跳过会返工。
- **不要重新引入 `ContentStack` / `OverlayManager` 公开面**。它们只允许存在于 host 内部。
- **不要用 `--no-verify` 或跳过测试**。
- **不要删除未知文件或覆盖用户未提交的改动**。
- 如果任务前提与代码现状不符，标记 `[!]`，写清证据，不要强行修改。
- 如果实现方案与本文推荐不同，在任务下补充「方案偏差与理由」，并确保验收标准仍满足。
- 每个任务完成后更新本文件的状态、实测基线、偏差与遗留问题；不要只写“已完成”。
