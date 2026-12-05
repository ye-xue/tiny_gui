# 迁移到 0.21：ComponentToken 全量铺开（Phase 3）

> 状态：**预发布**（`pyproject.toml` 仍为 0.20.0；本文随 Phase 3 落地预写，
> 发布 0.21.0 时生效）。
> 适用范围：0.20.x → 0.21.0。**无破坏性 API 变化**；本篇只列行为/契约变化与
> 需要留意的覆盖入口。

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
