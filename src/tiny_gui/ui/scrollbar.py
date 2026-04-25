"""
滚动条组件
提供可视化的滚动条UI
"""

from typing import Optional, Callable
from ..ui.core import Component, BoxConstraints
from ..platform.rendering import IGraphicsContext, Rect, Color, Font
from ..theme import DesignTokens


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
                 orientation: str = 'vertical',
                 scroll_offset: int = 0,
                 max_scroll: int = 0,
                 viewport_size: int = 0,
                 content_size: int = 0,
                 on_scroll: Optional[Callable[[int], None]] = None):
        super().__init__()
        self.orientation = orientation
        self.scroll_offset = scroll_offset
        self.max_scroll = max_scroll
        self.viewport_size = viewport_size
        self.content_size = content_size
        self.on_scroll = on_scroll
        
        # 滚动条状态
        self.thumb_rect = Rect(0, 0, 0, 0)  # 滑块矩形
        self.is_dragging = False
        self.drag_start_offset = 0
        self.drag_start_pos = 0
        self.drag_thumb_start_pos = 0  # ✅ 拖拽开始时滑块的位置
        self.drag_scrollbar_pos = (0, 0)  # ✅ 拖拽开始时Scrollbar的位置(x, y)
        
        # ✅ 保存视口大小（用于滑块计算，防止被layout覆盖）
        self.saved_viewport_size = 0
        
        # ✅ 颜色在render时动态获取，不在初始化时获取
        self.width = 12 if orientation == 'vertical' else 12  # 滚动条宽度
        self.min_thumb_size = 20  # 最小滑块大小
        self.hovered = False
    
    def get_preferred_size(self) -> tuple:
        """获取首选大小"""
        if self.orientation == 'vertical':
            return (self.width, 100)
        else:
            return (100, self.width)
    
    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局滚动条"""
        if self.orientation == 'vertical':
            width = min(self.width, constraints.max_width)
            height = constraints.max_height if constraints.max_height != float('inf') else 100
        else:
            width = constraints.max_width if constraints.max_width != float('inf') else 100
            height = min(self.width, constraints.max_height)
        
        self.width = int(width)
        self.height = int(height)
        
        # 计算滑块位置和大小
        self._update_thumb_rect()
        
        return (self.width, self.height)
    
    def _update_thumb_rect(self):
        """更新滑块矩形位置"""
        if self.content_size <= 0 or self.max_scroll <= 0:
            # 不需要滚动，隐藏滑块
            self.thumb_rect = Rect(0, 0, 0, 0)
            return
        
        if self.orientation == 'vertical':
            # 垂直滚动条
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
            self.thumb_rect = Rect(thumb_x, thumb_y, self.width, thumb_height)
        else:
            # 水平滚动条
            track_width = self.width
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
            self.thumb_rect = Rect(thumb_x, thumb_y, thumb_width, self.height)
    
    def render(self, context: IGraphicsContext):
        """渲染滚动条"""
        self.update_layout()
        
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
        
        注意：event.mouse.x/y 是相对于父容器（如ListView）的坐标，需要转换为相对于Scrollbar的坐标
        """
        from ..platform.events import EventType, MouseEventType
        
        # ✅ 检查是否是鼠标事件
        if not isinstance(event, MouseEventType):
            return False
        
        # ✅ 获取鼠标数据
        mouse_data = event.get_data()
        if not mouse_data:
            return False
        
        # ✅ 判断是否需要转换坐标
        # 根据event.target判断是否已经转换过坐标
        if hasattr(event, 'target') and event.target == self:
            # WindowManager已经转换过坐标，直接使用
            mouse_x = mouse_data.x
            mouse_y = mouse_data.y
            scrollbar_x, scrollbar_y = self.x, self.y  # 仅用于调试输出
        else:
            # 父组件转发的，需要转换为相对于Scrollbar的坐标
            # ✅ 如果正在拖拽，使用拖拽开始时的Scrollbar位置（防止layout改变位置）
            if self.is_dragging:
                scrollbar_x, scrollbar_y = self.drag_scrollbar_pos
            else:
                scrollbar_x, scrollbar_y = self.x, self.y
            
            mouse_x = mouse_data.x - scrollbar_x
            mouse_y = mouse_data.y - scrollbar_y
        
        # ✅ 检查是否在滚动条范围内（使用逻辑坐标）
        in_track = (0 <= mouse_x < self.width and
                   0 <= mouse_y < self.height)
        
        # ✅ 调试输出：只在MOUSE_DOWN和MOUSE_MOVE(拖拽时)输出
        if event.type.name in ['MOUSE_DOWN', 'MOUSE_UP'] or (event.type.name == 'MOUSE_MOVE' and self.is_dragging):
            target_type = type(event.target).__name__ if hasattr(event, 'target') and event.target else 'None'
            print(f"[SCROLLBAR] {event.type.name}: mouse_data=({mouse_data.x},{mouse_data.y}), scrollbar_pos=({scrollbar_x},{scrollbar_y}), relative=({mouse_x},{mouse_y}), size=({self.width}x{self.height}), in_track={in_track}, is_dragging={self.is_dragging}, target={target_type}")
        
        if not in_track and not self.is_dragging:
            return False
        
        if event.type == EventType.MOUSE_DOWN:
            # 检查是否点击在滑块上（使用相对坐标）
            thumb_abs_x = self.thumb_rect.x
            thumb_abs_y = self.thumb_rect.y
            
            in_thumb = (thumb_abs_x <= mouse_x < thumb_abs_x + self.thumb_rect.width and
                       thumb_abs_y <= mouse_y < thumb_abs_y + self.thumb_rect.height)
            
            if in_thumb:
                self.is_dragging = True
                
                # ✅ 请求鼠标捕获（通过FocusManager）
                window = self.get_root_window()
                if window:
                    window.focus_manager.request_mouse_capture(self)
                
                self.drag_start_offset = self.scroll_offset
                # ✅ 记录拖拽开始时Scrollbar的位置，后续使用这个固定位置计算坐标
                self.drag_scrollbar_pos = (self.x, self.y)
                
                if self.orientation == 'vertical':
                    self.drag_start_pos = mouse_y
                    self.drag_thumb_start_pos = self.thumb_rect.y  # ✅ 记录滑块起始位置
                    self._prev_mouse_y = mouse_y  # ✅ 用于增量计算
                else:
                    self.drag_start_pos = mouse_x
                    self.drag_thumb_start_pos = self.thumb_rect.x  # ✅ 记录滑块起始位置
                    self._prev_mouse_x = mouse_x  # ✅ 用于增量计算
                return True
            else:
                # 点击轨道，跳转到该位置（使用相对坐标）
                self._scroll_to_position(mouse_x, mouse_y)
                return True
        
        elif event.type == EventType.MOUSE_UP:
            if self.is_dragging:
                self.is_dragging = False
                
                # ✅ 释放鼠标捕获（通过FocusManager）
                window = self.get_root_window()
                if window:
                    window.focus_manager.release_mouse_capture(self)
                
                # ✅ 清理增量计算变量
                if hasattr(self, '_prev_mouse_y'):
                    del self._prev_mouse_y
                if hasattr(self, '_prev_mouse_x'):
                    del self._prev_mouse_x
                return True
        
        elif event.type == EventType.MOUSE_MOVE:
            if self.is_dragging:
                # ✅ 拖拽滚动 - 增量式计算（mouse_data现在是窗口坐标，不会跳变）
                if self.orientation == 'vertical':
                    if not hasattr(self, '_prev_mouse_y'):
                        self._prev_mouse_y = mouse_y
                        return True
                    
                    mouse_delta = mouse_y - self._prev_mouse_y
                    self._prev_mouse_y = mouse_y
                    
                    if mouse_delta == 0:
                        return True
                    
                    track_height = self.height
                    thumb_height = self.thumb_rect.height
                    available_track = track_height - thumb_height
                    
                    if available_track > 0 and self.max_scroll > 0:
                        scroll_delta = int(mouse_delta * self.max_scroll / available_track)
                        new_offset = self.scroll_offset + scroll_delta
                        new_offset = max(0, min(new_offset, self.max_scroll))
                        if self.on_scroll:
                            self.on_scroll(new_offset)
                    
                else:
                    if not hasattr(self, '_prev_mouse_x'):
                        self._prev_mouse_x = mouse_x
                        return True
                    
                    mouse_delta = mouse_x - self._prev_mouse_x
                    self._prev_mouse_x = mouse_x
                    
                    if mouse_delta == 0:
                        return True
                    
                    track_width = self.width
                    thumb_width = self.thumb_rect.width
                    available_track = track_width - thumb_width
                    
                    if available_track > 0 and self.max_scroll > 0:
                        scroll_delta = int(mouse_delta * self.max_scroll / available_track)
                        new_offset = self.scroll_offset + scroll_delta
                        new_offset = max(0, min(new_offset, self.max_scroll))
                        if self.on_scroll:
                            self.on_scroll(new_offset)
                    
                return True
            else:
                # 更新悬停状态
                was_hovered = self.hovered
                self.hovered = in_track
                if was_hovered != self.hovered and hasattr(self, 'mark_render_dirty'):
                    self.mark_render_dirty()
                return in_track
        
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
            track_width = self.width - self.thumb_rect.width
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
        
        # ✅ 只在组件已添加到树中时才标记脏
        if hasattr(self, '_render_dirty') and hasattr(self, 'mark_render_dirty'):
            self.mark_render_dirty()
