# TODO — 组件库缺口补齐（AntD 6 风格）

> 基线：tiny_gui 0.14.0（2026-11-15）
> 目标版本：建议 0.15.0（全部为新增能力，无破坏性变更；发布前确认版本号）
> 范围：S 档 6 项 + A 档 5 项，共 11 项
> 排序依据：中后台 / 桌面管理系统的实际使用频率（非数据统计），不评估实现成本
> API 风格：对齐 Ant Design v6；Python 侧 snake_case，未实现参数不进入公开签名

---

## 0. 总则

### 0.1 任务总表

| 编号 | 任务 | 类型 | 主目录 | 档位 | 依赖 |
|:---|:---|:---|:---|:---|:---|
| T1 | Popconfirm 气泡确认框 | 组件 | `ui/feedback/` | S | T1 无（复用 Popover 气泡协议） |
| T2 | Skeleton 骨架屏 | 组件 | `ui/feedback/` | S | 无 |
| T3 | Descriptions 描述列表 | 组件 | `ui/display/` | S | 无 |
| T4 | Form.List 动态字段（含 NamePath） | 功能 | `ui/form/` | S | 无（重构 Form 字段注册） |
| T5 | Cascader 级联选择 | 组件 | `ui/form/` | S | 无（可复用 Select 触发器外观） |
| T6 | Statistic 统计数值 + Countdown | 组件 | `ui/display/` | S | T2（loading 态复用 Skeleton） |
| T7 | Segmented 分段控制器 | 组件 | `ui/form/` | A | 无 |
| T8 | TreeSelect 树选择 | 组件 | `ui/form/` | A | T5 的共享触发器（可选） |
| T9 | Result 结果页 | 组件 | `ui/feedback/` | A | 无 |
| T10 | Table 树形数据行 | 功能 | `ui/display/virtual_table/` | A | 无 |
| T11 | compact 紧凑主题 | 系统能力 | `theme/` + `ui/_metrics.py` | A | 无，但所有新组件必须从一开始兼容 |

### 0.2 完成定义（DoD）

每个任务必须全部满足：

- [ ] **API 对齐**：公开参数与 AntD v6 语义一致（snake_case 映射）；不实现的参数不出现，未知 `on_*` 参数在公开边界报错。
- [ ] **属性规范**：机械样板属性用 `reactive_attr`；含缓存清理 / 子组件重建 / 钳制 / 回调的用手写 property（AGENTS §11/§12）；回调运行期可赋值、替换、置 `None`。
- [ ] **响应式**：Signal / Memo getter 直接传入即可自动订阅；组件内不导入 `is_reactive`、不自行判断 callable。
- [ ] **主题**：颜色只走 `ui/_component_tokens.py` resolver；尺寸/间距只走 `ui/_metrics.py`；无硬编码十六进制颜色；render/layout 只读 `effective_xxx`。
- [ ] **尺寸档位**：AntD 有 `size` 的组件接入 `ComponentSize` 三档（small / medium / large）；无 `size` 的组件使用 metrics schema。
- [ ] **覆盖**：新组件的颜色 / 尺寸 key 可通过 `SeedTokens(components={"Xxx": {...}})` 覆盖，未知 key 抛 `ValueError`。
- [ ] **浮层**：需要弹层的组件走 `OverlayHost` + `AnchoredPanel`；不手工定位、不读 `hwnd`。
- [ ] **时间单位**：UI 公开参数用秒（无后缀、docstring 标注）；`timer_manager` 用毫秒（`_ms`）；边界显式 `* 1000`。
- [ ] **日志**：统一 `core.logger.logger`，禁止 `print`。
- [ ] **演示**：新增 `examples/<分类>/demo_*.py`，提供 `create_demo_window()`，同步 `tests/example_smoke/demo_manifest.py`。
- [ ] **测试**：单元测试 + 布局/主题切换 + 示例冒烟；异步/定时逻辑覆盖卸载清理。
- [ ] **文档**：README 组件表 + `docs/CHEATSHEET_component_properties.md`；涉及机制变更的同步 GUIDE。
- [ ] **质量门禁**：`uv run ruff check src tests examples`、`uv run mypy src`、`uv run pytest` 全绿。

### 0.3 通用实现约定

- **Python 3.8**：使用 `typing.List / Dict / Optional / Union`，禁止 `list[str]`、`X | Y`、`match`。
- **枚举**：新增枚举放 `ui/enums.py`，参数注解 `Union[Enum, str]`，内部 `convert_enum`；在 `ui/__init__.py` re-export。
- **数据节点**：`children` 默认 `None`，不使用 `[]`（AGENTS §14）。
- **组件导出**：`tiny_gui.ui` 必导出；顶层 `tiny_gui` 只加入高频组件（建议：Popconfirm / FormList / Segmented / Result）。
- **覆盖校验**：颜色 schema 注册到 `_component_tokens.COLOR_SCHEMAS`；尺寸 schema 注册到 `_metrics._SCHEMA_KEYS` + `COMPONENT_METRICS_SCHEMA`；由 `_validate_component_overrides` 统一校验。
- **紧凑主题前置约束**：所有新组件在 layout/render 时动态读取主题与 metrics，不在类属性、模块常量、`__init__` 默认值中冻结尺寸/颜色，确保 T11 完成后无需返工。
- **不做**：不引入 AntD 的 `ConfigProvider` / CSS-in-JS / `className` / `style` 对象；不实现 `Space` / `Flex` / `Grid` / `Layout`（0.14 已按 Flutter 语义删除）。

### 0.4 里程碑与依赖

| 里程碑 | 任务 | 说明 |
|:---|:---|:---|
| M1 基础展示 | T2 → T3 → T6 → T9 → T7 | 无浮层、无数据结构改动，先建立 token/metrics 样板 |
| M2 浮层交互 | T1 → T5 → T8 | 复用 AnchoredPanel / OverlayPlacement；T5 沉淀共享触发器后 T8 跟进 |
| M3 数据能力 | T4 → T10 | 改动 Form 字段模型与 Table 行模型，风险最高，需全量回归 |
| M4 主题系统 | T11 | 依赖新组件 metrics 已按紧凑安全方式实现；完成后做全组件密度回归 |

> T11 虽最后实施，但 M1–M3 的所有任务必须使用主题别名 + metrics，不得硬编码，避免紧凑模式返工。

### 0.5 发布检查

- [ ] `CHANGELOG.md` 新增 0.15.0 条目（按新增组件 / 功能 / 修复分组）。
- [ ] `pyproject.toml` 版本号与 README 版本说明同步。
- [ ] `tests/ui/test_antd_api_surface.py` 增加 0.15 API 面回归（或新增 `test_antd_api_surface_015.py`）。
- [ ] `tests/example_smoke/demo_manifest.py` 的窗口型演示计数、点击 smoke 清单更新。
- [ ] AGENTS.md「本地质量门禁」基线数字更新。
- [ ] `docs/GUIDE_implementation_patterns.md` 补充 FormList / Table 树形行 / compact 主题机制说明。

---

## T1 Popconfirm 气泡确认框

### 目标

在锚定触发组件旁弹出轻量确认气泡，用于删除、禁用、撤销等二次确认，替代当前用 `Modal.confirm` 过重、用 `Popover + Button` 手拼的现状。

### AntD 6 API 对齐

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `title` | `title` | `Union[str, Component]` | `""` | 主文案 |
| `description` | `description` | `Optional[Union[str, Component]]` | `None` | 补充说明（v5+） |
| `okText` | `ok_text` | `str` | `"确定"` | 确认按钮文案 |
| `cancelText` | `cancel_text` | `str` | `"取消"` | 取消按钮文案 |
| `okType` | `ok_type` | `Union[ButtonColor, str]` | `ButtonColor.PRIMARY` | 危险操作传 `"danger"` |
| `okButtonProps` | `ok_button_props` | `Optional[Dict[str, Any]]` | `None` | 透传 Button |
| `cancelButtonProps` | `cancel_button_props` | `Optional[Dict[str, Any]]` | `None` | 透传 Button |
| `showCancel` | `show_cancel` | `bool` | `True` | 是否显示取消 |
| `icon` | `icon` | `Optional[Union[str, Component]]` | 问号图标 | 默认 `QuestionCircle`；危险操作建议 `Warning` |
| `disabled` | `disabled` | `bool` | `False` | 禁用时不弹出 |
| `placement` | `placement` | `Union[OverlaySide, str]` | `TOP` | 自动翻转 / 夹取 |
| `trigger` | `trigger` | `Union[TriggerMode, Sequence[TriggerMode]]` | `CLICK` | click / hover / focus 组合 |
| `open` | `open` | `Optional[bool]` | `None` | 受控开关 |
| `onOpenChange` | `on_open_change` | `Optional[Callable[[bool], None]]` | `None` | 受控开关回调 |
| `onConfirm` | `on_confirm` | `Optional[Callable[[Event], Any]]` | `None` | 返回 awaitable 时自动 loading |
| `onCancel` | `on_cancel` | `Optional[Callable[[Event], None]]` | `None` | 取消回调 |
| — | `child` | `Component` | 必填 | 触发组件 |
| — | `confirm_loading` | `Optional[bool]` | `None` | 受控确认 loading |

**明确不做**：`arrow`、`autoAdjustOverflow`、`overlayClassName`、`overlayStyle`、`mouseEnterDelay`、`mouseLeaveDelay`（放置与动画由 OverlayPlacement / 宿主统一管理）。

### 行为与状态

- 默认 click 打开；`trigger=["hover", "focus"]` 时支持悬浮 / 聚焦打开。
- 外部点击关闭（`consume_outside_press=False`，与 rc-trigger 语义一致）；ESC 关闭。
- 确认：
  - `on_confirm` 同步返回 → 关闭。
  - 返回 awaitable → `confirm_loading=True`，确认 / 取消按钮禁用并防重复点击；成功后关闭；异常 `logger.exception` 并保持打开。
- 取消：`on_cancel` 后关闭。
- `show_cancel=False` 仅剩确认按钮。
- `disabled=True` 时不响应触发；已打开时立即关闭。
- 气泡内可 Tab 到两个按钮；不 trap 焦点。
- 定位：复用 `OverlayPlacement` 翻转 / 夹取；箭头方向取解析后的实际方向。

### 实现要点

- 文件：
  - `src/tiny_gui/ui/feedback/popconfirm.py`
  - 需要时新增 `src/tiny_gui/ui/feedback/_popconfirm_bubble.py`
- 气泡：
  - 优先复用 `_anchored_bubble.py` 的 `build_bubble_path` / `outward_offset`。
  - 与 Tooltip / Popover 不同，Popconfirm 必须**参与命中**：`find_component_at` 正常路由到按钮子组件（不能沿用展示气泡返回 `None`）。
  - 建议新增 `_InteractiveBubbleBase` 或在 Popconfirm 气泡子类覆盖 `find_component_at`。
- 浮层：`OverlayHost` 的 `"popover"` 层；`owner=child`；`dismiss_on_outside_click=True`。
- 按钮：`Button(size="small", variant="outlined")`；确认按钮颜色由 `ok_type` 映射 `ButtonColor`。
- 异步：复用 Modal 的 awaitable 检测与 `run_in_background` 模式（见 `ui/feedback/dialog.py`）。
- 状态：`_open_setting`（受控）、`_is_open`（内部）、`_loading`（内部/受控）、`_bubble`（惰性创建）。
- 属性：`open` / `confirm_loading` 手写 property（受控 + 内部状态联动）；其余 `reactive_attr`。
- 测量：标题 / 描述 / 按钮行高度；文本换行复用 `wrap_text`；气泡最大宽度夹取。

### 主题与尺寸

- 颜色：`bg_elevated`、`border`、`text`、`text_secondary`、`shadow_medium_color`；图标颜色按 `ok_type` 从语义色 resolver 取。
- 新增 metrics schema `popconfirm`：
  - `padding_v=12`、`padding_h=16`、`min_width=180`、`max_width=320`、`button_gap=8`、`arrow_size=6`。
- 不新增颜色 dataclass；如需组件级颜色覆盖，使用现有语义 token 覆盖机制。

### 测试

- [ ] 默认值 / 枚举转换 / 未知 `on_*` 参数报错。
- [ ] click / hover / focus 三种触发；受控 `open` + `on_open_change`。
- [ ] 外部点击关闭；ESC 关闭；disabled 不打开。
- [ ] 同步 `on_confirm` / `on_cancel` 回调与关闭。
- [ ] 异步 `on_confirm` loading、防重复点击、成功关闭、异常保持打开。
- [ ] `show_cancel=False`、`ok_type="danger"`、自定义 icon。
- [ ] 四方向放置 + 边缘翻转；气泡参与命中（按钮可点击）。
- [ ] 卸载后浮层条目释放、无定时器 / 回调残留。

### 演示与文档

- `examples/feedback/demo_popconfirm.py`：
  - 基础删除确认；
  - 危险操作（danger）；
  - 异步确认（模拟 1.5s）；
  - 四方向放置；
  - hover 触发。
- README 反馈组件表新增 Popconfirm。
- `docs/CHEATSHEET_component_properties.md` 新增 API 表。

### 验收

- 列表页删除操作可用 Popconfirm 完成，无需 Modal。
- 与 Popover 同时存在时 z 序为条目插入序，互不干扰。

---

## T2 Skeleton 骨架屏

### 目标

为列表、详情、卡片和表单提供首屏加载占位，替代“只有 Spin 导致布局跳变”的现状。

### AntD 6 API 对齐

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `active` | `active` | `bool` | `False` | 脉冲动画 |
| `loading` | `loading` | `bool` | `True` | `False` 时渲染 `child` |
| `avatar` | `avatar` | `Union[bool, Dict, SkeletonAvatarConfig]` | `False` | 头像占位 |
| `title` | `title` | `Union[bool, Dict, SkeletonTitleConfig]` | `True` | 标题占位 |
| `paragraph` | `paragraph` | `Union[bool, Dict, SkeletonParagraphConfig]` | `True` | 段落占位 |
| `round` | `round` | `bool` | `False` | 圆角块 |
| — | `child` | `Optional[Component]` | `None` | `loading=False` 时展示的内容 |

子组件（对齐 AntD `Skeleton.Button / Avatar / Input / Image / Node`）：

| 本库 | 关键参数 | 说明 |
|:---|:---|:---|
| `SkeletonButton` | `active`、`block`、`size`、`shape` | 按钮占位 |
| `SkeletonAvatar` | `active`、`size`、`shape` | 头像占位 |
| `SkeletonInput` | `active`、`size` | 输入框占位 |
| `SkeletonImage` | `active` | 图片占位 |
| `SkeletonNode` | `child`、`active`、`width`、`height` | 自定义节点占位 |

配置对象：

| 类 | 字段 | 默认值 |
|:---|:---|:---|
| `SkeletonTitleConfig` | `width`（0-1 比例）、`height` | `0.38` / 16 |
| `SkeletonParagraphConfig` | `rows`、`row_height`、`row_gap`、`last_row_width`（0-1） | `3` / 16 / 8 / `0.61` |
| `SkeletonAvatarConfig` | `size`、`shape` | `48` / `"circle"` |

> 偏离说明：AntD 的 `paragraph.width` 支持百分比字符串，本库按 AGENTS 规则只接受 0-1 比例或像素值，不接受 `"61%"`。

### 行为与状态

- `loading=True` 渲染骨架；`loading=False` 时：
  - 有 `child` → 直接渲染 child；
  - 无 `child` → 不占位（宽高 0）。
- `active=True`：整体透明度在 1.0 ↔ 0.4 间往返，周期约 1.4s；使用 `AnimationController` + `Tween` + `repeat(auto_reverse=True)`。
- 每帧 `on_animation_frame` 必须 `request_repaint()`（AGENTS §8.5）。
- 组合布局：头像在左，右侧为标题 + 段落；无头像时纵向排列。
- 不响应鼠标事件（纯展示，`find_component_at` 返回 `None`）。

### 实现要点

- 文件：
  - `src/tiny_gui/ui/feedback/skeleton.py`
  - `src/tiny_gui/ui/feedback/skeleton_parts.py`（子组件与配置 dataclass）
- 渲染：每个占位块用当前主题 `fill` / `fill_secondary` 填充圆角矩形；不做测量文本。
- 段落最后一行宽度 = `last_row_width` × 容器宽度；标题宽度 = `width` × 容器宽度。
- `SkeletonButton` 尺寸复用 control metrics；`block=True` 撑满可用宽度。
- 动画在 `on_mount` 创建 controller，`on_unmount` dispose；`active` setter 动态启停。
- `loading` / `active` / `round` 用 `reactive_attr(invalidates="layout"/"repaint")`；配置对象用 `effective` 解析。

### 主题与尺寸

- 颜色：`fill`（主块）、`fill_secondary`（次级块）、`bg_container`（SkeletonNode 背景）。
- 新增 metrics schema `skeleton`：
  - `title_height=16`、`row_height=16`、`row_gap=8`、`avatar_size=48`、`block_radius=None`（None 用主题 `border_radius_sm`）。

### 测试

- [ ] 默认结构（标题 + 3 行段落）。
- [ ] `title=False` / `paragraph=False` / `avatar=True`。
- [ ] 配置对象 + dict 两种写法；非法 rows / 比例报错。
- [ ] `loading=False` 且 `child` 存在时只渲染 child。
- [ ] `active` 启停、逐帧 `request_repaint`、卸载 dispose。
- [ ] 子组件尺寸、`block=True`、`shape`。
- [ ] 主题切换后块颜色更新；compact 模式尺寸收缩。
- [ ] 不参与命中测试。

### 演示与文档

- `examples/feedback/demo_skeleton.py`：基础、头像组合、active、子组件、`loading` 切换包裹真实内容。
- README 反馈组件表新增 Skeleton（AntD 分类在 Feedback）。
- CHEATSHEET 新增 API。

### 验收

- 列表页数据加载时不再出现布局跳变。
- 动画期间 CPU 占用与 Spin 相当，无自激重绘。

---

## T3 Descriptions 描述列表

### 目标

提供详情页 / 抽屉的标准字段化展示，支持带边框表格样式、纵向布局、跨列与响应式列数。

### AntD 6 API 对齐

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `items` | `items` | `Sequence[DescriptionsItem]` | `()` | 数据项 |
| `title` | `title` | `str` | `""` | 标题 |
| `extra` | `extra` | `Optional[Component]` | `None` | 右上角操作 |
| `bordered` | `bordered` | `bool` | `False` | 带边框表格样式 |
| `column` | `column` | `Union[int, Dict[str, int]]` | `3` | 列数；dict 键 `xs/sm/md/lg/xl` |
| `size` | `size` | `Union[ComponentSize, str]` | `MEDIUM` | 三档 |
| `layout` | `layout` | `Union[DescriptionsLayout, str]` | `HORIZONTAL` | horizontal / vertical |
| `colon` | `colon` | `bool` | `True` | 标签后冒号 |
| `labelStyle` | `label_style` | `Optional[Dict[str, Any]]` | `None` | 仅接受 Text 支持的 key |
| `contentStyle` | `content_style` | `Optional[Dict[str, Any]]` | `None` | 仅接受 Text 支持的 key |

`DescriptionsItem`：

| 字段 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `key` | `str` | 必填 | 唯一标识 |
| `label` | `Union[str, Component]` | `""` | 标签 |
| `children` | `Union[str, Component, None]` | `None` | 内容 |
| `span` | `int` | `1` | 跨列数，超出当前行剩余列时钳制 |
| `label_style` | `Optional[Dict[str, Any]]` | `None` | 单项覆盖 |
| `content_style` | `Optional[Dict[str, Any]]` | `None` | 单项覆盖 |

新增枚举 `DescriptionsLayout`：`HORIZONTAL` / `VERTICAL`。

### 行为与状态

- 水平布局：label 与 content 左右排列；垂直布局：label 在上、content 在下。
- `bordered=True`：单元格绘制边框，label 单元格底色 `fill_secondary`，content 单元格 `bg_container`。
- 行高由该行最高单元格决定；content 为多行文本时按约束换行。
- `span` 超过当前行剩余列时钳制为该行剩余列数；最后一格不足时留空。
- 响应式列数：layout 阶段读取 `MediaQuery.of(self).breakpoint`，映射 `xs/sm/md/lg/xl`。
- 标题 + extra 在同一行，标题左对齐、extra 右对齐。
- 空 items：保留标题（若有），内容区高度 0。

### 实现要点

- 文件：
  - `src/tiny_gui/ui/display/descriptions.py`
  - 必要时 `src/tiny_gui/ui/display/_descriptions_layout.py`
- 组件继承 `Component`（不是 Column），自行完成行分组与 set_bounds_internal：
  - 先计算有效列数 `effective_column`；
  - 按 span 贪心分行；
  - 每个单元格测量 label / content，得到行高；
  - 通过 `child.set_bounds_internal()` 定位。
- label / content 为 str 时包装为 `Text`（label 颜色 `text_secondary`，content `text`）；为 Component 时直接挂载。
- `label_style` / `content_style` 仅允许 `color`、`font_size`、`strong`、`wrap` 等 Text 属性；未知 key 抛 `ValueError`。
- 属性：`items` 手写 property（重建子组件）；其余 `reactive_attr`。

### 主题与尺寸

- 颜色：`text`、`text_secondary`、`border`、`fill_secondary`、`bg_container`。
- 新增 metrics schema `descriptions`：
  - `padding_v=12`、`padding_h=12`、`title_font_size`、`label_font_size`、`content_font_size`、`row_gap=0`（bordered 时 1px 边框）。
- 三档：small / medium / large 调整 padding 与字号。

### 测试

- [ ] items 基本渲染、标题 + extra。
- [ ] bordered / 非 bordered；标签底色与边框。
- [ ] horizontal / vertical。
- [ ] span 跨列与钳制；最后一行留空。
- [ ] 响应式 column（窗口宽度变化后重布局）。
- [ ] label / content 为 Component；多行文本行高。
- [ ] 未知 style key 报错。
- [ ] 主题切换、compact 模式。

### 演示与文档

- `examples/display/demo_descriptions.py`：基础、带边框、垂直、跨列、响应式、自定义 content。
- README 展示组件表新增 Descriptions。
- CHEATSHEET 新增 API。

### 验收

- 详情抽屉可用 Descriptions 替换手写 Row/Column。
- 窄窗口下列数自动降档，无横向溢出。

---

## T4 Form.List 动态字段（含 NamePath）

> 本任务拆成 T4a（NamePath 基础设施）、T4b（FormList 组件）、T4c（演示 / 文档 / 回归）。

### 目标

支持 AntD `Form.List` 等价的动态增删字段：联系人、规格明细、权限项、可变长配置等。

### T4a NamePath 基础设施

#### API

```python
NamePath = Union[str, Sequence[Union[str, int]]]
```

- `FormItem.name`、`FormItem.dependencies`、`FormInstance.get_field_value / set_field_value / reset_fields / validate_fields` 全部接受 `NamePath`。
- 规范化：`str` → `(str,)`；`Sequence` → `tuple`；非法元素（bool、空字符串）抛 `ValueError`。
- 错误 key 统一格式化：`"users[0].name"`（保持 `on_finish_failed` 的 `Dict[str, str]` 契约）。
- 兼容：现有 `FormItem(name="user")` 行为不变。

#### 实现要点

- 新增 `src/tiny_gui/ui/form/_name_path.py`：
  - `normalize_name_path(path) -> Tuple[Union[str, int], ...]`
  - `format_name_path(path) -> str`
  - `get_in(values, path, default=None)`
  - `set_in(values, path, value)`（就地创建 dict / list）
  - `delete_in(values, path)`
- Form：
  - `_fields` 由 `Dict[str, FormItem]` 改为按规范化路径索引；保留 `_rename_item` 语义。
  - `values` 从注册项按路径装配嵌套结构；列表索引由 FormList 播种占位条目，保证空行也存在。
  - 路径冲突检测：同一路径重复注册抛 `ValueError`；`"users"` 字段与 `("users", 0, ...)` 嵌套路径并存时报错。
  - `get_field_value` 支持分支路径：路径指向 dict / list 时返回装配后的子树。
  - `set_field_value`：已注册叶子项直接写控件；未注册路径写入 `_extra_values` 并参与 `values` 装配（AntD 语义）。
  - `reset_fields` / `validate_fields` 支持前缀路径（如 `("users", 0)` 作用于该行全部字段）。
- FormItem：
  - `name` getter：输入 str 返回 str，输入序列返回 tuple。
  - `_on_field_value_changed` 的 `changed` key 使用格式化路径。
  - `dependencies` / `should_update` 使用规范化路径比较。

#### 测试（T4a）

- [ ] str 路径行为不变（现有 Form 测试全绿）。
- [ ] tuple 路径 get / set / reset / validate。
- [ ] 分支路径读取子树。
- [ ] 重复路径、冲突路径、非法路径报错。
- [ ] 未注册路径 set 后出现在 `values`。
- [ ] 错误 key 格式为 `users[0].name`。
- [ ] `dependencies` / `should_update` 嵌套路径联动。

### T4b FormList 组件

#### API

```python
class FormList(Component):
    def __init__(
        self,
        name: NamePath,
        builder: Callable[[FormListFields, FormListOperations], Component],
        initial_value: Optional[Sequence[Any]] = None,
        rules: Optional[Sequence[Rule]] = None,
        help: Optional[str] = None,
        extra: Optional[str] = None,
        **kwargs,
    ): ...
```

- `FormListField`：`key`（稳定 int）、`index`、`name_path`（tuple）。
- `FormListFields`：序列视图，支持 `len()` / 迭代 / 下标。
- `FormListOperations`：
  - `add(initial_value=None, index=None)`
  - `remove(index)`
  - `move(from_index, to_index)`
  - `clear()`
- 便捷实例方法：`form_list.add / remove / move / clear`，供命令式调用。
- 列表级 `rules`：`{"required": True}`、`{"min": 1}`、`{"max": 10}`、validator；错误显示在列表底部，复用 FormItem 的反馈样式。

#### 行为

- `add` 在 Form 值列表中插入新行（dict 或 initial_value），生成稳定 key，重建 builder。
- `remove` 删除行并重新索引；被删除行的 FormItem 注销。
- `move` 调整顺序，保留各行 key 与控件状态。
- builder 接收 fields + operations；内部 FormItem 名称使用 `field.name_path + ("field",)`。
- 重建采用 key 最小化策略：保留未变化行实例，只增删移动受影响行。
- 空列表时展示可选空状态（由 builder 或 `empty` 参数决定；v1 不内置）。
- FormList 挂载时向 Form 注册列表路径；卸载时注销并移除其行值。

#### 实现要点

- 文件：
  - `src/tiny_gui/ui/form/form_list.py`
  - 必要时 `src/tiny_gui/ui/form/_form_list_state.py`
- 复用控制流的挂载/作用域机制（AGENTS §23：`_run_builder` / `_mount_child`），保证 `use_context` 在 builder 内可用。
- 状态：
  - `_entries: List[_Entry]`（key + value）；
  - `_next_key`；
  - `_fields_view` / `_operations`；
  - `_list_error`。
- 与 Form 同步：
  - 通过新增的内部 API `Form._register_list` / `_unregister_list` / `_set_list_value` 维护值；
  - add/remove/move 后调用 `request_layout()` 并触发列表级校验。
- 列表级校验并入 `Form.validate_fields()` 汇总。

#### 测试（T4b）

- [ ] 初始行渲染、`initial_value` / `Form(initial_values=...)` 嵌套值。
- [ ] add / remove / move / clear；行 key 稳定。
- [ ] 删除中间行后后续 index 正确、值不串行。
- [ ] FormItem 嵌套路径读写、校验、reset。
- [ ] 列表级 required / min / max / 自定义 validator。
- [ ] `form.submit()` 汇总列表内字段与列表级错误。
- [ ] builder 内 `use_context` 可用。
- [ ] 增删行后焦点 / 输入内容保持（同一 key 的行）。
- [ ] 动态增删不产生重复注册 / 泄漏。

### T4c 演示与文档

- `examples/form/demo_form_list.py`：
  - 联系人动态增删（Input）；
  - 规格明细（InputNumber + Select）；
  - 行移动；
  - 列表级最少 1 行校验。
- README 表单组件表新增 FormList（或 Form 章节子项）。
- `docs/GUIDE_implementation_patterns.md` 新增「FormList 与 NamePath」小节。
- CHEATSHEET 新增 `FormListFields` / `FormListOperations` API。
- `tests/ui/test_antd_api_surface.py` 增加 NamePath 与 FormList 面回归。

### 验收

- 动态表单可在不重建整表的情况下增删行。
- 现有 Form / FormItem 行为与测试零回归。

---

## T5 Cascader 级联选择

### 目标

提供省市区、多级分类等逐级选择能力，支持单选 / 多选、搜索、懒加载。

### AntD 6 API 对齐

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `options` | `options` | `Sequence[Union[CascaderOption, Dict]]` | `()` | 级联数据 |
| `value` | `value` | `Optional[Union[List[Any], List[List[Any]]]]` | `None` | 单选路径 / 多选路径列表 |
| `onChange` | `on_change` | `Optional[Callable[[Any, List[CascaderOption]], None]]` | `None` | `(value, selected_options)` |
| `changeOnSelect` | `change_on_select` | `bool` | `False` | 选中任意层级即生效 |
| `displayRender` | `display_render` | `Optional[Callable[[List[str], List[CascaderOption]], str]]` | `None` | 自定义触发器文本 |
| `allowClear` | `allow_clear` | `bool` | `False` | 悬停显示清除 |
| `showSearch` | `show_search` | `bool` | `False` | 搜索模式 |
| `filter` | `filter_option` | `Optional[Callable[[str, CascaderOption], bool]]` | `None` | 自定义过滤 |
| `loadData` | `load_data` | `Optional[Callable[[List[CascaderOption]], Any]]` | `None` | 异步加载子级 |
| `multiple` | `multiple` | `bool` | `False` | 多选 |
| `maxTagCount` | `max_tag_count` | `Optional[int]` | `None` | 触发器最多显示标签数 |
| `expandTrigger` | `expand_trigger` | `Union[CascaderExpandTrigger, str]` | `CLICK` | click / hover 展开 |
| `separator` | `separator` | `str` | `"/"` | 路径分隔符 |
| `placement` | `placement` | `Union[OverlaySide, str]` | `BOTTOM` | 下拉方向 |
| `open` | `open` | `Optional[bool]` | `None` | 受控开关 |
| `onOpenChange` | `on_open_change` | `Optional[Callable[[bool], None]]` | `None` | 开关回调 |
| `placeholder` | `placeholder` | `str` | `"请选择"` | 占位 |
| `size` | `size` | `Union[ComponentSize, str]` | `MEDIUM` | 三档 |
| `status` | `status` | `Optional[Union[ValidateStatus, str]]` | `None` | error / warning |
| `disabled` | `disabled` | `bool` | `False` | 禁用 |
| `fieldNames` | `field_names` | `Optional[Dict[str, str]]` | `None` | 自定义 label/value/children/disabled 键 |

新增：

- `CascaderOption` dataclass：`value`、`label`、`children=None`、`disabled=False`、`is_leaf=None`。
- 枚举 `CascaderExpandTrigger`：`CLICK` / `HOVER`。

**明确不做**：动画切换、虚拟滚动列、`showCheckedStrategy`、搜索高亮富文本。v1 搜索列表为纯文本路径。

### 行为

- 单选：
  - 点击叶子（或 `change_on_select=True` 时的任意层级）写值并关闭；
  - 触发器显示完整路径，`display_render` 可覆盖。
- 多选：
  - 每个可选层级显示复选框，点击切换；
  - 触发器用 Tag 展示，超过 `max_tag_count` 显示 `+N`；
  - 点击外部不自动关闭；ESC 关闭。
- 搜索：
  - 展开时显示搜索框，输入后平铺匹配的叶子路径（`separator` 连接）；
  - 点击结果选中并关闭；多选模式保持打开。
- 懒加载：
  - 节点 `children is None` 且 `is_leaf is not True` → 展开时调用 `load_data(selected_options)`；
  - 加载中该列显示 Spin；失败 `logger.exception` 并允许重试；
  - 支持同步返回值与 awaitable。
- 清除：`allow_clear=True` 且 hover 触发器时显示清除按钮，点击清空并触发 `on_change(None, [])`。
- 键盘：
  - 触发器 Enter / Space / 下箭头打开；
  - 面板内上下移动、左右切换列、Enter 选中、ESC 关闭。
- 外部点击关闭；`consume_outside_press=False`。
- 禁用选项不可展开、不可选中。

### 实现要点

- 文件：
  - `src/tiny_gui/ui/form/cascader.py`
  - `src/tiny_gui/ui/form/_cascader_panel.py`
  - 建议新增 `src/tiny_gui/ui/form/_picker_trigger.py`（供 Cascader / TreeSelect 共用；Select 迁移列为可选后续，不在本任务强制）。
- 触发器：control metrics 高度 / padding / 字体；边框颜色按 `status`；右侧箭头与清除按钮。
- 面板：`_CascaderPanel(AnchoredPanel)`
  - `default_layer=None`，由 `open_panel()` 采用到 `"popover"` 层；
  - 内容为横向 `Row`：每级一列 `ListView`，列宽固定；
  - 选中列高亮 `primary_bg`，hover `fill_secondary`；
  - 多选复选框复用 Checkbox 视觉或自绘 16px 方块；
  - 搜索模式替换为单列平铺结果。
- 值解析：`_resolve_path(value) -> List[CascaderOption]`；多选维护 `List[List[Any]]`。
- 数据归一化：dict → `CascaderOption`，`field_names` 重映射；非法结构抛 `ValueError`。
- `value` / `options` 手写 property（重建面板）；其余 `reactive_attr`。
- 浮层宽度 = 列数 × 列宽，受窗口约束夹取；高度 = min(内容高度, 320)。

### 主题与尺寸

- 颜色：触发器复用 Input 边框 / `primary` 聚焦 / `status`；面板 `bg_elevated`、`border`、`shadow_medium_color`；选中 `primary_bg`、hover `fill_secondary`。
- metrics：
  - 复用 `select` schema（高度 / 字体 / padding / item_height）；
  - 新增 `cascader` schema：`menu_width=180`、`max_height=320`、`checkbox_size=16`。

### 测试

- [ ] dict / dataclass 两种 options；`field_names` 重映射。
- [ ] 单选叶子选中、`change_on_select` 任意层级。
- [ ] 多选切换、max_tag_count、清除。
- [ ] 搜索过滤、选中结果、无结果空状态。
- [ ] 懒加载同步 / 异步 / 失败重试、加载指示。
- [ ] 受控 open / value；外部点击 / ESC 关闭。
- [ ] 键盘导航（上下左右 / Enter / ESC）。
- [ ] disabled 组件 / 选项。
- [ ] 状态色 error / warning；size 三档；主题切换。
- [ ] 浮层释放与卸载清理。

### 演示与文档

- `examples/form/demo_cascader.py`：
  - 省市区三级；
  - 多选分类；
  - 搜索；
  - 懒加载；
  - 仅选任意层级（change_on_select）。
- README 表单组件表新增 Cascader。
- CHEATSHEET 新增 API。
- `docs/GUIDE_overlay.md` 可补充锚定面板示例（可选）。

### 验收

- 省市区选择无需手写级联面板。
- 面板在窗口边缘自动翻转，不溢出。

---

## T6 Statistic 统计数值 + Countdown

### 目标

提供仪表盘指标卡的标准数值展示与倒计时，替代手写 Text + 数字格式化。

### AntD 6 API 对齐

`Statistic`：

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `title` | `title` | `Union[str, Component]` | `""` | 标题 |
| `value` | `value` | `Union[int, float, str]` | `0` | 数值 |
| `precision` | `precision` | `Optional[int]` | `0` | 小数位 |
| `prefix` | `prefix` | `Optional[Union[str, Component]]` | `None` | 前缀 |
| `suffix` | `suffix` | `Optional[Union[str, Component]]` | `None` | 后缀 |
| `formatter` | `formatter` | `Optional[Callable[[Any], str]]` | `None` | 完全自定义文本 |
| `groupSeparator` | `group_separator` | `str` | `","` | 千分位 |
| — | `decimal_separator` | `str` | `"."` | 小数点（原生扩展，对应 Intl 语义） |
| `valueStyle` | `value_color` / `value_font_size` | `Optional[Color/str]` / `Optional[float]` | `None` | 值样式（仓库不用 style dict） |
| `loading` | `loading` | `bool` | `False` | 使用 Skeleton 占位 |

`StatisticCountdown`：

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `deadline` | `deadline` | `Union[float, datetime]` | 必填 | 截止时间；float 为 Unix 秒 |
| `format` | `format` | `str` | `"HH:mm:ss"` | 支持 `D/H/m/s/SSS` |
| `onFinish` | `on_finish` | `Optional[Callable[[], None]]` | `None` | 倒计时结束回调一次 |
| `title` | `title` | `Union[str, Component]` | `""` | 标题 |
| `prefix` / `suffix` | `prefix` / `suffix` | 同上 | `None` | 前后缀 |

> 时间单位：AntD deadline 为毫秒；本库遵守 AGENTS §8.6，UI 公开参数使用秒。`datetime` 自动转 Unix 秒。

### 行为

- 数值格式化：
  - `formatter` 优先；
  - 否则按 `precision` 四舍五入，整数部分插入 `group_separator`，小数点替换为 `decimal_separator`；
  - `value` 为 str 时去掉非数字字符后格式化（AntD 行为），无法解析时原样显示。
- `loading=True`：显示 Skeleton（标题 + 值），保留占位高度，避免布局跳变。
- Countdown：
  - 每 1000ms 更新一次剩余时间（`timer_manager.set_interval`）；
  - 剩余 ≤ 0 时显示 0 并调用 `on_finish` 一次，然后停止定时器；
  - 卸载 / `deadline` 变化时清理旧定时器；
  - 不参与动画帧循环。
- 标题在上、值在下；prefix / suffix 与值基线对齐。

### 实现要点

- 文件：
  - `src/tiny_gui/ui/display/statistic.py`
  - `src/tiny_gui/ui/display/statistic_countdown.py`（或同文件）
- 排版：值使用 `font_size_xxl`（见下）；标题 `font_size_sm` + `text_secondary`；前缀 / 后缀 `font_size_base` + `text_secondary`。
- **新增 Theme 别名 token**：
  - `font_size_xxl = font_size_xl + 6`（默认 24）；
  - `line_height_xxl = round(font_size_xxl * 1.33)`（默认 32）；
  - 用于 Statistic 值、Result 标题等大数字 / 大标题。
- 数值格式化避免浮点误差：使用 `decimal.Decimal(str(value))` + `quantize`。
- `value` / `precision` 手写 property（重新测量）；其余 `reactive_attr`。
- Countdown 内部状态：`_remaining`、`_interval_id`、`_finished`；`on_mount` 启动，`on_unmount` 清理。

### 主题与尺寸

- 颜色：标题 `text_secondary`、值 `text`、前后缀 `text_secondary`；`value_color` 覆盖值颜色。
- 新增 metrics schema `statistic`：
  - `title_font_size=12`、`value_font_size=24`、`suffix_font_size=14`、`gap=4`。
- 三档不适用（AntD Statistic 无 size）；值字号通过 `value_font_size` 覆盖。

### 测试

- [ ] 数值格式化：precision、千分位、自定义分隔符。
- [ ] 负数、0、超大数、字符串值。
- [ ] formatter 覆盖。
- [ ] prefix / suffix 为 str 和 Component。
- [ ] loading 使用 Skeleton 且保留高度。
- [ ] Countdown：倒计时递减、format token、on_finish 一次、归零停止。
- [ ] deadline 变化 / 卸载清理定时器。
- [ ] 主题切换 + compact 模式。

### 演示与文档

- `examples/display/demo_statistic.py`：
  - 基础指标卡；
  - 前缀货币 / 后缀单位；
  - precision；
  - Countdown（秒杀 / 倒计时）；
  - loading 切换。
- README 展示组件表新增 Statistic。
- CHEATSHEET 新增 API。
- AGENTS §6 排版令牌补充 `font_size_xxl`。

### 验收

- 仪表盘指标卡不需要手写数字格式化和倒计时。
- Countdown 空闲时不触发渲染帧。

---

## T7 Segmented 分段控制器

### 目标

提供轻量的互斥视图切换控件（日 / 周 / 月、列表 / 卡片、时间范围），比 Tabs 更轻。

### AntD 6 API 对齐

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `options` | `options` | `Sequence[Union[str, int, Dict, SegmentedOption]]` | `()` | 选项 |
| `value` | `value` | `Optional[Any]` | `None` | 当前值 |
| `onChange` | `on_change` | `Optional[Callable[[Any], None]]` | `None` | 变化回调 |
| `block` | `block` | `bool` | `False` | 撑满宽度 |
| `size` | `size` | `Union[ComponentSize, str]` | `MEDIUM` | 三档 |
| `disabled` | `disabled` | `bool` | `False` | 整体禁用 |

`SegmentedOption`：

| 字段 | 类型 | 默认值 |
|:---|:---|:---|
| `label` | `Union[str, Component]` | 必填 |
| `value` | `Any` | 必填 |
| `icon` | `Optional[Component]` | `None` |
| `disabled` | `bool` | `False` |

**明确不做**：`vertical`、`shape`、`name`（v1 不进入签名；后续按 AntD 版本再评估）。

### 行为

- 点击未选中项切换并触发 `on_change(value)`；点击已选中项不触发。
- 键盘：左右箭头移动选中，跳过 disabled 项；Enter / Space 确认。
- 选中态由滑块背景表示；切换时滑块用 `AnimationController` 滑动（0.2s，主题 `duration_base`），逐帧 `request_repaint`。
- `block=True` 时每项等宽撑满容器。
- 整体 disabled 或单项 disabled（弱化、不可点）。
- 无选中值时滑块隐藏。

### 实现要点

- 文件：`src/tiny_gui/ui/form/segmented.py`
- 结构：外层 `Container`（轨道底 + 内边距）→ 横向等分项 + 绝对定位滑块。
- 每项渲染 label / icon；选中文字色 `text`，未选中 `text_secondary`。
- 选中态用 `create_selector`（AGENTS §23）或简单比较；v1 选项规模小，允许直接比较。
- 滑块动画：`AnimationController` + `Tween[float]`，`on_animation_frame` 调用 `request_repaint()`。
- `options` 归一化：str / int 直接作为 label 与 value；dict 支持 `label/value/icon/disabled`。
- `value` 手写 property（校验必须存在于 options；未知值抛 `ValueError`，对齐 Menu/Tabs 稳定 key 约定）。

### 主题与尺寸

- 颜色：轨道 `fill_tertiary`，滑块 `bg_container` + `shadow_light_color`，选中文字 `text`，未选中 `text_secondary`，hover `fill_secondary`，disabled `text_disabled`。
- 新增 metrics schema `segmented`：
  - `height` 三档（24 / 32 / 40）、`padding=2`、`item_padding_x`（8 / 11 / 14）、`thumb_radius`（用 `border_radius_sm`）。

### 测试

- [ ] 选项归一化（str / int / dict / dataclass）。
- [ ] 受控 / 非受控切换；重复点击不触发。
- [ ] 键盘左右 + disabled 跳过。
- [ ] block 布局等宽。
- [ ] 滑块动画帧标脏；动画结束后位置正确。
- [ ] 未知 value / 空 options 行为。
- [ ] size 三档、主题切换、compact。
- [ ] 示例冒烟点击。

### 演示与文档

- `examples/form/demo_segmented.py`：基础、block、带图标、禁用项、受控。
- README 表单组件表新增 Segmented。
- CHEATSHEET 新增 API。

### 验收

- 仪表盘时间粒度切换无需 Tabs 或 RadioGroup 手拼。

---

## T8 TreeSelect 树选择

### 目标

把 Tree 放进下拉选择器，支持组织架构、权限、分类的单选 / 多选 / 搜索 / 懒加载。

### AntD 6 API 对齐

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `treeData` | `tree_data` | `Sequence[TreeNode]` | `()` | 树数据 |
| `value` | `value` | `Any` | `None` | 单选 key / 多选 key 列表 |
| `onChange` | `on_change` | `Optional[Callable[[Any, List[TreeNode]], None]]` | `None` | `(value, selected_nodes)` |
| `multiple` | `multiple` | `bool` | `False` | 多选；无需 `checkable`（无复选框，多选高亮） |
| `treeCheckable` | `checkable` | `bool` | `False` | 复选框；启用时隐含多选（对齐 AntD） |
| `treeDefaultExpandAll` | `default_expand_all` | `bool` | `False` | 默认展开全部 |
| `treeDefaultExpandedKeys` | `default_expanded_keys` | `Optional[List[str]]` | `None` | 默认展开 |
| `expandedKeys` | `expanded_keys` | `Optional[List[str]]` | `None` | 受控展开 |
| `onExpand` | `on_expand` | `Optional[Callable[[List[str]], None]]` | `None` | 展开回调 |
| `showSearch` | `show_search` | `bool` | `False` | 树内搜索 |
| `loadData` | `load_data` | `Optional[Callable[[TreeNode], Any]]` | `None` | 异步加载 |
| `allowClear` | `allow_clear` | `bool` | `False` | 清除 |
| `maxTagCount` | `max_tag_count` | `Optional[int]` | `None` | 多选标签上限 |
| `placeholder` | `placeholder` | `str` | `"请选择"` | 占位 |
| `size` | `size` | `Union[ComponentSize, str]` | `MEDIUM` | 三档 |
| `status` | `status` | `Optional[Union[ValidateStatus, str]]` | `None` | error / warning |
| `disabled` | `disabled` | `bool` | `False` | 禁用 |
| `open` | `open` | `Optional[bool]` | `None` | 受控开关 |
| `onOpenChange` | `on_open_change` | `Optional[Callable[[bool], None]]` | `None` | 开关回调 |
| `placement` | `placement` | `Union[OverlaySide, str]` | `BOTTOM` | 下拉方向 |

**明确不做**：`treeLine`、`treeIcon`、`showCheckedStrategy`、`treeCheckStrictly`、虚拟滚动树（Tree 本身非虚拟化）。

### 行为

- 触发器与 Select 外观一致；单选显示节点 title，多选显示 Tag 列表（`max_tag_count` + `+N`）。
- 下拉面板：可选搜索框 + Tree（复用 `Tree` 的 `show_search` / `load_data` / `expanded_keys`；多选复用新增的 Tree 多选模式）。
- 单选：点击节点选中并关闭。
- 多选（`multiple=True` + `checkable=False`，对齐 AntD rc-tree-select）：
  - 不使用复选框，通过 Tree 的 `selected_keys` 多选高亮（`selectedKeys` 语义）；
  - 点击节点切换选中，面板保持打开；已选值按 `SHOW_ALL` 展示（每个被点选节点都算，不聚合父子）；
  - 外部点击 / ESC 关闭。
- 多选 + `checkable=True`（或仅 `checkable=True`，复选框隐含多选）：显示复选框，父选择默认级联子节点（Tree 现有勾选联动）；面板保持打开。
- `treeCheckStrictly` 不实现（见「明确不做」）；`checkable` 时保持 Tree 默认级联行为。
- 搜索：复用 Tree 内搜索；无结果显示空状态。
- 清除：hover 触发器显示清除，点击清空并触发 `on_change(None, [])`。
- 键盘：
  - 触发器 Enter / Space / 下箭头打开；
  - 面板内上下移动、左收起 / 右展开、Enter 选中、Space 在 `checkable=True` 时切换勾选、ESC 关闭；
  - 在 `_TreeSelectPanel` 层实现，不强制改造 Tree 的鼠标逻辑。
- 懒加载：`load_data` 透传 Tree；加载中行内显示指示（复用 Tree 现有能力）。
- 受控展开 / 受控值变化后同步 Tree。

### 实现要点

- 文件：
  - `src/tiny_gui/ui/form/tree_select.py`
  - `src/tiny_gui/ui/form/_tree_select_panel.py`
  - 复用 T5 建议的 `_picker_trigger.py`
- 面板：`_TreeSelectPanel(AnchoredPanel)`，内容为 `Column(search + Tree)`，高度受 `max_height` 夹取。
- Tree 尺寸：行高沿用 `height_small`；面板高度 = min(内容, 320)。
- **Tree 多选模式扩展（前置子任务）**：
  - `Tree(multiple: bool = False)`；`multiple=False` 时保持 `selected_keys` 最多 1 的现有行为；
  - `multiple=True` 时允许 `selected_keys` 任意长度，点击节点切换选中/取消，渲染多选高亮；
  - 补充 `tests/ui/display/test_tree.py` 的多选回归，确保单选行为不变。
- 值同步：
  - 单选 → `tree.selected_keys`（最多 1）；
  - `checkable=True`（隐含多选）→ `tree.checked_keys` + 触发器 Tag；
  - 多选 + `checkable=False` → `tree.selected_keys`（多个）+ 触发器 Tag；
  - 外部 `value` 变化时写回 Tree。
- `tree_data` / `value` / `checkable` / `multiple` 手写 property（重建或同步面板）；其余 `reactive_attr`。
- `on_change` 载荷：单选传 key + `[node]`；多选传 key 列表 + 对应节点列表（对齐 AntD `onChange(value, labelList, extra)` 的前两项）。

### 主题与尺寸

- 触发器复用 Select metrics；Tag 复用 tag metrics。
- 面板：`bg_elevated`、`border`、`shadow_medium_color`；搜索框复用 Input。
- 新增 metrics schema `tree_select`：
  - `max_height=320`、`panel_padding=4`、`min_width=200`。

### 测试

- [ ] 单选 / 多选无复选框（selected_keys 多选）/ `checkable=True` 隐含多选 / 受控 value。
- [ ] Tree 多选模式：点击切换、多选高亮、与单选模式互不影响。
- [ ] 默认展开全部 / 受控展开 / on_expand。
- [ ] 搜索、无结果、清除。
- [ ] 懒加载同步 / 异步。
- [ ] 键盘导航与选择。
- [ ] disabled / status / size 三档。
- [ ] `multiple=False` 时 `selected_keys` 仍最多 1（回归）。
- [ ] 浮层关闭、卸载清理、主题切换、compact。
- [ ] 示例冒烟点击。

### 演示与文档

- `examples/form/demo_tree_select.py`：组织单选、权限多选、搜索、懒加载、清除。
- README 表单组件表新增 TreeSelect。
- CHEATSHEET 新增 API。

### 验收

- 组织 / 权限选择无需 Tree + Select 手拼。
- 多选无复选框（AntD 语义）与多选复选框两种模式均可用；多选标签在窄宽度下正确折叠为 `+N`。

---

## T9 Result 结果页

### 目标

提供操作完成、异常、403 / 404 / 500 的标准结果页，替代 Empty + 手写布局。

### AntD 6 API 对齐

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `status` | `status` | `Union[ResultStatus, str]` | `INFO` | 状态 |
| `title` | `title` | `Union[str, Component]` | `""` | 标题 |
| `subTitle` | `sub_title` | `Union[str, Component]` | `""` | 副标题 |
| `icon` | `icon` | `Optional[Union[str, Component]]` | `None` | 自定义图标 |
| `extra` | `extra` | `Optional[Union[Component, Sequence[Component]]]` | `None` | 操作区 |
| `children` | `children` | `Optional[List[Component]]` | `None` | 额外内容 |

新增枚举 `ResultStatus`：

- `SUCCESS` / `ERROR` / `INFO` / `WARNING`
- `HTTP_403` / `HTTP_404` / `HTTP_500`（值 `"403"` / `"404"` / `"500"`）

### 行为

- 状态图标：
  - success → `CheckCircle`
  - error → `CloseCircle`
  - info → `InfoCircle`
  - warning → `ExclamationCircle`
  - 403 / 404 / 500 → 不显示图标，显示大字状态码（`font_size_xxl`，`text_quaternary`）
- 标题居中、副标题 `text_secondary`；`extra` 内容居中横排（spacing 8）。
- `children` 在操作区下方，默认左对齐并撑满可用宽度。
- 自定义 `icon` 覆盖默认图标 / 状态码。
- 纯展示，不参与鼠标事件（`find_component_at` 返回 `None`）。

### 实现要点

- 文件：`src/tiny_gui/ui/feedback/result.py`
- 结构：`Column(main_axis_align=center, cross_axis_align=center, spacing=...)`。
- 图标组件使用 `ui/display/icons.py` 的 AntD 图标（`CheckCircle` / `CloseCircle` / `InfoCircle` / `ExclamationCircle`）。
- 状态色 resolver：在 `_component_tokens.py` 新增 `result_colors(theme, status)`，返回 `icon_color` / `title_color`；禁止组件内拼 token 名。
- `extra` 为单个 Component 或序列；序列包成 `Row(spacing=8)`。
- `status` / `title` / `sub_title` / `icon` 手写 property（重建子组件）；其余 `reactive_attr`。

### 主题与尺寸

- 颜色：success / error / info / warning 语义色；标题 `text`；副标题 `text_secondary`；状态码 `text_quaternary`。
- 新增 metrics schema `result`：
  - `icon_size=64`、`padding_v=48`、`padding_h=32`、`title_font_size=font_size_xxl`、`sub_title_font_size=font_size_base`、`gap=12`。

### 测试

- [ ] 七种 status 的图标 / 状态码。
- [ ] title / sub_title / extra（单组件与序列）/ children。
- [ ] 自定义 icon 覆盖。
- [ ] 状态色主题切换；compact 模式。
- [ ] 不参与命中测试。
- [ ] 示例冒烟。

### 演示与文档

- `examples/feedback/demo_result.py`：success / error / warning / info / 404 / 403 / 500、extra 按钮组。
- README 反馈组件表新增 Result。
- CHEATSHEET 新增 API。

### 验收

- 表单提交成功 / 失败页、权限不足页可直接使用 Result。

---

## T10 Table 树形数据行

### 目标

让现有虚拟化 Table 支持 AntD `treeData` 等价的层级行：展开 / 收起、缩进、排序 / 筛选 / 选择 / 分页与虚拟滚动的组合。

### AntD 6 API 对齐

| AntD v6 | 本库参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| `childrenColumnName` | `children_column_name` | `str` | `"children"` | 子节点字段名 |
| `defaultExpandAllRows` | `default_expand_all_rows` | `bool` | `False` | 默认展开全部 |
| `defaultExpandedRowKeys` | `default_expanded_row_keys` | `Optional[List[Any]]` | `None` | 默认展开 |
| `expandedRowKeys` | `expanded_row_keys` | `Optional[List[Any]]` | `None` | 受控展开 |
| `onExpand` | `on_tree_expand` | `Optional[Callable[[List[Any], Dict, bool], None]]` | `None` | 树展开回调 |
| — | `indent_size` | `Optional[float]` | `None` | 缩进（None 用表 metric，默认 15） |
| — | `tree_expand_on_row_click` | `bool` | `False` | 点击行是否切换树展开 |
| `rowSelection.checkStrictly` | `check_strictly` | `bool` | `True` | 父子选择是否独立；False 时级联 + 半选（row_selection 配置项） |

**明确不做**：树形行拖拽排序、树形数据与 `row_builder` 并存。

### 行为

- 数据识别：任一记录在 `children_column_name` 下存在非空 list 即视为树形数据；否则走现有平铺逻辑。
- 展开列：
  - 有子节点的行在展开列显示箭头（无 `row_selection` 时为第 1 列，有 `row_selection` 时为第 2 列）；
  - 叶子行占位对齐；
  - `expanded_row_keys` 受控；未传时内部维护。
- 扁平行模型：
  - 可见行 = 深度优先遍历，仅包含已展开节点的子节点；
  - `row_count` = 可见行数；`row_key` → 可见行索引缓存同步更新；
  - 行 key 必须唯一（缺失或重复抛 `ValueError`），否则展开态会漂移。
- 缩进：首个数据列内容按 `depth × effective_indent` 右移；展开箭头占固定宽度。`indent_size` 默认 15（对齐 AntD），None 时读 table metrics。
- 排序：
  - 对每个兄弟层级递归排序（对齐 AntD `getSortData`：`children` 递归调用同一排序）；
  - 子节点不脱离父节点参与顶层排序。
- 筛选：
  - 对每个兄弟层级递归筛选（对齐 AntD `getFilterData`）；
  - **父节点必须自身命中 `on_filter` 才保留**，不会因某个子节点命中而保留父节点；
  - 子节点筛选独立进行，筛选后的空 children 视为叶子。
- 分页：
  - 排序 / 筛选先于分页；分页总数 = 筛选后的**顶层行数**；
  - 仅对顶层行切片；子行不单独分页（对齐 AntD `pageData = mergedData.slice(...)`）；
  - 切换分页时保留 `expanded_row_keys`（仅对当前页存在的 key 生效）。
- 选择：
  - `check_strictly=True`（默认，对齐 AntD）：父子选择独立；
  - `check_strictly=False`：父子级联 + 半选（conduct-check 语义）；
  - 单行选择作用于可见行；
  - **全选作用于当前页全部层级行（含折叠子行）**（对齐 AntD `flattenData(childrenColumnName, pageData)`），不是仅可见行；
  - 折叠子行可保持选中，展开后正确显示。
- 与详情展开（`expandable` / `expand_render`）共存：
  - 树箭头固定在展开列（无选择列第 1 列 / 有选择列第 2 列）；
  - 详情展开由 `expand_on_row_click` 或叶子行箭头触发；
  - 两者同时启用时，箭头点击只切换树展开，不冒泡到行点击。
- 虚拟滚动：展开 / 收起后重新计算可见行数、行高缓存与滚动范围；保持滚动锚点尽量稳定。
- `row_builder` 模式不支持树形数据（无物化 children），同时传入抛 `ValueError`。

### 实现要点

- 文件：
  - `src/tiny_gui/ui/display/virtual_table/data/tree_mixin.py`（新增）
  - 修改 `data/data_mixin.py`（行数 / key 索引 / 可见行映射）
  - 修改 `data/sort_mixin.py`、`data/filter_mixin.py`（逐层递归排序 / 筛选）
  - 修改 `data/pagination_mixin.py`（顶层行分页；排序/筛选后计数）
  - 修改 `interaction/selection_mixin.py`（可见行选择 + 当前页展平全选 + `check_strictly` 级联/半选）
  - 修改 `render/render_mixin.py`（缩进 + 箭头）
  - 修改 `display/virtual_table/table.py`（构造参数与状态）
- 新增内部 API：
  - `_tree_visible_rows() -> List[Tuple[Dict, int, Any, bool]]`（record、depth、parent_key、has_children）
  - `_flatten_page_rows() -> List[Dict]`（当前页全部层级行，含折叠子行）
  - `_conduct_check(keys) -> Tuple[Set[Any], Set[Any]]`（checked / half-checked）
  - `_toggle_tree_expand(record)`
  - `_invalidate_tree_cache()`（data_source / children_column_name / expanded_keys 变化时调用）
- 展开列索引：对齐 AntD，有 `row_selection` 时展开列在第 2 列（索引 1），无选择列时在第 1 列（索引 0）。
- 展开箭头图标：优先使用现有 `icons.py` 的 chevron 类图标；缺失则补充 `Right` / `Down` 图标（同文件生成）。
- 展开列宽度纳入固定列算法；左右冻结列偏移同步。
- 展开状态变化只触发重布局，不重建全部行组件。
- `children_column_name` / `default_expand_all_rows` / `indent_size` 等 `reactive_attr(invalidates="layout")`；`expanded_row_keys` 手写 property（受控 + 缓存失效）。

### 主题与尺寸

- 颜色：箭头 `text_tertiary`，hover `text`；行背景沿用现有 hover / selected / striped token。
- 新增 metrics `table` schema（或扩展现有 table metrics）：
  - `tree_indent=15`、`expand_icon_size=12`、`expand_column_padding=4`。

### 测试

- [ ] 树形数据识别与平铺数据兼容。
- [ ] 展开 / 收起、默认展开全部、受控 expanded keys。
- [ ] 缺失 / 重复 row_key 报错。
- [ ] 缩进（默认 15）与箭头渲染；叶子占位对齐。
- [ ] 兄弟层级递归排序。
- [ ] 兄弟层级递归筛选；父节点不命中时整个子树被移除（不因子节点命中而保留）。
- [ ] 顶层分页 + 展开状态保持；分页总数按筛选后顶层行数。
- [ ] `check_strictly=True` 父子独立选择。
- [ ] `check_strictly=False` 父子级联 + 半选。
- [ ] 全选包含当前页折叠子行；折叠子行保持选中。
- [ ] 展开列索引：有 / 无 row_selection 两种布局。
- [ ] 虚拟滚动：展开后滚动范围、行高缓存、滚动锚点。
- [ ] 与详情展开共存。
- [ ] `row_builder` + 树形数据报错。
- [ ] 左右冻结列偏移正确。
- [ ] 主题切换、compact 行高。

### 演示与文档

- `examples/display/demo_table_tree.py`（或扩展 `demo_virtual_table.py`）：
  - 分类树表；
  - 默认展开全部；
  - 排序 / 筛选；
  - 选择；
  - 详情展开共存；
  - 分页。
- README Table 行补充树形数据用法。
- CHEATSHEET 新增 Table 树形参数。
- `docs/GUIDE_implementation_patterns.md` 新增「Table 树形行模型」小节。

### 验收

- 分类 / 组织表格可直接使用 Table 树形模式。
- 分页、逐层排序 / 筛选、全选（含折叠子行）与 check_strictly 语义与 AntD 一致。
- 1000+ 节点展开 / 收起保持虚拟滚动流畅。

---

## T11 compact 紧凑主题

### 目标

提供 AntD `compactAlgorithm` 等价的高密度主题，服务 Pro 风格后台、密集表格与表单，同时保持现有 light / dark 主题零回归。

### 公开 API

- `SeedTokens(compact: bool = False)`。
- 使用方式：

```python
theme_manager.register(Theme(SeedTokens(name="light-compact", compact=True)))
theme_manager.register(Theme(SeedTokens(name="dark-compact", is_dark=True, compact=True)))
theme_manager.set_theme("light-compact")
```

- `compact` 与 `is_dark` 正交；`overrides` 仍为最终覆盖。
- 不做智能切换：切主题仍只按注册名。

### 派生规则（对齐 AntD 6 compactAlgorithm）

AntD 6 的 compact 不是逐组件写死，而是在默认 map token 上再派生（`theme.compactAlgorithm`）：

```js
const fontSize = mergedMapToken.fontSizeSM;             // 默认 14 主题下为 12
const controlHeight = mergedMapToken.controlHeight - 4; // 32 → 28
```

| Token | 默认 | compact | 说明 |
|:---|:---|:---|:---|
| `font_size_base` | 14 | 12 | AntD compact 以默认 `fontSizeSM` 作为新基准字号 |
| `font_size_sm` | 12 | 10 | 由基准 12 按 AntD 字号阶梯派生 |
| `font_size_lg` | 16 | 14 | |
| `font_size_xl` | 18 | 16 | |
| `font_size_xs` | 10 | 10 | 原生 token：AntD 无 xs 档；compact 下钳到 10，避免 8px |
| `line_height_*`（sm / base / lg / xl） | 20 / 22 / 24 / 26 | 18 / 20 / 22 / 24 | 用 AntD `(size + 8) / size` 按 compact 字号重算 |
| `height_small` | 24 | 21 | `controlHeight * 0.75` |
| `height_default` | 32 | 28 | `controlHeight - 4` |
| `height_large` | 40 | 35 | `controlHeight * 1.25` |
| `control_padding_horizontal` | 12 | 12 | AntD alias 中硬编码，compact 不缩 |
| `control_padding_horizontal_sm` | 8 | 8 | 同上 |
| `control_padding_horizontal_lg` | 16 | 16 | 仓库扩展档；compact 保持 |
| `control_padding_vertical` | 4 | 4 | compact 高度 28 - 行高 20 = 8，上下各 4 |
| `spacing_*` | 4 基数 | 不变 | 原生差异：AntD 会缩 padding/margin size map；仓库的 spacing 是页面布局 token，保持 4px 网格，组件密度由 metrics 缩紧 |
| `border_radius_*` | 6 基数 | 不变 | AntD compact 不改圆角 |

> AntD 的 compact 与 dark 正交，可组合为 `[darkAlgorithm, compactAlgorithm]`；仓库对应 `SeedTokens(is_dark=True, compact=True)`。

组件 metrics（`ui/_metrics.py`）新增紧凑值。AntD 没有逐组件 compact 常量，下列值是**按 AntD size map / padding 收缩比例推导的仓库映射**，实施时以 AntD 组件视觉校验为准：

| Schema | 默认（medium） | compact（medium） |
|:---|:---|:---|
| control（height / font_size / padding_x / padding_y） | 32 / 14 / 12 / 4 | 28 / 12 / 12 / 4 |
| tag 高度 | 20 / 22 / 28 | 18 / 20 / 24 |
| select / picker item_height | 24 / 32 / 40 | 21 / 28 / 35 |
| tabs 高度 | 32 / 40 / 48 | 28 / 34 / 40 |
| menu item_height | 40 | 32 |
| context_menu item_height / padding / min_width | 32 / 12 / 160 | 28 / 10 / 140 |
| tree indent | 24 | 20 |
| table tree_indent | 15 | 15 |
| transfer header / item | 36 / 28 | 32 / 24 |
| tooltip padding | 6 / 8 | 4 / 6 |
| popover padding | 12 / 16 | 10 / 12 |
| alert padding | 8 / 12 | 6 / 10 |
| badge dot | 6 | 6 |
| splitters | 不变 | 不变 |
| modal / drawer / notification 宽度 | 不变 | 不变 |

> `badge dot` 与 `table tree_indent` 属于组件固定尺寸，compactAlgorithm 不直接改变它们，保持默认值。

新增组件（T1–T10）的 metrics 必须同时给出 compact 值。

### 实现要点

- 文件：
  - `src/tiny_gui/theme/theme.py`：`SeedTokens.compact` + `Theme.compact` + `_derive()` 分支。
  - `src/tiny_gui/ui/_metrics.py`：`_build()` 读取 `theme.compact`，为每个 schema 选择紧凑值表。
  - 不新增平行 metrics 模块；保持单一权威。
- 派生顺序对齐 AntD：
  - 先按默认规则算完整 map token；
  - `font_size_base = 默认 font_size_sm`（12），字号阶梯取 10 / 12 / 14 / 16；`font_size_xs` 钳到 10；
  - `height_default = 默认 height_default - 4`（28）；
  - `height_small = height_default * 0.75`（21）、`height_large = height_default * 1.25`（35）；
  - `line_height_*` 用 `(font_size + 8) / font_size` 重算；
  - `control_padding_horizontal*` / `control_padding_vertical` 保持不变（对齐 AntD alias）。
- 原生差异（明确记录）：
  - AntD 会同步缩小 `padding*` / `margin*` size map；仓库的 `spacing_*` 是页面布局 token，compact 下保持不变，组件密度通过 `_metrics.py` 的紧凑值实现；
  - 若未来需要全局密度，可另加 `compact_spacing` 选项，不在本任务范围。
- `Theme` 增加只读属性 `compact`；`vars(theme)` 会被 `overrides` 已知 token 校验包含，需确保 `compact` 不允许被 overrides 修改（加保护或文档说明）。
- `is_dark=True` + `compact=True` 等价 AntD `[darkAlgorithm, compactAlgorithm]`，需专项测试。
- metrics 缓存已按 Theme identity，切换自动失效；补充回归测试防止缓存串台。
- 组件层零改动：所有组件只读 `theme.height_*` / `font_size_*` / metrics，禁止硬编码。
- 自定义组件覆盖优先级不变：实例参数 > 组件覆盖 > size 档位 / schema 默认 > 主题别名。

### 测试

- [ ] `SeedTokens(compact=True)` 派生：字号 10 / 12 / 14 / 16（xs 钳到 10）、三档高度 21 / 28 / 35、行高 18 / 20 / 22 / 24。
- [ ] control padding 保持 12 / 8 / 16 / 4；`spacing_*` 不变（原生差异）。
- [ ] compact + dark 组合的颜色与尺寸（等价 AntD `[darkAlgorithm, compactAlgorithm]`）。
- [ ] 每个 metrics schema 的 compact 值与默认值。
- [ ] 主题切换后组件尺寸 / 字号变化（Table / Form / Tabs / Menu / Tag 抽样）。
- [ ] `overrides` 最终覆盖优先；未知 token 报错；`compact` 不可被 overrides 篡改。
- [ ] metrics 缓存按 Theme identity 失效，连续切换无串台。
- [ ] 现有 light / dark 主题全量测试零回归。

### 演示与文档

- `examples/core/demo_theme.py`（`demo_compact_theme.py` 已并入）：
  - 注册 default / compact / dark / dark-compact；
  - 运行时切换；
  - 同一页面展示 Table + Form + Tabs + Menu + Tag 的密度差异。
- README「主题切换与组件级覆盖」补充 compact 示例。
- `docs/GUIDE_implementation_patterns.md §6` 补充 compact 派生规则。
- AGENTS.md §6 增加 compact 主题一句话说明（避免后续硬编码尺寸）。
- CHEATSHEET 主题部分补充 `compact`。

### 验收

- 高密度后台可通过一行 `SeedTokens(compact=True)` 获得整体紧凑布局。
- 核心 token（字号 10 / 12 / 14 / 16、三档高度 21 / 28 / 35、control padding 12 / 8 / 16 / 4）与 AntD 6 compactAlgorithm 一致。
- 默认主题视觉零变化。

---

## 附：明确排除项（本轮不做）

| 项 | 原因 |
|:---|:---|
| i18n / locale | 系统级能力，需单独设计组件文案目录与切换协议 |
| a11y / RTL | 需全局键盘 / 语义 / 镜像布局协议，超出本轮组件补齐 |
| ColorPicker / Mentions / Tour / FloatButton / QRCode / Anchor / Affix / Watermark | 使用频率低于本轮范围 |
| Progress circle indeterminate、Spin 自定义 indicator、Timeline alternate/reverse、Slider 竖向、Tabs 拖拽重排、Carousel fade/vertical、Drawer resizable | 单点高级特性，按业务需求另开任务 |
| Space / Flex / Grid / Layout | 0.14 已按 Flutter 语义有意删除，不恢复 |
| macOS / Linux 后端 | 平台层任务，与组件库补齐无关 |
