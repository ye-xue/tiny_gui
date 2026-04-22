"""
Stack 布局组件
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Stack(Component):
    """层叠布局容器（Flutter Stack）
    
    子组件按照添加顺序层叠显示，后面的组件覆盖前面的组件。
    支持通过 alignment 参数控制子组件的对齐方式。
    """
    
    def __init__(self, alignment: str = 'topLeft', 
                 child: Component = None,
                 children: List[Component] = None):
        """
        Args:
            alignment: 对齐方式 ('topLeft', 'topRight', 'bottomLeft', 'bottomRight', 'center')
            child: 单个子组件
            children: 子组件列表
        """
        super().__init__()
        self.alignment = alignment
        
        # 支持单组件和多组件
        if child is not None:
            self.add_child(child)
        elif children:
            for c in children:
                self.add_child(c)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """Stack的首选大小是所有子组件的最大尺寸"""
        if not self.children:
            return (100, 100)
        
        max_width = 0
        max_height = 0
        
        for child in self.children:
            w, h = child.get_preferred_size()
            max_width = max(max_width, w)
            max_height = max(max_height, h)
        
        return (max_width, max_height)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """Stack布局：所有子组件都获得相同的约束，可以重叠"""
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        # 所有子组件都使用相同的约束
        max_width = 0
        max_height = 0
        
        for child in self.children:
            # 子组件测量自己
            child_width, child_height = child.layout(constraints)
            max_width = max(max_width, child_width)
            max_height = max(max_height, child_height)
            
            # 根据对齐方式设置位置
            x, y = self._get_alignment_position(
                child_width, child_height, 
                max_width, max_height
            )
            child.set_bounds_internal(x, y, child_width, child_height)
        
        result = constraints.constrain(max_width, max_height)
        return (int(result[0]), int(result[1]))
    
    def _get_alignment_position(self, child_w: int, child_h: int, 
                                 parent_w: int, parent_h: int) -> Tuple[int, int]:
        """根据对齐方式计算子组件位置"""
        if self.alignment == 'center':
            x = (parent_w - child_w) // 2
            y = (parent_h - child_h) // 2
        elif self.alignment == 'topRight':
            x = parent_w - child_w
            y = 0
        elif self.alignment == 'bottomLeft':
            x = 0
            y = parent_h - child_h
        elif self.alignment == 'bottomRight':
            x = parent_w - child_w
            y = parent_h - child_h
        else:  # topLeft (default)
            x = 0
            y = 0
        
        return (x, y)
    
    
    def render(self, context: IGraphicsContext):
        """渲染所有子组件（按顺序层叠）"""
        self.update_layout()
        
        for child in self.children:
            if child.visible:
                # 转换为绝对坐标
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y

