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
    
    Example:
        # 固定尺寸
        SizedBox(width=100, height=50, child=Button(text="按钮"))
        
        # 仅固定宽度
        SizedBox(width=200, child=Text(text="文本"))
        
        # 作为间距使用
        SizedBox(height=20)  # 垂直间距
        SizedBox(width=10)   # 水平间距
    """
    
    @property
    def fixed_width(self):
        return self._fixed_width

    @fixed_width.setter
    def fixed_width(self, value):
        self._fixed_width = value
        self.request_layout()

    @property
    def fixed_height(self):
        return self._fixed_height

    @fixed_height.setter
    def fixed_height(self, value):
        self._fixed_height = value
        self.request_layout()

    def __init__(self, width: int = None, height: int = None, 
                 child: Component = None, key=None):
        """
        Args:
            width: 固定宽度（None 表示自适应）
            height: 固定高度（None 表示自适应）
            child: 子组件
        """
        super().__init__(key=key)
        self.fixed_width = width
        self.fixed_height = height
        if child:
            self.add_child(child)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """返回固定尺寸或子组件尺寸"""
        if self._children:
            child_w, child_h = self._children[0].get_preferred_size()
            width = self.fixed_width if self.fixed_width is not None else child_w
            height = self.fixed_height if self.fixed_height is not None else child_h
            return (width, height)
        else:
            # 没有子组件时，使用固定尺寸或默认值
            return (self.fixed_width or 0, self.fixed_height or 0)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """SizedBox 布局：应用固定尺寸约束"""
        if not self._children:
            width = self.fixed_width if self.fixed_width is not None else 0
            height = self.fixed_height if self.fixed_height is not None else 0
            self.width, self.height = constraints.constrain(width, height)
            return (self.width, self.height)
        
        child = self._children[0]
        
        if self.fixed_width is not None and self.fixed_height is not None:
            child_constraints = BoxConstraints.tight(self.fixed_width, self.fixed_height)
        elif self.fixed_width is not None:
            child_constraints = BoxConstraints(
                min_width=self.fixed_width, max_width=self.fixed_width,
                min_height=constraints.min_height, max_height=constraints.max_height
            )
        elif self.fixed_height is not None:
            child_constraints = BoxConstraints(
                min_width=constraints.min_width, max_width=constraints.max_width,
                min_height=self.fixed_height, max_height=self.fixed_height
            )
        else:
            child_constraints = constraints
        
        child_width, child_height = child.layout(child_constraints)
        
        x = (self.fixed_width - child_width) // 2 if self.fixed_width else 0
        y = (self.fixed_height - child_height) // 2 if self.fixed_height else 0
        child.set_bounds_internal(x, y, child_width, child_height)
        
        final_width = self.fixed_width if self.fixed_width is not None else child_width
        final_height = self.fixed_height if self.fixed_height is not None else child_height
        
        self.width, self.height = constraints.constrain(final_width, final_height)
        return (self.width, self.height)
    
    
    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.render(context)

