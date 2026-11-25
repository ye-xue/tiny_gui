# Tiny GUI 组件实现审计报告（按 AGENTS.md）

> 审计日期：2026-11-23 · 代码版本：`tiny_gui 0.17.0` · HEAD：`5020b76`
> 审计对象：`src/tiny_gui/ui/**` 全部组件与相关基础设施
> 审计依据：`AGENTS.md`（组件红线 12 条 + 架构契约）、`docs/CHECKLIST_component.md`（43 项清单）
> 审计方式：静态代码审计（25 个子代理按域并行）+ 机械扫描（AST/正则）+ headless 行为复现 + 对抗性复核
>
> **处置记录：见 [§10](#十处置记录2026-11-25)。** 正文 §一–§九保留审计时点（`5020b76`）的原始结论；
> 2026-11-25 的复核结果、补修批次与剩余工作见 §10.1–§10.3。

---

## 一、结论摘要

**总体判断：架构契约与红线的主体落实良好，但"交互边界 / 生命周期清理 / 命中测试 / 运行期属性"四类缺陷集中，且现有 8193 个测试几乎全部未覆盖它们。**

| 维度 | 结果 |
|:---|:---|
| 质量门禁 | `ruff` 0 错误 · `mypy` 0 错误（256 文件）· `pytest` **8193 passed / 23 skipped**（70.6s） |
| 组件规模 | 155 个 `Component` 子类，其中 **125 个公开组件类**、114 个从 `tiny_gui.ui` 导出 |
| 审计覆盖 | 122 / 125 公开组件类（**97.6%**）；25 个文件域报告（含浮层宿主与窗口运行时）+ 2 份 P1 对抗复核 |
| 问题总量 | **359 条**：P1 **25** · P2 **162** · P3 **172** |
| P1 处置 | 组件 24 条：16 条已确认（对抗复核 9 + headless 复现 8 + 读码核对 4，去重后 16）· 3 条建议降级 P2 · 5 条待复核；另有 1 条窗口运行时 P1（读码核对） |
| 红线达标 | 12 条中 **4 条达标**（枚举/平台无关/浮层事件守卫/动画设施）、**8 条部分达标** |
| 文档一致性 | README 漏列 12 个导出组件；GUIDE 3 处与实现漂移；CHECKLIST 有 1 条与 AGENTS 自相矛盾 |
| 运行时 | 另有 1 条窗口运行时 P1：最小化后恢复不恢复帧循环（动画永久冻结，§8.1） |

**最严重的 6 个问题（建议本周修）**

1. `Table(summary=...)` 未显式给 height 时首次布局抛 `TypeError`，整表不渲染（`table.py:207`）。
2. `Collapse` 面板内容永不 mount、不可命中：放进去的按钮/输入框完全不响应（`collapse.py:85`）。
3. `Cascader` 面板列 `add_child` 两次、搜索结果列从不 `add_child`：幽灵子组件 + 搜索项点不动（`cascader.py:339/368`）。
4. `Input` 的 `addon_before/after` 传入组件时永不参与命中（`input.py:2352`）；`Table` 的 `custom_render`/展开区子组件同样收不到点击/hover（`events_mixin.py:758`）。
5. `Progress.indeterminate` 与 `_LoadingBase`（Spin/DotLoading/SimpleLoading）隐藏一次后动画永久冻结（`progress.py:223`、`_loading_base.py:173`）。
6. `Row/Column` 主轴 END/CENTER 对齐未把 spacing 计入内容宽度，END 时末项溢出 `spacing×(n-1)`（`_flex_container.py:240`）；`Tag.disabled` 仍可点击/关闭（`tag.py:276`）。

---

## 二、质量门禁与机械红线扫描

### 2.1 三条门禁（全部通过）

```text
uv run ruff check src tests examples   → All checks passed!
uv run mypy src                        → Success: no issues found in 256 source files
uv run pytest                          → 8193 passed, 23 skipped in 70.61s
```

> 门禁全绿说明"类型 / 语法 / 既有断言"层面健康，但 **P1 清单中的绝大多数行为缺陷没有任何测试覆盖**（见 §7）。

### 2.2 机械红线扫描（全量 `src/tiny_gui/ui`，可 grep 项）

| 检查项 | 规则 | 命中 | 结论 |
|:---|:---|:---:|:---|
| 硬编码颜色（`Color.from_rgb` / `"#RRGGBB"` 字面量） | 红线 4 / §6 | **0** | ✅ 全部走主题/resolver |
| `platform` 导入 / `ctypes` / 平台 API | §7 | **0** | ✅ 平台无关 |
| `threading.Timer` / `set_interval(cb, 16)` / `time.sleep` | §8.4 | **0** | ✅ 定时全部走 `timer_manager` |
| `time.time()` 手工插值 | §8.4 | 35 处 | ✅ 均为性能统计 / IME 时序 / 倒计时截止时间（白名单） |
| 旧浮层 API（`content_stack`/`overlay_manager`/`_overlay_layer_name`） | §13.5 | **0** | ✅ |
| 旧窗口 API（`get_current_window`/`set_current_window`） | §24 | **0** | ✅ |
| 数据节点 `children = []` 可变默认 | §14 | **0** | ✅ 全部 `None` |
| `_hex_to_rgb` 重复实现 | §16 | **0** | ✅ |
| `print` / `logging.getLogger` | 日志规范 | 0（非 docstring） | ✅ |
| `def paint()` 覆写（基类之外） | §18 | **0** | ✅ 仅 `core.py` 基类 |
| 枚举参数组件用 `convert_enum` | 红线 5 | 59 / 59 类 | ✅ 100% |
| `is_reactive` 导入 | §4 | 11 处 | ✅ 仅 `attributes.py`/`core.py` 绑定管道 + `control_flow/switch.py`（§11⑥ 豁免） |
| 子组件仅设 offset（未 `set_bounds_internal`） | §19 | 2 处 | ✅ 均为 `list_view` 虚拟滚动"视口外条目"豁免 |
| `get_absolute_position()` | §9.3 | 22 处 | ✅ 均为 `hit_test`/绘制/弹层定位，无事件 handler 手写换算 |
| `capture=True` | 红线 8 | 32 处 | ⚠️ 多数为 click/keydown/wheel 拦截（合法）+ **Dropdown hover 用捕获阶段（见 P2）** |
| `paint_bounds()` 覆写 | 红线 2 | 仅 **10 个组件** | ❌ 多个越界绘制组件缺失（见 P1/P2） |

### 2.3 属性声明机械扫描

- **118 个组件类**存在"构造参数没有对应 property"（红线 7 / §12）；其中 **39 个类缺 `child` 的 property**（`Badge`/`Card`/`Align`/效果器/`FormItem` 等），运行期替换 child 不生效或绕过 `add_child`。
- **50 个类**存在样式/尺寸参数默认非 `None`（红线 6 / §17）。其中枚举语义默认（如 `Alert(type=INFO)`）属允许；但 `Card(padding=16)`、`Console(border_radius=0.0)`、`Drawer(size="default")`、`Icon(size=16)`、`GridView(spacing=10)` 等具体值默认违反"样式默认 None + effective_xxx"。
- `effective_xxx` 出口已覆盖 59 个含枚举参数的组件，但存在**死出口**：`Select.effective_color` 无消费、`_BasePicker.effective_item_height/effective_column_width` 无调用方。

---

## 三、组件清单与覆盖情况

### 3.1 规模与分布

| 域 | 组件数（公开类） | 域 | 组件数 |
|:---|---:|:---|---:|
| form（表单） | 26 | display（展示） | 24 |
| feedback（反馈/浮层） | 21 | layouts（布局/滚动） | 19 |
| effects / overlay / control_flow / chart / window / 基类 | 35 | navigation（导航） | 8 |

### 3.2 测试与示例覆盖（交付协议第 9/10 条）

- 公开组件类 **120/125 有测试引用**；缺失 5 个均为内部辅助类（`AnchoredPanel`/`MenuPanel`/`PickerPanel`/`PickerFooter`/`ThemeListenerMixin`），可豁免。
- 公开组件类 **118/125 有 demo 引用**；7 个无 demo 的同上，属内部类，可豁免。
- `tests/example_smoke/demo_manifest.py` 与磁盘 demo 一致（有测试锁定），示例冒烟机制健康。
- 缺口：**所有 P1 缺陷均无回归测试**（Table 汇总行、Collapse 内容交互、Tag disabled、Switch 重挂载、Cascader 搜索点击、Progress/loading 可见性、Row spacing 对齐等）。

### 3.3 文档覆盖

- `README.md` 漏列 12 个已导出组件：`Actions` `Shortcuts` `DotLoading` `SimpleLoading` `Flexible` `Spacer` `Positioned` `LayoutBuilder` `OverlayComponent` `SkeletonImage` `SkeletonInput` `SkeletonNode`。
- 其余 107 个导出组件在 README 有说明（公开面基本完整）。

---

## 四、组件红线 12 条合规矩阵

| # | 红线 | 结论 | 关键证据 |
|:--|:---|:---:|:---|
| 1 | 布局 `layout(constraints)` 单趟、出口 `constrain`、子组件完整 `set_bounds_internal` | ⚠️ 部分 | Row/Column spacing 对齐溢出（P1）；`Badge` 忽略 tight 约束（实测 `tight(100,100)` 返回 20×20，P2）；`Container` margin 未参与子组件定位（P2）；`GridView/Wrap` 无界宽度用 10000 当真实宽度（P2）；`Padding/Flexible/Positioned/Spacer` 出口未写回闭合尺寸（P3） |
| 2 | render 局部坐标；越界绘制必须重写 `paint_bounds()` | ❌ 部分 | 全仓仅 10 个组件实现 `paint_bounds`；确认缺失：`Progress`（show_info 文本，P1）、`Chart`（图例/轴标签）、`Card`（hover 阴影）、`Text`（高度压缩）、`Upload`/`Carousel`（复核降级 P2）、`Picker` 焦点光晕（P3） |
| 3 | 视觉矩形与命中矩形分离、区域守卫、负坐标不 `int()` 截断 | ❌ 部分 | Tag 关闭图标 10×10 视觉=命中且 check 未守卫（P2）；Table 树箭头命中用未滚动前缀（P1）；Table 行命中缺 body 下界（P1）；Input addon / Table 子组件不进命中（P1）；Splitter 拖拽后 hover 判 0 宽（P2）；Scrollbar 未判左键（P2） |
| 4 | 颜色/字号/间距/圆角只读 token 或 `_metrics.py` | ⚠️ 部分 | **颜色 0 硬编码**（优秀）；但尺寸/间距硬编码集中在 `Badge` 6.0、`Timeline`/`Steps`、`Chart` 常量、`Table` 单元格 padding、`Scrollbar` 8/20/100、`Select`/`Menu`/`RangePicker`/`Card`/`Empty`/`Button` 图标间距等；`_metrics` 无 chart/timeline/steps/card/collapse/carousel/empty/breadcrumb/scrollbar/upload schema；3 处直读 Map token（`cascader`/`tree_select`/`_picker_panel` 读 `primary_hover`/`primary_bg`） |
| 5 | 枚举参数 `Union[Enum,str]` + `convert_enum`，不预留未实现成员 | ✅ 基本达标 | 59/59 类走 `convert_enum`；例外：`SliderStyle.BAR` 无实现被静默忽略、`CheckState` 死枚举仍导出、`Chart.index_axis` 为裸字符串（P3） |
| 6 | 样式/尺寸默认 `None` + `effective_xxx`，具体值优先 | ⚠️ 部分 | 50 类有非 None 样式默认（见 §2.3）；`Card` 无 `effective_padding`、compact 不收缩（P2）；`Statistic`/`TimePanel` 主题切换覆盖用户显式字号（P2/P3）；`select.effective_color` 死出口 |
| 7 | 所有构造参数有 property；回调运行期可替换 | ❌ 部分 | 118 类存在缺失，39 类缺 `child`；代表：`Tag.on_change`（赋值静默失效）、`Upload` 除 `file_list` 外全裸属性、`RangePicker.size/on_clear`、`Calendar.year/month`、`Collapse.expand_icon`、`Table` 7 个参数与 3 个只读回调、`For.key` 被 `Component.key` 遮蔽 |
| 8 | 便捷回调收 `Event`；容器 hover 用目标阶段 | ⚠️ 部分 | 回调签名问题已基本治理（TimePicker 等 5 次事故已修）；残留：`Dropdown` 的 `MOUSE_ENTER/LEAVE` 仍 `capture=True`（会收到子组件 LEAVE，靠 ENTER/延迟关闭抵消，脆弱）；Table/Collapse/Tag 自定义 handler 绕过 `_is_interaction_blocked`，`disabled` 无法拦截 |
| 9 | 沿 `logical_parent` 冒泡的面板事件先判 `event.target is not self` | ✅ 达标 | 历史事故（ContextMenu/RangePicker）已修复；本轮未发现新的面板 target 守卫缺失 |
| 10 | 动画用核心设施、`Animatable` 逐帧 `request_repaint`、浮层显隐用绘制期属性 | ⚠️ 部分 | 4 个 `Animatable` 均逐帧 `request_repaint`；但 `Progress`/`_LoadingBase` 的 `is_animation_active()` 混入 `visible` 被剪枝 → 隐藏后永久冻结（P1×2）；`For` 重复 key 泄漏（P1）；`Switch` 重挂载空白 + 分支未变仍执行 builder（P1/P2）；`Scrollbar` AUTO 淡出后 `_opacity` 不复位（P2） |
| 11 | 包装/效果组件布局透明代理 | ⚠️ 部分 | `AnimatedProps` 已修（3d9f362）；`Disabled` 仍改写约束（min 归零/max=inf）且强制写子组件 `disabled`（P2）；效果器 `child` 无 property、`add_child` 与 `_child` 双份状态（P2） |
| 12 | `disabled` 只禁交互、不覆盖语义色 | ❌ 部分 | Tag（P1：仍可勾选/关闭）、Collapse（P2：仍可展开、hover 手型）、Table（P2：完全忽略 disabled）、Image/Carousel/Tree（P2：自定义 handler 未判）、selection 禁用已选行换中性灰（P2）；`Rate` 历史 disabled 覆盖色问题本轮未复现 |

---

## 五、P1 问题清单（24 条）

> 状态图例：✅ = 已复现/对抗复核确认；🟡 = 已读码核对机制成立；⚠️ = 仅子代理静态结论，待复核；🔻 = 机制成立但建议降级 P2。
>
> **处置（2026-11-25）**：24 条组件 P1 + 1 条窗口 P1 全部闭环——#1–#14、#17、#19–#23 已修复并带回归；
> #6 由 `_info_width()` 预留宽度修复；#24 复跑为误报；#15/#16/#18 按建议降级，已并入 §10.2 补修批次。

| # | 组件 | 位置 | 问题 | 规则 | 状态 |
|:--|:---|:---|:---|:---|:---:|
| 1 | Table | `virtual_table/table.py:207` | `summary` 未写 `height` 且 `row_height` 默认 None → `_summary_height=None`，首次布局 `float + None` TypeError，整表不渲染 | §11/§12 | ✅ 复核+复现 |
| 2 | Table | `interaction/events_mixin.py:758` | `find_component_at` 只处理滚动条/编辑器，不下探 `custom_render`/展开区子组件 → 子组件收不到点击与 hover | 红线 3 | ✅ 复核 |
| 3 | Table | `interaction/events_mixin.py:224` | 行命中缺 body 下界：点击表尾汇总行/body 裁剪区外仍选中数据行、双击可在不可见位置开编辑写数据 | 红线 3 | ✅ 复核 |
| 4 | Table | `data/tree_mixin.py:491` | 树展开三角命中用未滚动的列前缀，水平滚动后三角与热区错位、点三角不响应 | 红线 3/§18 | ✅ 复核 |
| 5 | Collapse | `display/collapse.py:85` | 面板内容/extra 只设 `parent`，不入 `_children`：不 mount、不可命中、`update_absolute_position` 不递归 → 交互内容全失效（滚动后还可能被视口剔除） | 红线 1/§3/§18 | ✅ 复核+复现 |
| 6 | Progress | `display/progress.py:306` | `show_info` 文本画在 `self.width+8`（布局矩形外），无 `paint_bounds`、首选宽度未预留 → 文本压到相邻组件且脏区不重绘（与 062d24a Slider 同因） | 红线 2/§18 | ✅ 复核+复现 |
| 7 | Progress | `display/progress.py:223` | `is_animation_active()` 混入 `visible` → 隐藏一帧后被 AnimationManager 剪枝，再显示永久冻结 | 红线 10/§8.5 | ✅ 复核+复现 |
| 8 | _LoadingBase（Spin/DotLoading/SimpleLoading） | `feedback/_loading_base.py:173` | 同上：隐藏即剪枝而非暂停，`is_animation_paused` 白名单实际失效；再显示不重新注册 | 红线 10/§8.5 | 🟡 读码（与剪枝逻辑矛盾） |
| 9 | Input | `form/input.py:2352` | `find_component_at` 只路由 prefix/suffix，`addon_before/after` 的组件被绘制却永不命中 | 红线 3 | ✅ 复核+复现 |
| 10 | Cascader | `form/cascader.py:339` | 面板列 `add_child(list_view)` 连续调用两次，清列只移除一个副本 → 幽灵子组件（泄漏 + 旧行仍可命中） | §19/§3 | 🟡 读码 |
| 11 | Cascader | `form/cascader.py:368` | 搜索结果 `ListView` 从不 `add_child` → 命中测试遍历不到，搜索项点击/悬停无响应 | 红线 3 | 🟡 读码 |
| 12 | Row/Column | `layouts/_flex_container.py:240` | CENTER/END 未把 spacing 计入内容宽度：END 时末项右缘溢出 `spacing×(n-1)`（现有测试 `test_align_end_with_spacing` 固化了错误断言） | 红线 1/§5 | ✅ 复现 |
| 13 | Tag/CheckableTag | `display/tag.py:276` | `disabled` 未拦截任何交互：checkable 仍切换并触发 `on_change`，closable 仍可关闭 | 红线 12/§10 | ✅ 复现 |
| 14 | Switch（控制流） | `control_flow/switch.py:245` | unmount 未清 `_cleanup_fn`，remount 跳过订阅 → 重挂载后永久无内容 | §3/§11⑥ | ✅ 复现 |
| 15 | Switch（控制流） | `control_flow/switch.py:205` | 分支未变仍重新执行 `Match.builder` 并丢弃产物（builder 副作用/绑定重复创建） | §5/§3 | 🔻 P2（builder 重跑成立，泄漏未证实） |
| 16 | For | `control_flow/for_each.py:284` | 重复 key 槽位不再查旧 `_DuplicateKey` 子节点：旧行脱离 `_children` 却未 unmount/释放 owner（复现：旧行仍 `_is_mounted`） | §3 | 🔻 P2（需重复 key，已有 warning） |
| 17 | Chart | `chart/chart.py:757` | 堆叠柱状图先用逐系列值域画网格/刻度，再把值域扩到堆叠总和 → 轴刻度与柱高不一致 | 红线 2/§18 | ✅ 复核 |
| 18 | Upload / Carousel | `display/upload.py:368` 等 | 绘制范围随数据/宽度超出布局矩形，无裁剪、无 `paint_bounds` | 红线 2/§18 | 🔻 P2（需紧约束/窄宽） |
| 19 | RouterView / LayoutBuilder | `router_view.py:233`、`media_query.py:212` | 路由页与 builder 子树绕过 `_run_builder`/`_mount_child`，`use_context` 拿不到上层 Provider；layout 内注册回调/触发导航 | §23/§5/§3 | ⚠️ 待复核 |
| 20 | Tabs | `navigation/tabs.py:433` | `items` setter 先 `_rebuild_tab_titles()` 后自动选首项 → 首个标签标题快照 `_is_active=False`，默认激活标签不高亮（指示条却在它下面） | §12 | 🟡 读码（顺序成立） |
| 21 | Pagination | `navigation/pagination.py:132` | `current` setter 只 `request_repaint`：页码数/简洁模式文本宽度随 current 变化，换页后按新几何绘制但 `self.width` 未更新 → 越界压邻组件 | §12/红线 1 | ⚠️ 待复核 |
| 22 | Modal | `feedback/dialog.py:562` | ESC 处理缺 `visible` 守卫，隐藏后仍持有焦点的 Modal 会吞 ESC 并误调 `on_cancel` | §9/§12 | ⚠️ 待复核（需残留焦点）→ 建议 P2 |
| 23 | Tooltip | `feedback/tooltip.py:121` | 声明式属性失效标记归因到 Tooltip 所在 base 组，分层渲染下气泡文字/颜色冻结 | §8.5 | ⚠️ 待复核 |
| 24 | FormList | `form/form_list.py:474` | `reset_to_initial` 可能隐式以当前值作初始快照，`Form.reset_fields()` 无法恢复列表行 | §22 | ⚠️ 待复核（可能误报） |

**各 P1 的复现要点（摘录）**

- **#1 Table**：`Table(columns=[TableColumn("a","A")], data_source=[{"a":1}], summary={"show":True})` → 首帧 `TypeError: unsupported operand type(s) for +: 'float' and 'NoneType'`（`render_mixin.py:1044`），`t.height == 0`；显式 `height` 后正常（124.0）。
- **#5 Collapse**：`CollapseItem(children=Button("内"))` → `btn._is_mounted == False`，`find_component_at(中心)` 返回 `Collapse`，`runner.click()` 回调 0 次。
- **#7 Progress**：`Progress(indeterminate=True)` 隐藏一帧后 `_animatables` 为空，重新显示后仍为空且 `_animation_active=True`（冻结）。
- **#12 Row**：`Row(children=[30,40], spacing=10, END)` 在 300 宽约束下末项右缘 = 310（应 300）。
- **#14 Switch**：`Switch(cases=[Match(when=sig, builder=...)]).unmount(); .mount()` → children 1 → 0。
- **#13 Tag**：`Tag(checkable=True).disabled=True` 点击后 `checked False→True` 且 `on_change` 触发。

---

## 六、P2 系统性问题（162 条，按主题聚类）

> 下列每条都附代表性问题（完整清单见附录产物），按"影响面 × 修复成本"排序。各域问题分布：
>
> | 域 | 条数 | 域 | 条数 | 域 | 条数 |
> |:---|---:|:---|---:|:---|---:|
> | form-select | 21 | display-media | 20 | chart | 15 |
> | display-data | 19 | form-cascader-form | 19 | feedback-pop | 15 |
> | feedback-notice | 19 | display-basic | 18 | form-picker | 14 |
> | form-choice | 18 | nav-tabs | 18 | table-interaction | 14 |
> | table-data | 18 | layouts-scroll | 16 | form-input | 12 |
> | feedback-overlay | 12 | foundation | 11 | theme-tokens | 11 |
> | layouts-basic | 11 | effects-controlflow | 11 | nav-menu | 10 |
> | table-render | 10 | services | 8 | overlay（宿主） | 9 |
> | window-runtime | 10 | | | | |

### 6.1 命中 / 交互边界（约 79 条含 P1，最高发）

- **disabled 不拦截自定义 handler**：`Tag`、`Collapse`、`Table`（完全忽略基类 disabled）、`Image`/`Carousel`/`Tree`、`Input`（禁用态仍能通过双击获得焦点并启动 IME）。
- **hover 用捕获阶段**：`Dropdown` 的 `MOUSE_ENTER/LEAVE`（`dropdown.py:154-155`）会收到子组件 LEAVE，靠 ENTER 取消与 140ms 延迟兜底，属红线 8 脆弱实现。
- **不可见元素仍参与命中**：`ListView`/`ScrollView` 的滚动条切到 NEVER 后右侧 8px 死区吞点击；`Scrollbar` 未判左键，右键按下会开始拖拽。
- **视觉/命中几何各写一份**：`Carousel`（箭头 30 vs 绘制 24、点 10 vs 8）、`Tree`（箭头 20 vs 绘制）、`Chart` 极坐标整圆判定、`ClipRect` reveal<1px 仍命中。

### 6.2 运行期属性 / 构造契约（70 条）

- **无 property**：见 §2.3；最典型 `Tag.on_change`（赋值静默失效）、`Upload` 全裸属性、`Table` 的 7 个参数 + 3 个只读回调、`RangePicker.size/on_clear`、`Collapse.expand_icon`、`For.key` 被遮蔽。
- **setter 缺相等守卫**：`Container`/`Padding`/`GridView`/`Card`/`Divider`/`Chart`/`Image`/`Table`（9 个）/`Show`/`For`/`Index`/`ErrorBoundary` 等重复赋同值会重排/重建。
- **setter 失效不足**：`Carousel.arrows`（repaint 但几何在 layout）、`ListView.scrollbar_mode` 从 NEVER 切回不建滚动条、`GridView.item_extent` 运行期开启虚拟化后无法滚动、`Input.type=textarea` 不重排高度、`ListView.overscan_count` 只 repaint、`Svg.svg` 只 repaint、`Text.selectable` 运行期切换不注册事件。
- **死参数**：`Spacer.min_size`、`TimePanel.size`、`Select.color`、`Slider.style=BAR`、`Chart.show_labels`（直角坐标不读）。

### 6.3 生命周期 / 卸载清理（30 条）

- **订阅/监听不注销**：`RouterView.router.on_navigate`、`Upload.on_mount` 打开文件拖放但无 `on_unmount`、`ListView/ScrollView` 的 `ScrollController` 不 detach、`Chart` 内嵌 Tooltip 只赋 `parent` 不进 `_children`（永不 mount/unmount）。
- **子树绕过 `add_child`**：`Collapse`（P1）、`Carousel.set_children` 直接改 `_children`、`For` 重复 key（P1）、`Cascader`（P1）。
- **状态不复位**：`Collapse` 卸载停在半展开、`Scrollbar` AUTO 淡出后 `_opacity=0` 无法恢复、`Tree.tree_data` 替换只裁剪 selected/expanded。
- **异常静默**：`Upload` 文件对话框异常 `except: return` 无日志；`Table` 用户回调异常 `except: pass`。

### 6.4 主题令牌 / 尺寸（67 条）

- **`_metrics` schema 缺口**：`chart` / `timeline` / `steps` / `card` / `collapse` / `carousel` / `empty` / `breadcrumb` / `scrollbar` / `upload` 无 schema，组件只能写魔法数（`Timeline` dot_r=6、`Steps` step_h=80、`Chart` TITLE_HEIGHT=22…）。
- **Map token 直读**：`cascader.py:239/1306`、`tree_select.py:828`、`_picker_panel.py:36` 读 `primary_bg`/`primary_hover`，绕开 resolver 收口。
- **组件状态色不走 resolver**：`Tag` checkable 选中态硬编码 `theme.primary/white`，忽略 `color`/`custom_color`（P2）；`Tag` filled 变体边框取 `X_bg`（与底色相同，1px 边框不可见）与 GUIDE/自身 docstring 矛盾。
- **尺寸派生缺失**：`Avatar` 字号恒 `font_size_base(14)`，不随 size 缩放；`Badge.status` 圆点硬编码 6.0；`TreeSelect` 固定 Tag(size=small) 与按 size 取字号的 +N 文本混排。
- **文档漂移**：GUIDE §6 Avatar 档位写 24/40/56（实现 24/32/40），resolver 返回键列表漏 `padding_y`/`close_size`。

### 6.5 布局 / 绘制（28 条）

- `Container` margin 只内缩背景不移动内容（内容画到背景外）。
- `GridView`/`Wrap` 无界约束用 10000 当真实宽度 → 自身宽度变 10000。
- `Splitter` 拖拽结束后用 0 宽矩形判 hover，悬停高亮/折叠箭头不恢复。
- `ListView` 先定位子项后钳制 `scroll_offset`，内容收缩帧错位；滚动条只 `set_bounds_internal` 不 `layout()`。
- `Table` 汇总行在 clip 之外按 `-h_offset` 全列绘制，水平滚动画到表外；分组表头在冻结列下重复绘制。
- `Collapse` layout 先写错误 bounds 后覆盖；`extra` 用 `get_preferred_size()` 当实际尺寸。

### 6.6 动画（5 条）

`Carousel.interval` 无零值/负值守卫、重启忽略 hover 暂停；`Collapse` 展开动画布局属性路径需确认落在条目级布局根；`StatisticCountdown` 运行期改 deadline 到过去不触发 `on_finish`；`Scrollbar` 淡出控制器的可见性复位。

### 6.7 表格专项（Table 数据 18 + 渲染 10 + 交互 14，共 42 条）

Table/VirtualTable 是本轮问题最集中的组件（42 条）。除 4 条 P1 外，还包括：分页/行高/列宽缓存失效、`_combined_row_height` 顶掉用户行高函数、列替换后行序号列消失、树形选择集残留已删除 key、撤销重做绕过 `set_cell_value` 导致全选状态错误、`_selection_check_state` 每帧全表扫描、汇总行粗估文本测量、主题缓存在卸载期不失效等。

### 6.8 选择器 / 表单专项

`Select`/`TreeSelect`/`Cascader`/`RangePicker`/`DatePicker` 共 53 条：字号档位在下拉面板失效、tag 溢出 `+N` 统计与绘制不一致、键盘导航不滚动到可见、`Select` 从不 `focus_manager.register`、`Cascader` 列 ListView 重复/缺失挂载（P1）、`RangePicker` 打开面板时点清空被 draft 复活、`TimePanel` 主题切换覆盖用户字号、面板 padding 硬编码。

### 6.9 服务层（8 条，无 P1）

`window.message / notification / loading / modal / drawer / fullscreen` 三族返回/关闭语义、per-window 隔离、`duration` 秒与 0 语义均符合 §13.4；问题集中在：
宿主终态销毁（`window.clear_children()` / `owner` 级联销毁 / `handle.dispose()`）后，服务视图与条目账本仍被复用/持有（`message.py:74`、`dialog.py:234`，P2×2）；
`LoadingService.show()/hide()` 直接改 `visible` 绕过宿主显示路径，不校正焦点/捕获（P3）；
`LoadingService` 硬编码 `_SPINNER_SIZE=32`/`_GAP=8`、`_LoadingView.blocking` 只有 getter（P3）；
`after_open_change` 用户回调先于账本清理执行，抛异常会留下僵尸条目（P3）；
`WindowServices.dispose()` 用 `try/finally: pass` 不隔离单服务异常（P3）。

### 6.10 浮层宿主机（overlay，9 条，无 P1）

**通过项**：z 序唯一来源=条目插入序（`to_front/to_back` 跨层生效）、命中三态、`placement` 翻边全逻辑像素、`handle` 幂等/终态、`adopt` 幂等、条目级布局根 `already_laid_out`、浮层动画只 `request_repaint`、`BaseLayer/OverlayLayer` 布局与命中透明，均符合 AGENTS §13 / ADR 0005/0008。

**问题（P2×5，均经最小 headless 脚本实测）**：
- `dispose_owned_by` 在根宿主上销毁嵌套宿主条目 → 组件已 unmount 但嵌套宿主 `_records` 残留幽灵条目（`handle.is_adopted` 永为 True，账本强引用泄漏，`host.py:702`）。
- `Overlay.find_component_at` 覆写丢失 `self.visible` 守卫 → 隐藏的声明式 Overlay 仍命中并派发点击（`overlay.py:218`）。
- `Overlay.child` 运行期替换/置 None 只 `detach_child` 不 unmount → 旧子树永久挂载成孤儿（`on_unmount` 不执行，`overlay.py:52/191`）。
- 已采用的 `OverlayComponent` 运行期切 `layer=None` 不回声明父，再 `show()` 变成不可渲染幽灵（`component.py:104`）。
- 外点关闭只由根宿主分派 → 嵌套宿主采用的浮层 `dismiss_on_outside_click` 永不触发（`host.py:1062`）。

P3：`_AnimatedOverlayBase(open=True)` kwargs 期访问未创建的 `_anim_ctrl`（已复现 AttributeError）；`release` 后带新 layer 重 adopt 不换层；`host.py:337` "顺序 = z 序" 过期注释；`AnchoredPanel` 9 个构造参数无 property（红线 7）。

### 6.11 窗口运行时（window-runtime，10 条：P1×1 / P2×2 / P3×7）

**通过项**：§24 所有权（App 独占 EventLoop/IMessageLoop、Window 不启停进程循环、注册表/MRU/最后窗口退出、单活动 App、shutdown 后接口拒绝）、§9.1 消息优先级与 WM_PAINT/WM_DESTROY、§4 布局脏组归因（条目根/BASE_LAYER、结构性回退整窗、隐藏条目 token、锚定条目单次布局）、hover ENTER/LEAVE 公共祖先链分发均核对通过。

**P1（读码核对，未经真机）**：最小化后恢复不恢复帧循环 —— `_resume_frame_loop()` 只挂在 `WINDOW_MAXIMIZE/WINDOW_RESTORE` 上，而 Windows 平台把"从最小化恢复"映射为 `WINDOW_RESIZE`，其分支只 `_needs_layout + request_repaint`；`WINDOW_RESTORE` 全仓无发送方。结果：窗口最小化再恢复后活跃动画永久冻结（`window_events.py:144`）。现有测试只手工投递 `WINDOW_RESTORE`，掩盖了该缺口。

**P2**：隐藏窗口（`hide()` / `hide_to_tray()`）不挂起帧循环，托盘隐藏后动画仍按 vsync 出帧（`window_tray.py:121`）；程序化 `resize()/set_bounds()` 先写 `width/height`，`_on_paint` 的尺寸检测随之失效 → `on_resize` 回调与 `MediaQueryData` 永不更新（`window.py:607`）。

**P3**：`ClickSynthesizer` 成功合成后不清按下目标（幽灵 CLICK）；无焦点键盘回退分发不设 `target/current_target` 且不跳过隐藏子树；`Window.layout` 出口未走 `constrain`；`router=` 文档承诺与 `get_router()` 实现不一致；`set_icon(str)` 重复加载图标；`register_events` 死机制；窗口对话框门面 4 个公开方法无 docstring。

---

## 七、P3 文档与一致性（172 条，可批量治理）

1. **CHECKLIST 与 AGENTS 自相矛盾（优先修文档）**：`CHECKLIST_component.md` §1「鼠标坐标：用 `get_absolute_position()` 计算本地坐标」、§2「坐标系不匹配：必须用 `get_absolute_position()`」与 AGENTS §9.3「handler 内用 `event.local_x/local_y`，**禁止**调 `get_absolute_position()` 换算」冲突。代码现状符合 AGENTS，应改 CHECKLIST。
2. **AGENTS §8.5 白名单描述与实现不符**：文档称 `_LoadingBase` 以 `is_animation_paused` 实现"暂停而非剪枝"，实际 `is_animation_active()` 仍并入 `visible` 导致被剪枝（P1 #8）；应同步修实现或修文档。
3. **README 漏列 12 个导出组件**（§3.3）。
4. **GUIDE 漂移 3 处**：Avatar 尺寸表、metrics 键列表、`GUIDE_layout.md` 称 "Wrap 不支持 Flexible"（实现与 demo 已支持）。
5. **docstring 失真**：`ReactiveAttr.__set__` 顺序与实现相反；`enums.py` 声称枚举值统一 snake_case（实际含 camelCase/kebab）；`Border` 示例用不存在的 `width=`（应 `border_width=`）；`MediaQuery.of` 声称抛 `RuntimeError` 实际返回默认值；`ListView`/`Tree`/`TreeSelect`/`Table`/`Calendar` 等缺 Args 段。
6. **死代码/死状态**：`RouterView._register_component_events`（依赖已删除的 `register_events`）、`Chart` 直读 `_chart_tooltip._visible_tooltip`、`Select._dropdown/_pressed` 只写不读、`ScrollController.animate_to` 实为 `jump_to`、`Table` 的 `_visible_col_indices` 从未调用、`theme_cache` 5 个方法无调用者。

---

## 八、修复进度与剩余工作（2026-11-25 更新）

> 原 Phase 1–3 建议已按批次执行完毕，本节改为进度表；逐条处置见 §10。

### 8.1 已完成批次

| 批次 | 提交 | 范围 | 验证 |
|:---|:---|:---|:---|
| P1 + P2/P3 主体 | `1f3cef0` | 布局 / 命中 / 生命周期 / 浮层 / Table 专项；disabled、`paint_bounds`、property 与 setter 守卫、child 语义、服务生命周期、metrics 收口、文档一致性、死代码与枚举清理 | 33 条 P1 回归 + P2 回归；ruff 0 / mypy 257 文件 0 / pytest 8316 passed |
| P2 长尾 | `b0b53a2` | focus_manager、metrics、Chart、Badge、Button、Upload、GridView、RouterView 等 | `tests/ui/test_audit_p2_regressions.py` 新增用例 |
| P2 末批 | `9e4bafc` | Cascader、Modal、Drawer、焦点、预览 | 同上 |
| 审计归档 | `df8f6ef` | 本报告 + `AUDIT_component_2026-11-23_findings.json` | — |

- **P1**：24 条组件项 + 1 条窗口项全部闭环（#24 复跑为误报；#15/#16/#18 按建议降级，转入 §10.2）。
- **回归测试**：`tests/ui/test_audit_p1_regressions.py`（32 个用例）+ `tests/ui/test_audit_p2_regressions.py`（107 个用例），合计 **140 passed**。

### 8.2 剩余工作

- 代码残尾：§10.2 的 R1–R14 **已于 2026-11-25 全部补修**（R13 复核撤销）。
- 审计覆盖：§10.3 的 `Descriptions`、`Actions`/`Shortcuts` **已补审并修复**（结论见 §10.5）；真实 DComp/D2D 后端与真机视觉/时序验证保留为已知局限。
- 新增低优项：§10.5 末尾 4 项（Descriptions 魔法尺寸 / 内联间距 / 样式 setter 整表重建；Shortcuts/Actions 映射类型校验）**已于第二批补修**。

---

## 九、审计方法、覆盖范围与局限

### 方法

1. **机械扫描**：AST/正则全量扫描 12 条红线中可 grep 的 20+ 项（硬编码颜色/令牌、平台导入、动画定时、旧 API、偏移布局、`paint_bounds` 覆写、枚举转换、属性覆盖等），结果见 §2。
2. **分域深审**：25 个文件域（core/layouts/form/display/navigation/feedback/effects/control_flow/table/chart/theme/services 等）由独立子代理按统一规则清单逐组件审计，输出结构化 findings（file:line + 代码证据 + 修复建议 + 置信度）。
3. **对抗复核**：对 P1 结论由独立复核代理逐条读码/headless 复现，确认 9 条、降级 1 条；本人另行 headless 复现 8 条。
4. **基线核对**：ruff/mypy/pytest 三段门禁、组件清单与导出表、demo 清单与测试引用、README 对照。

### 覆盖范围与缺口

- ✅ 已覆盖：布局/表单/展示/导航/反馈/图表/表格/主题令牌/效果器/控制流/浮层宿主/服务/窗口运行时（97.6% 公开组件类）。
- ✅ 已补审（2026-11-25）：`Descriptions`（分域代理遗漏）；`Actions`/`Shortcuts`（系统而非组件）——结论与修复项见 §10.5。
- 局限：以静态阅读 + headless 复现为主，未在真实 DComp/D2D 后端与真机上验证视觉/窗口行为（如 Tag 边框、Badge 圆点、Chart 单扇形、最小化恢复时序）；该缺口受环境限制，保留为已知局限。

### 产物

- 本报告：[`AUDIT_component_2026-11-23.md`](AUDIT_component_2026-11-23.md)
- 完整结构化 findings：[`AUDIT_component_2026-11-23_findings.json`](AUDIT_component_2026-11-23_findings.json)（359 条，含 domain / severity / rule / file:line / evidence / suggestion / confidence，可直接用于建 issue 与排期）
- 审计过程产物（分域原始 JSON、机械扫描数据、headless 复现脚本与输出）为临时文件，已完成使命后清理，未提交。

---

## 十、处置记录（2026-11-25）

> 本节是报告发布后的处置台账。正文 §一–§九保留 2026-11-23 审计时点（`5020b76`）的结论，
> 不因后续修复而改写历史；当前状态以本节为准。

### 10.1 首轮修复批次（2026-11-23，已合入）

| 维度 | 审计时点 | 处置结果 |
|:---|:---|:---|
| 质量门禁 | ruff 0 / mypy 0（256 文件）/ pytest 8193 passed | 修复后 ruff 0 / mypy 0 / 全量 pytest 绿（含 140 条审计回归） |
| P1（25 条：24 组件 + 1 窗口） | 16 已确认 · 3 建议降级 · 5 待复核 · 1 窗口读码 | **25/25 闭环**：#1–#14、#17、#19–#23 修复并带回归；#6 由 `_info_width()` 预留宽度修复；#24 复跑为误报；#15/#16/#18 按建议降级并并入 §10.2 |
| P2（162 条） | 命中/属性/生命周期/令牌/布局/动画/Table 等 | 155 条所在源文件被修复批次触及；disabled、`paint_bounds`、`child` property、运行期属性、浮层、滚动条、服务、Table 等主题批次修复；残尾见 §10.2 |
| P3（172 条） | 文档一致性 / 死代码 / docstring / 枚举 | 152 条所在源文件被触及：CHECKLIST、README、GUIDE、`enums.py`、`MediaQuery.of`、RouterView 死代码、`ScrollController.animate_to` 等已修；残尾见 §10.2 |
| 文档一致性（§7） | CHECKLIST 2 处冲突、README 漏列 12 组件、GUIDE 3 处漂移、docstring 6 类 | CHECKLIST §1/§2、README 组件表、`GUIDE_layout.md` §Wrap、`GUIDE_implementation_patterns.md` §6、`enums.py` 模块 docstring、`ReactiveAttr.__set__` 说明、`MediaQuery.of` 返回值说明均已修正 |

修复提交：`1f3cef0`（P1 + P2/P3 主体）→ `b0b53a2`（P2 长尾）→ `9e4bafc`（P2 末批）→ `df8f6ef`（审计归档）。
回归测试：`tests/ui/test_audit_p1_regressions.py`（32 个用例）、`tests/ui/test_audit_p2_regressions.py`（107 个用例），共 140 passed。

### 10.2 2026-11-25 复核残尾

对当前 HEAD 逐处读码复核后仍能复现的条目，已于 2026-11-25 全部补修（R13 复核撤销）：

| # | 严重度 | 位置 | 问题 | 状态 |
|:--|:---|:---|:---|:---|
| R1 | P2 | `effects/disabled.py:149` | 启用 `Disabled` 时强制把后代 `disabled=False`，覆盖子组件自身禁用状态；运行期 `add_child` 的子组件不被传播 | ✅ 已修 |
| R2 | P2 | `effects/disabled.py:200` | `layout` 不透传父约束（`min_width/max_height` 归零、`max_height=inf`），填充型子组件收缩——违反红线 11 | ✅ 已修 |
| R3 | P2 | `layouts/splitter.py:589` | 拖拽结束用 0 宽布局矩形判定 `hovered`，折叠后 auto 箭头与悬停高亮不恢复 | ✅ 已修 |
| R4 | P2 | `form/segmented.py:380` | 非 block 档项宽不随窄约束收敛；block 档标签按内容宽而非槽宽约束 → 可画到布局矩形外 | ✅ 已修 |
| R5 | P2 | `layouts/grid_view.py:234`、`layouts/wrap.py:122` | 无界约束把 `10000` 当真实可用宽度，自身宽度可能变成 10000 | ✅ 已修 |
| R6 | P2（原 P1 #16） | `control_flow/for_each.py:284` | 重复 key 槽位跳过旧 `_DuplicateKey` 节点查找，旧行移出 `_children` 却未卸载/释放 owner | ✅ 已修 |
| R7 | P2（原 P1 #15） | `control_flow/switch.py:205` | 命中分支未变仍执行 `Match.builder` 并丢弃产物（副作用与绑定重复创建） | ✅ 已修 |
| R8 | P2（原 P1 #18） | `display/upload.py:368`、`display/carousel.py:381` | 窄宽/多文件/多指示点时绘制越出布局矩形，无裁剪、无 `paint_bounds` | ✅ 已修 |
| R9 | P3 | `effects/border.py:27` | 类 docstring 第二处示例仍用不存在的 `width=`（应为 `border_width=`） | ✅ 已修 |
| R10 | P3 | `layouts/stack.py:170` | `get_preferred_size` 用 `or 100` 兜底，0 尺寸内容被谎报成 100×100 | ✅ 已修 |
| R11 | P3 | `router_view.py:432` | 无子组件时 `get_preferred_size` 返回魔法尺寸 `(800, 600)` | ✅ 已修 |
| R12 | P3 | `layouts/container.py:200` | `constraints.enforce(self.constraints)` 方向与 AGENTS §5（`additional.enforce(constraints)`）相反 | ✅ 已修 |
| R13 | P3 | `layouts/list_view.py:158` | `ListView` 类 docstring 缺 Args 段 | — 复核撤销（`__init__` 已有完整 Args，与 GridView/ScrollView 一致） |
| R14 | P3 | `virtual_table/render/theme_cache.py:51` | `_theme_color` / `_theme_rgb` / `_theme_color_alpha` 与两个颜色缓存无生产调用（仅测试引用） | ✅ 已修（删除死代码与协议声明） |

回归用例：`tests/ui/test_audit_residual_regressions.py`（20 条，R1–R12/R14），以及各组件域既有测试同步更新（Splitter / Segmented / For / Switch / GridView / Wrap / Carousel / Upload / Container / Stack / RouterView / theme_cache）。

### 10.3 审计覆盖缺口

| 缺口 | 审计时点结论 | 2026-11-25 状态 |
|:---|:---|:---|
| `Descriptions` 未分域审计 | §9 已标注 | ✅ 已补审并修复（§10.5） |
| `Actions` / `Shortcuts` 未审计 | §9 已标注 | ✅ 已补审并修复（§10.5） |
| 真实 DComp/D2D 后端与真机验证 | 未覆盖 | 环境限制仍在：headless 无法覆盖视觉/窗口时序，保留为已知局限（不作为本轮验收项） |

### 10.4 验证方式

- 每条残尾先写最小复现（headless），修复后转为回归用例：`tests/ui/test_audit_residual_regressions.py`（R1–R14，20 条）、`tests/ui/test_audit_coverage_gaps.py`（§10.3 补审，9 条）与 `tests/ui/test_audit_p3_backlog.py`（§10.5 第二批，13 条）。
- 交付门禁：`ruff check src tests examples` / `mypy src` / `pytest` 全绿（2026-11-25 实测：ruff 0 / mypy 0（257 文件）/ pytest 8365 passed, 23 skipped）。
- 处置结果已回填本节状态列；修复提交信息引用 R 编号。

### 10.5 覆盖缺口补审结论（Descriptions / Shortcuts / Actions，2026-11-25）

按 12 条红线 + CHECKLIST 对三个未审计组件补静态审计，修复项：

| 组件 | 发现 | 处置 |
|:---|:---|:---|
| Descriptions | render 无裁剪：紧高度下多行绘制越出布局矩形（红线 2） | render 增加 `save_clip` / `clip_rect` / `restore_clip` |
| Descriptions | `title` / `colon` setter 走整表 `_rebuild()`，会卸载用户提供的 label/content 组件（状态丢失） | 改为增量 `_apply_title` / `_apply_colon` |
| Descriptions | `on_mount` 重复注册主题监听 | remove-then-add 幂等 |
| Shortcuts / Actions | `layout` 出口未走 `constraints.constrain`（红线 1） | 出口闭合；子组件按自身 layout 返回值定位 |
| Shortcuts / Actions | 构造期直接改 `_children` / `parent`，绕过 `add_child`（挂载传播 / owner 校验） | 统一走 `child` property → `add_child` |
| Shortcuts | `disabled` 仍执行 action（红线 12） | `_handle_event` 先判 `disabled` |
| Shortcuts | Actions 只在自身祖先链查找，`Shortcuts(Actions(...))` 声明式用法失效 | 先沿事件 `target` 的声明链解析，再回退祖先链 |

新增 P3 低优项（2026-11-25 第二批，已补修）：

| 项 | 修复 |
|:---|:---|
| `Descriptions.get_preferred_size()` 返回 `(600, self.height)` | 改为按内容测量（标签 / 内容 / 标题 / extra + 行高），无魔法宽度、不依赖上一帧；无界布局同样按内容固有宽度收敛 |
| `Descriptions.layout` 内联 `8.0 / 24.0 / 48.0` | 收进 `descriptions_metrics`：`label_gap` / `label_min_width` / `label_reserve` |
| `label_style` / `content_style` / `items` 重建卸载用户组件 | `_rebuild` 只重建自有 Text，用户组件按引用保留（仅移除不再引用的条目） |
| `Shortcuts.shortcuts` / `Actions.actions` 未校验 | setter 校验字典类型、`Shortcut` 键、非空 action 名与可调用对象 |

回归用例：`tests/ui/test_audit_p3_backlog.py`（13 条）。
