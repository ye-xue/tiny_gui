# 事件处理流程

Tiny GUI 采用 **Web 标准三阶段事件流**，与 DOM `addEventListener` 行为一致，提供捕获、目标、冒泡三个阶段的事件传播机制。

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
│    触发 capture=True 注册的回调                │
├─────────────────────────────────────────────┤
│ ② 目标阶段（Target）                         │
│    目标组件                                   │
│    触发 on() 注册的回调                        │
├─────────────────────────────────────────────┤
│ ③ 冒泡阶段（Bubbling）                       │
│    目标父组件 → ... → Window                  │
│    从内向外传播，祖先组件可监听事件              │
│    触发 on() 注册的回调（与 Web 行为一致）       │
└─────────────────────────────────────────────┘
```

### 传播规则

- **捕获阶段**：事件从 Window 沿组件树向下传播到目标组件，触发 `capture=True` 注册的回调
- **目标阶段**：事件到达目标组件，触发 `on()` 注册的回调
- **冒泡阶段**：事件从目标组件沿组件树向上传播回 Window，**再次触发** `on()` 注册的回调
- 任何阶段调用 `event.stop_propagation()` 都会停止后续传播

### event_phase 属性

事件对象提供 `event_phase` 属性，与 Web DOM 的 `event.eventPhase` 一致：

| 常量 | 值 | 含义 |
|------|---|------|
| `Event.CAPTURING_PHASE` | 1 | 捕获阶段 |
| `Event.AT_TARGET` | 2 | 目标阶段 |
| `Event.BUBBLING_PHASE` | 3 | 冒泡阶段 |

```python
def handler(event):
    if event.event_phase == Event.AT_TARGET:
        print("我是事件目标")
    elif event.event_phase == Event.BUBBLING_PHASE:
        print("事件冒泡到了我")
```

## API 参考

所有 `event_type` 参数均支持传入单个 `EventType` 或 `Sequence[EventType]`（list / tuple），便于批量注册同一回调到多个事件类型。

### `on(event_type, callback, capture=False)` — 统一事件监听

与 Web `addEventListener` 行为一致。默认注册的回调在**目标阶段和冒泡阶段**都会被调用；设置 `capture=True` 时，回调只在**捕获阶段**被调用。

```python
from tiny_gui.platform.events import EventType

button = Button(text="点击我")

# 目标+冒泡阶段（默认）
button.on(EventType.MOUSE_DOWN, lambda e: print("按钮被按下"))

# 捕获阶段
container.on(EventType.MOUSE_DOWN, lambda e: e.stop_propagation(), capture=True)

# 批量注册
button.on([EventType.MOUSE_DOWN, EventType.MOUSE_UP], lambda e: print(f"事件: {e.type}"))
```

### `on_capture(event_type, callback)` — 捕获阶段监听

`on(event_type, callback, capture=True)` 的快捷方式。

```python
from tiny_gui.platform.events import EventType

container.on_capture(EventType.MOUSE_DOWN, lambda e: e.stop_propagation())

# 批量注册
container.on_capture(
    [EventType.MOUSE_DOWN, EventType.MOUSE_UP, EventType.MOUSE_CLICK],
    lambda e: e.stop_propagation()
)
```

**典型用途：**
- Loading 组件在 loading 时拦截子组件的鼠标事件
- 父容器阻止事件到达子组件
- 全局快捷键拦截

### `off(event_type, capture=False)` / `off_capture(event_type)`

移除事件监听器。同样支持传入事件序列批量移除。

```python
button.off(EventType.MOUSE_DOWN)
button.off([EventType.MOUSE_DOWN, EventType.MOUSE_UP])
container.off_capture(EventType.MOUSE_DOWN)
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

        self.on([EventType.MOUSE_ENTER, EventType.MOUSE_LEAVE],
                lambda e: self._handle_cursor(e))

    def find_component_at(self, x, y):
        if not self.visible or not self.contains_point(x, y):
            return None
        if self._loading and self._child:
            return self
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

### 示例2：事件委托 — 父容器监听子组件点击

```python
from tiny_gui.ui import Column, Button
from tiny_gui.platform.events import EventType

toolbar = Column(children=[
    Button(text="新建", on_click=lambda: None),
    Button(text="打开", on_click=lambda: None),
    Button(text="保存", on_click=lambda: None),
])

# on() 注册的回调在冒泡阶段也会触发，所以父容器可以监听到子组件的点击
toolbar.on(EventType.MOUSE_CLICK, lambda e: print(f"工具栏按钮被点击: {e.target}"))
```

### 示例3：全局快捷键拦截

```python
from tiny_gui.platform.events import EventType

window.on_capture(EventType.KEY_DOWN, lambda e: handle_global_shortcut(e))
```

## 与 Web DOM 事件模型对比

| 概念 | Web DOM | Tiny GUI |
|------|---------|----------|
| 注册监听 | `addEventListener(type, fn)` | `on(type, fn)` |
| 注册捕获监听 | `addEventListener(type, fn, { capture: true })` | `on(type, fn, capture=True)` 或 `on_capture(type, fn)` |
| 目标+冒泡都触发 | ✅ 默认行为 | ✅ 默认行为 |
| 停止传播 | `event.stopPropagation()` | `event.stop_propagation()` |
| 阻止默认 | `event.preventDefault()` | `event.prevent_default()` |
| 事件阶段 | `event.eventPhase` | `event.event_phase` |

**核心一致性**：`on()` 注册的回调在目标阶段和冒泡阶段都会被触发，与 Web `addEventListener` 的默认行为完全一致。

## 注意事项

1. **MOUSE_ENTER / MOUSE_LEAVE 也遵循三阶段**：鼠标移入/移出事件同样经过捕获→目标→冒泡流程
2. **stop_propagation 是不可逆的**：一旦调用，事件不会继续传播到后续阶段
3. **捕获阶段优先级最高**：如果需要在事件到达目标之前拦截，必须使用 `capture=True`
4. **冒泡阶段不改变已处理的事件**：即使目标组件已处理事件，冒泡仍会继续，除非显式调用 `stop_propagation()`
5. **拦截子组件交互应使用 hit-testing（`find_component_at`）**：Loading 遮罩、Modal 蒙层、禁用区域等场景，应在 `find_component_at` 中返回自身，使事件根本不会到达子组件

## 相关文件

- `src/tiny_gui/ui/core.py` — Component 基类，`on()` / `on_capture()` API 定义
- `src/tiny_gui/ui/window.py` — Window 事件分发，`_dispatch_event` / `_dispatch_capturing` / `_dispatch_bubbling` 实现
- `src/tiny_gui/platform/events.py` — Event 基类，`event_phase` / `stop_propagation` / `prevent_default` 定义
