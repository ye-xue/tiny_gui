"""
Windows Direct2D 渲染器实现
利用 Direct2D 的硬件加速、高质量抗锯齿和现代图形特性

Direct2D 优势：
- 硬件加速（基于 Direct3D），渲染性能远超 GDI+
- 原生支持 Alpha 混合和透明度
- 高质量抗锯齿（每基元抗锯齿）
- DirectWrite 文本渲染（ClearType、高质量排版）
- 原生支持变换矩阵、裁剪、效果
- 与 GDI 互操作（通过 DXGI 或 HDC 互操作）

COM 调用说明：
- Direct2D/DirectWrite 使用 COM 接口，需要通过 vtable 调用
- 每个 COM 对象的第一个成员是指向 vtable 的指针
- vtable 是函数指针数组，按接口声明顺序排列
- 调用约定：第一个参数是 this 指针（COM 对象自身）
"""

import ctypes
import hashlib
import math
import os
import struct
import sys
import threading
import time
from collections import OrderedDict
from ctypes import (
    CFUNCTYPE,
    POINTER,
    WINFUNCTYPE,
    Structure,
    byref,
    c_bool,
    c_double,
    c_float,
    c_int,
    c_long,
    c_ubyte,
    c_uint,
    c_ulong,
    c_ulonglong,
    c_ushort,
    c_void_p,
    create_unicode_buffer,
    windll,
    wintypes,
)
from ctypes import (
    cast as ctypes_cast,
)
from typing import Final, List, Literal, Optional, Tuple

from ...core import DEFAULT_FALLBACK_FAMILIES, Color, Font, Rect
from ...core.logger import logger
from ...core.text_utils import expand_cluster_widths
from ...libs.lru_cache import LruCache
from ..rendering import IGraphicsContext, IRenderer, Path
from .font_fallback import _split_text_by_font
from .threading_support import (
    acquire_com_apartment,
    assert_ui_thread,
    current_thread_id,
    release_com_apartment,
)

# ==================== 全局常量 ====================
_WIN81_PLUS = sys.getwindowsversion()[:2] >= (6, 3)

# DWrite font weight 映射表（缓存 int→DWRITE_FONT_WEIGHT 转换）
# key: font.weight, value: DWRITE_FONT_WEIGHT_xxx
_DWRITE_WEIGHT_MAP = {
    w: (400 if w < 500 else 500 if w < 600 else 600 if w < 700 else 700 if w < 900 else 900) for w in range(0, 1001)
}

# ==================== 文本测量缓存 ====================
_MEASURE_CACHE_MAX = 2048
_measure_cache = LruCache(max_size=_MEASURE_CACHE_MAX)


def _make_measure_key(text: str, font: Font) -> tuple:
    """生成文本测量缓存 key"""
    return (text, font.family, font.size, font.weight, font.italic, font.underline, font.strikeout)


# ==================== Windows DLL加载 ====================

user32 = windll.user32
gdi32 = windll.gdi32

# 64位兼容：BeginPaint/EndPaint 的 argtypes 和 restype
user32.BeginPaint.argtypes = [wintypes.HWND, c_void_p]
user32.BeginPaint.restype = wintypes.HDC
user32.EndPaint.argtypes = [wintypes.HWND, c_void_p]
user32.EndPaint.restype = wintypes.BOOL

try:
    d2d1 = windll.d2d1
    D2D1_AVAILABLE = True
except Exception:
    D2D1_AVAILABLE = False
    logger.warning("Direct2D DLL not available")

try:
    dwrite = windll.dwrite
    DWRITE_AVAILABLE = True
except Exception:
    DWRITE_AVAILABLE = False
    logger.warning("DirectWrite DLL not available")

DIRECT2D_AVAILABLE = D2D1_AVAILABLE and DWRITE_AVAILABLE


# ==================== COM 基础设施 ====================


class GUID(Structure):
    _fields_ = [
        ("Data1", c_ulong),
        ("Data2", c_ushort),
        ("Data3", c_ushort),
        ("Data4", c_ubyte * 8),
    ]

    @classmethod
    def from_string(cls, s):
        s = s.strip("{}")
        parts = s.split("-")
        data1 = int(parts[0], 16)
        data2 = int(parts[1], 16)
        data3 = int(parts[2], 16)
        data4_bytes = bytes.fromhex(parts[3] + parts[4])
        data4_arr = (c_ubyte * 8)(*data4_bytes)
        return cls(data1, data2, data3, data4_arr)


IID_ID2D1Factory = GUID.from_string("{06152247-6f50-465a-9245-118bfd3b6007}")
IID_IDWriteFactory = GUID.from_string("{b859ee5a-d838-4b5b-a2e8-1adc7d93db48}")

# WIC（Windows Imaging Component）：用于 PNG/JPEG/BMP/GIF/TIFF 等图像解码
CLSID_WICImagingFactory = GUID.from_string("{CACAF262-9370-4615-A13B-9F5539DA4C0A}")
IID_IWICImagingFactory = GUID.from_string("{EC5EC8A9-C395-4314-9C77-54D7A935FF70}")
# 预乘 alpha 的 32bpp BGRA（与 D2D1_ALPHA_MODE_PREMULTIPLIED 位图属性匹配）
GUID_WICPixelFormat32bppPBGRA = GUID.from_string("{6FDDC324-4E03-4BFE-B185-3D77768DC910}")

if D2D1_AVAILABLE:
    d2d1.D2D1CreateFactory.argtypes = [c_uint, POINTER(GUID), c_void_p, POINTER(c_void_p)]
    d2d1.D2D1CreateFactory.restype = c_long

if DWRITE_AVAILABLE:
    dwrite.DWriteCreateFactory.argtypes = [c_uint, POINTER(GUID), POINTER(c_void_p)]
    dwrite.DWriteCreateFactory.restype = c_long


def _get_vtable(com_obj, offset):
    """获取 COM 对象 vtable 中的函数指针

    COM 对象内存布局：
    [vtable_ptr] → [func0, func1, func2, ...]

    Args:
        com_obj: COM 对象指针 (c_void_p)
        offset: vtable 中的偏移（从0开始，每个槽位占8字节 x64 / 4字节 x86）

    Returns:
        函数指针 (c_void_p)
    """
    if not com_obj:
        return None
    vtable_ptr = ctypes.cast(com_obj, POINTER(c_void_p))[0]
    func_ptr = ctypes.cast(vtable_ptr, POINTER(c_void_p))[offset]
    return func_ptr


# ==================== COM 方法调用缓存 ====================
# 缓存 WINFUNCTYPE 类型对象和 cast 后的可调用对象，避免每次 _call_com
# 都重建类型和 cast wrapper（这是 ctypes 中最昂贵的操作之一）。
#
# 安全性说明：
# - _com_func_type_cache 按 argtypes 签名缓存 WINFUNCTYPE 类型，永久有效
# - _com_func_cache 按 (函数指针值, argtypes 签名) 缓存已 cast 的可调用对象
# - vtable 函数指针是 per-class 的（同一 COM 类的所有实例共享同一 vtable），
#   只要 DLL 未卸载就有效，因此按函数指针值缓存是安全的
# - COM 对象释放后其 vtable 内存也释放，但不会影响其他对象的 vtable 查找
_com_func_type_cache: dict = {}
_com_func_cache: dict = {}


def _get_com_func_type(argtypes_key: tuple):
    """获取或创建缓存的 WINFUNCTYPE 类型对象"""
    ft = _com_func_type_cache.get(argtypes_key)
    if ft is None:
        argtypes_list = list(argtypes_key)
        if argtypes_list[0] == c_void_p:
            argtypes_list[0] = HRESULT
        argtypes_list = [argtypes_list[0], c_void_p] + argtypes_list[1:]
        ft = WINFUNCTYPE(*argtypes_list)
        _com_func_type_cache[argtypes_key] = ft
    return ft


def _get_com_func(func_ptr, argtypes_key: tuple):
    """获取或创建缓存的 COM 方法可调用对象"""
    cache_key = (func_ptr, argtypes_key)
    func = _com_func_cache.get(cache_key)
    if func is None:
        func_type = _get_com_func_type(argtypes_key)
        func = ctypes_cast(func_ptr, func_type)
        _com_func_cache[cache_key] = func
    return func


def _call_com(com_obj, vtable_offset, argtypes, *args):
    """调用 COM 方法

    Args:
        com_obj: COM 对象指针
        vtable_offset: vtable 偏移
        argtypes: 函数类型列表 [返回类型, 参数1类型, 参数2类型, ...]
                  不包含 this 指针类型，会自动插入
                  返回类型若为 c_void_p 会自动修正为 HRESULT
        *args: 实际参数（不含 this，会自动添加）
    """
    func_ptr = _get_vtable(com_obj, vtable_offset)
    if not func_ptr:
        raise RuntimeError(f"COM vtable entry {vtable_offset} is null")
    argtypes_key = tuple(argtypes)
    func = _get_com_func(func_ptr, argtypes_key)
    result = func(com_obj, *args)
    return result


# ==================== Direct2D 常量 ====================

D2D1_FACTORY_TYPE_SINGLE_THREADED: Final[int] = 0
D2D1_RENDER_TARGET_TYPE_DEFAULT: Final[int] = 0
D2D1_RENDER_TARGET_TYPE_SOFTWARE: Final[int] = 1
D2D1_RENDER_TARGET_USAGE_GDI_COMPATIBLE: Final[int] = 2
D2D1_FEATURE_LEVEL_DEFAULT: Final[int] = 0
D2D1_ANTIALIAS_MODE_PER_PRIMITIVE: Final[int] = 0
D2D1_TEXT_ANTIALIAS_MODE_CLEARTYPE: Final[int] = 1
D2D1_PRESENT_OPTIONS_NONE: Final[int] = 0
D2D1_PRESENT_OPTIONS_RETAIN_CONTENTS: Final[int] = 1
D2D1_PRESENT_OPTIONS_IMMEDIATELY: Final[int] = 2
DXGI_FORMAT_UNKNOWN: Final[int] = 0
DXGI_FORMAT_B8G8R8A8_UNORM: Final[int] = 87
D2D1_ALPHA_MODE_IGNORE: Final[int] = 3
D2D1_ALPHA_MODE_PREMULTIPLIED: Final[int] = 1
D2D1_ALPHA_MODE_STRAIGHT: Final[int] = 2
D2D1_EXTEND_MODE_CLAMP: Final[int] = 0
D2D1_GAMMA_2_2: Final[int] = 0
D2D1_FILL_MODE_WINDING: Final[int] = 1
D2D1_FILL_MODE_ALTERNATE: Final[int] = 0
D2D1_FIGURE_BEGIN_FILLED: Final[int] = 0
D2D1_FIGURE_END_OPEN: Final[int] = 0
D2D1_FIGURE_END_CLOSED: Final[int] = 1
D2D1_SWEEP_DIRECTION_CLOCKWISE: Final[int] = 1
D2D1_SWEEP_DIRECTION_COUNTER_CLOCKWISE: Final[int] = 0
D2D1_ARC_SIZE_SMALL: Final[int] = 0
D2D1_ARC_SIZE_LARGE: Final[int] = 1
D2D1_CAP_STYLE_FLAT: Final[int] = 0
D2D1_CAP_STYLE_SQUARE: Final[int] = 1
D2D1_CAP_STYLE_ROUND: Final[int] = 2
D2D1_LINE_JOIN_MITER: Final[int] = 0
D2D1_LINE_JOIN_BEVEL: Final[int] = 1
D2D1_LINE_JOIN_ROUND: Final[int] = 2
D2D1_DASH_STYLE_SOLID: Final[int] = 0
D2D1_DASH_STYLE_DASH: Final[int] = 1
D2D1_DRAW_TEXT_OPTIONS_ENABLE_COLOR_FONT: Final[int] = 4
D2D1_LAYER_OPTIONS_NONE: Final[int] = 0
D2D1_BITMAP_INTERPOLATION_MODE_NEAREST: Final[int] = 0
D2D1_BITMAP_INTERPOLATION_MODE_LINEAR: Final[int] = 1
DXGI_FORMAT_B8G8R8X8_UNORM: Final[int] = 88
DWRITE_FACTORY_TYPE_SHARED: Final[int] = 0
DWRITE_FONT_WEIGHT_NORMAL: Final[int] = 400
DWRITE_FONT_STRETCH_NORMAL: Final[int] = 5
DWRITE_FONT_WEIGHT_MEDIUM: Final[int] = 500
DWRITE_FONT_WEIGHT_SEMI_BOLD: Final[int] = 600
DWRITE_FONT_WEIGHT_BOLD: Final[int] = 700
DWRITE_FONT_WEIGHT_BLACK: Final[int] = 900
DWRITE_FONT_STYLE_NORMAL: Final[int] = 0
DWRITE_FONT_STYLE_ITALIC: Final[int] = 2
DWRITE_TEXT_ALIGNMENT_LEADING: Final[int] = 0
DWRITE_PARAGRAPH_ALIGNMENT_NEAR: Final[int] = 0
DWRITE_WORD_WRAPPING_WRAP: Final[int] = 0
DWRITE_WORD_WRAPPING_NO_WRAP: Final[int] = 1
DWRITE_MEASURING_MODE_NATURAL: Final[int] = 0

# Direct2D 错误码（EndDraw 返回值，unsigned 形式）
# D2DERR_RECREATE_TARGET：底层表面变化（窗口缩放/DPI 变化），需重建 RT 后重绘
# D2DERR_WRONG_RESOURCE_DOMAIN：资源（bitmap/brush）绑定到已重建的 RT 域，需重建 RT 并重绘
# 两者均为窗口调整尺寸期间的预期状态，不视为错误
D2DERR_RECREATE_TARGET: Final[int] = 0x8899000C
D2DERR_WRONG_RESOURCE_DOMAIN: Final[int] = 0x88990015

# DXGI 设备丢失错误码（GPU 重置 / TDR / 驱动升级）：设备链与全部表面失效，
# 必须释放并按新设备重建（与窗口缩放导致的 D2DERR_RECREATE_TARGET 不同）。
DXGI_ERROR_DEVICE_REMOVED: Final[int] = 0x887A0005
DXGI_ERROR_DEVICE_HUNG: Final[int] = 0x887A0006
DXGI_ERROR_DEVICE_RESET: Final[int] = 0x887A0007
DXGI_ERROR_DRIVER_INTERNAL_ERROR: Final[int] = 0x887A0020

_DEVICE_LOST_HRESULTS = frozenset(
    {
        DXGI_ERROR_DEVICE_REMOVED,
        DXGI_ERROR_DEVICE_HUNG,
        DXGI_ERROR_DEVICE_RESET,
        DXGI_ERROR_DRIVER_INTERNAL_ERROR,
    }
)


def is_device_lost_hresult(hr: int) -> bool:
    """是否为设备丢失类 HRESULT（需要重建设备链，而非仅重建渲染目标）"""
    return (hr & 0xFFFFFFFF) in _DEVICE_LOST_HRESULTS


# ==================== Direct2D 结构体 ====================


class D2D1_SIZE_U(Structure):
    _fields_ = [("width", c_uint), ("height", c_uint)]


class D2D1_SIZE_F(Structure):
    _fields_ = [("width", c_float), ("height", c_float)]


class D2D1_POINT_2F(Structure):
    _fields_ = [("x", c_float), ("y", c_float)]


class D2D1_RECT_F(Structure):
    _fields_ = [("left", c_float), ("top", c_float), ("right", c_float), ("bottom", c_float)]


class D2D1_COLOR_F(Structure):
    _fields_ = [("r", c_float), ("g", c_float), ("b", c_float), ("a", c_float)]


class D2D1_PIXEL_FORMAT(Structure):
    _fields_ = [("format", c_uint), ("alphaMode", c_uint)]


class D2D1_BITMAP_PROPERTIES(Structure):
    _fields_ = [
        ("pixelFormat", D2D1_PIXEL_FORMAT),
        ("dpiX", c_float),
        ("dpiY", c_float),
    ]


class D2D1_RECT_U(Structure):
    _fields_ = [("left", c_uint), ("top", c_uint), ("right", c_uint), ("bottom", c_uint)]


class D2D1_RENDER_TARGET_PROPERTIES(Structure):
    _fields_ = [
        ("type", c_uint),
        ("pixelFormat", D2D1_PIXEL_FORMAT),
        ("dpiX", c_float),
        ("dpiY", c_float),
        ("usage", c_uint),
        ("minLevel", c_uint),
    ]


class D2D1_HWND_RENDER_TARGET_PROPERTIES(Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("pixelSize", D2D1_SIZE_U),
        ("presentOptions", c_uint),
    ]


class D2D1_MATRIX_3X2_F(Structure):
    _fields_ = [
        ("_11", c_float),
        ("_12", c_float),
        ("_21", c_float),
        ("_22", c_float),
        ("_31", c_float),
        ("_32", c_float),
    ]


class D2D1_GRADIENT_STOP(Structure):
    _fields_ = [("position", c_float), ("color", D2D1_COLOR_F)]


class D2D1_STROKE_STYLE_PROPERTIES(Structure):
    _fields_ = [
        ("startCap", c_uint),
        ("endCap", c_uint),
        ("dashCap", c_uint),
        ("lineJoin", c_uint),
        ("miterLimit", c_float),
        ("dashStyle", c_uint),
        ("dashOffset", c_float),
    ]


class D2D1_LINEAR_GRADIENT_BRUSH_PROPERTIES(Structure):
    _fields_ = [("startPoint", D2D1_POINT_2F), ("endPoint", D2D1_POINT_2F)]


class D2D1_RADIAL_GRADIENT_BRUSH_PROPERTIES(Structure):
    _fields_ = [
        ("center", D2D1_POINT_2F),
        ("gradientOriginOffset", D2D1_POINT_2F),
        ("radiusX", c_float),
        ("radiusY", c_float),
    ]


class D2D1_LAYER_PARAMETERS(Structure):
    _fields_ = [
        ("contentBounds", D2D1_RECT_F),
        ("geometricMask", c_void_p),
        ("maskAntialiasMode", c_uint),
        ("maskTransform", D2D1_MATRIX_3X2_F),
        ("opacity", c_float),
        ("opacityBrush", c_void_p),
        ("layerOptions", c_uint),
    ]


class D2D1_ARC_SEGMENT(Structure):
    _fields_ = [
        ("point", D2D1_POINT_2F),
        ("size", D2D1_SIZE_F),
        ("rotationAngle", c_float),
        ("sweepDirection", c_uint),
        ("arcSize", c_uint),
    ]


class D2D1_BEZIER_SEGMENT(Structure):
    _fields_ = [
        ("point1", D2D1_POINT_2F),
        ("point2", D2D1_POINT_2F),
        ("point3", D2D1_POINT_2F),
    ]


class DWRITE_TEXT_METRICS(Structure):
    _fields_ = [
        ("left", c_float),
        ("top", c_float),
        ("width", c_float),
        ("widthIncludingTrailingWhitespace", c_float),
        ("height", c_float),
        ("layoutWidth", c_float),
        ("layoutHeight", c_float),
        ("maxBidiReorderingDepth", c_uint),
        ("lineCount", c_uint),
    ]


class DWRITE_TEXT_RANGE(Structure):
    """DWrite 文本区间（用于 SetUnderline / SetStrikethrough 等区间属性）"""

    _fields_ = [
        ("startPosition", c_uint),
        ("length", c_uint),
    ]


class DWRITE_LINE_METRICS(Structure):
    _fields_ = [
        ("length", c_uint),
        ("trailingWhitespaceLength", c_uint),
        ("newlineLength", c_uint),
        ("height", c_float),
        ("baseline", c_float),
        ("isTrimmed", c_int),
    ]


class DWRITE_CLUSTER_METRICS(Structure):
    """DWrite 簇度量结构体

    每个簇（cluster）是文本中不可分割的最小单位，
    可能包含多个字符（如 emoji 序列、连字）。

    位域布局（共 16 位）:
    - canWrapLineAfter: 1 bit
    - isWhitespace: 1 bit
    - isNewline: 1 bit
    - isSoftHyphen: 1 bit
    - isShaped: 1 bit
    - reserved: 11 bits
    """

    _fields_ = [
        ("width", c_float),
        ("length", c_ushort),
        ("_bitfield", c_ushort),
    ]


class PAINTSTRUCT_D2D(Structure):
    _fields_ = [
        ("hdc", wintypes.HDC),
        ("fErase", wintypes.BOOL),
        ("rcPaint", wintypes.RECT),
        ("fRestore", wintypes.BOOL),
        ("fIncUpdate", wintypes.BOOL),
        ("rgbReserved", wintypes.BYTE * 32),
    ]


# ==================== COM vtable 偏移量 ====================


class VTable:
    """COM 接口 vtable 偏移量定义

    每个 COM 接口继承自 IUnknown (3个方法: QueryInterface, AddRef, Release)
    vtable 偏移从 0 开始，每个方法占一个槽位
    """

    class IUnknown:
        QueryInterface = 0
        AddRef = 1
        Release = 2

    class ID2D1Resource:
        GetFactory = 3

    class ID2D1Factory:
        ReloadSystemMetrics = 3
        GetDesktopDpi = 4
        CreateRectangleGeometry = 5
        CreateRoundedRectangleGeometry = 6
        CreateEllipseGeometry = 7
        CreateGeometryGroup = 8
        CreateTransformedGeometry = 9
        CreatePathGeometry = 10
        CreateStrokeStyle = 11
        CreateDrawingStateBlock = 12
        CreateWicBitmapRenderTarget = 13
        CreateHwndRenderTarget = 14
        CreateDxgiSurfaceRenderTarget = 15
        CreateDCRenderTarget = 16

    class ID2D1RenderTarget:
        CreateBitmap = 4
        CreateBitmapFromWicBitmap = 5
        CreateSharedBitmap = 6
        CreateBitmapBrush = 7
        CreateSolidColorBrush = 8
        CreateGradientStopCollection = 9
        CreateLinearGradientBrush = 10
        CreateRadialGradientBrush = 11
        CreateCompatibleRenderTarget = 12
        CreateLayer = 13
        CreateMesh = 14
        DrawLine = 15
        DrawRectangle = 16
        FillRectangle = 17
        DrawRoundedRectangle = 18
        FillRoundedRectangle = 19
        DrawEllipse = 20
        FillEllipse = 21
        DrawGeometry = 22
        FillGeometry = 23
        FillMesh = 24
        FillOpacityMask = 25
        DrawBitmap = 26
        DrawText = 27
        DrawTextLayout = 28
        DrawGlyphRun = 29
        SetTransform = 30
        GetTransform = 31
        SetAntialiasMode = 32
        GetAntialiasMode = 33
        SetTextAntialiasMode = 34
        GetTextAntialiasMode = 35
        SetTextRenderingParams = 36
        GetTextRenderingParams = 37
        SetTags = 38
        GetTags = 39
        PushLayer = 40
        PopLayer = 41
        Flush = 42
        SaveDrawingState = 43
        RestoreDrawingState = 44
        PushAxisAlignedClip = 45
        PopAxisAlignedClip = 46
        Clear = 47
        BeginDraw = 48
        EndDraw = 49
        GetPixelFormat = 50
        SetDpi = 51
        GetDpi = 52
        GetSize = 53
        GetPixelSize = 54
        GetMaximumBitmapSize = 55
        IsSupported = 56

    class ID2D1DCRenderTarget:
        BindDC = 57

    class ID2D1Geometry:
        GetBounds = 4
        GetWidenedBounds = 5
        StrokeContainsPoint = 6
        FillContainsPoint = 7
        CompareWithGeometry = 8
        Simplify = 9
        Tessellate = 10
        CombineWithGeometry = 11
        Outline = 12
        ComputeArea = 13
        ComputeLength = 14
        ComputePointAtLength = 15
        Widen = 16

    class ID2D1PathGeometry:
        Open = 17
        Stream = 18
        GetSegmentCount = 19
        GetFigureCount = 20

    class ID2D1SimplifiedGeometrySink:
        SetFillMode = 3
        SetSegmentFlags = 4
        BeginFigure = 5
        AddLines = 6
        AddBeziers = 7
        EndFigure = 8
        Close = 9

    class ID2D1GeometrySink:
        AddLine = 10
        AddBezier = 11
        AddQuadraticBezier = 12
        AddQuadraticBeziers = 13
        AddArc = 14

    class ID2D1Brush:
        SetOpacity = 4
        SetTransform = 5
        GetOpacity = 6
        GetTransform = 7

    class ID2D1SolidColorBrush:
        SetColor = 8
        GetColor = 9

    class ID2D1StrokeStyle:
        GetStartCap = 4
        GetEndCap = 5
        GetDashCap = 6
        GetMiterLimit = 7
        GetLineJoin = 8
        GetDashOffset = 9
        GetDashStyle = 10
        GetDashesCount = 11
        GetDashes = 12

    class ID2D1GradientStopCollection:
        GetGradientStopCount = 4
        GetGradientStops = 5
        GetColorInterpolationGamma = 6
        GetExtendMode = 7

    class ID2D1HwndRenderTarget:
        CheckWindowState = 57
        ResizeValue = 58  # Resize(UINT32, UINT32)
        Resize = 59  # Resize(const D2D1_SIZE_U&)
        GetHwnd = 60

    class IDWriteFactory:
        GetSystemFontCollection = 3
        CreateCustomFontCollection = 4
        RegisterFontCollectionLoader = 5
        UnregisterFontCollectionLoader = 6
        CreateFontFileReference = 7
        CreateCustomFontFileReference = 8
        CreateFontFace = 9
        CreateRenderingParams = 10
        CreateMonitorRenderingParams = 11
        CreateCustomRenderingParams = 12
        RegisterFontFileLoader = 13
        UnregisterFontFileLoader = 14
        CreateTextFormat = 15
        CreateTypography = 16
        GetGdiInterop = 17
        CreateTextLayout = 18
        CreateGdiCompatibleTextLayout = 19
        CreateEllipsisTrimmingSign = 20
        CreateTextAnalyzer = 21
        CreateNumberSubstitution = 22
        CreateGlyphRunAnalysis = 23

    class IDWriteTextFormat:
        SetTextAlignment = 3
        SetParagraphAlignment = 4
        SetWordWrapping = 5
        SetReadingDirection = 6
        SetFlowDirection = 7
        SetIncrementalTabStop = 8
        SetTrimming = 9
        SetLineSpacing = 10
        GetTextAlignment = 11
        GetParagraphAlignment = 12
        GetWordWrapping = 13
        GetReadingDirection = 14
        GetFlowDirection = 15
        GetIncrementalTabStop = 16
        GetTrimming = 17
        GetLineSpacing = 18
        GetFontCollection = 19
        GetFontFamilyNameLength = 20
        GetFontFamilyName = 21
        GetFontWeight = 22
        GetFontStyle = 23
        GetFontStretch = 24
        GetFontSize = 25
        GetLocaleNameLength = 26
        GetLocaleName = 27

    class IDWriteTextLayout:
        SetMaxWidth = 28
        SetMaxHeight = 29
        SetFontCollection = 30
        SetFontFamilyName = 31
        SetFontWeight = 32
        SetFontStyle = 33
        SetFontStretch = 34
        SetFontSize = 35
        SetUnderline = 36
        SetStrikethrough = 37
        SetDrawingEffect = 38
        SetInlineObject = 39
        SetTypography = 40
        SetLocaleName = 41
        GetMaxWidth = 42
        GetMaxHeight = 43
        GetFontCollection = 44
        GetFontFamilyNameLength = 45
        GetFontFamilyName = 46
        GetFontWeight = 47
        GetFontStyle = 48
        GetFontStretch = 49
        GetFontSize = 50
        GetUnderline = 51
        GetStrikethrough = 52
        GetDrawingEffect = 53
        GetInlineObject = 54
        GetTypography = 55
        GetLocaleNameLength = 56
        GetLocaleName = 57
        Draw = 58
        GetLineMetrics = 59
        GetMetrics = 60
        GetOverhangMetrics = 61
        GetClusterMetrics = 62

    class IWICImagingFactory:
        CreateDecoderFromFilename = 3
        CreateDecoderFromStream = 4
        CreateDecoderFromFileHandle = 5
        CreateComponentInfo = 6
        CreateDecoder = 7
        CreateEncoder = 8
        CreatePalette = 9
        CreateFormatConverter = 10
        CreateBitmapScaler = 11
        CreateBitmapClipper = 12
        CreateBitmapFlipRotator = 13
        CreateStream = 14

    class IWICBitmapDecoder:
        # 注意：IDL 中 QueryCapability/Initialize 位于 GetContainerFormat 之前
        QueryCapability = 3
        Initialize = 4
        GetContainerFormat = 5
        GetDecoderInfo = 6
        CopyPalette = 7
        GetMetadataQueryReader = 8
        GetPreview = 9
        GetColorContexts = 10
        GetThumbnail = 11
        GetFrameCount = 12
        GetFrame = 13

    class IWICBitmapSource:
        GetSize = 3
        GetPixelFormat = 4
        GetResolution = 5
        CopyPalette = 6
        CopyPixels = 7

    class IWICFormatConverter:
        # 继承 IWICBitmapSource（vtable 3~7 同上）
        Initialize = 8
        CanConvert = 9

    class IWICStream:
        # IWICStream 继承 IStream（IUnknown 3 + IStream 11 个方法）
        InitializeFromIStream = 14
        InitializeFromFilename = 15
        InitializeFromMemory = 16
        InitializeFromIStreamRegion = 17


# ==================== COM 方法调用封装 ====================

HRESULT = c_long


def com_release(obj):
    if obj:
        try:
            _call_com(obj, VTable.IUnknown.Release, [c_ulong])
        except Exception:
            pass


def d2d_factory_create_hwnd_render_target(factory, rt_props, hwnd_props, /):
    rt = c_void_p()
    hr = _call_com(
        factory,
        VTable.ID2D1Factory.CreateHwndRenderTarget,
        [
            c_void_p,
            POINTER(D2D1_RENDER_TARGET_PROPERTIES),
            POINTER(D2D1_HWND_RENDER_TARGET_PROPERTIES),
            POINTER(c_void_p),
        ],
        byref(rt_props),
        byref(hwnd_props),
        byref(rt),
    )
    return hr, rt


def d2d_factory_create_dc_render_target(factory, rt_props, /):
    """Create a DC render target for GDI interop (works on Win7+)"""
    rt = c_void_p()
    hr = _call_com(
        factory,
        VTable.ID2D1Factory.CreateDCRenderTarget,
        [c_void_p, POINTER(D2D1_RENDER_TARGET_PROPERTIES), POINTER(c_void_p)],
        byref(rt_props),
        byref(rt),
    )
    return hr, rt


def d2d_dc_rt_bind_dc(rt, hdc, rect, /):
    """Bind a DC render target to a GDI HDC for the given rect"""
    return _call_com(
        rt, VTable.ID2D1DCRenderTarget.BindDC, [c_void_p, c_void_p, POINTER(wintypes.RECT)], hdc, byref(rect)
    )


def d2d_factory_create_path_geometry(factory, /):
    geo = c_void_p()
    hr = _call_com(factory, VTable.ID2D1Factory.CreatePathGeometry, [c_void_p, POINTER(c_void_p)], byref(geo))
    return hr, geo


def d2d_factory_create_stroke_style(factory, props, dashes, dash_count, /):
    ss = c_void_p()
    hr = _call_com(
        factory,
        VTable.ID2D1Factory.CreateStrokeStyle,
        [c_void_p, POINTER(D2D1_STROKE_STYLE_PROPERTIES), POINTER(c_float), c_uint, POINTER(c_void_p)],
        byref(props),
        dashes,
        dash_count,
        byref(ss),
    )
    return hr, ss


def d2d_path_open(path_geo, /):
    sink = c_void_p()
    hr = _call_com(path_geo, VTable.ID2D1PathGeometry.Open, [c_void_p, POINTER(c_void_p)], byref(sink))
    return hr, sink


def d2d_sink_set_fill_mode(sink, mode, /):
    _call_com(sink, VTable.ID2D1SimplifiedGeometrySink.SetFillMode, [c_void_p, c_uint], mode)


def d2d_sink_begin_figure(sink, point, begin, /):
    _call_com(sink, VTable.ID2D1SimplifiedGeometrySink.BeginFigure, [c_void_p, D2D1_POINT_2F, c_uint], point, begin)


def d2d_sink_end_figure(sink, end, /):
    _call_com(sink, VTable.ID2D1SimplifiedGeometrySink.EndFigure, [c_void_p, c_uint], end)


def d2d_sink_add_line(sink, point, /):
    _call_com(sink, VTable.ID2D1GeometrySink.AddLine, [c_void_p, D2D1_POINT_2F], point)


def d2d_sink_add_arc(sink, arc, /):
    _call_com(sink, VTable.ID2D1GeometrySink.AddArc, [c_void_p, POINTER(D2D1_ARC_SEGMENT)], byref(arc))


def d2d_sink_add_bezier(sink, bezier, /):
    _call_com(sink, VTable.ID2D1GeometrySink.AddBezier, [c_void_p, POINTER(D2D1_BEZIER_SEGMENT)], byref(bezier))


def d2d_sink_close(sink, /):
    return _call_com(sink, VTable.ID2D1SimplifiedGeometrySink.Close, [c_void_p])


def d2d_rt_begin_draw(rt, /):
    # BeginDraw 返回 void（MSDN: "void BeginDraw();" — 返回值 None）
    # 错误由 EndDraw 报告，此处不检查返回值
    func_ptr = _get_vtable(rt, VTable.ID2D1RenderTarget.BeginDraw)
    if not func_ptr:
        raise RuntimeError(f"COM vtable entry {VTable.ID2D1RenderTarget.BeginDraw} is null")
    proto = WINFUNCTYPE(None, c_void_p)
    func = ctypes_cast(func_ptr, proto)
    func(rt)


def d2d_rt_end_draw(rt, /):
    tag1 = c_ulonglong()
    tag2 = c_ulonglong()
    hr = _call_com(
        rt,
        VTable.ID2D1RenderTarget.EndDraw,
        [c_void_p, POINTER(c_ulonglong), POINTER(c_ulonglong)],
        byref(tag1),
        byref(tag2),
    )
    return hr


def d2d_rt_clear(rt, color, /):
    _call_com(rt, VTable.ID2D1RenderTarget.Clear, [c_void_p, POINTER(D2D1_COLOR_F)], byref(color))


def d2d_rt_set_antialias_mode(rt, mode, /):
    _call_com(rt, VTable.ID2D1RenderTarget.SetAntialiasMode, [c_void_p, c_uint], mode)


def d2d_rt_set_text_antialias_mode(rt, mode, /):
    _call_com(rt, VTable.ID2D1RenderTarget.SetTextAntialiasMode, [c_void_p, c_uint], mode)


def d2d_rt_create_solid_brush(rt, color, /):
    brush = c_void_p()
    hr = _call_com(
        rt,
        VTable.ID2D1RenderTarget.CreateSolidColorBrush,
        [c_void_p, POINTER(D2D1_COLOR_F), c_void_p, POINTER(c_void_p)],
        byref(color),
        None,
        byref(brush),
    )
    return hr, brush


def d2d_rt_fill_rectangle(rt, rect, brush, /):
    _call_com(
        rt, VTable.ID2D1RenderTarget.FillRectangle, [c_void_p, POINTER(D2D1_RECT_F), c_void_p], byref(rect), brush
    )


def d2d_rt_draw_rectangle(rt, rect, brush, stroke_width, stroke_style, /):
    _call_com(
        rt,
        VTable.ID2D1RenderTarget.DrawRectangle,
        [c_void_p, POINTER(D2D1_RECT_F), c_void_p, c_float, c_void_p],
        byref(rect),
        brush,
        c_float(stroke_width),
        stroke_style,
    )


def d2d_rt_fill_geometry(rt, geometry, brush, transform, /):
    _call_com(
        rt, VTable.ID2D1RenderTarget.FillGeometry, [c_void_p, c_void_p, c_void_p, c_void_p], geometry, brush, transform
    )


def d2d_rt_draw_geometry(rt, geometry, brush, stroke_width, stroke_style, /):
    _call_com(
        rt,
        VTable.ID2D1RenderTarget.DrawGeometry,
        [c_void_p, c_void_p, c_void_p, c_float, c_void_p],
        geometry,
        brush,
        c_float(stroke_width),
        stroke_style,
    )


def d2d_rt_fill_ellipse(rt, center_x, center_y, radius_x, radius_y, brush, /):
    ellipse = D2D1_ELLIPSE(D2D1_POINT_2F(center_x, center_y), radius_x, radius_y)
    _call_com(
        rt, VTable.ID2D1RenderTarget.FillEllipse, [c_void_p, POINTER(D2D1_ELLIPSE), c_void_p], byref(ellipse), brush
    )


def d2d_rt_draw_ellipse(rt, center_x, center_y, radius_x, radius_y, brush, stroke_width, stroke_style, /):
    ellipse = D2D1_ELLIPSE(D2D1_POINT_2F(center_x, center_y), radius_x, radius_y)
    _call_com(
        rt,
        VTable.ID2D1RenderTarget.DrawEllipse,
        [c_void_p, POINTER(D2D1_ELLIPSE), c_void_p, c_float, c_void_p],
        byref(ellipse),
        brush,
        c_float(stroke_width),
        stroke_style,
    )


def d2d_rt_draw_line(rt, p0, p1, brush, stroke_width, stroke_style, /):
    _call_com(
        rt,
        VTable.ID2D1RenderTarget.DrawLine,
        [c_void_p, D2D1_POINT_2F, D2D1_POINT_2F, c_void_p, c_float, c_void_p],
        p0,
        p1,
        brush,
        c_float(stroke_width),
        stroke_style,
    )


def d2d_rt_draw_text(rt, text, text_len, text_format, rect, brush, options, measuring_mode, /):
    text_buf = create_unicode_buffer(text)
    _call_com(
        rt,
        VTable.ID2D1RenderTarget.DrawText,
        [c_void_p, c_void_p, c_uint, c_void_p, POINTER(D2D1_RECT_F), c_void_p, c_uint, c_uint],
        text_buf,
        text_len,
        text_format,
        byref(rect),
        brush,
        options,
        measuring_mode,
    )


def d2d_rt_draw_text_layout(rt, origin, text_layout, brush, options, /):
    _call_com(
        rt,
        VTable.ID2D1RenderTarget.DrawTextLayout,
        [c_void_p, D2D1_POINT_2F, c_void_p, c_void_p, c_uint],
        origin,
        text_layout,
        brush,
        options,
    )


def d2d_rt_set_transform(rt, matrix, /):
    _call_com(rt, VTable.ID2D1RenderTarget.SetTransform, [c_void_p, POINTER(D2D1_MATRIX_3X2_F)], byref(matrix))


def d2d_rt_get_transform(rt, /):
    matrix = D2D1_MATRIX_3X2_F()
    _call_com(rt, VTable.ID2D1RenderTarget.GetTransform, [c_void_p, POINTER(D2D1_MATRIX_3X2_F)], byref(matrix))
    return matrix


def d2d_rt_push_clip(rt, rect, mode, /):
    _call_com(
        rt, VTable.ID2D1RenderTarget.PushAxisAlignedClip, [c_void_p, POINTER(D2D1_RECT_F), c_uint], byref(rect), mode
    )


def d2d_rt_pop_clip(rt, /):
    _call_com(rt, VTable.ID2D1RenderTarget.PopAxisAlignedClip, [c_void_p])


def d2d_rt_create_layer(rt, size_ptr, /):
    layer = c_void_p()
    _call_com(
        rt,
        VTable.ID2D1RenderTarget.CreateLayer,
        [c_void_p, POINTER(D2D1_SIZE_F), POINTER(c_void_p)],
        size_ptr,
        byref(layer),
    )
    return layer


def d2d_rt_push_layer(rt, params, layer, /):
    _call_com(
        rt,
        VTable.ID2D1RenderTarget.PushLayer,
        [c_void_p, POINTER(D2D1_LAYER_PARAMETERS), c_void_p],
        byref(params),
        layer,
    )


def d2d_rt_pop_layer(rt, /):
    _call_com(rt, VTable.ID2D1RenderTarget.PopLayer, [c_void_p])


def d2d_rt_create_bitmap(rt, width, height, pixel_data, pitch, props, /):
    bitmap = c_void_p()
    hr = _call_com(
        rt,
        VTable.ID2D1RenderTarget.CreateBitmap,
        [c_void_p, D2D1_SIZE_U, c_void_p, c_uint, POINTER(D2D1_BITMAP_PROPERTIES), POINTER(c_void_p)],
        D2D1_SIZE_U(width, height),
        pixel_data,
        pitch,
        byref(props),
        byref(bitmap),
    )
    return hr, bitmap


def d2d_rt_draw_bitmap(rt, bitmap, dst_rect, opacity, interp_mode, src_rect, /):
    _call_com(
        rt,
        VTable.ID2D1RenderTarget.DrawBitmap,
        [c_void_p, c_void_p, POINTER(D2D1_RECT_F), c_float, c_uint, POINTER(D2D1_RECT_F)],
        bitmap,
        byref(dst_rect),
        c_float(opacity),
        interp_mode,
        byref(src_rect),
    )


def d2d_rt_create_compatible_render_target(rt, width, height, /):
    bitmap_rt = c_void_p()
    desired_size = D2D1_SIZE_F(width, height)
    hr = _call_com(
        rt,
        VTable.ID2D1RenderTarget.CreateCompatibleRenderTarget,
        [c_void_p, POINTER(D2D1_SIZE_F), c_void_p, c_void_p, c_uint, POINTER(c_void_p)],
        byref(desired_size),
        None,
        None,
        0,
        byref(bitmap_rt),
    )
    return hr, bitmap_rt


def d2d_brt_get_bitmap(bitmap_rt, /):
    bitmap = c_void_p()
    hr = _call_com(bitmap_rt, 57, [c_void_p, POINTER(c_void_p)], byref(bitmap))
    return hr, bitmap


def d2d_rt_set_dpi(rt, dpi_x, dpi_y, /):
    _call_com(rt, VTable.ID2D1RenderTarget.SetDpi, [c_void_p, c_float, c_float], c_float(dpi_x), c_float(dpi_y))


def d2d_rt_resize(rt, size, /):
    _call_com(rt, VTable.ID2D1HwndRenderTarget.Resize, [c_void_p, POINTER(D2D1_SIZE_U)], byref(size))


def d2d_rt_create_gradient_stop_collection(rt, stops, count, gamma, extend_mode, /):
    collection = c_void_p()
    hr = _call_com(
        rt,
        VTable.ID2D1RenderTarget.CreateGradientStopCollection,
        [c_void_p, POINTER(D2D1_GRADIENT_STOP), c_uint, c_uint, c_uint, POINTER(c_void_p)],
        stops,
        count,
        gamma,
        extend_mode,
        byref(collection),
    )
    return hr, collection


def d2d_rt_create_linear_gradient_brush(rt, props, brush_props, stops, brush_out, /):
    hr = _call_com(
        rt,
        VTable.ID2D1RenderTarget.CreateLinearGradientBrush,
        [c_void_p, POINTER(D2D1_LINEAR_GRADIENT_BRUSH_PROPERTIES), c_void_p, c_void_p, POINTER(c_void_p)],
        byref(props),
        brush_props,
        stops,
        byref(brush_out),
    )
    return hr


def d2d_rt_create_radial_gradient_brush(rt, props, brush_props, stops, brush_out, /):
    hr = _call_com(
        rt,
        VTable.ID2D1RenderTarget.CreateRadialGradientBrush,
        [c_void_p, POINTER(D2D1_RADIAL_GRADIENT_BRUSH_PROPERTIES), c_void_p, c_void_p, POINTER(c_void_p)],
        byref(props),
        brush_props,
        stops,
        byref(brush_out),
    )
    return hr


def dw_factory_create_text_format(factory, family, collection, weight, style, stretch, size, locale, out, /):
    family_buf = create_unicode_buffer(family) if family else None
    locale_buf = create_unicode_buffer(locale if locale else "en-US")
    hr = _call_com(
        factory,
        VTable.IDWriteFactory.CreateTextFormat,
        [c_void_p, c_void_p, c_void_p, c_uint, c_uint, c_uint, c_float, c_void_p, POINTER(c_void_p)],
        family_buf,
        collection,
        weight,
        style,
        stretch,
        c_float(size),
        locale_buf,
        byref(out),
    )
    return hr


def dw_factory_create_text_layout(factory, text, length, format, max_width, max_height, out, /):
    text_buf = create_unicode_buffer(text)
    hr = _call_com(
        factory,
        VTable.IDWriteFactory.CreateTextLayout,
        [c_void_p, c_void_p, c_uint, c_void_p, c_float, c_float, POINTER(c_void_p)],
        text_buf,
        length,
        format,
        c_float(max_width),
        c_float(max_height),
        byref(out),
    )
    return hr


def dw_text_format_set_text_alignment(format_obj, alignment, /):
    _call_com(format_obj, VTable.IDWriteTextFormat.SetTextAlignment, [c_void_p, c_uint], alignment)


def dw_text_format_set_paragraph_alignment(format_obj, alignment, /):
    _call_com(format_obj, VTable.IDWriteTextFormat.SetParagraphAlignment, [c_void_p, c_uint], alignment)


def dw_text_format_set_word_wrapping(format_obj, wrapping, /):
    _call_com(format_obj, VTable.IDWriteTextFormat.SetWordWrapping, [c_void_p, c_uint], wrapping)


def dw_text_layout_get_metrics(layout, /):
    metrics = DWRITE_TEXT_METRICS()
    _call_com(layout, VTable.IDWriteTextLayout.GetMetrics, [c_void_p, POINTER(DWRITE_TEXT_METRICS)], byref(metrics))
    return metrics


def dw_text_layout_set_underline(layout, enabled: bool, start: int, length: int, /):
    text_range = DWRITE_TEXT_RANGE(start, length)
    hr = _call_com(
        layout,
        VTable.IDWriteTextLayout.SetUnderline,
        [c_void_p, c_int, DWRITE_TEXT_RANGE],
        c_int(1 if enabled else 0),
        text_range,
    )
    return hr


def dw_text_layout_set_strikethrough(layout, enabled: bool, start: int, length: int, /):
    text_range = DWRITE_TEXT_RANGE(start, length)
    hr = _call_com(
        layout,
        VTable.IDWriteTextLayout.SetStrikethrough,
        [c_void_p, c_int, DWRITE_TEXT_RANGE],
        c_int(1 if enabled else 0),
        text_range,
    )
    return hr


# ==================== WIC（Windows Imaging Component）绑定 ====================
# 用于解码 PNG / JPEG / BMP / GIF / TIFF 等格式（Direct2D 本身不提供解码器）。
# WIC 为 Windows 7+ 系统组件（windowscodecs.dll），无需第三方依赖。

_WIC_GENERIC_READ = 0x80000000
_WIC_DECODE_METADATA_CACHE_ON_LOAD = 1
_WIC_BITMAP_DITHER_TYPE_NONE = 0
_WIC_BITMAP_PALETTE_TYPE_CUSTOM = 0


def _wic_create_decoder_from_filename(factory, path: str, /):
    decoder = c_void_p()
    hr = _call_com(
        factory,
        VTable.IWICImagingFactory.CreateDecoderFromFilename,
        [c_void_p, c_void_p, c_void_p, c_uint, c_uint, POINTER(c_void_p)],
        create_unicode_buffer(path),
        None,
        _WIC_GENERIC_READ,
        _WIC_DECODE_METADATA_CACHE_ON_LOAD,
        byref(decoder),
    )
    return hr, decoder


def _wic_create_decoder_from_stream(factory, stream, /):
    decoder = c_void_p()
    hr = _call_com(
        factory,
        VTable.IWICImagingFactory.CreateDecoderFromStream,
        [c_void_p, c_void_p, c_void_p, c_uint, POINTER(c_void_p)],
        stream,
        None,
        _WIC_DECODE_METADATA_CACHE_ON_LOAD,
        byref(decoder),
    )
    return hr, decoder


def _wic_decoder_get_frame(decoder, index: int = 0, /):
    frame = c_void_p()
    hr = _call_com(
        decoder,
        VTable.IWICBitmapDecoder.GetFrame,
        [c_void_p, c_uint, POINTER(c_void_p)],
        index,
        byref(frame),
    )
    return hr, frame


def _wic_source_get_size(source, /):
    width = c_uint()
    height = c_uint()
    hr = _call_com(
        source,
        VTable.IWICBitmapSource.GetSize,
        [c_void_p, POINTER(c_uint), POINTER(c_uint)],
        byref(width),
        byref(height),
    )
    return hr, width.value, height.value


def _wic_source_copy_pixels(source, buffer, stride: int, buffer_size: int, /):
    hr = _call_com(
        source,
        VTable.IWICBitmapSource.CopyPixels,
        [c_void_p, c_void_p, c_uint, c_uint, c_void_p],
        None,
        stride,
        buffer_size,
        buffer,
    )
    return hr


def _wic_factory_create_format_converter(factory, /):
    converter = c_void_p()
    hr = _call_com(
        factory,
        VTable.IWICImagingFactory.CreateFormatConverter,
        [c_void_p, POINTER(c_void_p)],
        byref(converter),
    )
    return hr, converter


def _wic_factory_create_stream(factory, /):
    stream = c_void_p()
    hr = _call_com(
        factory,
        VTable.IWICImagingFactory.CreateStream,
        [c_void_p, POINTER(c_void_p)],
        byref(stream),
    )
    return hr, stream


def _wic_stream_initialize_from_memory(stream, buffer, size: int, /):
    hr = _call_com(
        stream,
        VTable.IWICStream.InitializeFromMemory,
        [c_void_p, c_void_p, c_uint],
        buffer,
        size,
    )
    return hr


def _wic_converter_initialize(converter, source, pixel_format, /):
    hr = _call_com(
        converter,
        VTable.IWICFormatConverter.Initialize,
        [c_void_p, c_void_p, c_void_p, c_uint, c_void_p, c_double, c_uint],
        source,
        byref(pixel_format),
        _WIC_BITMAP_DITHER_TYPE_NONE,
        None,
        c_double(0.0),
        _WIC_BITMAP_PALETTE_TYPE_CUSTOM,
    )
    return hr


def dw_text_layout_get_line_metrics(layout, max_line_count=256, /):
    actual_count = c_uint()
    line_metrics = (DWRITE_LINE_METRICS * max_line_count)()
    _call_com(
        layout,
        VTable.IDWriteTextLayout.GetLineMetrics,
        [c_void_p, POINTER(DWRITE_LINE_METRICS), c_uint, POINTER(c_uint)],
        line_metrics,
        max_line_count,
        byref(actual_count),
    )
    return list(line_metrics[: actual_count.value])


def dw_text_layout_get_cluster_metrics(layout, max_cluster_count: int, /):
    """获取文本的簇度量信息（单次 COM 调用获取所有簇的宽度）

    Args:
        layout: IDWriteTextLayout 指针
        max_cluster_count: 最大簇数量（通常等于文本长度）

    Returns:
        list[DWRITE_CLUSTER_METRICS]: 簇度量列表（长度为实际簇数）
    """
    actual_count = c_uint()
    if max_cluster_count <= 0:
        # 先查询实际簇数
        _call_com(
            layout,
            VTable.IDWriteTextLayout.GetClusterMetrics,
            [c_void_p, c_void_p, c_uint, POINTER(c_uint)],
            None,
            0,
            byref(actual_count),
        )
        max_cluster_count = actual_count.value
        if max_cluster_count == 0:
            return []

    cluster_metrics = (DWRITE_CLUSTER_METRICS * max_cluster_count)()
    _call_com(
        layout,
        VTable.IDWriteTextLayout.GetClusterMetrics,
        [c_void_p, POINTER(DWRITE_CLUSTER_METRICS), c_uint, POINTER(c_uint)],
        cluster_metrics,
        max_cluster_count,
        byref(actual_count),
    )
    return list(cluster_metrics[: actual_count.value])


class D2D1_ELLIPSE(Structure):
    _fields_ = [
        ("point", D2D1_POINT_2F),
        ("radiusX", c_float),
        ("radiusY", c_float),
    ]


# ==================== Direct2D 全局状态管理 ====================

_d2d_factory = None
_dwrite_factory = None
_d2d_initialized = False
# 进程级工厂引用计数：每个 D2DRenderer（含 DCompRenderer 基类部分）持有一份，
# 最后一个实例 release 时才真正释放工厂。避免多渲染器共存时，先销毁者释放
# 工厂导致后者持有悬空指针。
_d2d_factory_refcount = 0
_factory_lock = threading.Lock()


def _create_direct2d_factories_locked() -> bool:
    """创建进程级工厂（调用方必须持有 _factory_lock）；失败时回滚已创建对象。"""
    global _d2d_factory, _dwrite_factory, _d2d_initialized

    if not DIRECT2D_AVAILABLE:
        return False

    try:
        factory = c_void_p()
        hr = d2d1.D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED, byref(IID_ID2D1Factory), None, byref(factory))
        if hr != 0:
            logger.error("[D2D] D2D1CreateFactory failed: 0x%08X", hr & 0xFFFFFFFF)
            return False

        dw_factory = c_void_p()
        hr = dwrite.DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED, byref(IID_IDWriteFactory), byref(dw_factory))
        if hr != 0:
            logger.error("[D2D] DWriteCreateFactory failed: 0x%08X", hr & 0xFFFFFFFF)
            com_release(factory)
            return False

        _d2d_factory = factory
        _dwrite_factory = dw_factory
        _d2d_initialized = True
        logger.info("[D2D] Direct2D + DirectWrite initialized successfully")
        return True
    except Exception as e:
        logger.error("[D2D] Initialization failed: %s", e)
        return False


def _destroy_direct2d_factories_locked() -> None:
    """释放进程级工厂（调用方必须持有 _factory_lock）。"""
    global _d2d_factory, _dwrite_factory, _d2d_initialized

    if _d2d_factory:
        com_release(_d2d_factory)
        _d2d_factory = None
    if _dwrite_factory:
        com_release(_dwrite_factory)
        _dwrite_factory = None
    _d2d_initialized = False


def initialize_direct2d() -> bool:
    """确保进程级工厂已初始化（不持有引用）。

    兼容既有调用方（DComp 设备链创建、测试直接构造 `D2DPath` 等）。
    渲染器实例必须使用 ``acquire_direct2d_factories()`` /
    ``release_direct2d_factories()`` 配对持有生命周期引用。
    """
    with _factory_lock:
        if _d2d_initialized:
            return True
        return _create_direct2d_factories_locked()


def acquire_direct2d_factories() -> bool:
    """初始化并持有一次进程级工厂引用（引用计数 +1）。"""
    global _d2d_factory_refcount

    with _factory_lock:
        if not _d2d_initialized and not _create_direct2d_factories_locked():
            return False
        _d2d_factory_refcount += 1
        return True


def release_direct2d_factories() -> bool:
    """释放一次工厂引用；最后一个引用释放时才关闭工厂。

    Returns:
        True 表示本次调用真正关闭了工厂，False 表示仍有其他持有者
        （或计数已为 0，属于无配对 acquire 的误用，仅记录 warning）。
    """
    global _d2d_factory_refcount

    with _factory_lock:
        if _d2d_factory_refcount <= 0:
            logger.warning("[D2D] release_direct2d_factories without matching acquire; ignored")
            return False
        _d2d_factory_refcount -= 1
        if _d2d_factory_refcount > 0:
            return False
        _destroy_direct2d_factories_locked()
        logger.info("[D2D] Direct2D shutdown complete")
        return True


def shutdown_direct2d() -> None:
    """强制关闭进程级工厂（测试/进程退出兜底）。

    渲染器实例正常销毁必须走 ``release_direct2d_factories()``，否则会破坏
    其他存活实例持有的工厂引用。
    """
    global _d2d_factory_refcount

    with _factory_lock:
        _d2d_factory_refcount = 0
        _destroy_direct2d_factories_locked()


# ==================== Direct2D Path 实现 ====================


class D2DPath(Path):
    """Direct2D 路径实现，使用 ID2D1PathGeometry"""

    def __init__(self, custom_scale=1.0):
        self._custom_scale = custom_scale
        self._scale = custom_scale
        self._geometry = None
        self._sink = None
        self._figure_open = False
        self._current_x = 0.0
        self._current_y = 0.0
        self._disposed = False
        self._last_figure_closed = False  # 跟踪最后一个 figure 是否以 close() 结束

        hr, geo = d2d_factory_create_path_geometry(_d2d_factory)
        if hr != 0:
            raise RuntimeError(f"CreatePathGeometry failed: 0x{hr & 0xFFFFFFFF:08X}")
        self._geometry = geo

        hr, sink = d2d_path_open(geo)
        if hr != 0:
            raise RuntimeError(f"PathGeometry::Open failed: 0x{hr & 0xFFFFFFFF:08X}")
        self._sink = sink

        d2d_sink_set_fill_mode(self._sink, D2D1_FILL_MODE_WINDING)

    def _s(self, value):
        return value * self._scale

    def move_to(self, x: float, y: float):
        if self._figure_open:
            d2d_sink_end_figure(
                self._sink, D2D1_FIGURE_END_CLOSED if self._last_figure_closed else D2D1_FIGURE_END_OPEN
            )
        self._current_x = x
        self._current_y = y
        d2d_sink_begin_figure(self._sink, D2D1_POINT_2F(x * self._scale, y * self._scale), D2D1_FIGURE_BEGIN_FILLED)
        self._figure_open = True
        self._last_figure_closed = False

    def line_to(self, x: float, y: float):
        if not self._figure_open:
            self.move_to(x, y)
            return
        self._current_x = x
        self._current_y = y
        d2d_sink_add_line(self._sink, D2D1_POINT_2F(x * self._scale, y * self._scale))

    def arc_to(self, rect: Rect, start_angle: float, sweep_angle: float):
        cx = rect.x + rect.width / 2
        cy = rect.y + rect.height / 2
        rx = rect.width / 2
        ry = rect.height / 2

        start_rad = math.radians(start_angle)
        start_x = cx + rx * math.cos(start_rad)
        start_y = cy + ry * math.sin(start_rad)

        if not self._figure_open:
            self.move_to(start_x, start_y)
        else:
            self.line_to(start_x, start_y)

        end_rad = math.radians(start_angle + sweep_angle)
        end_x = cx + rx * math.cos(end_rad)
        end_y = cy + ry * math.sin(end_rad)

        sweep_dir = D2D1_SWEEP_DIRECTION_CLOCKWISE if sweep_angle > 0 else D2D1_SWEEP_DIRECTION_COUNTER_CLOCKWISE
        arc_sz = D2D1_ARC_SIZE_LARGE if abs(sweep_angle) > 180 else D2D1_ARC_SIZE_SMALL

        s = self._scale
        d2d_sink_add_arc(
            self._sink,
            D2D1_ARC_SEGMENT(D2D1_POINT_2F(end_x * s, end_y * s), D2D1_SIZE_F(rx * s, ry * s), 0.0, sweep_dir, arc_sz),
        )
        self._current_x = end_x
        self._current_y = end_y

    def bezier_to(
        self, control1_x: float, control1_y: float, control2_x: float, control2_y: float, end_x: float, end_y: float
    ):
        if not self._figure_open:
            self.move_to(control1_x, control1_y)
        s = self._scale
        d2d_sink_add_bezier(
            self._sink,
            D2D1_BEZIER_SEGMENT(
                D2D1_POINT_2F(control1_x * s, control1_y * s),
                D2D1_POINT_2F(control2_x * s, control2_y * s),
                D2D1_POINT_2F(end_x * s, end_y * s),
            ),
        )
        self._current_x = end_x
        self._current_y = end_y

    def add_rect(self, rect: Rect, radius: float = 0.0):
        if radius > 0:
            self.move_to(rect.x + radius, rect.y)
            self.line_to(rect.x + rect.width - radius, rect.y)
            s = self._scale
            d2d_sink_add_arc(
                self._sink,
                D2D1_ARC_SEGMENT(
                    D2D1_POINT_2F((rect.x + rect.width) * s, (rect.y + radius) * s),
                    D2D1_SIZE_F(radius * s, radius * s),
                    90.0,
                    D2D1_SWEEP_DIRECTION_CLOCKWISE,
                    D2D1_ARC_SIZE_SMALL,
                ),
            )
            self.line_to(rect.x + rect.width, rect.y + rect.height - radius)
            d2d_sink_add_arc(
                self._sink,
                D2D1_ARC_SEGMENT(
                    D2D1_POINT_2F((rect.x + rect.width - radius) * s, (rect.y + rect.height) * s),
                    D2D1_SIZE_F(radius * s, radius * s),
                    90.0,
                    D2D1_SWEEP_DIRECTION_CLOCKWISE,
                    D2D1_ARC_SIZE_SMALL,
                ),
            )
            self.line_to(rect.x + radius, rect.y + rect.height)
            d2d_sink_add_arc(
                self._sink,
                D2D1_ARC_SEGMENT(
                    D2D1_POINT_2F(rect.x * s, (rect.y + rect.height - radius) * s),
                    D2D1_SIZE_F(radius * s, radius * s),
                    90.0,
                    D2D1_SWEEP_DIRECTION_CLOCKWISE,
                    D2D1_ARC_SIZE_SMALL,
                ),
            )
            self.line_to(rect.x, rect.y + radius)
            d2d_sink_add_arc(
                self._sink,
                D2D1_ARC_SEGMENT(
                    D2D1_POINT_2F((rect.x + radius) * s, rect.y * s),
                    D2D1_SIZE_F(radius * s, radius * s),
                    90.0,
                    D2D1_SWEEP_DIRECTION_CLOCKWISE,
                    D2D1_ARC_SIZE_SMALL,
                ),
            )
        else:
            self.move_to(rect.x, rect.y)
            self.line_to(rect.x + rect.width, rect.y)
            self.line_to(rect.x + rect.width, rect.y + rect.height)
            self.line_to(rect.x, rect.y + rect.height)

    def add_ellipse(self, rect: Rect):
        cx = rect.x + rect.width / 2
        cy = rect.y + rect.height / 2
        rx = rect.width / 2
        ry = rect.height / 2
        self.move_to(cx + rx, cy)
        d2d_sink_add_arc(
            self._sink,
            D2D1_ARC_SEGMENT(
                D2D1_POINT_2F(self._s(cx - rx), self._s(cy)),
                D2D1_SIZE_F(self._s(rx), self._s(ry)),
                180.0,
                D2D1_SWEEP_DIRECTION_CLOCKWISE,
                D2D1_ARC_SIZE_SMALL,
            ),
        )
        d2d_sink_add_arc(
            self._sink,
            D2D1_ARC_SEGMENT(
                D2D1_POINT_2F(self._s(cx + rx), self._s(cy)),
                D2D1_SIZE_F(self._s(rx), self._s(ry)),
                180.0,
                D2D1_SWEEP_DIRECTION_CLOCKWISE,
                D2D1_ARC_SIZE_SMALL,
            ),
        )

    def add_polygon(self, points: list):
        if not points:
            return
        self.move_to(points[0][0], points[0][1])
        for px, py in points[1:]:
            self.line_to(px, py)

    def close(self):
        if self._figure_open:
            d2d_sink_end_figure(self._sink, D2D1_FIGURE_END_CLOSED)
            self._figure_open = False
            self._last_figure_closed = True

    def _finalize(self):
        if self._figure_open:
            d2d_sink_end_figure(
                self._sink, D2D1_FIGURE_END_CLOSED if self._last_figure_closed else D2D1_FIGURE_END_OPEN
            )
            self._figure_open = False
        if self._sink:
            d2d_sink_close(self._sink)
            com_release(self._sink)
            self._sink = None

    def dispose(self):
        if self._disposed:
            return
        if self._sink:
            try:
                self._finalize()
            except Exception:
                pass
        if self._geometry:
            com_release(self._geometry)
            self._geometry = None
        self._disposed = True


# ==================== Direct2D GraphicsContext 实现 ====================


def _utf16_len(text: str) -> int:
    """返回文本的 UTF-16 代码单元数（DirectWrite 需要此值，不是 Python 的 len()）"""
    return len(text.encode("utf-16-le")) // 2


def _load_image_bytes(image_data):
    if isinstance(image_data, bytes):
        return image_data
    if isinstance(image_data, str):
        try:
            with open(image_data, "rb") as f:
                return f.read()
        except Exception:
            return None
    return None


def _parse_bmp_to_bgra(bmp_bytes):
    if len(bmp_bytes) < 54:
        return 0, 0, b""
    if bmp_bytes[0:2] != b"BM":
        return 0, 0, b""

    data_offset = struct.unpack_from("<I", bmp_bytes, 10)[0]
    struct.unpack_from("<I", bmp_bytes, 14)[0]
    width = struct.unpack_from("<i", bmp_bytes, 18)[0]
    height = abs(struct.unpack_from("<i", bmp_bytes, 22)[0])
    top_down = struct.unpack_from("<i", bmp_bytes, 22)[0] < 0
    bpp = struct.unpack_from("<H", bmp_bytes, 28)[0]
    compression = struct.unpack_from("<I", bmp_bytes, 30)[0]

    if compression != 0:
        return width, height, b""

    row_size = ((width * bpp + 31) // 32) * 4
    pixel_data = bmp_bytes[data_offset : data_offset + row_size * height]
    bgra = bytearray()

    if bpp == 32:
        for row_idx in range(height):
            src_row_start = (height - 1 - row_idx) * row_size if not top_down else row_idx * row_size
            for x in range(width):
                off = src_row_start + x * 4
                b, g, r, a = pixel_data[off], pixel_data[off + 1], pixel_data[off + 2], pixel_data[off + 3]
                if a == 0:
                    a = 255
                bgra.extend([b, g, r, a])
    elif bpp == 24:
        for row_idx in range(height):
            src_row_start = (height - 1 - row_idx) * row_size if not top_down else row_idx * row_size
            for x in range(width):
                off = src_row_start + x * 3
                b, g, r = pixel_data[off], pixel_data[off + 1], pixel_data[off + 2]
                bgra.extend([b, g, r, 255])
    else:
        return 0, 0, b""

    return width, height, bytes(bgra)


# ==================== 图像解码与缓存 key ====================

_wic_factory = None
_wic_failed = False


def _get_wic_factory():
    """懒创建 WIC 成像工厂（进程级单例）。初始化失败后不再重试。"""
    global _wic_factory, _wic_failed
    if _wic_factory is not None or _wic_failed:
        return _wic_factory
    # WIC 工厂为进程级单例：创建线程持有 COM 套间引用直到进程退出
    if not acquire_com_apartment():
        _wic_failed = True
        logger.warning("[D2D] COM apartment unavailable for WIC imaging factory")
        return None
    try:
        ole32 = windll.ole32
        ole32.CoCreateInstance.argtypes = [c_void_p, c_void_p, c_uint, c_void_p, POINTER(c_void_p)]
        ole32.CoCreateInstance.restype = c_long

        factory = c_void_p()
        hr = ole32.CoCreateInstance(
            byref(CLSID_WICImagingFactory), None, 1, byref(IID_IWICImagingFactory), byref(factory)
        )
        if hr != 0 or not factory:
            _wic_failed = True
            release_com_apartment()
            logger.warning("[D2D] WIC imaging factory unavailable: 0x%08X", hr & 0xFFFFFFFF)
            return None
        _wic_factory = factory
        return _wic_factory
    except Exception as e:
        _wic_failed = True
        release_com_apartment()
        logger.debug("[D2D] WIC init failed: %s", e)
        return None


def _wic_open_frame(image_data):
    """打开 WIC 解码器并取出第 0 帧。

    Returns:
        (factory, frame, keepalive) —— keepalive 为 bytes 输入时保持存活的缓冲区；
        失败返回 (None, None, None)。
        调用方必须在用完后 com_release(frame)。

    Note:
        decoder/stream 在返回前已释放：frame 持有必要的解码状态引用。
    """
    factory = _get_wic_factory()
    if factory is None:
        return None, None, None

    decoder = None
    stream = None
    keepalive = None
    frame = None
    try:
        if isinstance(image_data, str):
            hr, decoder = _wic_create_decoder_from_filename(factory, image_data)
        elif isinstance(image_data, bytes) and image_data:
            hr, stream = _wic_factory_create_stream(factory)
            if hr != 0 or not stream:
                return None, None, None
            keepalive = (c_ubyte * len(image_data)).from_buffer_copy(image_data)
            hr = _wic_stream_initialize_from_memory(stream, keepalive, len(image_data))
            if hr != 0:
                return None, None, None
            hr, decoder = _wic_create_decoder_from_stream(factory, stream)
        else:
            return None, None, None

        if hr != 0 or not decoder:
            return None, None, None
        hr, frame = _wic_decoder_get_frame(decoder)
        if hr != 0 or not frame:
            return None, None, None
        return factory, frame, keepalive
    except Exception as e:
        logger.debug("[D2D] WIC open frame failed: %s", e)
        if frame:
            com_release(frame)
        return None, None, None
    finally:
        if decoder:
            com_release(decoder)
        if stream:
            com_release(stream)


def _wic_read_image_size(image_data):
    """通过 WIC 读取图像自然尺寸；失败返回 None。"""
    factory, frame, _keepalive = _wic_open_frame(image_data)
    if frame is None:
        return None
    try:
        hr, width, height = _wic_source_get_size(frame)
        if hr != 0 or width <= 0 or height <= 0:
            return None
        return (float(width), float(height))
    except Exception as e:
        logger.debug("[D2D] WIC read size failed: %s", e)
        return None
    finally:
        com_release(frame)


def _wic_decode_image(image_data):
    """通过 WIC 解码为预乘 BGRA；失败返回 None。

    Returns:
        (width, height, bgra_bytes) 或 None
    """
    factory, frame, _keepalive = _wic_open_frame(image_data)
    if frame is None:
        return None
    converter = None
    try:
        hr, converter = _wic_factory_create_format_converter(factory)
        if hr != 0 or not converter:
            return None
        hr = _wic_converter_initialize(converter, frame, GUID_WICPixelFormat32bppPBGRA)
        if hr != 0:
            return None
        hr, width, height = _wic_source_get_size(converter)
        if hr != 0 or width <= 0 or height <= 0:
            return None
        stride = width * 4
        buffer_size = stride * height
        pixel_buffer = (c_ubyte * buffer_size)()
        hr = _wic_source_copy_pixels(converter, pixel_buffer, stride, buffer_size)
        if hr != 0:
            return None
        return (width, height, bytes(pixel_buffer))
    except Exception as e:
        logger.debug("[D2D] WIC decode failed: %s", e)
        return None
    finally:
        if converter:
            com_release(converter)
        com_release(frame)


def _parse_bmp_size(bmp_bytes):
    """从 BMP 文件头读取宽高；失败返回 (0, 0)。"""
    if len(bmp_bytes) < 26 or bmp_bytes[0:2] != b"BM":
        return 0, 0
    width = struct.unpack_from("<i", bmp_bytes, 18)[0]
    height = abs(struct.unpack_from("<i", bmp_bytes, 22)[0])
    return width, height


def _decode_image(image_data):
    """解码图像为预乘 BGRA（WIC 优先，BMP 纯 Python 回退）。

    Returns:
        (width, height, bgra_bytes)；失败返回 (0, 0, b"")
    """
    result = _wic_decode_image(image_data)
    if result is not None:
        return result
    bmp_bytes = _load_image_bytes(image_data)
    if bmp_bytes is None:
        return 0, 0, b""
    return _parse_bmp_to_bgra(bmp_bytes)


def _read_image_size(image_data):
    """读取图像自然尺寸（WIC 优先，BMP 头回退）。

    Returns:
        (width, height)（浮点数）；失败返回 (0.0, 0.0)
    """
    size = _wic_read_image_size(image_data)
    if size is not None:
        return size
    bmp_bytes = _load_image_bytes(image_data)
    if bmp_bytes is None:
        return (0.0, 0.0)
    width, height = _parse_bmp_size(bmp_bytes)
    if width <= 0 or height <= 0:
        return (0.0, 0.0)
    return (float(width), float(height))


class _ImageKeyCache:
    """图像缓存 key 生成器（路径按 mtime、bytes 按内容指纹）。

    - 路径输入：``(abspath, mtime_ns, size)``，文件修改后自动失效
    - bytes 输入：首次遇到对象时计算 blake2b 指纹并缓存；
      映射持有 bytes 强引用（最多 16 个），杜绝 ``id()`` 复用导致的误判，
      也避免大字节流每帧重复哈希
    """

    def __init__(self, max_entries: int = 16):
        self._entries: "OrderedDict[int, tuple]" = OrderedDict()
        self._max_entries = max(1, max_entries)

    def key_for(self, image_data):
        if isinstance(image_data, str):
            try:
                st = os.stat(image_data)
            except OSError:
                return None
            return ("path", os.path.abspath(image_data), st.st_mtime_ns, st.st_size)
        if isinstance(image_data, bytes) and image_data:
            obj_id = id(image_data)
            entry = self._entries.get(obj_id)
            if entry is not None and entry[0] is image_data:
                self._entries.move_to_end(obj_id)
                return entry[1]
            key = ("bytes", hashlib.blake2b(image_data, digest_size=16).digest())
            self._entries[obj_id] = (image_data, key)
            self._entries.move_to_end(obj_id)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
            return key
        return None


class D2DGraphicsContext(IGraphicsContext):
    """Direct2D 图形上下文实现"""

    def __init__(
        self,
        render_target,
        dpi_scale: float = 1.0,
        window_handle=None,
        width=0,
        height=0,
        custom_scale: float = 1.0,
        bitmap_cache: dict = None,
        brushes_cache: dict = None,
        strokes_cache: dict = None,
        text_formats_cache: dict = None,
        text_layouts_cache: "Optional[LruCache]" = None,
        image_cache: dict = None,
        image_key_cache: "_ImageKeyCache" = None,
    ):
        self.render_target = render_target
        self.dpi_scale = dpi_scale
        self._custom_scale = custom_scale
        self._scale = custom_scale
        self.window_handle = window_handle
        self.width = width
        self.height = height

        self._global_opacity = 1.0
        self._state_stack = []
        self._clip_stack = []

        # 变换镜像：Python 侧维护 RT 当前 2D 变换 (m11, m12, m21, m22, m31, m32)，
        # 避免 save/translate/restore 每次都走 COM GetTransform/SetTransform
        # （每个组件绘制原为 5 次 COM 调用，镜像后通常 ≤2 次，且相同变换直接跳过）。
        # 安全性：仅本类方法（save/restore/translate/rotate/scale/set_transform）会
        # 修改 RT 变换；创建时读取一次实际值，保证与 RT 状态一致。
        self._cur_transform: Tuple[float, float, float, float, float, float] = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
        if self.render_target:
            m0 = d2d_rt_get_transform(self.render_target)
            self._cur_transform = (m0._11, m0._12, m0._21, m0._22, m0._31, m0._32)

        # 缓存生命周期由 D2DRenderer 统一管理，避免每帧 dispose 重建 COM 资源：
        # - brushes: 绑定到具体 RT，按窗口存储；RT 重建时清空，cleanup(hwnd) 时释放
        # - strokes / text_formats / text_layouts: 工厂级对象
        #   （_d2d_factory / _dwrite_factory 创建），跨 RT 共享，仅在 shutdown 时释放
        # 未传入（如 create_bitmap_cache 内部临时上下文）时使用临时空字典，
        # 此时 _owns_*_cache=True，dispose 时由上下文自身释放。
        self._cached_brushes = brushes_cache if brushes_cache is not None else {}
        self._cached_strokes = strokes_cache if strokes_cache is not None else {}
        self._cached_text_formats = text_formats_cache if text_formats_cache is not None else {}
        # IDWriteTextLayout 也是 factory-bound（由 IDWriteFactory.CreateTextLayout 创建），
        # 不绑定到具体 RT，可跨 RT 共享。缓存以 LRU 限制内存占用。
        self._cached_text_layouts = text_layouts_cache if text_layouts_cache is not None else LruCache(
            max_size=1024, on_evict=com_release
        )
        self._owns_brush_cache = brushes_cache is None
        self._owns_stroke_cache = strokes_cache is None
        self._owns_text_format_cache = text_formats_cache is None
        self._owns_text_layout_cache = text_layouts_cache is None
        self._bitmap_cache = bitmap_cache if bitmap_cache is not None else {}
        # 图像位图缓存（key -> (w, h, bitmap)）：bitmap 绑定到当前 RT 的资源域，
        # RT 重建时必须由渲染器统一清空；未传入（临时上下文）时使用独立空缓存。
        # image_key_cache 负责生成稳定 key（bytes 按内容指纹，避免每帧重复哈希）。
        self._image_cache = image_cache if image_cache is not None else {}
        self._image_key_cache = image_key_cache

        if self.render_target:
            d2d_rt_set_antialias_mode(self.render_target, D2D1_ANTIALIAS_MODE_PER_PRIMITIVE)
            d2d_rt_set_text_antialias_mode(self.render_target, D2D1_TEXT_ANTIALIAS_MODE_CLEARTYPE)

    def _s(self, value: float) -> float:
        return value * self._scale

    def _to_d2d_rect(self, rect) -> D2D1_RECT_F:
        s = self._scale
        return D2D1_RECT_F(rect.x * s, rect.y * s, (rect.x + rect.width) * s, (rect.y + rect.height) * s)

    def _color_to_d2d(self, color: Color) -> D2D1_COLOR_F:
        effective_alpha = (color.a / 255.0) * self._global_opacity
        return D2D1_COLOR_F(color.r / 255.0, color.g / 255.0, color.b / 255.0, effective_alpha)

    def _get_solid_brush(self, color: Color) -> c_void_p:
        key = (color.r, color.g, color.b, color.a, int(self._global_opacity * 255))
        if (existing := self._cached_brushes.get(key)) is not None:
            return existing

        d2d_color = self._color_to_d2d(color)
        hr, brush = d2d_rt_create_solid_brush(self.render_target, d2d_color)
        if hr != 0:
            raise RuntimeError(f"CreateSolidColorBrush failed: 0x{hr & 0xFFFFFFFF:08X}")
        self._cached_brushes[key] = brush
        return brush

    def _get_text_format(self, font: Font, family: str = None) -> c_void_p:
        if family is None:
            family = font.family
        key = (family, font.size, font.weight, font.italic)
        if (existing := self._cached_text_formats.get(key)) is not None:
            return existing

        weight = _DWRITE_WEIGHT_MAP.get(font.weight, DWRITE_FONT_WEIGHT_NORMAL)
        style = DWRITE_FONT_STYLE_ITALIC if font.italic else DWRITE_FONT_STYLE_NORMAL

        text_format = c_void_p()
        hr = dw_factory_create_text_format(
            _dwrite_factory, family, None, weight, style, DWRITE_FONT_STRETCH_NORMAL, font.size, "", text_format
        )
        if hr != 0:
            hr = dw_factory_create_text_format(
                _dwrite_factory,
                "Microsoft YaHei",
                None,
                weight,
                style,
                DWRITE_FONT_STRETCH_NORMAL,
                font.size,
                "",
                text_format,
            )
        if hr != 0:
            raise RuntimeError(f"CreateTextFormat failed: 0x{hr & 0xFFFFFFFF:08X}")

        dw_text_format_set_text_alignment(text_format, DWRITE_TEXT_ALIGNMENT_LEADING)
        dw_text_format_set_paragraph_alignment(text_format, DWRITE_PARAGRAPH_ALIGNMENT_NEAR)
        dw_text_format_set_word_wrapping(text_format, DWRITE_WORD_WRAPPING_NO_WRAP)

        self._cached_text_formats[key] = text_format
        return text_format

    @staticmethod
    def _cap_style_to_d2d(linecap: Literal["round", "flat", "square"]):
        mapping = {"round": D2D1_CAP_STYLE_ROUND, "flat": D2D1_CAP_STYLE_FLAT, "square": D2D1_CAP_STYLE_SQUARE}
        return mapping.get(linecap, D2D1_CAP_STYLE_ROUND)

    @staticmethod
    def _join_style_to_d2d(linejoin: Literal["round", "miter", "bevel"]):
        mapping = {"round": D2D1_LINE_JOIN_ROUND, "miter": D2D1_LINE_JOIN_MITER, "bevel": D2D1_LINE_JOIN_BEVEL}
        return mapping.get(linejoin, D2D1_LINE_JOIN_ROUND)

    def _get_stroke_style(
        self,
        linecap: Literal["round", "flat", "square"] = "round",
        linejoin: Literal["round", "miter", "bevel"] = "round",
        dash: bool = False,
    ):
        cap = self._cap_style_to_d2d(linecap)
        join = self._join_style_to_d2d(linejoin)
        dash_style = D2D1_DASH_STYLE_DASH if dash else D2D1_DASH_STYLE_SOLID
        key = (cap, join, dash_style)
        if (existing := self._cached_strokes.get(key)) is not None:
            return existing

        props = D2D1_STROKE_STYLE_PROPERTIES(cap, cap, cap, join, 10.0, dash_style, 0.0)
        hr, ss = d2d_factory_create_stroke_style(_d2d_factory, props, None, 0)
        if hr != 0:
            return None
        self._cached_strokes[key] = ss
        return ss

    def _get_round_stroke_style(self):
        return self._get_stroke_style("round", "round")

    def _get_dash_stroke_style(self):
        return self._get_stroke_style("flat", "miter", dash=True)

    def _create_rounded_rect_geometry(self, rect: Rect, radius: float):
        path = D2DPath(self._custom_scale)
        path.add_rect(rect, radius)
        path.close()
        path._finalize()
        geometry = path._geometry
        path._geometry = None
        path._disposed = True
        return geometry

    def clear(self, color: Color):
        if not self.render_target:
            return
        d2d_color = self._color_to_d2d(color)
        d2d_rt_clear(self.render_target, d2d_color)

    def draw_rectangle(
        self,
        rect: Rect,
        fill_color: Optional[Color] = None,
        border_color: Optional[Color] = None,
        border_width: float = 1.0,
        radius: float = 0.0,
        dash: bool = False,
    ):
        if not self.render_target:
            return

        stroke = self._get_dash_stroke_style() if dash else self._get_round_stroke_style()

        if radius > 0:
            geometry = self._create_rounded_rect_geometry(rect, radius)
            try:
                if fill_color:
                    brush = self._get_solid_brush(fill_color)
                    d2d_rt_fill_geometry(self.render_target, geometry, brush, None)
                if border_color:
                    brush = self._get_solid_brush(border_color)
                    d2d_rt_draw_geometry(self.render_target, geometry, brush, self._s(border_width), stroke)
            finally:
                com_release(geometry)
        else:
            d2d_rect = self._to_d2d_rect(rect)
            if fill_color:
                brush = self._get_solid_brush(fill_color)
                d2d_rt_fill_rectangle(self.render_target, d2d_rect, brush)
            if border_color:
                brush = self._get_solid_brush(border_color)
                d2d_rt_draw_rectangle(self.render_target, d2d_rect, brush, self._s(border_width), stroke)

    def draw_text(self, text: str, rect: Rect, font: Font, color: Color):
        """绘制文本（使用 DirectWrite TextLayout + DrawTextLayout，支持字体回退）

        性能优化：IDWriteTextLayout 是 factory-bound 对象，创建开销较大（涉及文本分析、
        字形分簇等）。此处按 (text, family, size, weight, italic, max_w, max_h) 缓存
        TextLayout，命中后直接 DrawTextLayout，避免每帧重复创建/释放 COM 对象。
        """
        if not text or not self.render_target:
            return

        segments = _split_text_by_font(text, font)
        brush = self._get_solid_brush(color)
        s = self._scale

        x = rect.left * s
        max_x = (rect.x + rect.width) * s
        target_h = rect.height * s

        scaled_font = Font(size=font.size * s, weight=font.weight, italic=font.italic, family=font.family)
        text_options = D2D1_DRAW_TEXT_OPTIONS_ENABLE_COLOR_FONT if _WIN81_PLUS else 0

        for seg_family, seg_text in segments:
            text_format = self._get_text_format(scaled_font, seg_family)
            max_w = max_x - x
            if max_w <= 0:
                break

            # 缓存 key：max_w/max_h 取整以提升命中率（亚像素差异对布局无影响）
            max_w_int = int(max_w)
            max_h_int = int(target_h)
            cache_key = (
                seg_text,
                seg_family,
                scaled_font.size,
                scaled_font.weight,
                scaled_font.italic,
                font.underline,
                font.strikeout,
                max_w_int,
                max_h_int,
            )

            text_layout = self._cached_text_layouts.get(cache_key)
            if text_layout is None:
                new_layout = c_void_p()
                hr = dw_factory_create_text_layout(
                    _dwrite_factory, seg_text, _utf16_len(seg_text), text_format, max_w, target_h, new_layout
                )
                if hr != 0:
                    continue
                if font.underline or font.strikeout:
                    full_range = _utf16_len(seg_text)
                    if font.underline:
                        dw_text_layout_set_underline(new_layout, True, 0, full_range)
                    if font.strikeout:
                        dw_text_layout_set_strikethrough(new_layout, True, 0, full_range)
                self._cached_text_layouts.set(cache_key, new_layout)
                text_layout = new_layout

            metrics = dw_text_layout_get_metrics(text_layout)
            layout_w = metrics.widthIncludingTrailingWhitespace
            layout_h = metrics.height

            origin_y = rect.top * s + (target_h - layout_h) / 2.0

            d2d_rt_draw_text_layout(
                self.render_target, D2D1_POINT_2F(x, origin_y), text_layout, brush, text_options
            )

            x += layout_w

    def _measure_text_with_format(self, text: str, text_format) -> Tuple[float, float]:
        """使用指定的 text_format 测量文本尺寸"""
        if not text:
            return (0.0, 0.0)

        text_layout = c_void_p()
        hr = dw_factory_create_text_layout(
            _dwrite_factory, text, _utf16_len(text), text_format, 65536.0, 65536.0, text_layout
        )
        if hr != 0:
            return (0.0, 0.0)

        try:
            metrics = dw_text_layout_get_metrics(text_layout)
            return (metrics.widthIncludingTrailingWhitespace, metrics.height)
        finally:
            com_release(text_layout)

    def measure_text(self, text: str, font: Font) -> Tuple[float, float]:
        """测量文本尺寸（支持字体回退，带全局缓存）"""
        if not text or not _dwrite_factory:
            return (0.0, 0.0)

        # 查询全局缓存
        key = _make_measure_key(text, font)
        if (cached := _measure_cache.get(key)) is not None:
            return cached

        try:
            # 按字体回退链拆分文本，分别测量后累加
            segments = _split_text_by_font(text, font)
            total_width = 0.0
            max_height = 0.0

            for seg_family, seg_text in segments:
                text_format = self._get_text_format(font, seg_family)
                seg_w, seg_h = self._measure_text_with_format(seg_text, text_format)
                total_width += seg_w
                max_height = max(max_height, seg_h)

            result = (total_width, max_height)
            _measure_cache.set(key, result)
            return result
        except Exception as e:
            logger.debug("[D2D] measure_text error: %s", e)
            return (0.0, 0.0)

    def measure_text_cumulative(self, text: str, font: Font) -> list:
        """测量文本每个位置的累积宽度（支持字体回退，带全局缓存）

        性能优化：使用 IDWriteTextLayout::GetClusterMetrics 一次性获取所有簇的宽度，
        再经 expand_cluster_widths 展开为字符级累积宽度（长度 = len(text) + 1）。
        对 N 字符文本，COM 调用从 O(N) 降到 O(segments)。
        """
        if not text:
            return [0]

        # 查询全局缓存（key 加 '_cumul' 后缀区分）
        key = _make_measure_key(text, font) + ("_cumul",)
        cached = _measure_cache.get(key)
        if cached is not None:
            return cached

        try:
            # 按字体回退链拆分文本（不拆分簇，段内簇度量与段文本一一对应）
            segments = _split_text_by_font(text, font)

            widths = [0.0]
            current_width = 0.0

            for seg_family, seg_text in segments:
                text_format = self._get_text_format(font, seg_family)
                seg_cluster_metrics = self._get_cluster_widths(seg_text, text_format)
                seg_widths = expand_cluster_widths(seg_text, seg_cluster_metrics)
                base = widths[-1]
                # seg_widths[0] 恒为 0（段起点），与 base 重复，跳过
                for w in seg_widths[1:]:
                    widths.append(base + w)
                current_width = widths[-1]

            # 防御：展开结果异常时补齐到 len(text) + 1
            while len(widths) < len(text) + 1:
                widths.append(current_width)

            _measure_cache.set(key, widths)
            return widths
        except Exception:
            return [0.0] * (len(text) + 1)

    def _get_cluster_widths(self, text: str, text_format) -> list:
        """使用 GetClusterMetrics 获取簇度量列表（单次 COM 调用）

        对每个簇，返回 (width, length) 元组。length 为该簇覆盖的 UTF-16 单元数，
        由调用方（expand_cluster_widths）展开到字符级。

        Args:
            text: 文本
            text_format: IDWriteTextFormat 指针

        Returns:
            list[tuple[float, int]]: 每个簇的 (宽度, UTF-16 长度)
        """
        if not text:
            return []

        text_layout = c_void_p()
        hr = dw_factory_create_text_layout(
            _dwrite_factory, text, _utf16_len(text), text_format, 65536.0, 65536.0, text_layout
        )
        if hr != 0 or not text_layout:
            # 回退到逐字符测量
            return [(self._measure_text_with_format(ch, text_format)[0], _utf16_len(ch)) for ch in text]

        try:
            # 文本长度作为最大簇数上界（每个簇至少 1 字符）
            max_clusters = _utf16_len(text)
            clusters = dw_text_layout_get_cluster_metrics(text_layout, max_clusters)
            if not clusters:
                return [(self._measure_text_with_format(ch, text_format)[0], _utf16_len(ch)) for ch in text]
            return [(c.width, c.length) for c in clusters]
        finally:
            com_release(text_layout)

    def draw_ellipse(self, rect: Rect, fill_color: Color, border_color: Optional[Color] = None):
        if not self.render_target:
            return
        s = self._scale
        cx = (rect.x + rect.width / 2) * s
        cy = (rect.y + rect.height / 2) * s
        rx = (rect.width / 2) * s
        ry = (rect.height / 2) * s

        if fill_color:
            brush = self._get_solid_brush(fill_color)
            d2d_rt_fill_ellipse(self.render_target, cx, cy, rx, ry, brush)
        if border_color:
            brush = self._get_solid_brush(border_color)
            d2d_rt_draw_ellipse(self.render_target, cx, cy, rx, ry, brush, 1.0, None)

    def draw_arc(self, rect: Rect, start_angle: float, sweep_angle: float, color: Color, width: float = 1.0):
        if not self.render_target:
            return
        s = self._scale
        sw = rect.width * s
        sh = rect.height * s
        cache_key = ("arc", round(sw, 1), round(sh, 1), round(sweep_angle, 1))
        geometry = self._bitmap_cache.get(cache_key)
        if geometry is None:
            # 构建位置无关几何体：圆心在 (0, 0)，由 translate/rotate 定位
            origin_rect = Rect(-rect.width / 2, -rect.height / 2, rect.width, rect.height)
            path = D2DPath(self._custom_scale)
            path.arc_to(origin_rect, 0, sweep_angle)
            if path._figure_open:
                d2d_sink_end_figure(path._sink, D2D1_FIGURE_END_OPEN)
                path._figure_open = False
            path._finalize()
            geometry = path._geometry
            path._geometry = None  # 转移所有权到缓存
            path._disposed = True
            self._bitmap_cache[cache_key] = geometry

        center_x = rect.x + rect.width / 2
        center_y = rect.y + rect.height / 2
        self.save()
        self.translate(center_x, center_y)
        self.rotate(start_angle, 0, 0)
        brush = self._get_solid_brush(color)
        stroke = self._get_round_stroke_style()
        d2d_rt_draw_geometry(self.render_target, geometry, brush, self._s(width), stroke)
        self.restore()

    def draw_line(self, x1: float, y1: float, x2: float, y2: float, color: Color, width: float = 1.0):
        if not self.render_target:
            return
        s = self._scale
        brush = self._get_solid_brush(color)
        stroke = self._get_round_stroke_style()
        d2d_rt_draw_line(
            self.render_target, D2D1_POINT_2F(x1 * s, y1 * s), D2D1_POINT_2F(x2 * s, y2 * s), brush, width * s, stroke
        )

    def _apply_transform(self, transform: Tuple[float, float, float, float, float, float]) -> None:
        """应用变换到 RT（与镜像相同则跳过 COM 调用）。"""
        if not self.render_target or transform == self._cur_transform:
            return
        self._cur_transform = transform
        d2d_rt_set_transform(
            self.render_target, D2D1_MATRIX_3X2_F(transform[0], transform[1], transform[2], transform[3], transform[4], transform[5])
        )

    def save(self):
        # 纯 Python 状态入栈（不访问 COM）：变换由 _cur_transform 镜像维护
        self._state_stack.append((self._global_opacity, self._cur_transform))

    def restore(self):
        if not self._state_stack:
            return
        opacity, transform = self._state_stack.pop()
        self._global_opacity = opacity
        self._apply_transform(transform)

    def save_clip(self):
        self.save()

    def clip_rect(self, x: float, y: float, width: float, height: float):
        if not self.render_target:
            return
        s = self._scale
        d2d_rect = D2D1_RECT_F(x * s, y * s, (x + width) * s, (y + height) * s)
        d2d_rt_push_clip(self.render_target, d2d_rect, D2D1_ANTIALIAS_MODE_PER_PRIMITIVE)
        self._clip_stack.append(True)

    def restore_clip(self):
        if not self.render_target:
            return
        if self._clip_stack:
            item = self._clip_stack.pop()
            if item is True:
                d2d_rt_pop_clip(self.render_target)
            else:
                d2d_rt_pop_layer(self.render_target)
                com_release(item)
        self.restore()

    def draw_polygon(
        self,
        points: list,
        fill_color: Optional[Color] = None,
        border_color: Optional[Color] = None,
        border_width: float = 1.0,
    ):
        if not self.render_target:
            return
        path = D2DPath(self._custom_scale)
        path.add_polygon(points)
        path.close()
        path._finalize()
        try:
            if fill_color:
                brush = self._get_solid_brush(fill_color)
                d2d_rt_fill_geometry(self.render_target, path._geometry, brush, None)
            if border_color:
                brush = self._get_solid_brush(border_color)
                stroke = self._get_round_stroke_style()
                d2d_rt_draw_geometry(self.render_target, path._geometry, brush, self._s(border_width), stroke)
        finally:
            if path._geometry:
                com_release(path._geometry)
            path._geometry = None
            path._disposed = True

    def draw_bezier(
        self,
        start: Tuple[float, float],
        control1: Tuple[float, float],
        control2: Tuple[float, float],
        end: Tuple[float, float],
        color: Color,
        width: float = 1.0,
    ):
        if not self.render_target:
            return
        path = D2DPath(self._custom_scale)
        path.move_to(start[0], start[1])
        path.bezier_to(control1[0], control1[1], control2[0], control2[1], end[0], end[1])
        path.close()
        path._finalize()
        try:
            brush = self._get_solid_brush(color)
            stroke = self._get_round_stroke_style()
            d2d_rt_draw_geometry(self.render_target, path._geometry, brush, self._s(width), stroke)
        finally:
            if path._geometry:
                com_release(path._geometry)
            path._geometry = None
            path._disposed = True

    def draw_image(self, image_data, rect: Rect, opacity: float = 1.0):
        """绘制图像（WIC 解码 PNG/JPEG/BMP/GIF/TIFF 等，带位图缓存）

        解码与 D2D 位图创建每个缓存条目只做一次；后续帧命中缓存直接 DrawBitmap。
        bytes 输入的内容指纹由渲染器级 image_key_cache 缓存（避免每帧重复哈希）。
        """
        if not self.render_target:
            return
        try:
            cache_key = self._image_key_cache.key_for(image_data) if self._image_key_cache is not None else None
            entry = self._image_cache.get(cache_key) if cache_key is not None else None

            if entry is None:
                w, h, bgra_pixels = _decode_image(image_data)
                if w <= 0 or h <= 0 or not bgra_pixels:
                    return

                pitch = w * 4
                pixel_arr = (c_ubyte * len(bgra_pixels))(*bgra_pixels)
                pixel_format = D2D1_PIXEL_FORMAT(DXGI_FORMAT_B8G8R8A8_UNORM, D2D1_ALPHA_MODE_PREMULTIPLIED)
                props = D2D1_BITMAP_PROPERTIES(pixel_format, 96.0, 96.0)

                hr, bitmap = d2d_rt_create_bitmap(self.render_target, w, h, pixel_arr, pitch, props)
                if hr != 0 or not bitmap:
                    return
                entry = (w, h, bitmap)
                if cache_key is not None:
                    self._image_cache[cache_key] = entry

            w, h, bitmap = entry
            dst = self._to_d2d_rect(rect)
            src = D2D1_RECT_F(0, 0, c_float(w), c_float(h))
            d2d_rt_draw_bitmap(self.render_target, bitmap, dst, opacity, D2D1_BITMAP_INTERPOLATION_MODE_LINEAR, src)
        except Exception:
            pass

    def draw_gradient_rect(
        self,
        rect: Rect,
        start_color: Color = None,
        end_color: Color = None,
        horizontal: bool = True,
        radius: float = 0.0,
        colors: Optional[List[Color]] = None,
        angle: Optional[float] = None,
    ):
        if not self.render_target:
            return

        d2d_rect = self._to_d2d_rect(rect)

        if colors is not None and len(colors) >= 2:
            n = len(colors)
            stop_list = [
                D2D1_GRADIENT_STOP(i / (n - 1), self._color_to_d2d(c)) for i, c in enumerate(colors)
            ]
            stops = (D2D1_GRADIENT_STOP * n)(*stop_list)
            stop_count = n
        else:
            stops = (D2D1_GRADIENT_STOP * 2)(
                D2D1_GRADIENT_STOP(0.0, self._color_to_d2d(start_color)),
                D2D1_GRADIENT_STOP(1.0, self._color_to_d2d(end_color)),
            )
            stop_count = 2

        hr, collection = d2d_rt_create_gradient_stop_collection(
            self.render_target, stops, stop_count, D2D1_GAMMA_2_2, D2D1_EXTEND_MODE_CLAMP
        )
        if hr != 0:
            return

        try:
            if angle is not None:
                cx = (d2d_rect.left + d2d_rect.right) / 2
                cy = (d2d_rect.top + d2d_rect.bottom) / 2
                half_w = (d2d_rect.right - d2d_rect.left) / 2
                half_h = (d2d_rect.bottom - d2d_rect.top) / 2
                theta = math.radians(angle)
                ux, uy = math.cos(theta), math.sin(theta)
                projections = [
                    px * ux + py * uy
                    for px, py in ((-half_w, -half_h), (half_w, -half_h), (-half_w, half_h), (half_w, half_h))
                ]
                lo, hi = min(projections), max(projections)
                start_point = (cx + ux * lo, cy + uy * lo)
                end_point = (cx + ux * hi, cy + uy * hi)
            elif horizontal:
                start_point = (d2d_rect.left, d2d_rect.top)
                end_point = (d2d_rect.right, d2d_rect.top)
            else:
                start_point = (d2d_rect.left, d2d_rect.top)
                end_point = (d2d_rect.left, d2d_rect.bottom)

            grad_props = D2D1_LINEAR_GRADIENT_BRUSH_PROPERTIES(
                D2D1_POINT_2F(*start_point), D2D1_POINT_2F(*end_point)
            )

            brush = c_void_p()
            hr = d2d_rt_create_linear_gradient_brush(self.render_target, grad_props, None, collection, brush)
            if hr != 0:
                com_release(collection)
                return

            try:
                if radius > 0:
                    geometry = self._create_rounded_rect_geometry(rect, radius)
                    try:
                        d2d_rt_fill_geometry(self.render_target, geometry, brush, None)
                    finally:
                        com_release(geometry)
                else:
                    d2d_rt_fill_rectangle(self.render_target, d2d_rect, brush)
            finally:
                com_release(brush)
        finally:
            com_release(collection)

    def draw_radial_gradient(
        self,
        rect: Rect,
        center_color: Color,
        outer_color: Color,
        center_x_ratio: float = 0.5,
        center_y_ratio: float = 0.5,
    ):
        if not self.render_target:
            return

        d2d_rect = self._to_d2d_rect(rect)
        stops = (D2D1_GRADIENT_STOP * 2)(
            D2D1_GRADIENT_STOP(0.0, self._color_to_d2d(center_color)),
            D2D1_GRADIENT_STOP(1.0, self._color_to_d2d(outer_color)),
        )

        hr, collection = d2d_rt_create_gradient_stop_collection(
            self.render_target, stops, 2, D2D1_GAMMA_2_2, D2D1_EXTEND_MODE_CLAMP
        )
        if hr != 0:
            return

        try:
            center = D2D1_POINT_2F(
                d2d_rect.left + (d2d_rect.right - d2d_rect.left) * center_x_ratio,
                d2d_rect.top + (d2d_rect.bottom - d2d_rect.top) * center_y_ratio,
            )
            radius_x = (d2d_rect.right - d2d_rect.left) / 2
            radius_y = (d2d_rect.bottom - d2d_rect.top) / 2
            radius = max(radius_x, radius_y)

            grad_props = D2D1_RADIAL_GRADIENT_BRUSH_PROPERTIES(center, D2D1_POINT_2F(0, 0), radius, radius)

            brush = c_void_p()
            hr = d2d_rt_create_radial_gradient_brush(self.render_target, grad_props, None, collection, brush)
            if hr != 0:
                com_release(collection)
                return

            try:
                d2d_rt_fill_rectangle(self.render_target, d2d_rect, brush)
            finally:
                com_release(brush)
        finally:
            com_release(collection)

    def set_opacity(self, opacity: float):
        self._global_opacity = opacity

    def rotate(self, angle: float, center_x: float = 0.0, center_y: float = 0.0):
        if not self.render_target:
            return
        rad = math.radians(angle)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        s = self._scale
        cx = center_x * s
        cy = center_y * s
        tx = cx * (1 - cos_a) + cy * sin_a
        ty = cy * (1 - cos_a) - cx * sin_a
        m11, m12, m21, m22, m31, m32 = self._cur_transform
        self._apply_transform(
            (
                m11 * cos_a + m21 * sin_a,
                m12 * cos_a + m22 * sin_a,
                -m11 * sin_a + m21 * cos_a,
                -m12 * sin_a + m22 * cos_a,
                m11 * tx + m21 * ty + m31,
                m12 * tx + m22 * ty + m32,
            )
        )

    def translate(self, dx: float, dy: float):
        if not self.render_target:
            return
        s = self._scale
        sx = dx * s
        sy = dy * s
        m11, m12, m21, m22, m31, m32 = self._cur_transform
        self._apply_transform((m11, m12, m21, m22, m11 * sx + m21 * sy + m31, m12 * sx + m22 * sy + m32))

    def scale(self, sx: float, sy: float):
        if not self.render_target:
            return
        m11, m12, m21, m22, m31, m32 = self._cur_transform
        self._apply_transform((m11 * sx, m12 * sx, m21 * sy, m22 * sy, m31, m32))

    def set_transform(self, a: float, b: float, c: float, d: float, e: float, f: float):
        """直接设置 2D 仿射变换矩阵（与当前变换左乘组合）

        SVG matrix(a,b,c,d,e,f) 对应的仿射矩阵：
            | a  c  e |
            | b  d  f |
        D2D MATRIX_3X2_F(_11,_12,_21,_22,_31,_32) 对应：
            | _11  _21  _31 |
            | _12  _22  _32 |
        左乘 M * S 结果：
            _11 = m11*a + m21*b, _12 = m12*a + m22*b
            _21 = m11*c + m21*d, _22 = m12*c + m22*d
            _31 = m11*e + m21*f + m31, _32 = m12*e + m22*f + m32
        """
        if not self.render_target:
            return
        s = self._scale
        m11, m12, m21, m22, m31, m32 = self._cur_transform
        self._apply_transform(
            (
                m11 * a + m21 * b,
                m12 * a + m22 * b,
                m11 * c + m21 * d,
                m12 * c + m22 * d,
                m11 * (e * s) + m21 * (f * s) + m31,
                m12 * (e * s) + m22 * (f * s) + m32,
            )
        )

    def draw_blurred_rect(self, rect: Rect, blur_radius: float, color: Color):
        self.draw_shadow(rect, color, 0, 0, blur_radius)

    def draw_glow_effect(
        self, center_x: float, center_y: float, radius: float, glow_color: Color, intensity: float = 1.0
    ):
        glow_rect = Rect(center_x - radius, center_y - radius, radius * 2, radius * 2)
        outer_color = Color(glow_color.r, glow_color.g, glow_color.b, 0)
        center_a = int(glow_color.a * intensity * self._global_opacity)
        center_color = Color(glow_color.r, glow_color.g, glow_color.b, center_a)
        self.draw_radial_gradient(glow_rect, center_color, outer_color)

    def draw_shadow(
        self, rect: Rect, shadow_color: Color, offset_x: float = 2.0, offset_y: float = 2.0, blur_radius: float = 4.0
    ):
        shadow_rect = Rect(
            rect.x + offset_x - blur_radius,
            rect.y + offset_y - blur_radius,
            rect.width + blur_radius * 2,
            rect.height + blur_radius * 2,
        )
        outer_color = Color(shadow_color.r, shadow_color.g, shadow_color.b, 0)
        self.draw_radial_gradient(shadow_rect, shadow_color, outer_color)

    def create_path(self) -> "D2DPath":
        return D2DPath(self._custom_scale)

    def draw_path(
        self,
        path: "Path",
        fill_color: Optional[Color] = None,
        border_color: Optional[Color] = None,
        border_width: float = 1.0,
        linecap: Literal["round", "flat", "square"] = "round",
        linejoin: Literal["round", "miter", "bevel"] = "round",
    ):
        if not isinstance(path, D2DPath):
            raise TypeError(
                f"draw_path expects a Path created by this backend's create_path(), got {type(path).__name__}"
            )
        if not self.render_target:
            return

        if path._sink:
            path._finalize()

        if not path._geometry:
            return

        try:
            if fill_color:
                brush = self._get_solid_brush(fill_color)
                d2d_rt_fill_geometry(self.render_target, path._geometry, brush, None)
            if border_color:
                brush = self._get_solid_brush(border_color)
                stroke = self._get_stroke_style(linecap, linejoin)
                d2d_rt_draw_geometry(self.render_target, path._geometry, brush, self._s(border_width), stroke)
        except Exception as e:
            logger.debug("[D2D] draw_path error: %s", e)

    def clip_path(self, path: "Path"):
        if not isinstance(path, D2DPath):
            raise TypeError(
                f"clip_path expects a Path created by this backend's create_path(), got {type(path).__name__}"
            )
        if not self.render_target:
            return
        if path._sink:
            path._finalize()
        if not path._geometry:
            return
        layer = d2d_rt_create_layer(self.render_target, None)
        if not layer:
            return
        infinite = D2D1_RECT_F(-1e9, -1e9, 1e9, 1e9)
        identity = D2D1_MATRIX_3X2_F(1, 0, 0, 1, 0, 0)
        params = D2D1_LAYER_PARAMETERS(
            infinite, path._geometry, D2D1_ANTIALIAS_MODE_PER_PRIMITIVE, identity, 1.0, None, D2D1_LAYER_OPTIONS_NONE
        )
        d2d_rt_push_layer(self.render_target, params, layer)
        self._clip_stack.append(layer)

    def create_bitmap_cache(self, cache_id, width: float, height: float, draw_fn) -> bool:
        if cache_id in self._bitmap_cache:
            return True
        if not self.render_target:
            return False
        if len(self._bitmap_cache) >= 512:
            oldest_key = next(iter(self._bitmap_cache))
            com_release(self._bitmap_cache.pop(oldest_key))
        try:
            pw = int(self._s(width))
            ph = int(self._s(height))
            if pw <= 0 or ph <= 0:
                return False
            hr, bitmap_rt = d2d_rt_create_compatible_render_target(self.render_target, float(pw), float(ph))
            if hr != 0 or not bitmap_rt:
                return False
            # bitmap_rt 是独立的兼容 RT，brush 不能与主 RT 共享；但 stroke/text_format
            # 是工厂级对象，可以共享以避免重复创建。
            temp_brushes = {}
            try:
                d2d_rt_begin_draw(bitmap_rt)
                d2d_rt_clear(bitmap_rt, D2D1_COLOR_F(0, 0, 0, 0))
                cache_ctx = D2DGraphicsContext(
                    bitmap_rt,
                    dpi_scale=self.dpi_scale,
                    custom_scale=self._custom_scale,
                    brushes_cache=temp_brushes,
                    strokes_cache=self._cached_strokes,
                    text_formats_cache=self._cached_text_formats,
                    text_layouts_cache=self._cached_text_layouts,
                )
                draw_fn(cache_ctx)
                d2d_rt_end_draw(bitmap_rt)
                hr, bitmap = d2d_brt_get_bitmap(bitmap_rt)
                if hr != 0 or not bitmap:
                    return False
                self._bitmap_cache[cache_id] = bitmap
                return True
            finally:
                # 释放临时 brush（绑定到 bitmap_rt，随 RT 一起销毁）
                for b in temp_brushes.values():
                    com_release(b)
                com_release(bitmap_rt)
        except Exception:
            return False

    def draw_bitmap_cache(self, cache_id, rect, opacity: float = 1.0) -> bool:
        bitmap = self._bitmap_cache.get(cache_id)
        if not bitmap:
            return False
        try:
            dst = self._to_d2d_rect(rect)
            src = D2D1_RECT_F(0, 0, c_float(1e9), c_float(1e9))
            # 全局透明度（set_opacity，如入场/淡出）与调用方透明度相乘，
            # 否则位图缓存路径（Svg 图标等）不受 set_opacity 影响、不随容器淡入淡出
            effective_opacity = opacity * self._global_opacity
            d2d_rt_draw_bitmap(
                self.render_target, bitmap, dst, effective_opacity, D2D1_BITMAP_INTERPOLATION_MODE_LINEAR, src
            )
            return True
        except Exception:
            return False

    def invalidate_bitmap_cache(self, cache_id=None):
        if cache_id is None:
            for bmp in self._bitmap_cache.values():
                com_release(bmp)
            self._bitmap_cache.clear()
        elif cache_id in self._bitmap_cache:
            com_release(self._bitmap_cache.pop(cache_id))

    def dispose(self):
        # 仅释放临时上下文自己拥有的缓存；渲染器管理的共享缓存
        # （_owns_*_cache=False）由 D2DRenderer 在 cleanup/shutdown 时统一释放，
        # 避免每帧 end_paint → dispose 释放并重建所有 brush/stroke/text_format。
        if self._owns_brush_cache:
            for brush in self._cached_brushes.values():
                com_release(brush)
            self._cached_brushes.clear()
        if self._owns_stroke_cache:
            for ss in self._cached_strokes.values():
                com_release(ss)
            self._cached_strokes.clear()
        if self._owns_text_format_cache:
            for tf in self._cached_text_formats.values():
                com_release(tf)
            self._cached_text_formats.clear()
        if self._owns_text_layout_cache:
            self._cached_text_layouts.clear()


# ==================== Direct2D Renderer 实现 ====================


class D2DRenderer(IRenderer):
    """Direct2D 渲染器实现

    使用 DC Render Target（GDI 互操作），兼容 Windows 7/8/10/11。
    通过 BeginPaint → BindDC → BeginDraw → EndDraw → EndPaint 流程，
    不依赖 DXGI swap chain，在禁用 Aero / 远程桌面等场景下均正常。
    """

    def __init__(self):
        if not DIRECT2D_AVAILABLE:
            raise RuntimeError("Direct2D is not available on this system")

        if not acquire_direct2d_factories():
            raise RuntimeError("Failed to initialize Direct2D")
        # 进程级工厂由本实例持有一份引用，shutdown 时归还（见 _release_process_factories）
        self._factories_acquired = True
        self._shutdown_done = False
        # UI 线程亲和性（debug 构建下关键绘制/生命周期方法会校验）
        self._ui_thread_id = current_thread_id()

        self._render_targets = {}
        self._last_size = {}
        self._paint_structs = {}
        self._bitmap_cache = {}

        # 图像位图缓存（cache_key -> (w, h, bitmap)）：位图绑定到当前 RT 的资源域，
        # RT 重建时必须与位图缓存一同清空（见 _clear_bitmap_cache）。
        self._image_bitmap_cache: dict = {}
        # 图像 key 生成器：路径按 (abspath, mtime) 失效，bytes 按内容指纹（持有强引用防 id 复用）
        self._image_key_cache = _ImageKeyCache()
        # 图像尺寸缓存（布局阶段 measure_image 使用，与 RT 无关，可跨 RT 复用）
        self._image_size_cache: LruCache = LruCache(max_size=256)

        # COM 资源缓存（跨帧复用，避免每帧重建）：
        # - _per_hwnd_brushes: 按窗口存储 brush（绑定到该窗口的 RT），
        #   RT 重建（尺寸变化/BindDC 失败/EndDraw 失败）时必须清空
        # - _shared_strokes: 工厂级 stroke style，跨窗口/跨 RT 共享
        # - _shared_text_formats: 工厂级 text format，跨窗口/跨 RT 共享
        # - _shared_text_layouts: 工厂级 text layout，跨窗口/跨 RT 共享
        #   LRU 限制条目数，淘汰时调用 com_release 释放
        self._per_hwnd_brushes: dict = {}
        self._shared_strokes: dict = {}
        self._shared_text_formats: dict = {}
        self._shared_text_layouts: LruCache = LruCache(max_size=1024, on_evict=com_release)

        self._frame_start_time = 0
        self._last_frame_time = 0
        self._draw_calls = 0
        self._fps = 0.0

        self._window_scales = {}

        # 按窗口记录渲染目标类型：True=软件(WARP), False=硬件(DEFAULT)
        # Win7 的 WARP 软件渲染不支持 DC Render Target 的 BindDC，
        # 因此不全局强制 WARP，而是按窗口动态选择（硬件优先，BindDC 失败则切换）
        self._rt_software = {}

    def set_window_scale_factor(self, window_handle, scale: float):
        self._window_scales[window_handle] = scale

    def _clear_bitmap_cache(self):
        for bmp in self._bitmap_cache.values():
            com_release(bmp)
        self._bitmap_cache.clear()
        # 图像位图同样绑定到旧 RT 的资源域，必须一并释放
        for _w, _h, bmp in self._image_bitmap_cache.values():
            com_release(bmp)
        self._image_bitmap_cache.clear()

    def _release_brushes_for_hwnd(self, window_handle):
        """释放指定窗口的 brush 缓存（绑定到该窗口的 RT，RT 重建时必须调用）"""
        brushes = self._per_hwnd_brushes.pop(window_handle, None)
        if brushes:
            for b in brushes.values():
                com_release(b)

    def _get_brushes_for_hwnd(self, window_handle) -> dict:
        """获取或创建指定窗口的 brush 缓存字典"""
        brushes = self._per_hwnd_brushes.get(window_handle)
        if brushes is None:
            brushes = {}
            self._per_hwnd_brushes[window_handle] = brushes
        return brushes

    def _create_render_target(self, dpi_scale, software=False):
        """创建 DC Render Target（GDI 互操作）

        所有平台统一策略：硬件优先，创建失败则回退 WARP。
        Win7 的 WARP 不支持 BindDC，因此硬件路径是首选。
        """
        actual_dpi = 96.0 * dpi_scale
        rt_type = D2D1_RENDER_TARGET_TYPE_SOFTWARE if software else D2D1_RENDER_TARGET_TYPE_DEFAULT
        rt_props = D2D1_RENDER_TARGET_PROPERTIES(
            rt_type,
            D2D1_PIXEL_FORMAT(DXGI_FORMAT_B8G8R8A8_UNORM, D2D1_ALPHA_MODE_IGNORE),
            actual_dpi,
            actual_dpi,
            0,
            D2D1_FEATURE_LEVEL_DEFAULT,
        )

        hr, rt = d2d_factory_create_dc_render_target(_d2d_factory, rt_props)
        if hr != 0 and not software:
            logger.warning("[D2D] DC hardware target failed (0x%08X), trying WARP", hr & 0xFFFFFFFF)
            rt_props.type = D2D1_RENDER_TARGET_TYPE_SOFTWARE
            hr, rt = d2d_factory_create_dc_render_target(_d2d_factory, rt_props)
        if hr != 0:
            raise RuntimeError(f"CreateDCRenderTarget failed: 0x{hr & 0xFFFFFFFF:08X}")
        return rt

    def begin_paint(self, window_handle) -> IGraphicsContext:
        assert_ui_thread(self, "begin_paint")
        self._frame_start_time = time.perf_counter()
        self._draw_calls = 0

        ps = PAINTSTRUCT_D2D()
        hdc = user32.BeginPaint(window_handle, byref(ps))
        self._paint_structs[window_handle] = ps

        client_rect = wintypes.RECT()
        user32.GetClientRect(window_handle, byref(client_rect))
        width = client_rect.right - client_rect.left
        height = client_rect.bottom - client_rect.top

        if width <= 0 or height <= 0:
            user32.EndPaint(window_handle, byref(ps))
            self._paint_structs.pop(window_handle, None)
            return D2DGraphicsContext(
                None, 1.0, window_handle, 0, 0, bitmap_cache=self._bitmap_cache,
                strokes_cache=self._shared_strokes, text_formats_cache=self._shared_text_formats,
                text_layouts_cache=self._shared_text_layouts,
                image_cache=self._image_bitmap_cache, image_key_cache=self._image_key_cache,
            )

        system_dpi_scale = self._get_system_dpi_scale(window_handle)
        custom_scale = self._window_scales.get(window_handle, 1.0)
        final_scale = system_dpi_scale * custom_scale

        _current_key = (width, height, system_dpi_scale)
        last_key = self._last_size.get(window_handle)
        if last_key != _current_key:
            if rt := self._render_targets.pop(window_handle, None):
                com_release(rt)
            # RT 重建：旧 brush 绑定到已销毁的 RT，必须释放
            self._release_brushes_for_hwnd(window_handle)
            # RT 重建：位图缓存绑定到旧 RT 的资源域，绘制到新 RT 会报
            # D2DERR_WRONG_RESOURCE_DOMAIN (0x88990015)，必须一并清空
            self._clear_bitmap_cache()
            self._last_size[window_handle] = _current_key

        if window_handle not in self._render_targets:
            software = self._rt_software.get(window_handle, False)
            try:
                rt = self._create_render_target(system_dpi_scale, software=software)
                self._render_targets[window_handle] = rt
            except Exception as e:
                logger.error("[D2D] Create render target failed: %s", e)
                user32.EndPaint(window_handle, byref(ps))
                self._paint_structs.pop(window_handle, None)
                return D2DGraphicsContext(
                    None, final_scale, window_handle, width, height, bitmap_cache=self._bitmap_cache,
                    strokes_cache=self._shared_strokes, text_formats_cache=self._shared_text_formats,
                text_layouts_cache=self._shared_text_layouts,
                image_cache=self._image_bitmap_cache, image_key_cache=self._image_key_cache,
                )

        rt = self._render_targets[window_handle]

        hr_bind = d2d_dc_rt_bind_dc(rt, hdc, client_rect)
        if hr_bind != 0:
            # BindDC 失败：释放当前 RT，切换渲染类型后重试
            current_sw = self._rt_software.get(window_handle, False)
            next_sw = not current_sw
            logger.warning(
                "[D2D] BindDC failed (0x%08X) with %s, trying %s",
                hr_bind & 0xFFFFFFFF,
                "WARP" if current_sw else "hardware",
                "hardware" if current_sw else "WARP",
            )
            try:
                d2d_rt_end_draw(rt)
            except Exception:
                pass
            self._render_targets.pop(window_handle, None)
            com_release(rt)
            # RT 即将重建：释放旧 brush 与位图缓存（绑定到旧 RT 的资源域）
            self._release_brushes_for_hwnd(window_handle)
            self._clear_bitmap_cache()

            # 用另一种渲染类型重试
            try:
                rt = self._create_render_target(system_dpi_scale, software=next_sw)
                hr_bind2 = d2d_dc_rt_bind_dc(rt, hdc, client_rect)
                if hr_bind2 != 0:
                    logger.error(
                        "[D2D] BindDC still failed (0x%08X) after switching render type", hr_bind2 & 0xFFFFFFFF
                    )
                    com_release(rt)
                    user32.EndPaint(window_handle, byref(ps))
                    self._paint_structs.pop(window_handle, None)
                    return D2DGraphicsContext(
                        None, final_scale, window_handle, width, height, bitmap_cache=self._bitmap_cache,
                        strokes_cache=self._shared_strokes, text_formats_cache=self._shared_text_formats,
                text_layouts_cache=self._shared_text_layouts,
                image_cache=self._image_bitmap_cache, image_key_cache=self._image_key_cache,
                    )
                # 切换成功，记录新的渲染类型
                self._rt_software[window_handle] = next_sw
                self._render_targets[window_handle] = rt
                logger.info(
                    "[D2D] Switched to %s render target for window %s", "WARP" if next_sw else "hardware", window_handle
                )
            except Exception as e:
                logger.error("[D2D] Create render target failed after switching: %s", e)
                user32.EndPaint(window_handle, byref(ps))
                self._paint_structs.pop(window_handle, None)
                return D2DGraphicsContext(
                    None, final_scale, window_handle, width, height, bitmap_cache=self._bitmap_cache,
                    strokes_cache=self._shared_strokes, text_formats_cache=self._shared_text_formats,
                text_layouts_cache=self._shared_text_layouts,
                image_cache=self._image_bitmap_cache, image_key_cache=self._image_key_cache,
                )

        d2d_rt_begin_draw(rt)  # void, 不检查返回值；错误由 EndDraw 报告

        return D2DGraphicsContext(
            rt, final_scale, window_handle, width, height, custom_scale=custom_scale,
            bitmap_cache=self._bitmap_cache, brushes_cache=self._get_brushes_for_hwnd(window_handle),
            strokes_cache=self._shared_strokes, text_formats_cache=self._shared_text_formats,
            text_layouts_cache=self._shared_text_layouts,
            image_cache=self._image_bitmap_cache, image_key_cache=self._image_key_cache,
        )

    def end_paint(self, window_handle, context: IGraphicsContext):
        assert_ui_thread(self, "end_paint")
        current_time = time.perf_counter()
        if self._frame_start_time > 0:
            self._last_frame_time = current_time - self._frame_start_time
            if self._last_frame_time > 0:
                self._fps = 1.0 / self._last_frame_time

        if isinstance(context, D2DGraphicsContext) and context.render_target:
            try:
                hr = d2d_rt_end_draw(context.render_target)
                if hr != 0:
                    err_code = hr & 0xFFFFFFFF
                    # 先恢复：RT/brush/位图缓存均绑定到失效的表面，必须重建
                    self._clear_bitmap_cache()
                    if rt := self._render_targets.pop(window_handle, None):
                        com_release(rt)
                    # RT 已销毁：旧 brush 失效，必须释放
                    self._release_brushes_for_hwnd(window_handle)

                    if err_code in (D2DERR_RECREATE_TARGET, D2DERR_WRONG_RESOURCE_DOMAIN):
                        # 窗口缩放/DPI 变化期间的预期状态：RT 表面已更换，
                        # 重建后立即重绘即可恢复，无需告警刷屏
                        logger.debug("[D2D] EndDraw returned 0x%08X (expected during resize), recreating RT", err_code)
                        # 异步标记脏区域（不用 UpdateWindow，避免 paint 期间重入 WM_PAINT），
                        # 下一帧用新 RT 重绘
                        user32.InvalidateRect(window_handle, None, False)
                    elif is_device_lost_hresult(err_code):
                        # 设备丢失：RT 已随设备失效，下一帧重建（硬件失败会自动回退 WARP）
                        logger.error(
                            "[D2D] Device lost (0x%08X); dropping render target and requesting full repaint",
                            err_code,
                        )
                        user32.InvalidateRect(window_handle, None, False)
                    else:
                        logger.warning("[D2D] EndDraw returned 0x%08X", err_code)
            except Exception as e:
                logger.error("[D2D] EndDraw exception: %s", e)

            context.dispose()

        if window_handle in self._paint_structs:
            ps = self._paint_structs.pop(window_handle)
            user32.EndPaint(window_handle, byref(ps))

    def invalidate(self, window_handle, rect: Optional[Rect] = None):
        """异步请求重绘（仅 InvalidateRect，不调用 UpdateWindow 绕过帧调度）"""
        assert_ui_thread(self, "invalidate")
        if rect:
            win_rect = wintypes.RECT(int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
            user32.InvalidateRect(window_handle, byref(win_rect), False)
        else:
            user32.InvalidateRect(window_handle, None, False)

    def get_client_rect(self, window_handle) -> Rect:
        win_rect = wintypes.RECT()
        user32.GetClientRect(window_handle, byref(win_rect))
        return Rect(
            x=win_rect.left, y=win_rect.top, width=win_rect.right - win_rect.left, height=win_rect.bottom - win_rect.top
        )

    def cleanup(self, window_handle):
        assert_ui_thread(self, "cleanup")
        if rt := self._render_targets.pop(window_handle, None):
            com_release(rt)
        # 释放该窗口的 brush 缓存（绑定到已销毁的 RT）
        self._release_brushes_for_hwnd(window_handle)
        self._last_size.pop(window_handle, None)
        self._paint_structs.pop(window_handle, None)
        self._rt_software.pop(window_handle, None)

    @staticmethod
    def _get_system_dpi_scale(window_handle):
        try:
            dpi = user32.GetDpiForWindow(window_handle)
            return dpi / 96.0
        except Exception:
            screen_hdc = user32.GetDC(None)
            try:
                dpi = gdi32.GetDeviceCaps(screen_hdc, 88)
                return dpi / 96.0 if dpi > 0 else 1.0
            finally:
                user32.ReleaseDC(None, screen_hdc)

    def create_measure_context(self, window_handle) -> IGraphicsContext:
        if rt := self._render_targets.get(window_handle):
            system_dpi_scale = self._get_system_dpi_scale(window_handle)
            custom_scale = self._window_scales.get(window_handle, 1.0)
            final_scale = system_dpi_scale * custom_scale
            return D2DGraphicsContext(
                rt, final_scale, window_handle, 0, 0, custom_scale=custom_scale, bitmap_cache=self._bitmap_cache,
                brushes_cache=self._get_brushes_for_hwnd(window_handle),
                strokes_cache=self._shared_strokes, text_formats_cache=self._shared_text_formats,
                text_layouts_cache=self._shared_text_layouts,
                image_cache=self._image_bitmap_cache, image_key_cache=self._image_key_cache,
            )
        # 无 RT 的 measure context 仍可复用工厂级 stroke/text_format 缓存
        return D2DGraphicsContext(
            None, 1.0, window_handle, 0, 0, bitmap_cache=self._bitmap_cache,
            strokes_cache=self._shared_strokes, text_formats_cache=self._shared_text_formats,
            text_layouts_cache=self._shared_text_layouts,
            image_cache=self._image_bitmap_cache, image_key_cache=self._image_key_cache,
        )

    def release_measure_context(self, window_handle, context: IGraphicsContext):
        if isinstance(context, D2DGraphicsContext):
            context.dispose()

    def get_performance_stats(self) -> dict:
        return {"fps": self._fps, "frame_time_ms": self._last_frame_time * 1000, "draw_calls": self._draw_calls}

    def _release_process_factories(self):
        """归还本实例持有的进程级工厂引用（幂等，可安全重复调用）。"""
        if getattr(self, "_factories_acquired", False):
            self._factories_acquired = False
            release_direct2d_factories()

    def shutdown(self):
        """释放本实例资源并归还进程级工厂引用（幂等）。

        工厂由进程内全部渲染器实例共享：只有最后一个实例调用 shutdown 时
        才真正释放（``release_direct2d_factories`` 内部引用计数）。
        """
        assert_ui_thread(self, "shutdown")
        if getattr(self, "_shutdown_done", False):
            return
        self._shutdown_done = True

        self._clear_bitmap_cache()
        # 释放所有窗口的 brush 缓存
        for hwnd in list(self._per_hwnd_brushes.keys()):
            self._release_brushes_for_hwnd(hwnd)
        # 释放共享的 stroke / text_format / text_layout 缓存（工厂级对象）
        for ss in self._shared_strokes.values():
            com_release(ss)
        self._shared_strokes.clear()
        for tf in self._shared_text_formats.values():
            com_release(tf)
        self._shared_text_formats.clear()
        # LruCache.clear() 会调用 on_evict(com_release) 释放每个 TextLayout
        self._shared_text_layouts.clear()
        for hwnd in list(self._render_targets.keys()):
            com_release(self._render_targets[hwnd])
        self._render_targets.clear()
        self._last_size.clear()
        self._release_process_factories()
        logger.info("[D2D] Direct2D renderer shutdown complete")

    def measure_text(self, text: str, font: Font) -> Tuple[float, float]:
        """测量文本尺寸（精确测量，支持字体回退，带全局缓存）"""
        if not text or not _dwrite_factory:
            return (0.0, 0.0)

        # 查询全局缓存
        key = _make_measure_key(text, font)
        if (cached := _measure_cache.get(key)) is not None:
            return cached

        try:
            # 按字体回退链拆分文本
            segments = _split_text_by_font(text, font)
            total_width = 0.0
            max_height = 0.0

            for seg_family, seg_text in segments:
                weight = font.weight
                if weight < 100:
                    weight = DWRITE_FONT_WEIGHT_NORMAL
                elif weight >= 900:
                    weight = DWRITE_FONT_WEIGHT_BLACK
                elif weight >= 700:
                    weight = DWRITE_FONT_WEIGHT_BOLD
                elif weight >= 600:
                    weight = DWRITE_FONT_WEIGHT_SEMI_BOLD
                elif weight >= 500:
                    weight = DWRITE_FONT_WEIGHT_MEDIUM

                style = DWRITE_FONT_STYLE_ITALIC if font.italic else DWRITE_FONT_STYLE_NORMAL

                text_format = c_void_p()
                hr = dw_factory_create_text_format(
                    _dwrite_factory,
                    seg_family,
                    None,
                    weight,
                    style,
                    DWRITE_FONT_STRETCH_NORMAL,
                    float(font.size),
                    "",
                    text_format,
                )
                if hr != 0:
                    hr = dw_factory_create_text_format(
                        _dwrite_factory,
                        "Microsoft YaHei",
                        None,
                        weight,
                        style,
                        DWRITE_FONT_STRETCH_NORMAL,
                        float(font.size),
                        "",
                        text_format,
                    )
                if hr != 0:
                    continue

                try:
                    dw_text_format_set_word_wrapping(text_format, DWRITE_WORD_WRAPPING_NO_WRAP)

                    text_layout = c_void_p()
                    hr = dw_factory_create_text_layout(
                        _dwrite_factory, seg_text, _utf16_len(seg_text), text_format, 65536.0, 65536.0, text_layout
                    )
                    if hr != 0:
                        continue

                    try:
                        metrics = dw_text_layout_get_metrics(text_layout)
                        total_width += metrics.widthIncludingTrailingWhitespace
                        max_height = max(max_height, metrics.height)
                    finally:
                        com_release(text_layout)
                finally:
                    com_release(text_format)

            result = (total_width, max_height)
            _measure_cache.set(key, result)
            return result
        except Exception as e:
            logger.debug("[D2D] measure_text error: %s", e)
            return (0.0, 0.0)

    def measure_image(self, image_data) -> Tuple[float, float]:
        """测量图像自然尺寸（WIC 优先，BMP 头回退；结果按 key 缓存，与 RT 无关）"""
        cache_key = self._image_key_cache.key_for(image_data)
        if cache_key is not None:
            cached = self._image_size_cache.get(cache_key)
            if cached is not None:
                return cached

        result = _read_image_size(image_data)
        if cache_key is not None and result[0] > 0 and result[1] > 0:
            self._image_size_cache.set(cache_key, result)
        return result
