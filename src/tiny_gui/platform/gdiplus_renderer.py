"""
Windows GDI+ 渲染器实现
利用 GDI+ 的硬件加速、抗锯齿和透明度特性提升绘制效率

GDI+ 优势：
- 原生支持 Alpha 混合（透明度）
- 硬件加速（部分操作）
- 高质量抗锯齿
- 渐变填充
- 图像变换（旋转、缩放等）
"""
import ctypes
import time
import logging
from typing import Optional, Tuple
from ctypes import wintypes, windll, byref, Structure, c_float, c_int, c_uint, c_void_p

logger = logging.getLogger('tiny_gui')

from ..libs.lru_cache import LruCache
from .rendering import (
    IRenderer, IGraphicsContext, Path,
    Rect, Color, Font, DEFAULT_FALLBACK_FAMILIES
)


# ==================== Windows结构体定义 ====================

class PAINTSTRUCT(Structure):
    """绘制结构"""
    _fields_ = [
        ('hdc', wintypes.HDC),
        ('fErase', wintypes.BOOL),
        ('rcPaint', wintypes.RECT),
        ('fRestore', wintypes.BOOL),
        ('fIncUpdate', wintypes.BOOL),
        ('rgbReserved', wintypes.BYTE * 32),
    ]


# ==================== Windows DLL加载 ====================

user32 = windll.user32
gdi32 = windll.gdi32

# 加载 GDI+ DLL
try:
    gdiplus = windll.gdiplus
    GDIPLUS_AVAILABLE = True
except Exception:
    GDIPLUS_AVAILABLE = False
    logger.warning("GDI+ not available, falling back to GDI")


# ==================== 颜色结构体 ====================

class GdiplusStartupInput(Structure):
    """GDI+ 初始化输入结构"""
    _fields_ = [
        ('GdiplusVersion', c_int),
        ('DebugEventCallback', c_void_p),
        ('SuppressBackgroundThread', c_int),
        ('SuppressExternalCodecs', c_int),
    ]


class GpGraphics(c_void_p):
    """GDI+ Graphics 对象"""
    pass


class GpPen(c_void_p):
    """GDI+ Pen 对象"""
    pass


class GpBrush(c_void_p):
    """GDI+ Brush 基类"""
    pass


class GpSolidFill(c_void_p):
    """GDI+ SolidBrush 对象"""
    pass


class GpFont(c_void_p):
    """GDI+ Font 对象"""
    pass


class GpFontFamily(c_void_p):
    """GDI+ FontFamily 对象"""
    pass


class GpStringFormat(c_void_p):
    """GDI+ StringFormat 对象"""
    pass


class ARGB(c_int):
    """GDI+ ARGB 颜色类型"""
    pass


class PointF(Structure):
    """GDI+ 浮点坐标"""
    _fields_ = [
        ('X', c_float),
        ('Y', c_float),
    ]


class RectF(Structure):
    """GDI+ 浮点矩形"""
    _fields_ = [
        ('X', c_float),
        ('Y', c_float),
        ('Width', c_float),
        ('Height', c_float),
    ]


# GDI+ 状态码
class Status(c_int):
    Ok = 0
    GenericError = 1
    InvalidParameter = 2
    OutOfMemory = 3
    ObjectBusy = 4
    InsufficientBuffer = 5
    NotImplemented = 6
    Win32Error = 7
    WrongState = 8
    Aborted = 9
    FileNotFound = 10
    ValueOverflow = 11
    AccessDenied = 12
    UnknownImageFormat = 13
    FontFamilyNotFound = 14
    FontStyleNotFound = 15
    NotTrueTypeFont = 16
    UnsupportedGdiplusVersion = 17
    GdiplusNotInitialized = 18
    PropertyNotFound = 19
    PropertyNotSupported = 20


# GDI+ 平滑模式
class SmoothingMode(c_int):
    Invalid = -1
    Default = 0
    HighSpeed = 1
    HighQuality = 2
    None_ = 3
    AntiAlias = 4
    AntiAlias8x4 = 5
    AntiAlias8x8 = 6


# GDI+ 文本提示质量
class TextRenderingHint(c_int):
    SystemDefault = 0
    SingleBitPerPixelGridFit = 1
    SingleBitPerPixel = 2
    AntiAliasGridFit = 3
    AntiAlias = 4
    ClearTypeGridFit = 5


# GDI+ 字符串格式标志
class StringFormatFlags(c_int):
    DirectionRightToLeft = 0x00000001
    DirectionVertical = 0x00000002
    NoFitBlackBox = 0x00000004
    DisplayFormatControl = 0x00000020
    NoFontFallback = 0x00000400
    MeasureTrailingSpaces = 0x00000800
    NoWrap = 0x00001000
    LineLimit = 0x00002000
    NoClip = 0x00004000
    NoClip = 0x00004000


# GDI+ 字符串对齐方式
class StringAlignment(c_int):
    Near = 0
    Center = 1
    Far = 2


# GDI+ 线条端点样式
class LineCap(c_int):
    Flat = 0
    Square = 1
    Round = 2
    Triangle = 3


# GDI+ 线条连接样式
class LineJoin(c_int):
    Miter = 0
    Bevel = 1
    Round = 2
    MiterClipped = 3


# GDI+ 单位
UnitPixel = 2


# ==================== GDI+ 渐变和变换相关 ====================

class GpLinearGradientBrush(c_void_p):
    """GDI+ 线性渐变画刷"""
    pass


class GpPathGradientBrush(c_void_p):
    """GDI+ 路径渐变画刷（径向渐变）"""
    pass


class LinearGradientMode(c_int):
    """线性渐变模式"""
    Horizontal = 0
    Vertical = 1
    ForwardDiagonal = 2
    BackwardDiagonal = 3


class GpMatrix(c_void_p):
    """GDI+ 变换矩阵"""
    pass


class GpImageAttributes(c_void_p):
    """GDI+ 图像属性（用于透明度等）"""
    pass


class ColorMatrixType(c_int):
    """颜色矩阵类型"""
    Default = 0
    AltGray = 1
    AltBlue = 2
    AltGreen = 3
    AltRed = 4
    AltGrayAndAltBlue = 5
    AltGrayAndAltGreen = 6
    AltGrayAndAltRed = 7
    AltBlueAndAltGreen = 8
    AltBlueAndAltRed = 9
    AltGreenAndAltRed = 10
    AltGrayAndAltBlueAndAltGreen = 11
    AltGrayAndAltBlueAndAltRed = 12
    AltGrayAndAltGreenAndAltRed = 13
    AltBlueAndAltGreenAndAltRed = 14
    AltGrayAndAltBlueAndAltGreenAndAltRed = 15
    HighContrastGray = 16
    HighContrastBlue = 17
    HighContrastGreen = 18
    HighContrastRed = 19
    Invert = 20


class WrapMode(c_int):
    """环绕模式"""
    Tile = 0
    Clamp = 1
    Mirror = 2
    Clamp0 = 3


class CompositingMode(c_int):
    """合成模式"""
    SourceOver = 0  # Alpha 混合（默认）
    SourceCopy = 1  # 覆盖（无混合）


class BlurEffect(c_void_p):
    """GDI+ 模糊效果对象"""
    pass


class EffectParameter(c_int):
    """效果参数类型"""
    BlurRadius = 0
    BlurExpandEdge = 1


# ==================== GDI+ GraphicsPath 相关 ====================

class GpPath(c_void_p):
    """GDI+ GraphicsPath 对象"""
    pass


class FillMode(c_int):
    Alternate = 0
    Winding = 1


# ==================== GDI+ 全局状态管理 ====================

_gdiplus_token = None
_gdiplus_initialized = False


def initialize_gdiplus():
    """初始化 GDI+"""
    global _gdiplus_token, _gdiplus_initialized
    
    if _gdiplus_initialized:
        return True
    
    if not GDIPLUS_AVAILABLE:
        return False
    
    startup_input = GdiplusStartupInput()
    startup_input.GdiplusVersion = 1
    startup_input.DebugEventCallback = None
    startup_input.SuppressBackgroundThread = 0
    startup_input.SuppressExternalCodecs = 0
    
    token = c_int(0)
    status = gdiplus.GdiplusStartup(byref(token), byref(startup_input), None)
    
    if status == Status.Ok:
        _gdiplus_token = token.value
        _gdiplus_initialized = True
        return True
    else:
        logger.error("[GDI+] Failed to initialize: status=%s", status)
        return False


def shutdown_gdiplus():
    """关闭 GDI+"""
    global _gdiplus_token, _gdiplus_initialized
    
    if _gdiplus_initialized and _gdiplus_token is not None:
        gdiplus.GdiplusShutdown(_gdiplus_token)
        _gdiplus_token = None
        _gdiplus_initialized = False


# ==================== 字体回退 (Font Fallback) ====================

# 字形缓存: { (family, weight, italic, char): True/False }
_glyph_cache = {}
# 字体创建缓存: { (family, weight, italic, charset): hfont }
_fallback_hfont_cache = {}

# 屏幕 DC 用于字形检测（懒初始化）
_screen_dc_for_glyph = None


def _get_screen_dc():
    """获取屏幕 DC 用于字形检测"""
    global _screen_dc_for_glyph
    if _screen_dc_for_glyph is None:
        _screen_dc_for_glyph = user32.GetDC(0)
    return _screen_dc_for_glyph


def _create_check_hfont(family: str, weight: int, italic: bool) -> int:
    """创建用于字形检测的临时 HFONT"""
    key = (family, weight, italic, 134)  # DEFAULT_CHARSET
    existing = _fallback_hfont_cache.get(key)
    if existing is not None:
        return existing

    w = weight if weight >= 100 else 400
    it = 1 if italic else 0
    font_size = -12  # 固定大小用于检测

    hfont = gdi32.CreateFontW(font_size, 0, 0, 0, w, it, 0, 0, 134, 0, 0, 0, 0, family)
    if not hfont:
        hfont = gdi32.CreateFontW(font_size, 0, 0, 0, w, it, 0, 0, 0, 0, 0, 0, 0, family)
    if hfont:
        _fallback_hfont_cache[key] = hfont
    return hfont or 0


def _font_has_glyph(family: str, char: str, weight: int = 400, italic: bool = False) -> bool:
    """检查指定字体是否包含某个字符的字形"""
    if not char or not family:
        return False

    cache_key = (family, weight, italic, char)
    cached = _glyph_cache.get(cache_key)
    if cached is not None:
        return cached

    hfont = _create_check_hfont(family, weight, italic)
    if not hfont:
        _glyph_cache[cache_key] = False
        return False

    screen_dc = _get_screen_dc()
    gdi32.SaveDC(c_void_p(screen_dc))
    try:
        gdi32.SelectObject(c_void_p(screen_dc), c_void_p(hfont))

        # GetGlyphIndicesW: 返回 0xFFFF 表示缺少字形
        # GGI_MARK_NONEXISTING_GLYPHS = 0x0001 确保缺少字形时返回 0xFFFF
        glyph_index = ctypes.c_uint()
        result = gdi32.GetGlyphIndicesW(
            c_void_p(screen_dc),
            ctypes.c_wchar_p(char),
            1,
            ctypes.byref(glyph_index),
            0x0001  # GGI_MARK_NONEXISTING_GLYPHS
        )
        if result == 0xFFFFFFFF:  # GDI_ERROR
            has_glyph = False
        else:
            has_glyph = (glyph_index.value != 0xFFFF)

        _glyph_cache[cache_key] = has_glyph
        return has_glyph
    finally:
        gdi32.RestoreDC(c_void_p(screen_dc), -1)


def _get_fallback_chain(font: Font) -> tuple:
    """获取字体回退链"""
    if font.fallback_families:
        return tuple(font.fallback_families)
    return DEFAULT_FALLBACK_FAMILIES


def _split_text_by_font(text: str, font: Font) -> list:
    """按字体将文本拆分为 (family, segment) 列表
    
    如果主要字体可以渲染某个字符，则使用主要字体；
    否则尝试回退字体链中的字体。
    """
    if not text:
        return []

    primary_family = font.family
    fallback_chain = _get_fallback_chain(font)
    weight = font.weight
    italic = font.italic

    segments = []
    current_family = primary_family
    current_segment = ""

    for char in text:
        # 检查当前字体是否有此字符的字形
        if _font_has_glyph(current_family, char, weight, italic):
            current_segment += char
            continue

        # 当前字体没有字形，保存当前段，尝试回退
        if current_segment:
            segments.append((current_family, current_segment))
            current_segment = ""

        # 先在回退链中查找
        found = False
        for fb_family in fallback_chain:
            if _font_has_glyph(fb_family, char, weight, italic):
                current_family = fb_family
                current_segment = char
                found = True
                break

        if not found:
            # 回退到主字体（显示为方框也比不显示好）
            current_family = primary_family
            current_segment = char

    if current_segment:
        segments.append((current_family, current_segment))

    return segments


def _cleanup_glyph_cache():
    """清理字形缓存（可选，在 shutdown 时调用）"""
    global _glyph_cache, _fallback_hfont_cache, _screen_dc_for_glyph
    _glyph_cache.clear()
    for hfont in _fallback_hfont_cache.values():
        if hfont:
            gdi32.DeleteObject(c_void_p(hfont))
    _fallback_hfont_cache.clear()
    if _screen_dc_for_glyph is not None:
        user32.ReleaseDC(0, _screen_dc_for_glyph)
        _screen_dc_for_glyph = None


# ==================== GDI+ GraphicsContext 实现 ====================

class GDIPlusGraphicsContext(IGraphicsContext):
    """GDI+ 图形上下文实现
    
    架构说明（Flutter风格）：
    - 组件的 x, y, width, height 存储的是逻辑像素
    - 绘制参数（font_size, border_width, radius等）也是逻辑像素
    - 渲染层统一将所有值转换为物理像素
    """

    def __init__(self, hdc, dpi_scale: float = 1.0, window_handle=None, width=0, height=0):
        if not GDIPLUS_AVAILABLE:
            raise RuntimeError("GDI+ is not available")
        
        self.hdc = hdc
        self.dpi_scale = dpi_scale
        self.window_handle = window_handle
        self.width = width
        self.height = height
        
        # 创建 GDI+ Graphics 对象
        self.graphics = GpGraphics()
        status = gdiplus.GdipCreateFromHDC(hdc, byref(self.graphics))
        if status != Status.Ok:
            raise RuntimeError(f"Failed to create GDI+ Graphics: {status}")
        
        # 设置高质量渲染
        gdiplus.GdipSetSmoothingMode(self.graphics, SmoothingMode.AntiAlias)
        gdiplus.GdipSetTextRenderingHint(self.graphics, TextRenderingHint.AntiAliasGridFit)
        
        # 缓存对象（LRU，超出上限时自动淘汰最久未使用的条目）
        self._cached_fonts = LruCache(max_size=64,
            on_evict=lambda v: (gdiplus.GdipDeleteFont(v[0]), gdiplus.GdipDeleteFontFamily(v[1])))
        self._cached_hfonts = LruCache(max_size=64,
            on_evict=lambda v: gdi32.DeleteObject(c_void_p(v)))
        self._cached_brushes = LruCache(max_size=64,
            on_evict=lambda v: gdiplus.GdipDeleteBrush(v))
        self._cached_pens = LruCache(max_size=64,
            on_evict=lambda v: gdiplus.GdipDeletePen(v))
        
        # ✅ 全局透明度（0.0-1.0）
        self._global_opacity = 1.0
        
        # 裁剪区域栈
        self._clip_stack = []
        
        # ✅ 绘图状态栈（用于 save/restore）
        self._state_stack = []
        self._opacity_stack = []

    def _scale(self, value: float) -> float:
        """将逻辑像素转换为物理像素（GDI+ 使用浮点数）"""
        return value * self.dpi_scale

    def _to_gdiplus_rect(self, rect) -> RectF:
        """将逻辑像素的Rect转换为GDI+的RectF"""
        return RectF(
            self._scale(rect.x),
            self._scale(rect.y),
            self._scale(rect.width),
            self._scale(rect.height)
        )

    def _color_to_argb(self, color: Color) -> ARGB:
        """将Color转换为GDI+ ARGB格式，应用全局透明度"""
        # ✅ 应用全局透明度
        effective_alpha = int(color.a * self._global_opacity)
        
        # GDI+ ARGB: AARRGGBB
        return ARGB((effective_alpha << 24) | (color.r << 16) | (color.g << 8) | color.b)
    
    def _color_to_rgb(self, color: Color) -> int:
        """将Color转换为GDI RGB格式（0x00BBGGRR）"""
        # GDI RGB: 0x00BBGGRR
        return (color.b << 16) | (color.g << 8) | color.r

    def _get_cached_brush(self, color: Color) -> GpSolidFill:
        """获取或创建缓存的画刷"""
        effective_alpha = int(color.a * self._global_opacity)
        key = (color.r, color.g, color.b, effective_alpha)
        existing = self._cached_brushes.get(key)
        if existing is not None:
            return existing
        argb = self._color_to_argb(color)
        brush = GpSolidFill()
        status = gdiplus.GdipCreateSolidFill(argb, byref(brush))
        if status != Status.Ok:
            raise RuntimeError(f"Failed to create brush: {status}")
        self._cached_brushes[key] = brush
        return brush

    @staticmethod
    def _linecap_to_gdi(linecap: str):
        mapping = {"round": LineCap.Round, "flat": LineCap.Flat, "square": LineCap.Square}
        return mapping.get(linecap, LineCap.Round)

    @staticmethod
    def _linejoin_to_gdi(linejoin: str):
        mapping = {"round": LineJoin.Round, "miter": LineJoin.Miter, "bevel": LineJoin.Bevel}
        return mapping.get(linejoin, LineJoin.Round)

    def _get_cached_pen(self, color: Color, width: float,
                        linecap: str = "round", linejoin: str = "round") -> GpPen:
        """获取或创建缓存的画笔"""
        effective_alpha = int(color.a * self._global_opacity)
        key = (color.r, color.g, color.b, effective_alpha, width, linecap, linejoin, self.dpi_scale)
        existing = self._cached_pens.get(key)
        if existing is not None:
            return existing
        argb = self._color_to_argb(color)
        pen = GpPen()
        status = gdiplus.GdipCreatePen1(argb, c_float(self._scale(width)), UnitPixel, byref(pen))
        if status != Status.Ok:
            raise RuntimeError(f"Failed to create pen: {status}")

        gdi_cap = self._linecap_to_gdi(linecap)
        gdiplus.GdipSetPenStartCap(pen, gdi_cap)
        gdiplus.GdipSetPenEndCap(pen, gdi_cap)
        gdi_join = self._linejoin_to_gdi(linejoin)
        gdiplus.GdipSetPenLineJoin(pen, gdi_join)

        self._cached_pens[key] = pen
        return pen

    def _get_cached_font(self, font: Font) -> GpFont:
        """获取或创建缓存的字体"""
        key = (font.family, font.size, font.weight, font.italic, self.dpi_scale)
        existing = self._cached_fonts.get(key)
        if existing is not None:
            return existing[0]
        
        family_name = font.family
        font_family = GpFontFamily()
        status = gdiplus.GdipCreateFontFamilyFromName(
            family_name, None, byref(font_family)
        )
        if status != Status.Ok:
            status = gdiplus.GdipGetGenericFontFamilySansSerif(byref(font_family))
            if status != Status.Ok:
                raise RuntimeError(f"Failed to create font family: {status}")
        
        font_style = 0
        if font.weight >= 700:
            font_style |= 1
        if font.italic:
            font_style |= 2
        if font.underline:
            font_style |= 4
        if font.strikeout:
            font_style |= 8
        
        gdi_font = GpFont()
        scaled_size = c_float(self._scale(font.size))
        status = gdiplus.GdipCreateFont(
            font_family, scaled_size, font_style, UnitPixel, byref(gdi_font)
        )
        if status != Status.Ok:
            raise RuntimeError(f"Failed to create font: {status}")
        
        self._cached_fonts[key] = (gdi_font, font_family)
        return gdi_font
    
    def _get_cached_hfont(self, font: Font, dpi_scale: float) -> wintypes.HFONT:
        """获取或创建缓存的 GDI HFONT（用于精确文本测量和绘制）"""
        key = (font.family, font.size, font.weight, font.italic, dpi_scale)
        existing = self._cached_hfonts.get(key)
        if existing is not None:
            return existing
        
        weight = font.weight if font.weight >= 100 else 400
        italic = 1 if font.italic else 0
        font_size = -round(font.size * dpi_scale)
        
        hfont = gdi32.CreateFontW(
            font_size, 0, 0, 0, weight, italic, 0, 0, 134, 0, 0, 0, 0, font.family
        )
        
        if not hfont:
            hfont = gdi32.CreateFontW(
                font_size, 0, 0, 0, weight, italic, 0, 0, 0, 0, 0, 0, 0, font.family
            )
        
        if not hfont:
            raise RuntimeError(f"Failed to create GDI font: {font.family}")
        
        self._cached_hfonts[key] = hfont
        return hfont

    def clear(self, color: Color):
        """清空画布"""
        argb = self._color_to_argb(color)
        gdiplus.GdipGraphicsClear(self.graphics, argb)

    def draw_rectangle(self, rect: Rect, fill_color: Optional[Color] = None,
                      border_color: Optional[Color] = None, border_width: float = 1.0,
                      radius: float = 0.0):
        """绘制矩形（支持圆角）
        
        Args:
            rect: 矩形区域（**逻辑像素**，渲染层会自动转换为物理像素）
        """
        gdi_rect = self._to_gdiplus_rect(rect)
        
        if radius > 0:
            # 使用 GraphicsPath 绘制圆角矩形
            scaled_radius = self._scale(radius)
            path = GpPath()
            status = gdiplus.GdipCreatePath(FillMode.Alternate, byref(path))
            if status != Status.Ok:
                raise RuntimeError(f"Failed to create path: {status}")
            
            # 手动添加圆角矩形路径（弧线和直线）
            x = gdi_rect.X
            y = gdi_rect.Y
            w = gdi_rect.Width
            h = gdi_rect.Height
            r = min(scaled_radius, w / 2, h / 2)  # 限制半径
            
            # 起点：左上角圆弧的起点
            gdiplus.GdipStartPathFigure(path)
            
            # 上边直线（从左上圆弧终点到右上圆弧起点）
            gdiplus.GdipAddPathLine(path, 
                                   c_float(x + r), c_float(y),
                                   c_float(x + w - r), c_float(y))
            
            # 右上角圆弧
            gdiplus.GdipAddPathArc(path,
                                  c_float(x + w - 2 * r), c_float(y),
                                  c_float(2 * r), c_float(2 * r),
                                  c_float(270), c_float(90))
            
            # 右边直线
            gdiplus.GdipAddPathLine(path,
                                   c_float(x + w), c_float(y + r),
                                   c_float(x + w), c_float(y + h - r))
            
            # 右下角圆弧
            gdiplus.GdipAddPathArc(path,
                                  c_float(x + w - 2 * r), c_float(y + h - 2 * r),
                                  c_float(2 * r), c_float(2 * r),
                                  c_float(0), c_float(90))
            
            # 下边直线
            gdiplus.GdipAddPathLine(path,
                                   c_float(x + w - r), c_float(y + h),
                                   c_float(x + r), c_float(y + h))
            
            # 左下角圆弧
            gdiplus.GdipAddPathArc(path,
                                  c_float(x), c_float(y + h - 2 * r),
                                  c_float(2 * r), c_float(2 * r),
                                  c_float(90), c_float(90))
            
            # 左边直线
            gdiplus.GdipAddPathLine(path,
                                   c_float(x), c_float(y + h - r),
                                   c_float(x), c_float(y + r))
            
            # 左上角圆弧
            gdiplus.GdipAddPathArc(path,
                                  c_float(x), c_float(y),
                                  c_float(2 * r), c_float(2 * r),
                                  c_float(180), c_float(90))
            
            gdiplus.GdipClosePathFigure(path)
            
            # 填充
            if fill_color:
                brush = self._get_cached_brush(fill_color)
                gdiplus.GdipFillPath(self.graphics, brush, path)
            
            # 描边
            if border_color:
                pen = self._get_cached_pen(border_color, border_width)
                gdiplus.GdipDrawPath(self.graphics, pen, path)
            
            # 清理路径
            gdiplus.GdipDeletePath(path)
        else:
            # 绘制直角矩形
            if fill_color:
                brush = self._get_cached_brush(fill_color)
                gdiplus.GdipFillRectangle(self.graphics, brush,
                                         c_float(gdi_rect.X), c_float(gdi_rect.Y),
                                         c_float(gdi_rect.Width), c_float(gdi_rect.Height))
            
            if border_color:
                pen = self._get_cached_pen(border_color, border_width)
                gdiplus.GdipDrawRectangle(self.graphics, pen,
                                         c_float(gdi_rect.X), c_float(gdi_rect.Y),
                                         c_float(gdi_rect.Width), c_float(gdi_rect.Height))

    def _get_cached_hfont_by_family(self, family: str, font: Font, dpi_scale: float) -> wintypes.HFONT:
        """获取指定 family 的缓存 HFONT（用于字体回退）"""
        key = (family, font.size, font.weight, font.italic, dpi_scale)
        existing = self._cached_hfonts.get(key)
        if existing is not None:
            return existing

        weight = font.weight if font.weight >= 100 else 400
        italic = 1 if font.italic else 0
        font_size = -round(font.size * dpi_scale)

        hfont = gdi32.CreateFontW(
            font_size, 0, 0, 0, weight, italic, 0, 0, 134, 0, 0, 0, 0, family
        )
        if not hfont:
            hfont = gdi32.CreateFontW(
                font_size, 0, 0, 0, weight, italic, 0, 0, 0, 0, 0, 0, 0, family
            )
        if not hfont:
            raise RuntimeError(f"Failed to create GDI font: {family}")

        self._cached_hfonts[key] = hfont
        return hfont

    def draw_text(self, text: str, rect: Rect, font: Font, color: Color):
        """绘制文本（使用 GDI TextOutW，支持字体回退）
            
        Args:
            rect: 文本区域(**逻辑像素**,组件负责计算对齐后的精确位置)
        """
        if not text:
            return

        # 按字体回退链拆分文本
        segments = _split_text_by_font(text, font)

        x = int(self._scale(rect.left))
        y = int(self._scale(rect.top))

        gdi32.SaveDC(c_void_p(self.hdc))

        try:
            # 设置文本颜色和背景模式（对所有段通用）
            effective_alpha = int(color.a * self._global_opacity)
            if effective_alpha < 255:
                argb = self._color_to_argb(color)
                b = argb & 0xFF
                g = (argb >> 8) & 0xFF
                r = (argb >> 16) & 0xFF
                rgb = (b << 16) | (g << 8) | r
            else:
                rgb = self._color_to_rgb(color)
            gdi32.SetTextColor(c_void_p(self.hdc), rgb)
            gdi32.SetBkMode(c_void_p(self.hdc), 1)  # TRANSPARENT

            # 设置裁剪区域
            clip_bounds = RectF()
            gdiplus.GdipGetClipBounds(self.graphics, byref(clip_bounds))
            if clip_bounds.Width > 0 and clip_bounds.Height > 0:
                gdi32.IntersectClipRect(
                    c_void_p(self.hdc),
                    int(clip_bounds.X),
                    int(clip_bounds.Y),
                    int(clip_bounds.X + clip_bounds.Width),
                    int(clip_bounds.Y + clip_bounds.Height),
                )

            # 逐段绘制，每段使用对应字体
            for seg_family, seg_text in segments:
                hfont = self._get_cached_hfont_by_family(seg_family, font, self.dpi_scale)
                gdi32.SelectObject(c_void_p(self.hdc), c_void_p(hfont))

                text_utf16 = seg_text.encode('utf-16-le')
                text_length_utf16 = len(text_utf16) // 2

                gdi32.TextOutW(
                    c_void_p(self.hdc),
                    x,
                    y,
                    seg_text,
                    text_length_utf16
                )

                # 更新 x 坐标（使用相同字体的测量）
                seg_width, _ = self._measure_text_with_font(seg_text, seg_family, font)
                x += int(seg_width)
        finally:
            gdi32.RestoreDC(c_void_p(self.hdc), -1)

    def _measure_text_with_font(self, text: str, family: str, font: Font) -> Tuple[float, float]:
        """使用指定 family 测量文本尺寸（物理像素）"""
        if not text:
            return (0, 0)

        hfont = self._get_cached_hfont_by_family(family, font, self.dpi_scale)

        gdi32.SaveDC(c_void_p(self.hdc))
        try:
            gdi32.SelectObject(c_void_p(self.hdc), c_void_p(hfont))

            text_utf16 = text.encode('utf-16-le')
            text_length_utf16 = len(text_utf16) // 2

            size = wintypes.SIZE()
            gdi32.GetTextExtentPoint32W(
                c_void_p(self.hdc),
                text,
                text_length_utf16,
                byref(size)
            )
            return (size.cx, size.cy)
        finally:
            gdi32.RestoreDC(c_void_p(self.hdc), -1)

    def measure_text(self, text: str, font: Font) -> Tuple[float, float]:
        """测量文本尺寸（支持字体回退）"""
        if not text:
            return (0, 0)

        # 按字体回退链拆分文本，分别测量后累加
        segments = _split_text_by_font(text, font)
        total_width = 0.0
        max_height = 0.0

        for seg_family, seg_text in segments:
            seg_w, seg_h = self._measure_text_with_font(seg_text, seg_family, font)
            total_width += seg_w
            max_height = max(max_height, seg_h)

        return (total_width / self.dpi_scale, max_height / self.dpi_scale)

    def measure_text_cumulative(self, text: str, font: Font) -> list:
        """
        测量文本每个位置的累积宽度（支持字体回退）
        """
        if not text:
            return [0]

        # 按字体回退链拆分文本
        segments = _split_text_by_font(text, font)

        widths = [0]
        current_width = 0.0

        # 为每个段中的每个字符累加宽度
        for seg_family, seg_text in segments:
            for char in seg_text:
                char_w, _ = self._measure_text_with_font(char, seg_family, font)
                current_width += char_w
                widths.append(current_width / self.dpi_scale)

        return widths

    def draw_ellipse(self, rect: Rect, fill_color: Color, 
                    border_color: Optional[Color] = None):
        """绘制椭圆"""
        gdi_rect = self._to_gdiplus_rect(rect)
        
        if fill_color:
            brush = self._get_cached_brush(fill_color)
            gdiplus.GdipFillEllipse(self.graphics, brush,
                                   c_float(gdi_rect.X), c_float(gdi_rect.Y),
                                   c_float(gdi_rect.Width), c_float(gdi_rect.Height))
        
        if border_color:
            pen = self._get_cached_pen(border_color, 1.0)
            gdiplus.GdipDrawEllipse(self.graphics, pen,
                                   c_float(gdi_rect.X), c_float(gdi_rect.Y),
                                   c_float(gdi_rect.Width), c_float(gdi_rect.Height))

    def draw_arc(self, rect: Rect, start_angle: float, sweep_angle: float,
                color: Color, width: float = 1.0):
        """绘制弧线"""
        gdi_rect = self._to_gdiplus_rect(rect)
        pen = self._get_cached_pen(color, width)
        
        gdiplus.GdipDrawArc(
            self.graphics, pen,
            c_float(gdi_rect.X), c_float(gdi_rect.Y),
            c_float(gdi_rect.Width), c_float(gdi_rect.Height),
            c_float(start_angle),
            c_float(sweep_angle)
        )

    def draw_line(self, x1: float, y1: float, x2: float, y2: float, 
                 color: Color, width: float = 1.0):
        """绘制直线"""
        pen = self._get_cached_pen(color, width)
        
        gdiplus.GdipDrawLine(
            self.graphics, pen,
            c_float(self._scale(x1)),
            c_float(self._scale(y1)),
            c_float(self._scale(x2)),
            c_float(self._scale(y2))
        )

    def save(self):
        """保存当前绘图状态（包括变换矩阵、裁剪区域、全局透明度等）"""
        state = c_uint()
        gdiplus.GdipSaveGraphics(self.graphics, byref(state))
        self._state_stack.append(state)
        self._opacity_stack.append(self._global_opacity)

    def restore(self):
        """恢复之前保存的绘图状态"""
        if self._state_stack:
            state = self._state_stack.pop()
            gdiplus.GdipRestoreGraphics(self.graphics, state)
            if self._opacity_stack:
                self._global_opacity = self._opacity_stack.pop()

    def save_clip(self):
        """保存当前裁剪区域"""
        # 获取当前裁剪区域
        region = c_void_p()
        gdiplus.GdipGetClip(self.graphics, byref(region))
        self._clip_stack.append(region)

    def clip_rect(self, x: float, y: float, width: float, height: float):
        """设置裁剪矩形区域（与现有裁剪区域取交集）"""
        gdi_rect = RectF(
            self._scale(x),
            self._scale(y),
            self._scale(width),
            self._scale(height)
        )
        
        region = c_void_p()
        gdiplus.GdipCreateRegionRect(byref(gdi_rect), byref(region))
        gdiplus.GdipSetClipRegion(self.graphics, region, 1)  # CombineModeIntersect
        gdiplus.GdipDeleteRegion(region)

    def restore_clip(self):
        """恢复之前保存的裁剪区域"""
        if self._clip_stack:
            region = self._clip_stack.pop()
            gdiplus.GdipSetClipRegion(self.graphics, region, 0)
            gdiplus.GdipDeleteRegion(region)

    def dispose(self):
        """释放图形上下文资源"""
        self._cached_fonts.clear()
        self._cached_hfonts.clear()
        self._cached_brushes.clear()
        self._cached_pens.clear()
        
        if hasattr(self, 'graphics') and self.graphics:
            gdiplus.GdipDeleteGraphics(self.graphics)
            self.graphics = None

    def draw_polygon(self, points: list, fill_color: Optional[Color] = None,
                    border_color: Optional[Color] = None, border_width: float = 1.0):
        """绘制多边形"""
        if len(points) < 3:
            return
        
        # 创建路径
        path = GpPath()
        status = gdiplus.GdipCreatePath(FillMode.Alternate, byref(path))
        if status != Status.Ok:
            raise RuntimeError(f"Failed to create path: {status}")
        
        # 转换点坐标并添加到路径
        scaled_points = [PointF(self._scale(p[0]), self._scale(p[1])) for p in points]
        
        # 添加多边形到路径
        gdiplus.GdipAddPathPolygon(
            path,
            (PointF * len(scaled_points))(*scaled_points),
            len(scaled_points)
        )
        gdiplus.GdipClosePathFigure(path)
        
        # 填充
        if fill_color:
            brush = self._get_cached_brush(fill_color)
            gdiplus.GdipFillPath(self.graphics, brush, path)
        
        # 描边
        if border_color:
            pen = self._get_cached_pen(border_color, border_width)
            gdiplus.GdipDrawPath(self.graphics, pen, path)
        
        # 清理路径
        gdiplus.GdipDeletePath(path)

    def draw_bezier(self, start: Tuple[float, float], 
                   control1: Tuple[float, float],
                   control2: Tuple[float, float],
                   end: Tuple[float, float],
                   color: Color, width: float = 1.0):
        """绘制三次贝塞尔曲线"""
        pen = self._get_cached_pen(color, width)
        
        # 缩放坐标
        x1 = c_float(self._scale(start[0]))
        y1 = c_float(self._scale(start[1]))
        x2 = c_float(self._scale(control1[0]))
        y2 = c_float(self._scale(control1[1]))
        x3 = c_float(self._scale(control2[0]))
        y3 = c_float(self._scale(control2[1]))
        x4 = c_float(self._scale(end[0]))
        y4 = c_float(self._scale(end[1]))
        
        gdiplus.GdipDrawBezier(
            self.graphics, pen,
            x1, y1, x2, y2, x3, y3, x4, y4
        )

    def draw_image(self, image_data, rect: Rect, opacity: float = 1.0):
        """绘制图像
        
        Args:
            image_data: 可以是文件路径(str)或字节流(bytes)
            rect: 绘制区域
            opacity: 透明度 0.0-1.0
        """
        from ctypes import c_wchar_p, c_void_p, create_string_buffer, byref
        import io
        
        gdi_rect = self._to_gdiplus_rect(rect)
        
        # 加载图像
        image = c_void_p()
        status = Status.GenericError
        
        if isinstance(image_data, str):
            # 从文件加载
            status = gdiplus.GdipLoadImageFromFile(
                c_wchar_p(image_data),
                byref(image)
            )
        elif isinstance(image_data, bytes):
            # ✅ 从字节流加载
            try:
                # 创建 IStream 对象
                from ctypes import windll, OleDLL
                ole32 = OleDLL('ole32')
                
                # 创建全局内存
                h_global = windll.kernel32.GlobalAlloc(0x42, len(image_data))  # GMEM_MOVEABLE | GMEM_ZEROINIT
                if not h_global:
                    raise MemoryError("Failed to allocate global memory")
                
                # 锁定内存并复制数据
                p_data = windll.kernel32.GlobalLock(h_global)
                if not p_data:
                    windll.kernel32.GlobalFree(h_global)
                    raise MemoryError("Failed to lock global memory")
                
                # 复制字节数据
                buffer = (c_char * len(image_data)).from_address(p_data)
                buffer[:] = image_data
                
                windll.kernel32.GlobalUnlock(h_global)
                
                # 创建 IStream
                istream = c_void_p()
                hr = ole32.CreateStreamOnHGlobal(h_global, True, byref(istream))
                if hr != 0:
                    windll.kernel32.GlobalFree(h_global)
                    raise RuntimeError(f"CreateStreamOnHGlobal failed: {hr}")
                
                # 从流加载图像
                status = gdiplus.GdipLoadImageFromStream(istream, byref(image))
                
                # 释放流（h_global 会被自动释放）
                istream_value = istream.value
                if istream_value:
                    from ctypes import cast
                    from comtypes import IUnknown
                    # 简单释放，实际应该调用 Release
                    windll.ole32.CoTaskMemFree(istream_value)
                    
            except Exception as e:
                logger.error("[WARNING] Failed to load image from bytes: %s", e)
                return
        else:
            logger.warning("[WARNING] Unsupported image data type: {type(image_data)}")
            return
        
        if status != Status.Ok or not image:
            logger.error("[WARNING] Failed to load image: status=%s", status)
            return
        
        # ✅ 如果透明度不是1.0，使用 ImageAttributes
        if opacity < 1.0:
            # 创建颜色矩阵来设置透明度
            color_matrix = (
                c_float * 5 * 5
            )(
                # R    G    B    A    W
                (1.0, 0.0, 0.0, 0.0, 0.0),  # Red
                (0.0, 1.0, 0.0, 0.0, 0.0),  # Green
                (0.0, 0.0, 1.0, 0.0, 0.0),  # Blue
                (0.0, 0.0, 0.0, opacity, 0.0),  # Alpha (设置透明度)
                (0.0, 0.0, 0.0, 0.0, 1.0)   # W
            )
            
            # 创建 ImageAttributes
            img_attr = GpImageAttributes()
            gdiplus.GdipCreateImageAttributes(byref(img_attr))
            
            # 设置颜色矩阵
            gdiplus.GdipSetImageAttributesColorMatrix(
                img_attr,
                ColorMatrixType.Default,
                1,  # enable
                byref(color_matrix),
                None,  # grayMatrix
                0  # ColorMatrixFlagsDefault
            )
            
            # 绘制图像（使用 ImageAttributes）
            gdiplus.GdipDrawImageRectRectI(
                self.graphics,
                image,
                int(gdi_rect.X), int(gdi_rect.Y),
                int(gdi_rect.Width), int(gdi_rect.Height),
                0, 0,  # source x, y
                int(gdi_rect.Width), int(gdi_rect.Height),  # source width, height
                2,  # UnitPixel
                img_attr,
                None,  # callback
                None   # callbackData
            )
            
            # 清理
            gdiplus.GdipDisposeImageAttributes(img_attr)
        else:
            # 绘制图像（拉伸到指定矩形）
            gdiplus.GdipDrawImageRectI(
                self.graphics,
                image,
                int(gdi_rect.X), int(gdi_rect.Y),
                int(gdi_rect.Width), int(gdi_rect.Height)
            )
        
        # 清理图像对象
        gdiplus.GdipDisposeImage(image)

    def draw_gradient_rect(self, rect: Rect, 
                          start_color: Color, end_color: Color,
                          horizontal: bool = True,
                          radius: float = 0.0):
        """绘制渐变矩形"""
        gdi_rect = self._to_gdiplus_rect(rect)
        
        # 创建渐变画刷
        gradient_brush = GpLinearGradientBrush()
        mode = LinearGradientMode.Horizontal if horizontal else LinearGradientMode.Vertical
        
        argb1 = self._color_to_argb(start_color)
        argb2 = self._color_to_argb(end_color)
        
        status = gdiplus.GdipCreateLineBrushFromRect(
            byref(gdi_rect),
            argb1, argb2,
            mode,
            0,  # WrapModeClamp
            byref(gradient_brush)
        )
        
        if status != Status.Ok:
            raise RuntimeError(f"Failed to create gradient brush: {status}")
        
        if radius > 0:
            # 使用路径绘制圆角渐变矩形
            scaled_radius = self._scale(radius)
            path = GpPath()
            gdiplus.GdipCreatePath(FillMode.Alternate, byref(path))
            
            # 构建圆角矩形路径（与 draw_rectangle 类似）
            x = gdi_rect.X
            y = gdi_rect.Y
            w = gdi_rect.Width
            h = gdi_rect.Height
            r = min(scaled_radius, w / 2, h / 2)
            
            gdiplus.GdipStartPathFigure(path)
            gdiplus.GdipAddPathLine(path, c_float(x + r), c_float(y), c_float(x + w - r), c_float(y))
            gdiplus.GdipAddPathArc(path, c_float(x + w - 2 * r), c_float(y), c_float(2 * r), c_float(2 * r), c_float(270), c_float(90))
            gdiplus.GdipAddPathLine(path, c_float(x + w), c_float(y + r), c_float(x + w), c_float(y + h - r))
            gdiplus.GdipAddPathArc(path, c_float(x + w - 2 * r), c_float(y + h - 2 * r), c_float(2 * r), c_float(2 * r), c_float(0), c_float(90))
            gdiplus.GdipAddPathLine(path, c_float(x + w - r), c_float(y + h), c_float(x + r), c_float(y + h))
            gdiplus.GdipAddPathArc(path, c_float(x), c_float(y + h - 2 * r), c_float(2 * r), c_float(2 * r), c_float(90), c_float(90))
            gdiplus.GdipAddPathLine(path, c_float(x), c_float(y + h - r), c_float(x), c_float(y + r))
            gdiplus.GdipAddPathArc(path, c_float(x), c_float(y), c_float(2 * r), c_float(2 * r), c_float(180), c_float(90))
            gdiplus.GdipClosePathFigure(path)
            
            gdiplus.GdipFillPath(self.graphics, gradient_brush, path)
            gdiplus.GdipDeletePath(path)
        else:
            # 直接填充矩形
            gdiplus.GdipFillRectangle(self.graphics, gradient_brush,
                                     c_float(gdi_rect.X), c_float(gdi_rect.Y),
                                     c_float(gdi_rect.Width), c_float(gdi_rect.Height))
        
        # 清理渐变画刷
        gdiplus.GdipDeleteBrush(gradient_brush)

    def draw_radial_gradient(self, rect: Rect, 
                            center_color: Color, outer_color: Color,
                            center_x_ratio: float = 0.5,
                            center_y_ratio: float = 0.5):
        """绘制径向渐变（椭圆渐变）
        
        Args:
            rect: 矩形区域（浮点数，逻辑像素）
            center_color: 中心颜色
            outer_color: 外围颜色
            center_x_ratio: 中心点X比例 (0.0-1.0, 默认0.5居中)
            center_y_ratio: 中心点Y比例 (0.0-1.0, 默认0.5居中)
        """
        gdi_rect = self._to_gdiplus_rect(rect)
        
        # 创建路径（椭圆）
        path = GpPath()
        gdiplus.GdipCreatePath(FillMode.Alternate, byref(path))
        
        # 添加椭圆到路径
        gdiplus.GdipAddPathEllipse(
            path,
            c_float(gdi_rect.X),
            c_float(gdi_rect.Y),
            c_float(gdi_rect.Width),
            c_float(gdi_rect.Height)
        )
        
        # 创建路径渐变画刷
        gradient_brush = GpPathGradientBrush()
        status = gdiplus.GdipCreatePathGradientFromPath(path, byref(gradient_brush))
        
        if status != Status.Ok:
            gdiplus.GdipDeletePath(path)
            raise RuntimeError(f"Failed to create path gradient brush: {status}")
        
        # 设置中心点
        center_point = PointF(
            gdi_rect.X + gdi_rect.Width * center_x_ratio,
            gdi_rect.Y + gdi_rect.Height * center_y_ratio
        )
        gdiplus.GdipSetPathGradientCenterPoint(gradient_brush, byref(center_point))
        
        # 设置中心颜色和外围颜色
        argb_center = self._color_to_argb(center_color)
        argb_outer = self._color_to_argb(outer_color)
        
        # 设置中心颜色
        gdiplus.GdipSetPathGradientCenterColor(gradient_brush, argb_center)
        
        # 设置外围颜色（需要数组）
        colors_array = (ARGB * 1)(argb_outer)
        gdiplus.GdipSetPathGradientSurroundColorsWithCount(
            gradient_brush,
            colors_array,
            byref(c_int(1))
        )
        
        # 填充路径
        gdiplus.GdipFillPath(self.graphics, gradient_brush, path)
        
        # 清理
        gdiplus.GdipDeleteBrush(gradient_brush)
        gdiplus.GdipDeletePath(path)

    def set_opacity(self, opacity: float):
        """设置全局透明度
        
        Args:
            opacity: 透明度（0.0-1.0），1.0为完全不透明
        """
        # ✅ 保存全局透明度，在 _color_to_argb 中应用
        self._global_opacity = max(0.0, min(1.0, opacity))

    def rotate(self, angle: float, center_x: float = 0.0, center_y: float = 0.0):
        """旋转坐标系"""
        # 创建变换矩阵
        matrix = GpMatrix()
        gdiplus.GdipCreateMatrix(byref(matrix))
        
        # 平移到旋转中心
        gdiplus.GdipTranslateMatrix(
            matrix,
            c_float(self._scale(center_x)),
            c_float(self._scale(center_y)),
            0  # MatrixOrderPrepend
        )
        
        # 旋转
        gdiplus.GdipRotateMatrix(
            matrix,
            c_float(angle),
            0  # MatrixOrderPrepend
        )
        
        # 平移回原点
        gdiplus.GdipTranslateMatrix(
            matrix,
            c_float(-self._scale(center_x)),
            c_float(-self._scale(center_y)),
            0  # MatrixOrderPrepend
        )
        
        # 应用变换
        gdiplus.GdipSetWorldTransform(self.graphics, matrix)
        
        # 清理矩阵
        gdiplus.GdipDeleteMatrix(matrix)

    def translate(self, dx: float, dy: float):
        """平移坐标系"""
        matrix = GpMatrix()
        gdiplus.GdipCreateMatrix(byref(matrix))
        
        # 获取当前变换
        gdiplus.GdipGetWorldTransform(self.graphics, matrix)
        
        # 添加平移
        gdiplus.GdipTranslateMatrix(
            matrix,
            c_float(self._scale(dx)),
            c_float(self._scale(dy)),
            0  # MatrixOrderPrepend
        )
        
        # 应用变换
        gdiplus.GdipSetWorldTransform(self.graphics, matrix)
        gdiplus.GdipDeleteMatrix(matrix)

    def scale(self, sx: float, sy: float):
        """缩放坐标系"""
        matrix = GpMatrix()
        gdiplus.GdipCreateMatrix(byref(matrix))
        
        # 获取当前变换
        gdiplus.GdipGetWorldTransform(self.graphics, matrix)
        
        # 添加缩放
        gdiplus.GdipScaleMatrix(
            matrix,
            c_float(sx),
            c_float(sy),
            0  # MatrixOrderPrepend
        )
        
        # 应用变换
        gdiplus.GdipSetWorldTransform(self.graphics, matrix)
        gdiplus.GdipDeleteMatrix(matrix)

    def draw_blurred_rect(self, rect: Rect, blur_radius: float, color: Color):
        """绘制模糊矩形（高斯模糊效果）
        
        Args:
            rect: 矩形区域
            blur_radius: 模糊半径
            color: 模糊颜色
        """
        # GDI+ 没有直接的高斯模糊 API
        # 使用多层半透明矩形叠加模拟模糊效果
        scaled_radius = self._scale(blur_radius)
        
        # 计算模糊层数（根据模糊半径）
        layers = max(3, int(scaled_radius / 2))
        
        for i in range(layers):
            # 每层扩大一点，透明度降低
            expand = scaled_radius * (i / layers)
            alpha_factor = 1.0 - (i / layers)
            
            # 创建扩大的矩形
            expanded_rect = Rect(
                x=rect.x - expand / 2,
                y=rect.y - expand / 2,
                width=rect.width + expand,
                height=rect.height + expand
            )
            
            # 调整颜色的透明度
            adjusted_color = Color(
                r=color.r,
                g=color.g,
                b=color.b,
                a=int(color.a * alpha_factor / layers)
            )
            
            # 绘制半透明矩形
            self.draw_rectangle(
                rect=expanded_rect,
                fill_color=adjusted_color,
                radius=max(0, rect.width * 0.1)  # 保持圆角比例
            )

    def draw_glow_effect(self, center_x: float, center_y: float, 
                        radius: float, glow_color: Color,
                        intensity: float = 1.0):
        """绘制发光效果
        
        Args:
            center_x: 发光中心X坐标
            center_y: 发光中心Y坐标
            radius: 发光半径
            glow_color: 发光颜色
            intensity: 发光强度（0.0-1.0）
        """
        # 使用径向渐变实现发光效果
        glow_rect = Rect(
            x=center_x - radius,
            y=center_y - radius,
            width=radius * 2,
            height=radius * 2
        )
        
        # 计算中心颜色和外围颜色
        center_alpha = int(glow_color.a * intensity)
        outer_alpha = 0
        
        center_color = Color(
            r=glow_color.r,
            g=glow_color.g,
            b=glow_color.b,
            a=center_alpha
        )
        
        outer_color = Color(
            r=glow_color.r,
            g=glow_color.g,
            b=glow_color.b,
            a=outer_alpha
        )
        
        # 绘制径向渐变
        self.draw_radial_gradient(
            rect=glow_rect,
            center_color=center_color,
            outer_color=outer_color,
            center_x_ratio=0.5,
            center_y_ratio=0.5
        )

    def draw_shadow(self, rect: Rect, shadow_color: Color,
                   offset_x: float = 2.0, offset_y: float = 2.0,
                   blur_radius: float = 4.0):
        """绘制阴影效果
        
        Args:
            rect: 目标矩形区域
            shadow_color: 阴影颜色
            offset_x: 阴影X偏移量
            offset_y: 阴影Y偏移量
            blur_radius: 阴影模糊半径
        """
        # 创建阴影矩形（偏移+扩大）
        shadow_rect = Rect(
            x=rect.x + offset_x - blur_radius / 2,
            y=rect.y + offset_y - blur_radius / 2,
            width=rect.width + blur_radius,
            height=rect.height + blur_radius
        )
        
        # 绘制模糊的阴影
        self.draw_blurred_rect(
            rect=shadow_rect,
            blur_radius=blur_radius,
            color=shadow_color
        )

    def create_path(self) -> Path:
        """创建路径对象"""
        return GDIPlusPath()
    
    def draw_path(self, path: Path, fill_color: Optional[Color] = None,
                 border_color: Optional[Color] = None, border_width: float = 1.0,
                 linecap: str = "round", linejoin: str = "round"):
        """绘制路径"""
        if not isinstance(path, GDIPlusPath):
            raise ValueError("Invalid path object")

        gdi_path = path._gdi_path

        if fill_color:
            brush = self._get_cached_brush(fill_color)
            gdiplus.GdipFillPath(self.graphics, brush, gdi_path)

        if border_color:
            pen = self._get_cached_pen(border_color, border_width, linecap, linejoin)
            gdiplus.GdipDrawPath(self.graphics, pen, gdi_path)
    
    def clip_path(self, path: Path):
        """使用路径进行裁剪"""
        if not isinstance(path, GDIPlusPath):
            raise ValueError("Invalid path object")
        
        gdi_path = path._gdi_path
        
        # 设置裁剪区域为路径
        from ctypes import c_int
        class CombineMode(c_int):
            Replace = 0
            Intersect = 1
            Union = 2
            Xor = 3
            Exclude = 4
            Complement = 5
        
        gdiplus.GdipSetClipPath(
            self.graphics,
            gdi_path,
            CombineMode.Replace
        )


class GDIPlusPath(Path):
    """GDI+ 路径实现"""
    
    def __init__(self):
        """初始化 GDI+ 路径"""
        from ctypes import byref
        
        # 创建 GDI+ Path 对象
        self._gdi_path = GpPath()
        status = gdiplus.GdipCreatePath(FillMode.Alternate, byref(self._gdi_path))
        
        if status != Status.Ok:
            raise RuntimeError(f"Failed to create GDI+ path: {status}")
        
        # 跟踪当前点（用于 line_to 等）
        self._current_x = 0.0
        self._current_y = 0.0
        self._has_current_point = False
    
    def move_to(self, x: float, y: float):
        """移动当前点，关闭旧 figure 并开启新 figure"""
        if self._has_current_point:
            gdiplus.GdipClosePathFigure(self._gdi_path)
        gdiplus.GdipStartPathFigure(self._gdi_path)
        self._current_x = x
        self._current_y = y
        self._has_current_point = True
    
    def line_to(self, x: float, y: float):
        """绘制直线"""
        if not self._has_current_point:
            # 如果没有当前点，从 (0,0) 开始
            self._current_x = 0.0
            self._current_y = 0.0
            self._has_current_point = True
        
        # 添加直线到路径
        gdiplus.GdipAddPathLine(
            self._gdi_path,
            c_float(self._current_x),
            c_float(self._current_y),
            c_float(x),
            c_float(y)
        )
        
        # 更新当前点
        self._current_x = x
        self._current_y = y
    
    def arc_to(self, rect: Rect, start_angle: float, sweep_angle: float):
        """绘制弧线"""
        gdiplus.GdipAddPathArc(
            self._gdi_path,
            c_float(rect.x),
            c_float(rect.y),
            c_float(rect.width),
            c_float(rect.height),
            c_float(start_angle),
            c_float(sweep_angle)
        )
    
    def bezier_to(self, control1_x: float, control1_y: float,
                 control2_x: float, control2_y: float,
                 end_x: float, end_y: float):
        """绘制贝塞尔曲线"""
        if not self._has_current_point:
            self._current_x = 0.0
            self._current_y = 0.0
            self._has_current_point = True
        
        gdiplus.GdipAddPathBezier(
            self._gdi_path,
            c_float(self._current_x),
            c_float(self._current_y),
            c_float(control1_x),
            c_float(control1_y),
            c_float(control2_x),
            c_float(control2_y),
            c_float(end_x),
            c_float(end_y)
        )
        
        # 更新当前点到终点
        self._current_x = end_x
        self._current_y = end_y
    
    def add_rect(self, rect: Rect, radius: float = 0.0):
        """添加矩形"""
        if radius > 0:
            # 圆角矩形：使用 AddPathRectangle + 手动添加圆角
            # 简化实现：直接添加直角矩形
            gdiplus.GdipAddPathRectangle(
                self._gdi_path,
                c_float(rect.x),
                c_float(rect.y),
                c_float(rect.width),
                c_float(rect.height)
            )
        else:
            # 直角矩形
            gdiplus.GdipAddPathRectangle(
                self._gdi_path,
                c_float(rect.x),
                c_float(rect.y),
                c_float(rect.width),
                c_float(rect.height)
            )
    
    def add_ellipse(self, rect: Rect):
        """添加椭圆"""
        gdiplus.GdipAddPathEllipse(
            self._gdi_path,
            c_float(rect.x),
            c_float(rect.y),
            c_float(rect.width),
            c_float(rect.height)
        )
    
    def add_polygon(self, points: list):
        """添加多边形"""
        if len(points) < 3:
            return
        
        # 转换点列表为 GDI+ PointF 数组
        scaled_points = [PointF(x, y) for x, y in points]
        
        gdiplus.GdipAddPathPolygon(
            self._gdi_path,
            (PointF * len(scaled_points))(*scaled_points),
            len(scaled_points)
        )
    
    def close(self):
        """闭合路径"""
        gdiplus.GdipClosePathFigure(self._gdi_path)
    
    def dispose(self):
        """释放路径资源"""
        if hasattr(self, '_gdi_path') and self._gdi_path:
            gdiplus.GdipDeletePath(self._gdi_path)
            self._gdi_path = None


# ==================== GDI+ Renderer 实现 ====================

class GDIPlusRenderer(IRenderer):
    """GDI+ 渲染器实现（支持双缓冲）"""

    def __init__(self):
        if not GDIPLUS_AVAILABLE:
            raise RuntimeError("GDI+ is not available on this system")
        
        # 确保 GDI+ 已初始化
        if not initialize_gdiplus():
            raise RuntimeError("Failed to initialize GDI+")
        
        self._memory_dc = {}
        self._memory_bitmap = {}
        self._last_size = {}
        self._paint_structs = {}  # 保存每个窗口的PAINTSTRUCT
        
        # ✅ 性能统计相关
        self._frame_start_time = 0
        self._last_frame_time = 0
        self._draw_calls = 0
        self._fps = 0.0
        
        # ✅ 窗口自定义缩放因子映射 {hwnd: scale_factor}
        self._window_scales = {}
        
        # ✅ 离屏测量用的 Graphics 对象（单例，线程安全）
        self._offscreen_hdc = None
        self._offscreen_graphics = None
    
    def set_window_scale_factor(self, window_handle, scale: float):
        """
        设置指定窗口的自定义缩放因子
        
        Args:
            window_handle: 窗口句柄
            scale: 缩放比例
        """
        self._window_scales[window_handle] = scale

    def create_context(self) -> IGraphicsContext:
        """创建图形上下文（不推荐使用）"""
        raise NotImplementedError("Use begin_paint() instead")

    def begin_paint(self, window_handle) -> IGraphicsContext:
        """开始绘制（双缓冲）"""
        # ✅ 记录帧开始时间
        self._frame_start_time = time.perf_counter()
        self._draw_calls = 0
        
        ps = PAINTSTRUCT()
        hdc = user32.BeginPaint(window_handle, byref(ps))
        
        # 保存PAINTSTRUCT以便end_paint使用
        self._paint_structs[window_handle] = ps
        
        # 获取客户区大小
        client_rect = wintypes.RECT()
        user32.GetClientRect(window_handle, byref(client_rect))
        width = client_rect.right - client_rect.left
        height = client_rect.bottom - client_rect.top
        
        # 检查窗口大小是否变化
        last_size = self._last_size.get(window_handle)
        if last_size != (width, height):
            # 清理旧的内存DC和位图
            if window_handle in self._memory_dc:
                gdi32.DeleteDC(c_void_p(self._memory_dc[window_handle]))
                del self._memory_dc[window_handle]
            if window_handle in self._memory_bitmap:
                gdi32.DeleteObject(c_void_p(self._memory_bitmap[window_handle]))
                del self._memory_bitmap[window_handle]
            self._last_size[window_handle] = (width, height)
        
        # 创建内存DC（如果不存在）
        if window_handle not in self._memory_dc:
            mem_dc = gdi32.CreateCompatibleDC(c_void_p(hdc))
            bitmap = gdi32.CreateCompatibleBitmap(c_void_p(hdc), width, height)
            gdi32.SelectObject(c_void_p(mem_dc), c_void_p(bitmap))
            
            self._memory_dc[window_handle] = mem_dc
            self._memory_bitmap[window_handle] = bitmap
        
        # 获取 DPI 缩放比例
        try:
            dpi = user32.GetDpiForWindow(window_handle)
            system_dpi_scale = dpi / 96.0
        except:
            import traceback
            logger.debug("[GDI+] begin_paint: 获取 DPI 失败，回退到 1.0", exc_info=True)
            system_dpi_scale = 1.0
        
        # ✅ 获取窗口自定义缩放因子
        custom_scale = self._window_scales.get(window_handle, 1.0)
        
        # 最终缩放比例 = 系统 DPI 缩放 * 自定义缩放
        final_scale = system_dpi_scale * custom_scale
        
        # 返回 GDI+ 图形上下文
        return GDIPlusGraphicsContext(
            self._memory_dc[window_handle],
            final_scale,
            window_handle,
            width,
            height
        )

    def end_paint(self, window_handle, context: IGraphicsContext):
        """结束绘制（双缓冲）"""
        # ✅ 计算帧耗时和 FPS
        current_time = time.perf_counter()
        if self._frame_start_time > 0:
            self._last_frame_time = current_time - self._frame_start_time
            # 简单的平滑处理：如果上一帧耗时不为0，则估算 FPS
            if self._last_frame_time > 0:
                self._fps = 1.0 / self._last_frame_time
        
        # 释放 GDI+ 资源
        if isinstance(context, GDIPlusGraphicsContext):
            context.dispose()
        
        # 使用保存的PAINTSTRUCT来结束绘制
        if window_handle in self._paint_structs:
            ps = self._paint_structs.pop(window_handle)
            
            # 获取客户区大小
            client_rect = wintypes.RECT()
            user32.GetClientRect(window_handle, byref(client_rect))
            width = client_rect.right - client_rect.left
            height = client_rect.bottom - client_rect.top
            
            if width > 0 and height > 0 and window_handle in self._memory_dc:
                # 将内存DC复制到屏幕DC
                gdi32.BitBlt(
                    c_void_p(ps.hdc),
                    c_int(0), c_int(0),
                    c_int(width), c_int(height),
                    c_void_p(self._memory_dc[window_handle]),
                    c_int(0), c_int(0),
                    0x00CC0020  # SRCCOPY
                )
            
            user32.EndPaint(window_handle, byref(ps))

    def invalidate(self, window_handle, rect: Optional[Rect] = None):
        """使区域无效，触发重绘"""
        if rect:
            win_rect = wintypes.RECT(
                int(rect.left), int(rect.top),
                int(rect.right), int(rect.bottom)
            )
            user32.InvalidateRect(window_handle, byref(win_rect), False)
        else:
            user32.InvalidateRect(window_handle, None, False)
        
        # 强制发送 WM_PAINT 消息
        user32.UpdateWindow(window_handle)

    def get_client_rect(self, window_handle) -> Rect:
        """获取客户区矩形"""
        win_rect = wintypes.RECT()
        user32.GetClientRect(window_handle, byref(win_rect))
        return Rect(
            x=win_rect.left,
            y=win_rect.top,
            width=win_rect.right - win_rect.left,
            height=win_rect.bottom - win_rect.top
        )

    def cleanup(self, window_handle):
        """清理窗口的双缓冲资源"""
        if window_handle in self._memory_dc:
            gdi32.DeleteDC(c_void_p(self._memory_dc[window_handle]))
            del self._memory_dc[window_handle]
        if window_handle in self._memory_bitmap:
            gdi32.DeleteObject(c_void_p(self._memory_bitmap[window_handle]))
            del self._memory_bitmap[window_handle]
        if window_handle in self._last_size:
            del self._last_size[window_handle]
        if window_handle in self._paint_structs:
            del self._paint_structs[window_handle]

    def create_measure_context(self, window_handle) -> IGraphicsContext:
        """创建用于测量的图形上下文"""
        hdc = user32.GetDC(window_handle)
        
        try:
            dpi = user32.GetDpiForWindow(window_handle)
            system_dpi_scale = dpi / 96.0
        except:
            import traceback
            logger.debug("[GDI+] create_measure_context: 获取 DPI 失败，回退到 1.0", exc_info=True)
            system_dpi_scale = 1.0
        
        # ✅ 使用与渲染上下文相同的缩放因子
        # 确保测量和渲染使用完全一致的缩放比例
        custom_scale = self._window_scales.get(window_handle, 1.0)
        final_scale = system_dpi_scale * custom_scale
        
        return GDIPlusGraphicsContext(hdc, final_scale)

    def release_measure_context(self, window_handle, context: IGraphicsContext):
        """释放测量用的图形上下文"""
        if isinstance(context, GDIPlusGraphicsContext):
            context.dispose()
        if context and hasattr(context, 'hdc'):
            user32.ReleaseDC(window_handle, context.hdc)

    def get_performance_stats(self) -> dict:
        """获取渲染性能统计信息"""
        return {
            'fps': self._fps,
            'frame_time_ms': self._last_frame_time * 1000,
            'draw_calls': self._draw_calls
        }

    def shutdown(self):
        """关闭 GDI+，释放全局资源"""
        # 清理离屏测量资源
        if self._offscreen_hdc:
            gdi32.DeleteDC(c_void_p(self._offscreen_hdc))
            self._offscreen_hdc = None
        
        # 清理字体回退字形缓存
        _cleanup_glyph_cache()

        logger.debug("[GDI+] Shutting down GDI+ renderer...")
        shutdown_gdiplus()
        logger.debug("[GDI+] GDI+ renderer shutdown complete")
    
    def _create_offscreen_hfont(self, family: str, size: int, weight: int, italic: bool) -> int:
        """创建离屏测量用的 HFONT"""
        w = weight if weight >= 100 else 400
        it = 1 if italic else 0
        font_size = -max(1, round(size))
        hfont = gdi32.CreateFontW(font_size, 0, 0, 0, w, it, 0, 0, 134, 0, 0, 0, 0, family)
        if not hfont:
            hfont = gdi32.CreateFontW(font_size, 0, 0, 0, w, it, 0, 0, 0, 0, 0, 0, 0, family)
        return hfont

    def measure_text(self, text: str, font: Font) -> Tuple[float, float]:
        """
        测量文本尺寸（精确测量，支持字体回退）
        
        使用离屏 HDC + 纯 GDI 测量，避免创建临时 GDI+ Graphics 对象。
        组件可以在布局阶段安全调用此方法。
        
        Args:
            text: 文本内容
            font: 字体样式
            
        Returns:
            (width, height) 文本宽度和高度（逻辑像素）
        """
        if not text:
            return (0, 0)
        
        # 初始化离屏 HDC（懒加载）
        if self._offscreen_hdc is None:
            screen_dc = user32.GetDC(0)
            self._offscreen_hdc = gdi32.CreateCompatibleDC(c_void_p(screen_dc))
            user32.ReleaseDC(0, screen_dc)
            
            bitmap = gdi32.CreateCompatibleBitmap(c_void_p(self._offscreen_hdc), 1, 1)
            gdi32.SelectObject(c_void_p(self._offscreen_hdc), c_void_p(bitmap))
        
        # 按字体回退链拆分文本
        segments = _split_text_by_font(text, font)

        total_width = 0.0
        max_height = 0.0

        for seg_family, seg_text in segments:
            hfont = self._create_offscreen_hfont(seg_family, font.size, font.weight, font.italic)
            if not hfont:
                continue

            gdi32.SaveDC(c_void_p(self._offscreen_hdc))
            try:
                gdi32.SelectObject(c_void_p(self._offscreen_hdc), c_void_p(hfont))

                text_utf16 = seg_text.encode('utf-16-le')
                text_length_utf16 = len(text_utf16) // 2

                size = wintypes.SIZE()
                gdi32.GetTextExtentPoint32W(
                    c_void_p(self._offscreen_hdc),
                    seg_text,
                    text_length_utf16,
                    byref(size)
                )

                total_width += size.cx
                max_height = max(max_height, size.cy)
            finally:
                gdi32.RestoreDC(c_void_p(self._offscreen_hdc), -1)
                gdi32.DeleteObject(c_void_p(hfont))

        return (total_width, max_height)
