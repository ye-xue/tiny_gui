# 0.8 → 0.9 迁移指南（主题 token 四层模型 + AntD 视觉）

> 状态：进行中（T10 已完成；T12a–T12d 的删除项在完成后补齐对照表）
> 依据：[ADR 0006](adr/0006-theme-token-layers.md)

## 1. 默认视觉切换：Element Plus → Ant Design v6

0.9 起默认种子改为 Ant Design v6 默认值。若需要保留旧品牌色，用种子覆盖：

```python
from tiny_gui.theme import SeedTokens, Theme, theme_manager

theme_manager.register(
    Theme(
        SeedTokens(
            name="legacy",
            color_primary="#409EFF",
            color_success="#67C23A",
            color_warning="#E6A23C",
            color_error="#F56C6C",
            color_info="#909399",
        )
    )
)
theme_manager.set_theme("legacy")
```

| 种子 | 0.8 | 0.9 |
|:---|:---|:---|
| `color_primary` | `#409EFF` | `#1677ff` |
| `color_success` | `#67C23A` | `#52c41a` |
| `color_warning` | `#E6A23C` | `#faad14` |
| `color_error` | `#F56C6C` | `#ff4d4f` |
| `color_info` | `#909399` | `#1677ff`（同 primary） |

**注意**：色板算法同时从 EP 混合公式切换为 `@ant-design/colors` v8 /
`darkAlgorithm`。即使种子不变，派生出的 hover / active / 边框色也会不同。

## 2. Map token 改为 AntD 语义

`Theme` 上的语义色角色改为 AntD map token 名称：

```text
X_bg / X_bg_hover / X_border / X_border_hover /
X_hover / X_active / X_text_hover / X_text / X_text_active
```

- `primary_bg` = AntD `colorPrimaryBg`（不再等于 EP `light9`；暗色主题下
  AntD 会把它设为 `primary_border`）。
- `generate_palette(base_color, is_dark=...)`：返回 AntD 10 级色板映射
  （1..10，基色位于 6）；`generate_neutral_palette(..., is_dark=...)` 返回
  AntD 中性色板。
- 自定义暗色主题：`color_bg_base` 应设为 `#000000`（AntD darkAlgorithm 默认），
  才能得到 `bg_container #141414` / `bg_elevated #1F1F1F` 等参考值。

## 3. 组件级覆盖（新增）

0.9 新增 `SeedTokens(components=...)`，颜色与尺寸/间距统一按组件覆盖：

```python
SeedTokens(
    components={
        "Button": {"bg": "#1677ff", "height": 40, "padding_x": 20},
        "Tag": {"height": 24},
        "Alert": {"bg": "#e6f4ff"},
    }
)
```

- 优先级：实例参数 > 组件覆盖 > size 档位 / 类型默认。
- 颜色接受 `Color` 或 `"#RRGGBB"`；尺寸接受 `int` / `float`（非 bool、有限、≥ 0）。
- 未知组件 / 未知 key / 类型错误抛 `ValueError`。

## 4. 已删除的 0.8 token（T12a）

T12a 已删除以下 token / 字段（`Theme` 公开属性 244 → 204）：

| 旧 token / API | 替代 |
|:---|:---|
| `X_light3` | `X_hover` |
| `X_light5` | `X_border` |
| `X_light7` | `X_border_hover` |
| `X_light8` | `X_border_hover` |
| `X_light9` | `X_bg` |
| `X_dark2` | `X_active` |
| `error_bg_active` | `error_border` |
| `border_light` | `border_secondary` |
| `padding_xs/sm/md/lg` | `spacing_xs/sm/md/lg` |
| `margin_xs/sm/md/lg` | `spacing_xs/sm/md/lg` |
| `SemanticVariants.light3/5/7/8/9` / `dark2` | `hover` / `border` / `border_hover` / `bg` / `active` |

`overrides={"X_light9": ...}` 等旧 key 现在会抛 `ValueError`；改用对应的
AntD map token 或 `components={"<组件>": {...}}`。

## 5. 已归位的组件专属 token（T12b）

以下 token 已从 `Theme` 移入组件 schema（`Theme` 公开属性 204 → 186）：

| 旧 token | 替代 |
|:---|:---|
| `Theme.default_color` / `default_bg` / `default_border` / `default_hover_*` / `default_active_*` / `default_disabled_*` | 内置在 `ButtonColors` 默认矩阵；覆盖用 `components={"Button": {...}}` |
| `Theme.tag_height` / `tag_height_small` / `tag_height_large` / `tag_close_size` | `components={"Tag": {"height": ..., "close_size": ...}}`（height 覆盖三档） |
| `Theme.alert_padding_v` / `alert_padding_h` | `components={"Alert": {"padding_v": ..., "padding_h": ...}}` |

> `Text` 的默认文字色从 `default_color` 改为 `text`（两者在 T11 基线中同值）。

## 6. 已归位的控制组件尺寸 token（T12c）

以下 token 已从 `Theme` 移入 `ui/_metrics.py` schema（`Theme` 公开属性 186 → 138）：

| 旧 token | 覆盖 key |
|:---|:---|
| `checkbox_size[ _small/_large]` | `components={"Checkbox": {"box_size": ...}}` |
| `radio_size[ _small/_large]` | `components={"Radio": {"dot_size": ...}}` |
| `switch_width*` / `switch_height*` / `switch_thumb_size*` | `components={"Switch": {"width"/"height"/"thumb_size": ...}}` |
| `slider_rail_size*` / `slider_handle_size*` | `components={"Slider": {"track_height"/"thumb_size": ...}}` |
| `rate_star_size*` / `rate_gap*` | `components={"Rate": {"star_size"/"gap": ...}}` |
| `progress_bar_height*` / `progress_circle_size*` | `components={"Progress": {"bar_height"/"circle_size": ...}}` |
| `avatar_size*` | `components={"Avatar": {"size": ...}}` |
| `pagination_item_size*` | `components={"Pagination": {"btn_size": ...}}` |
| `tabs_tab_height*` | `components={"Tabs": {"tab_height": ...}}` |
| `option_height*` / `time_column_width*` | `components={"Select"/"Picker": {"item_height"/"option_height"/"column_width": ...}}` |

覆盖 key 作用于全部 size 档位；实例参数仍优先。

`control_padding_horizontal*` / `control_padding_vertical` 保留为 Alias（跨组件控制间距），
组件可用 `padding_x` / `padding_y` 单独覆盖。

## 7. 已归位的其余组件 token（T12d）

以下 token 已从 `Theme` 移入 `ui/_metrics.py`（`Theme` 公开属性 138 → 124）：

| 旧 token | 覆盖 key |
|:---|:---|
| `menu_item_height` | `components={"Menu": {"item_height": ...}}` |
| `tree_indent` | `components={"Tree": {"indent": ...}}` |
| `badge_dot_size` | `components={"Badge": {"dot_size": ...}}` |
| `tabs_indicator_height` | `components={"Tabs": {"indicator_height": ...}}` |
| `transfer_header_height` / `transfer_item_height` | `components={"Transfer": {"header_height"/"item_height": ...}}` |
| `modal_width` | `components={"Modal": {"width": ...}}` |
| `drawer_width` | `components={"Drawer": {"width": ...}}` |
| `notification_width` | `components={"Notification": {"width": ...}}` |
| `message_top` | `components={"Message": {"top": ...}}` |
| `tooltip_padding_v/h` | `components={"Tooltip": {"padding_v"/"padding_h": ...}}` |
| `popover_padding_v/h` | `components={"Popover": {"padding_v"/"padding_h": ...}}` |

> Transfer 旧 Theme token（40/32）从未被组件读取；归位后按实际渲染值
> （header 36 / item 28）建立默认值，视觉不变。
> `Theme` 上已不存在组件专属扁平尺寸 token；全部走 metrics schema + `components` 覆盖。

## 8. 未变化的部分

- light / dark 主题切换机制不变：仍按注册名 `theme_manager.set_theme(name)`。
- 主题切换后组件颜色/尺寸继续在 render/layout 时动态解析，不做导入时缓存。
- 布局容器的显式几何值（width/height/gap）不做全量令牌化（ADR 0006 D9）。
