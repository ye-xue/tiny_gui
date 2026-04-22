"""
Padding 布局组件
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Padding(Component):
    """内边距容器（Flutter Padding）
    
    为子组件添加指定的内边距。
    """
    
    def __init__(self, child: Component = None, padding: int = 10):
        """
        Args:
            child: 子组件
            padding: 内边距（int 或 tuple(left, top, right, bottom)）
        """
        super().__init__()
        self.padding = padding
        if child:
            self.add_child(child)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """返回子组件大小加上内边距 - 使用逻辑像素"""
        if not self.children:
            return (self.padding * 2, self.padding * 2)
        
        child_w, child_h = self.children[0].get_preferred_size()
        return (child_w + self.padding * 2, child_h + self.padding * 2)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """Padding布局：为子组件添加内边距 - 使用逻辑像素"""
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        child = self.children[0]
        
        # 为子组件创建减去内边距的约束
        child_constraints = BoxConstraints(
            min_width=max(0, constraints.min_width - self.padding * 2),
            max_width=max(0, constraints.max_width - self.padding * 2),
            min_height=max(0, constraints.min_height - self.padding * 2),
            max_height=max(0, constraints.max_height - self.padding * 2)
        )
        
        # 子组件测量
        child_width, child_height = child.layout(child_constraints)
        
        # 放置子组件（添加内边距偏移）
        child.set_bounds_internal(self.padding, self.padding, child_width, child_height)
        
        # 返回包含内边距的总尺寸
        total_width = child_width + self.padding * 2
        total_height = child_height + self.padding * 2
        
        result = constraints.constrain(total_width, total_height)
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

