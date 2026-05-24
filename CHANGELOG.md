# Changelog

## v0.3.0 - 帧调度重构

- **变更前**：`schedule_repaint` 使用 `PostMessage` 发送自定义消息，动画帧与用户事件在消息队列中竞争，导致界面卡死
- **变更后**：采用 Flutter VSync 驱动模型，使用 `SetTimer` + `WM_TIMER` 模拟 VSync
- **收益**：
  1. 动画不再阻塞用户交互（`WM_TIMER` 最低优先级）
  2. 帧率自动适配显示器刷新率（60Hz/120Hz/144Hz）
  3. One-shot 定时器防止帧堆积
  4. `_frame_scheduled` 标志防止重复调度

## v0.2.0 - 焦点管理重构

- **变更前**：使用全局单例 `FocusManager`，平台层直接操作焦点状态
- **变更后**：每个 `Window` 实例拥有独立的 `FocusManager`
- **收益**：
  1. 解耦了平台层与 UI 逻辑
  2. 为多窗口应用奠定了基础
  3. 提高了单元测试的可执行性（可独立测试 Window 的焦点行为）
