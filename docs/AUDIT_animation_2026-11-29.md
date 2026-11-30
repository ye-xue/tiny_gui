# 动画效果差距审计（tiny_gui vs Ant Design v6）

> 审计日期：2026-11-29 · tiny_gui 0.19.0 · antd 参照 **v6.7.2**（npm `latest`，2026-11-29 核对）
> 复核说明：初版按 v5.24.0 核对；v6 发布后已按 **v6.7.2** 重新核对 motion token / keyframes / 关键组件样式。
> 结论：**v6 的动效体系与 v5 基本同源**（seed token、8 条缓动、fade/zoom/slide/move/collapse keyframes 均未变，Wave 保留，Tabs ink bar / Modal zoom / Dropdown slide 均保留），因此差距清单不变；v6 新增的 2 项能力已并入本文：① 组件级 `prefers-reduced-motion` 降级；② Message/Notification 重构为统一列表 + 折叠堆叠（stack）过渡。差异明细见 §4.4。
> 性质：**只读审计，未修改 `src/`**。结论均为静态读码 + antd 源码核对，未做真机逐像素对比。
> 口径：「差距」只算 antd 内置、且本仓缺失或弱化的效果；antd 本身没有动效的组件不列为差距（见 §3.5）。
> 本仓动画架构约束以 [AGENTS.md §8](../AGENTS.md) / [GUIDE_animation.md](GUIDE_animation.md) 为准。

---

## 0. 结论摘要

**基础设施不缺，缺的是组件层落地和三类机制。** 本仓已有 Flutter 风格动画三层（`AnimationController` / `CurvedAnimation` / `Tween`+`ColorTween`）、`AnimatedProps` 隐式动画组件、帧节拍单通道、分层渲染逐帧脏标记和循环动画暂停协议；问题不在能力，而在**约 3/4 的组件没有任何内置动效**，且缺少支撑这些动效的公共基元。

按影响面排序的三类结构性缺口：

1. **状态过渡缺失（面积最大）**：hover / focus / active / checked / selected 全部是 render 分支瞬时取值，全仓没有一个组件做颜色/尺寸过渡；而 antd 几乎每个控件都有 `transition: 0.1s–0.3s`（Button/Tag/Input/Checkbox/Radio/Switch/Slider/Rate/Card/Tabs/Menu/Pagination 等）。
2. **入场/退场组合缺失**：antd 弹层默认是「zoom 或 slide + fade」的正交组合；本仓只有 Message/Notification（slide+fade）、Menu 子面板（zoom+fade 0.1s）做到了，Modal 只有 fade，Tooltip/Popover/Popconfirm/Dropdown/Select/Cascader/TreeSelect/RangePicker **完全没有**显隐动效。
3. **离场/增删/重排过渡缺失**：display 组件（Tag/Alert/Upload/Table 行/Tree 节点）没有「退出中」状态；控制流 `For` / `Show` / 路由切换无过渡；浮层里只有 Modal/Drawer/Message/Notification/MenuPanel 有退场。

配套的 token 层同样闲置：`theme.duration_*` 四档只有 Segmented 消费，`theme.easing_*` 三条零消费；`Curves` 缺 antd 的关键曲线；没有 `motion=false` 全局关闭动效能力，也没有 v6 的 `prefers-reduced-motion` 降级；`AnimatedProps` 在 `src/` 中零采用（只有定义与示例）。

**v6 复核结论（相对 v5 的增删）：** v6 没有删减或重做组件动效体系——Button/Switch/Modal/Tabs/Tooltip/Dropdown 的动效参数与 v5 一致，Wave 波纹仍在（且新增 `triggerType` / `colorSource` 配置），Modal 仍为 zoom+fade，下拉仍为 slide-up/slide-down。净变化只有两处：**（1）v6 在组件样式中内建 `@media (prefers-reduced-motion: reduce)` 降级**（Button/Switch 等已接入，`genNoMotionStyle`）；**（2）Message/Notification 重构为共享列表架构并新增折叠堆叠（stack）与高度过渡**。因此「差哪些动画」的清单以 v6 为准后**保持不变**，只额外增加 reduced-motion 一项。

**「现有基础能力够不够对齐 antd」的可行性评估见 §7。**

---

## 1. 当前已有的动画（现状清单）

| # | 能力 | 实现 / 证据 | 评价 |
|:--|:--|:--|:--|
| 1 | 浮层 fade 显隐 | `_AnimatedOverlayBase` 0→1 进度驱动 opacity，退场期间 visible 代理为真 | 机制最完整（可中断 + settled 回调），但只有 opacity 单维度，0.25s 硬编码 |
| 2 | Drawer 边缘滑入 | 按 placement 绘制期 translate ±面板尺寸 + mask alpha（`drawer.py:437-501`） | 基本对齐 antd；命中/热区未同步动画偏移 |
| 3 | Message 滑入/滑出 + 让位 | `NoticeMotion`（x/y/opacity/scale/clip pose，可中断 `move_to`），0.3s 贝塞尔 | 质量高；距离固定 64px、时长/曲线未 token 化 |
| 4 | Notification 边缘滑入 + 堆叠折叠 | 同 pose 机制 + 堆叠 scale/clip/opacity | 质量高；起点位移固定值而非卡片宽/高 |
| 5 | Menu 子菜单面板 zoom+fade | `MenuPanel` scale 0.85→1 + fade 0.1s，退场可回调 | 本仓唯一对齐 antd `zoom-big-fast` 的实现；未被 Dropdown/ContextMenu 复用 |
| 6 | Picker 浮层 fade | `_PickerOverlay` 0.2s opacity，淡出结束再 release（`_picker_base.py:43-181`） | 只覆盖 Date/TimePicker，RangePicker/Select 系未接入 |
| 7 | TimePanel 时间列吸附 | 0.15s Tween 写 `scroll_offset`，条目级布局根 | **布局动画正确范例**（ADR 0008） |
| 8 | Segmented 滑块 | x/w 双 Tween 0.2s，唯一消费 `theme.duration_base` 的组件 | 缺颜色过渡 |
| 9 | Collapse 展开 | 高度 progress 0.3s，逐帧 `request_layout`，render 按进度裁剪 | 合法布局动画；箭头无旋转、时长硬编码 |
| 10 | Progress indeterminate | 循环 Animatable + 逐帧 `request_repaint` + 暂停协议 | 确定态 percent 反而无过渡 |
| 11 | Skeleton active | 1.4s 透明度脉冲（repeat + auto_reverse） | antd 是渐变扫光，观感差异 |
| 12 | Spin / SimpleLoading / DotLoading | 旋转 / 呼吸循环 + 隐藏暂停协议 | 完整，无需补 |
| 13 | Scrollbar 自动淡出 | controller + listener 逐帧重绘 | 完整 |
| 14 | ListView `scroll_to` | AnimationController 驱动偏移 | 完整 |
| 15 | Button loading / Card·Statistic loading | 复用 Spin / Skeleton | 仅复用，非自身动效 |
| 16 | `AnimatedProps`（用户层） | 属性驱动隐式动画，支持数值/Color/元组/Alignment | **`src/` 零采用**，仅示例与测试 |

> `src/` 中真正持有 `AnimationController` 的组件级文件只有：`collapse.py`、`segmented.py`、`skeleton_parts.py`、`_notice_motion.py`、`overlay/component.py`、`_menu_panel.py`、`_picker_base.py`、`_time_panel.py`、`scrollbar.py`、`list_view.py`、`progress.py`、`_loading_base.py`。其余组件全部瞬时跳变。

---

## 2. 分域差距明细

优先级：**P0** = 高频控件/最明显跳变，优先补齐；**P1** = 值得做；**P2** = 锦上添花或需先补机制。
建议机制均只用现有设施：`AnimationController + CurvedAnimation + Tween/ColorTween`、`AnimatedProps`、绘制期属性（opacity/transform/clip/内部几何）、`theme.duration_*`。

### 2.1 展示类（display/）

| 组件 | 现状（证据） | antd v6 | 差距 | 建议机制（绘制期/布局期） | 优先级 |
|:--|:--|:--|:--|:--|:--|
| Button | 仅 loading 时复用 Spin（`button.py:126-138,600-602`）；hover/pressed 瞬时换色（`button.py:372-414,525-547`）；无 wave | `transition: all .2s`（hover/active 颜色过渡）；点击 wave 波纹；loading 图标 width/opacity 过渡 0.3s | 状态过渡 + wave | 绘制期：hover 进度 Tween/ColorTween；wave = 扩散圆半径 Tween + alpha ColorTween | P1 |
| Tag | 关闭直接 `visible=False`（`tag.py:218-223`）；hover / 关闭图标瞬时 | 整 tag `transition: all .2s`，关闭图标 color 0.2s | 状态过渡（关闭离场 antd 也无，待核实） | 绘制期 ColorTween | P2 |
| Badge | count/dot 变化只重绘（`badge.py:62-83,229-305`）；processing 为静态点 | 数字出现/离场 zoom 0.3s `easeOutBack`；processing 呼吸环 1.2s 循环；数字滚动 | 全缺 | 绘制期 scale+opacity；processing 用 repeat controller | P1 |
| Progress | 确定态 percent 瞬时改宽/弧长（`progress.py:71-81,309-313`）；不确定态已有循环（191-231） | 条宽/描边 0.3s `easeInOutCirc` 过渡；`status=active` 2.4s 流光 | 确定态缺过渡、缺流光 | 绘制期 Tween 插值 percent（render 本就算宽/弧长） | P0 |
| Skeleton | active 透明度脉冲 1.4s（`skeleton_parts.py:163-225`） | 1.4s 渐变扫光（background-position） | 观感形式差异 | 绘制期：叠加按进度平移的高亮带 | P2 |
| Collapse | 内容高度 0.3s（`collapse.py:67-70,191-196,353-366`）；箭头瞬时（414-434） | 高度过渡 + 箭头 rotate 0.3s | 缺箭头旋转；时长硬编码 | 绘制期：用已有 `item._progress` 驱动箭头角度（零新 controller） | P1 |
| Carousel | 切项只改索引 + `request_layout`（`carousel.py:274-283,345-351`）；测试断言不注册动画（`tests/ui/display/test_carousel.py:51`）；文档自认硬切（`GUIDE_implementation_patterns.md:910`） | react-slick 滑动/淡入（effect=scrollx/fade，约 0.5s） | 切换动画完全缺 | 绘制期：layout 全部 items，render 按 Tween 平移+clip 或淡入；**禁止逐帧 layout** | P1 |
| Image | 预览遮罩随 ModalMask fade（`image.py:506-513`）；换图瞬时 | 预览入场 zoom + 遮罩 fade（待核实） | 遮罩已有；入场缩放待核实 | 绘制期 scale | P2 |
| Upload | 列表增删瞬时重排（`upload.py:172-221`）；进度条瞬时（466-479） | 列表项 appear/leave 过渡；进度条复用 Progress 过渡 | 增删 + 进度过渡 | 进度=绘制期 Tween；行离场需「退出中」状态（见 §4.6） | P1 |
| Card | hoverable 阴影/边框瞬时（`card.py:402-410`） | `box-shadow` / `border-color` 0.2s 过渡 | hover 过渡 | 绘制期 ColorTween + 阴影参数插值（`paint_bounds` 已覆盖阴影） | P1 |
| Tree | 展开/收起瞬时重排（`tree.py:546-556`）；箭头瞬时（741-755） | antd Tree 默认无展开动画（rc-tree motion 未启用，待核实） | 非差距；可自增强 | 绘制期箭头旋转；行展开动画代价高（需布局根） | P2 |
| Table | 行展开瞬时（`virtual_table/table.py:626-644`）；排序图标瞬时 | antd 行展开/排序亦无动画（待核实） | 无明确差距 | 自增强：展开三角旋转（绘制期） | P2 |

### 2.2 表单类（form/）

| 组件 | 现状（证据） | antd v6 | 差距 | 建议机制 | 优先级 |
|:--|:--|:--|:--|:--|:--|
| Input | hover/focus/error 边框色瞬时切换（`input.py:2416-2445,1435-1447`）；无 focus 光影 | 边框/阴影过渡 + focus 外发光（`activeShadow`） | 状态过渡 + 缺光阴 | 绘制期：focus 进度 Tween + ColorTween + 外扩 ring（`paint_bounds` 外扩） | P0 |
| Select | open/close 直接 adopt/release（`select.py:1779-1829`）；箭头瞬时翻转；hover 行瞬时 | 面板 slide-up 0.2s（scaleY 0.8+fade）；箭头 rotate | 全缺 | 统一 AnchoredPanel pose 基座（见 §4.4） | P0 |
| Dropdown | 面板无显隐动画（`dropdown.py:341-356`） | slide-up / zoom | 全缺 | 同上 | P1 |
| Cascader | 面板直接 adopt/release（`cascader.py:964-987`）；自绘勾选瞬时 | slide-up；勾选沿用 Checkbox 动效 | 缺 | 同上 + 勾选 scale | P1 |
| TreeSelect | 面板直接 adopt/release（`tree_select.py:545-561`） | slide-up | 缺 | 同上 | P1 |
| RangePicker | 自有 `_RangeOverlay` 无任何显隐动画（`range_picker.py:34-81,733-755`） | picker slide-up | 缺（同族 Date/Time 已有 fade，未下沉） | 下沉 AnchoredPanel | P1 |
| DatePicker / TimePicker | 浮层 fade 0.2s（`_picker_base.py:43-181`）；视图切换瞬时 | slide-up（位移+透明度）；视图切换 antd 亦无过渡 | 缺位移段 | 在 render 加 translateY+scale(0.98→1) | P1 |
| Switch | thumb 位置直接由 checked 计算（`switch.py:299-311`）；轨道色瞬时；loading 无 spinner 视觉 | thumb 平移 0.2s + 轨道 0.2s + 按压拉伸；loading 旋转图标 | 全缺（含 loading 视觉） | 绘制期 progress Tween + ColorTween；loading 复用 Spin | P0 |
| Checkbox | 勾/半选直接画线（`checkbox.py:539-561,594-616`） | mark `scale(0→1)` 回弹（0.1s easeInBack + 0.1s delay）；框色 0.3s | 全缺 | 绘制期 scale/alpha 进度 | P1 |
| Radio | dot 直接画实心圆（`radio.py:530-546,558-566`） | dot `scale(0→1)` 0.3s `easeInOutCirc`；边框 0.2s | 全缺 | 同上 | P1 |
| Slider | hover/drag 瞬时换色（`slider.py:410-494`）；无 tooltip | handle hover 光圈 + tooltip 淡入 | 缺 | 绘制期 ring Tween（外扩 `paint_bounds`）+ 气泡 pose | P1 |
| Rate | hover 换色/半星裁剪（`rate.py:194-211,235-267`） | 星 hover `scale(1.1)` + 颜色 0.2s 过渡 | 缺 hover 缩放 | 绘制期 `ctx.scale` | P2 |
| InputNumber | stepper 显隐瞬时改槽宽（`input_number.py:475-491`） | handler 悬停淡入（绝对定位，不推布局） | 缺 + 布局跳动 | 固定槽位 + 绘制期 fade | P1 |
| Form / FormItem | 校验 help 只切 `visible` + `request_layout`（`form.py:738-753`） | explain 出现/消失轻量动效（待核实） | 缺 | **先绘制期** opacity+clip 揭示 + 一次性布局（base 层暂不宜逐帧布局，ADR 0008 v1） | P1 |
| Segmented | 滑块 0.2s 已有（`segmented.py:117-119,280-315`）；颜色瞬时 | 滑块过渡已有；文字/底色过渡 | 仅颜色过渡 | ColorTween | P2 |

### 2.3 反馈 / 浮层类（feedback/ + overlay/）

| 组件 | 现状（证据） | antd v6 | 差距 | 建议机制 | 优先级 |
|:--|:--|:--|:--|:--|:--|
| Modal / Dialog / ModalMask | 仅 opacity fade 0.25s（`dialog.py:591-609`、`modal.py:191-211`、`overlay/component.py:301-311`） | zoom（scale 0.2→1）+ mask fade，enter `easeOutCirc` / leave `easeInOutCirc`，0.2s | 缺缩放组合 | 升级 `_AnimatedOverlayBase` 为 pose（opacity+scale），绘制期 | P1 |
| Drawer | 边缘 slide + mask fade（`drawer.py:437-501`） | slide + mask fade | 基本对齐；命中/热区未同步偏移；0.3s 硬编码 | 动画偏移抽公共函数供 render/命中同源；时长 token | P2 |
| Tooltip / Popover / Popconfirm | 无动画：show→adopt、hide→release（`tooltip.py:422-452`、`popover.py:298-313`、`popconfirm.py:697-711`） | `zoom-big-fast`：scale 0.8→1 + fade，0.1s | 全缺 | 共享 `_AnchoredBubbleBase` pose；关闭 reverse 完成后再 release | P1 |
| Message | slide+fade+让位 0.3s（`message.py:266-277,126-140,307-321`、`_notice_motion.py`） | v6：与 Notification 共用列表架构，`notificationMotionOffset=64`；支持 stack 折叠占位 + 列表高度过渡（`height calc(.3s*2)`、`opacity/transform .1s`） | 基本对齐（64px 与 v6 token 一致）；**缺 stack 折叠形态与列表高度过渡**；时长/曲线未 token | 距离保留 64；补 stack 形态（绘制期 scale/clip）+ 列表容器高度过渡；时长读 token | P2 |
| Notification | slide+fade+堆叠折叠（`notification.py:140-195,312-330,459-477`） | v6：从边缘 move+fade；列表容器 `will-change: height, transform`，条目减少时 `height` 过渡；stack 折叠为 scale/clip/opacity | 基本对齐（stack 折叠已有近似实现）；缺列表高度过渡；起点固定偏移非卡片宽/高 | 保留 pose；补列表高度过渡；起点按卡片尺寸；时长 token | P2 |
| Alert | 关闭即隐藏（`alert.py:268-274`） | antd 关闭无离场动画（待核实） | 无明确差距 | 可选 fade 离场 | P2 |
| Fullscreen | 无动画（`fullscreen.py:96-109,199-208`） | antd 无对应组件 | 无对照 | 可选 fade | P2 |

### 2.4 导航类（navigation/）

| 组件 | 现状（证据） | antd v6 | 差距 | 建议机制 | 优先级 |
|:--|:--|:--|:--|:--|:--|
| Tabs | 指示条直接画 active tab 矩形（`tabs.py:847-860`）；切换重建标题 + `request_layout`；tab hover 瞬时 | ink bar `width/left/right 0.3s` 过渡；tab 文本/关闭图标 0.3s 过渡 | 缺指示条滑动（antd 签名动效）+ hover 过渡 | 绘制期 Tween(x,w)/(y,h) + `request_repaint`，参照 Segmented；禁止逐帧 layout | P0 |
| Menu（inline） | open_keys 只 `request_layout`（`menu.py:115-123,789-797`） | inline 子菜单 motion-collapse（height+opacity 0.2s） | 缺展开/收起 | 优先绘制期 clip+translate；高度 Tween 需布局根 | P1 |
| MenuPanel / ContextMenu | 入场 zoom+fade 0.1s（`_menu_panel.py:76-79,105-137,320-336`）；整体关闭无退场（736-744） | 弹层 zoom/slide + 关闭离场 | 缺整体关闭退场 | `close_all` 改逐面板 `animate_close`；render 守卫改 `open or is_closing` | P2 |
| Breadcrumb / Steps / Pagination | 无动效 | antd 亦基本无布局动效；Pagination hover 过渡待核实 | 无明确差距 | 可选 hover ColorTween | P2 |

### 2.5 无需对齐（antd 亦无内置动效，不必补）

Avatar、Divider、Empty、Text、Icon、Timeline、Statistic、Descriptions、Result、Chart、Transfer、InputHistory、Calendar 视图切换、Tabs 内容切换、浮层翻边定位（placement）、Tree/Table 行 hover、Alert 关闭、TimePanel 吸附（已是正确范例）。

---

## 3. 基础设施与机制差距

### 3.1 motion token 定义了但没人用

`theme.py:396-403` 定义了 `duration_fast/base/slow/slower = 0.1/0.2/0.3/0.4s` 与 `easing_default/enter/leave`。全仓：

- `duration_*` 仅 `segmented.py:117` 消费一次；
- `easing_*` **零消费**（且是 CSS 字符串，`CurvedAnimation` 需要 `CubicBezierCurve` 对象，没有转换层）；
- 组件内散落硬编码：0.1（`_menu_panel.py:77`）、0.15（`_time_panel.py:57`）、0.2（`_picker_base.py:43`）、0.25（`overlay/component.py:301`）、0.3（`_notice_motion.py:18`、`drawer.py:50`、`collapse.py:67`）、1.4（`skeleton_parts.py:166`）。

### 3.2 `Curves` 缺 antd 的关键曲线

`core/animation.py:343-359` 有 11 条曲线，缺 antd 动效依赖的：`easeOutCirc (0.08,0.82,0.17,1)`、`easeInOutCirc (0.78,0.14,0.15,0.86)`、`easeOutBack (0.12,0.4,0.29,1.46)`、`easeInBack (0.71,-0.46,0.88,0.6)`、`easeOutQuint (0.23,1,0.32,1)`、`easeInQuint (0.755,0.05,0.855,0.06)`。现状用二次 `EaseOutCurve`/`EaseInOutCurve` 近似，弹层/勾选/徽标的「回弹、收束感」做不出来。

### 3.3 无全局动效开关 / reduced-motion（v6 已有双重保障）

antd v6 有两条关闭动效的通道，本仓两条都没有：

1. **`theme.token.motion=false`**：把 fast/mid/slow 三档时长统一归零（`alias.ts`，v6.7.2 仍如此）；
2. **`@media (prefers-reduced-motion: reduce)`**（v6 新增）：组件样式统一注入 `transition: none; animation: none`（`components/style/motion/util.ts` 的 `genNoMotionStyle` / `genNoMotionRawStyle`，Button/Switch 等已接入），跟随系统级「减少动态效果」设置。

本仓无等价配置，也没有按系统设置降级的入口。补齐建议：Theme 增加 `motion: bool`（`False` 时所有动画启动点直接跳变终值），并由平台层查询系统「显示动画」偏好写入初始值。

### 3.4 浮层动效 4 套并行实现，公共基座缺失

| 实现 | 位置 | 覆盖 |
|:--|:--|:--|
| `_AnimatedOverlayBase`（fade） | `overlay/component.py:285-406` | Modal/Mask/Dialog |
| `NoticeMotion`（slide+fade+让位） | `feedback/_notice_motion.py` | Message/Notification |
| `MenuPanel` 内联（zoom+fade） | `navigation/_menu_panel.py:76-190` | Menu/ContextMenu |
| `_PickerOverlay`（fade） | `form/_picker_base.py:43-181` | Date/TimePicker |

而 `AnchoredPanel`（Select/Cascader/TreeSelect/Dropdown/RangePicker 共用的面板基类）**完全没有**显隐动效。建议抽 `ui/overlay/_motion.py`：单一 pose（opacity/scale/dx/dy/clip）+ 可中断 reverse + `on_settled` 回调，4 套实现迁移、5 个面板一次补齐。

### 3.5 `AnimatedProps` 零采用，且解决不了控件状态过渡

`ui/display/animated_props.py:68` 在 `src/` 中只有定义、docstring 与测试，没有任何实例。且它只能包裹**子组件**并写其属性，无法驱动组件内部状态（如 Button hover 底色）；也没有动画完成回调（只有 `is_animating`），display 层无法据此做离场收尾。因此「状态过渡」需要新增模式：组件内持有 state 进度（hover/focus/checked 0→1），controller listener 里逐帧 `request_repaint`，render 读取插值——`ColorTween` 走颜色、`Tween` 走尺寸/透明度。

### 3.6 无 appear/leave 通用机制

- display 组件没有「退出中」状态：Tag 关闭（`tag.py:218-223`）、Alert 关闭（`alert.py:268-274`）、Upload 行删除、Table 行展开收起都是瞬时结构变化；
- 控制流 `For` / `Show` / 路由切换没有过渡（`GUIDE_router.md:575` 的「路由动画」是让用户手写）；
- 浮层基类的 `visible` 代理 + `animate_close(on_done)` 模式已有两份同签名雏形（`_picker_base.py:84-114`、`_menu_panel.py:139-156`），但没有下沉成通用设施。

### 3.7 无 wave / ripple

antd v6 Button 仍在用 `Wave` 点击波纹（`components/_util/wave`，支持 `ConfigProvider.wave` 关闭，v6 还新增 `triggerType` / `colorSource` 配置）全仓零实现。低成本、高辨识度。

### 3.8 动画测试基线窄

有帧断言的只有浮层 / loading / collapse / segmented（`tests/ui/test_window_layers.py`、`tests/ui/feedback/*`、`tests/ui/form/test_segmented.py`）。新增动效应补：
1. 无 `animation_manager` 环境下直接跳变终值的降级路径；
2. 分层渲染帧 token 只含条目层、不含 `BASE_LAYER`、不新增 `mark_all_layers_dirty`；
3. 退场动画完成后引用/定时器清理。

---

## 4. antd v6 动效参数对照（补齐规格）

> v6.7.2 与 v5.24.0 的 token / keyframes 已逐文件核对：`seed.ts`、`theme/util/alias.ts`、`style/motion/{motion,util,zoom,slide,move,fade,collapse,index}.ts` 内容与 v5 同源（仅 `util.ts` 为 v6 新增 reduced-motion 工具）。下表参数在 v6 中同样成立。

### 4.1 Token（v6.7.2 源码核对）

| Token | 值 | 用途 |
|:--|:--|:--|
| `motionDurationFast` | 0.1s | 弹层 zoom-big-fast、Checkbox 勾选起始 |
| `motionDurationMid` | 0.2s | 大多数过渡（fade/slide/collapse/switch/button） |
| `motionDurationSlow` | 0.3s | Tabs ink bar、Progress、Badge 缩放、Tag/Checkbox 底色 |
| `motionEaseOutCirc` / `motionEaseInOutCirc` | `cubic-bezier(0.08,0.82,0.17,1)` / `(0.78,0.14,0.15,0.86)` | 弹层入场 / 退场 |
| `motionEaseOutQuint` / `motionEaseInQuint` | `cubic-bezier(0.23,1,0.32,1)` / `(0.755,0.05,0.855,0.06)` | slide 入场 / 退场 |
| `motionEaseOutBack` / `motionEaseInBack` | `cubic-bezier(0.12,0.4,0.29,1.46)` / `(0.71,-0.46,0.88,0.6)` | Badge / Checkbox 回弹 |
| `motion=false` | 三档时长归 0 | 全局关闭动效 |

### 4.2 基础 motion 语义

| Motion | 变换 | 时长 | 曲线（enter / leave） |
|:--|:--|:--|:--|
| fade | opacity | Mid | linear / linear |
| zoom | scale(0.2)↔scale(1) + opacity | Mid | easeOutCirc / easeInOutCirc |
| zoom-big / zoom-big-fast | scale(0.8) + opacity | Mid / Fast | easeOutCirc / easeInOutCirc |
| slide-up/down/left/right | scaleY(0.8)（或 scaleX）+ opacity | Mid | easeOutQuint / easeInQuint |
| move-up/down/left/right | translate3d(±100%) + opacity | Mid | easeOutCirc / easeInOutCirc |
| collapse | height + opacity | Mid | easeInOut |

### 4.3 组件级已核对动效

- **v6.7.2 已核对（源码 / npm 编译产物）**：Button 过渡为 `color/background-color/border-color/box-shadow/opacity .2s easeInOut` + loading 图标 `.3s` + **Wave 仍在**；Switch 轨道/handle/inner 均 `.2s ease-in-out` + 按压拉伸（-30%）；Modal = mask `fade` + 面板 `zoom`（enter `easeOutCirc` / leave `easeInOutCirc`，appear 时长 `motionDurationSlow=0.3s`，内部仍 `initZoomMotion(token,'zoom')`）；Tabs ink bar `width/left/right .3s`、tab 按钮 `all .3s`，下拉改用 slide-down/up 并按 placement 反向修正；Tooltip `zoom-big-fast`（0.1s）+ 容器 fade；Dropdown 菜单面板 slide-up/down/left/right + move + zoom-big，菜单项 `transition: all .2s`；Message/Notification 共享列表架构 + stack 占位过渡（`height calc(.3s*2)`、`opacity/transform .1s`、`notificationMotionOffset=64`）。
- **沿用 v5 核对（v6 未逐文件复核，token/keyframes 未变，预期一致）**：Tag `.2s`；Badge 数字 zoom `.3s easeOutBack` + processing 呼吸环 `1.2s`；Progress 条宽/描边 `.3s easeInOutCirc` + active 流光 `2.4s`；Checkbox 框 `.3s` + 勾 `rotate45 scale(0→1)` `.1s easeInBack`（delay .1s）；Radio 圈 `.2s` + dot `.3s easeInOutCirc`；Rate 星 hover `scale(1.1)` + `.2s`；Card hoverable `box-shadow/border-color .2s`；Select/DatePicker 下拉 `slide-up .2s`；Carousel 约 0.5s 滑动/淡入。

> antd 源码参考（v6.7.2；仓库体积 >50MB，部分路径 jsDelivr 会拒绝，改用 npm 编译产物 unpkg）：
> [seed.ts（motion token）](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/theme/themes/seed.ts) ·
> [alias.ts（motion=false 归零）](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/theme/util/alias.ts) ·
> [motion/util.ts（v6 新增 reduced-motion）](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/style/motion/util.ts) ·
> [motion/zoom.ts](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/style/motion/zoom.ts) ·
> [motion/slide.ts](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/style/motion/slide.ts) ·
> [motion/move.ts](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/style/motion/move.ts) ·
> [motion/fade.ts](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/style/motion/fade.ts) ·
> [motion/collapse.ts](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/style/motion/collapse.ts) ·
> [button/style](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/button/style/index.ts) ·
> [switch/style](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/switch/style/index.ts) ·
> [modal/style](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/modal/style/index.ts) ·
> [tabs/style](https://cdn.jsdelivr.net/gh/ant-design/ant-design@6.7.2/components/tabs/style/index.ts) ·
> [tooltip（unpkg）](https://unpkg.com/antd@6.7.2/es/tooltip/style/index.js) ·
> [dropdown（unpkg）](https://unpkg.com/antd@6.7.2/es/dropdown/style/index.js) ·
> [message（unpkg）](https://unpkg.com/antd@6.7.2/es/message/style/index.js) ·
> [notification（unpkg）](https://unpkg.com/antd@6.7.2/es/notification/style/index.js) ·
> [npm registry（确认 latest = 6.7.2）](https://registry.npmjs.org/antd/latest)

### 4.4 v5.24.0 → v6.7.2 动效差异（复核记录）

| 项 | v5.24.0 | v6.7.2 | 对本审计的影响 |
|:--|:--|:--|:--|
| motion token / 8 条缓动 | 见 §4.1 | **完全一致**（seed.ts 逐行核对） | 无 |
| fade/zoom/slide/move/collapse keyframes | 见 §4.2 | **完全一致**（含 zoom-big-fast=Fast、enter easeOutCirc / leave easeInOutCirc） | 无 |
| Wave 波纹 | 有 | **有**；新增 `triggerType` / `colorSource` 配置 | 仍是缺口，补齐时直接对标 v6 |
| reduced-motion | 仅 `motion=false` | **新增**组件级 `@media (prefers-reduced-motion: reduce)` → `transition/animation: none`（`genNoMotionStyle`，Button/Switch 等接入） | **新增缺口**（§3.3） |
| Modal | mask fade + 面板 zoom | 同（appear 0.3s，源码同构，仍 `initZoomMotion(token,'zoom')`） | 无（P1 结论不变） |
| Tabs | ink bar `.3s` | 同（`.ant-tabs-content` 等类名调整，动效不变） | 无（P0 结论不变） |
| Tooltip / 下拉 | zoom-big-fast / slide-up | 同（Tooltip 仍 `initZoomMotion(token,'zoom-big-fast')`；Dropdown 仍 slide+move+zoom-big） | 无（P1 结论不变） |
| Message / Notification | 各自实现 | **重构**：共享 list 架构 + 折叠 stack 占位 + 列表高度过渡（`notificationMotionOffset=64`） | **新增** Message stack 形态缺口、Notification 高度过渡缺口（§2.3） |
| motion 运行时 | rc-motion | `@rc-component/motion` v1.4（包名迁移，CSSMotion 机制不变） | 无 |
| 其它组件动效 | — | 抽查（Button/Switch/Modal/Tabs/Tooltip/Dropdown）未发现删改；其余沿用 v5 核对 | 无 |

---

## 5. 建议落地顺序

### 批次 0：机制底座（先做，否则每个组件重复造轮子）

1. **motion token 消费层**：`theme.duration_*` 动态读取（render/启动期读，不在构造器快照）；把 `easing_*` 字符串转 `CubicBezierCurve` 的工具（或直接换成 `Curve` 实例 token）。
2. **`Curves` 补齐 §3.2 六条曲线**。
3. **`ui/overlay/_motion.py` 统一 pose 基座**（opacity/scale/dx/dy/clip + 可中断 reverse + `on_settled`），迁移 `_AnimatedOverlayBase` / `NoticeMotion` / `MenuPanel` / `_PickerOverlay`，并把可选显隐动效下沉到 `AnchoredPanel`。
4. **状态过渡基元**：组件内 `_state_progress`（hover/focus/checked/selected）+ controller listener 逐帧 `request_repaint`，render 用 `Tween`/`ColorTween` 读插值；可先做 Button/Input/Checkbox 三个样板。
5. **动效开关**（主题 token / Theme 属性 `motion: bool`）：`False` 时所有动画启动点直接跳变终值；并由平台层查询系统「显示动画」偏好（对应 v6 的 `prefers-reduced-motion`）写入初始值。同时保留无 `animation_manager` 的降级路径。

### 批次 1（P0：高频控件/最明显跳变）

- Input focus 边框 + 外发光过渡；
- Switch thumb 滑动 + 轨道色 + loading 旋转；
- Select / Dropdown / Cascader / TreeSelect / RangePicker 下拉 slide-up 入场/退场；
- Tabs 指示条滑动（签名动效）；
- Progress 确定态 percent 过渡；
- Modal zoom + fade；Tooltip / Popover / Popconfirm zoom-big-fast；
- Button / Checkbox / Radio / Tag 勾选与 hover 过渡。

### 批次 2（P1：值得做）

- Carousel 切换（滑动/淡入）；
- Collapse 箭头旋转（零成本，用已有 progress）；
- Badge 数字 zoom + processing 呼吸环；
- Slider handle 光圈 + tooltip；
- Form 校验 help 动效（先绘制期揭示）；
- InputNumber stepper 淡入（固定槽位）；
- Menu inline 展开；
- Upload 列表增删 + 进度过渡；
- Card hover 阴影过渡；
- Rate hover 缩放；
- Drawer 偏移与命中同源、时长 token 化。

### 批次 3（P2：锦上添花/需要机制支撑）

- wave 波纹（v6 仍保留，可对标 `triggerType`/`colorSource`）；
- Skeleton 渐变扫光；
- Message/Notification：距离/时长 token 化、**Message stack 折叠形态 + 列表高度过渡**（v6 新增能力）、Notification 列表高度过渡；
- MenuPanel/ContextMenu 整体关闭退场；
- Tag/Alert/Fullscreen 可选离场；
- appear/leave 通用机制（`For`/`Show`/路由）；
- 文档：`GUIDE_animation.md` 补「组件动效矩阵」与状态过渡模式。

---

## 6. 实现红线（补齐时必须遵守）

1. **绘制期优先**：显隐、淡入淡出、缩放、让位、hover/checked 指示器只用绘制期属性（opacity/transform/scale/clip/内部几何），动画帧禁止 `request_layout()`（AGENTS §8.7、GUIDE_animation §6）。
2. **布局动画只在条目级布局根内**：滚动吸附、Collapse、条目内展开可以 `request_layout`（ADR 0008）；页面 base 层内部暂不拆更细布局根，Form help / 行展开优先绘制期揭示 + 一次性布局。
3. **逐帧失效义务**：直接 `Animatable` / controller listener 必须对变化区域 `request_repaint()`（AGENTS §8.5）；setter 驱动路径由子组件 setter 失效。
4. **绘制期变换三件套**：新增 transform/平移时同步 `paint_bounds()`、`find_component_at()`，对子树施加变换时置 `_allows_subtree_culling = False`（Drawer 审计遗留项）。
5. **退场动画不得实现 `is_animation_paused()`**（依赖 `on_end` 清理，暂停后永远无法移除，GUIDE_animation §5.1）。
6. **时长/曲线只读 token**，禁止新增 `time.time()` 手工插值、16ms interval 伪帧循环（AGENTS §8.4）。
7. **降级路径**：无 `animation_manager`（单测/未挂载）直接跳变终值；全局 `motion=False` 或系统 reduced-motion 时同样直接跳变。动画启动点统一走一个 `should_animate()` 判定，避免逐组件重复判断。
8. **验收**：动画稳定帧 token 只含条目层、不含 `BASE_LAYER`、`mark_all_layers_dirty` 不增加；补对应回归测试（参考 GUIDE_animation §6.2 的 layered 测试写法）。

---

## 7. 对齐 antd 的可行性评估：现有基础能力够不够？

> **结论：够，且不需要改动画内核 / 渲染抽象。** antd v6 的动效语义（fade/zoom/slide/move/collapse、状态过渡、入场退场、stack 折叠、wave、ink bar、focus 光晕等）都能用本仓现有设施 1:1 复刻，部分机制甚至更灵活（`TweenSequence` / `AnimationGroup` 比 CSS keyframes 表达力更强）。
> 但「够」不等于「免费」：有 **4 项通用设施必须先补**（否则每个组件重复造轮子），有 **2 个结构性边界需要先定范围**（否则会踩性能/架构坑），组件落地本身是最大工时。

### 7.1 已具备、可直接支撑对齐的能力（证据）

| 维度 | 现有能力 | 证据 |
|:--|:--|:--|
| 帧调度 | `FrameClock`（DwmFlush 对齐 vsync，空闲阻塞零 CPU）+ `AnimationManager` 作为 transient callback + delta 钳制（1/15s）+ 空闲自动停帧 + 最小化挂起/恢复 + 每窗口独立 | `core/frame_clock.py:19-99`、`ui/window/window_pipeline.py:295-412`、`ui/window/window_events.py:146-167` |
| 动画值系统 | `AnimationController`（forward/reverse/repeat/on_end）、`CurvedAnimation`、`Tween`/`ColorTween`、`TweenSequence`/`FlippedTweenSequence`、`Parallel/SequentialAnimationGroup`、任意 CSS 贝塞尔 `CubicBezierCurve` | `core/animation.py:343-903` |
| 绘制原语 | `save/restore`、`set_opacity`、`translate`/`scale`/`rotate(center)`/`set_transform`（6 参仿射，任意原点）、`clip_rect`/`clip_path`、圆角矩形/椭圆/弧/多边形/贝塞尔/路径、线性/径向渐变、`draw_shadow`/`draw_blurred_rect`/`draw_glow_effect`、位图离屏缓存 + blit | `platform/rendering.py:39-558`（`set_transform:371`、`draw_shadow:431`、`clip_path:487`、`create_bitmap_cache:512`） |
| 效果封装 | Opacity / Transform / ClipRect / ClipPath / Shadow / Border / Background / Visible；属性响应式 + `paint_bounds` + `find_component_at` 命中逆变换；`_allows_subtree_culling` | `ui/effects/transform.py:79-150`、`ui/effects/shadow.py:39-116` |
| 布局 | 单趟约束布局；Collapse 高度动画先例；浮层条目级布局根；虚拟滚动 | `ui/display/collapse.py`、`ui/overlay/host.py:889`（`relayout_anchored_entries(already_laid_out=...)`） |
| 主题 / 令牌 | 四层 token + `seeds` / `overrides` / `components` 扩展点；`duration_fast/base/slow/slower` 已定义 | `theme/theme.py:57-104,396-403` |
| 平台扩展点 | `ISystem` / `ISystemTheme` 薄接口，可加系统「减少动态效果」查询 | `platform/system.py:518-700` |
| 观测与验收 | 性能浮层（ANIM / 帧耗时 / FPS）、`perf_stats`、分层帧 token 测试桩、headless `pump_frame` | `ui/feedback/perf_overlay.py`、`tests/ui/_layered.py` |
| 中断 / 暂停 | controller 可 reverse；`NoticeMotion.move_to` 中途改目标（从当前 pose 续播）；浮层 visible 代理；loading 暂停协议 | `ui/feedback/_notice_motion.py:37-70`、`ui/overlay/component.py:285-406`、`ui/feedback/_loading_base.py:183-193` |

因此 antd 各类动效的**视觉表达都不存在"画不出来"**：zoom 用 `set_transform`（任意原点），slide 用 translate+clip，collapse 用 clip/高度，wave 用径向渐变 + `clip_path` 圆角裁剪，focus 光晕用 `draw_glow_effect`，stack 折叠用 `clip_path`+scale+opacity，ink bar 用 Tween(x,w)，Badge 数字滚动用绘制平移+clip，Skeleton 扫光用渐变。

### 7.2 必须先补的 4 项通用设施（组件代码之外）

1. **motion token 消费层 + 补齐 6 条 antd 曲线**：`theme.duration_*` 全仓只有 Segmented 消费一次（`ui/form/segmented.py:117`）；`easing_*` 零消费且是 CSS 字符串（需转 `CubicBezierCurve`）；`Curves` 缺 easeOutCirc/easeInOutCirc/easeOutBack/easeInBack/easeOutQuint/easeInQuint（§3.1/§3.2）。
2. **统一 overlay motion pose 基座**：现有 4 套并行实现（`_AnimatedOverlayBase` / `NoticeMotion` / `MenuPanel` / `_PickerOverlay`），而 Select 系共用的 `AnchoredPanel` 没有；抽 `ui/overlay/_motion.py` 后 5 个下拉面板一次补齐（§3.4）。
3. **状态过渡基元**：hover / focus / active / checked / selected 的 0→1 进度 + `ColorTween`/`Tween` 插值 + 逐帧 `request_repaint`。antd 是 CSS `transition` 声明式自动处理，本仓必须显式写；不抽公共模式则 20+ 控件各写一份。**`AnimatedProps` 不适合承担此职**（只能写子组件属性、无完成回调，见 §3.5）。
4. **appear / leave 延迟卸载机制**：display 组件（Tag/Alert/Upload/Table 行/Tree 节点）与控制流 `For`/`Show`/路由都需要"退出中"状态 + `on_settled` 后真正移除；现在只有浮层基类有该模式（§3.6）。
5. （附带小项）**`Transform` 增加任意原点**：antd `zoom-up/left/right/down` 和 Tooltip 气泡缩放以箭头侧为原点；现有 `Transform` 固定中心原点（`ui/effects/transform.py:83-98`），但 `ctx.set_transform` 已具备任意仿射能力，只差封装。

### 7.3 两个结构性边界（能力边界，需先定范围）

**A. 页面内布局动画 = 整 base 层重排。** ADR 0008 v1 明确「base 层内部不拆成更细的布局根（页面内布局动画仍整 base 重排）」（`docs/adr/0008-overlay-entry-layout-root.md:49`），全仓只有浮层条目级布局根（`overlay/host.py:889`）。
- 影响：Collapse / Form 校验 help / Tree·Table 行展开 / InputNumber 槽位这类**高度/位置变化**若发生在页面内容中，每帧 `request_layout()` → 整 base 布局 + 整层重绘；大页面会掉帧。antd 由浏览器做增量 layout，局部重排。
- 现有对策：浮层条目内做真布局动画（TimePanel 吸附是正确范例）；页面内优先绘制期（clip + 内部几何 + 一次性布局）。但**绘制期无法推动兄弟节点让位**——Collapse 类"把下方内容顶开"的动画不能只靠绘制期。
- 需决策：a) 接受页面内此类动效的布局成本（中等页面可行，需压测）；b) 扩展布局根（成本高：布局脏组 + 命中 + 滚动范围同步）；c) 对齐范围限定为「绘制期动效 + 浮层内布局动画」。

**B. 无合成器级 transform/opacity。** DComp 渲染器对 visual 只做 `SetContent` / `AddVisual` / `RemoveAllVisuals`（`platform/windows/dcomp_com.py:82-85`、`dcomp_renderer_impl.py:452`），没有 visual 级 `SetTransform`/`SetOffset`/`SetEffect`；所有动画帧都是 D2D 重绘（有 damage 局部更新）。
- 影响：小面积（Tooltip / Message / Button / Checkbox / ink bar）无压力；**大面积**（全屏 Modal/Drawer 内容每帧位移缩放、整页 fade）成本显著高于 antd 的 CSS transform/opacity；文本缩放需重新栅格化文本（比合成器缩放位图清晰但更贵）。
- 现有缓解：damage 局部更新 + `create_bitmap_cache` 离屏缓存（SVG、浮层圆角阴影已用；`ui/feedback/_shadow.py:1-10` 记录"逐帧重建 6 张卡片阴影约占单帧绘制 56%"）+ 短时长 0.2–0.3s 为主。
- 可选增强（只在"大面积动效"确有要求时做）：扩展 DComp visual 级 `SetTransform`/`SetOffset`（必要）与 `SetEffect`（透明度/模糊），属平台层增强，需真机验证设备兼容与 DPI。

### 7.4 工作量与风险判断

- **底座**：4 项通用设施 + 6 条曲线 + token 消费 + Transform 原点 ≈ 小到中等（单人 1–2 周）。
- **组件落地**：最大头。20+ 组件的状态过渡 / 入场组合 / 退场，每个都要守 §6 红线（绘制期、逐帧 `request_repaint`、`paint_bounds`/命中同步）并补测试。
- **风险最高**：7.3 的 A（页面内布局动画）与 B（大面积绘制动画）。建议先做一个**垂直样板**（Modal zoom+fade + Tooltip zoom-big-fast + Tabs ink + Switch 状态过渡）打通底座，再用性能浮层建立帧预算基线（16.6ms/帧；动画稳定帧只脏条目层、`mark_all_layers_dirty` 不增加），再批量推广。

**一句话**：动画内核和绘制能力**够用**（不需要重写 AnimationManager / 渲染器）；补的应是"工程化设施"和"性能边界内的取舍"，而不是底层能力。

---

## 8. 低性能设备上的动画卡顿风险评估

> 结论：**不能一概而论**。当前动画里，浮层内的小面积绘制期动画（Tooltip/Menu/Message/Notification/Picker）在低端设备上基本无感；但 **页面（base 层）内的持续动画**和 **整窗级绘制/布局动画** 有明确的掉帧风险，且风险随「页面组件数 × 动画面积 × 窗口物理像素」相乘放大。

### 8.1 成本模型（决定卡不卡的三层）

| 层 | 成本 | 关键事实 |
|:--|:--|:--|
| 动画计算 | 很低 | 基线上 100 个并发 `AnimatedProps` 的动画更新仅 **0.76ms/帧**（`baseline_e2e.json > e2e_anim_100 > perf_animation`）；Tier1 `S8_anim_100` 2.27ms（含帧循环与属性写入） |
| 布局 | 中 | 页面级布局动画每帧整窗布局：1000 Text 页 **4.7ms/次**（`e2e_flat_1000`）；ADR 0008 无头 300 Text 中位数 **5.8ms**；`e2e_mixed` 布局 P50 8.7ms |
| 绘制 | **主成本** | 依赖脏区粒度：浮层条目动画只重绘该条目表面；**base 层动画会重绘整个内容区**（视觉组粒度是浮层条目，不是页面子树），且绘制循环按视口剔除而非脏区剔除——脏矩形只用于表面局部光栅化，Python 仍会遍历并调用全部可见组件的绘制 |

两个放大器：
- **DComp 表面是整窗尺寸**（`dcomp_renderer_impl.py:569-571`），每个浮层条目一张全窗 BGRA8 表面：1366×768 ≈ 4.2MB、1920×1080 ≈ 8.3MB、3840×2160 ≈ 33MB/层；低端集显共享内存 + 多层同时存在时有内存/分配压力（打开浮层首次建表面 + 首次全表面绘制会有一次可感知的尖峰）。
- **脏区退化**：脏区 ≥ 表面 60% 时渲染器退化为整表面更新（`dcomp_com.py:66`）；绘制期变换（`_allows_subtree_culling=False`，如 `Transform`）会让脏区提示失效 → 整组重绘。

### 8.2 参考基线（非低端机，仅作换算锚点）

`examples/benchmarks/baseline_e2e.json`（2026-09-20，Win10 / **CPython 3.8.10 32-bit** / Intel Skylake / 1280×800；基线文件未记录具体渲染器，auto 在 Win10 上默认 DComp，强制 `d2d` 单层会更差）：

| 场景（均含 base 层动画） | avg 帧处理耗时 | P95 | 说明 |
|:--|--:|--:|:--|
| `e2e_anim_100`（100 个 AnimatedProps 无限往返） | 6.24ms | 6.61ms | 动画计算 0.76ms，其余是整页重绘 |
| `e2e_flat_1000`（1000 Text + 常驻动画 + 50ms 重布局） | 7.53ms | 11.56ms | 已接近 60Hz 预算（16.7ms） |
| `e2e_list_10k_scroll`（万项虚拟列表滚动） | 8.22ms | 8.69ms | 滚动/滚动动画本就吃掉半帧 |
| `e2e_mixed`（20 动画 + 滚动 + 500 文本重布局） | 17.19ms | **31.16ms** | 平均已超 60Hz 预算；`end_paint`（Present）尖峰 28ms，属 GPU/合成路径 |

换算：低端设备（Atom/Celeron/老 i3、集显、4–8GB、100%+ DPI）单核与 GPU 通常为基线机的 0.3–0.5 倍 → 上表场景帧耗时约 ×2–3；再加上高 DPI 使物理像素 ×1.5–2，整窗级动画很容易越过 16.7ms 掉帧线。

### 8.3 当前动画逐类风险

| 动画 | 每帧范围 | 低端风险 | 备注 |
|:--|:--|:--|:--|
| Spin / SimpleLoading / DotLoading（浮层或按钮内） | 条目/局部 | 低 | 绘制调用少 |
| 全屏 loading 遮罩（`window.loading`） | 整窗表面 | 中 | 每帧全窗遮罩 + spinner |
| Skeleton `active`（页面级） | 整个 base | **高** | 持续 60fps 脉冲 + 整页重绘 |
| Progress indeterminate（页面级） | 整个 base | **中高** | 条窄但整页遍历绘制 |
| Message / Notification | 条目表面 | 低 | 小表面 + 阴影 bitmap 缓存（`_shadow.py` 记录逐帧重建阴影曾占单帧 56%） |
| Modal / Dialog fade（遮罩全窗） | 整窗表面 | 中 | 0.25s×15 帧全窗 alpha；若加 zoom 变换再叠文本重栅格 |
| Drawer slide | 整窗遮罩 + 面板 | 中 | 0.3s |
| MenuPanel / Picker 浮层 | 小面板 | 低 | 0.1–0.2s |
| Segmented 滑块 | 整个 base | 中低 | 大页面时为一条进度条整页重绘 |
| Collapse 高度（页面内） | 整窗布局 + 整个 base | **高** | 复杂页面每帧布局 5–9ms + 整页重绘 |
| TimePanel 吸附 | 条目内布局 | 低 | 条目级布局根（ADR 0008） |
| ListView `scroll_to` / 滚动 | 视口布局 + base 绘制 | 中 | 基线滚动已 8.2ms |
| Scrollbar 自动淡出 | 整个 base（局部光栅化） | 中低 | 0.4s |
| 未来对齐 antd 的 hover/focus 过渡 | 整个 base × 每次交互 0.2s | **中高** | antd 是合成器局部过渡；本仓会触发 12 帧整页重绘，大页面/频繁 hover 是主要低端风险 |

### 8.4 低端设备特有的额外风险

1. **渲染器回退**：`auto` 在 Win8.1+ 且 D3D11 可用时用 DComp；DComp 初始化失败（远程桌面、老驱动）回退 **D2D 单层** → 任何动画都整窗重绘，风险显著上升（`TINY_GUI_RENDERER=d2d` 可复现最坏路径）。`begin_paint` 在硬件/WARP 间切换，WARP 软渲染全窗动画更慢。
2. **帧时钟回退**：`TINY_GUI_FRAME_CLOCK=timer` 走 `WM_TIMER`，受 15.6ms 系统节拍量化（16.7ms 帧会抖到 15.6/31.2ms）→ 动画节奏不均匀，观感即"卡"。
3. **无自适应降级**：当前没有帧率上限、动画降级、低端档位；`motion=false`/reduced-motion 也尚未实现（§3.3）。窗口可见但未聚焦时循环动画仍按 60fps 出帧（无浏览器式后台节流）。
4. **全窗表面内存与分配尖峰**：见 §8.1 放大器；低端/高 DPI/多层浮层同时打开时需关注。
5. **Present/合成尖峰**：`e2e_mixed` 在基线机已有 P95 31ms，主要来自 `EndDraw`/Present；低端 GPU 上更常见，属"CPU 算得完但提呈掉帧"。

### 8.5 如何确认与缓解

**确认（用仓库现有工具，在目标低端机跑）**：
- `uv run python -m benchmarks.bench_e2e --scenario e2e_overlay_anim --duration 10`（分层收益）、`e2e_anim_100` / `e2e_flat_1000`（base 层动画）、`e2e_list_10k_scroll`；
- 分别用 `TINY_GUI_RENDERER=dcomp|d2d` 对照，确认是否发生回退；
- 运行期开 `window.perf_overlay.show()` 看 `FPS / CPU / DRAW / P95 / JANK`，`JANK > 0` 即需处理。

**缓解（按性价比排序）**：
1. **脏区感知绘制裁剪**：现在 `_paint_clip_size` 只按视口剔除（`ui/core.py:942`），base 层动画仍遍历全树；把当前脏区矩形传给 paint 做子树裁剪，可把"整页绘制"降为"脏区附近绘制"——这是对齐 antd 高频过渡（hover/focus）的前提。
2. **禁止/限制 base 层持续动画**：Skeleton/Progress/Spin 等循环动画放进浮层条目（独立视觉组）或未来页面子层；页面内优先一次性/短时动画。
3. **布局动画限定在条目级布局根**（已有）；页面内 Collapse/help 用绘制期揭示或接受成本并压测。
4. **低端降级**：实现 `motion=false`/reduced-motion（§3.3），并提供"loading 指示器降帧"（如 30fps）；面积大的 fade/zoom 缩短时长。
5. **减少全窗表面**：浮层条目按实际面板范围分配表面、或对透明区域做更大粒度的复用（平台增强，需评估）。

---

## 9. 关闭动画 / 低耗档位的可行性

> **结论：可以，且建议在「批次 0 机制底座」就一起做。** 现在加是「一个策略模块 + 十几个判空点 + 一个终值落位 API」；等 20+ 组件动画全部写完再补，就要二次改所有动画启动点。

### 9.1 为什么现在加便宜：代码已有"无动画环境"降级分支

现有动画启动点普遍写成「拿不到 `animation_manager` 就直接跳终值/静态渲染」，例如：

- `_AnimatedOverlayBase._start_anim`：无 manager 时直接置进度为 0/1 并通知 listener（`overlay/component.py:370-380`）；
- `NoticeMotion.move_to`：无 window 时 `_tweens` 置终值并 `_finish()`（`feedback/_notice_motion.py:47-51`）；
- `MenuPanel.animate_close`：不可动画时返回 `False`，调用方立即摘层（`navigation/_menu_panel.py:149-156`）；
- `_PickerOverlay`：无 manager 直接跳变（`form/_picker_base.py:84-180`）；
- `Segmented._start_thumb_animation`：无 manager 时把 `_slide_x/_slide_w` 置 None、thumb 直接落在目标位（`form/segmented.py:286-292`）；
- `_SkeletonPulse`：未挂载时 `_pulse_alpha()` 返回 1.0（静态，`feedback/skeleton_parts.py:180-218`）；
- `_LoadingBase` / `Progress(indeterminate)` / `Scrollbar` / `ListView.scroll_to` / `Collapse`：同样有 manager 为空时的分支。

**把策略关闭映射到这些现有分支即可**：`if am is None` → `if am is None or not motion_enabled()`。全仓此类判空点约 14 处组件 / 23 个调用点，改动小、语义已被现有测试覆盖。

### 9.2 建议的档位与来源

| 档位 | 行为 | 用途 |
|:--|:--|:--|
| `full` | 全部动画（默认） | 正常 |
| `reduced` | 关闭过渡 / 入场 / 离场与装饰循环；状态变化直接跳终值；loading 显示静态指示 | 系统 reduced-motion、省电 |
| `off` | 同 `reduced`，且不注册任何 `Animatable` / controller，**零动画帧** | 低端机、远程桌面、测试 |

来源优先级：**程序化 API > 环境变量 `TINY_GUI_MOTION`（走 `platform/hints.py`）> 主题 `SeedTokens(motion=...)` > 系统设置（Windows `SPI_GETCLIENTAREAANIMATION`）> full**。

建议入口：新增 `ui/motion.py`（`MotionPolicy` + `should_animate()` / `animate()` / `start_loop()`），组件动画一律经此入口；`AnimationManager.register()` 再加一道兜底门禁。

### 9.3 能省多少（结合 §8 数据）

- **页面级循环动画**（Skeleton active / Progress indeterminate / Spin）：60fps → 0；低端机每帧 10–20ms 的整页重绘直接消失，空闲时不再唤醒 vsync 帧线程（省电最明显）。
- **入场/退场**（Modal 0.25s、Drawer 0.3s、Message/Notification）：每次交互省 12–18 帧整窗/条目重绘；低端约省 60–240ms CPU/次。
- **未来 hover/focus 过渡**：每次交互省 12 帧 base 层重绘（1000 节点页面基线 5–8ms/帧，低端更高）。
- **不省**：状态变化后的那一帧静态绘制、布局本身、首次创建整窗表面（§8.4）；关闭动画不能让复杂页面本身变快。

### 9.4 实现要点（避免踩坑）

1. **终值落位**：关闭不是"不启动"，而是"立即到终值 + 通知 listener + 触发完成回调"；否则 Modal 停在 opacity 0、Message 永不消失、Menu 关不掉。建议给 `AnimationController` 增加 `complete_immediately(direction)`（置终值、`active=False`、`_notify_listeners()`、触发 `on_end`），并复用现有 fallback 分支。
2. **`on_end` 清理语义**：`NoticeMotion._finish`、picker release、menu close 等依赖 `on_end`/完成回调；关闭模式下必须走这些回调（不能只 `stop()`）。
3. **循环动画静态化**：Skeleton 固定 alpha=1、Spin 固定角度、Progress indeterminate 静态条；**不注册**，避免帧循环持续。
4. **运行时切换**：增加 `AnimationManager.finish_all()`，关闭时立即收尾所有活跃 controller；直接 `Animatable`（loading 三件套 / Progress indeterminate / PerfOverlay）取消注册并保留静态画面；`off → full` 不自动补播。
5. **不能只靠 `am is None`**：策略关闭时 manager 仍存在；`AnimatedProps` 等先 `forward()` 再注册（`display/animated_props.py:238-241`），需在 `update()`/`_start_animation` 里显式判策略并直接写目标值。
6. **测试矩阵**：`off` 下 `has_active_animations()` 为 False 且不出帧；终值正确（Modal visible/opacity、Message 移除、Collapse 高度、Segmented 位置、Skeleton alpha）；运行时切换中途收尾；分层渲染无残留脏组；headless/无窗口路径不变。
7. **组件级 opt-out（可选）**：如 `Spin(animated=False)`；antd 只提供全局开关，建议先全局、组件参数后置。

### 9.5 与 antd v6 的差异（本仓可做得更彻底）

antd v6 `theme.token.motion=false` 只把 `motionDuration*` 归零，**Spin / Skeleton 这类硬编码 keyframes 动画未必停止**；另有 `prefers-reduced-motion` 媒体查询（§3.3）。本仓拥有帧循环，`off` 档可以做到「不注册、不推进、不出帧」，性能收益比 antd 的等价开关更彻底——前提是 §9.4 的终值落位与清理语义做对。

---

## 附录 A：实施记录（2026-11-30，按 §5 顺序落地）

> 状态：**已完成全部 4 个批次**（已提交 commit）。
> 质量门禁基线：`uv run ruff check src tests examples` 0 错误 / `uv run mypy src` 0 错误
> （264 文件）/ `uv run pytest` **9231 passed + 72 skipped，0 失败**。
> 测试增量：基线 8832 collected → 9303（**+471 用例 / +36 测试文件**）。

### A.1 批次 0：机制底座（已完成）

| 项 | 落地位置 | 说明 |
|:---|:---|:---|
| 6 条 antd 曲线 | `core/animation.py` | `ease_out_circ` / `ease_in_out_circ` / `ease_out_back` / `ease_in_back` / `ease_out_quint` / `ease_in_quint`；`Curves` 由 `type()` 改为类属性（mypy 可用）；`Tween(clamp=False)` 保留回弹越界值 |
| CSS 缓动转换层 | `core/animation.py` `curve_from_css()` | `cubic-bezier(...)` / 具名关键字 / `Curve` 直通，带缓存；主题 `easing_*` 新增 `*_curve` 属性 |
| 动效策略 | `ui/motion.py`（新） | `MotionTier(full/reduced/off)`；来源优先级：程序化 > `TINY_GUI_MOTION` > `SeedTokens(motion=)` > 系统 `SPI_GETCLIENTAREAANIMATION` > full；`should_animate()` / `motion_duration()` / `motion_curve()` / `lerp_color()` |
| 状态过渡基元 | `ui/motion.py` | `MotionValue`（可中断 0↔1 进度、逐帧 `request_repaint`、无窗口/关闭自动跳终值） |
| 统一浮层 pose 基座 | `ui/overlay/_motion.py`（新） | `OverlayMotion` + `OverlayPose`（opacity/scale/dx/dy/clip、可中断 reverse、`on_settled`、降级同步落终值） |
| 关闭动效 / 低耗档位 | `core/animation.py` / `ui/motion.py` / `platform/system.py` | `AnimationController.complete_immediately()`、`AnimationManager.finish_all()`、`register()` 兜底门禁；`ISystemTheme.is_reduced_motion()`；`App.run()` 启动期读取系统偏好 |
| 测试隔离 | `tests/conftest.py` | 每用例重置动效策略/系统偏好缓存（否则真实系统 reduced-motion 会跨用例泄漏） |

### A.2 批次 1（P0，已完成）

Input hover/focus 边框色 + activeShadow 环；Switch thumb/轨道色/loading Spin；Checkbox 勾选回弹 + 框底色；Radio dot + 边框；Tabs ink bar + hover/关闭图标；Progress 确定态；Button hover/pressed + loading 图标；Tag checkable hover + 关闭图标；Modal/ModalMask 遮罩 fade + 面板 zoom（0.2→1，命中逆变换）；Tooltip/Popover/Popconfirm zoom-big-fast（0.8→1 + fade，原点箭头尖端，退场 settled 后 release）；Select/Dropdown/Cascader/TreeSelect/RangePicker 面板 slide-up（复用 `AnchoredPanel`，含箭头 rotate 与选项行 hover）；`Transform` 任意原点（`ui/effects/transform.py`）。

### A.3 批次 2（P1，已完成）

Collapse 箭头旋转（复用既有高度 progress）；Badge 数字 zoom（`ease_out_back` + `clamp=False`）+ processing 呼吸环（暂停协议）；Card hoverable 阴影/边框；Rate hover scale + 颜色；Upload 进度条；Carousel 切换（0.5s 平移 + clip，全部 items 预布局）；Slider handle 光圈 + 颜色；InputNumber stepper 固定槽位 + fade（消除布局跳动）；FormItem help 绘制期揭示（一次性布局）；Date/TimePicker 浮层补 slide 位移段；Menu inline 展开/收起（clip + opacity + 箭头 rotate，布局点一次性）；Drawer 命中与绘制期偏移同源 + 时长 token 化。

### A.4 批次 3（P2，已完成）

Button wave 波纹（`ui/_wave.py`，0.4s，solid/filled）；Skeleton 渐变扫光（1.4s 循环，隐藏暂停）；Tag/Alert 关闭离场、Fullscreen 显隐 fade；Message v6 stack 折叠（默认关闭，与 antd `DEFAULT_STACK_CONFIG=false` 一致）+ 列表高度绘制期过渡、Notification 位移按卡片尺寸 + 折叠 + 高度过渡、`NoticeMotion` token 化；MenuPanel/ContextMenu 整体逐面板退场；`ui/_presence.py` 通用 appear/leave 基元 + `Show(transition=True)` 可选集成（默认关闭，保持既有立即卸载语义）；`AnimatedProps` reduced/off 直接写终值；loading 三件套 / Progress indeterminate 在 reduced/off 静态化（零帧循环）。

### A.5 有意偏差 / 未纳入本轮

1. **Input activeShadow** 用「外扩圆角矩形填充环」精确复刻 antd `0 0 0 2px rgba(...,0.1)`；未用 `draw_glow_effect`（D2D 径向渐变对宽扁输入框不等价）。`paint_bounds` 外扩、热区不变。
2. **未做**（审计判定的自增强/P2 可选项）：Segmented 颜色过渡、Tree/Table 展开箭头旋转（antd 无内置动效）、antd v6 Wave 的 `triggerType`/`colorSource`、Progress `status=active` 2.4s 流光、Slider tooltip（组件原本无该功能）。
3. **Message stack 默认关闭**（v6 默认 false），需显式 `stack=True` / 服务视图配置开启。
4. **页面内高度动效折中**（ADR 0008 v1）：Menu inline 展开一次性布局 + 绘制期揭示；收起保留展开布局、绘制期上移，settled 后一次性收缩；Form help 出现布局一次、收尾折叠一次。页面兄弟节点在状态点/收尾点让位，非逐帧高度动画。
5. **页面级状态过渡会整 base 层重绘**（Button/Input/Switch 等 0.2s）：审计 §8.3 已标风险，本轮未做脏区感知绘制裁剪（§8.5 缓解项 1），大页面 hover 频繁时仍是低端设备风险点。
6. **动画进行中的事件坐标**：模态/气泡/面板的 `find_component_at` 已按 pose 逆变换与视觉同源；但 handler 的 `event.local_x/local_y` 仍由框架按布局坐标给出（框架无事件坐标变换钩子），缩放/位移动画 0.2–0.3s 内最大偏差亚像素级，settled 后为 0。
7. **`_PickerOverlay`**（Date/TimePicker）保留自管 fade 生命周期（AnchoredPanel 兼容检测跳过重写生命周期子类），仅补位移段，未迁移到 `OverlayMotion`。
8. **动画测试口径**：分层渲染断言中，Picker 打开/关闭与触发器 Input focus/blur 过渡同帧发生，故 `TestPickerPanelFade` 允许该帧同时含 `BASE_LAYER`，但强化断言「无 BASE_LAYER 的帧必须恰好只含条目层」+ `mark_all_layers_dirty` 不增加。

### A.6 组件动效矩阵

完整「组件 → 动效 → 参数/曲线 → 机制」矩阵与新增动效的 5 项验收清单见
[GUIDE_animation.md §8.6/§8.7](GUIDE_animation.md#86-组件动效矩阵2026-11-30-落地状态)。
