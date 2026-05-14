# 事件处理流程

Tiny GUI 采用 **Web 标准三阶段事件流**，与 DOM 事件模型一致，提供捕获、目标、冒泡三个阶段的事件传播机制。

## 事件流三阶段

```
用户操作（鼠标点击/键盘输入等）
    ↓
Window.handle_event()
    ↓
find_component_at()  →  确定目标组件
    ↓
┌─────────────────────────────────────────────┐
│ ① 捕获阶段（Capturing）                      │
│    Window → ... → 父组件 → 目标组件           │
│    从外向内传播，祖先组件可拦截事件              │
├─────────────────────────────────────────────┤
│ ② 目标阶段（Target）                         │
│    目标组件.handle_event()                    │
│    触发目标组件的 on() 注册的回调               │
├─────────────────────────────────────────────┤
│ ③ 冒泡阶段（Bubbling）                       │
│    目标组件 → 父组件 → ... → Window           │
│    从内向外传播，祖先组件可监听事件              │
└─────────────────────────────────────────────┘
```

### 传播规则

- **捕获阶段**：事件从 Window 沿组件树向下传播到目标组件，祖先组件可以先于目标组件处理事件
- **目标阶段**：事件到达目标组件，触发其 `on()` 注册的回调
- **冒泡阶段**：事件从目标组件沿组件树向上传播回 Window，祖先组件可以监听子组件的事件
- 任何阶段调用 `event.stop_propagation()` 都会停止后续传播

## API 参考

所有 `event_type` 参数均支持传入单个 `EventType` 或 `Sequence[EventType]`（list / tuple），便于批量注册同一回调到多个事件类型。

### `on(event_type, callback)` — 目标阶段监听

注册目标阶段事件监听器，当组件自身是事件目标时触发。

```python
from tiny_gui.platform.events import EventType

button = Button(text="点击我")
button.on(EventType.MOUSE_DOWN, lambda e: print("按钮被按下"))

# 批量注册：同时监听按下和释放
button.on([EventType.MOUSE_DOWN, EventType.MOUSE_UP], lambda e: print(f"事件: {e.type}"))
```

### `on_capture(event_type, callback)` — 捕获阶段监听

注册捕获阶段事件监听器。事件从 Window 向下传播到目标的路径上，祖先组件可以在事件到达目标之前拦截。

```python
from tiny_gui.platform.events import EventType

container.on_capture(EventType.MOUSE_DOWN, lambda e: e.stop_propagation())

# 批量注册：拦截所有交互事件
container.on_capture(
    [EventType.MOUSE_DOWN, EventType.MOUSE_UP, EventType.MOUSE_CLICK],
    lambda e: e.stop_propagation()
)
```

**典型用途：**
- Loading 组件在 loading 时拦截子组件的鼠标事件
- 父容器阻止事件到达子组件
- 全局快捷键拦截

### `on_bubble(event_type, callback)` — 冒泡阶段监听

注册冒泡阶段事件监听器。事件从目标向上传播回 Window 的路径上，祖先组件可以在事件被目标处理之后收到通知。

```python
from tiny_gui.platform.events import EventType

container.on_bubble(EventType.MOUSE_CLICK, lambda e: print("子组件被点击了"))

# 批量注册：监听所有鼠标交互
container.on_bubble(
    (EventType.MOUSE_DOWN, EventType.MOUSE_UP, EventType.MOUSE_CLICK),
    lambda e: print(f"子组件事件: {e.type}")
)
```

**典型用途：**
- 父容器监听子组件的事件（事件委托）
- 日志/调试
- 全局事件处理

### `off(event_type)` / `off_capture(event_type)` / `off_bubble(event_type)`

移除对应阶段的事件监听器。同样支持传入事件序列批量移除。

```python
button.off(EventType.MOUSE_DOWN)
button.off([EventType.MOUSE_DOWN, EventType.MOUSE_UP])
container.off_capture(EventType.MOUSE_DOWN)
container.off_bubble(EventType.MOUSE_CLICK)
```

### `event.stop_propagation()`

停止事件传播。在捕获阶段调用会阻止事件到达目标组件；在目标阶段调用会阻止冒泡；在冒泡阶段调用会阻止继续向上传播。

### `event.prevent_default()`

阻止默认行为。标记事件已处理，但不影响传播。

## 实战示例

### 示例1：Loading 组件拦截子组件交互

Spinner 组件在 loading 时通过重写 `find_component_at`（hit-testing 层面）拦截子组件交互，与 CSS `pointer-events`、Flutter `AbsorbPointer` 做法一致：

```python
from tiny_gui.ui import Spinner, Button
from tiny_gui.platform.events import EventType
from tiny_gui.platform.cursor import CursorType

class Spinner(Component):
    def __init__(self, child=None, loading=False, **kwargs):
        super().__init__(**kwargs)
        self._child = child
        self._loading = loading

        # ✅ 目标阶段：处理光标切换
        self.on([EventType.MOUSE_ENTER, EventType.MOUSE_LEAVE],
                lambda e: self._handle_cursor(e))

    def find_component_at(self, x, y):
        """hit-testing 层面拦截：loading 时事件不到达子组件"""
        if not self.visible or not self.contains_point(x, y):
            return None
        if self._loading and self._child:
            return self  # 事件到此为止，类似 Flutter AbsorbPointer
        # 正常传递给子组件
        if self._child:
            child_x = x - self._child.x
            child_y = y - self._child.y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result
        return self

    def _handle_cursor(self, event):
        if event.type == EventType.MOUSE_LEAVE:
            self.set_cursor(CursorType.ARROW)
        elif self._loading:
            self.set_cursor(CursorType.WAIT)
```

**事件流示意（loading=True 时）：**

```
MOUSE_DOWN 事件
    ↓
find_component_at() → 返回 Spinner 自身（而非 Button）
    ↓
目标组件 = Spinner，事件根本不会到达 Button
    ↓
① 捕获阶段：正常传播
② 目标阶段：Spinner 处理事件
③ 冒泡阶段：正常传播
```

> **原则**：拦截子组件交互应在 hit-testing 层面（`find_component_at`）完成，
> 而非事件传播阶段（`on_capture` + `stop_propagation`）。
> 这与所有主流框架（CSS `pointer-events`、Flutter `AbsorbPointer`、React `disabled`）一致。

### 示例2：事件委托 — 父容器监听子组件点击

```python
from tiny_gui.ui import Column, Button
from tiny_gui.platform.events import EventType

toolbar = Column(children=[
    Button(text="新建", on_click=lambda: None),
    Button(text="打开", on_click=lambda: None),
    Button(text="保存", on_click=lambda: None),
])

# ✅ 冒泡阶段：父容器统一监听所有子组件的点击
toolbar.on_bubble(EventType.MOUSE_CLICK, lambda e: print(f"工具栏按钮被点击: {e.target}"))
```

### 示例3：全局快捷键拦截

```python
from tiny_gui.platform.events import EventType

window.on_capture(EventType.KEY_DOWN, lambda e: handle_global_shortcut(e))
```

## 三种监听方式对比

| API | 阶段 | 传播方向 | 典型用途 |
|-----|------|---------|---------|
| `on()` | 目标阶段 | 组件自身 | 组件自身的事件处理 |
| `on_capture()` | 捕获阶段 | 从外到内 | 拦截事件、阻止到达子组件 |
| `on_bubble()` | 冒泡阶段 | 从内到外 | 事件委托、监听子组件事件 |

## 与 Web DOM 事件模型对比

| 概念 | Web DOM | Tiny GUI |
|------|---------|----------|
| 注册捕获监听 | `addEventListener(type, fn, { capture: true })` | `on_capture(type, fn)` |
| 注册目标监听 | `addEventListener(type, fn)` | `on(type, fn)` |
| 注册冒泡监听 | `addEventListener(type, fn)` + 冒泡自动触发 | `on_bubble(type, fn)` |
| 停止传播 | `event.stopPropagation()` | `event.stop_propagation()` |
| 阻止默认 | `event.preventDefault()` | `event.prevent_default()` |

**关键差异**：Web DOM 中 `addEventListener` 的回调在目标阶段和冒泡阶段都会触发，而 Tiny GUI 将三种阶段明确分为三个独立 API，语义更清晰。

## 注意事项

1. **MOUSE_ENTER / MOUSE_LEAVE 也遵循三阶段**：鼠标移入/移出事件同样经过捕获→目标→冒泡流程，父组件可以通过 `on_capture` 或 `on_bubble` 监听
2. **stop_propagation 是不可逆的**：一旦调用，事件不会继续传播到后续阶段
3. **捕获阶段优先级最高**：如果需要在事件到达目标之前拦截，必须使用 `on_capture`
4. **冒泡阶段不改变已处理的事件**：即使目标组件已处理事件，冒泡仍会继续，除非显式调用 `stop_propagation()`
5. **拦截子组件交互应使用 hit-testing（`find_component_at`）**：Loading 遮罩、Modal 蒙层、禁用区域等场景，应在 `find_component_at` 中返回自身，使事件根本不会到达子组件。这与 CSS `pointer-events`、Flutter `AbsorbPointer` 做法一致。`on_capture` + `stop_propagation()` 适用于全局快捷键、事件委托等事件传播阶段的需求

## 相关文件

- `src/tiny_gui/ui/core.py` — Component 基类，`on_capture` / `on_bubble` API 定义
- `src/tiny_gui/ui/window.py` — Window 事件分发，`_dispatch_capturing` / `_dispatch_bubbling` 实现
- `src/tiny_gui/platform/events.py` — Event 基类，`stop_propagation` / `prevent_default` 定义
- `src/tiny_gui/ui/feedback/loading.py` — Spinner 组件，捕获阶段的实际应用示例
