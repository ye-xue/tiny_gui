# 0.9 → 0.10 迁移：App 运行时与多窗口

0.10 引入 `App` 作为进程内 UI 运行时，支持同一 UI 线程内的多个顶层窗口。单窗口
`render()` / `Window.run()` 保持可用。

## 1. 新增 App

```python
from tiny_gui import App

app = App()
app.create_window(title="A", width=800, height=600, child=content_a)
app.create_window(title="B", width=400, height=300, child=content_b)
app.run()
```

- `App` 持有唯一 `EventLoop` 与平台 `IMessageLoop`；
- **一个进程/线程只允许一个活动 `App`**：未 `shutdown` 时构造第二个 `App` 会抛
  `RuntimeError`；`shutdown()` 之后可重新创建；
- `app.create_window()` 默认立即打开，`open=False` 可先配置（如 `bind_tray`）再 `open()`；
- `app.create_window(x=..., y=...)` 指定窗口初始屏幕位置；未指定时按 30px 步长自动级联；
- `app.attach_window(window)` 用于嵌入式宿主 / headless 测试；
- `app.quit()` 关闭所有窗口并退出；运行中 `app.close_all()` 同样遵循「最后窗口关闭」退出策略；
- `App(quit_on_last_window_closed=False)` 支持托盘 / 后台驻留。
- App shutdown 后，`create_window` / `attach_window` / `bind_tray` / `show_tray` /
  `hide_tray` 均抛 `RuntimeError`。

## 2. Window 生命周期

| 0.9 | 0.10 |
|:---|:---|
| `Window.run()` 创建平台窗口并运行循环 | `Window.open()` 创建/挂载/显示但不运行循环；`Window.run()` 仍可用（隐式 App） |
| `Window.close()` 无条件停止平台消息循环 | `Window.close()` 只注销/清理自身；最后窗口由 App 退出策略处理 |
| `run()` 退出时逐窗 `renderer.shutdown()` + `shutdown_system()` | App 统一收尾；窗口只释放自有 renderer，`shutdown_system()` 仅一次 |
| `Window._message_loop` 私有字段 | 已移除；循环归 App |

单窗口用户无需修改：`Window.run()` 内部创建 `quit_on_last_window_closed=True`
的隐式 App，行为与 0.9 一致。

## 3. 删除 current_window 全局

已删除：

- `tiny_gui.core.get_current_window()`
- `tiny_gui.core.set_current_window()`
- `tiny_gui.core.current_window` 模块

替代：

- `get_active_window()` / `set_active_window()`：最近获得焦点的窗口（MRU），
  **仅用于应用级命令**（如未声明归属的命令式浮层、托盘恢复）；
- `get_current_app()` / `set_current_app()`：当前 App；
- 组件归属请使用 `Component.get_root_window()`（mount 缓存 + 父链 + logical_parent）。

迁移示例：

```python
# 0.9
from tiny_gui.core import get_current_window
window = get_current_window()

# 0.10：应用级命令
from tiny_gui.core import get_active_window
window = get_active_window()

# 组件内部：不要取全局，直接用 self.get_root_window()
```

未挂载组件 `get_root_window()` 返回 `None`。未声明归属的 `Dialog(...).show()`
等命令式浮层会回退到 active window；多窗口下请把它 `add_child` 到目标页面或使用
`window.dialog` 服务。

## 4. 跨窗口 reparent

已挂载组件不能直接 `add_child` / `insert_child` 到另一个窗口，会抛 `ValueError`。
请先 `remove_child` / `unmount`，再在目标窗口重建或重新挂载。

## 5. 托盘

- `App.bind_tray()`：应用级单图标 + 多窗口菜单；
- `Window.bind_tray()` 在 App 内复用同一图标（第二个窗口不再返回 False）；App 内的
  双击默认激活当前窗口（不钉死首个绑定窗口）；
- App 创建前调用 `Window.bind_tray()`（如 `Window.run()` 之前）：图标由该窗口独立
  配置，窗口关闭时隐藏；多窗口应用请先 `app.create_window(open=False)` 再绑定；
- 关闭非最后绑定窗口不隐藏图标；显式 `App.bind_tray()` 配置的图标不随窗口关闭隐藏；
- `App.bind_tray(show=False)` 只配置不显示，之后用 `App.show_tray()` / `App.hide_tray()` 控制图标（幂等）；
- 托盘激活最小化窗口时先 `restore()` 再显示聚焦；`Window.title` 变化会立即刷新托盘菜单。

## 6. headless 测试

`HeadlessRunner` 单窗 API 不变。多窗口测试建议：

```python
from tiny_gui import App
from tiny_gui.platform.headless import HeadlessMessageLoop, HeadlessRunner

app = App(message_loop=HeadlessMessageLoop())
win = app.create_window(open=False, title="A", ...)
runner = HeadlessRunner(win)
runner.setup()
app.attach_window(win)
```

不要对 headless 后端调用 `App.run()`（`HeadlessMessageLoop.pump` 非阻塞会忙转）；
使用 `app.pump_once()` / `runner.pump_frame()` 步进。
