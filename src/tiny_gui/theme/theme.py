"""
主题类 - 从种子值自动生成所有派生 token，扁平属性。

参考 Ant Design 5.x 设计，Theme 持有所有属性（扁平），
从 SeedTokens 自动生成。DesignTokens 完全移除。
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional

from ..core import Color
from .palette import alpha, generate_neutral_palette, generate_palette


@dataclass
class SeedTokens:
    """种子值：用户配置入口

    overrides 为派生后的最终覆盖（可选）：key 为派生 token 名，
    value 为普通值 / Color 实例 / "#RRGGBB" 十六进制字符串（自动转 Color）。
    用于表达种子表达不了的定制，如 overrides={"font_size_sm": 13}。
    """

    name: str = "light"
    is_dark: bool = False

    # 颜色种子（5 个）
    color_primary: str = "#1677FF"
    color_success: str = "#52C41A"
    color_warning: str = "#FAAD14"
    color_error: str = "#FF4D4F"
    color_info: str = "#1677FF"

    # 中性色种子
    color_bg_base: str = "#FFFFFF"
    color_text_base: str = "#000000"

    # 尺寸种子
    border_radius: int = 6
    font_size_base: int = 14
    font_family: str = (
        "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, "
        "'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    )
    height_small: int = 24
    height_default: int = 32
    height_large: int = 40

    # 派生后的最终覆盖（key 为派生 token 名，未知 token 抛 ValueError）
    overrides: Optional[Dict[str, Any]] = None


class Theme:
    """主题：从 seeds 自动生成所有派生 token，扁平属性。"""

    def __init__(self, seeds: SeedTokens):
        self.name = seeds.name
        self.is_dark = seeds.is_dark
        self._seeds = seeds
        self._derive()
        self._apply_overrides(seeds.overrides)

    def _apply_overrides(self, overrides: Optional[Dict[str, Any]]):
        """在全部派生完成后应用 token 级覆盖，保证覆盖值最终生效。

        key 必须是派生 token 名（防拼写错误静默失败）；
        "#RRGGBB" 字符串自动转为 Color，其余值原样赋给 token。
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
        self.primary_bg = primary[1]
        self.primary_bg_hover = primary[2]
        self.primary_border = primary[3]
        self.primary_border_hover = primary[4]
        self.primary_hover = primary[5]
        self.primary = primary[6]
        self.primary_active = primary[7]
        self.primary_text_hover = primary[8]
        self.primary_text = primary[9]
        self.primary_text_active = primary[10]

        # === Success 系列 ===
        self.success_bg = success[1]
        self.success_bg_hover = success[2]
        self.success_border = success[3]
        self.success_border_hover = success[4]
        self.success_hover = success[4]
        self.success = success[6]
        self.success_active = success[7]
        self.success_text_hover = success[8]
        self.success_text = success[9]
        self.success_text_active = success[10]

        # === Warning 系列 ===
        self.warning_bg = warning[1]
        self.warning_bg_hover = warning[2]
        self.warning_border = warning[3]
        self.warning_border_hover = warning[4]
        self.warning_hover = warning[4]
        self.warning = warning[6]
        self.warning_active = warning[7]
        self.warning_text_hover = warning[8]
        self.warning_text = warning[9]
        self.warning_text_active = warning[10]

        # === Error 系列 ===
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

        # === Info 系列 ===
        self.info_bg = info[1]
        self.info_bg_hover = info[2]
        self.info_border = info[3]
        self.info_border_hover = info[4]
        self.info_hover = info[4]
        self.info = info[6]
        self.info_active = info[7]
        self.info_text_hover = info[8]
        self.info_text = info[9]
        self.info_text_active = info[10]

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

        self.border = neutral["border"]
        self.border_secondary = neutral["border_secondary"]
        self.border_disabled = neutral["border"]

        self.white = Color.from_hex("#FFFFFF")
        self.black = Color.from_hex("#000000")

        # === 非颜色 token ===
        self.border_radius = seeds.border_radius
        self.border_radius_sm = max(1, seeds.border_radius - 2)
        self.border_radius_xs = max(0, seeds.border_radius - 4)
        self.border_radius_lg = seeds.border_radius + 4
        self.border_radius_xl = seeds.border_radius + 8
        self.border_radius_full = 9999

        self.font_family = seeds.font_family
        self.font_size_base = seeds.font_size_base
        self.font_size_sm = seeds.font_size_base - 2
        self.font_size_xs = seeds.font_size_base - 4
        self.font_size_lg = seeds.font_size_base + 2
        self.font_size_xl = seeds.font_size_base + 4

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

        # === 间距/内边距 token（对齐 Ant Design 5.x）===
        self.padding_xs = 8
        self.padding_sm = 12
        self.padding_md = 16
        self.padding_lg = 24

        self.control_padding_horizontal = 12
        self.control_padding_horizontal_sm = 8
        self.control_padding_horizontal_lg = 16
        self.control_padding_vertical = 4

        self.margin_xs = 8
        self.margin_sm = 12
        self.margin_md = 16
        self.margin_lg = 24

        # === 组件尺寸 token（对齐 Ant Design 5.x 默认值）===
        self.checkbox_size = 16
        self.radio_size = 16
        self.switch_width = 44
        self.switch_height = 22
        self.switch_thumb_size = 18
        self.rate_star_size = 20
        self.rate_gap = 8
        self.slider_rail_size = 4
        self.slider_handle_size = 10
        self.badge_dot_size = 6
        self.tag_height = 22
        self.tag_close_size = 10
        self.tree_indent = 24
        self.progress_bar_height = 8
        self.progress_circle_size = 120
        self.avatar_size = 40
        self.pagination_item_size = 32
        self.option_height = 32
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

        # === 动画（静态，不随主题变化）===
        self.duration_fast = 100
        self.duration_base = 200
        self.duration_slow = 300
        self.duration_slower = 400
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
