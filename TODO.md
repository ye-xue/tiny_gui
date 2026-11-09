# tiny_gui 多窗口后续任务计划

> 状态：多窗口主链路已完成（App 运行时、循环所有权、组件树归属、退出策略、应用级托盘、资源释放、Phase 6.1–6.4 加固）。
> 本文只跟踪 2026-11-09 功能复审发现的剩余缺口；已完成内容不再展开。
> 依据：ADR 0007、AGENTS.md §24、App/Window 实际代码与测试对照。

## 0. 执行约定

- 每项完成后必须通过：`uv run ruff check src tests examples`、`uv run mypy src`、`uv run pytest`。
- 真实后端用例：`uv run pytest --windows-gui <file>`。
- 标记「需决策」的项目先确认方案，再实施。
- 建议顺序：1.1 → 1.2 → 1.3 → 2.1（决策后）→ 3.1/3.2 → 4.1–4.4。

---

## 1. 真实功能缺口（P1）

### 1.1 应用托盘无法恢复最小化窗口

- [ ] `App._activate_window()` 在 `show()`/`focus()` 前对最小化窗口调用 `restore()`，或统一走「恢复 → 显示 → 聚焦」流程。
- 现状：`ShowWindow(SW_SHOW)` 不会恢复最小化状态（已用真实 Win32 验证 `is_minimized()` 仍为 True）。
- 位置：`src/tiny_gui/ui/application.py:355`
- 验收：
  - headless：fake 平台窗口记录 `restore/show/focus` 调用顺序；最小化窗口激活时先 `restore`。
  - 真实后端：`minimize()` → 托盘激活 → `is_minimized() is False` 且窗口可见。

### 1.2 active window 关闭时按 MRU 回退

- [ ] App 维护 MRU 顺序（窗口获得焦点时更新；注册/注销时清理），关闭 active window 时选择 MRU 中下一个存活窗口，而不是 `_windows[-1]`（最后注册窗口）。
- 位置：`src/tiny_gui/ui/application.py:155`（`_unregister`）、`_set_active_window`
- 验收：
  - 三窗口 A/B/C，焦点 B，关闭 B 后 `app.active_window is A`。
  - 关闭非 active 窗口不改变 active。
  - 全部关闭后 active 为 `None`，`get_active_window()` 同步。
  - 新增 `test_active_window_uses_mru_after_close`。

### 1.3 App shutdown 后 API 守卫

- [ ] `App.create_window()` / `App.attach_window()` / `App.bind_tray()` 在 `_shutdown_done` 时抛 `RuntimeError`；错误信息明确提示 App 已关闭。
- 现状：shutdown 后仍可创建/登记窗口；`open=True` 会得到“窗口已显示但消息循环已停止”的僵尸窗口，直到 `app.run()` 才报错。
- 位置：`src/tiny_gui/ui/application.py:107`、`:117`、`:276`
- 验收：
  - shutdown 后三个入口均 `pytest.raises(RuntimeError)`。
  - 正常生命周期内行为不变。
  - 新增 `test_app_rejects_api_after_shutdown`。

---

## 2. 约束未落地（P1，需决策）

### 2.1 单活动 App 约束

- [ ] 决策并落地「一个进程/线程只允许一个活动 App」：
  - 方案 A（强制）：构造第二个未 shutdown 的 `App` 抛 `RuntimeError`，更新测试与文档。
  - 方案 B（软约束）：保留 warning，并在 README / AGENTS / MIGRATION 明确「不支持多 App 并存」及其风险。
- 现状：`App.__init__` 只打印 warning（`application.py:68`）。多 App 并存会导致：
  - `run_in_background` 默认投递到「最后创建」的 App 的 loop；
  - 任一个 App 退出时 `shutdown_system()` 释放共享消息循环 / 窗口类 / DComp 设备链，影响另一个 App。
- 位置：`src/tiny_gui/ui/application.py:68`
- 验收：按选定方案补实现或文档，并覆盖对应测试。

---

## 3. 计划内验收但未写成用例（P2）

### 3.1 多窗口浮层 / 服务 / 主题 / 焦点隔离

- [ ] 新增 headless 用例（来源：原计划 Phase 3.6）：
  - A/B 各自的 Tooltip、Popover、Dialog、Message 归属正确，互不串扰。
  - `theme_manager.set_theme()` 后两个窗口各重绘一次；关闭 A 后其 theme listener 不泄漏。
  - 焦点与输入事件按窗口隔离；A 的焦点组件不影响 B。
- 位置：`tests/ui/test_application_multi_window.py` 或新建 `tests/ui/test_app_window_isolation.py`
- 验收：双窗口同时存活时上述断言全部通过；关闭任一窗口后另一窗口状态不受影响。

### 3.2 真实双窗口帧调度 / 最小化隔离

- [ ] 新增 `windows_gui` 用例（来源：原计划 Phase 4.3）：
  - 双窗口各带动画 / 定时器，帧推进与定时触发互不影响。
  - 最小化 B 只挂起 B 的帧循环，A 继续调度。
  - 关闭 B 后 A 的动画与帧循环继续。
- 位置：`tests/platform/windows_gui/`
- 验收：`uv run pytest --windows-gui tests/platform/windows_gui/` 通过。
- 备注：headless 侧已有 `tests/ui/test_app_frame_isolation.py`，本项只补真实后端。

---

## 4. 便利性 / 边界缺口（P2）

### 4.1 窗口位置参数 / 级联放置

- [ ] 为 `Window` 与 `App.create_window()` 增加 `x` / `y` 参数，或在 `App.create_window()` 提供级联放置策略。
- 现状：构造函数无位置参数，`open()` 时平台窗口使用默认 `(100, 100)`；多窗口完全重叠，只能在 `open()` 后调用 `set_bounds()`。
- 位置：`src/tiny_gui/ui/window/window.py`（`__init__` / `open`）、`src/tiny_gui/ui/application.py`（`create_window`）
- 验收：两个窗口声明式指定位置或自动级联后不重叠；headless 断言平台窗口收到正确 bounds。

### 4.2 托盘菜单标题刷新

- [ ] `Window.title` 变化时，若 App 已配置托盘，调用 `app.refresh_tray_menu()`。
- 现状：`title` setter 只更新平台窗口标题（`window.py:370`），托盘菜单仍显示旧标题，直到窗口增删/绑定变化。
- 位置：`src/tiny_gui/ui/window/window.py:370`、`src/tiny_gui/ui/application.py:325`
- 验收：双窗口绑定托盘后修改 A.title，菜单立即显示新标题。

### 4.3 `bind_tray(show=False)` 的后续显示入口

- [ ] 提供 `App.show_tray()` / `App.hide_tray()`（或等价公开入口），并让 `Window.bind_tray()` 在 App 托盘已配置但未显示时按需显示。
- 现状：`App.bind_tray(show=False)` 之后没有公开方式显示图标；再次 `Window.bind_tray()` 只刷新菜单，不会 `show()`。
- 位置：`src/tiny_gui/ui/application.py:276`
- 验收：`bind_tray(show=False)` → `show_tray()` 后图标可见；`hide_tray()` 后隐藏；重复调用幂等。

### 4.4 `close_all()` 与退出策略

- [ ] 决策并明确运行中调用 `App.close_all()` 的语义：
  - 若应触发「最后窗口关闭」策略：补实现（不能在 `_closing_all` 中吞掉退出判断）。
  - 若不应触发：在 docstring / README 写明需额外调用 `app.quit()`，当前事件循环会继续运行。
- 位置：`src/tiny_gui/ui/application.py:230`
- 验收：按选定语义补测试，覆盖运行中调用 `close_all()` 的场景。

---

## 5. 非目标（不列入本计划）

以下为 ADR 0007 明确排除或原计划 6.5 保留项，需另立 ADR：

- 每窗口独立主题 / 每窗口独立事件循环。
- 跨窗口组件迁移（`move_to_window`）。
- 应用级通知中心 / 单实例唤醒（second-instance）。
- 每窗口独立 UI 线程。
