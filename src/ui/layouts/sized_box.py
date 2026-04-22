"""
SizedBox 布局组件
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class SizedBox(Component):
    """固定尺寸容器（Flutter SizedBox）
    
    创建一个具有指定宽度和/或高度的盒子。
    如果未指定宽度或高度，将适应子组件的大小。
    
    Args:
        width: 固定宽度（None 表示自适应）
        height: 固定高度（None 表示自适应）
        child: 子组件
    
    Example:
        # 固定尺寸
        SizedBox(width=100, height=50, child=Button(text="按钮"))
        
        # 仅固定宽度
        SizedBox(width=200, child=Text(text="文本"))
        
        # 作为间距使用
        SizedBox(height=20)  # 垂直间距
        SizedBox(width=10)   # 水平间距
    """
    
    def __init__(self, width: int = None, height: int = None, 
                 child: Component = None):
        """
        Args:
            width: 固定宽度（None 表示自适应）
            height: 固定高度（None 表示自适应）
            child: 子组件
        """
        super().__init__()
        self.fixed_width = width
        self.fixed_height = height
        if child:
            self.add_child(child)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """返回固定尺寸或子组件尺寸"""
        if self.children:
            child_w, child_h = self.children[0].get_preferred_size()
            width = self.fixed_width if self.fixed_width is not None else child_w
            height = self.fixed_height if self.fixed_height is not None else child_h
            return (width, height)
        else:
            # 没有子组件时，使用固定尺寸或默认值
            return (self.fixed_width or 0, self.fixed_height or 0)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """SizedBox 布局：应用固定尺寸约束"""
        if not self.children:
            # 没有子组件，直接返回固定尺寸
            width = self.fixed_width if self.fixed_width is not None else 0
            height = self.fixed_height if self.fixed_height is not None else 0
            result = constraints.constrain(width, height)
            return (int(result[0]), int(result[1]))
        
        child = self.children[0]
        
        # 创建严格约束（tight constraints）
        # 如果指定了固定尺寸，则使用该尺寸；否则使用父级约束
        tight_width = self.fixed_width if self.fixed_width is not None else constraints.max_width
        tight_height = self.fixed_height if self.fixed_height is not None else constraints.max_height
        
        child_constraints = BoxConstraints.tight(tight_width, tight_height)
        
        # 子组件测量
        child_width, child_height = child.layout(child_constraints)
        
        # 放置子组件（居中）
        x = (tight_width - child_width) // 2 if self.fixed_width else 0
        y = (tight_height - child_height) // 2 if self.fixed_height else 0
        child.set_bounds_internal(x, y, child_width, child_height)
        
        # 返回实际尺寸
        final_width = self.fixed_width if self.fixed_width is not None else child_width
        final_height = self.fixed_height if self.fixed_height is not None else child_height
        
        result = constraints.constrain(final_width, final_height)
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

