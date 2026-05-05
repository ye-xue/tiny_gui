"""
Column 布局组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens


class Column(Component):
    """垂直布局容器（Flutter Column）
    
    子组件按垂直方向排列，从上到下。
    对应 Flutter 的 Column widget。
    
    Args:
        children: 子组件列表
        main_axis_align: 主轴对齐方式 ('start', 'center', 'end', 'spaceBetween', 'spaceAround', 'spaceEvenly')
        cross_axis_align: 交叉轴对齐方式 ('start', 'center', 'end', 'stretch')
        main_axis_size: 主轴尺寸 ('min' - 最小化, 'max' - 最大化)
        spacing: 子组件间距
        padding: 内边距
    """
    
    def __init__(self,
                 children: List[Component] = None,
                 main_axis_align: str = 'start',
                 cross_axis_align: str = 'start',  # ✅ 修改默认值为 'start'，避免拉伸问题
                 main_axis_size: str = 'min',  # ✅ 修改默认值为 'min'，使用内容大小
                 spacing: int = None,  # ✅ 使用主题配置
                 padding: int = None,  # ✅ 使用主题配置
                 child: Component = None):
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
        if not self._children:
            return (100, 50)
        
        # ✅ 直接使用逻辑像素，不再缩放
        max_width = 0
        total_height = 0
        
        for child in self._children:
            w, h = child.get_preferred_size()
            max_width = max(max_width, w)
            total_height += h + self.spacing
        
        total_height += self.padding * 2 - self.spacing
        return (max_width + self.padding * 2, total_height)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """
        Flutter 风格布局：向下传递约束，向上传递尺寸
        
        Flutter 三原则：
        1. Constraints go down（父级向下传递约束）
        2. Sizes go up（子级向上传递尺寸）
        3. Parent sets position（父级决定子级位置）
        """
        if not self._children:
            result = constraints.constrain(0, 0)
            return result
        
        # ✅ 直接使用逻辑像素，不再缩放
        # 第一步：测量所有子组件
        child_sizes = []
        total_children_height = 0
        max_child_width = 0
        
        for i, child in enumerate(self._children):
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width - 2 * self.padding if constraints.max_width != float('inf') else float('inf'),
                min_height=0,
                max_height=float('inf')
            )
            child_width, child_height = child.layout(child_constraints)
            
            # 【关键】确保尺寸不是 inf
            if child_width == float('inf'):
                child_width = int(constraints.max_width - 2 * self.padding) if constraints.max_width != float('inf') else 100
            if child_height == float('inf'):
                child_height = 100  # 默认高度
            
            child_sizes.append((child_width, child_height))
            total_children_height += child_height
            max_child_width = max(max_child_width, child_width)
        
        # 计算总高度（包括间距）
        total_height_with_spacing = total_children_height + self.spacing * (len(self._children) - 1)
        total_height = total_height_with_spacing + 2 * self.padding
        
        # 根据 main_axis_size 确定最终高度
        if self.main_axis_size == 'min':
            final_height = total_height
        else:  # 'max'
            # 如果约束是 inf，使用实际内容高度
            if constraints.max_height == float('inf'):
                final_height = total_height
            else:
                final_height = constraints.max_height
        
        # 第二步：根据对齐方式放置子组件
        current_y = self.padding
        
        # 计算主轴对齐的起始偏移
        if self.main_axis_align == 'center':
            available_space = final_height - 2 * self.padding - total_children_height
            current_y = self.padding + available_space // 2
        elif self.main_axis_align == 'end':
            available_space = final_height - 2 * self.padding - total_children_height
            current_y = final_height - self.padding - total_children_height
        elif self.main_axis_align in ('spaceBetween', 'spaceAround', 'spaceEvenly'):
            available_space = final_height - 2 * self.padding - total_children_height
            if available_space > 0:
                if self.main_axis_align == 'spaceBetween':
                    gap = available_space / (len(self._children) - 1) if len(self._children) > 1 else 0
                    current_y = self.padding
                elif self.main_axis_align == 'spaceAround':
                    gap = available_space / len(self._children)
                    current_y = self.padding + gap / 2
                else:  # spaceEvenly
                    gap = available_space / (len(self._children) + 1)
                    current_y = self.padding + gap
            else:
                gap = self.spacing
        else:  # start
            pass
        
        for i, child in enumerate(self._children):
            child_width, child_height = child_sizes[i]
            
            # 交叉轴对齐
            if self.cross_axis_align == 'center':
                child_x = self.padding + (max_child_width - child_width) // 2
            elif self.cross_axis_align == 'end':
                child_x = self.padding + (max_child_width - child_width)
            elif self.cross_axis_align == 'stretch':
                child_x = self.padding
                # ✅ 只有当约束宽度有限时才拉伸
                if constraints.max_width != float('inf'):
                    child_width = constraints.max_width - 2 * self.padding
            else:  # start
                child_x = self.padding
            
            child.set_bounds_internal(child_x, current_y, child_width, child_height)
            
            # 移动到下一个位置
            if self.main_axis_align in ('spaceBetween', 'spaceAround', 'spaceEvenly') and available_space > 0:
                current_y += child_height + gap
            else:
                current_y += child_height + self.spacing
        
        # 向上传递尺寸
        final_width = max_child_width + 2 * self.padding
        result = constraints.constrain(final_width, final_height)
        return result
    
    def render(self, context: IGraphicsContext):
        """渲染容器及子组件"""
        # ✅ 布局由flush_layout_updates()统一管理，在渲染前自动处理
        
        # ✅ 使用绝对坐标渲染，避免临时修改子组件坐标
        for child in self._children:
            if child.visible:
                # 保存原始相对坐标
                orig_x, orig_y = child.x, child.y
                
                # 设置绝对坐标（相对于窗口客户区）
                child._absolute_x = self._absolute_x + orig_x
                child._absolute_y = self._absolute_y + orig_y
                
                # 临时更新 x, y 为绝对坐标用于渲染
                child.x = child._absolute_x
                child.y = child._absolute_y
                
                child.render(context)
                
                # 恢复相对坐标
                child.x = orig_x
                child.y = orig_y

