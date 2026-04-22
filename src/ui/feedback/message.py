"""
Message - 消息提示组件
轻量级的全局反馈，自动消失
"""

from typing import Optional, List
from ..core import Component, BoxConstraints


class Message(Component):
    """
    消息提示组件
    
    轻量级的全局反馈，自动消失。
    
    使用示例：
        # 创建消息管理器
        message = Message()
        
        # 显示成功消息
        message.success("操作成功！")
        
        # 显示错误消息
        message.error("操作失败！")
        
        # 自定义消息
        message.show("提示信息", type="warning", duration=3000)
    """
    
    def __init__(
        self,
        duration: int = 3000,
        position: str = "top",  # top, bottom
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        
        self.duration = duration
        self.position = position
        
        # 消息队列
        self.messages: List[dict] = []
        
        # 当前显示的消息
        self.current_message: Optional[dict] = None
        
        # 定时器ID
        self._timer_id = None
    
    def show(self, content: str, type: str = "info", duration: int = None):
        """
        显示消息
        
        Args:
            content: 消息内容
            type: 消息类型 (success, warning, error, info)
            duration: 显示时长（毫秒），默认使用构造函数的duration
        """
        msg = {
            "content": content,
            "type": type,
            "duration": duration or self.duration
        }
        
        self.messages.append(msg)
        
        # 如果没有正在显示的消息，立即显示
        if not self.current_message:
            self._show_next()
    
    def success(self, content: str, duration: int = None):
        """显示成功消息"""
        self.show(content, type="success", duration=duration)
    
    def warning(self, content: str, duration: int = None):
        """显示警告消息"""
        self.show(content, type="warning", duration=duration)
    
    def error(self, content: str, duration: int = None):
        """显示错误消息"""
        self.show(content, type="error", duration=duration)
    
    def info(self, content: str, duration: int = None):
        """显示信息消息"""
        self.show(content, type="info", duration=duration)
    
    def _show_next(self):
        """显示下一条消息"""
        if not self.messages:
            self.current_message = None
            self.mark_layout_dirty()
            return
        
        self.current_message = self.messages.pop(0)
        self.mark_layout_dirty()
        
        # 设置定时器自动关闭
        # 注意：这里简化处理，实际应该使用真正的定时器
        import threading
        if self._timer_id:
            self._timer_id.cancel()
        
        def auto_close():
            if self.current_message:
                self.current_message = None
                self.mark_layout_dirty()
                # 继续显示下一条
                if self.messages:
                    self._show_next()
        
        timer_duration = self.current_message["duration"] / 1000.0
        self._timer_id = threading.Timer(timer_duration, auto_close)
        self._timer_id.start()
    
    @property
    def children(self) -> List[Component]:
        """返回当前消息组件"""
        if not self.current_message:
            return []
        
        from ..layouts import Row, SizedBox
        from ..display import Text
        
        # 根据类型选择图标
        icons = {
            "success": "✅",
            "warning": "⚠️",
            "error": "❌",
            "info": "ℹ️"
        }
        
        icon = icons.get(self.current_message["type"], "ℹ️")
        
        msg_row = Row(
            children=[
                Text(text=icon, font_size=16),
                SizedBox(width=8),
                Text(text=self.current_message["content"], font_size=14)
            ],
            spacing=0
        )
        
        return [msg_row]
    
    @children.setter
    def children(self, value):
        """禁止直接设置"""
        pass
    
    def get_preferred_size(self, constraints: BoxConstraints) -> tuple:
        """计算首选尺寸"""
        if not self.current_message:
            return (0, 0)
        
        if self.children:
            return self.children[0].get_preferred_size(constraints)
        
        return (0, 0)
    
    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局子组件"""
        if not self.children:
            return (0, 0)
        
        child = self.children[0]
        size = child.layout(constraints)
        
        # 根据位置放置
        if self.position == "top":
            child.x = (constraints.max_width - size[0]) // 2
            child.y = 20
        else:  # bottom
            child.x = (constraints.max_width - size[0]) // 2
            child.y = constraints.max_height - size[1] - 20
        
        child.width = size[0]
        child.height = size[1]
        
        self.width = constraints.max_width
        self.height = constraints.max_height
        
        return (self.width, self.height)
    
    def render(self, context):
        """渲染消息"""
        if not self.children:
            return
        
        from ...platform.rendering import Rect, Color
        from ...theme.tokens import DesignTokens
        
        child = self.children[0]
        
        # 绘制背景
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.BG_WHITE)
        bg_color = Color.from_rgb(*bg_rgb)
        
        padding = 12
        bg_rect = Rect(
            child.x - padding,
            child.y - padding,
            child.width + padding * 2,
            child.height + padding * 2
        )
        context.draw_rectangle(bg_rect, fill_color=bg_color)
        
        # 绘制阴影（简化为边框）
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.BORDER_LIGHT)
        border_color = Color.from_rgb(*border_rgb)
        context.draw_rectangle(bg_rect, stroke_color=border_color, stroke_width=1)
        
        # 渲染内容
        child.render(context)
