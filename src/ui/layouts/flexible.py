"""
Flexible 布局组件
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Flexible(Component):
    """灵活组件（Flutter Flexible）
    
    控制 Row、Column 或 Flex 中的子组件如何填充可用空间。
    与 Expanded 不同，Flexible 允许子组件小于可用空间。
    
    Args:
        child: 子组件
        flex: 弹性系数，决定分配空间的权重
        fit: 适配模式
            - 'loose': 子组件可以小于可用空间（默认）
            - 'tight': 子组件必须填满可用空间（同 Expanded）
    
    Example:
        Row(
            Button(text="固定"),
            Flexible(
                child=Button(text="灵活"),
                flex=1,
                fit='loose'  # 可以不填满
            ),
            Button(text="固定")
        )
    """
    
    def __init__(self, child: Component = None, flex: int = 1, 
                 fit: str = 'loose'):
        """
        Args:
            child: 子组件
            flex: 弹性系数，决定分配空间的权重
            fit: 适配模式 ('loose' - 可以不填满, 'tight' - 必须填满)
        """
        super().__init__()
        self.flex = flex
        self.fit = fit  # 'loose' 或 'tight'
        if child:
            self.add_child(child)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """返回子组件的首选大小"""
        if not self.children:
            return (0, 0)
        return self.children[0].get_preferred_size()
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """Flexible 布局：由父容器（Row/Column）处理"""
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        child = self.children[0]
        
        # 根据 fit 模式创建约束
        if self.fit == 'tight':
            # tight: 子组件必须填满可用空间
            child_constraints = constraints
        else:
            # loose: 子组件可以小于可用空间
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width,
                min_height=0,
                max_height=constraints.max_height
            )
        
        child_width, child_height = child.layout(child_constraints)
        child.set_bounds_internal(0, 0, child_width, child_height)
        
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