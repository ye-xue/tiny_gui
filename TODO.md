# Tiny GUI 0.8 演示修复 TODO（E 批次）

> 生成日期：2026-10-28
> 版本：**0.8（不修改版本号，不新增里程碑）**
> 当前范围：**仅 E 批次（示例修复与演示覆盖）**。
> A/B/C 批次已完成并归档在 git / `CHANGELOG.md`，本文件不再重复。
> 用途：由开发者或 AI **按任务逐项执行**，一次只做一个任务。

---

## 0. 当前约束（执行中不得改变）

| ID | 约束 |
|:---|:---|
| **D1** | 全部改动在 **0.8** 内完成，**不升版本号**；`CHANGELOG.md` 写在 `Unreleased` 下。 |
| **D2** | E 批次不改变公开 API；示例修复与合并同步 `README.md` / `CHANGELOG.md` / `AGENTS.md`。 |
| **D3** | E12 只做第一档 10 组合并；pickers、message+notification、avatar+badge+tag 等第二档主题合并不在本轮。 |

---

## 1. 执行协议

### 1.1 基本规则

1. **一次只做一个任务**。完成、验证、更新本文件状态后再开始下一个。
2. **先补 characterization 测试，再改实现**。涉及布局、浮层生命周期、事件路径的任务必须先记录当前行为。
3. **行号会漂移**。本文件中的文件定位是初始线索，执行前用符号名 / `grep` 重新确认。
4. **不夹带无关重构**。每个任务只做本任务列出的改动。
5. **依赖方向不变**：`core < theme < platform < ui`；`ui/overlay` 不得反向依赖 `ui/feedback`。
6. **不修改版本号**：`pyproject.toml` / `uv.lock` 的版本字段保持 0.8。
7. **每个任务独立提交**。提交信息使用中文，前缀遵循仓库习惯：
   `重构：` / `测试：` / `文档：` / `修复：` / `示例：`。
8. **执行顺序**：按 §1.6 推荐顺序执行；跨任务依赖见各任务「前置」。

### 1.2 每个任务的完成定义（DoD）

- [ ] 现有相关测试通过，新增/更新的测试通过；
- [ ] `uv run ruff check src tests examples` 0 错误；
- [ ] `uv run mypy src` 0 错误（若涉及既有 override 基线，需说明未扩大）；
- [ ] `uv run pytest` 全量通过，记录当次实测数量；
- [ ] 涉及布局 / 事件 / 生命周期的任务，跑对应基准或记录性能无显著回归；
- [ ] 若涉及公开 API 变化，写入 `docs/MIGRATION_0.8.md` 与 `CHANGELOG.md`；否则在 `CHANGELOG.md` `Unreleased` 记录修复 / 示例变更；
- [ ] 本文件任务状态更新，记录实现方案 / 偏差 / 遗留问题。

### 1.3 质量门禁命令

```bash
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

发布前额外执行（本机 Windows）：

```bash
uv run pytest --windows-gui
```

### 1.4 基线（执行前先实测）

**E 批次执行前实测（2026-10-28）：**

```text
ruff:   0 错误
mypy:   0 错误（207 文件）
pytest: 5496 passed, 18 skipped（20.14s）
windows_gui: 需要 --windows-gui 或 TINY_GUI_REAL_WINDOW_TESTS=1
```

**E1 开工前复测（2026-10-28）：**

```text
ruff:   0 错误
mypy:   0 错误（207 文件）
pytest: 5496 passed, 18 skipped（19.66s）
```

**E11 验收实测（2026-10-28，E 批次收尾）：**

```text
ruff:   0 错误
mypy:   0 错误（207 文件）
pytest: 5851 passed, 18 skipped（58.01s）
pytest --windows-gui: 5858 passed, 11 skipped（57.31s）
```

执行第一个任务前必须先跑一次三条门禁，把**当次实测**写回本节；后续任务只与这次实测比较。

### 1.5 状态图例

- `[ ]` 待开始
- `[~]` 进行中
- `[x]` 已完成
- `[!]` 前提不成立 / 阻塞，需在任务下写清原因
- `[-]` 本轮不做（保留记录）

### 1.6 推荐执行顺序

```text
E1 → E2 → E3 → E4 → E5 → E6 → E7 → E8 → E12 → E9 → E10a → E10b → E10c → E11
```

依赖说明：

- **E1 最先**：Carousel 是框架崩溃，冒烟矩阵转绿的前置。
- **E7 在 E2 后**：两者改同一批演示文件，先修线程边界，再调整资源 owner 归属。
- **E12 在 E8 后、E9 前**：先完成演示修复，再做第一档合并；E9 的模块清单按合并后的 82 个演示生成。
- **E9 在 E10 前**：先把现有演示纳入冒烟，新增演示直接复用同一矩阵。
- **E11 最后**：统一文档、基线数字与验收记录。

---

## 2. E 批次范围总览

| 任务 | 条目 | 前置 | 状态 |
|:---|:---|:---|:---|
| E1 | Carousel autoplay 构造/挂载时序 | — | `[x]` |
| E2 | fetch/resource 演示线程边界 | — | `[x]` |
| E3 | overlay_host dispose 后重建 | — | `[x]` |
| E4 | 演示控制台编码（emoji print） | — | `[x]` |
| E5 | demo_index 唯一 key | — | `[x]` |
| E6 | 演示文案与实现对齐 | — | `[x]` |
| E7 | create_resource owner 示范 | E2 | `[x]` |
| E8 | 示例枚举命名统一 | — | `[x]` |
| E12 | 第一档演示合并（10 组，92 → 82） | E1–E8 | `[x]` |
| E9 | 示例冒烟矩阵 | E1–E5, E7, E12 | `[x]` |
| E10a | 浮层高级 API 演示 | E3, E9 | `[x]` |
| E10b | Dynamic / ScrollController / Scrollbar 演示 | E9 | `[x]` |
| E10c | create_root / 清理 / 自定义主题演示 | E9 | `[x]` |
| E11 | 文档同步与验收 | E1–E10c, E12 | `[x]` |

---

## 3. E 批次任务明细

> 按执行顺序排列；E12 在 E9 前执行。

### E1. Carousel autoplay 构造/挂载时序

- 状态：`[x]`
- 前置：无
- 目标：修复「已有窗口时构造 `Carousel(autoplay=True)` 崩溃」与「挂载前在无关窗口注册定时器」。
- 证据：
  - `src/tiny_gui/ui/display/carousel.py:133-134`：先 `self.autoplay = autoplay`，setter 立即 `_start_autoplay()`；`self.interval` 到下一行才赋值。
  - `carousel.py:165`：`_start_autoplay` 读取 `self._interval`。
  - `tests/ui/display/test_carousel.py`：全部在无窗口上下文构造，未覆盖 `current_window` 已存在的路径。
- 改动步骤：
  1. `__init__` 先赋值 `self.interval = interval`，再赋值 `self.autoplay = autoplay`。
  2. `_start_autoplay` 增加 `if not self._is_mounted: return`；`mount()` 继续负责首次启动。
  3. 新增回归测试：
     - `monkeypatch` `tiny_gui.ui.core.get_current_window` 返回 `_MockRoot`，构造 `Carousel(items=2, autoplay=True)`：不抛错，`timer_manager.set_interval` 未调用；
     - `c.parent = root; c.mount()` → `set_interval` 调用一次；`c.unmount()` → `kill_timer`。
  4. `CHANGELOG.md` `Unreleased` 增加「修复：Carousel 在已有窗口时构造崩溃」。
- 测试 / 验收：
  - 复现脚本 `Window(...) → Carousel(items=2, autoplay=True)` 通过；
  - `uv run pytest tests/ui/display/test_carousel.py` 全绿；
  - 全量门禁通过。
- 对外影响：仅修复时序 bug；`mount()` 启动、`unmount()` 停止的契约不变。
- 实现记录（2026-10-28）：`__init__` 调整为 `interval` 先于 `autoplay`；`_start_autoplay` 增加 `_is_mounted` 守卫；新增 `test_construct_with_active_window_does_not_start_timer`（monkeypatch `tiny_gui.ui.core.get_current_window`）。`CHANGELOG.md` 已在 `Unreleased` 记录。

---

### E2. fetch/resource 演示线程边界

- 状态：`[x]`
- 前置：无
- 目标：移除后台 fetcher 内的响应式读取，恢复 ErrorBoundary 示例的真实行为。
- 证据：
  - `examples/core/demo_fetch_app.py:82`：`if fail_mode():` 在 fetcher 内调用 Signal getter。
  - `examples/core/demo_resource.py:70`：`if flaky_mode():` 同上。
  - 后台线程触发 `reactive system is main-thread only`，控制台报 `[BACKGROUND] Task failed`，示例无法展示「数据获取成功」。
- 改动步骤：
  1. 将故障标志改为 resource 的 `source`：`create_resource(fetcher, source=fail_mode, initial="")`，fetcher 只使用入参；切换标志即触发重拉。
  2. 保留手动 refetch 的按钮：设置标志后调用 `controls.refetch()`；fetcher 内禁止读取任何 Signal / store。
  3. 检查两个文件所有 `fetch_*` 函数，确保只依赖参数、常量与纯 Python 数据。
- 测试 / 验收：
  - 将 fetcher 提取为模块级函数并单测：入参 `True` 抛 `RuntimeError`，入参 `False` 返回成功文案；测试期间不触碰响应式。
  - 交互验证：headless 下用 `window.event_loop.process_events()` 驱动回填；断言无 `[BACKGROUND] Task failed`，ErrorBoundary 显示注入异常，重试后显示成功文案。
- 前置关系：E7 复用同一批文件，先完成本任务再调整资源归属。
- 实现记录（2026-10-28）：`fetch_flaky` 提为两个演示的模块级函数，签名接收 `fail_mode` 布尔值；resource 改为 `create_resource(fetch_flaky, source=fail_mode, initial="")`，切换标志即自动重拉，按钮保留「设置标志 + `controls.refetch()`」。新增 `tests/example_smoke/test_demo_fetchers.py`（5 用例）：fetcher 在真实后台线程执行（True 抛 RuntimeError / False 返回成功文案，任何 Signal 读取都会触发主线程断言）、source 驱动的故障/恢复状态机。headless 交互验证：初始加载无 `[BACKGROUND] Task failed`、注入故障显示 fallback、重试恢复成功文案。
- 偏差：注入按钮会同时触发 source 重拉与手动 refetch（两次失败请求，token 使后者胜出），保留按 TODO 要求的手动 refetch 教学；未做去重。

---

### E3. overlay_host dispose 后重建

- 状态：`[x]`
- 前置：无
- 目标：修复「销毁当前浮层 → 再次显示」复用已 dispose 实例导致的运行时异常。
- 证据：
  - `examples/feedback/demo_overlay_host.py:131` `dispose_overlay()` 销毁 holder 中的 handle；
  - `:162` `show_tip()` 仍复用同一个 `tip` 实例；`notice` 同理。
  - 点击序列「显示非模态提示 → 销毁当前浮层 → 显示非模态提示」抛 `RuntimeError: Overlay instance was disposed`。
- 改动步骤：
  1. 增加 `_new_notice()` / `_new_tip()` 工厂；dispose 后清空 holder 并记录已销毁状态。
  2. `show_modal` / `show_tip` 在实例已 dispose 时重新创建；`close()` 路径继续复用同一实例，保留「close 复用 / dispose 终态」的教学对比。
  3. 更新状态文案与 `__main__` 说明。
- 测试 / 验收：
  - 点击序列「显示 → 销毁 → 显示」不抛错；
  - 「显示 → close → 显示」保持同一实例（可比较 `id`）；
  - 示例冒烟与点击 smoke 通过。
- 实现记录（2026-10-28）：新增 `_new_notice` / `_new_tip` 工厂与 `_overlay_for(kind)` 惰性取值；`dispose_overlay()` 销毁后清空 `holder` 中的实例引用（下次显示重建）；`close_overlay()` 路径保持实例保留。新增 `tests/example_smoke/test_demo_overlay_lifecycle.py`（2 用例，headless 点击序列 + `window.overlays` 身份断言）。文案与 `__main__` 说明同步为「dispose 终态，下次显示重建」。

---

### E4. 演示控制台编码（emoji print）

- 状态：`[x]`
- 前置：无
- 目标：让演示在默认 GBK 控制台（cp936）下不再因 `print` emoji 崩溃。
- 证据：
  - `examples/core/demo_router.py:563` 在 `create_app()` 内打印 `✅`，窗口创建前即抛 `UnicodeEncodeError`；
  - `examples/display/demo_button.py:274,289-292`、`examples/core/demo_reactive.py:52+`、`examples/core/demo_event_priority.py:54+` 同类问题。
  - `PYTHONUTF8=1` 下均可正常运行，确认是输出编码问题。
- 改动步骤：
  1. 仅替换 `print` 字面量中的 emoji 为 ASCII 标记（如 `[OK]` / `->` / `*`）；GUI `Text` 中的 emoji 保留（DirectWrite 可渲染）。
  2. 新增静态测试 `tests/example_smoke/test_demo_console_encoding.py`：AST 扫描全部 demo 的 `print` 字符串（含 f-string 常量段），`encode("gbk")` 失败即失败，报告文件:行。
  3. 用 `PYTHONIOENCODING=gbk` 运行 4 个演示验证。
- 测试 / 验收：
  - `PYTHONIOENCODING=gbk uv run python examples/core/demo_reactive.py --no-gui` 等 4 个演示通过；
  - 静态编码测试通过。
- 备注：不做全局 `sys.stdout.reconfigure`，避免改变用户终端编码。
- 实现记录（2026-10-28）：AST 扫描确认 4 个文件违规（demo_router / demo_button / demo_reactive / demo_event_priority）；`✅`→`[OK]`、`✓`→`[x]`、优先级图例改为 `[!]/[H]/[N]/[L]/[I]`、`🎨/🎯`→`->`、`•`→`*`。运行时另发现两类非字面量来源：demo_reactive 打印 GUI 文本中的 `⭐`（改为控制台用 `*` 替代，GUI 保留 emoji）、demo_event_priority 把 emoji 放在 `post_event` 日志字符串中（改为 `[L]/[N]/[H]/[!]/[I]`）。新增 `tests/example_smoke/test_demo_console_encoding.py`（103 个示例文件参数化，AST 扫 print 实参/关键字中的全部字符串常量）。
- 验证：`PYTHONIOENCODING=gbk` 下 `demo_reactive --no-gui`、`demo_event_priority` 退出码 0；`demo_router` / `demo_button` 打印段无编码错误（GUI 阶段超时中止）。

---

### E5. demo_index 唯一 key

- 状态：`[x]`
- 前置：无
- 目标：修复演示中可生成重复列表值、触发 `For` 重复 key 警告并丢行的问题。
- 证据：
  - `examples/control_flow/demo_index.py:24-27` `update_first` 固定写入 `"★ 更新"`；
  - `:93` `For(each=items, builder=build_for_row)` 使用默认 key；
  - 点击序列「修改第一项 → 左移一位 → 修改第一项」后出现两个相同值，`For` 警告并少渲染一行。
- 改动步骤：
  1. `update_first` 使用递增计数生成唯一值（如 `"★ 更新 #n"`）。
  2. 文案说明 `For` 默认 key 的唯一性要求。
- 测试 / 验收：
  - 上述点击序列后无 `重复 key` 警告，行数保持 4；
  - 点击 smoke 通过。
- 实现记录（2026-10-28）：`update_seq` 计数生成 `★ 更新 #n`；面板提示新增「For 默认以列表值作 key」说明，`__main__` 增加第 3 条演示说明。新增 `tests/example_smoke/test_demo_index_keys.py`：headless 点击「修改第一项 → 左移一位 → 修改第一项」，断言无 `重复 key` 警告、Index/For 各 4 行、含「★ 更新」的文本 4 条。

---

### E6. 演示文案与实现对齐

- 状态：`[x]`
- 前置：无
- 目标：消除演示中「声称演示某个 API，但实际未使用」和过期文案。
- 证据：
  - `examples/layouts/demo_responsive.py:8,275,336,405` 声称演示 `MediaQuery.of()`，实际只手工构造 `MediaQueryData(width)`；
  - `examples/display/demo_button.py:278` 仍写「SizedBox + font_size / padding_x」，实际已改为 `size` 档位；
  - `examples/feedback/demo_message.py:234` 写 `close(msg_id)`，实际 API 是 `close_message`。
- 改动步骤：
  1. `MediaQueryPanel` 在 `on_mount` / `on_window_resize` 调用 `MediaQuery.of(self)` 更新尺寸与断点标签；如仍需 `MediaQueryData` 独立判断，明确标注其用途。
  2. 修正 demo_button / demo_message 的 `__main__` 文案。
  3. 对本次审查涉及的演示做一次「文案 API vs 实际调用」grep 对照。
- 测试 / 验收：缩放/点击时标签更新；文案与代码一致；示例冒烟通过。
- 实现记录（2026-10-28）：`MediaQueryPanel.on_mount` / `on_window_resize` 经 `_sync_from_media_query` 调用 `MediaQuery.of(self)`，标签改为「设备类型 + MediaQuery 尺寸」两条；窗口级 `on_resize` 保留 `MediaQueryData(new_w, new_h)` 并注释「回调无组件上下文」。框架侧 `Window._notify_resize` 调整为先更新 `_media_query_data` 再回调（否则 resize 钩子内 `of()` 读到旧尺寸）。`demo_button` 第 2 条文案改为 size 档位；`demo_message` 第 6 条与面板文案改为 `close_message`。grep 对照：`close(msg_id)` / `MediaQuery` 提及点均已与实现一致。
- 测试：新增 `tests/ui/test_media_query.py::TestResizeNotifyOrdering`（钩子内 `MediaQuery.of` 为新尺寸）与 `tests/example_smoke/test_demo_responsive_media_query.py`（900×900 Tablet → 500×700 Mobile → 1300×800 Large Desktop）。

---

### E7. create_resource owner 示范

- 状态：`[x]`
- 前置：E2
- 目标：演示正确的 resource 所有权，消除 `[RESOURCE] ... 无 owner` 警告。
- 证据：
  - `demo_fetch_app` / `demo_resource` 在窗口工厂中直接 `create_resource`，运行时报 4 条无 owner 警告；
  - `AGENTS.md` §21.5：resource 随创建时 owner 自动 dispose；无 owner 需显式 `controls.dispose()`。
- 改动步骤：
  1. 将资源创建移入有 owner 的上下文：根组件 `on_mount` 内创建，或 `create_root` + 显式 dispose。
  2. 推荐新增轻量 `ResourceHost(Column)`：`on_mount` 创建 resource/controls，再组装 UI；避免重建时重复创建。
  3. 保持 `Suspense` / `ErrorBoundary` 的演示结构不变，仅调整资源创建位置。
- 测试 / 验收：
  - 构造两个演示时无 `[RESOURCE]` 无 owner 警告；
  - unmount 后 `resource.disposed is True`（测试探针）；
  - 交互行为与 E2 修复后一致。
- 备注：若 `on_mount` 中动态 `add_child`，依赖框架的「已挂载父组件自动挂载新子组件」契约（§13.3）。
- 实现记录（2026-10-28）：两个演示各新增 `ResourceHost(Column)`：`on_mount` 内创建 resource 并 `_build()` 组装 UI（`_built` 守卫避免重复创建），资源引用挂 `host.todos` / `host.detail` 供演示与测试读取；`demo_fetch_app.app()` 返回 `ResourceHost(spacing=8)`（`render` 仍是 Window 先建、组件后挂载，资源在挂载时创建），`demo_resource.create_demo_window()` 改为挂 `ListView(child=ResourceHost())`。ErrorBoundary 子树内的 flaky resource 原本就随边界 owner 创建，结构不变。
- 测试：新增 `tests/example_smoke/test_demo_resource_owner.py`（两个演示参数化）：caplog 无 `无 owner` 警告、卸载后 `todos.disposed` / `detail.disposed` 为 True；headless 交互回归（初始成功 → 注入故障 → 重试恢复）与 E2 一致。

---

### E8. 示例统一 0.8 枚举命名

- 状态：`[x]`
- 前置：无
- 目标：示例不再教学 0.8 收敛前的别名。
- 证据：
  - 6 个文件仍用 `MessageType` / `DialogType` / `TooltipPosition` / `PopoverPosition`：
    `demo_router_overlay_owner.py`、`demo_dialog.py`、`demo_message.py`、`demo_notification.py`、`demo_popover.py`、`demo_tooltip.py`。
  - 别名仍存在于 `ui/enums.py`（框架保留兼容），不会报错，但与「新代码用 `ComponentType` / `OverlaySide`」不一致。
- 改动步骤：
  1. `MessageType` / `DialogType` → `ComponentType`；`TooltipPosition` / `PopoverPosition` → `OverlaySide`。
  2. 更新导入路径与类型注解。
- 测试 / 验收：
  - `rg "MessageType|DialogType|TooltipPosition|PopoverPosition" examples` 无结果；
  - 框架别名保留，测试不变；示例冒烟通过。
- 实现记录（2026-10-28）：6 个文件按映射替换（`MessageType` / `DialogType` → `ComponentType`，`TooltipPosition` / `PopoverPosition` → `OverlaySide`），导入行同步；`rg` 无残留，`tests/example_smoke` + `tests/ui/feedback` 366 用例通过，框架别名与测试未改动。

---

### E12. 第一档演示合并（10 组，92 → 82）

- 状态：`[x]`
- 前置：E1–E8
- 执行位置：E8 之后、E9 之前（E9 的模块清单按本任务完成后的 82 个演示生成）
- 目标：合并「别名 / 子集 / 共享基座」型重复演示，保留全部独有章节，不降低功能覆盖。
- 合并清单：

| # | 合并组 | 动作 | 需迁移的独有内容 |
|:---|:---|:---|:---|
| 1 | `demo_center.py` → `demo_align.py` | 删除 center | Center 基础、Row/Column 混合使用 |
| 2 | `demo_spacer.py` → `demo_flexible.py` | 删除 spacer | `Spacer(min_size=...)` 章节 |
| 3 | `demo_padding.py` → `demo_container.py` | 删除 padding | 四边分别设置、嵌套 padding |
| 4 | `demo_sized_box.py` → `demo_container.py` | 删除 sized_box | 作为间距、约束 Button、仅固定单边 |
| 5 | `demo_table.py` → `demo_virtual_table.py` | 删除 table | 作为「入门」章节置顶 |
| 6 | `demo_scrollbar.py` → `demo_list_view.py` | 删除 scrollbar | 五种模式对比、水平模式、交互指南 |
| 7 | `demo_visible.py` → `demo_show.py` | 删除 visible | `keep_alive` 状态保留对比、选择指南 |
| 8 | `demo_modal.py` → `demo_dialog.py` | 删除 modal | `Modal` 组件直用、`mask_opacity` |
| 9 | `demo_resource.py` → `demo_fetch_app.py` | 删除 resource | toggle/add 任务章节（若 fetch_app 缺失） |
| 10 | `demo_tooltip.py` + `demo_popover.py` → 新 `demo_anchored_bubble.py` | 两文件合为一 | 四方向、hover/click 触发、手动模式、类型样式 |

- 改动步骤：
  1. 按上表逐个合并：先把独有章节迁移到宿主演示，确认章节编号与目录文案连续，再删除旧文件。
  2. `demo_anchored_bubble.py` 新建 `create_demo_window()`，按「Tooltip / Popover」两节组织；保留两者 API 差异与共享基座说明。
  3. 合并后的宿主演示更新标题、`__main__` 说明与 `print` 文案；`print` 字面量遵守 E4 的 GBK 可编码约束。
  4. 更新文档引用：
     - `README.md:76` `demo_resource.py` → `demo_fetch_app.py`；
     - `README.md:127` 删除 `demo_visible.py`（Visible 已并入 `Show(keep_alive=True)`，`control_flow` 行已有 `demo_show.py`）；
     - `docs/GUIDE_solid_style.md:481` `demo_resource.py` → `demo_fetch_app.py`。
  5. 用 `rg` 检查已删除文件名在 `README.md` / `docs/` / `tests/` / `examples/` 中无残留引用。
- 测试 / 验收：
  - `examples/` 下 `demo_*.py` 数量为 82（净删除 10 个）；
  - 10 组合并的独有章节均可在宿主演示中找到；
  - `rg "demo_center|demo_spacer|demo_padding|demo_sized_box|demo_table|demo_scrollbar|demo_visible|demo_modal|demo_resource|demo_tooltip|demo_popover" README.md docs tests examples` 仅允许命中 E12 自身的记录文本；
  - `uv run ruff check src tests examples`、`uv run mypy src`、`uv run pytest` 全绿。
- 提交：独立提交 `示例：合并第一档演示（92→82）`。
- 备注：本任务只做第一档 10 组；pickers、message+notification、avatar+badge+tag 等第二档主题合并留在 §6「本轮不做」。
- 实现记录（2026-10-28）：
  - 9 个宿主扩章：`demo_align`（Center 基础/多组件/Row 混用）、`demo_flexible`（Spacer Column 用法 + min_size）、`demo_container`（四边 padding、嵌套 Padding、SizedBox 入门章）、`demo_virtual_table`（Table 入门四小节置顶，原 1–11 顺延为 2–12）、`demo_list_view`（五种模式对比、水平模式、交互指南）、`demo_show`（keep_alive 用 Input 内部状态对比、Visible 等价说明与选择指南）、`demo_dialog`（Modal 直用 + mask_opacity 0.2/0.8）、`demo_fetch_app`（切换/全部完成/添加任务）、新建 `demo_anchored_bubble`（Tooltip 4 章 + Popover 3 章）。
  - 删除 11 个旧文件、新建 1 个，`examples/demo_*.py` 92 → 82。
  - 测试同步：`test_demo_resource_owner.py` / `test_demo_fetchers.py` 移除 `demo_resource` 引用，仅保留 `demo_fetch_app`。
  - 文档同步：`README.md`（resource 路径、effects/control_flow 示例行）、`docs/GUIDE_solid_style.md` resource 行。
  - 实测：`ruff` 0、`mypy src` 0（207 文件）、`pytest` 5599 passed / 18 skipped；验收 `rg` 无残留。

---

### E9. 示例冒烟矩阵

- 状态：`[x]`
- 前置：E1–E5、E7、E12
- 目标：把「演示可导入、可构建、可点击」纳入 CI，防止本次同类问题回归。
- 现状证据：
  - `tests/example_smoke/test_demo_smoke.py:9` 仅 4 个 feedback 演示；
  - `pyproject.toml:40` `norecursedirs` 排除 `examples`，其余演示不在 pytest 中。
- 改动步骤：
  1. **E9a 导入矩阵**：显式列出 E12 合并后的 82 个模块，参数化 `import`；平台演示也纳入（只 import）。
  2. **E9b 构建矩阵**：覆盖 75 个窗口型演示：
     - 66 个已有 `create_demo_window` / `create_app`（含 E12 合并后的宿主演示与新 `demo_anchored_bubble`）；
     - 5 个 `main()` 型重构出工厂（`demo_animation_declarative` / `demo_animation_explicit` / `demo_lifecycle` / `demo_router_declarative` / `demo_router_overlay_owner`）；
     - 3 个 `app()` 型补 `create_demo_window()` 包装（`demo_context` / `demo_fetch_app` / `demo_todo_app`）；
     - `demo_timer_api` 补 `create_demo_window()`。
     每例：`HeadlessRunner.setup()` → 2 帧 → `window.event_loop.process_events()` → `teardown()` → `overlay_host.clear()` → `unmount()`。
  3. **E9c 点击 smoke（可选标记 `demo_click_smoke`）**：每次点击前重新枚举按钮（避免持有过期行引用），每按钮一次；捕获未捕获异常与 `logger.error`；平台演示排除。
  4. 运行预算：实测 `uv run pytest tests/example_smoke -q`；若构建矩阵超过 30s，拆 marker 并在 CI 单独执行。
- 测试 / 验收：
  - 82 个导入 + 75 个窗口构建全绿；
  - 无跨用例窗口 / 定时器 / 浮层泄漏（沿用 `_reset_global_state`）；
  - 记录当次耗时与 pytest 总数。
- 实现记录（2026-10-28）：
  - 清单：`tests/example_smoke/demo_manifest.py` 显式列出 82 个模块，分类为 `WINDOW_DEMOS`（76）/ `CONSOLE_DEMOS`（2）/ `PLATFORM_DEMOS`（4）；`test_demo_imports.py` 用磁盘扫描校验清单与 `examples/**/demo_*.py` 一一对应，新增演示漏登记会直接失败。
  - 构建矩阵：`test_demo_build.py` 76 个窗口型演示逐个 `HeadlessRunner.setup()` → 2 帧 → `process_events()` → teardown → `overlay_host.clear()` → `unmount()`，断言无遗留浮层、`timer_manager` 计时器为 0、构建期间无非 BACKGROUND 错误日志。
  - 点击 smoke：`test_demo_clicks.py`（`demo_click_smoke` 标记，已在 `pyproject.toml` 注册）对 75 个演示（排除 `demo_shortcuts`：按钮打开真实系统文件对话框，headless 下阻塞）逐按钮**重建窗口后点击一次**；视口按按钮最大右下边界放大（上限 4200），折叠区外按钮也可点击；过滤异步 `[BACKGROUND]` 日志（demo_background / demo_badge 刻意演示失败，跨用例泄漏）。
  - 演示工厂补齐：5 个 `main()` 型抽出 `create_demo_window()`；`demo_context` / `demo_fetch_app` / `demo_todo_app` 增 `create_demo_window()`（先建 Window 再调 `app()`）；`demo_reactive.demo_window()` 拆出 `create_demo_window()`；`demo_timer_api` 补工厂并保存/取消一次性定时器 id（原先卸载后残留 1 个定时器）。
  - 数字差异：TODO 原写 75 个窗口型演示，实际为 76（`demo_reactive` 的 `demo_window` 也构造窗口，已纳入）；82 - 4 平台 - 2 控制台 = 76。
  - 实测：`tests/example_smoke` 340 passed（13.65s），其中点击 smoke 75 passed（10.92s）；全量 pytest 5834 passed / 18 skipped（2026-10-28）。
  - 隔离：新增 `tests/example_smoke/conftest.py` 自动恢复全局主题（点击 demo_router / demo_complete 的主题开关会切换 `theme_manager`）。
  - 说明：点击 smoke 发现 `demo_store` 在「添加任务 → 切换第一个 → 删除已完成」后，被 `For` 复用的行闭包仍持有已失效 store 子代理；本轮采用「每按钮全新窗口」规避跨点击状态污染，未修改 `For` 复用语义（改动会破坏既有 `test_for_store` 的行复用契约，另立任务评估）。

---

### E10a. 浮层高级 API 演示

- 状态：`[x]`
- 前置：E3、E9
- 目标：补齐 demo_overlay_host 未覆盖的公开浮层能力。
- 内容：
  1. `window.show_overlay(..., placement=OverlayPlacement(...))` 锚定浮层（翻转 / 夹取）；
  2. `dismiss_on_outside_click=True`；
  3. `handle.to_front()` / `handle.to_back()` 的 z 序变化；
  4. `handle.close()`（release，保留实例）与 `handle.dispose()`（终态）对比。
- 验收：点击路径无异常；可观察到 z 序与外部点击差异；README 示例表由 E11 更新。
- 实现记录（2026-10-28）：`demo_overlay_host` 新增第 6 节「锚定浮层 / 外部点击关闭 / 层内 z 序」：A/B 两块面板锚定同一按钮并以偏移叠加；「切换锚定方向」四方向循环（重入 adopt 只更新 placement，不产生第二个条目）；`to_front` / `to_back` 调整同层子序；两块面板均 `dismiss_on_outside_click=True`（外点自顶向下逐个关闭）。`__main__` 说明同步。对比教学沿用第 1/3 节的 close（复用）vs dispose（终态）。
- 测试：新增 `tests/example_smoke/test_demo_overlay_advanced.py`（3 用例）：四方向切换后仍在窗口内且只有 1 个条目；to_back/to_front 改变 `window.overlays` 顺序；两次外点后所有面板 `visible=False`。点击 smoke 覆盖新增按钮，无错误日志。

---

### E10b. Dynamic / ScrollController / Scrollbar 演示

- 状态：`[x]`
- 前置：E9
- 目标：补齐三个无演示的公开能力。
- 内容：
  1. 新增 `examples/control_flow/demo_dynamic.py`：`Dynamic(component=..., props=...)` 按信号切换组件类；
  2. 扩展 `examples/layouts/demo_list_view.py` 或新增 `demo_scroll_controller.py`：`ScrollController.jump_to` / `animate_to` / `on_scroll`；
  3. 扩展 E12 合并后的 `examples/layouts/demo_list_view.py`（原 scrollbar 章节）：`ListView(scrollbar_mode="never")` + 独立 `Scrollbar` 手动同步 `scroll_offset` / `max_scroll` / `viewport_size` / `content_size`。
- 验收：演示构建/渲染通过；按钮触发后偏移变化；README 示例表由 E11 更新。
- 实现记录（2026-10-28）：
  - 新增 `demo_dynamic.py`：`CardView` / `NoticeView` / `CounterView` 三个组件类共用 `props={"title": ...}`；四个按钮切换（含 `component=None` 隐藏）；计数视图内部 signal 在切走时随子树销毁，切回归零。
  - `demo_list_view.py` 新增第 9 节 ScrollController（`jump_to(0/200)`、`animate_to(360)`、`scroll_to_end()`，`on_scroll` 回调更新状态文本）与第 10 节独立 Scrollbar（`scrollbar_mode="never"` + `Scrollbar(mode="always")`；手动同步四个状态；`ScrollController.on_scroll` 覆盖程序化滚动，`EventType.SCROLL` 事件覆盖滚轮，`Scrollbar.on_scroll` 覆盖拖拽）。模块 docstring 与 `__main__` 清单同步为 1–10。
  - 清单同步：`demo_manifest.py` 增至 83 个模块 / 77 个窗口型演示；新演示自动进入导入、构建与点击矩阵。
  - 测试：新增 `tests/example_smoke/test_demo_dynamic.py`（2 用例：类切换重建 / 隐藏 / 状态重置）与 `test_demo_scroll.py`（2 用例：jump/scroll_to_end/on_scroll；独立滚动条按钮与滚轮同步）。`tests/example_smoke` 351 passed（17.60s）。
  - 说明：`ScrollController.animate_to` 当前实现等价于 `jump_to`（无插值）；演示按 API 命名展示，未在示例中声称有动画插值。

---

### E10c. create_root / 清理 / 自定义主题演示

- 状态：`[x]`
- 前置：E9
- 目标：补齐生命周期工具与主题定制的演示。
- 内容：
  1. 扩展 `examples/core/demo_lifecycle.py`（或 `demo_reactive.py`）：`create_root` + `on_cleanup`，打印清理顺序，结束时 `dispose_root()`；
  2. 新增 `examples/core/demo_theme.py`：`SeedTokens` → `Theme(seeds)` → `theme_manager.register` → `set_theme`，演示 `overrides` 覆盖 token，再切回内置主题。
- 验收：`on_cleanup` 在 dispose 时触发一次；主题切换触发整窗重布局/重绘；演示自身颜色走 token；冒烟通过。
- 实现记录（2026-10-28）：
  - `demo_lifecycle.py` 新增 `RootScopePanel`：`on_mount` 中 `create_root` 创建 effect 与两级 `on_cleanup`；「更新全局 count」触发 effect 重跑（重跑前打印 effect 清理）；「dispose_root()」打印清理顺序（effect 清理 → root 清理）并把状态文案改为已销毁；`on_unmount` 兜底 dispose（幂等）。
  - 新增 `demo_theme.py`：三个按钮（内置 light / 内置 dark / 自定义主题）；自定义主题用 `SeedTokens(name="demo-ocean", ...)` 设置主色/成功/警告/错误/信息/背景/圆角种子，`overrides={"bg_container": "#F1F5F9", "border_radius_sm": 8}`；应用后显示 `primary` / `border_radius` / `bg_container` 实际值；再切回内置主题。演示自身不缓存主题值，按钮/文字颜色均随当前主题渲染。
  - 清单同步：`demo_manifest.py` 增至 84 个模块 / 78 个窗口型演示；新演示自动进入导入、构建与点击矩阵。
  - 测试：新增 `tests/example_smoke/test_demo_root_cleanup.py`（dispose 顺序、dispose 后 effect 停止、卸载不重复清理）与 `test_demo_theme.py`（自定义主题注册 / overrides / 切回 light）。`tests/example_smoke` 357 passed（17.77s）。

---

### E11. 文档同步与验收

- 状态：`[x]`
- 前置：E1–E10c、E12
- 目标：把 E 批次结果写回文档并完成验收。
- 改动步骤：
  1. `README.md` 示例表：加入 E10 新增/扩展演示（Dynamic / 主题 / ScrollController / 浮层 placement）。
  2. `CHANGELOG.md` `Unreleased`：新增「修复：Carousel 时序」「示例：演示修复与新增」「测试：示例冒烟矩阵」。
  3. `AGENTS.md`：基线数字更新为当次实测；说明示例冒烟已纳入 pytest；如演示规则有新增，补入检查清单。
  4. 更新 §4 验收清单、§5 偏差记录、§7 状态汇总。
- 验收：
  - §4 新增的示例条目全部勾选；
  - E 批次全部 `[x]` 或 `[-]`；
  - `ruff` / `mypy` / `pytest` 全绿并记录实测数量；
  - `uv run pytest --windows-gui` 通过（真实后端）。
- 实现记录（2026-10-28）：
  - README：运行示例块新增 `demo_dynamic` / `demo_theme` / `demo_list_view`（ScrollController + 独立 Scrollbar）/ `demo_overlay_host`（placement）；目录索引补充主题与 Dynamic。
  - CHANGELOG：`Unreleased` 新增 `### 测试` 段（示例冒烟矩阵），示例段补齐 E10a–E10c；修复段已有 Carousel（E1）。
  - AGENTS：基线更新为 ruff 0 / mypy 0（207 文件）/ pytest 5851 passed, 18 skipped；新增「示例冒烟（E9 起纳入 pytest）」规则块与检查清单行；校验日期更新为 2026-10-28。
  - TODO：§4 全部勾选；§5 补充 E9（窗口数、For 失效代理、demo_shortcuts、主题隔离）与 E10b（animate_to 无插值）偏差；§7 更新为 14/14。
  - 残留检查：`rg "demo_center|demo_spacer|demo_padding|demo_sized_box|demo_table|demo_scrollbar|demo_visible|demo_modal|demo_resource|demo_tooltip|demo_popover" README.md docs tests examples` 无结果；`find examples -name "demo_*.py"` = 84。

---

## 4. E 批次验收清单

全部 E 任务完成后逐项确认（2026-10-28 验收）：

- [x] Carousel「已有窗口时构造」回归测试通过；`mount()` 前不注册定时器。
- [x] fetch/resource 演示无 `[BACKGROUND] Task failed`；ErrorBoundary 可展示注入异常并重试成功。
- [x] overlay_host「显示 → 销毁 → 显示」不抛错；close 路径仍复用同一实例。
- [x] 4 个演示可在 `PYTHONIOENCODING=gbk` 下运行；`print` 字面量全部 GBK 可编码。
- [x] demo_index 的重复 key 点击序列无警告、行数保持 4。
- [x] demo_responsive / demo_button / demo_message 的文案与实现一致。
- [x] 示例冒烟日志无 `[RESOURCE] ... 无 owner` 与 `[BACKGROUND] Task failed`（构建矩阵断言无错误日志；点击 smoke 过滤异步 `[BACKGROUND]` 记录）。
- [x] `rg "MessageType|DialogType|TooltipPosition|PopoverPosition" examples` 无结果。
- [x] E12 后 82 个 demo 模块全部导入、75 个窗口型演示 headless 构建通过；E10 新增演示纳入同一矩阵（E10 后为 84 个模块 / 78 个窗口型演示）。
- [x] E12 合并后无已删除演示文件的残留引用（README / docs / tests / examples）。
- [x] 第一档合并的 10 组均保留原独有章节（Center / Spacer min_size / mask_opacity 等）。
- [x] README 示例表覆盖 E 批次新增演示（Dynamic / 主题 / 滚动 / 浮层 placement）。
- [x] CHANGELOG `Unreleased` 记录 Carousel 修复、示例修复与冒烟矩阵。
- [x] `ruff` / `mypy` / `pytest` 全绿并记录实测数量：ruff 0、mypy 0（207 文件）、pytest 5851 passed / 18 skipped（58.01s）。
- [x] `uv run pytest --windows-gui` 通过（5858 passed, 11 skipped, 57.31s）。
- [x] 本文件所有任务状态为 `[x]` 或 `[-]`，偏差记录已填写。

---

## 5. 偏差记录（E 批次，执行中填写）

| 日期 | 任务 | 偏差 / 原因 | 处理 |
|:---|:---|:---|:---|
| 2026-10-28 | E2 | 注入故障按钮同时触发 source 重拉与手动 refetch，产生两次失败请求与两条 `[BACKGROUND] Task failed` 日志 | 保留手动 refetch 教学（TODO 要求），token 语义下后者胜出；未做去重 |
| 2026-10-28 | E4 | 全量 pytest 出现 `tests/platform/test_windows_platform_features.py` 剪贴板用例间歇失败（每次不同用例；`tests/platform` 单独重复 3 次全绿） | 判定为本机剪贴板被外部进程占用导致的环境抖动，与本次改动无关；最终全量复跑通过（5607 passed / 18 skipped） |
| 2026-10-28 | E6 | 为让 `MediaQuery.of()` 在 `on_window_resize` 中读到本次新尺寸，调整 `Window._notify_resize` 内部顺序（先同步 `MediaQueryData` 再回调） | 属内部顺序修正，公开 API 不变；新增排序契约测试 |
| 2026-10-28 | E9 | 窗口型演示实际为 76 个（TODO 写 75）：`demo_reactive` 的 `demo_window()` 也构造窗口 | 纳入构建矩阵；82 - 4 平台 - 2 控制台 = 76 |
| 2026-10-28 | E9 | 点击 smoke 发现 `demo_store` 在结构性删除后，`For` 复用的行闭包仍持有已失效 store 子代理（再次点击该行按钮抛「子代理已失效」） | 本轮改为「每个按钮重建窗口后点击一次」规避跨点击状态污染；`For` 复用语义涉及既有 `test_for_store` 契约（选中行状态保留），未在本批次修改，另立任务评估 |
| 2026-10-28 | E9 | `demo_shortcuts` 按钮直接打开真实系统文件对话框，headless 下阻塞 | 只做构建矩阵，点击 smoke 排除（`CLICK_EXCLUDED_DEMOS`） |
| 2026-10-28 | E9 | 点击 `demo_router` / `demo_complete` 的主题开关会改全局 `theme_manager`，污染后续用例 | 新增 `tests/example_smoke/conftest.py` 用例后恢复原主题 |
| 2026-10-28 | E10b | `ScrollController.animate_to` 当前实现等价 `jump_to`（无插值） | 演示按 API 命名展示，未声称有动画插值；如需平滑滚动另立任务 |

---

## 6. 本轮不做（明确记录）

| 条目 | 原因 |
|:---|:---|
| 平台演示自动化 | `demo_rendering` / `demo_window` / `demo_frameless` / `demo_system` 需真实桌面；保留 `--windows-gui` 手工验证。 |
| 清理 GUI 文本中的 emoji | DirectWrite 可渲染；E4 只清理 `print` 字面量，避免 GBK 控制台崩溃。 |
| 删除枚举别名 | 框架保留兼容别名；E8 只改示例调用点。 |
| 第二档主题合并 | pickers / message+notification / avatar+badge+tag 等会牺牲单组件可发现性；E12 只做第一档 10 组。 |

---

## 7. 任务状态汇总（执行时更新）

| 批次 | 任务数 | 已完成 | 阻塞 |
|:---|:---|:---|:---|
| E | 14（E1–E9、E10a–E10c、E11、E12） | 14 | 0 |
