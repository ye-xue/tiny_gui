# MIGRATION_0.12 — 布局词汇向 Ant Design 收敛

> 0.11 → 0.12 的公共布局 API 破坏性变更。**引擎不变**：单趟约束布局、
> `set_bounds_internal` 定位语义保持原样，只改公共词汇、默认值与命名。

## 变更总览

| 0.11.x | 0.12 | 说明 |
|:---|:---|:---|
| `Row`（Flutter 语义，`HBox` 别名） | `HBox` | 水平约束布局原语，保留公开 |
| `Column`（Flutter 语义，`VBox` 别名） | `VBox` | 垂直约束布局原语，保留公开；**`Column` 删除** |
| —— | `Row` / `Col` | 指向 AntD 24 栅格（`span` / `offset` / `gutter` / 断点） |
| `Row(spacing=16)` | `HBox(spacing=16)` / `Flex(gap=16)` | AntD 公共面用 `Flex(gap=...)`；`Row` 用 `gutter=` |
| `Row(main_axis_align=...)` | `HBox(main_axis_align=...)` / `Flex(justify=...)` | `HBox` 保留 Flutter 命名 |
| `Row(cross_axis_align=...)` | `HBox(cross_axis_align=...)` / `Flex(align=...)` | `HBox` 保留 Flutter 命名 |
| `Column(main_axis_size=MAX)` | `VBox(main_axis_size=MAX)` / `Flex(vertical=True)` | `Flex` 垂直模式按内容高度收缩 |

**0.12 已删除 `row.py` / `column.py` 兼容模块**：`from tiny_gui import Row` 取到的是
24 栅格（不再是 `HBox`），`from tiny_gui import Column` 抛 `ImportError`。Flutter
水平/垂直语义请改用 `HBox` / `VBox`，AntD 语义使用 `Row` / `Col` / `Flex`。

## 快速对照

```python
# 0.11.x
from tiny_gui.ui import Row, Column

column = Column(
    children=[
        Text("标题"),
        Row(children=[Button(text="取消"), Button(text="确定")], spacing=8),
    ],
    spacing=12,
    cross_axis_align="stretch",
)

# 0.12 —— Flutter 语义（低层原语）
from tiny_gui.ui import HBox, VBox

column = VBox(
    children=[
        Text("标题"),
        HBox(children=[Button(text="取消"), Button(text="确定")], spacing=8),
    ],
    spacing=12,
    cross_axis_align="stretch",
)

# 0.12 —— AntD 公共面
from tiny_gui.ui import Col, Flex, Row

column = Flex(
    vertical=True,
    gap=12,
    align="stretch",
    children=[
        Text("标题"),
        Flex(justify="end", gap="small", children=[Button(text="取消"), Button(text="确定")]),
    ],
)

# 24 栅格：两列等宽、列间 16px
grid = Row(
    gutter=16,
    children=[Col(span=12, child=panel_a), Col(span=12, child=panel_b)],
)

# 响应式：手机整行、平板半宽、桌面三分之一
responsive = Row(
    gutter=16,
    children=[Col(xs=24, md=12, lg=8, child=card) for card in cards],
)
```

## Flutter Row 写法 → AntD 栅格写法

| 意图 | Flutter（HBox / VBox） | AntD（0.12） |
|:---|:---|:---|
| 两列等宽 | `HBox(children=[Expanded(child=a), Expanded(child=b)])` | `Row(children=[Col(span=12, child=a), Col(span=12, child=b)])` |
| 左右分布 | `HBox(justify=SPACE_BETWEEN)` | `Flex(justify="space-between")` |
| 固定 + 自适应 | `HBox(children=[SizedBox(width=200, child=nav), Expanded(child=body)])` | `Row(children=[Col(span=6, child=nav), Col(span=18, child=body)])` |
| 列间距 | `HBox(spacing=16)` | `Row(gutter=16)` 或 `Flex(gap=16)` |
| 垂直堆叠 | `VBox(spacing=12)` | `Flex(vertical=True, gap=12)` |

## 语义契约（0.12 冻结）

| 属性 | 默认值 | 校验 |
|:---|:---|:---|
| `Row.wrap` | `True` | 只接受布尔值，否则 `ValueError` |
| `Row.justify` | `"start"` | start / end / center / space-between / space-around / space-evenly |
| `Row.align` | `"top"` | top / middle / bottom；`stretch` 抛 `ValueError` |
| `Row.gutter` | `0` | 非负有限值或 `(horizontal, vertical)`；不支持负 margin |
| `Col.span` | `24` | 0..24 整数，越界抛 `ValueError` |
| `Col.offset` | `0` | 0..24 整数，越界抛 `ValueError` |
| `Col.xs` … `Col.xxl` | `None` | 整数或 `{"span": ..., "offset": ...}`；未支持键 / 空字典 / 越界值抛 `ValueError` |
| `Flex.gap` | `8` | small 8 / middle·medium 16 / large 24 或非负整数 |
| `Flex.align` | `"start"` | start / end / center / stretch（`baseline` 未支持） |

- `span + offset > 24` 时 span 截断到剩余栅格；其余越界参数在公开边界抛 `ValueError`。
- 响应式断点按视口宽度选择；当前断点未定义时回退到更小的已定义断点（AntD min-width 语义）。

## 已知差异（与 Ant Design）

- **gutter 无负 margin**：AntD 用 Row 负 margin + Col padding，Tiny GUI 直接做条目间距；行两端不内缩，内容整体对齐。
- **断点按视口**：`xs/sm/md/lg/xl/xxl` 取视口宽度（`MediaQuery`），无窗口上下文回退约束宽度。
- **无限宽约束**：span 退化为内容宽度并记日志，不做百分比解析。
- **不承诺**：百分比宽高、`margin`、`order`、`z-index`、float、CSS `flex` 简写；越界参数抛 `ValueError`。

## 升级检查清单

1. `from tiny_gui import Row, Column` / `from tiny_gui.ui import Row, Column` → 改为 `HBox` / `VBox`（栅格场景改为 `Row` / `Col`）。
2. 类继承 `class MyPage(Row/Column)` → `HBox` / `VBox`（`Row` 不再是可继承的线性原语）。
3. `spacing=` → `HBox` / `VBox` 仍可用；AntD 公共面用 `gap=`（`Flex`）或 `gutter=`（`Row`）。
4. `main_axis_align` / `cross_axis_align` → 原语保留；AntD 公共面用 `justify` / `align`。
5. 栅格场景显式导入 `Col`；响应式取值只写 `span` / `offset` 两个键。
6. 运行 `uv run pytest`；示例点击冒烟覆盖新演示。

## 示例

- [examples/layouts/demo_grid.py](../examples/layouts/demo_grid.py)：24 栅格 / gutter / offset / 响应式断点 / justify / align。
- [examples/layouts/demo_flex.py](../examples/layouts/demo_flex.py)：justify / align / gap / vertical / wrap。

## 相关文档

- [GUIDE_layout.md](GUIDE_layout.md)：两层布局模型、AntD 默认值与差异、约束内核。
- [GUIDE_implementation_patterns.md](GUIDE_implementation_patterns.md)：布局实现模式。
