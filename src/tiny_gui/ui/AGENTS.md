# 组件编写契约（src/tiny_gui/ui）

> 上级契约：[根 AGENTS.md](../../../AGENTS.md)。本文只覆盖**组件层**的实现细则；冲突时以根契约与代码为准。
> 适用：`ui/` 下所有手写组件（`display` / `feedback` / `form` / `layouts` / `navigation` / `effects` / `chart` / `control_flow`）。

## 1. 布局（对应根 §5 §19）

**唯一入口**：`layout(constraints)`。约束向下、尺寸向上、父决定位置、每帧每子只算一次。

```python
def layout(self, constraints: Constraints) -> Size:
    child = self._label
    child_size = child.layout(constraints.loosen())        # 1. 约束下传
    child.set_bounds_internal(pad, pad, child_size.w, child_size.h)  # 2. 完整边界
    w, h = child_size.w + pad * 2, child_size.h + pad * 2
    return constraints.constrain(w, h)                      # 3. 约束闭合
```

- **必须** `set_bounds_internal(x, y, w, h)` 四参数齐全；只设 `offset_x/offset_y` 会让子组件按 0×0 渲染。
- **必须** 出口 `constraints.constrain(w, h)`；忽略父约束 = 布局越界。
- **尺寸先测内容**：内容驱动容器先 `get_preferred_size()` 量内容宽，**不得**用可用宽均分（两字标签会被拉到 250px）；放不下才退等分。
- **禁止**：`render()` 里算尺寸；`layout()` 里遍历父链；同一子组件每帧 `layout()` 两次；改写父已分配的尺寸。

## 2. 渲染与坐标（对应根 §18）

**布局阶段算坐标，渲染阶段只画局部 (0,0)。**

- 只覆写 `render()`，**不覆写 `paint()`**——框架的 `paint()` 负责 `save → translate(offset) → render → restore` 与视口剔除。
- 容器里直接 `child.paint(context)`；**禁止** `child.render(context)`、**禁止**自己 `save/translate/restore`。
- **超出布局矩形绘制**（阴影 / 角标 / 光晕 / 值文本 / Transform）→ **必须**重写 `paint_bounds()` 返回保守边界；对子树施加绘制期变换的组件置 `_allows_subtree_culling = False`。
- **滚动偏移必须烤进子组件 offset**（layout 阶段），**禁止**新增绘制期平移或 `get_child_offset()`；效果组件同步覆写 `find_component_at()` 保证视觉与命中同源。

## 3. 视觉矩形与命中矩形（历史事故高发区）

- 小热区（关闭图标、步进按钮、拖拽手柄）拆两个矩形：`_icon_rect()` 视觉、`_hit_rect()` 外扩命中。
- **命中矩形不得反向挤压布局**（曾经为放大热区而缩排文字，导致图标压字）。
- **命中前先做区域守卫**：先判局部坐标是否落在区域，再换算；**负坐标 / 输入区内坐标不得被 `int()` 向零取整**（会命中相邻元素）。

```python
def find_component_at(self, x: float, y: float):
    if not self._hit_rect().contains(x, y):   # 先守卫，再换算
        return None
    return super().find_component_at(x, y)
```

## 4. 参数与属性（对应根 §10 §11 §12 §17）

**三层分类**：框架要读 → 基类；多组件共享 → 通用规范；只有本组件用 → 私有参数。

- 构造器顺序固定：`基类 → 通用 → 样式覆盖 → 私有 → 行为 → 子组件`；`super().__init__(**kwargs)` **不得**传业务参数。
- **样式 / 尺寸默认一律 `None`**，经 `effective_xxx` 统一出口；`render` / `layout` 只读 `effective_xxx`，不读 `_xxx` 或档位映射表。
- **优先级链**：具体值 → 组件覆盖 → `type` / `size` 档位 / schema 默认 → 主题 Alias 默认。
- **所有 `__init__` 参数都要有 property**；机械样板用 `reactive_attr`，只有含缓存清理 / 子组件重建 / 钳制校验 / 多字段联动 / 派生默认值时才手写。

```python
height = reactive_attr(default=None, invalidates="layout")   # 尺寸变化 → 重排
color  = reactive_attr(default=None, invalidates="repaint")  # 纯视觉   → 重绘
```

**构造器陷阱（最常踩）**：

- setter 在相等守卫里读私有字段 → 该字段必须在**第一次 setter 调用之前**初始化，且**不得**放在 `super().__init__()` 之前（放 `super()` 之后并注释）。
- **例外**：基类 kwargs 循环会在 `super()` 期间回调同名 setter（`Window.title/width/height`、`Modal.visible`、picker 虚拟钩子）→ 必须前置初始化并注释原因。
- **赋值为依赖顺序**：子组件若在 setter 里读某属性（如 `preferred_height` 先于 `options` / `value`），被依赖者先赋值。
- **用户尺寸走 `preferred_width` / `preferred_height`**；`width` / `height` 是布局结果，**禁止**定义与基类同名的 property。

## 5. 事件（对应根 §9.2 §22）

- 便捷回调（`on_click` / `on_change`）**统一接收原生 `Event`**；业务回调载荷是**值**。
- **容器悬停 / 移出必须 `on(..., capture=False)`**：`capture=True` 会收到子组件的 LEAVE，把"移进子组件"误判成整体移出；容器自行维护 `_hovered`。
- 拦截子组件交互用 **hit-testing**（重写 `find_component_at`），不是 `capture=True`。
- 未识别的 `on_*` 构造参数**必须报错**，不得静默忽略。

## 6. 枚举与颜色（对应根 §15 §16）

- 参数签名 `Union[SomeEnum, str]`，构造器 / setter 走 `self.convert_enum(...)`；内部**只比枚举**。
- **不预留未实现成员**——枚举只对应已实现能力。
- 颜色统一 `Color.from_hex()` / `Color.to_rgb()`；**禁止**自写 `_hex_to_rgb`；主题 token 已是 `Color`，**禁止** `from_hex → to_rgb` 往返。

## 7. 主题令牌（对应根 §6）

- 颜色走 resolver（`button_colors` / `tag_colors` / `alert_colors`），尺寸 / 间距走 `ui/_metrics.py`；**禁止**拼 Map token 名、**禁止**硬编码色值 / 字号 / 圆角 / 间距。
- **禁止在类属性、模块常量、`__init__` 默认参数里缓存主题值**——主题可运行时切换，必须 render / layout 时动态读；`effective_xxx` 默认参数一律 `Optional = None`。
- `disabled` **只禁交互，不覆盖语义色**（不得把主色灰化到不可辨）。

## 8. 动画与定时（对应根 §8）

- 逐帧连续变化 → `AnimationController` + `Tween` / `CurvedAnimation`，或包一层 `AnimatedProps`；**禁止** `time.time()` 手工插值、自建 easing。
- 定时点 → `window.timer_manager`；**禁止** `set_interval(cb, 16)` 当帧循环、**禁止** `threading.Timer` 做 UI 定时。
- **直接实现 `Animatable` 的组件必须在 `on_animation_frame` 里对本帧变化区域 `request_repaint()`**，否则分层渲染下该层永不重绘。
- 装饰动效判 `should_animate()`（`reduced` 停）；状态循环判 `should_animate_status()`（仅 `off` 停）；偏好须在挂载前读取。
- 包装 / 效果组件**布局透明代理**：父约束原样下传，自身尺寸取子组件 `layout()` 返回值。

## 9. 交付清单

- 测试放 `tests/ui/<domain>/test_<component>.py`，至少覆盖：默认值 / 枚举字符串 / 尺寸档位 / 布局约束 / 命中 / 事件 / 主题切换各 1 例。
- 演示放 `examples/<domain>/demo_<component>.py`，提供 `create_demo_window()`，并同步 `tests/example_smoke/demo_manifest.py`。
- docstring 写清参数语义、默认值与单位（时间参数用**秒**）。
- 提交前跑通根契约「本地质量门禁」三条命令。

> 逐项自检表见 [docs/CHECKLIST_component.md](../../../docs/CHECKLIST_component.md)。
