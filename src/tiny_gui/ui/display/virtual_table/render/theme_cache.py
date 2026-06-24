"""主题色缓存 + 精确文本测量缓存 Mixin

P0 性能优化：避免每帧重复 Color.from_hex 解析、to_rgb 转换、Font 实例创建，
以及通过 IGraphicsContext.measure_text 实现精确文本宽度测量（带 LRU 简化缓存）。

从原 __init__.py 拆分而来。该 Mixin 假设宿主类（VirtualTable）已初始化以下属性：
  - self._theme_color_cache: Dict[str, Color]
  - self._theme_rgb_cache: Dict[str, Tuple[int, int, int]]
  - self._text_measure_cache: Dict[Tuple[str, int], float]
  - self._measure_context: Optional[IGraphicsContext]
  - self._body_font_cache: Optional[Font]
  - self._ASCII_CHAR_W / self._CJK_CHAR_W: float  （估算用字符宽度常量）

参考 VTable 的 state/style 缓存机制：颜色与字体实例在主题不变时复用，
文本测量结果按 (text, font_size) 缓存，避免重复调用底层 measure_text。
"""

from typing import Dict, Optional, Tuple

from .....core import Color, Font
from .....platform.rendering import IGraphicsContext


class ThemeCacheMixin:
    """主题色 + 文本测量缓存 Mixin

    提供以下能力（均为 P0 性能优化）：
    1. _theme_color(hex): 缓存 Color.from_hex 结果
    2. _theme_rgb(hex): 缓存 Color.from_hex().to_rgb() 结果
    3. _theme_color_alpha(hex, alpha): 基于缓存 RGB 构造带 alpha 的 Color
    4. _get_body_font(): 缓存正文字体 Font 实例
    5. _measure_text_precise(text, font): 优先用 context.measure_text，带 LRU 缓存
    6. _set_measure_context(ctx): render 阶段注入 context
    7. _invalidate_text_measure_cache() / _invalidate_theme_cache(): 缓存失效

    宿主类需保证上述属性已初始化（VirtualTable.__init__ 中已初始化）。
    """

    # ===== 主题色缓存 =====

    def _theme_color(self, hex_key: str) -> Color:
        """获取主题色 Color 实例（带缓存，避免每帧 from_hex 解析）"""
        c = self._theme_color_cache.get(hex_key)
        if c is None:
            c = Color.from_hex(hex_key)
            self._theme_color_cache[hex_key] = c
        return c

    def _theme_rgb(self, hex_key: str) -> Tuple[int, int, int]:
        """获取主题色 RGB tuple（带缓存，避免每帧 to_rgb 转换）"""
        rgb = self._theme_rgb_cache.get(hex_key)
        if rgb is None:
            rgb = Color.from_hex(hex_key).to_rgb()
            self._theme_rgb_cache[hex_key] = rgb
        return rgb

    def _theme_color_alpha(self, hex_key: str, alpha: int) -> Color:
        """获取带 alpha 的主题色（缓存基础色，仅 alpha 实时计算）"""
        r, g, b = self._theme_rgb(hex_key)
        return Color(r, g, b, alpha)

    def _get_body_font(self) -> Font:
        """获取正文字体（缓存实例，主题变更时通过 _invalidate_theme_cache 刷新）"""
        if self._body_font_cache is None:
            from .....theme import DesignTokens

            self._body_font_cache = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
        return self._body_font_cache

    # ===== 精确文本测量 =====

    def _set_measure_context(self, context: IGraphicsContext):
        """注入渲染上下文用于精确文本测量（render 阶段调用）"""
        self._measure_context = context

    def _measure_text_precise(self, text: str, font: Font) -> float:
        """精确测量文本宽度（优先用 context.measure_text，带缓存）

        render 阶段有 context 可用；layout/event 阶段无 context 时回退到估算。
        """
        if not text:
            return 0.0
        text = str(text)
        cache_key = (text, font.size)
        cached = self._text_measure_cache.get(cache_key)
        if cached is not None:
            return cached

        if self._measure_context is not None:
            try:
                w, _h = self._measure_context.measure_text(text, font)
                w = float(w)
                # 缓存上限保护：避免无限增长（LRU 简化版，超过阈值清空）
                if len(self._text_measure_cache) > 2000:
                    self._text_measure_cache.clear()
                self._text_measure_cache[cache_key] = w
                return w
            except Exception:
                pass
        # 回退到估算
        return self._measure_text(text)

    # ===== 缓存失效 =====

    def _invalidate_text_measure_cache(self):
        """清空文本测量缓存（字体/数据变更时调用）"""
        self._text_measure_cache.clear()

    def _invalidate_theme_cache(self):
        """清空主题色缓存（主题切换时调用）"""
        self._theme_color_cache.clear()
        self._theme_rgb_cache.clear()
        self._body_font_cache = None
