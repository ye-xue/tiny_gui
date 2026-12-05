# 组件 token 覆盖审计（2026-12-04，rev2）

> **状态更新（2026-12-05，Phase 3 完成后回填）**：本审计的 P0–P2 缺口已由
> [PLAN_component_token_system.md](PLAN_component_token_system.md) Phase 0–3 收口：
> 颜色 schema 从 4 个扩到全部公开组件、`components` 覆盖入口统一、raw style 接受
> 语义色名、antd parity 基线（6.6.8）建立；逐组件 token 表见
> [GUIDE_implementation_patterns.md §6.4.3 / §6.4.4](GUIDE_implementation_patterns.md#643-phase-3剩余组件-token-与公开子集)。
> 下文保留审计时点的快照与量化，不再逐项更新。

> 审计对象：`src/tiny_gui/ui/**`（0.20.0 工作树），含 public 组件、overlay、services 视图、layout / effects。
> 审计方式：AST 去 docstring 后扫描 + `_metrics.py` / `_component_tokens.py` 反射对照 + 构造函数参数盘点 + validator 实测 + 测试用例盘点。
> 口径：只统计 render / layout / 构建路径中的视觉值；0 值重置、透明色、主题色派生 alpha、尺寸派生几何（如 `size / 2`）、平台定位几何不计。
> rev2 相对 rev1：补全量组件矩阵（100 行，覆盖主要 public 组件 + layout / effects）、services/overlay/layout/effects、raw style 入口、主题快照、测试覆盖、antd parity；修正 Alias 直读计数（含 `theme_manager.current_theme` 与局部 `t`）。

---

## 一、结论

**不完整。** 分四个口径：

| 口径 | 结论 |
|:---|:---|
| **主题驱动**（组件读 token） | 颜色、字号、间距、圆角基本完整；字重、边框宽度、部分几何/动效/透明度仍是字面量 |
| **组件级覆盖**（`components={...}`） | 尺寸/间距 schema 较完整（58 组 / 392 key / 61 组件名）；**颜色 schema 只有 4 个组件**；UI 层 69 个文件有 317 处直读 Alias（组件/服务/overlay 视图），组件级覆盖不到 |
| **实例级覆盖**（typed 参数） | 覆盖不均；Menu / Tree / Upload / Transfer / Steps / Timeline / Notification 等复杂组件几乎没有样式参数 |
| **覆盖入口一致性** | 17 个公开组件名不被 `components` 接受；Button / Segmented / TreeSelect / Console / Skeleton 存在“组件会读、校验器拒绝”或“未按组件名取值”的不一致 |

一句话：**“换主题能变” ≠ “每个组件都能单独调”**。前者大体成立，后者在颜色、字体、边框、复杂组件和覆盖入口上都有缺口。

---

## 二、量化结果

| 项 | 结果 |
|:---|---:|
| 组件内硬编码主题色 | 0（透明 `Color(0,0,0,0)` 3 处；`_component_tokens.py` 2 处调色板入参） |
| 渲染期字号字面量（`Font(size=N)` / `font_size=N`） | 0 |
| `radius=N` / `padding=N` / `spacing=N`（非 0） | 0（旧审计的 25 处圆角 / 56 组间距已迁移） |
| `Font(weight=400/600/700)` | **98 处 / 36 文件**（400×69、600×26、700×3），无 token |
| `border_width=<非 0>` | **57 处 / 35 文件**（1×52、2×2、0.5/1.2×3），无 token |
| metrics schema | 58 组 / 392 key / 61 组件名；`*_metrics()` 输出与 schema **0 差异**；58 组都有读取函数 |
| 颜色 schema | **4**：Button / Tag / Alert / Result |
| UI 层直读 Alias | **317 处 / 69 文件**（`theme.font_size_*` / `spacing_*` / `border_radius_*` / `height_*` / `line_height_*`，含 `theme_manager.current_theme` 与局部 `t`；含组件/服务/overlay 视图） |
| 明确无效 schema key | **1**：`notification.padding_right`（只出现在注释，组件读 `group_right`） |
| 覆盖入口不接受的名字 | **17**（含别名与真缺口，见 §4.2.1） |
| “全 key 覆盖”测试 | 389 / 392 key 在 `_table` 合并层被断言；`button` schema 3 个 key 显式跳过 |

> `radius/padding/spacing` 的 0 是“关键字字面量”扫描结果；仍有 `theme.spacing_*` 直读和派生几何，属于 §4 的覆盖缺口。

---

## 三、审计范围

**纳入**：

- Layout：Column / Row / SizedBox / Container / ListView / Stack / Positioned / Flexible / Expanded / Wrap / Spacer / Splitter / SplitterPanel / Center / ScrollView / Scrollbar / Padding / GridView / Align。
- Form：Input / InputNumber / Checkbox(Group) / Radio(Group/Button) / Switch / Slider / Select / Cascader / Segmented / DatePicker / RangePicker / TimePicker / Calendar / TimePanel / Rate / Transfer / TreeSelect / Form / FormItem / FormList。
- Display：Button / Text / Descriptions / Divider / Empty / Progress / Statistic / Image / PreviewGroup / Tag / CheckableTag / Badge / Avatar / Card / Collapse / Table / Timeline / Tree / Upload / Carousel / Icon / Svg / AnimatedProps。
- Navigation：ContextMenu / Dropdown / Menu / Breadcrumb / Tabs / Steps / Pagination。
- Feedback：Message / Spin / SimpleLoading / DotLoading / Modal / ModalMask / Tooltip / Popover / Popconfirm / Drawer / Notification / PerformanceOverlay / Alert / Console / Fullscreen / Result / Skeleton。
- Chart、Overlay（OverlayComponent / OverlayHost / AnchoredPanel）、Effects（Opacity / Transform / ClipRect / Visible / Disabled / Shadow / Border / Background / ClipPath）。

**不纳入**（或只做说明）：

- `examples/`、demo、真实渲染截图；平台渲染器 / Window 边框；无障碍；动画时序（只记录明显例外）。
- 数据项 / 配置类（MenuItem / TreeNode / TabItem / StepItem / TimelineItem / DescriptionsItem / TableColumn / TableRowSelection / TableRowSeriesNumber / SelectOption / CascaderOption / SegmentedOption / UploadFile / ConsoleLine / MessageItem / NotificationItem）只审计其样式入口（§4.5），不逐个统计。
- 子组件：SkeletonAvatar / SkeletonButton / SkeletonImage / SkeletonInput / SkeletonNode 由 `Skeleton` + `Control` schema 覆盖，未单列；FormListFields 由 Form / FormList 覆盖。
- 结构性组件：OverlayHost / BaseLayer / OverlayLayer 没有自己的视觉样式（§4.4）；Window / App / RouterView / Shortcuts / MediaQuery / LayoutBuilder 不在视觉 token 范围。
- 服务 wrapper（`window.message` 等）只在 §4.4 说明；它们的视图组件已在上表。

---

## 四、分层发现

### 4.1 Alias 层（全局主题）

已覆盖：背景/文字/边框/语义色、字号、行高、间距、圆角、阴影、断点、动效。

缺口：

- **字重**没有 token（`fontWeightStrong` 未移植）：98 处 `Font(weight=400/600/700)`。
- **边框宽度**没有 token（`lineWidth` / `lineWidthBold` 未移植）：57 处。
- **字体族**是进程级默认（`font_family`）；`ThemeScope` / 组件覆盖不能改字体族（GUIDE 已知限制）。
- 部分动效时长/透明度仍是组件级字面量：Carousel 0.5s、Skeleton scan 1.4s、Scrollbar 0.6s、AnimatedProps 0.3/0.5；`Disabled` mask 0.05、`SimpleLoading` 0.1/0.9、`Image` preview mask 0.85 等。
- 字号/圆角/间距虽然都有 Alias，但组件/视图内部大量**直接读 Alias**（317 处 / 69 文件），导致“全局能改、组件级不能改”。
- Alias 层可通过 `SeedTokens(overrides={...})` 全局覆盖；它能兜底组件级缺口，但会影响所有使用该 Alias 的组件，不是组件级入口。
- 阴影/断点走主题 token（`theme.shadow_*` / `breakpoint_*`），抽样未见组件自造阴影；但阴影的 blur/offset 组合未逐组件核对。

### 4.2 Component 层（`components={...}`）

metrics schema 本身质量较好：

- 58 组、392 key、61 组件名；
- `*_metrics()` 返回的 key 与 schema 完全一致（0 差异）；
- 58 组都有 `*_metrics()` 读取函数；
- 静态扫描只发现 1 个明确死 key（`notification.padding_right`）。

但**覆盖分布不均**：

- **颜色 schema 只有 4 个组件**（Button / Tag / Alert / Result）。其余组件颜色读 Alias/Map，`components` 覆盖不到；只能改全局种子/overrides，或依赖实例参数（很多组件没有）。
  - 另有三个 resolver 没有 `components` 颜色 schema：`surface_colors`（选中背景/悬停边框）、`chart_colors`、`console_colors`。Chart 靠实例 `colors`，Console 靠实例 `bg_color` / `border_color`，Surface 只能改全局 Alias。
  - `COMPONENT_METRICS_SCHEMA` 的 61 个名字里还含 `Control` / `Picker` / `Loading` / `AnchoredPanel` / `PerformanceOverlay` 等内部或服务名，不是每个都对应 public class。
- **schema 偏布局 metric**：字号、圆角、颜色多为 Alias 直读。典型：
  - Message：仅 `top` 1 个 key；内部 `spacing_*` / `font_size_*` / `border_radius_lg` 直读（21 处）。
  - Alert：仅 `padding_v/h` 2 个 key；字号/间距/圆角直读（14 处；颜色有 schema）。
  - Steps / Timeline / Menu / Table / Chart / Notification / Modal / Drawer / Card：有布局/几何 key，但字号或圆角是 Alias 直读。
- **部分视觉组件没有 metrics schema**：Form / FormItem / FormList、Image / PreviewGroup、Fullscreen、ModalMask、Svg、Simple Loading / Dot Loading。

#### 4.2.1 覆盖入口与消费不一致（重点）

`SeedTokens(components=...)` 的校验器按 `COMPONENT_METRICS_SCHEMA` 的**单一 schema**取允许 key，但部分组件实际消费多个 metrics schema，或没有传自己的 component 名：

| 组件 | 实际消费 | 校验器允许 | 被误拒的 key / 问题 |
|:---|:---|:---|:---|
| Button | control + button | control | `loading_gap` / `loading_icon_size` 被拒（`icon_gap` 在两个 schema 都有，OK） |
| Segmented | segmented + `control_metrics()`**未传 component** | segmented | `font_size` 被拒；实际只有 `Control` 覆盖能影响它 |
| TreeSelect | tree_select + `control_metrics()`**未传 component** | tree_select | `height` / `font_size` / `padding_x` 被拒；实际只有 `Control` 覆盖能影响它 |
| Console | console + 子按钮 `control_metrics()`**未传 component** | console | 子按钮的 `height` / `padding_x` 只能经 `Control` 覆盖；与 `Console.padding_x` 同名但语义不同 |
| Skeleton | skeleton + `control_metrics()`**未传 component** + avatar | skeleton | `height`（SkeletonButton/Input）被拒；实际只有 `Control` 覆盖能影响它 |
| InputNumber | input_number（control 委托给内部 Input） | input_number | `height` / `font_size` / `padding_x` 被拒；即使放行也不会生效，需明确文档 |
| RangePicker | picker（`component="DatePicker"`） | 无该组件名 | `RangePicker.*` 全部被拒；实际应写 `DatePicker` |

另有 **17 个公开组件名不被 `components` 接受**：

`CheckboxGroup / RadioButton / RadioGroup / RangePicker / Form / FormItem / FormList / StatisticCountdown / Image / PreviewGroup / CheckableTag / Svg / Spin / SimpleLoading / DotLoading / ModalMask / Fullscreen`

其中一部分是别名（CheckableTag→Tag、Spin→Loading、StatisticCountdown→Statistic、RangePicker→DatePicker），但文档没有把“覆盖目标名”讲清楚；Form / Image / PreviewGroup / SimpleLoading / DotLoading / Fullscreen / ModalMask 则是真缺口。

### 4.3 Instance 层（typed 参数）

覆盖较好的：Button、Input、Select、Tag、Text、Checkbox/Radio/Switch/Slider、Avatar/Badge/Progress、Console、Chart。

覆盖较弱的（构造器里几乎没有通用样式参数）：

- Menu、Tree、Upload、Transfer、Steps、Timeline、Notification、Popconfirm、Result、Statistic、Carousel、Collapse、Breadcrumb、ContextMenu、Dropdown、Empty、Fullscreen、PerformanceOverlay。
- 颜色参数尤其弱：Menu / Tree / Table / Card / Modal / Drawer / Message / Notification 等没有 `color` / `bg_color` / `border_color`。

### 4.4 Services / overlay / layout / effects

- **Services**：`window.loading` 的 `_LoadingView` 是唯一直接读 `loading_metrics` + 主题的服务视图，且已在 layout 重读（不冻结）；其他 service（message / notification / modal / drawer / fullscreen / context_menu）都委托给对应视图组件，覆盖入口按视图组件名走。
- **Overlay**：`AnchoredPanel` 只读 `overlay_metrics()`（4 个 key：gap / margin / hidden_scale_ratio / hidden_offset_y）；背景/阴影/圆角由子内容决定。`OverlayHost` / `BaseLayer` 没有自己的视觉样式。
- **Layout**：布局组件以显式参数为主；只有 Splitter / Scrollbar / GridView 有 metrics schema，其余没有 schema 属预期。GridView / Splitter 有少量 `theme.spacing_*` 直读。
- **Effects**：Opacity / Transform / ClipRect / Visible / Disabled / Shadow / Border / Background / ClipPath 都是参数驱动的包装器，没有 metrics/color schema 属预期。

### 4.5 数据项 / raw style 入口

项目已经存在一些**raw-value style** 入口，它们不解析主题 token：

- `TableColumn.cell_style`：只支持 `color`，用 `Color.from_hex`；不支持语义名/token 引用。
- `Table.row_classes` / `row_class_name`：只支持 `bg_color`，`Color.from_hex`。
- `TableRowSeriesNumber.style` / `header_style`：支持 `color`，`Color.from_hex`。
- `DescriptionsItem.label_style` / `content_style`：白名单转发给 `Text`；`color="secondary"` 这类语义名可用，raw hex 也可用。
- `Chart.colors`：ColorLike 列表；默认 palette 来自 `chart_colors`，实例值不跟主题切换。
- `Svg.color`、`TimelineItem.color`、`ConsoleLine.color`：raw ColorLike。

结论：这些入口与主题 token 层**并存但不统一**；如果要加 `tokens=`，必须明确是否要替换/统一这些 raw style 入口，否则会出现两套语义。

### 4.6 主题快照（构造期缓存）

静态扫描 + 抽样核对发现：

| 位置 | 缓存内容 | 影响 |
|:---|:---|:---|
| `display/button.py` | `button_metrics()` 的 `icon_gap` / `loading_gap` / `loading_icon_size` 在 `__init__` 写入私有字段 | 主题/组件覆盖改变这些值后，已存在的 Button 不刷新；Button 没有主题监听 |
| `form/_calendar_panel.py` | `date_panel_metrics()` 的 width / pad / header / cell 尺寸在 `__init__` 缓存 | `_on_theme_changed` 只更新字体/颜色，不更新几何；compact / 组件覆盖对存活实例不生效 |
| `form/_time_panel.py` | `time_panel_metrics()` 的 item_height / column_width / column_height 在 `__init__` 缓存 | `_on_theme_changed` 重建 inner 时仍用旧几何；只有 font_size 更新 |

已修复/动态读取的（抽样确认）：`_LoadingView`、`Message`、`Empty`、`Scrollbar`、`Upload`、`Tag`、`Statistic`、`Console`、`MediaQuery`。其他组件未能静态证明，需运行时探针。

### 4.7 测试覆盖

- `tests/theme/test_metrics_component_overrides_all_keys.py` 参数化所有 schema group（除 `button`），断言 `_table(schema, alias)` 的覆盖合并结果：**389 / 392 key** 在合并层被覆盖；`button` 3 个 key 显式跳过并注释“无法通过 components 覆盖”。
- 该测试每个 schema 只取**第一个别名**（如 control→Control、picker→Picker），不验证 Button/Input/DatePicker/TimePicker 等别名；也不验证组件 render 是否真的读取该 key。
- 组件级效果测试：`test_theme_metrics_b2a/b2b/b2c`、`test_theme_tokens_b1*`、`test_theme_dynamic_b3`、compact 测试等覆盖了选定几何/动态切换；**不是全量 key × 组件矩阵**。
- 颜色 schema：`test_component_tokens.py` / `test_component_overrides.py` / `test_result.py` 覆盖 Button/Tag/Alert/Result 的 resolver 与覆盖；没有逐组件视觉断言。
- 缺口：17 个不接受的名字、多 schema 别名、raw style 入口、快照刷新均无测试。

### 4.8 与 antd 组件 token 的对照：有缺失，目前只是试点

**结论：当前对照不完整，不能称为 antd parity。**

已有素材及其局限：

| 素材 | 覆盖 | 局限 |
|:---|:---|:---|
| `tests/theme/antd_reference_data.py` | antd **6.6.8** `getDesignToken()` 的 seed / map token | 不是组件 token（`theme.components.X`），不覆盖 Button/Table 等组件级 token |
| `tests/theme/test_component_token_parity.py` | Button / Tag / Alert 颜色 + 部分 metrics | 不是全组件；不含 Table / Card / Menu / Modal / Drawer 等 |
| `AUDIT_theme_2026-11-28_fixplan.md` 附录 B | B-1～B-7 七个决策 | 只覆盖 Table / Checkbox / Progress / Modal / Drawer / Menu / Select / DatePicker / Upload / Transfer / Tree |
| `GUIDE_design.md` | antd **6.7.2** 全局设计规范 | 组件级细节“以 antd 官方为准”，没有 token 映射表 |

**版本不一致**：GUIDE_design 是 **6.7.2**（2026-11-30），参考数据和附录 B 是 **6.6.8**。对照前必须锁定一个版本；否则“antd 有没有这个 token”会因版本不同而得到不同答案。

**缺失的维度**：

1. 没有 **antd 组件 token → 本仓 key** 的逐项映射表；只有示例。
2. 没有 **covered / partial / missing / N/A / 语义不同** 的分类。
3. 没有 **variant / size / dark / compact** 维度：antd 的 `default/primary/danger/ghost`、`SM/Default/LG`、darkAlgorithm / compactAlgorithm 与项目的 `variant` / `size` / `is_dark` / `compact` 没有映射。
4. 没有**量化**：每个组件 antd token 数量 vs 本仓 schema key 数量、覆盖率没有统计。
5. 没有 **N/A 清单**：antd 的 CSS / `classNames` / semantic DOM 类 token 在无 DOM 的渲染器里不适用，需要显式排除。
6. 没有区分 **“缺 key” 与 “缺派生关系”**：antd 组件 token 由 `prepareComponentToken` 从 alias 计算（如 Modal padding、Table 行高由 cellPadding + lineHeight 推导）；本仓 metrics 是扁平默认值。对照时要标注“缺 key / 有 key 但无派生 / 结构不同”。
7. 现有测试只覆盖子集；`test_metrics_component_overrides_all_keys.py` 是 schema 合并层，不是 antd parity。

**试点对照（代表 token，非穷举；状态为粗判）**：

> ✅ 有对应且语义一致；◐ 部分（布局/几何有，颜色/字号/状态缺）；❌ 无；N/A 不适用。

| 组件 | antd 组件 token（代表） | 本仓对应 | 状态 |
|:---|:---|:---|:---:|
| Button | defaultBg / defaultColor / defaultBorderColor / defaultHoverBg / primaryColor / primaryHoverBg / paddingInline(+SM/LG) / contentFontSize(+SM/LG) / onlyIconSize / iconGap / fontWeight / defaultShadow / primaryShadow / dangerShadow | ButtonColors 12 key + control 7 + button 3 + 实例 color/height/font_size/padding_x/border_radius | ◐ 缺阴影/字重/分档 padding/font/onlyIconSize |
| Input | paddingBlock / paddingInline / activeBg / activeBorderColor / hoverBorderColor / activeShadow / errorActiveShadow / warningActiveShadow / inputFontSize | control 7 + 实例 border_radius/status | ◐ 缺 active shadow / status 颜色 schema |
| Select | optionSelectedBg / optionSelectedColor / optionSelectedFontWeight / optionActiveBg / optionPadding / optionHeight / optionLineHeight / optionFontSize / selectorBg / multipleItem* | select 14 + 实例 color | ◐ 缺 option 选中色/字重 |
| Table | headerBg / headerColor / rowHoverBg / rowSelectedBg / borderColor / footerBg / footerColor / cellPaddingBlock(+SM/MD) / cellPaddingInline(+SM/MD) / cellFontSize(+SM/MD) / headerBorderRadius | table 27 + 实例 background_color/border_radius/size | ◐ 布局全，颜色/字号/cellPaddingBlock 缺 |
| Card | headerBg / headerFontSize(+SM) / headerHeight / headerPadding / bodyPadding / actionsBg / actionsIconSize | card 9 + 实例 padding/header_padding/border_radius | ◐ 缺 header/actions 颜色与字号 |
| Menu | itemBg / itemColor / itemHoverBg / itemHoverColor / itemSelectedBg / itemSelectedColor / itemHeight / iconSize / itemBorderRadius / dropdownWidth | menu 15 + 实例 inline_indent | ◐ 缺颜色/iconSize/itemBorderRadius |
| Tabs | cardBg / cardGutter / cardHeight / cardPadding / horizontalItemGutter / inkBarColor / itemColor / itemSelectedColor / itemFontSize | tabs 10 + 实例 color/font_size/tab_height/indicator_height | ◐ 缺颜色 |
| Modal | contentBg / headerBg / titleColor / titleFontSize / footerBg | modal 7 + 实例 panel_width/type | ◐ 缺颜色/字号 |
| Drawer | footerPaddingBlock / footerPaddingInline / draggerSize（+ content/header bg） | drawer 8 + 实例 size | ◐ 布局覆盖，颜色缺 |
| Tag | defaultBg / defaultColor（+ 变体） | TagColors 4 + tag 5 + 实例 color | ◐ 变体 token 可能不全 |
| Alert | withDescriptionPadding / noIconPadding / iconSize / closeSize | alert 2 + AlertColors 3 | ◐ 缺 icon/close |
| Steps | iconSize / iconFontSize / iconTop / dotSize | steps 13（字号走 Alias） | ◐ 缺颜色/字号 schema |
| Timeline | tailColor / tailWidth / dotBg / dotBorderColor / dotSize | timeline 7（字号走 Alias） | ◐ 缺颜色 |
| Pagination | itemBg / itemActiveBg / itemActiveColor / itemSize / itemSizeSM / itemLinkMargin / itemInputWidth | pagination 10 | ◐ 缺颜色 |
| Checkbox | ComponentToken {}（空） | checkbox 3 | N/A（antd 无组件 token） |
| Progress | lineBorderRadius / remainingColor / circleTextColor / circleTextFontSize | progress 4 + 实例 stroke_color/rail_color/bar_height/circle_size | ◐ 缺 remaining/文本色 |

**要补成完整对照，需要**：

1. 锁定 antd 版本（建议跟 GUIDE_design 的 6.7.2，或把 GUIDE 改到 6.6.8）。
2. 逐组件拉 `es/<component>/style/index.d.ts` + `token.d.ts`（或 antd 文档的 Component Token 表）。
3. 建映射：antd token → 本仓 theme alias / component schema key / instance param / missing / N/A。
4. 标注语义：同名同义 / 改名 / 派生（如 antd 行高由 `2×cellPaddingBlock + lineHeight` 推导）/ N/A。
5. 加 variant / size / dark / compact 维度。
6. 量化覆盖率，并为每个 covered token 补断言。

> 现在的 §4.8 只能回答“差距大概在哪”，不能回答“每个 antd 组件 token 是否被覆盖”。这是当前审计最大的未完成项之一。

---

## 五、全量组件矩阵

> `颜色schema`：能否 `components={"X": {...}}` 覆盖颜色。
> `metrics schema`：`COMPONENT_METRICS_SCHEMA` 中的 schema（key 数）；`N` = 无。
> `实例样式参数`：构造器里与样式/布局相关的字段（file-level，含少量别名/子组件共用的字段）。
> `直读Alias` / `边框/字重`：file-level 计数；共享文件会在多行重复，**全局去重总数见 §2**。

| 分类 | 组件 | 颜色schema | metrics group(key数) | 实例样式参数（file-level） | 直读Alias(file-level) | 边框/字重(file-level) |
|:---|:---|:---:|:---|:---|:---:|:---:|
| Layout | Column | N | N | - | 0 | 0/0 |
| Layout | Row | N | N | - | 0 | 0/0 |
| Layout | SizedBox | N | N | width, height | 0 | 0/0 |
| Layout | Container | N | N | width, height, padding, color, border_color, border_width, border_radius, alignment | 1 | 0/0 |
| Layout | ListView | N | N | spacing, padding, size, row_height | 0 | 0/0 |
| Layout | Stack | N | N | alignment | 0 | 0/0 |
| Layout | Positioned | N | N | width, height | 0 | 0/0 |
| Layout | Flexible | N | N | - | 0 | 0/0 |
| Layout | Expanded | N | N | - | 0 | 0/0 |
| Layout | Wrap | N | N | spacing, run_spacing, alignment, run_alignment, cross_axis_align | 0 | 0/0 |
| Layout | Spacer | N | N | - | 0 | 0/0 |
| Layout | Splitter | N | splitter(5) | bar_size | 1 | 0/0 |
| Layout | SplitterPanel | N | N | default_size, size | 1 | 0/0 |
| Layout | Center | N | N | - | 0 | 0/0 |
| Layout | ScrollView | N | N | padding | 0 | 0/0 |
| Layout | Scrollbar | N | scrollbar(2) | - | 0 | 0/0 |
| Layout | Padding | N | N | padding | 0 | 0/0 |
| Layout | GridView | N | grid_view(2) | spacing, run_spacing, cell_padding, min_cell_width, main_axis_align, cross_axis_align | 2 | 0/0 |
| Layout | Align | N | N | alignment, width_factor, height_factor | 0 | 0/0 |
| Form | Input | N | control(7) | size, font_size, type, padding_x, padding_y, border_radius, height, variant | 1 | 2/21 |
| Form | InputNumber | N | input_number(1) | size, variant, height, font_size | 0 | 0/0 |
| Form | Checkbox | N | checkbox(3) | color, size, box_size, font_size | 3 | 2/1 |
| Form | CheckboxGroup | N | N | size, box_size, font_size, color, spacing, main_axis_align, cross_axis_align, main_axis_size, padding | 3 | 2/1 |
| Form | Radio | N | radio(3) | color, size, dot_size, font_size | 5 | 4/2 |
| Form | RadioButton | N | N | - | 5 | 4/2 |
| Form | RadioGroup | N | N | size, dot_size, font_size, color, spacing, option_type, main_axis_align, cross_axis_align, main_axis_size, padding | 5 | 4/2 |
| Form | Switch | N | switch(5) | active_color, inactive_color, size, thumb_size, font_size | 2 | 1/2 |
| Form | Slider | N | slider(4) | color, size, track_height, thumb_size, font_size | 3 | 2/2 |
| Form | Select | N | select(14) | color, size, height, font_size, item_height | 8 | 0/2 |
| Form | Cascader | N | cascader(15) | size | 3 | 2/0 |
| Form | Segmented | N | segmented(4) | size | 6 | 1/0 |
| Form | DatePicker | N | picker(13) | size, height, font_size | 0 | 1/0 |
| Form | RangePicker | N | N | size, height, font_size | 2 | 2/2 |
| Form | TimePicker | N | picker(13) | size, height, font_size | 0 | 0/0 |
| Form | Calendar | N | date_panel(17) | - | 2 | 1/0 |
| Form | TimePanel | N | time_panel(8) | size, viewport_height, item_height, column_width, font_size | 0 | 0/0 |
| Form | Rate | N | rate(2) | color, void_color, size, star_size, gap | 1 | 1/1 |
| Form | Transfer | N | transfer(10) | - | 9 | 2/2 |
| Form | TreeSelect | N | tree_select(7) | size | 2 | 1/0 |
| Form | Form | N | N | label_width, spacing, padding | 6 | 0/0 |
| Form | FormItem | N | N | label_width | 6 | 0/0 |
| Form | FormList | N | N | - | 2 | 0/0 |
| Display | Button | Y | control(7) | type, size, variant, shape, padding_x, font_size, height, border_radius, color | 1 | 2/2 |
| Display | Text | N | text(1) | type, size, font_size, max_width, color, line_height | 0 | 0/1 |
| Display | Descriptions | N | descriptions(9) | size | 6 | 1/0 |
| Display | Divider | N | divider(9) | variant, size, line_width, title_padding, color | 5 | 0/0 |
| Display | Empty | N | empty(2) | - | 7 | 0/0 |
| Display | Progress | N | progress(4) | type, stroke_color, rail_color, size, stroke_width, bar_height, circle_size, font_size | 1 | 0/3 |
| Display | Statistic | N | statistic(3) | value_color, value_font_size | 2 | 0/0 |
| Display | StatisticCountdown | N | N | - | 2 | 0/0 |
| Display | Image | N | N | width, height, radius, placeholder_color | 4 | 1/0 |
| Display | PreviewGroup | N | N | width, height, spacing | 4 | 1/0 |
| Display | Tag | Y | tag(5) | color, variant, size, font_size, padding_x, height, close_size | 4 | 2/2 |
| Display | CheckableTag | N | N | - | 4 | 2/2 |
| Display | Badge | N | badge(4) | color, font_size | 4 | 0/2 |
| Display | Avatar | N | avatar(1) | color, text_color, shape, size, font_size | 7 | 0/1 |
| Display | Card | N | card(9) | variant, padding, header_padding, border_radius | 5 | 2/0 |
| Display | Collapse | N | collapse(6) | - | 5 | 1/1 |
| Display | Table | N | table(27) | background_color, border_radius, row_height, header_height, default_column_width, size, indent_size | 46 | 10/5 |
| Display | Timeline | N | timeline(7) | - | 12 | 0/3 |
| Display | Tree | N | tree(7) | - | 4 | 1/1 |
| Display | Upload | N | upload(10) | - | 4 | 1/2 |
| Display | Carousel | N | carousel(5) | - | 0 | 1/0 |
| Display | Icon | N | icon(1) | size, color | 1 | 1/2 |
| Display | Svg | N | N | color | 0 | 0/0 |
| Display | AnimatedProps | N | N | - | 0 | 0/0 |
| Navigation | ContextMenu | N | context_menu(7) | - | 3 | 0/0 |
| Navigation | Dropdown | N | dropdown(1) | menu_width | 2 | 0/0 |
| Navigation | Menu | N | menu(15) | collapsed_width | 7 | 0/4 |
| Navigation | Breadcrumb | N | breadcrumb(2) | - | 2 | 0/0 |
| Navigation | Tabs | N | tabs(10) | color, size, tab_height, font_size, indicator_height, type | 5 | 2/1 |
| Navigation | Steps | N | steps(13) | - | 8 | 0/6 |
| Navigation | Pagination | N | pagination(10) | size, btn_size, gap, font_size | 2 | 1/5 |
| Feedback | Message | N | message(1) | spacing | 21 | 0/0 |
| Feedback | Spin | N | N | color, line_width, size | 3 | 0/1 |
| Feedback | SimpleLoading | N | N | color, size | 0 | 0/0 |
| Feedback | DotLoading | N | N | color, size | 0 | 0/0 |
| Feedback | Modal | N | modal(7) | type, panel_width, ok_type | 5 | 0/0 |
| Feedback | ModalMask | N | N | mask_color | 0 | 0/0 |
| Feedback | Tooltip | N | tooltip(3) | color, text_color, font_size | 2 | 0/2 |
| Feedback | Popover | N | popover(6) | width | 9 | 0/2 |
| Feedback | Popconfirm | N | popconfirm(9) | ok_type | 5 | 0/2 |
| Feedback | Drawer | N | drawer(8) | size | 3 | 1/1 |
| Feedback | Notification | N | notification(11) | item_gap | 8 | 0/2 |
| Feedback | PerformanceOverlay | N | perf_overlay(11) | - | 10 | 1/4 |
| Feedback | Alert | Y | alert(2) | type, color | 14 | 0/0 |
| Feedback | Console | N | console(5) | font_size, bg_color, border_color, border_width, border_radius, padding_x, padding_y, line_spacing | 5 | 3/3 |
| Feedback | Fullscreen | N | N | background_color | 1 | 0/0 |
| Feedback | Result | Y | result(7) | - | 0 | 0/0 |
| Feedback | Skeleton | N | skeleton(5) | - | 1 | 0/0 |
| Chart | Chart | N | chart(18) | type, colors, line_width, bar_radius, inner_radius_ratio, grid_color, background_color | 7 | 1/0 |
| Effects | Opacity | N | N | opacity | 0 | 0/0 |
| Effects | Transform | N | N | dx, dy, rotation, scale_x, scale_y, origin_x, origin_y | 0 | 0/0 |
| Effects | ClipRect | N | N | reveal | 0 | 0/0 |
| Effects | Visible | N | N | when（行为） | 0 | 0/0 |
| Effects | Disabled | N | N | mask_color | 1 | 0/0 |
| Effects | Shadow | N | N | color, blur_radius, radius | 0 | 0/0 |
| Effects | Border | N | N | color, border_width, radius | 1 | 0/0 |
| Effects | Background | N | N | color, radius, border_color, border_width | 1 | 0/0 |
| Effects | ClipPath | N | N | path | 0 | 0/0 |

**别名/子组件说明**：CheckboxGroup / RadioGroup / RadioButton 复用 Checkbox/Radio 的 metrics/颜色；CheckableTag 复用 Tag；Spin 复用 Loading；StatisticCountdown 复用 Statistic；RangePicker 复用 DatePicker 的 picker metrics；PreviewGroup 复用 Image；ModalMask 是 Modal 的一部分。它们没有独立覆盖目标，文档也未明确“应写哪个父名”。

> `实例样式参数` 列只列常见视觉/布局字段，**不穷举**行为/回调/内容参数；例如 Text 的 `strong` / `bold` / `italic`、Button 的 `danger` / `block`、Table 的 `stripe` / `bordered` / `row_classes`、Menu 的 `inline_indent` 等未全部展开。颜色/尺寸/圆角的覆盖判断以 `颜色schema`、`metrics schema` 和 §4 为准。

---

## 六、缺口优先级

### P0（高影响、低/中成本）

1. **修多 schema 组件的校验映射 + 消费归属**：
   - Button（control+button）应允许 `loading_gap` / `loading_icon_size`；
   - Segmented / TreeSelect / Console / Skeleton 的 `control_metrics()` 应传自己的 `component=`，否则只有 `Control` 覆盖生效；
   - 校验器应按组件实际消费的 schema 取并集。
2. **扩颜色 schema**：优先 Card、Input、Table、Menu、Tabs、Modal、Drawer、Message、Notification。
3. **补 AntD 对齐 token**：`line_width` / `line_width_bold` / `font_weight_strong`，替换 1/2 与 600 字面量。
4. **修 `notification.padding_right`**：删除或让组件真正读取（当前只有 `group_right` 生效）。
5. **明确别名覆盖目标**：RangePicker→DatePicker、Spin→Loading、CheckableTag→Tag、StatisticCountdown→Statistic；错误信息里给出“应写哪个名字”。

### P1（覆盖深度）

6. **把组件内部高频 Alias 直读迁到 schema key**（按需，不要全量）：Message、Notification、Steps、Timeline、Menu、Table、Card、Chart 的字号/圆角/间距。
7. **补 missing schema**：Form/FormItem/FormList、Image/PreviewGroup、Fullscreen。
8. **给复杂组件补常用实例参数**：Menu、Tree、Upload、Transfer、Steps、Timeline、Notification 至少补 `font_size` / `border_radius` / `color`（按组件语义裁剪）。
9. **修主题快照**：Button 的 icon/loading gaps、Calendar 的几何、TimePanel 的 item/column/viewport。
10. **统一 raw style 入口**：Table `cell_style` / `row_classes` / `row_series_number.style` 至少接受语义色名或 token 引用；否则明确标注“raw value only / 不随主题”。

### P2（验证与治理）

11. **补测试**：17 个不接受的名字、多 schema 别名、raw style、快照刷新；`button` schema 3 个 key 的覆盖策略。
12. **运行时探针**：确认每个 schema key 是否真的被目标组件读取（静态只能发现“从未被引用”的死 key）。
13. **antd parity 矩阵**：如果目标是对齐 antd，逐组件列 token 差距。
14. **动效/透明度/几何**：Carousel、Skeleton、Scrollbar、AnimatedProps、SimpleLoading 的时长/透明度字面量收口。

---

> 分阶段实施计划（Phase 0–3、试点 token 清单；实例级 `tokens=` 已移出计划）见 [PLAN_component_token_system.md](PLAN_component_token_system.md)。

## 七、对 `tokens=` / `style` API 的含义

- **映射 Component schema**：只有 392 个 metrics key + 4 个颜色矩阵；字号/圆角/颜色大多不在内，用户会频繁遇到“这个 key 不支持”。
- **映射 Alias token**：覆盖面更广，但它是全局语义，不是组件级；且字重/边框宽度仍无 token。
- **raw style 入口已经存在**（Table/Descriptions 等），如果再引入一套 `tokens=`，会出现“三套入口”：typed params、raw style、tokens。
- **结论**：当前不适合做“通用 style/tokens”。若要做，先把 P0/P1 补齐，并把 `tokens` 限定为“已存在的组件 metric key 的实例覆盖”，不要承诺全量视觉覆盖。

---

## 八、未审计 / 无法静态证明

- **半死 key**：静态字符串扫描只能发现“从未被引用”的 1 个 key；无法发现“只在某个分支/尺寸/状态下读取”的 key，需要运行时探针。
- **组件读取层**：`test_metrics_component_overrides_all_keys.py` 证明的是 `_table` 合并层（389/392 key），不是组件 render 真的使用该 key。
- **全量动态主题切换**：没有对 100 个组件逐个做 light↔dark / compact / 自定义 seeds 的绘制快照。
- **透明度 / 图标尺寸 / 几何比例 / 行高 / 动效**：只做了抽样，未逐组件量化。
- **Dead Alias token**：语义 map token 通过 `getattr` 动态拼接，静态扫描会误报，未做运行时探针。
- **antd parity**：未逐 token 对齐。
- **视觉回归**：未做真实后端截图比对。

---

## 九、复现方式

```powershell
# schema / 组件名
.\.venv\Scripts\python.exe -c "import tiny_gui.ui._metrics as m; print(len(m._SCHEMA_KEYS), sum(len(v) for v in m._SCHEMA_KEYS.values()), len(m.COMPONENT_METRICS_SCHEMA))"

# 字面量扫描（AST 去 docstring 后统计）
# 规则：border_width=<非0>、Font(weight=400/600/700)、radius/padding/spacing=<非0>、#RRGGBB、Color(<数字>)

# validator 实测
.\.venv\Scripts\python.exe -c "from tiny_gui.ui._component_overrides import validate_component_overrides as v; v({'Button': {'loading_gap': 4}})"
```

> 本文的数字来自 2026-12-04 工作树；修改 schema / 组件后请重新跑扫描。
