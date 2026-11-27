# 动画系统完整教程

> 最后校验：2026-10-25（tiny_gui 0.7.0）
> 本文档是 AGENTS.md §8 的教程补充，包含代码示例、Flutter 对照和隐式动画内部原理。
> 架构约束和禁止事项见 AGENTS.md §8。
> 时间单位：本文所有 `duration` 均为**秒**（`float`）；`TimerManager` 的毫秒参数在调度边界转换（AGENTS.md §8.6）。

---

## 1. 显式动画使用示例

显式动画需要手动管理 `AnimationController`、实现 `Animatable` 接口。

```python
from tiny_gui.core.animation import AnimationController, CurvedAnimation, Curves, Tween

class Spin(Component, Animatable):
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
│  帧循环只驱动 WM_PAINT；分层渲染的脏标记     │
│  由子组件 setter 上报（直接 Animatable §5）   │
└──────────────────────────────────────────────┘
```

关键点：
- listener 挂在 **controller** 上（每帧无条件通知），而非各 Animation——Animation 仅值变化时通知，完成帧可能因缓存值相同而静默，导致终值不写入子组件
- 子组件属性就是当前动画值（单状态语义），`find_component_at` 命中测试天然一致，无需读取插值
- 动画作用于"配置型"属性（`preferred_width` 等），布局引擎在下一帧按新配置重新布局，无需 `_layout_flag` 保护
- **分层渲染（DComp）下帧循环只驱动 WM_PAINT，不驱动脏标记**：AnimatedProps 路径的失效由子组件 setter 上报；直接实现 `Animatable` 的组件必须在 `on_animation_frame` 中调用 `request_repaint()`（见 §5）

---

## 4. 与 Flutter 对照

### 4.1 帧调度对照

| Flutter 概念 | tiny_gui 实现 | 作用 |
|---|---|---|
| `SchedulerBinding.scheduleFrame()` | `IWindow.schedule_repaint()`（Windows 实现：`WindowsWindow.schedule_repaint()`） | 请求下一帧 |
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

---

## 5. 直接 Animatable 的逐帧失效义务（分层渲染）

`AnimationManager` 帧循环（`schedule_repaint` → WM_TIMER → `invalidate_rect`）只驱动 WM_PAINT。**DComp 分层渲染下绘制完全由脏标记驱动**：渲染器经 `should_paint_layer` 跳过干净视觉组，脏标记只能由组件调用 `request_repaint()` / `request_layout()` 上报（`mark_layer_dirty`）。因此：

- **直接实现 `Animatable` 的组件**（`Spin` / `SimpleLoading` / `DotLoading` / `Progress(indeterminate)` 等）：必须在 `on_animation_frame` 中对变化的可视区域调用 `self.request_repaint()`。
- **controller + listener 模式**（`Message` 入场动画 / `Collapse` 等）：在 listener 中调用 `request_repaint()`（或经子组件 setter 间接失效）。
- **`AnimatedProps` 路径**：无需额外处理——逐帧 `setattr` 子组件属性，子组件 setter 已自动失效。

```python
# ✅ 直接 Animatable：推进 + 逐帧失效
def on_animation_frame(self, frame: AnimationFrame):
    self._angle = (self._angle - 360 * frame.delta_time) % 360
    self.request_repaint()

# ✅ controller listener：入场/过渡动画
ctrl.add_listener(self._on_anim_frame)   # def _on_anim_frame(self): self.request_repaint()

# ❌ 依赖"帧循环会自动重绘"的假设：分层渲染下所在层永远干净 → 视觉冻结
#    （历史症状：demo_loading 的指示器仅在滚动 ListView 时转动）
def on_animation_frame(self, frame: AnimationFrame):
    self._angle = (self._angle - 360 * frame.delta_time) % 360
```

为什么不会造成双通道自激循环：

1. `on_animation_frame` 在 `_on_paint` 的 TRANSIENT 阶段执行，此时 `_painting=True`：`request_repaint_from` 只上报 `mark_layer_dirty` + 挂起 `_pending_repaint`，**不**立即 `invalidate`；
2. 同帧 `begin_layered_frame` 快照脏状态 → 按脏区重绘（DComp 享受部分更新，只重绘动画组件所在脏区）；
3. 帧末 `_frame_scheduled=True` 时跳过补 invalidate，下一帧仍由 WM_TIMER 单通道驱动。

单层渲染（D2D）/headless 后端零额外开销：整窗重绘语义下 `request_repaint` 只挂起补帧标记。

> 回归测试：`tests/ui/test_window_layers.py::TestAnimationFrameInvalidation`（`LayeredHeadlessRenderer` 断言动画帧标脏并重绘所在视觉组，覆盖 Loading 三件套 / Progress / Message 入场）。

### 5.1 暂停协议：隐藏浮层内的循环动画

隐藏条目（组件级 `hide()` / `release` 保留实例）内的 loading 指示器不应继续驱动帧循环。
需要"隐藏即暂停、显示续播"的**循环动画**可实现 `Animatable.is_animation_paused()`：

- `_LoadingBase`（`Spin` / `SimpleLoading` / `DotLoading`）按**有效可见性**判断：自身及全部
  祖先（含所属浮层条目）均可见才推进；
- `AnimationManager` 跳过暂停项、**保留注册**（不剪枝）：隐藏期间其他动画驱动帧后，
  再次显示仍从当前进度续播，不需要重新 `register()`；
- 暂停项不计入 `has_active_animations()`：只有隐藏 loading 时窗口帧循环保持空闲
  （最小化恢复也不会重新调度）。

```python
# ✅ 循环动画：实现暂停协议（仅 _LoadingBase 这类可安全恢复的动画）
def is_animation_paused(self) -> bool:
    return not self._is_effectively_visible()   # 父链可见性

# ❌ 退场动画不要实现：依赖 on_end 完成移除，暂停后永远无法清理
#    _AnimatedOverlayBase 淡出 / Message / Notification 退场
```

> 回归测试：`tests/core/test_animation.py::TestAnimationPauseProtocol`、
> `tests/ui/services/test_loading_service.py::TestHiddenAnimationPause`。


### 5.2 帧节拍单通道与淡出收尾帧

- **时序保证（无自激循环）**：TRANSIENT 阶段 `_painting=True`，`request_repaint_from` 只
  `mark_layer_dirty` + 挂起 `_pending_repaint`，不立即 invalidate；下一帧仍由帧节拍单通道驱动
  （`FrameClock` 优先，`WM_TIMER` 仅回退）。
- **淡出收尾帧**：最后一帧 `visible` 已转 False，但 `paint_layers` 对「隐藏但
  `should_paint_layer` 为真」的浮层组仍绘制一次——这是清空表面、避免残影的收尾帧，不能跳过。

## 6. 浮层动画：绘制期属性优先与条目级布局根

浮层（Modal / Drawer / Message / Notification / Popover / 选择器面板）的动画分两类，
选择错误的机制会带来**整窗布局 + 全层重绘**：

| 动画 | 允许的机制 | 禁止 |
|:---|:---|:---|
| 显隐、淡入淡出、堆叠让位、hover 展开 | 绘制期属性：opacity / transform / scale / clip / 内部绘制几何（如 `Message` 的上边距在 render/命中时平移） | 动画帧 `request_layout()` |
| 滚动吸附、`Collapse`、`AnimatedProps` 改布局属性 | `request_layout()`，但必须落在**条目级布局根**内（ADR 0008）：只重排该条目、只标脏该条目视觉组 | 触发整窗布局 / `mark_all_layers_dirty` |

### 6.1 正反例

```python
# ✅ 显隐动画：进度只影响绘制（Modal / Drawer / Message 入场）
ctrl.add_listener(self._on_anim_changed)
def _on_anim_changed(self):
    self.request_repaint()          # 只重绘所属条目，不重排

def render(self, context):
    progress = self._anim_tween.value
    context.push_opacity(progress)  # 绘制期属性
    ...

# ✅ 布局动画：滚动吸附在浮层条目内（TimePanel 列）
def _on_scroll_anim(self):
    self._list.scroll_offset = self._scroll_anim.value   # setter 内部 request_layout
    # 动画帧只重排选择器条目；frame tokens 只含选择器条目层

# ❌ 动画帧改布局属性：每帧整窗布局 + mark_all_layers_dirty
def _on_anim_changed(self):
    self.padding = int(20 * self._anim_tween.value)      # 触发 request_layout
    self.request_layout()

# ❌ 为滚动动画新增绘制期平移（与 AGENTS §18 冲突）
def render(self, context):
    context.translate(0, -self.scroll_offset)            # 命中/裁剪会与视觉脱节
```

### 6.2 测试写法（分层渲染帧 token）

使用 `tests/ui/_layered.py` 的分层测试桩断言「动画帧只重绘条目层」：

```python
from tests.ui._layered import BASE_LAYER, make_layered_window

def test_picker_snap_only_repaints_picker_layer(layered_window):
    win, runner, renderer = make_layered_window(layered_window)  # 或 layered_window(...)
    panel = TimePanel(value=time(8, 0, 0))
    win.show_overlay(panel, layer="popover")
    runner.pump_frame()              # 打开面板：结构性变化 → 整窗布局一次

    renderer.reset_recording()
    all_dirty_before = renderer.all_dirty_calls
    panel.value = time(11, 0, 0)     # 公开 API 触发吸附动画

    for _ in range(40):
        runner.pump_frame()
        win.animation_manager._process_frame(1 / 60)
        if not win.animation_manager.has_active_animations():
            break

    assert renderer.frames
    assert all(BASE_LAYER not in frame for frame in renderer.frames)  # base 不参与
    assert renderer.all_dirty_calls == all_dirty_before               # 无整窗布局
    assert any(frame == [panel] for frame in renderer.frames)
```

要点：

- **用公开组件路径触发**（`TimePanel.value` / `TimePicker` 面板点选），不要直接构造私有
  `_TimeColumn`；
- 首帧/结构变化帧允许整窗布局；断言「动画稳定帧」时先 `reset_recording()` 并跳过首帧；
- 单层渲染器（D2D/headless 默认）整窗重绘，帧 token 断言只对 `supports_layers=True` 有意义。

> 存量例外已删除：条目级布局根落地后，时间滚轮吸附按上述验收，不再登记例外。

## 7. 核心能力优先（组件实现约束）

组件实现机制性能力时必须使用核心层设施，禁止手写等价机制（AGENTS §8.4 的完整对照表）：

| 能力 | 核心模块 | 标准接入 |
|:---|:---|:---|
| 逐帧连续变化 | `core/animation.py` | `AnimationController` + `Tween` / `CurvedAnimation`，或 `AnimatedProps` |
| 定时点触发 | `core/timer_manager.py` | `set_timer` / `set_interval`，用毕 `kill_timer`，`on_unmount` 兜底 |
| 焦点 / 鼠标捕获 | `core/focus_manager.py` | `request_focus` / `request_mouse_capture` / `release_mouse_capture` |
| 浮层展示 | `ui/overlay/` | `layer=` / `OverlayComponent` / `Overlay` / `Window.show_overlay()` |
| 主线程 / 后台 | `core/event_loop.py` / `scheduler.py` / `background.py` | `event_loop.post_event` / `run_in_background` |
| 属性绑定 | `core/reactive.py` + `binding.py` | 直接赋值，由 `_wrap_property_setter` 处理 |

**禁止**：`time.time()` / `time.monotonic()` 手工插值；`set_interval(cb, 16)` 充当帧循环；
`threading.Timer` / 自建线程做 UI 定时；自建 easing / lerp（用 `Curves` / `Tween` /
`ColorTween`）。`time.*` 仅允许用于性能统计与平台输入时序守卫（如 IME）。

> "能力未用 ≠ 违规"：组件缺过渡动画是功能缺口，补齐时必须用核心能力实现。
