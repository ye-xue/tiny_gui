# Tiny GUI 视觉设计合规审计报告（GUIDE_design v1 · antd v6.7.2）

> 审计日期：2026-11-30 ｜ 代码版本：tiny_gui 0.20.0 ｜ 审计基线 HEAD：`3573cd6a`
> 审计依据：[`docs/GUIDE_design.md`](GUIDE_design.md)（v1，审计时 972 行、当前 993 行；antd 6.7.2 基准）；技术契约对照 [`AGENTS.md`](../AGENTS.md) / [ADR 0006](adr/0006-theme-token-layers.md)
> 性质：审计阶段为**只读静态审计**，未修改 `src/` `tests/` `examples/` 任何代码；2026-12-01 起的执行改动见附录 D。规范 §7 明确「默认视觉变化需视觉确认」，实施前需确认。
> 方法：16 个域并行静态审计 + 全仓机器扫描 + P0/P1 对抗性复核。逐域证据明细（16 份域报告 + 复核报告）为本次会话中间产物，结论已全部汇总到本报告；扫描/口径/复现见 §二、§三与附录 C。
> 局限：① 未运行 GUI / 未做真机截图逐像素走查，暗色/紧凑/对比度结论均为 token 静态推导；② ant.design / GitHub raw 不可直连，antd 6.7.2 组件级细节经 jsdelivr 镜像核对（2026-12-03），其余未核对项仍标「推断」；③ `file:line` 对应审计基线 `3573cd6a`，执行提交已使其漂移；④ 本报告 §三–§九 为审计时快照，修复状态以附录 D / GUIDE_design §7 为准。

---

## 一、结论摘要

**总体判断：令牌纪律已经很好，缺的是「状态 + 字阶 + 焦点 + 命中」这四类落地。**
全仓 **0 处渲染期硬编码颜色 / 0 处 `Color.from_rgb` / 0 处渲染期 `font_size=<数字>`**；尺寸与间距基本经 `theme.*` / `_metrics.py` 收口；motion/reduced 基础设施完整且有测试。但设计规范里最“贵”的几条——**600 字重体系、focus-visible、24×24 命中、空/加载/错误三态、阴影成组、compact 换档**——在组件层大面积未落地。

| 维度 | 结果 |
|:---|:---|
| 审计覆盖 | 16 个域、198 个 UI 源码文件、约 110 个公开 `Component` 子类（含 10 个自研视觉组件、约 62 个 antd 对应组件、35 个视觉原语、基础设施轻审） |
| 发现总量（域报告原始计数，含跨域重复） | **338 条**：P0 **4** · P1 **93** · P2 **185** · P3 **56**；按主题去重归并后约 **57 项 P0/P1 主题**（20+ 处字重、30+ 个焦点缺口、20+ 处命中缺口各计 1 项） |
| P0/P1 对抗复核 | ✅ P0 4/4 全检成立；P1 抽检 **87/90（96.7%）**：84 成立、3 条表述需修正、**0 误报 / 0 降级 / 0 升格**；3 条修正已并入本报告（见 §4.2/§4.3/§四） |
| 令牌纪律 | ✅ 优：硬编码颜色 0、渲染期字号字面量 0、间距字面量仅 `show.py:68 spacing=5` 一处视觉值、平台/日志/动画设施 0 违规 |
| 字重 | ❌ 系统性偏离：组件内部强调 **700 共 18+ 处/11 文件**（应 600），全仓 600 仅 8 处；`Text.strong=True`→700 被 Card/Alert/Descriptions/Dialog 等内部标题复用，Select 选中项另走 `strong=selected`（F-SEL-05）；Menu 激活项还有 500 档 |
| 焦点/键盘 | ❌ 最大系统缺口：**无统一焦点环基础设施**（仅 Picker `_picker_base.py` 与 Input `activeShadow` 两处各自实现，Table 焦点格为 2px 实心）；**8 处** `focus_manager.register`；Button/Tag/Icon/Checkbox/Radio/Switch/Slider/Rate/Tabs/Menu/Pagination/Steps/Tree/Upload/Carousel/Select(未注册)/Transfer 等 30+ 可交互组件无焦点或不可键盘达 |
| 命中 ≥24 | ❌ 高频缺口：关闭/清空/步进/箭头/圆点/文字按钮等 **20+ 处** <24（最小 10–16） |
| 空/加载/错误 | ❌ 基础设施未接入：`Empty` 组件在 `src/` 内**零使用**；Chart / Table / Transfer / Select / TreeSelect 无空态（P0×4）；Table 无 loading/error；Input/Select/Picker 错误态多为单色通道 |
| 阴影/表面 | ❌ 偏差集中：Modal 无阴影、Drawer 无阴影且圆角 0、Popover/Popconfirm 跨档硬边、Card hover 实心偏移矩形、Effects.Shadow 跨档；Console/PerfOverlay/Chart 表面圆角 4/6 与「表面 8」不一致；选择器面板用描边而 Picker 面板用阴影（两种语言） |
| compact | ❌ 覆盖不足：`_apply_compact_tables` 仅覆盖 20 个 schema；Chart/Card/Timeline/Steps/Console/Icon/Scrollbar/Upload/Carousel/Empty/Breadcrumb/Table/Pagination/Modal/Drawer/Collapse/Picker/Notification 等无收缩档；theme 不派生 compact spacing/radius |
| 动效 | ◐ 设施好、收口不全：18 处 duration 字面量；TimePanel 0.15s/Scrollbar 0.6s Linear 未判 reduced；AnimatedProps 构造期快照 0.3+EaseOut；Carousel 0.5s/Badge 1.2s/Skeleton 1.4s/Wave 0.4s 属组件级例外（建议规范补例外条款） |
| 文档一致性 | ◐ GUIDE_design 锚点语义准确率 **98.7%**（65 处去重锚点，1 处实质漂移、3 处 docstring 锚点、1 处数值不符）；§7 实为 **22 行**（多处代理称 26 行）；AGENTS 文档索引/§0 路由原未收录本规范，**已于 2026-12-01 补齐**；AGENTS §6 与 GUIDE_design §2 的重复内容已收敛为「AGENTS 留令牌契约 + 视觉规则单向 GUIDE_design」，§2.2 的字阶档数/13 号字矛盾同批修复（见 §九-3/§九-4） |

**最严重的 6 个问题（建议本迭代修）**

1. **空态缺失 P0×4**：Chart 空数据整块空白、Table `empty_tip` 默认零绘制、Transfer 两侧空列表空白、Select/TreeSelect 空数据面板高 0/8px —— 规范 §3.4/§4.1 的「明确 + 邀请」完全没有落地，`Empty` 组件形同虚设。
2. **字重体系未落地**：18+ 处内部强调 700、`Text.strong`→700 被 5+ 组件复用、Menu 500、Divider 500；与 antd 并排会明显“更粗、更重”。
3. **焦点可见性 / 键盘可达性**：没有统一的焦点环基础设施（Picker 与 Input 各写一份）；Console 的焦点注册是运行期不可达死代码；Table 焦点是 2px 实心色块；表单选择控件（Checkbox/Radio/Switch/Slider/Rate/Transfer）完全键盘不可达。
4. **命中区 <24 普遍**：关闭/清空/步进/箭头/圆点等 20+ 处，最小 10×10（Tag 关闭、Carousel 圆点）——与规范 §3.3/§5#20 硬冲突。
5. **浮层高度缺失**：Modal/Drawer 面板无阴影、Drawer 直角；Popover/Popconfirm 用“medium 色 + 1/3px 偏移”拼出硬边色块；Card hover 阴影是实心矩形。浮层与卡片层级不可辨。
6. **compact 换档不完整**：15+ 组件无收缩档，compact 下「字号缩了、行高/padding 没缩」（Table 最典型：字号 12、行高 40）。

---

## 二、审计方法与范围

### 2.1 口径

- 组件分类按规范 §0：**antd 对应组件**（组件级细节以 antd 为准，但 §2/§3/§5/§8 必须遵守）、**自研视觉组件**（另加 §4 逐组件规范）、**视觉原语**（§2/§3）、**基础设施**（只查不破坏令牌/动效/可访问性）。
- 严重度按规范 §7 对齐：**P0** = 内容不可理解/主题失效/高频状态缺失；**P1** = 与 antd 明显不一致或可访问性不足；**P2** = 一致性/精致度；**P3** = 文档/死代码。
- 每条发现标「视觉变化 = 是/否/需视觉确认」，默认视觉变化需产品/视觉确认后实施。

### 2.2 覆盖

| 类别 | 数量 | 说明 |
|:---|---:|:---|
| antd 对应组件 | ~62 | display 3+、表格 1、表单 20、反馈/浮层 10、导航 7、布局 Splitter 2 |
| 自研视觉组件 | 10 | Chart / Console / PerformanceOverlay / Spin·SimpleLoading·DotLoading / ModalMask / Fullscreen / Icon / Svg |
| 视觉原语 | 35 | AnimatedProps、Effects 9、Layouts 19、ControlFlow 7 |
| 基础设施 | 30+ | overlay/services/router/media/shortcuts/command/window 等（轻审） |
| **合计公开类** | **~110** | `ui/__init__.py` 241 个导出符号中的 Component 子类 |

逐组件裁决见 §六（自研）、§七（antd 对应）、§八（原语/基础设施）。

### 2.3 证据与局限

- 每条发现附 `文件:行号` 与规范条款；行号由代理逐条 `read` 核对，P0 与部分 P1 由 lead/复核代理二次核对。
- 未做真机视觉走查：涉及「对比度/暗色观感/窄窗重叠/像素级对齐」的结论统一标「需视觉确认」。
- 无法访问 antd 官方站点：组件级数值（如 antd Steps 字号、Transfer 表头 token）标「推断」，不作为硬性结论。

### 2.4 对抗性复核

由独立复核代理对 16 份域报告做二次验证（P0 全检、P1 抽检 96.7%）：

| 范围 | 应检 | 实检 | 成立 | 需修正表述 | 误报 | 降级/升格 |
|:---|:--:|:--:|:--:|:--:|:--:|:--:|
| P0 | 4 | 4 | 4 | 0 | 0 | 0 |
| P1（组件类；文档/示例类另 3 条单列） | 90 | 87 | 84 | 3 | 0 | 0/0 |
| 文档类抽样 | 8 | 8 | 7 | 1 未抽检 | 0 | — |

3 条修正已并入正文：① F-DA-01 的内部 `strong=True` 调用点不含 `select.py:594`（`strong=selected` 属 F-SEL-05）；②「全仓仅 Picker 画焦点环」不准确，Input 另有 `activeShadow` 环，准确表述为「无统一焦点环基础设施」；③ Chart 空态/悬停/溢出三处证据区间有 ±1~4 行微漂，区间仍覆盖。
**定级说明**：焦点/键盘组（17 条）按 GUIDE_design §7 记为 **P1**；若按本审计协议初稿「focus 完全不可见 = P0」的口径，其中 F-C4-01、F-DA-09、F-DB-01、F-NAV-05、F-TB-06、F-SEL-02 可升格 P0——建议下一版规范统一该口径。命中 <24 组中部分与 antd 官方像素行为一致（Input clear、InputNumber stepper），需产品确认「严格 24 vs 跟随 antd」。

---

## 三、静态扫描与令牌纪律（规范 §8.2）

| # | 扫描项 | 规则 | 结果 | 判定 |
|:--|:---|:---|:---|:--|
| 1 | 硬编码颜色 `#RRGGBB` | §2.1/§5#3 | 2 处：`ui/_component_tokens.py:507`（暗色板生成入参）、`ui/_semantic_colors.py:100`（docstring） | ✅ 白名单，非渲染硬编码 |
| 2 | `Color.from_rgb*` | §2.1 | 0 | ✅ |
| 3 | `font_size=<数字>` | §2.2/§5#4 | 0（仅 2 处 docstring 示例） | ✅ |
| 4 | `Font(size=<字面量>)` | §2.2 | 0 | ✅ |
| 5 | 渲染期尺寸/间距字面量 | §5#2/#6 | 极少数：`show.py:68 spacing=5`；Chart 绘制几何、Picker 图标几何、Table 树缩进等光学常量（P2） | ◐ 基本收口 |
| 6 | 组件内部 700 字重 | §2.2/§5#5 | **18+ 处/11 文件**（见 §4.2）；600 仅 8 处 | ❌ 系统性 |
| 7 | 500 字重 | §2.2 | `menu.py:1613,1724`、`_menu_panel.py:488`、`divider.py:147-149` | ❌ |
| 8 | `duration=<字面量>` | §2.5/§3.7 | 18 处/13 文件（约 1/3 为合法零值/服务默认；其余应走 `motion_duration`） | ◐ |
| 9 | `motion_duration/motion_curve/should_animate` 使用面 | §2.5 | 27/11/17 处，覆盖 20 文件（较上一轮审计明显扩大） | ◐ |
| 10 | 统一 focus ring 绘制 | §3.2/§5#11 | **无统一实现**：`form/_picker_base.py:1023-1043`（自身有缺陷）+ `form/input.py:2457-2473`（activeShadow 环）+ `virtual_table/render_mixin.py:1453`（2px 实心不合格） | ❌ |
| 11 | `focus_manager.register(` | §3.8 | 8 处/8 文件：Text、Table 编辑、Console（死代码）、Cascader、Input、Segmented、Select、TreeSelect | ❌ |
| 12 | `Empty` 组件内部使用 | §3.4 | `src/` 内 0 处（仅 `ListView.empty` 可传） | ❌ |
| 13 | Map token 直读 | AGENTS §6 | 4 处/1 文件，且均在 resolver 层（`_component_tokens.py`）——组件层 0 违规 | ✅ |
| 14 | 三层表面 token | §2.4 | `bg_container` 50/26 文件、`bg_elevated` 16/14 文件；角色误用见 §4.5 | ◐ |
| 15 | 阴影 token | §2.4 | light 5/2、medium 11/4、secondary 18/6；跨档拼装见 §4.5 | ◐ |
| 16 | `time.time()` / `set_interval(16)` | AGENTS §8.4 | 7 处/3 文件（性能/IME/倒计时白名单）、3 处/3 文件（定时任务） | ✅ |
| 17 | 日志/print/平台依赖 | AGENTS | 0 | ✅ |

> 复现：本机无 `rg`（§8.2 建议命令不可用），等价命令见 §附录 C。

---

## 四、系统性发现（跨域去重）

### 4.1 P0 · 空/加载/错误三态缺失（4 条）

| ID | 组件 | 证据 | 现状 |
|:--|:--|:--|:--|
| F-CHART-01 | Chart | `chart.py:661-662`（折线提前 return）、`:776-778`/`:1025-1026`/`:1099-1103`/`:1200-1202`/`:1272-1273` | 无 Empty/Skeleton/Alert 任何状态分支；空数据整块空白（比规范描述「画空白坐标轴」更差） |
| F-TB-01 | Table | `table.py:93,267`（`empty_tip=None`）、`render_mixin.py:1976-1979`（None 直接 return） | 默认零绘制；空表只剩表头。antd 对等有默认 emptyText |
| F-TR-01 | Transfer | `transfer.py:409-426,504-554` | 两侧空列表只有表头/边框，无「暂无数据 + 说明/下一步」 |
| F-SEL-01 | Select / TreeSelect | `select.py:1482-1488`（空下拉高 0；「无匹配结果」仅在搜索且有词时插入 `:484-493`）；`tree_select.py:448-458`、`tree.py:611-622`（空树面板 8px） | 空数据无空态；Cascader 有单行「无数据」但无说明（◐） |

**要求**：按 §3.4「明确（说明原因）+ 邀请（下一步）」，统一接 `Empty`（可扩展 title/description/extra），组件提供 `empty`/`empty_tip` 属性；加载用 Skeleton/Spin 且保持尺寸（>2s）；错误用 Alert/Result + 重试。视觉变化=是/新增状态。

### 4.2 字重 700/500 越权（P1，跨 12 文件）

规范 §2.2：产品 UI 只出现 **400/600**；700 只保留给用户显式 `bold=True`（如 Console 日志行）。现状：
- **组件内部 700（18 处）**：`chart.py:648,1074,1246`；`avatar.py:215`；`badge.py:510`；`progress.py:444,478`；`render_mixin.py:1341,1612,1879`（Table 表头/表尾/排序序号）；`drawer.py:455`；`notification.py:508`；`popover.py:501`；`pagination.py:603,700`；`steps.py:260,336`；`tabs.py:259`。
- **`Text.strong=True`→700（`text.py:504,1041`）**，被 `card.py:333`、`descriptions.py:413`、`alert.py:312`、`dialog.py:366` 当作内部标题复用 → 越权扩散；`select.py:594` 的 `strong=selected` 是另一条路径（选中项 700，F-SEL-05）。
- **500 档**：`menu.py:1613,1724`、`_menu_panel.py:488`（Menu 全部激活路径）、`divider.py:147-149`（标题）。
- **合规**：`console.py:77,1160` 的 `line.bold` 是用户显式，符合 §2.2 例外。
**要求**：内部强调统一 600；`Text.strong` 映射 600（新增 `bold=` 才 700）；Menu/Divider 去 500。视觉变化=是（字重整体变轻），需视觉确认。

### 4.3 焦点可见性 / 键盘可达（P1，最大系统缺口）

- 没有统一的焦点环基础设施：`_picker_base.py:1023-1043` 与 `input.py:2457-2473` 各自实现（前者还有重复绘制/alpha 15≠25 缺陷，见 F-PK-01），Table 焦点格是 2px 实心 primary（`render_mixin.py:1453-1460`）。
- `focus_manager.register` 仅 8 处；Console 的注册在 `__init__` 中 `get_root_window()` 恒 None（`console.py:489-491` + `core.py:673-712`）→ **Tab 永不可达**；Text 同构。
- 无焦点注册/无键盘的组件（≥30）：Button、Tag、CheckableTag、Icon、Checkbox(+Group)、Radio(+Group/Button)、Switch、Slider、Rate、Tabs、Pagination、Steps、Breadcrumb、Tree、Upload、Carousel、Collapse、Image 预览、Transfer、Alert/Message/Notification 关闭件、Modal/Drawer 初始焦点、Popover/Popconfirm 关闭件、Select（未注册，`:1954` 只 `request_focus`）、RangePicker 触发器（无外环）等。
- 键盘协议不统一：Drawer 无 ESC；Dropdown 仅 Escape；Tabs/Steps 零键盘；Menu 仅弹层打开时可键盘导航；Picker 面板仅 Esc；Popconfirm 用 window capture，Modal 用组件监听。
**要求**：在 core/ui 提供统一 `_render_focus_ring`/focus-visible 辅助（1px primary + 2px 10% 外环，`paint_bounds` 外扩不扩大命中）；可聚焦组件在 `on_mount` 注册、实现 Enter/Space/方向键；浮层统一 ESC 与初始焦点/归还。视觉变化=是。

### 4.4 命中区 <24（P1，20+ 处）

规范 §3.3/§5#20：可点击件命中 ≥24×24，视觉与命中分离。实测缺口（视觉/命中尺寸）：

| 组件 | 位置 | 视觉→命中 |
|:--|:--|:--|
| Tag 关闭 | `tag.py:273-280` | 10→14 |
| Tabs 关闭 | `tabs.py:24-25,126-149` | 12→16 |
| Upload 删除 | `upload.py:465-477` | 16→16 |
| Carousel 圆点 | `carousel.py:263-271` | 10→10 |
| Input clear/eye | `input.py:1256-1257,1342-1354` | 14→14 |
| InputNumber stepper | `input_number.py:506-520` | 22×15 |
| Picker 清空 / Range 清空 | `_picker_base.py:274,636-644`；`range_picker.py:191-197,607-611` | 12→12 / 14→18 |
| Select clear / chip close | `select.py:1689-1705,110-122` | 14→18 / 10→16 |
| Cascader / TreeSelect clear | `cascader.py:1387-1390`；`tree_select.py:860-863` | 12→12 |
| Checkbox/Radio | `checkbox.py:592-607`、`radio.py:504-514` | 高 16–20 |
| Switch | `_metrics.py:400-404` | 高 16/22（small/medium） |
| Slider | `_metrics.py:405-408` | 高 22（small） |
| Rate | `rate.py:311-314` | 16/20 |
| Button text/link | `button.py:586-588` | 高 16/18/20 |
| Icon | `icon.py:288-292` | 16→16 |
| Alert/Message/Modal 关闭 | `alert.py:334-341`、`message.py:254-258`、`dialog.py:371-376` | 14→14 |
| Notification / Drawer 关闭 | `notification.py:240-243`、`drawer.py:313-324` | 16→16 / 20→20 |
| Tree 箭头/勾选 | `tree.py:542,557` | 宽 20 |
| PerfOverlay 关闭 | `perf_overlay.py:383-398` | 12+4×2→20 |
| Scrollbar 拖拽区 | `scrollbar.py:414-449`（`_metrics.py:929` 8） | 8 宽 |
| Chart 柱/扇形 | `chart.py:466-471,492-529` | 命中=视觉，窄柱 <24 |

**要求**：统一「视觉矩形 + 外扩 hit slack（≥24）」工具函数；至少覆盖关闭/清空/步进/圆点/文字按钮。行为变化=是。

### 4.5 表面 / 阴影 / 圆角角色（P1/P2）

| 问题 | 证据 | 规范 | 级别 |
|:--|:--|:--|:--|
| Modal 面板无阴影 | `dialog.py:445-450`（Container 无 shadow 能力） | §2.4 浮层=bg_elevated+圆角 8+次级阴影 | P1 |
| Drawer 无阴影 + 圆角 0 | `drawer.py:496-502` | 同上 | P1 |
| Popover/Popconfirm 硬边阴影 | `popover.py:464,480-483,137-138`、`popconfirm.py:310,384-385`（medium 色 + 1/3px 偏移，无 blur） | 阴影成组取档 | P1 |
| Card hover 阴影=实心偏移矩形（无模糊），且取 medium | `card.py:474-488,455-460` | 卡片 hover 用 light 组 | P1 |
| Effects.Shadow 跨档 | `shadow.py:69-92`（medium color + light blur/offset） | §2.4/§7 行 | P2（规范已列） |
| 浮层表面圆角 4/6 ≠ 表面 8 | Chart 背景 4（`chart.py:555-561`+`_metrics.py:622`）；Console 6（`console.py:539-544`）；PerfOverlay 6（`perf_overlay.py:494`）；Select/Cascader/TreeSelect 面板 4（`select.py` 等）；RangePicker 触发器 4 | §2.4 | P1/P2 |
| 面板「描边 vs 阴影」两种语言 | Select/Cascader/TreeSelect/Menu/Dropdown 仅描边无阴影（Menu 注释称性能取舍）；Picker/Tooltip 有阴影 | §2.4 浮层用阴影 | P2（需统一决策） |
| 表面 token 角色耦合 | Chart 环心/描边用 `bg_container`（`chart.py:735,1093,1172`）；Table 表尾/进度用 `bg_layout` | §2.4 三层表面 | P1/P2 |

### 4.6 compact 换档覆盖（P2，15+ 组件）

`_metrics.py:1247-1386::_apply_compact_tables` 仅覆盖 20 个 schema。无收缩档：**Chart、Card、Timeline、Steps、Console、Icon（无 schema）、Scrollbar、Upload、Carousel、Empty、Breadcrumb（无 schema）、Table、Pagination、Modal/Drawer、Collapse、Picker/DatePanel/TimePanel、Notification**；部分档：Tree（仅 indent）、Menu（仅 item_height）、Tabs（仅 tab_height）、Select（仅 item_height）、Checkbox/Radio/Switch（字号跟 token）。另外 `theme.py:317-336` 不派生 compact spacing/radius → Card padding 等不缩。
**要求**：按 antd compactAlgorithm 的 size map 补全；`theme` 增 compact spacing/radius 派生或明确「只缩字号/高度」的例外清单。视觉变化=是。

### 4.7 动效 / reduced-motion（P1/P2）

- ✅ 设施完整：`ui/motion.py`（`should_animate/motion_duration/motion_curve/MotionValue`）、`OverlayMotion`、`_presence.py` 启动期解析、reduced 落终值；Loading 三件套、Notice、Segmented、Switch/Slider/Rate/Checkbox/Radio、Form help、Menu/Tabs 等已接入并有测试。
- ❌ 未收口：`_time_panel.py:57,99-102,231-242`（0.15s 字面量、EaseOutCurve、未判 `should_animate`，reduced 仍 register）；`scrollbar.py:48-51,127-128,234-249`（0.6s LinearCurve、AUTO 淡出不判 reduced）；`animated_props.py:91,151`（构造期快照 0.3 + EaseOutCurve）；另有组件级例外未入规范：Carousel 0.5s、Badge processing 1.2s、Skeleton 1.4s、Wave 0.4s（`duration_slower` 第 4 档）。
- **要求**：字面量时长迁移到 `motion_duration()`；reduced/off 不注册；规范补「循环/装饰动画例外表」。

### 4.8 错误/加载/长文本/数字（P1/P2）

- **错误态单色通道**：Input/InputNumber（`input.py:2499-2505`）、Select/Cascader/TreeSelect（`select.py:1522-1532` 等）只改边框；无原因/建议（FormItem 可补偿 help 文本，但组件独立使用时缺失）；Table 仅单元格 `[渲染错误]`（`cells_mixin.py:62-75`）。
- **加载**：Table 无 loading 能力；Chart 无；Loading 2s 阈值仅在示例出现过一次（`demo_loading.py:445`），未在文档/默认策略固化。
- **长文本/溢出**：Chart 图例/轴标签无省略/抽稀（`chart.py:612-633,1531-1569`）；Tabs 溢出无滚动/更多按钮、压缩后文本按自然宽重叠（`tabs.py:552-566,246-259`）；Cascader 选项硬裁切、Select chip 截断无 Tooltip；Transfer/Descriptions/Tree 长文本缺省略。
- **数字**：全仓无 tabular-nums（Table/Statistic/Chart/PerfOverlay）；Chart 刻度无千分位/单位（`chart.py:1426-1427`）；Table 空值为 `""` 而非 `-`；Progress 环形信息字号 `max(10,size//5)` 产生 16/24/32（超 24 上限）。
- **字号 10px 进入正文**：Chart 轴/标签（`chart.py:1515` 等）、Steps 描述（`steps.py:260-262`）、Table 进度/排序（F-TB-15）——规范允许 10 仅密集 HUD/角标。

### 4.9 disabled 语义（P1/P2）

- ✅ `Rate` 历史 bug（禁用五星同色）**已修复**并有回归（`rate.py:328-330` + `test_rate.py:73-95`）。
- ❌ 交互闸门缺口：Chart（无 disabled）、Console（选择/复制/右键）、Icon（光标/按下）、Scrollbar/Splitter/ListView/GridView（原始 `self.on(MOUSE_*)` 不判 disabled）、Upload（完全未接）、Table（hover/光标/表级 checkbox）、Input（clear/eye 仍绘制+hover、textarea wheel）、Transfer（无视觉弱化）、Segmented（组件级 disabled 无视觉）。
- ❌ 语义色覆盖/对比：Button solid 禁用=浅语义底+白字（对比 ≈1.7:1，`_component_tokens.py:322-335`）；Checkbox/Radio 选中语义色被中性色覆盖（与 AGENTS §6「不覆盖语义色」冲突——域报告建议统一口径）；Effects.Disabled 遮罩 5% + radius=0（暗色提亮、切直角）。
**要求**：明确「disabled 一律不覆盖语义色」还是「按 antd 灰化」的统一口径；交互闸门统一在基类/事件入口。

### 4.10 其他令牌/网格（P2）

- 非 4px 网格面板值：Modal padding 20、Notification 13/14/15/26、PerfOverlay padding 10、Picker 7/11、Upload row_padding 5、Table tree_indent 15/header 36/44/52、Steps gap 6/10、GridView 10/10、Console padding_x 6、Chart 高度 22/20/10、Segmented item_padding 11/14 等。
- 圆角 0 字面量：`descriptions.py:727`（每格）、`effects/disabled.py:315`、`drawer.py:501`、`transfer.py:464` —— 除 Drawer 外多为「直角块」刻意值，建议统一走 `theme.border_radius_*` 或明确例外。
- theme token 值无类型/范围校验（`theme.py:206-217` 只校验 key 存在）。

---

## 五、§7 差距清单逐条复核（22 行）

> GUIDE_design §7 实际为 **22 行**（P0 1 / P1 10 / P2 11），不是部分代理沿用的 26 行。复核结论（按表内判定列，`部分已变化` 计入部分成立）：**成立 16 · 部分成立 4 · 已变化 2 · 已修复 0**；另有 **2 条**判定附注要求撤销子项或修正描述（与上述分类重叠）。

| §7 行 | 内容（摘要） | 复核 |
|:--|:--|:--|
| P0 | Chart 无空/加载/错误态 | **成立**（且更差：空数据连坐标轴都不画，6 处提前 return） |
| P1 | Chart 标题/饼图 700；语义色当分类色；悬停 +30 | **成立**；另发现气泡 hover 也 +30（GUIDE 未列） |
| P1 | Chart 固定 400×250，无响应式降级 | **成立**；「溢出容器」措辞不成立（layout 已 clamp），实质是无最小尺寸/图例隐藏/刻度抽稀 |
| P1 | Chart 暗色表面耦合 bg_container | **成立**；另有雷达点 `chart.py:1172` 未列 |
| P1 | Console 无空态 | **成立**（`console.py:1309-1332`） |
| P1 | Console 注册焦点无视觉；disabled 未闸门选择/复制 | **部分成立**：无视觉/未闸门成立，但焦点注册是**运行期不可达死代码**（`__init__` 中 `get_root_window()` 恒 None） |
| P1 | PerfOverlay 关闭 20<24；阴影 offset/blur 未走主题（4/16 vs 6/16） | **成立**：20=12+2×4；offset=4≠6、blur=16 但来源是 metrics 非 `shadow_secondary_*` |
| P1 | Loading 2s 阈值/降级未固化 | **已变化**：2s 已写入 §4.4/示例 `delay=2.0`，reduced/off 已有测试；缺默认策略说明（P2） |
| P1 | Fullscreen 无可见退出 affordance | **成立**（仅 ESC；`fullscreen.py:241-259`） |
| P1 | 全局 focus 可见性不统一 | **成立且范围更大**：不止自研组件，antd 对应控件同样缺；参考实现自身有缺陷（重复环/alpha 15） |
| P1 | 全局 disabled 未接入 Chart/Console/Icon/Scrollbar | **成立**（四者均复现；另 Table/Upload/Segmented/Transfer 同类新增） |
| P2 | ModalMask ESC/焦点归属未文档化 | **已变化**：焦点归属已文档化，Modal 已自行 ESC；Drawer 仍无 ESC；ESC 宿主兜底仍未定 |
| P2 | Console 行高 18；bold 700；padding 6；compact 只缩字号 | **部分成立**：行高未走 `line_height_sm`、padding 6、compact 成立；「18」无法静态证实；bold 700 属用户显式（**该子项应撤销**） |
| P2 | PerfOverlay padding 10；compact 只缩宽 | **成立** |
| P2 | Loading overlay_opacity=0.5 覆盖 bg_mask 0.45 | **成立**（组件层 `loading.py:183`；服务层已改用 bg_mask = 已变化） |
| P2 | Effects Shadow 跨档；Disabled 偏白/直角；Border/Background 默认 radius 0 | **成立（3/3 子项）** |
| P2 | GridView 默认 spacing 10 | **成立**（`grid_view.py:42-43,61-62`） |
| P2 | Scrollbar 0.6s 线性淡出；轨道/滑块圆角不一致 | **部分成立**：淡出成立；圆角默认 8 时 4/4 数值一致但表达式不同源（改 size/compact 后漂移） |
| P2 | AnimatedProps 默认 0.3+EaseOutCurve 未走 token | **成立**（`animated_props.py:91,150-153`） |
| P2 | Icon `_pressed` 死状态；size=16 不随 compact；disabled 仍手型 | **成立（三项复现）** |
| P2 | Chart 图例 swatch 复用 bar_radius；无 compact | **部分已变化**：无 compact 成立；但图例圆角恒为 `border_radius_xs`=2，**不随用户 `bar_radius`**（「bar_radius=0 时图例变方」不成立，实际是柱方/图例圆角 2）→ 描述需修正，缺口仍在 |
| P2 | Chart/Console/PerfOverlay 表面圆角 4/6/6 与表面 8 不一致 | **成立**（Chart 4、Console/PerfOverlay 6；且同族问题更大：选择器面板 4、RangePicker 触发器 4） |

**§7 范围缺口（建议下一版补入）**：① antd 对应组件的状态契约（22 行只覆盖自研组件 + 全局）；② Table/Transfer/Select 空态（F-TB-01/F-TR-01/F-SEL-01 与 Chart 同级）；③ 字重纪律（700/500 只写在 §2.2，未进差距表）；④ 命中 ≥24 系统缺口；⑤ 焦点/键盘覆盖 antd 控件。**2026-12-03 决策：保持现状**——§7 维持 22 行，仅覆盖自研组件 + 全局；antd 控件缺口留在本报告与 §3/§8。

---

## 六、自研视觉组件逐组件（§4）

> 裁决图例：✅ 达标 / ◐ 部分达标 / ❌ 不达标 / — 不适用。

| 组件 | 令牌 | 字阶字重 | 网格圆角 | 表面阴影 | 状态(hover/focus/disabled/empty) | 动效 | 命中/可访问 | 暗色/紧凑 | 结论 | 关键发现 |
|:--|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:--|:--|
| Chart | ◐ | ❌ | ◐ | ◐ | ◐/—/❌/❌ | ✅ | ◐ | ❌ | **不达标** | F-CHART-01…09（P0/P1） |
| Console | ✅ | ✅ | ❌ | ✅ | —/❌/❌/❌ | — | ◐ | ◐ | 部分达标 | F-CON-01…03（P1） |
| PerformanceOverlay | ◐ | ✅ | ❌ | ◐ | ❌/—/—/◐ | ✅ | ◐ | ◐ | 部分达标 | F-PERF-01/02（P1） |
| Spin / SimpleLoading / DotLoading | ✅ | ◐ | ◐ | — | —/—/—/— | ✅ | ◐ | ◐ | 部分达标 | F-LO-01/02/03/04/05/06/08 |
| LoadingService 视图 | ◐ | ❌ | — | ✅ | —/—/—/— | ◐ | ✅ | ◐ | 部分达标 | F-LO-01/02/04/06/07 |
| ModalMask | ✅ | — | ◐ | ✅ | —/◐/—/— | ✅ | ✅ | ◐ | 部分达标 | F-LO-09/10/11/12（P2） |
| Fullscreen | ✅ | — | — | ✅ | —/❌/—/— | ✅ | ◐ | ◐ | 部分达标 | F-LO-13/14（P1） |
| Icon | ◐ | ◐ | ◐ | — | ❌/❌/❌/— | ◐ | ❌ | ◐ | 部分达标 | F-DA-07/08（P1）、§7 Icon 行 |
| Svg | ✅ | — | ✅ | — | —/—/—/— | — | — | ✅ | 达标 | 锚点 docstring 漂移（icon.py:62 / svg.py:55） |

**§4 锚点核对**：§4.1/§4.2/§4.3/§4.4/§4.5/§4.6/§4.7/§4.8/§4.9/§4.11 的 file:line 绝大多数准确（§4.1「轴 12」实为 10px、§4.2「空数据画坐标轴」已变为整块空白、§4.4 overlay_opacity 锚点在 `_loading_base.py:49` 而非 `:81-92`、§4.6 bg_layout 在 `fullscreen.py:171-175` 而非 `:69`、§4.10 两处展示行漂移、§4.3 阴影 blur 数值巧合相等）。

**逐组件要点**
- **Chart**：P0 三态；700（标题/饼图/极地）；语义色当分类色（error 红做普通系列）；hover RGB+30；固定尺寸无降级；图例/轴溢出；bg_container 表面耦合；disabled 未接；轴/标签 10px；无 compact 表。P2 另有绘制几何字面量、图例 swatch 不同源、无千分位、命中<24、CJK 轴宽估算。
- **Console**：P1 空态、焦点死代码/无视觉、行高未走 `line_height_sm`；P2 padding 6、无等宽/终端开关、复制无反馈、disabled 未闸门、表面圆角 6、compact 只缩字号。
- **PerformanceOverlay**：P1 关闭命中 20、阴影 offset 4≠主题 6；P2 padding 10、compact 只缩宽、关闭无 hover、无样本明细显示 `0.0 ms` 而非 `--`、图表凹槽用 bg_layout（表面倒置）；**已实现** FPS 阈值色+文本双通道（§4.3 建议可关闭）。
- **Loading**：动画/暂停/reduced 达标；P1 2s 阈值未固化、服务文案对比度不足、Fullscreen 退出/焦点；P2 遮罩 0.5 覆盖 0.45、tip 14 号无行高、尺寸档混乱（服务 32/按钮 12/示例 20–48）。
- **ModalMask / Fullscreen**：ModalMask 0.45/0.3s/点击消费/居中/无自身阴影达标；P2 安全边距、可叠加第二层、ESC 归属。Fullscreen bg_layout/0.2s/ESC 达标；P1 无可见退出按钮、焦点不进入/不归还；P2 内容无最大宽度。
- **Icon/Svg**：命题支持 `fill=currentColor` 等价继承；P1 可点击态只有光标（`_pressed` 死状态）、disabled 未拦截、命中等同视觉 16；P2 可点击 Icon 无 hover/active 色、size=16 不随 compact；Svg 达标。

---

## 七、antd 对应组件逐域裁决

### 7.1 展示组件 A（Text/Button/Tag/Badge/Avatar/Card/Progress/Statistic/Divider/Empty）

| 组件 | 结论 | 主要缺口 |
|:--|:--|:--|
| Text | 部分达标 | 700（strong）；字号档位/行高可用；可选中文本无焦点环 |
| Button | 部分达标 | 无焦点/键盘（F-DA-09）；text/link 高 16/18/20 <24（F-DA-10）；solid 禁用对比不足（F-DA-11） |
| Tag | 部分达标 | 关闭 10→14（F-DA-12）且命中未分离；无焦点；checkable 选中色未走 resolver（P2） |
| Badge | 部分达标 | 数字 700（F-DA-03）；processing 1.2s 未入规范；dot 6 固定 |
| Avatar | 部分达标 | 文字 700（F-DA-02）；字号不随 size 缩放；无 compact |
| Card | 部分达标 | hover 阴影实心矩形+medium 档（F-DA-14）；标题经 Text.strong→700；无 compact |
| Progress | 部分达标 | 环形信息 700（F-DA-04）+ 字号自算超 24（F-DA-06）；indeterminate reduced 处理待复核 |
| Statistic | 部分达标 | 值 600 合规；无 compact；数字无 tabular |
| Divider | 部分达标 | 标题 500（F-DA-05）；间距 4px 网格 |
| Empty | 部分达标 | 默认仅「暂无数据」，缺原因/下一步（F-DA-13）；无 compact |
| Svg | 达标 | —（docstring 锚点漂移） |
| Icon | 部分达标 | 见 §六 |

### 7.2 展示组件 B（Collapse/Descriptions/Image/Timeline/Tree/Upload/Carousel）

| 组件 | 结论 | 主要缺口 |
|:--|:--|:--|
| Collapse | 部分达标 | 无 focus/键盘（F-DB-01）；内容无 padding、无组边框/圆角；布局动画落 BASE_LAYER 组（§5#19 口径待确认） |
| Descriptions | 部分达标 | 标题经 Text.strong→700（F-DB-05）；bordered 每格 radius 0；长文本缺省略；无 compact 缺口 |
| Image | 部分达标 | 预览控制件 Button(text) 取 `theme.text` 叠深遮罩，light 下不可辨（F-DB-07）；预览无 focus |
| Timeline | 部分达标 | 有 20/6/50 非网格；空态缺；无 compact |
| Tree | 部分达标 | 箭头/勾选热区 20<24（F-DB-02）；空/错误静默；缩进 24 合规 |
| Upload | 部分达标 | 删除热区 16（F-DB-03）；**disabled 完全未接**（F-DB-06）；错误只显示「失败」；无 compact |
| Carousel | 部分达标 | 圆点 10×10（F-DB-04）；切换 0.5s 字面量；空占位 400×200；无 focus |

### 7.3 Table（virtual_table 域）

结论：**部分达标**（P0 1 + P1 6）。
✅ 行高 32/40/48 走 `table_metrics()`；cell/header/summary padding 12 且 4 倍数；边框 `border_secondary`；选中 `primary_bg`；header `fill_quaternary` 对齐 antd；无动画/reduced 风险。
❌ P0 默认空态缺失（F-TB-01）；无 loading（F-TB-02）/error（F-TB-03）；表头/表尾/排序序号 700（F-TB-04）；焦点 2px 实心+点击即显示（F-TB-05）；键盘焦点不可达（F-TB-06）；disabled 不挡 hover/光标/表级 checkbox（F-TB-07）。
P2：hover 用 `fill_tertiary` 非 §3.2 的 `fill_secondary`（antd 实测一致；2026-12-03 已按 antd 分型修正 GUIDE §3.2）；无 compact 档；数字无千分位/空值 `-`；树缩进 15/36 非网格；条件格式把 success/error 当分类色；表尾用 bg_layout；无 tabular。

### 7.4 表单：输入类（Input/InputNumber/Transfer）

| 组件 | 结论 | 主要缺口 |
|:--|:--|:--|
| Input | 部分达标 | ✅ focus-visible 达标（1px+2px 10% 环，paint_bounds 外扩、不扩大命中，0.2s）；P1 clear/eye 命中 14（F-IN-01）、disabled 残余（F-IN-02）、错误单通道（F-IN-03） |
| InputNumber | 部分达标 | 步进命中 22×15（F-INN-01）；错误单通道；无键盘步进；无 tabular |
| Transfer | **不达标** | P0 无空态（F-TR-01）；P1 无焦点/键盘（F-TR-02）、disabled 无视觉弱化（F-TR-03）；P2 表头字号 lg、bg_layout 角色错、自绘滚动条 6px、勾选框与 Checkbox 漂移 |

### 7.5 表单：选择器（Select/Cascader/TreeSelect）

结论：三者**部分达标**。P0 Select/TreeSelect 空态（F-SEL-01）；P1 焦点完全不可见（F-SEL-02，Select 未注册 F-SEL-03）、命中 12–18（F-SEL-04）、Select 选中项 700（F-SEL-05）、error 单通道（F-SEL-06）；P2 面板圆角 4 无阴影（与 Picker 面板 8+阴影不一致）、字号档在面板失效、hover 用 fill_tertiary（antd 一致；2026-12-03 已按 antd 分型修正 GUIDE §3.2）、触发器件圆角/色不一致、长文本硬裁切。✅ 面板 bg_elevated、显隐 OverlayMotion、选中 primary_bg、行高 24/32/40。

### 7.6 表单：Picker 家族（Date/Time/Range/Calendar/TimePanel）

结论：**部分达标**。P1 触发器焦点环被 Picker+Input 各画一次（实际 ≈19%，且 error alpha 15≠25、warning 25 不对称，F-PK-01）；面板仅 Esc 无方向键（F-PK-02）；清空命中 12/18（F-PK-03）；TimePanel 0.15s 未走 token/reduced（F-PK-04）；自绘图标几何字面量（F-PK-05）。P2 compact 无 date_panel/time_panel 档；RangePicker 两套触发器视觉（无 2px 外环/HAND/hover）；in-range 24×24 断续块；面板 30/38 与网格张力；disabled 触发器仍 hover。✅ 单元格选中/今天/禁用 token、面板表面、显隐动画（0.2s fade）。

### 7.7 表单：选择控件与 Form（Checkbox/Radio/Switch/Slider/Rate/Segmented/Form）

结论：**部分达标**。P1 Checkbox/Radio/Switch/Slider/Rate 无焦点无键盘（F-C4-01）；Segmented 有焦点无环（F-C4-02）、组件级 disabled 无视觉（F-C4-03）；5 类命中高 16–22（F-C4-04）。P2 Slider 无 tooltip/disabled 填充不可辨；Segmented 圆角 4/item_padding 11/14 非网格/伪阴影；Checkbox/Radio 标签宽 0.6 启发式；Form help 揭示走 motion（✅）；FormItem VALIDATING 无反馈；5 控件无 compact。✅ **Rate disabled 历史 bug 已修复**；动效全部走 motion token + reduced 落终值；Rate hover scale、Switch 位移、Checkbox/Radio 勾选动画达标。

### 7.8 反馈/浮层（Alert/Result/Tooltip/Popover/Popconfirm/Message/Notification/Modal/Drawer/Skeleton）

结论：多数**部分达标**。P1 标题 700 三档不统一（Alert/Modal 经 Text.strong；Notification/Popover/Drawer 直接 700，F-FB-01）；Popover/Popconfirm 硬边阴影（F-FB-02）；Modal 无阴影（F-FB-03）；Drawer 无阴影+圆角 0（F-FB-04）；关闭件命中 14–20 且不可聚焦（F-FB-05）；Drawer 无 ESC、Modal ESC 依赖焦点、无初始焦点迁移（F-FB-06）；Popover 自定义 content 不可交互且点击穿透（F-FB-07）。✅ `_shadow.py` secondary 成组是正确样板；Message/Notification 0.3s+堆叠+阈值 3 对齐 v6；Tooltip/Popover/Popconfirm 触发器 disabled 已接；Skeleton 扫光/圆角基本对齐。

### 7.9 导航（Menu/Tabs/Pagination/Breadcrumb/Steps/Dropdown/ContextMenu）

结论：**部分达标**（P1×12）。P1 700（Tabs active/Pagination active/Steps 序号，F-NAV-01）；Menu 500（F-NAV-02）；Tabs 关闭 16（F-NAV-03）；Tabs 溢出重叠（F-NAV-04）；Tabs/Pagination/Steps/Breadcrumb 零焦点零键盘（F-NAV-05）；Menu 键盘仅弹层打开时有效+无焦点视觉（F-NAV-06）；Pagination active 边框不转 primary（F-NAV-07）；Steps 无 error 状态（F-NAV-08）、标题 12/描述 10（F-NAV-09；2026-12-03 已按 antd 改 16/14）；Dropdown 无显隐动效（F-NAV-10）、键盘仅 Escape（F-NAV-11）；Breadcrumb 链接无 hover/手型/键盘（F-NAV-12）。✅ Menu 选中条/hover/行高 40（上下文 32）达标；Tabs 指示条 2、ContextMenu 描边视觉基本对齐。

---

## 八、视觉原语与基础设施

### 8.1 Effects / Layouts / ControlFlow / AnimatedProps（§4.8–§4.11）

| 组件 | 结论 | 主要问题 |
|:--|:--|:--|
| Opacity/Transform/ClipRect/ClipPath/Visible | 达标 | ClipPath 路径命中退化为矩形（已文档化） |
| Shadow | 部分达标 | P2 跨档（medium 色+light blur/offset）；不支持圆角（渲染接口 `draw_shadow` 无 radius） |
| Background/Border | 部分达标 | P2 默认 radius=0（建议默认 `border_radius`）；文档缺「边框 vs 阴影」边界 |
| Disabled | **不达标** | P1 遮罩 `with_alpha(12)` 覆盖 fill_quaternary 原 alpha：暗色下变白提亮；radius=0 切直角；语义应是「压暗+继承圆角」 |
| Row/Column/Container/Stack/Positioned/Wrap/Center/Align/Padding/SizedBox/Expanded/Flexible/Spacer | 达标/部分 | Container 未体现表面角色（radius 0/无 border 默认）；无界约束 10000 已不存在 ✅ |
| GridView | 部分达标 | P2 默认 spacing=10 非 4px 网格；缺 gutter 16/单元格 padding/窄宽减列 |
| ListView | 部分达标 | 行高 32/40/48/分割线/hover 未实现（行视觉由调用方负责，建议补 ListItem 或规范降级） |
| ScrollView/Scrollbar | 部分达标 | P1 AUTO 淡出不判 `should_animate`（reduced 仍出帧）；0.6s Linear 未 token；命中 8 未外扩；轨道/滑块圆角表达式不同源 |
| Splitter | 部分达标 | bar6/handle20/primary 等合规；disabled 未闸门（P2） |
| For/Show/Switch/Match/Index/Provider/ErrorBoundary | 达标 | Show transition 0.2s token、默认不动画；reduced 落终值 |
| AnimatedProps | 部分达标 | P2 构造期快照 0.3+EaseOutCurve 未走 motion token（布局透明代理/reduced 达标） |

### 8.2 基础设施轻审（overlay/services/router/media/shortcuts/command/window）

P1：无。P2×6：Overlay 显隐曲线硬编码绕过 `motion_curve()`（`overlay/component.py:322-323`、`_motion.py:121-122`）；Drawer 无 ESC 且 `services/drawer.py:63` 承诺的 `keyboard` kwarg 会抛未知属性；宿主焦点陷阱只清空不进入/不归还（`window_events.py:401-413`）；Shortcuts 冲突不可诊断（§4.11 要求）；Loading 非阻塞遮罩自造系数 `mask.a*0.7`；`loading_metrics` 无 compact 档。✅ 服务层不自造文字样式；无 Map token 泄漏；无 `set_interval` 充帧；reduced 主路径落终值；断点读主题。

---

## 九、规范 / 文档 / 示例一致性

1. **锚点准确率**：脚本提取 GUIDE_design 全部 78 处 `file:line`（去重 65）：文件不存在 0、行号超范围 0、内容已变化 0；§4 语义准确 61/61；严格「实现行即证据」58/61（3 处 docstring 锚点：`icon.py:62`、`svg.py:55`、`fullscreen.py:69`）；§2.2 `perf_overlay.py:512-514` 锚点数值不符（FPS xxl 实际 `:548`，标签 10 非 12）；§4.1「轴 12」实为 10。**语义准确率 98.7%，唯一实质漂移 1 处**。
2. **§7 行数**：实际 22 行（P0 1/P1 10/P2 11）；多处代理沿用 26 行（含本审计协议初稿），建议规范与审计文档统一。
3. **文档索引**：`AGENTS.md` 的「文档索引」与 §0 路由表**原均未收录 GUIDE_design.md**（本次审计 P2 发现）—— **已于 2026-12-01 修复**：§0 路由新增「视觉设计 / 视觉评审」行（`AGENTS.md:15`），文档索引新增 GUIDE_design 行（`AGENTS.md:524`）。README 文档导航已收录 ✅；CHECKLIST §3 #11 已交叉引用 ✅；其余 12 份 GUIDE_* 未引用（孤岛化，P3）。
4. **规范内部矛盾（2026-12-01 已修）**：§2.2「13/20（antd 参考）」与同节「13 禁止」矛盾；「字阶 3-5 档」与单组件「≤3 档」口径不一。修复：§2.2 改为「**6 档 token（10/12/14/16/18/24，常用 5-6 档），单个组件最多 3 档**」，代码/终端改为 `12/20` 或 `14/22`（注明 antd 参考 13/20、本仓无 13 档）；同时 AGENTS §6 收敛为「令牌契约 + 禁则」，视觉规则（排版/语义色/紧凑）单向指向 GUIDE_design §2/§3，CHECKLIST 对应行与 GUIDE_implementation_patterns §6.6/§6.7 同步改为指针。2026-12-03 收尾：§0 自研视觉组件清单已补 `Spin`；§0 与附录 A 清单经核对均已覆盖 `Command`/`CommandSet`/`InputHistory`，原「互不覆盖」表述撤销；`PROTOCOL 26≠22` 条目撤销（仓内无 PROTOCOL 文档，属会话中间产物）；`compact` 下 `font_size_xxl`=22 已在 `GUIDE_implementation_patterns.md` §6.7 文档化。
5. **示例覆盖**：demo_manifest 102/102 与磁盘一致 ✅；全量关键词 empty 5 / loading 15 / error 27 / longtext 11 / disabled 28 / focus 4 / 三主题 5。**审计时 P1/P2 示例缺口**：Chart 七态全无、Console/PerfOverlay 无空态/无样本示例；P2：Table 有 empty_tip 但无 loading/error；Select/Input 有 disabled 无 focus。三主题由 `demo_theme.py` 覆盖但无「组件×主题×状态」矩阵证据。**2026-12-03 已补**：Table demo 加 loading/error 按钮、Select/Input 加 focus/Tab 示例、Console/PerfOverlay 标注初始空态与样本；Chart demo 已覆盖 8 类图 + P0 三态；headless 矩阵覆盖四主题渲染 smoke。
6. **README 组件目录**：漏 `MediaQuery`/`Command`/`CommandSet`/`AnimatedProps`/`Index`/`Provider`/`ErrorBoundary`（部分散见正文，P3）。

---

## 十、修复建议（分批）

> 规范 §7 要求默认视觉变化需视觉确认；以下为工程排序建议，不改变规范条款。

### 批次 P0（本迭代，4 条 + 基础设施）
1. 引入空态基础设施：`Empty` 接入 Chart/Table/Transfer/Select/TreeSelect（含「原因+下一步」默认文案与 `extra`）；Chart 补 Skeleton/Alert 保留位。
2. Table 默认 `empty_tip`（antd 默认文案）+ loading/error 分支；Transfer 双栏空态；Select/TreeSelect 空面板文案。
3. 若时间允许：Button/Input 的 error 双通道（错误文本/图标由 FormItem 或组件自身统一）。

### 批次 P1-A（字阶 + 焦点 + 命中，收益最大）
4. 700→600：18 处内部强调 + `Text.strong` 600 + Menu/Divider 500；Console 用户 bold 700 保留。
5. 统一 focus-visible：新增 core/ui 焦点环辅助（1px primary + 2px 10% 外环，`paint_bounds` 外扩、不扩命中）；可聚焦组件 `on_mount` 注册 focus_manager；修 Console 死代码；Table 焦点改外环；补 Button/Tag/Icon/表单控件/Tabs/Menu/Table 键盘激活。
6. 统一命中工具：视觉矩形 + ≥24 外扩（Tag/Tabs/Upload/Carousel/Input/InputNumber/Picker/Select/Cascader/TreeSelect/Checkbox/Radio/Switch/Slider/Rate/Button text-link/关闭件/Tree 箭头/PerfOverlay 关闭/Scrollbar）。
7. 浮层高度：Modal/Drawer 补阴影（Container 增加 shadow 能力或自绘）；Drawer 圆角改 8（antd 实际直角 → 需视觉确认）；Popover/Popconfirm 改用 `_shadow.py` 成组实现；Card hover 阴影改 light 组并支持 blur；统一浮层面板「描边 vs 阴影」语言。

### 批次 P1-B（状态与可访问性）
8. disabled 统一口径与闸门：Chart/Console/Icon/Scrollbar/Splitter/ListView/GridView/Upload/Table hover/Input 子按钮/Transfer/Segmented/Effects.Disabled。
9. 键盘协议统一：ESC（Drawer 等所有浮层）、初始焦点与归还（Modal/Drawer/Fullscreen/OverlayHost）、Picker 面板方向键、Menu 水平条、Dropdown 箭头导航、Tabs/Steps/Pagination/Breadcrumb 焦点。
10. Select 注册 focus_manager；Picker 焦点环去重；错误态补文本/图标通道。

### 批次 P2（一致性/精致度，可排期）
11. 阴影成组（Effects.Shadow 默认 light 或显式成组；PerfOverlay offset=主题 6；Chart 圆环表面 token 按所在表面）。
12. 表面圆角统一（Chart 背景/Console/PerfOverlay/选择器面板 → 表面 8 或明确「控件 6」例外）；GridView 10→12；面板网格值（Modal 20、Notification 13/14/15/26、Picker 7/11 等）回归 4px。
13. compact 补档：Chart/Card/Timeline/Steps/Console/Icon/Scrollbar/Upload/Carousel/Empty/Breadcrumb/Table/Pagination/Modal/Drawer/Collapse/Picker/Notification；theme 派生 compact spacing/radius。
14. 动效收口：TimePanel 0.15 / Scrollbar 0.6 / AnimatedProps 0.3 / Carousel 0.5 等迁移 `motion_duration()`；reduced 不注册；规范补循环动画例外表。
15. 数字与长文本：tabular-nums、千分位/单位、空值 `-`、Chart 轴标签抽稀、Tabs 溢出、Cascader/chip 省略+Tooltip、Progress 环形字号 ≤24。
16. 图标：可点击 Icon hover/active/disabled、命中 24、尺寸档 12/14/16/20/24；Steps 10px 描述改 12；Chart 10px 标签改 12（需视觉确认）。
17. Effects：Background/Border 默认 radius=token；Disabled 遮罩方向+继承圆角；Shadow 圆角支持（渲染接口）。

### 需视觉/产品确认（实施前）
700→600 字重整体变轻、hover 底色 fill_secondary vs fill_tertiary、面板「阴影 vs 描边」、Drawer 圆角、Chart 轴字号 10→12、PerfOverlay padding 10→12、Console/PerfOverlay/Chart 表面圆角 8、Loading 遮罩 0.5→0.45、Button 禁用态对比、Checkbox/Radio disabled 灰化 vs 保色、compact 全局比例。**antd 官方细节**（Transfer 表头字号、Steps 描述/标题字号、Segmented 圆角、Notification offset 24）已于 2026-12-03 通过 jsdelivr 镜像核对 antd 6.7.2 源码并修正（14；16/14；轨道/选项 6/4，sm 4/2、lg 8/6；24）。

---

## 十一、验收矩阵现状（§8.1）

| 维度 | 现状 | 证据/缺口 |
|:---|:---|:---|
| 主题 light/dark/light-compact/dark-compact | ◐ | `demo_theme.py` 覆盖四主题；**无组件×主题截图矩阵**；compact 15+ 组件无收缩档（§4.6） |
| 宽度 1366/1440/1920 | 未证实 | 无分辨率走查；Chart 固定 400×250、Tabs 溢出重叠为已知风险 |
| 状态 default/hover/focus/pressed/disabled/loading/empty/error | ❌ | focus 大面积缺失；empty 4 个 P0；loading Table/Chart 缺；error 单通道；hover partial |
| 内容 正常/空/超长/大数据量/多系列 | ◐ | 大数据量有虚拟滚动测试；空态缺；超长文本多处无省略 |
| 动效 full/reduced/off | ◐ | 主路径有测试（loading/notice/segmented/switch 等）；TimePanel/Scrollbar 未判 reduced |
| 截图验收 | ❌ | 本审计为静态审计，未产出截图；建议后续补「四主题×四状态」截图基线 |

> 2026-12-03：已补 `tests/headless/test_design_matrix.py`（4 主题 × 41 组件状态 + 7 交互组件 × hover/focus，
> 共 220 用例），覆盖 headless 渲染基线；像素级截图矩阵仍需人工环境。

**建议新增测试基线**：① 字重/尺寸 token 扫描测试（700/一次性字号/4px 网格白名单）；② 焦点环快照（可聚焦组件枚举）；③ 命中区断言（关闭/清空/步进 ≥24）；④ 空/加载/错误三态渲染 smoke；⑤ compact 尺寸快照（各组件 metrics 对比）。

---

## 十二、执行交接（在其他对话/任务中使用本文件）

### 12.1 可直接作为执行依据的范围

| 范围 | 可用性 | 说明 |
|:---|:---|:---|
| **P0（4 条）与 P1（去重后约 57 项主题）** | ✅ 可执行 | 证据 file:line、规范条款、影响面齐全；P0 4/4 与 P1 抽检 87/90 经对抗复核（0 误报/0 降级） |
| **P2/P3** | ◐ 需二次展开 | 附录 B 仅一行式（ID/标题/首个证据位置），缺完整建议与影响面；执行前需按该行重新读码补充细节 |
| **§4/§7 中「需视觉确认」「推断」项** | ❌ 不可直接执行 | 需先获得视觉/产品确认或 antd 6.7.2 官方源码核对（本环境无法联网） |
| **基础设施改造**（Empty 接入、焦点环 helper、Container/渲染器阴影能力、compact 派生） | ◐ 建议先设计 | 属跨组件框架接口扩展，建议先在本仓加公共设施/ADR，再逐组件接入，避免各组件重复实现 |

### 12.2 使用前的前置检查

1. **HEAD 一致性**：本报告锚定审计基线 `3573cd6a`（0.20.0）；2026-12-01 起的执行提交见附录 D（最新提交以 `git log` 为准）。正文 `file:line` 是审计时快照，按行号定位前应先核对文件内容，或按 §附录 C 重跑扫描。
2. **文件可用性**：本文件已随审计提交入库（`a391ea79`；当前工作区干净）。同一工作区的其他对话可直接 `@docs/AUDIT_design_2026-11-30.md`；换克隆/换机器时从仓库直接获取即可。
3. **记录约定**：执行对话应在产出中引用本报告 ID（如 `F-CHART-01`、`F-TR-01`、`F-GT-01`），便于与审计基线和附录 B 对账。

### 12.3 执行前必须由人确认的决策项（正文已列，汇总；2026-12-03 已全部确认）

① 70→600 字重整体变轻、Menu/Divider 去 500 的视觉确认；② 焦点缺口按 P1 还是升格 P0（§2.4 定级说明）；③ 命中严格 24 vs 跟随 antd 像素（Input clear / InputNumber stepper 等）；④ hover 底色 `fill_secondary` vs antd 的 `fill_tertiary`（Table/Menu/Select 现状）——**2026-12-03 已确认：按 antd 分型，控制项用 `fill_tertiary`、其他可点击件用 `fill_secondary`，仅修正 GUIDE §3.2，不改组件**；⑤ 浮层「描边 vs 阴影」统一语言；⑥ Drawer 圆角 0 vs 8（antd 实际直角）；⑦ disabled 语义「保色 vs 灰化」统一口径（AGENTS §6 与 antd 行为冲突）；⑧ compact 缩放比例与 antd `compactAlgorithm` 对齐口径；⑨ 面板/表面圆角 4/6/6 → 8 的视觉确认。

### 12.4 每批 Definition of Done（建议）

- 遵循 `AGENTS.md` 组件红线与 [`docs/CHECKLIST_component.md`](CHECKLIST_component.md) 交付协议；改动涉及 `src/` 时三条质量门禁必须全绿：`uv run ruff check src tests examples`、`uv run mypy src`、`uv run pytest`。
- 每个修复带回归用例（bug 类必须：空态/焦点/命中/字重可用渲染或几何断言；框架接口改动补 conformance/headless 测试）。
- 空/加载/错误三态与 focus 变化需有 demo 冒烟（同步 `tests/example_smoke/demo_manifest.py`），并附「light/dark/compact × 状态」截图或视觉确认记录。
- 视觉变化项（§12.3）在 commit message/PR 中记录确认来源；未确认前不得合入默认外观变更。

### 12.5 建议执行批次（与本报告 §十 对齐）

`P0 空态` → `P1-A 字重 + 焦点环 + 命中工具 + 浮层阴影` → `P1-B disabled 闸门 + 键盘协议 + 错误双通道` → `P2 一致性/compact/动效收口`。每批独立 commit，禁止把框架接口改造与组件外观修改混在同一提交。

---

## 附录 A：组件覆盖清单

- 自研视觉（10）：Chart、Console、PerformanceOverlay、Spin、SimpleLoading、DotLoading、ModalMask、Fullscreen、Icon、Svg（Svg 同时归视觉原语/图标）。
- antd 对应（62）：Text、Button、Tag、CheckableTag、Badge、Avatar、Card、Progress、Statistic、StatisticCountdown、Divider、Empty、Collapse、CollapseItem、Descriptions、DescriptionsItem、Image、PreviewGroup、Timeline、TimelineItem、Tree、TreeNode、Upload、Carousel、Table、Alert、Result、Tooltip、Popover、Popconfirm、Message、Notification、Modal、Drawer、Skeleton（6 parts）、Input、InputNumber、Select、Cascader、TreeSelect、DatePicker、TimePicker、RangePicker、Calendar、TimePanel、Checkbox、CheckboxGroup、Radio、RadioGroup、RadioButton、Switch、Slider、Rate、Segmented、Form、FormItem、FormList、Transfer、Menu、MenuItem、Tabs、TabItem、Pagination、Breadcrumb、BreadcrumbItem、Steps、StepItem、Dropdown、ContextMenu、Splitter、SplitterPanel。
- 视觉原语（35）：AnimatedProps；Effects：Opacity/Transform/ClipRect/ClipPath/Shadow/Border/Background/Visible/Disabled；Layouts：Row/Column/Container/Stack/Positioned/GridView/ListView/ScrollView/Scrollbar/Wrap/Center/Align/Padding/SizedBox/Expanded/Flexible/Spacer/Splitter 相关；ControlFlow：For/Show/Switch/Match/Index/Provider/ErrorBoundary。
- 基础设施（轻审）：Overlay/OverlayComponent/OverlayHost/OverlayLayer/BaseLayer/AnchoredPanel、Message/Notification/Loading/Modal/Drawer/Fullscreen/ContextMenu/PerfOverlay 服务、Shortcuts/Actions、RouterView、MediaQuery/LayoutBuilder、Command/CommandSet、InputHistory、Window/App、_presence/_text_context_menu/_trigger_modes。

## 附录 B：P2/P3 全量清单（跨域原始，含重复主题）

> 以下由 16 份域报告的 finding 头自动汇总（一行式：ID [级别] 标题（首个证据位置）），完整证据与建议见正文 §四/§六–§八；按域顺序排列。
> 说明：本清单是 2026-11-30 审计时原始发现（含跨域重复），修复状态见附录 D，不表示当前仍未修复。
> 07/15 两域 finding 头在初次汇总时缺失；2026-12-03 按 §7.2/§九 重建 30 条（07：15 P2 + 2 P3；15：2 P2 + 11 P3），
> 使全清单与 §一 的 P2 185 / P3 56 对齐；重建条目只给文件/章节级证据位置，不复刻审计时行号。

### 01 全局令牌
- F-GT-05 [P2] Effects.Shadow 阴影跨档拼装
- F-GT-06 [P2] compact 覆盖矩阵缺口 + theme 无 compact spacing/radius 派生 (_metrics.py:1247-1386)
- F-GT-07 [P2] metrics/覆盖 schema 仍有缺口，§7 说法已变化 (_metrics.py:475-532)
- F-GT-08 [P2] 面板级 padding 与魔法值偏离 4px 网格
- F-GT-09 [P2] motion 时长字面量与第 4 档 slower 未走 token (collapse.py:72)
- F-GT-10 [P2] 表面角色耦合与表面圆角
- F-GT-11 [P2] Loading 遮罩透明度覆盖 bg_mask
- F-GT-12 [P2] compact 字阶塌缩与行高派生偏离 (theme.py:322)
- F-GT-13 [P3] theme token 覆盖值无类型/范围校验 (theme.py:206-217)
- F-GT-14 [P3] 内置主题只有 light/dark，无 compact 注册 (manager.py:87-97)

### 02 Chart
- F-CHART-10 [P2] 绘制期字面量几何 / 间距 / alpha 未走 metrics (ui/chart/chart.py:497)
- F-CHART-11 [P2] 图例色块复用柱圆角档，且与用户 `bar_radius` 不同源 (ui/chart/chart.py:626-630)
- F-CHART-12 [P2] 背景圆角 4，与「表面 8」角色不一致 (ui/chart/chart.py:555-561)
- F-CHART-13 [P2] 无 compact 度量表，compact 下高度/间距/色块不缩 (_metrics.py:1247-1386)
- F-CHART-14 [P2] 图表度量值不在 4px 网格（高度/色块 22/20/10） (_metrics.py:606-620)
- F-CHART-15 [P2] 数字格式：无千分位/单位/精度策略，空值未处理 (ui/chart/chart.py:1426-1427)
- F-CHART-16 [P2] 柱 / 扇形命中区 = 视觉区，窄柱小于 24 (ui/chart/chart.py:466-471)
- F-CHART-17 [P2] 轴宽按 `char_width=7` 估算，CJK 低估 + `paint_bounds` 仅 +4 (ui/chart/chart.py:1430-1442)
- F-CHART-18 [P2] 可访问性：颜色是唯一系列区分，tooltip 无键盘路径，饼图标签亮度阈值切换黑白 (ui/chart/chart.py:1076-1078)
- F-CHART-19 [P3] 数据点/柱的颜色覆盖使图例色与数据不同源 (ui/chart/chart.py:340-352)
- F-CHART-20 [P3] 字体档位映射表与死档 (ui/chart/chart.py:1397-1403)

### 03 Console / PerfOverlay
- F-CON-04 [P2] disabled 未闸门选择/复制/右键菜单 (ui/feedback/console.py:804-830)
- F-CON-05 [P2] 水平内边距 6 不在 4px 网格 (ui/feedback/console.py:433-434)
- F-CON-06 [P2] 无等宽字体 / 终端语义开关（`bg_code` 未接入） (ui/feedback/console.py:74-77)
- F-CON-07 [P2] 复制成功无轻提示 (ui/feedback/console.py:927-937)
- F-CON-08 [P2] 表面圆角取控件档 6，与「表面 8」冲突 (ui/feedback/console.py:539-544)
- F-CON-09 [P2] compact 只缩字号，不缩 padding/行距 (ui/_metrics.py:1247-1295)
- F-CON-10 [P2] 自动滚动暂停无可见状态 / 无「跳到最新」提示 (ui/feedback/console.py:717-741)
- F-CON-11 [P2] 滚动条命中仅 6px 宽（thumb-only，无外扩热区） (ui/feedback/console.py:395)
- F-PERF-03 [P2] 面板圆角 6（控件档），浮层表面应为 8 (ui/feedback/perf_overlay.py:494)
- F-PERF-04 [P2] padding 10 + content_gap 6 不在 4px 网格 (ui/_metrics.py:1008)
- F-PERF-05 [P2] compact 只缩 width/padding/chart，不缩行高/header/close (ui/_metrics.py:1287-1295)
- F-PERF-06 [P2] 关闭按钮无 hover 视觉 (ui/feedback/perf_overlay.py:417-426)
- F-PERF-07 [P2] 无样本时明细仍显示 0.0 ms / 0/s，与 FPS 的 `--` 不一致 (ui/feedback/perf_overlay.py:549)
- F-PERF-08 [P2] 图表凹槽用 `bg_layout`（页面层）叠在 `bg_elevated` 面板内 (ui/feedback/perf_overlay.py:585-589)
- F-PERF-09 [P2] 窄窗无降级 / 无最小宽度，两列明细可能重叠 (ui/feedback/perf_overlay.py:375-379)
- F-PERF-10 [P2] 数值未等宽（tabular），FPS 仅靠固定槽宽缓解 (ui/feedback/perf_overlay.py:512-514)
- F-PERF-11 [P3] 关闭图标线宽 1.2 / inset=size×0.25 为魔法数 (ui/feedback/perf_overlay.py:526-543)
- F-PERF-12 [P3] `paint_bounds` 阴影余量取 metrics，与主题阴影解耦 (ui/feedback/perf_overlay.py:436-439)

### 04 Loading / ModalMask / Fullscreen
- F-LO-02 [P2] Loading 遮罩默认 `overlay_opacity=0.5`，覆盖 `bg_mask` 的 0.45 alpha (_loading_base.py:49)
- F-LO-03 [P2] `tip` 用 14/400 且无 `line_height_sm`；宽度用 `0.6×字号` 估算 (loading.py:194-204)
- F-LO-04 [P2] 尺寸档 16/20/24 未固化：服务 32、按钮内 12、示例 20/24/28/30/40/48 (_loading_base.py:88-92)
- F-LO-05 [P2] 长 `tip` 无换行/省略，窄容器下可溢出（文案不换行规则未落地） (loading.py:158-164)
- F-LO-06 [P2] Loading compact 覆盖不全：metrics 无 compact 档、服务 32/gap 8 不缩、tip 在 compact 才变 12 (_metrics.py:1247)
- F-LO-08 [P3] `_LoadingBase.on_mount` 局部变量 `should_animate` 遮蔽同名导入函数 (_loading_base.py:28)
- F-LO-09 [P2] ModalMask 内容无 `spacing_lg` 安全边距；内容超高时不可滚动 (ui/feedback/_modal_surface.py:61-68)
- F-LO-10 [P2] ModalMask 可叠加第二层遮罩：服务每次 `show()` 新建，遮罩自绘无去重 (services/modal.py:76-85)
- F-LO-11 [P2] ModalMask 的 ESC 归属未文档化，且宿主层没有 ESC 兜底（裸遮罩无法 ESC 关闭） (fullscreen.py:216-223)
- F-LO-12 [P3] `modal.py` 头注释/文档与实现不一致 (modal.py:26)
- F-LO-15 [P2] Fullscreen 内容无最大宽度/宽高比约束适配 (fullscreen.py:225-239)
- F-LO-16 [P2] 组件层不阻止第二个 Fullscreen 激活（仅服务单例保证） (services/fullscreen.py:59-84)
- F-LO-17 [P3] Fullscreen ESC 监听双阶段注册（capture+target）无测试覆盖；`_get_root_window` 与组件 `get_root_window` 并行 (fullscreen.py:99-100)

### 05 视觉原语
- F-PRIM-04 [P2] Shadow 默认跨档拼装：`shadow_medium_color` + `shadow_light_blur/offset_y` (ui/effects/shadow.py:69-73)
- F-PRIM-05 [P2] Background / Border 默认 radius=0（直角），未走 `border_radius` token (background.py:40)
- F-PRIM-06 [P2] Shadow 不支持圆角：圆角子组件下方阴影为直角矩形 (ui/effects/shadow.py:105-116)
- F-PRIM-07 [P2] GridView 默认 spacing/run_spacing=10 不在 4px 网格 (ui/layouts/grid_view.py:42-43)
- F-PRIM-08 [P2] GridView 缺 gutter 16 / 单元格内边距 / 默认窄宽自动减列 (grid_view.py:56-72)
- F-PRIM-09 [P2] Container 未体现「表面」角色（默认直角、无边框、无阴影能力） (ui/layouts/container.py:90-93)
- F-PRIM-10 [P2] ListView 行高 32/40/48、分割线 `border_secondary`、hover `fill_secondary` 无实现 (ui/layouts/list_view.py:166-169)
- F-PRIM-11 [P2] Scrollbar 淡出 0.6s + `LinearCurve` 未走 motion token (ui/layouts/scrollbar.py:48-51)
- F-PRIM-12 [P2] Scrollbar 滑块圆角 `fixed_size//2` 为计算字面量，与轨道 `border_radius_sm` 不同源 (scrollbar.py:391)
- F-PRIM-13 [P2] Scrollbar 命中带 = 视觉宽 8，未外扩 (scrollbar.py:405-412)
- F-PRIM-14 [P2] AnimatedProps 默认 `duration=0.3` + `EaseOutCurve` 构造期快照，未走 motion token (ui/display/animated_props.py:91)
- F-PRIM-15 [P2] Scrollbar / Splitter 无 compact 收缩档 (ui/_metrics.py:1247-1296)
- F-PRIM-16 [P2] Effects 文档缺「边框 vs 阴影」「透明度可访问性」使用边界 (effects/border.py:1-33)
- F-PRIM-17 [P3] AnimatedProps `repeat` 构造期即启动 controller：reduced/off 下 `is_animating` 假阳性 (animated_props.py:156-157)
- F-PRIM-18 [P3] GridView 对分数几何/负偏移 `int()` 截断 (grid_view.py:331)
- F-PRIM-19 [P3] Splitter 线宽 / 命中 pad 为 render 字面量
- F-PRIM-20 [P3] Container.alignment setter 无相等守卫 (ui/layouts/container.py:188-194)
- F-PRIM-21 [P3] Wrap `run_spacing < spacing` 无校验/告警 (ui/layouts/wrap.py:41-42)
- F-PRIM-22 [P3] §4.10 建议「高亮新增行」未落地也无文档说明 (ui/control_flow/for_each.py:268-360)

### 06 展示组件 A
- F-DA-15 [P2] Icon 默认 size 16.0 是字面量，不随字号/compact；尺寸档 12/14/16/20/24 未约束 (ui/display/icon.py:47)
- F-DA-16 [P2] 4px 网格/令牌字面量：Tag 高 22、close 10、Button loading_gap 6/加载图标 12、Button min_width×1.5、Card (300,200)、Progress 首选宽 200、Badge 偏移 2/4/8、Divider 200/dash 5/3 (ui/_metrics.py:394)
- F-DA-17 [P2] Tag 长文本无截断/省略，可越出胶囊底并压住关闭图标 (ui/display/tag.py:454-474)
- F-DA-18 [P2] Button 长文本无省略/换行，受约束缩宽后文字越出背景 (ui/display/button.py:738-773)
- F-DA-19 [P2] Card 表面圆角用 `theme.border_radius`(6)，应为表面角色 `border_radius_lg`(8) (ui/display/card.py:236-240)
- F-DA-20 [P2] Card loading 用半透明遮罩而非 Skeleton，且内容仍可见/可点击 (ui/display/card.py:506-513)
- F-DA-21 [P2] Progress `font_size` invalidates="repaint"，但字号参与首选尺寸/布局 → 运行期改字号不重排 (ui/display/progress.py:51)
- F-DA-22 [P2] Progress indeterminate 未实现 `stop()` 兜底：运行时切 reduced/off 后 `_animation_active` 仍为 True (ui/display/progress.py:213-231)
- F-DA-23 [P2] Badge：状态点文本缺省时颜色为唯一通道；自定义 color 时文字恒白；processing 动效常量未 token 化 (ui/display/badge.py:429-457)
- F-DA-24 [P2] Badge 角标几何：2/4/8 字面量偏移、dot 与 count 垂直基准不一致、无 bg_container 描边环 (ui/display/badge.py:517-521)
- F-DA-25 [P2] Avatar：自定义像素尺寸字号不缩放；无 src/图片失败无占位图形 (ui/display/avatar.py:140-150)
- F-DA-26 [P2] Divider 长标题无溢出处理 (ui/display/divider.py:307-328)
- F-DA-27 [P2] Empty 默认图形是 Emoji（无法主题染色、跨平台字形差异），且 icon 48 越出 Icon 尺寸档 (ui/display/empty.py:27)
- F-DA-28 [P2] compact 覆盖缺口：Avatar / Card / Progress / Badge / Empty / Divider 无收缩档，字号缩而尺寸不缩 (ui/_metrics.py:1247-1386)
- F-DA-29 [P2] 交互 affordance / disabled 视觉：Tag（closable/checkable）与 Card（hoverable）无手型光标；Tag/Card 无 disabled 视觉 (button.py:497-511)
- F-DA-30 [P2] Statistic 强调数字缺 600 字重，且数字非 tabular（全库 Font 无数值等宽特性） (ui/display/statistic.py:438-442)
- F-DA-31 [P2] Text 默认行高取平台实测/估算（+6/+8），未接 `line_height_*` token
- F-DA-32 [P2] 动效档位：Wave 0.4s、Badge processing 1.2s 不在 GUIDE §2.5 三档（0.1/0.2/0.3） (theme.py:406)
- F-DA-33 [P3] icons.py 452 个工厂函数重复 `size: float = 16` 默认字面量 (ui/display/icons.py:463-487)
- F-DA-34 [P3] Text 缺 italic 与 tertiary/disabled 语义档（能力缺口；italic/tertiary 已于 2026-12-03 补，disabled 仍缺） (core/graphics.py:412-436)

### 07 展示组件 B
- F-DB-08 [P2] Collapse 内容区无内边距，内容紧贴标题/组边框 (ui/display/collapse.py)
- F-DB-09 [P2] Collapse 无组级边框/圆角，组表面与卡片语言不一致 (ui/display/collapse.py)
- F-DB-10 [P2] Collapse 展开/收起布局动画落 BASE_LAYER 视觉组（§5#19 口径待确认） (ui/display/collapse.py)
- F-DB-11 [P2] Collapse 无 compact 收缩档 (ui/_metrics.py · `_apply_compact_tables`)
- F-DB-12 [P2] Descriptions bordered 模式每格 `radius=0`，与表面圆角体系冲突 (ui/display/descriptions.py)
- F-DB-13 [P2] Descriptions 长文本缺省略/换行，列宽按字符启发式估算 (ui/display/descriptions.py)
- F-DB-14 [P2] Timeline 间距 20/6/50 不在 4px 网格 (ui/_metrics.py · `timeline_metrics`)
- F-DB-15 [P2] Timeline 空态缺失（无 Empty/说明/下一步） (ui/display/timeline.py)
- F-DB-16 [P2] Timeline 无 compact 收缩档 (ui/_metrics.py · `_apply_compact_tables`)
- F-DB-17 [P2] Tree 空/错误状态静默（无 Empty/错误说明） (ui/display/tree.py)
- F-DB-18 [P2] Upload 错误只显示「失败」，无原因/重试通道 (ui/display/upload.py)
- F-DB-19 [P2] Upload 无 compact 收缩档 (ui/_metrics.py · `_apply_compact_tables`)
- F-DB-20 [P2] Carousel 切换 0.5s 字面量，未入动效例外表/`motion_duration` (ui/display/carousel.py)
- F-DB-21 [P2] Carousel 空占位固定 400×200，窄容器溢出 (ui/display/carousel.py)
- F-DB-22 [P2] Carousel 无 compact 收缩档 (ui/_metrics.py · `_apply_compact_tables`)
- F-DB-23 [P3] Carousel 圆点/切换指示器几何为绘制期字面量（与 10×10 命中问题同源） (ui/display/carousel.py)
- F-DB-24 [P3] Collapse 组圆角/边框为绘制期字面量，未全部入 metrics (ui/display/collapse.py)

### 08 Table
- F-TB-08 [P2] hover 行底色 `fill_tertiary` 而非 `fill_secondary`；表头无可视 hover (render_mixin.py:1959-1964)
- F-TB-09 [P2] compact 无 Table 收缩档（字号缩、行高/内边距不缩） (_metrics.py:1105-1159)
- F-TB-10 [P2] 数字无统一格式化出口：无千分位/精度/等宽，空值为空串而非 `-` (column.py:116-121)
- F-TB-11 [P2] 表面 token 角色耦合：表尾/进度轨道/图片占位用 `bg_layout` (render_mixin.py:1376)
- F-TB-12 [P2] Table 不画自身容器表面与圆角 (render_mixin.py:1268-1327)
- F-TB-13 [P2] 条件格式默认取语义色（data_bar=success、color_scale=error→success） (cells_mixin.py:161-162)
- F-TB-14 [P2] 长文本 Tooltip 锚点在冻结/右冻结列错位 (render_mixin.py:893-899)
- F-TB-15 [P2] `font_size_xs`(10) 越界用于常规信息 (render_mixin.py:1878-1885)
- F-TB-16 [P2] 空态实现品质：仅一句文案、无引导；几何固定不裁剪 (render_mixin.py:1982-1990)
- F-TB-17 [P2] 展开三角热区 14px 宽（短边 <24）；三角/排序指示器为手绘字面量几何 (table.py:726-743)
- F-TB-18 [P2] 4px 网格/度量偏差：`tree_indent=15`、`expand_arrow_gap=6` 与渲染期字面量几何 (_metrics.py:1107)
- F-TB-19 [P2] 字体宽度估算常量绑定 14px，与字号档（compact 12 / 覆盖）解耦 (table.py:59-62)
- F-TB-20 [P3] 死条件/死常量/死方法 (render_mixin.py:887-889)
- F-TB-21 [P3] demo 用 emoji 承担空态图标 (examples/display/demo_virtual_table.py:280)

### 09 表单输入类
- F-IN-04 [P2] Input 控件圆角 4（应为 6） (input.py:306-310)
- F-IN-05 [P2] Input addon 与主体各自完整边框/圆角，拼接处双边框、内角不连续 (input.py:911-947)
- F-IN-06 [P2] borderless 变体仍填充 `bg_container` (input.py:2519-2527)
- F-IN-07 [P2] error/warning 焦点外环 alpha 26（10%），与 antd `colorErrorOutline` 6% 及 `_picker_base` 15 不一致 (input.py:30-34)
- F-IN-08 [P2] Input read_only 行为与视觉：hover 边框仍动画、clear 死 affordance、拖拽选择被禁 (input.py:2492-2512)
- F-IN-09 [P3] Input 细节：单行 placeholder 硬截断无省略号、clear 槽位恒预留、图标尺寸字面量 (input.py:2581-2590)
- F-INN-02 [P2] InputNumber 无键盘步进；数字无等宽（tabular）支持 (input.py:1508-1511)
- F-INN-03 [P2] 步进按钮几何字面量（4.0/2/1.0/wrap-1），无 pressed 态 (input_number.py:506-512)
- F-INN-04 [P3] InputNumber compact 不缩 stepper_width；覆盖 disabled property 使基类 `enabled` 只读失真 (_metrics.py:1247-1296)
- F-TR-04 [P2] Transfer 面板圆角 4（表面应 8）、穿梭按钮圆角 4（控件应 6） (transfer.py:451-457)
- F-TR-05 [P2] Transfer 表头用页面级表面 token `bg_layout`，且 `radius=0` 表头覆盖面板上边框/圆角 (transfer.py:446-448)
- F-TR-06 [P2] Transfer 表头/行文本用 `font_size_lg`(16)，正文基准 14、行高 28 偏紧 (transfer.py:467)（2026-12-03 已改 `font_size_base`=14）
- F-TR-07 [P2] Transfer 长标题/长项文本无省略与 Tooltip（硬裁剪） (transfer.py:546-552)
- F-TR-08 [P2] 穿梭按钮无 hover/pressed 态；按钮几何 32/36/28/20/4 字面量且 render 与 hit 各写一份 (transfer.py:598-649)
- F-TR-09 [P2] 自绘滚动条命中仅 6px 宽、无 hover 加深/动效，未复用 Scrollbar 设施 (transfer.py:558-596)
- F-TR-10 [P2] 自绘勾选框与 Checkbox 组件 token 漂移（14 vs 16、border_secondary vs border、item 级 disabled 不变色） (transfer.py:498-499)
- F-TR-11 [P2] Transfer/InputNumber metrics 存在 4px 网格半步值（10/30/14/22） (_metrics.py:972-979)
- F-TR-12 [P2] Transfer compact 覆盖不全（只缩表头/行高） (_metrics.py:1284)
- F-TR-13 [P3] Transfer 窄宽无降级/最小尺寸，表头计数文本无溢出保护 (transfer.py:398-407)
- F-SYS-01 [P2] 本域可操作小件统一缺 pressed/active 视觉反馈 (input.py:2727-2794)

### 10 选择器类
- F-SEL-07 [P2] 三个下拉面板表面：圆角 4（应 8）+ 仅 1px 描边无阴影，与同域 DatePicker 面板不一致 (select.py:565-579)
- F-SEL-08 [P2] 下拉字号档位失效：Select 面板忽略 size 档，TreeSelect 树行固定 14 (select.py:477-479)
- F-SEL-09 [P2] 选项 hover 底色用 `fill_tertiary`，与 GUIDE §3.2「hover `fill_secondary`」字面冲突 (select.py:517-532)
- F-SEL-10 [P2] Select 触发器圆角 4（控件应 6）、hover 边框用 `primary`（应 `primary_hover`），与 Cascader/TreeSelect 不一致 (select.py:1574-1581)
- F-SEL-11 [P2] 长文本：Cascader 选项行硬裁切无省略/Tooltip；Select 多选 chip 截断无 Tooltip (cascader.py:227-229)
- F-SEL-12 [P2] 面板 padding 不一致且 metrics 含半格值（10/6/18/2）：Select 面板零 padding、内容出血 (select.py:565-572)
- F-SEL-13 [P2] 动效不一致：仅 Select 有箭头旋转/hover 过渡；Cascader/TreeSelect 箭头静止、行 hover 瞬变 (select.py:267-318)
- F-SEL-14 [P2] Cascader 加载态仅一行「加载中…」文本：无 primary 指示器、无 2s 阈值、无取消 (cascader.py:36)
- F-SEL-15 [P2] compact 覆盖不全：Select 仅缩行高、Cascader 较全、TreeSelect 仅缩面板高 (_metrics.py:1247-1277)
- F-SEL-16 [P2] disabled 视觉三组件不一致：背景 `fill_quaternary` vs `fill_tertiary`、disabled 占位 `text_disabled` vs `text_placeholder` (select.py:1525-1526)
- F-SEL-17 [P3] 判据性字面量/常量与 pressed 态缺失：`_CLOSE_ICON=10`、`_PLUS_WIDTH=30`、chip 高 16/24/10、箭头 12、对勾 3.5/2.5 (select.py:88-90)
- F-SEL-18 [P3] 细节一致性与键盘残余：Cascader 键盘首行跳过高亮、Cascader/TreeSelect 清空仅 hover 可见 (cascader.py:1275-1279)

### 11 Picker 家族
- F-PK-06 [P2] 布局尺寸字面量未走 metrics：默认宽 180/240/280、清空 12、header 标题高 24、图标 14、Range 图标间距 6 (form/timepicker.py:305-306)
- F-PK-07 [P2] compact 覆盖不全：date_panel / time_panel 无收缩档，trigger padding 不缩 (ui/_metrics.py:1247)
- F-PK-08 [P2] RangePicker 触发器与 Date/TimePicker 是两套视觉实现（无外环、手型光标、hover/清空差异） (form/range_picker.py:176-189)
- F-PK-09 [P2] Picker 家族两套浮层动效姿态：scale 0.98/circ vs scale 0.8/quint (form/_picker_base.py:48-56)
- F-PK-10 [P2] 区间高亮为 24×24 间隔方块（非 antd 连续条带）；hover 预览端点误用实心 primary (form/_calendar_panel.py:585-593)
- F-PK-11 [P2] 月/年视图忽略 min/max/disabled_date：禁用日期在月/年视图无禁用态 (form/_calendar_panel.py:604-631)
- F-PK-12 [P2] disabled 触发器仍响应 hover（Date/Time），与 Range 行为不一致 (form/_picker_base.py:937-944)
- F-PK-13 [P2] 清空图标默认色 `text_tertiary`、hover `text`，比 antd 清空态强一档 (form/_picker_base.py:678)
- F-PK-14 [P2] 面板 header 导航箭头默认 `text_secondary`（antd 为 `colorText`），层级偏弱 (form/_calendar_panel.py:122)
- F-PK-15 [P3] 选中格文字用 `theme.white` 而非语义 `text_light_solid` (ui/theme/theme.py:302-305)
- F-PK-16 [P3] 浮层面板同时画 1px `border_secondary` 与次级阴影（antd popup 仅阴影） (form/_picker_base.py:918-925)
- F-PK-17 [P3] 极窄窗（<300）日历面板无降级：宽度被夹取但格子仍按 276 固定排版 (form/_calendar_panel.py:840-855)
- F-PK-18 [P3] 死参数/兼容常量/注释漂移 (_picker_base.py:48-49)
- F-PK-19 [P3] 公开导出的 Calendar / TimePanel 无自身表面容器 (form/_calendar_panel.py:857-860)
- F-PK-20 [P2] RangePicker 触发器长文本截断无 Tooltip (form/range_picker.py:115-123)

### 12 选择控件 / Form
- F-C4-05 [P2] pressed/active 态普遍缺失：Checkbox/Radio(普通)/Switch 的 `_pressed` 只赋值不参与绘制，Segmented 无 pressed (checkbox.py:367)
- F-C4-06 [P2] Checkbox/Radio 标签宽度用字符数启发式（0.6×font_size）而非测量文本，长标签会溢出/被硬裁 (checkbox.py:598-607)
- F-C4-07 [P2] Checkbox/Radio 勾选过渡时长取 0.3s（slow 档）作组件内部过渡，档位越权 (checkbox.py:466-476)
- F-C4-08 [P2] Slider 布局字面量：默认宽 200、show_value +40、marks 高 18、刻度偏移 +2/+3、`+10` (slider.py:435-440)
- F-C4-09 [P2] Slider hover/drag 时 handle 填充实心化（`bg_container`→`primary`），与 antd「仅描边加强 + 4px 半透明光晕」不一致 (slider.py:466-469)
- F-C4-10 [P2] Slider 无 tooltip / 值浮层（antd 默认悬停/拖拽显示数值） (slider.py:448-542)
- F-C4-11 [P2] Slider disabled 时填充段与轨道同为 `fill_tertiary`、handle 无描边且与轨道对比低 (slider.py:459-462)
- F-C4-12 [P2] Segmented `item_padding_x` 11/14（compact 7/9）不在 4px 网格 (_metrics.py:1076-1080)
- F-C4-13 [P2] Segmented thumb 用 `shadow_light_color` 填充矩形伪造 1px 阴影（阴影 token 角色耦合，暗色易失效） (segmented.py:432-444)
- F-C4-14 [P2] disabled 语义色规范冲突：Checkbox / Radio(普通) 选中态被中性色覆盖；Rate 禁用保持原色但无禁用外观 (checkbox.py:628-631)
- F-C4-15 [P2] FormItem 校验中（VALIDATING）无任何视觉反馈；success 仅改文案色、无图标通道 (form.py:816-836)
- F-C4-16 [P2] compact 档缺失：Checkbox/Radio/Switch/Slider/Rate 几何尺寸不随 compact 缩；Form/FormItem/FormList 无 metrics 表 (_metrics.py:1247-1386)
- F-C4-17 [P2] Switch disabled 用固定 alpha 166（≈65%）近似，未走主题 token (switch.py:374-379)
- F-C4-18 [P3] 死代码：`hit_test` 的 disabled 守卫不被命中路径调用；Switch `_is_interaction_blocked` 未使用 (core.py:1579-1598)
- F-C4-19 [P3] Rate `read_only` 使用 `CursorType.NO`（not-allowed），与 disabled 同光标，且无只读视觉线索 (rate.py:272-279)
- F-C4-20 [P3] Slider 值文本精度按 `step>=1 ? 0 : 1` 位数硬编码，无千分位/等宽 (slider.py:552-553)
- F-C4-21 [P3] Rate 在 `render()` 中调用 `_sync_motion_targets()`（渲染期启动动画副作用） (rate.py:322-323)

### 13 反馈 / 浮层
- F-FB-09 [P2] 反馈 metrics 含非 4px 网格值 (_metrics.py:985)
- F-FB-10 [P2] compact 收缩档缺失（Modal/Drawer/Notification/Message） (_metrics.py:1247-1386)
- F-FB-11 [P2] Tooltip 行高 18 且为渲染期字面量（应为 12/20） (tooltip.py:601)
- F-FB-12 [P2] Popover / Popconfirm 排版与面板细节偏离 antd (popover.py:501-502)
- F-FB-13 [P2] Alert 面板圆角/描述字号与 antd 偏离，长文本不换行 (alert.py:358)
- F-FB-14 [P2] Notification 渲染期字面量（关闭按钮 18px 中心、描述行高 24）与标题不换行 (notification.py:245)
- F-FB-15 [P2] 图标尺寸档不统一（18 图标 / 关闭 14 与 16 混用） (dialog.py:362)
- F-FB-16 [P2] 关闭件实现三套、hover 反馈不一致 (display/icon.py:105)
- F-FB-17 [P2] Popover `width` metric 未被消费，构造默认 200 为字面量 (_metrics.py:1042)
- F-FB-18 [P2] Skeleton 子件圆角/表面 token 与暗色观感 (skeleton_parts.py:406)
- F-FB-19 [P3] 文档漂移：Alert docstring 列了不存在的 `DEFAULT` 类型 (alert.py:221)
- F-FB-20 [P3] Tooltip 无阴影（浮层 elevation 缺失） (tooltip.py:677-689)
- F-FB-21 [P3] 类字面量常量与死细节（Drawer 800×600 回退、paint_bounds 专用偏移） (drawer.py:385-386)

### 14 导航
- F-NAV-13 [P2] 浮层表面只有 1px 描边、无阴影（Menu 弹层 / Dropdown / ContextMenu） (_menu_panel.py:496-505)
- F-NAV-14 [P2] Dropdown 浮层圆角 4（表面角色应 8），且与 Menu 弹层 8 不一致 (dropdown.py:79)
- F-NAV-15 [P2] Menu 选中底色在弹层与 inline 两种形态圆角/内缩不一致 (_menu_panel.py:552-568)
- F-NAV-16 [P2] Menu inline 缩进 `indent` / `base_indent` = 20（antd inlineIndent 24；§2.3 明列 20 为禁用魔数） (_metrics.py:895-896)
- F-NAV-17 [P2] Menu inline 图标后文字偏移 22，弹层/水平为 24（跨形态不对齐） (menu.py:1860)
- F-NAV-18 [P2] Menu inline 子菜单箭头不随状态色（恒 `theme.text`），箭头 x 用字面量 20 (menu.py:1879-1882)
- F-NAV-19 [P2] 4px 网格半步偏差集合（导航域 metrics 内 6 / 2 / 10 / 9 / 18 / 22） (_metrics.py:890)
- F-NAV-20 [P2] Steps 几何：`number_size=8` 作数字文本宽会裁两位数；图标槽 20/10 字面量；圆点 28 vs antd 32 (steps.py:296-301)
- F-NAV-21 [P2] Steps finished 与 active 圆点同为主色实心，仅靠 ✓/数字区分 (steps.py:276-281)
- F-NAV-22 [P2] Breadcrumb 链接/分隔符色值与 antd 不一致，无折叠省略，链接命中 <24，行高字面量 18 (breadcrumb.py:116)
- F-NAV-23 [P2] Pagination small 档字号 10px（`font_size_xs`），低于 antd 最小 12 (_metrics.py:817)
- F-NAV-24 [P2] Pagination 禁用箭头用 `text_tertiary`（antd textDisabled）；组件 disabled 时活跃页码被中性化 (pagination.py:760-768)
- F-NAV-25 [P2] Tabs：整体 disabled 仍显示手型光标；card 未激活底用 `fill_secondary`；line 模式每标题绘 `bg_container` 可能出条带 (tabs.py:87-88)
- F-NAV-26 [P2] compact 覆盖缺口：pagination / steps / breadcrumb / dropdown 无收缩档（导航域仅 3 个有） (_metrics.py:1242-1282)
- F-NAV-27 [P2] Steps 可点击但无 hover 视觉（`_hovered_step` 仅用于光标），且始终可点 (steps.py:117)
- F-NAV-28 [P2] Pagination `total=0` 仍渲染页码「1」（与 antd 隐藏不一致，推断） (pagination.py:190-194)
- F-NAV-29 [P3] 导航组件无 GUIDE_design §4 逐组件规范与原型映射条目（§5 #1/#2 文档缺口）

### 15 文档 / 示例
- F-DOC-01 [P2] Table 示例有 `empty_tip`，缺 loading/error 示例（2026-12-03 已补：demo 按钮演示两态） (examples/display/demo_virtual_table.py)
- F-DOC-02 [P2] Select/Input 示例有 disabled，缺 focus 演示（2026-12-03 已补：request_focus / Tab） (examples/form/demo_select.py、examples/form/demo_input.py)
- F-DOC-03 [P3] 3 处 docstring 锚点（`icon.py:62` / `svg.py:55` / `fullscreen.py:69`）非实现行 (docs/GUIDE_design.md §4)
- F-DOC-04 [P3] §2.2 `perf_overlay.py:512-514` 锚点数值不符（FPS xxl 实际 `:548`，标签 10 非 12） (docs/GUIDE_design.md §2.2)
- F-DOC-05 [P3] §4.1「轴 12」实为 10px (docs/GUIDE_design.md §4.1)
- F-DOC-06 [P3] §4.4 `overlay_opacity` 锚点在 `_loading_base.py:49` 而非 `:81-92` (docs/GUIDE_design.md §4.4)
- F-DOC-07 [P3] §4.6 `bg_layout` 锚点在 `fullscreen.py:171-175` 而非 `:69` (docs/GUIDE_design.md §4.6)
- F-DOC-08 [P3] §4.10 两处展示行漂移 (docs/GUIDE_design.md §4.10)
- F-DOC-09 [P3] §7 行数口径 26 vs 22 未统一 (docs/GUIDE_design.md §7)
- F-DOC-10 [P3] 其余 12 份 GUIDE_* 未互相引用（孤岛化） (docs/)
- F-DOC-11 [P3] README 组件目录漏 `MediaQuery`/`Command`/`CommandSet`/`AnimatedProps`/`Index`/`Provider`/`ErrorBoundary` (README.md)
- F-DOC-12 [P3] §0 自研组件清单漏 `Spin`（2026-12-03 已修） (docs/GUIDE_design.md §0)
- F-DOC-13 [P3] 三主题示例存在但无「组件×主题×状态」截图/矩阵证据 (examples/core/demo_theme.py)

### 16 基础设施
- F-INFRA-01 [P2] overlay 显隐曲线硬编码，绕过 `motion_curve()` 主题 easing token (ui/overlay/component.py:322-323)
- F-INFRA-02 [P2] Drawer 无 ESC 关闭路径，服务文档却承诺 `keyboard` 参数（组件归属 feedback 域） (ui/services/drawer.py:63)
- F-INFRA-03 [P2] 宿主焦点陷阱「只清空、不进入/不归还」：barrier 浮层开关后焦点管理不完整 (ui/overlay/host.py:973-1024)
- F-INFRA-04 [P2] Shortcuts 冲突不可诊断 (ui/shortcuts.py:297-313)
- F-INFRA-05 [P2] Loading 服务非阻塞遮罩 alpha 用自造系数 0.7 (ui/services/loading.py:118)
- F-INFRA-06 [P2] `loading_metrics()` 无 compact 档：compact 下全屏 loading 的 spinner/gap 不缩 (ui/_metrics.py:930)
- F-INFRA-07 [P3] `COMMAND_DESTROY_DELAY_MS = 350` 字面量与 `duration_slow` 耦合 (ui/overlay/component.py:59)
- F-INFRA-08 [P3] `_AnimatedOverlayBase` 主题 token 兜底字面量 0.2s (ui/overlay/component.py:343-346)
- F-INFRA-09 [P3] 浮层放置间距字面量 4.0（`gap`/`margin`）未入 metrics (ui/overlay/anchored_panel.py:63-64)
- F-INFRA-10 [P3] `hidden_pose` 动效几何字面量（scale 0.8 / dy 8px） (ui/overlay/anchored_panel.py:46-48)
- F-INFRA-11 [P3] RouterView 切换不主动处理焦点（依赖卸载清空） (ui/core.py:1332-1336)
- F-INFRA-12 [P3] `App.pump_once()` 嵌入路径不刷新系统 reduced-motion 偏好 (ui/application.py:226-228)

## 附录 C：审计工作目录与复现

本次审计的 16 份域报告、规范协议、扫描基线与对抗复核为会话中间产物（未提交仓仓库），其 P0/P1/P2/P3 结论已全部汇总到本报告 §四–§七 与附录 B；分域明细可在需要时按同一方法重跑。
- 扫描基线（本报告 §三）：等价扫描命令如下。
  - 硬编码色：`Get-ChildItem -Recurse src/tiny_gui/ui -Filter *.py | Select-String '#[0-9a-fA-F]{6}'`
  - 字重：`… | Select-String 'weight\s*=\s*700|weight\s*=\s*500'`
  - focus 注册：`… | Select-String 'focus_manager\.register\('`
  - 时长字面量：`… | Select-String 'duration\s*=\s*[0-9]'`
- 若 `docs/GUIDE_design.md` 后续更新，请同步修正 §4/§7 锚点与 §7 行数（当前 22 行）。

---

## 附录 D：执行记录（2026-12-01 起）

本报告 §12 的执行已按批次落地，每批独立提交并满足 §12.4 DoD（ruff 0 / mypy 0 / pytest 全绿）：

| 批次 | commit | 内容 |
|:---|:---|:---|
| P0 空/加载/错误三态 | `81294a59` | Chart/Table/Transfer/Select/TreeSelect + `ui/_empty_state.py`；`examples/display/demo_empty_state.py` 扩展 |
| P1-A(1) | `ef0e4942` | 字重 700→600 + `Text.bold`；浮层 secondary 成组阴影 + 表面圆角 8；`ui/_focus_ring.py` / `ui/_hit_area.py` 基础设施 |
| P1-A(2) | `6db4e289` | 展示/反馈/导航/树表/Console/选择控件焦点 + 键盘 + 命中（10 个测试文件 180+ 用例） |
| P1-A(3) | `46ac81ac` | Rate/Segmented/Select/Picker/Input 件/Transfer/Upload/Carousel/Collapse（80+ 用例） |
| P1-B | `8247ae3f` | disabled 闸门（Chart/Console/Scrollbar/Splitter/ListView/GridView/Segmented/Effects.Disabled）、校验态双通道、浮层焦点协议（`sync_focus_trap`）、Picker 键盘、Fullscreen 退出、Image 预览（150+ 用例） |
| P2 收尾 | `814e9c84` + `f818401a` | Chart 表面圆角 8 + 图例 swatch 独立圆角、Effects Background/Border/Shadow 圆角、Console 复制反馈/等宽/滚动条热区、Table 三角热区/排序字号、Pagination 空数据/禁用色/小档字号、Steps hover、Table 树缩进/箭头间距 4px 网格、GUIDE_overlay 焦点归属与 ModalMask 文档 |
| P2 残余 | `2f38f26c` | Picker 面板 Tab 焦点作用域（`OverlayHost.set_focus_scope` 非 barrier 协议）、Chart compact 度量表、Scrollbar 轨道/滑块圆角同源、Table 进度条字号 + 条高独立 metrics、三角/排序指示器几何 metrics 化、Effects 使用边界文档 |
| 用户确认项 | `7cc96911` | Chart 分类色与语义色分离（`chart_colors` HSV 色相派生）、暗色表面跟随（`_surface_color` = background_color / bg_layout）、Steps 无 `on_change` 点击闸门、Container 表面角色（默认圆角 + 可选 shadow）、ListView 行高/分割线/hover（opt-in）、GridView gutter/内边距/自动减列、Scrollbar/Splitter compact 档、D2D/Headless Path 圆角钳制 |
| 收尾细节 | `83eedbb3` | Steps 键盘一致性、Container setter 守卫、AGENTS/CHANGELOG 文档对齐 |
| P2/P3 残余三 | `17e94119` | Table（表面 token/容器表面/条件格式/冻结 Tooltip/空态）、展示组件（Card Skeleton/Progress/Badge/Avatar/Empty/Tag）、Console「跳到最新」、Shortcuts 冲突诊断、导航（Steps 三态与几何/Breadcrumb/Tabs/compact）、Chart 系列形状标记、GridView 取整、ForEach 新增行高亮 |
| 基础设施残余 | `4f98619b` | Loading 遮罩默认 bg_mask + overlay_opacity、loading compact、浮层销毁延迟/兜底时长/overlay metrics（gap/margin/hidden_pose）、RouterView 焦点迁移、App reduced-motion 刷新 |
| 展示 compact 补档 | `a50a735b` | Avatar/Card/Progress/Badge/Empty/Divider compact 档（schema + 消费改造 + 28 用例） |
| 空态通道统一 | `5d6f14bc` | `EMPTY_GRAPHIC` 哨兵 + `draw_empty_graphic` 共享矢量插画：`Empty` / `create_empty_view` / `draw_empty_state` 三条通道同一图形与度量；Chart/Table/Transfer/Select/TreeSelect 默认空态不再画 Emoji；Table 空态图形字号改 `empty_metrics()["icon_size"]`、显式图标色 `text_quaternary`（与 Empty 同源） |
| 残余项收口 | `fe6cdc79` + `5ca58874` | Avatar 已知扩展名文件头校验（坏文件更早落占位）、Card 回退首选尺寸 300×200 → `card_metrics()`、Badge status 文本估算走 `estimate_text_width` + `text_width_ratio` metrics、`_render_color_scale` alpha → `table_metrics()["color_scale_alpha"]`、Tabs `_TabAddButton` 死 `cursor` 属性改 `set_cursor(HAND/ARROW)` |

- 审计执行最终门禁（2026-12-02）：`ruff check src tests examples` 0、`mypy src` 0（267 文件）、`pytest` **10324 passed / 33 skipped**（审计基线 9231 passed；上一轮 10273 passed / 72 skipped）。
- 视觉变化确认：§12.3 决策 ①–③、⑤–⑨ 已由用户于 2026-12-01 确认；本附录「用户确认项」的 4 项视觉/行为修复与「全部继续」指令由用户于 2026-12-02 明确确认执行。决策 ④（hover 底色）于 2026-12-03 确认：按 antd 分型——控制项 `fill_tertiary`、其他可点击件 `fill_secondary`；仅修正 GUIDE §3.2，组件现状不变。
- 已全部落地的残余：F-CON-08/10、F-INFRA-04/05/06/07/08/09/10/11/12、F-PRIM-18/20/22、F-TB-11/12/13/14/16/22、F-DA-20/21/22/23/24/25/27/28/29、F-NAV-20/21/22/25/26、F-CHART-18。
- 2026-12-02 第二批（「空态通道统一」+「残余项收口」）落地：Empty/`_empty_state` 三通道同源、Avatar 文件头校验、Card/Badge/色阶/Tabs 字面量与死属性清理（见上表）。
- 2026-12-03 文档收尾：补录附录 B 的 07/15 两域 30 条（与 §一 P2 185 / P3 56 对齐）、自研视觉计数统一为 10、修正 §五复核计数与 §12.2/§九-4 过时陈述、清理 `F-INFRA-13+` 悬空引用、决策 ④ 按 antd 分型落规范；本次仅文档改动。复跑门禁：`ruff` 0、`mypy` 0（267 文件）、`pytest` **10285 passed / 72 skipped**（真实窗口/可选依赖测试未启用；与上条 10324/33 的差额即 skip 口径）。
- 2026-12-03 图片错误通道（用户确认「扩展渲染器错误通道」）：`IGraphicsContext.draw_image` 返回 `ImageDrawResult(ok, reason)`；D2D / headless / 测试 SpyContext 已实现；Avatar 在渲染器解码失败时同帧回退占位并缓存失败结果，不再逐帧重试；新增 conformance 契约与 Avatar 回归用例。复跑门禁：`ruff` 0、`mypy` 0（267 文件）、`pytest` **10289 passed / 72 skipped**。
- 2026-12-03 headless 设计矩阵（用户确认「只补 headless 矩阵」）：新增 `tests/headless/test_design_matrix.py`，覆盖 4 主题（light / dark / light-compact / dark-compact）× 41 组件状态 + 7 交互组件 × hover/focus，共 **220 用例**；断言布局完成、产生绘制调用、不抛异常；不替代真机像素级视觉走查。复跑门禁：`ruff` 0、`mypy` 0（267 文件）、`pytest` **10509 passed / 72 skipped**。
- 2026-12-03 P3 收口（用户确认「两项都修」）：Text 新增 `italic`（Font 已有能力，构造 / property / 测量 / 绘制透传）与 `TextType.TERTIARY`（映射 `text_tertiary`，`type=` 与 `color="tertiary"` 均可用）；Table `icon_set` 图标槽 20 → `table_metrics()["icon_slot"]`；新增 Text 4 用例 + icon_set 宽度断言。复跑门禁：`ruff` 0、`mypy` 0（267 文件）、`pytest` **10513 passed / 72 skipped**。
- 2026-12-03 §7 范围决策（用户确认「保持现状」）：GUIDE_design §7 维持 22 行，仅覆盖自研组件 + 全局；antd 控件的状态 / 空态 / 命中 / 焦点缺口保留在本报告与 §3/§8，不并入 §7。
- 2026-12-03 antd 推断项核对（用户确认「尝试联网核对」）：经 jsdelivr 镜像核对 antd 6.7.2 源码 4 项——Transfer 表头/条目 `fontSize`=14（原 16）、Steps 标题 `fontSizeLG`=16 / 描述 `fontSize`=14（原 12/10）、Segmented 轨道/选项圆角 6/4（sm 4/2、lg 8/6；原统一 4）、Notification `marginEdge`/offset=24（原 16）；已修正并补 4 条回归用例。复跑门禁：`ruff` 0、`mypy` 0（267 文件）、`pytest` **10516 passed / 72 skipped**。
- 2026-12-03 Text disabled 语义档：`TextType.DISABLED` 映射 `text_disabled`，`type="disabled"` 与 `color="disabled"` 均可用（只改语义档，不改变 base `disabled` 的交互闸门）；补 2 条用例。
- 2026-12-03 示例缺口收口：Table demo 空表加 loading/error 按钮；Select/Input demo 加 focus / Tab 示例；Console/PerfOverlay 标注初始空态与样本；Chart demo 已覆盖 8 类图 + P0 三态（§九-5 原「七态全无」描述过时）。
- 2026-12-03 Text/examples 复跑门禁：`ruff` 0、`mypy` 0（267 文件）；`pytest` 全量 **10513 passed / 72 skipped**，另有 5 个 Windows 剪贴板用例因系统 `OpenClipboard` 被独占失败（排除 `clipboard` 后 **10502 passed / 72 skipped / 16 deselected**）；剪贴板失败与本次改动无关，重跑仍复现。
- 仍保留的已知项（低优先/需外部条件）：
  - **F-CON-01 Console 组件级空态视图**仍未实现：当前空 Console 为空白表面；demo 已标注初始空态，组件内空态视图待后续。
  - **真实 Windows 后端交互 / 像素级视觉走查**需人工环境（headless 矩阵已覆盖 4 主题 × 状态的渲染 smoke；像素级观感仍需真机确认）。
  - **系统剪贴板被独占**：当前会话 `OpenClipboard` 失败，`test_windows_platform_features.py` 的 5 个剪贴板用例失败；与本次改动无关，待环境释放后复跑。
  - 附录 B 未单独编号的其它 P3 观察（零散、无影响面），后续随组件改动顺带清理。
