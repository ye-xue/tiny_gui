"""
渲染系统抽象接口
定义平台无关的渲染API，各平台实现具体细节

注意：此文件定义了理想的抽象层，但目前组件系统使用的是
platform/renderer.py中的具体Renderer类（简化兼容层）。
未来可以重构组件系统以使用这些抽象接口，实现真正的跨平台支持。
"""

from abc import ABC, abstractmethod
from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class Rect:
    """矩形区域（支持浮点数）
    
    注意：组件计算时可能产生浮点数坐标，
    具体实现层负责转换为平台所需的整数类型。
    """
    x: float
    y: float
    width: float
    height: float
    
    @property
    def left(self) -> float:
        return self.x
    
    @property
    def top(self) -> float:
        return self.y
    
    @property
    def right(self) -> float:
        return self.x + self.width
    
    @property
    def bottom(self) -> float:
        return self.y + self.height


@dataclass
class Color:
    """颜色"""
    r: int  # 0-255
    g: int  # 0-255
    b: int  # 0-255
    a: int = 255  # 透明度 0-255
    
    @classmethod
    def from_rgb(cls, r: int, g: int, b: int) -> 'Color':
        return cls(r, g, b, 255)
    
    @classmethod
    def from_tuple(cls, rgb: Tuple[int, int, int]) -> 'Color':
        return cls(rgb[0], rgb[1], rgb[2], 255)
    
    def to_tuple(self) -> Tuple[int, int, int]:
        return (self.r, self.g, self.b)


@dataclass
class Font:
    """字体"""
    family: str = "Microsoft YaHei"
    size: int = 14
    weight: int = 400  # 400=normal, 700=bold
    italic: bool = False
    underline: bool = False
    strikeout: bool = False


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
                      radius: float = 0.0):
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
            - GDI+ 渲染器需要调用 GdiplusShutdown
            - GDI 渲染器无需特殊处理
            - 应在应用退出时调用
        """
        pass
