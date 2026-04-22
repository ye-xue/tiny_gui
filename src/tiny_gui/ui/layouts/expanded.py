"""
Expanded 布局组件
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class Expanded(Component):
    """扩展组件（Flutter Expanded）
    
    在 Row、Column 或 Flex 中扩展子组件以填充可用空间。
    Expanded 是 Flexible 的特例，fit 参数固定为 FlexFit.tight。
    
    Args:
        child: 子组件
        flex: 弹性系数，决定分配空间的权重
    
    Example:
        Row(
            Button(text="固定"),
            Expanded(child=Button(text="扩展")),  # 占据剩余空间
            Button(text="固定")
        )
        
        # 多个 Expanded 按比例分配
        Row(
            Expanded(child=Button(text="1"), flex=1),  # 占 1/3
            Expanded(child=Button(text="2"), flex=2),  # 占 2/3
        )
    """
    
    def __init__(self, child: Component = None, flex: int = 1):
        """
        Args:
            child: 子组件
            flex: 弹性系数，决定分配空间的权重
        """
        super().__init__()
        self.flex = flex
        self.fit = 'tight'  # Expanded 固定为 tight
        if child:
            self.add_child(child)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """返回子组件的首选大小"""
        if not self.children:
            return (0, 0)
        return self.children[0].get_preferred_size()
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """Expanded 布局：由父容器（Row/Column）处理"""
        # Expanded 本身不进行布局，由父容器根据 flex 系数分配空间
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        child = self.children[0]
        
        # 对于 Expanded，使用父级传递的约束
        child_width, child_height = child.layout(constraints)
        
        # 放置在 (0, 0)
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

