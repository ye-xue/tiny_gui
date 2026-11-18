# MIGRATION_0.17 — 控制流 Match 移出顶层

> 0.16 → 0.17 的破坏性升级。顶层 `tiny_gui` 不再导出控制流 `Match`；
> `Switch` / `Match` 统一从 `tiny_gui.ui.control_flow` 成对导入。
> 表单开关 `Switch`（`tiny_gui.Switch` / `tiny_gui.ui.Switch`）不受影响。

## 变更总览

| 项 | 0.16 | 0.17 |
|:---|:---|:---|
| 顶层 `Match` | `from tiny_gui import Match` 可用 | 顶层不导出；改从 `tiny_gui.ui.control_flow` 导入 |
| 顶层 `Switch` | 表单开关（与 `tiny_gui.ui.Switch` 一致） | 不变 |
| 控制流 `Switch` | 仅 `tiny_gui.ui.control_flow` | 不变 |
| 控制流 `Switch` / `Match` | 顶层只能拿到 `Match`，`Switch` 需子包导入 | 两者统一从 `tiny_gui.ui.control_flow` 成对导入 |
| 顶层控制流导出 | `Show` / `Match` / `For` / `Index` / `Provider` / `ErrorBoundary` | `Show` / `For` / `Index` / `Provider` / `ErrorBoundary` |

## 迁移对照

| 0.16 写法 | 0.17 写法 |
|:---|:---|
| `from tiny_gui import Match` | `from tiny_gui.ui.control_flow import Match` |
| `from tiny_gui import Match` + `from tiny_gui.ui.control_flow import Switch` | `from tiny_gui.ui.control_flow import Match, Switch` |
| `from tiny_gui import Switch`（表单开关） | 不变 |

## 原因

- `Match` 只是 `Switch(cases=[...])` 的分支描述符（数据类，非组件），单独导入没有任何用途；
  留在顶层会制造“控制流可从顶层完整获取”的错觉，且与只能从子包导入的 `Switch` 形成拆散导入。
- 顶层 `Switch` 已被表单开关占用（0.11 起），控制流 `Switch` / `Match` 因此收敛为
  `tiny_gui.ui.control_flow` 单一入口、成对导入。
- 运行时影响：`from tiny_gui import Match` 将抛 `ImportError`（`tiny_gui.Match` 不再存在）；
  其余顶层 API 与行为不变。
