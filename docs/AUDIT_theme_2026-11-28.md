# 组件主题配置使用审计（令牌消费 / 动态切换）

> 审计日期：2026-11-28 · 代码版本：`tiny_gui 0.18.1`（HEAD `ea90d304`）
> 审计对象：`src/tiny_gui/ui/**`（192 个源文件、约 100+ 组件类）与主题层 `src/tiny_gui/theme/**`
> 审计依据：`AGENTS.md` §6 / 组件红线 4、`docs/adr/0006-theme-token-layers.md`、`docs/GUIDE_implementation_patterns.md` §6
> 审计方式：AST/正则机械扫描 + 5 个域静态审计（display / table+chart / form / feedback+navigation / 基础设施）+ headless 动态实测（light↔dark / compact / 自定义 seeds / 往返恢复）+ 抽样复核
>
> **可直接施工的逐项修复清单（批次、file:line、目标值、schema 默认值、验收方式）见 [AUDIT_theme_2026-11-28_fixplan.md](AUDIT_theme_2026-11-28_fixplan.md)。**

---

## 一、结论摘要

**一句话：颜色（背景 / 边框 / 文字 / 填充）已经 100% 主题化且切换即时生效；但"所有组件的圆角、间距都能随主题配置切换"目前不成立——圆角仍有 25 处写死、组件内部间距仍有约 56 组写死，另有 1 个持久冻结缺陷（Dropdown 弹层表面）与少量"打开中 / 构造期快照"缺陷（Select 弹层、图标色、Form spacing 等）。**

| 配置项 | 是否全部走主题令牌 | 能否随主题配置切换 | 残留 |
|:---|:---:|:---|:---|
| 背景色 / 填充色 / 文字色 | ✅ **100%** | ✅ 明暗切换即时生效 | 组件内硬编码主题色 **0 处**（仅 1 处 `Color(255,255,255)` 白色字面量、若干透明色/主题色派生 alpha，可接受） |
| 边框颜色 | ✅ **100%** | ✅ | 0 处；边框宽度 1/2 为结构常量（主题无 `lineWidth` token，按现状豁免） |
| 圆角 | ⚠️ **大部分** | ❌ `SeedTokens(border_radius=)` / 组件覆盖对写死处不生效 | **25 处**圆角字面量（Table 12、Transfer 5、Chart 2、Image 1、Tree 2、Upload 3） |
| 间距 / 内边距 | ⚠️ **多数** | ❌ `spacing_unit` / compact / `components` 对写死处不生效 | 约 **56 组**内部 padding/spacing/gap 字面量；多个 metrics schema 缺 key |
| 字号 | ✅ 基本 | ✅ `font_size_base` / compact 生效 | 2 处 `Font(size=…)` 字面量（Table 编辑器 10 / 空态 24） |
| 动态切换机制 | ✅ Window 全局重排重绘 | ⚠️ 大体 OK | **P1 ×1**（Dropdown 弹层表面持久冻结）+ **P2 ×5**（Select 弹层打开中冻结、Table 重挂载字体缓存、Popconfirm/Message/Notification 图标色快照）+ 若干 P3 构造期快照（见 §5） |

**分域结果（按域报告，P1/P2/P3 为问题组数）**

| 域 | 审计范围 | P1 | P2 | P3 | 静态零违规组件 |
|:---|:---|---:|---:|---:|:---|
| display | 21 组件（avatar/badge/button/card/carousel/…/tree） | 4 | 5 类 | 6 类 | 16/21（P1/P2 计） |
| virtual_table + chart | Table（16 文件）+ Chart | 9 项（16 处） | 9 项（39 处） | 4 项（25 处） | 0/2 |
| form | 23 公开组件（form/** 28 文件） | 3 | 25 组 | 11 组 | 2/23 严格零违规 |
| feedback + navigation | 23 用户可见组件（34 文件） | 1 | 17 | 15 | 4/23 严格零违规 |
| layouts/effects/overlay/services/control_flow/window/顶层 | 77 文件 / 37 个 render 类 | 0 | 2 | 2 | 34/37（render 类） |
| **合计** | **192 文件** | **17** | **约 58 组** | **约 38 组** | — |

> 结论拆开说：
> 1. **颜色维度可以放心**：全仓组件没有硬编码主题色，也没有绕过 resolver 拼 Map token 名；亮/暗切换、自定义种子色、组件级颜色覆盖（限 Button/Tag/Alert/Result）都成立。
> 2. **尺寸维度不完整**：`ui/_metrics.py` 已有 50 个 `*_metrics()`、49 个组件名、180 个 schema key，主流控件的三档高度/字号/内边距、以及绝大多数组件的默认尺寸已经令牌化；但 Table/Chart/Modal/Drawer/Notification/Menu/Steps 等一批组件**内部间距与圆角仍是字面量**，且 schema 没有对应 key，`SeedTokens(components=…)` 无法覆盖。
> 3. **切换机制没问题，个别组件有快照**：`Window._on_theme_changed` 已做整窗重布局 + 清测量缓存 + 重绘，组件只要在 render/layout 里读 `current_theme` / metrics 就是实时的；只有"构造期把主题值写进子组件且不监听主题"的组件会冻结（§5 清单）。

---

## 二、审计口径（哪些算违规 / 哪些豁免）

**违规**：组件 render/layout/rebuild 路径中，把以下值写成字面量或私有常量：

1. 颜色（hex / `Color(r,g,b)` / `Color.from_hex`）用于背景 / 边框 / 文字 / 填充；
2. 圆角（`draw_rectangle(radius=N)`、`Container(border_radius=N)` 等），除 `size/2`、`dot/2` 等尺寸派生；
3. 非零 padding / spacing / gap / margin（ADR 0006 D9：布局容器的显式 width/height/gap 可豁免，但**组件内部** padding/spacing 属迁移范围）；
4. 字号（`font_size=N` / `Font(size=N)`），字号家族 token 之外的一次性字号；
5. 构造期快照：`__init__` / 首次 build 把 `theme_manager.current_theme` 的颜色/尺寸赋给子组件，且没有 `theme_manager.add_listener` / `on_mount` 重建 / 每次打开浮层重建 → 切主题后冻结；
6. 直接 `getattr(theme, f"{prefix}_bg")` 拼 Map token 名绕过 resolver。

**豁免（不计违规）**：0 值重置；尺寸派生几何（`radius=size/2`）；透明色 / 主题色派生 alpha；用户显式实例参数及其 `effective_xxx` 出口；metrics 已承载且被真实读取；浮层箭头 / 视口 margin / 偏移等平台定位几何；边框宽度 1/2（无 lineWidth token）；动画时长 / 缓动 / 断点；布局兜底尺寸（D9）。

---

## 三、主题模型与切换链路（现状核对）

四层令牌模型当前实现完好：

```
SeedTokens ──generate/override──▶ Theme(Map + Alias) ──resolve──▶ ui/_component_tokens.py(颜色)
                                                              └▶ ui/_metrics.py(尺寸/间距) ──▶ 组件 render/layout
```

- `Theme` 提供完整的 Alias：`bg_container/bg_layout/bg_elevated/bg_spotlight/bg_mask/bg_code`、`border/border_secondary/border_disabled`、`text*`、`fill*`、5 组语义色（含 `X_bg/X_border/X_hover/X_active/X_text*`）、`border_radius / _sm / _xs / _lg / _xl / _full`、`spacing_xxs…xl`、`font_size_xs…xxl`、`line_height_*`、`shadow_*`。
- 消费纪律：颜色 resolver（`button_colors/tag_colors/alert_colors/result_colors/surface_colors/console_colors`）无缓存、调用时读当前主题；`ui/_metrics.py` 缓存按 **Theme identity** 重建（`_table()`，`_metrics.py:782-802`），切主题自动失效。
- 切换链路：`theme_manager.set_theme(name)` → `Window._on_theme_changed`（`window.py:1237-1241`）置 `_needs_layout/_force_remeasure` + `request_repaint`，下一帧整窗重排重绘并清文本测量缓存。**组件不在 render/layout 动态取值时不会自动重建**——这正是 §5 快照问题的来源。
- 组件级覆盖（`SeedTokens(components={...})`）：颜色 schema 仅 **Button / Tag / Alert / Result**（`_component_tokens.py:122-127`）；尺寸/间距走 metrics schema 的 49 个组件名。schema 未包含的 key 会被校验器拒绝（`_component_overrides.py`），因此**写死的间距/圆角无法通过配置覆盖**。

---

## 四、分类发现

### 4.1 颜色：0 硬编码（✅ 达标）

对 `src/tiny_gui/ui` 全量 AST/正则扫描：hex 字面量 0 处；`Color(r,g,b)` 仅 3 处主题色派生 alpha（`simple_loading.py`）+ 1 处透明色 + 1 处固定白（`image.py:462` 预览计数文字，建议改 `theme.text_light_solid`，P3）。组件内没有拼 Map token 名读取的代码（仅 resolver 层自身允许）。颜色相关配置（种子色、`overrides` token、`components` 颜色覆盖）链路完整、动态切换正常。

### 4.2 圆角：25 处字面量（❌ 自定义 `border_radius` 不生效）

| 位置 | 值 | 建议 |
|:---|:---:|:---|
| `display/virtual_table/interaction/selection_mixin.py:289,298,308,374,383,400` | 3 | `theme.border_radius_xs` |
| `display/virtual_table/render/cells_mixin.py:490,497`（Progress 条） | 4 | `theme.border_radius_sm` |
| `display/virtual_table/render/cells_mixin.py:538,547-552`（Checkbox） | 3 | `theme.border_radius_xs` |
| `display/virtual_table/render/cells_mixin.py:619`（图片占位） | 4 | `theme.border_radius_sm` |
| `display/virtual_table/render/render_mixin.py:1779`（列拖拽高亮） | 2 | `theme.border_radius_xs` |
| `display/image.py:407`（预览缩略图） | 4 | `theme.border_radius_sm` |
| `display/tree.py:778,786`（勾选框/内条） | 2 / 1 | `theme.border_radius_xs` |
| `display/upload.py:420,433,438`（文件行/进度条） | 4 / 2 / 2 | `border_radius_sm/xs` |
| `form/transfer.py:505,519`（复选框） | 2 | `theme.border_radius_xs` |
| `form/transfer.py:613`（穿梭按钮） | 4 | `theme.border_radius_sm` |
| `form/transfer.py:572,576`（自绘滚动条） | 1 / 3 | 由尺寸派生或 token |
| `chart/chart.py:528`（图表背景） | 4 | `theme.border_radius_sm` |
| `chart/chart.py:591`（图例色块） | 2 | `theme.border_radius_xs` |

实测：注册 `SeedTokens(name="custom", border_radius=14)` 后，Button/Tag/Card/Input/Modal 等正确变为 14；上表位置仍为原值（Table radius 集合仍 `{0,3,4}`、Chart 仍 `{2,4}`）。另：`Chart.bar_radius` 默认 `2.0`（`chart.py:50,159`）也是具体默认值，建议默认 `None` 后回退主题圆角。

### 4.3 间距 / 内边距：约 56 组内部间距写死（❌ `spacing_unit` / compact / components 覆盖触达不到）

`ui/_metrics.py` 已覆盖大量组件，但以下"组件内部 padding/spacing/gap"仍是字面量或模块常量（代表性清单，完整 file:line 见各域报告）：

| 组件 | 代表位置 | 写死内容 |
|:---|:---|:---|
| Table | `table.py:63,65` + `cells_mixin.py`（8 处 padding=4/8/12）+ `render_mixin.py`（7 处 padding=12） | 单元格内边距、省略号预留、行高/表头高预设两次重复（32/36、40/44、48/52） |
| Chart | `chart.py:1490,1506,1514,1531,1540` 等 | 轴标签间距 5（`chart_metrics()["y_label_gap"]` 只在宽度估算处读取，绘制仍用 5）、图例间距 10/6/16、标题 `+4`、`bar_radius=2.0` |
| Modal | `dialog.py:357,363,375,383,405,417-431` | 内容 `padding=20`、header/content/footer 间距 8/12/16 |
| Drawer | `drawer.py:54-57,371,407` | `PADDING_H=24 / PADDING_V=12 / FOOTER_PADDING_V=12 / HEADER_HEIGHT=48 / CLOSE_SIZE=16`、关闭钮间距 12 |
| Notification | `notification.py:66-73,246,271,342,348,484-492` | 四边 padding 14/26/14/13、图标 24、关闭 16、组间距 13、描述行距 6 |
| Menu / MenuPanel / ContextMenu | `menu.py:40-41,538-590,836-1023`、`_menu_panel.py:386-460`、`context_menu.py:30-33` | 菜单栏/popup 内边距、图标槽、快捷键留白、hover 块内缩、层级缩进 20、箭头/文字右侧留白 |
| Steps | `steps.py:267,299-310,334,366-377` | **`steps_metrics()["circle_gap"]=4` 已定义却未读取**；标题/描述/连线间距 6/2/10/4 |
| Tabs | `tabs.py:162,226,720,786` | 图标-文字间距 6、extra 内容预留 8 |
| Pagination | `pagination.py:39,41,307,357-359,563-567,672` | 页码 gap 4、简洁模式标签 8、total/jump 间距 6/16 |
| Popconfirm / Popover / Tooltip | `popconfirm.py:31,32`、`popover.py:63,86,486-497`、`tooltip.py:115,597` | icon/desc 间距 8/4、标题块 8+4、分割线/行距 4、行高 `font*1.5` |
| Spin（loading） | `loading.py:161-162,196-198` | spinner-tip 间距 8（`loading_metrics()["gap"]` 存在未读） |
| Card | `card.py:329-370` | 内部 `spacing=4/8/16`、actions `padding=8` |
| Timeline / Upload / Image / Tree | `timeline.py:105-181`、`upload.py:381-445`、`image.py:481-490`、`tree.py:635,743,746` | 行节奏 +4/+8、行内偏移、浮层 8/16、搜索栏/缩进 |
| Select / Cascader / RangePicker / TreeSelect | `select.py:359,393,1418-1419`、`cascader.py:35-40,253-327`、`range_picker.py:681-695`、`tree_select.py:27-30`、`_picker_panel.py:29,106`、`_calendar_panel.py:212-224` | 空态 padding=10、选项行 padding=(10,0,10,0)、chip padding、行 spacing=6、面板 padding 4/8、footer padding |
| Checkbox/Radio/Switch/Slider | `checkbox.py:562,571`、`radio.py:442,553`、`switch.py:243,335`、`slider.py:275` | 标签间距 8、组默认 spacing=8 |
| Input/InputNumber/Segmented/Transfer | `input.py:40,80`、`input_number.py:22`、`segmented.py:22`、`transfer.py:463-613` | `_CONTROL_GAP=4`、`_ADDON_PAD_X=8`、`_STEPPER_WIDTH=22`、`_ITEM_GAP=4`、行内偏移 |

> 说明：这些值多数是 1–24px 的小间距，视觉上未必明显，但它们使"改 `SeedTokens(spacing_unit=8)` / compact / `components={"Modal": {"padding_h": 24}}`"只对一部分组件生效，造成同一主题下节奏不一致；且 schema 没有 key 时校验器会直接拒绝覆盖（不是静默忽略，是好的一面）。

### 4.4 字号：仅 2 处（✅ 基本达标）

- `display/virtual_table/interaction/edit_mixin.py:430`：`Font(size=10)` 错误提示 → 应 `theme.font_size_xs`。
- `display/virtual_table/render/render_mixin.py:1991`：`Font(size=24)` 空态提示 → 应 `theme.font_size_xxl`。
- 其余文本字号均来自 `theme.font_size_*` / `*_metrics()`；`line_height` 多为推导值（如 Tooltip `font*1.5`、Breadcrumb `font+4`），建议后续统一到 `theme.line_height_*`（P3，不影响主题切换，只影响自定义字号下的行高一致性）。

### 4.5 尺寸/几何（P3，非本次主题问题主体）

图标尺寸、命中区、兜底宽度等常量大量存在（如 `dialog.py:366 Close(size=14)`、`notification _ICON_SIZE=24`、`carousel` 箭头 24、`tabs` 40/160/80、`pagination` 92/48、`steps` 200/勾几何、`menu` 120/40 等）。按 ADR 0006 D9 多数属于"布局容器显式几何"或组件固定设计，可豁免；但其中已定义 metrics 却未读取的应修正：

- `carousel_metrics()["arrow_size"]=30` 从未读取（箭头固定 `Left/Right(size=24)`）→ 覆盖/compact 不生效；
- `steps_metrics()["circle_gap"]`、`skeleton_metrics()["avatar_size"]`（`SkeletonAvatarConfig.size` 默认 48 直接写死）、`loading_metrics()["spinner_size/gap"]`（Spin 用 `height_small` / 字面量 8）；
- `theme.shadow_light_blur/offset_y` 未读（`effects/shadow.py:43,51` 默认 4/0）；
- `theme.line_height_*` 在多处自写（Tooltip/Breadcrumb/Popover/Console）。

### 4.6 构造期快照（metrics/主题值只读一次）

| 位置 | 快照内容 | 影响 |
|:---|:---|:---|
| `layouts/scrollbar.py:120-122` | `scrollbar_metrics()` 的 `fixed_size/min_thumb_size` | `components={"Scrollbar":…}` 跨主题不生效（颜色/圆角仍实时） |
| `services/loading.py:39-44` | `loading_metrics()` + `theme.white` | Loading 服务视图懒创建后跨主题复用，覆盖不生效 |
| `display/empty.py:136` | `empty_metrics()["icon_size"]` | 组件覆盖不生效（实测 metrics=100 仍画 48） |
| `display/upload.py:122-125` | upload metrics | 覆盖不生效 |
| `display/tag.py:113` | close 图标尺寸 | 覆盖不生效 |
| `display/statistic.py:409-418` | loading 骨架主题值 | 切主题不重建 |
| `feedback/console.py:433-437` | console metrics padding/line_spacing | 仅跨主题切换覆盖时失效 |
| `form/_calendar_panel.py` / `form/_time_panel.py` | metrics 快照 | 仅 `components` 覆盖 + 实例存活期间冻结 |
| `media_query.py:49,57` | breakpoint 快照 | 自定义断点主题切换后 `breakpoint` 陈旧（`is_mobile` 等仍动态） |

---

## 五、动态切换实测（headless）

方法：`HeadlessRunner` 逐帧记录 `draw_*` 调用，在 light→dark→light、compact、自定义 seeds（`border_radius=14 / font_size_base=17 / height_default=40 / spacing_unit=6`）之间切换并比较绘制的颜色/几何/字号；浮层用"打开状态下切主题"。**67 个场景 = 基础组件 48 + 浮层打开 14 + seed 专项 5，全部成功、14 个浮层全部实际打开**。脚本：`build/audit_theme/dynamic_theme_check.py`（约 15s，可重复运行）。

> 判定口径：颜色集合**排除 window 级 `clear`**（每帧按 `bg_container` 清屏，否则所有组件都会被判"变过色"）；浮层表面改为"按几何配对比较打开才新增的绘制原语 fill/border/color 序列"，不用整体颜色集合差——触发器 / MenuPanel 等在 render 期换色的子组件会污染集合差（这也是一开始 Dropdown 被误判为"已切换"的原因，修正后稳定检出）。

**通过的部分**

- **48 个基础组件 light→dark 颜色集合全部变化（0/48 零变化）**，dark 帧无几何变化（符合"切主题只变色、不换布局"）。
- **62/62 场景 light→dark→light 往返颜色+几何完全恢复**（基础 48 + 浮层 14，含浮层保持打开状态），无主题缓存污染。
- compact / 自定义 seeds 对主流组件生效：Button 高 32→28、Tag 22→20 且字号联动；Button/Tag/Card/Input/Modal 等圆角随 `border_radius` 种子变化；字号随 `font_size_base` 变化。
- 14 个浮层中 **9 个表面颜色正常跟随**（TreeSelect / Cascader / DatePicker / TimePicker / RangePicker / Tooltip / Popover / Modal / Drawer）；Modal 遮罩 `bg_mask` 两主题同值，正确放行。

**未通过 / 需修复**

| 严重度 | 现象 | 证据 |
|:---:|:---|:---|
| **P1** | **Dropdown 弹层表面持久冻结**：首次打开时 `_DropdownPanel.__init__` 把 `bg_elevated/border_secondary/border_radius_sm`（含 `padding=4`）写进缓存 `Container`；关闭只隐藏不 dispose（`dropdown.py:332-335`），Dropdown 无主题监听 → 切主题后弹层仍亮色，**关闭重开也不自愈**（同一实例） | 面板属性 light/dark/重开均为 `{bg:#FFFFFF, border:#F0F0F0, radius:4}`（期望 dark `#1F1F1F/#303030`）；同帧触发器已正常变 `#141414/#424242` |
| P2 | **Select 下拉面板打开中冻结**：`_SelectOverlay` 每次打开才重建面板 Container（`select.py:427-439`），`_on_theme_changed` 只 `_sync_trigger()`（`select.py:1819`），不重建面板 → 打开期间切 dark，面板仍 `#FFFFFF/#F0F0F0`、选中行仍 `#E6F4FF`；**关闭重开自愈**（重建为 `#1F1F1F/#303030/#15325B`） | 面板属性 light == dark；`reopen_heals=True` |
| P2 | **Table 卸载期间切主题后重挂载字体缓存陈旧**：`_body_font_cache` 只在 `_on_theme_changed` 失效，`on_mount` 不清 → 卸载时切 compact 再挂载，表头/正文仍旧字号（挂载态切换正常） | `theme_cache.py:41-49`、`table.py:781-796`；域报告 headless 复现 |
| P2（低影响） | **Popconfirm / Message / Notification 图标色构造期快照**：图标以显式 `Color` 创建（`popconfirm.py:104-108`、`message.py:175-181`、`notification.py:336-345`），切主题后仍 `#1677FF`（期望 dark `#1668DC`），气泡表面/文字正常换色 | 属性级复核 `icon.color` 前后均为 `Color(22,119,255)`；绘制帧对应 `draw_path` 颜色序列不变 |
| P3 | **Console 已写行字号快照**：`Console.write()` 在写入瞬间把当时的 `effective_font_size` 固化为行内显式 `font_size`（`console.py:571`），切 compact/custom 字号后旧行仍 12（token 应为 10/15） | `fonts_light=[12]`、`compact_fonts=[12]`、`custom_fonts=[12]` |
| P3 | **Select 触发器圆角快照**：`_rebuild_trigger` 把 `border_radius_sm` 烘进 Container（`select.py:1422-1430`），`_sync_trigger` 只更新颜色/高度（`select.py:1442-1462`）→ `border_radius=14` 主题下触发框 radius 仍 4（期望 12） | `token_radii` light `[4]` == custom `[4]` |
| P3 | **Chart 图例色块 `radius=2` 字面量**（`chart.py:591`）、背景 `radius=4`（`chart.py:528`）→ 自定义圆角主题不生效 | custom 帧 `radii=[2]` 不变 |
| P3 | **Transfer / Upload 部分字面量圆角**：Transfer 的 `2/4`、Upload 的 `4` 不随种子变（新增的 12 来自主题路径，说明局部漏改） | Transfer light `{0,2,4}` → custom `{0,2,4,12}`；Upload `{2,4}` → `{2,4,12}` |
| P3 | **Form / FormList 默认 spacing 构造期快照**：`form.py:951` / `form_list.py:107-110` 在构造时读 `spacing_lg/spacing_xxs`，无主题监听 → 已挂载实例从 light 切到 `spacing_unit=10` 主题后 spacing 仍 24、子项 y 不变（同主题新建才 60）；light↔dark/compact 的 spacing 同值，不受影响 | 已挂载 `spacing=24 / y=[0,78,156]`；新建 `60 / y=[0,126,252]` |


---

## 六、修复建议（按优先级）

> 逐项可执行版本（含 file:line、目标 token/metrics key、schema 默认值、测试与门禁）见 [修复手册](AUDIT_theme_2026-11-28_fixplan.md)。

**P1（建议本迭代修）**

1. **Dropdown 弹层**：`_DropdownPanel.render` 自绘表面（每次读 `theme.bg_elevated/border_secondary/border_radius_sm`），或 `on_mount` 注册主题监听重建 `Container`；`padding=4` 移入 Dropdown metrics；补回归：打开弹层 → 切 dark → 弹层 rect 颜色断言。
2. **25 处圆角字面量**：统一替换为 `theme.border_radius_sm / _xs`（表格 4.2 清单）；`Chart.bar_radius` 默认改 `None` 走主题。
3. **Table 两处 Font 字面量**：`font_size_xs / font_size_xxl`。

**P2（令牌化 + 快照）**

4. **补齐 metrics schema**：`table`（`cell_padding_x / row_height / header_height / ellipsis_padding`）、`chart`（`legend_gap / bar_radius / title_gap`）、`modal`（`padding_v/h / header_gap / content_gap / button_gap`）、`drawer`（`padding_h/v / header_height / close_size`）、`notification`（`padding_* / icon_size / close_size / desc_gap`）、`menu`/`context_menu`（`bar_pad_x / icon_slot / icon_gap / shortcut_gap / indent`）、`steps`（`title_gap / desc_gap / line_gap`，并让组件真正读 `circle_gap`）、`tabs`（`icon_gap / extra_gap`）、`pagination`（`gap / total_gap / jump_gap / arrow_size`）、`popconfirm`（`icon_gap / desc_gap / icon_size`）、`popover`（`title_gap / line_spacing`）、`card`（`header_gap / content_gap / actions_padding`）、`timeline`、`upload`、`select/cascader/range_picker/tree_select` 行内 padding、`transfer`、`image` 预览间距、`tree` 搜索栏/缩进。
5. **替换为 metrics/theme token**（第 4.3 清单）；批量替换时优先"高频且用户会调"的 Table / Modal / Menu / Notification / Drawer / Card。
6. **快照修复**：Notification 图标在 layout/render 重读 `resolve_type_color`；Message/Popconfirm 条目改为 render 重读或注册主题重建（短命条目可接受并注释）；Form/FormItem/FormList 的 spacing 改为 layout 时读 `effective_spacing`；Select 在 `_on_theme_changed` 重建下拉面板（或面板自绘表面）+ 同步触发器 `border_radius/padding_x`；Console 区分"用户显式 font_size"与"写入时取的主题默认值"，后者在主题变化后回退到当前 token；Empty/Upload/Tag/Statistic/Console/Scrollbar/Loading/MediaQuery 改为 getter 实时读。
7. **Table 挂载期缓存**：`on_mount` 清 `_body_font_cache` / 测量缓存（或缓存键加入 Theme identity）；`theme_cache.py:41-49`、`table.py:781-796`。

**P3（体验一致性 / 防回归）**

8. 接通已定义未读取的 metrics key：`carousel.arrow_size`、`steps.circle_gap`、`skeleton.avatar_size`、`loading.spinner_size/gap`、`shadow_light_blur/offset_y`；图表轴标签间距的"测量读 metrics、绘制读 5"不一致修正；行高统一 `theme.line_height_*`。
9. **把纪律变成测试**：
   - 扩展 `tests/theme/test_token_discipline.py`：从"仅 Button/Tag/Alert"扩到全部组件，规则包含 `radius=\d+`、`padding/spacing/gap` 非零字面量、`font_size=\d+`、模块级 `*_SIZE/_PAD/_GAP` 常量白名单；
   - 新增"无死 metrics key"测试（每个 schema key 至少被所属组件以 `metrics["key"]` 或等价方式读取）；
   - 新增主题切换集成测试：对组件矩阵做 light→dark→light、compact、自定义 seeds 三组差分，断言颜色/几何变化与往返恢复（本次动态脚本可直接收编为测试）。
10. **组件级颜色覆盖（可选）**：当前仅 Button/Tag/Alert/Result 支持；若产品需要"任意组件换色"，需要为更多组件补 resolver，或统一收敛到 Alias + `components` 通用机制（属于能力扩展，不是 bug）。

---

## 七、方法与局限

- 机械扫描：`build/audit_theme/scan_style.py`（AST + 正则，输出颜色/圆角/间距/字号/常量/主题读取点），覆盖 `src/tiny_gui/ui` 170 个非令牌层文件；每条命中均读上下文核对。
- 分域静态审计 5 份：`build/audit_theme/static_display.md`、`static_table_chart.md`、`static_form.md`、`static_feedback_nav.md`、`static_infra.md`（含 file:line、影响、建议 token/metrics key、级别）。
- 动态实测：`build/audit_theme/dynamic_theme_check.py` + `dynamic_report.md` / `dynamic_results.{json,md}`（67 个场景 = 基础 48 + 浮层 14 + seed 专项 5，light→dark→light / compact / custom seeds / 浮层打开态切换 / 往返恢复）。
- 局限：headless 只验证绘制调用，不覆盖真实 DComp/D2D 合成、DPI 与动画中途切换；未逐像素比对；个别 P3 结论来自静态读码。审计未修改任何 `src/` 文件，工作树保持干净。
