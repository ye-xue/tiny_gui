"""
Windows平台渲染器实现
实现平台无关的渲染抽象接口
直接调用Windows API，不依赖WindowsBackend
"""
import os
import ctypes
from typing import Optional, Tuple
from ctypes import wintypes, windll, byref, Structure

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


class WindowsGraphicsContext(IGraphicsContext):
    """Windows图形上下文实现
    
    架构说明（Flutter风格）：
    - 组件的 x, y, width, height 存储的是逻辑像素
    - 绘制参数（font_size, border_width, radius等）也是逻辑像素
    - 渲染层统一将所有值转换为物理像素
    """
    
    def __init__(self, hdc, dpi_scale: float = 1.0, window_handle=None, width=0, height=0):
        self.hdc = hdc  # HDC 句柄（可能是 int 或 c_void_p）
        self._saved_objects = []
        self._saved_dc_states = []  # ✅ 保存 SaveDC 返回的状态 ID
        self.dpi_scale = dpi_scale  # DPI 缩放比例
        self.window_handle = window_handle  # ✅ 保存窗口句柄
        self.width = width  # ✅ 保存客户区宽度
        self.height = height  # ✅ 保存客户区高度
    
    def _scale(self, value: float) -> int:
        """将逻辑像素（浮点数）转换为物理像素（整数）
        
        Args:
            value: 逻辑像素值（可能是浮点数）
            
        Returns:
            物理像素值（整数）
        
        Note:
            使用 round() 而不是 int()，避免直接截断导致的精度损失。
            例如：int(375.999) = 375 (错误)，round(375.999) = 376 (正确)
        """
        return round(value * self.dpi_scale)
    
    def _to_win_rect(self, rect) -> wintypes.RECT:
        """将逻辑像素的Rect转换为物理像素的RECT
        
        注意：为了避免浮点数精度损失，应该先计算宽高再缩放，
        而不是分别缩放 left/right/top/bottom 后相减。
        """
        # ✅ 先缩放 left 和 top
        scaled_left = self._scale(rect.left)
        scaled_top = self._scale(rect.top)
        
        # ✅ 先计算宽高再缩放，避免精度损失
        scaled_width = self._scale(rect.width)
        scaled_height = self._scale(rect.height)
        
        print(f"[SCALE_RECT] logical=({rect.left:.1f}, {rect.top:.1f}, {rect.width:.2f}, {rect.height:.2f}) -> physical=({scaled_left}, {scaled_top}, {scaled_width}, {scaled_height})")
        
        return wintypes.RECT(
            scaled_left,
            scaled_top,
            scaled_left + scaled_width,
            scaled_top + scaled_height
        )
    
    def clear(self, color: Color):
        """清空画布 - 使用FillRect可靠填充背景"""
        # 注意：颜色格式是 BGR，不是 RGB！
        bgr_color = (color.b << 16) | (color.g << 8) | color.r
        
        # 创建画刷
        brush = gdi32.CreateSolidBrush(bgr_color)
        
        # 使用实际的客户区大小
        width = self.width if self.width > 0 else 10000
        height = self.height if self.height > 0 else 10000
        
        # 使用FillRect填充整个客户区（比PatBlt更可靠）
        fill_rect = wintypes.RECT(0, 0, width, height)
        user32.FillRect(ctypes.c_void_p(self.hdc), ctypes.byref(fill_rect), ctypes.c_void_p(brush))
        
        # 清理画刷
        gdi32.DeleteObject(brush)
    
    def draw_rectangle(self, rect: Rect, fill_color: Optional[Color] = None,
                      border_color: Optional[Color] = None, border_width: float = 1.0,
                      radius: float = 0.0):
        """绘制矩形 - 接收浮点数逻辑像素，自动转换为整数物理像素
        
        Args:
            rect: 矩形区域（浮点数，逻辑像素）
            fill_color: 填充颜色（可选）
            border_color: 边框颜色（可选）
            border_width: 边框宽度（浮点数，逻辑像素）
            radius: 圆角半径（浮点数，逻辑像素）
        """
        # 统一转换：Rect、border_width、radius 都从浮点数逻辑像素转为整数物理像素
        win_rect = self._to_win_rect(rect)
        scaled_border_width = max(1, self._scale(border_width))
        scaled_radius = self._scale(radius)
        
        if fill_color:
            brush = gdi32.CreateSolidBrush(
                (fill_color.b << 16) | (fill_color.g << 8) | fill_color.r
            )
            old_brush = gdi32.SelectObject(ctypes.c_void_p(self.hdc), brush)
            
            if radius > 0:
                # ✅ 使用缩放后的RECT坐标
                gdi32.RoundRect(
                    ctypes.c_void_p(self.hdc),
                    win_rect.left, win_rect.top, win_rect.right, win_rect.bottom,
                    scaled_radius * 2, scaled_radius * 2
                )
            else:
                # 使用 PatBlt 代替 FillRect - ✅ 使用缩放后的坐标
                gdi32.PatBlt(
                    ctypes.c_void_p(self.hdc),
                    win_rect.left, win_rect.top,
                    win_rect.right - win_rect.left, win_rect.bottom - win_rect.top,
                    0x000F0001  # PATCOPY
                )
            
            gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_brush)
            gdi32.DeleteObject(brush)
        
        if border_color:
            pen = gdi32.CreatePen(
                0, scaled_border_width,
                (border_color.b << 16) | (border_color.g << 8) | border_color.r
            )
            old_pen = gdi32.SelectObject(ctypes.c_void_p(self.hdc), pen)
            
            # 选择空画刷以避免填充
            null_brush = gdi32.GetStockObject(5)  # NULL_BRUSH
            old_brush = gdi32.SelectObject(ctypes.c_void_p(self.hdc), null_brush)
            
            if radius > 0:
                # ✅ 使用缩放后的RECT坐标
                gdi32.RoundRect(
                    ctypes.c_void_p(self.hdc),
                    win_rect.left, win_rect.top, win_rect.right, win_rect.bottom,
                    scaled_radius * 2, scaled_radius * 2
                )
            else:
                # ✅ 使用缩放后的RECT坐标
                gdi32.Rectangle(
                    ctypes.c_void_p(self.hdc),
                    win_rect.left, win_rect.top, win_rect.right, win_rect.bottom
                )
            
            gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_brush)
            gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_pen)
            gdi32.DeleteObject(pen)
    
    def draw_text(self, text: str, rect: Rect, font: Font, color: Color):
        """绘制文本 - 接收逻辑像素，自动转换为物理像素
        
        Note:
            组件负责计算文本的精确位置（包括水平和垂直对齐）
            渲染器只负责将文本绘制到指定的rect位置
            ✅ 文本应已经在组件层面被裁剪，这里直接绘制
        """
        # 统一转换：字体大小和Rect都从逻辑像素转为物理像素
        scaled_size = self._scale(font.size)
        win_rect = self._to_win_rect(rect)
        
        # 创建字体
        hfont = gdi32.CreateFontW(
            -scaled_size,                     # nHeight (应用 DPI 缩放)
            0,                                # nWidth
            0,                                # nEscapement
            0,                                # nOrientation
            font.weight,                      # fnWeight
            1 if font.italic else 0,         # fdwItalic
            1 if font.underline else 0,      # fdwUnderline
            1 if font.strikeout else 0,      # fdwStrikeOut
            0,                                # fdwCharSet
            0,                                # fdwOutputPrecision
            0,                                # fdwClipPrecision
            0,                                # fdwQuality
            0,                                # fdwPitchAndFamily
            font.family                       # lpszFace
        )
        
        old_font = gdi32.SelectObject(ctypes.c_void_p(self.hdc), hfont)
        
        # 设置文本颜色
        gdi32.SetTextColor(
            ctypes.c_void_p(self.hdc),
            (color.b << 16) | (color.g << 8) | color.r
        )
        gdi32.SetBkMode(ctypes.c_void_p(self.hdc), 1)  # TRANSPARENT
        
        # ✅ 绘制文本 - 使用 DT_LEFT 左对齐，DT_SINGLELINE 单行显示
        # ⚠️ 不使用 DT_WORDBREAK，避免单行输入框换行
        flags = 0x00000000 | 0x00000020  # DT_LEFT | DT_SINGLELINE
        
        # ✅ 关键修复：DrawTextW 需要 UTF-16 代码单元的数量，而不是 Python 字符数
        utf16_length = len(text.encode('utf-16-le')) // 2
        
        user32.DrawTextW(ctypes.c_void_p(self.hdc), text, utf16_length, win_rect, flags)
        
        # 清理字体
        gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_font)
        gdi32.DeleteObject(hfont)
    
    def measure_text(self, text: str, font: Font) -> Tuple[float, float]:
        """测量文本大小 - 接收逻辑像素，返回浮点数逻辑像素
        
        Args:
            text: 文本内容
            font: 字体样式（size为逻辑像素）
            
        Returns:
            (width, height) 文本宽度和高度（浮点数，逻辑像素）
        """
        # 统一转换：字体大小从逻辑像素转为物理像素
        scaled_size = self._scale(font.size)
        
        # 创建字体
        hfont = gdi32.CreateFontW(
            -scaled_size,                     # nHeight (应用 DPI 缩放)
            0,                                # nWidth
            0,                                # nEscapement
            0,                                # nOrientation
            font.weight,                      # fnWeight
            1 if font.italic else 0,         # fdwItalic
            1 if font.underline else 0,      # fdwUnderline
            1 if font.strikeout else 0,      # fdwStrikeOut
            0,                                # fdwCharSet
            0,                                # fdwOutputPrecision
            0,                                # fdwClipPrecision
            0,                                # fdwQuality
            0,                                # fdwPitchAndFamily
            font.family                       # lpszFace
        )
        
        old_font = gdi32.SelectObject(ctypes.c_void_p(self.hdc), hfont)
        
        # 使用 SIZE 结构接收文本尺寸
        class SIZE(ctypes.Structure):
            _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]
        
        size = SIZE()
        
        # ✅ 关键修复：GetTextExtentPoint32W 也需要 UTF-16 代码单元的数量
        utf16_length = len(text.encode('utf-16-le')) // 2
        
        # 获取文本尺寸（物理像素）
        gdi32.GetTextExtentPoint32W(
            ctypes.c_void_p(self.hdc),
            text,
            utf16_length,
            ctypes.byref(size)
        )
        
        # 清理
        gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_font)
        gdi32.DeleteObject(hfont)
        
        # ✅ 将物理像素转换为浮点数逻辑像素返回
        logical_width = size.cx / self.dpi_scale
        logical_height = size.cy / self.dpi_scale
        
        return (logical_width, logical_height)
    
    def measure_text_cumulative(self, text: str, font: Font) -> list:
        """
        测量文本每个位置的累积宽度
        
        Args:
            text: 要测量的文本
            font: 字体
            
        Returns:
            列表，每个元素是该位置之前所有字符的总宽度
            例如：text="abc" 返回 [0, width_of_a, width_of_ab, width_of_abc]
        """
        if not text:
            return [0]
            
        # 统一转换：字体大小从逻辑像素转为物理像素
        scaled_size = self._scale(font.size)
        
        # 创建字体
        hfont = gdi32.CreateFontW(
            -scaled_size, 0, 0, 0, font.weight,
            0, 0, 0, 0, 0, 0, 0, 0, font.family
        )
        
        old_font = gdi32.SelectObject(ctypes.c_void_p(self.hdc), hfont)
        
        # 使用 SIZE 结构接收文本尺寸
        class SIZE(ctypes.Structure):
            _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]
        
        # 计算每个位置的累积宽度（物理像素）
        widths = [0]  # 位置 0 的宽度为 0
        for i in range(1, len(text) + 1):
            size = SIZE()
            gdi32.GetTextExtentPoint32W(
                ctypes.c_void_p(self.hdc),
                text[:i],
                i,
                ctypes.byref(size)
            )
            widths.append(size.cx)
        
        
        # 清理
        gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_font)
        gdi32.DeleteObject(hfont)
        
        # ✅ 将物理像素转换为浮点数逻辑像素返回
        logical_widths = [w / self.dpi_scale for w in widths]
        return logical_widths
    
    def draw_ellipse(self, rect: Rect, fill_color: Color, 
                    border_color: Optional[Color] = None):
        """绘制椭圆 - 接收浮点数逻辑像素，自动转换为整数物理像素
        
        Args:
            rect: 椭圆的外接矩形（浮点数，逻辑像素）
            fill_color: 填充颜色
            border_color: 边框颜色（可选）
        """
        # 统一转换：Rect从浮点数逻辑像素转为整数物理像素
        win_rect = self._to_win_rect(rect)
        
        # 创建填充画刷
        brush = gdi32.CreateSolidBrush(
            (fill_color.b << 16) | (fill_color.g << 8) | fill_color.r
        )
        old_brush = gdi32.SelectObject(ctypes.c_void_p(self.hdc), brush)
        
        # 创建画笔 - 边框宽度自动缩放
        pen_color = border_color if border_color else fill_color
        scaled_width = max(1, self._scale(1))  # 默认1px边框
        pen = gdi32.CreatePen(
            0, scaled_width,
            (pen_color.b << 16) | (pen_color.g << 8) | pen_color.r
        )
        old_pen = gdi32.SelectObject(ctypes.c_void_p(self.hdc), pen)
        
        # 绘制椭圆（使用已缩放的rect）
        gdi32.Ellipse(
            ctypes.c_void_p(self.hdc),
            win_rect.left, win_rect.top, win_rect.right, win_rect.bottom
        )
        
        # 清理
        gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_pen)
        gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_brush)
        gdi32.DeleteObject(pen)
        gdi32.DeleteObject(brush)
    
    def draw_arc(self, rect: Rect, start_angle: float, sweep_angle: float,
                color: Color, width: float = 1.0):
        """绘制弧线 - 接收浮点数逻辑像素，自动转换为整数物理像素
        
        Args:
            rect: 弧线所在椭圆的外接矩形（浮点数，逻辑像素）
            start_angle: 起始角度（度）
            sweep_angle: 扫过角度（度）
            color: 弧线颜色
            width: 线宽（浮点数，逻辑像素）
        """
        import math
        
        # 统一转换：Rect和width从浮点数逻辑像素转为整数物理像素
        win_rect = self._to_win_rect(rect)
        scaled_width = max(1, self._scale(width))
        
        # 创建画笔
        pen = gdi32.CreatePen(
            0, scaled_width,
            (color.b << 16) | (color.g << 8) | color.r
        )
        old_pen = gdi32.SelectObject(ctypes.c_void_p(self.hdc), pen)
        
        # 计算起始点和终止点（使用已缩放的rect）
        center_x = (win_rect.left + win_rect.right) // 2
        center_y = (win_rect.top + win_rect.bottom) // 2
        radius_x = (win_rect.right - win_rect.left) // 2
        radius_y = (win_rect.bottom - win_rect.top) // 2
        
        start_rad = math.radians(start_angle)
        end_rad = math.radians(start_angle + sweep_angle)
        
        x_start = center_x + int(radius_x * math.cos(start_rad))
        y_start = center_y - int(radius_y * math.sin(start_rad))
        x_end = center_x + int(radius_x * math.cos(end_rad))
        y_end = center_y - int(radius_y * math.sin(end_rad))
        
        # 绘制弧线（使用已缩放的rect）
        gdi32.Arc(
            ctypes.c_void_p(self.hdc),
            win_rect.left, win_rect.top, win_rect.right, win_rect.bottom,
            x_start, y_start, x_end, y_end
        )
        
        # 清理
        gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_pen)
        gdi32.DeleteObject(pen)
    
    def draw_line(self, x1: float, y1: float, x2: float, y2: float, 
                 color: Color, width: float = 1.0):
        """绘制直线 - 接收浮点数逻辑像素，自动转换为整数物理像素
        
        Args:
            x1, y1: 起点坐标（浮点数，逻辑像素）
            x2, y2: 终点坐标（浮点数，逻辑像素）
            color: 线条颜色
            width: 线宽（浮点数，逻辑像素）
        """
        # 统一转换：坐标和线宽从浮点数逻辑像素转为整数物理像素
        scaled_x1 = self._scale(x1)
        scaled_y1 = self._scale(y1)
        scaled_x2 = self._scale(x2)
        scaled_y2 = self._scale(y2)
        scaled_width = max(1, self._scale(width))
        
        pen = gdi32.CreatePen(
            0, scaled_width,
            (color.b << 16) | (color.g << 8) | color.r
        )
        old_pen = gdi32.SelectObject(ctypes.c_void_p(self.hdc), pen)
        
        gdi32.MoveToEx(ctypes.c_void_p(self.hdc), scaled_x1, scaled_y1, None)
        gdi32.LineTo(ctypes.c_void_p(self.hdc), scaled_x2, scaled_y2)
        
        gdi32.SelectObject(ctypes.c_void_p(self.hdc), old_pen)
        gdi32.DeleteObject(pen)
    
    def save(self):
        """保存当前绘图状态
        
        保存HDC的状态，包括画笔、画刷、字体等
        应与 restore() 成对使用
        """
        # Windows GDI 没有直接的 SaveDC/RestoreDC 用于复杂状态
        # 这里我们使用一个简单的标记机制
        self._saved_objects.append(True)
    
    def restore(self):
        """恢复之前保存的绘图状态
        
        应与 save() 成对使用
        """
        if self._saved_objects:
            self._saved_objects.pop()
        # 注意：GDI的状态恢复比较复杂，这里只是简单的标记
        # 实际使用时应避免嵌套太深
    
    def save_clip(self):
        """保存当前裁剪区域"""
        # 使用 SaveDC 保存设备上下文状态
        state_id = gdi32.SaveDC(ctypes.c_void_p(self.hdc))
        self._saved_dc_states.append(state_id)
    
    def clip_rect(self, x: float, y: float, width: float, height: float):
        """设置裁剪矩形区域
        
        Args:
            x, y: 左上角坐标（逻辑像素，浮点数）
            width, height: 宽高（逻辑像素，浮点数）
        """
        # 转换为物理像素（使用 round 而不是 int）
        physical_x = self._scale(x)
        physical_y = self._scale(y)
        physical_width = self._scale(width)
        physical_height = self._scale(height)
        
        # 创建矩形裁剪区域
        region = gdi32.CreateRectRgn(physical_x, physical_y, 
                                     physical_x + physical_width, 
                                     physical_y + physical_height)
        
        if region == 0 or region is None:
            return
        
        # 设置为裁剪区域（替换当前裁剪区域）
        gdi32.SelectClipRgn(ctypes.c_void_p(self.hdc), ctypes.c_void_p(region))
        
        # 删除区域对象（GDI已经复制了区域数据）
        gdi32.DeleteObject(ctypes.c_void_p(region))
    
    def restore_clip(self):
        """恢复之前保存的裁剪区域"""
        if self._saved_dc_states:
            state_id = self._saved_dc_states.pop()
            # 使用 RestoreDC 恢复到之前的状态
            gdi32.RestoreDC(ctypes.c_void_p(self.hdc), state_id)


class WindowsRenderer(IRenderer):
    """Windows渲染器实现（支持双缓冲）"""
    
    def __init__(self):
        self._paint_structs = {}  # 保存每个窗口的PAINTSTRUCT
        self._memory_dc = {}  # {hwnd: memory_dc} 内存DC缓存
        self._memory_bitmap = {}  # {hwnd: bitmap} 内存位图缓存
        self._last_size = {}  # {hwnd: (width, height)} 上次窗口大小
    
    @staticmethod
    def get_global_dpi_scale(window_handle=None) -> float:
        """
        获取全局 DPI 缩放比例（静态方法）
        
        Args:
            window_handle: 窗口句柄（可选），用于 Per-Monitor DPI
                          如果为 None，则返回系统 DPI
        
        Returns:
            DPI 缩放比例（1.0 = 96 DPI, 1.25 = 120 DPI, 等）
        """
        try:
            if window_handle:
                # 获取指定窗口的 DPI（Per-Monitor DPI Aware）
                dpi = user32.GetDpiForWindow(window_handle)
            else:
                # 获取系统 DPI
                hdc = user32.GetDC(None)
                dpi = gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
                user32.ReleaseDC(None, hdc)
            
            return dpi / 96.0
        except Exception:
            # 降级方案：假设 96 DPI
            return 1.0
    
    def create_context(self) -> IGraphicsContext:
        """创建图形上下文（需要HDC）"""
        raise NotImplementedError("Use begin_paint() instead")
    
    def begin_paint(self, window_handle) -> IGraphicsContext:
        """开始绘制（双缓冲）"""
        ps = PAINTSTRUCT()
        hdc = user32.BeginPaint(window_handle, byref(ps))
        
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
                gdi32.DeleteDC(ctypes.c_void_p(self._memory_dc[window_handle]))
                del self._memory_dc[window_handle]
            if window_handle in self._memory_bitmap:
                gdi32.DeleteObject(ctypes.c_void_p(self._memory_bitmap[window_handle]))
                del self._memory_bitmap[window_handle]
            self._last_size[window_handle] = (width, height)
        
        # 创建内存DC（如果不存在）
        if window_handle not in self._memory_dc:
            mem_dc = gdi32.CreateCompatibleDC(ctypes.c_void_p(hdc))
            bitmap = gdi32.CreateCompatibleBitmap(ctypes.c_void_p(hdc), width, height)
            gdi32.SelectObject(ctypes.c_void_p(mem_dc), ctypes.c_void_p(bitmap))
            
            # 创建内存DC后，立即用白色填充
            init_brush = gdi32.GetStockObject(0)  # WHITE_BRUSH
            old_brush = gdi32.SelectObject(ctypes.c_void_p(mem_dc), ctypes.c_void_p(init_brush))
            init_rect = wintypes.RECT(0, 0, width, height)
            user32.FillRect(ctypes.c_void_p(mem_dc), byref(init_rect), ctypes.c_void_p(init_brush))
            gdi32.SelectObject(ctypes.c_void_p(mem_dc), old_brush)
            
            self._memory_dc[window_handle] = mem_dc
            self._memory_bitmap[window_handle] = bitmap
        else:
            # 内存DC已存在，但仍然需要确保背景是白色的（窗口大小变化时）
            last_size = self._last_size.get(window_handle)
            current_size = (width, height)
            if last_size != current_size:
                init_brush = gdi32.GetStockObject(0)  # WHITE_BRUSH
                old_brush = gdi32.SelectObject(ctypes.c_void_p(self._memory_dc[window_handle]), ctypes.c_void_p(init_brush))
                init_rect = wintypes.RECT(0, 0, width, height)
                user32.FillRect(ctypes.c_void_p(self._memory_dc[window_handle]), byref(init_rect), ctypes.c_void_p(init_brush))
                gdi32.SelectObject(ctypes.c_void_p(self._memory_dc[window_handle]), old_brush)
        
        # 保存PAINTSTRUCT以便end_paint使用
        self._paint_structs[window_handle] = ps
        
        # 获取 DPI 缩放比例
        dpi_scale = self._get_dpi_scale(window_handle)
        
        # 返回内存DC的图形上下文（带 DPI 缩放）
        return WindowsGraphicsContext(self._memory_dc[window_handle], dpi_scale, window_handle, width, height)
    
    def _get_dpi_scale(self, window_handle) -> float:
        """获取窗口的 DPI 缩放比例"""
        try:
            # 尝试获取窗口的 DPI
            dpi = user32.GetDpiForWindow(window_handle)
            return dpi / 96.0
        except:
            try:
                # 降级为系统 DPI
                hdc = user32.GetDC(None)
                dpi = gdi32.GetDeviceCaps(ctypes.c_void_p(hdc), 88)  # LOGPIXELSX
                user32.ReleaseDC(None, hdc)
                return dpi / 96.0
            except:
                return 1.0
    
    def end_paint(self, window_handle, context: IGraphicsContext):
        """结束绘制（双缓冲，将内存DC复制到屏幕DC）"""
        if window_handle in self._paint_structs:
            ps = self._paint_structs.pop(window_handle)
            
            # 获取客户区大小
            client_rect = wintypes.RECT()
            user32.GetClientRect(window_handle, byref(client_rect))
            width = int(client_rect.right - client_rect.left)
            height = int(client_rect.bottom - client_rect.top)
            
            # 确保宽度和高度为正数
            if width <= 0 or height <= 0:
                user32.EndPaint(window_handle, byref(ps))
                return
            
            # 将内存DC的内容复制到屏幕DC（双缓冲的关键）
            if window_handle in self._memory_dc:
                result = gdi32.BitBlt(
                    ctypes.c_void_p(ps.hdc),                      # 目标DC（屏幕）
                    ctypes.c_int(0),                              # 目标X
                    ctypes.c_int(0),                              # 目标Y
                    ctypes.c_int(width),                          # 宽度
                    ctypes.c_int(height),                         # 高度
                    ctypes.c_void_p(self._memory_dc[window_handle]),  # 源DC（内存）
                    ctypes.c_int(0),                              # 源X
                    ctypes.c_int(0),                              # 源Y
                    0x00CC0020                                    # SRCCOPY
                )
                # print(f"[DEBUG RENDERER] BitBlt result: {result}", flush=True)
            
            user32.EndPaint(window_handle, byref(ps))
    
    def invalidate(self, window_handle, rect: Optional[Rect] = None):
        """使区域无效，触发重绘"""
        if rect:
            win_rect = wintypes.RECT(
                rect.left, rect.top, rect.right, rect.bottom
            )
            user32.InvalidateRect(window_handle, byref(win_rect), False)
        else:
            user32.InvalidateRect(window_handle, None, False)
    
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
            gdi32.DeleteDC(ctypes.c_void_p(self._memory_dc[window_handle]))
            del self._memory_dc[window_handle]
        if window_handle in self._memory_bitmap:
            gdi32.DeleteObject(ctypes.c_void_p(self._memory_bitmap[window_handle]))
            del self._memory_bitmap[window_handle]
        if window_handle in self._last_size:
            del self._last_size[window_handle]
    
    def create_measure_context(self, window_handle) -> IGraphicsContext:
        """
        创建用于测量的图形上下文
        
        用于在非绘制期间进行文本测量（如鼠标点击时）
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            图形上下文，使用后必须调用 release_measure_context 释放
        """
        hdc = user32.GetDC(window_handle)
        dpi_scale = 1.0
        
        # 尝试获取 DPI 缩放
        try:
            dpi = user32.GetDpiForWindow(window_handle)
            if dpi > 0:
                dpi_scale = dpi / 96.0
        except:
            pass
        
        return WindowsGraphicsContext(hdc, dpi_scale)
    
    def release_measure_context(self, window_handle, context: IGraphicsContext):
        """
        释放测量用的图形上下文
        
        Args:
            window_handle: 窗口句柄
            context: 要释放的上下文
        """
        if context and hasattr(context, 'hdc'):
            user32.ReleaseDC(window_handle, context.hdc)
