# ADR 0008：浮层条目布局根（relayout boundary）

- 状态：**已采纳**（2026-11-18）；0.16.x 已实施
- 日期：2026-11-18
- 关系：延伸 [ADR 0005](0005-overlay-insertion-order.md) 的「每条目一个视觉组」——
  绘制脏区已按条目归因后，把**布局范围**也收敛到同一粒度；与「嵌套宿主脏区归因」
  （TODO §3）共用归因助手。
- 影响面：`ui/window/window_pipeline.py`、`ui/window/window.py`、
  `ui/overlay/host.py`、`ui/form/_time_panel.py`、`core/animation.py`（动画启动只请求帧、
  不标脏视觉组）、`tests/ui/test_window_layers.py`、GUIDE / AGENTS。

## 背景

ADR 0005 之后，视觉组（内容区 + 每个活动条目）已能按组件归因脏区：
`Component.request_repaint()` 只重绘所属条目。但 `Component.request_layout()` 仍然置
窗口级 `_needs_layout`，布局帧无条件 `mark_all_layers_dirty`：

- 浮层条目内的布局动画（TimePicker/时间面板吸附滚动、条目内滚动/展开）每帧触发
  **整窗布局 + base 与全部可见浮层重绘**；
- 页面内容很大时，一个下拉面板内部的滚动动画会反复重排整个页面；
- 布局脏状态没有 token 粒度，隐藏条目/嵌套宿主也没有可保留的布局请求载体。

## 决策

1. **布局根（relayout boundary）**：分层渲染
   （`renderer.supports_layers=True`）下，根宿主的 `BaseLayer` 与**每个可见浮层条目**
   各自是布局根。条目内失效只重排该条目；base 失效只重排内容区。
2. **布局脏 token**：`Window._layout_dirty_tokens`（token = `BASE_LAYER` 或条目根组件）
   与绘制期间挂起的 `_pending_layout_tokens`。`request_layout_from()` 与重绘共用
   `_attribute_visual_group()` 归因。
3. **条目级布局入口**：`OverlayHost.layout_base()` / `layout_entry(component)` /
   `relayout_anchored_entries()`；`OverlayLayer.layout_entry(child, relayout=...)`
   统一「重新测量 + 解析 placement」与「只按当前尺寸重新解析位置」两种模式。
4. **锚点跟随**：任何部分布局完成后统一重定位全部可见 anchored 条目（锚点可能在
   base 内容或另一个条目内）；已在本帧测量过的条目只重定位、不重复 `layout()`
   （保持单次布局约束）；`match_anchor_width` 且未测量的条目重新测量。
5. **隐藏条目保留请求**：隐藏条目的布局 token 留在脏组中，待再次可见时重排；
   已 release / dispose 的条目 token 丢弃。
6. **回退整窗布局**（保守）：
   - 渲染器不支持分层（单层 D2D 行为不变）；
   - 归因路径含绘制期变换（`_allows_subtree_culling=False`，如 `Transform`）；
   - 请求来自 `Window` / `OverlayHost` / `OverlayLayer` / `BaseLayer`（结构性变化）；
   - 根宿主不在窗口根下（自定义根）或宿主/层几何陈旧（resize 后）；
   - 除 `_needs_layout` 之外的直接置脏路径（resize / 主题 / DPI）继续整窗布局。
7. **废弃遗留的重绘假设**：动画启动（`AnimationManager.start()`）只请求一帧
   （`Window.invalidate()`），不再经 `Window.request_repaint()` 把 `BASE_LAYER` 标脏；
   动画帧脏区仍由各 `Animatable` 逐帧 `request_repaint()` 上报。

**v1 范围收敛**：base 层内部不拆成更细的布局根（页面内布局动画仍整 base 重排）；
嵌套宿主不单独成根，其内容随外层条目布局（归因见 §3 修正）。

## 被拒方案

| 方案 | 原因 |
|:---|:---|
| 绘制期滚动偏移（动画帧只改绘制平移） | 与 AGENTS §18 冲突：滚动偏移必须在 layout 中烤进子组件 offset；命中/命中裁剪会与视觉脱节 |
| 组件级（逐组件）重排边界 | 需要父子几何缓存与依赖图，复杂度远超收益；条目粒度已覆盖浮层动画热点 |
| 通用 `TickerMode` / 全局布局失效图 | §2 只先覆盖 loading；布局侧不需要全局机制即可覆盖已知热点 |
| 单层渲染器也启用部分布局 | D2D 整窗重绘语义下无收益；先保持行为不变，作为后续独立验证项 |

## 风险与缓解

| 风险 | 缓解 |
|:---|:---|
| 部分布局后绝对坐标陈旧 | 只对受影响的子树根 `update_absolute_position(force=True)`；`_position_dirty` 惰性重算兜底；测试比对「部分布局 vs 整窗布局」几何完全一致 |
| anchored 条目位置陈旧（锚点在 base / 另一个条目） | 所有布局完成后统一 `relayout_anchored_entries()`；base 布局后同样重定位 |
| 隐藏条目的布局请求丢失 | 隐藏 token 保留在 `_layout_dirty_tokens`，再次可见时重排（测试覆盖） |
| 归因错误把请求记到错误组 | 归因与绘制共用助手；嵌套 `BaseLayer` 不截断；不可靠/自定义根回退整窗 |
| 部分布局触发重复 `layout()` | `relayout_anchored_entries(already_laid_out=...)` 对已测量条目只重定位 |
| 单层/headless 行为变化 | 仅 `supports_layers=True` 启用；单层路径保持整窗布局 + 整窗重绘 |

## 验收

- 测试：`tests/ui/test_window_layers.py::TestEntryLevelLayoutRoot`
  （条目布局只重绘条目、base 布局不碰条目、anchored 跟随、隐藏请求保留、
  绘制期挂起 token、release 丢弃、Transform/主题/resize 回退整窗、单层不变、
  `TimePanel.value` 吸附动画只重绘选择器条目层、部分/整窗几何一致）。
- 文档：`AGENTS.md` §4/§5/§8.7/§13.1、`GUIDE_rendering.md` §5、`GUIDE_layout.md` §3/§8、
  `GUIDE_overlay.md`、`GUIDE_animation.md`。
- 性能对比（headless 分层测试桩，500×400，base 300 个 Text + `TimePanel` 吸附动画
  8 轮，`Window.enable_perf_stats(True)`）：

  | 指标 | 条目级布局根 | 基线（整窗布局） |
  |:---|:---:|:---:|
  | 动画帧数 / 布局次数 | 56 / 56 | 50 / 50 |
  | 布局总耗时 | 339.70 ms | 405.09 ms |
  | 布局耗时中位数 | 5.798 ms | 7.323 ms |
  | 实际绘制组次 | 56（每帧 1 组） | 100（每帧 2 组） |
  | 含 `BASE_LAYER` 的帧 | 0 | 50 |
  | `mark_all_layers_dirty` 次数 | 0 | 50 |

  布局耗时下降幅度受条目自身重排成本限制（3 列 × 60 行时间列）：中位数 −20.8%、
  总计 −16.1%；主要收益是**base 不再参与动画帧**（重绘组数每帧 −50%、全量失效 0 次）。
  帧数差异来自真实耗时影响每帧 delta（基线每帧更慢，动画在更少帧内完成）。
