"""
Tag 组件
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ...core.reactive_enhanced import Signal, ReactiveValue


class Tag(Component):
    """标签组件 - Element Plus风格，支持主题参数自定义"""
    
    def __init__(
        self, 
        text: Union[str, ReactiveValue] = "", 
        type: str = "default",
        closable: bool = False, 
        on_close: Callable = None,
        # ✅ 所有主题参数都可以自定义
        height: int = None,
        padding_x: int = None,
        font_size: int = None,
        border_radius: int = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.text = text
        self.tag_type = type
        self.closable = closable
        self._measured_size = None  # 缓存测量的尺寸
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.height = height if height is not None else DesignTokens.size.HEIGHT_SMALL
        self.padding_x = padding_x if padding_x is not None else DesignTokens.spacing.SPACING_3
        self.font_size = font_size if font_size is not None else DesignTokens.typography.FONT_SIZE_XS
        self.border_radius = border_radius if border_radius is not None else DesignTokens.border_radius.RADIUS_SM
        
        if on_close:
            # 使用新的事件系统
            self.on(EventType.MOUSE_DOWN, lambda e: self._handle_close(e, on_close))
        
        # 如果是响应式文本，订阅变化
        if isinstance(text, ReactiveValue):
            def on_text_change(v):
                self._measured_size = None  # 清除缓存
                self.mark_layout_dirty()
                self._trigger_repaint()
            self.subscribe_reactive(text, on_text_change)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """标签首选大小"""
        # 如果已经测量过，返回缓存值
        if self._measured_size:
            return self._measured_size
        
        # 使用估算值（会在 measure_with_context 时更新为精确值）
        text_len = len(str(self.text.value) if isinstance(self.text, ReactiveValue) else str(self.text)) if self.text else 5
        width = text_len * 10 + 30
        if self.closable:
            width += 15
        return (width, 24)
    
    def measure_with_context(self, context: 'IGraphicsContext') -> Tuple[int, int]:
        """
        使用图形上下文精确测量标签大小 - 返回逻辑像素
        
        Args:
            context: 图形上下文
        
        Returns:
            (宽度, 高度) 逻辑像素
        """
        if self._measured_size:
            return self._measured_size
        
        if not hasattr(context, 'measure_text'):
            return self.get_preferred_size()
        
        text_str = str(self.text.value) if isinstance(self.text, ReactiveValue) else str(self.text)
        
        # ✅ 字体大小使用逻辑像素，渲染层会自动缩放
        font = Font(size=self.font_size, weight=400)
        
        # 精确测量文本（渲染层返回逻辑像素）
        measured_width, measured_height = context.measure_text(text_str, font)
        
        # ✅ 添加内边距和关闭按钮空间（逻辑像素）
        total_width = measured_width + self.padding_x * 2
        if self.closable:
            total_width += 15  # 关闭按钮宽度（逻辑像素）
        
        # 高度至少为 self.height（逻辑像素）
        total_height = max(self.height, measured_height + 8)
        
        self._measured_size = (total_width, total_height)
        return self._measured_size
    
    def render(self, context: IGraphicsContext):
        """渲染标签 - 全部使用逻辑像素，渲染层自动转换"""
        # ✅ 根据标签类型获取颜色
        color_map = {
            'default': ('bg_overlay', 'text_secondary'),
            'primary': ('BLUE_50', 'primary'),
            'success': ('GREEN_50', 'success'),
            'warning': ('ORANGE_50', 'warning'),
            'danger': ('RED_50', 'danger'),
            'info': ('GRAY_50', 'info'),
        }
        
        # 使用映射字典，将标签类型映射到对应的颜色属性
        text_color_map = {
            'default': DesignTokens.colors.text_secondary,
            'primary': DesignTokens.colors.primary,
            'success': DesignTokens.colors.success,
            'warning': DesignTokens.colors.warning,
            'danger': DesignTokens.colors.danger,
            'info': DesignTokens.colors.info,
        }
        
        bg_key, text_key = color_map.get(self.tag_type, ('BLUE_50', 'primary'))
        # 使用状态背景色
        bg_color_map = {
            'BLUE_50': DesignTokens.colors.success_bg,
            'GREEN_50': DesignTokens.colors.success_bg,
            'ORANGE_50': DesignTokens.colors.warning_bg,
            'RED_50': DesignTokens.colors.danger_bg,
            'GRAY_50': DesignTokens.colors.info_bg,
        }
        bg_color_hex = bg_color_map.get(bg_key, DesignTokens.colors.success_bg)
        text_color_hex = text_color_map.get(text_key, DesignTokens.colors.primary)
        
        bg_color_rgb = DesignTokens.colors.to_rgb(bg_color_hex)
        text_color_rgb = DesignTokens.colors.to_rgb(text_color_hex)
        
        # 创建矩形和颜色对象
        rect = Rect(self.x, self.y, self.width, self.height)
        fill_color = Color.from_tuple(bg_color_rgb)
        
        # ✅ 绘制标签背景（圆角）- 直接使用逻辑像素
        context.draw_rectangle(
            rect,
            fill_color=fill_color,
            radius=self.border_radius  # ✅ 使用实例属性
        )
        
        # ✅ 绘制文本 - 直接使用逻辑像素
        text_str = str(self.text.value) if isinstance(self.text, ReactiveValue) else str(self.text)
        
        # ✅ 测量文本高度，计算垂直居中位置
        font = Font(size=self.font_size, weight=400)
        if hasattr(context, 'measure_text'):
            _, text_height = context.measure_text(text_str, font)
            # 计算垂直居中的y坐标
            text_y = self.y + (self.height - text_height) / 2
        else:
            # 降级方案：估算文本高度
            text_y = self.y + (self.height - self.font_size) / 2
        
        text_rect = Rect(
            self.x + self.padding_x,
            text_y,  # ✅ 使用计算后的垂直居中位置
            self.width - self.padding_x * 2 - (15 if self.closable else 0),
            self.height
        )
        text_color_obj = Color.from_tuple(text_color_rgb)
        
        context.draw_text(
            text_str,
            text_rect,
            font,
            text_color_obj
        )
        
        # ✅ 绘制关闭按钮 - 直接使用逻辑像素
        if self.closable:
            close_size = 12  # 逻辑像素
            close_rect = Rect(
                self.x + self.width - close_size - 6,
                self.y + self.height // 2 - close_size // 2,
                close_size,
                close_size
            )
            context.draw_text(
                "×",
                close_rect,
                Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400),  # 使用主题字体大小
                text_color_obj
            )

