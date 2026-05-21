# Tiny GUI 布局流程文档

## 概述

Tiny GUI 采用 **Flutter 风格的两阶段约束驱动布局系统**。核心原则：

1. **Constraints go down** — 父组件向下传递约束
2. **Sizes go up** — 子组件向上返回尺寸
3. **Parent sets position** — 父组件决定子组件位置

---

## 核心概念

### BoxConstraints（盒模型约束）

```python
class BoxConstraints:
    def __init__(self, min_width=0, max_width=float('inf'),
                 min_height=0, max_height=float('inf')):

    def constrain(width, height):  # 根据约束限制尺寸
    def is_tight():                # min == max？
    def tight(width, height):      # 静态工厂：创建紧约束
    def loose(width, height):      # 静态工厂：创建松约束
    def expand():                  # 静态工厂：无限扩展约束
```

- **紧约束（Tight）**：`min == max`，子组件必须精确为此尺寸
- **松约束（Loose）**：`min == 0, max == N`，子组件最大不超过 N
- **无限约束**：`max == inf`，子组件可以任意大

### 布局入口

每个组件的 `layout(constraints)` 方法是唯一布局入口。调用链从 Window 的 `_on_paint()` 启动：

```
Window._on_paint()
  → window.layout(BoxConstraints.tight(window_w, window_h))
    → child.layout(child_constraints)
      → 递归布局整棵组件树
```

---

## 两阶段布局流程（Flex 容器：Row / Column）

Flutter 的 `RenderFlex.performLayout()` 使用多阶段布局。Tiny GUI 的 Row 和 Column 采用相同的策略：

### 整体流程图

```
┌─ Phase 1: 测量（Measure）────────────────────────────┐
│  对所有非 flexible 子组件：                             │
│    child.layout(loose_cross_axis_constraints)          │
│      → max_height 可能是 inf（交叉轴尚未确定）            │
│      → 子组件返回自身首选尺寸                             │
│                                                        │
│  max_child_height = max(所有子组件高度)                  │
│  final_height = max_child_height + 2 * padding         │
├───────────────────────────────────────────────────────┤
│  Phase 2: 再布局（Re-layout with tight cross-axis）    │
│  对所有非 flexible 子组件：                             │
│    child.layout(max_height = max_child_height)          │
│      → 交叉轴约束 now tight（已知 max_child_height）     │
│      → Divider 等组件可以填满交叉轴 ✅                    │
│      → 返回的尺寸作为最终尺寸                             │
├───────────────────────────────────────────────────────┤
│  Phase 3: 定位（Position）                             │
│  对所有子组件：                                         │
│    根据 cross_axis_align 计算交叉轴 y                    │
│    child.set_bounds_internal(x, y, w, h)               │
│      → 设置最终位置和尺寸                                │
└───────────────────────────────────────────────────────┘
```

### Phase 1 详解：测量

以 **Row** 为例，Phase 1 对所有非 flexible 子组件调用 `layout()`：

```python
# Row.layout() 中 Phase 1
available_height = constraints.max_height - 2 * self.padding
# available_height 可能是 inf（因为 Row 的父容器可能高度无限）

for i in non_flex_indices:
    child = self._children[i]
    child_constraints = BoxConstraints(
        min_width=0,
        max_width=float('inf'),      # 主轴方向宽松
        min_height=0,
        max_height=available_height   # 交叉轴：可能为 inf
    )
    child_w, child_h = child.layout(child_constraints)
    child_sizes[i] = (child_w, child_h)
    max_child_height = max(max_child_height, child_h)
```

此时 `max_height` 可能是 `inf`，所以 **Divider** 等需要在交叉轴填满的组件无法在此阶段确定高度。它们会返回首选/最小尺寸。

### Phase 2 详解：再布局

确定了 `max_child_height` 后，用 **tight 交叉轴约束** 对所有非 flexible 子组件重新 layout：

```python
# Row.layout() 中 Phase 2
tight_height = max_child_height

for i in range(len(self._children)):
    if child_sizes[i] is not None and not self._is_flexible(self._children[i]):
        child = self._children[i]
        child_constraints = BoxConstraints(
            min_width=0,
            max_width=float('inf'),   # 主轴仍然宽松
            min_height=0,
            max_height=tight_height    # 交叉轴 now tight！
        )
        child_w, child_h = child.layout(child_constraints)
        child_sizes[i] = (child_w, child_h)  # 更新为最终尺寸
```

**为什么跳过 flexible 子组件？**

Flexible 子组件的尺寸在 Phase 1 中已经被精确分配（按 flex 比例），不需要重新测量。跳过它们避免覆盖已计算好的尺寸。

### Phase 3 详解：定位

根据 `cross_axis_align` 计算每个子组件在交叉轴上的 y 坐标，调用 `set_bounds_internal`：

```python
# Row.layout() 中 Phase 3
for i, child in enumerate(self._children):
    child_w, child_h = child_sizes[i]

    if cross_align == CrossAxisAlignment.CENTER:
        child_y = self.padding + (max_child_height - child_h) // 2
    elif cross_align == CrossAxisAlignment.END:
        child_y = self.padding + (max_child_height - child_h)
    elif cross_align == CrossAxisAlignment.STRETCH:
        child_y = self.padding
        child_h = max_child_height                      # 强制拉伸到交叉轴高度
    else:
        child_y = self.padding

    child.set_bounds_internal(current_x, child_y, child_w, child_h)
```

### Column 的对称逻辑

Column 的流程与 Row 完全对称，只是主轴和交叉轴互换：

| | Row | Column |
|---|---|---|
| 主轴 | 水平（宽度） | 垂直（高度） |
| 交叉轴 | 垂直（高度） | 水平（宽度） |
| Phase 1 max | `available_height`（可能 inf） | `available_width`（可能 inf） |
| Phase 2 tight | `max_height = max_child_height` | `max_width = max_child_width` |
| Phase 3 cross | 计算 y 坐标 | 计算 x 坐标 |
| STRETCH | `child_h = max_child_height` | `child_w = max_child_width` |

---

## 单个组件的布局（以 Divider 为例）

组件在 `layout()` 中根据约束决定自身尺寸，不依赖父容器的已计算尺寸。

### 水平分割线（HORIZONTAL）

```python
# 宽度：撑满父容器
self.width = constraints.max_width if constraints.max_width != float('inf') else pref_w
# 高度：使用首选值（由 margin + line_width/text 计算）
self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
```

水平分割线高度固定（margin × 2 + 内容高度），不随约束变化。

### 垂直分割线（VERTICAL）

```python
if constraints.max_height != float('inf'):
    self.height = max(pref_h, constraints.max_height)  # 撑满父容器交叉轴
elif pref_h > 0:
    self.height = pref_h                                # 有文字时的最小高度
else:
    self.height = 1                                     # 无文字的占位高度
```

| 场景 | Phase 1 约束 | 返回高度 | Phase 2 约束 | 最终高度 |
|---|---|---|---|---|
| Row 中的垂直 Divider | `max_height = inf` | 1 | `max_height = max_child_height` | 撑满 Row |
| 有文字的垂直 Divider | `max_height = inf` | 文字最小高度 | `max_height = max_child_height` | 撑满 Row |
| 有 tight 约束的外层 | `max_height = 500` | 500 | 不需要 re-layout | 500 |

`set_bounds_internal` 水平分割线只覆盖高度字段保持自身高度：

```python
def set_bounds_internal(self, x, y, width, height):
    if self._direction == DividerDirection.HORIZONTAL:
        height = self.height  # 保持 layout() 计算的高度
    super().set_bounds_internal(x, y, width, height)
```

---

## 与 Flutter 的对比

| 维度 | Flutter | Tiny GUI |
|---|---|---|
| 布局阶段 | 多阶段（measure → layout → position） | 两阶段（Phase 1 测量 → Phase 2 tight re-layout → Phase 3 定位） |
| Phase 1 约束 | 子组件收到宽松交叉轴约束 | 相同 |
| Phase 2 再布局 | Flutter 内部由 RenderObject 协议处理 | 显式 re-layout，传入 tight 交叉轴 |
| VerticalDivider 高度 | `SizedBox` 自动填满父容器约束 | `layout()` 中根据 `constraints.max_height` 决定 |
| Flexible | 通过 `RenderFlex` 的 flex 分配机制 | 跳过 re-layout，保持 Phase 1 分配的尺寸 |

---

## 其他布局容器

### Padding

```python
def layout(self, constraints):
    # 减少约束 → 布局子组件 → 尺寸 + padding → constrain 返回
    child_constraints = BoxConstraints(
        max_width = constraints.max_width - padding_horizontal,
        max_height = constraints.max_height - padding_vertical,
    )
    child_w, child_h = child.layout(child_constraints)
    child.set_bounds_internal(padding_left, padding_top, child_w, child_h)
    return constraints.constrain(child_w + pad_h, child_h + pad_v)
```

### ListView（虚拟滚动）

ListView 是特殊的滚动容器，不支持 STRETCH 交叉轴对齐，不参与 Phase 2 re-layout。子组件按自身尺寸排列，超出视口的部分通过 `scroll_offset` 偏移渲染。

### Stack

`Stack` 对所有子组件传入相同的约束（Stack 的自身尺寸）。每个子组件独立计算尺寸，`Positioned` 子组件通过 `top/left/right/bottom` 精确定位。

### Wrap

`Wrap` 对子组件进行流式布局，当一行放不下时自动换行。不支持 Flexible 子组件和 Phase 2 re-layout。

---

## 布局生命周期

```
属性变化 (property.setter)
  → request_layout()
    → Window 收到 WM_PAINT
      → _on_paint()
        → window.layout(tight_constraints)   ← 根组件开始递归布局
          → Row/Column.layout()              ← Phase 1: 测量
          → Row/Column.layout()              ← Phase 2: tight re-layout
          → child.set_bounds_internal()      ← Phase 3: 定位
        → update_absolute_position()         ← 更新绝对坐标缓存
        → render()                           ← 渲染
```

### 关键方法

| 方法 | 作用 |
|---|---|
| `layout(constraints)` | 接收约束，计算并返回自身尺寸。容器组件递归调用子组件 |
| `set_bounds_internal(x, y, w, h)` | 设置最终位置和尺寸（父组件调用），同时更新绝对坐标缓存 |
| `get_preferred_size()` | 返回组件无约束时的首选尺寸（用于估算） |
| `request_layout()` | 标记需要重新布局，触发下次 WM_PAINT |
