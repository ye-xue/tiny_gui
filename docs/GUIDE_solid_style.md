# Tiny GUI Solid 风格使用指南

> 对齐 SolidJS 的响应式与组件范式：细粒度响应式、函数组件（run-once）、
> store、异步资源、控制流组件。一站式入口：`from tiny_gui.solid import ...`。
>
> 快速映射表见 [CHEATSHEET_solid.md](CHEATSHEET_solid.md)；
> 响应式原语深入教程见 [GUIDE_reactive.md](GUIDE_reactive.md)。

## 📋 目录

- [设计理念](#设计理念)
- [快速开始](#快速开始)
- [响应式原语](#响应式原语)
- [函数组件（@component + Props）](#函数组件component--props)
- [createStore 细粒度状态](#createstore-细粒度状态)
- [createResource + Suspense + ErrorBoundary](#createresource--suspense--errorboundary)
- [控制流对照](#控制流对照)
- [与 SolidJS 的差异](#与-solidjs-的差异)
- [常见陷阱](#常见陷阱)

---

## 设计理念

| SolidJS 概念 | tiny_gui 实现 |
|:---|:---|
| `createSignal` | `create_signal` → `(getter, setter)` |
| `createMemo` | `create_memo`（懒加载 + 缓存 + 链式依赖） |
| `createEffect` / `createRoot` / `onCleanup` | `create_effect` / `create_root` / `on_cleanup` |
| `createStore` | `create_store` → `(store, set_store)`（路径级订阅 Proxy） |
| `createResource` | `create_resource` → `(resource, controls)` |
| 组件函数（run-once） | `@component` 装饰的 `fn(props) -> Component` |
| JSX props 透传 | `Props` 惰性求值（响应式 getter 每次读取重新求值） |
| `<For>` / `<Index>` / `<Show>` / `<Switch>` | `For` / `Index` / `Show` / `Switch`+`Match` |
| `<Dynamic>` / `<Portal>` / `<Suspense>` / `<ErrorBoundary>` | `Dynamic` / `Portal` / `Suspense` / `ErrorBoundary` |
| JSX 声明树 | Python 构造树（组件实例即模板） |
| DOM 事件 `onClick={}` | 构造参数 `on_click=` + `Component.on()` 方法（见 [差异](#与-solidjs-的差异)） |

**核心原则**

1. **细粒度更新**：状态变化只通知读到该路径的订阅者，不重建整棵树。
2. **函数组件只执行一次（run-once）**：`fn(props)` 是 setup，返回的组件树由框架管理；
   数据变化通过响应式属性绑定传播，`fn` 不重跑。
3. **不留兼容层**：旧 API 已直接改名（`create_computed` → `create_memo`、
   `ForEach` → `For`、旧 `Match(cases=[...])` → `Switch` + `Match`）。

---

## 快速开始

```python
from tiny_gui.solid import Button, Row, Text, component, create_memo, create_signal, render


@component
def Counter(props):
    count, set_count = create_signal(props.initial or 0)
    return Row(children=[
        Text(text=create_memo(lambda: f"{props.label}: {count()}")),
        Button(text="+1", on_click=lambda: set_count.update(lambda c: c + 1)),
    ])


if __name__ == "__main__":
    render(lambda: Counter(label="计数", initial=5), title="Counter", width=480, height=200)
```

`render(root, **window_kwargs)` 是便利层：创建 `Window` → 调用 root 工厂（或使用传入的
组件实例）→ `window.run()` → 返回退出码。

> 门面 `tiny_gui.solid` 全量 re-export widget 与响应式原语；表单开关 Switch 与
> 控制流 Switch 重名，门面导出**控制流 Switch**，表单开关从 `tiny_gui.ui` 导入。

---

## 响应式原语

```python
from tiny_gui.solid import (
    create_signal, create_memo, create_effect, create_root, on_cleanup,
    on, batch, untrack,
)

count, set_count = create_signal(0)
double = create_memo(lambda: count() * 2)

# setter 直接赋值；显式 .update(fn) 做基于旧值的更新（不误调用可调用值）
set_count(5)
set_count.update(lambda c: c + 1)

# effect：立即执行一次，依赖变化时重跑；返回清理函数
dispose = create_effect(lambda: print(count()))
dispose()

# create_root：脱离组件树的生命周期入口；on_cleanup 注册清理
def setup():
    create_effect(lambda: print("listening", count()))
    on_cleanup(lambda: print("cleaned"))
dispose_root = create_root(setup)
dispose_root()

# batch：多次写入合并通知；untrack：读取不建立依赖
with batch():
    set_count(1)
    set_count(2)
```

要点：

- 组件属性直接接收 getter（`Text(text=double)`），框架自动订阅；组件内部零感知。
- 普通 `lambda` 不是响应式值（`is_reactive` 为 False），会按静态值存储。
- 响应式系统主线程独占（读/写路径均断言）；后台线程通过 `run_in_background` 回主线程。

---

## 函数组件（@component + Props）

### run-once 语义

```python
@component
def LabeledCounter(props):
    # setup 只执行一次；不要在这里做"每次渲染"的工作
    count, set_count = create_signal(props.initial or 0)
    return Row(children=[
        Text(text=create_memo(lambda: f"{props.label}: {count()}")),
        Button(text="+", on_click=lambda: set_count.update(lambda c: c + 1)),
    ])

root = LabeledCounter(label="计数", initial=5)   # 工厂调用 → FunctionComponent
```

- `fn(props)` 在组件 `on_mount` 中执行（owner 树已建立），返回值作为唯一子树。
- `fn` 内 `create_effect` / `on_cleanup` 自动归属组件生命周期，unmount 时清理。
- `fn` 必须返回 **Component 实例**，否则抛 `ValueError`。
- 重挂载（移除后重新加入组件树）：保留 `fn` + `Props`，重建子树。

### Props 惰性求值

```python
name, set_name = create_signal("A")

@component
def Label(props):
    return Text(text=create_memo(lambda: f"name={props.name}"))  # props.name 每次读取重新求值

label = Label(name=name)
# set_name("B") → memo 更新；Label 的 setup 不会重跑
```

读取规则：

| Props 值 | 读取行为 |
|:---|:---|
| Signal/Memo getter | 每次读取重新求值（返回当前值，自动订阅） |
| 普通 callable | warning 后原样返回（响应式值请传 getter） |
| 静态值 | 原样返回 |
| `children` | 子插槽（builder thunk），`props.children()` 在 setup 内调用构建 |

### 子插槽

```python
@component
def Card(props):
    return Column(children=[
        Text(text=props.title, bold=True),
        props.children(),          # thunk：setup 内调用
    ])

Card(title="标题", children=lambda: Text(text="内容"))

# 也可直接传 Component（内部包装为 thunk）
Card(title="标题", children=Text(text="内容"))
```

### 与类组件的关系

widget（Button/Text/Row 等 60+ 内建组件）保持**类实现**，等价于 Solid 的内建 HTML
元素；`@component` 函数组件只做**组合与复用**。类组件与函数组件可互相嵌套。

---

## createStore 细粒度状态

### 基本用法

```python
from tiny_gui.solid import create_store, produce, reconcile, unwrap

todos, set_todos = create_store([
    {"id": 1, "text": "学习", "done": False},
])

todos[0]["done"] = True                  # 就地字段更新（只通知订阅该路径的读者）
todos.append({"id": 2, "text": "编码", "done": False})
todos.remove({"id": 1, "text": "学习", "done": True})
```

- `store` 是 Proxy：dict 支持 `store.key` / `store[key]`，list 支持索引与
  `append` / `insert` / `remove` / `pop` / `del`。
- 读取自动建立**路径级订阅**：改 `a.b.c` 不会触发只订阅 `a.b.d` 的 effect。
- 嵌套容器懒包装且缓存 wrapper：`store["todos"][0] is store["todos"][0]`。
- 整体替换（`store[0] = {...}`）产生新的子代理身份；字段突变保持身份。
- `is_reactive(store)` 为 False；`Text(text=store.x)` 是构造时快照。

### set_store 家族

```python
set_todos(0, "done", True)                    # 路径 set
set_todos(0, {"text": "新文本"})               # 浅合并写（逐 key 通知）
set_todos(produce(lambda draft: draft.append({"id": 3, "text": "测试"})))  # draft 批量突变
set_todos(reconcile([{"id": 3, "text": "测试"}]))  # 引用保留式整体替换（按 id 对齐）
raw = unwrap(todos)                            # 原始数据引用（序列化/调试）
```

### 与 For 集成（推荐绑定模式）

```python
todos, set_todos = create_store([{"id": 1, "text": "学习", "done": False}])

Column(children=[
    For(
        each=todos,
        key=lambda item: item["id"],
        builder=lambda item: Row(children=[
            Text(text=create_memo(lambda: f"{'✓' if item['done'] else '○'} {item['text']}")),
            Button(text="切换", on_click=lambda: item.__setitem__("done", not item["done"])),
        ]),
    ),
    Text(text=create_memo(lambda: f"共 {len(todos)} 项")),
])
```

- 结构变化（append/remove/移动）自动增删子组件；字段突变**不重建行**。
- 行内字段级更新由 builder 内的 memo 模式承担（`create_memo(lambda: item["text"])`），
  这是推荐的 D5 绑定模式：不引入 `store.ref()` 之类的新概念。
- `key` 对齐的移动复用行；整体替换 item 只重建该行。

---

## createResource + Suspense + ErrorBoundary

### create_resource

```python
from tiny_gui.solid import create_resource, create_signal

def fetch_todos(_source):
    return requests.get("/todos").json()   # 在后台线程执行

todos, controls = create_resource(fetch_todos, initial=[])

todos()            # 当前值（首次 pending 中为 initial/None）
todos.loading()    # 加载中？（信号 getter，可绑定组件属性）
todos.error()      # 最近异常（信号 getter）
todos.latest()     # 最近一次成功值
controls.refetch() # 强制重拉
controls.mutate([...])  # 本地写值（乐观更新，不触发请求）
controls.dispose()      # 清理（owner dispose 时自动调用）

# source 驱动：source 变化自动重拉，fetcher 收到最新值
selected, set_selected = create_signal(1)
detail, detail_controls = create_resource(lambda id: fetch_detail(id), source=selected)
```

- fetcher 后台线程执行，结果经事件循环回主线程写入（写路径断言主线程）。
- 并发保护：后发请求胜出，过期结果丢弃。
- fetcher 异常写入 `error` 并沿 owner 链通知 `ErrorBoundary`（不静默吞）。

### Suspense

```python
from tiny_gui.solid import Suspense, Spinner

Suspense(
    fallback=lambda: Spinner(),          # 也可任何组件 builder
    child=lambda: TodoList(data=todos),
)
```

子树内读取的 pending resource → 边界切换 fallback；全部完成后重建 child。
嵌套 Suspense 各自处理自己的 pending（注册到最近的边界）。

### ErrorBoundary

```python
from tiny_gui.solid import ErrorBoundary

boundary = ErrorBoundary(
    fallback=lambda e: Text(text=f"出错：{e}", type="error"),
    child=lambda: TodoList(data=todos),
)

boundary.error()   # 异常信号 getter
boundary.reset()   # 清除错误并重建 child
```

捕获范围：子树内 effect 异常（owner 链 error_handler 路由）+ 控制流/builder 构造异常；
**不捕获**用户事件回调（`on_click` 等）中的异常。

---

## 控制流对照

| SolidJS | tiny_gui | 语义 |
|:---|:---|:---|
| `<For each={list}>` | `For(each=..., builder=lambda item: ...)` | keyed 复用（key + item 身份）；支持 `(item, index)` |
| `<Index each={list}>` | `Index(each=..., builder=lambda item, i: ...)` | 按**索引**复用；`item` 为每索引信号 getter，移动不重建行 |
| `<Show when={} fallback={}>` | `Show(when=..., builder=..., fallback=...)` | 条件渲染；`keyed=True` 时 builder 接收 when 当前值 |
| `<Switch><Match when={}>` | `Switch(cases=[Match(when=..., builder=...)])` | 多分支；`when=None` 为 else；支持 `fallback` 兜底 |
| `<Dynamic component={}>` | `Dynamic(component=..., props={...})` | Component 类/工厂响应式切换 |
| `<Portal>` | `Portal(child=..., layer="modal")` | 挂载到浮层栈（语义层级） |
| `<Suspense fallback={}>` | `Suspense(child=..., fallback=...)` | 异步边界 |
| `<ErrorBoundary fallback={}>` | `ErrorBoundary(child=..., fallback=lambda e: ...)` | 错误边界，`reset()` 恢复 |

```python
from tiny_gui.solid import Dynamic, For, Index, Match, Portal, Show, Suspense, Switch

# For：keyed 复用
For(each=todos, key=lambda t: t["id"], builder=lambda t: Text(text=t["text"]))

# Index：按索引复用（item 为响应式 getter，可直接绑定）
Index(each=values, builder=lambda item, i: Text(text=item))

# Show：fallback + keyed 传值
Show(when=user, keyed=True, builder=lambda u: Text(text=u["name"]), fallback=lambda: Text(text="未登录"))

# Switch + Match
Switch(
    cases=[
        Match(when=is_loading, builder=lambda: Text(text="加载中...")),
        Match(when=None, builder=lambda: Text(text="内容")),
    ],
    fallback=lambda: Text(text="兜底"),
)

# Dynamic：类型响应式切换
Dynamic(component=create_memo(lambda: pages[current()]), props={"title": "页面"})

# Portal：渲染进浮层栈
Portal(child=Modal(title="浮层"), layer="modal")
```

> 控制流组件采用 builder 模式：传**构造函数**（thunk）而非预构造实例；仅命中分支
> 的 builder 被调用，未命中分支零实例化。

---

## 与 SolidJS 的差异

| 差异点 | 说明 |
|:---|:---|
| **setter 更新函数** | Python setter 必须允许存可调用值本身，因此基于旧值的更新用显式 `set_count.update(fn)`（Solid 为 `setCount(fn)`） |
| **`on` 双语义** | 模块级 `on(deps, fn)`（响应式依赖包装，收窄依赖 + 新旧值）与 `Component.on(event_type, cb)`（DOM 事件注册）**共存**：一个是模块函数、一个是组件方法。事件注册请用构造参数 `on_click=` 或 `Component.on()`；响应式监听用 `on()` |
| **无 JSX** | Python 构造树即模板（`Row(children=[...])`）；无需编译器 |
| **无 SSR / hydration** | 桌面原生渲染，不做服务端渲染 |
| **组件函数签名** | `fn(props)` 显式接收 Props（不是编译期注入）；子插槽为 `props.children` thunk |
| **Store 代理** | 基于 Python `__getattr__` / `__getitem__` 实现；`store.keys` 等方法名会优先解析为方法（避免用同名 key） |
| **Switch 重名** | 表单开关 `Switch` 在 `tiny_gui.ui`；控制流 `Switch` 在 `tiny_gui.solid` / `tiny_gui.ui.control_flow` |
| **effect 上下文** | `create_effect`/`create_memo`/`create_root`/`on_cleanup` 与组件生命周期 owner 集成；`detached=True` 供框架内部使用 |

---

## 常见陷阱

1. **普通 lambda 不是响应式值**
   `Text(text=lambda: count())` 会把函数对象当静态文本；请用
   `create_memo(lambda: ...)` 或传 signal getter。

2. **忘记调用 getter**
   `Text(text=create_memo(...))` 传 getter 本身（自动订阅）；
   `props.label` 每次读取重新求值（不要缓存到局部变量再比较）。

3. **函数组件里做"每次渲染"的工作**
   `fn` 只执行一次；条件分支应交给 `Show` / `Switch`，列表交给 `For`，
   不要依赖 `fn` 重跑。

4. **store 快照读**
   `Text(text=store.count)` 是构造时快照；响应式展示用
   `Text(text=create_memo(lambda: store.count))`。

5. **在 builder 里做副作用 / 读信号**
   控制流 builder 在 untrack 中执行，读取信号不会订阅（构造结果是静态快照）；
   需要持续更新时把 getter 传给子组件属性。

6. **resource 在无窗口环境创建**
   `create_resource` 需要事件循环调度后台任务：在组件工厂/`render` 内部创建
   （Window 已存在），或在测试中注入 `scheduler=` / `event_loop=`。

7. **on_cleanup 无 owner**
   在 `create_effect` / `create_memo` / `create_root` / 组件 `on_mount` 之外调用
   会抛 `RuntimeError`（显式失败优于静默泄漏）。

---

## 参考示例

| 主题 | 示例 |
|:---|:---|
| Solid 全特性 Todo（store） | `examples/solid/demo_todo_app.py` |
| 异步应用（resource/Suspense/ErrorBoundary） | `examples/solid/demo_fetch_app.py` |
| 组件组合（@component/Dynamic/Switch） | `examples/solid/demo_composition.py` |
| store 基础 | `examples/core/demo_store.py` |
| resource 基础 | `examples/core/demo_resource.py` |
| 函数组件基础 | `examples/core/demo_function_component.py` |
| 控制流（Show/Switch+Match/For/Index） | `examples/control_flow/` |
| 响应式原语深入 | `docs/GUIDE_reactive.md` |
