# MIGRATION_0.13 — AntD 6 公共 API 收口

> 0.12 → 0.13 的公共 API 破坏性收敛（批次 A：P0 命名/结构 10 项；批次 B：P1
> 常用 prop/功能缺口 9 项）。**引擎不变**：单趟约束布局、`set_bounds_internal`、
> OverlayHost / per-window 服务、UI 时间参数用秒等契约保持原样。
> 对照基准是 **Ant Design 6 文档**，不是 AntD 5。

## 变更总览

| 项 | 0.12 及以前 | 0.13 |
|:---|:---|:---|
| A1 Dropdown | `trigger=<组件>` + `items=` + `trigger_mode=` | `child=<组件>` + `menu=` + `trigger=`（触发方式或序列） |
| A2 Form | `Form(instance=)` / `Form(label_width=)` / `FormItem(label_width=)` | `Form(form=)` / `label_col` + `wrapper_col`（24 栅格） |
| A3 Table | `border=True` 默认 / `select_mode=` / `on_select=` | `bordered=False` 默认 / `row_selection=`（dict 或 `TableRowSelection`） |
| A4 Tabs | `variant=` / `extra=` / `TabItem.child` / Tabs 级 `closable`·`on_close` | `type=` / `tab_bar_extra_content=` / `TabItem.children` / `on_edit(key, action)` |
| A5 Modal | `confirm(content, ...)` 仅关键字；无 `ok_type` | 配置对象 `confirm({...})` + 关键字；`ok_type` / `ok_button_props` / `confirm_loading` |
| A6 Select | `SelectOption(group=)` / `render_option=` | 嵌套分组 `{"label", "options"}` / `SelectOptionGroup` / `option_render=` |
| A7 Radio | `RadioGroup(variant=)` / `Radio(variant=)` / `RadioVariant` | `option_type=` + `button_style=` / `RadioButton` / `RadioOptionType` + `RadioButtonStyle` |
| A8 Card | `shadow=True` | `variant="outlined"`（默认）/ `"borderless"` |
| A9 Collapse | `CollapseItem(child=)` | `CollapseItem(children=)` + `extra=` + `show_arrow=` |
| A10 Button | 无 dashed/link/danger/circle | `ButtonType.DASHED/LINK`、`ButtonVariant.DASHED/LINK`、`danger=`、`ButtonShape.CIRCLE` |
| B1 Picker | 无清空按钮 | `allow_clear=True` 默认（三种 picker） |
| B2 Space | `middle` 不支持 / 无 baseline / 无 separator | `size="middle"`、`align="baseline"`、`separator=` |
| B3 Row gutter | `int` / `(h, v)` | 增加断点字典 `{"xs": 8, "md": (16, 12)}` |
| B4 Tooltip/Popover | `trigger` 单值 | `trigger` 单值或序列（hover/click/focus 任意组合） |
| B5 Notification 服务 | 仅 `open(...)` | `success/info/warning/error(title, description, *, duration, on_close)` |
| B6 Upload | `files=` / `file_types=` | `file_list=` / `accept=` / `before_upload=` / `max_count=` / `show_upload_list=` |
| B7 Sider | 固定宽度 | `collapsible=` / `collapsed=` / `default_collapsed=` / `collapsed_width=` / `breakpoint=` / `on_collapse=` / `trigger=` |
| B8 Progress | line / circle | 增加 `type="dashboard"` 与 `format=` |
| B9 Drawer | 宽度只来自主题 metrics | `size=`（default / large / 数值）+ `closable=` / `extra=` / `footer=` |

---

## A1 Dropdown

```python
# 0.12
Dropdown(
    trigger=Button(text="操作"),
    items=[MenuItem("edit", "编辑")],
    trigger_mode="hover",
)

# 0.13
Dropdown(
    child=Button(text="操作"),
    menu=[MenuItem("edit", "编辑")],   # 也接受 {"items": [...]}
    trigger="hover",                   # 或 ["click", "hover"]
)
```

- 移除 `items` / `trigger_mode`；`trigger` 现在是**触发方式**，触发器组件用 `child`。
- `menu` 只接受列表或 `{"items": [...]}`，未知键抛 `ValueError`。
- 多触发解析与 Tooltip / Popover 共用（B4），`Dropdown.trigger` 支持 click / hover。

## A2 Form / FormItem

```python
# 0.12
form = Form(instance=form_instance, label_width=96)
FormItem(name="user", label="用户名", label_width=80, child=Input())

# 0.13
form = Form(form=form_instance, label_col=6, wrapper_col=18)
FormItem(name="user", label="用户名", label_col=4, wrapper_col=8, child=Input())
```

- `GridCol` 取值：`int` span，或 `{"span": n, "offset": n}`；默认均为 `None`。
- `label_col` / `wrapper_col` 只在 `horizontal` / `inline` 布局生效，`vertical` 忽略；
  未设置时按内容宽度布局（不再有固定 `label_width=96`）。
- `label_col + wrapper_col` 的 span + offset 总和不得超过 24，越界抛 `ValueError`。
- 移除 `instance` / `label_width`；`FormInstance` 的绑定/解绑语义不变。

## A3 Table

```python
# 0.12
Table(data_source=rows, border=True, select_mode="multi_row", on_select=fn)

# 0.13
Table(
    data_source=rows,
    bordered=True,
    row_selection={
        "type": "checkbox",                 # checkbox / radio
        "selected_row_keys": ["1"],         # 传入即受控
        "default_selected_row_keys": ["1"], # 非受控初始值
        "on_change": lambda keys, records: ...,
        "get_check_box_props": lambda record: {"disabled": ...},
        "column_width": 48,
    },
)
```

- `border` → `bordered`，且默认值由 `True` 改为 `False`（AntD 默认）。
- `stripe` 保留为 tiny_gui 扩展（非 AntD 参数），默认 `False`。
- `select_mode` / `on_select` / `TableSelectMode` 删除；单元格交互继续用
  `on_cell_click`。旧的 `cell` 选择模式没有直接替代，请在业务层用 `on_cell_click` +
  `row_class_name` 自行表达。
- 选择列 key 为内部列，不出现在 `table.columns` 中。

## A4 Tabs

```python
# 0.12
Tabs(
    items=[TabItem(key="t1", label="标签1", child=panel, closable=True)],
    variant="card",
    extra=HBox(...),
    on_close=remove_tab,
)

# 0.13
Tabs(
    items=[TabItem(key="t1", label="标签1", children=panel)],
    type="card",                      # line / card / editable-card
    tab_bar_extra_content=HBox(...),
    on_edit=lambda key, action: ...,  # "add" / "remove"（editable-card）
)
```

- `variant` → `type`，并新增 `editable-card`；`TabItem.children` 取代 `child`。
- Tabs 级 `closable` / `on_close` 删除：条目级 `closable` 保留（`None` 跟随 type，
  `editable-card` 默认可关闭），关闭动作统一走 `on_edit(key, "remove")`。
- 附加内容改名为 `tab_bar_extra_content`（top/bottom 在标签栏右侧，left/right 在底部）。

## A5 Modal 与 `window.modal`

```python
# 0.12
window.modal.confirm("确认删除？", title="提示", on_ok=fn)

# 0.13 —— 关键字调用仍可用，另支持 AntD 配置对象
window.modal.confirm({
    "title": "提示",
    "content": "确认删除？",
    "ok_type": "danger",
    "ok_text": "删除",
    "ok_button_props": {"loading": False},
    "cancel_button_props": {"disabled": False},
    "on_ok": fn,
    "after_open_change": cb,
    "owner": page,
})
```

- `info / success / warning / error` 同步支持配置对象；未知配置键抛 `ValueError`。
- `Modal` 组件新增 `ok_type`（默认 `primary`，支持 `danger` 等 `ButtonColor`）、
  `ok_button_props` / `cancel_button_props` / `confirm_loading` / `footer`。
- `on_ok` 返回 awaitable 时自动挂起关闭、显示 confirm loading 并防重复点击；
  同步返回则立即关闭。

## A6 Select

```python
# 0.12
Select(options=[
    SelectOption("苹果", group="水果"),
    SelectOption("香蕉", group="水果"),
], render_option=fn)

# 0.13
Select(options=[
    {"label": "水果", "options": [{"label": "苹果"}, {"label": "香蕉"}]},
    SelectOptionGroup("蔬菜", [{"label": "青菜"}]),
], option_render=fn)
```

- 分组标题不可选；过滤/搜索后空组不渲染。
- `SelectOption.group` 删除（构造时传 `group=` 会抛 `TypeError`）。
- `render_option` → `option_render`；回调签名 `(option, selected) -> Component | None` 不变。
- 单选 / `mode="multiple"` / `mode="tags"` 均支持分组与自定义渲染。

## A7 Radio

```python
# 0.12
RadioGroup(variant="button", children=[Radio(text="A", value="a")])
Radio(text="B", value="b", variant="button")

# 0.13
RadioGroup(option_type="button", button_style="outline", options=["A", "B"])
RadioButton(text="B", value="b")
```

- `RadioVariant` 删除，拆为 `RadioOptionType`（default / button）与
  `RadioButtonStyle`（outline / solid）。
- `Radio.variant` 删除；按钮外观用 `RadioButton` 或组级 `option_type`。
- 组级 `button_style` 只在 `option_type="button"` 时生效。

## A8 Card

```python
# 0.12
Card(shadow=True)     # 有边框 + 阴影
Card(shadow=False)    # 无边框

# 0.13
Card(variant="outlined")    # 默认：画边框
Card(variant="borderless")  # 不画边框
Card(variant="outlined", hoverable=True)  # 悬停按主题 token 加阴影
```

- `shadow` 删除；`hoverable` 的悬停阴影改为主题 token 驱动。
- `cover` / `extra` / `actions` / `loading` 不变。

## A9 Collapse / CollapseItem

```python
# 0.12
CollapseItem(label="面板", key="p1", child=content)

# 0.13
CollapseItem(label="面板", key="p1", children=content, extra=Button(text="更多"), show_arrow=False)
```

- `child` → `children`（单个 Component）；新增 `extra`、`show_arrow=True`。
- `Collapse.items` / `active_key` / `accordion` / `on_change(active_keys)` 不变。

## A10 Button

```python
Button(text="链接", type="link", href="https://example.com")
Button(text="虚线", variant="dashed")
Button(text="删除", danger=True)
Button(text="图标", shape="circle", icon=Search(size=14))
Button(text="块级", block=True)
```

- `ButtonType` 增加 `DASHED` / `LINK`；`ButtonVariant` 增加 `DASHED` / `LINK`；
  `ButtonShape` 增加 `CIRCLE`；新增 `danger: bool = False`。
- `danger=True` 与显式 `color=` 同时设置抛 `ValueError`。
- `href` 仍自动采用链接外观，显式 `type` / `variant` 优先。

---

## B1 Picker `allow_clear`

```python
DatePicker(value="2024-06-15")                  # 默认 allow_clear=True
DatePicker(value="2024-06-15", allow_clear=False)
```

- `DatePicker` / `TimePicker` / `DateTimePicker` 统一由 `_PickerBase` 实现，默认 `True`。
- 有值时 hover / 面板展开显示清空按钮；清空写回 `""` 并触发 `on_change("")`。
- `RangePicker` 行为不变（原本已有 `allow_clear`）。

## B2 Space

```python
Space(children=[...], size="middle")                       # 16，与 medium 等价
Space(align="baseline", children=[Text("14"), Text("24", font_size=24)])
Space(children=[Text("编辑"), Text("复制")], separator="|")
```

- `size` 接受 `int` / `small`(8) / `middle`(16) / `medium`(16) / `large`(24)。
- `align="baseline"` 仅水平非换行模式生效；无文本时回退 start 并记 debug 日志。
- `separator` 接受 Component 或 str，插入相邻子项之间。

## B3 Row 响应式 gutter

```python
Row(gutter={"xs": 8, "md": 16, "lg": (24, 12)}, children=[...])
```

- 断点按 `xs/sm/md/lg/xl/xxl` 取当前 MediaQuery 视口宽度；无窗口上下文回退约束宽度。
- 当前断点未定义时回退到更小的已定义断点，仍无定义则为 0。
- gutter 仍只做条目间距，**无负 margin**，行两端不内缩。

## B4 Tooltip / Popover 多触发

```python
Tooltip(title="提示", trigger=["hover", "click"], child=Button(text="查看"))
Popover(title="标题", content="内容", trigger=["hover", "focus"], child=Input())
```

- `trigger` 接受单值或序列，内部按集合匹配；非法的触发方式抛 `ValueError`。
- 支持 hover / click / focus 任意组合；focus 触发同时覆盖键盘焦点。

## B5 Notification 服务 severity 方法

```python
window.notification.success("构建完成", "产物已写入 dist/")
window.notification.info("提示")
window.notification.warning("网络较慢", duration=0)   # 0 = 常驻
window.notification.error("失败", on_close=lambda: ...)
```

- 四种 severity 方法与 `open` 共用队列 / 上限 / 自动关闭策略。
- `duration` 单位为**秒**，默认 `4.5`；`0` 表示不自动关闭；`on_close` 在条目移除后回调一次。

## B6 Upload

```python
# 0.12
Upload(files=[...], file_types=[".png"], max_size=5 * 1024 * 1024)

# 0.13
Upload(
    file_list=[...],
    accept=".png,image/*",
    before_upload=lambda file: file.size > 0,
    max_count=5,
    show_upload_list=True,
    max_size=5 * 1024 * 1024,   # tiny_gui 扩展
    on_change=lambda files: ...,
)
```

- `files` → `file_list`（AntD fileList）；`file_types` → `accept`（逗号分隔扩展名 / MIME）。
- 新增 `before_upload(file) -> bool | None`、`max_count`、`show_upload_list`。
- `max_size` / `on_reject` 保留为扩展；`on_change(files)` 载荷仍为 `list[UploadFile]`。

## B7 Sider 可折叠

```python
Sider(
    collapsible=True,
    collapsed=signal_collapsed,     # 传入即受控；不传用 default_collapsed
    default_collapsed=False,
    collapsed_width=80,
    breakpoint="md",
    on_collapse=lambda collapsed, type_: ...,  # type_: "click" / "responsive"
    trigger=Button(text="折叠"),
    child=nav,
)
```

- `breakpoint` 按 MediaQuery 视口宽度自动折叠/展开，取值 `xs`–`xxl` 或 `None`。
- 展开宽度构造参数仍是 `width=`；运行时读写用 `expanded_width`（基类 `width` 是布局结果）。
- 折叠宽度动画由 `AnimationController` 驱动（0.2s），无动画环境直接跳变。

## B8 Progress

```python
Progress(percent=75, type="dashboard")
Progress(percent=80, format=lambda p: f"{p:.0f} 分")
```

- `ProgressType.DASHBOARD` 缺口圆环；`stroke_width` / `circle_size` / `size` 组合生效。
- `format` 接受 `fn(percent) -> str` 或 `None`；`show_info=False` 时不渲染文案。
- 环形 / 仪表盘与 `indeterminate=True` 的组合仍明确拒绝。

## B9 Drawer

```python
Drawer(
    title="设置",
    placement="right",
    size="large",        # default（主题 metrics）/ large / 数值像素
    closable=True,
    extra=Button(text="保存"),
    footer=HBox(...),
    child=panel,
)
window.drawer.open(child=panel, size=520)
```

- `size` 取代「宽度只来自主题 metrics」：左右为宽、上下为高；`default` / `large` 走 metrics。
- 新增 `closable` / `extra` / `footer`；命令式 `window.drawer.open` 同步透传。
- `resizable` 拖拽边缘尚未实现（保留为后续子项），不承诺存在。

---

## 载荷变化速查

| API | 0.12 载荷 | 0.13 载荷 |
|:---|:---|:---|
| `Table.row_selection.on_change` | `on_select(selected_info)` | `(selected_keys, selected_rows)` |
| `Tabs.on_edit` | —— | `(key, "add" / "remove")`；add 时 key 为 `None` |
| `Tabs.on_change` | `(key)` | 不变 |
| `Select.on_change` | `(value, SelectOption)` | 不变；多选 / tags 为 `(values, [SelectOption])` |
| `Modal.on_ok` | 接收 `Event` | 不变；可返回 awaitable 触发 confirm loading |
| `NotificationService.open` | `(title, description, type=...)` | 不变；severity 方法同签名 |
| `Upload.on_change` | `list[UploadFile]` | 不变 |
| `Sider.on_collapse` | —— | `(collapsed, "click" / "responsive")` |
| `Collapse.on_change` | `active_keys` | 不变 |

## 搜索替换命令

```bash
# A1 Dropdown
rg -n "trigger_mode=" src tests examples README.md docs
rg -n "Dropdown\(trigger=|Dropdown\(items=" src tests examples README.md docs

# A2 Form
rg -n "Form\(instance=|label_width=" src tests examples README.md docs

# A3 Table
rg -n "border=True|select_mode=|on_select=" src tests examples README.md docs

# A4 Tabs
rg -n "variant=\"card\"|Tabs\(.*extra=|TabItem\(.*child=|on_close=" src tests examples README.md docs

# A6 Select
rg -n "render_option=|SelectOption\(.*group=" src tests examples README.md docs

# A7 Radio
rg -n "RadioVariant|Radio\(.*variant=|RadioGroup\(.*variant=" src tests examples README.md docs

# A8 Card
rg -n "Card\(.*shadow=|shadow=" src tests examples README.md docs

# A9 Collapse
rg -n "CollapseItem\(.*child=" src tests examples README.md docs

# B6 Upload
rg -n "Upload\(.*files=|file_types=" src tests examples README.md docs
```

替换后执行 `uv run pytest`；旧参数会直接抛 `TypeError` / `ValueError`，不会静默忽略。

## 扩展项与 AntD 6 差异

| 项 | 说明 |
|:---|:---|
| Table `stripe` | tiny_gui 扩展，AntD 无此参数；斑马纹不参与排序/选择逻辑 |
| Table `row_selection.column_title` | tiny_gui 扩展（AntD 用 `columnTitle` 渲染函数） |
| Modal `panel_width` | AntD 用 `width`；tiny_gui 用 `panel_width`（基类 `width` 是布局结果） |
| Modal / Drawer `owner` | AntD `getContainer` / `zIndex` 由 OverlayHost 命名层 + 条目插入序替代 |
| Carousel 时间参数 | 秒为单位（AntD 毫秒），遵循 AGENTS §8.6 |
| Picker `value` | 字符串（AntD dayjs 对象）；清空写回 `""` |
| Progress `format` | 与 AntD 签名一致；额外支持 `indeterminate`（仅线性） |
| Sider 展开宽度 | 构造 `width=`，运行时 `expanded_width`（AntD `width`） |
| Select 多选 | 用 `mode="multiple"` / `mode="tags"`（AntD `mode` 语义一致） |
| Notification `duration` | 秒，`0` 常驻；AntD 为秒但默认 4.5，一致 |

## 升级检查清单

1. 全局搜索上面的旧参数名，按表替换；`Table` 的 `border` 默认值同时反转，显式传 `bordered=False` 才能保持 0.12 的「有边框」外观。
2. 表单布局由 `label_width` 改为 24 栅格 `label_col` / `wrapper_col`；`vertical` 布局无需传。
3. Tabs 的关闭逻辑从 Tabs 级 `on_close` 移到 `on_edit(key, "remove")`；`editable-card` 才有默认关闭按钮。
4. Select 分组改为嵌套 `options`；自定义渲染改名为 `option_render`。
5. Radio 按钮样式改 `option_type` / `button_style`，单个按钮用 `RadioButton`。
6. Table 行选择改用 `row_selection`（受控传 `selected_row_keys`）；`TableSelectMode` 已删除。
7. Upload 的 `file_types` 改 `accept`；`files` 改 `file_list`。
8. 运行 `uv run ruff check src tests examples` / `uv run mypy src` / `uv run pytest`。

## 相关文档

- [MIGRATION_0.12.md](MIGRATION_0.12.md)：布局词汇收敛（Row/Col 24 栅格）。
- [MIGRATION_0.11.md](MIGRATION_0.11.md)：AntD 语义、命名、回调与枚举收敛。
- [GUIDE_implementation_patterns.md](GUIDE_implementation_patterns.md)：实现模式与 AntD 差异。
- [GUIDE_overlay.md](GUIDE_overlay.md)：浮层 / 服务（Modal、Drawer、Notification）。
- [GUIDE_layout.md](GUIDE_layout.md)：Row/Col、Space、Sider 布局契约。
