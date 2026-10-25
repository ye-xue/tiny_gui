# ADR 0002：浮层职责与入口收敛

> **已被 [ADR 0004](0004-overlay-order-authority.md) 取代（历史记录，2026-10-25）。**
>
> 本文的「决策二（三份状态收敛为一份权威状态）」「决策三（`Portal` 与
> `_OverlayComponentBase` 并存的入口）」「决策四（消费者 API 分层）」的落点已被取代：
>
> - `ContentStack._entries` **不再是顺序权威**——顺序 = 宿主层子序；
> - `OverlayManager` **不再是公开角色**——公开的是 `OverlayHost` 组件，
>   manager 降为 host 内部实现；
> - `_OverlayComponentBase` / `ContentEntry` / `ContentStack` 在 0.8 **删除**，
>   由 `OverlayComponent` / `layer=` / `Overlay` / `OverlayHandle` / 服务取代。
>
> 本文保留作为 T2 阶段的历史决策与论证依据，**不删除历史**。
> 当前模型与不变量以 ADR 0004 为准；0.8.0 已按 ADR 0004 实施完成（O0–O7）。

- 状态：已被 ADR 0004 取代（原：已采纳 2026-10-24）
- 任务：TODO T2.1（后续 T2.2–T2.6 的实施依据）
- 影响面：`core/content_stack.py`、`ui/overlay/overlay_manager.py`、`ui/window.py`、`ui/feedback/_overlay_base.py`、`ui/control_flow/portal.py`、`ui/form/select.py`、`ui/navigation/menu.py`、`ui/form/_picker_base.py`、`ui/feedback/tooltip.py`、`ui/feedback/popover.py`
- 维护者确认：2026-10-24，维护者指令「按 TODO.md 依次执行所有 T2 任务」视为对本 ADR 决策的确认，批准进入 T2.2。

## 背景

v0.7.0 的 OverlayHost（C 方案）已经把浮层从"栈外组件"改为窗口组件树中的真实组件：

```text
Window
└── OverlayManager
    ├── BaseLayer                 内容区
    ├── OverlayLayer(entry#1)     单个浮层条目
    └── OverlayLayer(entry#2)
```

但截至 T2.1，浮层相关职责仍分散在五个角色中，且每个弹层组件各自实现"全屏覆盖 + 手工量算面板位置 + 全屏命中"：

- `ContentStack` 同时保存顺序、barrier、owner 与宿主回调协调；
- `OverlayManager` 既做宿主，又做布局/命中，还保留直接改写父指针的 `_detach_from_old_parent`；
- `OverlayLayer` 只是"单子组件包装"，不表达锚定；
- `Portal` 与 `_OverlayComponentBase` 都能自注册，入口看似重复；
- 消费者 API 有 `Window.show_overlay`、`ContentStack.push`、基类 `show/hide`、`Portal` 四条路径。

本 ADR 的目标是**先定调职责与唯一权威状态**，再让 T2.2 的锚定协议有明确落点；不是在本任务内改实现。

## 决策一：五个角色各自保留什么职责

| 角色 | 保留职责 | 明确不负责 |
|:---|:---|:---|
| `ContentStack`（`core/`） | **纯模型 + 宿主协议**：条目顺序（z 序）、`barrier`、`layer_name`、`owner`、放置描述（T2.2 的 opaque 元数据）、宿主回调协调（attach/detach/dispose） | 布局、绘制、命中测试、父子关系、平台交互 |
| `OverlayManager`（`ui/overlay/`） | **唯一浮层宿主**：`BaseLayer` + `OverlayLayer` 的增删、布局驱动、绘制顺序、命中三态、可见性/焦点校正、owner 级联入口、唯一销毁原语 `_dispose_component` | 决定"谁是浮层/谁在上层"（读 `stack.entries`）、声明式生命周期（Portal 负责） |
| `OverlayLayer`（`ui/overlay/`） | **单条目视觉层**：一个条目一个层；T2.2 起负责把锚定面板按 placement 落位；对命中透明；可见性代理子组件；`visual_token` 即层自身 | 排序（由 stack 决定）、作为公共 API 暴露 |
| `Portal`（`ui/control_flow/`） | **声明式生命周期适配器**：把任意 child 提升为浮层，负责 mount 入栈 / unmount 出栈并销毁 / child 或 layer 变化时重入栈；保留调用方 context 作用域 | 排序、布局、可见性动画（由 child 自己/基类负责） |
| `_OverlayComponentBase`（`ui/feedback/`） | **可见性语义 + 自注册**：`show/hide/close/toggle/is_open`、`_on_show/_on_hide`、挂载自注册（`push(show=False)`）、`_apply_overlay_visibility` 宿主驱动入口 | 排序、放置、声明式 child 管理（Portal 负责） |

关键结论：

- **`ContentStack` 保持 core 层纯模型**，不导入任何 UI 类型；T2.2 的 `OverlayPlacement` 以 opaque 对象挂在 `ContentEntry.placement`，core 只透传不解析。
- **`OverlayManager` 是宿主协议的唯一实现者**；`Window` 只转发公开 API 与生命周期，不直接操作 `_layers`。
- **`OverlayLayer` 不是公共抽象**，只在 `ui/overlay/` 内部使用；它的布局职责在 T2.2 扩展为"锚定落位"。

## 决策二：三份状态收敛为一份权威状态

> **已被 ADR 0004 取代**：`ContentStack._entries` 不再是顺序权威，z 序 = 宿主层子节点顺序；
> `_layers` / `_owners` / `_host_added` / `_attaching` 全部删除。

| 状态 | 定位 | 是否权威 |
|:---|:---|:---|
| `ContentStack._entries` | 浮层顺序、barrier、owner、placement 的唯一来源 | **是** |
| `OverlayManager._layers` | `component → OverlayLayer` 的派生索引（含已出栈保留层） | 否，缓存 |
| `OverlayManager._children` / `layer._children` | 结构归属（谁在谁的子树里），用于挂载/卸载/布局递归 | 否，结构事实 |
| `ContentStack._host_added` | "层子树由宿主拥有"的集合 | 否，可由 `_layers` + 归属规则派生（T2.5 评估合并） |
| `ContentStack._owners` | 已出栈隐藏条目仍需回答"owner 卸载时销毁谁" | 否，owner 元数据的保留视图 |

**不变量（T2.2 起在代码注释与测试中固化）：**

1. 绘制顺序、命中顺序、视觉组顺序**只读 `stack.entries`**，不读 `_children` 顺序，也不读 `_layers` 插入序。
2. `_layers` 必须与"每个条目恰好一个层"一致；层可以比条目多（出栈保留），但不能少。
3. `layer.child is None` 只允许出现在层已进入销毁流程的瞬间。
4. `layer._children` 顺序无业务含义（单子组件），不得用于排序。
5. 可见性以 `entry.component.visible` 为准；`OverlayLayer.visible` 是其代理。

**为什么不能把 `_layers` 完全删掉？** 出栈后层与实例需要保留复用（`pop` 不销毁），而 `entries` 已不含该条目；必须有一个"保留层"索引。它是派生缓存，不是第二份业务状态。

## 决策三：`Portal` 与 `_OverlayComponentBase` 不重复，两者都保留

> **已被 ADR 0004 取代**：`Portal` 由 `Overlay` 取代，`_OverlayComponentBase` 由
> `OverlayComponent`（显隐语义 + `default_layer`，不再自注册）取代。

二者的差异是**生命周期所有权模型**，不是同一入口的两种写法：

| 维度 | `Portal` | `_OverlayComponentBase` |
|:---|:---|:---|
| 使用方式 | 声明式：`Portal(child=Modal(...), layer="modal")` | 继承式：`class MyOverlay(_OverlayComponentBase)` |
| 子组件归属 | **Portal 拥有 child**：unmount 时 `dispose(child)`；child 变化时销毁旧 child | **组件拥有自己**：挂载即在 `on_mount` 自注册，卸载即 `pop` |
| 典型场景 | 把已有子树提升到窗口层（不受父容器裁剪/滚动影响） | 框类组件（Modal/Dialog/Drawer/Message/Notification/Fullscreen）的公共显隐语义 |
| context | 通过 `_run_builder` 保留调用方作用域 | 组件自身就在原树挂载（自注册发生在 mount 内） |
| 顺序/放置 | 不参与，交由 `push` 参数 | 不参与，交由 `push`/`show_overlay` 参数 |

**统一入口在 `ContentStack.push`**：二者都只调用 `push`（`Portal` 还负责 `dispose`）。不新增第三个注册机制，也不把 `Portal` 合并进基类。

## 决策四：消费者 API 分层

> **已被 ADR 0004 取代**：`window.hide_overlay` / `window.dispose_overlay` 删除，
> 映射到 `handle.close()` / `handle.dispose()`；`ContentStack.push` 不再存在。

| 层级 | API | 适用对象 | 语义 |
|:---|:---|:---|:---|
| **推荐命令式** | `Window.show_overlay(component, layer=..., barrier=..., owner=..., placement=...)` → `OverlayHandle` | 业务代码、命令式弹层 | 入栈并显示；`handle.close()` 隐藏复用，`handle.dispose()` 销毁 |
| 命令式隐藏/销毁 | `Window.hide_overlay(component)` / `Window.dispose_overlay(component)` | 业务代码 | 出栈保留 / 出栈并卸载 |
| **可见性语义** | 基类 `show()/hide()/close()/toggle()/is_open()` | `_OverlayComponentBase` 子类 | 只切可见性与钩子/动画，不改栈序 |
| **底层宿主协议** | `ContentStack.push/pop/dispose/dispose_owned_by` | `_OverlayComponentBase`、`Portal`、测试 | 顺序/barrier/owner 的权威操作；不直接面向业务 |
| **声明式** | `Portal(child=..., layer=...)` | 组件树中的声明式浮层 | 生命周期跟随 Portal 自身 |

规则：

1. 业务代码优先 `Window.show_overlay`；需要声明式提升子树时用 `Portal`；不要直接 `content_stack.push`（除非在实现基类/Portal/测试）。
2. `layer` 是**语义层级**（默认 barrier 映射），不是 z 序；z 序由入栈顺序决定。
3. `Window.overlays` / `Window.children` 是只读兼容视图，不作为状态来源。
4. T2.2 新增 `placement=`（keyword-only，默认 `None`）到 `Window.show_overlay` 与 `ContentStack.push`；`_OverlayComponentBase` 子类可通过 `overlay_placement` 属性声明默认放置。

## 决策五：owner 级联销毁的唯一路径

```text
Component.unmount()
  → OverlayManager.dispose_owned_by(owner)
    → ContentStack.dispose_owned_by(owner)        # 只筛选 owner 名下条目
      → ContentStack.dispose(component)           # 唯一"出栈 + 注销归属"入口
        → OverlayManager._dispose_overlay_entry(entry)
          → OverlayManager._dispose_component(component)   # 唯一销毁原语（幂等）
            → layer.unmount() → 层移出 _children → _layers.pop
```

防双重销毁的四条约束：

1. **只有 `ContentStack.dispose` 能触发 `_dispose_component`**；`OverlayManager` 的其他路径（`_clear_overlay_entries` 除外，窗口销毁）不得绕过栈直接销毁。
2. `_dispose_component` 以 `_layers.pop(component)` 作为幂等门：第二次调用直接返回。
3. `dispose_owned_by` 先对 `_owners` 做快照再逐个 `dispose`；`dispose` 内先 `_owners.pop`，避免递归/重入时再次命中同一组件。
4. 窗口销毁走 `ContentStack.clear()` → `_clear_overlay_entries()`（一次性清理全部保留层），不再额外调用 `dispose_owned_by`。

`Component.unmount` 中的调用顺序保持 T1.4 的异常隔离：owner 级联放在 `finally` 段，级联失败只记录日志。

## 需要删除 / 整改的类、方法、字段

| 对象 | 处理 | 前置条件 | 归属任务 |
|:---|:---|:---|:---|
| `ContentStack.hit_test()` | 删除 | 全仓无运行时调用；测试改走 `OverlayManager.find_component_at` | T2.5 |
| `ContentStack.find_component_at()` | 删除 | 同上 | T2.5 |
| `ContentStack.content_entries` | 删除 | 兼容属性恒空；测试断言移除 | T2.5 |
| `OverlayManager._detach_from_old_parent` | 删除，改调 `old_parent.detach_child(component)` | 先修 `Component.detach_child` 同步清空单子组件 `_child`（效果包装器不会继续绘制） | T2.5 |
| `ContentStack.opaque` / `ContentEntry.opaque` | 保留为 `barrier` 兼容别名 | 0.x 兼容策略，不在 T2 删除 | — |
| `ContentStack._host_added` | 评估合并进 `_layers` 派生 | 需保持 `pop` 后保留层可 `dispose` | T2.5 |
| `Window.overlays` / `Window.children` | 保留只读兼容视图 | 无 | — |
| `_SelectOverlay.layout()` 写死 root 尺寸 | 删除 | T2.2 协议就绪 | T2.3 |
| `_SelectOverlay._layout_panel()` | 删除 | 正常 layout pass 取代 | T2.3 |
| `_SelectOverlay.hit_test() -> True` | 删除 | 面板矩形命中 + outside-press 钩子 | T2.3 |
| `_MenuPopupOverlay` / `_PickerOverlay` 手工窗口坐标定位 | 迁移到 placement | T2.3 样板验证 | T2.4 |
| `_TooltipOverlay` / `_PopoverOverlay._compute_bubble_rect` 手工 flip/clamp | 收敛到 placement 解析 | T2.4 | T2.4 |
| `docs/GUIDE_content_stack.md` 旧架构图 | 更新 | 迁移完成 | T2.5 |

> `_detach_from_old_parent` 不能只删不改：`Component.detach_child` 目前只清 `_children`/`parent`，单子组件包装器（`Opacity`/`Transform`/`ClipRect`）的 `_child` 仍指向被摘组件，会出现"旧父继续绘制已转移子树"。T2.5 必须同步修复并加测试。

## 迁移顺序

1. **T2.1（本 ADR）**：定调职责/权威状态/入口/owner 路径，不动实现。
2. **T2.2 锚定协议**：新增 `ui/overlay/placement.py`（`OverlaySide` + `OverlayPlacement`）；`OverlayLayer.layout` 解析锚定位置；`ContentEntry.placement` + `Window.show_overlay(placement=...)` / `ContentStack.push(placement=...)`；`OverlayManager.handle_overlay_outside_press()` + `Window._route_event` 接入。非锚定浮层行为不变。
3. **T2.3 Select**：第一个迁移样板，验证"面板参与正常布局 + 边缘翻转/夹取 + 外点关闭"。
4. **T2.4 其余弹层**：Menu → `_PickerOverlay` → Tooltip → Popover，每个独立提交。
5. **T2.5 死代码清理**：grep 确认后删除上表对象，更新指南架构图。
6. **T2.6 回归测试**：resize / scroll / DPI / 多浮层 z 序 / owner 级联，headless 为主，不依赖 `time.sleep`。

## 兼容策略

- **公开 API 不变**：`Window.show_overlay/hide_overlay/dispose_overlay`、`OverlayHandle`、`ContentStack.push/pop/dispose`、`Portal`、`_OverlayComponentBase.show/hide` 的现有参数与语义保持；`placement` 为新增 keyword-only 参数，默认 `None`。
- **非锚定浮层零行为变化**：没有 `placement` 的条目继续在 `(0, 0)` 以 loose 约束落位（与当前 `OverlayLayer.layout` 一致）。
- **全屏浮层渐进迁移**：T2.2 不强制所有弹层改用锚定；Select 在 T2.3 切换，其余在 T2.4 逐个切换。迁移前 `hit_test=True` 的组件继续工作。
- **`hit_test` 语义保留**：`Component.hit_test` 仍是窗口坐标矩形判定；浮层命中由 `OverlayManager.find_component_at` 统一负责，不允许组件用 `hit_test=True` 扩大命中面。
- **删除策略**：T2.5 只删除"grep 无运行时调用"的对象；测试依赖先迁移；删除后全量门禁必须通过。
- **兼容别名**：`opaque`、`Window.children`、`Window.overlays`、`ContentStack.overlay_entries` 在 0.x 阶段保留。

## 明确不在此 ADR 范围

- 多窗口浮层隔离（需独立 ADR）。
- 浮层跨窗口迁移。
- 主题/动画对浮层的影响（沿用现有机制）。
- 渲染器分层协议变更（T3 范围）。
- `OverlayPlacement` 的具体字段与算法（T2.2 设计并测试）。

## 后果

**正面：**

- T2.2 有明确的落点：`ContentEntry.placement` + `OverlayLayer.layout` + 宿主 outside-press 钩子。
- 排序/barrier/owner 只有一个权威来源，后续新增浮层不再引入"第二套顺序"。
- `Portal` 与基类的职责边界可被测试验证，不再互相猜测。

**代价：**

- `_layers` 作为派生缓存仍需维护一致性（用不变量测试兜底）。
- T2.5 删除 `ContentStack.hit_test/find_component_at` 需要先迁移约 7 个测试断言。
- `Component.detach_child` 的修复会改变"摘除"对效果包装器的语义，需要独立回归测试。

## 参考

- `docs/adr/0001-reactive-ownership.md`（ADR 格式与决策风格）
- `docs/GUIDE_content_stack.md`（当前宿主模型与 API）
- `CHANGELOG.md` v0.7.0「浮层宿主（OverlayHost / C 方案）」
- TODO T2.1–T2.6
