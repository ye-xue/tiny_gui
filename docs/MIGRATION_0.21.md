# 迁移到 0.21：ComponentToken 全量铺开（Phase 3）

> 状态：**预发布**（`pyproject.toml` 仍为 0.20.0；本文随 Phase 3 落地预写，
> 发布 0.21.0 时生效）。
> 适用范围：0.20.x → 0.21.0。**无破坏性 API 变化**（`Modal` 的 `padding` 覆盖名转为
> `padding_v` 的兼容别名，旧写法继续生效）；本篇只列行为/契约变化与需要留意的覆盖入口。

## 1. 全组件 `components` 覆盖

Phase 3 之前，以下名字在 `components` 中会报错（`COMPONENT_METRICS_PENDING`）：

```python
SeedTokens(components={"Svg": {"color": "#722ed1"}})          # 0.20：ValueError
SeedTokens(components={"ModalMask": {"mask": "#00000080"}})   # 0.20：ValueError
```

0.21 起它们有真实 schema，上面写法生效。同时新增别名的替代关系变化：
`Spin` 不再指向 `Loading`（两者默认尺寸语义不同），改为独立 `spin` schema
（`size` / `color` / `mask`）。

**仍需改写的名字**（复用父组件 schema，错误信息会提示父名）：

| 写的名字 | 应写 |
|:---|:---|
| `CheckboxGroup` / `RadioGroup` / `RadioButton` | `Checkbox` / `Radio` |
| `CheckableTag` | `Tag` |
| `StatisticCountdown` | `Statistic` |
| `RangePicker` | `DatePicker` |

## 2. 新增可覆盖 token（默认视觉不变）

26 个组件补齐组件级 token；此前只能走实例参数或全局 Alias 的视觉值，现在可以按
组件覆盖：

```python
SeedTokens(components={
    "Checkbox": {"checked_bg": "#722ed1", "border_radius": 6},
    "Tooltip": {"bg": "#1f1f1f", "text": "#ffffff", "font_size": 13},
    "Splitter": {"bar": "#d9d9d9", "bar_active": "#722ed1"},
})
```

- 默认值 = 迁移前组件直读 Alias 的值（零视觉迁移）；
- 优先级不变：**实例参数 > 组件覆盖 > size 档位 / schema 默认**；
- 逐组件 key 表见
  [GUIDE_implementation_patterns.md §6.4.3](GUIDE_implementation_patterns.md#643-phase-3剩余组件-token-与公开子集)。

## 3. raw style 颜色接受语义名

`TableColumn.cell_style` / `Table.row_classes` / `RowSeriesNumber.style` 的
颜色字段此前只接受 `Color` / `#RRGGBB`。0.21 起接受**主题 token 名**：

```python
TableColumn(
    data_index="status",
    cell_style=lambda value, record, index: {"color": "success"},
)
Table(
    row_class_name=lambda record, index: "warn" if record["warn"] else None,
    row_classes={"warn": {"bg_color": "warning_bg"}},
)
```

- 绘制期解析，跟随主题切换；
- 非法 token / 颜色：记录 warning 并回退默认色（不中断整帧绘制）。

## 4. antd 版本锁定

组件 token 对照数据锁定 **antd 6.6.8**；视觉规范（配色 / 字阶 / 间距）仍以
`GUIDE_design.md`（antd 6.7.2 基准）为准。自定义组件实现若依赖 antd 组件 token
名称，请以 [GUIDE §6.4.4](GUIDE_implementation_patterns.md#644-antd-组件-token-parity锁定-668)
的映射表为准。

## 5. 内部变化（扩展作者需要知道）

- `ui/_token_meta.py`：`TOKEN_META` 现在覆盖全部 metrics / 颜色 schema key；
  新增 schema key 由 `_fill_missing_meta()` 自动登记（`*_font_size` → font，
  `*_weight` → internal size，其余 → size）。
- `resolve_component_tokens()` 仍是唯一解析入口（按 `(theme identity, component,
  size)` 缓存）；组件**不得**在 `__init__` 缓存 token 值。
- 新增 token 必须补 `tests/theme/test_component_tokens_phase3.py`；
  直读 Alias 预算测试会阻止新增直读。

## 6. 与 antd Design Token 对齐的默认视觉调整（2026-12-06）

按 `https://ant.design/design.md` 与 antd 发布包源码对账后，修正了一批「文档写的
是 antd 值、代码却不是」的默认值。**API 无变化，只有默认外观变化**：

| 组件 | 变化 | antd 依据 |
|:---|:---|:---|
| 动效 | `theme.easing_default` 由 fastOutSlowIn `(0.4,0,0.2,1)` → `motionEaseInOut` `(0.645,0.045,0.355,1)` | `motionEaseInOut` |
| Button | `padding_x` 12 → 15（SM 8 → 7，LG 16 → 15） | `paddingInline = paddingContentHorizontal - lineWidth` |
| Input / Select 触发器 | `padding_x` 12 → 11（SM 7，LG 15） | `paddingInline = paddingSM - lineWidth` |
| Input / Select 触发器 | `border_radius` 4 → 6 | `borderRadius`（控件档） |
| Tag | `font_size` 14 → 12（随 `fontSizeSM`，不再随 size 档）；`padding_x` 12 → 7 | `tagFontSize = fontSizeSM` / `tagPaddingHorizontal(8) - lineWidth` |
| Card | `padding` / `header_padding` 16 → 24；`actions_padding` 8 → 12 | `bodyPadding = paddingLG` / `actionsLiMargin = paddingSM` |
| Modal | 内容内边距 20（均匀）→ `padding_v` 20 / `padding_h` 24 | `contentPadding = 20px 24px` |
| Table | `cell_padding_x` / `header_padding_x` / `summary_padding_x` 12 → 16 | `cellPaddingInline` |
| Alert | 圆角 4 → 8 | `borderRadiusLG` |

**Modal 覆盖入口改名**：`components={"Modal": {"padding": 30}}` 中 `padding` 现在是
`padding_v` 的**兼容别名**（只改竖直内边距），水平请写 `padding_h`。需要整体留白时
两个 key 都写：

```python
SeedTokens(components={"Modal": {"padding_v": 20, "padding_h": 24}})
```

若产品希望保持旧观感，可显式覆盖回旧值（例如 `"Button": {"padding_x": 12}`、
`"Card": {"padding": 16, "header_padding": 16}`）；这些覆盖与默认值同优先级规则，
实例参数仍最优先。
