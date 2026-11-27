"""文本测量缓存 + 正文字体缓存 Mixin

P0 性能优化：避免每帧重复创建 Font 实例，并通过 ``IGraphicsContext.measure_text``
实现精确文本宽度测量（带 LRU 简化缓存）。

从原 __init__.py 拆分而来。该 Mixin 假设宿主类（VirtualTable）已初始化以下属性：
  - self._text_measure_cache: LruCache[Tuple[str, int, str, int, bool, float], float]
  - self._measure_context: Optional[IGraphicsContext]
  - self._body_font_cache: Optional[Font]
  - self._ASCII_CHAR_W / self._CJK_CHAR_W: float  （估算用字符宽度常量）

文本测量结果按 (text, size, family, weight, italic, dpi) 缓存（VT16），
避免重复调用底层 measure_text，同时不跨字体/DPI 复用错误宽度。
"""

from typing import TYPE_CHECKING, Any, Optional

from .....core import Font
from .....platform.rendering import IGraphicsContext

if TYPE_CHECKING:
    from .._typing import VirtualTableHost


class ThemeCacheMixin:
    """文本测量 + 正文字体缓存 Mixin

    提供以下能力（均为 P0 性能优化）：
    1. _get_body_font(): 缓存正文字体 Font 实例
    2. _measure_text_precise(text, font): 优先用 context.measure_text，带 LRU 缓存
    3. _set_measure_context(ctx): render 阶段注入 context
    4. _invalidate_text_measure_cache() / _invalidate_theme_cache(): 缓存失效

    宿主类需保证上述属性已初始化（VirtualTable.__init__ 中已初始化）。
    """

    # 宿主属性类型声明（赋值推导会得到 Font / IGraphicsContext，需显式放宽为 Optional）
    _body_font_cache: Optional[Font]
    _measure_context: Optional[IGraphicsContext]

    def _get_body_font(self: "VirtualTableHost") -> Font:
        """获取正文字体（缓存实例，主题变更时通过 _invalidate_theme_cache 刷新）"""
        font = self._body_font_cache
        if font is None:
            from .....theme import theme_manager

            font = Font(size=theme_manager.current_theme.font_size_base)
            self._body_font_cache = font
        return font

    # ===== 精确文本测量 =====

    def _set_measure_context(self: "VirtualTableHost", context: IGraphicsContext):
        """注入渲染上下文用于精确文本测量（render 阶段调用）

        DPI 变化会让同一 (text, font) 的物理测量结果不同：检测到变化即清空
        测量缓存（VT16）。
        """
        dpi = float(getattr(context, "dpi_scale", 1.0))
        # getattr 兜底：最小宿主 / 老版本实例可能尚未初始化该字段
        if float(getattr(self, "_measure_dpi_scale", 1.0)) != dpi:
            self._measure_dpi_scale = dpi
            self._invalidate_text_measure_cache()
        self._measure_context = context

    def _measure_text_precise(self: "VirtualTableHost", text: str, font: Font) -> float:
        """精确测量文本宽度（优先用 context.measure_text，带缓存）

        render 阶段有 context 可用；layout/event 阶段无 context 时回退到估算。
        缓存使用 LRU 淘汰策略，避免超限时全量清空引起的缓存抖动。
        """
        if not text:
            return 0.0
        text = str(text)
        # VT16：字体族 / 字重 / 斜体 / DPI 都影响测量宽度，旧键只有 (text, size)
        # 会在切主题、粗体表头或改 DPI 后复用错误结果（影响截断与 AUTO 列宽）。
        cache_key = (
            text,
            font.size,
            font.family,
            font.weight,
            font.italic,
            float(getattr(self, "_measure_dpi_scale", 1.0)),
        )
        cached = self._text_measure_cache.get(cache_key)
        if cached is not None:
            return cached

        if self._measure_context is not None:
            try:
                w, _h = self._measure_context.measure_text(text, font)
                w = float(w)
                self._text_measure_cache.set(cache_key, w)
                return w
            except Exception:
                pass
        # 回退到估算
        return self._measure_text(text)

    # ===== 缓存失效 =====

    def _invalidate_text_measure_cache(self: Any):
        """清空文本测量缓存（字体/数据变更时调用）"""
        self._text_measure_cache.clear()

    def _invalidate_theme_cache(self: Any):
        """清空字体缓存（主题切换时调用）"""
        self._body_font_cache = None
