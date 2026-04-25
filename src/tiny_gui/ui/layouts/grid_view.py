"""
GridView 布局组件（临时修复版 - 移除 ThemeSizes.scale）
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext


class GridView(Component):
    """网格布局（Flutter GridView）
    
    可滚动的网格容器，子组件按网格排列。
    
    Args:
        children: 子组件列表
        cross_axis_count: 每行/列的项目数
        main_axis_spacing: 主轴间距
        cross_axis_spacing: 交叉轴间距
        padding: 内边距
        child_aspect_ratio: 子组件宽高比（宽/高）
        physics: 滚动物理效果 ('clamping' - 到边界停止)
    
    Example:
        GridView(
            Button(text="1"), Button(text="2"), Button(text="3"),
            Button(text="4"), Button(text="5"), Button(text="6"),
            cross_axis_count=3,
            main_axis_spacing=10,
            cross_axis_spacing=10,
            padding=10
        )
    """
    
    def __init__(self, cross_axis_count: int = 2,
                 main_axis_spacing: int = 10, cross_axis_spacing: int = 10,
                 padding: int = 10, child_aspect_ratio: float = 1.0,
                 physics: str = 'clamping',
                 child: Component = None,
                 children: List[Component] = None):
        """
        Args:
            cross_axis_count: 每行/列的项目数
            main_axis_spacing: 主轴间距
            cross_axis_spacing: 交叉轴间距
            padding: 内边距
            child_aspect_ratio: 子组件宽高比（宽/高）
            physics: 滚动物理效果 ('clamping' - 到边界停止)
            child: 单个子组件
            children: 多个子组件
        """
        super().__init__()
        self.cross_axis_count = cross_axis_count
        self.main_axis_spacing = main_axis_spacing
        self.cross_axis_spacing = cross_axis_spacing
        self.padding = padding
        self.child_aspect_ratio = child_aspect_ratio
        self.physics = physics
        
        # 添加子组件
        if child is not None:
            self.add_child(child)
        elif children:
            for c in children:
                self.add_child(c)
        
        # 滚动相关
        self.scroll_offset = 0
        self.max_scroll = 0
        self.scroll_direction = 'vertical'
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """获取首选大小（估算值）"""
        if not self.children:
            return (200, 200)
        
        # ✅ 使用逻辑像素，不需要缩放
        scaled_padding = self.padding
        scaled_main_spacing = self.main_axis_spacing
        scaled_cross_spacing = self.cross_axis_spacing
        
        # 估算：假设所有子组件大小相同
        avg_w, avg_h = self.children[0].get_preferred_size() if self.children else (50, 50)
        
        # 计算行数
        row_count = (len(self.children) + self.cross_axis_count - 1) // self.cross_axis_count
        
        # 总宽度 = cross_axis_count * 宽度 + 间距 + 内边距
        total_width = (self.cross_axis_count * avg_w + 
                      (self.cross_axis_count - 1) * scaled_cross_spacing + 
                      2 * scaled_padding)
        
        # 总高度 = 行数 * 高度 + 间距 + 内边距
        total_height = (row_count * avg_h + 
                       (row_count - 1) * scaled_main_spacing + 
                       2 * scaled_padding)
        
        return (total_width, total_height)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """布局子组件"""
        if not self.children:
            return (constraints.max_width, constraints.max_height)
        
        # ✅ 使用逻辑像素
        scaled_padding = self.padding
        scaled_main_spacing = self.main_axis_spacing
        scaled_cross_spacing = self.cross_axis_spacing
        
        # 计算每个单元格的可用宽度
        available_width = constraints.max_width - 2 * scaled_padding
        cell_width = (available_width - (self.cross_axis_count - 1) * scaled_cross_spacing) / self.cross_axis_count
        cell_height = cell_width / self.child_aspect_ratio
        
        # 布局每个子组件
        x = scaled_padding
        y = scaled_padding - self.scroll_offset
        
        for i, child in enumerate(self.children):
            col = i % self.cross_axis_count
            row = i // self.cross_axis_count
            
            if col > 0:
                x += cell_width + scaled_cross_spacing
            else:
                x = scaled_padding
                if row > 0:
                    y += cell_height + scaled_main_spacing
            
            # 约束子组件
            child_constraints = BoxConstraints(
                max_width=cell_width,
                max_height=cell_height
            )
            
            child.layout(child_constraints)
            child.x = x
            child.y = y
        
        # 计算总高度
        row_count = (len(self.children) + self.cross_axis_count - 1) // self.cross_axis_count
        total_height = (row_count * cell_height + 
                       (row_count - 1) * scaled_main_spacing + 
                       2 * scaled_padding)
        
        self.max_scroll = max(0, total_height - constraints.max_height)
        self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))
        
        return (constraints.max_width, constraints.max_height)
    
    def render(self, context: IGraphicsContext):
        """渲染"""
        # 渲染子组件
        for child in self.children:
            if hasattr(child, 'render'):
                child.render(context)
    
    def handle_event(self, event):
        """处理事件 - 主要处理滚轮事件，其他事件由 Window 自动分发给子组件"""
        from ...platform.events import EventType, MouseEventType
        
        # ✅ 检查是否是鼠标事件
        if not isinstance(event, MouseEventType):
            return False
        
        # ✅ 获取鼠标数据
        mouse_data = event.get_data()
        if not mouse_data:
            return False
        
        # ✅ 使用 hit_test 检查是否在 GridView 范围内
        if not self.hit_test(mouse_data.x, mouse_data.y):
            return False
        
        # ✅ 处理滚轮事件（GridView 特有的功能）
        if event.type == EventType.MOUSE_WHEEL:
            delta = event.mouse.wheel_delta
            
            if delta != 0:
                # ✅ 归一化滚轮距离
                scroll_distance = int(delta / 120 * 40)
                
                if self.scroll_direction == 'vertical':
                    self.scroll_offset -= scroll_distance
                else:
                    self.scroll_offset += scroll_distance
                
                # 限制滚动范围
                self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))
                
                # 触发重绘
                self.mark_layout_dirty()
                
                # ✅ 阻止事件冒泡
                event.stop_propagation()
                return True
        
        # ✅ 其他事件由 Window 自动分发给子组件
        return False
