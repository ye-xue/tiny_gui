"""
Notification - 通知组件
右上角的通知提醒，可手动关闭
"""

from typing import List
from ..core import Component, BoxConstraints


class Notification(Component):
    """
    通知组件
    
    右上角的通知提醒，可手动关闭。
    
    使用示例：
        notification = Notification()
        
        # 显示通知
        notification.info("新消息", "您有一条未读消息")
        
        # 成功通知
        notification.success("保存成功", "数据已成功保存")
    """
    
    def __init__(
        self,
        position: str = "top-right",  # top-right, top-left, bottom-right, bottom-left
        max_count: int = 3,
        # 基类参数
        renderer=None,
        padding: int = 15,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        
        self.position = position
        self.max_count = max_count
        
        # 通知列表
        self.notifications: List[dict] = []
    
    def show(self, title: str, content: str = "", type: str = "info"):
        """
        显示通知
        
        Args:
            title: 通知标题
            content: 通知内容
            type: 通知类型 (success, warning, error, info)
        """
        notification = {
            "title": title,
            "content": content,
            "type": type,
            "id": len(self.notifications) + 1
        }
        
        self.notifications.append(notification)
        
        # 限制最大数量
        if len(self.notifications) > self.max_count:
            self.notifications.pop(0)
        
        self.mark_layout_dirty()
    
    def success(self, title: str, content: str = ""):
        """显示成功通知"""
        self.show(title, content, type="success")
    
    def warning(self, title: str, content: str = ""):
        """显示警告通知"""
        self.show(title, content, type="warning")
    
    def error(self, title: str, content: str = ""):
        """显示错误通知"""
        self.show(title, content, type="error")
    
    def info(self, title: str, content: str = ""):
        """显示信息通知"""
        self.show(title, content, type="info")
    
    def close(self, notification_id: int):
        """关闭指定通知"""
        self.notifications = [n for n in self.notifications if n["id"] != notification_id]
        self.mark_layout_dirty()
    
    def clear(self):
        """清空所有通知"""
        self.notifications.clear()
        self.mark_layout_dirty()
    
    @property
    def children(self) -> List[Component]:
        """返回通知列表组件"""
        from ..layouts import Column, Row, SizedBox
        from ..display import Text, Button
        
        notification_components = []
        
        for notif in self.notifications:
            # 图标
            icons = {
                "success": "✅",
                "warning": "⚠️",
                "error": "❌",
                "info": "ℹ️"
            }
            
            icon = icons.get(notif["type"], "ℹ️")
            
            # 关闭按钮
            close_btn = Button(
                text="×",
                height=24,
                padding_x=8,
                on_click=lambda nid=notif["id"]: self.close(nid)
            )
            
            # 标题和内容
            title_text = Text(text=notif["title"], font_size=14, bold=True)
            
            content_children = [title_text]
            
            if notif["content"]:
                content_text = Text(text=notif["content"], font_size=12)
                content_children.append(SizedBox(height=4))
                content_children.append(content_text)
            
            content_col = Column(children=content_children, spacing=0)
            
            # 组装通知卡片
            notif_row = Row(
                children=[
                    Text(text=icon, font_size=16),
                    SizedBox(width=8),
                    content_col,
                    SizedBox(width=10),
                    close_btn
                ],
                spacing=0
            )
            
            notification_components.append(notif_row)
        
        if notification_components:
            return [Column(children=notification_components, spacing=self.spacing)]
        
        return []
    
    @children.setter
    def children(self, value):
        """禁止直接设置"""
        pass
    
    def get_preferred_size(self, constraints: BoxConstraints) -> tuple:
        """计算首选尺寸"""
        if not self.children:
            return (0, 0)
        
        return self.children[0].get_preferred_size(constraints)
    
    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局子组件"""
        if not self.children:
            return (0, 0)
        
        child = self.children[0]
        size = child.layout(constraints)
        
        # 根据位置放置
        margin = 20
        
        if "right" in self.position:
            child.x = constraints.max_width - size[0] - margin
        else:
            child.x = margin
        
        if "top" in self.position:
            child.y = margin
        else:
            child.y = constraints.max_height - size[1] - margin
        
        child.width = size[0]
        child.height = size[1]
        
        self.width = constraints.max_width
        self.height = constraints.max_height
        
        return (self.width, self.height)
    
    def render(self, context):
        """渲染通知"""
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
        
        # 绘制边框
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.BORDER_LIGHT)
        border_color = Color.from_rgb(*border_rgb)
        context.draw_rectangle(bg_rect, stroke_color=border_color, stroke_width=1)
        
        # 渲染内容
        child.render(context)
