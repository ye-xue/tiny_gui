"""
滚动条组件
提供可视化的滚动条UI
"""

from typing import Optional, Callable, Union
from ..ui.core import Component, BoxConstraints
from ..platform.rendering import IGraphicsContext, Rect, Color, Font
from ..theme import DesignTokens
from .enums import ScrollDirection


class ScrollThumb(Component):
    """滚动条滑块组件
    
    作为 Scrollbar 的子组件，负责处理滑块的点击和拖拽事件
    """
    
    def __init__(self, scrollbar: 'Scrollbar'):
        super().__init__()
        self.scrollbar = scrollbar
    
    def layout(self, constraints):
        """布局滑块"""
        # 滑块的尺寸由 Scrollbar 设置
        return super().layout(constraints)
    
    def handle_event(self, event) -> bool:
        """处理滑块事件"""
        from ..platform.events import EventType, MouseEventType
        
        if not isinstance(event, MouseEventType):
            return False
        
        mouse_data = event.get_data()
        if not mouse_data:
            return False
        
        if event.type == EventType.MOUSE_DOWN:
            # 检查是否点击在滑块上
            if self.hit_test(mouse_data.x, mouse_data.y):
                self.scrollbar.is_dragging = True
                
                # 请求鼠标捕获
                window = self.get_root_window()
                if window:
                    window.focus_manager.request_mouse_capture(self.scrollbar)
                
                # 计算相对于滑块的本地坐标
                local_x = mouse_data.x - self._absolute_x
                local_y = mouse_data.y - self._absolute_y
                
                self.scrollbar.drag_start_offset = self.scrollbar.scroll_offset
                
                if self.scrollbar.orientation == ScrollDirection.VERTICAL:
                    self.scrollbar.drag_start_pos = local_y
                    self.scrollbar.drag_thumb_start_pos = 0
                else:
                    self.scrollbar.drag_start_pos = local_x
                    self.scrollbar.drag_thumb_start_pos = 0
                
                return True
        
        elif event.type == EventType.MOUSE_UP:
            if self.scrollbar.is_dragging:
                self.scrollbar.is_dragging = False
                
                window = self.get_root_window()
                if window:
                    window.focus_manager.release_mouse_capture(self.scrollbar)
                
                return True
        
        elif event.type == EventType.MOUSE_MOVE:
            if self.scrollbar.is_dragging:
                local_x = mouse_data.x - self.scrollbar._absolute_x
                local_y = mouse_data.y - self.scrollbar._absolute_y
                
                if self.scrollbar.orientation == ScrollDirection.VERTICAL:
                    track_height = self.scrollbar.height
                    thumb_height = self.height
                    available_track = track_height - thumb_height
                    
                    if available_track > 0 and self.scrollbar.max_scroll > 0:
                        # 计算滑块应该移动到的位置
                        # 让滑块的中心点对齐鼠标位置
                        thumb_center_y = local_y
                        # 计算滑块顶部应该在的位置
                        thumb_top = max(0, min(available_track, thumb_center_y - thumb_height / 2))
                        # 计算滚动比例
                        scroll_ratio = thumb_top / available_track
                        new_offset = int(scroll_ratio * self.scrollbar.max_scroll)
                        new_offset = max(0, min(new_offset, self.scrollbar.max_scroll))
                        
                        if self.scrollbar.on_scroll:
                            self.scrollbar.on_scroll(new_offset)
                else:
                    track_width = self.scrollbar.saved_viewport_size if self.scrollbar.saved_viewport_size > 0 else self.scrollbar.width
                    thumb_width = self.width
                    available_track = track_width - thumb_width
                    
                    if available_track > 0 and self.scrollbar.max_scroll > 0:
                        # 计算滑块应该移动到的位置
                        thumb_center_x = local_x
                        thumb_left = max(0, min(available_track, thumb_center_x - thumb_width / 2))
                        scroll_ratio = thumb_left / available_track
                        new_offset = int(scroll_ratio * self.scrollbar.max_scroll)
                        new_offset = max(0, min(new_offset, self.scrollbar.max_scroll))
                        
                        if self.scrollbar.on_scroll:
                            self.scrollbar.on_scroll(new_offset)
                
                return True
        
        return False
    
    def render(self, context: IGraphicsContext):
        """渲染滑块（由 Scrollbar 统一渲染，这里不需要）"""
        pass


class Scrollbar(Component):
    """滚动条组件
    
    显示当前滚动位置和可滚动范围。
    支持鼠标拖拽滚动。
    
    Args:
        orientation: 方向 ('vertical' 或 'horizontal')
        scroll_offset: 当前滚动偏移量
        max_scroll: 最大滚动值
        viewport_size: 视口大小
        content_size: 内容总大小
        on_scroll: 滚动回调函数 callback(offset)
    """
    
    def __init__(self, 
                 orientation: Union[ScrollDirection, str] = ScrollDirection.VERTICAL,
                 scroll_offset: int = 0,
                 max_scroll: int = 0,
                 viewport_size: int = 0,
                 content_size: int = 0,
                 on_scroll: Optional[Callable[[int], None]] = None):
        super().__init__()
        self._orientation = ScrollDirection.VERTICAL
        self.orientation = orientation  # 使用 setter
        self.scroll_offset = scroll_offset
        self.max_scroll = max_scroll
        self.viewport_size = viewport_size
        self.content_size = content_size
        self.on_scroll = on_scroll
        
        # ✅ 创建滑块子组件
        self.thumb_component = ScrollThumb(self)
        self.add_child(self.thumb_component)
        
        # 滚动条状态
        self.thumb_rect = Rect(0, 0, 0, 0)  # 滑块矩形（用于渲染）
        self.is_dragging = False
        self.drag_start_offset = 0
        self.drag_start_pos = 0
        self.drag_thumb_start_pos = 0  # ✅ 拖拽开始时滑块的位置
        
        # ✅ 保存视口大小（用于滑块计算，防止被layout覆盖）
        self.saved_viewport_size = 0
        
        # ✅ 颜色在render时动态获取，不在初始化时获取
        # 垂直滚动条：宽度固定，高度由布局决定
        # 水平滚动条：高度固定，宽度由布局决定
        self.fixed_size = 12  # 滚动条的固定尺寸（垂直时为宽度，水平时为高度）
        self.min_thumb_size = 20  # 最小滑块大小
        self.hovered = False

    @property
    def orientation(self) -> ScrollDirection:
        return self._orientation

    @orientation.setter
    def orientation(self, value: Union[ScrollDirection, str]):
        self._orientation = self.convert_enum(value, ScrollDirection, ScrollDirection.VERTICAL)

    def get_preferred_size(self) -> tuple:
        """获取首选大小"""
        if self._orientation == ScrollDirection.VERTICAL:
            return (self.fixed_size, 100)
        else:
            return (100, self.fixed_size)

    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局滚动条"""
        if self._orientation == ScrollDirection.VERTICAL:
            width = min(self.fixed_size, constraints.max_width)
            height = constraints.max_height if constraints.max_height != float('inf') else 100
        else:
            width = constraints.max_width if constraints.max_width != float('inf') else 100
            height = min(self.fixed_size, constraints.max_height)
        
        self.width = int(width)
        self.height = int(height)
        
        # 计算滑块位置和大小
        self._update_thumb_rect()
        
        # ✅ 更新滑块子组件的位置和大小
        self.thumb_component.x = self.thumb_rect.x
        self.thumb_component.y = self.thumb_rect.y
        self.thumb_component.width = self.thumb_rect.width
        self.thumb_component.height = self.thumb_rect.height
        
        return (self.width, self.height)
    
    def _update_thumb_rect(self):
        """更新滑块矩形位置"""
        if self.content_size <= 0 or self.max_scroll <= 0:
            # 不需要滚动，隐藏滑块
            self.thumb_rect = Rect(0, 0, 0, 0)
            # ✅ 也更新子组件
            self.thumb_component.width = 0
            self.thumb_component.height = 0
            return
        
        if self._orientation == ScrollDirection.VERTICAL:
            # ✅ 使用保存的视口大小，而不是self.height（可能被layout覆盖）
            track_height = self.saved_viewport_size if self.saved_viewport_size > 0 else self.height
            thumb_height_ratio = self.viewport_size / self.content_size
            thumb_height = max(self.min_thumb_size, int(track_height * thumb_height_ratio))
            
            # 限制滑块高度不超过轨道
            thumb_height = min(thumb_height, track_height)
            
            # 计算滑块位置
            if self.max_scroll > 0:
                scroll_ratio = self.scroll_offset / self.max_scroll
                available_track = track_height - thumb_height
                thumb_y = int(scroll_ratio * available_track)
            else:
                thumb_y = 0
            
            thumb_x = 0
            self.thumb_rect = Rect(thumb_x, thumb_y, self.fixed_size, thumb_height)
        else:
            # 水平滚动条
            # ✅ 使用保存的视口大小，而不是self.width（可能被layout覆盖）
            track_width = self.saved_viewport_size if self.saved_viewport_size > 0 else self.width
            thumb_width_ratio = self.viewport_size / self.content_size
            thumb_width = max(self.min_thumb_size, int(track_width * thumb_width_ratio))
            
            # 限制滑块宽度不超过轨道
            thumb_width = min(thumb_width, track_width)
            
            # 计算滑块位置
            if self.max_scroll > 0:
                scroll_ratio = self.scroll_offset / self.max_scroll
                available_track = track_width - thumb_width
                thumb_x = int(scroll_ratio * available_track)
            else:
                thumb_x = 0
            
            thumb_y = 0
            self.thumb_rect = Rect(thumb_x, thumb_y, thumb_width, self.fixed_size)
        
        # ✅ 更新滑块子组件的位置和大小
        self.thumb_component.x = self.thumb_rect.x
        self.thumb_component.y = self.thumb_rect.y
        self.thumb_component.width = self.thumb_rect.width
        self.thumb_component.height = self.thumb_rect.height
    
    def render(self, context: IGraphicsContext):
        """渲染滚动条"""
        # ✅ 布局由flush_layout_updates()统一管理，在渲染前自动处理
        
        # ✅ 在render时动态获取主题颜色
        # 现代设计：滚动条轨道透明，只在悬停时显示
        track_color = None  # 轨道透明
        thumb_color = DesignTokens.colors.info  # 滑块颜色
        thumb_hover_color = DesignTokens.colors.border_lighter  # 滑块悬停颜色（更深）
        thumb_active_color = DesignTokens.colors.primary  # 滑块激活颜色（主题色）
        
        # ✅ 现代设计：只在悬停或拖拽时绘制轨道背景
        if self.hovered or self.is_dragging:
            track_rect = Rect(self.x, self.y, self.width, self.height)
            if track_color:
                track_rgb = DesignTokens.colors.to_rgb(track_color) if isinstance(track_color, str) else track_color
                context.draw_rectangle(
                    track_rect,
                    fill_color=Color.from_rgb(*track_rgb),
                    border_color=None
                )
        
        # 绘制滑块（如果有内容）
        if self.thumb_rect.width > 0 and self.thumb_rect.height > 0:
            # 确定滑块颜色
            if self.is_dragging:
                thumb_color_hex = thumb_active_color
            elif self.hovered:
                thumb_color_hex = thumb_hover_color
            else:
                thumb_color_hex = thumb_color
            
            thumb_rgb = DesignTokens.colors.to_rgb(thumb_color_hex) if isinstance(thumb_color_hex, str) else thumb_color_hex
            thumb_abs_rect = Rect(
                self.x + self.thumb_rect.x,
                self.y + self.thumb_rect.y,
                self.thumb_rect.width,
                self.thumb_rect.height
            )
            
            # 绘制圆角滑块
            context.draw_rectangle(
                thumb_abs_rect,
                fill_color=Color.from_tuple(thumb_rgb),
                border_color=None,
                radius=6  # 圆角
            )
    
    def handle_event(self, event) -> bool:
        """处理事件
            
        ✅ 现在滑块事件由 ScrollThumb 子组件处理
        ✅ Scrollbar 只处理轨道点击事件
        """
        from ..platform.events import EventType, MouseEventType
            
        # ✅ 检查是否是鼠标事件
        if not isinstance(event, MouseEventType):
            return False
            
        # ✅ 获取鼠标数据（窗口坐标）
        mouse_data = event.get_data()
        if not mouse_data:
            return False
            
        # ✅ 如果正在拖拽，无论鼠标在哪里都要处理事件（鼠标捕获）
        if not self.is_dragging:
            # 使用 hit_test 进行命中检测
            if not self.hit_test(mouse_data.x, mouse_data.y):
                return False
            
        if event.type == EventType.MOUSE_DOWN:
            # 计算相对于Scrollbar的本地坐标
            local_x = mouse_data.x - self._absolute_x
            local_y = mouse_data.y - self._absolute_y
                
            # 检查是否点击在滑块上（如果是，让 ScrollThumb 处理）
            in_thumb = (self.thumb_rect.x <= local_x < self.thumb_rect.x + self.thumb_rect.width and
                       self.thumb_rect.y <= local_y < self.thumb_rect.y + self.thumb_rect.height)
                
            if in_thumb:
                # ✅ 不处理，让 ScrollThumb 子组件处理
                return False
            else:
                # 点击轨道，跳转到该位置
                self._scroll_to_position(local_x, local_y)
                return True
            
        elif event.type == EventType.MOUSE_UP:
            if self.is_dragging:
                self.is_dragging = False
                    
                # ✅ 释放鼠标捕获（通过FocusManager）
                window = self.get_root_window()
                if window:
                    window.focus_manager.release_mouse_capture(self)
                    
                return True
            
        elif event.type == EventType.MOUSE_MOVE:
            if self.is_dragging:
                # ✅ 拖拽滚动 - 使用相对于Scrollbar的坐标
                local_x = mouse_data.x - self._absolute_x
                local_y = mouse_data.y - self._absolute_y
                            
                if self.orientation == 'vertical':
                    track_height = self.height
                    thumb_height = self.thumb_rect.height
                    available_track = track_height - thumb_height
                                
                    if available_track > 0 and self.max_scroll > 0:
                        # 计算滑块应该移动到的位置
                        # 让滑块的中心点对齐鼠标位置
                        thumb_center_y = local_y
                        # 计算滑块顶部应该在的位置
                        thumb_top = max(0, min(available_track, thumb_center_y - thumb_height / 2))
                        # 计算滚动比例
                        scroll_ratio = thumb_top / available_track
                        new_offset = int(scroll_ratio * self.max_scroll)
                        new_offset = max(0, min(new_offset, self.max_scroll))
                                    
                        if self.on_scroll:
                            self.on_scroll(new_offset)
                        
                else:
                    # ✅ 使用保存的视口大小，而不是self.width
                    track_width = self.saved_viewport_size if self.saved_viewport_size > 0 else self.width
                    thumb_width = self.thumb_rect.width
                    available_track = track_width - thumb_width
                                
                    if available_track > 0 and self.max_scroll > 0:
                        # 计算滑块应该移动到的位置
                        thumb_center_x = local_x
                        thumb_left = max(0, min(available_track, thumb_center_x - thumb_width / 2))
                        scroll_ratio = thumb_left / available_track
                        new_offset = int(scroll_ratio * self.max_scroll)
                        new_offset = max(0, min(new_offset, self.max_scroll))
                                    
                        if self.on_scroll:
                            self.on_scroll(new_offset)
                        
                return True
            else:
                # 更新悬停状态
                was_hovered = self.hovered
                self.hovered = self.hit_test(mouse_data.x, mouse_data.y)
                if was_hovered != self.hovered and hasattr(self, 'mark_render_dirty'):
                    self.mark_render_dirty()
                return self.hovered
            
        elif event.type == EventType.MOUSE_LEAVE:
            if self.hovered and hasattr(self, 'mark_render_dirty'):
                self.hovered = False
                self.mark_render_dirty()
            return True
            
        return False
    
    def _scroll_to_position(self, x: int, y: int):
        """滚动到指定位置"""
        if self.orientation == 'vertical':
            track_height = self.height - self.thumb_rect.height
            if track_height > 0:
                scroll_ratio = y / track_height
                new_offset = int(scroll_ratio * self.max_scroll)
                new_offset = max(0, min(new_offset, self.max_scroll))
                if self.on_scroll:
                    self.on_scroll(new_offset)
        else:
            # ✅ 使用保存的视口大小，而不是self.width
            track_width = (self.saved_viewport_size if self.saved_viewport_size > 0 else self.width) - self.thumb_rect.width
            if track_width > 0:
                scroll_ratio = x / track_width
                new_offset = int(scroll_ratio * self.max_scroll)
                new_offset = max(0, min(new_offset, self.max_scroll))
                if self.on_scroll:
                    self.on_scroll(new_offset)
    
    def update_scroll_state(self, scroll_offset: int, max_scroll: int, 
                           viewport_size: int, content_size: int):
        """更新滚动状态"""
        self.scroll_offset = scroll_offset
        self.max_scroll = max_scroll
        self.viewport_size = viewport_size
        self.content_size = content_size
        
        # ✅ 保存视口大小，用于滑块计算
        self.saved_viewport_size = viewport_size
        
        self._update_thumb_rect()
        
        # ✅ 优化：同时标记布局和渲染为脏
        # 因为滑块位置变化需要重新布局子组件
        if hasattr(self, 'mark_layout_dirty'):
            self.request_layout()
        if hasattr(self, 'mark_render_dirty'):
            self.mark_render_dirty()
