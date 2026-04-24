"""
Button 组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ...core.focus_manager import focus_manager
from ...core.reactive_enhanced import Signal, ReactiveValue


class Button(Component):
    """按钮组件 - Element Plus风格（普通按钮）"""
    
    def __init__(
        self, 
        text: Union[str, ReactiveValue] = "Button", 
        type: str = "default",
        on_click: Callable = None,
        # ✅ 所有主题参数都可以自定义
        height: int = None,
        padding_x: int = None,
        font_size: int = None,
        border_radius: int = None,
        # 启用/禁用状态（支持响应式）
        enabled: Union[bool, ReactiveValue] = True,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.text = text
        self.button_type = type
        self.hovered = False
        self.pressed = False
        
        # ✅ 处理 enabled 的响应式支持
        if isinstance(enabled, ReactiveValue):
            # 如果是响应式值，订阅变化
            self._enabled_signal = enabled
            self.enabled = enabled.value  # 初始值
            self.subscribe_reactive(enabled, lambda v: self._on_enabled_changed(v))
        else:
            # 普通布尔值
            self._enabled_signal = None
            self.enabled = enabled
        
        # ✅ 使用设计令牌或自定义参数（逻辑像素）
        self.height = height if height is not None else DesignTokens.size.HEIGHT_LARGE
        self.padding_x = padding_x if padding_x is not None else DesignTokens.spacing.SPACING_5
        self.font_size = font_size if font_size is not None else DesignTokens.typography.FONT_SIZE_BASE
        self.border_radius = border_radius if border_radius is not None else DesignTokens.border_radius.RADIUS_BUTTON
        
        # 创建内部 Text 组件来渲染文字
        from .text import Text
        self._text_component = Text(
            text=text,
            type="default",
            font_size=self.font_size,
            bold=False
        )
        
        # 注册鼠标移入事件
        self.on(EventType.MOUSE_ENTER, lambda e: self._handle_mouse_enter(e))
        # 注册鼠标移出事件
        self.on(EventType.MOUSE_LEAVE, lambda e: self._handle_mouse_leave(e))
        
        # 注册点击事件 - MOUSE_DOWN 设置 pressed，MOUSE_UP 清除并执行回调
        if on_click:
            self._click_callback = on_click
            self.on(EventType.MOUSE_DOWN, lambda e: self._handle_mouse_down(e))
            self.on(EventType.MOUSE_UP, lambda e: self._handle_mouse_up(e))
        
        # 如果是响应式文本，订阅变化
        if isinstance(text, ReactiveValue):
            self.subscribe_reactive(text, lambda v: self._trigger_repaint())
    
    def _on_enabled_changed(self, new_value: bool):
        """处理 enabled 状态变化（响应式）"""
        old_value = self.enabled
        self.enabled = new_value
        
        # 如果从启用变为禁用，清除 hover 和 pressed 状态
        if not new_value:
            self.hovered = False
            self.pressed = False
        
        # 触发重绘
        self._trigger_repaint()
        
        # 可选：打印日志
        # print(f"[Button] enabled changed: {old_value} -> {new_value}")
    
    def _handle_mouse_enter(self, event):
        """处理鼠标移入事件"""
        if self.enabled:
            self.hovered = True
            self.set_cursor(CursorType.HAND)  # 启用按钮显示手型光标
            self._trigger_repaint()
        else:
            self.set_cursor(CursorType.NO)  # 禁用按钮显示禁止光标
    
    def _handle_mouse_leave(self, event):
        """处理鼠标移出事件"""
        if self.enabled:
            self.hovered = False
            self.pressed = False
        self.set_cursor(CursorType.ARROW)  # 恢复默认箭头光标
        self._trigger_repaint()
    
    def _handle_mouse_down(self, event):
        """处理鼠标按下事件"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ event.mouse.x/y 已经是相对于 Button 的坐标（由 WindowManager 转换）
            rel_x = event.mouse.x
            rel_y = event.mouse.y
            
            if self.contains_point(rel_x, rel_y) and self.enabled:
                self.pressed = True
                self._trigger_repaint()
    
    def _handle_mouse_up(self, event):
        """处理鼠标释放事件"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ event.mouse.x/y 已经是相对于 Button 的坐标（由 WindowManager 转换）
            rel_x = event.mouse.x
            rel_y = event.mouse.y
            
            if self.contains_point(rel_x, rel_y) and self.enabled and self.pressed:
                # ✅ 点击按钮时清除焦点
                focus_manager.clear_focus()
                
                # 执行回调
                if hasattr(self, '_click_callback'):
                    try:
                        self._click_callback()
                    except Exception as e:
                        print(f"Callback error: {e}")
                        import traceback
                        traceback.print_exc()
                # 清除 pressed 状态
                self.pressed = False
                self._trigger_repaint()
            elif self.pressed:
                # 鼠标在按钮外释放，也清除 pressed
                self.pressed = False
                self._trigger_repaint()
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """按钮首选大小（逻辑像素）"""
        # 使用内部 Text 组件测量文本大小
        text_width, text_height = self._text_component.get_preferred_size()
        
        # ✅ 添加左右边距（逻辑像素）
        button_width = text_width + self.padding_x * 2
        
        # ✅ 最小宽度：至少为高度的1.5倍，确保按钮不会太窄
        min_width = int(self.height * 1.5)
        button_width = max(button_width, min_width)
        
        # ✅ 使用实例高度（逻辑像素）
        button_height = self.height
        
        return (button_width, button_height)
    
    def measure_with_context(self, context: 'IGraphicsContext') -> Tuple[int, int]:
        """
        使用图形上下文精确测量按钮大小 - 返回逻辑像素
        
        Args:
            context: 图形上下文
        
        Returns:
            (宽度, 高度) 逻辑像素
        """
        # ✅ 先测量内部 Text 组件（返回逻辑像素）
        self._text_component.measure_with_context(context)
        
        # 获取精确的文本尺寸（逻辑像素）
        text_width, text_height = self._text_component.get_preferred_size()
        
        # ✅ 添加边距（逻辑像素）
        button_width = text_width + self.padding_x * 2
        
        # ✅ 最小宽度：至少为高度的1.5倍，确保按钮不会太窄
        min_width = int(self.height * 1.5)
        button_width = max(button_width, min_width)
        
        # ✅ 按钮高度（逻辑像素）
        button_height = self.height
        
        return (button_width, button_height)
    
    def layout(self, constraints) -> Tuple[int, int]:
        """
        重写布局方法，确保按钮宽度由内容决定，不受父容器过度拉伸
        
        Args:
            constraints: 父级传递的约束
        
        Returns:
            (width, height) - 按钮的实际尺寸
        """
        # 获取首选大小（基于内容和最小宽度）
        pref_width, pref_height = self.get_preferred_size()
        
        # ✅ 关键修复：按钮宽度取首选宽度和约束最小宽度的最大值
        # 但不超过约束最大宽度
        final_width = max(constraints.min_width, min(pref_width, constraints.max_width))
        final_height = max(constraints.min_height, min(pref_height, constraints.max_height))
        
        # 设置实际位置和大小
        self.width = int(final_width)
        self.height = int(final_height)
        
        return (self.width, self.height)
    
    def set_bounds_internal(self, x: int, y: int, width: int, height: int):
        """
        重写内部设置方法，防止父容器过度拉伸按钮宽度
        
        Args:
            x: X坐标
            y: Y坐标
            width: 宽度（可能被父容器拉伸）
            height: 高度
        """
        # ✅ 获取首选大小
        pref_width, pref_height = self.get_preferred_size()
        
        # ✅ 使用首选宽度，但接受父容器的位置和高度
        self.x = x
        self.y = y
        self.width = pref_width  # 使用首选宽度，不被拉伸
        self.height = height
    
    def render(self, context: IGraphicsContext):
        """渲染按钮 - 全部使用逻辑像素，渲染层自动转换"""
        # ✅ 根据按钮类型获取颜色
        # 使用映射字典，将按钮类型映射到对应的颜色属性
        color_map = {
            'default': DesignTokens.colors.bg_white,
            'primary': DesignTokens.colors.primary,
            'success': DesignTokens.colors.success,
            'warning': DesignTokens.colors.warning,
            'danger': DesignTokens.colors.danger,
            'info': DesignTokens.colors.info,
        }
        
        color_hex = color_map.get(self.button_type, DesignTokens.colors.primary)
        
        # 根据状态确定背景色
        if not self.enabled:
            # 禁用状态：使用浅灰背景 + 深灰文字，确保对比度
            bg_color = (240, 240, 240)  # 浅灰色背景
            text_color_hex = DesignTokens.colors.text_secondary  # 深灰色文字
            border_color_hex = DesignTokens.colors.border_lighter
        elif self.pressed:
            # 按下状态：使用深色版本（通过降低亮度模拟）
            base_rgb = DesignTokens.colors.to_rgb(color_hex)
            # 降低亮度20%
            darker_rgb = tuple(int(c * 0.8) for c in base_rgb)
            bg_color = darker_rgb
            text_color_hex = DesignTokens.colors.white if self.button_type != 'default' else DesignTokens.colors.text_regular
            border_color_hex = color_hex if self.button_type != 'default' else DesignTokens.colors.border_base
        elif self.hovered:
            # 悬停状态：使用浅色版本（通过提高亮度模拟）
            base_rgb = DesignTokens.colors.to_rgb(color_hex)
            # 提高亮度10%，但不超过255
            lighter_rgb = tuple(min(int(c * 1.1), 255) for c in base_rgb)
            bg_color = lighter_rgb
            text_color_hex = DesignTokens.colors.white if self.button_type != 'default' else DesignTokens.colors.text_regular
            border_color_hex = color_hex if self.button_type != 'default' else DesignTokens.colors.border_base
        else:
            # 正常状态
            bg_color = DesignTokens.colors.to_rgb(color_hex)
            text_color_hex = DesignTokens.colors.white if self.button_type != 'default' else DesignTokens.colors.text_regular
            border_color_hex = color_hex if self.button_type != 'default' else DesignTokens.colors.border_base
        
        # 文本颜色 - 使用主题颜色
        text_color = DesignTokens.colors.to_rgb(text_color_hex)
        
        # 边框颜色
        border_color = DesignTokens.colors.to_rgb(border_color_hex)
        
        # 创建矩形和颜色对象
        rect = Rect(self.x, self.y, self.width, self.height)
        fill_color = Color.from_tuple(bg_color)
        border = Color.from_tuple(border_color) if border_color else None
        
        # ✅ 绘制按钮背景（圆角矩形）- 直接使用逻辑像素
        context.draw_rectangle(
            rect,
            fill_color=fill_color,
            border_color=border,
            border_width=1,
            radius=self.border_radius  # ✅ 使用实例属性
        )
        
        # 绘制文本
        text_str = str(self.text)
        font = Font(size=self.font_size, weight=400)
        text_color_obj = Color.from_tuple(text_color)
        
        # 测量文本大小以精确居中
        text_width, text_height = context.measure_text(text_str, font) if hasattr(context, 'measure_text') else (self.font_size * len(text_str), self.font_size)
        
        # 计算居中位置
        text_x = self.x + (self.width - text_width) // 2
        text_y = self.y + (self.height - text_height) // 2
        
        text_rect = Rect(text_x, text_y, text_width, text_height)
        
        context.draw_text(
            text_str,
            text_rect,
            font,
            text_color_obj
        )
