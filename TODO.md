# Tiny GUI 0.8 架构收敛 TODO（冗余概念清理）

> 生成日期：2026-10-28
> 版本：**0.8（本轮不修改版本号，不新增 0.9 / 1.0 里程碑）**
> 来源：2026-10-28 架构审查 + 维护者逐项确认
> 历史：0.8 浮层模型重构（O1–O7）已完成，历史记录见 git / `CHANGELOG.md`；
> 本文件替换旧 TODO 内容，只描述本轮收敛工作。
> 用途：由开发者或 AI **按任务逐项执行**，一次只做一个任务。

---

## 0. 已确认决策（执行中不得改变）

| ID | 决策 |
|:---|:---|
| **D1** | 全部改动在 **0.8** 内完成，**不升版本号**；`pyproject.toml` 版本保持不变，CHANGELOG 写在 `Unreleased` 下，迁移说明追加到 `docs/MIGRATION_0.8.md`。 |
| **D2** | **A6：`Dialog` 不保留 `width=` 兼容参数**。构造参数直接改为 `dialog_width=`，传 `width=` 应抛 `TypeError`；仓库内没有 `Dialog(width=...)` 调用。 |
| **D3** | **A14 不动**：`CHART_*` 常量保持现状，只在文档中继续推荐 `ChartType`，不删常量、不改 `__all__`。 |
| **D4** | **B2 采用方案 B**：所有命令式浮层 API（`Dialog.info/success/warning/error/confirm/create`、`show_modal`）统一返回 `OverlayHandle`；调用方需要组件时用 `handle.component`。 |
| **D5** | **C2 不改名**：控制流 `Switch` 保持原名；需要表单开关时由使用者显式 `from tiny_gui.ui import Switch as FormSwitch`。本轮只更新文档与测试说明，不做别名迁移。 |
| **D6** | 其余条目按审查建议执行：A1–A13、B1、B3–B6、C1、C3。 |
| **D7** | 破坏性变更必须同步 `docs/MIGRATION_0.8.md` 与 `CHANGELOG.md`；不允许静默删除公开符号。 |

---

## 1. 执行协议

### 1.1 基本规则

1. **一次只做一个任务**。完成、验证、更新本文件状态后再开始下一个。
2. **先补 characterization 测试，再改实现**。涉及布局、浮层生命周期、事件路径的任务必须先记录当前行为。
3. **行号会漂移**。本文件中的文件定位是初始线索，执行前用符号名 / `grep` 重新确认。
4. **不夹带无关重构**。每个任务只做本任务列出的改动。
5. **依赖方向不变**：`core < theme < platform < ui`；`ui/overlay` 不得反向依赖 `ui/feedback`。
6. **不修改版本号**：`pyproject.toml` / `uv.lock` 的版本字段保持 0.8。
7. **每个任务独立提交**。提交信息使用中文，前缀遵循仓库习惯：
   `重构：` / `测试：` / `文档：` / `修复：`。
8. **执行顺序**：按第 1.6 节推荐顺序执行；跨批次依赖见各任务「前置」。

### 1.2 每个任务的完成定义（DoD）

- [ ] 现有相关测试通过，新增/更新的 characterization 测试通过；
- [ ] `uv run ruff check src tests examples` 0 错误；
- [ ] `uv run mypy src` 0 错误（若涉及既有 override 基线，需说明未扩大）；
- [ ] `uv run pytest` 全量通过，记录当次实测数量；
- [ ] 涉及布局 / 事件 / 生命周期的任务，跑对应基准或记录性能无显著回归；
- [ ] 公开 API 变化已写入 `docs/MIGRATION_0.8.md` 与 `CHANGELOG.md`；
- [ ] 本文件任务状态更新，记录实现方案 / 偏差 / 遗留问题。

### 1.3 质量门禁命令

```bash
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

发布前额外执行（本机 Windows）：

```bash
uv run pytest --windows-gui
```

### 1.4 基线（执行前先实测）

截至 2026-10-25 的已知基线（`AGENTS.md` / `CHANGELOG.md`）：

```text
ruff:   0 错误
mypy:   0 错误（202 文件）
pytest: 5411 passed, 18 skipped（约 27s）
windows_gui: 需要 --windows-gui 或 TINY_GUI_REAL_WINDOW_TESTS=1
```

执行第一个任务前必须先跑一次三条门禁，把**当次实测**写回本节；后续任务只与这次实测比较。

**当次实测（2026-10-28，执行 A8 前）：**

```text
ruff:   0 错误
mypy:   0 错误（202 文件）
pytest: 5427 passed, 18 skipped（23.71s）
```

**A 批次完成实测（2026-10-28）：**

```text
ruff:   0 错误
mypy:   0 错误（203 文件，portal.py 删除）
pytest: 5455 passed, 18 skipped（19.45s）
```

**B 批次完成实测（2026-10-28）：**

```text
ruff:   0 错误
mypy:   0 错误（205 文件，+_modal_surface / +_anchored_bubble）
pytest: 5493 passed, 18 skipped（19.12s）
```

### 1.5 状态图例

- `[ ]` 待开始
- `[~]` 进行中
- `[x]` 已完成
- `[!]` 前提不成立 / 阻塞，需在任务下写清原因
- `[-]` 本轮不做（保留记录）

### 1.6 推荐执行顺序

```text
A8 → A10 → A2 → A3 → A4 → A5 → A6 → A7 → A9 → A11 → A12 → A13 → A1
   → B1 → B2 → B3 → B4 → B5 → B6
   → C1a → C1b → C1c → C3 → C2（文档）
   → 文档定稿 + 全量门禁 + Windows 回归
```

依赖说明：

- **A8 最先**：`OverlayComponent` 迁包是 A3/A7/B1/B3/B4 的前置。
- **A6 在 B2/B3 前**：Dialog 参数与重复定义先清理，再改命令式返回与遮罩基座。
- **A5/A7 在 C1 前**：枚举别名与 Message 遗留面先收敛，再重构 service/view。
- **A4 在 B4 前**：方向枚举先统一，Tooltip/Popover 才能共享气泡。
- **B1 在 B2 前**：先统一生命周期语义，再统一命令式返回类型。
- **A1 在 B5 前**：Portal 测试先迁移到 Overlay，B5 再统一更新宿主查询测试。
- **A10 在 B6 前**：层默认表先去重，再做层名收敛。
- **C1 最后**：依赖 A5/A7/B1/B2 的稳定接口。

---

## 2. 范围总览

| 任务 | 条目 | 动作 | 破坏性 | 前置 | 状态 |
|:---|:---|:---|:---|:---|:---|
| A1 | 删除 `Portal`，顶层导出 `Overlay` | 删除 | 有 | A8 | `[x]` |
| A2 | `Center` 并入 `Align` | 合并实现 | 无 | — | `[x]` |
| A3 | `Visible` 并入 `Show(keep_alive=True)` | 合并实现 | 无 | A8 | `[x]` |
| A4 | 方向枚举统一 `OverlaySide` | 别名 | 极低 | — | `[x]` |
| A5 | 状态枚举统一 `ComponentType` | 别名 | 低 | — | `[x]` |
| A6 | Dialog 细节清理（删 `width`） | 重命名 | 有 | — | `[x]` |
| A7 | Message 遗留接口清理 | 删除死代码 | 无 | A8 | `[x]` |
| A8 | `OverlayComponent` 迁入 `ui/overlay` | 移动 | 无 | — | `[x]` |
| A9 | icons 取消星导出 | 收窄导出 | 有（小） | — | `[x]` |
| A10 | 层默认表去重 | 合并常量 | 无 | A8 | `[x]` |
| A11 | 删除 `Event.get_data()` | 删除 | 有 | — | `[x]` |
| A12 | 收缩 `core.__all__` | 收窄导出 | 极低 | — | `[x]` |
| A13 | `palette.alpha/mix` 退出公共导出 | 收窄导出 | 极低 | — | `[x]` |
| A14 | `CHART_*` 常量 | **不做** | 无 | — | `[-]` |
| B1 | 浮层生命周期动词/状态统一 | 语义收敛 | 有 | A7, A8, A6 | `[x]` |
| B2 | 命令式 API 统一返回 `OverlayHandle` | 返回类型变更 | 有 | B1, A6 | `[x]` |
| B3 | Dialog/Modal 共享 `_ModalSurface` | 内部重构 | 无 | A6 | `[x]` |
| B4 | Tooltip 基于 Popover 共享气泡 | 内部重构 | 无 | A4 | `[x]` |
| B5 | 宿主查询面收敛 | 收窄导出 | 有（小） | A1, B1 | `[x]` |
| B6 | Layer 名称收敛 | 别名映射 | 有 | A10, B5 | `[x]` |
| C1a | 统一 Message/Notification item 模型 | 内部重构 | 无 | A5, A7 | `[x]` |
| C1b | Message 策略移入 Service | 结构重构 | 中 | C1a, B1, B2 | `[x]` |
| C1c | Notification 策略移入 Service + 清理特例 | 结构重构 | 中 | C1b | `[x]` |
| C2 | 控制流 `Switch` 文档说明 | 仅文档 | 无 | A1 | `[x]` |
| C3 | `Padding`/`SizedBox` 约束计算共享 | 内部重构 | 无 | A2 | `[x]` |

---

## 3. A 批次：低风险收敛

### A1. 删除 `Portal`，顶层导出 `Overlay`

- 状态：`[x]`
- 前置：A8
- 目标：消除 `Portal` / `Overlay` 双名，顶层公共面与文档一致。

**完成记录（2026-10-28）**

- 删除 `ui/control_flow/portal.py`；`control_flow` / `ui` / `tiny_gui` 三层导出移除 `Portal`，顶层新增 `Overlay`。
- 测试迁移：`test_portal.py` → `tests/ui/control_flow/test_overlay_declarative.py`（全部显式 `layer="modal"`，合并 Provider context 作用域断言）；删除 `test_portal_overlay_equivalence.py`；`test_provider.py`、`test_overlay_owner_lifecycle.py` 改用 `Overlay`；`test_top_level_api.py` 增加 Overlay/Portal 断言。
- 文档：README 顶层清单、AGENTS §13.2、CHEATSHEET_solid、GUIDE_solid_style、MIGRATION §2/§4/§12、ADR 0004「0.8 收敛补充」注记；`src` 内提及 Portal 的注释改为描述性措辞（`rg "\bPortal\b" src` 无结果）。
- 偏差：无。门禁：ruff 0 / mypy 0（203 文件）/ pytest 5455 passed, 18 skipped。

**现状证据**

- `Portal` 是 `Overlay` 的纯兼容子类：`src/tiny_gui/ui/control_flow/portal.py`。
- 顶层 `tiny_gui` 导出 `Portal`，却没有导出 `Overlay`：`src/tiny_gui/__init__.py`。
- `ui/__init__.py` 同时导出 `Overlay` 与 `Portal`。
- `docs/MIGRATION_0.8.md` 仍写「`Portal` 保留」。

**改动步骤**

1. 删除 `src/tiny_gui/ui/control_flow/portal.py`。
2. `ui/control_flow/__init__.py`：删除 `Portal` 导入与 `__all__` 条目，更新模块 docstring。
3. `ui/__init__.py`：删除 `Portal` 导入与 `__all__` 条目；保留 `Overlay`。
4. `tiny_gui/__init__.py`：从 `.ui` 导入 `Overlay`，加入 `__all__`；删除 `control_flow` 中的 `Portal` 导入/导出。
5. 测试迁移：
   - `tests/ui/control_flow/test_portal.py` → 改为 `test_overlay_declarative.py`，`Portal(...)` 全部替换为 `Overlay(...)`；
   - `tests/ui/control_flow/test_portal_overlay_equivalence.py`：等价性已由 `Overlay` 单实现保证，删除该文件或合并有价值的断言到新测试；
   - `tests/ui/control_flow/test_provider.py`、`tests/ui/test_overlay_owner_lifecycle.py` 中的 `Portal` 改为 `Overlay(layer="modal")` / 对应层；
   - `tests/test_top_level_api.py`：`expected_control_flow` 删除 `Portal`，新增 `Overlay` 断言（从顶层导入）。
6. 文档：
   - `docs/MIGRATION_0.8.md` 表格 `Portal` 行改为「删除，新代码用 `Overlay`」；
   - `docs/GUIDE_overlay.md`、`docs/GUIDE_implementation_patterns.md` §13、`AGENTS.md` §13/§20 中的 `Portal` 用法改为 `Overlay`；
   - `docs/adr/0004-overlay-order-authority.md` 增加一条「0.8 补充：Portal 已删除」注记，不重写历史决策正文。

**对外影响 / 迁移**

- 删除：`tiny_gui.Portal`、`tiny_gui.ui.Portal`、`tiny_gui.ui.control_flow.Portal`。
- 替代：`Overlay(child=..., layer=...)`，顶层 `tiny_gui.Overlay`。
- `Overlay` 默认 `layer=None`（内联）；原先 `Portal` 默认 `layer="modal"`，迁移时必须显式写 `layer="modal"`。

**测试 / 验收**

- `uv run pytest tests/ui/control_flow tests/ui/test_overlay_owner_lifecycle.py tests/test_top_level_api.py`。
- `rg "\bPortal\b" src` 无结果；文档无失效链接。

**风险 / 备注**

- `Portal` 默认层与 `Overlay` 不同，测试迁移时不得只改名，需补显式 `layer=`。

---

### A2. `Center` 并入 `Align`

- 状态：`[x]`
- 前置：无
- 目标：删除 `Center` 与 `Align(CENTER)` 的重复布局实现，保留 `Center` 公开名。

**完成记录（2026-10-28）**

- `Center` 改为 `Align` 子类（仅保留构造器），删除自有 `layout` / `render` / `get_preferred_size`。
- 合并前先补 6 个等价性用例（5 组约束参数化 + 子类断言）：布局返回值、preferred、子组件 bounds 与 `Align(CENTER)` 一致。
- 偏差：`docs/GUIDE_layout.md` 无 `Center` 章节，改为在 `README.md` 组件表标注「`Align(CENTER)` 便捷别名」（另在 `center.py` docstring 注明）。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 5438 passed, 18 skipped。

**现状证据**

- `src/tiny_gui/ui/layouts/center.py` 与 `src/tiny_gui/ui/layouts/align.py` 的布局逻辑同构；`Align(alignment=Alignment.CENTER)` 在 `width_factor/height_factor=None` 时行为一致。
- `Center` 额外约 60 行重复约束计算与 `get_preferred_size`。

**改动步骤**

1. 将 `Center` 改为 `Align` 的子类：
   ```python
   class Center(Align):
       def __init__(self, child=None, key=None):
           super().__init__(child=child, alignment=Alignment.CENTER, key=key)
   ```
2. 删除 `Center` 自有 `get_preferred_size` / `layout` / `render`。
3. 确认 `Align` 的 `int()` 边界转换不会造成可见差异；若有 sub-pixel 断言，按现有 Align 行为统一。
4. 文档：`docs/GUIDE_layout.md` 中 `Center` 标注为 `Align(CENTER)` 的便捷别名。

**对外影响**

- 无公开 API 变化；`Center` 类型变为 `Align` 子类。

**测试 / 验收**

- `uv run pytest tests/ui/layouts/test_center.py tests/ui/layouts/test_layout_components.py tests/ui/layouts/test_layout_coordinates.py tests/ui/layouts/test_size_priority.py tests/headless/test_headless_layout.py`。
- 新增一个参数化测试：`Center(child=X).layout(c)` 与 `Align(child=X, alignment=CENTER).layout(c)` 的尺寸/偏移一致。

---

### A3. `Visible` 并入 `Show(keep_alive=True)`

- 状态：`[x]`
- 前置：A8
- 目标：让"隐藏保状态"能力成为 `Show` 的参数，`Visible` 只保留薄包装，不再维护第二套布局逻辑。

**完成记录（2026-10-28）**

- `Show` 新增 `keep_alive` 声明式属性：假分支保留主实例（`child.visible=False` + 布局 0），恢复时复用；与 `fallback` 互斥（构造期/运行时均抛 `ValueError`）；`unmount()` 仍销毁子树。
- `keep_alive` 在首次挂载即为假时也构建一次并隐藏（保持 `Visible` 旧行为：子组件恒存在、仅不可见）；builder 更换时丢弃过期实例。
- `Visible` 退化为 `Show` 子类：单 child 直接返回；多 children 用 `Column(spacing=0, main_axis_size=MIN, cross_axis_align=START)` 包装（MIN/START 保持旧 shrink-wrap + 左对齐语义）。
- 新增 `tests/ui/control_flow/test_show_keep_alive.py`（7 用例）；`test_child_storage.py` 的探针收集改为递归（`all_children` 只含直接子组件，多 children 现在由 Column 承载）。
- 偏差：多 children 的 `Column` 额外指定 `MIN/START`（任务示例未写），用于维持旧布局语义。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 5445 passed, 18 skipped。

**现状证据**

- `src/tiny_gui/ui/effects/visible.py` 自己实现 `when`、子组件 visible 同步、纵向布局。
- `src/tiny_gui/ui/control_flow/show.py` 已有 builder、fallback、keyed，但条件为假时销毁子树。

**改动步骤**

1. `Show` 增加 `keep_alive: bool = False` 构造参数与声明式属性：
   - `keep_alive=True` 时，`when` 变为假且 `fallback is None`：不销毁主分支，只把子组件 `visible=False`，布局收缩为 0；
   - `when` 恢复真时复用同一实例，`visible=True`；
   - `keep_alive=True` 且提供 `fallback` 时抛 `ValueError`（两种语义不能同时表达）；
   - `unmount()` 仍销毁子树。
2. `Visible` 改为 `Show` 的薄包装：
   - `Visible(when, child=None, children=None, key=None)`；
   - 单个 child 直接作为 builder 返回值；多个 children 用 `Column(children=..., spacing=0)` 包装；
   - `when` 继承 `Show.when`，不再自定义 setter/layout/render。
3. 保留 `Visible` 公开名与 `effects` 导出，文档标注「等价于 `Show(keep_alive=True)`」。
4. 新增测试 `tests/ui/control_flow/test_show_keep_alive.py`：
   - `when` 切换时子实例身份不变；
   - 隐藏时布局为 0，恢复后 bounds 与隐藏前一致；
   - `keep_alive=True` + `fallback` 抛 `ValueError`；
   - 卸载后 owner 清理。

**对外影响 / 迁移**

- 无删除；`Show` 新增可选参数。
- `Visible` 多 children 的布局由 `Column` 承担；若原 `Visible` 的 `padding`/`spacing` 私有字段有外部使用（仓库内无），迁移为 `Column(spacing=...)`。

**测试 / 验收**

- `uv run pytest tests/ui/effects/test_visible.py tests/ui/control_flow/test_child_storage.py tests/ui/control_flow/test_control_flow_components.py`。
- 新增 keep_alive 专项测试通过。
- 确认 `Visible` 不再有 `layout()` 实现（`rg "class Visible" -A 30`）。

---

### A4. 方向枚举统一为 `OverlaySide`

- 状态：`[x]`
- 前置：无
- 目标：只保留一个四方向枚举，消除 `TooltipPosition` / `PopoverPosition` 的翻译层。

**完成记录（2026-10-28）**

- `OverlaySide`（含 `opposite` / `coerce` / 反向表）定义移入 `ui/enums.py`；旧定义从 `ui/overlay/placement.py` 删除（改为 re-export），公共导入路径不变。
- `TooltipPosition = OverlaySide`、`PopoverPosition = OverlaySide`（类型别名），成员字符串值不变。
- Popover/Tooltip 删除 `OverlaySide.coerce(self.position.value)` 翻译，直接使用 `position`。
- 新增 `test_overlay_placement.py::test_tooltip_and_popover_position_aliases_are_overlay_side`。
- 偏差：GUIDE 文档中未出现旧枚举名（无需改写）；`AGENTS.md` Enum 章节在最终文档同步时补注。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 见全量记录。

**现状证据**

- `TooltipPosition`（`src/tiny_gui/ui/enums.py`）、`PopoverPosition`（同文件）、`OverlaySide`（`src/tiny_gui/ui/overlay/placement.py`）成员完全相同。
- `Popover._make_placement()` 执行 `OverlaySide.coerce(self.position.value)`；Tooltip 同样存在 `.value` 翻译。

**改动步骤**

1. 将 `OverlaySide` 的正式定义移入 `src/tiny_gui/ui/enums.py`（含 `opposite`、`coerce`、`_OPPOSITE`）。
2. `ui/overlay/placement.py` 改为 `from ..enums import OverlaySide` 并保留 `OverlaySide` 名称（re-export），删除本地定义。
3. `enums.py` 中 `TooltipPosition = OverlaySide`、`PopoverPosition = OverlaySide` 作为类型别名；保留旧名导入。
4. Popover/Tooltip 删除 `OverlaySide.coerce(...value)` 翻译，直接使用 `self.position`。
5. `ui/__init__.py` / `ui/overlay/__init__.py` 导出不变。
6. 文档：`docs/GUIDE_overlay.md`、`docs/GUIDE_implementation_patterns.md` 中的位置枚举说明改为 `OverlaySide`。

**对外影响 / 迁移**

- `TooltipPosition` / `PopoverPosition` 名称仍可用，但类型身份变为 `OverlaySide`；`repr` / 枚举遍历结果变化。
- 成员字符串值不变，`position="top"` 等字符串传参完全兼容。

**测试 / 验收**

- `uv run pytest tests/ui/feedback/test_tooltip.py tests/ui/feedback/test_popover.py tests/ui/feedback/test_tooltip_popover_declarative.py tests/ui/form/test_select.py tests/ui/display/virtual_table`。
- 新增断言：`TooltipPosition is OverlaySide`、`PopoverPosition is OverlaySide`。

---

### A5. 状态枚举统一为 `ComponentType`

- 状态：`[x]`
- 前置：无
- 目标：消除 `ComponentType` / `MessageType` / `DialogType` 三份 success/warning/error/info 词汇。

**完成记录（2026-10-28）**

- `ComponentType` 新增 `CONFIRM = "confirm"`；`MessageType` / `DialogType` 改为类型别名，成员值不变。
- `Dialog._TYPE_ICON_MAP` / `_TYPE_COLOR_MAP` 键自动跟随（`DialogType.CONFIRM is ComponentType.CONFIRM`）。
- 测试更新：`test_component_type.py` 迭代数 6 → 7（含 CONFIRM），新增别名身份断言。
- 文档：`AGENTS.md` Enum 章节、`GUIDE_implementation_patterns.md` 枚举表、`MIGRATION_0.8.md` 别名行同步。
- 偏差：无。门禁：ruff 0 / mypy 0（204 文件）/ pytest 5447 passed, 18 skipped。

**现状证据**

- `ComponentType`（6 值）、`MessageType`（4 值）、`DialogType`（5 值，多 `CONFIRM`）。
- Message/Notification/Dialog/Alert 分别使用不同枚举，语义映射表重复。

**改动步骤**

1. `ComponentType` 增加 `CONFIRM = "confirm"`。
2. `enums.py` 中删除 `class MessageType` / `class DialogType`，改为：
   ```python
   MessageType = ComponentType
   DialogType = ComponentType
   ```
3. 检查所有 `convert_enum(value, MessageType/DialogType)` 调用，保持原样（别名可用）。
4. 更新类型注解与文档中的枚举名称说明；`ui/__init__.py` / `tiny_gui.ui.enums` 导出不变。
5. 确认 `Dialog._TYPE_ICON_MAP` / `_TYPE_COLOR_MAP` 键仍有效（`ComponentType.CONFIRM` 新增）。
6. 文档：`AGENTS.md` Enum 章节、`docs/GUIDE_implementation_patterns.md` 语义色矩阵补充说明「状态枚举统一为 `ComponentType`」。

**对外影响 / 迁移**

- 旧名仍可用；`isinstance(x, MessageType)` 现在对所有 `ComponentType` 成员成立。
- 若外部代码遍历 `MessageType`，会看到 `DEFAULT/PRIMARY/CONFIRM` 等额外成员；迁移说明需注明。

**测试 / 验收**

- `uv run pytest tests/ui/feedback tests/ui/test_theme_consistency.py`。
- 新增断言：`MessageType is ComponentType`、`DialogType is ComponentType`、`ComponentType.CONFIRM.value == "confirm"`。

---

### A6. Dialog 细节清理（删除 `width` 参数）

- 状态：`[x]`
- 前置：无
- 目标：去掉重复定义与误导性参数名，为 B2/B3 做准备。

**完成记录（2026-10-28）**

- 删除重复的 `default_layer` 赋值（保留一条，含注释）。
- 构造参数 `width` → `dialog_width`（不保留兼容）；`Dialog(width=...)` 显式抛 `TypeError`（否则会被基类 kwargs 校验吞成 `ValueError`）。
- `dialog_type` 保留别名，docstring 标注「等价于 type，新代码用 type」。
- 新增 `tests/ui/feedback/test_dialog_params.py`（宽度生效 / 主题回退 / TypeError / 单一定义）。
- 文档：`AGENTS.md` 检查清单新增「尺寸参数命名」行。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 5451 passed, 18 skipped。

**现状证据**

- `src/tiny_gui/ui/feedback/dialog.py` 中 `default_layer = "modal"` 连续写了两遍。
- 构造参数 `width=` 与基类布局结果 `Component.width` 同名，违反 `AGENTS.md` §11 的命名约定。
- `dialog_type` 与 `type` 是双别名。
- 仓库内没有 `Dialog(width=...)` 调用（已 grep 确认）。

**改动步骤**

1. 删除重复的 `default_layer` 赋值行。
2. 构造参数 `width: Optional[int] = None` 重命名为 `dialog_width: Optional[int] = None`，**不保留 `width=` 兼容参数**；`Dialog(width=...)` 应抛 `TypeError`。
3. 保留 `dialog_type` 别名但补充 docstring「等价于 `type`，新代码用 `type`」；若实现无额外成本，保持现状。
4. 更新所有内部调用（目前 `DialogService` 不传宽度；示例/测试未使用 `width=`）。
5. 文档：`README.md` / `docs/GUIDE_overlay.md` 中 Dialog 参数示例如有 `width=` 改为 `dialog_width=`；`AGENTS.md` §11 检查清单补一条「Dialog 用 `dialog_width`」。
6. 新增测试 `tests/ui/feedback/test_dialog_params.py`：
   - `Dialog(dialog_width=420).effective_dialog_width == 420`；
   - `Dialog(width=420)` 抛 `TypeError`；
   - `default_layer` 只有一个定义（可选：通过类属性断言）。

**对外影响 / 迁移**

- 破坏性：`Dialog(width=...)` 不再接受；迁移到 `dialog_width=...`。
- `effective_dialog_width` / `dialog_width` 属性语义不变。

**测试 / 验收**

- `uv run pytest tests/ui/feedback/test_dialog.py tests/ui/feedback/test_dialog_command.py tests/ui/feedback/test_dialog_declarative.py`。

---

### A7. Message 遗留接口清理

- 状态：`[x]`
- 前置：A8
- 目标：删除无调用/重复的遗留方法与别名，为 C1 重构减负。

**完成记录（2026-10-28）**

- 删除 `get_window_manager()`（基类已有）、`_create_message_components()`（无调用）、`all_children`（基类语义重复）。
- 删除 `spacing` / `closable` 别名 property；构造参数保留，内部改赋 `message_spacing` / `default_closable`，全部内部引用同步。
- 测试：`test_all_children` 改为断言「不再重写 all_children」；`children` 属性保留（测试仍使用）。
- 偏差：无。门禁：ruff 0 / mypy 0（204 文件）/ pytest 5451 passed, 18 skipped。

**现状证据**

- `src/tiny_gui/ui/feedback/message.py`：
  - `get_window_manager()` 与 `Component.get_window_manager()` 完全重复；
  - `_create_message_components()` 无调用；
  - `all_children` 与基类语义重复；
  - `spacing` / `closable` 是 `message_spacing` / `default_closable` 的别名 property；
  - `children` 属性被测试使用，**保留**。

**改动步骤**

1. 删除 `get_window_manager()`、`_create_message_components()`、`all_children`。
2. 删除 `spacing` / `closable` 两个别名 property；构造参数名保留 `spacing` / `closable`，内部赋值改为：
   ```python
   self.message_spacing = spacing
   self.default_closable = closable
   ```
3. 保留 `children` 属性与 `_cached_message_components`（C1 再重构）。
4. 检查 `Message` 内部对 `self.spacing` / `self.closable` 的引用，改用 canonical 字段。
5. 文档：`docs/GUIDE_implementation_patterns.md` / `GUIDE_overlay.md` 中若有别名说明，删除。

**对外影响 / 迁移**

- 删除 `Message.spacing` / `Message.closable` 属性（构造参数不变）；仓库内无外部调用。
- 删除三个无调用方法。

**测试 / 验收**

- `uv run pytest tests/ui/feedback/test_message.py tests/ui/feedback/test_message_transparent.py tests/ui/lifecycle/test_overlay_leak_regressions.py tests/ui/overlay/test_characterization.py`。
- `rg "_create_message_components|def all_children|def get_window_manager" src/tiny_gui/ui/feedback/message.py` 无结果。

---

### A8. `OverlayComponent` 迁入 `ui/overlay/`

- 状态：`[x]`
- 前置：无
- 目标：把通用浮层基类放到浮层包，消除 form/navigation → feedback 的反向导入。

**完成记录（2026-10-28）**

- 新增 `src/tiny_gui/ui/overlay/component.py`（6 个符号全部迁移）；`ui/feedback/_overlay_base.py` 改为兼容 re-export。
- 生产导入点全部切换（feedback 8 个模块、form 2 个、navigation 1 个、services 1 个）。
- 新增 `tests/ui/overlay/test_import_direction.py`：AST 静态检查 `ui/overlay` 不导入 `ui/feedback`（进程内 eager 导入使 `sys.modules` 断言不可行），并断言三条路径共享同一类对象。
- 偏差：无。门禁：ruff 0 / mypy 0（203 文件）/ pytest 5429 passed, 18 skipped。

**现状证据**

- `OverlayComponent` / `_AnimatedOverlayBase` / `resolve_command_window` / `schedule_overlay_destroy` 位于 `src/tiny_gui/ui/feedback/_overlay_base.py`。
- 10 处导入来自 form / navigation / feedback，包括 `from ..feedback._overlay_base import OverlayComponent`。

**改动步骤**

1. 新建 `src/tiny_gui/ui/overlay/component.py`，迁移：
   - `OverlayComponent`；
   - `_AnimatedOverlayBase`；
   - `COMMAND_DESTROY_DELAY_MS`；
   - `resolve_command_window`；
   - `destroy_component_from_window`；
   - `schedule_overlay_destroy`。
2. 新模块只允许依赖：`core.*`、`ui.core`、`ui.attributes`、`ui.overlay.placement`；**不得导入 `ui.feedback`**。
3. `ui/overlay/__init__.py` 增加导出：`OverlayComponent`、`_AnimatedOverlayBase`（内部名不下划线导出也可，按需）。
4. `ui/feedback/_overlay_base.py` 保留为兼容 re-export：
   ```python
   from ..overlay.component import (OverlayComponent, _AnimatedOverlayBase, ...)
   ```
   测试仍可从旧路径导入，但生产代码全部改用新路径。
5. 更新 10 个导入点（feedback/dialog、drawer、fullscreen、message、modal、notification、popover、tooltip、form/select、form/_picker_base、navigation/menu、services/dialog）。
6. `ui/feedback/__init__.py` 继续导出 `OverlayComponent`（公共面不变）。
7. 新增导入方向测试（或扩展现有层级测试）：`import tiny_gui.ui.overlay.component` 不触发 `tiny_gui.ui.feedback`。

**对外影响**

- 公共 `from tiny_gui.ui import OverlayComponent` 不变。
- 私有路径 `feedback._overlay_base` 保留一版 re-export；文档不再推荐。

**测试 / 验收**

- `uv run pytest tests/ui/overlay tests/ui/feedback tests/ui/form tests/ui/navigation`。
- 新增/更新 import 方向断言。
- `uv run mypy src` 无新增错误。

---

### A9. icons 取消星导出

- 状态：`[x]`
- 前置：无
- 目标：阻止 394 个图标工厂污染 `ui.display` 公共命名空间并产生同名冲突。

**完成记录（2026-10-28）**

- `display/__init__.py`：删除 `from .icons import *`、`_icon_names` 拼接与 `Tag` 的 `type: ignore`；改为 `from . import icons`，`__all__` 只保留组件名。
- 仓库内无 `from tiny_gui.ui.display import <IconName>` 用法（示例已用 `display.icons`），无需迁移。
- 新增 `tests/ui/display/test_icons_namespace.py`（子模块可访问 / 图标名不再暴露 / `Tag` 是组件）。
- 文档：`GUIDE_implementation_patterns.md` §20 增加「图标统一从 `display.icons` 导入」。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 5454 passed, 18 skipped。

**现状证据**

- `src/tiny_gui/ui/display/__init__.py` 执行 `from .icons import *`，`__all__` 合并 394 个图标名。
- 11 个图标与组件同名：`Alert`、`Border`、`Calendar`、`Close`、`Home`、`Menu`、`Message`、`Notification`、`Select`、`Table`、`Tag`。
- `Tag` 已被迫在 `display/__init__.py` 中覆盖导出并加 `type: ignore`。
- 仓库内图标使用已经以 `from tiny_gui.ui.display.icons import ...` / `display.icons` 为主；`display/__init__.py` 自身不需要星导出。

**改动步骤**

1. `display/__init__.py`：
   - 删除 `from .icons import *` 与 `from .icons import __all__ as _icon_names`；
   - 改为 `from . import icons`（保证 `tiny_gui.ui.display.icons` 可访问）；
   - 删除 `Tag` 的 `type: ignore` 覆盖，直接 `from .tag import Tag`；
   - `__all__` 只保留组件名，不再拼接图标名。
2. 更新仓库内因星导出而可用的图标导入（已确认示例使用 `.icons` 路径；如发现遗漏，改为 `from tiny_gui.ui.display.icons import X`）。
3. 文档：
   - `README.md` / docs 中所有 `from tiny_gui.ui.display import <IconName>` 改为 `from tiny_gui.ui.display.icons import <IconName>`；
   - `docs/GUIDE_implementation_patterns.md` 增加「图标统一从 `display.icons` 导入」。
4. 新增测试 `tests/ui/display/test_icons_namespace.py`：
   - `from tiny_gui.ui.display import icons; icons.Home` 可用；
   - `hasattr(display, "Home")` 为 False；
   - `display.Tag` 是组件 `Tag`，不是图标；
   - `display.__all__` 不含图标名。

**对外影响 / 迁移**

- 破坏性（小）：`from tiny_gui.ui.display import Home` 不再可用。
- 替代：`from tiny_gui.ui.display.icons import Home` 或 `from tiny_gui.ui.display import icons; icons.Home`。

**测试 / 验收**

- `uv run pytest tests/ui/display tests/ui/navigation/test_menu.py tests/ui/test_theme_consistency.py`。
- `uv run python -c "from tiny_gui.ui.display import Tag; from tiny_gui.ui.display.icons import Home"` 成功。

---

### A10. 层默认表去重

- 状态：`[x]`
- 前置：A8
- 目标：层名 → barrier/focus-trap 默认值只保留一份权威表。

**完成记录（2026-10-28）**

- 新增 `src/tiny_gui/ui/overlay/_defaults.py`（两张表唯一来源）；`host.py` / `_records.py` 均从此导入。
- 删除 `_OverlayRecord.LAYER_OPAQUE_DEFAULTS` 与未知层名校验分支（统一表未命中 → False，与宿主惰性建层一致）。
- `ui/overlay/__init__.py` 的 `LAYER_BARRIER_DEFAULTS` 改为从 `_defaults` 导出（公共名不变）。
- 新增 `tests/ui/overlay/test_layer_defaults.py`（同一对象 + Record 使用统一表 + 显式 barrier 优先）。
- 偏差：无。门禁：ruff 0 / mypy 0（204 文件）/ pytest 5432 passed, 18 skipped。

**现状证据**

- `src/tiny_gui/ui/overlay/host.py` 的 `LAYER_BARRIER_DEFAULTS` / `LAYER_FOCUS_TRAP_DEFAULTS`。
- `src/tiny_gui/ui/overlay/_records.py` 的 `_OverlayRecord.LAYER_OPAQUE_DEFAULTS` 重复定义同一映射（且键集合略有差异）。

**改动步骤**

1. 新建 `src/tiny_gui/ui/overlay/_defaults.py`，承载：
   - `LAYER_BARRIER_DEFAULTS`；
   - `LAYER_FOCUS_TRAP_DEFAULTS`。
2. `host.py` 与 `_records.py` 都从 `_defaults.py` 导入；删除 `LAYER_OPAQUE_DEFAULTS` 及 Record 内的校验分支（改为使用统一表）。
3. `ui/overlay/__init__.py` 继续导出 `LAYER_BARRIER_DEFAULTS`（公共名不变）；`LAYER_BAND_ORDER` 暂留，B6 处理。
4. 确认 `OverlayHost.adopt` 始终显式传入 barrier（当前 `layer` 解析处已传入），Record 不再自行推导。

**对外影响**

- 无（私有模块调整）；`LAYER_BARRIER_DEFAULTS` 公共导出不变。

**测试 / 验收**

- `uv run pytest tests/ui/overlay tests/ui/lifecycle`。
- 新增断言：`host.LAYER_BARRIER_DEFAULTS is defaults.LAYER_BARRIER_DEFAULTS`（同一对象）。

---

### A11. 删除 `Event.get_data()`

- 状态：`[x]`
- 前置：无
- 目标：事件数据只保留类型化属性一条访问路径。

**完成记录（2026-10-28）**

- 删除 `Event.get_data()` 抽象方法与 10 个子类实现；`CustomEvent` 统一用 `custom_data`。
- 替换全部调用点：`window_events.py`（mouse/window/drop/dpi/monitor）、`scrollbar`、`disabled`（`getattr(event, "mouse", None)`）、`input` / `text`（`event.mouse`）、`examples/platform/demo_window.py`。
- 测试同步改为断言 `get_data` 已不存在；`rg "get_data\(\)" src examples tests` 无结果。
- 文档原本未提及 `get_data()`，无需改动。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 5454 passed, 18 skipped。

**现状证据**

- `src/tiny_gui/core/events.py`：`Event.get_data()` 为抽象方法，8 个子类各实现一行返回 `.mouse/.key/.window/.focus/.scroll/.files/.dpi/.monitor`；`CustomEvent` 返回 `custom_data`。
- 仓库内 22 处 `get_data()` 调用（source / examples / tests）。

**改动步骤**

1. 删除 `Event.get_data()` 抽象方法与所有子类实现。
2. `CustomEvent` 统一使用 `custom_data` 属性；如需兼容，可保留 `get_data()` 仅用于 `CustomEvent`？**本轮统一删除**，调用点改 `event.custom_data`。
3. 替换调用点：
   - `ui/display/text.py`、`ui/form/input.py`、`ui/layouts/scrollbar.py`、`ui/window_events.py` → `event.mouse` / `event.key` / 对应数据属性；
   - `ui/effects/disabled.py` → `getattr(event, "mouse", None)`；
   - `examples/platform/demo_window.py` → `event.mouse`；
   - 测试同步。
4. 文档：`docs/GUIDE_event.md` / `GUIDE_implementation_patterns.md` §9 删除 `get_data()` 或改为类型化属性示例。

**对外影响 / 迁移**

- 删除公开 `Event.get_data()`；迁移到 `event.mouse` / `event.key` / `event.window` / `event.focus` / `event.scroll` / `event.files` / `event.dpi` / `event.monitor`；`CustomEvent` 用 `custom_data`。

**测试 / 验收**

- `uv run pytest tests/platform/test_events.py tests/platform/test_platform_extension_events.py tests/ui`。
- `rg "get_data\(\)" src examples tests` 无结果。

---

### A12. 收缩 `core.__all__`

- 状态：`[x]`
- 前置：无
- 目标：区分「用户原语」与「框架 wiring」，减少 `from tiny_gui.core import *` 的公共面。

**完成记录（2026-10-28）**

- 从 `__all__` 移除 11 个内部机械（`bind` / `EventLoop` / `PriorityTask` / `SchedulerBinding` / `SchedulerPhase` / `PerfStats` / `FocusManager` / `TimerManager` / `AnimationManager` / `Animatable` / `set_current_window`）；模块属性与显式导入保留。
- 为保留的 re-export 使用显式冗余别名（`X as X`），满足 ruff 的 F401 语义。
- 模块 docstring 说明「`__all__` 只列用户原语，内部机械按路径导入」。
- 新增 `tests/core/test_core_exports.py`（内部名不在 `__all__` / 用户原语仍在 / 显式导入可用）。
- 偏差：无。门禁：ruff 0 / mypy 0（204 文件）/ pytest 5457 passed, 18 skipped。
- 附注：发现并单独修复既有 flaky 用例 `test_repeated_show_hide_is_stable`（墙钟帧间隔导致，独立 `测试：` 提交）。

**现状证据**

- `src/tiny_gui/core/__init__.py` 的 `__all__` 包含 `bind`、`SchedulerBinding`、`SchedulerPhase`、`EventLoop`、`PriorityTask`、`PerfStats`、`FocusManager`、`TimerManager`、`AnimationManager`、`Animatable`、`set_current_window` 等内部机械。

**改动步骤**

1. 从 `__all__` 移除以下名字（模块属性与显式导入保留）：
   `bind`、`EventLoop`、`PriorityTask`、`SchedulerBinding`、`SchedulerPhase`、`PerfStats`、`FocusManager`、`TimerManager`、`AnimationManager`、`Animatable`、`set_current_window`。
2. 保留 `AnimationController`、`CurvedAnimation`、`Tween`、`ColorTween`、`Curves` 等用户动画 API；保留 `Context`、`Selector`、`Resource`、`StoreNode` 等高级类型。
3. 更新 `core/__init__.py` docstring：说明 `__all__` 只列用户原语，内部机械按路径导入。
4. 若仓库内有 `from tiny_gui.core import *`，改为显式导入（预期没有）。
5. 文档：`docs/CHEATSHEET_reactive.md` / `GUIDE_reactive.md` 中的导入示例检查。

**对外影响**

- 仅影响 `import *` 用户；显式 `from tiny_gui.core import FocusManager` 仍可用。

**测试 / 验收**

- `uv run pytest tests/test_top_level_api.py tests/core`。
- 新增测试：`tiny_gui.core.__all__` 不包含上述内部名；显式导入仍成功。

---

### A13. `theme.palette.alpha/mix` 退出公共导出

- 状态：`[x]`
- 前置：无
- 目标：颜色工具只保留 `Color` 一套 API。

**完成记录（2026-10-28）**

- `theme/__init__.py` 不再导入/导出 `alpha` / `mix`；`generate_palette` / `generate_neutral_palette` 保留。
- `theme/theme.py` 仍从 `.palette` 直接导入（内部使用，不对外推荐）。
- 仓库内无 `from tiny_gui.theme import alpha/mix` 调用；GUIDE 文档原本已推荐 `Color.mix` / `with_alpha`，无需改写。
- 新增 `tests/theme/test_public_exports.py`（`__all__` 断言 + `ImportError` + Color API 替代）。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 5460 passed, 18 skipped。

**现状证据**

- `src/tiny_gui/theme/palette.py` 的 `alpha(color: str, opacity)` / `mix(color1: str, color2: str, weight)` 与 `Color.with_alpha` / `Color.mix` 重复。
- `theme/__init__.py` 将 `alpha` / `mix` 放进 `__all__`。
- 内部 `theme.py` 仍使用这两个函数生成 token（保留按路径导入）。

**改动步骤**

1. `theme/__init__.py`：从 `__all__` 移除 `alpha`、`mix`；保留 `generate_palette`、`generate_neutral_palette`（自定义主题可能需要）。
2. `theme.py` 继续 `from .palette import alpha, mix`（内部使用，不对外推荐）。
3. 文档：`docs/GUIDE_implementation_patterns.md` §6 / §16 改为 `Color.with_alpha` / `Color.mix`。
4. 检查仓库内 `from tiny_gui.theme import alpha/mix` 的调用；如有，改为 `Color` API。

**对外影响**

- 仅影响 star import 与直接导入 `alpha/mix` 的用户；迁移到 `Color`。

**测试 / 验收**

- `uv run pytest tests/ui/test_theme_consistency.py tests/theme`。
- 新增断言：`"alpha" not in tiny_gui.theme.__all__`。

---

### A14. `CHART_*` 常量（本轮不做）

- 状态：`[-]`
- 决策：**D3，不动**。
- 现状：`CHART_LINE = ChartType.LINE` 等 8 个别名，118 处引用。
- 处理：本轮不删除、不改 `__all__`；文档继续推荐 `ChartType`，后续版本再评估。
- 验收：无代码改动。

---

## 4. B 批次：语义收敛

### B1. 浮层生命周期动词/状态统一

- 状态：`[x]`
- 前置：A7、A8、A6
- 目标：一个概念只保留一个动词，消除 `close`/`toggle`/`is_open` 的多义性。

**完成记录（2026-10-28）**

- `OverlayComponent` 删除 `close()` / `toggle()` / `is_open()`（构造器 docstring 同步）；显隐只用 `show()` / `hide()` / 声明式 `open`。
- `Message.close(id)` → `close_message(id)`；`MessageService.close(id)` → `close_message(id)`；删除 `Message` 对 `close` 的覆盖与 `Tooltip.close()`（纯转发）覆盖、`Dialog.is_open()` 覆盖。
- `OverlayHandle.is_open` 改为「组件可见」（与 `component.visible` 同源）；新增 `is_adopted`（仍在宿主层内）；`repr` 同时显示两者。
- 终端销毁一致性：`OverlayHost._dispose_component(terminal=True)` 同时清 `_visible`（否则 `is_open` 在 dispose 后仍为 True；`terminal=False` 的换层/内联切换不受影响）。
- 调用点迁移：tests 中 `panel/dialog.is_open()` → `.visible`，组件 `close()` → `hide()`，`msg/message/win.message.close(id)` → `close_message(id)`；示例 `demo_message.py` 同步；`Fullscreen.toggle()`（进入/退出全屏，语义不同）保留。
- 新增/更新契约测试：`OverlayComponent` 无 `close/toggle/is_open`、`Message` 无 `close`；`handle.is_open` 在 hide-but-adopted 时为 False、`is_adopted` 在 release 后为 False。
- 文档：AGENTS §13.2/§13.3 动词表与状态语义、GUIDE_overlay 生命周期、GUIDE_implementation_patterns §13、MIGRATION §7/§12、MANUAL_VERIFICATION、CHANGELOG。
- 偏差：无。门禁：ruff 0 / mypy 0（203 文件）/ pytest 5458 passed, 18 skipped。

**现状证据**

- `OverlayComponent` 同时提供 `show/hide/close/toggle/is_open/open`。
- `close` 有三种含义：
  - `OverlayComponent.close()` = hide；
  - `Message.close(message_id)` = 移除一条消息；
  - `OverlayHandle.close()` = release 出层。
- `is_open` 有两种含义：
  - `OverlayComponent.is_open()` = visible；
  - `OverlayHandle.is_open` = `host.contains`（隐藏但未出层时仍为 True）。
- 仓库内：`panel.close()` 1 处、`panel.is_open()` 14+ 处、`Message.close(id)` 10 处、`handle.close()` 10 处。

**改动步骤**

1. `OverlayComponent` 删除 `close()`、`toggle()`、`is_open()`；保留：
   - `show()` / `hide()`：可见性；
   - `open` property：声明式开关（`open=signal`）；
   - `visible`：基类可见性。
2. `Message.close(message_id)` 重命名为 `close_message(message_id)`；删除对 `close` 的覆盖。
3. `OverlayHandle`：
   - `is_open` 改为返回 `bool(self._component.visible)`；
   - 新增 `is_adopted` 返回 `self._host.contains(self._component)`；
   - `close()` 保持 release 语义（隐藏 + 出层），`dispose()` 保持终态。
4. 更新调用点：
   - `tests/ui/overlay/test_overlay_component.py`：`panel.close()` → `panel.hide()`，`panel.is_open()` → `panel.visible`；
   - `tests/ui/feedback/test_dialog_*.py` / `test_characterization.py` / `test_overlay_layers.py`：`dialog.is_open()` → `dialog.visible`；
   - `tests/ui/feedback/test_message.py`、`test_overlay_leak_regressions.py`、`test_characterization.py`、`services/message.py`、`examples/feedback/demo_message.py`：`close(id)` → `close_message(id)`；
   - `examples/feedback/demo_overlay_host.py` 继续使用 `handle.close()` / `handle.is_open`。
5. 文档：
   - `AGENTS.md` §13.3 生命周期契约、`docs/GUIDE_overlay.md`、`GUIDE_implementation_patterns.md` §13 的动词表改为 `show/hide + adopt/release/dispose`；
   - 明确「组件级 `hide` ≠ 句柄级 `close`（release）」，并说明 `is_open` / `is_adopted` 区别。
6. 新增测试：
   - `OverlayComponent` 不再有 `close/toggle/is_open`（`hasattr` 断言）；
   - `OverlayHandle.is_open` 在组件被 `hide()` 但未 release 时为 False；
   - `handle.is_adopted` 在 release 前为 True，release 后 False。

**对外影响 / 迁移**

- 删除 `OverlayComponent.close/toggle/is_open`；`Message.close` → `close_message`。
- `OverlayHandle.is_open` 语义修正为「可见」；需要「是否在层内」用 `is_adopted`。
- 迁移说明必须列出所有替换。

**测试 / 验收**

- `uv run pytest tests/ui/overlay tests/ui/feedback tests/ui/lifecycle`。
- `rg "\.is_open\(\)|\.close\(message|\.toggle\(\)" src/tiny_gui/ui` 无匹配（除 `handle.close`）。

---

### B2. 命令式 API 统一返回 `OverlayHandle`（方案 B）

- 状态：`[x]`
- 前置：B1、A6
- 目标：命令式浮层只返回一种句柄；组件通过 `handle.component` 获取。

**完成记录（2026-10-28）**

- `Dialog._show_command` 返回 `OverlayHandle`：创建 Dialog → 从 kwargs 提取 `layer`（默认 `"modal"`）→ `win.show_overlay(dialog, layer=layer, owner=win)`；保留 `on_close` 包装（用户回调 + 延迟销毁）。
- `Dialog.info/success/warning/error/confirm/create` 返回类型同步为 `OverlayHandle`，docstring 更新。
- `show_modal` 返回 `OverlayHandle`：改为 `win.show_overlay(modal, layer=layer, owner=win)`（不再手工 `add_child/mount/show`）。
- `DialogService` 原本已返回 `OverlayHandle`，未改动。
- 测试：`test_dialog_command.py` 迁移为 `handle = ...; d = handle.component`，新增「所有命令返回 OverlayHandle」与 `handle.close()` / `component.hide()` 两条自动销毁路径断言；`test_overlay_layers.py` / `test_characterization.py` 绑定 `.component`。
- 示例 `demo_dialog.py`：`show_modal` 保存 handle，关闭改 `handle.close()`。
- 文档：README 组件表、GUIDE_overlay 命令式说明、AGENTS §13.4、MIGRATION §12、CHANGELOG。
- 偏差：`layer` 仅传给 `show_overlay`，不再传给构造器（`dialog.layer` 保持 None，`effective_layer` 仍为 modal）；与任务步骤一致。
- 门禁：ruff 0 / mypy 0（203 文件）/ pytest 5460 passed, 18 skipped。

**现状证据**

- `Dialog.info/success/warning/error/confirm/create` 返回 `Dialog`。
- `show_modal` 返回 `Modal`。
- `DialogService.confirm/info/alert` 返回 `OverlayHandle`。
- 三种返回类型导致调用方处理方式不一致；关闭后的自动销毁路径也不一致。

**改动步骤**

1. `Dialog._show_command(...) -> OverlayHandle`：
   - 创建 `Dialog`；
   - 从 kwargs 提取 `layer`（默认 `"modal"`），其余传给 `Dialog`；
   - 调用 `win.show_overlay(dialog, layer=layer, owner=win)`，返回 `OverlayHandle`；
   - 保留现有 `on_close` 包装（用户回调 + 延迟自动销毁）。
2. `show_modal(...) -> OverlayHandle`：
   - 从 kwargs 提取 `layer`（默认 `"modal"`）；
   - 创建 `Modal`；
   - 调用 `win.show_overlay(modal, layer=layer, owner=win)`，返回 `OverlayHandle`；
   - 保留 `on_close` 包装与自动销毁。
3. `DialogService` 保持返回 `OverlayHandle`；确认其 `on_close` 包装与命令式 API 一致。
4. 更新 docstring 与类型注解：
   - 「返回 `OverlayHandle`；组件用 `handle.component`；关闭后自动销毁」。
5. 测试迁移（`tests/ui/feedback/test_dialog_command.py` 为主）：
   - `handle = Dialog.info(...)`，`d = handle.component`，`assert isinstance(d, Dialog)`；
   - 组件内部方法断言（`_handle_confirm`、`title`、`close_on_click_mask`、`_custom_child`）继续用 `d`；
   - 关闭：`d.hide()` 或 `handle.close()` 均可触发自动销毁（验证两条路径）；
   - `show_modal`：`handle = show_modal(...)`，`m = handle.component`，`isinstance(m, Modal)`；
   - `win.overlays` / `get_entry` 断言用 `m` / `d`。
6. 更新 `tests/ui/overlay/test_characterization.py`、`test_overlay_layers.py` 中 `Dialog.info(...)` 的返回值绑定。
7. 更新示例：
   - `examples/feedback/demo_dialog.py` 的 `holder["modal"] = show_modal(...)` 改为保存 handle，关闭时 `handle.close()`；
   - 其余命令式调用未使用返回值，无需改动。
8. 文档：
   - `README.md` Dialog 命令式说明补「返回 `OverlayHandle`」；
   - `docs/GUIDE_overlay.md` 命令式 API 表更新；
   - `AGENTS.md` §13.4 服务示例补返回类型说明；
   - `docs/MIGRATION_0.8.md` 增加「命令式返回类型」条目。

**对外影响 / 迁移**

- 破坏性：`Dialog.info(...)` 等不再返回 `Dialog`；迁移为 `handle = Dialog.info(...); dialog = handle.component`。
- `show_modal` 同理。
- `handle.close()` 触发 release → 组件 hide → `on_close` → 延迟销毁；`handle.dispose()` 立即销毁（终态）。

**测试 / 验收**

- `uv run pytest tests/ui/feedback/test_dialog_command.py tests/ui/feedback/test_dialog_declarative.py tests/ui/overlay/test_characterization.py tests/ui/overlay/test_overlay_layers.py`。
- 新增断言：所有命令式返回值 `isinstance(result, OverlayHandle)`。
- 自动销毁：`handle.close()` 与 `component.hide()` 两条路径都触发 `COMMAND_DESTROY_DELAY_MS` 延迟回调。

**风险 / 备注**

- `show_overlay` 的 `owner` 必须显式传 `win`，避免命令式浮层归属被误判为某个声明者。
- `Dialog` 的 `layer` kwarg 只提取一次，避免同时传给构造器与 `show_overlay` 造成不一致。

---

### B3. Dialog/Modal 共享 `_ModalSurface`

- 状态：`[x]`
- 前置：A6
- 目标：遮罩绘制、遮罩命中、居中布局只保留一份实现。

**完成记录（2026-10-28）**

- 新增 `src/tiny_gui/ui/feedback/_modal_surface.py`：`render_mask` / `layout_centered_panel` / `point_in_panel`（遮罩按下的关闭策略差异保留在组件内）。
- 先补 `tests/ui/feedback/test_modal_surface_characterization.py`（14 例：alpha 随进度 / 自定义 mask_opacity / 居中 + resize / 面板命中 / hit_test / 遮罩点击消费与关闭配置 / inline 不处理）。
- `Dialog` 与 `Modal` 的 `layout` / `render` / `_handle_mouse_down` / `find_component_at` 改用共享函数；删除重复的遮罩 alpha 公式与居中代码。
- 偏差：保留各自 `hit_test` 语义（Modal 可见即 True，Dialog 恒 False）与遮罩关闭策略（Modal 支持 `on_click_mask`）；不在本轮合并类本身。
- 文档：GUIDE_overlay 增加「Dialog / Modal 遮罩基座」说明。
- 门禁：ruff 0 / mypy 0（204 文件）/ pytest 5474 passed, 18 skipped。

**现状证据**

- `Modal` 与 `Dialog` 各自绘制全窗遮罩、处理遮罩点击、居中子组件；两处淡入淡出 alpha 公式与布局代码高度重复。

**改动步骤**

1. 先补 characterization 测试（若现有测试覆盖不足）：
   - 遮罩 alpha 随动画进度变化；
   - 面板居中（含窗口 resize）；
   - 遮罩点击消费 / 关闭配置；
   - `find_component_at` 在面板外返回自身、面板内返回子组件；
   - `hit_test` 行为。
2. 新建 `src/tiny_gui/ui/feedback/_modal_surface.py`，提供：
   - `render_mask(context, width, height, mask_color, progress)`；
   - `layout_centered_panel(container, constraints, inline: bool)`；
   - `hit_test_panel(container, x, y)`；
   - `handle_mask_press(...)` 或共享 mixin。
3. `Modal` 与 `Dialog` 组合这些函数/mixin，删除重复的遮罩绘制与居中代码；保持公开 API 与动画行为不变。
4. 不在本轮合并 `Modal` 与 `Dialog` 类本身（保留 `show_modal` 与 `Dialog` 两种 UX）。
5. 文档：`docs/GUIDE_overlay.md` 说明两者共享遮罩基座但语义不同。

**对外影响**

- 无公开 API 变化。

**测试 / 验收**

- `uv run pytest tests/ui/feedback/test_modal.py tests/ui/feedback/test_dialog.py tests/ui/feedback/test_dialog_command.py tests/ui/feedback/test_dialog_declarative.py tests/ui/overlay/test_characterization.py`。
- 可选 headless 截图/像素断言（若仓库已有基础设施）验证遮罩 alpha 无变化。

---

### B4. Tooltip 基于 Popover 共享锚定气泡

- 状态：`[x]`
- 前置：A4
- 目标：删除 Tooltip/Popover 两份气泡定位、箭头、outside press 代码。

**完成记录（2026-10-28）**

- 新增 `src/tiny_gui/ui/feedback/_anchored_bubble.py`：
  - `_AnchoredBubbleBase(OverlayComponent)`：放置描述、`on_overlay_side_resolved`、`_arrow_tip_local`、`paint_bounds`、纯展示命中透明；
  - `build_bubble_path(...)`：圆角面板 + 单侧箭头轮廓（`clamp_tip` 区分 Tooltip 夹取 / Popover 原始尖端）；
  - `wrap_text(...)`：两组件一致的逐字符换行。
- 先补 14 个 characterization 用例（四方向落位 / 顶部与右缘翻转 / 跨轴夹取 / 箭头边界 / 外点关闭 / `open=` 信号）。
- `_TooltipBubble` / `_PopoverBubble` 继承新基类；删除重复的 placement、`_arrow_tip_local`、`paint_bounds`、箭头 path 与 `_wrap_text` 实现；触发逻辑（hover timer / click）保留在组件本体。
- 偏差：两文件合计 1119 → 906 行（−213），未达「300+」目标；新共享基座 184 行，净减少约 29 行。重复量主要在箭头路径/换行（已收敛），其余为内容排版差异，强行合并会损害可读性。
- 文档：GUIDE_overlay `OverlayPlacement` 章节补充共享基座说明。
- 门禁：ruff 0 / mypy 0（205 文件）/ pytest 5488 passed, 18 skipped。

**现状证据**

- `Tooltip`（约 626 行）与 `Popover`（约 494 行）各自实现 `_TooltipBubble` / `_PopoverBubble`、`_make_placement`、箭头绘制、`on_overlay_side_resolved`、outside press。
- 两者都继承 `OverlayComponent`，放置都走 `OverlayPlacement`，差异主要在触发方式（hover vs click）和内容样式。

**改动步骤**

1. 先补 characterization 测试：
   - 四个方向的 placement（top/bottom/left/right）；
   - 边缘翻转/夹取后的箭头方向；
   - outside press 关闭；
   - `open=` 响应式开关。
2. 新建 `src/tiny_gui/ui/feedback/_anchored_bubble.py`，抽取：
   - `_AnchoredBubbleBase(OverlayComponent)`：持有 owner、`_make_placement()`、`on_overlay_side_resolved`、`paint_bounds`、`find_component_at`、箭头几何 helper；
   - 保留各气泡自己的 `layout/render` 内容差异。
3. `Tooltip._TooltipBubble` / `Popover._PopoverBubble` 继承新基类，删除重复的 placement/箭头代码。
4. 触发逻辑（hover timer / click）保留在 Tooltip/Popover 本体，不强行合并。
5. 文档：`docs/GUIDE_overlay.md` 锚定浮层章节说明共享基座。

**对外影响**

- 无公开 API 变化。

**测试 / 验收**

- `uv run pytest tests/ui/feedback/test_tooltip.py tests/ui/feedback/test_popover.py tests/ui/feedback/test_tooltip_popover_declarative.py tests/ui/form/test_select.py tests/ui/navigation/test_menu.py`。
- 目标：两文件合计减少 300+ 行，行为断言不变。

---

### B5. 宿主查询面收敛

- 状态：`[x]`
- 前置：A1、B1
- 目标：`OverlayHost` 的用户面只保留必要查询，调试/渲染内部查询下沉。

**完成记录（2026-10-28）**

- 公开面保留：`of / contains / layer_for / is_overlay_component`、`base_layer / layers / layer_names / get_layer / set_layer_order`、`adopt / release / dispose / dispose_owned_by`、`active_overlay_components`。
- 下沉为内部方法：`entries → _entries`、`entry_count → _entry_count`、`get_entry → _get_entry`、`get_render_list → _get_render_list`、`content_components → _content_components`、`visual_layers → _visual_layers`。
- 框架内部调用迁移：`window.py`（timer 通知遍历内容组件）、`window_pipeline.py`（视觉组声明）。
- 测试：24 个文件的宿主查询改用内部方法；`test_public_api.py` 新增「公开面无条目查询 / 内部方法可用 / 用户面完整」契约。
- 文档：AGENTS §13.2、GUIDE_content_stack、GUIDE_rendering、GUIDE_implementation_patterns、MIGRATION §3/§9/§12、CHANGELOG。
- 偏差：无。门禁：ruff 0 / mypy 0（205 文件）/ pytest 5489 passed, 18 skipped。

**现状证据**

- `OverlayHost` 公开 `entries`、`entry_count`、`get_entry`、`get_render_list`、`content_components`、`active_overlay_components`、`visual_layers` 等 10+ 查询。
- 仓库内除 `window.overlays`（`active_overlay_components`）外，宿主查询几乎只在测试中使用。

**改动步骤**

1. 保留为公开用户面：
   - `of`、`contains`、`layer_for`、`is_overlay_component`；
   - `base_layer`、`layers`、`layer_names`、`get_layer`、`set_layer_order`；
   - `adopt` / `release` / `dispose` / `dispose_owned_by`；
   - `active_overlay_components`（`window.overlays` 依赖）。
2. 下沉为内部（重命名或文档标注 internal）：
   - `entries` → `_entries`；
   - `entry_count` → `_entry_count`；
   - `get_entry` → `_get_entry`；
   - `get_render_list` → `_get_render_list`；
   - `content_components` → `_content_components`；
   - `visual_layers` → `_visual_layers`。
3. 更新框架内部调用（目前只有 `window.overlays` 与 `_on_paint` 使用 `active_overlay_components`，保留）。
4. 更新测试：白盒测试改用下划线方法；能用 `window.overlays` / `layer_for` 的地方优先用公开面。
5. 更新 `ui/overlay/__init__.py` 的 `__all__`：不导出内部查询（方法在类上，`__all__` 主要影响模块级名）。
6. 文档：
   - `AGENTS.md` §13.2 公开 API 表删除 `entries/entry_count/get_entry/get_render_list`；
   - `docs/GUIDE_overlay.md` 同步；
   - `docs/MIGRATION_0.8.md` 增加「宿主查询面收敛」条目。

**对外影响 / 迁移**

- 直接调用 `host.entries` / `host.get_entry(...)` 的外部代码需改用：
  - 用户侧：`window.overlays`、`handle.is_open/is_adopted`、`host.layer_for(component)`；
  - 调试/测试：内部下划线方法。

**测试 / 验收**

- `uv run pytest tests/ui/overlay tests/ui/feedback tests/ui/lifecycle tests/ui/navigation`。
- 新增测试：公开面不包含 `entries`/`get_entry`（`hasattr` 断言），内部方法可用。

---

### B6. Layer 名称收敛

- 状态：`[x]`
- 前置：A10、B5
- 目标：一套规范层名 + 旧名别名，删除隐式 band 表。

**完成记录（2026-10-28）**

- `DEFAULT_LAYERS` 增加 `"fullscreen"`（7 层，自底向顶：loading / modal / message / notification / popover / tooltip / fullscreen）。
- 新增 `LAYER_ALIASES = {"dropdown": "popover", "fixed": "popover", "sticky": "popover"}`；`OverlayHost.adopt` / `_ensure_layer` / `set_layer_order` 入口统一规范化，不产生独立层；`layer_for().name` 返回规范名。
- 删除 `LAYER_BAND_ORDER`（`host.__all__` / `ui.overlay.__all__` 同步移除，新增导出 `LAYER_ALIASES`）；`_rank_of` 简化为「配置序列位置 else 末尾」。
- `_defaults.py` 删除旧层名键（barrier 表只保留规范名）。
- 组件默认层：`Select` / `Picker` / `Menu` 的 `layer="dropdown"` 改为 `"popover"`；`Fullscreen.default_layer="fullscreen"` 进入默认层。
- 测试：`test_dropdown_migration.py` 断言改为 `popover`；新增别名解析（dropdown/fixed/sticky 共享 popover 层）、同层 z 序、`set_layer_order` 规范化用例；原 band 顺序用例替换。
- 文档：AGENTS §1/§13、GUIDE_overlay 层表与别名说明、GUIDE_implementation_patterns §13、MIGRATION §12、CHANGELOG。
- 偏差：无。门禁：ruff 0 / mypy 0（205 文件）/ pytest 5493 passed, 18 skipped。

**现状证据**

- `DEFAULT_LAYERS` 6 个；`LAYER_BAND_ORDER` 10 个（含 `dropdown`/`fixed`/`sticky`/`fullscreen`）。
- `Select` / `Picker` / `Menu` 使用 `layer="dropdown"`；`Fullscreen` 使用 `layer="fullscreen"`（不在 `DEFAULT_LAYERS`）。
- 层名同时承担公共 API、兼容别名、z 序 band 三种职责。

**改动步骤**

1. 规范层集合：
   ```python
   DEFAULT_LAYERS = (
       "loading",
       "modal",
       "message",
       "notification",
       "popover",
       "tooltip",
       "fullscreen",
   )
   ```
2. 别名映射（在宿主内部解析，不产生独立层）：
   ```python
   LAYER_ALIASES = {
       "dropdown": "popover",
       "fixed": "popover",
       "sticky": "popover",
   }
   ```
3. 删除 `LAYER_BAND_ORDER`（或保留为内部常量由 `DEFAULT_LAYERS` 派生）；`_ensure_layer` 先解析别名，再按 `DEFAULT_LAYERS` 顺序插入；自定义层名追加到末尾（或按显式 `set_layer_order`）。
4. 组件默认层：
   - `Select` / `Picker` / `Menu` 的 `layer="dropdown"` 改为 `"popover"`（或保留字符串但由宿主别名解析；**推荐显式改为 `"popover"`**，文档更清晰）。
   - `Fullscreen.default_layer = "fullscreen"` 现在进入 `DEFAULT_LAYERS`。
5. `LAYER_BARRIER_DEFAULTS` / `LAYER_FOCUS_TRAP_DEFAULTS` 删除旧键（`dropdown`/`fixed`/`sticky`），由别名解析后使用规范键。
6. 更新测试：
   - 断言 `layer.name == "dropdown"` 的测试改为 `"popover"`；
   - 层顺序测试按新 `DEFAULT_LAYERS` 更新；
   - 新增 `dropdown`/`popover` 同时出现的顺序测试，明确同层行为。
7. 文档：
   - `AGENTS.md` §13、`docs/GUIDE_overlay.md` 层名表更新；
   - `docs/MIGRATION_0.8.md` 增加「`dropdown`/`fixed`/`sticky` → `popover`」；
   - `docs/GUIDE_implementation_patterns.md` §13 同步。

**对外影响 / 迁移**

- 查询层名：`dropdown` 等仍可作为输入别名，但 `layer_for(component).name` 返回规范名 `popover`。
- z 序：`dropdown` 与 `popover` 从两个 band 合并为一个层；同时出现时按层内子序，不再有固定高低关系。迁移说明需注明。

**测试 / 验收**

- `uv run pytest tests/ui/overlay tests/ui/form/test_dropdown_migration.py tests/ui/form/test_select.py tests/ui/navigation/test_menu.py tests/ui/feedback/test_fullscreen.py`。
- 新增层顺序/别名测试。

---

## 5. C 批次：结构重构

### C1a. 统一 Message/Notification item 模型

- 状态：`[x]`
- 前置：A5、A7
- 目标：消除 `Message` 的 `List[dict]` 与 `NotificationItem` 两套数据模型。

**完成记录（2026-10-28）**

- 新增 `src/tiny_gui/ui/feedback/_items.py`：`TransientItem`（`id` / `type` / `duration` / `closable` / `timer_id` / `visible` / `on_close`）、`MessageItem`（`content` / `anim_ctrl` / `anim_curved` / `closing` / `parts` / 四项几何）、`NotificationItem`（`title` / `message`）。
- `Message` 内部全部改为 `MessageItem`（`show` 构造 item，布局/渲染/动画/几何字段属性化）；`active_messages` / `pending_messages` 类型为 `List[MessageItem]`。
- `NotificationItem` 迁入 `_items.py`，`feedback/notification.py` 保留 re-export（导入路径不变）；`feedback/__init__.py` 未改动。
- 测试：`test_message.py` / `test_message_service.py` / `test_window_layers.py` / `test_overlay_leak_regressions.py` / `test_characterization.py` 的 dict 键访问改为属性访问。
- 文档：`GUIDE_overlay.md` 服务章节补充条目模型说明；`MIGRATION_0.8.md` §12 / `CHANGELOG.md` 记录元素类型变化。
- 偏差：无。门禁：ruff 0 / mypy 0（206 文件）/ pytest 5493 passed, 18 skipped。

**现状证据**

- `Message` 使用 dict（`id`/`content`/`type`/`duration`/`closable`/`timer_id`/`_anim_ctrl`/`_parts`/`_closing` 等）。
- `Notification` 使用 `NotificationItem` 类。
- 两套模型都携带定时器与渲染状态，字段命名不一致。

**改动步骤**

1. 新建 `src/tiny_gui/ui/feedback/_items.py`：
   - `TransientItem` 基类：`id`、`type: ComponentType`、`duration`、`closable`、`timer_id`、`visible`、`on_close`；
   - `MessageItem(TransientItem)`：`content`、`anim_ctrl`、`anim_curved`、`closing`、`parts`、几何字段；
   - `NotificationItem(TransientItem)`：`title`、`message`、`duration`（秒）、`timer_id`。
2. `feedback/message.py` 内部全部改为 `MessageItem`；`active_messages` / `pending_messages` 返回 `List[MessageItem]`。
3. `feedback/notification.py` 的 `NotificationItem` 迁到 `_items.py` 并从原模块 re-export（公共导入路径不变）。
4. 更新所有 dict 键访问（`msg["content"]` → `msg.content`），动画字段用属性。
5. 更新测试中依赖 dict 的断言；对外只承诺 `active_messages` 是 item 列表，不承诺字段结构。
6. 文档：`docs/GUIDE_overlay.md` 服务章节说明 item 类型。

**对外影响 / 迁移**

- `Message.active_messages` / `pending_messages` 元素由 dict 变为 `MessageItem`；这是半公开调试面，迁移说明标注。
- `NotificationItem` 导入路径不变。

**测试 / 验收**

- `uv run pytest tests/ui/feedback/test_message.py tests/ui/feedback/test_message_transparent.py tests/ui/feedback/test_notification.py tests/ui/lifecycle/test_overlay_leak_regressions.py`。
- `rg "\[\"content\"\]|\[\"type\"\]|\[\"_parts\"\]" src/tiny_gui/ui/feedback/message.py` 无结果。

---

### C1b. Message 策略移入 Service

- 状态：`[x]`
- 前置：C1a、B1、B2
- 目标：Service 拥有队列/上限/定时器策略，Message 组件退化为纯视图。

**完成记录（2026-10-28）**

- `Message` 视图 API：`append_item` / `remove_item` / `clear` / `items`；保留 `position` / `message_spacing` 与全部渲染/动画逻辑（动画控制器仍由视图持有）。
- `MessageService` 持有 id 计数、`max_count`（默认 5）/ `duration`（默认 3000）/ `default_closable`、`_active` / `_pending` 队列、自动关闭定时器与 `clear()`；新增 `_on_item_removed` 回调接收视图退出动画结束通知并提升等待队列。
- 删除组件级 `show/success/warning/error/info/close_message`、`_set_overlay_visible`、`_start/_stop_auto_close_timer`、`_cached_message_components` 并行列表（部件改走 `add_child/remove_child`）、`children` 重写与策略属性（`duration/max_count/default_closable`）。
- 新增 `MessageItem` 公共导出（`tiny_gui.ui` / `tiny_gui.ui.feedback`）。
- 测试迁移：`test_message.py` 改为视图契约；`test_message_service.py` 覆盖配置、队列、自动关闭、`clear`、窗口清理；`test_window_layers` / `test_characterization` / `test_overlay_layers` / `test_overlay_component` 改用服务入口；`benchmarks/scenarios.py` 的 S12 改用 `append_item/remove_item`。
- 文档：README 组件表、GUIDE_overlay §5、GUIDE_implementation_patterns §13、MIGRATION §6/§11/§12、CHANGELOG。
- 偏差：`test_message.py` 由 34 个组件策略用例缩减为视图用例（策略覆盖迁移到服务测试）；全量用例数 5493 → 5480（净减少 13，无覆盖能力丢失）。`benchmarks/baseline.json` 的 S12 verify 文案未刷新（基准数据未重跑）。
- 门禁：ruff 0 / mypy 0（206 文件）/ pytest 5480 passed, 18 skipped。

**现状证据**

- `Message` 组件内部维护 `max_count`、`pending_messages`、id 计数器、自动关闭 `timer_manager`、入场/退场动画控制器。
- `MessageService` 只是 `adopt` + 逐方法转发。
- `Message.show()` 重写基类签名，迫使 `_set_overlay_visible` 特例。

**改动步骤**

1. 定义视图 API（`Message` 组件）：
   - `append_item(item: MessageItem)`；
   - `remove_item(item: MessageItem)`；
   - `clear()`；
   - `items` 只读属性；
   - `render/layout` 基于 `items`。
2. `MessageService` 拥有：
   - id 计数器；
   - `max_count` / `duration` / `default_closable` 配置；
   - `pending` 队列与超限策略；
   - 自动关闭定时器（`window.timer_manager`）；
   - `show/success/warning/error/info/close_message/clear`。
3. `Message` 组件删除：
   - `show(content, ...)` 重写；
   - `close(message_id)`（已由 B1 改名为 `close_message`，本轮移入 Service）；
   - `_set_overlay_visible` 特例；
   - `_start_auto_close_timer` / `_stop_auto_close_timer`；
   - `_cached_message_components` 并行列表（改用 `add_child/remove_child`）。
4. `Message` 保留 `default_layer = "message"`、`OverlayComponent` 显隐语义（服务把视图 adopt 到 message 层）。
5. 动画控制器仍由视图持有（逐帧失效与渲染同源），Service 不感知动画。
6. 更新调用点：
   - `window.message.*` 不变；
   - `tests/ui/feedback/test_message.py` 直接使用 `Message` 的用例改为 `window.message` 或 `append_item`；
   - `examples/feedback/demo_message.py` 已使用 `window.message`，检查兼容。
7. 文档：
   - `docs/GUIDE_overlay.md` 服务章节明确「Service 管策略，Message 是视图」；
   - `docs/MIGRATION_0.8.md` 增加 `Message.show/close` 迁移。

**对外影响 / 迁移**

- `window.message.show/success/...` 保持。
- 直接 `Message()` 组件用法改变：从 `msg.show("...")` 改为 `msg.append_item(MessageItem(...))`，或直接用 `window.message`。
- `Message.close(id)` 已删除，统一 `window.message.close_message(id)`。

**测试 / 验收**

- `uv run pytest tests/ui/feedback/test_message.py tests/ui/feedback/test_message_transparent.py tests/ui/lifecycle/test_overlay_leak_regressions.py tests/ui/services`。
- 新增测试：Service 的 `max_count` 队列、自动关闭、引用窗口销毁清理；视图 `append/remove/clear`。
- `Message` 不再有 `show/close` 覆盖（`rg "def show|def close" src/tiny_gui/ui/feedback/message.py`）。

---

### C1c. Notification 策略移入 Service + 清理特例

- 状态：`[x]`
- 前置：C1b
- 目标：Notification 与 Message 采用同一 service/view 分工。

**完成记录（2026-10-28）**

- `NotificationService` 持有 `max_count`（默认 `None` 不限制）、自动关闭定时器、`_trim_to_limit` / `_remove_at` / `_close_item`；`on_dispose` 只清理自身定时器并 dispose 视图。
- `Notification` 视图保留条目渲染、hover/关闭按钮命中、布局/绘制；`add_item` 只追加 + 惰性 adopt；`remove_item` 触发 `on_close` 后回调 `on_item_removed`（服务据此停表）。
- 删除组件 `max_count` 配置、`_schedule_auto_close` 与 `timer_manager` 直接依赖；视图不再感知定时器。
- 测试：`test_notification.py` 改为视图契约（无策略/无定时器）；`test_notification_service.py` 新增自动关闭超时、`close` 停表、`clear` 清理、`max_count` 裁剪；原有窗口清理/隔离用例保留。
- 文档：GUIDE_overlay §5、MIGRATION §6/§12、CHANGELOG。
- 偏差：无。门禁：ruff 0 / mypy 0（206 文件）/ pytest 5482 passed, 18 skipped。

**现状证据**

- `Notification` 组件自管 `_items`、`max_count`、自动关闭定时器、hover 关闭按钮。
- `NotificationService` 只是 adopt + 转发，并在 `on_dispose` 里手动停定时器。

**改动步骤**

1. `NotificationService` 拥有：
   - `max_count` 策略（超限移除最早）；
   - `duration` 自动关闭定时器；
   - `add_item/remove_item/clear` 的队列协调。
2. `Notification` 组件保留：
   - `items` 渲染、hover/关闭按钮命中、布局/绘制；
   - `add_item/remove_item` 作为低层视图操作（供 Service 调用）。
3. 删除组件内 `_schedule_auto_close` 与 `timer_manager` 直接依赖；定时器由 Service 创建/清理。
4. 更新 `NotificationService.on_dispose`：只清理自己持有的定时器，不再遍历组件 items。
5. 更新调用点与测试；`window.notification.*` 不变。
6. 文档：与 C1b 同步。

**对外影响 / 迁移**

- `window.notification` 不变；直接 `Notification()` 组件仍可 add/remove item，但自动关闭改由 Service 提供（直接使用组件时需自行调度或使用 Service）。

**测试 / 验收**

- `uv run pytest tests/ui/feedback/test_notification.py tests/ui/services tests/ui/lifecycle/test_overlay_leak_regressions.py`。
- 新增测试：Service 超限、自动关闭、`on_dispose` 清理。

---

### C2. 控制流 `Switch` 文档说明（不改名）

- 状态：`[x]`
- 前置：A1
- 目标：保留两个 `Switch` 的现状，但把导入方式写清楚，避免冲突。

**完成记录（2026-10-28）**

- `src/tiny_gui/__init__.py` docstring 的重名说明改为显式示例：
  `from tiny_gui.ui import Switch as FormSwitch`。
- `AGENTS.md` Enum 章节补充「重名组件」说明（D5：不改名、不做别名迁移）。
- `README.md` 表单组件表的 Switch 标注「表单开关，从 `tiny_gui.ui` 导入」；控制流章节补全顶层 / `ui.Switch` / `FormSwitch` 三者关系。
- `tests/test_top_level_api.py::test_top_level_switch_is_control_flow` 增加 `FormSwitch is ui.Switch`、顶层与表单开关不同 的断言。
- 未修改任何 `__init__.py` 导出。
- 偏差：无。门禁：ruff 0 / mypy 0（207 文件）/ pytest 5496 passed, 18 skipped。

**决策**

- **D5：不改名、不做别名迁移。**
- 顶层 `tiny_gui.Switch` = 控制流；表单开关只在显式导入时出现。

**改动步骤**

1. `src/tiny_gui/__init__.py` 模块 docstring 的「重名说明」改为：
   ```
   重名说明: 顶层 Switch 是控制流组件；需要表单开关时显式导入：
   from tiny_gui.ui import Switch as FormSwitch
   ```
2. `AGENTS.md`「Enum 使用规范」或组件章节补充同一说明。
3. `README.md` 如有 Switch 示例，明确控制流 vs 表单开关的导入路径。
4. 保留 `tests/test_top_level_api.py::test_top_level_switch_is_control_flow`；新增断言：`tiny_gui.ui.Switch` 可用且与顶层不同。
5. 不修改 `ui/__init__.py` / `control_flow/__init__.py` 的导出。

**对外影响**

- 无代码/API 变化，仅文档。

**测试 / 验收**

- `uv run pytest tests/test_top_level_api.py`。
- 文档 grep：所有 `Switch` 示例都有明确导入来源。

---

### C3. `Padding`/`SizedBox` 约束计算共享

- 状态：`[x]`
- 前置：A2
- 目标：减少 `Padding` / `Container` 的重复内边距约束计算，同时不改变两者的布局语义。

**完成记录（2026-10-28）**

- 新增 `src/tiny_gui/ui/layouts/_insets.py`：`normalize_insets`（int / 四元组归一化）、`deflate_constraints`（复用 `BoxConstraints.deflate`）、`inflate_size`。
- `Padding` 的 padding setter / `get_preferred_size` / `layout` 与 `Container` 的 padding、margin setter / `get_preferred_size` / `layout` 改用共享 helper；删除重复的 `isinstance(value, int)` 分支与手写加减。
- 继承关系与语义不变：`Padding` 仍 shrink-wrap，`Container` 保持填充 / preferred / alignment 行为。
- 新增 `tests/ui/layouts/test_insets.py`（14 用例：helper 契约 / int↔四元组等价 / margin 归一化 / 语义差异）。
- 文档：`GUIDE_implementation_patterns.md` §19 增加「Padding 与 Container 语义差异」。
- 基准：S1_flat_1000 p95 3.23ms（基线 3.61ms）、S3_layout_churn_500 p95 6.32ms（基线 6.77ms），无回归。
- 偏差：`Container.margin` setter 同步使用 `normalize_insets`（与 padding 完全同构，未改变语义）。
- 门禁：ruff 0 / mypy 0（207 文件）/ pytest 5496 passed, 18 skipped。

**现状证据**

- `Padding` 与 `Container` 各写一遍 padding → child constraints → bounds 的计算。
- `Container` 在无 `preferred_width` 且父约束有限时会填充可用宽度；`Padding` 是 shrink-wrap（child + padding）。因此**不能**简单让 `Padding` 继承 `Container`。
- `SizedBox` 用 `BoxConstraints.enforce` 固定尺寸，与 `Container` 的 preferred/alignment 语义不同，也不合并类。

**改动步骤**

1. 新建 `src/tiny_gui/ui/layouts/_insets.py`：
   - `normalize_insets(value) -> (left, top, right, bottom)`；
   - `deflate_constraints(constraints, insets) -> BoxConstraints`；
   - `inflate_size(width, height, insets) -> (w, h)`。
2. `Padding` 与 `Container` 的 padding setter / layout 使用这些 helper；删除重复的 `isinstance(value, int)` 分支。
3. **不改变**类的继承关系与 shrink-wrap / fill 语义。
4. 新增参数化测试：Padding/Container 在 int / 四元组 padding 下的约束与尺寸一致（除已知 fill 差异）。
5. 文档：`docs/GUIDE_implementation_patterns.md` §19 补充「Padding 与 Container 语义差异」说明。

**与原路线图的偏差**

- 原计划「Padding/SizedBox 委托 Container/Align」因填充语义不同，改为**只共享约束 helper**；不强行合并类。原因写入本节，避免执行时误改成继承。

**对外影响**

- 无。

**测试 / 验收**

- `uv run pytest tests/ui/layouts tests/headless/test_headless_layout.py`。
- 基准：`uv run python -m benchmarks.bench_headless --scenarios S1_flat_1000,S3_layout_churn_500` 无显著回归。

---

## 6. 文档与迁移同步

每个任务完成后追加对应条目；全部任务完成后再统一校对一次。

### 6.1 `docs/MIGRATION_0.8.md` 追加「0.8 收敛补充」

必须覆盖：

| 旧 | 新 | 类型 |
|:---|:---|:---|
| `Portal` | `Overlay` | 删除 |
| `TooltipPosition` / `PopoverPosition` | `OverlaySide` | 别名 |
| `MessageType` / `DialogType` | `ComponentType` | 别名 |
| `Dialog(width=...)` | `Dialog(dialog_width=...)` | 删除参数 |
| `OverlayComponent.close/toggle/is_open` | `hide` / `visible` | 删除 |
| `Message.close(id)` | `window.message.close_message(id)` | 重命名 |
| `Message.show(...)`（组件） | `window.message.show(...)` / `append_item` | 迁移 |
| `Dialog.info(...)` / `show_modal(...)` 返回组件 | 返回 `OverlayHandle` | 返回类型 |
| `Event.get_data()` | `event.mouse/key/...` / `CustomEvent.custom_data` | 删除 |
| `from tiny_gui.core import *` 中的内部机械 | 显式路径导入 | 收窄 |
| `from tiny_gui.theme import alpha/mix` | `Color.with_alpha/mix` | 收窄 |
| `from tiny_gui.ui.display import Home` | `from tiny_gui.ui.display.icons import Home` | 收窄 |
| `layer="dropdown"` / `"fixed"` / `"sticky"` | `"popover"` | 别名 |
| `host.entries/get_entry/...` | `window.overlays` / `host.layer_for` / 内部方法 | 收窄 |
| `Component.width` 语义 | `Dialog.dialog_width` | 命名 |

### 6.2 `CHANGELOG.md`

在 `Unreleased` 下新增「0.8 架构收敛」分组，按 A/B/C 批次列出：

- 删除 / 重命名 / 返回值变化；
- 新增的 `Show(keep_alive=True)`、`MessageItem`、`OverlayHandle.is_adopted`；
- 文档迁移链接。

### 6.3 `AGENTS.md`

更新：

- §13 浮层宿主：`Portal` 删除、`OverlayComponent` 新路径、生命周期动词表、宿主查询面；
- §13.4 服务：命令式返回 `OverlayHandle`、Message/Notification service/view 分工；
- §20 导入源：`OverlayComponent` 从 `ui.overlay` 导入、`Portal` 移除；
- 开发规范检查清单 / 常见陷阱：`close` 多义、`Dialog(width=)`、`Switch` 显式导入。

### 6.4 指南与示例

- `docs/GUIDE_overlay.md`：层名、生命周期、命令式返回、服务职责、Tooltip/Popover 共享基座。
- `docs/GUIDE_implementation_patterns.md` §13 / §17 / §19 / §20。
- `README.md`：Dialog 命令式、Portal 删除、Switch 导入说明。
- `docs/adr/0004-overlay-order-authority.md`：只追加「0.8 收敛补充」注记，不重写历史。
- 示例：`examples/feedback/demo_dialog.py`、`demo_message.py`、`demo_overlay_host.py`、`examples/platform/demo_window.py`。

---

## 7. 全量验收清单

全部任务完成后逐项确认：

- [ ] `pyproject.toml` / `uv.lock` 版本仍为 0.8，无版本号变更。
- [ ] `rg "\bPortal\b" src` 无结果。
- [ ] `rg "TooltipPosition\s*=\s*OverlaySide|PopoverPosition\s*=\s*OverlaySide" src/tiny_gui/ui/enums.py` 存在；无独立类定义。
- [ ] `rg "class MessageType|class DialogType" src` 无结果。
- [ ] `rg "Dialog\(width=" src examples tests docs` 无结果；`dialog_width` 测试通过。
- [ ] `rg "def get_data" src` 无结果。
- [ ] `rg "OverlayComponent" src/tiny_gui/ui/overlay/component.py` 存在；`ui/overlay` 不导入 `ui/feedback`。
- [ ] `display.__all__` 不含图标名；`display.Tag` 是组件。
- [ ] `LAYER_OPAQUE_DEFAULTS` 不存在；层默认表唯一。
- [ ] `core.__all__` 不含内部 wiring 名单。
- [ ] `theme.__all__` 不含 `alpha` / `mix`。
- [ ] `Message.close_message` 存在；`Message.close` 不再覆盖；`OverlayComponent` 无 `close/toggle/is_open`。
- [ ] 所有命令式 Dialog / show_modal 返回 `OverlayHandle`；测试断言通过。
- [ ] `Layer` 规范名生效；`dropdown` 别名解析为 `popover`。
- [ ] `MessageItem` / `NotificationItem` 统一基类；Service 拥有队列/定时器策略。
- [ ] `Switch` 未改名；文档明确显式导入表单开关。
- [ ] `ruff` / `mypy` / `pytest` 全绿，记录当次实测数量。
- [ ] `uv run pytest --windows-gui` 通过（真实后端）。
- [ ] `docs/MIGRATION_0.8.md` / `CHANGELOG.md` / `AGENTS.md` / GUIDE 全部更新。
- [ ] 本文件所有任务状态为 `[x]` 或 `[-]`，偏差记录已填写。

---

## 8. 偏差记录（执行中填写）

| 日期 | 任务 | 偏差 / 原因 | 处理 |
|:---|:---|:---|:---|
| 2026-10-28 | A2 | `GUIDE_layout.md` 无 `Center` 章节 | 改在 `README.md` 组件表与 `center.py` docstring 标注 `Align(CENTER)` 别名 |
| 2026-10-28 | A3 | 多 children 的 `Column` 默认 `MAX/CENTER` 会改变旧 `Visible` 的 shrink-wrap/左对齐 | 显式传 `main_axis_size=MIN, cross_axis_align=START` 保持旧语义 |
| 2026-10-28 | A6 | 基类 kwargs 校验会把 `width=` 报成 `ValueError` | `Dialog.__init__` 显式抛 `TypeError`（按 D2） |
| 2026-10-28 | A12 | 既有用例 `test_repeated_show_hide_is_stable` 依赖墙钟帧间隔（flaky） | 独立 `测试：` 提交，改为固定大步长推进动画帧 |
| 2026-10-28 | 全局验收 | `rg "Dialog\(width="` 仍命中迁移表、`TypeError` 文案与负向测试 | 属文档/断言必需提及；无真实调用点 |
| 2026-10-28 | B4 | 「两文件减少 300+ 行」目标未完全达成 | 实际 −213 行（新基座 184 行，净 −29）；重复集中在箭头路径/换行，已收敛，其余为内容排版差异 |
| 2026-10-28 | C1b | `test_message.py` 原组件策略用例迁移到服务测试后总数减少 13 | 策略覆盖保留在 `test_message_service.py`（配置/队列/自动关闭/清理）；未降低覆盖意图 |
| 2026-10-28 | C3 | `Container.margin` setter 同步使用 `normalize_insets` | 与 padding 完全同构的机械替换，语义不变 |

---

## 9. 本轮不做（明确记录）

| 条目 | 原因 |
|:---|:---|
| `CHART_*` 常量删除 | D3：引用面大（118 处），本轮不冒风险；文档继续推荐 `ChartType`。 |
| 控制流 `Switch` 改名 | D5：维护者要求保留原名，表单开关由使用者显式导入。 |
| `Padding` / `SizedBox` 继承 `Container` | C3：填充语义不同（shrink-wrap vs fill），强行合并会改变布局；改为共享约束 helper。 |
| `Loading` 合并进 `Spinner` | 未在本轮确认范围；`Loading` 作为默认参数不同的便捷类保留，后续评估。 |
| `Background` / `Border` / `Shadow` 合并进 `Container` | 语义不同（纯装饰、不参与布局），保留。 |
| `Spacer` 删除 | Flutter 对齐的便捷组件，保留。 |
| `MouseEvent` / `MouseInputEvent` 合并 | 平台数据与分发信封职责不同，保留；只删除 `get_data()`。 |
| `OverlayComponent` 与 `Overlay` 合并 | 继承式组件与声明式包装器是两种合法用法，保留；只统一基类归属。 |

---

## 10. 任务状态汇总（执行时更新）

| 批次 | 任务数 | 已完成 | 阻塞 |
|:---|:---|:---|:---|
| A | 14（含 1 项不做） | 13 | 0 |
| B | 6 | 6 | 0 |
| C | 5 | 5 | 0 |
| 文档 / 验收 | — | 0 | 0 |
