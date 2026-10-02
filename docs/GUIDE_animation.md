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

隐式动画只需修改组件属性（或调用 `update()`），动画自动触发，子组件对动画零感知。
统一由 `AnimatedProps` 组件实现：包裹任意组件，逐帧把目标属性写入子组件。

```python
from tiny_gui.core import Color
from tiny_gui.ui.display.animated_props import AnimatedProps
from tiny_gui.ui.effects import Opacity, Transform
from tiny_gui.ui.layouts.align import Alignment, Align

# 透明度动画：构造 kwargs 为初始快照，update() 触发动画
anim_opacity = AnimatedProps(
    opacity=1.0, duration=0.5,
    child=Opacity(child=Text("Hello")),
)
anim_opacity.update(opacity=0.3)

# 位移动画（Transform dx/dy）
anim_position = AnimatedProps(
    dx=0, dy=0, duration=0.5,
    child=Transform(child=Text("World")),
)
anim_position.update(dx=80)

# 缩放动画（Transform scale_x/scale_y）
anim_scale = AnimatedProps(
    scale_x=1.0, scale_y=1.0, duration=0.5,
    child=Transform(child=Text("Scale")),
)
anim_scale.update(scale_x=1.5, scale_y=1.5)

# 尺寸/颜色动画（Container preferred_width/height + bg_color）
anim_container = AnimatedProps(
    preferred_width=100, preferred_height=40,
    bg_color=Color(64, 158, 255), duration=0.5,
    child=Container(width=100, height=40, bg_color=Color(64, 158, 255), child=Text("Container")),
)
anim_container.update(preferred_width=200, preferred_height=60, bg_color=Color(230, 162, 60))

# 对齐动画（Align.alignment，Alignment 逐分量插值）
anim_align = AnimatedProps(
    alignment=Alignment(-1.0, -1.0), duration=0.5,
    child=Align(alignment=Alignment(-1.0, -1.0), child=box),
)
anim_align.update(alignment=Alignment(1.0, 1.0))
```

**支持的目标值类型：**

| 目标值 | 插值方式 | 典型属性 |
|:---|:---|:---|
| 数值 | `Tween` | `opacity`, `rotation`, `scale_x/y`, `dx/dy`, `reveal`, `preferred_width/height` |
| `Color` / 颜色字符串 / rgb 元组 | `ColorTween` | `bg_color`, `border_color`, `shadow_color` |
| 数值元组 | 逐分量 | `padding`, `margin` |
| `Alignment(x, y)` | 逐分量 | `Align.alignment` |

**触发时机：**

| 参数 | 默认 | 说明 |
|:---|:---|:---|
| `animate_on_mount` | `False` | 挂载时从子组件初值动画到目标（播放一次）；`False` 时构造 kwargs 直接快照 |
| `repeat` | `None` | 循环次数：`None` 不循环 / `0` 无限 / `N` 重复 N 次。非 `None` 时隐含挂载启动 |
| `auto_reverse` | `False` | 循环时往返（呼吸）；仅配合 `repeat` |
| `keep_repeat_on_update` | `True` | `update()` 时是否保留循环配置 |

```python
# 挂载播放一次（fade-in）
fade_in = AnimatedProps(opacity=0.0, duration=0.5, animate_on_mount=True, child=box)

# 无限呼吸：挂载即播放，1.0 ↔ 0.2 往返
breath = AnimatedProps(
    opacity=0.2, duration=1.2, repeat=0, auto_reverse=True,
    child=Opacity(opacity=1.0, child=box),
)
breath.stop()  # 停止呼吸，保留当前值
```

### 2.1 已废弃：FadeTransition / ScaleTransition / SlideTransition

`FadeTransition`、`ScaleTransition`、`SlideTransition`（`ui/display/transition.py`）是旧式过渡组件，**已废弃**（构造时发出 `DeprecationWarning`）。它们只是 `AnimatedProps` 组合的固定封装，新代码按下表迁移：

| 旧组件（已废弃） | 推荐写法（AnimatedProps 组合） |
|:---|:---|
| `FadeTransition(visible=v, duration=d, child=box)` | `AnimatedProps(opacity=1.0 if v else 0.0, duration=d, child=Opacity(opacity=1.0 if v else 0.0, child=box))` |
| `ScaleTransition(visible=v, duration=d, child=box)` | `AnimatedProps(scale_x=..., scale_y=..., duration=d, child=Transform(scale_x=..., scale_y=..., child=box))` |
| `SlideTransition(visible=v, direction="left", duration=d, child=box)` | `AnimatedProps(dx=..., duration=d, child=Transform(dx=..., child=box))` |

```python
from tiny_gui.core import create_effect

# 旧（已废弃）：visible 布尔门控自动 forward/reverse
fade = FadeTransition(visible=False, duration=0.3, child=box)
fade.visible = True   # 淡入

# 新：AnimatedProps 组合，切换时手动 update()
fade = AnimatedProps(opacity=0.0, duration=0.3, child=Opacity(opacity=0.0, child=box))
fade.update(opacity=1.0)   # 淡入；fade.update(opacity=0.0) 淡出

# 响应式信号驱动：在 effect 中把信号映射为 update()
create_effect(lambda: fade.update(opacity=1.0 if visible_signal() else 0.0))
```

---

## 3. 隐式动画内部工作原理

```
AnimatedProps.update(opacity=0.3)
       ↓
比较新旧目标值，不同则：
  1. 获取当前动画插值作为 Tween.begin（未在动画中的属性取子组件当前值）
  2. 新目标值作为 Tween.end
  3. 创建新 Tween，绑定到 CurvedAnimation
  4. AnimationController.reset() + forward()
  5. AnimationManager 接管帧调度
       ↓
每帧 AnimationManager._process_frame(delta)：
  → AnimationController 推进进度
  → Tween 计算当前插值
  → controller 通知 _on_animation_changed()（每帧无条件通知）
       ↓
┌──────────────────────────────────────────────┐
│ _on_animation_changed():                     │
│                                              │
│  逐属性 setattr(child, name, anim.value)     │
│  失效由子组件 setter 自行处理：               │
│    Opacity/Transform  → request_repaint()    │
│    Container/Align/Padding → request_layout()│
│                                              │
│  动画期间持续重绘由 AnimationManager          │
│  帧循环驱动，无需手动 request_repaint         │
└──────────────────────────────────────────────┘
```

关键点：
- listener 挂在 **controller** 上（每帧无条件通知），而非各 Animation——Animation 仅值变化时通知，完成帧可能因缓存值相同而静默，导致终值不写入子组件
- 子组件属性就是当前动画值（单状态语义），`find_component_at` 命中测试天然一致，无需读取插值
- 动画作用于"配置型"属性（`preferred_width` 等），布局引擎在下一帧按新配置重新布局，无需 `_layout_flag` 保护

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
| 动画触发 | `didUpdateWidget` 比较新旧属性 | `AnimatedProps.update()` 比较新旧目标 |
| 值插值 | `Tween` / `ColorTween` / `AlignmentTween` | `Tween` / `ColorTween` / 元组·Alignment 逐分量 |
| 每帧更新 | `setState` → `build` → `layout` | 逐帧 `setattr` 子组件属性，setter 自行失效 |
| 子组件感知 | 零感知 | 零感知 |
| 布局期间防触发 | Widget 不可变，重建时自然区分 | 动画作用于配置属性（`preferred_width`），天然无冲突 |
| 容器尺寸动画 | `Container` 用新约束 rebuild | `request_layout()` 重新布局子组件 |
