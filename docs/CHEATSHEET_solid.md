# Tiny GUI Solid 风格速查表

> SolidJS 概念 ↔ tiny_gui 实现映射（含坑位提示）。完整教程见
> [GUIDE_solid_style.md](GUIDE_solid_style.md)。

## 一站式导入

```python
from tiny_gui.solid import (
    # 响应式原语
    create_signal, create_memo, create_effect, create_root, on_cleanup,
    on, batch, untrack, is_reactive,
    # store
    create_store, produce, reconcile, unwrap,
    # 异步数据
    create_resource,
    # 组件范式
    component, FunctionComponent, Props,
    # 控制流
    Show, Switch, Match, For, Index, Dynamic, Portal, Suspense, ErrorBoundary,
    # widget 与 Window（全量 re-export）
    Window, Text, Button, Row, Column, Input, ListView, ...
)

render(lambda: App(), title="App", width=800, height=600)   # 一行启动
```

## 原语映射

| SolidJS | tiny_gui | 备注 / 坑位 |
|:---|:---|:---|
| `createSignal(v)` | `create_signal(v)` → `(getter, setter)` | 读取必须 `count()`；getter 可传给组件属性自动订阅 |
| `setCount(5)` | `set_count(5)` | 直接赋值；可调用值也能存入 |
| `setCount(c => c + 1)` | `set_count.update(lambda c: c + 1)` | ⚠️ 不用 `set_count(fn)`（歧义）；`.update()` 是唯一更新函数入口 |
| `createMemo(fn)` | `create_memo(fn)` | 懒加载 + 缓存；链式依赖自动追踪 |
| `createEffect(fn)` | `create_effect(fn)` → cleanup | 立即执行一次；返回 disposer |
| `createRoot(fn)` | `create_root(fn)` → disposer | fn 无参（不接收 dispose 参数） |
| `onCleanup(fn)` | `on_cleanup(fn)` | 无 owner 上下文时抛 `RuntimeError` |
| `on(deps, fn)` | `on(deps, fn, defer=)` | ⚠️ 与 `Component.on(event, cb)`（事件注册）同名不同物 |
| `batch(fn)` | `with batch():` | 退出时统一通知 |
| `untrack(fn)` | `untrack(fn)` | 读取不建立依赖 |

## Store 映射

| SolidJS | tiny_gui | 备注 / 坑位 |
|:---|:---|:---|
| `createStore(obj)` | `create_store(obj)` → `(store, set_store)` | 初始值必须是 dict/list |
| `store.a.b` | `store.a.b` | 路径级订阅：改 `a.b.c` 不触发只读 `a.b.d` 的 effect |
| `setStore("a", "b", v)` | `set_store("a", "b", v)` | 路径 set |
| `setStore("a", {x: 1})` | `set_store("a", {"x": 1})` | 浅合并写（逐 key 通知） |
| `setStore(produce(fn))` | `set_store(produce(fn))` | draft 快照批量突变 + 浅 diff 落盘 |
| `setStore(reconcile(data))` | `set_store(reconcile(data))` | 按 `id`/`key` 对齐，未变项保留子代理 |
| `unwrap(store)` | `unwrap(store)` | 原始数据引用（序列化/调试）；写它不通知 |
| `store.items[0]` | `store["items"][0]` | 嵌套 wrapper 缓存在同一 key 上，身份稳定 |
| `store.items = newList` | `store.items = new_list` / `store["items"] = [...]` | 整体替换 → 子代理身份变化（下游重建） |
| — | `store.append/insert/remove/pop/clear` | list 专用就地操作；结构变化通知 `len`/迭代订阅者 |
| `isReactive(store)` | `is_reactive(store)` → `False` | ⚠️ store 不是 getter；`Text(text=store.x)` 是快照 |

## 组件范式映射

| SolidJS | tiny_gui | 备注 / 坑位 |
|:---|:---|:---|
| `function Comp(props) {...}` | `@component` + `def Comp(props): ...` | fn 只执行一次（setup），在 on_mount 中执行 |
| JSX `<Comp label={sig()}/>` | `Comp(label=sig)` | 传 getter 而非值；`props.label` 每次读取重新求值 |
| JSX `<Comp>{child}</Comp>` | `Comp(children=lambda: child)` | thunk；也支持直接传 Component |
| `props.children` | `props.children` | 在 setup 内调用构建 |
| `{sig()}` 静态化 | `create_memo(lambda: ...)` | 普通 lambda 不是响应式值，按静态存储 |
| 组件 `onClick` prop | 构造参数 `on_click=` / `Component.on()` | ⚠️ 事件不走 `on()` 模块函数 |
| `Show` | `Show(builder=..., fallback=..., keyed=)` | 无 `child` 属性，是 builder thunk |
| `Switch`/`Match` | `Switch(cases=[Match(when=, builder=)])` | 旧 `Match(cases=[(cond, fn)])` 形态已删除 |
| `<For>` | `For(each=, key=, builder=)` | builder 支持 `(item)` 或 `(item, index)`（arity 自动探测） |
| `<Index>` | `Index(each=, builder=)` | `item` 是每索引 signal getter；移动不重建行 |
| `<Dynamic component={}>` | `Dynamic(component=..., props={...})` | component 支持响应式 getter |
| `<Portal>` | `Portal(child=..., layer="modal")` | 渲染进 OverlayStack；卸载销毁 |
| `<Suspense fallback={}>` | `Suspense(child=, fallback=)` | resource pending 时切 fallback |
| `<ErrorBoundary fallback={(e)=>}>` | `ErrorBoundary(child=, fallback=lambda e: ...)` | `reset()` 恢复；不捕获事件回调异常 |

## 异步资源映射

| SolidJS | tiny_gui | 备注 / 坑位 |
|:---|:---|:---|
| `createResource(fetcher)` | `create_resource(fetcher)` → `(data, controls)` | 需要事件循环：在 Window 存在后创建，或注入 `scheduler=`/`event_loop=` |
| `createResource(source, fetcher)` | `create_resource(fetcher, source=sig)` | source 变化自动重拉，fetcher 收到最新值 |
| `data()` | `data()` | pending 期间为 initial/None；读取注册 Suspense 边界 |
| `data.loading` | `data.loading()` | 信号 getter（可直接绑定组件属性） |
| `data.error` | `data.error()` | 信号 getter；fetcher 异常写入 |
| `data.latest` | `data.latest()` | 重拉期间保持最近成功值 |
| `refetch()` | `controls.refetch()` / `data.refetch()` | 使用最近一次 source 值 |
| `mutate(v)` | `controls.mutate(v)` | 本地写值，不发请求，作废在途结果 |
| `resource === undefined` 抛待定 | Suspense 边界切 fallback | Python 无 throw-promise：pending 注册表方案 |

## 坑位速查

| 坑 | 症状 | 解法 |
|:---|:---|:---|
| 传普通 lambda 当动态值 | 渲染函数 repr、永不更新 | 用 `create_memo` / signal getter |
| `Text(text=store.x)` | 快照，不随 store 更新 | `Text(text=create_memo(lambda: store.x))` |
| builder 内直接读信号 | 不订阅、不更新（快照） | 把 getter 传给子组件属性（builder 在 untrack 中执行） |
| `on_cleanup` 在无 owner 处调用 | `RuntimeError` | 放进 `create_effect`/`create_memo`/`create_root`/`on_mount` |
| resource 在 Window 前创建 | `no event_loop available` | 在 `render` 的 root 工厂内创建（Window 先建） |
| `set_count(fn)` 想走更新函数 | 存入了函数对象 | 用 `set_count.update(fn)` |
| 表单开关 vs 控制流 Switch | 拿到错误的 Switch | `tiny_gui.ui.Switch` = 表单开关；`tiny_gui.solid.Switch` = 控制流 |
| store 里用 `keys`/`items`/`get` 作为 key | 方法遮蔽 key | 改用 `store["keys"]` 访问（`__getitem__` 不走方法查找） |
| effect 内写自身依赖的信号 | `RuntimeError: 反馈循环` | 用 `untrack` 包裹读取或调整写入时机 |
