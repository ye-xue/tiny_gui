"""
Dialog - 对话框组件
模态对话框，用于重要信息的确认或展示
"""

from typing import Optional, Callable, List, Union
from ..core import Component, BoxConstraints
from ...core.reactive_enhanced import Signal


class Dialog(Component):
    """
    对话框组件
    
    模态对话框，用于重要信息的确认或展示。
    
    使用示例：
        dialog = Dialog(
            title="确认删除",
            content="确定要删除这个项目吗？",
            on_confirm=lambda: print("已确认"),
            on_cancel=lambda: print("已取消")
        )
        
        # 显示对话框
        dialog.visible.value = True
        
        # 隐藏对话框
        dialog.visible.value = False
    """
    
    def __init__(
        self,
        title: str = "提示",
        content: str = "",
        confirm_text: str = "确定",
        cancel_text: str = "取消",
        show_cancel: bool = True,
        on_confirm: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
        width: int = 400,
        # 基类参数
        renderer=None,
        padding: int = 20,
        spacing: int = 15
    ):
        from ..layouts import Column, Row
        from ..display import Text, Button
        
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        
        self.title = title
        self.content = content
        self.confirm_text = confirm_text
        self.cancel_text = cancel_text
        self.show_cancel = show_cancel
        self.on_confirm = on_confirm
        self.on_cancel = on_cancel
        self.dialog_width = width
        
        # 响应式可见性
        self.visible = Signal[bool](False)
        
        # 构建对话框内容
        self._build_content()
    
    def _build_content(self):
        """构建对话框内部结构"""
        from ..layouts import Column, Row, SizedBox
        from ..display import Text, Button
        
        # 标题
        title_text = Text(
            text=self.title,
            font_size=16,
            bold=True
        )
        
        # 内容
        content_text = Text(
            text=self.content,
            font_size=14
        ) if self.content else None
        
        # 按钮行
        buttons = []
        
        if self.show_cancel:
            cancel_btn = Button(
                text=self.cancel_text,
                type="default",
                height=36,
                on_click=self._handle_cancel
            )
            buttons.append(cancel_btn)
            buttons.append(SizedBox(width=10))
        
        confirm_btn = Button(
            text=self.confirm_text,
            type="primary",
            height=36,
            on_click=self._handle_confirm
        )
        buttons.append(confirm_btn)
        
        button_row = Row(children=buttons)
        
        # 组装内容
        content_children = [title_text]
        
        if content_text:
            content_children.append(SizedBox(height=10))
            content_children.append(content_text)
        
        content_children.append(SizedBox(height=20))
        content_children.append(button_row)
        
        self._content_component = Column(
            children=content_children,
            spacing=self.spacing
        )
    
    def _handle_confirm(self):
        """处理确认按钮点击"""
        if self.on_confirm:
            self.on_confirm()
        self.visible.value = False
    
    def _handle_cancel(self):
        """处理取消按钮点击"""
        if self.on_cancel:
            self.on_cancel()
        self.visible.value = False
    
    def show(self):
        """显示对话框"""
        self.visible.value = True
    
    def hide(self):
        """隐藏对话框"""
        self.visible.value = False
    
    @property
    def children(self) -> List[Component]:
        """只在可见时返回子组件"""
        if self.visible.value:
            return [self._content_component]
        return []
    
    @children.setter
    def children(self, value):
        """禁止直接设置"""
        pass
    
    def get_preferred_size(self, constraints: BoxConstraints) -> tuple:
        """计算首选尺寸"""
        if not self.visible.value:
            return (0, 0)
        
        # 对话框固定宽度
        available_constraints = BoxConstraints(
            max_width=self.dialog_width,
            max_height=constraints.max_height
        )
        
        return self._content_component.get_preferred_size(available_constraints)
    
    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局子组件"""
        if not self.visible.value:
            return (0, 0)
        
        # 居中显示
        content_size = self._content_component.layout(constraints)
        
        # 计算居中位置
        x = (constraints.max_width - content_size[0]) // 2
        y = (constraints.max_height - content_size[1]) // 2
        
        self._content_component.x = x
        self._content_component.y = y
        self._content_component.width = content_size[0]
        self._content_component.height = content_size[1]
        
        self.width = constraints.max_width
        self.height = constraints.max_height
        
        return (self.width, self.height)
    
    def render(self, context):
        """渲染对话框"""
        if not self.visible.value or not hasattr(self, '_content_component'):
            return
        
        from ...platform.rendering import Rect, Color
        from ...theme.tokens import DesignTokens
        
        # 绘制对话框背景
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.BG_WHITE)
        bg_color = Color.from_rgb(*bg_rgb)
        
        content_x = self._content_component.x
        content_y = self._content_component.y
        content_w = self._content_component.width
        content_h = self._content_component.height
        
        dialog_rect = Rect(content_x - 10, content_y - 10, content_w + 20, content_h + 20)
        context.draw_rectangle(dialog_rect, fill_color=bg_color)
        
        # 绘制边框
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.BORDER_BASE)
        border_color = Color.from_rgb(*border_rgb)
        context.draw_rectangle(dialog_rect, border_color=border_color, border_width=1)
        
        # 渲染内容
        self._content_component.render(context)
