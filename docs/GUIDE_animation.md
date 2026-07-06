# 动画系统完整教程

> 本文档是 AGENTS.md §8 的教程补充，包含代码示例、Flutter 对照和隐式动画内部原理。
> 架构约束和禁止事项见 AGENTS.md §8。

---

## 1. 显式动画使用示例

显式动画需要手动管理 `AnimationController`、实现 `Animatable` 接口。

```python
from tiny_gui.core.animation import AnimationController, CurvedAnimation, Curves, Tween

class Spinner(Component, Animatable):
    def __init__(self):
        self.controller = AnimationController(duration=1.0)
        self.curved = CurvedAnimation(self.controller, Curves.linear)
        self.controller.repeat(times=0, auto_reverse=False)

    def on_mount(self):
        window = self.get_root_window()
        if window:
            window.animation_manager.register(self)
        self.controller.forward()

    def is_animation_active(self) -> bool:
        return self.controller.is_animation_active()

    def on_animation_frame(self, frame):
        self.controller.on_animation_frame(frame)
        self.request_repaint()

    def render(self, ctx):
        progress = self.curved.value
        angle = progress * 360
```

---

## 2. 隐式动画使用示例

隐式动画只需修改组件属性，动画自动触发，子组件对动画零感知。

```python
from tiny_gui.ui.display.implicit_animations import (
    AnimatedOpacity, AnimatedPositioned, AnimatedScale, AnimatedContainer,
)

anim_opacity = AnimatedOpacity(
    opacity=1.0, duration=0.5,
    child=Text("Hello"),
)
anim_opacity.opacity = 0.3

anim_position = AnimatedPositioned(
    left=0, top=0, duration=0.5,
    child=Text("World"),
)
anim_position.left = 80

anim_scale = AnimatedScale(
    scale=1.0, duration=0.5,
    child=Text("Scale"),
)
anim_scale.scale = 1.5

anim_container = AnimatedContainer(
    width=100, height=40, color=(64, 158, 255), duration=0.5,
    child=Text("Container"),
)
anim_container.width = 200
anim_container.height = 60
anim_container.color = (230, 162, 60)
```

---

## 3. 隐式动画内部工作原理

```
属性 setter 被调用（如 anim.opacity = 0.3）
       ↓
比较新旧值，不同则：
  1. 获取当前动画插值作为 Tween.begin
  2. 新属性值作为 Tween.end
  3. 创建新 Tween，绑定到 CurvedAnimation
  4. AnimationController.reset() + forward()
  5. AnimationManager 接管帧调度
       ↓
每帧 AnimationManager._process_frame(delta)：
  → AnimationController 推进进度
  → Tween 计算当前插值
  → _on_animation_changed() 回调
       ↓
┌──────────────────────────────────────────────┐
│ _on_animation_changed():                     │
│                                              │
│  AnimatedOpacity    → request_repaint()      │
│  AnimatedPositioned → request_repaint()      │
│  AnimatedScale      → request_repaint()      │
│  AnimatedContainer  → request_layout()  ← ！ │
│                                              │
│  只有尺寸变化才需要重新布局子组件              │
└──────────────────────────────────────────────┘
       ↓
render() 使用 _xxx_anim.value（当前帧插值）绘制
```

---

## 4. 与 Flutter 对照

### 4.1 帧调度对照

| Flutter 概念 | tiny_gui 实现 | 作用 |
|---|---|---|
| `SchedulerBinding.scheduleFrame()` | `WindowManager.schedule_repaint(hwnd)` | 请求下一帧 |
| `_hasScheduledFrame` | `Window._frame_scheduled` | 防止重复调度 |
| VSync 信号 | `SetTimer` + `WM_TIMER` | 模拟 VSync 时序 |
| `handleBeginFrame()` | `WM_TIMER` → `InvalidateRect` → `WM_PAINT` | 帧回调 |
| 显示器刷新率 | `GetDeviceCaps(VREFRESH)` | 动态帧间隔 |
| `Ticker` | `Animatable` | 动画驱动接口 |
| `AnimationController` | `AnimationController` | 进度控制器 |

### 4.2 隐式动画对照

| 概念 | Flutter | tiny_gui |
|------|---------|----------|
| 动画触发 | `didUpdateWidget` 比较新旧属性 | property setter 比较新旧值 |
| 值插值 | `Tween` / `ColorTween` | `Tween` / `ColorTween` |
| 每帧更新 | `setState` → `build` → `layout` | `request_layout()` / `request_repaint()` |
| 子组件感知 | 零感知 | 零感知 |
| 布局期间防触发 | Widget 不可变，重建时自然区分 | `_layout_flag` 标记 |
| 容器尺寸动画 | `Container` 用新约束 rebuild | `request_layout()` 重新布局子组件 |
