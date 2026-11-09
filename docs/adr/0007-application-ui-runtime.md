# ADR 0007：App 独占 UI 运行时与多窗口

- 状态：已采纳（2026-11-09）
- 目标版本：0.10.0
- 取代：P2-3「单窗口定调」中关于循环所有权与全局当前窗口的限制

## 背景

0.9 及之前采用单窗口架构：

- `Window.__init__` 把自己写入进程级 `current_window`，组件 `get_root_window()`
  优先读取该全局；
- 每个 `Window` 持有自己的 `EventLoop`，`Window.run()` 直接运行并阻塞；
- `Window.close()` 无条件停止平台消息循环，`run()` 退出时释放进程级渲染与 system 资源；
- 托盘是进程单例，多窗口绑定会互相覆盖。

平台层实际已具备多 HWND 能力：`WindowsWindowManager` 通过 hwnd→WindowsWindow
路由表分发 WndProc，`WM_DESTROY` 只注销自身，消息循环是线程级资源，D2D 工厂
按 renderer 引用计数共享，DComp 设备链进程级共享。

多窗口的真正阻塞在 UI / 核心层：循环所有权、组件归属和退出策略。

## 决策

### 1. App 独占事件循环

`App` 持有唯一的 `EventLoop` 与线程级 `IMessageLoop`：

- 所有窗口共享 `app.event_loop`；
- `Window` 的焦点、动画、帧调度、定时器、浮层、服务、渲染器仍为 per-window；
- 所有窗口必须在同一 UI 线程创建、布局、绘制、收发事件；
- 跨线程一律通过 `event_loop.post_event` 投递。

### 2. 窗口是注册项

- `App.create_window(..., open=True)` 构造并默认立即打开；
- `Window.open()` 创建平台窗口、attach/mount、on_ready、show，并登记到 App；
- `Window.close()` 只清理自身：注销、服务/组件/动画/焦点/定时器/浮层清理、
  `renderer.cleanup(hwnd)`、平台窗口销毁、自有 renderer shutdown；
- `Window.run()` 保留为单窗口兼容入口，内部创建隐式 `App`，不弃用；
- `App.attach_window(window)` 用于嵌入式宿主 / headless：登记已 attach 的窗口，
  不创建平台窗口。

### 3. 退出策略归 App

- `quit_on_last_window_closed=True`（默认）：最后一个窗口关闭 → 停止 EventLoop 与
  IMessageLoop；
- `False`：窗口全关后保持运行（托盘 / 后台驻留），由 `app.quit()` 显式退出；
- `App.run()` 的 finally 统一 `close_all()` + `shutdown_system()` 一次；
- `Window.close()` / `Window._on_destroy()` 不得停止进程循环。

### 4. 组件归属由树解析

- `Component.get_root_window()`：mount 时缓存的 `_owner_window` → `parent` 链 →
  `logical_parent` 链；
- 未挂载组件返回 `None`，不回退到 active window；
- `active_window` / `get_active_window()` 只服务应用级命令（托盘恢复、未声明归属的
  命令式浮层等），不参与组件归属；
- 0.10 删除 `get_current_window()` / `set_current_window()`；
- 已挂载组件跨窗口 reparent 抛 `ValueError`，需卸载后重建。

### 5. 资源所有权

| 资源 | 所有者 | 释放 |
|:---|:---|:---|
| EventLoop / IMessageLoop | App | App.run 退出 / shutdown |
| 窗口服务 / 浮层 / 焦点 / 动画 / 定时器 | Window | Window.close |
| Renderer 实例 | Window（默认自有；注入归调用方） | close：cleanup → 平台窗口销毁 → 自有 shutdown |
| D2D 共享工厂 | 进程 | 最后一个 renderer shutdown（引用计数） |
| DComp 设备链 / COM / 窗口类 / system | 进程 | App 退出时 shutdown_system 一次 |

### 6. 应用级托盘

- `App.bind_tray()` 管理单图标与多窗口菜单；
- `Window.bind_tray()` 在 App 内复用同一图标，首次绑定配置，后续窗口只登记；
- 默认菜单按窗口插入序生成，点击恢复对应窗口，「退出」调用 `app.quit()`；
- 应用级托盘在显式绑定后不随单个窗口释放而隐藏。

## 后果

正向：

- 多窗口可用，关闭一个窗口不影响其他窗口；
- 组件归属确定，避免「后创建窗口抢走先窗口组件」；
- 退出策略与资源释放集中，单窗口/多窗口行为一致；
- 平台层改动小，Windows 路由 / 渲染资源机制复用。

代价 / 约束：

- 单 UI 线程限制不变，不支持每窗一线程；
- 每窗口主题仍不支持（主题为应用级广播）；
- 已挂载组件不能跨窗口直接迁移；
- `get_current_window()` 在 0.10 为破坏性删除；
- headless 测试需注入 `HeadlessMessageLoop` 或 `App.attach_window()`，不能直接
  `App.run()`（headless pump 非阻塞）。

## 备选方案

1. **每窗口一个 EventLoop，App 轮询所有窗口队列**：改动小但队列顺序/饿死与
   `run_in_background` 归属复杂，放弃。
2. **每窗口一个 UI 线程 / 消息循环**：与 reactive/store 主线程约束、COM/DPI、
   跨平台消息循环冲突，放弃。
3. **保留 `current_window` 全局并加窗口过滤**：无法解决组件归属，且多窗口下
   语义不可判定，放弃。
