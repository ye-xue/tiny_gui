"""
Radio 单选按钮组件
Element Plus风格，支持主题参数自定义
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens, get_color
from ...core.reactive_enhanced import Signal, ReactiveValue


class Radio(Component):
    """单选按钮组件 - Element Plus风格，支持主题参数自定义"""
    
    # 类变量：管理单选组
    _radio_groups = {}  # {group_name: selected_value}
    
    def __init__(
        self,
        value: Union[Any, ReactiveValue] = False,
        label: str = "",
        group: str = "default",
        radio_value: Any = None,
        # ✅ 所有主题参数都可以自定义
        outer_size: int = None,
        inner_size: int = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.value = value
        self.label = label
        self.group = group
        self.radio_value = radio_value if radio_value is not None else id(self)
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.outer_size = outer_size if outer_size is not None else 18
        self.inner_size = inner_size if inner_size is not None else 10
        
        # 初始化组的选中状态
        if group not in Radio._radio_groups:
            Radio._radio_groups[group] = None
        
        # 订阅响应式数据
        if isinstance(value, ReactiveValue):
            self.subscribe_reactive(value, lambda v: self._trigger_repaint())
    
    @classmethod
    def get_group_value(cls, group: str) -> Any:
        """获取组的选中值"""
        return cls._radio_groups.get(group, None)
    
    @classmethod
    def set_group_value(cls, group: str, value: Any):
        """设置组的选中值"""
        cls._radio_groups[group] = value
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """单选按钮首选大小（逻辑像素）"""
        # 计算总宽度：单选按钮 + 间距 + 标签文本
        label_width = len(self.label) * 10 if self.label else 0
        total_width = self.outer_size + (10 if label_width > 0 else 0) + label_width
        return (total_width, max(self.outer_size, 20))
    
    def _handle_mouse_down(self, event):
        """处理鼠标按下事件 - 切换单选按钮状态"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ event.mouse.x/y 已经是相对于 Radio 的坐标（由 WindowManager 转换）
            rel_x = event.mouse.x
            rel_y = event.mouse.y
            
            if self.contains_point(rel_x, rel_y):
                # 设置当前组的选择值
                Radio.set_group_value(self.group, self.radio_value)
                
                # 更新自己的状态
                new_value = True
                if isinstance(self.value, ReactiveValue):
                    self.value.value = new_value
                else:
                    self.value = new_value
                
                self._trigger_repaint()
    
    def register_events(self, window_manager):
        """注册事件处理器"""
        super().register_events(window_manager)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
    
    def render(self, context: IGraphicsContext):
        """渲染单选按钮 - 全部使用逻辑像素，渲染层自动转换"""
        from ..theme import DesignTokens, get_color
        
        # 检查是否是当前组的选中项
        is_selected = Radio.get_group_value(self.group) == self.radio_value
        
        # 绘制外圈
        outer_rect = Rect(
            self.x,
            self.y + (self.height - self.outer_size) // 2,
            self.outer_size,
            self.outer_size
        )
        
        if is_selected:
            # 选中状态 - 主题色外圈
            outer_color = Color.from_tuple(DesignTokens.colors.to_rgb(get_color('primary')))
            context.draw_ellipse(outer_rect, fill_color=Color.from_tuple((255, 255, 255, 255)), border_color=outer_color)
            
            # 绘制内圈
            inner_offset = (self.outer_size - self.inner_size) // 2
            inner_rect = Rect(
                self.x + inner_offset,
                self.y + (self.height - self.outer_size) // 2 + inner_offset,
                self.inner_size,
                self.inner_size
            )
            inner_color = Color.from_tuple(DesignTokens.colors.to_rgb(get_color('primary')))
            context.draw_ellipse(inner_rect, fill_color=inner_color)
        else:
            # 未选中状态 - 使用主题边框色
            outer_color = Color.from_tuple(DesignTokens.colors.to_rgb(get_color('border_base')))
            context.draw_ellipse(outer_rect, fill_color=Color.from_tuple((255, 255, 255, 255)), border_color=outer_color)
        
        # 绘制标签文本
        if self.label:
            # 使用主题文本颜色
            text_color = Color.from_tuple(DesignTokens.colors.to_rgb(get_color('text_regular')))
            font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)
            text_x = self.x + self.outer_size + 10
            text_y = self.y + (self.height - 20) // 2
            text_rect = Rect(text_x, text_y, self.width - self.outer_size - 10, self.height)
            context.draw_text(
                self.label,
                text_rect,
                font,
                text_color
            )