"""
主题类 - 从种子值自动生成所有派生 token，扁平属性。

参考 Ant Design 5.x 设计，Theme 持有所有属性（扁平），
从 SeedTokens 自动生成。DesignTokens 完全移除。

状态变体 token（X_light3/5/7/8/9、X_dark2）与 default_* 系列对齐 Element Plus：
- X_lightN = 基色混入 N/10 白色（暗色主题向 bg_base 混合），X_dark2 = 混入 20% 黑色（暗色主题向白色混合）
- default_* 系列 = EP 默认按钮配色（中性底/边框/文字 + primary 着色的悬停/点击态）

与 Element Plus 中性色的大致对应：
text → text-color-primary；text_secondary → text-color-regular；
text_tertiary → text-color-secondary；text_disabled → text-color-disabled；
fill_tertiary ≈ fill-color-light；fill_secondary ≈ fill-color；
border → border-color；border_light → border-color-light；bg_container → fill-color-blank。
"""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Dict, Mapping, Optional

from ..core import Color
from .palette import alpha, generate_neutral_palette, generate_palette, mix


@dataclass
class SeedTokens:
    """种子值：用户配置入口

    overrides 为派生后的最终覆盖（可选）：key 为派生 token 名，
    value 为普通值 / Color 实例 / "#RRGGBB" 十六进制字符串（自动转 Color）。
    用于表达种子表达不了的定制，如 overrides={"font_size_sm": 13}。

    **语义（方案 B：最终覆盖，不重算派生 token）**：overrides 在 ``_derive()``
    完成后逐 token 赋值。覆盖种子级 token（如 ``primary``）**不会**连带重算
    ``primary_light9`` / ``default_hover_bg`` 等派生 token；需要一致的一组
    token 时必须显式全部覆盖，或改用种子（``color_primary``）让派生链重算。
    """

    name: str = "light"
    is_dark: bool = False

    # 颜色种子（5 个，默认值对齐 Element Plus 调色板）
    color_primary: str = "#409EFF"
    color_success: str = "#67C23A"
    color_warning: str = "#E6A23C"
    color_error: str = "#F56C6C"
    color_info: str = "#909399"

    # 中性色种子
    color_bg_base: str = "#FFFFFF"
    color_text_base: str = "#000000"

    # 尺寸种子
    border_radius: int = 6
    font_size_base: int = 14
    spacing_unit: int = 4
    font_family: str = (
        "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, "
        "'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    )
    height_small: int = 24
    height_default: int = 32
    height_large: int = 40

    # 派生后的最终覆盖（key 为派生 token 名，未知 token 抛 ValueError）
    overrides: Optional[Dict[str, Any]] = None

    # 组件级覆盖：组件名 → {颜色 / 尺寸 token: 值}
    # 校验由 theme_manager 注册的 validator（ui 层）或 resolver 兜底完成。
    components: Optional[Dict[str, Dict[str, Any]]] = None


class Theme:
    """主题：从 seeds 自动生成所有派生 token，扁平属性。"""

    # === EP 状态变体 token（_derive() 中循环生成；注解供 mypy 与 IDE）===
    primary_light3: Color
    primary_light5: Color
    primary_light7: Color
    primary_light8: Color
    primary_light9: Color
    primary_dark2: Color
    success_light3: Color
    success_light5: Color
    success_light7: Color
    success_light8: Color
    success_light9: Color
    success_dark2: Color
    warning_light3: Color
    warning_light5: Color
    warning_light7: Color
    warning_light8: Color
    warning_light9: Color
    warning_dark2: Color
    error_light3: Color
    error_light5: Color
    error_light7: Color
    error_light8: Color
    error_light9: Color
    error_dark2: Color
    info_light3: Color
    info_light5: Color
    info_light7: Color
    info_light8: Color
    info_light9: Color
    info_dark2: Color

    # === 同构语义色组（_assign_semantic 赋值；注解供 mypy 与 IDE）===
    success: Color
    success_bg: Color
    success_bg_hover: Color
    success_border: Color
    success_border_hover: Color
    success_hover: Color
    success_active: Color
    success_text_hover: Color
    success_text: Color
    success_text_active: Color
    warning: Color
    warning_bg: Color
    warning_bg_hover: Color
    warning_border: Color
    warning_border_hover: Color
    warning_hover: Color
    warning_active: Color
    warning_text_hover: Color
    warning_text: Color
    warning_text_active: Color
    info: Color
    info_bg: Color
    info_bg_hover: Color
    info_border: Color
    info_border_hover: Color
    info_hover: Color
    info_active: Color
    info_text_hover: Color
    info_text: Color
    info_text_active: Color

    # === default 类型专属系列 ===
    default_color: Color
    default_bg: Color
    default_border: Color
    default_hover_color: Color
    default_hover_bg: Color
    default_hover_border: Color
    default_active_color: Color
    default_active_bg: Color
    default_active_border: Color
    default_disabled_color: Color
    default_disabled_bg: Color
    default_disabled_border: Color

    border_light: Color

    def __init__(self, seeds: SeedTokens):
        self.name = seeds.name
        self.is_dark = seeds.is_dark
        self._seeds = seeds
        self._components: Dict[str, Dict[str, Any]] = seeds.components or {}
        self._derive()
        self._apply_overrides(seeds.overrides)

    @property
    def components(self) -> Mapping[str, Mapping[str, Any]]:
        """组件级覆盖的只读视图（原始 dict 由 SeedTokens 提供）。"""
        return MappingProxyType(self._components)

    def _apply_overrides(self, overrides: Optional[Dict[str, Any]]):
        """在全部派生完成后应用 token 级覆盖，保证覆盖值最终生效。

        key 必须是派生 token 名（防拼写错误静默失败）；
        "#RRGGBB" 字符串自动转为 Color，其余值原样赋给 token。

        注意：这是**最终覆盖**，不会反向重算其他派生 token（例如覆盖
        ``primary`` 不影响 ``primary_light9``）。需要整组一致时请同时覆盖
        相关 token，或通过种子（``color_primary``）触发完整派生。
        """
        if not overrides:
            return
        known_tokens = {k for k in vars(self) if not k.startswith("_")}
        for key, value in overrides.items():
            if key.startswith("_") or key not in known_tokens:
                raise ValueError(
                    f"Unknown theme token '{key}' in overrides. "
                    f"Available tokens: {sorted(known_tokens)}"
                )
            if isinstance(value, str) and value.startswith("#"):
                value = Color.from_hex(value)
            setattr(self, key, value)

    def _assign_semantic(self, prefix: str, palette) -> None:
        """赋值同构语义色组（success / warning / info 共用同一 token 布局）。"""
        setattr(self, f"{prefix}_bg", palette[1])
        setattr(self, f"{prefix}_bg_hover", palette[2])
        setattr(self, f"{prefix}_border", palette[3])
        setattr(self, f"{prefix}_border_hover", palette[4])
        setattr(self, f"{prefix}_hover", palette[4])
        setattr(self, prefix, palette[6])
        setattr(self, f"{prefix}_active", palette[7])
        setattr(self, f"{prefix}_text_hover", palette[8])
        setattr(self, f"{prefix}_text", palette[9])
        setattr(self, f"{prefix}_text_active", palette[10])

    def _derive(self):
        seeds = self._seeds

        # === 颜色色板生成 ===
        primary = generate_palette(seeds.color_primary)
        success = generate_palette(seeds.color_success)
        warning = generate_palette(seeds.color_warning)
        error = generate_palette(seeds.color_error)
        info = generate_palette(seeds.color_info)
        neutral = generate_neutral_palette(seeds.color_bg_base, seeds.color_text_base)

        # === Primary 系列（10 个语义 token）===
        self.primary_border = primary[3]
        self.primary_border_hover = primary[4]
        self.primary_hover = primary[5]
        self.primary = primary[6]
        self.primary_active = primary[7]
        self.primary_text_hover = primary[8]
        self.primary_text = primary[9]
        self.primary_text_active = primary[10]

        # === Success / Warning / Info 系列（同构 token 布局）===
        self._assign_semantic("success", success)
        self._assign_semantic("warning", warning)
        self._assign_semantic("info", info)

        # === Error 系列（含 bg_active / hover 的差异槽位）===
        self.error_bg = error[1]
        self.error_bg_hover = error[2]
        self.error_bg_active = error[3]
        self.error_border = error[3]
        self.error_border_hover = error[4]
        self.error_hover = error[5]
        self.error = error[6]
        self.error_active = error[7]
        self.error_text_hover = error[8]
        self.error_text = error[9]
        self.error_text_active = error[10]

        # === 中性色 ===
        self.text = neutral["text"]
        self.text_secondary = neutral["text_secondary"]
        self.text_tertiary = neutral["text_tertiary"]
        self.text_quaternary = neutral["text_quaternary"]
        self.text_placeholder = neutral["text_quaternary"]
        # antd 的 colorTextPlaceholder 语义独立（默认值与 colorTextQuaternary 相同）
        self.text_disabled = neutral["text_quaternary"]

        self.fill = neutral["fill"]
        self.fill_secondary = neutral["fill_secondary"]
        self.fill_tertiary = neutral["fill_tertiary"]
        self.fill_quaternary = neutral["fill_quaternary"]

        self.bg_layout = neutral["bg_layout"]
        self.bg_container = neutral["bg_container"]
        self.bg_elevated = neutral["bg_elevated"]
        self.bg_spotlight = alpha(seeds.color_text_base, 0.85)
        self.bg_mask = alpha("#000000", 0.45)
        # 代码/终端表面（Console、代码块等消费）：两个主题下均为深色表面
        # 亮色主题 = 背景基色混入 88% 文字色（≈ #1F1F1F）；
        # 暗色主题 = 背景基色再压暗（比页面底色更深一档）
        if seeds.is_dark:
            self.bg_code = mix(seeds.color_bg_base, "#000000", 0.4)
        else:
            self.bg_code = mix(seeds.color_bg_base, seeds.color_text_base, 0.88)

        self.border = neutral["border"]
        self.border_secondary = neutral["border_secondary"]
        self.border_disabled = neutral["border"]
        # EP 的 border-color-light（约 #E4E7ED）：比 border 更浅一档
        self.border_light = mix(seeds.color_bg_base, seeds.color_text_base, 0.10)

        self.white = Color.from_hex("#FFFFFF")
        self.black = Color.from_hex("#000000")

        # === EP 状态变体 token（对齐 element-plus --el-color-X-light-3/5/7/8/9 / dark-2）===
        # 亮色主题：light-N 向白色混合 N/10、dark-2 向黑色混合 20%；
        # 暗色主题：light-N 向 bg_base 混合、dark-2 向白色混合（对齐 EP 暗色主题行为）。
        if seeds.is_dark:
            tint = Color.from_hex(seeds.color_bg_base)
            shade = self.white
        else:
            tint = self.white
            shade = self.black
        for palette, prefix in (
            (primary, "primary"),
            (success, "success"),
            (warning, "warning"),
            (error, "error"),
            (info, "info"),
        ):
            base = palette[6]
            for level, weight in ((3, 0.3), (5, 0.5), (7, 0.7), (8, 0.8), (9, 0.9)):
                setattr(self, f"{prefix}_light{level}", base.mix(tint, weight))
            setattr(self, f"{prefix}_dark2", base.mix(shade, 0.2))

        # 选中面统一走 light9（EP 选中语义）；HSV 色板浅色端（primary[1]）饱和度过高，
        # 白字/primary 文字在其上对比度不足，不再用作任何背景。
        self.primary_bg = self.primary_light9
        # 文本/区间选区强调色：半透明 primary，兼容亮/暗两套底色的文字可读性
        self.text_selection_bg = self.primary.with_alpha(60)

        # === default 类型专属系列（对齐 EP 默认按钮：中性色 + primary 着色状态）===
        self.default_color = self.text_secondary  # EP text-color-regular
        self.default_bg = self.bg_container  # EP fill-color-blank
        self.default_border = self.border  # EP border-color
        self.default_hover_color = self.primary
        self.default_hover_bg = self.primary_light9
        self.default_hover_border = self.primary_light7
        self.default_active_color = self.primary
        self.default_active_bg = self.primary_light9
        self.default_active_border = self.primary
        self.default_disabled_color = self.text_disabled
        self.default_disabled_bg = self.bg_container
        self.default_disabled_border = self.border_light

        # === 非颜色 token ===
        self.border_radius = seeds.border_radius
        self.border_radius_sm = max(1, seeds.border_radius - 2)
        self.border_radius_xs = max(0, seeds.border_radius - 4)
        self.border_radius_full = 9999

        self.font_family = seeds.font_family
        self.font_size_base = seeds.font_size_base
        self.font_size_sm = seeds.font_size_base - 2
        self.font_size_xs = seeds.font_size_base - 4
        self.font_size_lg = seeds.font_size_base + 2
        self.font_size_xl = seeds.font_size_base + 4

        # 行高令牌（与 font_size_* 配对；比例对齐 antd lineHeight / lineHeightSM / lineHeightLG）
        # 默认值（base=14）：sm 20 / base 22 / lg 24 / xl 26
        self.line_height_sm = round(self.font_size_sm * 1.67)
        self.line_height_base = round(self.font_size_base * 1.57)
        self.line_height_lg = round(self.font_size_lg * 1.5)
        self.line_height_xl = round(self.font_size_xl * 1.44)

        self.height_small = seeds.height_small
        self.height_default = seeds.height_default
        self.height_large = seeds.height_large

        # === 阴影（从 bg/text 基色派生，可直接被组件消费）===
        self.shadow_light_color = alpha(seeds.color_text_base, 0.12)
        self.shadow_medium_color = alpha(seeds.color_text_base, 0.16)
        self.shadow_heavy_color = alpha(seeds.color_text_base, 0.20)
        self.shadow_light_offset_y = 2
        self.shadow_medium_offset_y = 4
        self.shadow_heavy_offset_y = 8
        self.shadow_light_blur = 4
        self.shadow_medium_blur = 8
        self.shadow_heavy_blur = 16

        # === 间距 token（全局 spacing scale；组件专属间距走 ui/_metrics.py）===
        self.spacing_xxs = seeds.spacing_unit
        self.spacing_xs = seeds.spacing_unit * 2
        self.spacing_sm = seeds.spacing_unit * 3
        self.spacing_md = seeds.spacing_unit * 4
        self.spacing_lg = seeds.spacing_unit * 6
        self.spacing_xl = seeds.spacing_unit * 8

        # 旧间距别名（deprecated，T12a 移除；默认 spacing_unit=4 时值不变）
        self.padding_xs = self.spacing_xs
        self.padding_sm = self.spacing_sm
        self.padding_md = self.spacing_md
        self.padding_lg = self.spacing_lg
        self.margin_xs = self.spacing_xs
        self.margin_sm = self.spacing_sm
        self.margin_md = self.spacing_md
        self.margin_lg = self.spacing_lg

        self.control_padding_horizontal = 12
        self.control_padding_horizontal_sm = 8
        self.control_padding_horizontal_lg = 16
        self.control_padding_vertical = 4

        self.margin_xs = 8
        self.margin_sm = 12
        self.margin_md = 16
        self.margin_lg = 24

        # === 组件尺寸 token（对齐 Ant Design 5.x 默认值）===
        # 裸名 = DEFAULT 档；*_small / *_large 为 ComponentSize 三档变体，
        # 组件经 ui/_metrics.py（按主题实例缓存）消费，具体值参数仍可最终覆盖。
        self.checkbox_size = 16
        self.checkbox_size_small = 14
        self.checkbox_size_large = 20
        self.radio_size = 16
        self.radio_size_small = 14
        self.radio_size_large = 20
        self.switch_width = 44
        self.switch_width_small = 32
        self.switch_width_large = 56
        self.switch_height = 22
        self.switch_height_small = 16
        self.switch_height_large = 28
        self.switch_thumb_size = 18
        self.switch_thumb_size_small = 12
        self.switch_thumb_size_large = 24
        self.rate_star_size = 20
        self.rate_star_size_small = 16
        self.rate_star_size_large = 24
        self.rate_gap = 8
        self.rate_gap_small = 4
        self.rate_gap_large = 12
        self.slider_rail_size = 4
        self.slider_rail_size_small = 3
        self.slider_rail_size_large = 6
        self.slider_handle_size = 14
        self.slider_handle_size_small = 12
        self.slider_handle_size_large = 16
        self.badge_dot_size = 6
        self.tag_height = 22
        self.tag_height_small = 20
        self.tag_height_large = 28
        self.tag_close_size = 10
        self.tree_indent = 24
        self.progress_bar_height = 8
        self.progress_bar_height_small = 6
        self.progress_bar_height_large = 12
        self.progress_circle_size = 120
        self.progress_circle_size_small = 80
        self.progress_circle_size_large = 160
        self.avatar_size = 40
        self.avatar_size_small = 24
        self.avatar_size_large = 56
        self.pagination_item_size = 32
        self.pagination_item_size_small = 24
        self.pagination_item_size_large = 40
        self.option_height = 32
        self.option_height_small = 24
        self.option_height_large = 40
        self.time_column_width = 56
        self.time_column_width_small = 48
        self.time_column_width_large = 64
        self.tabs_tab_height = 40
        self.tabs_tab_height_small = 32
        self.tabs_tab_height_large = 48
        self.tabs_indicator_height = 2
        self.transfer_header_height = 40
        self.transfer_item_height = 32
        self.menu_item_height = 40
        self.modal_width = 520
        self.drawer_width = 378
        self.notification_width = 384
        self.message_top = 8
        self.tooltip_padding_v = 6
        self.tooltip_padding_h = 8
        self.popover_padding_v = 12
        self.popover_padding_h = 16
        self.alert_padding_v = 8
        self.alert_padding_h = 12

        # === 修正 radius 派生（对齐 antd：lg=8, xl=16）===
        self.border_radius_lg = 8
        self.border_radius_xl = 16

        # === 色板缓存（供 Chart 动态派生默认色）===
        self._primary_palette = primary
        self._success_palette = success
        self._warning_palette = warning
        self._error_palette = error
        self._info_palette = info

        # === 动画（静态，不随主题变化；时长单位：秒，与 AnimationController 一致）===
        self.duration_fast = 0.1
        self.duration_base = 0.2
        self.duration_slow = 0.3
        self.duration_slower = 0.4
        self.easing_default = "cubic-bezier(0.4, 0, 0.2, 1)"
        self.easing_enter = "cubic-bezier(0, 0, 0.2, 1)"
        self.easing_leave = "cubic-bezier(0.4, 0, 1, 1)"

        # === 断点（静态）===
        self.breakpoint_xs = 0
        self.breakpoint_sm = 768
        self.breakpoint_md = 992
        self.breakpoint_lg = 1200
        self.breakpoint_xl = 1920

    # === 色板属性（供 Chart 等动态派生默认色）===
    @property
    def primary_palette(self):
        """Primary 色板（索引 1-10）"""
        return self._primary_palette

    @property
    def success_palette(self):
        return self._success_palette

    @property
    def warning_palette(self):
        return self._warning_palette

    @property
    def error_palette(self):
        return self._error_palette

    @property
    def info_palette(self):
        return self._info_palette
