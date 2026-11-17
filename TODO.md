# Tiny GUI 后续 TODO：浮层布局边界与动画生命周期

> 背景：视觉组（base 层 + 每个浮层条目）已实现绘制脏区归因：`Component.request_repaint()`
> 经 `WindowRenderPipeline.layer_dirty_reports()` 自动落到条目根 token；Message/Notification
> 动画已改为只重绘浮层。但 `request_layout()` 仍是整窗布局，布局帧会
> `mark_all_layers_dirty`；浮层内部滚动/布局动画会重演全窗重绘；隐藏浮层中的动画不暂停。
> 以下任务按收益排序，建议后续使用独立会话逐项执行；每项完成后跑
> `uv run ruff check src tests examples`、`uv run mypy src`、`uv run pytest`。
> 当前基线：8025 passed / 23 skipped（2026-11-17）。

## 1. 视觉组成为独立布局根（relayout boundary）

- 现状：`request_layout_from()` 只置窗口 `_needs_layout`；下一帧 `paint_layers()` 在
  `layout_ran` 时 `mark_all_layers_dirty`，导致条目内布局动画全窗重绘
  （`ui/window/window_pipeline.py`）。
- 目标：记录 token 级布局脏组；base 层与每个可见浮层条目各自布局；条目内失效只重排
  该条目并只标脏该层；base 层布局完成后重算 anchored 浮层 placement；窗口尺寸、主题切换、
  条目增删等结构变化仍走全量布局。
- 参考：WPF Popup 独立视觉树；Chromium relayout boundary；Qt `updateGeometry()` 只通知
  父布局链；GTK `queue_resize` / `queue_allocate` 分级。
- 验收：TimePicker 滚轮吸附动画期间不触发整窗布局，base 层不被重绘（分层 renderer 的
  frame tokens 仅含选择器条目层）；现有窗口/浮层/布局测试全绿。
- 入口：`ui/window/window_pipeline.py`（`_ensure_layout` / `paint_layers` /
  `request_layout_from` / `layer_dirty_reports`）、`ui/overlay/{host,layer,placement}.py`、
  `ui/form/_time_panel.py`。

## 2. 隐藏条目暂停动画（TickerMode 等价物）

- 现状：`window.loading.hide()` 后内部缓存的 Spin 仍 `has_active_animations() == True`
  （已复现），即使界面无可见动画也持续 60fps；根因是 `_LoadingBase.visible` 不感知
  父链/条目隐藏，且 AnimationManager 会移除暂时 inactive 的 animatable。
- 目标：动画活跃性纳入有效可见性（组件父链与所属浮层条目）；隐藏即暂停、显示续播；
  可用“保持注册但暂停 tick”或“隐藏时停止、显示时恢复注册”（`spinning` 置 True 已恢复
  注册）实现；加载服务、隐藏 Modal 内的 Spin 不得继续耗帧。
- 验收：`win.loading.hide()` 后 `win.animation_manager.has_active_animations()` 为 False；
  再次 `show()` 后 Spin 角度继续推进；隐藏 Modal 内 Spin 不触发帧循环；补 headless 测试。
- 入口：`ui/feedback/_loading_base.py`、`core/animation.py`、`ui/services/loading.py`、
  `ui/overlay/component.py`。

## 3. 归因修复与浮层重绘便捷入口

- 3.1 嵌套宿主归因：`layer_dirty_reports()` 当前遇到任意 `BaseLayer` 即归到根
  `BASE_LAYER`；若嵌套宿主位于某个浮层条目内，子组件重绘应归因到**外层条目根**。
  需区分根宿主 BaseLayer 与嵌套 BaseLayer，并继续上溯。
- 3.2 `OverlayHandle.repaint()`：薄封装转发 `component.request_repaint()`；保持视觉父链
  归因语义，不做按层名标脏。
- 3.3 触发器/owner 驱动浮层更新继续保持显式（参照 Popover `_request_bubble_update`），
  不引入跨树自动重绘。
- 验收：嵌套宿主条目内子组件 `request_repaint()` 只标脏外层条目 token；
  `handle.repaint()` 只标脏该条目层；补分层窗口测试。
- 入口：`ui/window/window_pipeline.py`、`ui/overlay/handle.py`、`ui/overlay/host.py`。

## 4. 动画约定固化与 TimePicker 滚动

- 浮层进出场、堆叠、淡入淡出只使用绘制期属性（transform / opacity / scale / clip）；
  除明确的布局动画外，禁止动画帧调用 `request_layout()`。
- TimePicker/时间滚轮吸附：改为绘制期偏移，或由任务 1 的条目级布局根承载；
  移除 `_time_panel._on_scroll_anim` 中逐帧 `request_layout()` 的整窗路径。
- Collapse / AnimatedProps 等布局动画若在浮层内使用，必须落在任务 1 的条目布局根内。
- 验收：`_time_panel` 滚动动画帧只标脏选择器条目层；在 AGENTS §8 或
  `docs/GUIDE_animation.md` 增补“浮层动画不得逐帧整窗布局”的约定。
- 入口：`ui/form/_time_panel.py`、`ui/display/collapse.py`、`ui/display/animated_props.py`、
  `docs/GUIDE_animation.md`、`docs/GUIDE_rendering.md`、`docs/GUIDE_overlay.md`。
