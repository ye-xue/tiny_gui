"""
渲染系统抽象接口
定义平台无关的渲染API，各平台实现具体细节

注意：此文件定义了理想的抽象层，但目前组件系统使用的是
platform/renderer.py中的具体Renderer类（简化兼容层）。
未来可以重构组件系统以使用这些抽象接口，实现真正的跨平台支持。
"""

from abc import ABC, abstractmethod
from typing import Optional, Tuple, Literal, final


@final
class Rect:
    """矩形区域（支持浮点数）
    
    注意：组件计算时可能产生浮点数坐标，
    具体实现层负责转换为平台所需的整数类型。
    """
    __final__ = True

    __slots__ = ('x', 'y', 'width', 'height', '_right', '_bottom')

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
        return (self.x == other.x and self.y == other.y and
                self.width == other.width and self.height == other.height)
    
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

    __slots__ = ('r', 'g', 'b', 'a')

    def __init__(self, r: int, g: int, b: int, a: int = 255):
        self.r = r  # 0-255
        self.g = g  # 0-255
        self.b = b  # 0-255
        self.a = a  # 透明度 0-255

    def __eq__(self, other):
        if not isinstance(other, Color):
            return NotImplemented
        return (self.r == other.r and self.g == other.g and
                self.b == other.b and self.a == other.a)

    def __hash__(self):
        return hash((self.r, self.g, self.b, self.a))

    def __repr__(self):
        return f'Color(r={self.r}, g={self.g}, b={self.b}, a={self.a})'

    @classmethod
    def from_rgb(cls, r: int, g: int, b: int) -> 'Color':
        return cls(r, g, b, 255)

    @classmethod
    def from_rgba(cls, r: int, g: int, b: int, a: int = 255) -> 'Color':
        return cls(r, g, b, a)

    @classmethod
    def from_hex(cls, hex: str) -> 'Color':
        """从字符串解析颜色。

        支持 '#RGB'/'#RRGGBB'/'#RRGGBBAA' 十六进制，以及 'rgb()'/'rgba()' CSS 函数。
        也接受 Color（原样返回）和 3/4 元组。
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

        s = hex.strip()

        # rgb(r,g,b) / rgba(r,g,b,a)
        low = s.lower()

        def _parse_alpha(p):
            """解析 rgba 的 alpha 通道：int 直接返回；float（0.0-1.0）按比例转 0-255。"""
            f = float(p)
            if f <= 1.0 and '.' in p:
                return int(round(f * 255))
            return int(f)

        if low.startswith('rgb(') and s.endswith(')'):
            inner = s[4:-1]
            parts = [p.strip() for p in inner.split(',')]
            if len(parts) == 3:
                return cls(int(parts[0]), int(parts[1]), int(parts[2]), 255)
            if len(parts) == 4:
                return cls(int(parts[0]), int(parts[1]), int(parts[2]), _parse_alpha(parts[3]))
            raise ValueError(f"Invalid rgb() color: {hex}")
        if low.startswith('rgba(') and s.endswith(')'):
            inner = s[5:-1]
            parts = [p.strip() for p in inner.split(',')]
            if len(parts) == 4:
                return cls(int(parts[0]), int(parts[1]), int(parts[2]), _parse_alpha(parts[3]))
            raise ValueError(f"Invalid rgba() color: {hex}")

        # 十六进制：可选 '#' 前缀，支持 3/6/8 位
        h = s.lstrip('#')
        if len(h) == 3:
            h = ''.join(c * 2 for c in h)
        if len(h) == 6:
            return cls(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)
        if len(h) == 8:
            return cls(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))
        raise ValueError(f"Unsupported color format: {hex}")

    @classmethod
    def from_tuple(cls, rgb: Tuple[int, int, int]) -> 'Color':
        return cls(rgb[0], rgb[1], rgb[2], 255)

    def to_tuple(self) -> Tuple[int, int, int]:
        return (self.r, self.g, self.b)

    def to_rgb(self) -> Tuple[int, int, int]:
        """返回 RGB 元组（不含 alpha）。与 to_tuple 等价，语义更清晰。"""
        return (self.r, self.g, self.b)

    def to_hex(self) -> str:
        """返回 '#RRGGBB' 十六进制字符串（忽略 alpha）。"""
        return f'#{self.r:02x}{self.g:02x}{self.b:02x}'

    def with_alpha(self, a: int) -> 'Color':
        """返回一个修改了 alpha 的新 Color（不可变风格）。"""
        return Color(self.r, self.g, self.b, a)

    def lighten(self, factor: float) -> 'Color':
        """返回变亮版本（factor > 1）。各通道乘以 factor，clamp 到 255。"""
        return Color(
            min(int(self.r * factor), 255),
            min(int(self.g * factor), 255),
            min(int(self.b * factor), 255),
            self.a,
        )

    def darken(self, factor: float) -> 'Color':
        """返回变暗版本（0 < factor < 1）。各通道乘以 factor。"""
        return Color(
            int(self.r * factor),
            int(self.g * factor),
            int(self.b * factor),
            self.a,
        )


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

    __slots__ = ('family', 'size', 'weight', 'italic', 'underline', 'strikeout', 'fallback_families')

    def __init__(self, family: str = "Microsoft YaHei", size: int = 14,
                 weight: int = 400, italic: bool = False,
                 underline: bool = False, strikeout: bool = False,
                 fallback_families: tuple = ()):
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
        return (self.family == other.family and self.size == other.size and
                self.weight == other.weight and self.italic == other.italic and
                self.underline == other.underline and self.strikeout == other.strikeout and
                self.fallback_families == other.fallback_families)

    def __hash__(self):
        return hash((self.family, self.size, self.weight, self.italic,
                     self.underline, self.strikeout, self.fallback_families))


class IGraphicsContext(ABC):
    """图形上下文抽象接口
    
    架构说明（Flutter风格）：
    - 所有坐标和尺寸参数都是逻辑像素
    - 实现层负责将逻辑像素转换为物理像素
    - 测量方法返回的也是逻辑像素
    """
    
    @abstractmethod
    def clear(self, color: Color):
        """清空画布
        
        Args:
            color: 背景颜色
        """
        pass
    
    @abstractmethod
    def draw_rectangle(self, rect: Rect, fill_color: Optional[Color] = None,
                      border_color: Optional[Color] = None, border_width: float = 1.0,
                      radius: float = 0.0, dash: bool = False):
        """绘制矩形
        
        Args:
            rect: 矩形区域（浮点数，逻辑像素）
            fill_color: 填充颜色（可选）
            border_color: 边框颜色（可选）
            border_width: 边框宽度（浮点数，逻辑像素，默认1.0）
            radius: 圆角半径（浮点数，逻辑像素，默认0.0表示直角）
            
        Note:
            实现层负责将浮点数转换为平台所需的整数类型
        """
        pass
    
    @abstractmethod
    def draw_text(self, text: str, rect: Rect, font: Font, color: Color):
        """绘制文本
        
        Args:
            text: 文本内容
            rect: 文本区域（浮点数，逻辑像素）- 组件负责计算精确位置
            font: 字体样式
            color: 文本颜色
            
        Note:
            - 组件负责计算文本的精确位置（包括水平和垂直对齐）
            - 渲染器只负责将文本绘制到指定的rect位置
            - 实现层负责将浮点数转换为平台所需的整数类型
        """
        pass
    
    @abstractmethod
    def measure_text(self, text: str, font: Font) -> Tuple[int, int]:
        """测量文本尺寸
        
        Args:
            text: 文本内容
            font: 字体样式
            
        Returns:
            (width, height) 文本宽度和高度（逻辑像素）
        """
        pass
    
    @abstractmethod
    def measure_text_cumulative(self, text: str, font: Font) -> list:
        """测量文本每个位置的累积宽度
        
        Args:
            text: 文本内容
            font: 字体样式
            
        Returns:
            列表，每个元素是该位置之前所有字符的总宽度（逻辑像素）
            例如：text="abc" 返回 [0, width_of_a, width_of_ab, width_of_abc]
        """
        pass
    
    @abstractmethod
    def draw_ellipse(self, rect: Rect, fill_color: Color, 
                    border_color: Optional[Color] = None):
        """绘制椭圆
        
        Args:
            rect: 椭圆的外接矩形（浮点数，逻辑像素）
            fill_color: 填充颜色
            border_color: 边框颜色（可选，默认为填充色）
            
        Note:
            实现层负责将浮点数转换为平台所需的整数类型
        """
        pass
    
    @abstractmethod
    def draw_arc(self, rect: Rect, start_angle: float, sweep_angle: float,
                color: Color, width: float = 1.0):
        """绘制弧线
        
        Args:
            rect: 弧线所在椭圆的外接矩形（浮点数，逻辑像素）
            start_angle: 起始角度（度）
            sweep_angle: 扫过角度（度）
            color: 弧线颜色
            width: 线宽（浮点数，逻辑像素，默认1.0）
            
        Note:
            实现层负责将浮点数转换为平台所需的整数类型
        """
        pass
    
    @abstractmethod
    def draw_line(self, x1: float, y1: float, x2: float, y2: float, 
                 color: Color, width: float = 1.0):
        """绘制直线
        
        Args:
            x1, y1: 起点坐标（浮点数，逻辑像素）
            x2, y2: 终点坐标（浮点数，逻辑像素）
            color: 线条颜色
            width: 线宽（浮点数，逻辑像素，默认1.0）
            
        Note:
            实现层负责将浮点数转换为平台所需的整数类型
        """
        pass
    
    @abstractmethod
    def save(self):
        """保存当前绘图状态
        
        包括：画笔、画刷、字体、变换等
        应与 restore() 成对使用
        """
        pass
    
    @abstractmethod
    def restore(self):
        """恢复之前保存的绘图状态
        
        应与 save() 成对使用
        """
        pass
    
    @abstractmethod
    def save_clip(self):
        """保存当前裁剪区域"""
        pass
    
    @abstractmethod
    def clip_rect(self, x: float, y: float, width: float, height: float):
        """设置裁剪矩形区域
        
        Args:
            x, y: 左上角坐标（逻辑像素，浮点数）
            width, height: 宽高（逻辑像素，浮点数）
        """
        pass
    
    @abstractmethod
    def restore_clip(self):
        """恢复之前保存的裁剪区域"""
        pass
    
    @abstractmethod
    def draw_polygon(self, points: list, fill_color: Optional[Color] = None,
                    border_color: Optional[Color] = None, border_width: float = 1.0):
        """绘制多边形
        
        Args:
            points: 顶点列表，每个元素为 (x, y) 元组（浮点数，逻辑像素）
            fill_color: 填充颜色（可选）
            border_color: 边框颜色（可选）
            border_width: 边框宽度（浮点数，逻辑像素，默认1.0）
            
        Note:
            实现层负责将浮点数转换为平台所需的整数类型
        """
        pass
    
    @abstractmethod
    def draw_bezier(self, start: Tuple[float, float], 
                   control1: Tuple[float, float],
                   control2: Tuple[float, float],
                   end: Tuple[float, float],
                   color: Color, width: float = 1.0):
        """绘制三次贝塞尔曲线
        
        Args:
            start: 起点坐标 (x, y)（浮点数，逻辑像素）
            control1: 第一个控制点 (x, y)（浮点数，逻辑像素）
            control2: 第二个控制点 (x, y)（浮点数，逻辑像素）
            end: 终点坐标 (x, y)（浮点数，逻辑像素）
            color: 曲线颜色
            width: 线宽（浮点数，逻辑像素，默认1.0）
            
        Note:
            实现层负责将浮点数转换为平台所需的整数类型
        """
        pass
    
    @abstractmethod
    def draw_image(self, image_data, rect: Rect, opacity: float = 1.0):
        """绘制图像
        
        Args:
            image_data: 图像数据（平台特定格式，如文件路径、字节流等）
            rect: 绘制区域（浮点数，逻辑像素）
            opacity: 透明度（0.0-1.0，默认1.0完全不透明）
            
        Note:
            实现层负责处理图像缩放和透明度
        """
        pass
    
    @abstractmethod
    def draw_gradient_rect(self, rect: Rect, 
                          start_color: Color, end_color: Color,
                          horizontal: bool = True,
                          radius: float = 0.0):
        """绘制渐变矩形
        
        Args:
            rect: 矩形区域（浮点数，逻辑像素）
            start_color: 起始颜色
            end_color: 结束颜色
            horizontal: True=水平渐变，False=垂直渐变（默认True）
            radius: 圆角半径（浮点数，逻辑像素，默认0.0表示直角）
            
        Note:
            实现层负责创建渐变画刷
        """
        pass
    
    @abstractmethod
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
            
        Note:
            实现层负责创建路径渐变画刷
        """
        pass
    
    @abstractmethod
    def set_opacity(self, opacity: float):
        """设置全局透明度
        
        Args:
            opacity: 透明度（0.0-1.0），1.0为完全不透明
            
        Note:
            影响后续所有绘制操作，应与 save/restore 配合使用
        """
        pass
    
    @abstractmethod
    def rotate(self, angle: float, center_x: float = 0.0, center_y: float = 0.0):
        """旋转坐标系
        
        Args:
            angle: 旋转角度（度，顺时针为正）
            center_x: 旋转中心X坐标（浮点数，逻辑像素，默认为原点）
            center_y: 旋转中心Y坐标（浮点数，逻辑像素，默认为原点）
            
        Note:
            应与 save/restore 配合使用，避免影响其他绘制
        """
        pass
    
    @abstractmethod
    def translate(self, dx: float, dy: float):
        """平移坐标系
        
        Args:
            dx: X方向偏移量（浮点数，逻辑像素）
            dy: Y方向偏移量（浮点数，逻辑像素）
            
        Note:
            应与 save/restore 配合使用
        """
        pass
    
    @abstractmethod
    def scale(self, sx: float, sy: float):
        """缩放坐标系

        Args:
            sx: X方向缩放比例（1.0为原始大小）
            sy: Y方向缩放比例（1.0为原始大小）

        Note:
            应与 save/restore 配合使用
        """
        pass

    @abstractmethod
    def set_transform(self, a: float, b: float, c: float, d: float, e: float, f: float):
        """直接设置 2D 仿射变换矩阵

        矩阵格式（SVG/D2D 3x2 仿射矩阵）：
            | a  c  e |
            | b  d  f |
            | 0  0  1 |

        点变换：x' = a*x + c*y + e, y' = b*x + d*y + f

        Args:
            a: 水平缩放/旋转
            b: 垂直倾斜/旋转
            c: 水平倾斜/旋转
            d: 垂直缩放/旋转
            e: 水平平移
            f: 垂直平移

        Note:
            应与 save/restore 配合使用
        """
        pass
    
    @abstractmethod
    def draw_blurred_rect(self, rect: Rect, blur_radius: float, color: Color):
        """绘制模糊矩形（高斯模糊效果）
        
        Args:
            rect: 矩形区域（浮点数，逻辑像素）
            blur_radius: 模糊半径（逻辑像素，值越大越模糊）
            color: 模糊颜色
            
        Note:
            - 用于实现阴影、毛玻璃等效果
            - 模糊半径建议范围：2.0-20.0
            - 较大的模糊半径可能影响性能
        """
        pass
    
    @abstractmethod
    def draw_glow_effect(self, center_x: float, center_y: float, 
                        radius: float, glow_color: Color,
                        intensity: float = 1.0):
        """绘制发光效果
        
        Args:
            center_x: 发光中心X坐标（浮点数，逻辑像素）
            center_y: 发光中心Y坐标（浮点数，逻辑像素）
            radius: 发光半径（浮点数，逻辑像素）
            glow_color: 发光颜色
            intensity: 发光强度（0.0-1.0，默认1.0）
            
        Note:
            - 用于实现按钮悬停光晕、焦点指示器等
            - 内部使用径向渐变实现
            - 应与 save/restore 配合使用
        """
        pass
    
    @abstractmethod
    def draw_shadow(self, rect: Rect, shadow_color: Color,
                   offset_x: float = 2.0, offset_y: float = 2.0,
                   blur_radius: float = 4.0):
        """绘制阴影效果
        
        Args:
            rect: 目标矩形区域（浮点数，逻辑像素）
            shadow_color: 阴影颜色（建议使用半透明黑色）
            offset_x: 阴影X偏移量（浮点数，逻辑像素，默认2.0）
            offset_y: 阴影Y偏移量（浮点数，逻辑像素，默认2.0）
            blur_radius: 阴影模糊半径（浮点数，逻辑像素，默认4.0）
            
        Note:
            - 应在绘制实际内容之前调用
            - 阴影会自动应用模糊效果
            - 推荐使用 Color(r=0, g=0, b=0, a=60) 作为阴影颜色
        """
        pass
    
    @abstractmethod
    def create_path(self) -> 'Path':
        """创建路径对象
        
        Returns:
            Path 对象，可用于构建复杂形状
            
        Note:
            - 路径可以包含直线、曲线、弧线等
            - 路径可以用于绘制、填充、裁剪
            - 使用后需要调用 path.dispose() 释放资源
        """
        pass
    
    @abstractmethod
    def draw_path(self, path: 'Path', fill_color: Optional[Color] = None,
                 border_color: Optional[Color] = None, border_width: float = 1.0,
                 linecap: Literal["round", "flat", "square"] = "round",
                 linejoin: Literal["round", "miter", "bevel"] = "round"):
        """绘制路径

        Args:
            path: Path 对象
            fill_color: 填充颜色（可选）
            border_color: 边框颜色（可选）
            border_width: 边框宽度（浮点数，逻辑像素，默认1.0）
            linecap: 线帽样式 "round" / "flat" / "square"（默认 "round"）
            linejoin: 线连接样式 "round" / "miter" / "bevel"（默认 "round"）
        """
        pass
    
    @abstractmethod
    def clip_path(self, path: 'Path'):
        """使用路径进行裁剪
        
        Args:
            path: Path 对象，定义裁剪区域
            
        Note:
            - 应与 save_clip() / restore_clip() 配合使用
            - 支持任意形状的裁剪
        """
        pass

    def create_bitmap_cache(self, cache_id, width: float, height: float, draw_fn) -> bool:
        """创建位图缓存

        将绘制操作离屏渲染到位图中，后续通过 draw_bitmap_cache 直接绘制位图，
        避免重复的路径构建和光栅化开销。

        Args:
            cache_id: 缓存唯一标识（如 ('bmp', hash, size, color)）
            width: 缓存位图宽度（逻辑像素）
            height: 缓存位图高度（逻辑像素）
            draw_fn: 绘制回调函数，签名为 draw_fn(ctx: IGraphicsContext)，
                     在离屏上下文中执行实际绘制操作

        Returns:
            bool: 缓存是否创建成功

        Note:
            - 默认实现不缓存，直接返回 False，组件应回退到直接渲染
            - 平台实现可重写此方法以支持离屏渲染
            - 缓存应持久化，直到显式清除或渲染目标失效
        """
        return False

    def draw_bitmap_cache(self, cache_id, rect: 'Rect', opacity: float = 1.0) -> bool:
        """绘制缓存的位图

        Args:
            cache_id: 缓存唯一标识（与 create_bitmap_cache 一致）
            rect: 目标绘制区域
            opacity: 透明度（0.0~1.0）

        Returns:
            bool: 是否成功绘制缓存位图，False 表示缓存不存在

        Note:
            - 默认实现返回 False，组件应回退到直接渲染
        """
        return False

    def invalidate_bitmap_cache(self, cache_id=None):
        pass


class Path:
    """路径对象抽象类
    
    用于构建复杂的矢量图形路径，支持：
    - 直线、曲线、弧线
    - 矩形、椭圆、多边形
    - 贝塞尔曲线
    - 路径组合（添加、减去、交集等）
    """
    
    def __init__(self):
        """初始化路径"""
        pass
    
    def move_to(self, x: float, y: float):
        """移动当前点到指定位置（不绘制）
        
        Args:
            x, y: 目标坐标（逻辑像素）
        """
        pass
    
    def line_to(self, x: float, y: float):
        """从当前点绘制直线到指定位置
        
        Args:
            x, y: 终点坐标（逻辑像素）
        """
        pass
    
    def arc_to(self, rect: Rect, start_angle: float, sweep_angle: float):
        """绘制弧线
        
        Args:
            rect: 弧线所在椭圆的外接矩形
            start_angle: 起始角度（度）
            sweep_angle: 扫过角度（度）
        """
        pass
    
    def bezier_to(self, control1_x: float, control1_y: float,
                 control2_x: float, control2_y: float,
                 end_x: float, end_y: float):
        """绘制三次贝塞尔曲线
        
        Args:
            control1_x, control1_y: 第一个控制点
            control2_x, control2_y: 第二个控制点
            end_x, end_y: 终点坐标
        """
        pass
    
    def add_rect(self, rect: Rect, radius: float = 0.0):
        """添加矩形到路径
        
        Args:
            rect: 矩形区域
            radius: 圆角半径（默认0.0表示直角）
        """
        pass
    
    def add_ellipse(self, rect: Rect):
        """添加椭圆到路径
        
        Args:
            rect: 椭圆的外接矩形
        """
        pass
    
    def add_polygon(self, points: list):
        """添加多边形到路径
        
        Args:
            points: 顶点列表，每个元素为 (x, y) 元组
        """
        pass
    
    def close(self):
        """闭合路径（连接当前点到起点）"""
        pass
    
    def dispose(self):
        """释放路径资源"""
        pass


class IRenderer(ABC):
    """渲染器抽象接口
    
    负责管理图形上下文和绘制流程。
    支持双缓冲、DPI缩放等高级特性。
    """
    
    @abstractmethod
    def create_context(self, *args, **kwargs) -> IGraphicsContext:
        """创建图形上下文
        
        Args:
            *args, **kwargs: 平台特定的参数
            
        Returns:
            图形上下文对象
            
        Note:
            Windows实现需要HDC，因此此方法可能抛出NotImplementedError
            建议使用 begin_paint() 代替
        """
        pass
    
    @abstractmethod
    def begin_paint(self, window_handle) -> IGraphicsContext:
        """开始绘制
        
        Args:
            window_handle: 窗口句柄（平台特定类型）
            
        Returns:
            图形上下文对象
            
        Note:
            Windows实现使用双缓冲，返回内存DC的上下文
        """
        pass
    
    @abstractmethod
    def end_paint(self, window_handle, context: IGraphicsContext):
        """结束绘制
        
        Args:
            window_handle: 窗口句柄
            context: 之前begin_paint返回的图形上下文
            
        Note:
            Windows实现会将内存DC内容复制到屏幕DC
        """
        pass
    
    @abstractmethod
    def invalidate(self, window_handle, rect: Optional[Rect] = None):
        """使区域无效，触发重绘
        
        Args:
            window_handle: 窗口句柄
            rect: 需要重绘的区域（可选，None表示整个客户区）
        """
        pass
    
    @abstractmethod
    def get_client_rect(self, window_handle) -> Rect:
        """获取客户区矩形
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            客户区矩形（逻辑像素）
        """
        pass
    
    @abstractmethod
    def shutdown(self):
        """关闭渲染器，释放全局资源
        
        Note:
            - 渲染器需要释放平台相关资源
            - 应在应用退出时调用
        """
        pass
    
    @abstractmethod
    def get_performance_stats(self) -> dict:
        """获取渲染性能统计信息
        
        Returns:
            包含性能指标的字典，例如：
            {
                'fps': float,          # 当前帧率
                'frame_time_ms': float, # 上一帧耗时（毫秒）
                'draw_calls': int      # 绘制调用次数
            }
        """
        pass
    
    @abstractmethod
    def set_window_scale_factor(self, window_handle, scale: float):
        """
        设置指定窗口的自定义缩放因子
        
        Args:
            window_handle: 窗口句柄
            scale: 缩放比例，1.0 为原始大小，>1.0 放大，<1.0 缩小
            
        Note:
            - 此方法由 Window 调用，用于通知渲染层缩放比例变化
            - 渲染层应使用此缩放比例进行 逻辑像素→物理像素 的转换
        """
        pass
    
    @abstractmethod
    def measure_text(self, text: str, font: Font) -> Tuple[float, float]:
        """
        测量文本尺寸（精确测量）
        
        Args:
            text: 文本内容
            font: 字体样式
            
        Returns:
            (width, height) 文本宽度和高度（逻辑像素）
            
        Note:
            - 这是一个独立于绘制上下文的测量方法
            - 可以在布局阶段安全调用，不会干扰正常的绘制流程
            - 实现层可以使用离屏 Graphics、缓存或其他优化策略
            - 组件不需要关心具体实现细节
        """
        pass
