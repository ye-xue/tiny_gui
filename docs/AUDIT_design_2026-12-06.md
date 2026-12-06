# 组件视觉设计合规复核（GUIDE_design v1.3）

> 复核日期：2026-12-06 ｜ 代码基线：`81a840af`（工作区干净）｜ 性质：**只读静态审计**，未修改任何源码
> **执行状态（2026-12-06）**：§二 的 7 条 P1 与 §三 的全部 P2 均已修复并带回归测试，见文末 §八 / §九；本文其余部分保留审计时快照。
> 依据：[`GUIDE_design.md`](GUIDE_design.md) §2/§3/§4/§5/§7/§8、[`AGENTS.md`](../AGENTS.md) §6/§18
> 覆盖：自研视觉组件（Chart / Console / PerformanceOverlay / Loading / ModalMask / Fullscreen / Icon / Svg）、视觉原语（Effects / Layouts / ControlFlow / AnimatedProps）、antd 对应核心组件（Button / Tag / Card / Input / Select / Modal / Table / Alert / Tabs / Menu / Pagination / Steps / Timeline / Progress / Notification / Picker 家族）、以及主题/令牌基础设施。
> 验证：`tests/headless/test_design_matrix.py` 220 passed（四主题 × 组件状态 + hover/focus smoke）；未做真机像素级截图走查。

---

## 一、结论摘要

**整体判断：令牌纪律、焦点环基础设施、空/加载/错误三态、浮层阴影与紧凑档已大面积落地；当前剩余问题集中在 7 个 P1（空态、响应式、命中区、焦点可见性）和一组 P2（字号/数字、compact、表面与状态一致性）。**

- 全仓渲染期硬编码颜色 0 处；组件内部 700 字重仅剩 `Text.bold` 与 Console 用户显式 `bold`，符合 §2.2 例外。
- GUIDE_design §7 中标注「已修复」的条目经代码核对**没有发现假修复**；但 §4 的「现状锚点」大面积停留在 2026-11-30 快照，§7 内部还有 1 处自相矛盾（Chart 语义色）。
- 本轮未发现 P0；P1 集中在 Console 空态、Chart 响应式、Tabs 溢出、Button/Select 命中区、Cascader/TreeSelect/RangePicker 焦点可见性。

---

## 二、P1 未达标项（7 条，已全部修复）

| # | 组件 | 问题 | 证据 | 规范 |
|:--|:---|:---|:---|:---|
| P1-1 | Console | 空日志没有空态：`render` 在无行时只画底色/边框，无「暂无日志 + 说明」 | [console.py:1948-1992](src/tiny_gui/ui/feedback/console.py#L1948-L1992)（空行时直接不绘制内容） | §3.4 / §4.2 P1 |
| P1-2 | Chart | 固定 400×250，无 280×200 最小尺寸；窄宽不隐藏图例、不抽稀刻度；图例总宽超容器时 `start_x` 为负，轴标签逐项绘制 | [chart.py:52-53](src/tiny_gui/ui/chart/chart.py#L52-L53)、[chart.py:957-978](src/tiny_gui/ui/chart/chart.py#L957-L978)、[chart.py:1069-1077](src/tiny_gui/ui/chart/chart.py#L1069-L1077)、[chart.py:2083-2090](src/tiny_gui/ui/chart/chart.py#L2083-L2090) | §3.6 / §4.1 P1 |
| P1-3 | Tabs | 窄宽时标题等分兜底，但文字仍按自然宽绘制、不裁剪/省略，长标签会压到相邻标签 | [tabs.py:581-595](src/tiny_gui/ui/navigation/tabs.py#L581-L595)（等分）、[tabs.py:264-286](src/tiny_gui/ui/navigation/tabs.py#L264-L286)（自然宽 `draw_text`） | §3.4 / §3.6 |
| P1-4 | Button | `text` / `link` 变体高度 = 字号 14 + padding_y 4 = 18，命中无外扩，低于 24 | [button.py:605-607](src/tiny_gui/ui/display/button.py#L605-L607)、[button.py:265-269](src/tiny_gui/ui/display/button.py#L265-L269) | §3.3 / §5#20 |
| P1-5 | Select | 清空图标 14+2×2=18；多选 chip 关闭 10+3×2=16，均低于 24 | [select.py:1939-1943](src/tiny_gui/ui/form/select.py#L1939-L1943)、[select.py:119-125](src/tiny_gui/ui/form/select.py#L119-L125)、[select.py:92](src/tiny_gui/ui/form/select.py#L92) | §3.3 / §5#20 |
| P1-6 | Cascader / TreeSelect | 已注册 FocusManager 且有键盘导航，但 `render` 只画表面/边框，没有焦点环或焦点边框；键盘焦点完全不可见 | [cascader.py:1416-1428](src/tiny_gui/ui/form/cascader.py#L1416-L1428)、[cascader.py:1520-1526](src/tiny_gui/ui/form/cascader.py#L1520-L1526)、[cascader.py:1576](src/tiny_gui/ui/form/cascader.py#L1576)；[tree_select.py:902-914](src/tiny_gui/ui/form/tree_select.py#L902-L914)、[tree_select.py:1016-1022](src/tiny_gui/ui/form/tree_select.py#L1016-L1022)、[tree_select.py:1071](src/tiny_gui/ui/form/tree_select.py#L1071) | §3.2 / §3.8 |
| P1-7 | RangePicker | 未在 `on_mount` 注册 FocusManager（Tab 不可达），也没有焦点环；键盘只处理 Esc | [range_picker.py:332](src/tiny_gui/ui/form/range_picker.py#L332)（仅 KEY_DOWN→Esc）、[range_picker.py:753](src/tiny_gui/ui/form/range_picker.py#L753)（打开面板时 `request_focus`）；全文无 `paint_focus_ring` / `register_focusable` | §3.2 / §3.8 |

> 说明：P1-3 在宽松宽度下不触发；P1-4/P1-5 是命中区而非视觉尺寸；P1-6/P1-7 是键盘可达性问题，视觉上仅影响焦点态。

---

## 三、P2 未达标项（审计时快照；2026-12-06 已全部修复，见 §九）

### 3.1 字号 / 数字

| 组件 | 问题 | 证据 | 规范 |
|:---|:---|:---|:---|
| Chart | 轴标签使用 `axis_font_size = font_size_xs = 10`，规范要求 12 | [_metrics.py:1029](src/tiny_gui/ui/_metrics.py#L1029)、[theme.py:348](src/tiny_gui/theme/theme.py#L348)；[chart.py:2060](src/tiny_gui/ui/chart/chart.py#L2060) | §2.2 / §4.1 |
| Timeline | 时间戳使用 `time_font_size = font_size_xs = 10`；时间戳属普通辅助信息，非 HUD/角标 | [_metrics.py:1094](src/tiny_gui/ui/_metrics.py#L1094)、[timeline.py:148-151](src/tiny_gui/ui/display/timeline.py#L148-L151)、[timeline.py:189-192](src/tiny_gui/ui/display/timeline.py#L189-L192) | §2.2 |
| Table | 编辑校验错误 10px；图片占位文案 10px | [_metrics.py:2109](src/tiny_gui/ui/_metrics.py#L2109)、[edit_mixin.py:468](src/tiny_gui/ui/display/virtual_table/interaction/edit_mixin.py#L468)；[_metrics.py:2003](src/tiny_gui/ui/_metrics.py#L2003)、[cells_mixin.py:661](src/tiny_gui/ui/display/virtual_table/render/cells_mixin.py#L661) | §2.2 |
| Progress | 环形/仪表盘信息字号 `max(10, size // 5)`，大档 160 时得到 32，超过 24 上限且不属于字阶 token | [progress.py:462](src/tiny_gui/ui/display/progress.py#L462)、[progress.py:496](src/tiny_gui/ui/display/progress.py#L496) | §2.2 |
| Loading | `Spin.tip` 使用 `font_size_base=14`，规范写 12/400 + `line_height_sm` 20；服务视图固定 32，超出组件档 16/20/24 | [loading.py:240](src/tiny_gui/ui/feedback/loading.py#L240)；[_metrics.py:1516](src/tiny_gui/ui/_metrics.py#L1516) | §4.4 |
| Table / Statistic / Chart / PerfOverlay | 全仓 `Font` 无 tabular/numeric feature，数字非等宽；设计要求 tabular-nums | [core/graphics.py:407-435](src/tiny_gui/core/graphics.py#L407-L435) | §2.2 / §3.5 |
| PerfOverlay | 指标标签与值统一 10px；§4.3 写「指标标签 12/400」，但 §2.2 又允许密集 HUD 用 10，规范内部冲突 | [perf_overlay.py:542](src/tiny_gui/ui/feedback/perf_overlay.py#L542)、[perf_overlay.py:693-702](src/tiny_gui/ui/feedback/perf_overlay.py#L693-L702) | §2.2 / §4.3 |

### 3.2 命中区 / 焦点

| 组件 | 问题 | 证据 | 规范 |
|:---|:---|:---|:---|
| Scrollbar | 滑块/轨道命中即 8px 视觉矩形，无外扩；Console 内仅外扩到 12 | [scrollbar.py:472-479](src/tiny_gui/ui/layouts/scrollbar.py#L472-L479)；[console.py:44](src/tiny_gui/ui/feedback/console.py#L44)、[console.py:853-882](src/tiny_gui/ui/feedback/console.py#L853-L882) | §3.3 / §4.9 |
| Tag | checkable Tag 整件高 22（中档），未外扩；仅关闭钮扩到 24 | [_metrics.py:670](src/tiny_gui/ui/_metrics.py#L670)、[tag.py:335-340](src/tiny_gui/ui/display/tag.py#L335-L340) | §3.3 |
| Card | 绑定 `on_click` 时可点击，但没有 FocusableMixin/Enter/Space，键盘不可达 | [card.py:493-495](src/tiny_gui/ui/display/card.py#L493-L495) | §3.8 |
| Tabs / Menu / Alert / Steps / Pagination / Breadcrumb / Notification | 焦点环只画 2px 10% 外环，未传 `border_width` 叠 1px primary 边框；Button/Tag/Table/Input/Console 已双通道 | [tabs.py:781-785](src/tiny_gui/ui/navigation/tabs.py#L781-L785)、[menu.py:716-720](src/tiny_gui/ui/navigation/menu.py#L716-L720)、[alert.py:193-197](src/tiny_gui/ui/feedback/alert.py#L193-L197)、[steps.py:234-238](src/tiny_gui/ui/navigation/steps.py#L234-L238)、[pagination.py:408-412](src/tiny_gui/ui/navigation/pagination.py#L408-L412)、[breadcrumb.py:101-105](src/tiny_gui/ui/navigation/breadcrumb.py#L101-L105)、[notification.py:608-612](src/tiny_gui/ui/feedback/notification.py#L608-L612) | §3.2 |
| Button | `text` 变体 hover 底色用 `fill_tertiary`（4%），§3.2 约定普通可点击件用 `fill_secondary`（6%） | [_component_tokens.py:361](src/tiny_gui/ui/_component_tokens.py#L361) | §3.2 |

### 3.3 空态 / 状态

| 组件 | 问题 | 证据 | 规范 |
|:---|:---|:---|:---|
| Select | 默认空态只有「暂无数据」一句，无「下一步」；无搜索匹配时只有单行「无匹配结果」；无 loading 态 | [select.py:1590-1596](src/tiny_gui/ui/form/select.py#L1590-L1596)、[select.py:504-512](src/tiny_gui/ui/form/select.py#L504-L512)；全文无 loading 实现 | §3.4 / §3.2 |
| Empty | `Empty()` 默认仍只有「暂无数据」，未给原因/下一步；数据组件大多自行补 details，但组件默认口径与 §3.4 不一致 | [empty.py:70](src/tiny_gui/ui/display/empty.py#L70)、[_empty_state.py:33](src/tiny_gui/ui/_empty_state.py#L33) | §3.4 |
| Steps | 无 error 状态（`StepItem` 只有 title/content/icon，状态仅 finished/active/waiting）；antd Steps 支持 `status="error"` | [steps.py:20-27](src/tiny_gui/ui/navigation/steps.py#L20-L27)、[steps.py:244-248](src/tiny_gui/ui/navigation/steps.py#L244-L248) | §3.2 / antd 对照 |
| Pagination | 激活项只有 primary 文字 + 600，边框仍为 `border_secondary`，未转 primary；与 §3.2 selected 的「primary 文字/边框」不一致 | [pagination.py:922-923](src/tiny_gui/ui/navigation/pagination.py#L922-L923) | §3.2 |
| PerfOverlay | FPS 无样本时显示 `--`，但 FRAME/CPU/P95 等明细仍显示 `0.0 ms`；compact 未缩 `close_size`（仍 12） | [perf_overlay.py:594](src/tiny_gui/ui/feedback/perf_overlay.py#L594)、[perf_overlay.py:665-689](src/tiny_gui/ui/feedback/perf_overlay.py#L665-L689)；[_metrics.py:2188-2198](src/tiny_gui/ui/_metrics.py#L2188-L2198) | §4.3 |
| Chart | 挖空表面固定读 Chart token `background=bg_layout`，未随实际父表面（bg_container/bg_elevated）自适应；`show_values=True` 时逐点绘制，无碰撞抽稀 | [chart.py:516-525](src/tiny_gui/ui/chart/chart.py#L516-L525)、[chart.py:1187-1196](src/tiny_gui/ui/chart/chart.py#L1187-L1196) | §4.1 P2 |

### 3.4 表面 / 网格 / compact

| 组件 | 问题 | 证据 | 规范 |
|:---|:---|:---|:---|
| Table | 默认 `background_color=None` 不画容器底；`bordered=True` 时外框是直角矩形，与显式背景的 8 圆角不一致 | [render_mixin.py:1389-1395](src/tiny_gui/ui/display/virtual_table/render/render_mixin.py#L1389-L1395)、[render_mixin.py:2364-2369](src/tiny_gui/ui/display/virtual_table/render/render_mixin.py#L2364-L2369) | §2.4 / §5#9 |
| Notification | padding 13/14/15/26 不在 4px 网格，且无 compact 档 | [_metrics.py:1684-1692](src/tiny_gui/ui/_metrics.py#L1684-L1692) | §2.3 / §2.7 |
| Steps / Alert（compact） | Steps 标题/描述/竖向 gap 为 6/10；Alert compact padding 6/10，10 不在 4px 网格 | [_metrics.py:1109](src/tiny_gui/ui/_metrics.py#L1109)、[_metrics.py:1112](src/tiny_gui/ui/_metrics.py#L1112)、[_metrics.py:2292](src/tiny_gui/ui/_metrics.py#L2292) | §2.3 / §2.7 |
| Wrap | `spacing/run_spacing` 默认都是 0，只设 `spacing` 时行距仍为 0；规范要求行间距 ≥ 主轴间距 | [wrap.py:41-42](src/tiny_gui/ui/layouts/wrap.py#L41-L42) | §4.9 |
| Table / ListView / Upload / Timeline / Notification / Picker | `_apply_compact_tables` 未覆盖这些 schema：Table/ListView 行高仍 40、Upload 28、Timeline 50、Notification 13/14/26、Picker 面板/内边距不变，字号已缩 | [_metrics.py:2148-2477](src/tiny_gui/ui/_metrics.py#L2148-L2477)（无对应表项） | §2.7 |
| ScrollView | 具有 `disabled` 属性，但滚轮 handler 不判 disabled、内部 Scrollbar 也未传 disabled；同族 Scrollbar/ListView/GridView 已闸门 | [scroll_view.py:486-510](src/tiny_gui/ui/layouts/scroll_view.py#L486-L510)、[scroll_view.py:309-314](src/tiny_gui/ui/layouts/scroll_view.py#L309-L314) | §7 / AGENTS §6 |
| Table | 数值列不自动千分位/精度（`format_value` 直接 `str(value)`），与 Chart/Statistic 的数字口径不一致 | [column.py:116-121](src/tiny_gui/ui/display/virtual_table/column.py#L116-L121) | §3.5 |
| Fullscreen / ModalMask | §4.6 建议内容最大宽度（如 960）未落地；§4.5 建议 `spacing_lg` 安全边距未落地 | [fullscreen.py:366-372](src/tiny_gui/ui/feedback/fullscreen.py#L366-L372)；[_modal_surface.py:61-68](src/tiny_gui/ui/feedback/_modal_surface.py#L61-L68) | §4.5 / §4.6 P2 |

### 3.5 布局口径（需先确认规则归属）

| 组件 | 问题 | 说明 |
|:---|:---|:---|
| Container | §4.9 要求默认 `bg_container`/`bg_layout` + 8 圆角 + `border`；代码默认 `theme.border_radius`=6、bg/border=None、shadow 可选 | 2026-11-30 审计附录已把「Container 默认圆角 + 可选 shadow」列为**用户确认口径**（[AUDIT_design_2026-11-30.md:778](AUDIT_design_2026-11-30.md#L778)），因此这是**文档未同步**，不是代码回归 |
| GridView | §4.9/§2.3 要求 cell padding 16、一行最多 4 卡；代码 `cell_padding` 默认 0、列数无 4 上限（1366 宽可到 10 列） | 同属已确认口径「gutter/内边距/自动减列」，建议在文档限定「卡片场景」，代码不强制 4 列 |

---

## 四、逐组件裁决

| 组件 | 结论 | 主要剩余项 |
|:---|:---|:---|
| Chart | 部分达标 | P1-2 响应式/溢出；P2 轴字号 10、挖空表面、show_values 碰撞、薄柱/扇区命中 |
| Console | 部分达标 | P1-1 空态；P2 滚动条命中 12、默认无 tabular |
| PerformanceOverlay | 部分达标 | P2 标签 10、无样本明细 0.0、compact close_size；P1 项已全部落地 |
| Spin / SimpleLoading / DotLoading | 部分达标 | P2 tip 14 / 服务 32；reduced/off、暂停协议达标 |
| ModalMask | 达标（P2 建议） | 0.45 / 0.3s / 点击消费 / 居中 / 无自身阴影均达标；安全边距为建议项 |
| Fullscreen | 达标（P2 建议） | 可见退出 + ESC + 焦点归还已落地；内容限宽为建议项 |
| Icon / Svg | 达标 | 可点击态、命中 24、disabled、compact 尺寸均落地 |
| Effects | 达标 | Shadow 成组/radius、Background/Border 默认圆角、Disabled 压暗+继承圆角均落地 |
| Control Flow / AnimatedProps | 达标 | Show 默认不动画、0.2s opt-in、reduced/off 终值；AnimatedProps 启动期解析 motion token |
| Button | 部分达标 | P1-4 text/link 命中 18；P2 text hover 用 fill_tertiary |
| Tag | 达标（P2） | 关闭命中 24；checkable 整件高 22 未外扩 |
| Card | 达标（P2） | hover light 成组阴影；可点击 Card 无焦点/键盘 |
| Input | 达标 | padding 11/7/15、圆角 6、2px 10% 环、clear/eye 命中 24、错误双通道 |
| Select | 部分达标 | P1-5 clear/chip 命中；P2 空态单句、无 loading |
| Modal（Dialog） | 达标 | 20/24 内边距、bg_elevated + 8 圆角 + secondary 阴影、关闭命中 24 |
| Table | 部分达标 | P2 表面/外框直角、compact 行高、10px 辅助文本、数字格式化 |
| Alert | 达标（P2） | 圆角 8、标题 600、关闭命中 24；compact padding 6/10 |
| Tabs | 部分达标 | P1-3 溢出；P2 焦点环缺 1px 边框 |
| Menu | 达标（P2） | 400/600、无 500、roving focus；焦点环缺 1px 边框 |
| Pagination | 部分达标 | P2 激活项边框未转 primary；焦点环缺 1px 边框 |
| Steps | 部分达标 | P2 无 error 状态、gap 6/10、焦点环缺 1px 边框 |
| Timeline | 部分达标 | P2 时间戳 10、无 compact 表 |
| Progress | 部分达标 | P2 环形信息 32px 超上限 |
| Notification | 部分达标 | P2 padding 13/14/15/26、无 compact |
| Layouts（Container/GridView/Wrap/ScrollView/Scrollbar） | 部分达标 | Container/GridView 为文档口径冲突；Wrap 行距默认 0；ScrollView disabled；Scrollbar 命中 8 |
| Cascader / TreeSelect / RangePicker | 部分达标 | P1-6/P1-7 焦点不可见/不可达 |

---

## 五、GUIDE_design 文档漂移（需同步修订）

> 以下不是代码回归，而是规范 §4「现状锚点」/§7 与当前代码不一致；建议在下一版 GUIDE_design 中更新，避免后续评审按旧快照误判。

| 文档位置 | 文档说法 | 代码现状 |
|:---|:---|:---|
| §2.1:139、§4.1:501、§7:911 | Chart 默认系列色仍取语义色（error 红等） | 已走 `chart_colors` 分类色，语义色只给阈值/告警（[chart.py:507-514](src/tiny_gui/ui/chart/chart.py#L507-L514)）；§7:911 与 §7:930 自相矛盾 |
| §4.1:499 | Chart 轴标签 12 | 实际 10（[_metrics.py:1029](src/tiny_gui/ui/_metrics.py#L1029)） |
| §4.1:508-513 | disabled 未参与悬停/命中、无 compact 度量表 | disabled 闸门（[chart.py:94-113](src/tiny_gui/ui/chart/chart.py#L94-L113)）、compact 表（[_metrics.py:2386-2401](src/tiny_gui/ui/_metrics.py#L2386-L2401)）已落地 |
| §4.2:546-551 | Console 圆角 6、padding 6/4、无焦点提示、disabled 未闸门 | 圆角 8、padding 8/4、焦点环、disabled 闸门均已落地（[console.py:1056-1061](src/tiny_gui/ui/feedback/console.py#L1056-L1061)、[_metrics.py:1580-1583](src/tiny_gui/ui/_metrics.py#L1580-L1583)） |
| §4.3:585-593 | PerfOverlay padding 10、radius 6、shadow 4/16、close 命中 20、compact 只缩宽 | padding 12、radius 8、secondary 6/16、命中 24、compact 主尺寸已缩（[_metrics.py:1669](src/tiny_gui/ui/_metrics.py#L1669)、[perf_overlay.py:396-412](src/tiny_gui/ui/feedback/perf_overlay.py#L396-L412)） |
| §4.4:624-629 | Loading 默认 `overlay_opacity=0.5`、`should_animate()` | 默认 `None`（bg_mask 0.45），使用 `should_animate_status()`（[loading.py:122-138](src/tiny_gui/ui/feedback/loading.py#L122-L138)、[_loading_base.py:184](src/tiny_gui/ui/feedback/_loading_base.py#L184)） |
| §4.6:684 | `fullscreen.py:69` 指向背景 | 行号已漂移，实际在 [fullscreen.py:305-310](src/tiny_gui/ui/feedback/fullscreen.py#L305-L310) |
| §4.7:710-714 | Icon 默认 size 字面量、`_pressed` 死状态、disabled 不拦截 | 已全部修复（[icon.py:145-158](src/tiny_gui/ui/display/icon.py#L145-L158)、[icon.py:177-199](src/tiny_gui/ui/display/icon.py#L177-L199)、[icon.py:209-218](src/tiny_gui/ui/display/icon.py#L209-L218)） |
| §4.8:743-749 | Shadow 跨档、Disabled 用 fill_quaternary、Background/Border 默认 radius 0 | 已分别改为同档成组、bg_mask+继承圆角、主题 `border_radius`（[shadow.py:40-48](src/tiny_gui/ui/effects/shadow.py#L40-L48)、[disabled.py:139-166](src/tiny_gui/ui/effects/disabled.py#L139-L166)） |
| §4.9:769-770 | Container 默认 8 + bg + border | 代码默认 6 + 可选 shadow，属已确认口径（[AUDIT_design_2026-11-30.md:778](AUDIT_design_2026-11-30.md#L778)） |
| §4.9:782-785 | GridView 默认 10；Scrollbar 0.6s 线性淡出 | 已改为 12 / `motion_duration("slow")` + `motion_curve("leave")`（[_metrics.py:1546](src/tiny_gui/ui/_metrics.py#L1546)、[scrollbar.py:291-313](src/tiny_gui/ui/layouts/scrollbar.py#L291-L313)） |
| §4.9:771-772 | GridView cell padding 16、一行最多 4 卡 | 代码默认 0、无 4 列上限，属已确认口径（[grid_view.py:287-290](src/tiny_gui/ui/layouts/grid_view.py#L287-L290)、[grid_view.py:409-429](src/tiny_gui/ui/layouts/grid_view.py#L409-L429)） |
| §4.11:833-835 | AnimatedProps 默认 0.3 + EaseOutCurve、未走 motion token | 启动期解析 `motion_duration()` / `motion_curve()`（[animated_props.py:267-287](src/tiny_gui/ui/display/animated_props.py#L267-L287)） |
| §2.4:273-274 | Popover 归「小件 4」 | 实现 8（[_metrics.py:1718](src/tiny_gui/ui/_metrics.py#L1718)），与 antd `borderRadiusLG` 一致；文档应归「表面 8」 |
| §3.2:398-400 | Tabs 项属控制项，hover 应 `fill_tertiary` | antd line-tab hover 是文字色，代码与 antd 一致（[tabs.py:259-262](src/tiny_gui/ui/navigation/tabs.py#L259-L262)）；文档应加例外 |
| §2.2:191 / §4.3:575 | PerfOverlay 指标标签 12/400 | 代码统一 10（[perf_overlay.py:542](src/tiny_gui/ui/feedback/perf_overlay.py#L542)）；§2.2 又允许密集 HUD 10，需统一口径 |
| §7:922 | Console 内部 bold=600 | 代码对用户显式 `bold` 用 700（[console.py:103-107](src/tiny_gui/ui/feedback/console.py#L103-L107)），符合 §2.2 例外；措辞应改为「用户显式 bold 700」 |

---

## 六、建议修复顺序

### 第一批（P1，2026-12-06 已完成）

1. **Console 空态**：接 `_empty_state.create_empty_view`，默认文案「暂无日志」+ 一句说明，保留 title/滚动条。
2. **Chart 响应式**：`get_preferred_size` 补最小 280×200；图例总宽超容器时换行/隐藏/省略；轴标签按可用宽度抽稀；`show_values` 加简单碰撞抽稀。
3. **Tabs 溢出**：标题宽度不足时截断 + `…`（或滚动箭头），确保不压相邻标签。
4. **Button text/link、Select clear/chip close**：统一走 `_hit_area.expand_hit_rect`，视觉不变、命中扩到 ≥24。
5. **Cascader / TreeSelect / RangePicker 焦点**：接入 `FocusableMixin` 或 `paint_focus_ring`；RangePicker 在 `on_mount` 注册 FocusManager，补 Enter/Space/方向键。

### 第二批（P2，2026-12-06 已完成）

6. **字号收口**：Chart 轴 10→12；Timeline 时间戳 10→12；Table 编辑错误/图片占位 10→12；Progress 环形字号夹到 ≤24；Spin.tip 12/20；LoadingService spinner 回到 16/20/24 档。
7. **数字一致性**：为 `Font` 增加 tabular 能力（或统一等宽数字方案）；Table 提供可选的千分位/精度 formatter。
8. **状态补齐**：Select 空态加 details/extra + loading；Empty 默认补下一步文案；Steps 补 error status；Pagination 激活项边框转 primary。
9. **表面/网格**：Table 默认表面与 8 圆角外框（或文档明确 opt-in）；Notification padding 回 4px 网格；Steps gap 6/10、Alert compact 6/10 回归网格；Wrap 默认 `run_spacing ≥ spacing`。
10. **compact 补档**：Table / ListView / Upload / Timeline / Notification / Picker 补收缩表；PerfOverlay compact 同步缩 close_size。
11. **焦点环统一**：给 Tabs/Menu/Alert/Steps/Pagination/Breadcrumb/Notification 的 `paint_focus_ring` 补 `border_width=theme.line_width`，与 Button/Tag/Table/Input 一致。
12. **其他**：Button text hover `fill_tertiary → fill_secondary`；ScrollView disabled 闸门；Scrollbar/Console 滚动条命中扩到 ≥24；PerfOverlay 无样本明细显示 `--`；Chart 挖空表面支持显式 surface token。

### 文档同步（与代码修复同批）

13. 按 §五 表格更新 GUIDE_design §2.1/§2.4/§3.2/§4.1–§4.11/§7 的锚点与口径；尤其修正 §7:911 与 §7:930 的 Chart 矛盾。
14. 若 Container/GridView 的「默认表面 / 4 列上限」不是硬规则，建议在 §4.9 写清适用场景，避免与已确认口径冲突。

---

## 七、审计限制

- 本次为**只读静态审计**：未启动真实渲染后端，未做 light/dark/compact × 1366/1440/1920 的截图逐像素走查；对比度、暗色观感、窄窗重叠的最终结论仍需真机确认。
- `tests/headless/test_design_matrix.py` 只验证「能布局、能绘制、不抛异常」，不验证像素外观；P2 中的字号/间距/圆角结论来自代码与 token 静态推导。
- antd 组件级细节以本仓 `tests/theme/antd_reference_data.py` 与 GUIDE_design §9 的 6.6.8 参考为准；本轮未重新拉取 antd 源码逐条对账。

---

## 八、P1 执行记录（2026-12-06）

> 本节由修复批次补写：只记录 §二 的 7 条 P1；P2 与文档漂移见 §九。

| # | 状态 | 修复要点 | 源码 / 回归测试 |
|:--|:---|:---|:---|
| P1-1 | ✅ 已修复 | Console 无日志时在内容区居中绘制统一空态（图形 +「暂无日志」+「日志输出会显示在这里」），有日志时零额外绘制；不改变滚动条 / 焦点 / 选择 | [`console.py`](../src/tiny_gui/ui/feedback/console.py) · [`test_console_empty_state.py`](../tests/ui/feedback/test_console_empty_state.py) |
| P1-2 | ✅ 已修复 | `Chart.MIN_WIDTH/MIN_HEIGHT` = 280×200；窄 / 矮画布隐藏图例并回收行高；图例总宽溢出时逐项省略 `…`（`start_x` 不为负）；轴标签按可用宽高贪心抽稀；`show_values` 数值标签碰撞抽稀 | [`chart.py`](../src/tiny_gui/ui/chart/chart.py) · [`test_chart_responsive.py`](../tests/ui/chart/test_chart_responsive.py) |
| P1-3 | ✅ 已修复 | Tabs 标题按实际可用宽度（扣除关闭槽 / 内边距 / 图标）二分截断 + `…`，绘制宽度不越界；宽松宽度下保持自然宽度 | [`tabs.py`](../src/tiny_gui/ui/navigation/tabs.py) · [`test_tabs_overflow.py`](../tests/ui/navigation/test_tabs_overflow.py) |
| P1-4 | ✅ 已修复 | Button 全变体命中矩形经 `expand_hit_rect` 扩到 ≥24×24；`text` / `link` 视觉高 18 与布局不变，solid 命中恒等 | [`button.py`](../src/tiny_gui/ui/display/button.py) · [`test_button_hit_area.py`](../tests/ui/display/test_button_hit_area.py) |
| P1-5 | ✅ 已修复 | Select clear 命中 14→≥24；多选 chip 关闭命中 10→≥24（水平钳制在本 chip 内、垂直钳制在触发器内，不侵入相邻 chip） | [`select.py`](../src/tiny_gui/ui/form/select.py) · [`test_select_hit_area.py`](../tests/ui/form/test_select_hit_area.py) |
| P1-6 | ✅ 已修复 | Cascader / TreeSelect 增加 FOCUS_IN/OUT 重绘与统一焦点环（1px 语义色边框 + 2px 10% 外环，error/warning 保留语义色），`paint_bounds` 外扩；disabled 仍由 FocusManager 拒绝聚焦 | [`cascader.py`](../src/tiny_gui/ui/form/cascader.py) · [`tree_select.py`](../src/tiny_gui/ui/form/tree_select.py) · [`test_cascader_focus.py`](../tests/ui/form/test_cascader_focus.py) · [`test_tree_select_focus.py`](../tests/ui/form/test_tree_select_focus.py) |
| P1-7 | ✅ 已修复 | RangePicker `on_mount` 注册 FocusManager（Tab 可达），焦点环 + `paint_bounds`；补 Enter/Space/ArrowDown/ArrowUp 打开面板、Esc 关闭；鼠标按下请求焦点 | [`range_picker.py`](../src/tiny_gui/ui/form/range_picker.py) · [`test_range_picker_focus.py`](../tests/ui/form/test_range_picker_focus.py) |

**质量门禁**：`uv run ruff check src tests examples`（0 错误）/ `uv run mypy src`（270 文件 0 错误）/ `uv run pytest`（**11705 passed, 82 skipped**）全绿；新增 8 个回归测试文件。
**文档同步**：`GUIDE_design.md` §4.1 / §4.2 现状锚点、§4.1 / §4.2 建议表与 §7 差距表已更新。

---

## 九、P2 执行记录（2026-12-06）

> 本节由 P2 修复批次补写：覆盖 §三 全部条目与 §六「第二批」6–14 项，另含 §3.2 的
> Card / Tag 与 §3.4 的 ModalMask / Fullscreen 建议项。文档漂移（§五）同批更新。

### 9.1 字号 / 数字（§六 6–7）

| 项 | 修复要点 | 源码 / 回归测试 |
|:---|:---|:---|
| Chart 轴字号 10 → 12 | `axis_font_size = font_size_sm`；轴标签 / `paint_bounds` / CJK 宽度同源跟随 | [`_metrics.py`](../src/tiny_gui/ui/_metrics.py) · [`test_p2_typography.py`](../tests/ui/test_p2_typography.py) |
| Timeline 时间戳 10 → 12 | `time_font_size = font_size_sm`；行高按新字号重算 | 同上 |
| Table 编辑错误 / 图片占位 10 → 12 | 两个 token 收到 `font_size_sm`；错误文案槽高跟随字号，不越出编辑行 | 同上 |
| Progress 环形信息字号 | 新增 `progress_info_font_size()`：按 `size // 5` 派生后夹到 10/12/14/16/18/24，大档 32 → 24 | [`progress.py`](../src/tiny_gui/ui/display/progress.py) · 同上 |
| Spin.tip | 12/400 + `line_height_sm` 20（宽度估算同步 12） | [`loading.py`](../src/tiny_gui/ui/feedback/loading.py) · 同上 |
| LoadingService spinner | 32 → 24；compact 28 → 20，回到 16/20/24 档 | [`_metrics.py`](../src/tiny_gui/ui/_metrics.py) · 同上 |
| PerfOverlay 标签 / 值 | 指标标签与值 12（`sm`）；10 仅保留目标 Hz / FPS 后缀；compact 同步缩 `close_size` 12 → 10 | [`perf_overlay.py`](../src/tiny_gui/ui/feedback/perf_overlay.py) · 同上 |
| Font tabular-nums | `Font(tabular=True)`（不可变 / eq / hash 全链路）+ DWrite `tnum` 字体特性（`IDWriteTypography`，整段应用，测量与绘制同源）；Chart 轴/数值、Table 正文、Console 行、PerfOverlay FPS/指标值均已接入 | [`graphics.py`](../src/tiny_gui/core/graphics.py) · [`d2d_context.py`](../src/tiny_gui/platform/windows/d2d_context.py) · 同上 |
| Table 数值 formatter | `TableColumn(thousands=, precision=)`：千分位 / 固定小数位；None / 布尔 / 非数值 / NaN 降级为 `str()` | [`column.py`](../src/tiny_gui/ui/display/virtual_table/column.py) · [`test_p2_state_and_surface.py`](../tests/ui/test_p2_state_and_surface.py) |

### 9.2 状态 / 表面 / 网格 / compact（§六 8–10）

| 项 | 修复要点 | 源码 / 回归测试 |
|:---|:---|:---|
| Select 空态 + loading | 默认空态带 `EMPTY_DETAILS`（可 `empty_details=` 覆盖）；新增 `loading` 属性：面板居中 Spin、不构建陈旧选项、高度稳定；`empty=` 仍可自定义 extra | [`select.py`](../src/tiny_gui/ui/form/select.py) · 同上 |
| Empty 默认下一步 | 新增 `EMPTY_DETAILS`「可尝试调整筛选条件，或稍后重试」，`Empty()` / `create_empty_view()` 默认带上 | [`_empty_state.py`](../src/tiny_gui/ui/_empty_state.py) · 同上 |
| Steps error | 新增 `Steps.status`（仅当前步）与 `StepItem.status`；`error` 走语义红描边 + × 图标 + 错误标题色；接受 wait/process/finish/error 并校验 | [`steps.py`](../src/tiny_gui/ui/navigation/steps.py) · 同上 |
| Pagination 激活边框 | 激活项 `border_color = primary`（与 selected「primary 文字/边框」一致） | [`pagination.py`](../src/tiny_gui/ui/navigation/pagination.py) · 同上 |
| Table 默认表面 | 默认绘制 `Table.bg`（`bg_container`）8 圆角表面；表头 / 行 / 表尾 / 空态裁剪进圆角；`bordered` 外框同圆角；显式 `background_color` / `border_radius` 仍覆盖 | [`render_mixin.py`](../src/tiny_gui/ui/display/virtual_table/render/render_mixin.py) · [`test_table_p2_surface.py`](../tests/ui/display/test_table_p2_surface.py) |
| Notification padding | 12/12/12、group 12/24、close_inset 16、desc_gap 8（全部 4px 网格）；关闭件纵向中心由 padding/icon 派生 | [`notification.py`](../src/tiny_gui/ui/feedback/notification.py) · [`_metrics.py`](../src/tiny_gui/ui/_metrics.py) · 同上 |
| Steps / Alert compact gap | Steps title_gap 6→4、vertical_text_gap 10→8；Alert compact padding 6/10→4/8 | [`_metrics.py`](../src/tiny_gui/ui/_metrics.py) · 同上 |
| Wrap 行距 | `run_spacing=None` 时跟随 `spacing`（显式 0 仍有效）；`run_spacing` 手写 property，运行期同步失效 | [`wrap.py`](../src/tiny_gui/ui/layouts/wrap.py) · 同上 |
| compact 补档 | Table/ListView 行高 32/36、28/32/40 三档；Upload 行 24、拖放区 72；Timeline min 44、间距收紧；Notification 8/16/12；Picker padding 7、面板 4；日期面板 240 / 时间面板 192。PerfOverlay close 10 | [`_metrics.py`](../src/tiny_gui/ui/_metrics.py) · 同上 |

### 9.3 焦点 / 命中 / 其他（§六 11–12）

| 项 | 修复要点 | 源码 / 回归测试 |
|:---|:---|:---|
| 焦点环统一 | Tabs / Menu / Alert / Steps / Pagination / Breadcrumb / Notification 的 `paint_focus_ring` 补 `border_width=theme.line_width`，与 Button/Tag/Table/Input/Console 双通道一致 | 各组件 · [`test_design_matrix.py`](../tests/headless/test_design_matrix.py) 覆盖 |
| Button text hover | `fill_tertiary` → `fill_secondary`（colorBgTextHover 6%），pressed 回落 `fill_tertiary` | [`_component_tokens.py`](../src/tiny_gui/ui/_component_tokens.py) · [`test_button.py`](../tests/ui/display/test_button.py) |
| ScrollView disabled | 滚轮 handler 闸门 disabled；内嵌 Scrollbar 同步 disabled（视觉仍绘制） | [`scroll_view.py`](../src/tiny_gui/ui/layouts/scroll_view.py) · 同上 |
| Scrollbar / Console 命中 ≥24 | Scrollbar `find_component_at` / 滑块 / 轨道统一外扩到 24（disabled / NEVER 放行）；Console `_SCROLLBAR_HIT_MIN_SIZE` 12 → 24；Scrollbar 鼠标按下改用外扩热区判定 | [`scrollbar.py`](../src/tiny_gui/ui/layouts/scrollbar.py) · [`console.py`](../src/tiny_gui/ui/feedback/console.py) · 同上 |
| PerfOverlay 无样本 | FPS 已 `--`；FRAME/CPU/LAYOUT/DRAW/EVENT/P95/EVT/s/JANK/DROP 同步 `--`，不再显示 `0.0 ms` | [`perf_overlay.py`](../src/tiny_gui/ui/feedback/perf_overlay.py) · 同上 |
| Chart 挖空表面 | 新增 `surface_color`（优先级 > `background_color` > `bg_layout`），Card/Modal 等表面可显式传入 | [`chart.py`](../src/tiny_gui/ui/chart/chart.py) · 同上 |
| Card 键盘可达 | `Card` 接入 `FocusableMixin`：仅可点击 Card 注册 Tab；Enter/Space 触发点击；点击请求焦点；焦点环绘制 | [`card.py`](../src/tiny_gui/ui/display/card.py) · 同上 |
| Tag checkable 命中 | checkable Tag 整件命中外扩到 ≥24 高，视觉 22 不变 | [`tag.py`](../src/tiny_gui/ui/display/tag.py) · 同上 |
| ModalMask 安全边距 | `layout_centered_panel` 预留 `spacing_lg` 24，窄窗不贴边 | [`_modal_surface.py`](../src/tiny_gui/ui/feedback/_modal_surface.py) · 现有 modal characterization |
| Fullscreen 内容限宽 | 新增 `content_max_width`（文本/表单传 960；视频/画布不传仍铺满，限宽时水平居中） | [`fullscreen.py`](../src/tiny_gui/ui/feedback/fullscreen.py) · 同上 |

### 9.4 文档同步（§六 13–14）

- `GUIDE_design.md`：§2.2 字号落地、§2.3 网格 / compact、§2.4 Table 表面、§3.2 焦点环与
  Pagination selected、§4.1–§4.9 现状锚点与建议状态、§7 差距表末六行；§4.9 补 Container /
  GridView「已确认口径」，消除与早期表述的冲突。
- 质量门禁：`uv run ruff check src tests examples`（0 错误）/ `uv run mypy src`（270 文件
  0 错误）/ `uv run pytest`（**11734 passed, 82 skipped**）全绿；新增
  [`test_p2_typography.py`](../tests/ui/test_p2_typography.py) 与
  [`test_p2_state_and_surface.py`](../tests/ui/test_p2_state_and_surface.py) 两个回归文件，
  并更新受 P2 口径影响的既有断言（字号 / 间距 / 命中 / compact / 表面）。
