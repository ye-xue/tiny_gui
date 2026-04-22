"""
Center 布局组件
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Center(Component):
    """居中对齐容器（Flutter Center）
    
    将子组件在可用空间内居中显示。
    """
    
    def __init__(self, child: Component = None):
        """
        Args:
            child: 子组件
        """
        super().__init__()
        if child:
            self.add_child(child)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """返回子组件的首选大小"""
        if not self.children:
            return (100, 100)
        return self.children[0].get_preferred_size()
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """Center布局：子组件居中"""
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        child = self.children[0]
        
        # 子组件测量自己
        child_width, child_height = child.layout(constraints)
        
        # 计算居中位置
        x = (constraints.max_width - child_width) // 2
        y = (constraints.max_height - child_height) // 2
        
        # 确保位置不为负
        x = max(0, x)
        y = max(0, y)
        
        child.set_bounds_internal(x, y, child_width, child_height)
        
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

