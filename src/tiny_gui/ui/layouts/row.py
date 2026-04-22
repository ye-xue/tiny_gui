"""
Row 布局组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens


class Row(Component):
    """水平布局容器（Flutter Row）
    
    子组件按水平方向排列，从左到右。
    对应 Flutter 的 Row widget。
    
    Args:
        children: 子组件列表
        main_axis_align: 主轴对齐方式 ('start', 'center', 'end', 'spaceBetween', 'spaceAround', 'spaceEvenly')
        cross_axis_align: 交叉轴对齐方式 ('start', 'center', 'end', 'stretch')
        main_axis_size: 主轴尺寸 ('min' - 最小化, 'max' - 最大化)
        spacing: 子组件间距
        padding: 内边距
    """
    
    def __init__(self,
                 main_axis_align: str = 'start',
                 cross_axis_align: str = 'center',
                 main_axis_size: str = 'max',
                 spacing: int = None,  # ✅ 使用主题配置
                 padding: int = None,  # ✅ 使用主题配置
                 child: Component = None,
                 children: List[Component] = None):
        # ✅ 使用设计令牌或自定义参数
        actual_spacing = spacing if spacing is not None else DesignTokens.spacing.SPACING_2
        actual_padding = padding if padding is not None else DesignTokens.spacing.SPACING_2
        
        super().__init__()
        self.main_axis_align = main_axis_align
        self.cross_axis_align = cross_axis_align
        self.main_axis_size = main_axis_size
        self.spacing = actual_spacing
        self.padding = actual_padding
        self._first_render = True
        
        # 支持单组件和多组件
        if child is not None:
            self.add_child(child)
        elif children:
            for c in children:
                self.add_child(c)
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """容器首选大小 - 使用逻辑像素"""
        if not self.children:
            return (100, 50)
        
        # ✅ 直接使用逻辑像素，不再缩放
        total_width = 0
        max_height = 0
        
        for child in self.children:
            w, h = child.get_preferred_size()
            total_width += w + self.spacing
            max_height = max(max_height, h)
        
        total_width += self.padding * 2 - self.spacing
        return (total_width, max_height + self.padding * 2)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """
        Flutter 风格布局：向下传递约束，向上传递尺寸
        
        Flutter 三原则：
        1. Constraints go down（父级向下传递约束）
        2. Sizes go up（子级向上传递尺寸）
        3. Parent sets position（父级决定子级位置）
        """
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        # ✅ 直接使用逻辑像素，不再缩放
        # 第一步：测量所有子组件
        child_sizes = []
        total_children_width = 0
        max_child_height = 0
        
        for child in self.children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=float('inf'),
                min_height=0,
                max_height=constraints.max_height - 2 * self.padding
            )
            child_width, child_height = child.layout(child_constraints)
            
            # 【关键】确保尺寸不是 inf
            if child_width == float('inf'):
                child_width = 100  # 默认宽度
            if child_height == float('inf'):
                child_height = int(constraints.max_height - 2 * self.padding) if constraints.max_height != float('inf') else 100
            
            child_sizes.append((child_width, child_height))
            total_children_width += child_width
            max_child_height = max(max_child_height, child_height)
        
        # 计算总宽度（包括间距）
        total_width_with_spacing = total_children_width + self.spacing * (len(self.children) - 1)
        total_width = total_width_with_spacing + 2 * self.padding
        
        # 根据 main_axis_size 确定最终宽度
        if self.main_axis_size == 'min':
            final_width = total_width
        else:  # 'max'
            # 如果约束是 inf，使用实际内容宽度
            if constraints.max_width == float('inf'):
                final_width = total_width
            else:
                final_width = constraints.max_width
        
        # 第二步：根据对齐方式放置子组件
        current_x = self.padding
        
        # 计算主轴对齐的起始偏移
        if self.main_axis_align == 'center':
            available_space = final_width - 2 * self.padding - total_children_width
            current_x = self.padding + available_space // 2
        elif self.main_axis_align == 'end':
            available_space = final_width - 2 * self.padding - total_children_width
            current_x = final_width - self.padding - total_children_width
        elif self.main_axis_align in ('spaceBetween', 'spaceAround', 'spaceEvenly'):
            available_space = final_width - 2 * self.padding - total_children_width
            if available_space > 0:
                if self.main_axis_align == 'spaceBetween':
                    gap = available_space / (len(self.children) - 1) if len(self.children) > 1 else 0
                    current_x = self.padding
                elif self.main_axis_align == 'spaceAround':
                    gap = available_space / len(self.children)
                    current_x = self.padding + gap / 2
                else:  # spaceEvenly
                    gap = available_space / (len(self.children) + 1)
                    current_x = self.padding + gap
            else:
                gap = self.spacing
        else:  # start
            pass
        
        for i, child in enumerate(self.children):
            child_width, child_height = child_sizes[i]
            
            # 交叉轴对齐
            if self.cross_axis_align == 'center':
                child_y = self.padding + (max_child_height - child_height) // 2
            elif self.cross_axis_align == 'end':
                child_y = self.padding + (max_child_height - child_height)
            elif self.cross_axis_align == 'stretch':
                child_y = self.padding
                child_height = max_child_height  # 拉伸高度
            else:  # start
                child_y = self.padding
            
            child.set_bounds_internal(current_x, child_y, child_width, child_height)
            
            # 移动到下一个位置
            if self.main_axis_align in ('spaceBetween', 'spaceAround', 'spaceEvenly') and available_space > 0:
                current_x += child_width + gap
            else:
                current_x += child_width + self.spacing
        
        # 向上传递尺寸
        final_height = max_child_height + 2 * self.padding
        result = constraints.constrain(final_width, final_height)
        # 确保返回整数
        return (int(result[0]), int(result[1]))
    
    def render(self, context: IGraphicsContext):
        """渲染容器及子组件"""
        self.update_layout()
        
        # 只在首次渲染时打印关键信息
        if self._first_render:
            print(f"\n[ROW RENDER FIRST] pos=({self.x},{self.y}) size=({self.width}x{self.height}) children={len(self.children)}")
            for i, child in enumerate(self.children):
                child_type = type(child).__name__
                print(f"  Child {i} ({child_type}): pos=({child.x},{child.y}) size=({child.width}x{child.height})")
            self._first_render = False
        
        # 渲染子组件前，将相对坐标转换为绝对坐标
        for child in self.children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y

