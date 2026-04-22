"""
Wrap 布局组件
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Wrap(Component):
    """自动换行布局（Flutter Wrap）
    
    当子组件超出可用宽度时，自动换到下一行。
    """
    
    def __init__(self, spacing: int = 10, run_spacing: int = 10, 
                 padding: int = 10, direction: str = 'horizontal',
                 child: Component = None,
                 children: List[Component] = None):
        """
        Args:
            spacing: 同方向子组件间距
            run_spacing: 换行后的行/列间距
            padding: 内边距
            direction: 主轴方向 ('horizontal' 或 'vertical')
            child: 单个子组件
            children: 子组件列表
        """
        super().__init__()
        self.spacing = spacing
        self.run_spacing = run_spacing
        self.padding = padding
        self.direction = direction
        
        # 支持单组件和多组件
        if child is not None:
            self.add_child(child)
        elif children:
            for c in children:
                self.add_child(c)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """估算首选大小"""
        if not self.children:
            return (100, 50)
        
        # 简单估算：假设所有子组件在一行/一列
        # ✅ 使用逻辑像素
        scaled_spacing = self.spacing
        scaled_padding = self.padding
        
        if self.direction == 'horizontal':
            total_width = sum(c.get_preferred_size()[0] for c in self.children)
            total_width += scaled_spacing * (len(self.children) - 1) + scaled_padding * 2
            max_height = max(c.get_preferred_size()[1] for c in self.children)
            return (total_width, max_height + scaled_padding * 2)
        else:
            max_width = max(c.get_preferred_size()[0] for c in self.children)
            total_height = sum(c.get_preferred_size()[1] for c in self.children)
            total_height += scaled_spacing * (len(self.children) - 1) + scaled_padding * 2
            return (max_width + scaled_padding * 2, total_height)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """Wrap布局：自动换行"""
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        # ✅ 使用逻辑像素
        scaled_spacing = self.spacing
        scaled_run_spacing = self.run_spacing
        scaled_padding = self.padding
        
        if self.direction == 'horizontal':
            return self._layout_horizontal(
                constraints, scaled_spacing, scaled_run_spacing, scaled_padding
            )
        else:
            return self._layout_vertical(
                constraints, scaled_spacing, scaled_run_spacing, scaled_padding
            )
    
    def _layout_horizontal(self, constraints: BoxConstraints, 
                           spacing: int, run_spacing: int, padding: int) -> Tuple[int, int]:
        """水平方向自动换行"""
        available_width = constraints.max_width - 2 * padding
        current_x = padding
        current_y = padding
        row_max_height = 0
        max_total_width = 0
        
        for child in self.children:
            # 子组件测量
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=max(0, available_width - (current_x - padding)),
                min_height=0,
                max_height=constraints.max_height - 2 * padding
            )
            child_width, child_height = child.layout(child_constraints)
            
            # 检查是否需要换行
            if current_x + child_width > padding + available_width and current_x > padding:
                # 换行
                current_x = padding
                current_y += row_max_height + run_spacing
                row_max_height = 0
            
            # 放置子组件
            child.set_bounds_internal(current_x, current_y, child_width, child_height)
            current_x += child_width + spacing
            row_max_height = max(row_max_height, child_height)
            max_total_width = max(max_total_width, current_x - spacing)
        
        total_height = current_y + row_max_height + padding
        total_width = max_total_width + padding
        
        result = constraints.constrain(total_width, total_height)
        return (int(result[0]), int(result[1]))
    
    def _layout_vertical(self, constraints: BoxConstraints,
                         spacing: int, run_spacing: int, padding: int) -> Tuple[int, int]:
        """垂直方向自动换列"""
        available_height = constraints.max_height - 2 * padding
        current_x = padding
        current_y = padding
        col_max_width = 0
        max_total_height = 0
        
        for child in self.children:
            # 子组件测量
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width - 2 * padding,
                min_height=0,
                max_height=max(0, available_height - (current_y - padding))
            )
            child_width, child_height = child.layout(child_constraints)
            
            # 检查是否需要换列
            if current_y + child_height > padding + available_height and current_y > padding:
                # 换列
                current_y = padding
                current_x += col_max_width + run_spacing
                col_max_width = 0
            
            # 放置子组件
            child.set_bounds_internal(current_x, current_y, child_width, child_height)
            current_y += child_height + spacing
            col_max_width = max(col_max_width, child_width)
            max_total_height = max(max_total_height, current_y - spacing)
        
        total_width = current_x + col_max_width + padding
        total_height = max_total_height + padding
        
        result = constraints.constrain(total_width, total_height)
        return (int(result[0]), int(result[1]))
    
    
    def render(self, context: IGraphicsContext):
        """渲染所有子组件"""
        self.update_layout()
        
        for child in self.children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y

