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
from typing import Optional, Tuple
from ctypes import wintypes, windll, byref, Structure, c_float, c_int, c_void_p

from .rendering import (
    IRenderer, IGraphicsContext,
    Rect, Color, Font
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
    print("[WARNING] GDI+ not available, falling back to GDI")


# ==================== GDI+ 结构体和常量定义 ====================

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
        print(f"[GDI+] Failed to initialize: status={status}")
        return False


def shutdown_gdiplus():
    """关闭 GDI+"""
    global _gdiplus_token, _gdiplus_initialized
    
    if _gdiplus_initialized and _gdiplus_token is not None:
        gdiplus.GdiplusShutdown(_gdiplus_token)
        _gdiplus_token = None
        _gdiplus_initialized = False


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
        
        # 缓存对象
        self._cached_fonts = {}
        self._cached_brushes = {}
        self._cached_pens = {}
        
        # 裁剪区域栈
        self._clip_stack = []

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
        """将Color转换为GDI+ ARGB格式"""
        # GDI+ ARGB: AARRGGBB
        return ARGB((color.a << 24) | (color.r << 16) | (color.g << 8) | color.b)

    def _get_cached_brush(self, color: Color) -> GpSolidFill:
        """获取或创建缓存的画刷"""
        key = (color.r, color.g, color.b, color.a)
        if key not in self._cached_brushes:
            argb = self._color_to_argb(color)
            brush = GpSolidFill()
            status = gdiplus.GdipCreateSolidFill(argb, byref(brush))
            if status != Status.Ok:
                raise RuntimeError(f"Failed to create brush: {status}")
            self._cached_brushes[key] = brush
        return self._cached_brushes[key]

    def _get_cached_pen(self, color: Color, width: float) -> GpPen:
        """获取或创建缓存的画笔"""
        key = (color.r, color.g, color.b, color.a, width)
        if key not in self._cached_pens:
            argb = self._color_to_argb(color)
            pen = GpPen()
            # 使用 GdipCreatePen1 而不是 GdipCreatePen2
            status = gdiplus.GdipCreatePen1(argb, c_float(self._scale(width)), UnitPixel, byref(pen))
            if status != Status.Ok:
                raise RuntimeError(f"Failed to create pen: {status}")
            
            # 设置线条端点和连接样式
            gdiplus.GdipSetPenLineCap197819(pen, LineCap.Round)
            gdiplus.GdipSetPenLineJoin(pen, LineJoin.Round)
            
            self._cached_pens[key] = pen
        return self._cached_pens[key]

    def _get_cached_font(self, font: Font) -> GpFont:
        """获取或创建缓存的字体"""
        key = (font.family, font.size, font.weight, font.italic)
        if key not in self._cached_fonts:
            # 创建 FontFamily
            family_name = font.family
            font_family = GpFontFamily()
            status = gdiplus.GdipCreateFontFamilyFromName(
                family_name, None, byref(font_family)
            )
            if status != Status.Ok:
                # 回退到默认字体
                status = gdiplus.GdipGetGenericFontFamilySansSerif(byref(font_family))
                if status != Status.Ok:
                    raise RuntimeError(f"Failed to create font family: {status}")
            
            # 计算字体样式
            font_style = 0
            if font.weight >= 700:
                font_style |= 1  # FontStyleBold
            if font.italic:
                font_style |= 2  # FontStyleItalic
            if font.underline:
                font_style |= 4  # FontStyleUnderline
            if font.strikeout:
                font_style |= 8  # FontStyleStrikeout
            
            # 创建 Font
            gdi_font = GpFont()
            scaled_size = c_float(self._scale(font.size))
            status = gdiplus.GdipCreateFont(
                font_family, scaled_size, font_style, UnitPixel, byref(gdi_font)
            )
            if status != Status.Ok:
                raise RuntimeError(f"Failed to create font: {status}")
            
            self._cached_fonts[key] = (gdi_font, font_family)
        
        return self._cached_fonts[key][0]

    def clear(self, color: Color):
        """清空画布"""
        argb = self._color_to_argb(color)
        gdiplus.GdipGraphicsClear(self.graphics, argb)

    def draw_rectangle(self, rect: Rect, fill_color: Optional[Color] = None,
                      border_color: Optional[Color] = None, border_width: float = 1.0,
                      radius: float = 0.0):
        """绘制矩形（支持圆角）"""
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

    def draw_text(self, text: str, rect: Rect, font: Font, color: Color):
        """绘制文本"""
        gdi_rect = self._to_gdiplus_rect(rect)
        gdi_font = self._get_cached_font(font)
        brush = self._get_cached_brush(color)
        
        # 创建 StringFormat
        string_format = GpStringFormat()
        gdiplus.GdipCreateStringFormat(0, 0, byref(string_format))
        
        # 设置对齐方式（左对齐）
        gdiplus.GdipSetStringFormatAlign(string_format, StringAlignment.Near)
        gdiplus.GdipSetStringFormatLineAlign(string_format, StringAlignment.Near)
        
        # ✅ 关键修复：GdipDrawString 需要 UTF-16 代码单元的数量
        # Python 的 len() 返回 Unicode 字符数，但 emoji 在 UTF-16 中占用 2 个代码单元
        utf16_length = len(text.encode('utf-16-le')) // 2
        
        # 绘制文本
        gdiplus.GdipDrawString(
            self.graphics,
            text, utf16_length,
            gdi_font,
            byref(gdi_rect),
            string_format,
            brush
        )
        
        # 清理 StringFormat
        gdiplus.GdipDeleteStringFormat(string_format)

    def measure_text(self, text: str, font: Font) -> Tuple[float, float]:
        """测量文本尺寸"""
        gdi_font = self._get_cached_font(font)
        
        # 创建临时 StringFormat
        string_format = GpStringFormat()
        gdiplus.GdipCreateStringFormat(0, 0, byref(string_format))
        gdiplus.GdipSetStringFormatAlign(string_format, StringAlignment.Near)
        
        # ✅ 关键修复：GdipMeasureString 也需要 UTF-16 代码单元的数量
        utf16_length = len(text.encode('utf-16-le')) // 2
        
        # 测量文本
        layout_rect = RectF(0.0, 0.0, 10000.0, 10000.0)
        bounding_box = RectF()
        
        gdiplus.GdipMeasureString(
            self.graphics,
            text, utf16_length,
            gdi_font,
            byref(layout_rect),
            string_format,
            byref(bounding_box),
            None, None
        )
        
        # 清理
        gdiplus.GdipDeleteStringFormat(string_format)
        
        # 转换回逻辑像素
        logical_width = bounding_box.Width / self.dpi_scale
        logical_height = bounding_box.Height / self.dpi_scale
        
        return (logical_width, logical_height)

    def measure_text_cumulative(self, text: str, font: Font) -> list:
        """测量文本每个位置的累积宽度"""
        if not text:
            return [0]
        
        widths = [0]
        for i in range(1, len(text) + 1):
            width, _ = self.measure_text(text[:i], font)
            widths.append(width)
        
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
        """保存当前绘图状态"""
        # GDI+ 没有直接的 Save/Restore，通过保存变换矩阵实现
        pass

    def restore(self):
        """恢复之前保存的绘图状态"""
        pass

    def save_clip(self):
        """保存当前裁剪区域"""
        # 获取当前裁剪区域
        region = c_void_p()
        gdiplus.GdipGetClip(self.graphics, byref(region))
        self._clip_stack.append(region)

    def clip_rect(self, x: float, y: float, width: float, height: float):
        """设置裁剪矩形区域"""
        gdi_rect = RectF(
            self._scale(x),
            self._scale(y),
            self._scale(width),
            self._scale(height)
        )
        
        # 创建矩形区域并设置为裁剪
        region = c_void_p()
        gdiplus.GdipCreateRegionRect(byref(gdi_rect), byref(region))
        gdiplus.GdipSetClipRegion(self.graphics, region, 0)  # CombineModeReplace
        gdiplus.GdipDeleteRegion(region)

    def restore_clip(self):
        """恢复之前保存的裁剪区域"""
        if self._clip_stack:
            region = self._clip_stack.pop()
            gdiplus.GdipSetClipRegion(self.graphics, region, 0)
            gdiplus.GdipDeleteRegion(region)

    def dispose(self):
        """释放资源"""
        # 清理缓存的字体
        for gdi_font, font_family in self._cached_fonts.values():
            gdiplus.GdipDeleteFont(gdi_font)
            gdiplus.GdipDeleteFontFamily(font_family)
        self._cached_fonts.clear()
        
        # 清理缓存的画刷
        for brush in self._cached_brushes.values():
            gdiplus.GdipDeleteBrush(brush)
        self._cached_brushes.clear()
        
        # 清理缓存的画笔
        for pen in self._cached_pens.values():
            gdiplus.GdipDeletePen(pen)
        self._cached_pens.clear()
        
        # 清理裁剪区域栈
        for region in self._clip_stack:
            gdiplus.GdipDeleteRegion(region)
        self._clip_stack.clear()
        
        # 删除 Graphics 对象
        if self.graphics:
            gdiplus.GdipDeleteGraphics(self.graphics)
            self.graphics = None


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

    def create_context(self) -> IGraphicsContext:
        """创建图形上下文（不推荐使用）"""
        raise NotImplementedError("Use begin_paint() instead")

    def begin_paint(self, window_handle) -> IGraphicsContext:
        """开始绘制（双缓冲）"""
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
            dpi_scale = dpi / 96.0
        except:
            dpi_scale = 1.0
        
        # 返回 GDI+ 图形上下文
        return GDIPlusGraphicsContext(
            self._memory_dc[window_handle],
            dpi_scale,
            window_handle,
            width,
            height
        )

    def end_paint(self, window_handle, context: IGraphicsContext):
        """结束绘制（双缓冲）"""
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
            dpi_scale = dpi / 96.0
        except:
            dpi_scale = 1.0
        
        return GDIPlusGraphicsContext(hdc, dpi_scale)

    def release_measure_context(self, window_handle, context: IGraphicsContext):
        """释放测量用的图形上下文"""
        if isinstance(context, GDIPlusGraphicsContext):
            context.dispose()
        if context and hasattr(context, 'hdc'):
            user32.ReleaseDC(window_handle, context.hdc)

    def shutdown(self):
        """关闭 GDI+，释放全局资源"""
        print("[GDI+] Shutting down GDI+ renderer...")
        shutdown_gdiplus()
        print("[GDI+] GDI+ renderer shutdown complete")
