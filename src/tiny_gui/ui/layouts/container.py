"""
Container 布局组件
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Container(Component):
    """通用容器（Flutter Container）
    
    最常用的布局容器，整合了绘制、定位和尺寸调整功能。
    可以设置背景色、边框、内边距、外边距等。
    
    Args:
        child: 子组件
        width: 固定宽度（None 表示自适应）
        height: 固定高度（None 表示自适应）
        padding: 内边距（int 或 tuple(left, top, right, bottom)）
        margin: 外边距（int 或 tuple(left, top, right, bottom)）
        color: 背景颜色（hex字符串或RGB元组）
        border_color: 边框颜色
        border_width: 边框宽度
        border_radius: 圆角半径
        alignment: 子组件对齐方式（同 Align）
    
    Example:
        Container(
            child=Button(text="按钮"),
            padding=10,
            margin=5,
            color="#FFFFFF",
            border_color="#CCCCCC",
            border_width=1,
            border_radius=4
        )
    """
    
    def __init__(self, child: Component = None,
                 width: int = None, height: int = None,
                 padding: int = 0, margin: int = 0,
                 color: str = None, border_color: str = None,
                 border_width: int = 0, border_radius: int = 0,
                 alignment: str = 'center'):
        """
        Args:
            child: 子组件
            width: 固定宽度（None 表示自适应）
            height: 固定高度（None 表示自适应）
            padding: 内边距（int 或 tuple(left, top, right, bottom)）
            margin: 外边距（int 或 tuple(left, top, right, bottom)）
            color: 背景颜色（hex字符串或RGB元组）
            border_color: 边框颜色
            border_width: 边框宽度
            border_radius: 圆角半径
            alignment: 子组件对齐方式
        """
        super().__init__()
        self.fixed_width = width
        self.fixed_height = height
        
        # 处理 padding 和 margin（支持 int 或 tuple）
        if isinstance(padding, int):
            self.padding_left = padding
            self.padding_top = padding
            self.padding_right = padding
            self.padding_bottom = padding
        else:
            self.padding_left, self.padding_top, self.padding_right, self.padding_bottom = padding
        
        if isinstance(margin, int):
            self.margin_left = margin
            self.margin_top = margin
            self.margin_right = margin
            self.margin_bottom = margin
        else:
            self.margin_left, self.margin_top, self.margin_right, self.margin_bottom = margin
        
        # 样式属性
        self.bg_color = color
        self.border_color = border_color
        self.border_width = border_width
        self.border_radius = border_radius
        self.alignment = alignment
        
        if child:
            self.add_child(child)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """计算首选大小（包含内边距和外边距）- 使用逻辑像素"""
        if not self.children:
            # 没有子组件，使用固定尺寸或默认值
            width = self.fixed_width or 0
            height = self.fixed_height or 0
            return (width + self.padding_left + self.padding_right + self.margin_left + self.margin_right,
                    height + self.padding_top + self.padding_bottom + self.margin_top + self.margin_bottom)
        
        child_w, child_h = self.children[0].get_preferred_size()
        
        # 计算总尺寸
        total_width = child_w + self.padding_left + self.padding_right
        total_height = child_h + self.padding_top + self.padding_bottom
        
        # 如果指定了固定尺寸，使用较大值
        if self.fixed_width is not None:
            total_width = max(total_width, self.fixed_width)
        if self.fixed_height is not None:
            total_height = max(total_height, self.fixed_height)
        
        # 添加外边距
        total_width += self.margin_left + self.margin_right
        total_height += self.margin_top + self.margin_bottom
        
        return (total_width, total_height)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """Container 布局：应用约束、内边距和对齐 - 使用逻辑像素"""
        if not self.children:
            # 没有子组件，返回固定尺寸或0
            width = self.fixed_width or 0
            height = self.fixed_height or 0
            result = constraints.constrain(width, height)
            return (int(result[0]), int(result[1]))
        
        child = self.children[0]
        
        # 减去外边距的可用空间
        available_width = constraints.max_width - self.margin_left - self.margin_right
        available_height = constraints.max_height - self.margin_top - self.margin_bottom
        
        # 减去内边距的可用空间
        content_width = available_width - self.padding_left - self.padding_right
        content_height = available_height - self.padding_top - self.padding_bottom
        
        # 如果指定了固定尺寸，优先使用
        if self.fixed_width is not None:
            content_width = min(content_width, self.fixed_width - self.padding_left - self.padding_right)
        if self.fixed_height is not None:
            content_height = min(content_height, self.fixed_height - self.padding_top - self.padding_bottom)
        
        # 为子组件创建约束
        child_constraints = BoxConstraints(
            min_width=0,
            max_width=max(0, content_width),
            min_height=0,
            max_height=max(0, content_height)
        )
        
        # 子组件测量
        child_width, child_height = child.layout(child_constraints)
        
        # 计算内容区域的实际尺寸
        actual_content_width = max(child_width, content_width if self.fixed_width else child_width)
        actual_content_height = max(child_height, content_height if self.fixed_height else child_height)
        
        # 根据对齐方式计算子组件位置（相对于内容区域）
        if self.alignment == 'center':
            child_x = (actual_content_width - child_width) // 2
            child_y = (actual_content_height - child_height) // 2
        elif self.alignment == 'topLeft':
            child_x, child_y = 0, 0
        elif self.alignment == 'topRight':
            child_x = actual_content_width - child_width
            child_y = 0
        elif self.alignment == 'bottomLeft':
            child_x = 0
            child_y = actual_content_height - child_height
        elif self.alignment == 'bottomRight':
            child_x = actual_content_width - child_width
            child_y = actual_content_height - child_height
        else:
            child_x, child_y = 0, 0
        
        # 加上内边距偏移
        final_child_x = self.padding_left + child_x
        final_child_y = self.padding_top + child_y
        
        child.set_bounds_internal(final_child_x, final_child_y, child_width, child_height)
        
        # 计算 Container 的总尺寸（包含内边距和外边距）
        container_width = actual_content_width + self.padding_left + self.padding_right + self.margin_left + self.margin_right
        container_height = actual_content_height + self.padding_top + self.padding_bottom + self.margin_top + self.margin_bottom
        
        # 如果指定了固定尺寸，使用固定尺寸
        if self.fixed_width is not None:
            container_width = self.fixed_width + self.margin_left + self.margin_right
        if self.fixed_height is not None:
            container_height = self.fixed_height + self.margin_top + self.margin_bottom
        
        result = constraints.constrain(container_width, container_height)
        return (int(result[0]), int(result[1]))
    
    
    def render(self, context: IGraphicsContext):
        """渲染 Container（背景、边框、子组件）- 绘制参数由渲染层自动缩放"""
        self.update_layout()
        
        # ✅ margin是布局参数，已经是逻辑像素，需要转为物理像素用于计算位置
        # 但这里self.x/y/width/height已经是物理像素（由窗口管理器设置）
        # 所以直接使用即可
        
        # 计算实际渲染区域（排除外边距）
        render_x = self.x + self.margin_left
        render_y = self.y + self.margin_top
        render_width = self.width - self.margin_left - self.margin_right
        render_height = self.height - self.margin_top - self.margin_bottom
        
        # 绘制背景
        if self.bg_color:
            from ...platform.rendering import Rect, Color
            from ...theme import DesignTokens
            
            bg_rgb = DesignTokens.colors.to_rgb(self.bg_color) if isinstance(self.bg_color, str) else self.bg_color
            rect = Rect(render_x, render_y, render_width, render_height)
            fill_color = Color.from_tuple(bg_rgb)
            
            context.draw_rectangle(
                rect,
                fill_color=fill_color,
                border_color=None,
                radius=self.border_radius  # ✅ 直接使用逻辑像素，渲染层会自动缩放
            )
        
        # 绘制边框
        if self.border_width > 0 and self.border_color:
            from ...platform.rendering import Rect, Color
            from ...theme import DesignTokens
            
            border_rgb = DesignTokens.colors.to_rgb(self.border_color) if isinstance(self.border_color, str) else self.border_color
            rect = Rect(render_x, render_y, render_width, render_height)
            border_col = Color.from_tuple(border_rgb)
            
            context.draw_rectangle(
                rect,
                fill_color=None,
                border_color=border_col,
                border_width=self.border_width,  # ✅ 直接使用逻辑像素，渲染层会自动缩放
                radius=self.border_radius  # ✅ 直接使用逻辑像素，渲染层会自动缩放
            )
        
        # 渲染子组件
        for child in self.children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = render_x + orig_x
                child.y = render_y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y

