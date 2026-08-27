"""
颜色梯度生成算法 - 基于 @ant-design/colors

从种子色生成 10 级色板，在 HSV 色彩空间操作。
"""

from typing import Dict

from ..core import Color


def generate_palette(
    base_color: str,
    hue_step: float = 2.0,
    saturation_step: float = 0.16,
    saturation_step2: float = 0.05,
    brightness_step1: float = 0.05,
    brightness_step2: float = 0.15,
    light_color_count: int = 5,
    dark_color_count: int = 4,
) -> "Dict[int, Color]":
    """从种子色生成 10 级色板。

    浅色 ×5（索引 1-5）：色相微偏移 + 饱和度降低 + 亮度提升
    基色（索引 6）：原始种子色
    深色 ×4（索引 7-10）：色相微偏移 + 饱和度降低 + 亮度降低

    Args:
        base_color: 种子色（十六进制字符串）
        hue_step: 色相阶梯度数
        saturation_step: 浅色饱和度阶梯
        saturation_step2: 深色饱和度阶梯
        brightness_step1: 浅色亮度阶梯
        brightness_step2: 深色亮度阶梯
        light_color_count: 浅色数量
        dark_color_count: 深色数量

    Returns:
        {1: Color, 2: Color, ..., 10: Color}
    """
    seed = Color.from_hex(base_color)
    h, s, v = seed.to_hsv()

    palette: Dict[int, Color] = {}

    # 浅色（索引 light_color_count ... 1）
    for i in range(light_color_count, 0, -1):
        light_h = h - hue_step * i
        light_s = max(0.0, s - saturation_step * i)
        light_v = min(1.0, v + brightness_step1 * i)
        palette[i] = Color.from_hsv(light_h, light_s, light_v, seed.a)

    # 基色（索引 6）
    palette[light_color_count + 1] = seed

    # 深色（索引 7 ... 6+dark_color_count）
    for i in range(1, dark_color_count + 1):
        dark_h = h + hue_step * i
        dark_s = max(0.0, s - saturation_step2 * i)
        dark_v = max(0.0, v - brightness_step2 * i)
        palette[light_color_count + 1 + i] = Color.from_hsv(dark_h, dark_s, dark_v, seed.a)

    return palette


def alpha(color: str, opacity: float) -> Color:
    """将颜色转为指定透明度的 rgba。

    Args:
        color: 颜色（十六进制字符串）
        opacity: 透明度 (0.0-1.0)

    Returns:
        带指定透明度的 Color
    """
    c = Color.from_hex(color)
    return Color(c.r, c.g, c.b, int(round(opacity * 255)))


def mix(color1: str, color2: str, weight: float = 0.5) -> Color:
    """两色混合。

    Args:
        color1: 颜色 1
        color2: 颜色 2
        weight: color2 的比例 (0.0-1.0)

    Returns:
        混合后的 Color
    """
    c1 = Color.from_hex(color1)
    c2 = Color.from_hex(color2)
    return c1.mix(c2, weight)


def generate_neutral_palette(
    bg_base: str,
    text_base: str,
) -> "Dict[str, Color]":
    """从背景基色 + 文字基色生成中性色集。

    Args:
        bg_base: 背景基色（如 '#FFFFFF'）
        text_base: 文字基色（如 '#000000'）

    Returns:
        中性色字典
    """
    return {
        # 文字系列
        "text": alpha(text_base, 0.88),
        "text_secondary": alpha(text_base, 0.65),
        "text_tertiary": alpha(text_base, 0.45),
        "text_quaternary": alpha(text_base, 0.25),
        # 填充系列
        "fill": alpha(text_base, 0.15),
        "fill_secondary": alpha(text_base, 0.06),
        "fill_tertiary": alpha(text_base, 0.04),
        "fill_quaternary": alpha(text_base, 0.02),
        # 背景系列
        "bg_layout": mix(bg_base, text_base, 0.04),
        "bg_container": Color.from_hex(bg_base),
        "bg_elevated": Color.from_hex(bg_base),
        # 边框系列
        "border": mix(bg_base, text_base, 0.15),
        "border_secondary": mix(bg_base, text_base, 0.06),
    }
