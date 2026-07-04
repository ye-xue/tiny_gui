"""
图形基础类型 - 平台无关的纯值类型

定义框架统一的图形资源类型：Rect、Color、Font。
这些类型只描述"是什么"，不涉及"怎么画"，因此位于核心层，
供 theme、platform、ui 等所有上层模块共享使用。

依赖方向：
    core/graphics.py  ← 最底层，无外部依赖
        ↑
    theme/  platform/  ui/  ← 上层模块从此处导入值类型

历史：本模块从 platform/rendering.py 拆分而来，以消除核心层
（如 core/animation.py 的 ColorTween）对 platform 层的反向依赖。
platform/rendering.py 仍会 re-export 这些类型以保持向后兼容。
"""

from typing import Dict, Tuple, final

# ==================== Color 解析缓存 ====================
# 缓存 hex 字符串 → Color 的映射，避免每帧重复解析相同的主题色。
# Color 是不可变值对象（lighten/darken/with_alpha 都返回新实例），
# 因此缓存共享是安全的。
_hex_color_cache: Dict[str, "Color"] = {}


@final
class Rect:
    """矩形区域（支持浮点数）

    注意：组件计算时可能产生浮点数坐标，
    具体实现层负责转换为平台所需的整数类型。
    """

    __final__ = True

    __slots__ = ("x", "y", "width", "height", "_right", "_bottom")

    def __init__(self, x: float, y: float, width: float, height: float):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self._right = x + width
        self._bottom = y + height

    def __eq__(self, other):
        if not isinstance(other, Rect):
            return NotImplemented
        return self.x == other.x and self.y == other.y and self.width == other.width and self.height == other.height

    @property
    def left(self) -> float:
        return self.x

    @property
    def top(self) -> float:
        return self.y

    @property
    def right(self) -> float:
        return self._right

    @property
    def bottom(self) -> float:
        return self._bottom


@final
class Color:
    """颜色

    框架颜色 API 的唯一权威定义。承担所有颜色解析与转换职责：
    DesignTokens 只定义颜色值（十六进制字符串），转换由本类统一处理。

    支持的输入格式（from_hex）：
      - '#RGB'           （缩写，如 '#fff' → '#ffffff'）
      - '#RRGGBB'        （标准十六进制，如 '#409EFF'）
      - '#RRGGBBAA'      （含 alpha，如 '#409EFF80'）
      - 'rgb(r,g,b)'     （CSS rgb 函数）
      - 'rgba(r,g,b,a)'  （CSS rgba 函数，a 为 0-255）
      - 任意 'rgb'/'rgba' 元组
    """

    __final__ = True

    __slots__ = ("r", "g", "b", "a", "_rgb")

    def __init__(self, r: int, g: int, b: int, a: int = 255):
        self.r = r  # 0-255
        self.g = g  # 0-255
        self.b = b  # 0-255
        self.a = a  # 透明度 0-255
        self._rgb: "Tuple[int, int, int] | None" = None

    def __eq__(self, other):
        if not isinstance(other, Color):
            return NotImplemented
        return self.r == other.r and self.g == other.g and self.b == other.b and self.a == other.a

    def __hash__(self):
        return hash((self.r, self.g, self.b, self.a))

    def __repr__(self):
        return f"Color(r={self.r}, g={self.g}, b={self.b}, a={self.a})"

    @classmethod
    def from_rgb(cls, r: int, g: int, b: int) -> "Color":
        return cls(r, g, b, 255)

    @classmethod
    def from_rgba(cls, r: int, g: int, b: int, a: int = 255) -> "Color":
        return cls(r, g, b, a)

    @classmethod
    def from_hex(cls, hex: str) -> "Color":
        """从字符串解析颜色。

        支持 '#RGB'/'#RRGGBB'/'#RRGGBBAA' 十六进制，以及 'rgb()'/'rgba()' CSS 函数。
        也接受 Color（原样返回）和 3/4 元组。

        字符串输入的结果会被缓存：相同 hex 字符串返回同一个 Color 实例，
        避免每帧重复解析相同的主题色。Color 是不可变值对象，缓存共享安全。
        """
        if isinstance(hex, Color):
            return hex
        if isinstance(hex, (tuple, list)):
            if len(hex) == 3:
                return cls(int(hex[0]), int(hex[1]), int(hex[2]), 255)
            if len(hex) == 4:
                return cls(int(hex[0]), int(hex[1]), int(hex[2]), int(hex[3]))
            raise ValueError(f"Unsupported color tuple length: {hex}")
        # 仅字符串才是合法的颜色文本格式；拒绝 int/float 等非字符串输入，
        # 避免把任意数字静默转成颜色（掩盖调用方错误）。
        if not isinstance(hex, str):
            raise ValueError(f"Unsupported color format: {hex!r}")

        # 查询缓存（字符串 key）
        cached = _hex_color_cache.get(hex)
        if cached is not None:
            return cached

        s = hex.strip()

        # rgb(r,g,b) / rgba(r,g,b,a)
        low = s.lower()

        def _parse_alpha(p):
            """解析 rgba 的 alpha 通道：int 直接返回；float（0.0-1.0）按比例转 0-255。"""
            f = float(p)
            if f <= 1.0 and "." in p:
                return int(round(f * 255))
            return int(f)

        if low.startswith("rgb(") and s.endswith(")"):
            inner = s[4:-1]
            parts = [p.strip() for p in inner.split(",")]
            if len(parts) == 3:
                result = cls(int(parts[0]), int(parts[1]), int(parts[2]), 255)
            elif len(parts) == 4:
                result = cls(int(parts[0]), int(parts[1]), int(parts[2]), _parse_alpha(parts[3]))
            else:
                raise ValueError(f"Invalid rgb() color: {hex}")
            _hex_color_cache[hex] = result
            return result
        if low.startswith("rgba(") and s.endswith(")"):
            inner = s[5:-1]
            parts = [p.strip() for p in inner.split(",")]
            if len(parts) != 4:
                raise ValueError(f"Invalid rgba() color: {hex}")
            result = cls(int(parts[0]), int(parts[1]), int(parts[2]), _parse_alpha(parts[3]))
            _hex_color_cache[hex] = result
            return result

        # 十六进制：可选 '#' 前缀，支持 3/6/8 位
        h = s.lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) == 6:
            result = cls(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)
        elif len(h) == 8:
            result = cls(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))
        else:
            raise ValueError(f"Unsupported color format: {hex}")
        _hex_color_cache[hex] = result
        return result

    @classmethod
    def from_tuple(cls, rgb: Tuple[int, int, int]) -> "Color":
        return cls(rgb[0], rgb[1], rgb[2], 255)

    def to_tuple(self) -> Tuple[int, int, int]:
        """返回 RGB 元组（不含 alpha）。结果缓存在实例上。"""
        rgb = self._rgb
        if rgb is None:
            rgb = (self.r, self.g, self.b)
            self._rgb = rgb
        return rgb

    def to_rgb(self) -> Tuple[int, int, int]:
        """返回 RGB 元组（不含 alpha）。与 to_tuple 等价，语义更清晰。结果缓存在实例上。"""
        rgb = self._rgb
        if rgb is None:
            rgb = (self.r, self.g, self.b)
            self._rgb = rgb
        return rgb

    def to_hex(self) -> str:
        """返回 '#RRGGBB' 十六进制字符串（忽略 alpha）。"""
        return f"#{self.r:02x}{self.g:02x}{self.b:02x}"

    def with_alpha(self, a: int) -> "Color":
        """返回一个修改了 alpha 的新 Color（不可变风格）。"""
        return Color(self.r, self.g, self.b, a)

    def lighten(self, factor: float) -> "Color":
        """返回变亮版本（factor > 1）。各通道乘以 factor，clamp 到 255。"""
        return Color(
            min(int(self.r * factor), 255),
            min(int(self.g * factor), 255),
            min(int(self.b * factor), 255),
            self.a,
        )

    def darken(self, factor: float) -> "Color":
        """返回变暗版本（0 < factor < 1）。各通道乘以 factor。"""
        return Color(
            int(self.r * factor),
            int(self.g * factor),
            int(self.b * factor),
            self.a,
        )


def clear_color_cache() -> None:
    """清空 Color.from_hex 的全局缓存。

    主要供测试使用：测试中可能修改了 DesignTokens 的颜色值，
    调用此函数可确保后续 from_hex 调用重新解析。
    """
    _hex_color_cache.clear()


# 默认字体回退链：中文字体 → Emoji 字体 → 符号字体 → 通用字体
DEFAULT_FALLBACK_FAMILIES = (
    "Microsoft YaHei",
    "Segoe UI Emoji",
    "Segoe UI Symbol",
    "Arial",
)


@final
class Font:
    """字体"""

    __final__ = True

    __slots__ = ("family", "size", "weight", "italic", "underline", "strikeout", "fallback_families")

    def __init__(
        self,
        family: str = "Microsoft YaHei",
        size: int = 14,
        weight: int = 400,
        italic: bool = False,
        underline: bool = False,
        strikeout: bool = False,
        fallback_families: tuple = (),
    ):
        self.family = family
        self.size = size
        self.weight = weight  # 400=normal, 700=bold
        self.italic = italic
        self.underline = underline
        self.strikeout = strikeout
        self.fallback_families = fallback_families  # 字体回退链，为空时使用默认回退链

    def __eq__(self, other):
        if not isinstance(other, Font):
            return NotImplemented
        return (
            self.family == other.family
            and self.size == other.size
            and self.weight == other.weight
            and self.italic == other.italic
            and self.underline == other.underline
            and self.strikeout == other.strikeout
            and self.fallback_families == other.fallback_families
        )

    def __hash__(self):
        return hash(
            (self.family, self.size, self.weight, self.italic, self.underline, self.strikeout, self.fallback_families)
        )


__all__ = ["Rect", "Color", "Font", "DEFAULT_FALLBACK_FAMILIES"]
