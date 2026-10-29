# ADR 0001：响应式节点所有权闭环

- 状态：已采纳（2026-10-24）；注：`core/resource.py` 已移除，本文中 resource 相关结论仅作历史记录
- 任务：TODO T1.1
- 影响面：`core/reactive.py`、`core/binding.py`、`core/resource.py`、`ui/core.py`、`ui/control_flow/*`

## 背景

`create_memo` / `create_resource` / `create_effect` 的生命周期依赖创建时的
`_current_owner`。控制流组件在 `untrack(...)` 中重建子树（`For._rebuild_children`、
`Show._sync_visibility`、`Switch._evaluate` 等），此时 `_current_owner is None`：

- builder 中创建的 memo 无主，只被源 signal 的 `_owned` 强引用；行/分支移除后
  memo 订阅与闭包永不释放（signal 持有 memo → memo 持有 compute 闭包/行数据）。
- builder 中创建的 resource 无主，`on_cleanup(dispose)` 无处注册，行删除后后台
  结果仍会写回已移除的行。
- 反向问题：`on_mount` 中创建的 memo 随组件 lifecycle owner 被 dispose，但
  `unmount` 保留了属性绑定 getter；`remount` 时重新绑定到已 dispose 的 memo，
  而 `MemoNode.get_value()` 不检查 `_disposed`，值永久冻结（无报错）。

## 方案比较

### 方案 A：owner-scoped builder（采纳为主路径）

控制流为每次"子树构建"创建独立 Owner，builder 在该 Owner 作用域内执行：

- builder 内创建的 memo / effect / resource 自动归属该 Owner；
- 行/分支销毁时 dispose Owner，级联解除所有订阅并触发 `on_cleanup`
  （resource.dispose 使在途后台结果失效）；
- Owner 挂到组件 lifecycle owner 下，`unmount` 时兜底级联清理。

优点：沿用现有 Owner 树语义，无新概念；行级资源与行生命周期严格对齐。
缺点：需要为每个控制流组件记录 Owner 并在销毁路径释放。

### 方案 B：binding-owned scope（采纳为补充）

`bind()` 侧识别 memo getter 的私有元数据（`_memo_node` / `_memo_compute_fn`）：

- 组件 `unmount` 时若绑定的 memo 已随 owner dispose，`remount` 用保留的
  compute_fn 重建 memo，再重建订阅；
- 重建的 memo 归属新的 lifecycle owner，再次 unmount 时继续正常清理；
- 无 compute_fn 可重建时抛 `RuntimeError`（不静默冻结）。

不采纳的变体：让 `bind()` 无条件"收养"所有无主 memo getter 并在 unmount 时
dispose。同一 memo getter 可能被多个组件共享（如模块级派生值），首个组件卸载
会冻结其余消费者；引用计数又无法感知 getter 在组件外的持有者。风险大于收益。

优点：remount 语义闭环；仅依赖 getter 私有元数据，不改变 `create_memo()` 公开接口。
缺点：无法覆盖"用户自行持有 getter"的寿命，属于文档化边界。

### 方案 C：显式句柄 API（不采纳）

`create_memo` 返回带 `dispose()` 的句柄对象。需要破坏现有"返回可调用 getter"
的公开契约（组件属性、`is_reactive` 判定、`on()` 包装都依赖可调用对象），
迁移面覆盖全部 demo/测试，收益仅为显式 API，不划算。

## 决策

采用 **A + B**：

1. **A：控制流子树的 Owner 作用域**
   - `Component._run_builder(..., _owner=owner)`：在 `owner_scope(owner)` 内执行
     builder（替代原先的 `untrack`，同时保持"不污染外层 effect 依赖"）。
   - 各控制流组件为每个存活子树维护 Owner：
     - `For`：每个 item 一个 Owner（`_item_owner_map`）；
     - `Index`：每行一个 Owner（`_item_owners`）；
     - `Show` / `Switch` / `Dynamic` / `Provider` / `Suspense`：当前子组件一个
       Owner（`_child_owner`）；
     - `ErrorBoundary`：复用既有边界 Owner（`_boundary_owner`）。
   - Owner 挂到组件 lifecycle owner 下：运行期销毁由控制流显式 dispose，
     `unmount` 由 lifecycle owner 兜底级联。
2. **B：memo getter 元数据 + remount 重建**
   - `create_memo` 返回的 getter 附加私有属性 `_memo_node`、`_memo_compute_fn`；
   - `Component.mount` 重建 detach 的绑定前，对已 dispose 的 memo getter
     用 compute_fn 重建（新 memo 归属新 lifecycle owner）；
   - `MemoNode.get_value()` 对已 dispose 节点抛 `RuntimeError`（防止静默冻结）。
3. **无主 resource 不静默**
   - 有 owner（`on_mount` / 控制流 builder / effect）时随 owner dispose；
   - 无 owner（模块级/测试顶层）时记录 warning，生命周期由调用方通过
     `controls.dispose()` 管理。不引入全局 root 缓存（会变成进程级泄漏）。

## 迁移与兼容

- `create_memo()` 返回 getter 的可调用接口不变；新增私有元数据不构成公开 API。
- `_run_builder` 的 `_owner` 为框架内部参数；`_keep_owner` 语义保留
  （ErrorBoundary 需要 builder 内 effect 注册到边界 owner 做错误路由）。
- 控制流组件内部新增的 Owner 字段均为私有实现细节，不改变公开构造参数。

## 明确不支持 / 边界

- 同一 memo getter 在多个组件间共享，且创建它的组件先卸载：其余消费者会读到
  已 dispose 的 memo（抛 `RuntimeError`）。请在共享场景把 memo 创建在
  `create_root` / 上层稳定 owner 中。
- 用户自行持有"在组件 on_mount 中创建"的 memo getter 并在卸载后读取：抛
  `RuntimeError`（不再静默返回冻结值）。
