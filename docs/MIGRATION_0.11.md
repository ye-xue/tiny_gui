# 0.10 → 0.11 迁移指南

> 0.11.0 将既有组件的公共接口向 **Ant Design 语义** 收敛，同时保留 tiny_gui 的
> Python 表达、Component 组合、Signal/Memo 单向绑定与单次约束布局。
>
> 这是一次**破坏性接口升级**：旧参数名/旧组件名没有兼容别名层，升级时必须同步
> 修改调用点。本文给出全部旧 → 新映射、载荷变化与「如何用新接口实现旧行为」。
>
> 目标不是「完全兼容 Ant Design」，也不是补齐 AntD 组件库。未实现的参数/模式
> 一律明确不支持，不会静默接受。

- 参考基准：2026-11-13 核对的 Ant Design React 6.7.0 推荐 API
- 适用版本：tiny_gui 0.10.x → 0.11.0

---

## 1. 全局契约变化

### 1.1 禁用参数：`enabled` → `disabled`

所有 UI 组件公开 `disabled: bool = False`，`enabled` 变成**只读取反查询**（不可赋值）。

```python
# 旧
Button(text="保存", enabled=not saving)

# 新
Button(text="保存", disabled=saving)

# enabled 作为信号 getter 时：用 Memo 取反，而不是把参数名改成 enabled
can_submit = create_memo(lambda: not is_saving())
Button(text="保存", disabled=create_memo(lambda: is_saving()))
```

- 平台层/渲染器/系统接口中名为 `enabled` 的能力开关**不受影响**（不是 UI 组件参数）。
- 禁用组件不触发业务回调；`disabled` 仍由基类统一判定。

### 1.2 三档尺寸：`DEFAULT` → `MEDIUM`

```python
# 旧
ComponentSize.DEFAULT   # "default"
# 新
ComponentSize.MEDIUM    # "medium"
```

- 仅尺寸枚举改名；`ButtonType.DEFAULT`、`TagVariant` 等 `default` 字面值与尺寸无关。
- 组件覆盖键若写了 `"default"` 尺寸档，请改为 `"medium"`。
- 数值 `size` 仍按各组件既有含义处理。

### 1.3 原生事件回调

`on_click` / `on_focus` / `on_blur` / `on_hover_enter` / `on_hover_leave` 等便捷回调
统一接收原生 `Event`。业务回调（`on_change` 等）的载荷仍是值或明确的数据结构。

| 回调 | 旧载荷 | 新载荷 |
|:---|:---|:---|
| `Button(on_click=)` | 无参或 Event（视场景） | `Event` |
| `Input(on_press_enter=)`（旧 `on_submit`） | 文本字符串 | `Event` |
| `Tag(on_close=)` / `Alert(on_close=)` | 无参 | `Event`（`prevent_default()` 可取消） |
| `Modal(on_ok=/on_cancel=)` | 无参 | `Event` |
| `Drawer(on_close=)` | 无参 | `Event` |
| `Breadcrumb(on_click=)`（旧 `on_navigate`） | `path` | `(item, event)` |
| `Input(on_clear=)` | 无参 | 无参（保持） |

**回调可更新**：所有回调支持构造时为 `None`、运行期赋值、替换、再置 `None`；
内部始终读取当前值。未识别的 `on_*` 参数会抛 `ValueError`（不再静默忽略）。
若函数签名不接收参数，请显式写成 `lambda event=None: ...` 或 `def handler(event=None)`。

### 1.4 未知参数与非法组合

- 未知构造参数（含拼写错误的 `on_*`）在公开边界抛 `ValueError` / `TypeError`。
- 稳定 key 组件（Menu/Tabs/Collapse/Tree）显式传入未知 key 抛 `ValueError`。
- 未实现的组合（如 `Progress(type="circle", indeterminate=True)`、`Slider(step<=0)`、
  `Slider(min > max)`）直接报错。

### 1.5 枚举拆分（`ComponentType` 不再是万能类型）

0.11 起各组件使用领域枚举；`ComponentType` 仅为原生扩展（如 `Console`）保留：

| 用途 | 新枚举 |
|:---|:---|
| Button 语义简写 | `ButtonType`（`default/primary/text`） |
| Button 外观 / 颜色 / 形状 | `ButtonVariant` / `ButtonColor` / `ButtonShape` |
| Tag 外观 | `TagVariant`（`filled/outlined/solid`） |
| Text 语义 | `TextType`（`secondary/success/warning/danger`） |
| Alert / Message / Modal | `AlertType` / `MessageType` / `ModalType` |
| Progress 形态 | `ProgressType` |
| Input 外观 | `InputVariant` |
| Divider | `DividerOrientation` / `DividerVariant` |
| Drawer / Steps / Avatar | `DrawerPlacement` / `StepsOrientation` / `AvatarShape` |
| Notification 位置 | `NotificationPosition`（`topRight` 等） |
| Table 排序方向 | `SortOrder`（`ascend/descend`） |

旧别名 `DividerDirection` / `DialogType` / `DrawerDirection` / `StepsDirection`
已删除。

### 1.6 `convert_enum` 写法容错

枚举字符串统一规范化（小写、忽略 `_`/`-`），因此以下都可：
`"topRight"`、`"top_right"`、`"top-right"`、`"TOPRIGHT"`。组件不各自实现转换。

---

## 2. 组件重命名与导入路径

| 0.10.0 | 0.11.0 | 说明 |
|:---|:---|:---|
| `EmptyState` | `Empty` | 同一空状态组件 |
| `VirtualTable` | `Table` | 仍是虚拟表格实现 |
| `Dialog` | `Modal` | 带标题/按钮的完整对话框 |
| `Modal`（裸遮罩） | `ModalMask` | 原生裸遮罩，非 AntD Modal |
| `Spinner` | `Spin` | 圆弧指示器 |
| `Loading` | `Spin(spinning=True, ...)` | 便捷入口删除；`window.loading` 服务保留 |
| 顶层 `tiny_gui.Switch`（控制流） | 顶层 `tiny_gui.Switch` = **表单开关** | 控制流 Switch 从 `tiny_gui.ui.control_flow` 导入 |

```python
# 旧
from tiny_gui import Switch          # 控制流
from tiny_gui.ui import Dialog, Spinner, VirtualTable, EmptyState, Loading

# 新
from tiny_gui.ui.control_flow import Switch as cf_switch
from tiny_gui.ui import Modal, Spin, Table, Empty
```

---

## 3. 表单与日期时间组件

### 3.1 Input

| 0.10.0 | 0.11.0 |
|:---|:---|
| `input_type=` | `type=` |
| `readonly=` | `read_only=` |
| `clearable=` | `allow_clear=` |
| `show_word_limit=` | `show_count=` |
| `on_submit(text)` | `on_press_enter(event)` |
| `borderless=True` | `variant="borderless"`（默认 `"outlined"`） |
| `autosize=` + `min_lines` / `max_lines` | `auto_size=False/True/{"min_rows": n, "max_rows": m}` |
| `max_length=0` 表示不限 | `max_length=None` 表示不限（`0` 现在表示最多 0 字符） |
| `show_password=` | `password_visible=` |
| `password_toggle=` | `visibility_toggle=` |

```python
# 旧
Input(input_type="password", clearable=True, max_length=0, borderless=True)
# 新
Input(type="password", allow_clear=True, max_length=None, variant="borderless")
```

保留：prefix/suffix、IME、撤销栈、多行高度拖拽、选区/复制。`on_change` 仍接收字符串；
`on_clear` 仍无参。

### 3.2 Checkbox / CheckboxGroup

- `label=` → `text=`。
- `checked` / `indeterminate` 是两个独立布尔；程序写 `checked` 不会清除 `indeterminate`。
- `value` 未显式传入时沿用 `text`；`0` / `""` / `False` 按真实值保留（不再用 `or` 兜底）。
- `CheckboxGroup`：程序赋 `value` 静默；`on_change(values)` 只报告用户变更。
  保留 `show_select_all` 与纵向布局；没有 `options` 参数。

### 3.3 Radio / RadioGroup

- `label=` → `text=`。
- `value` 仅在 `None` 时回退 `text`；`""` / `0` / `False` 保留。
- `Radio.on_change(checked)`、`RadioGroup.on_change(value)` 保留；Group 程序赋值静默。
- 只管理单选；没有 `Radio.Button` / `options` / 布局方向开关。

### 3.4 Switch（表单）

- `active_text` / `inactive_text` → `checked_children` / `un_checked_children`（仍只接受字符串）。
- 外侧标签 `label` → `text`；`checked` 保留；`on_change(checked)`。
- 顶层 `tiny_gui.Switch` 现在就是它；控制流 Switch 单独导入。

### 3.5 Slider

- `min_val` / `max_val` → `min` / `max`；`value` / `step` 保留。
- `show_value` 保留（原生固定数值显示）。
- 修复：按 `min` 起点量化并在出口钳制（`min=1, step=2, value=1` 不再得到 0）；
  `step` 必须为正有限值。
- 仍只有单滑块；没有 range / marks / tooltip / `on_change_complete`。

### 3.6 Select / SelectOption

- `filterable=True` → `show_search=True`；运行期可双向切换。
- `options` 只接受 `{label, value, disabled}` 字典或 `SelectOption`；**字符串/元组简写已删除**。
- `on_change(value)` → `on_change(value, option)`，`option` 为归一化后的 `SelectOption`。
- `dropdown_open` 仍是只读查询，不是受控 `open`。
- 没有清空、多选、远程搜索、`show_search` 配置对象。

```python
# 旧
Select(options=["北京", "上海"])
# 新
Select(options=[{"label": "北京", "value": "bj"}, {"label": "上海", "value": "sh"}])
```

### 3.7 Rate

- `max_count` / 可写 `max` → `count`；`icon` → `character`；`readonly` → `read_only`。
- `value` / `allow_half` 保留；修复 `read_only` 双向切换。
- 缺 `allow_clear` / tooltips / 键盘评分（明确不支持）。

### 3.8 日期与时间

- `DatePicker` / `TimePicker` / `DateTimePicker`：`value` 与 `on_change` 仍是格式化字符串，
  空值 `""`；保留手工键入；`format` 是既有 token 子集，不是 Dayjs 兼容。
- `Calendar`：`on_view_change(year, month)` → `on_panel_change(date, mode)`，
  `mode` 本次只有 `"month"`；用户点击提交本地选中值并触发一次 `on_change(date)`，
  程序 `set_selected` / `value` 静默。
- `TimePanel`：保持原生组件；`on_scroll` 可在运行期替换。
- 不提供 RangePicker、disabled_date、受控 open、日期对象双轨。

### 3.9 Transfer

- `data=` → `data_source=`；`value=` → `target_keys=`；`TransferItem.label` → `title`。
- `on_change(keys)` → `on_change(target_keys, direction, move_keys)`；
  `direction` 为 `"left"` / `"right"`，`move_keys` 按数据源顺序输出。
- 临时勾选仍是内部状态；没有 `selected_keys`、搜索、全选、分页。

---

## 4. 展示组件

### 4.1 Button

| 0.10.0 | 0.11.0 |
|:---|:---|
| `type="success"/"warning"/"error"/"info"` | `color=...` + `variant="solid"` |
| `type="error"` | `color="danger"` |
| `plain=True` | `variant="filled"` |
| `only_text=True` | `variant="text"` |
| `round=True` | `shape="round"` |

- `type` 只保留 `default` / `primary` / `text`，是 `(color, variant)` 的简写：
  `default → (default, outlined)`、`primary → (primary, solid)`、`text → (default, text)`。
- `variant`：`outlined` / `solid` / `filled` / `text`；`shape`：`default` / `round`。
- `color` 支持 `default` / `primary` / `danger`，以及原生语义色扩展
  `success` / `warning` / `info`；也接受 `Color` / `"#RRGGBB"`。
- 显式 `color` / `variant` 覆盖 `type` 派生值。
- 不新增 icon / loading / danger 布尔捷径 / ghost / link / dashed / circle。

```python
# 旧
Button(text="删除", type="error", plain=True)
# 新
Button(text="删除", color="danger", variant="filled")
```

### 4.2 Tag

- `type` / `color` / `light` / `dark` → 只保留 `color` + `variant`。
- `variant`：`filled`（默认）/ `outlined` / `solid`。
- 无 `color` 时为中性标签；旧默认蓝色标签请显式 `color="primary"`。
- `on_close` 接收 `Event`，在隐藏前触发；`event.prevent_default()` 可阻止关闭。
- 修复：solid 标签文字色统一为白色，不再被自定义颜色覆盖。

### 4.3 Text

- `bold=True` → `strong=True`。
- `type="error"` → `type="danger"`；默认 `type=None`。
- `type` 只支持 `secondary` / `success` / `warning` / `danger`。
- 旧 `primary` / `info` 请用显式语义 `color="primary"` / `color="info"`
  （并非灰色 secondary）。
- 保留 `text` / `wrap` / `line_height` / `selectable` / 选区复制；
  没有 editable / copyable / 展开折叠。

### 4.4 Divider

- `direction=` → `orientation=`；`text=` → `title=`；
  `dashed=True` → `variant="dashed"`（默认 `solid`）。
- `line_color` / `custom_line_color` → 唯一可写 `color`。
- 仍只有居中标题；没有 title_placement / dotted / 任意标题组件。

### 4.5 Empty（旧 EmptyState）

- 主文本 `text` → `description`；旧次级 `description` → `details`（原生扩展）；
  `icon` → `image`（字符串或 Component）；`action` 合入 `children`。
- `description` / `details` / `image` 均可运行期更新。
- 没有图片资源集。

### 4.6 Progress

- `value` / `max_value` / `percentage` → 唯一可写 `percent`（**0–100**，默认 0）。
- `circle=True` → `type="circle"`（或 `"line"`）；`show_text` → `show_info`（默认 `True`）。
- `color` → `stroke_color`；`track_color` → `rail_color`。
- `indeterminate` 保留为原生线性扩展；`type="circle"` + `indeterminate=True` 明确报错。

```python
# 旧：原始量 / 总量
Progress(value=done, max_value=total)
# 新：应用侧换算
Progress(percent=100 * done / total if total else 0)
```

不保留 `max_value` 双通道，也不把原始量原样改名为 `percent`。

### 4.7 Image / Badge / Avatar / Card

| 组件 | 旧 | 新 |
|:---|:---|:---|
| Image | `src` / `fit` / `opacity` / `radius` | 不变；修复 `fit` 四种值实际参与绘制与裁剪 |
| Badge | `value=` / `max=` | `count=` / `overflow_count=` |
| Avatar | `circle=True/False` | `shape="circle"/"square"` |
| Avatar | `size=24/40/56` 等 | 档位 `small/medium/large` = 24/32/40；旧视觉用显式数值 |
| Card | `header=` / `sub_header=` | `title=` / `subtitle=`（原生扩展） |

- Badge `count` 本次只支持数值；没有 show_zero / status / offset / Ribbon。
- Card 没有 extra / cover / actions / loading / tabs。

### 4.8 Collapse / CollapseItem

- `CollapseItem.title` → `label`；每项必须提供显式 `key`。
- `Item.expanded` → 收敛为 `Collapse.active_key`（对外是 key 列表）。
- `on_change(index, expanded)` → `on_change(active_keys)`。
- `accordion=True` 时 `active_key` 最多 1 项；未知 key 抛 `ValueError`。
- 未实现：`default_active_key`、触发范围、懒加载/销毁策略。

### 4.9 Timeline

- `TimelineItem.title` / `content` 保留；`timestamp` / `show_timestamp` 是原生扩展。
- `TimelineItem.type` → `color`（走语义色 resolver）。
- 仅竖向左侧布局；没有 mode / reverse / icon / loading。

### 4.10 Tree / TreeNode

- `Tree.nodes=` → `tree_data=`；`TreeNode.label` → `title`。
- 节点上的 `selected` / `expanded` 状态 → `Tree.selected_keys`（最多 1）/ `expanded_keys`（多项）。
- `on_select` → `on_select(keys, info)`，`on_expand` → `on_expand(keys, info)`；
  `info = {"node": node, "selected"/"expanded": bool, "event": event}`。
- 未知 key 抛 `ValueError`；删除数据时清理不存在 key（含隐藏子树）。
- 没有多选 / 勾选 / 拖放 / load_data。

### 4.11 Carousel

- `items=` → `children=`；`show_arrows` / `show_indicators` → `arrows` / `dots`。
- `on_change=` → `after_change(index)`；`autoplay` / `arrows` 默认 `False`。
- 写入 `current_index` → 调 `go_to(index)`（读查询保留 `current_index`）。
- `next` / `prev` / `go_to` 只在索引实际变化时通知。
- `interval` 仍以**秒**为单位（不复刻 AntD 毫秒 `autoplaySpeed`）。
- 修复：悬停暂停现在真正停止定时器；没有 before_change / 额外动画类型。

### 4.12 Icon

- 构造参数 `size` 与运行时 `icon_size` 统一为 `size`。

---

## 5. 导航与选择模型

### 5.1 稳定 key 共同规则

- `Tabs` / `Collapse` / `Menu` / `Tree` 的业务项必须使用显式、非 `None`、可哈希且唯一的 key。
- 数据重排保持选中/展开身份；删除数据清理已不存在 key，不发伪造用户回调。
- 显式赋值未知 key 抛 `ValueError`；默认空集合 / `None` 不报错。
- 单选组件收到多个 key 直接报错（不静默选第一个）。

### 5.2 Menu / MenuItem

- `active_key` → `selected_keys`（最多 1 项）。
- `MenuItem.expanded` → `Menu.open_keys`。
- `on_select(key)` → `on_select(info)`；`info` 含 `key` / `selected_keys` / `key_path` / `event`。
- `on_open_change(key, bool)` → `on_open_change(open_keys)`。
- `collapsed` → `inline_collapsed`（仅 inline 生效；非 inline 用现有布局控制）。
- `items` / `data` / `children` 简写收敛为 `items`（`MenuItem` 或规范字典）。
- `vertical` 平铺列表迁移为 `inline` + `open_keys=[]`；不实现新的 vertical popup。
- 仍保留分隔 / shortcut / checked 等原生项扩展。

### 5.3 ContextMenu

- `on_select` 与 Menu 的 `info` 结构一致。
- 修复：构造 kwargs 现在正确透传到内部面板。
- 坐标、owner、take_focus、`OverlayHandle`、关闭顺序保留。

### 5.4 Tabs / TabItem

- `active_index` → `active_key`；`TabItem` 必须提供 `key`。
- `on_change(index)` → `on_change(key)`；程序赋值静默，未知 key 报错。
- 无显式 `active_key` 时首次选择首个可用项，后续状态以 key 保存。
- 重复 key 抛 `ValueError`。

### 5.5 Breadcrumb

- `BreadcrumbItem.text` → `title`。
- `on_navigate(path)` → `on_click(item, event)`。
- `path` 只是应用路由标识，**不会自动导航/拼接**（原生差异）。

### 5.6 Steps

- `direction` → `orientation`；`StepItem.description` → `content`。
- `current` 仍 0 基；`on_change(index)` 只在用户实际变更时触发。
- 修复：`StepItem.icon` 现在实际渲染。
- 没有 status / error / disabled / 其他布局类型。

### 5.7 Pagination

- `on_change(page)` → `on_change(page, page_size)`。
- `show_total=True` → 传入格式化函数 `callback(total, range)`；`None`（默认）不显示总数。
- 修改 `total` / `page_size` 后重新钳制 `current`，但不触发用户回调。
- 仍 1 基；没有页容量选择器 / quick jumper / simple。

### 5.8 Splitter / SplitterPanel

- `SplitterPanel.min_size` / `max_size` → `min` / `max`。
- `orientation`、`size` / `default_size`、resize/collapse 回调保留；四个回调均可替换。
- `size` getter 返回当前逻辑像素（原生适配，不是 React 严格受控）。

---

## 6. Table / TableColumn

### 6.1 名称与数据

| 旧 | 新 |
|:---|:---|
| `VirtualTable` | `Table` |
| `records=` | `data_source=` |
| `row_key` 默认 `"id"` 一类 | 默认 `"key"`；需要索引身份时显式 `row_key=None` |
| `TableColumn(key="字段名")` | `TableColumn(data_index="字段名")` |
| 列 `key` = 字段名 | `key` 是独立列身份，省略时等于 `data_index` |

`data_index` 本次只支持平面字符串字段，不支持嵌套路径。排序/筛选/编辑/渲染均按
`data_index` 读值，状态按列身份 `key` 记录。

### 6.2 单元格

| 旧 | 新 |
|:---|:---|
| `field_format` + `custom_render` + `cell_format` | 统一 `render(value, record, index)` |
| `custom_style` | `cell_style` |
| `resizeable` | `resizable` |

`render` 返回：
- `str`：显示文本（唯一一次格式化，不会二次调用）
- `Component`：作为单元格内容绘制
- `dict`：原生样式字典（如 `{"color": "#RRGGBB"}`）

单参数旧格式化函数必须显式包装：`render=lambda v, record, i: old_format(v)`。

### 6.3 排序 / 筛选 / 通知

| 旧 | 新 |
|:---|:---|
| `sortable=True` | `sorter=True`（内置排序） |
| `sortable=lambda row: ...` | `sorter=lambda a, b: ...`（**比较器**） |
| `asc` / `desc` | `ascend` / `descend` |
| `filter_options` | `filters` |
| `filter_func(v, fv)` | `on_filter(filter_value, record)` |
| `on_sort(key, order)` | `on_change(pagination, filters, sorter, extra)` |

```python
# 旧：key 函数
TableColumn(key="score", title="分数", sortable=lambda row: row["score"])
# 新：比较器
TableColumn(
    data_index="score",
    title="分数",
    sorter=lambda a, b: (a["score"] > b["score"]) - (a["score"] < b["score"]),
)
```

`on_change` 载荷（无分页能力，`pagination` 固定 `None`）：

```python
pagination  # None
filters     # {"字段名": [当前过滤值]} —— 键是 data_index
sorter      # 单项 {"column_key": ..., "field": ..., "order": "ascend"/"descend"}
            # 多项时为上述字典列表；取消全部排序为 None
extra       # {"action": "sort"} 或 {"action": "filter"}
```

取消最后一项排序同样会通知。程序调用 `set_filter` / `clear_filter` 视为筛选动作并通知；
`row_builder` 模式仍不支持内置排序/筛选（记录 warning）。

### 6.4 删除与保留

- 删除 `frozen_row_count`（接受后被强制 0 的虚假参数）。
- `scroll_to_cell` → `scroll_to_row(row)`（只保留真实纵向定位）。
- 保留：`select_mode` / `on_select` / `select_cell(s)` / `on_cell_edit` / 校验 /
  撤销重做 / CSV 导出 / 列宽拖拽 / 右键菜单 / 筛选 UI。
- 不新增分页、树形行、合并单元格、冻结行。

---

## 7. 浮层与反馈组件

### 7.1 open 与生命周期

- 有 `open` 的浮层以 `open` 为公开意图状态，`visible` 仍是渲染可见性；
  退出动画期间两者可以不同。
- 修复：`ModalMask` / `Modal` / `Drawer` 构造 `open=True` 不再被初始化覆盖；
  `Tooltip(open=True)` / `Popover(open=True)` 不再访问未初始化字段。
- 未挂载时设置 `open=True` 只保存意图；挂载后按既有放置机制展示。
- `after_open_change(open)` 在**实际动画完成**后调用（无动画时立即）；重复关闭/退出中
  重开不会误发旧完成通知。

### 7.2 ModalMask（旧 Modal）

| 旧 | 新 |
|:---|:---|
| `close_on_click=` | `mask_closable=` |
| `on_click_mask=` | `on_mask_click(event)` |
| `on_open=` / `on_close=` | `after_open_change(open)` |

仍是原生裸遮罩，不提供标题/按钮；`child` / `mask_color` / `mask_opacity` 保留。

### 7.3 Modal（旧 Dialog）

| 旧 | 新 |
|:---|:---|
| `on_confirm` | `on_ok(event)` |
| `confirm_text` / `cancel_text` | `ok_text` / `cancel_text` |
| `show_close_button` | `closable` |
| `close_on_click_mask` | `mask_closable` |
| `close_on_esc` | `keyboard` |
| `dialog_width` | `panel_width`（原生布局尺寸名） |
| `on_close`（隐藏启动时） | `after_open_change(open)`（实际动画完成后） |

- 取消按钮 / Esc / 关闭叉 / 允许关闭的遮罩统一走 `on_cancel(event)`；
  `event.prevent_default()` 可阻止自动隐藏。
- `on_ok` / `on_cancel` 接收 `Event`；原无参 lambda 需改为
  `lambda event=None: ...`，否则会因多传参数报 `TypeError`。
- 默认类型 `info`；`type` 支持 `info/confirm/success/warning/error/create`。
- 没有自定义 footer / 确认 loading / Promise。

### 7.4 Drawer

| 旧 | 新 |
|:---|:---|
| `direction` | `placement`（`left/right/top/bottom`） |
| `show_mask` | `mask` |
| `close_on_mask` | `mask_closable` |
| `on_close`（无参） | `on_close(event)`（用户遮罩关闭请求，可 prevent_default） |
| `on_open` / 隐藏完成观察 | `after_open_change(open)` |

程序 `hide()` 不伪造「用户关闭请求」。

### 7.5 Tooltip / Popover

| 旧 | 新 |
|:---|:---|
| Tooltip `content=` | `title=` |
| Tooltip / Popover `position=` | `placement=` |
| Tooltip `delay=` | `mouse_enter_delay=`（默认 0.1 秒） |
| Popover `on_show` / `on_hide` | `on_open_change(open)` |

- Popover 默认 `placement="top"`、`trigger="hover"`；click 触发改为已合成点击
  （不再按下即切换）。不支持 focus。
- Tooltip 离开仍立即隐藏；没有 mouse_leave_delay / 12 方位 / 富内容。

### 7.6 Alert

- `message=` → `description=`（正文）；`title` 仍是标题。
- `show_icon` 默认 `False`。
- `on_close(event)` 在隐藏前触发，`prevent_default()` 可取消。
- 没有关闭配置对象 / after_close / banner / actions / variant。

### 7.7 Spin（旧 Spinner / Loading）

- `loading=` → `spinning=`，默认 `True`。
- 独立使用时 `spinning=False` 即隐藏（不占位）；包裹 `child` 时 `spinning=False`
  仍显示子内容。
- `child` / 数值 `size` / `color` / `overlay_opacity` 保留。
- `SimpleLoading` / `DotLoading` 保留为原生样式组件，也统一使用 `spinning`；
  `dot_count` 保留。
- 未实现：delay / percent / indicator / description。

### 7.8 Message / Notification 视图

- Message 条目字段为 `content`；Notification 条目字段为 `title` + `description`。
- Notification `position` → `placement`，规范值 `topRight` / `topLeft` /
  `bottomRight` / `bottomLeft`。
- 视图仍是纯视图；自动关闭/上限/条目关闭策略在窗口服务（见下）。

---

## 8. 窗口服务

| 0.10.0 | 0.11.0 |
|:---|:---|
| `window.dialog.confirm/info/success/warning/error/create` | `window.modal.*` |
| `window.dialog.alert(...)` | `window.modal.info(...)` |
| `window.modal.show(child=...)`（裸内容） | `window.modal_mask.show(child=...)` |
| `window.message.show(...)` | `window.message.open(...)` |
| `window.message.close(id/Item)` / `close_message(id)` / `clear()` | `window.message.destroy(id/Item)` / `destroy()` |
| `window.notification.notify(title, message/body=...)` | `window.notification.open(title=..., description=...)` |
| `window.notification.close(item)` / `clear()` | `window.notification.destroy(item)` / `destroy()` |
| `window.drawer.open(... direction=...)` | `window.drawer.open(... placement=...)` |
| `window.context_menu.show` / `window.loading.show/hide` / `window.fullscreen.*` | 方法名不变 |

返回协议：

- `window.message.open(...)` → 整数 id。
- `window.notification.open(...)` → `NotificationItem`。
- `window.modal.*` / `window.modal_mask.show` / `window.drawer.open` → `OverlayHandle`。

默认值与策略：

- Message `duration` 默认 **3.0 秒**（服务级 `window.message.duration` 可配置）；
  Notification `duration` 默认 **4.5 秒**；`0` 表示常驻。
- Message `max_count` 默认 `None`（无限）；设置正上限后超额**移除最旧条目**，
  不再 FIFO 排队（旧等待队列已删除）。
- `on_close` 在条目真正移除后回调一次；`destroy` 幂等，用户回调异常不影响清理。

---

## 9. 时间单位

| 场景 | 单位 |
|:---|:---|
| UI 公开参数（动画、延迟、自动关闭、`Carousel.interval`） | 秒（`float`，无后缀） |
| `TimerManager` / 平台接口 | 毫秒（`int`，`_ms` 后缀） |
| 服务 `duration` | 秒 |

0.11 没有把 `Carousel.interval` 改名为 AntD 的毫秒 `autoplaySpeed`；
它是保留的原生参数。

---

## 10. 明确不补齐的能力（冻结差异）

以下不是 0.11 的缺口，不会在后续补丁版本中偷偷加入：

- **不新增组件**：Form/校验系统、InputNumber、AutoComplete、Cascader、TreeSelect、
  Upload、ColorPicker、Mentions、Popconfirm、Skeleton、Result、Tour。
- **不新增模式**：Select 多选/tags、Tree 勾选/多选/拖放、日期范围/多选、Table 分页/
  树形行/合并单元格、Image 预览器、Button loading/icon/link/dashed/circle、
  异步确认 Promise、额外动画类型。
- **不做 React 兼容层**：不引入 `default_value` / `default_open` 双轨、不受控/受控
  双模式、不提供 camelCase 属性别名、不引入 style/className/CSS。
- **原生布局与效果保留**：Row/Column/Wrap/GridView/ListView/ScrollView/Container/
  Stack/SizedBox/Padding/Align/Center/Flexible/Expanded/Spacer/Scrollbar、
  Window/App/RouterView/Provider/For/Show/Switch/Match/Index/ErrorBoundary、
  AnimatedProps、Opacity/Transform/ClipRect/Visible/Disabled、MediaQuery/LayoutBuilder、
  Command/Shortcuts/Actions 保持架构与职责，不改名为 AntD Grid/Flex/Layout。

> 0.12 起布局公共词汇改为向 Ant Design 收敛（`Row` / `Col` 栅格、`Flex`、`Space`），
> `Row` / `Column` 更名 `HBox` / `VBox`；见 [MIGRATION_0.12.md](MIGRATION_0.12.md)。
- **原生专用组件保留**：Console、Fullscreen、Chart、Svg、TimePanel、ContextMenu、
  ModalMask、SimpleLoading/DotLoading。

---

## 11. 旧行为的新写法速查

| 想保留的旧行为 | 新写法 |
|:---|:---|
| `enabled=` 由信号控制 | `disabled=create_memo(lambda: not enabled_signal())` |
| 旧彩色 Button 风格 | `Button(color="success", variant="solid")` |
| 旧默认蓝色 Tag | `Tag(color="primary")` |
| 旧 Progress 原始量 | `Progress(percent=100 * value / max_value)` |
| 旧 Table key(row) 排序 | `sorter=lambda a, b: compare(a[field], b[field])` |
| 旧单参数格式化 | `render=lambda v, record, i: old_format(v)` |
| 旧的隐藏完成观察 | `after_open_change=lambda opened: ...` |
| 无参回调 | `def handler(event=None): ...` |
| 旧 Message 队列等待 | 无直接等价；用 `max_count=None` 或自行排队 |
| 旧 `Dialog` 宽度 | `Modal(panel_width=...)` |

---

## 12. 升级检查清单

1. 全局替换组件名：`EmptyState→Empty`、`VirtualTable→Table`、`Dialog→Modal`、
   旧 `Modal→ModalMask`、`Spinner→Spin`、`Loading→Spin`。
2. 把 `enabled=` 改为 `disabled=`（语义取反），确认 Signal getter 已改成 Memo。
3. 把所有 `ComponentSize.DEFAULT` / `"default"` 尺寸档改为 `MEDIUM` / `"medium"`。
4. 逐个组件对照第 3–8 节改名参数；无参回调补 `event=None`。
5. 表格：`records→data_source`、列 `key→data_index`、`sortable` 比较器、`on_change` 载荷。
6. 服务：`window.dialog→window.modal`、`window.modal.show→window.modal_mask.show`、
   `message.show/close→open/destroy`、`notification.notify/close→open/destroy`。
7. 运行质量门禁：`uv run ruff check src tests examples`、`uv run mypy src`、`uv run pytest`。
