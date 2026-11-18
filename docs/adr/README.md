# 架构决策记录（ADR）索引

| 编号 | 标题 | 状态 | 说明 |
|:---|:---|:---|:---|
| [0001](0001-reactive-ownership.md) | 响应式节点所有权闭环 | 已采纳（2026-10-24） | `core/reactive.py` / `binding.py` / `resource.py` 的 owner 语义 |
| [0002](0002-overlay-consolidation.md) | 浮层职责与入口收敛 | **已被 0004 取代（历史）** | 保留论证依据，模型以 0004 为准 |
| [0003](0003-renderer-interface.md) | 渲染接口去 hwnd 化 | 已采纳（2026-10-25，实现暂缓） | 由第二个真实后端驱动，不提前猜测 |
| [0004](0004-overlay-order-authority.md) | 浮层顺序权威、宿主与声明关系 | **已采纳；0.8.0 已实施；z 序权威部分由 0005 取代** | 宿主 / 命名层 / `layer=` / 声明关系 / 服务 |
| [0005](0005-overlay-insertion-order.md) | 浮层 z 序 = 条目插入序 + 每条目视觉组 | **已采纳（2026-10-31）** | 当前 z 序语义：后显示的在上；层只提供预设；每条目 token |
| [0006](0006-theme-token-layers.md) | 主题 token 四层模型 + AntD 视觉目标 | **已采纳（2026-11-02）** | Seed → Map → Alias → Component；组件级覆盖；0.9 删除 EP ramp |
| [0007](0007-application-ui-runtime.md) | App 独占 UI 运行时与多窗口 | **已采纳（2026-11-09）** | App 持有唯一 EventLoop / IMessageLoop；组件归属由树解析；0.10 删除 current_window |
| [0008](0008-overlay-entry-layout-root.md) | 浮层条目布局根 | **已采纳（2026-11-18）** | 分层渲染下 base / 每个可见条目各自是布局根；布局脏 token + 回退整窗 |

## 当前浮层入口

- [GUIDE_overlay.md](../GUIDE_overlay.md) —— 0.8 浮层 API（宿主 / 命名层 / 句柄 / 服务）
- [MIGRATION_0.8.md](../MIGRATION_0.8.md) —— 0.7 → 0.8 破坏性迁移
- `AGENTS.md` §13 —— 不可协商规则与禁则
