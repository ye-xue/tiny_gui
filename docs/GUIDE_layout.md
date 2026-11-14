# Tiny GUI 布局指南

> 两层模型：**AntD 公共面** 负责「怎么写」，**Flutter 约束内核** 负责「怎么算」。
> 公共词汇向 Ant Design 收敛，布局引擎保持单趟约束协议不变。

## 1. 两层模型

| 层 | 面向 | 组件 | 语义 |
|:---|:---|:---|:---|
| **AntD 公共面** | 应用开发者 | `Row` / `Col`（24 栅格）、`Flex`、`Space`、`Layout` / `Header` / `Sider` / `Content` / `Footer`、`Divider` | Ant Design v6 词汇与默认值 |
| **Flutter 约束内核** | 框架/组件开发者 | `HBox` / `VBox`、`Flexible` / `Expanded` / `Spacer`、`Wrap`、`Stack`、`Align`、`Center`、`SizedBox`、`Padding` | 约束向下、尺寸向上、父组件定位 |

- **0.12 起**：`Row` / `Col` 是 Ant Design 24 栅格；`Column` 已删除，Flutter 语义改用 `HBox` / `VBox`（见 [MIGRATION_0.12.md](MIGRATION_0.12.md)）。
- **原语保留公开**：`HBox` / `VBox` / `Flexible` / `Expanded` / `Spacer` / `Align` / `Wrap` / `Stack` 是低层逃生口，不私有化。
- **引擎不动**：`layout(constraints)` 单趟约束布局、`set_bounds_internal` 定位语义不变；AntD 只是公共词汇层。

```python
# AntD 公共面（0.12）
Row(gutter=16, children=[Col(span=12, child=panel_a), Col(span=12, child=panel_b)])
Col(xs=24, md=12, lg=8, child=card)
Flex(justify="space-between", align="center", gap="middle", children=[title, actions])

# Flutter 约束内核（始终可用）
HBox(spacing=12, main_axis_align="center", children=[icon, Text("标题"), Spacer()])
VBox(cross_axis_align="stretch", spacing=8, children=[header, Expanded(child=body)])
```

---

## 2. AntD 公共面（0.12）

> 审计基线：Ant Design v6 文档（2026-11）。各小节只记录**已实现能力与默认值**，
> 以及与 AntD 的差异；未列出的 AntD 属性一律视为未实现。

### 2.1 栅格 `Row` / `Col`

```python
Row(
    gutter=16,                  # 非负数 / (horizontal, vertical) / {"xs": 8, "md": 16}
    justify="start",            # start / end / center / space-between / space-around / space-evenly
    align="top",                # top / middle / bottom（stretch 暂不支持）
    wrap=True,
    children=[
        Col(span=12, child=Text("左")),
        Col(span=8, offset=4, child=Text("右")),
        Col(xs=24, md=12, lg=8, child=card),   # 响应式：int 或 {"span": 12, "offset": 0}
    ],
)
```

**冻结契约（0.12）**：

| 属性 | 默认值 | 说明 |
|:---|:---|:---|
| `span` | `24` | 0..24 的整数，越界抛 `ValueError`；`span + offset > 24` 时 span 截断到剩余栅格 |
| `offset` | `0` | 左侧占位栅格数（0..24，越界抛 `ValueError`） |
| `gutter` | `0` | 列间水平间距 + 行间垂直间距；支持断点字典，**只做条目间距，行两端不内缩** |
| `wrap` | `True` | 放不下 24 栅格时换行；只接受布尔值 |
| `justify` | `"start"` | 主轴对齐；整行有剩余空间时生效 |
| `align` | `"top"` | 行内交叉轴对齐；`stretch` 未支持，抛 `ValueError` |

响应式取值只支持整数（span）或 `{"span": 12, "offset": 0}`；字典中出现其他键、
空字典、超出 0..24 的取值均在公开边界抛 `ValueError`。

**与 AntD 的差异**：

- **gutter 实现**：AntD 用 Row 负 margin + Col padding 实现，列边缘与容器对齐；Tiny GUI 直接作为条目间距，行两端不内缩。视觉等价（内容整体对齐），但 `Row` 自身不产生负外边距。
- **断点基准**：按视口宽度（`MediaQuery`）选择 `xs/sm/md/lg/xl/xxl`；无窗口上下文时回退 `constraints.max_width`。断点值为 0 / 576 / 768 / 992 / 1200 / 1600，存于主题 `grid_breakpoint_*`。
- **响应式回退**：当前断点未定义时，回退到更小的已定义断点；仍无定义则用 `span` / `offset`。
- **响应式 gutter**：`gutter` 可为 `int`、`(horizontal, vertical)` 或 `{"xs": 8, "md": (16, 12)}`；按当前断点取最近定义，未命中为 0。
- **无限宽约束**：无法计算 24 等分时，span 退化为内容宽度并记录日志（不做百分比解析）。
- **不支持**：百分比宽高、`margin`、`order`、`z-index`、CSS `flex` 简写；越界参数在公开边界抛 `ValueError`。

### 2.2 `Flex`

```python
Flex(children=[Button(text="取消"), Button(text="确定")], gap="middle")
Flex(vertical=True, justify="center", gap=12, children=[...])
Flex(wrap=True, justify="space-between", children=[...])
Flex(flex=1, children=[...])        # 在 HBox/VBox 中按 grow 分配剩余空间
```

| 属性 | 默认值 | 说明 |
|:---|:---|:---|
| `vertical` | `False` | 主轴方向 |
| `justify` | `"start"` | start / end / center / space-between / space-around / space-evenly |
| `align` | `"start"` | start / end / center / stretch（`baseline` 暂不支持） |
| `gap` | `8` | 非负数或 small(8) / middle·medium(16) / large(24) |
| `wrap` | `False` | `wrap=True` 复用 `Wrap`；此时不支持 `align="stretch"` |
| `flex` | `0` | 非负整数 grow 值（不接受 CSS `flex` 简写字符串） |

内部复用 `HBox` / `VBox` / `Wrap`；`flex > 0` 时作为弹性子项参与父容器的剩余空间分配。

### 2.3 `Space`

```python
Space(children=[Button(text="取消"), Button(text="确定")], size="middle")
Space(direction="vertical", size=12, wrap=True, align="center", children=[...])
Space(children=[Text("编辑"), Text("复制")], separator="|")
Space(align="baseline", children=[Text("14px"), Text("24px", font_size=24)])
```

| 属性 | 默认值 | 说明 |
|:---|:---|:---|
| `direction` | `"horizontal"` | horizontal / vertical |
| `size` | `"small"` | small(8) / middle(16，等价 medium) / medium(16) / large(24) 或非负整数 |
| `align` | `"start"` | 交叉轴对齐（start / center / end / stretch / baseline） |
| `wrap` | `False` | 仅水平方向自动换行 |
| `padding` | `0` | 内边距 |
| `separator` | `None` | 相邻子项之间的分隔（Component 或字符串；字符串渲染为 Text） |

`align="baseline"` 仅水平非换行模式生效：按首行文本基线对齐，无文本时回退 start 并记 debug 日志。

**与 AntD 的差异**：`split` 对应本框架的 `separator`（AntD 默认插入 Vertical Divider，此处字符串渲染为 Text，需要 Divider 请显式传入组件）；`size` 不支持 `[horizontal, vertical]` 数组形式（需要双向间距时用栅格 `gutter`）。

### 2.4 `Layout` / `Header` / `Sider` / `Content` / `Footer`

```python
Layout(children=[
    Header(child=...),
    Layout(children=[Sider(child=nav), Content(child=page)]),
    Footer(child=...),
])
```

- `Layout` 检测到 `Sider` 自动水平布局，否则垂直堆叠；`direction="horizontal" | "vertical"` 可显式覆盖。
- `Header` / `Footer` 固定高度 64（内边距 24）；`Sider` 固定宽度 200（内边距 16）；`Content` 填满剩余空间（内边距 24）。
- `Sider(collapsible=True)` 启用底部触发区：`collapsed`（传入即受控）/ `default_collapsed` /
  `collapsed_width=80` / `breakpoint="md"`（MediaQuery 自动折叠）/ `on_collapse(collapsed, type)`
  （type 为 `click` / `responsive`）/ 自定义 `trigger` 组件；展开宽度运行时用 `expanded_width`
  读写（基类 `width` 是布局结果，不能作为配置属性）。折叠宽度由 AnimationController 驱动。

**与 AntD 的差异**：以自动检测 + `direction` 覆盖代替 `hasSider` 属性；内边距采用框架 metrics（AntD 为 Header `0 50px`、Footer `24px 50px`、Content 无默认内边距）。

### 2.5 `Divider`

```python
Divider()                                       # 水平分割线
Divider(title="分组")                            # 居中标题
Divider(orientation="vertical")                 # 垂直分割线
Divider(variant="dashed", title="虚线")
```

**与 AntD 的差异**：方向参数名为 `orientation`（AntD 用 `type`，`orientation` 表示标题位置）；标题固定居中（未实现 `left` / `right` 与 `orientationMargin`）；线型支持 `solid` / `dashed`（未实现 `dotted`）；未实现 `plain`。

---

## 3. Flutter 约束内核

### 3.1 BoxConstraints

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

### 3.2 布局入口

每个组件的 `layout(constraints)` 方法是唯一布局入口。调用链从 Window 的 `_on_paint()` 启动：

```
Window._on_paint()
  → window.layout(BoxConstraints.tight(window_w, window_h))
    → child.layout(child_constraints)
      → 递归布局整棵组件树
```

### 3.3 单次布局流程（HBox / VBox）

Flutter 的 `RenderFlex.performLayout()` 中每个子组件只 layout 一次。Tiny GUI 的 `HBox` 和 `VBox` 采用相同的单次策略：

```
┌─ Phase 1: 测量（Measure）────────────────────────────┐
│  对所有非 flex 子组件：                                 │
│    child.layout(cross_axis_constraints)                │
│      → 交叉轴约束第一遍即为最终约束：                     │
│        STRETCH：cross_min == cross_max（tight）         │
│        其他对齐：cross_min = 0（loose）                 │
│      → 子组件返回的尺寸即最终尺寸                         │
│                                                        │
│  max_child_cross = max(所有子组件交叉轴尺寸)             │
│  final_cross = max_child_cross + 2 * padding           │
├───────────────────────────────────────────────────────┤
│  Phase 2: 布局 flex 子组件（单次）                      │
│  按 flex 比例分配剩余主轴空间，每个子组件 layout 一次      │
├───────────────────────────────────────────────────────┤
│  Phase 3: 定位（Position）                             │
│  对所有子组件：                                         │
│    根据 cross_axis_align 计算交叉轴位置                  │
│    child.set_bounds_internal(x, y, w, h)               │
│      → 尺寸 = layout() 返回值（不做任何覆盖）             │
└───────────────────────────────────────────────────────┘
```

#### Phase 1：测量

以 **HBox** 为例，Phase 1 对所有非 flex 子组件调用 `layout()` 一次：

```python
# HBox.layout() 中 Phase 1
available_cross = constraints.max_height - 2 * self.padding
# available_cross 可能是 inf（因为 HBox 的父容器可能高度无限）

# STRETCH 时交叉轴 tight，其他对齐时 loose
if cross_align == CrossAxisAlignment.STRETCH and available_cross != float('inf'):
    cross_min = cross_max = available_cross
else:
    cross_min, cross_max = 0, available_cross

for i in non_flex_indices:
    child = self._children[i]
    child_constraints = BoxConstraints(
        min_width=0,
        max_width=float('inf'),   # 主轴方向宽松
        min_height=cross_min,
        max_height=cross_max,     # 交叉轴：第一遍即最终约束
    )
    child_w, child_h = child.layout(child_constraints)
    child_sizes[i] = (child_w, child_h)  # 即最终尺寸
    max_child_cross = max(max_child_cross, child_h)
```

- **STRETCH**：交叉轴直接传 tight 约束（`min == max`），子组件第一遍就返回拉伸后的尺寸，无需事后覆盖 bounds
- **其他对齐**：交叉轴 loose（`min = 0`），子组件保持自然尺寸
- 交叉轴无限（`max == inf`）时 STRETCH 退化为 loose——无法构造 tight 的无限约束
- 需要"撑满可用交叉轴"的组件（如 `Divider`）**自行在 `layout()` 中处理约束**：有限交叉轴时填满可用空间，无限约束时使用自身首选尺寸

#### Phase 2：flex 子组件分配

剩余主轴空间按 flex 比例分配，每个 flex 子组件只 layout 一次：

```python
# HBox.layout() 中 Phase 2
remaining = max(0, main_max - total_non_flex_main_with_spacing)
for idx, fc in enumerate(flex_children):
    alloc_main = int(remaining * fc.flex / total_flex)
    child_constraints = BoxConstraints(
        min_width=alloc_main if fc.fit == FlexFit.FILL else 0,  # FILL：主轴 tight
        max_width=alloc_main,
        min_height=cross_min,
        max_height=cross_max,
    )
    child_w, child_h = fc.layout(child_constraints)
    child_sizes[flex_indices[idx]] = (child_w, child_h)
```

#### Phase 3：定位

根据 `cross_axis_align` 计算每个子组件在交叉轴上的坐标，调用 `set_bounds_internal`：

```python
# HBox.layout() 中 Phase 3
for i, child in enumerate(self._children):
    child_w, child_h = child_sizes[i]

    if cross_align == CrossAxisAlignment.CENTER:
        child_y = self.padding + (avail_cross - child_h) // 2
    elif cross_align == CrossAxisAlignment.END:
        child_y = self.padding + (avail_cross - child_h)
    else:  # START / STRETCH
        child_y = self.padding

    # 尺寸 = layout() 返回值，不做任何覆盖
    child.set_bounds_internal(current_x, child_y, child_w, child_h)
```

#### VBox 的对称逻辑

`VBox` 的流程与 `HBox` 完全对称，只是主轴和交叉轴互换：

| | HBox | VBox |
|---|---|---|
| 主轴 | 水平（宽度） | 垂直（高度） |
| 交叉轴 | 垂直（高度） | 水平（宽度） |
| Phase 1 cross | `available_height`（可能 inf） | `available_width`（可能 inf） |
| Phase 3 cross | 计算 y 坐标 | 计算 x 坐标 |
| STRETCH | Phase 1 交叉轴 tight（`min == max == available_height`） | Phase 1 交叉轴 tight（`min == max == available_width`） |
| 单次布局 | 每子组件 `layout()` 一次 | 每子组件 `layout()` 一次 |

---

## 4. 单个组件的布局（以 Divider 为例）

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
    height = max(pref_h, constraints.max_height)  # 撑满父容器交叉轴
else:
    height = pref_h                                # 无界交叉轴：首选占位高度
self.width, self.height = constraints.constrain(width, height)  # 约束闭合
```

| 场景 | 交叉轴约束 | 返回高度 | 说明 |
|---|---|---|---|
| HBox 中的垂直 Divider（有限高度） | `max_height = 500` | 500 | 自行撑满可用交叉轴 |
| HBox 中的垂直 Divider（无限高度） | `max_height = inf` | `line_height_base`（无文字）/ 文字总高 + 上下线长 | 使用可见的首选占位尺寸 |
| 有文字且有限高度 | `max_height = 200` | 200（不低于文字最小高度） | clamp 到约束范围 |

Divider 不重写 `set_bounds_internal`，也不依赖父容器二次布局——父容器的
`set_bounds_internal(x, y, w, h)` 传入的尺寸恒等于 `layout()` 返回值。

---

## 5. 与 Flutter 的对比

| 维度 | Flutter | Tiny GUI |
|---|---|---|
| 布局阶段 | 单次布局（constraints → layout → position） | 单次（Phase 1 测量 → Phase 2 flex 分配 → Phase 3 定位） |
| Phase 1 约束 | 子组件收到交叉轴 loose / STRETCH 时 tight 约束 | 相同 |
| 二次 re-layout | 不存在（RenderFlex 单次布局） | 不存在（每子组件每帧 layout 一次） |
| VerticalDivider 高度 | `IntrinsicHeight` / 显式 `SizedBox` 约束 | `layout()` 中根据 `constraints.max_height` 自行决定 |
| Flexible | 通过 `RenderFlex` 的 flex 分配机制 | 同样的按比例分配，每个子组件 layout 一次 |
| SizedBox 固定尺寸 | `tightFor(...).enforce(parent)` | 相同（`manual.enforce(constraints)`） |
| 约束闭合 | `constraints.constrain(size)` | 相同（所有 layout 出口统一 constrain） |

---

## 6. 其他布局容器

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

ListView 是特殊的滚动容器，不支持 STRETCH 交叉轴对齐。子组件按自身尺寸排列，超出视口的部分通过 `scroll_offset` 偏移渲染。水平模式同时支持原生水平滚轮与 Shift+垂直滚轮（自动映射为水平滚动）。

### ScrollView（单子滚动视口）

`ScrollView` 对应 Flutter 的 `SingleChildScrollView`：只有一个 `child`，适合包裹整页内容。

- **视口尺寸**：填满父约束的有限轴；若父约束滚动轴无界，则收缩为内容尺寸（不产生滚动）。
- **子组件约束**：滚动轴收到无界约束（内容可自然增长），非滚动轴仍受视口限制。因此子组件不能依赖滚动轴有界（例如 `Expanded` / `Spacer` 在无界轴下无意义）。
- **滚动偏移**：直接烤进 `child.offset`（与 ListView 一致），绘制与命中都裁剪到视口矩形。
- **滚动条**：overlay 覆盖在视口右缘/底部，不挤占内容空间；`scrollbar_mode` 与 ListView 相同。默认 `THUMB_ONLY` 在白底上颜色较淡，演示/截图场景可用 `ALWAYS`。
- **滚轮**：原生水平增量（倾斜滚轮 / 触控板）优先；Windows 下 Shift+垂直滚轮不会产生水平消息，组件统一把它取反映射为水平增量。垂直模式下 Shift+滚轮不会误触发纵向滚动。
- **双轴滚动**：`scroll_direction="both"` 时两条滚动条都贴在同一个视口的右缘与底缘，右下角自动让位不重叠；普通滚轮控制垂直轴，Shift+滚轮控制水平轴。`both` 模式下子组件两轴均无界，内容需要显式尺寸。`ListView` / `Scrollbar` 仍只接受单轴方向。
- **嵌套滚动**：需要互相独立滚动、各自带滚动条的子区域时，仍可嵌套两个单轴 `ScrollView`。
- **局部滚动**：用 `SizedBox` / `Container` 给 `ScrollView` 一个有界尺寸，即可得到滚动区域。

```python
# 整页滚动：Window 内容区仍然是普通组件树，滚动由 ScrollView 负责
window.add_child(ScrollView(padding=20, child=page_vbox))

# 水平滚动
ScrollView(scroll_direction="horizontal", child=wide_hbox)

# 双轴滚动：两条滚动条对齐同一视口
ScrollView(scroll_direction="both", child=large_canvas)
```

### Stack

`Stack` 对所有子组件传入相同的约束（Stack 的自身尺寸）。每个子组件独立计算尺寸，`Positioned` 子组件通过 `top/left/right/bottom` 精确定位。

### Wrap

`Wrap` 对子组件进行流式布局，当一行放不下时自动换行。不支持 Flexible 子组件。

---

## 7. 布局生命周期

```
属性变化 (property.setter)
  → request_layout()
    → Window 收到 WM_PAINT
      → _on_paint()
        → window.layout(tight_constraints)   ← 根组件开始递归布局
          → HBox/VBox.layout()               ← Phase 1/2: 每子组件 layout 一次
          → child.set_bounds_internal()      ← Phase 3: 定位（尺寸 = layout 返回值）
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

---

## 8. 迁移速查

| 旧写法（0.11.x 及之前） | 新写法 | 说明 |
|---|---|---|
| `Row(...)` | `HBox(...)` | Flutter 语义水平布局 |
| `Column(...)` | `VBox(...)` | Flutter 语义垂直布局 |
| `Row(spacing=16)` | `Flex(gap=16)` 或 `HBox(spacing=16)` | AntD 公共面优先 `Flex` |
| 手写 `HBox` + 并排容器 | `Row(gutter=..., children=[Col(span=...)])` | 0.12 起 `Row` 指向 24 栅格 |

完整对照见 [MIGRATION_0.12.md](MIGRATION_0.12.md)。
