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

- **捕获阶段**：事件沿目标组件的最外层祖先向目标组件向下传播，触发 `capture=True` 注册的回调
- **目标阶段**：事件到达目标组件，触发 `on()` 注册的回调
- **冒泡阶段**：事件从目标组件沿祖先链向上传播，**再次触发** `on()` 注册的回调
- 任何阶段调用 `event.stop_propagation()` 都会停止后续传播
- **Window 是传播边界**：`window.on(...)` 注册的监听器不被派发；窗口级事件使用构造回调
  （`on_resize` / `on_window_focus` / `on_drop_files` 等），或注册在覆盖全窗的根内容容器上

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
from tiny_gui.core.events import EventType

button = Button(text="点击我")

# 目标+冒泡阶段（默认）
button.on(EventType.MOUSE_DOWN, lambda e: print("按钮被按下"))

# 捕获阶段
container.on(EventType.MOUSE_DOWN, lambda e: e.stop_propagation(), capture=True)

# 批量注册
button.on([EventType.MOUSE_DOWN, EventType.MOUSE_UP], lambda e: print(f"事件: {e.type}"))
```

### `off(event_type, capture=False)`

移除事件监听器。同样支持传入事件序列批量移除。

```python
button.off(EventType.MOUSE_DOWN)
button.off([EventType.MOUSE_DOWN, EventType.MOUSE_UP])
container.off(EventType.MOUSE_DOWN, capture=True)
```

### `event.stop_propagation()`

停止事件传播。在捕获阶段调用会阻止事件到达目标组件；在目标阶段调用会阻止冒泡；在冒泡阶段调用会阻止继续向上传播。

### `event.prevent_default()`

阻止默认行为。标记事件已处理，但不影响传播。

## 实战示例

### 示例1：Spin 组件拦截子组件交互

Spin 组件在 spinning 时通过重写 `find_component_at`（hit-testing 层面）拦截子组件交互，与 CSS `pointer-events`、Flutter `AbsorbPointer` 做法一致：

```python
from tiny_gui.ui import Button
from tiny_gui.core.events import EventType
from tiny_gui.platform.window import CursorType

class Spin(Component):
    def __init__(self, child=None, spinning=False, **kwargs):
        super().__init__(**kwargs)
        self._child = child
        self._spinning = spinning

        self.on([EventType.MOUSE_ENTER, EventType.MOUSE_LEAVE],
                lambda e: self._handle_cursor(e))

    def find_component_at(self, x, y):
        if not self.visible or not self.contains_point(x, y):
            return None
        if self._spinning and self._child:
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
from tiny_gui.core.events import EventType

toolbar = Column(children=[
    Button(text="新建", on_click=lambda e=None: None),
    Button(text="打开", on_click=lambda e=None: None),
    Button(text="保存", on_click=lambda e=None: None),
])

# on() 注册的回调在冒泡阶段也会触发，所以父容器可以监听到子组件的点击
toolbar.on(EventType.MOUSE_CLICK, lambda e: print(f"工具栏按钮被点击: {e.target}"))
```

### 示例3：全局快捷键拦截

Window 是传播边界，`window.on(...)` 不会被派发；全局快捷键使用 `Shortcuts` 组件
（注册 `KEY_DOWN` 拦截，聚焦组件存在时沿冒泡链命中，无聚焦组件时由树遍历命中）：

```python
from tiny_gui.ui import Actions, Shortcut, Shortcuts

Shortcuts(
    shortcuts={Shortcut(key="ctrl+s"): "save"},
    child=Actions(actions={"save": do_save}, child=MyPage()),
)
```

## 与 Web DOM 事件模型对比

| 概念 | Web DOM | Tiny GUI |
|------|---------|----------|
| 注册监听 | `addEventListener(type, fn)` | `on(type, fn)` |
| 注册捕获监听 | `addEventListener(type, fn, { capture: true })` | `on(type, fn, capture=True)` |
| 目标+冒泡都触发 | ✅ 默认行为 | ✅ 默认行为 |
| 停止传播 | `event.stopPropagation()` | `event.stop_propagation()` |
| 阻止默认 | `event.preventDefault()` | `event.prevent_default()` |
| 事件阶段 | `event.eventPhase` | `event.event_phase` |

**核心一致性**：`on()` 注册的回调在目标阶段和冒泡阶段都会被触发，与 Web `addEventListener` 的默认行为完全一致。

## 注意事项

1. **MOUSE_ENTER / MOUSE_LEAVE 沿公共祖先链分发且不冒泡**：合成的悬停事件
   只执行捕获→目标阶段（对齐 DOM `mouseenter`/`mouseleave`）。鼠标从 A 移到 B 时，
   对"旧路径公共祖先之外"的组件（叶子优先）派发 LEAVE，对"新路径公共祖先之外"
   的组件（根优先）派发 ENTER。因此父容器在子组件之间移动时不会收到 LEAVE/ENTER
   回声，悬停状态不会抖动；只有真正进出其边界时才收到事件
2. **stop_propagation 是不可逆的**：一旦调用，事件不会继续传播到后续阶段
3. **捕获阶段优先级最高**：如果需要在事件到达目标之前拦截，必须使用 `capture=True`
4. **冒泡阶段不改变已处理的事件**：即使目标组件已处理事件，冒泡仍会继续，除非显式调用 `stop_propagation()`
5. **拦截子组件交互应使用 hit-testing（`find_component_at`）**：Loading 遮罩、Modal 蒙层、禁用区域等场景，应在 `find_component_at` 中返回自身，使事件根本不会到达子组件
6. **同一组件同一事件类型可注册多个监听器**：`on()` 按注册顺序追加，互不覆盖
   （与 DOM `addEventListener` 一致）；`off(type)` 移除全部，`off(type, callback)` 移除单个
7. **CLICK 仅在按下/释放命中同一目标时合成**：在 A 上按下拖到 B 上释放、
   或空白处按下后在按钮上释放，均不产生 CLICK；双击计数也按目标隔离
8. **鼠标捕获与平台层联动**：`focus_manager.request_mouse_capture()` 自动同步
   SetCapture，拖拽出窗口仍能收到 MOUSE_MOVE / MOUSE_UP；系统夺走捕获
   （如 Alt+Tab，WM_CAPTURECHANGED）时自动清理逻辑捕获状态
9. **键盘事件派发**：`KEY_DOWN` / `KEY_UP` 优先派发给聚焦组件（走捕获/目标/冒泡
   三阶段）；无聚焦组件时对整棵组件树做一次深度优先派发（命中即停）

## 浮层：命中路径 vs 传播路径

浮层同时属于两棵树（ADR 0004）：

| 路径 | 依据 | 结果 |
|:---|:---|:---|
| **命中 / 布局 / 绘制 / 悬停** | `parent`（宿主层） | 按条目插入序自顶向下命中；barrier 条目未命中 → `None`（不穿透其下方条目与内容） |
| **捕获 / 目标 / 冒泡** | `logical_parent`（声明处） | 浮层内部事件可冒泡回声明它的页面；捕获同样从声明链根向下 |

```python
page.on(EventType.MOUSE_DOWN, lambda e: print("page 收到"))
page.add_child(Modal(title="提示", content="内容"))
modal.show()                  # parent = modal 层，logical_parent = page
# 点击 modal 面板内部 → target 在 modal 子树 → 冒泡经过 modal → page
```

**焦点与 Tab**：

- 内容区组件被可见 barrier 条目遮挡时，`FocusManager` 自动清除/拒绝焦点；
- 条目内组件只受其上方条目（插入序更大）的 barrier 影响；
- `focus_trap` 条目（默认 `modal` / `loading` / `fullscreen`）把 Tab / Shift+Tab
  限制在该条目及其上方条目内；
- 浮层出现、隐藏、重排后框架统一校正焦点、鼠标捕获与 hover 状态。

**局部坐标**：`event.local_x` / `event.local_y` 相对 `event.current_target`；
命中解析用窗口坐标（`event.mouse.x/y`），handler 内不要再手工换算。

## 相关文件

- `src/tiny_gui/ui/core.py` — Component 基类，`on()` API 定义
- `src/tiny_gui/ui/window/event_dispatcher.py` — 三阶段事件流与悬停追踪（`EventDispatcher`）
- `src/tiny_gui/ui/window/click_synthesizer.py` — CLICK / DOUBLE_CLICK / TRIPLE_CLICK 合成（`ClickSynthesizer`）
- `src/tiny_gui/ui/window/window.py` — Window 事件分发入口（`handle_event` / `_route_event`，分发委托给 EventDispatcher）
- `src/tiny_gui/core/events.py` — Event 基类，`event_phase` / `stop_propagation` / `prevent_default` 定义
- `src/tiny_gui/ui/overlay/host.py` — 宿主命中 / barrier / 条目插入序 / 外点关闭
