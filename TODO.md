# TODO — SolidJS 风格 API 对齐改造

> 来源：SolidJS 对齐改造规划（2026-09-24 讨论定稿）
> 前置结论：响应式核心（`core/reactive.py`）已是 SolidJS 风格（`create_signal` 返回
> `(getter, setter)`、`create_effect`、`on`、`batch`、`untrack` 均已对齐），
> 本清单**不推倒重来**，只补齐「使用体验层」的缺口：
> createStore / createResource+Suspense+ErrorBoundary / 函数组件+惰性 Props / 控制流 API 对齐 / 声明式属性。
> **不留兼容性设计**：旧 API 直接改名/替换（`create_computed`→`create_memo`、`ForEach`→`For`、
> `Match(cases=...)`→`Switch`+`Match`），测试/demo/文档/AGENTS.md 同批次全库更新，无 deprecated 别名。
> 上一轮「核心设计整改清单」（P0–P2）已全部完成，详见 git history。
> 状态：`[ ]` 未开始 · `[~]` 进行中 · `[x]` 已完成
> 每项完成后必须通过质量门禁：
> `uv run ruff check src tests examples` → `uv run mypy src` → `uv run pytest`

---

## 执行状态总览（本轮执行记录）

| 里程碑 | 状态 | 说明 |
|:---|:---|:---|
| M0（改名与控制流形态） | ✅ 完成 | M0-1 ~ M0-5；旧名 grep 清零 |
| M1（createStore） | ✅ 完成 | M1-1 ~ M1-4 |
| M2（resource + Suspense + ErrorBoundary） | ✅ 完成 | M2-1 ~ M2-4 |
| M3（函数组件 + Index/Dynamic/Portal） | ✅ 完成 | M3-1 按依赖说明提前至 M2 前实现；M3-2 ~ M3-4 |
| M4（门面 + 文档 + showcase） | ✅ 完成 | M4-1 ~ M4-3 |
| M5-1（reactive_attr descriptor） | ✅ 完成 | descriptor + binding 协议 + 13 项测试 |
| M5-2（全量 widget 迁移） | ✅ 完成 | display / form / navigation / feedback / layouts / effects / chart 全量批次；净减 ~2000 行 |
| M5-3（AGENTS §11/§12 重写） | ✅ 完成 | §11/§12 重写（声明式属性 + 手写例外）+ CHEATSHEET_component_properties 同步 |

**质量门禁当前基线（全部通过）：**

- `uv run ruff check src tests examples` → 0 错误
- `uv run mypy src` → 0 错误（168 个源文件）
- `uv run pytest` → 4855 passed, 2 skipped
- 全部 101 个 demo 在 headless 后端冒烟通过（超时=进入事件循环视为成功）

**旧名/旧形态 grep 清零项：** `create_computed|ComputedNode`、`ForEach`、`Match(cases`、`demo_foreach` 均为 0。

**本轮提交（由旧到新）：**

```
622e9d5 M0: API 改名与控制流形态对齐（create_memo / For / Switch+Match / Show fallback+keyed）
af110f4 M1: createStore 细粒度 Proxy store（StoreNode/produce/reconcile/unwrap）+ For store 集成 + demo
f4fdad4 M3-1: create_root / on_cleanup（owner 清理机制 + 组件生命周期 owner）
08b7d29 M2: createResource + Suspense + ErrorBoundary（异步数据层 + 边界组件 + demo）
a3f8429 M3: 函数组件范式（@component/Props）+ Index/Dynamic/Portal + demos
75e9b81 M4: solid 门面 + GUIDE/CHEATSHEET 文档 + examples/solid showcase + AGENTS §21-23
22b8e22 M5-1 + M5-2 试点：reactive_attr descriptor + Tag 迁移 + 迁移 checklist
9b5d7a4 M5-2 display 批次（部分）：Avatar/Divider/Icon 迁移 reactive_attr
0ae0972 M5-2 状态更新：display 批次部分完成与剩余批次清单
```

**剩余工作：**

1. ~~M5-2 剩余批次~~ → ✅ 本轮完成（display/form/navigation/feedback/layouts/effects/chart）。
2. ~~M5-3~~ → ✅ 本轮完成（AGENTS §11/§12 重写 + CHEATSHEET 同步）。

**本轮提交（M5-2 剩余 + M5-3）：**

```
2c1befd M5-2 display 批次：button/text/progress/badge/image/carousel/collapse/timeline/tree/transition/animated_props/svg/icon/tag 迁移 reactive_attr + 清除 super 前置初始化
817055a M5-2 其余批次：chart/show 迁移 reactive_attr + Window 前置初始化合法例外注释
8e041c4 M5-2 display：Card.shadow 迁移 reactive_attr
1afaebf M5-2 兼容修复 + M5-3 文档：Component kwargs 接受 descriptor；AGENTS §11/§12 重写；CHEATSHEET_component_properties 同步；demo bg_color→color
3edf616 M5-2 回归修复：convert_enum 透传响应式 getter（枚举属性响应式绑定）+ 测试锁定
55b589b Merge m52/form-a（Checkbox/Radio/Switch/Rate/Slider + _time_panel）
5439c7e Merge m52/form-b（Input/Select/Transfer/Pickers + super 前置清理）
37370ff Merge m52/nav-feedback（navigation/feedback 63 个属性）
a50fe77 Merge m52/layouts-effects（layouts/effects 66 个属性）
3b5af1a 修复 demo_animation_declarative：AnimatedProps 目标属性保持 bg_color
```

**明确的收尾留项（非 M5-2 范围）：**

- `ui/display/virtual_table/*` mixins 的机械属性（`stripe`/`border`/`row_height`/`header_height`/`tooltip_enabled`/`empty_tip`）未迁移：该包为 Mixin 宿主结构且 mypy 有专项 override 基线，留待「Mixin 宿主属性专项重构」一并处理（见「本地质量门禁」表说明）。
- `Component.visible` / `Component.enabled`（基类基础设施）与数据节点类（`TimelineItem.type`/`TableColumn.*`/`NotificationItem.type`）保持手写，不属于 widget 迁移范围。

---

## 设计决策记录（已定稿，执行时不再讨论）

| # | 决策 | 说明 |
|:---|:---|:---|
| D1 | 核心函数**直接改名**，不留别名 | `create_computed` → `create_memo`（内部 `ComputedNode` → `MemoNode` 同步改名）；全库引用同一里程碑内更新完毕，`grep` 旧名清零 |
| D2 | `set_count.update(fn)` 保留 | 不改为 Solid 的 `setCount(fn)`；Python setter 必须允许存可调用值本身，显式 `.update()` 消除歧义（合理偏差，文档说明） |
| D3 | `Component.on()`（DOM 事件注册）与模块级 `on()`（响应式依赖包装）**共存** | 一个是方法一个是模块函数，无实际冲突；新文档必须写清区别（Solid 用 `onClick={}` 属性传事件，tiny_gui 用 `on_click=` 参数 + `Component.on()` 方法） |
| D4 | widget **保持类实现**（= Solid 的内建 HTML 元素），函数组件只做**组合与复用** | 60+ widget 资产零重写；类体系不为"用户继承扩展"过度设计 |
| D5 | store 与 property 的绑定模式：`Text(text=create_memo(lambda: store.x.y))` | 不引入 `store.ref()` 之类的新概念；memo 内读取 proxy 自动建立路径订阅 |
| D6 | Suspense 用 **pending 注册表**方案 | Python 无 throw-promise 机制；resource 在 Suspense 边界内被读取 → 注册 pending → 边界切 fallback |
| D7 | 控制流旧形态**直接替换** | `ForEach` 类改名 `For`；旧 `Match(cases=[...])` 单组件删除，替换为 `Switch`+`Match` 描述符形态；使用方（tests/examples/docs/AGENTS.md）同批次更新 |
| D8 | M5 widget **全量迁移**（分批提交） | 结束态 = 所有 widget 用声明式属性；按目录分批提交、每批跑全量测试；AGENTS.md 旧样板规则在 M5-3 删除 |
| D9 | 明确不做 | JSX 编译器（Python 构造树 = 模板克隆等价物）、SSR/hydration、重写 reactive 核心、重写平台层 |

## 待实现期敲定的设计点（均有默认方案，执行时如需偏离须在 PR 说明）

| 设计点 | 默认方案 |
|:---|:---|
| For + store 行更新粒度 | 字段级更新靠 memo 模式文档化（builder 内 `create_memo(lambda: item["text"])`）；行级重建 opt-in（`row_reactive=True`） |
| For builder 参数个数 | 框架按 `inspect.signature` 探测 arity：builder 可写 `(item)` 或 `(item, index)`（设计化的人机工学，非兼容垫片；Solid For 同样传 `(item, index)`） |
| FunctionComponent 的构建时机 | `on_mount` 中执行 fn（owner 树已建立，fn 内 `create_effect` 自动归属组件生命周期） |
| Index 的 item 形态 | 每索引一个 `create_memo` getter，可直接传给组件 property 自动绑定 |
| reconcile 的 diff 深度 | 对齐 Solid reconcile：浅层 diff + 引用保留（key 相等且内容相等则不替换子代理） |
| ErrorBoundary 的捕获范围 | 子树内 effect 异常（owner 链 error handler 路由）+ 控制流 builder 异常；不捕获用户事件回调异常 |

---

## M0 — API 改名与控制流形态对齐（先行统一命名，后续里程碑全部使用最终名）

> 机械性最强的里程碑，先行完成避免 M1-M4 期间新旧名混用。

### [x] M0-1 `create_computed` → `create_memo` 全库改名
> 完成：`create_memo`/`MemoNode` 全库改名（src/tests/examples/docs/AGENTS.md/README.md）；`_reactive_type` 同步为 `"memo"`；`get_reactive_type` 文档/测试更新。验收 grep（`create_computed|ComputedNode`）清零，全量测试绿。

- **目标**：核心函数与内部类直接改名对齐 Solid `createMemo`，全库引用同步更新。
- **位置**：`src/tiny_gui/core/reactive.py`（`create_computed` → `create_memo`、
  `ComputedNode` → `MemoNode`、docstring 同步）；`core/__init__.py` 导出；
  全库引用更新：`tests/`、`examples/`、`docs/GUIDE_reactive.md`、
  `docs/CHEATSHEET_reactive.md`、`AGENTS.md`（§4 等章节多处）。
- **设计要点**：
  1. 纯改名，行为零变化（懒加载 + 缓存 + 链式依赖追踪语义不动）。
  2. `_collect_effects` 等内部引用同步更新。
- **验收标准**：
  - `grep -r "create_computed\|ComputedNode" src tests examples docs AGENTS.md` 清零。
  - 全量测试绿（行为断言不变，仅 API 名替换）。

### [x] M0-2 `ForEach` → `For` 改名 + builder 标准签名
> 完成：类改名 `For`（文件保持 `ui/control_flow/for_each.py`），demo 重命名 `demo_foreach.py` → `demo_for.py`；arity 探测（`inspect.signature`）沿用并补「探测失败 warning」；新增双签名测试（单参/双参/index 渲染与移动重建/探测失败告警）。验收 grep（`ForEach`）清零，全量测试绿。

- **目标**：类名对齐 Solid `For`；builder 支持 `(item)` 或 `(item, index)` 两种签名
  （arity 探测，见设计点表）。
- **位置**：`src/tiny_gui/ui/control_flow/for_each.py`（类改名 + builder arity 探测）；
  `ui/__init__.py` / `ui/control_flow/__init__.py` 导出更新；全库引用更新：
  `tests/ui/control_flow/`、`examples/`（含 `demo_foreach.py` 及所有用到 ForEach 的 demo）、
  `docs/GUIDE_control_flow.md`、AGENTS.md。
- **设计要点**：
  1. 复用策略（keyed 复用/重复 key 处理/`_DuplicateKey`）行为不动。
  2. arity 探测：`inspect.signature(builder)` 参数个数 ≥2 时传 `(item, index)`，
     否则传 `(item)`；探测失败按单参处理并 warning。
- **验收标准**：
  - `grep -r "ForEach" src tests examples docs AGENTS.md` 清零（demo 文件名 `demo_foreach.py`
    重命名为 `demo_for.py` 一并处理）。
  - 新增双签名测试：单参/双参/带 index 的序号渲染正确性。

### [x] M0-3 `Match(cases=...)` → `Switch` + `Match` 重构（删除旧形态）
> 完成：`Match` 降级为 dataclass 描述符（`when`/`builder`），新增 `Switch` 组件（吸收旧 cases 语义：分支重建、untrack builder、None=else、builder 返回 None 继续尝试后续分支，另加 `fallback` 兜底）；旧单组件 Match 删除。因 `tiny_gui.ui.Switch` 为表单开关占用，控制流 Switch/Match 从 `tiny_gui.ui.control_flow` 导出（ui 顶层不 re-export）。新增 `tests/ui/control_flow/test_switch.py`，`Match(cases` grep 清零，全量测试绿。

- **目标**：形态对齐 Solid：
  ```python
  Switch(
      fallback=lambda: Text("其他"),
      cases=[
          Match(when=is_loading, builder=lambda: Text("加载中")),
          Match(when=is_error,   builder=lambda: Text("出错")),
      ],
  )
  ```
  `Match` 降级为轻量描述符（dataclass：`when` / `builder`），`Switch` 是控制组件
  （吸收现有 cases 实现：分支重建语义、untrack builder、None=else 逻辑保留）。
- **位置**：重构 `src/tiny_gui/ui/control_flow/match.py`（新文件 `switch.py` 亦可，
  由执行者按目录结构判断，倾向 `switch.py` + `match.py` 拆分）；`ui/control_flow/__init__.py`
  导出更新；使用方全库更新：`tests/ui/control_flow/`、`examples/control_flow/demo_match.py`
  （重写为 Switch 用法）、`docs/GUIDE_control_flow.md`、AGENTS.md 引用。
- **设计要点**：
  1. 旧 `Match` 单组件类**删除**，不保留 deprecated 形态（D7）。
  2. `Switch.cases` 收 `List[Match]`；`fallback` 收 builder thunk（默认 None = 不显示）。
  3. 分支重建语义对齐现状："命中分支"变化才销毁重建；同分支内条件值变化不重建。
- **验收标准**：
  - `grep -r "Match(cases" src tests examples docs` 清零；旧 Match 类不再存在。
  - 新增 `tests/ui/control_flow/test_switch.py`：响应式切换/fallback/untrack 语义/
    嵌套 Switch。

### [x] M0-4 `Show` 补 `fallback` / `keyed`
> 完成：Show 新增 `fallback`（假值时占位 builder，互斥切换、销毁清理）与 `keyed`（builder 接收 when 当前值；值变化即重建；按 `inspect.signature` 探测 arity，无参 builder 仍无参调用，对齐 Solid `child.length > 0`）；`builder`/`fallback`/`keyed` 补齐 property setter。新增 `tests/ui/control_flow/test_show_fallback_keyed.py`，全量测试绿。

- **目标**：对齐 Solid Show 标配：
  ```python
  Show(when=user_signal, keyed=True, builder=lambda u: Text(u["name"]),
       fallback=lambda: Text("未登录"))
  ```
- **位置**：`src/tiny_gui/ui/control_flow/show.py`；使用方更新（`demo_show.py` 补示例）。
- **设计要点**：
  1. `fallback`：条件为假时调用 builder 构建占位子组件（与主 child 同一套
     `_create_child/_destroy_child` 机制，互斥切换）。
  2. `keyed=True` 时 builder 收到 `when` 的当前值（Solid keyed Show 语义）；
     默认 `keyed=False` 保持现有 builder 无参调用。
- **验收标准**：
  - 新增 `tests/ui/control_flow/test_show_fallback_keyed.py`：fallback 切换/销毁清理、
    keyed 传值、非 keyed 回归。
  - 质量门禁全绿。

### [x] M0-5 M0 全库引用清理与回归
> 完成：`create_computed|ComputedNode`、`ForEach`、`Match(cases`、`demo_foreach` 全库 grep 清零；`uv run ruff check` / `uv run mypy src`（0 错误）/ `uv run pytest`（4709 passed, 2 skipped）全绿；83/83 个 demo 在 headless 后端冒烟通过（超时=进入事件循环视为成功）。

- **目标**：确认 M0-1~M0-4 的改名/重构无遗漏引用；文档与 AGENTS.md 中所有旧名清零。
- **验收标准**：
  - 旧名 grep 清零（M0-1/M0-2/M0-3 各自的验收 grep 汇总）；
  - `uv run ruff check src tests examples` → `uv run mypy src` → `uv run pytest` 全绿；
  - 全部现有 demo 在 headless 后端可冒烟运行。

---

## M1 — createStore：细粒度 Proxy store

> 对齐 SolidJS `createStore`。消除不可变更新的样板代码（现状：
> `set_todos([{**t, "done": True} for t in todos()])` → 目标：`todos[0].done = True`）。

### [x] M1-1 `core/store.py`：StoreNode 代理与路径级通知
> 完成：新增 `core/store.py`（`StoreNode` 代理 + 每节点 key 值信号 + 结构版本信号，复用 reactive 的 SignalNode 通知/批量/主线程机制）；嵌套容器懒包装且按 key 缓存（身份稳定）；整体替换丢弃旧 wrapper 并递归通知后代订阅者；`is_reactive(store)` 为 False；`is_store`/`StoreNode` 类型守卫。核心测试 30 项（路径精确性/身份/结构信号/batch/主线程断言）全绿。

- **目标**：`create_store(initial)` 返回 `(store, set_store)`；`store` 为响应式代理，
  在 tracking scope（`create_memo` / `create_effect`）内读取自动建立**路径级订阅**，
  写入只通知订阅了该路径（及其结构版本）的订阅者。
- **位置**：新增 `src/tiny_gui/core/store.py`；`core/__init__.py` 导出
  `create_store / produce / reconcile / unwrap`。
- **设计要点**：
  1. `StoreNode` 包装 dict / list：`__getattr__`/`__getitem__`（dict）、`__getitem__`/`__setitem__`、
     `__setattr__`、`append`/`insert`/`remove`/`pop`/`__delitem__`（list）走 trap。
     嵌套 dict/list 在首次访问时懒包装为子 StoreNode，**每节点缓存 wrapper** 保证
     `store["todos"][0] is store["todos"][0]`（keyed 复用与用户态身份判定的前提）。
  2. 每节点维护：子路径订阅表（`(node, key) → subs`）+ 自身结构版本号（`append/remove` 等
     结构变化 bump，`len()` / 迭代读取订阅结构版本）。
  3. 读取语义对齐 `core/reactive.py`：读取时若处于追踪上下文则注册当前订阅者；
     主线程断言与 reactive.py 一致。
  4. `is_reactive(store)` 返回 False（store 不是 getter）——绑定模式见 D5，文档明确
     `Text(text=store.x)` 是构造时快照（非响应式）。
  5. 与 batch 集成：`with batch():` 内多次突变退出时统一通知。
- **验收标准**：
  - 新增 `tests/core/test_store.py`：路径通知精确性（改 `a.b.c` 不触发只订阅 `a.b.d` 的 effect）、
    嵌套懒包装身份稳定、list 结构变化通知 `len` 订阅者、dict/list 混合、快照读语义、
    batch 合并通知、主线程断言。
  - 质量门禁全绿。

### [x] M1-2 `set_store` 路径 setter + `produce` / `reconcile` / `unwrap`
> 完成：`set_store(*path, value)` 路径 set / dict 浅合并写；`produce(fn)` draft 快照 + 浅 diff 落盘（内部 batch 统一通知）；`reconcile(data)` 引用保留式替换（list 支持按 `id`/`key` 字段对齐重排，未变项保留代理）；`unwrap` 返回原始引用。`core/__init__.py` 导出 `create_store / produce / reconcile / unwrap / is_store / StoreNode`。追加测试（路径 setter 各形态、produce 精确通知、reconcile 引用保留、unwrap 不通知）全绿。

- **目标**：对齐 Solid `setState` 家族：
  ```python
  todos, set_todos = create_store([...])
  set_todos(0, "done", True)                    # 路径 set
  set_todos(0, {"done": True, "text": "..."})   # 合并写
  set_todos(produce(lambda draft: draft.append(item)))   # draft 风格批量突变
  set_todos(reconcile(new_list))                # 引用保留式整体替换
  raw = unwrap(todos)                           # 裸访问（无订阅、无通知）
  ```
- **位置**：`src/tiny_gui/core/store.py`。
- **设计要点**：
  1. `produce(fn)` 返回特殊标记对象，`set_store` 识别后在 draft（可写快照）上执行 fn，
     结束后与原树做浅 diff 并落盘通知（Solid produce ≈ immer）。
  2. `reconcile(data)` 返回标记对象，替换整体数据时按 key/索引做浅层 diff，
     内容未变的子代理保留原 wrapper（引用保留，避免下游订阅全部失效重建）。
  3. `unwrap(store)` 返回原始数据引用（脱离代理），文档标注仅用于序列化/调试。
- **验收标准**：
  - `tests/core/test_store.py` 追加：路径 setter 各形态、produce 批量突变后精确通知、
    reconcile 引用保留断言（未变项 `is` 同一代理）、unwrap 不产生通知。
  - 质量门禁全绿。

### [x] M1-3 `For` 集成 store 列表
> 完成：`For.each` 识别 StoreNode（`is_store` 守卫）；内部 `create_effect(detached=True)` 订阅结构（len + index 信号 + 逐项 key），builder 在 untrack 中执行（字段突变不触发重建，draft 行内 memo 承担细粒度更新）；行身份按 `unwrap` 后的原始对象判定（整体替换重建行、key 对齐移动复用行）；`unmount`/数据源切换清理订阅。新增 `tests/ui/control_flow/test_for_store.py`（11 项）全绿。

- **目标**：`For(each=todos, key=..., builder=...)` 直接接 store 列表代理——
  结构变化（增删移动）自动增删子组件；行内字段突变**不重建整列表**；
  item 引用稳定（keyed 复用天然成立）。
- **位置**：`src/tiny_gui/ui/control_flow/for_each.py`；
  参考 `src/tiny_gui/core/binding.py`、`ui/core.py` `_wrap_property_setter`。
- **设计要点**：
  1. `each` setter 识别 StoreNode 列表（`isinstance` 检测，store proxy 模块导出类型守卫），
     内部 `create_effect` 订阅列表结构（长度 + 逐项 key 读取），结构变化走现有 keyed diff 通道。
  2. 行内字段突变：默认不重建行（item 代理身份未变 → 现有复用规则天然跳过重建）；
    精细更新由 builder 内 memo 模式承担（D5，demo 展示该写法）。
  3. `each` 传普通 signal getter 的现有行为不变（回归保护）。
- **验收标准**：
  - 新增 `tests/ui/control_flow/test_for_store.py`：append/remove/移动只增删对应子组件
    （计数断言）、字段突变不触发行重建但触发行内 memo 更新、unmount 清理订阅。
  - 现有 `tests/ui/control_flow/` 全绿（非 store 数据源零回归）。

### [x] M1-4 store 演示 demo
> 完成：`examples/core/demo_store.py`（Todo 增删勾选/路径 set/合并写/produce/reconcile/unwrap/过滤），与 `demo_for.py` 不可变更新版对照；headless 冒烟通过；README 示例索引已更新。

- **目标**：`examples/core/demo_store.py`：Todo 列表（增删/勾选/过滤）全部用 store 重写，
  与 `demo_for.py` 的不可变更新版对照展示代码量差异；包含 produce/reconcile/unwrap 示例。
- **验收标准**：demo 可运行；ruff/mypy 对 examples 通过。

---

## M2 — createResource + Suspense + ErrorBoundary

> 对齐 SolidJS 异步数据层。「对接数据后端」的框架支持：fetcher 由应用编写
> （网络/数据库/文件均可），框架负责后台执行、主线程回填、加载/错误状态、Suspense 切换。

### [x] M2-1 `core/resource.py`：create_resource 状态机
> 完成：新增 `core/resource.py`（Resource 可调用对象 + loading/error/latest 信号 getter + ResourceControls refetch/mutate/dispose）；IDLE→PENDING→COMPLETED|FAILED；后台线程 + 主线程回填（默认 `run_in_background`，可注入 scheduler/event_loop）；source 变化自动重拉；后发请求胜出（token 作废过期结果）；异常写 error 节点并沿创建时捕获的 owner 链 error_handler 上报；owner 归属 dispose 防泄漏。新增 `tests/core/test_resource.py`（12 项，含真实 EventLoop 后台线程回主线程集成测试）全绿。

- **目标**：
  ```python
  data, controls = create_resource(fetch_todos)              # 或 source=selected_id_signal
  data()          # 当前值；首次 pending 中为 None
  data.loading / data.error / data.latest    # 附加信号 getter
  controls.refetch() / controls.mutate(v)    # 重拉 / 本地覆盖（乐观更新）
  ```
- **位置**：新增 `src/tiny_gui/core/resource.py`；复用
  `core/event_loop.py`、`core/background.py`（后台线程 + 主线程 marshal）。
- **设计要点**：
  1. 状态机 `IDLE → PENDING → (COMPLETED | FAILED)`；`fetcher(source_value)` 在后台线程执行，
     完成后经现有调度器回主线程写值（写路径断言主线程，见 reactive.py 约定）。
  2. `resource` 为可调用对象：在 tracking scope 内读取订阅 value 节点；
     pending 期间读取时沿 `_current_owner` 链查找最近 Suspense 边界并注册 pending（D6）。
  3. `source` 参数：signal getter；用 `create_effect(on(source, ...))` 监听变化触发重拉，
     fetcher 收到最新 source 值。
  4. `mutate(v)` 本地写值不触发 fetch；`refetch()` 强制重拉；并发保护：后发请求完成时
     先发请求未返回 → 采用后发结果（Solid 语义）。
  5. 异常路由：fetcher 抛出的异常写入 error 节点（不静默吞），同时通知 owner 链上的
     ErrorBoundary（M2-3）。
- **验收标准**：
  - 新增 `tests/core/test_resource.py`：状态流转、source 变化重拉、mutate/refetch、
    后发先至竞态、error 写入、主线程回填断言、unmount/owner dispose 后不再写值（防泄漏）。
  - 质量门禁全绿。

### [x] M2-2 `ui/control_flow/suspense.py`：Suspense 组件
> 完成：新增 `Suspense`（child/fallback builder thunk，layout 透传）；pending 注册表机制：`suspense_scope`（child builder 执行期间压栈，最近边界优先）+ resource 读取/pending 变化时注册与通知；边界维护 pending 集合，空 ⇄ 非空翻转切 fallback/child；嵌套边界各自处理（内层 pending 不影响外层）；fallback 期间旧 child 已卸载（无僵尸订阅）。新增 `tests/ui/control_flow/test_suspense.py`（7 项）全绿。

- **目标**：子树内存在 pending resource → 销毁子组件、显示 `fallback`；全部完成 → 重建子组件。
  ```python
  Suspense(fallback=lambda: Spinner(), child=lambda: TodoList(data))
  ```
- **位置**：新增 `src/tiny_gui/ui/control_flow/suspense.py`。
- **设计要点**：
  1. pending 集合挂在组件自身（owner 标记），resource 读取时沿 owner 链注册/注销；
    集合空 ⇄ 非空 翻转时切换 fallback/child（builder 模式，与 Show 一致）。
  2. 嵌套 Suspense：注册到**最近**边界（owner 链最近优先）；外层边界统计时聚合内层
    是否仍有 pending（实现期用最简单正确的语义，测试锁定）。
  3. child/fallback 均为 builder thunk（默认插槽约定），layout 约束透传（控制流不承担布局）。
- **验收标准**：
  - 新增 `tests/ui/control_flow/test_suspense.py`：pending 进入切 fallback、完成切回、
    嵌套边界归属、fallback 期间子组件已卸载（无僵尸订阅）。
  - 质量门禁全绿。

### [x] M2-3 `ui/control_flow/error_boundary.py`：ErrorBoundary 组件
> 完成：`Owner` 新增 `error_handler` 挂载点，`_safe_execute` 异常沿 owner 链路由（命中边界不再仅记日志，未命中行为保持现状）；新增 `ErrorBoundary`（child/fallback(e) builder、边界 owner + owner_scope 挂 handler、builder 构造异常捕获、`error()` 信号 + `reset()` 恢复、嵌套最近优先、不捕获用户事件回调异常并文档说明）。新增 `tests/ui/control_flow/test_error_boundary.py`（9 项，含 resource 抓取失败路由、无边界回归）全绿。

- **目标**：
  ```python
  ErrorBoundary(fallback=lambda e: Text(f"出错: {e}"), child=lambda: TodoList(data))
  ```
  子树内 effect / 控制流 builder 抛异常 → 销毁子组件、显示 fallback(e)。
- **位置**：新增 `src/tiny_gui/ui/control_flow/error_boundary.py`；
  改造 `core/reactive.py` 的 `_safe_execute`（错误处理器沿 owner 链路由）。
- **设计要点**：
  1. `Owner` 增加可选 `error_handler` 挂载点；`_safe_execute` 捕获异常时先查 owner 链上的
    handler，命中则交给边界处理（不再仅记日志）；未命中行为保持现状（日志 + 继续其他 effect）。
  2. 边界恢复语义：异常状态自身也是信号，允许通过重置接口恢复重建（`reset()`）。
  3. 不捕获用户事件回调内异常（与 Solid ErrorBoundary 范围一致，文档写明）。
- **验收标准**：
  - 新增 `tests/ui/control_flow/test_error_boundary.py`：effect 异常切换 fallback、
    reset 恢复、嵌套边界最近优先、无边界时行为回归（日志吞异常不中断其他 effect）。
  - `tests/core/` 现有 reactive 测试零回归。

### [x] M2-4 resource + suspense 演示 demo
> 完成：`examples/core/demo_resource.py`（慢速 fetcher + Suspense fallback + mutate 乐观更新/refetch + source 驱动重拉 + ErrorBoundary 注入故障与重试）；headless 冒烟通过；README 示例索引已更新。

- **目标**：`examples/core/demo_resource.py`：模拟慢速 fetcher（线程 sleep）+
  Suspense fallback + ErrorBoundary（可注入失败的 fetcher）+ refetch/mutate 乐观更新。
- **验收标准**：demo 可运行；headless 后端下自动测试路径可复用（供 CI 冒烟）。

---

## M3 — 函数组件 + Index / Dynamic / Portal

> Solid 使用方式的核心：**组件函数 = setup，只执行一次**；props 惰性求值实现
> 父→子响应式透传（父组件不重跑）。

### [x] M3-1 `core/reactive.py`：补 `create_root` / `on_cleanup`
> 完成：`Owner` 新增 `on_cleanup` 注册表 + `_run_cleanups`；effect 重跑/memo 重算前执行、dispose 级联执行；`create_root(fn)` 返回 disposer（独立 owner 作用域）；`on_cleanup(fn)` 无 owner 时 RuntimeError；组件 `on_mount` 经组件生命周期 owner（`create_owner` + `owner_scope`）支持 on_cleanup，卸载时 dispose 且重新挂载重新注册。核心导出 `create_root`/`on_cleanup`。新增 `tests/core/test_create_root_on_cleanup.py`（9 项）全绿。本项按依赖说明提前至 M2 之前实现。

- **目标**：
  - `dispose = create_root(fn)`（fn 在独立 owner 下执行，返回 disposer；脱离组件树的生命周期入口）
  - `on_cleanup(fn)`：注册清理函数到**当前 owner**（effect 重跑前 / owner dispose 时执行）；
    在 `create_effect`、`create_memo`、组件 mount 上下文内可用。
- **位置**：`src/tiny_gui/core/reactive.py`；`core/__init__.py` 导出。
- **设计要点**：复用现有 Owner 树清理机制（`_owned` / dispose 级联）；`on_cleanup` 在无
  current owner 时 raise（显式失败优于静默泄漏）。**本项是 M2-2 / M2-3 / M3-2 的公共
  前置（owner 链机制），可提前至 M2 之前实现。**
- **验收标准**：新增测试：create_root 作用域隔离与 dispose 级联清理、on_cleanup 在
  effect 重跑/组件卸载时触发、无 owner 时报错。

### [x] M3-2 `ui/function_component.py`：`@component` + Props + FunctionComponent
> 完成：新增 `ui/function_component.py`（`@component` 工厂 / `Props` 惰性求值 + children 插槽 / `FunctionComponent` 在 on_mount 执行 fn）；fn 恰好执行一次，props 响应式 getter 每次读取重新求值（父 fn 不重跑），普通 callable warning 原样返回，返回值非 Component 抛 ValueError；fn 内 `create_effect`/`on_cleanup` 经组件生命周期 owner 自动清理；重挂载重建；layout 约束透传。顺带修复框架缺陷：`bind()` 首参数名与属性名 `component` 冲突（改名 `target`）。新增 `tests/ui/test_function_component.py`（15 项）全绿。

- **目标**：
  ```python
  @component
  def LabeledCounter(props):
      # fn 只执行一次（setup）；props.label 每次读取重新求值 → 父→子响应式透传
      count, set_count = create_signal(props.initial or 0)
      return Row(children=[
          Text(text=create_memo(lambda: f"{props.label}: {count()}")),
          Button(text="+", on_click=lambda: set_count.update(lambda c: c + 1)),
      ])

  root = LabeledCounter(label="计数", initial=5)   # 工厂调用，返回 Component
  ```
- **位置**：新增 `src/tiny_gui/ui/function_component.py`；`ui/__init__.py` 导出 `component`。
- **设计要点**：
  1. `@component` 包装 `fn(props) -> Component` 为工厂 `(*args, **kwargs) -> FunctionComponent`；
     kwargs 进 Props（静态值或响应式 getter）。
  2. `Props.__getattr__`：值是 `is_reactive` getter → 调用求值（每次读取重新求值）；
     普通 callable → warning 后原样返回（对齐 `Show.when` 的告警先例）；静态值直接返回。
  3. `FunctionComponent(Component)`：`on_mount` 中执行 fn（默认方案见设计点表），
     结果作为唯一 child（`set_bounds_internal` 定位，layout 约束透传，不承担布局）；
     fn 内 `create_effect` 归属组件 owner → unmount 自动清理。
  4. `props.children` 约定：子插槽传 `children=lambda: ...` thunk，fn 内调用构建；
     不做 Solid `children()` 辅助器的柯里化魔法，文档直接展示 thunk 调用。
  5. 重挂载（P2-1 绑定可重建语义）：保留 fn + Props 引用，再次 mount 重建子树。
  6. fn 返回非 Component → 构造期 `ValueError`（防拼写错误静默失败）。
- **验收标准**：
  - 新增 `tests/ui/test_function_component.py`：fn 恰好执行一次（含信号更新后计数不变）、
    props 惰性透传（父信号变 → 子 memo 更新，父 fn 不重跑）、普通 callable 告警、
    children thunk、unmount 清理 effect、重挂载重建、layout 透传约束。
  - 质量门禁全绿。

### [x] M3-3 `Index` / `Dynamic` / `Portal`
> 完成：新增 `ui/control_flow/index.py`（按索引复用行；每索引一个 signal getter 供行内绑定；移动不重建、内容原地更新；支持 (item)/(item, index) 两种 builder 签名）、`dynamic.py`（Component 类/工厂响应式切换，旧子树卸载重建，props 透传）、`portal.py`（mount 入 OverlayStack 指定语义层、unmount 出栈并销毁、child/layer 运行期切换、Window 卸载统一清理）；`ui/control_flow` 与 `tiny_gui.ui` 导出补齐。新增 `test_index.py`（10 项）/`test_dynamic.py`（10 项）/`test_portal.py`（8 项）全绿。

- **目标**：
  ```python
  Index(each=count_signal, builder=lambda item, i: Text(text=item))  # item 为响应式 getter
  Dynamic(component=selected_tab_component, props={...})              # 类型响应式切换
  Portal(child=..., layer="modal")                                    # 子树渲染进浮层栈
  ```
- **位置**：新增 `src/tiny_gui/ui/control_flow/index.py`、`dynamic.py`、`portal.py`。
- **设计要点**：
  1. `Index`（Solid 非 keyed For）：按**索引**复用行；`item` 为每索引 `create_memo`
     getter（可直接传给组件 property 自动绑定）；列表移动时行不重建、索引语义不变
     （与 `For` keyed 的行为差异写进 docstring）。
  2. `Dynamic`：`component` 收 Component 类/工厂或其响应式 getter；变化时卸载旧子树、
     构建新子树（builder 模式）；`props` dict 透传构造参数。
  3. `Portal`：适配现有 `OverlayStack`（§13 浮层契约：入栈即挂载、出栈不卸载）；
     `mount` 时入栈指定语义层、`unmount` 时出栈，销毁权随组件树。
- **验收标准**：
  - 新增 `tests/ui/control_flow/test_index.py`、`test_dynamic.py`、`test_portal.py`
    （Index 索引复用与 item 响应式绑定、Dynamic 切换卸载旧树、Portal 入栈/出栈/销毁）。
  - 质量门禁全绿。

### [x] M3-4 函数组件 + 新控制流演示 demo
> 完成：`examples/core/demo_function_component.py`（函数组件组合 + 子插槽 + Props 惰性透传 + Dynamic + Switch/Match）、`examples/control_flow/demo_index.py`（Index 与 For 对照）；headless 冒烟通过；README 示例索引已更新。

- **目标**：`examples/core/demo_function_component.py`（函数组件组合 + Props 透传 +
  `Dynamic` 切换 + `Switch/Match`）；`examples/control_flow/demo_index.py`。
- **验收标准**：demo 可运行；ruff/mypy 对 examples 通过。

---

## M4 — solid 门面 + 文档 + demo 迁移

> 新 API 层为主推范式：一站式导入入口、完整教程、AGENTS.md 规范收编。

### [x] M4-1 `src/tiny_gui/solid.py`：Solid 风格门面 + `render()` 辅助
> 完成：新增 `tiny_gui.solid`（响应式原语/store/resource/组件范式/控制流显式 re-export + widget 全量经 PEP 562 `__getattr__` 惰性转发，避免与 ui 重名冲突）；`render(root, **window_kwargs)` 便利层（Window 先创建 → 调用 root 工厂 → 子组件挂载 → run，返回退出码 0）。新增 `tests/test_solid_facade.py`（导出清单/全量覆盖/ui Switch 区分/子进程导入冒烟/render 校验/组合用法，6 项）全绿。

- **目标**：
  ```python
  from tiny_gui.solid import (
      create_signal, create_memo, create_effect, create_root, on_cleanup,
      on, batch, untrack, create_store, produce, reconcile, unwrap,
      create_resource, component, For, Index, Show, Switch, Match,
      Dynamic, Portal, Suspense, ErrorBoundary,
      Button, Text, Row, Column, Window, ...,   # widget 与 Window 全量 re-export
  )
  render(lambda: LabeledCounter(label="计数"))   # Window 创建 + 主循环一行启动
  ```
- **位置**：新增 `src/tiny_gui/solid.py`（从 `.core` / `.ui` re-export，遵循 §20 导入方向）。
- **设计要点**：
  1. 门面 `__all__` 分区注释：响应式原语 / 异步数据 / 组件范式 / 控制流 / widget。
  2. `render(root, **window_kwargs)`：root 为 Component 或无参工厂；内部 `Window(content=...)`
     + `run()`；返回退出码。仅为便利层，不引入新机制。
  3. M0 已完成改名，门面纯 re-export 最终名，无别名层。
- **验收标准**：`tests/test_solid_facade.py`：门面导出完整性（对照清单）、
  门面导入不产生循环依赖（`python -c "import tiny_gui.solid"` 冒烟）。

### [x] M4-2 文档：GUIDE_solid_style.md + CHEATSHEET_solid.md
> 完成：新增 `docs/GUIDE_solid_style.md`（函数组件 run-once/Props 惰性透传/store 路径订阅 + D5 绑定/resource+Suspense+ErrorBoundary/控制流对照/「与 SolidJS 的差异」专节：`.update()`、`on` 双语义、无 JSX、无 SSR）；新增 `docs/CHEATSHEET_solid.md`（概念映射表 + 坑位速查）；README 新增「Solid 风格入口」快速开始示例 + `tiny_gui.solid` 导入约定行 + `examples/solid/` 索引。文档中代码示例与实际 API 逐一核对。

- **目标**：
  1. `docs/GUIDE_solid_style.md`：完整教程——函数组件（run-once）、Props 惰性透传、store
     （路径订阅 + For 集成 + 绑定模式 D5）、resource+Suspense+ErrorBoundary、
     控制流对照（For/Index/Show/Switch/Dynamic/Portal）、「与 SolidJS 的差异」专节
     （`.update()`、`on` 双语义 D3、无 JSX、无 SSR）。
  2. `docs/CHEATSHEET_solid.md`：一页映射表 SolidJS 概念 ↔ tiny_gui 实现（含坑位提示）。
  3. README.md「怎么用」改为 Solid 风格示例入口。
- **验收标准**：文档中代码示例与实际 API 逐一核对（导出名、签名、行为）；
  遵循 AGENTS.md 文档分工原则（README=怎么用 / AGENTS=怎么写 / docs=深入学）。

### [x] M4-3 `examples/solid/` showcase + AGENTS.md 规范收编
> 完成：新增 `examples/solid/demo_todo_app.py`（store 全特性：就地增删/路径 set/produce/reconcile/unwrap + For 集成）、`demo_fetch_app.py`（resource+Suspense+ErrorBoundary + source 重拉 + 乐观 mutate）、`demo_composition.py`（函数组件嵌套/子插槽/Props 透传/Dynamic/Switch）；AGENTS.md 新增 §21 函数组件范式 / §22 store 与 resource 使用规范 / §23 `on` 双语义与事件注册，§4 增补函数组件层与 `_wrap_property_setter` 管道边界；目录同步。三个 demo headless 冒烟通过。

- **目标**：
  1. `examples/solid/demo_todo_app.py`：store 版 Todo（M1 全特性）。
  2. `examples/solid/demo_fetch_app.py`：resource + Suspense + ErrorBoundary（M2 全特性）。
  3. `examples/solid/demo_composition.py`：函数组件嵌套组合 + Props 透传 + Dynamic + Switch（M3 全特性）。
  4. AGENTS.md 新增章节：「函数组件范式」（fn run-once、Props 惰性解析只允许在框架层
     Props 内、widget 保持类实现 D4）、「store 与 resource 使用规范」、「`on` 双语义说明」；
     §4 增补函数组件层与 `_wrap_property_setter` 管道的边界说明。
- **验收标准**：三个 demo 在 Windows 后端可运行、headless 后端可冒烟；
  AGENTS.md 更新后与现有章节无冲突（引用关系核对）。

---

## M5 — reactive_attr 声明式属性系统（全量迁移）

> 函数式范式落地后的 widget 实现简化：把 AGENTS.md §11/§12 的"文档约定正确性"
> 移进框架机制。证据：`tag.py` 417 行中 15 个前置字段初始化 + ~10 组 getter/setter
> 样板 ≈ 30-40% 行数。不留旧机制共存，结束态 = 所有 widget 用声明式属性（D8）。

### [x] M5-1 `ui/attributes.py`：`reactive_attr` descriptor
> 完成：新增 `ui/attributes.py`（`ReactiveAttr(Generic[T])` + `reactive_attr()` 工厂）；`__set__` 顺序 = 相等守卫（`__dict__` 惰性存储，无前置初始化）→ enum 转换 → `is_reactive` 检测（响应式走 `bind` 管道、静态直存）→ `invalidates` 路由；`__get__` 返回 T（`reactive_attr(default=...) -> T` 类型化，mypy 0 错误）；`binding.py` 的 `_get_original_setter` 增加 `_raw_setter` 鸭子类型协议（绑定 effect 写解析值，避免 core→ui 反向依赖）；`__init_subclass__` 对 descriptor 天然跳过（测试锁定）。新增 `tests/ui/test_attributes.py`（13 项）全绿。

- **目标**：
  ```python
  class Tag(Widget):
      text     = reactive_attr(default="", invalidates="layout")
      type     = reactive_attr(default=ComponentType.DEFAULT, invalidates="repaint",
                               enum=ComponentType)
      closable = reactive_attr(default=False, invalidates="layout")
      # ... 构造器只需 super().__init__(**kwargs) 后 self.text = text 赋值，
      # 不再需要 super 前置字段初始化（descriptor 存储惰性化）
  ```
- **位置**：新增 `src/tiny_gui/ui/attributes.py`；改造
  `ui/core.py` `__init_subclass__` / `_wrap_property_setter`（声明式属性跳过 setter 包装，
  响应式检测改由 descriptor `__set__` 内部承担，复用 `core/binding.py` 机制）。
- **设计要点**：
  1. `ReactiveAttr(Generic[T])`：`__set_name__` 记录属性名；`__set__` 顺序 =
     相等守卫（读 `instance.__dict__`，`_UNSET` 哨兵 → **消除前置初始化陷阱**）→
     `convert_enum`（enum 参数）→ 存储 → `is_reactive` 检测（响应式 getter 走 bind 管道，
     静态值直存）→ 按 `invalidates` 调 `request_layout()`/`request_repaint()`。
  2. mypy：`__get__` 返回 `T`（类型化 descriptor），`reactive_attr(default=..., ...)`
     返回值标注为 `T` 使类属性注解成立；**0 错误基线不得破**。
  3. `_wrap_property_setter` 对 descriptor 属性天然跳过（非 property 对象）——
     需测试锁定，防止未来回归。
- **验收标准**：
  - 新增 `tests/ui/test_attributes.py`：相等守卫、enum 转换、invalidates 类型路由、
    响应式 getter 绑定/解绑/重挂载（P2-1 语义）、惰性存储无前置字段、
    `is not None` 语义的 `Optional` 属性（`_UNSET` 哨兵 vs None 值）。
  - 质量门禁全绿（mypy 0 错误）。

### [x] M5-2 全量 widget 迁移（分批提交）
> 完成：全部批次迁移完毕（display / form / navigation / feedback / layouts / effects / chart），
> 整体 `src/tiny_gui/ui` 70 files changed, +1290 / −3277（净减 ~2000 行）；每批迁移前后
> `ruff` + `mypy`（0 错误）+ 全量 `pytest` 全绿。
>
> 批次与提交：
> - 试点 `ui/display/tag.py`：7 组手写 property → `reactive_attr`（`closable` 保留手写）；-22.6% 行数。
> - `ui/display/` 首批：`avatar.py` / `divider.py` / `icon.py`。
> - `ui/display/` 其余（本批）：button/text/progress/badge/image/carousel/collapse/timeline/tree/transition/animated_props/svg/icon/tag/card + `virtual_table/__init__.py` super 前置块外移；提交 `2c1befd`/`8e041c4`。
> - `ui/form/`（两批）：Checkbox/Radio/Switch/Rate/Slider + Input/Select/Transfer/DatePicker/TimePicker/DateTimePicker/_picker_base；提交 `55b589b`/`5439c7e`。
> - `ui/navigation/` + `ui/feedback/`：63 个 descriptor；提交 `37370ff`。
> - `ui/layouts/` + `ui/effects/`：66 个 descriptor；提交 `a50fe77`。
> - 其余：`ui/chart/chart.py`（17 个 descriptor）、`ui/control_flow/show.py`（前置字段后移）；提交 `817055a`。
> - 兼容修复：`Component.__init__` kwargs 循环接受 descriptor（`Container(bg_color=...)` 等旧用法）；`convert_enum` 透传响应式 getter（枚举属性响应式绑定回归）；提交 `1afaebf`/`3edf616`。
>
> 结束态验证：AST 扫描确认全部 widget 无「super 前置字段初始化」模式（仅保留 §11 唯一例外：
> `Window` 基类 kwargs 触发 setter、`Dialog`/`Fullscreen` 的 visible 代理、`CheckboxGroup`/`RadioGroup`
> 的 add_child 虚拟钩子、三个 picker 的 `_build_trigger` 虚拟钩子——均已注释说明）。
> 留项：`virtual_table` mixins 机械属性待「Mixin 宿主属性专项重构」（该包有 mypy override 基线）。

- **目标**：`tag.py` 作为参考迁移（样板最典型，迁移后行数下降 ≥ 30%，行为零变化）；
  试点固化 checklist 后按目录分批全量推进（`ui/display/` → `ui/form/` →
  `ui/navigation/` → `ui/feedback/` → `ui/layouts/` → 其余），每批独立提交 + 全量测试。
- **位置**：`src/tiny_gui/ui/display/tag.py`（试点）；后续按目录批次。
- **设计要点**：
  1. 只迁移机械样板属性；setter 内含特殊逻辑的（如 `Tag.closable` 的条件构造关闭图标）
     保留手写 property——`reactive_attr` 不追求 100% 覆盖。
  2. `effective_xxx` / `_SIZE_CONFIG` 层不动（职责正确，见 §6/§17）。
  3. 迁移前后公开 API（property 名、类型、默认值）完全一致——现有测试即回归基线。
- **验收标准**：每批迁移前后 `uv run pytest tests/` 全绿；行数对比记录在提交说明；
  迁移 checklist 追加进 AGENTS.md；结束态 grep 无「super 前置字段初始化」模式的存量 widget。

### [x] M5-3 AGENTS.md §11/§12 重写（旧样板规则删除）
> 完成：§11「属性赋值规范」重写为「声明式属性（reactive_attr 首选）+ 手写 property（含额外逻辑保留）」
> 混合规范：删除构造器三阶段模板与「super 前只允许赋 setter 依赖字段」条款，改为「禁止 super 前置、
> 统一 super 后 setter 前初始化 + 唯一例外（基类 kwargs 循环触发 setter，必须注释）」；保留合法例外
> 清单（内建同名 / 条件 setter / 基类冲突 / 纯内部状态）与控制流组件例外。§12 重写为「reactive_attr
> 声明规范（invalidates 判定 / 类型注解 / enum）+ 手写 property 规范 + effective_xxx 出口 + 新增属性决策树」，
> 删除 M5-2 迁移 checklist（已完成）。
> 同步：`docs/CHEATSHEET_component_properties.md` 全量重写（原文档描述的基类属性已不存在），
> 对齐 §11/§12/§17；检查清单与陷阱速查更新（新增「super 前置字段初始化」陷阱、修正 §13 visible 矛盾条目）。
> 提交：`1afaebf`。

- **目标**：声明式属性落地后，§11「属性赋值规范」/§12「Property 定义规范」重写：
  - 三阶段模板 → 声明式属性 + 少量手写 property 的混合规范
  - "前置字段初始化"陷阱条款删除（机制已消除）
  - 保留合法例外清单（内建同名 / 条件 setter / 基类冲突）与控制流组件例外
- **验收标准**：AGENTS.md 新旧规范无矛盾引用；`docs/CHEATSHEET_component_properties.md` 同步。

---

## M6 — Solid 缺口补齐：createSelector + Context（后续增量）

> 来源：Solid 对齐情况复核（2026-09-25）。M0-M5 后剩余缺口中的高频两项，
> 优先补齐列表选中态与跨层级注入；其余缺口（createComputed/equals/createMutable/
> createDeferred/createReaction）暂缓，按需再排。

### [x] M6-0 清理 `src/tiny_gui/solid/` 残留目录

> 完成：`solid/` 仅剩前包布局的 cpython-38 `__pycache__`（component/props/flow/dynamic），
> 源码早已迁移（`ui/function_component.py` + `ui/control_flow/`，门面为 `solid.py`）。
> 该目录未被 git 跟踪且 `.gitignore` 覆盖 `__pycache__/`，直接删除即可；
> 冒烟确认 `import tiny_gui.solid` 仍解析到 `solid.py`。

### [x] M6-1 `core/selector.py`：create_selector（key 化选择）

> 完成：`create_selector(source, key_of=None)` → `Selector`（可调用谓词 + dispose）：
> 内部驱动 effect diff 新旧 key，只写旧/新两个 key 的惰性 `SignalNode[bool]`；
> N 个订阅者切换选中时只有旧/新两处重跑（O(1)，已加 50 订阅者回归测试）。
> **有意偏差**：`key_of` 用 `item -> hashable key` 提取器（Solid 为比较器），
> 对齐 Python dict 语义；`None` = 未选中；key 不可哈希抛 TypeError。
> 导出：`core/__init__` → 根 `tiny_gui` → `solid` 门面；测试
> `tests/core/test_reactive_selector.py`（13 项）。

### [x] M6-2 `core/context.py` + `ui/control_flow/provider.py`：createContext / useContext

> 完成：`create_context` / `use_context` / `Provider`。作用域机制为
> 「挂载遍历 + builder 执行期的作用域链」（`ContextNode` 不变链表 + `context_scope`）：
> - `Component.mount` 捕获 `_context_node` 并以 `context_scope` 覆盖整个挂载遍历；
> - 新增基类辅助 `_run_builder`（builder 晚到重建恢复作用域）与 `_mount_child`
>   （子组件晚到挂载 / 动态 add_child / insert / replace 恢复作用域），带
>   `_effective_context_node` 父链回退（兼容绕过基类 mount 的效果包装组件）；
> - 接入全部控制流组件（Show/Switch/For/Index/Dynamic/Suspense/ErrorBoundary/
>   Portal/FunctionComponent）与 `Component.add_child/insert_child/replace_child`。
> **不采用** owner 链回退（`_suspense_host` 死代码前车之鉴），`use_context`
> 契约限定 setup 阶段。响应式 value 推荐 store / 含 getter 容器（Solid 习惯用法）。
> 测试：`tests/core/test_context.py`（10 项）+ `tests/ui/control_flow/test_provider.py`（16 项，
> 覆盖 Show/Switch/Dynamic/For/Suspense 晚到重建、嵌套覆盖、动态 add_child、Portal）。

### [x] M6-3 Suspense 边界注册补强（函数组件子树）

> 完成：原实现只在 builder 直接构造期（`suspense_scope`）注册 pending，
> 函数组件 setup / 子树 mount 期读取的 resource 不注册（owner 链回退是死代码）。
> `Suspense._attach_child` 挂载包入 `suspense_scope(self)`；`_show_fallback`
> 增加 `_building` 守卫（fallback 子树挂载期注册不重入）。测试：
> `tests/ui/control_flow/test_suspense.py` 新增 2 项（fn 子树 / fallback 子树注册）。

### [x] M6-4 文档 + demo + AGENTS 收编

> 完成：`examples/solid/demo_context.py`（双 context 根级 Provider + 嵌套覆盖 +
> store/容器两种响应式 value + createSelector 选中，HeadlessRunner 帧驱动冒烟含
> 3 组交互）；`GUIDE_solid_style.md` 新增「createSelector 选择器」「Context 跨层级注入」
> 两节 + 目录/理念表/差异表/陷阱/示例索引同步；`CHEATSHEET_solid.md` 新增
> Context/选择器映射两表 + 4 条坑位；`AGENTS.md` 新增 §24「Context 注入与
> create_selector 规范」+ 检查清单 2 行；`tests/test_solid_facade.py` 清单同步。

---

## 依赖关系与建议顺序

```
M0 (改名+控制流形态) → M1 (store) → M2 (resource) → M3 (函数组件) → M4 (门面+文档)
                                              └─ M3-1 (create_root/on_cleanup) 可提前至 M2 前
M5 (reactive_attr 全量迁移) 与 M1-M4 无强依赖，建议 M3 完成后启动（避免与函数组件范式并行改 AGENTS.md）
```

- 严格顺序：**M0 → M1 → M2 → M3 → M4**（M0 先行统一命名；M4 的文档必须覆盖 M1-M3 全部 API）；
  M5 可与 M4 并行。
- M3-1 是 M2-2/M2-3/M3-2 的公共前置（owner 链机制），可提前实现。
- 每完成一项：更新本文件状态标记 `[ ]` → `[x]`，并在标题下追加一行 `> 完成：...` 摘要（沿用旧清单格式）。

---

## 验收与回归

- 每项附带的测试是完成定义的一部分；修复/实现后转绿。
- **改名即改全（无兼容层）**：任何改名/替换项必须在同一里程碑内完成全库更新
  （src / tests / examples / docs / AGENTS.md），不留 deprecated 别名与 shim；
  旧名 grep 清零是该里程碑的验收条件之一。测试套件随 API 改名同步更新，
  **行为断言**是回归基线（4200 个测试的行为语义不得变化）。
- 全部改动以质量门禁为准：
  ```bash
  uv run ruff check src tests examples
  uv run mypy src
  uv run pytest
  ```
- 涉及行为/架构调整时同步更新 `AGENTS.md` 对应章节（M3-2 / M4-3 / M5-3 有明确文档任务）。
- 新增模块的导入方向必须遵循 AGENTS.md §20（值类型从 core 导入、平台接口从 platform.rendering 导入），
  日志统一走 `core.logger` 的 `logger`（禁 print / 自建 logger）。
