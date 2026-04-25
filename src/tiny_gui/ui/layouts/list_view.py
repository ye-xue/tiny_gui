"""
ListView 布局组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens


class ListView(Component):
    """列表布局（Flutter ListView）
    
    可滚动的列表容器，子组件按垂直方向排列。
    
    Args:
        children: 子组件列表
        spacing: 子组件间距
        padding: 内边距
        scroll_direction: 滚动方向 ('vertical' 或 'horizontal')
        physics: 滚动物理效果 ('clamping' - 到边界停止)
        show_scrollbar: 是否显示滚动条
    
    Example:
        ListView(
            Button(text="Item 1"),
            Button(text="Item 2"),
            Button(text="Item 3"),
            spacing=5,
            padding=10,
            show_scrollbar=True
        )
    """
    
    def __init__(self, spacing: int = 0, padding: int = 0,
                 scroll_direction: str = 'vertical', physics: str = 'clamping',
                 show_scrollbar: bool = True,
                 child: Component = None,
                 children: List[Component] = None):
        """
        Args:
            spacing: 子组件间距
            padding: 内边距
            scroll_direction: 滚动方向 ('vertical' 或 'horizontal')
            physics: 滚动物理效果 ('clamping' - 到边界停止)
            child: 单个子组件
            children: 子组件列表
        """
        super().__init__()
        self.spacing = spacing
        self.padding = padding
        self.scroll_direction = scroll_direction
        self.physics = physics
        self.show_scrollbar = show_scrollbar
        
        # 滚动状态
        self.scroll_offset = 0  # 滚动偏移量
        self.max_scroll = 0     # 最大滚动值
        self._content_size = 0  # 内容总大小
        
        # 滚动条组件
        self.scrollbar = None
        if show_scrollbar:
            from ..scrollbar import Scrollbar
            self.scrollbar = Scrollbar(
                orientation=scroll_direction,
                on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)
        
        # 支持单组件和多组件
        if child is not None:
            self.add_child(child)
        elif children:
            for c in children:
                self.add_child(c)
        
        # 注册滚轮事件
        from ...platform.events import EventType
        self.on(EventType.MOUSE_WHEEL, lambda e: self._handle_mouse_wheel(e))
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """计算列表的首选大小"""
        if not self.children:
            return (100, 50)
        
        if self.scroll_direction == 'vertical':
            # 垂直列表：宽度取最大，高度累加
            max_width = 0
            total_height = 0
            for child in self.children:
                w, h = child.get_preferred_size()
                max_width = max(max_width, w)
                total_height += h + self.spacing
            total_height += self.padding * 2 - self.spacing
            return (max_width + self.padding * 2, total_height)
        else:
            # 水平列表：高度取最大，宽度累加
            max_height = 0
            total_width = 0
            for child in self.children:
                w, h = child.get_preferred_size()
                total_width += w + self.spacing
                max_height = max(max_height, h)
            total_width += self.padding * 2 - self.spacing
            return (total_width, max_height + self.padding * 2)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """ListView 布局"""
        if not self.children:
            result = constraints.constrain(0, 0)
            return (int(result[0]), int(result[1]))
        
        if self.scroll_direction == 'vertical':
            # 垂直列表布局（类似 Column）
            current_y = self.padding
            max_child_width = 0
            
            # ✅ 计算可用宽度：使用父容器的实际宽度，减去padding和滚动条
            # constraints.max_width 已经是逻辑像素
            scrollbar_width = 0
            if self.show_scrollbar and self.scrollbar:
                scrollbar_width = self.scrollbar.width
            
            # 可用宽度 = 总宽度 - 左右padding - 滚动条宽度
            available_width = max(0, constraints.max_width - 2 * self.padding - scrollbar_width)
            
            for child in self.children:
                # 子组件不受高度限制，可以超出可视区域
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=max(0, available_width),
                    min_height=0,
                    max_height=float('inf')  # 不限制高度
                )
                
                child_width, child_height = child.layout(child_constraints)
                
                # 【关键】确保尺寸不是 inf
                if child_width == float('inf'):
                    child_width = int(constraints.max_width - 2 * self.padding)
                if child_height == float('inf'):
                    child_height = 100  # 默认高度
                
                # 位置考虑滚动偏移
                child.set_bounds_internal(self.padding, current_y - self.scroll_offset, child_width, child_height)
                
                max_child_width = max(max_child_width, child_width)
                current_y += child_height + self.spacing
            
            total_height = current_y - self.spacing + self.padding
            total_width = max_child_width + 2 * self.padding + scrollbar_width
            
            # ✅ 计算最大滚动值
            self._content_size = total_height
            # 视口高度应该是约束的最大高度（如果有的话），否则使用内容高度
            if constraints.max_height != float('inf'):
                viewport_height = int(constraints.max_height)
            else:
                viewport_height = total_height
            
            self.max_scroll = max(0, total_height - viewport_height)
            
            # 限制滚动范围
            if self.physics == 'clamping':
                self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))
            
            # 更新滚动条状态
            if self.show_scrollbar and self.scrollbar:
                self.scrollbar.update_scroll_state(
                    self.scroll_offset,
                    self.max_scroll,
                    viewport_height,
                    total_height
                )
                # ✅ 布局滚动条（放在右侧，从顶部开始）
                scrollbar_x = int(max_child_width + 2 * self.padding)
                self.scrollbar.set_bounds_internal(scrollbar_x, 0, scrollbar_width, viewport_height)
            
            result = constraints.constrain(total_width, viewport_height)
            return (int(result[0]), int(result[1]))
        else:
            # 水平列表布局（类似 Row）
            current_x = self.padding
            max_child_height = 0
            
            for child in self.children:
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=float('inf'),  # 不限制宽度
                    min_height=0,
                    max_height=constraints.max_height - 2 * self.padding
                )
                
                child_width, child_height = child.layout(child_constraints)
                
                # 【关键】确保尺寸不是 inf
                if child_width == float('inf'):
                    child_width = 100  # 默认宽度
                if child_height == float('inf'):
                    child_height = int(constraints.max_height - 2 * self.padding)
                
                child.set_bounds_internal(current_x - self.scroll_offset, self.padding, child_width, child_height)
                
                max_child_height = max(max_child_height, child_height)
                current_x += child_width + self.spacing
            
            total_width = current_x - self.spacing + self.padding
            total_height = max_child_height + 2 * self.padding
            
            # 计算最大滚动值
            self._content_size = total_width
            viewport_width = constraints.max_width if constraints.max_width != float('inf') else total_width
            self.max_scroll = max(0, total_width - viewport_width)
            
            # 限制滚动范围
            if self.physics == 'clamping':
                self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))
            
            result = constraints.constrain(viewport_width, total_height)
            return (int(result[0]), int(result[1]))
    
    def _handle_mouse_wheel(self, event):
        """处理鼠标滚轮事件"""
        if hasattr(event, 'mouse') and event.mouse:
            # 获取滚轮增量（delta > 0 向上滚动，delta < 0 向下滚动）
            # ✅ 获取滚轮增量
            # Windows WM_MOUSEWHEEL的delta是120的倍数（一个刻度）
            # 我们需要将其转换为合理的滚动距离
            delta = event.mouse.wheel_delta if hasattr(event.mouse, 'wheel_delta') else 0
            
            if delta != 0:
                # ✅ 将Windows的wheel_delta转换为滚动距离
                # wheel_delta: 120 = 一个刻度
                # 我们希望一个刻度滚动约40像素
                scroll_distance = int(delta / 120 * 40)  # 120 -> 40, 240 -> 80, etc.
                
                # 根据滚动方向调整偏移量
                if self.scroll_direction == 'vertical':
                    self.scroll_offset -= scroll_distance
                else:
                    self.scroll_offset += scroll_distance
                
                # 限制滚动范围
                if self.physics == 'clamping':
                    self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))
                
                # 更新滚动条状态
                if self.show_scrollbar and self.scrollbar:
                    viewport_size = self.height if self.scroll_direction == 'vertical' else self.width
                    self.scrollbar.update_scroll_state(
                        self.scroll_offset,
                        self.max_scroll,
                        viewport_size,
                        self._content_size
                    )
                
                # 标记布局需要重新计算
                # print(f"[LISTVIEW WHEEL] After update: offset={self.scroll_offset}, max_scroll={self.max_scroll}")
                self.mark_layout_dirty()
                
                # 触发重绘
                # print(f"[LISTVIEW WHEEL] Calling _trigger_repaint()")
                self._trigger_repaint()
                
                return True  # ✅ 返回True表示已处理事件
        
        return False  # ✅ 如果没有处理，返回False
    
    def _on_scrollbar_scroll(self, offset: int):
        """滚动条滚动回调"""
        # print(f"[LISTVIEW SCROLLBAR] Callback called, new_offset={offset}")
        self.scroll_offset = offset
        self.mark_layout_dirty()
        self._trigger_repaint()
    
    
    def _trigger_repaint(self):
        """触发窗口重绘"""
        # print(f"[LISTVIEW REPAINT] Starting, parent chain...")
        parent = self.parent
        while parent and not hasattr(parent, 'hwnd'):
            # print(f"[LISTVIEW REPAINT]   -> {type(parent).__name__}")
            parent = parent.parent
        
        if parent and hasattr(parent, 'wm') and parent.hwnd:
            # print(f"[LISTVIEW REPAINT] Found window, calling invalidate_rect")
            # 使用平台抽象层的 invalidate_rect 触发重绘
            parent.wm.invalidate_rect(parent.hwnd)
        # else:
        #     print(f"[LISTVIEW REPAINT] ERROR: Cannot find window!")
    
    def render(self, context: IGraphicsContext):
        """渲染所有子组件（带裁剪）"""
        self.update_layout()
        
        # 保存裁剪区域
        from ...platform.rendering import Rect
        clip_rect = Rect(self.x, self.y, self.width, self.height)
        
        # 设置裁剪区域（如果上下文支持）
        if hasattr(context, 'push_clip'):
            context.push_clip(clip_rect)
        
        for child in self.children:
            if child.visible and child != self.scrollbar:  # 跳过滚动条，稍后单独渲染
                # ✅ child.y 已经是考虑了 scroll_offset 的相对位置
                # 直接加上 ListView 的绝对位置即可
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                
                # 检查是否在可视区域内（使用绝对坐标）
                child_abs_y = child.y
                child_abs_x = child.x
                
                # 简单的可见性检查
                if self.scroll_direction == 'vertical':
                    if child_abs_y + child.height < self.y or child_abs_y > self.y + self.height:
                        child.x, child.y = orig_x, orig_y
                        continue  # 跳过不可见的子组件
                else:
                    if child_abs_x + child.width < self.x or child_abs_x > self.x + self.width:
                        child.x, child.y = orig_x, orig_y
                        continue
                
                child.render(context)
                child.x, child.y = orig_x, orig_y
        
        # 恢复裁剪区域
        if hasattr(context, 'pop_clip'):
            context.pop_clip()
        
        # 渲染滚动条（在裁剪区域外）
        if self.show_scrollbar and self.scrollbar and self.scrollbar.visible:
            orig_x, orig_y = self.scrollbar.x, self.scrollbar.y
            self.scrollbar.x = self.x + orig_x
            self.scrollbar.y = self.y + orig_y
            self.scrollbar.render(context)
            self.scrollbar.x, self.scrollbar.y = orig_x, orig_y
    
    def handle_event(self, event) -> bool:
        """处理事件 - 先让滚动条处理，再传递给子组件"""
        from ...platform.events import EventType, MouseEventType
        
        # ✅ 先让滚动条处理事件（如果存在）
        if self.show_scrollbar and self.scrollbar and self.scrollbar.visible:
            result = self.scrollbar.handle_event(event)
            if result:
                return True
        
        # ✅ 检查是否是鼠标事件
        if not isinstance(event, MouseEventType):
            return False
        
        # ✅ 获取鼠标数据
        mouse_data = event.get_data()
        if not mouse_data:
            return False
        
        mouse_x = mouse_data.x
        mouse_y = mouse_data.y
        
        # ✅ 将鼠标坐标转换为相对于ListView的坐标
        relative_mouse_x = mouse_x - self.x
        relative_mouse_y = mouse_y - self.y
        
        # 检查是否在可视区域内
        in_viewport = (0 <= relative_mouse_x < self.width and
                      0 <= relative_mouse_y < self.height)
        
        if not in_viewport:
            return False
        
        # ✅ 处理滚轮事件
        if event.type == EventType.MOUSE_WHEEL:
            return self._handle_mouse_wheel(event)
        
        # 其他事件传递给子组件（考虑滚动偏移）
        for child in reversed(self.children):
            if child.visible and child != self.scrollbar:
                # ✅ 计算子组件相对于ListView的位置
                # child.x 和 child.y 已经是相对于ListView的相对位置（已考虑scroll_offset）
                child_rel_x = child.x
                child_rel_y = child.y
                
                # 检查是否在子组件范围内（使用相对坐标）
                if (child_rel_x <= relative_mouse_x < child_rel_x + child.width and
                    child_rel_y <= relative_mouse_y < child_rel_y + child.height):
                    # ✅ 对于MouseEventType，需要修改mouse_data的坐标为相对于子组件的坐标
                    original_x = mouse_data.x
                    original_y = mouse_data.y
                    mouse_data.x = relative_mouse_x - child_rel_x
                    mouse_data.y = relative_mouse_y - child_rel_y
                    
                    # print(f"[LISTVIEW EVENT] Clicked on {type(child).__name__}, relative pos=({mouse_data.x}, {mouse_data.y})")
                    
                    result = child.handle_event(event)
                    
                    # 恢复坐标
                    mouse_data.x = original_x
                    mouse_data.y = original_y
                    
                    if result:
                        # print(f"[LISTVIEW EVENT] Child handled event successfully")
                        return True
        
        return False

