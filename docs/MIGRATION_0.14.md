# MIGRATION_0.14 — 布局词汇恢复 Flutter 语义

> 0.13 → 0.14 的破坏性升级。删除 0.12 / 0.13 引入的 AntD 栅格与布局词汇，
> 公开布局面恢复为 0.11 的纯 Flutter 词汇。**引擎不变**：单趟约束布局、
> `set_bounds_internal`、逻辑像素与主题令牌契约保持原样。

## 变更总览

| 项 | 0.13 | 0.14 |
|:---|:---|:---|
| 布局公开面 | AntD 栅格 / 布局 + Flutter 原语（`HBox` / `VBox`） | 仅 Flutter 词汇（`Row` / `Column`） |
| `HBox` / `VBox` | 0.12 起的公开原语名 | 改回 `Row` / `Column` |
| `Row` / `Col` | AntD 24 栅格（span / offset / gutter / 响应式） | `Row` 恢复 Flutter 水平布局；`Col` 删除 |
| `Flex` | AntD Flex（justify / align / gap / wrap） | 删除；用 `Row` / `Column` / `Wrap` |
| `Space` | AntD 间距容器（size / baseline / separator） | 删除；用 `Row` / `Column` 的 `spacing` |
| `Layout` 族 | `Layout` / `Header` / `Sider` / `Content` / `Footer` 页面骨架 | 删除；用 `Column` / `Row` + `Container` 组合 |
| Form / FormItem | `layout`（horizontal / inline）+ `label_col` / `wrapper_col` 24 栅格 | 删除；`label_width` 固定标签宽度（None = label 在控件上方） |
| `FlexFit` | `LOOSE` / `FILL`（`"fill"`） | `LOOSE` / `TIGHT`（`"tight"`，对齐 Flutter `FlexFit.tight`） |
| 主题令牌 | `grid_breakpoint_*` | 删除（`MediaQuery` 使用的 `breakpoint_*` 保留） |
| 示例 | `demo_grid` / `demo_flex` / `demo_space_layout`；`demo_hbox` / `demo_vbox` | 前三个删除；后两个改名 `demo_row` / `demo_column` |
| 测试 | `test_grid` / `test_flex` / `test_space_layout` | 删除；`test_hbox` / `test_vbox` 改名 `test_row` / `test_column` |

## 公开面变化

- `tiny_gui`：移除 `Col` / `Flex` / `HBox` / `VBox`；恢复 `Column`；`Row` 为 Flutter Row。
- `tiny_gui.ui`：移除 `Col` / `Flex` / `Space` / `Layout` / `Header` / `Sider` /
  `Content` / `Footer` / `HBox` / `VBox`；恢复 `Column`。
- `tiny_gui.ui.layouts`：恢复 `column.py`（`Column`）；删除 `grid.py` / `flex.py` /
  `space.py` / `layout.py` / `primitives.py`。

## 替换对照

| 0.13 写法 | 0.14 写法 |
|:---|:---|
| `Row(gutter=16, children=[Col(span=12, child=a), Col(span=12, child=b)])` | `Row(spacing=16, children=[Expanded(child=a), Expanded(child=b)])` |
| `Col(span=8, offset=4, child=panel)` | `Expanded(flex=..., child=panel)` / `SizedBox(width=..., child=panel)` |
| `Col(xs=24, md=12, lg=8, child=card)` | `LayoutBuilder` / `MediaQuery` 内按断点选择尺寸 |
| `Flex(justify="space-between", align="center", gap="middle", children=[...])` | `Row(spacing=16, main_axis_align="spaceBetween", cross_axis_align="center", children=[...])` |
| `Flex(vertical=True, gap=12, children=[...])` | `Column(spacing=12, children=[...])` |
| `Space(children=[...], size="middle")` | `Row(spacing=16, children=[...])` / `Column(spacing=16, ...)` |
| `Space(children=[...], separator="|")` | 手动在相邻子项间插入 `Text("|")` 或 `Divider` |
| `Layout(children=[Header(...), Content(...)])` | `Column(children=[header, Expanded(child=content)])` |
| `Sider(collapsible=True, ...)` | 用 `Container` + `Row` + 动画自行组合侧边栏 |
| `HBox(...)` / `VBox(...)` | `Row(...)` / `Column(...)` |
| `Form(layout="horizontal", label_col=6, wrapper_col=18)` | `Form(label_width=96)` |
| `FormItem(label_col=..., wrapper_col=...)` | `FormItem(label_width=...)` |
| `Form(layout="inline", ...)` | 用 `Row` / `Wrap` 排列多个 `FormItem`（Form 不再提供 inline 模式） |
| `Flexible(fit="fill")` / `FlexFit.FILL` | `Flexible(fit="tight")` / `FlexFit.TIGHT`（行为不变） |

### Form 布局说明

- **默认（`label_width=None`）**：label 在控件上方，控件占满整行（`Column`）。
- **水平（`label_width=96`）**：label 固定宽度、右对齐，控件用 `Expanded` 占满剩余宽度（`Row` 组合）。
- `Form(label_width=...)` 作为默认值，`FormItem(label_width=...)` 可逐项覆盖。

## 搜索替换

```bash
# 1) 原语改名（Python 源文件）
rg -l '\b(HBox|VBox)\b' --glob '*.py' | xargs sed -i 's/\bHBox\b/Row/g; s/\bVBox\b/Column/g'

# 2) 检查 AntD 布局残留
rg -n '\bCol\(|\bFlex\(|\bSpace\(|\bLayout\(|\bSider\(|\bHeader\(|\bFooter\(|\bContent\('
```

## 不受影响

- `Divider`、`Splitter`、`Container`、`Stack`、`Wrap`、`ListView` / `GridView` / `ScrollView` 等组件 API 不变。
- `MediaQuery` / `LayoutBuilder` 保留。
- 引擎布局协议（单趟约束、`set_bounds_internal`、视口剔除）无变化。
