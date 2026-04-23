"""
Tooltip - 文字提示组件
鼠标悬停时显示的提示信息
"""

from typing import List, Union
from ..core import Component, BoxConstraints
from ...core.reactive_enhanced import Signal


class Tooltip(Component):
    """
    文字提示组件
    
    鼠标悬停时显示的提示信息。
    
    使用示例：
        button = Button(text="悬停查看提示")
        
        tooltip = Tooltip(
            target=button,
            content="这是一个提示信息",
            position="top"  # top, bottom, left, right
        )
    """
    
    def __init__(
        self,
        target: Component,
        content: str = "",
        position: str = "top",  # top, bottom, left, right
        show_delay: int = 300,  # 显示延迟（毫秒）
        hide_delay: int = 200,  # 隐藏延迟（毫秒）
        # 基类参数
        renderer=None,
        padding: int = 8,
        spacing: int = 5
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        
        self.target = target
        self.content = content
        self.position = position
        self.show_delay = show_delay
        self.hide_delay = hide_delay
        
        # 响应式可见性
        self.visible = Signal[bool](False)
        
        # 定时器
        self._show_timer = None
        self._hide_timer = None
        
        # 设置target的parent
        if self.target:
            self.target.parent = self
        
        # 注册事件
        self._setup_events()
    
    def _setup_events(self):
        """设置鼠标事件"""
        if not self.target:
            return
        
        # 记录原始的事件处理方法
        original_on_mouse_enter = getattr(self.target, 'on_mouse_enter', None)
        original_on_mouse_leave = getattr(self.target, 'on_mouse_leave', None)
        
        def on_mouse_enter(event):
            # 调用原始处理
            if original_on_mouse_enter:
                original_on_mouse_enter(event)
            
            # 延迟显示
            self._cancel_hide_timer()
            self._schedule_show()
        
        def on_mouse_leave(event):
            # 调用原始处理
            if original_on_mouse_leave:
                original_on_mouse_leave(event)
            
            # 延迟隐藏
            self._cancel_show_timer()
            self._schedule_hide()
        
        # 替换事件处理
        self.target.on_mouse_enter = on_mouse_enter
        self.target.on_mouse_leave = on_mouse_leave
    
    def _schedule_show(self):
        """计划显示tooltip"""
        import threading
        
        def show_tooltip():
            self.visible.value = True
            self.mark_layout_dirty()
        
        delay_seconds = self.show_delay / 1000.0
        self._show_timer = threading.Timer(delay_seconds, show_tooltip)
        self._show_timer.start()
    
    def _schedule_hide(self):
        """计划隐藏tooltip"""
        import threading
        
        def hide_tooltip():
            self.visible.value = False
            self.mark_layout_dirty()
        
        delay_seconds = self.hide_delay / 1000.0
        self._hide_timer = threading.Timer(delay_seconds, hide_tooltip)
        self._hide_timer.start()
    
    def _cancel_show_timer(self):
        """取消显示定时器"""
        if self._show_timer:
            self._show_timer.cancel()
            self._show_timer = None
    
    def _cancel_hide_timer(self):
        """取消隐藏定时器"""
        if self._hide_timer:
            self._hide_timer.cancel()
            self._hide_timer = None
    
    @property
    def children(self) -> List[Component]:
        """返回子组件"""
        children_list = [self.target] if self.target else []
        
        if self.visible.value and self.content:
            from ..display import Text
            
            # 创建提示文本
            tooltip_text = Text(
                text=self.content,
                font_size=12
            )
            
            children_list.append(tooltip_text)
        
        return children_list
    
    @children.setter
    def children(self, value):
        """禁止直接设置"""
        pass
    
    def get_preferred_size(self, constraints: BoxConstraints) -> tuple:
        """计算首选尺寸"""
        if not self.target:
            return (0, 0)
        
        return self.target.get_preferred_size(constraints)
    
    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局子组件"""
        if not self.target:
            return (0, 0)
        
        # 布局目标组件
        target_size = self.target.layout(constraints)
        self.target.x = 0
        self.target.y = 0
        self.target.width = target_size[0]
        self.target.height = target_size[1]
        
        # 布局tooltip
        if self.visible.value and len(self.children) > 1:
            tooltip = self.children[1]
            tooltip_size = tooltip.layout(constraints)
            
            # 根据位置计算tooltip坐标
            gap = 8
            
            if self.position == "top":
                tooltip.x = (target_size[0] - tooltip_size[0]) // 2
                tooltip.y = -tooltip_size[1] - gap
            elif self.position == "bottom":
                tooltip.x = (target_size[0] - tooltip_size[0]) // 2
                tooltip.y = target_size[1] + gap
            elif self.position == "left":
                tooltip.x = -tooltip_size[0] - gap
                tooltip.y = (target_size[1] - tooltip_size[1]) // 2
            elif self.position == "right":
                tooltip.x = target_size[0] + gap
                tooltip.y = (target_size[1] - tooltip_size[1]) // 2
            
            tooltip.width = tooltip_size[0]
            tooltip.height = tooltip_size[1]
        
        self.width = constraints.max_width
        self.height = constraints.max_height
        
        return (self.width, self.height)
    
    def render(self, context):
        """渲染组件"""
        if not self.target:
            return
        
        # 渲染目标组件
        self.target.render(context)
        
        # 渲染tooltip
        if self.visible.value and len(self.children) > 1:
            from ...platform.rendering import Rect, Color
            from ...theme.tokens import DesignTokens
            
            tooltip = self.children[1]
            
            # 绘制背景
            bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.TEXT_PRIMARY)
            bg_color = Color.from_rgb(*bg_rgb)
            
            padding = 6
            bg_rect = Rect(
                tooltip.x - padding,
                tooltip.y - padding,
                tooltip.width + padding * 2,
                tooltip.height + padding * 2
            )
            context.draw_rectangle(bg_rect, fill_color=bg_color)
            
            # 渲染文本
            tooltip.render(context)
