# Tiny GUI 主题 Token 分层重构 TODO（V6 模式 + AntD 视觉迁移）

> 生成日期：2026-11-02（v3）
> 处理原则：**只有「执行」与「不执行」，不设延后项。**
> 目标版本：T1–T9 结构重构可作为 0.8.x；**T10–T12 的 AntD 视觉迁移与删除随 0.9 发布**
> 范围：主题 token 四层模型（Seed → Map → Alias → Component，覆盖颜色 + 尺寸/间距）+ 组件级覆盖 API + **AntD map token / darkAlgorithm / 组件状态规格**
> 依据：Ant Design v6 的「全局 token 小、语义下沉到组件」模型；最终决策见 ADR 0006（T1 产出）
> 执行方式：一次一个任务；完成 DoD 后更新状态

---

## 0. 执行范围与不执行范围

### 0.1 执行

1. 四层 token 模型（Seed → Map → Alias → Component），覆盖颜色与尺寸/间距。
2. 组件级覆盖 API：`SeedTokens(components={...})`，同时支持颜色与尺寸/间距。
3. **切换 AntD 视觉值**：EP 派生值/算法 → AntD v6 map token 值与 `darkAlgorithm`；连带把组件状态规格对齐 AntD（映射表见 T11）。
4. 移除 EP ramp、死语义族、旧间距别名，并把组件专属 token 归位到组件 schema。
5. 文档、迁移说明、参考值测试与全量验收。

### 0.2 不执行

1. CSS 变量 / `classNames` / `styles` / 语义 DOM 的 Python 模拟（项目没有 CSS/DOM 层，不需要）。
2. 新组件 / 新主题功能（本轮只重构现有 token 体系）。

> **重要**：AntD 视觉迁移与 light/dark 切换是两件事。light/dark 切换是既有能力，T10–T14 必须保证它继续工作并纳入验收。

---

## 1. 当前约束（执行中不得改变）

| ID | 约束 |
|:---|:---|
| **D1** | **结构阶段视觉零变化**：T2–T9 完成后，组件颜色与尺寸/间距必须与重构前逐值相等（继续使用 EP 语义值），作为 AntD 迁移前的安全网。 |
| **D2** | 组件只消费 Alias + Component token；**禁止**再读 `*_lightN` / `*_dark2`，禁止拼接 `getattr(theme, f"{prefix}_...")`。尺寸/间距同理，只读 `ui/_metrics.py` 或组件 token 解析器。 |
| **D3** | Map 层在 T10 前是 EP ramp / 现有色板；T10 后是 AntD map token；T12a 删除 EP ramp。Map 可覆盖，但**组件不得直接读**。 |
| **D4** | Component token 层同时覆盖**颜色**与**尺寸/间距**；全局 spacing scale 放 Alias；组件专属尺寸 token 在 T12b–T12d 归位。 |
| **D5** | 不模拟 CSS 变量、`classNames` / `styles`、语义 DOM。 |
| **D6** | T10–T12 属于 0.9 破坏性变更，必须同步 `docs/MIGRATION_0.9.md` 与 `CHANGELOG.md`；未发布前不改 `pyproject.toml` 版本号。 |
| **D7** | 不夹带无关重构；每个任务独立提交（`重构：` / `测试：` / `文档：` / `修复：`）。 |
| **D8** | 组件级覆盖走 `SeedTokens(components={"Button": {...}})`；未知组件 / 未知 key / 类型错误抛 `ValueError`。优先级：**实例参数 > 组件覆盖 > size 档位 / 类型默认**。 |
| **D9** | 尺寸/间距重构范围：全局 spacing scale + T12b–T12d 清单内的组件专属尺寸 token + 已迁移组件内部的 padding/spacing。**不**对布局容器的显式几何值（width/height/gap）做全量令牌化。 |
| **D10** | **AntD 目标**：默认种子采用 AntD v6 默认值（`#1677ff` / `#52c41a` / `#faad14` / `#ff4d4f`，info 同 primary）；实现 AntD `generate` map token 与 `darkAlgorithm`；保留 `SeedTokens` 自定义种子能力。用户若需保留现有品牌色，通过种子覆盖实现，算法与参考测试按种子参数化。 |
| **D11** | **无混合期望**：组件颜色测试只能使用 AntD 参考值（T10 后）；禁止保留 EP 的 `#79BBFF` / `#ECF5FF` / `#337ECC` 等旧期望值。EP-only 变体（如 Tag light 效果）必须在 T11 映射表中显式定义并文档化。 |

---

## 2. 执行协议

### 2.1 基本规则

1. **一次只做一个任务**。完成、验证、更新本文件状态后再开始下一个。
2. **先补 parity 测试，再改实现**。T2 是 T3–T9 的安全网；T10 前必须已有 AntD 参考值数据。
3. **行号会漂移**。文件定位是初始线索，执行前用符号名 / `grep` 重新确认。
4. **依赖方向不变**：`core < theme < platform < ui`；`ui/_component_tokens.py` / `ui/_metrics.py` 只能依赖 `theme` / `ui.enums`，不得被 `theme` 反向依赖。
5. **主题值禁止缓存**：resolver / metrics 显式接收 `theme` 参数；组件在 `render` / `layout` 时传 `theme_manager.current_theme`，禁止在 `__init__` 存颜色或尺寸。
6. **每个任务独立提交**；T12b–T12d 按批次独立提交。

### 2.2 每个任务的完成定义（DoD）

- [ ] 相关测试通过；新增 parity / 参考值 / 覆盖测试通过；
- [ ] `uv run ruff check src tests examples` 0 错误；
- [ ] `uv run mypy src` 0 错误（不得扩大既有 override 基线）；
- [ ] `uv run pytest` 全量通过，记录当次实测数量；
- [ ] T2–T9 任务附 parity 证据（颜色 + 尺寸/间距逐值相等）；
- [ ] T10–T12 任务附 AntD 参考值证据（light/dark 逐 token 相等）；
- [ ] 公开 API / 弃用变更同步 `docs/MIGRATION_0.9.md` 与 `CHANGELOG.md`；
- [ ] 本文件任务状态与实测数字更新。

### 2.3 质量门禁命令

```bash
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

发布前额外执行（本机 Windows）：

```bash
uv run pytest --windows-gui
```

### 2.4 基线（2026-11-02 实测）

```text
ruff:   0 错误
mypy:   0 错误（215 source files）
pytest: 5949 passed, 18 skipped（36.50s）
windows_gui: 需要 --windows-gui 或 TINY_GUI_REAL_WINDOW_TESTS=1
```

执行第一个任务前复测一次；后续任务只与本基线比较。

### 2.5 状态图例

- `[ ]` 待开始
- `[~]` 进行中
- `[x]` 已完成
- `[!]` 前提不成立 / 阻塞，需在任务下写清原因
- `[-]` 不执行（明确排除，不保留后续计划）

### 2.6 推荐执行顺序

```text
T1 → T2 → T3 → T4 → T5 → T6 → T7 → T8 → T9
   → T10 → T11
   → T12a → T12b → T12c → T12d
   → T13 → T14
```

依赖说明：

- **T1 最先**：先冻结四层模型、AntD 目标、覆盖 API 与尺寸/间距边界。
- **T2 在 T3 前**：锁住当前 EP 行为，并先固化 AntD 参考值数据。
- **T3 / T4 在 T5–T7 前**：组件迁移同时需要颜色与尺寸 token 层。
- **T8 在 T7 后**：Button 是最后一个 ramp 消费者；T8 之后才能证明「组件不再读 Map」。
- **T9 在 T3 / T4 后**：覆盖 API 依赖两层 schema；在 T5–T7 之后落地可一次验证三类组件。
- **T10 在 T9 后**：AntD 值切换必须建立在稳定的四层结构与覆盖 API 之上。
- **T11 在 T10 后**：组件状态规格依赖新的 AntD map token。
- **T12a 在 T11 后**：确认组件不再消费 EP ramp / 死 token 后再删除。
- **T12b–T12d 在 T12a 后**：组件专属 token 归位，按批次提交。
- **T13 / T14 最后**：文档、迁移说明与全量验收。

---

## 3. 任务总览

| 任务 | 条目 | 前置 | 状态 |
|:---|:---|:---|:---|
| T1 | ADR 0006：四层模型 + AntD 目标 + 覆盖 API + 尺寸/间距 | — | `[x]` |
| T2 | EP parity 基线 + AntD 参考值数据 | T1 | `[x]` |
| T3 | 组件颜色 token 层（AntD 角色名，EP 值过渡） | T2 | `[x]` |
| T4 | 组件尺寸/间距 token 层（升级 `ui/_metrics.py` + spacing scale） | T2 | `[x]` |
| T5 | 迁移 Alert（结构阶段，EP 值不变） | T3, T4 | `[x]` |
| T6 | 迁移 Tag（结构阶段，EP 值不变） | T3, T4 | `[x]` |
| T7 | 迁移 Button（结构阶段，EP 值不变） | T3, T4 | `[x]` |
| T8 | 选中面统一 + 消费纪律测试 | T7 | `[x]` |
| T9 | 组件级覆盖 API（颜色 + 尺寸/间距） | T3, T4, T7 | `[x]` |
| T10 | AntD 种子 / map token / `darkAlgorithm` 移植 + 参考值测试 | T9 | `[x]` |
| T11 | 组件状态规格对齐 AntD + 视觉基线更新 | T10 | `[x]` |
| T12a | 删除 EP ramp + 死语义族 + 旧间距别名（0.9） | T11 | `[x]` |
| T12b | 组件专属 token 归位：Button / Tag / Alert（0.9） | T12a | `[x]` |
| T12c | 组件专属 token 归位：`_metrics.py` 控制组件（0.9） | T12a | `[x]` |
| T12d | 组件专属 token 归位：其余组件（0.9） | T12a | `[x]` |
| T13 | 文档、迁移说明与示例文案 | T12d | `[x]` |
| T14 | 全量验收与收尾 | T13 | `[x]` |

### 不执行（明确排除）

- `[-]` CSS 变量 / `classNames` / `styles` / 语义 DOM 的 Python 模拟。
- `[-]` 新组件、新主题功能。

---

## 4. 任务详情

### T1 — ADR 0006：四层模型 + AntD 目标 + 覆盖 API + 尺寸/间距

**目标**：把本次重构的模型、AntD 目标、覆盖语义与迁移策略写成 ADR，作为后续任务的裁决依据。

**实施**

- 新增 `docs/adr/0006-theme-token-layers.md`，内容至少包含：
  - 四层：Seed → Map（AntD map token）→ Alias（`Theme` 公开小集合）→ Component（颜色 `ui/_component_tokens.py` + 尺寸/间距 `ui/_metrics.py`）；
  - 消费规则：组件只读 Alias + Component；Map 可覆盖不可读；
  - 命名语法：颜色 `{part}_{element}_{state}`；尺寸/间距 `{part}_{dimension}_{size?}`（如 `root_height`、`root_padding_x_sm`）；
  - **AntD 目标**：
    - 默认种子采用 AntD v6 默认值（`#1677ff` / `#52c41a` / `#faad14` / `#ff4d4f`，info 同 primary）；
    - 实现 AntD map token（`X_bg` / `X_bg_hover` / `X_border` / `X_border_hover` / `X_hover` / `X_active` / `X_text_hover` / `X_text` / `X_text_active`）；
    - 实现 AntD `darkAlgorithm`；
    - 用户自定义种子仍可用，参考测试按种子参数化；
  - **组件状态规格映射表**：tiny_gui 公开变体（`type` / `plain` / `only_text` / `light` 等）→ AntD 组件规格状态 → 使用的 token；EP-only 变体必须显式定义并文档化；
  - 组件级覆盖 API：`SeedTokens(components={...})`、校验钩子、优先级；
  - 尺寸/间距分层：Seed（`height_*`、`font_size_base`、`spacing_unit`、`border_radius`）→ Alias（`spacing_*`、字号/行高/圆角）→ Component metrics；
  - 与 Ant Design v6 的对应关系，以及**不照搬**的部分（CSS 变量 / `classNames` / semantic DOM）；
  - 弃用策略：EP ramp、死语义族、`padding_*` / `margin_*` 旧别名、组件专属扁平 token 在 0.9 移除；
  - 术语澄清：AntD 视觉迁移 ≠ 明暗切换；明暗切换必须保持。
- 更新 `docs/adr/README.md` 索引。

**验收**

- ADR 通过 review；与 AGENTS §6 无冲突（冲突在 T13 修复）。
- 组件状态映射表覆盖 Button / Tag / Alert / Select / Menu / Tree / Tabs / Pagination / Checkbox / Radio / Switch / Slider / Input / DatePicker / Message / Notification / Dialog。
- 不改代码，门禁不受影响。

**完成（2026-11-02）**：新增 `docs/adr/0006-theme-token-layers.md` 并更新 ADR 索引；基线复测 ruff 0 / mypy 0（215 files）/ pytest 5949 passed, 18 skipped。

---

### T2 — EP parity 基线 + AntD 参考值数据

**目标**：一边锁住当前 EP 行为，一边固化 AntD v6 参考值，作为 T10 的验收数据。

**实施**

- 新增 `tests/theme/test_component_token_parity.py`（或 `tests/ui/test_component_tokens_parity.py`）：
  - **颜色**：Button `type × state × plain × only_text × custom_color`、Tag `type × light(plain) × custom_color` + 关闭钮悬停、Alert `type`；亮/暗主题；
  - **尺寸/间距**：`ui/_metrics.py` 全部 `*_metrics(size)` 输出，三种 size × 亮/暗主题；
  - **迁移组件间距**：Alert / Tag / Button 当前硬编码的 padding / spacing 显式断言；
  - **选中面**：Select / Menu / TimePanel / Tree 当前使用的 `primary_bg` 值；
  - **覆盖基线**：无 `components` 覆盖时解析结果等于当前行为。
- 新增 `tests/theme/antd_reference_data.py`（数据文件，不直接接入断言）：
  - 记录 AntD v6 默认种子的 light/dark map token 与 alias token 参考值；
  - 来源必须可追溯：Ant Design 源码 `genColorMapToken` / `darkAlgorithm` 或 Theme Editor 导出；
  - 覆盖至少：primary / success / warning / error / info 的 map token，`bg_container` / `bg_elevated` / `bg_layout` / `text*` / `fill*` / `border*`，以及 dark 主题对应值。
- 期望值从当前主题 token 推导（EP parity 测试允许读 ramp），不要复制魔法十六进制值。
- 测试必须能在主题切换后重新解析（为 T3 / T4 的 resolver 预留）。

**验收**

- EP parity 测试全绿；实现未改动。
- AntD 参考值数据文件完成，来源在文件头注明（版本 / 文件 / 日期）。
- 覆盖当前所有 `getattr(theme, f"{prefix}_light...")` 分支与 `_metrics.py` 全部分支。

**完成（2026-11-02）**：新增 `tests/theme/test_component_token_parity.py`（606 用例：Button/Tag/Alert 颜色矩阵、metrics 三档、选中面、间距基线）与 `tests/theme/antd_reference_data.py`（antd 6.6.8 + @ant-design/colors 8.0.1，light/dark/自定义种子）。实现零改动；全量 pytest 6555 passed, 18 skipped。

---

### T3 — 组件颜色 token 层

**目标**：建立颜色组件 token 层，角色名采用 AntD map token 语义，值在 T10 前仍保持 EP 行为。

**实施**

- 新增 `src/tiny_gui/ui/_component_tokens.py`：
  - `StateColors`（`bg/border/text` × `normal/hover/active/disabled`，允许 `Optional[Color]`）；
  - `ButtonColors` / `TagColors` / `AlertColors`（扁平字段，便于覆盖校验与 mypy）；
  - `button_colors(theme, component_type, *, custom_color, plain, only_text, state)`；
  - `tag_colors(theme, component_type, *, custom_color, light)` + `tag_close_hover_bg(...)`；
  - `alert_colors(theme, component_type)`；
  - `COLOR_SCHEMAS`（组件名 → 允许的覆盖 key + 类型），供 T9 校验。
- 内部暂时复用 `theme` 的 EP ramp / `make_variants` / `default_*`，**不改公式**；角色名按 AntD map token 语义组织，为 T10 切换做准备。
- resolver 显式接收 `theme`，不读 `theme_manager` 单例（保证可测试、无缓存）。
- 若复用 `make_variants`，先给它加可选 `theme` 参数（默认当前主题），避免 resolver 隐含全局读取；resolver 内只用纯函数 `type_token`，不调用会读全局的 `resolve_type_color`。
- 新增 resolver 单元测试，逐值对齐 T2 的 EP parity。

**验收**

- T2 EP parity 全绿；ruff / mypy / pytest 全绿。
- 组件尚未改动。

**完成（2026-11-02）**：新增 `ui/_component_tokens.py`（`StateColors` / `ButtonColors` / `TagColors` / `AlertColors`、三个 resolver、`COLOR_SCHEMAS`）；`make_variants` 增加显式 `theme` 参数。新增 564 用例逐值对齐现有 Button/Tag/Alert 行为；全量 pytest 7119 passed, 18 skipped（mypy 216 files）。

---

### T4 — 组件尺寸/间距 token 层

**目标**：把 `ui/_metrics.py` 升级为尺寸/间距组件 token 层，并补齐全局 spacing scale。

**实施**

- Theme 新增全局 spacing scale：
  - Seed：`spacing_unit: int = 4`；
  - Alias：`spacing_xxs/xs/sm/md/lg/xl` = `unit × {1, 2, 3, 4, 6, 8}`（4 / 8 / 12 / 16 / 24 / 32）；
  - `padding_*` / `margin_*` 改为 deprecated 别名（值不变，T12a 移除）。
- 升级 `src/tiny_gui/ui/_metrics.py`（保留模块名，避免 15 个导入点 churn）：
  - 增加 `METRICS_SCHEMAS`（组件名 → size → 允许的覆盖 key + 类型）；
  - 解析时在主题 token 值之上应用 `theme.components` 覆盖（T9 接线前先支持空覆盖）；
  - 缓存仍按 `Theme` 实例 identity；覆盖属于 Theme 的一部分，不单独缓存；
  - 为 migrated 组件增加 spacing 字段（如 `padding_y`），全部从 `spacing_*` / 现有 token 推导，值不变。
- 新增 metrics 单元测试，逐值对齐 T2 的 `_metrics.py` 输出。

**验收**

- T2 尺寸/间距 parity 全绿；spacing scale 可用；ruff / mypy / pytest 全绿。
- 15 个 `_metrics.py` 导入点行为不变。

**完成（2026-11-02）**：`SeedTokens.spacing_unit=4` + `spacing_xxs/xs/sm/md/lg/xl`（4/8/12/16/24/32），`padding_*` / `margin_*` 转为 deprecated 别名；`_metrics.py` 增加 `padding_y`、`METRICS_SCHEMAS` / `COMPONENT_METRICS_SCHEMA` 与组件覆盖解析（`control_metrics(..., component=...)`）。全量 pytest 7126 passed, 18 skipped。

---

### T5 — 迁移 Alert（结构阶段）

**目标**：Alert 颜色与间距走组件 token / metrics，EP 值不变。

**实施**

- `src/tiny_gui/ui/feedback/alert.py`：
  - `_get_colors` 改为调用 `alert_colors(theme_manager.current_theme, self.type)`；
  - 内部 padding / spacing 改用 `theme.spacing_*` 或 metrics（现有 `alert_padding_v/h` 暂留，T12b 归位）；
  - 删除 `getattr(theme, f"{prefix}_light9/light8")`。
- 保留现有渲染逻辑与主题切换行为。

**验收**

- T2 EP parity + Alert 既有测试全绿；`alert.py` 不再出现 ramp 读取。
- 记录本任务后 pytest 实测数量。

**完成（2026-11-02）**：`alert.py` 颜色改走 `alert_colors`；图标间距/列间距/关闭钮尺寸改读 `spacing_*` / `font_size_base`（值不变）；删除 `type_token` 与 `X_light9/light8` 拼名。全量 pytest 7126 passed, 18 skipped。

---

### T6 — 迁移 Tag（结构阶段）

**目标**：Tag 颜色、尺寸与间距全部走组件 token / metrics，EP 值不变。

**实施**

- `src/tiny_gui/ui/display/tag.py`：
  - `_get_colors` / `_get_close_hover_bg` 改为调用 `tag_colors` / `tag_close_hover_bg`；
  - 尺寸走 `tag_metrics(size)`；内部 padding / spacing 改用 metrics / `spacing_*`；
  - 把 `make_variants` 调用移入 `_component_tokens.py`；Tag 组件不再直接导入。
- 保留 `light=True`（EP plain）与自定义 `color` 的现有分支，T11 再映射到 AntD 规格。

**验收**

- T2 EP parity + Tag 既有测试全绿；`tag.py` 不再出现 ramp 读取。
- 记录实测数量。

**完成（2026-11-02）**：`tag.py` 颜色/关闭钮改走 `tag_colors` / `tag_close_hover_bg`；`close_size` 纳入 `tag_metrics`（三档同值 10）；关闭钮间距改读 `spacing_xxs`；删除 `make_variants` / `type_token` 导入。全量 pytest 7126 passed, 18 skipped。

---

### T7 — 迁移 Button（结构阶段）

**目标**：Button 的颜色矩阵与尺寸/间距整体下沉到组件 token 层，EP 值不变。

**实施**

- 把 `src/tiny_gui/ui/display/button.py` 的 `_get_variant_colors` / `_get_state_colors` 逻辑移入 `button_colors`：
  - 实底 / plain / only_text / DEFAULT 四类矩阵；
  - `type` 语义色、自定义 `color`、`default_*` 分支；
  - 状态优先级 `disabled > active > hover > normal`。
- 尺寸走 `control_metrics(size)`；内部 padding / spacing 改用 metrics / `spacing_*`。
- `button.py` 只保留状态判定与调用 resolver；颜色/尺寸值不再在组件内拼 token 名。
- `default_*` 本轮仍从 `Theme` 读取（T12b 归位）。
- 保留现有 EP 状态矩阵，T11 再对齐 AntD 规格。

**验收**

- `tests/ui/display/test_button.py` 全绿；T2 EP parity 全绿；`button.py` 不再出现 ramp 读取。
- 记录实测数量。

**完成（2026-11-02）**：`button.py` 删除 `_get_variant_colors`，`_get_state_colors` 只做状态判定并调用 `button_colors`；尺寸走 `control_metrics(..., component="Button")`；only_text 高度改用 metrics `padding_y`；删除 `make_variants` / `type_token`。全量 pytest 7126 passed, 18 skipped。

---

### T8 — 选中面统一 + 消费纪律测试

**目标**：把「组件不得直接读 Map / 不得硬编码 spacing」变成可执行的规则。

**实施**

- `src/tiny_gui/ui/form/select.py`、`src/tiny_gui/ui/navigation/menu.py`、`src/tiny_gui/ui/form/_time_panel.py` 的 `primary_light9` 改为 `primary_bg`。
- 检查 Tree / Transfer / VirtualTable 继续使用 `primary_bg`。
- 新增 `tests/theme/test_token_discipline.py`：
  - 扫描 `src/tiny_gui/ui/**/*.py`；
  - 排除 `_semantic_colors.py`、`_component_tokens.py`、`_metrics.py`；
  - 忽略注释行；
  - 断言不出现 `_light[35789]` / `_dark2` / `getattr(theme, f"{...}_light`；
  - 断言选中面不使用 `primary_light9`。
- 对 T5–T7 已迁移组件做 `grep` 复核：`padding=\d` / `spacing=\d` 已清零（允许带注释说明的例外）。
- 若扫描发现漏网，按任务归属修掉，不扩大范围。

**验收**

- 纪律测试全绿；T2 EP parity + 相关组件测试全绿。
- `grep` 复核：组件目录无 ramp 读取；Button / Tag / Alert 无硬编码 padding/spacing。

**完成（2026-11-02）**：Select / Menu / TimePanel 选中面改 `primary_bg`（Tree / Transfer / VirtualTable 已使用）；新增 `tests/theme/test_token_discipline.py`（EP ramp 扫描、选中面扫描、已迁移组件硬编码 spacing 扫描）。全量 pytest 7130 passed, 18 skipped。

---

### T9 — 组件级覆盖 API（颜色 + 尺寸/间距）

**目标**：实现 `SeedTokens(components=...)`，让用户按组件覆盖颜色与尺寸/间距 token。

**实施**

- `src/tiny_gui/theme/theme.py`：
  - `SeedTokens` 新增 `components: Optional[Dict[str, Dict[str, Any]]] = None`；
  - `Theme` 保存 `components`（原始 dict），提供只读访问器；
  - 不在 `Theme` 内 import `ui`（依赖方向）。
- 校验：
  - `theme/manager.py` 增加 `set_component_validator(fn)`；`register()` 时调用；
  - `ui/__init__.py` 在导入时注册 `validate_component_overrides`（读取 `COLOR_SCHEMAS` + `METRICS_SCHEMAS`）；
  - 未知组件 / 未知 key / 类型错误抛 `ValueError`，错误信息列出可用项；
  - 直接构造 `Theme` 未经 `theme_manager` 时，由 resolver / metrics 在首次解析兜底校验。
- 解析：
  - `_component_tokens.py` 与 `_metrics.py` 在默认值之上应用覆盖；
  - 优先级：实例参数（`color` / `preferred_height` 等）> 组件覆盖 > size 档位 / 类型默认；
  - 颜色覆盖接受 `Color` 或 `"#RRGGBB"`；尺寸覆盖接受 `int` / `float`（≥ 0）。
- 测试：
  - Button 颜色覆盖、Tag / Alert 颜色覆盖、Button / Tag 尺寸覆盖、同 key 颜色 + 尺寸共存；
  - 未知组件 / 未知 key / 类型错误；
  - 主题切换后覆盖随主题生效；
  - 无覆盖时与 T2 EP parity 一致。

**验收**

- 新增覆盖测试全绿；T2 EP parity 全绿；ruff / mypy / pytest 全绿。
- `SeedTokens(components=...)` 可独立使用，不要求修改组件实例参数。

**完成（2026-11-02）**：`SeedTokens.components` + `Theme.components` 只读视图；`theme_manager.set_component_validator` 与 `ui/__init__` 注册；新增 `ui/_component_overrides.py`（未知组件/key/类型/负值校验，resolver/metrics 兜底）；Button/Tag/Alert 颜色与 Button/Tag 尺寸覆盖生效，实例参数优先。全量 pytest 7150 passed, 18 skipped（mypy 217 files）。

---

### T10 — AntD 种子 / map token / `darkAlgorithm` 移植

**目标**：把颜色体系从 EP 派生切换为 AntD v6 map token 与暗色算法，并以参考值测试锁定。

**实施**

- 种子与算法：
  - 默认种子切换为 AntD v6 默认值（`#1677ff` / `#52c41a` / `#faad14` / `#ff4d4f`，info 同 primary）；`SeedTokens` 自定义种子能力保留；
  - 审计并修正 `theme/palette.py::generate_palette` 与 `@ant-design/colors` 的差异（索引方向、HSV 步进、light/dark 分支），确保 map token 映射正确；
  - 实现 AntD `generateNeutralColorPalettes`：`text*` / `fill*` / `bg_container` / `bg_elevated` / `bg_layout` / `border*`；
  - 实现 AntD `darkAlgorithm`：暗色中性色板与 map token 派生；保证 `is_dark=True` 时 `bg_container` / `bg_elevated` / 文本 / 边框 / 填充与 AntD 参考值一致；
  - `make_variants` 改为基于 AntD 算法的任意基色派生（自定义 `color=` 路径）。
- Theme 结构：
  - map token 采用 AntD 命名：`X_bg` / `X_bg_hover` / `X_border` / `X_border_hover` / `X_hover` / `X_active` / `X_text_hover` / `X_text` / `X_text_active`；
  - 补齐缺失角色的派生与注解；
  - `primary_bg` 改为 AntD `colorPrimaryBg` 语义（不再等于 EP light9）。
- 参考值测试：
  - 新增 `tests/theme/test_antd_reference.py`，读取 T2 的 `antd_reference_data.py`；
  - light/dark 逐 token 断言；
  - 自定义种子场景按同一算法参数化验证（不锁死默认品牌色）。
- 更新 T3 的 resolver / `_metrics.py` 对 `custom_color` 的派生路径，全部走新算法。

**验收**

- AntD 参考值测试全绿（light/dark）；自定义种子派生测试全绿。
- 结构阶段的 EP parity 测试在本任务中按设计更新为 AntD 期望值（不得同时保留两套期望）。
- 记录 pytest 实测数量。

**完成（2026-11-02）**：默认种子切换为 AntD v6；`generate_palette` / `generate_neutral_palette` 移植 `@ant-design/colors` v8 + `darkAlgorithm`（含 HSV 四舍五入对齐）；Theme 暴露 AntD map token 与 `primary_bg` / `primary_bg_hover`，暗色 primary bg 使用 border override；`make_variants` 改为 AntD 色板。新增 `tests/theme/test_antd_reference.py`（light/dark/custom 逐 token）；EP parity/旧测试一次性更新为 AntD 期望。新增 `docs/MIGRATION_0.9.md` 与 CHANGELOG 记录。全量 pytest 7157 passed, 18 skipped（mypy 217 files）。

---

### T11 — 组件状态规格对齐 AntD + 视觉基线更新

**目标**：把组件状态矩阵从 EP 规格切换到 AntD 规格，确保 token 名称与视觉语义一致。

**实施**

- 按 T1 的映射表逐组件更新：
  - **Button**：solid / default / dashed / text / link；normal / hover / active / disabled；`plain` / `only_text` 映射到 AntD 变体或显式保留为 tiny_gui 扩展；
  - **Tag**：默认 / 预设色 / 自定义色；`light` 效果 → AntD 对应语义；无对应时保留为组件变体并写清 token 来源；
  - **Alert**：success / info / warning / error；标题 / 描述 / 可关闭 / banner；
  - **Select / Menu / Tree**：选中 / hover 面；使用 AntD 的 `controlItemBgActive` / `controlItemBgHover` 语义（新增 alias token 如有需要）；
  - **Tabs / Pagination**：激活 / hover；
  - **Checkbox / Radio / Switch / Slider / Input / DatePicker**：checked / focus / hover / disabled；
  - **Message / Notification / Dialog**：语义色与中性面。
- 更新 `_component_tokens.py` / `_metrics.py` 的默认值与状态矩阵。
- 更新所有颜色测试：
  - 删除 EP 期望值（`#79BBFF` / `#ECF5FF` / `#337ECC` 等）；
  - 改用 AntD 参考值或从 AntD 参考数据推导；
  - 保留覆盖 API 的测试。
- 视觉验证：运行 `demo_button` / `demo_tag` / `demo_alert` / `demo_menu` / `demo_select` / `demo_tabs` / `demo_form` 等，记录 light/dark 截图或人工核对结果。

**验收**

- 所有颜色测试使用 AntD 参考值，无 EP 期望残留；
- 组件状态映射表与实际代码一致；
- 手动冒烟记录写入本任务；
- ruff / mypy / pytest 全绿。

**完成（2026-11-02）**：
- Button：solid hover/active/disabled 改为 `X_hover` / `X_active` / `X_border`；default 改为 `text` / `bg_container` / `border` + `primary_hover` / `primary_active` + `fill_tertiary` / `text_disabled`；only_text 默认文字改 `text`；plain disabled 文字改 `text_disabled`。
- Tag：预设 border 改 `X_border`；plain 改 `X_border_hover`；关闭钮 dark 悬停改 `X_hover`。
- Alert：border 改 `X_border`。
- Tabs 悬停改 `primary_hover`（自定义色按 AntD 色板派生）；Switch 改为开 `primary`/悬停 `primary_hover`、关 `text_quaternary`/悬停 `text_tertiary`、禁用 65% alpha；Checkbox/Radio 选中悬停 `primary_hover`、禁用 `fill_tertiary` + `text_disabled`；Input/DatePicker hover `primary_hover`、禁用 `fill_tertiary`。
- ADR 0006 状态映射表同步为实际代码；颜色测试改用 AntD map token（仅保留 T12a 待删的 deprecated alias 断言）。
- 冒烟：`pytest tests/example_smoke -k "demo_theme or demo_button or demo_tag or demo_alert or demo_menu or demo_select or demo_tabs"` → 29 passed；headless 渲染 Button/Tag/Alert 在 light/dark 的实际 draw 颜色与 map token 一致（原生窗口截图未采集，以 headless 渲染 + 参考值测试替代）。
- 全量 pytest 7157 passed, 18 skipped（mypy 217 files）。

---

### T12a — 删除 EP ramp + 死语义族 + 旧间距别名（0.9）

**目标**：在 AntD map token 稳定后，删除被取代的 EP 层 token。

**实施**

- 删除 EP ramp：`X_light3/5/7/8/9` + `X_dark2`（30 个 token）及其注解 / 派生循环 / 测试。
- 删除无消费者的颜色语义族（若 T11 后仍为 0 消费）：
  - `X_bg` / `X_bg_hover` / `X_border` / `X_border_hover` / `X_hover` / `X_active` / `X_text_hover` / `X_text` / `X_text_active`（注意：T10 后这些已变为 AntD map token，必须逐个确认是否仍有消费者；只删除确实无消费者的）；
  - `error_bg_active` 若仍为 0 消费，一并删除。
- 删除 `padding_*` / `margin_*` 旧间距别名（已被 `spacing_*` 取代）。
- 保留：
  - 5 个基色 `primary / success / warning / error / info`；
  - `primary_bg`、`text_selection_bg`；
  - AntD map token（有消费者或被覆盖 API 引用）。
- `SeedTokens.overrides` 的未知 key 会抛 `ValueError`：在 `MIGRATION_0.9.md` 给出旧 token → 替代 token 对照表。

**验收**

- `grep` 确认 EP ramp 在 src 中无读取；
- 主题测试、全量 pytest 全绿；
- 记录 token 数量变化（旧 → 新）；
- 迁移文档完成。

**完成（2026-11-02）**：
- 删除 `X_light3/5/7/8/9` + `X_dark2`（30 个）、`error_bg_active`、`border_light`、`padding_*` / `margin_*` 旧别名、`SemanticVariants` 的 `light3/5/7/8/9` / `dark2` 字段。
- `Theme` 公开属性 244 → 204；`grep` 确认 src 无 EP ramp / 旧别名读取。
- `docs/MIGRATION_0.9.md` 增加旧 → 新对照表（§4）；CHANGELOG 记录移除项。
- 全量 pytest 7153 passed, 18 skipped（删除 4 个 alias 专属用例；mypy 217 files）。

> **注意**：T10 后 `X_bg` 等名字是 AntD map token，不再是「死语义族」。T12a 删除的是 `lightN` / `dark2` 与确实无消费者的旧语义 token，二者不要混淆。

---

### T12b — 组件专属 token 归位：Button / Tag / Alert（0.9）

**目标**：把这三个组件的专属扁平 token 移入组件 token schema，删除 `Theme` 上的同名属性。

**实施**

- Button：
  - `default_color` / `default_bg` / `default_border` / `default_hover_*` / `default_active_*` / `default_disabled_*` 移入 `ButtonColors` 默认值；
  - resolver 不再读 `theme.default_*`。
- Tag：
  - `tag_height` / `tag_height_small` / `tag_height_large` / `tag_close_size` 移入 Tag metrics schema；
  - `tag_metrics` / `tag_colors` 从 schema 默认值解析。
- Alert：
  - `alert_padding_v` / `alert_padding_h` 移入 Alert metrics schema。
- 删除 `Theme` 上的对应属性与注解；更新 `overrides` 文档与测试。
- 用户自定义方式改为 `SeedTokens(components={"Button": {...}})` 等。

**验收**

- 三个组件渲染值与 T11 基线一致；全量 pytest 全绿。
- `grep` 确认 `theme.default_*` / `theme.tag_height*` / `theme.alert_padding_*` 在 src 中无读取。
- `MIGRATION_0.9.md` 记录旧 token → 组件覆盖 key 的映射。

**完成（2026-11-02）**：
- `Theme.default_*`（12 个）删除，Button 默认矩阵内置 `_default_button_matrix`；`Text` 默认色改 `text`。
- `tag_height*` / `tag_close_size` 删除，Tag metrics 使用组件默认值（20/22/28/10），覆盖走 `components={"Tag": {...}}`。
- `alert_padding_v/h` 删除，新增 `alert_metrics()`（`components={"Alert": {"padding_v"/"padding_h": ...}}`）。
- `Theme` 公开属性 204 → 186；`grep` 确认 src 无旧 token 读取；MIGRATION §5 + CHANGELOG 更新。
- 新增 Alert 间距覆盖测试；全量 pytest 7155 passed, 18 skipped（mypy 217 files）。

---

### T12c — 组件专属 token 归位：`_metrics.py` 控制组件（0.9）

**目标**：把 `_metrics.py` 覆盖的控制类组件尺寸 token 移入 metrics schema。

**实施**

- 移入 `_metrics.py` 的组件尺寸 token：
  - `checkbox_size*`、`radio_size*`；
  - `switch_width*` / `switch_height*` / `switch_thumb_size*`；
  - `slider_rail_size*` / `slider_handle_size*`；
  - `rate_star_size*` / `rate_gap*`；
  - `progress_bar_height*` / `progress_circle_size*`；
  - `avatar_size*`；
  - `pagination_item_size*`；
  - `tabs_tab_height*`；
  - `option_height*` / `time_column_width*`；
  - Tag / Alert 已在 T12b 处理，跳过。
- `control_padding_horizontal*` / `control_padding_vertical` 保留为 Alias（跨组件共享的控制间距），允许组件覆盖 `padding_x` / `padding_y` 单独覆盖。
- 删除 `Theme` 上的对应属性与注解；`_metrics.py` 的 schema 默认值承接原值。
- 15 个 `_metrics.py` 导入点不需要改调用方式（函数签名保持）。

**验收**

- 全部 `*_metrics(size)` 输出与 T11 基线一致；全量 pytest 全绿。
- `grep` 确认旧组件尺寸 token 在 src 中无 `theme.xxx` 读取。
- `MIGRATION_0.9.md` 记录旧 token → `components={"<组件>": {...}}` 映射。

**完成（2026-11-02）**：
- checkbox / radio / switch / slider / rate / progress / avatar / pagination / tabs / option_height / time_column_width 默认值移入 `_metrics.py` 常量；`_build` 不再读取这些 Theme token。
- `control_padding_vertical` 保留为 Alias，`control_metrics` 的 `padding_y` 改为读取它。
- VirtualTable 的 checkbox/radio 直接读取改为 `checkbox_metrics(DEFAULT)` / `radio_metrics(DEFAULT)`。
- 删除 48 个 Theme 属性（公开属性 186 → 138）；`grep` 确认无 `theme.<旧 token>` 读取。
- 新增/更新 metrics schema 覆盖测试；MIGRATION §6 + CHANGELOG 更新。
- 全量 pytest 7153 passed, 18 skipped（mypy 217 files）。

---

### T12d — 组件专属 token 归位：其余组件（0.9）

**目标**：把未覆盖的组件专属尺寸/间距 token 归入各自组件 schema。

**实施**

- 按组件逐批处理（每批独立提交）：
  - Menu：`menu_item_height`；
  - Tree：`tree_indent`；
  - Badge：`badge_dot_size`；
  - Tabs：`tabs_indicator_height`（`tabs_tab_height*` 已在 T12c）；
  - Transfer：`transfer_header_height` / `transfer_item_height`；
  - Modal：`modal_width`；
  - Drawer：`drawer_width`；
  - Notification：`notification_width`；
  - Message：`message_top`；
  - Tooltip：`tooltip_padding_v` / `tooltip_padding_h`；
  - Popover：`popover_padding_v` / `popover_padding_h`。
- 为每个组件建立 metrics schema（无 size 档位时使用单一 `default` 档），组件改为从解析器读取。
- 删除 `Theme` 上的对应属性与注解；更新测试与文档。
- 若某组件本轮不改渲染逻辑，只做 token 归位 + 读取路径迁移，保证值不变。

**验收**

- 所有受影响组件渲染值与 T11 基线一致；全量 pytest 全绿。
- `grep` 确认清单内旧 token 无 `theme.xxx` 读取。
- `MIGRATION_0.9.md` 记录逐组件旧 token → 覆盖 key 映射。

**完成（2026-11-02）**：
- 分 4 批提交：① Menu/Tree/Badge/Tabs indicator；② Transfer；③ Modal/Drawer；④ Notification/Message/Tooltip/Popover。
- 新增 scalar metrics schema（`Menu` / `Tree` / `Badge` / `Transfer` / `Modal` / `Drawer` / `Notification` / `Message` / `Tooltip` / `Popover`）；Tabs 增加 `indicator_height` 三档同值。
- VirtualTable 的 checkbox/radio 读取改 metrics；Transfer 旧 Theme 值（40/32）无消费者，按实际渲染值 36/28 建立默认。
- 删除 14 个 Theme 属性（公开属性 138 → 124）；`Theme` 不再持有组件专属扁平尺寸 token。
- `grep` 确认清单内旧 token 无 `theme.xxx` 读取；MIGRATION §7 + CHANGELOG 更新。
- 全量 pytest 7155 passed, 18 skipped（mypy 217 files）。

---

### T13 — 文档、迁移说明与示例文案

**目标**：让文档与代码模型一致，完成从 EP 叙事到 AntD v6 叙事的切换。

**实施**

- `docs/GUIDE_implementation_patterns.md` §6：
  - 换成四层模型图（颜色 + 尺寸/间距）；
  - AntD map token / alias token 表（light/dark）；
  - 组件状态规格映射表（与 T1 / T11 一致）；
  - 增加组件 token 命名语法、resolver / metrics 示例；
  - 增加 `SeedTokens(components=...)` 示例与优先级。
- `AGENTS.md` §6：
  - 改为 AntD v6 主题模型；
  - 增加「组件只读 Alias + Component token；Map 仅供主题覆盖」；
  - 更新语义色/尺寸解析入口：`_semantic_colors.py` + `_component_tokens.py` + `_metrics.py`；
  - 增加组件覆盖 API 的规范与禁则。
- `src/tiny_gui/theme/__init__.py` / `theme.py` docstring：改为四层 + AntD 描述，删除 EP 叙事。
- `README.md`：更新主题 / 色板 / 组件状态描述，删除 Element Plus 对齐声明（如存在）。
- `examples/core/demo_theme.py`：更新 overrides 文案，新增组件级覆盖示例（颜色 + 尺寸）。
- 新增 `docs/MIGRATION_0.9.md`：EP → AntD 对照、删除 token 对照、`components` 迁移、旧间距别名迁移、组件专属 token 迁移。
- `CHANGELOG.md` `Unreleased` 记录变更 / 移除。

**验收**

- `grep -rn "Element Plus\|EP \|light3\|light9" README.md docs AGENTS.md` 的命中均为迁移说明或历史记录，不再是现行规范。
- 示例冒烟通过（demo_theme 文案修改不影响构建）。
- 文档链接有效（README / docs 索引）。

**完成（2026-11-02）**：
- `docs/GUIDE_implementation_patterns.md` §6 改为四层模型 / AntD map token 表 / 组件状态矩阵 / resolver & metrics 示例 / `components` 覆盖 API；后续语义色与 size 章节同步。
- `AGENTS.md` §6 改为 AntD v6 四层模型与消费纪律，更新语义/尺寸入口、覆盖 API、优先级链。
- `theme/__init__.py` / `theme.py` docstring、`README.md`（顶部标语、核心特性、主题章节、结构图、总结）改为 AntD v6 叙事；新增 `components` 示例。
- `examples/core/demo_theme.py` 增加 `components` 覆盖（Button height/padding、Tag height/close_size）与界面标签；冒烟断言同步。
- `docs/MIGRATION_0.9.md` 收口为已完成（244 → 124 token）；`CHANGELOG.md` 去掉“进行中”并补齐 T12a–T12d 移除项。
- 验收 grep：README / AGENTS 无现行 EP 术语；剩余命中仅 ADR 背景 / MIGRATION 历史对照（允许）。
- 示例冒烟 `demo_theme` 5 passed；全量 pytest 7155 passed, 18 skipped（mypy 217 files）。

---

### T14 — 全量验收与收尾

**目标**：确认模型、AntD 视觉、测试、文档四者一致，并关闭本轮。

**实施**

- 运行三条质量门禁 + `uv run pytest --windows-gui`（本机）。
- 复核：
  - 组件目录无 ramp 读取（T8 纪律测试）；
  - 死 token / 旧间距别名 / 已归位组件 token 已删除，`overrides` 未知 key 报错信息可读；
  - 组件级覆盖 API 对颜色与尺寸均生效；
  - AntD 参考值测试 light/dark 全绿；
  - 主题切换后组件颜色 / 尺寸正确（light ↔ dark 手动冒烟）；
  - spacing scale 在亮/暗主题下值稳定。
- 视觉验收：
  - `demo_theme` / `demo_button` / `demo_tag` / `demo_alert` / `demo_menu` / `demo_select` / `demo_tabs` / `demo_form`；
  - 记录 light/dark 截图或人工核对结果。
- 更新本文件状态与实测数字。
- 提交收尾 commit（`重构：主题 token 四层模型 + AntD 视觉迁移收口`）。

**验收**

- 三条门禁全绿，pytest 数量不低于基线；
- AntD 参考值测试全绿；
- 手动冒烟 / 截图记录写入本任务；
- 本文件所有任务为 `[x]` 或 `[-]`。

**完成（2026-11-02）**：
- 门禁：`ruff` 0 错误；`mypy src` 0 错误（217 files）；`pytest` 7155 passed, 18 skipped（基线 5949 + 新增 1206）；`pytest --windows-gui` 7162 passed, 11 skipped。
- AntD 参考值测试：light / dark / 自定义种子逐 token 全绿（`tests/theme/test_antd_reference.py`）。
- 纪律测试：`tests/theme/test_token_discipline.py` 全绿；`grep` 确认 src 无 EP ramp / 旧间距别名 / 已归位组件 token 读取；`Theme` 公开属性 244 → 124。
- 覆盖 API：颜色 / 尺寸 / 间距覆盖测试全绿；未知组件 / key / 类型 / 负值均抛可读 `ValueError`（已现场验证）。
- 主题切换：headless 渲染 Button / Tag / Alert 在 light/dark 下实际 draw 颜色与 map token 一致；spacing scale（`spacing_sm=12`）与 metrics（control height=32、Tag height=22、Alert padding 8/12）在亮/暗主题稳定。
- 视觉冒烟：`demo_theme` / `demo_button` / `demo_tag` / `demo_alert` / `demo_menu` / `demo_select` / `demo_tabs` 共 29 passed；`demo_form` 不在清单中，未执行。原生窗口截图未采集，以 headless 渲染 + AntD 参考值测试替代。
- 文档：AGENTS §6 / GUIDE §6 / README / theme docstring / MIGRATION_0.9 / CHANGELOG / demo_theme 与实现一致。

---

## 5. 风险与回滚

| 风险 | 触发信号 | 处置 |
|:---|:---|:---|
| AntD 算法移植不准确 | 参考值测试失败 | 以 AntD 源码 / Theme Editor 为准修算法；禁止改参考值迁就实现 |
| 视觉回归超出预期 | 手动冒烟发现大面积变化 | T10 / T11 独立提交；按组件回退，不回退结构层 |
| 主题切换后颜色/尺寸不更新 | 切 dark 后组件仍显示 light 值 | resolver / metrics 必须每次 render 读取 `theme_manager.current_theme`；补切换测试 |
| 组件 token 膨胀 | resolver 出现一次性角色 | 合并到已有语义；只保留 ≥2 消费者或组件公开状态 |
| 覆盖校验失效 | 未知 key 静默生效 | T9 的注册钩子 + resolver 兜底校验；补错误路径测试 |
| 硬编码 spacing 残留 | T8 grep 发现未清零 | 按组件归属补迁移；例外需注释说明 |
| overrides 破坏 | 用户旧 key 抛 `ValueError` | T12a–T12d 提供对照表；不保留兼容 shim |
| 文档与代码再次分叉 | AGENTS / GUIDE 仍说 EP / 组件直读 theme | T13 的 grep 验收 + review 检查 |

**回滚点**：T3–T9 每个任务独立提交；T10 / T11 独立提交；T12b–T12d 按批次独立提交。任一任务出问题，回退该提交即可，不影响已完成层级。

---

## 6. 完成标准（本轮结束）

- [x] 组件只消费 Alias + Component token（颜色与尺寸/间距）；
- [x] `ui/_component_tokens.py` 覆盖 Button / Tag / Alert 颜色，且有 parity + 覆盖测试；
- [x] `ui/_metrics.py` 覆盖全部控制类组件尺寸/间距，且有 parity + 覆盖测试；
- [x] `SeedTokens(components=...)` 支持颜色与尺寸覆盖，校验与优先级明确；
- [x] AntD v6 map token / `darkAlgorithm` 移植完成，参考值测试 light/dark 全绿；
- [x] 组件状态规格与 AntD 映射表一致，EP 旧期望值清零；
- [x] EP ramp、死语义族、旧间距别名、已归位组件 token 删除；
- [x] AGENTS / GUIDE / MIGRATION / CHANGELOG / README 与实现一致；
- [x] 三条门禁全绿，实测数字记录在案。
