# MIGRATION_0.16 — DatePicker / TimePicker 对齐 antd，DateTimePicker 合并

> 0.15 → 0.16 的破坏性升级。`DateTimePicker` 删除，能力并入
> `DatePicker(show_time=True)`；DatePicker / TimePicker 面板视觉与 antd 对齐
> （月历 276 宽、24×24 方块格子、时间列 56×28、footer、阴影、8px 圆角）。

## 变更总览

| 项 | 0.15 | 0.16 |
|:---|:---|:---|
| 日期时间组件 | `DateTimePicker` 独立组件 | 删除；`DatePicker(show_time=True)` |
| 日期时间提交 | 点选即时提交 | 默认需点“确定”；`need_confirm=False` 保持即时提交 |
| 时间面板 footer | 无 | 默认“此刻”（`show_now=True`）；`need_confirm=True` 增加“确定” |
| 日期面板 footer | 无 | 默认“今天”（`show_today=True`） |
| 月历尺寸 | 240×240，28×28 圆形格子，周日起 | 276 宽，24×24 / 4px 圆角方块，周一起，相邻月日期可见 |
| 月历视图 | 仅月视图 | date / month / year 三视图（header 年/月按钮切换） |
| 时间列 | 48/56/64 宽、24/32/40 行高（随 size） | 固定 56 宽、28 行高、224 列高（antd 值） |
| 浮层面板 | 4px 圆角、无阴影 | 8px 圆角 + `shadow_secondary_*` 阴影 + 0.2s 淡入 |
| 触发器 | 圆角 4、内边距 12（small 8）、无 focus 光晕 | 圆角 6、内边距 11（small 7）、2px 半透明 focus 光晕 |
| 默认占位符 | “选择日期” / “选择时间” | “请选择日期” / “请选择时间” |
| metrics 覆盖 | `Picker.option_height` / `Picker.column_width` | `TimePanel.item_height` / `TimePanel.column_width`；`Calendar.width` / `cell_size` 等 |

## DateTimePicker → DatePicker(show_time=True)

| 0.15 写法 | 0.16 写法 |
|:---|:---|
| `from tiny_gui.ui import DateTimePicker` | `from tiny_gui.ui import DatePicker` |
| `DateTimePicker(value="2024-06-15 13:45:30")` | `DatePicker(show_time=True, value="2024-06-15 13:45:30")` |
| `DateTimePicker(value="2024-06-15 13:45", format="YYYY-MM-DD HH:mm")` | `DatePicker(show_time=True, value="2024-06-15 13:45", format="YYYY-MM-DD HH:mm")` |
| `DateTimePicker(hour_step=1, minute_step=15)` | `DatePicker(show_time=True, hour_step=1, minute_step=15)` |
| 旧“点选即时提交”行为 | `DatePicker(show_time=True, need_confirm=False, ...)` |
| 旧默认占位符“选择日期时间” | `DatePicker(show_time=True, placeholder="选择日期时间")` |

- 默认格式仍为 `"YYYY-MM-DD HH:mm:ss"`；`value` 解析回退支持
  `"%Y-%m-%d %H:%M:%S" / "%Y-%m-%d %H:%M" / "%Y-%m-%d"`。
- `DatePicker(show_time=True)` 默认 `need_confirm=True`：日期 / 时间点选进入草稿，
  点“确定”才提交并关闭；“此刻”写入草稿；外点 / Esc / 失焦丢弃草稿。
- `need_confirm=False`：日期 / 时间点选即时提交，面板保持打开（与旧 DateTimePicker 一致）。

## TimePicker 行为与 API

- 构造参数保持兼容，新增：

  | 参数 | 默认 | 说明 |
  |:---|:---|:---|
  | `need_confirm` | `False` | `True` 时点“确定”提交；默认仍点选即提交 |
  | `show_now` | `True` | footer 显示“此刻”；`False` 且无需确认时面板无 footer |

- 面板尺寸改为 antd 固定值，输入框 `size` 只影响触发器高度 / 字号；列内滚动条 8px、
  列间 1px 分隔线、选中项对齐列顶并在点选后平滑滚动置顶（末尾补白让 59 分 / 秒也能到顶），
  选中 / hover 高亮为 40×28、4px 圆角（左右各 4px 留白）。

  ```python
  # 0.15：列宽/行高随 size 变化
  SeedTokens(components={"Picker": {"column_width": 64, "option_height": 40}})

  # 0.16：面板覆盖走 TimePanel / Calendar
  SeedTokens(components={"TimePanel": {"column_width": 64, "item_height": 40}})
  SeedTokens(components={"Calendar": {"width": 300, "cell_size": 28}})
  ```

- `TimePicker(size="small")` 的面板不再缩小；如需紧凑面板，用上面的组件覆盖。
- 面板默认高度 262（时间列 224 + footer 38）；`show_now=False` 且 `need_confirm=False` 时为 224。

## Calendar（公开组件）

- 视觉：276 宽、header 40、星期行 30、日期行 30、24×24 格子、周一起始、14px 字号。
- 相邻月日期不再隐藏：`_cell_dates` 固定 42 天，首尾为上月 / 下月日期；点击会自动切月。
- 新增 `view_mode`（只读）与 `set_view_mode("date" / "month" / "year")`。
- 新增 `view_mode_switch`（默认 `True`）：`False` 时 header 年/月标题不可点击（RangePicker
  内部用它保持双月历视图同步）。
- `on_panel_change(date, mode)` 的 `mode` 现在还会收到 `"date"`（选择年 / 月返回日期视图）
  与 `"year"`（十年翻页），`"month"` 仍表示年月浏览变化。
- 内部字段 `_title` 已删除（非公开 API）；标题文本拆为年 / 月按钮。

## 面板几何与内部 API

- 浮层显隐由 `_PickerOverlay` 自身的 0.2s 透明度动画驱动：打开淡入、关闭淡出，
  淡出结束后才从宿主 release；淡出期间面板不可交互。`DatePicker._panel` /
  `TimePicker._panel` 仍是普通 `Container`（动画在浮层层，不在面板子树内）。
- `DatePicker(show_time=True)` 面板主体为 `Calendar + 1px 分隔线 + TimePanel`（date 视图），
  month / year 视图自动隐藏时间列；宽度 445（276 + 1 + 168）、高度 304（266 + footer 38）。
- `TimePicker` 面板宽度 = 列数 × 56；高度 224 + footer。

## Console 颜色类型（ConsoleType）

Console 的 `type` 改用领域枚举 `ConsoleType`（`default/primary/success/warning/danger/info`，
与 Button/Tag/Text 的 AntD 颜色名一致），不再使用 `ComponentType`：

| 0.15 写法 | 0.16 写法 |
|:---|:---|
| `Console().error("失败")` | `Console().danger("失败")` |
| `console.write("失败", type="error")` | `console.write("失败", type="danger")` |

`danger` 解析为主题 `error` 语义色；`default`/`primary`/`success`/`warning`/`info`
行为不变，`color=` 自定义颜色仍优先于 `type`。

## 搜索替换

```bash
# 1) 找出全部 DateTimePicker 使用点（逐处改为 DatePicker(show_time=True)）
rg -n '\bDateTimePicker\b' --glob '*.py'

# 2) 机械替换 import 与类名后，逐处补 show_time=True
rg -l '\bDateTimePicker\b' --glob '*.py' | xargs sed -i 's/\bDateTimePicker\b/DatePicker/g'

# 3) 旧 metrics 覆盖 key 迁移
rg -n '"Picker"\s*:\s*\{[^}]*"(option_height|column_width)"' --glob '*.py'

# 4) 旧的标题断言 / 占位符文本
rg -n '2024年0?[0-9]月|选择日期|选择时间' --glob '*.py'
```

替换后运行质量门禁：

```bash
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```
