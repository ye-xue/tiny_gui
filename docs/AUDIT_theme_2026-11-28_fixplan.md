# 主题令牌修复手册（配套审计报告）

> 配套：[AUDIT_theme_2026-11-28.md](AUDIT_theme_2026-11-28.md)（结论与分类发现）、`build/audit_theme/static_*.md`（分域逐条证据）、`build/audit_theme/dynamic_report.md`（动态实测）。
> 本文把审计结论整理成**可直接施工的批次清单**：每个条目都有 file:line、现状、目标、验收方式。
> 基线 HEAD：`ea90d304`。审计未改代码；施工前请先确认工作树干净。
>
> **施工状态（2026-11-28 已完成）**：B0 → B1 → B2（B2a/B2b/B2c）→ B3 → B4 已按批次落地，逐批独立提交：
> `588951f`（B0）· `f6303d1`（B1）· `ba03086`（B2b）· `87d98e2`（B0 补丁）· `ab0e0e0`（B2a）·
> `46669d6`（B2c）· `552d6ee`（B3）· `fa0d6d6`（B4）。验收口径：`ruff` 0 / `mypy` 0 /
> `pytest` 8599 passed（33 skipped，headless）。
> 未执行项：**B-opt（O-1～O-6 antd 视觉对齐）** 属可选项，需产品视觉确认后另起批次；
> B1 的 4 处 `↔视觉` 默认变化（Table checkbox 3→4、Tree checkbox 2→4、Transfer checkbox 2→4、
> Table Progress 4→8）已由测试数值锁定，before/after 截图需在真实后端演示环境补。
> 已知限制：Table 行高 compact 暂不收缩（B-3，待 O-4/O-6）；`chart.background_radius/bar_radius`
> 默认值由 `border_radius` alias 派生（组件覆盖仍生效）。

---

## 0. 怎么用这份手册

1. **按批次施工**：`B0 扩展 metrics schema` → `B1 修 P1` → `B2 修 P2` → `B3 修动态/快照` → `B4 防回归测试`。每批可独立提交、独立跑门禁。
2. **零视觉变化原则**：B0 新增 schema key 的默认值 = **当前字面量的原值**，这样 B1/B2 只做"字面量 → metrics 读取"的等价替换，不改变默认外观；例外是 §0.1 标 `↔视觉` 的 4 处 antd 对齐项（B1 提测需截图确认），其余默认值调整统一放 B-opt 批次。
3. **每个条目验收**：新增/调整的测试用例名在"验收"列；单条修完跑
   `uv run pytest tests/ui tests/theme -q`，整批修完跑三条门禁（见 §6）。
4. **schema key 命名**：沿用 `ui/_metrics.py` 现有约定（`{part}_{dimension}`，见 `_SCHEMA_KEYS`）；新增 key 需同步 `METRICS_SCHEMAS` 与 `tests/ui/test_metrics.py` 的 scalar/override 断言，否则 `SeedTokens(components=…)` 覆盖会被校验器拒绝。

---

## 0.1 决策落地总表（附录 B-1～B-7 → 本手册条目，已定）

> 以下按 antd 6 的处理方式定稿（依据见附录 B），不再作为"待决策"项。每行都给出**具体执行位置**与**默认值/公式**；标 `↔视觉` 的条目会改变默认外观（1–4px），已在 B1 的"视觉变化确认"中标出。

| 决策 | 执行落点 | 具体做法（默认值/公式） | 验收 |
|:---|:---|:---|:---|
| **B-1** Table / Tree / Transfer 勾选框圆角 = alias `borderRadiusSM` | B1 P1-1/P1-2/P1-12/P1-14；B0 无新 key | Table/Tree/Transfer 自绘勾选框统一 `theme.border_radius_sm`（=4）；不再用 3 / 2 | `SeedTokens(border_radius=14)` 下三处 radius 均随 token（sm=12）；默认视觉 3→4 / 2→4（↔视觉） |
| **B-2** 进度条 = 胶囊（antd `lineBorderRadius`）；Tree 内条/Transfer 滚动条 = 尺寸派生胶囊 | B1 P1-3/P1-11/P1-13/P1-16；B0 Table `bar_radius=100` | Table Progress 列：`radius = min(metrics["bar_radius"], bar_height/2)`，默认 `bar_radius=100` → 16 高条取 8（↔视觉 4→8）；Upload 进度条 `bar_height/2`（4→2，零变化）；Tree 内条 `h/2`（=1，零变化）；Transfer 滚动条 track `track_w/2`、thumb `scrollbar_w/2`（=1/3，零变化） | 自定义 `bar_radius` 生效；胶囊项 radius=半高/半宽；默认 Table 进度条 radius=8（需视觉确认） |
| **B-3** Table 行高：先按"显式三档"最小方案落地；antd 的 cellPadding 推导列入 B-opt | B0 `table.row_height/header_height`；B2 P2-3；B-opt O-4 | `row_height` 三档 32/40/48、`header_height` 三档 36/44/52（默认=现状，零视觉）；组件覆盖/自定义主题可改；compact 暂不收缩（已知限制，O-4 解决） | `SeedTokens(components={"Table":{"row_height":48}})` 行高生效；compact 行高暂不变（记录） |
| **B-4** Modal/Drawer padding：进 metrics，默认保持现状；antd 的 spacing alias 派生列入 B-opt | B0 `modal.*` / `drawer.*`；B2 P2-6/P2-7；B-opt O-1/O-2 | Modal：`padding=20, header_gap=12, title_icon_gap=8, content_gap=16, footer_gap=8, close_size=14`；Drawer：`padding_h=24, padding_v=12, footer_padding_v=12, header_height=48, close_size=16, close_gap=12`（全部=现状，零视觉） | 组件覆盖各 key 生效；默认视觉不变；O-1/O-2 才改默认取值 |
| **B-5** Menu 缩进/图标槽：进 metrics，indent 默认 20；antd `inlineIndent=24` 对齐列入 B-opt | B0 `menu.*`；B2 P2-10；B-opt O-3 | `indent=20, base_indent=20, bar_pad_x=8, bar_gap=4, icon_gap=6, icon_slot=12, shortcut_gap=16, hover_inset=4, bar_item_min_width=40, popup_min_width=120, arrow_size=12, divider_height=9`（=现状） | 组件覆盖 `indent` 等生效；默认视觉不变；O-3 才改 24 |
| **B-6** Select/Picker：可 token 的进 metrics；纯槽位按 metrics 保留现状；派生方案列入 B-opt | B0 `select.*` / `picker.*` / `date_panel.*`；B2 P2-19/P2-21；B-opt O-5 | Select：`option_padding_x=10, group_indent=12, chip_padding_x=6, chip_gap=4, chip_close_gap=2, clear_slot=18, clear_icon_size=14, icon_gap=6, empty_padding=10`；Picker：`preset_gap=2, preset_width=96, icon_size=14, sep_width=14, clear_slot=18, footer_link_pad_x=4, footer_padding_h=8`；Calendar：`title_gap=4, title_padding_x=4, nav_gap=8`（=现状） | 组件覆盖各 key 生效；默认视觉不变；O-5 才改派生 |
| **B-7** Transfer/自绘滚动条：不做主题圆角，按尺寸派生 | B1 P1-16；B2 P2-24 | track `radius = track_w/2`（2→1）、thumb `radius = scrollbar_w/2`（6→3）；滚动条宽度/最小滑块走 `transfer.scrollbar_width` / `scrollbar_metrics` | 修改 `scrollbar_width` 后 radius 自动=半宽；`border_radius` 种子不影响滚动条 |

> 说明：`↔视觉` 的 4 处（Table checkbox 3→4、Tree checkbox 2→4、Transfer checkbox 2→4、Table progress 4→8）是 antd 对齐带来的默认外观变化，B1 提测时需附截图确认；若产品不接受，回退方式为"对应 metrics/公式默认值改回现状"（不改变可配置性）。

---

## B0. 先扩 `ui/_metrics.py` schema（组件覆盖的前置条件）

> 位置：`src/tiny_gui/ui/_metrics.py`
> 做法：`_SCHEMA_KEYS` 加 key（放在对应组件元组末尾）→ `_build()` 对应 `tables[...][size]` 加默认值 → 在 `*_metrics()` docstring 补 key → `tests/ui/test_metrics.py` 补断言。
> **默认值 = 当前字面量**（见下表），保证 B1/B2 替换后默认外观不变；唯一例外是 `table.bar_radius=100`（antd `lineBorderRadius` 对齐，会让 Table Progress 列 4→8，见 §0.1 B-2 / B1 视觉确认）。

| 组件 | schema 名 | 新增 key（默认值=现状） |
|:---|:---|:---|
| Table | `table` | `cell_padding_x=12`、`ellipsis_reserve=32`、`header_padding_x=12`、`summary_padding_x=12`、`auto_wrap_extra=8`、`row_height=40`（三档 32/40/48）、`header_height=44`（三档 36/44/52）、`expand_arrow_gap=6`、`bar_radius=100`（Progress 列；antd `lineBorderRadius` 同义，渲染时 `min(bar_radius, bar_height/2)` → 16 高条取 8，见 §0.1 B-2） |
| Chart | `chart` | `legend_swatch_size=10`、`legend_gap=6`、`legend_item_gap=16`、`legend_padding_y=4`、`title_padding_y=4`、`subtitle_padding_y=4`、`x_label_gap=5`、`background_radius=4`、`bar_radius=2` |
| Modal | `modal`（现仅 `width`） | `padding=20`、`header_gap=12`、`title_icon_gap=8`、`content_gap=16`、`footer_gap=8`、`close_size=14`（默认=现状；antd alias 派生见 §0.1 B-4 / B-opt O-1） |
| Drawer | `drawer` | `padding_h=24`、`padding_v=12`、`footer_padding_v=12`、`header_height=48`、`close_size=16`、`close_gap=12`（默认=现状；B-opt O-2） |
| Notification | `notification` | `padding_top=14`、`padding_right=26`、`padding_bottom=14`、`padding_left=13`、`icon_size=24`、`close_size=16`、`group_left=13`、`group_right=26`、`desc_gap=6`、`close_inset=15` |
| Menu | `menu` | `bar_pad_x=8`、`bar_gap=4`、`icon_gap=6`、`icon_slot=12`、`shortcut_gap=16`、`hover_inset=4`、`indent=20`、`base_indent=20`、`bar_item_min_width=40`、`popup_min_width=120`、`arrow_size=12`、`divider_height=9`（indent 默认 20=现状；antd `inlineIndent=24` 对齐入 B-opt O-3） |
| ContextMenu | `context_menu` | `icon_slot_extra=4`、`icon_gap=6`、`label_trailing=8`、`shortcut_gap=16` |
| Steps | `steps` | 已有 `circle_gap=4`（改为被读取）；新增 `title_gap=6`、`desc_gap=2`、`line_gap=4`、`vertical_text_gap=10`、`vertical_width=200`、`check_size=4`、`number_size=8` |
| Tabs | `tabs` | `icon_gap=6`、`extra_gap=8`、`add_button_width=40`、`min_tab_width=40` |
| Pagination | `pagination` | `gap=4`、`simple_label_pad=8`、`total_gap=6`、`jump_gap=6`、`extra_gap=16`、`arrow_size=12`、`size_select_width=92`、`jump_input_width=48` |
| Popconfirm | `popconfirm` | `icon_gap=8`、`desc_gap=4`、`icon_size=16` |
| Popover | `popover` | `width=200`、`title_gap=8`、`divider_gap=4`、`line_spacing=4` |
| Tooltip | `tooltip` | `min_width=10` |
| Card | `card` | `header_gap=4`、`content_gap=8`、`actions_gap=16`、`actions_padding=8`、`loading_size=24` |
| Timeline | `timeline` | `row_gap=4`、`min_height=50` |
| Upload | `upload` | `row_padding_x=8`、`row_padding_y=5`、`status_width=70`、`bar_width=40`、`bar_height=4`、`remove_size=16`、`row_gap=2` |
| Select | `select` | `option_padding_x=10`、`group_indent=12`、`chip_padding_x=6`、`chip_gap=4`、`chip_close_gap=2`、`clear_slot=18`、`clear_icon_size=14`、`icon_gap=6`、`empty_padding=10`（默认=现状；槽位派生入 B-opt O-5） |
| Cascader | `cascader` | `row_padding_x=8`、`row_gap=6`、`panel_padding=4`、`search_gap=4`、`icon_gap=4`、`tag_gap=4`、`icon_size=12` |
| TreeSelect | `tree_select` | `icon_gap=4`、`tag_gap=4`、`icon_size=12`、`trigger_width=220` |
| RangePicker / Picker | `picker` | `preset_gap=2`、`preset_width=96`、`icon_size=14`、`sep_width=14`、`clear_slot=18`、`footer_link_pad_x=4`、`footer_padding_h=8` |
| Calendar（date_panel） | `date_panel` | `title_gap=4`、`title_padding_x=4`、`nav_gap=8` |
| Checkbox / Radio / Switch | 各自 schema | `label_gap=8` |
| Slider | `slider` | `value_gap=8`、`value_text_width=80` |
| Segmented | `segmented` | `item_gap=4` |
| Input | `control`（或 Input 专属） | `icon_gap=4`、`addon_pad_x=8`、`resize_handle_size=12` |
| InputNumber | 新增 `input_number` schema | `stepper_width=22` |
| Transfer | `transfer` | `header_padding_x=12`、`check_padding_x=10`、`label_offset_x=30`、`scrollbar_margin=2`、`gap_width=44`、`scrollbar_width=6`、`check_size=14`、`button_size=28`（滚动条 radius 按宽度派生，见 §0.1 B-7） |
| Tree | `tree` | `search_pad_y=4`、`search_height=36`、`text_gap=20`、`checkbox_gap=20`、`checkbox_size=16`、`arrow_size=12` |
| Console | `console` | `scrollbar_gap=2` |
| Calendar/TimePanel/Picker 的 P3 尺寸 | 现有 schema | 可选（不影响 P1/P2）：`title_height=24`、`clear_size=12` 等 |

> 注：`table.row_height / header_height` 若要一步到位派生主题，可在 B2 完成后把默认值改为 `theme.height_small/default/large`（行）与 `+4`（表头）；**先保持 32/40/48 与 36/44/52**，避免首批视觉变化。
>
> antd 对照（见附录 B）：antd Table 没有 `rowHeight/headerHeight` token，它 token 化 `cellPaddingBlock/Inline` 三档并由 `2×padding + lineHeight` 推导行高；因此上表可视为"最小改动方案"，更贴近 antd 的长期方案是追加 `cell_padding_block/inline` 三档（B-opt O-4/O-6）。Progress 类圆角在 antd 是 `lineBorderRadius` 组件 token（默认胶囊），本手册用 Table `bar_radius`（默认 100，渲染取 `min(bar_radius, bar_height/2)`）+ Upload/Tree/Transfer 的尺寸派生落地（附录 B-2 / B-7）。

---

## B1. P1 逐项修复（17 项 / 25 处，建议本迭代完成）

> 原则：圆角统一走 `theme.border_radius_sm`（4）/ `theme.border_radius_xs`（2）；字号走 `theme.font_size_*`；进度条/内条/滚动条按 §0.1 B-2/B-7 的胶囊公式派生。
> 验收统一：新增测试断言"注册 `SeedTokens(border_radius=14, font_size_base=17)` 后，该绘制原语的 radius / font.size 随 token 变化"，并保留 light↔dark 断言。
> **视觉变化确认**：`↔视觉` 的 4 处（P1-1/P1-2 Table checkbox 3→4、P1-12 Tree checkbox 2→4、P1-14 Transfer checkbox 2→4、P1-3 Table Progress 4→8）需附 before/after 截图；其余 P1 为等价替换（零视觉）。

| # | 位置 | 现状 | 改为 | 验收 |
|:--|:---|:---|:---|:---|
| P1-1 | `display/virtual_table/interaction/selection_mixin.py:289,298,308,374,383,400` | 6× `radius=3` | `theme.border_radius_sm`（antd 同款 `borderRadiusSM`=4，见附录 B-1） | 表格选择/表头 checkbox 在 border_radius=14 下半径跟随 |
| P1-2 | `display/virtual_table/render/cells_mixin.py:538,547-552` | 2× `radius=3` | 同上 | 数据 checkbox 列半径跟随 |
| P1-3 | `display/virtual_table/render/cells_mixin.py:490,497` | 2× `radius=4`（Progress 列，条高=`font_size_xs+6`=16） | `radius = min(table_metrics()["bar_radius"], bar_height/2)`；`bar_radius` 默认 100 → 当前条取 8（↔视觉 4→8；antd `lineBorderRadius` 同义，§0.1 B-2） | 组件覆盖 `bar_radius=0/4` 生效；默认 radius=8 且截图确认 |
| P1-4 | `display/virtual_table/render/cells_mixin.py:614-619` | `radius=4`（image 占位） | `theme.border_radius_sm`（`img_size` 等 P3 见 B2-3） | 图片占位半径跟随 |
| P1-5 | `display/virtual_table/render/render_mixin.py:1779` | `radius=2`（列拖拽框） | `theme.border_radius_xs` | 拖拽高亮半径跟随 |
| P1-6 | `display/virtual_table/interaction/edit_mixin.py:430` | `Font(size=10)`（错误文本） | `theme.font_size_xs` | `font_size_base=17` 下错误文本 13（xs） |
| P1-7 | `display/virtual_table/render/render_mixin.py:1991` | `Font(size=24)`（空态） | `theme.font_size_xxl` | compact 下空态字号收缩 |
| P1-8 | `display/image.py:407` | 缩略图 `radius=4` | `theme_manager.current_theme.border_radius_sm`（`_rebuild` 时读） | PreviewGroup 缩略图半径跟随 |
| P1-9 | `display/image.py:462` | 预览计数 `Color(255,255,255)` | `theme_manager.current_theme.text_light_solid` | `overrides={"white":…}` 时计数颜色跟随（P3 级，可与 P1 同批） |
| P1-10 | `display/upload.py:420` | 行底 `radius=4` | `theme.border_radius_sm`（或 upload metrics `row_radius`） | Upload 行底半径跟随 |
| P1-11 | `display/upload.py:433,438` | 进度条 `radius=2` | 胶囊 `bar_height/2`（antd Upload 复用 Progress 的 `lineBorderRadius`，B-2） | 进度条半径=半高 |
| P1-12 | `display/tree.py:778` | 勾选框 `radius=2` | `theme.border_radius_sm`（antd Tree 勾选框即 Checkbox → borderRadiusSM=4，§0.1 B-1；↔视觉 2→4） | Tree 勾选框半径跟随 |
| P1-13 | `display/tree.py:786` | 内条 `radius=1`（条高 2） | 胶囊 `h/2`（=1，零视觉；§0.1 B-2） | 内条半径=半高；`border_radius` 种子不影响 |
| P1-14 | `form/transfer.py:505,519` | 复选框 `radius=2` | `theme.border_radius_sm`（=4，与 Checkbox 一致；↔视觉 2→4） | Transfer 复选框半径跟随 |
| P1-15 | `form/transfer.py:613` | 中间按钮 `radius=4` | `theme.border_radius_sm` | 穿梭按钮半径跟随 |
| P1-16 | `form/transfer.py:572,576` | 自绘滚动条 `radius=1`（track 宽 2）/ `radius=3`（thumb 宽 6） | 尺寸派生：`track_radius = track_w/2`（=1）、`thumb_radius = scrollbar_w/2`（=3），零视觉；宽度读 `transfer.check_size/scrollbar_width` metrics（§0.1 B-7） | 改 `scrollbar_width` 后 thumb radius 自动=半宽 |
| P1-17 | `chart/chart.py:528,591` | 背景 `radius=4` / 图例 `radius=2` | `theme.border_radius_sm` / `theme.border_radius_xs`（或 chart metrics） | 自定义圆角主题下 Chart 半径集合变化 |

> Chart 另：`bar_radius` 默认 `2.0`（`chart.py:50,159`）改为 `Optional[float] = None`，`effective` 回退 `theme.border_radius_xs`（P2-10）。

---

## B2. P2 逐项修复（内部间距/尺寸）

> 做法：先 B0 加 key → 组件改为 `metrics["key"]`（layout/render 内读取，不在 `__init__` 缓存）→ 删除私有常量 → 测试用 `SeedTokens(components={"组件": {"key": val}})` 断言几何变化。
> 表格按"组件"分组，一行一个可提交单元；同组内 file:line 一次替换。

| # | 组件 | 位置（现状） | 目标 |
|:--|:---|:---|:---|
| P2-1 | Table 单元格 | `table.py:63,65`、`cells_mixin.py:67,157,230,256,273,352,355,431,480,604` | `table_metrics()["cell_padding_x"]`、`data_bar_padding`、`icon_gap`、`ellipsis_reserve`；删除 `_CELL_PADDING/_ELLIPSIS_PADDING` 双源 |
| P2-2 | Table 表头/汇总/换行 | `render_mixin.py:451,455,883,1408,1650-1653,1802-1806` | `header_padding_x` / `summary_padding_x` / `auto_wrap_extra` |
| P2-3 | Table 行高/表头高 | `table.py:361,441` | `table_metrics()["row_height"/"header_height"]` 三档（先保持 32/40/48、36/44/52）。antd 对照：antd 无 rowHeight token，行高由 `cellPaddingBlock*` 三档推导（B-3，长期 O-4/O-6） |
| P2-4 | Table 树箭头 | `data/tree_mixin.py:502,699` | `table_metrics()["expand_arrow_gap"]` |
| P2-5 | Chart 图例/标题/轴标签 | `chart.py:574-576,585,593,603,615,1484,1490,1506,1514,1531,1540` | chart metrics：`legend_swatch_size/legend_gap/legend_item_gap/legend_padding_y/title_padding_y/subtitle_padding_y/x_label_gap`；轴标签 5 改读 `y_label_gap` |
| P2-6 | Modal | `feedback/dialog.py:357,363,367,375,383,405,417-431,366` | modal metrics：`padding/header_gap/content_gap/footer_gap/close_size`。antd 对照：Modal 的 content/header/body/footer padding 是 `prepareComponentToken` 按 spacing alias 计算的内部 token（B-4），默认值先保持现状，alias 对齐入 B-opt O-1 |
| P2-7 | Drawer | `feedback/drawer.py:53-57,371,407` | drawer metrics：`padding_h/padding_v/footer_padding_v/header_height/close_size/close_gap`。antd 对照：Drawer 公共 token 只有 footerPaddingBlock/Inline + draggerSize，body/header padding 走全局 `paddingLG`（B-4）；默认保持现状，alias 对齐入 B-opt O-2 |
| P2-8 | Notification | `feedback/notification.py:66-73,246,271,342,348,484-492` | notification metrics：`padding_*/icon_size/close_size/group_*/desc_gap/close_inset` |
| P2-9 | Popconfirm / Popover / Tooltip | `popconfirm.py:31,32`、`popover.py:63,86,486-497`、`tooltip.py:115,597` | popconfirm：`icon_gap/desc_gap/icon_size`；popover：`title_gap/divider_gap/line_spacing`（行高可接 `theme.line_height_*`）；tooltip：`min_width` + 行高接 token |
| P2-10 | Menu / MenuPanel / ContextMenu | `menu.py:40-41,538-590,836-1023`、`_menu_panel.py:386-460`、`context_menu.py:30-33`、`_menu_items.py:14,18` | menu/context_menu metrics：`bar_pad_x/bar_gap/icon_gap/icon_slot/shortcut_gap/hover_inset/indent/base_indent/bar_item_min_width/popup_min_width/arrow_size/divider_height`。antd 对照：Menu 有 `itemPaddingInline/itemMarginInline/iconSize/iconMarginInlineEnd/itemHeight` 等组件 token，层级缩进是 prop `inlineIndent`（默认 24）（B-5）；默认 indent=20=现状，对齐 24 入 B-opt O-3 |
| P2-11 | Steps | `steps.py:267,299-310,334,366-377`、`:221,286,292` | 读 `circle_gap`；新增 `title_gap/desc_gap/line_gap/vertical_text_gap/vertical_width/check_size/number_size` |
| P2-12 | Tabs | `tabs.py:162,226,720,786`、`:52,279-283,521-533,736-832` | `icon_gap/extra_gap/add_button_width/min_tab_width`（P3 项可同批） |
| P2-13 | Pagination | `pagination.py:39,41,307,357-359,563-567,672`、`:420,431,555,564,736` | `gap/simple_label_pad/total_gap/jump_gap/extra_gap/arrow_size/size_select_width/jump_input_width` |
| P2-14 | Card | `display/card.py:329,335,352,366,370,417`、`:103` | card metrics：`header_gap/content_gap/actions_gap/actions_padding/loading_size` |
| P2-15 | Timeline | `display/timeline.py:105-110,117,169,174,179,181` | `row_gap`/`min_height`（已有 `item_gap/content_gap` 用于线与点，行节奏接同源） |
| P2-16 | Upload 行内 | `display/upload.py:381,416,423,427,432,445`、`:421,432,436,443,446` | upload metrics：`row_padding_x/row_padding_y/status_width/bar_width/bar_height/remove_size/row_gap` |
| P2-17 | Tree 搜索/缩进 | `display/tree.py:635,743,746`、`:396-404,602,634,719,723,728,763` | tree metrics：`search_pad_y/search_height/text_gap/checkbox_gap/checkbox_size/arrow_size`；勾选框尺寸复用 `checkbox_metrics()["box_size"]` |
| P2-18 | Image 预览浮层 | `display/image.py:481-490` | `theme.spacing_xs/sm/md`（或 image preview metrics） |
| P2-19 | Select | `form/select.py:359,393,1418-1419`、`:86-89,103,109,171,192,226,1542` | select metrics：`option_padding_x/group_indent/chip_padding_x/chip_gap/chip_close_gap/clear_slot/clear_icon_size/icon_gap/empty_padding`。antd 对照：Select 有 `optionPadding/optionHeight/optionLineHeight/showArrowPaddingInlineEnd/multipleItemHeight*` 组件 token，清空图标槽位不是 token（B-6）；槽位默认保留现状，派生方案入 B-opt O-5 |
| P2-20 | Cascader | `form/cascader.py:35-40,253-327,465-520,1415-1461` | cascader metrics：`row_padding_x/row_gap/panel_padding/search_gap/icon_gap/tag_gap/icon_size` |
| P2-21 | RangePicker / PickerFooter / Calendar | `form/range_picker.py:681,691,695`、`_picker_panel.py:29,106`、`_calendar_panel.py:212,224,788,793` | picker/date_panel metrics：`preset_gap/panel_padding/footer_link_pad_x/footer_padding_h/title_gap/title_padding_x/nav_gap`。antd 对照：DatePicker 公共 token 有 `presetsWidth/presetsMaxWidth`、`cellWidth/cellHeight/timeColumnWidth/timeCellHeight` 等面板尺寸（B-6）；默认保持现状，派生方案入 B-opt O-5 |
| P2-22 | Checkbox/Radio/Switch/Slider 标签间距 | `checkbox.py:78,562,571`、`radio.py:71,442,553,561`、`switch.py:243,335,353`、`slider.py:275` | 各组 metrics `label_gap`；组默认 `spacing` 改 `None + effective` 读 `theme.spacing_xs`；slider `value_gap/value_text_width` |
| P2-23 | Input/Segmented/TreeSelect/InputNumber | `input.py:40`、`segmented.py:22`、`tree_select.py:29-30`、`input_number.py:22`、`input.py:2228` | `control/segmented/tree_select/input_number` metrics：`icon_gap/addon_pad_x/resize_handle_size/item_gap/tag_gap/icon_gap/stepper_width` |
| P2-24 | Transfer 行内 | `form/transfer.py:463,500,529,556,558,579-580,63-64,499` | transfer metrics：`header_padding_x/check_padding_x/label_offset_x/scrollbar_margin/gap_width/scrollbar_width/check_size/button_size`。antd 对照：Transfer 公共 token 只有 list 宽高/itemHeight/itemPaddingBlock/headerHeight，无滚动条 token（B-7） |
| P2-25 | Form/FormItem/FormList spacing 快照 | `form/form.py:951,778,786,794,806`、`form_list.py:107,110` | 不新增 key：`spacing` 默认 `None`，layout 时读 `theme.spacing_lg/xxs/xs/sm`（`effective_spacing_*`）；见 B3-6 |
| P2-26 | Console 滚动条间距 | `feedback/console.py:996` | `console_metrics()["scrollbar_gap"]` |
| P2-27 | Spin tip 间距 | `feedback/loading.py:161-162,196-198` | `loading_metrics()["gap"]`（已存在，未读） |

> P3（图标/几何/死 metrics，可选批次）：carousel `arrow_size`、skeleton `avatar_size`、`loading.spinner_size/gap`、`shadow_light_blur/offset_y`、tree/card/badge/progress/tabs/pagination/steps 的几何常量，详见各域报告 P3 表。

---

## B3. 动态切换 / 快照修复

| # | 位置 | 问题 | 修法 | 验收 |
|:--|:---|:---|:---|:---|
| B3-1 | `navigation/dropdown.py:57-66,332-335` | Dropdown 弹层表面持久冻结（P1） | ① `_DropdownPanel.render` 自绘表面（`draw_rectangle` 读 `bg_elevated/border_secondary/border_radius_sm`）；或 ② `on_mount` 注册 `theme_manager.add_listener`，回调里重建 `container`（并移除 `_panel` 缓存或重建后重新 adopt）；`padding=4` 改 metrics | headless：打开弹层 → 切 dark → 面板 rect `#1F1F1F/#303030`；关闭重开仍正确。见 `dynamic_report.md` P2-1 复现 |
| B3-2 | `form/select.py:427-439,1819-1820` | Select 面板打开中冻结（P2，重开自愈） | `_on_theme_changed` 中若 `_dropdown_open`，调用 `_rebuild_overlay()`；或面板自绘表面 | 打开状态下切 dark → 面板 `#1F1F1F/#303030`、选中行 `#15325B` |
| B3-3 | `display/virtual_table/theme_cache.py:41-49`、`table.py:781-796` | Table 卸载期切主题后重挂载字体缓存陈旧（P2） | `on_mount` 调 `_invalidate_theme_cache()` + `_invalidate_content_cache()`；或 `Font` 缓存键加 `id(theme)` | 卸载→切 compact→重挂载，正文/表头字号为 12/10 |
| B3-4 | `feedback/notification.py:336-348,389-395` | 通知图标语义色首帧快照（P2，低影响） | `_layout_icon` 移出 `item.motion is None` 条件，每帧 layout 重读 `resolve_type_color`；或在 `_render_item` 重设 `icon.color` | `duration=0` 通知切 dark 后图标 `#1668DC` |
| B3-5 | `feedback/message.py:167-194`、`feedback/popconfirm.py:94-108` | Message 条目 / Popconfirm 图标色构造期快照（P2 低） | Message：条目 render 前重读主题（或注册主题重建 parts）；Popconfirm：`_sync_widgets` 改为 render/layout 重读 `_icon_color()` | 打开状态下切 dark → 图标颜色更新 |
| B3-6 | `form/form.py:951,778-806`、`form/form_list.py:107,110` | Form/FormList spacing 构造期快照（P3，仅 spacing seed 主题） | 把 `spacing` 改为 `None` + `effective_spacing` 在 layout 读取；或 `Form` 注册主题监听，回调重设 `spacing` 并 `request_layout()` | 切 `spacing_unit=10` 后已挂载 Form `spacing=60`、子项 y 重排 |
| B3-7 | `form/select.py:1422-1462` | Select 触发器圆角/padding 快照（P3） | `_on_theme_changed` 调 `_rebuild_trigger()`（或补 `_trigger.border_radius` 与 padding 槽位更新） | custom `border_radius=14` 后触发框 radius 12 |
| B3-8 | `feedback/console.py:571` | 已写行字号快照（P3） | `ConsoleLine` 增加 `font_size_explicit` 标记：写入时若用户未显式传 `font_size`，保持 `None` 并在 render 时取当前 `theme.font_size_sm` | compact 后已写行字号 12→10 |
| B3-9 | `layouts/scrollbar.py:120-122` | Scrollbar 尺寸快照（P2，仅 components 覆盖） | `fixed_size/min_thumb_size` 改 property，每次读 `scrollbar_metrics()`；父容器 layout 已能重排 | 换 `components={"Scrollbar":{"size":12}}` 主题后滚动条宽 12 |
| B3-10 | `services/loading.py:39-44` | Loading 服务视图尺寸/标语色快照（P2） | metrics 在 layout 读；label 颜色改 `text_light_solid` 并在 render 刷新 | 换 Loading 覆盖主题后 spinner 尺寸生效 |
| B3-11 | `display/empty.py:136`、`display/upload.py:122-125`、`display/tag.py:113`、`display/statistic.py:409-418` | metrics/主题构造期快照（P3，仅 components 覆盖） | 改 getter 在 layout 读（Empty icon size、Upload metrics、Tag close size 同步到内部 Svg、Statistic 重建 skeleton） | 对应 `components` 覆盖断言 |
| B3-12 | `effects/shadow.py:43,51` | 阴影几何默认值字面量 | 默认 `None` + `effective_blur_radius` 回退 `theme.shadow_light_blur` / offset | 自定义 `shadow_light_blur` 后生效 |
| B3-13 | `media_query.py:49,57` | breakpoint 快照 | `breakpoint` 改属性即时算（或主题回调 `update`） | `overrides={"breakpoint_sm":…}` 后 `mq.breakpoint` 同步 |

---

## B-opt. antd 视觉对齐批次（可选，不阻塞 B1/B2；需视觉确认）

> 这些是"进一步向 antd 默认值/机制靠拢"的变更，不属于 P1/P2 缺陷修复；每项独立提交、附 before/after 截图。
> 来源：附录 B 的 B-3/B-4/B-5/B-6（antd 用 alias 派生 / prop / 内部推导的部分）。

| # | 对齐项 | B0 默认（本手册） | antd 方案 | 变更内容 | 预期视觉 | 验收 |
|:--|:---|:---|:---|:---|:---|:---|
| O-1 | Modal padding 走 spacing alias | `padding=20 / header_gap=12 / content_gap=16 / footer_gap=8` | `prepareComponentToken` 由 spacing alias 计算 content/header/body/footer padding | 保持 key 不变，只把默认值改为 `theme.spacing_*` 组合（如 16/24），或保留 20 仅内部映射 | 内容边距 20→16/24 | 组件覆盖仍生效；截图确认 |
| O-2 | Drawer padding 走 `paddingLG` | `padding_h=24 / padding_v=12 / footer_padding_v=12` | body/header 用全局 `paddingLG=24`，footer 有组件 token | 保持 key，默认值对齐 alias（如 padding_v→24） | 抽屉内边距变化 | 同上 |
| O-3 | Menu 缩进对齐 antd `inlineIndent=24` | `indent=20 / base_indent=20` | Menu **prop** `inlineIndent` 默认 24 | 默认 20→24（key/实例参数不变） | 子菜单缩进 +4px | 层级缩进截图 + 覆盖测试 |
| O-4 | Table 行高由 cellPadding 推导 | `row_height 32/40/48 / header_height 36/44/52` | 无 rowHeight token；`cellPaddingBlock*` 三档 + `lineHeight`，行高=`2×padding+lineHeight` | 新增 `cell_padding_block/inline` 三档（默认保持现有行高换算值），行高改为推导；compact 时换 SM 档 | 默认不变；compact 表格收缩 | compact 截图 + 行高断言 |
| O-5 | Select/Picker 槽位由字号/控件高度派生 | `clear_slot=18 / clear_icon_size=14 / sep_width=14` 等 | 无独立槽位 token，CSS 按 fontSize/controlHeight 推导 | 用 `font_size_sm/base` 与 `control_metrics()["height"]` 计算槽位，删除独立 key | 触发器宽度可能 ±1–2px | 触发器/面板截图 |
| O-6 | Table compact 收缩 | Table 行高/表头高不随 compact | compact 等价 = 换 size 档（SM padding） | 在 `_apply_compact_tables` 为 table 行高/表头高提供收缩档位（数值待视觉定） | compact 下表格更紧凑 | compact 截图 |

---

## B4. 把纪律变成测试（与 B1/B2 同批提交）

1. **扩展** `tests/theme/test_token_discipline.py`：
   - 组件目录不得出现 `radius=\d+`、`border_radius=\d+`（白名单：0、`/2` 派生表达式）；
   - 不得出现非零 `padding=\d+` / `spacing=\d+` / `gap=\d+`（白名单：`_metrics.py` 内、0 重置）；
   - 不得出现 `font_size=\d+` / `Font(size=\d+)`（字号家族 token 白名单：10/12/14/16/18/24 仅在 metrics 层）。
   - 现有规则只覆盖 Button/Tag/Alert，扩到 `src/tiny_gui/ui` 全量。
2. **死 key 测试**：遍历 `_SCHEMA_KEYS`，断言 key 至少在一个组件文件中以 `metrics["key"]`（或所属 schema 的 getter）出现；首轮先把已知的 `steps.circle_gap / skeleton.avatar_size / carousel.arrow_size` 接通。
3. **主题切换集成测试**（可直接收编 `build/audit_theme/dynamic_theme_check.py` 的核心用例）：
   - 组件矩阵 light→dark→light：颜色/几何完全恢复；
   - compact：Button/Tag/Input/Table 高度/字号收缩；
   - 自定义 seeds（`border_radius=14/font_size_base=17`）：Button/Card/Input/Table/Chart 半径/字号变化；
   - 浮层打开态切换：Dropdown/Select/Modal/Drawer 表面颜色更新；
   - 快照专项：Form spacing、Table 重挂载、Notification 图标。
4. **覆盖测试**：每个 B0 新增 key 至少一个 `SeedTokens(components={Component: {key: val}})` 断言生效（可参数化）。
5. **§0.1 决策专项断言**（与 B1/B2 同批，保证 antd 决策不回退）：
   - B-1：Table 选择列/数据列、Tree、Transfer 勾选框在 `border_radius=14` 下 radius 均 = `border_radius_sm`（12）；
   - B-2：Table Progress 列 `bar_radius` 覆盖生效（0/4/100），默认 16 高条 radius=8；Upload 进度条 radius=2、Tree 内条 radius=1、Transfer 滚动条 radius=1/3 由尺寸派生（改 `scrollbar_width` 后随之变化）；
   - B-3：`Table.row_height/header_height` 覆盖生效；compact 暂不收缩（记录为已知限制，O-4/O-6 后更新断言）；
   - B-4/B-5/B-6：`components={"Modal"/"Drawer"/"Menu"/"Select"/"Picker": {key: …}}` 分别改变实测 padding/indent/选项 padding（默认视觉不变）；
   - B-7：`border_radius` 种子不影响 Transfer 滚动条与 Table Progress 列。

---

## 5. 建议提交拆分（每批一个 PR/commit）

| 批次 | 内容 | 预估改动 |
|:---|:---|:---|
| B0 | 扩展 `_metrics.py` schema + `tests/ui/test_metrics.py` 断言（默认值=现状） | 1 文件 + 测试 |
| B1 | 25 处圆角 + 2 处 Table 字号 + 1 处白色字面量 | ~7 文件 + 测试 |
| B2a | Table/Chart 间距/行高 + 测试 | 5 文件 + 测试 |
| B2b | Feedback/Navigation 间距常量 → metrics（Modal/Drawer/Notification/Menu/Steps/Tabs/Pagination/Popconfirm/Popover/Tooltip） | ~15 文件 + 测试 |
| B2c | Display/Form 剩余间距（Card/Timeline/Upload/Tree/Image/Select/Cascader/RangePicker/Checkbox/Radio/Switch/Slider/Input/Segmented/Transfer） | ~20 文件 + 测试 |
| B3 | 动态/快照修复（Dropdown/Select/Table 缓存/图标/Form spacing/Console/Scrollbar/Loading/Shadow/MQ） | ~12 文件 + 测试 |
| B4 | 纪律测试 + 动态切换集成测试 + §0.1 决策专项断言 | 2–3 测试文件 |
| B-opt | （可选）antd 视觉对齐 O-1～O-6，每项独立提交 + 截图 | 按项 ~1–2 文件 |

> B1 提测必须附 4 处 `↔视觉` 的 before/after 截图（Table checkbox 3→4、Tree checkbox 2→4、Transfer checkbox 2→4、Table Progress 4→8）；若产品不接受，按 §0.1 的"回退方式"把对应默认值改回现状，不改变可配置性。

---

## 6. 质量门禁（每批必跑）

```powershell
uv run ruff check src tests examples
uv run mypy src
uv run pytest                      # 全量（headless）
uv run pytest tests/theme tests/ui -q   # 快速回归（改组件时）
```

验收口径：ruff 0 / mypy 0 / pytest 全绿；新增测试覆盖对应条目（每条至少 1 个断言）；`git status` 只含预期文件。

---

## 附录 A：详细证据索引

| 文档 | 内容 |
|:---|:---|
| `build/audit_theme/static_display.md` | display 域逐条（P1 4 / P2 5 类 / P3 6 类），含当前代码与建议 |
| `build/audit_theme/static_table_chart.md` | Table + Chart 逐条（P1 9 / P2 9 / P3 4），含缓存缺口与复现 |
| `build/audit_theme/static_form.md` | form 域逐条（P1 3 / P2 25 组 / P3 11 组） |
| `build/audit_theme/static_feedback_nav.md` | feedback + navigation 逐条（P1 1 / P2 17 / P3 15） |
| `build/audit_theme/static_infra.md` | layouts/effects/overlay/services/control_flow/window/顶层（P2 2 / P3 2） |
| `build/audit_theme/dynamic_report.md` | 67 场景动态实测与 12 项可疑清单（含最小复现） |
| `build/audit_theme/scan_style.py` | 机械扫描脚本（可复跑） |

> 注意：`build/` 在 `.gitignore` 中（临时产物）。若要把这些明细长期留在仓库，建议把上表 5 份域报告 + 动态报告的**违规清单表**合并进 `docs/AUDIT_theme_2026-11-28.md` 的附录或另建 `docs/AUDIT_theme_2026-11-28_findings.md`；否则合入后只有本手册和主报告可追溯。

---

## 附录 B：B-1～B-7 的 antd 6 依据（决策已定，落地映射见 §0.1）

> **状态：已定稿并落入可执行条目**（不再作为"待决策"）。B-1→P1-1/2/12/14；B-2→P1-3/11/13/16 + B0 `table.bar_radius`；B-3→B0 `table.row_height/header_height` + B2-3（长期 O-4）；B-4→B0 `modal/drawer` + B2-6/7（视觉对齐 O-1/O-2）；B-5→B0 `menu` + B2-10（对齐 O-3）；B-6→B0 `select/picker/date_panel` + B2-19/21（派生 O-5）；B-7→P1-16 + B2-24。下表保留 antd 依据供 review 追溯。

> 结论先行：这些"待决策"大多在 antd 里已有明确答案——**能组件 token 化的就 token 化，不能 token 化的（行高、内部槽位、滚动条）用派生值/固定 CSS，不发明新的全局种子**。antd 的分层是
> `Seed → Alias（borderRadiusSM / spacing scale / controlHeight）→ Component token（ConfigProvider theme.components.X，prepareComponentToken 按 alias 计算）→ CSS`；
> 对本项目：`theme` 的 Alias ≈ antd Alias，`ui/_metrics.py` 的组件 schema ≈ antd 的组件 token 层。
> 以下依据为 `antd@6.6.8`  npm 包内 `es/<component>/style/index.d.ts`（组件 token 声明）与 `es/<component>/style/token.d.ts`，以及本仓库 `tests/theme/antd_reference_data.py`（antd 6.6.8 `getDesignToken()` 固化值）。

| # | 问题 | antd 6 怎么做 | 依据 | 对本项目修复的含义 |
|:--|:---|:---|:---|:---|
| B-1 | Table checkbox 圆角 3 → 4 还是 2？ | **Checkbox 没有专属组件 token**（`ComponentToken {}` 为空），圆角直接取全局 Alias `borderRadiusSM`；Table 选择列渲染的就是 Checkbox，同源同值。antd 默认 seed `borderRadius=6` → `borderRadiusSM=4` | `es/checkbox/style/index.d.ts`（组件 token 为空）；`antd_reference_data.py`：`borderRadius 6 / borderRadiusSM 4` | **选 `border_radius_sm`（=4），antd 同款**；不要继续用 3，也不要用 xs(2)。决策闭合 |
| B-2 | Table progress 列 / Upload 进度条 / Tree 内条：胶囊还是小圆角？ | **Progress 有组件 token `lineBorderRadius`**（"条状进度条圆角"，默认 100，效果为胶囊）；Upload 列表进度条复用 Progress 的样式/token（Upload 自己的组件 token 只有 `actionsColor` / `pictureCardSize`）；Tree 勾选框是 Checkbox → `borderRadiusSM` | `es/progress/style/index.d.ts`（`lineBorderRadius`）；`es/upload/style/index.d.ts`（无 bar radius token）；`es/tree/style/index.d.ts`（`indentSize/switcherSize/titleHeight` 等，无 checkbox radius） | 进度条走"胶囊"：`bar_height/2`，或在 table metrics 增 `bar_radius`（默认 100 等价物）；**不要绑全局 `border_radius` 种子**。Tree 勾选框走 `border_radius_sm` |
| B-3 | Table 行高/表头高要不要 token 化？ | **Table 没有 `rowHeight` / `headerHeight` token**；它 token 化的是 `cellPaddingBlock` / `cellPaddingInline`（及 `MD` / `SM` 三档）+ `cellFontSize*` 档位，行高 = `2 × cellPaddingBlock + lineHeight`，表头同理（另有 `headerBorderRadius`）。antd 的"紧凑"= 换 size 档位（padding 缩小），不是全局 height 种子 | `es/table/style/index.d.ts`：`cellPaddingBlock/Inline`、`cellPaddingBlockMD/InlineMD`、`cellPaddingBlockSM/InlineSM`，无 rowHeight/headerHeight | 推荐对齐 antd：加 `cell_padding_block/inline` 三档，行高由 `2×padding + lineHeight` 推导；**最小改动**可先加 `row_height/header_height` 三档（默认现状 32/40/48、36/44/52），compact 时换档位。两者都不要绑 `theme.height_*` 全量种子 |
| B-4 | Modal padding=20 / Drawer 24,12 是否对齐 spacing？ | **Modal**：`prepareComponentToken` 会计算 `contentPadding / headerPadding / bodyPadding / footerPadding`（内部 token，由全局 spacing Alias 组合，不是魔数）；**Drawer**：公共组件 token 只暴露 `footerPaddingBlock / footerPaddingInline / draggerSize`，body/header padding 用全局 `paddingLG`(24) 等 Alias | `es/modal/style/index.d.ts`（`prepareComponentToken` 返回 `contentPadding/headerPadding/bodyPadding/footerPadding`）；`es/drawer/style/index.d.ts`；`antd_reference_data.py`：`padding=16 / paddingLG=24` | padding **应该**进 metrics 并由 `theme.spacing_*` 派生（antd 就是 alias 驱动）；默认值先保持 20 / 24,12 是"零视觉迁移"，是否对齐 v6 的 `padding(16)` / `paddingLG(24)` 由产品拍板。这是"默认值取哪个 alias"，不是"要不要 token" |
| B-5 | Menu/ContextMenu 的 20/12/8 缩进与图标槽？ | **Menu 组件 token 很全**：`itemPaddingInline`、`itemMarginInline`、`itemMarginBlock`、`itemHeight`、`iconSize`、`iconMarginInlineEnd`、`collapsedIconSize`、`itemBorderRadius`、`dropdownWidth` 等；层级缩进是 **prop `inlineIndent`（默认 24）**，不是 token。antd 没有 ContextMenu 组件（右键菜单用 Dropdown + Menu） | `es/menu/style/index.d.ts`（token 列表）；`es/menu/menu.d.ts`（`inlineIndent?: number`） | 条内 padding / icon gap / 快捷留白 → menu metrics（对应 antd 组件 token）；层级缩进做成 metrics key 或实例参数（antd 是 prop）。当前 20 可先保持默认，后续对齐 24 |
| B-6 | Select/Picker 的 6/10/18 槽位与图标尺寸？ | **Select token 化的是**：`optionPadding`（默认约 `5px 12px`）、`optionHeight/optionLineHeight/optionFontSize`、`showArrowPaddingInlineEnd`、`multipleItemHeight*`、`clearBg` 等；清空图标槽宽/图标尺寸**没有独立 token**（CSS 内部按 fontSize/controlHeight 推导）。**DatePicker token 化的是**：`presetsWidth/presetsMaxWidth`、`cellWidth/cellHeight/timeColumnWidth/timeCellHeight` 等面板尺寸、`multipleItem*`；`pickerControlIconSize/pickerControlIconMargin` 属内部 `PickerPanelToken`，不对用户暴露 | `es/select/style/token.d.ts`（`optionPadding/optionHeight/optionLineHeight/showArrowPaddingInlineEnd/...`）；`es/date-picker/style/token.d.ts`（`presetsWidth/cell*/timeColumn*`，内部 icon token） | 选项行 padding/高度、日历格子、预设列宽 → 进 metrics（antd 有对应组件 token）；清空/箭头槽位 → metrics 或由控件高度/字号派生，不必新增全局种子 |
| B-7 | Transfer 自绘滚动条 radius=1/3？ | **Transfer 没有滚动条 token**：公共 token 只有 `listWidth/listWidthLG/listHeight/itemHeight/itemPaddingBlock/headerHeight`；list body 用浏览器原生滚动条（非主题样式） | `es/transfer/style/index.d.ts`（无 scrollbar token） | 自绘滚动条 radius 应**尺寸派生**（`width//2` 胶囊），宽度/最小滑块走 scrollbar metrics；不作为"主题圆角"项，也不进 `border_radius` 种子 |

### 决策结论（已落地到 §0.1 / B0–B3 / B-opt）

1. **B-1：`border_radius_sm`（antd 同款，=4）**，已落 P1-1/P1-2/P1-12/P1-14。
2. **B-2：进度条胶囊（antd `lineBorderRadius`）**——Table Progress 走 `min(bar_radius, bar_height/2)`（默认 100→8），Upload 进度条 `bar_height/2`，Tree 内条 `h/2`，Transfer 滚动条 `w/2`；已落 P1-3/P1-11/P1-13/P1-16 + B0 `table.bar_radius=100`。
3. **B-3：先落显式 `row_height/header_height` 三档（默认现状，零视觉）**；antd 的 `cellPaddingBlock` 推导版进 B-opt O-4/O-6。
4. **B-4：Modal/Drawer padding 进 metrics，默认保持 20 / 24,12**；antd spacing alias 对齐进 B-opt O-1/O-2。
5. **B-5：Menu 缩进/图标槽进 metrics，indent 默认 20**；antd `inlineIndent=24` 对齐进 B-opt O-3。
6. **B-6：Select/Picker 可 token 项进 metrics（默认=现状），槽位保留 metrics key**；antd 内部推导版进 B-opt O-5。
7. **B-7：滚动条按宽度派生胶囊（零视觉）**，不进主题圆角；已落 P1-16 + B2-24。

### antd 依据（本篇核对的 antd@6.6.8 类型定义）

- Table：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/table/style/index.d.ts>（`cellPaddingBlock/Inline` 及 MD/SM 档、无 rowHeight/headerHeight）
- Progress：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/progress/style/index.d.ts>（`lineBorderRadius`）
- Checkbox：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/checkbox/style/index.d.ts>（`ComponentToken {}` 为空）
- Modal：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/modal/style/index.d.ts>（`prepareComponentToken` 返回 content/header/body/footer padding）
- Drawer：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/drawer/style/index.d.ts>（footer padding token + draggerSize）
- Menu：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/menu/style/index.d.ts>（item/icon token）、<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/menu/menu.d.ts>（`inlineIndent` prop）
- Select：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/select/style/token.d.ts>（`optionPadding/optionHeight/showArrowPaddingInlineEnd/...`）
- DatePicker：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/date-picker/style/token.d.ts>（panel/preset/cell 尺寸 token）
- Upload：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/upload/style/index.d.ts>（仅 `actionsColor/pictureCardSize`）
- Transfer：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/transfer/style/index.d.ts>（list/item/header 尺寸，无 scrollbar）
- Tree：<https://cdn.jsdelivr.net/npm/antd@6.6.8/es/tree/style/index.d.ts>（`titleHeight/indentSize/switcherSize` 等）
- 本地固化值：`tests/theme/antd_reference_data.py`（antd 6.6.8：`borderRadius 6 / borderRadiusSM 4 / borderRadiusLG 8`；`padding 4/8/12/16/24/32`；`fontSizeSM 12`；`controlHeight 32/SM 24/LG 40`）
