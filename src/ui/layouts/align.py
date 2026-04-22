"""
Align 布局组件
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Align(Component):
    """对齐容器（Flutter Align）
    
    按照指定的对齐方式排列子组件。
    
    Args:
        alignment: 对齐方式
            - 'center' (默认): 居中
            - 'topLeft', 'topCenter', 'topRight'
            - 'centerLeft', 'centerRight'
            - 'bottomLeft', 'bottomCenter', 'bottomRight'
        width_factor: 宽度因子（None 表示使用父级约束）
        height_factor: 高度因子（None 表示使用父级约束）
        child: 子组件
    
    Example:
        Align(alignment='topRight', child=Button(text="右上角"))
        Align(alignment='center', child=Text(text="居中"))
    """
    
    def __init__(self, alignment: str = 'center', 
                 width_factor: float = None, height_factor: float = None,
                 child: Component = None):
        """
        Args:
            alignment: 对齐方式 ('center', 'topLeft', 'topCenter', 'topRight', 'centerLeft', 'centerRight', 'bottomLeft', 'bottomCenter', 'bottomRight')
            width_factor: 宽度因子（None 表示使用父级约束）
            height_factor: 高度因子（None 表示使用父级约束）
            child: 子组件
        """
        super().__init__()
        self.alignment = alignment
        self.width_factor = width_factor
        self.height_factor = height_factor
        if child:
            self.add_child(child)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """返回子组件的首选大小"""
        if not self.children:
            return (0, 0)
        return self.children[0].get_preferred_size()
    
    def _get_alignment_offset(self, parent_w: int, parent_h: int, 
                               child_w: int, child_h: int) -> Tuple[int, int]:
        """根据对齐方式计算偏移量"""
        # 水平对齐
        if 'Left' in self.alignment:
            x = 0
        elif 'Right' in self.alignment:
            x = parent_w - child_w
        else:  # Center
            x = (parent_w - child_w) // 2
        
        # 垂直对齐
        if 'top' in self.alignment or 'Top' in self.alignment:
            y = 0
        elif 'bottom' in self.alignment or 'Bottom' in self.alignment:
            y = parent_h - child_h
        else:  # center
            y = (parent_h - child_h) // 2
        
        return (x, y)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """Align 布局：按对齐方式放置子组件"""
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        child = self.children[0]
        
        # 如果指定了因子，使用因子计算尺寸
        if self.width_factor is not None or self.height_factor is not None:
            child_pref_w, child_pref_h = child.get_preferred_size()
            target_width = int(child_pref_w * self.width_factor) if self.width_factor else constraints.max_width
            target_height = int(child_pref_h * self.height_factor) if self.height_factor else constraints.max_height
            
            align_constraints = BoxConstraints.tight(target_width, target_height)
        else:
            # 否则使用父级约束
            align_constraints = constraints
        
        # 子组件测量
        child_width, child_height = child.layout(align_constraints)
        
        # 计算对齐位置
        parent_width = align_constraints.max_width
        parent_height = align_constraints.max_height
        
        x, y = self._get_alignment_offset(parent_width, parent_height, child_width, child_height)
        
        # 确保位置不为负
        x = max(0, x)
        y = max(0, y)
        
        child.set_bounds_internal(x, y, child_width, child_height)
        
        # 返回子组件的实际尺寸
        result = constraints.constrain(child_width, child_height)
        return (int(result[0]), int(result[1]))
    
    
    def render(self, context: IGraphicsContext):
        """渲染子组件"""
        self.update_layout()
        
        for child in self.children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y

