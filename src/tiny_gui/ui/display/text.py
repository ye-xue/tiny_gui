"""
Text 组件
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ...core.reactive_enhanced import Signal, Computed, ReactiveValue
from ...core.focus_manager import focus_manager


class Text(Component):
    """文本组件 - 支持选择复制"""
    
    def __init__(
        self, 
        text: Union[str, ReactiveValue] = "", 
        type: str = "default", 
        font_size: int = None,  # ✅ 默认为None，使用主题配置
        bold: bool = False, 
        max_width: Optional[int] = None, 
        selectable: bool = True,
        # 基类参数
        renderer=None,
        padding: int = None,     # ✅ 默认为None，使用主题配置
        spacing: int = None      # ✅ 默认为None，使用主题配置
    ):
        # ✅ 使用设计令牌或自定义参数
        actual_font_size = font_size if font_size is not None else DesignTokens.typography.FONT_SIZE_BASE
        actual_padding = padding if padding is not None else DesignTokens.spacing.SPACING_2
        actual_spacing = spacing if spacing is not None else DesignTokens.spacing.SPACING_2
        
        super().__init__(renderer=renderer, padding=actual_padding, spacing=actual_spacing)
        self.text = text
        self.text_type = type
        self.font_size = actual_font_size
        self.bold = bold
        self.max_width = max_width
        self.selectable = selectable  # 是否可选择
        self._measured_size = None  # 缓存测量的文本大小
        
        # 选择相关
        self.selection_start = -1
        self.selection_end = -1
        self._is_dragging = False
        self._drag_start_pos = 0
        
        # 注册鼠标事件
        if self.selectable:
            self.on(EventType.MOUSE_DOWN, lambda e: self._handle_mouse_down(e))
            self.on(EventType.MOUSE_MOVE, lambda e: self._handle_mouse_move(e))
            self.on(EventType.MOUSE_UP, lambda e: self._handle_mouse_up(e))
        
        # 注册到焦点管理器
        focus_manager.register(self)
        
        # 如果是响应式文本，订阅变化（支持Signal和Computed）
        if isinstance(text, ReactiveValue):
            def on_text_change(v):
                self.mark_layout_dirty()  # 标记布局需要重新计算
                self._trigger_repaint()  # 触发重绘
            self.subscribe_reactive(text, on_text_change)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """重写布局方法，使用精确测量而不是估算"""
        # 获取文本值（支持普通字符串、Signal、Computed）
        if isinstance(self.text, ReactiveValue):
            text_str = str(self.text.value)
        else:
            text_str = str(self.text)
        
        # ✅ 使用精确测量（缓存结果）
        measured_width, measured_height = self.measure_with_context(text_str)
        
        # 根据约束调整尺寸（优先使用测量值）
        # 如果约束限制了宽度，使用约束的宽度；否则使用测量值
        final_width = min(measured_width, constraints.max_width) if constraints.max_width != float('inf') else measured_width
        final_height = measured_height  # 高度始终使用测量值
        
        # ✅ 确保不超过约束
        if constraints.min_width != float('inf'):
            final_width = max(final_width, constraints.min_width)
        if constraints.max_width != float('inf'):
            final_width = min(final_width, constraints.max_width)
        
        self.width = final_width
        self.height = final_height
        
        # 如果已经精确测量过，标记布局完成
        self._layout_done = True
        return self.width, self.height
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """文本首选大小（优先使用精确测量值）"""
        # 如果已经测量过，始终返回缓存值（保证稳定性）
        if self._measured_size:
            return self._measured_size
        
        text_str = str(self.text.value) if isinstance(self.text, ReactiveValue) else str(self.text)
        
        # ✅ 改进的宽度估算：区分中英文字符，确保不会截断
        # 中文字符宽度约为英文字符的1.5-2倍
        chinese_chars = sum(1 for c in text_str if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text_str) - chinese_chars
        # 使用更保守的估算：中文20px，英文10px，加上充足的padding
        estimated_width = chinese_chars * 20 + other_chars * 10 + 30
        width = max(60, estimated_width)
        height = self.font_size + 16
        return (width, height)
    
    def measure_with_context(self, context: 'IGraphicsContext') -> Tuple[int, int]:
        """
        使用图形上下文精确测量文本大小
        
        Args:
            context: 图形上下文
        
        Returns:
            (宽度, 高度) 包含内边距
        """
        if self._measured_size:
            return self._measured_size
        
        if not hasattr(context, 'measure_text'):
            return self.get_preferred_size()
        
        text_str = str(self.text.value) if isinstance(self.text, ReactiveValue) else str(self.text)
        
        # ✅ 字体大小使用逻辑像素，渲染层会自动缩放
        font = Font(size=self.font_size, weight=700 if self.bold else 400)
        
        # 精确测量（渲染层会返回逻辑像素）
        measured_width, measured_height = context.measure_text(text_str, font)
        
        # ✅ 添加内边距（逻辑像素）
        padding_x = 10
        padding_y = 4
        new_width = measured_width + padding_x * 2
        new_height = measured_height + padding_y * 2
        
        print(f"[MEASURE] text='{text_str[:30]}...', text_only=({measured_width:.2f}, {measured_height:.2f}), with_padding=({new_width:.2f}, {new_height:.2f})")
        
        self._measured_size = (new_width, new_height)
        return self._measured_size
    
    def _get_text(self) -> str:
        """获取实际文本字符串"""
        return str(self.text.value) if isinstance(self.text, ReactiveValue) else str(self.text)
    
    def has_selection(self) -> bool:
        """是否有选中文本"""
        return self.selection_start != -1 and self.selection_end != -1
    
    def _get_cursor_pos_from_x(self, x: int) -> int:
        """根据 x 坐标计算光标位置"""
        dpi_scale = self.get_dpi_scale()
        text_str = self._get_text()
        
        # 如果没有文本，返回 0
        if not text_str:
            return 0
        
        # ✅ x 已经是逻辑像素，不需要缩放
        padding_left = 10
        click_offset = x - padding_left
        
        # 如果点击位置在文本开始之前
        if click_offset <= 0:
            return 0
        
        # 获取父窗口和渲染器
        parent = self.parent
        while parent and not hasattr(parent, 'hwnd'):
            parent = parent.parent
        
        if parent and hasattr(parent, 'hwnd') and hasattr(parent, 'renderer'):
            renderer = parent.renderer
            hwnd = parent.hwnd
            
            # 创建测量 context
            context = renderer.create_measure_context(hwnd)
            try:
                font = Font(size=self.font_size, weight=700 if self.bold else 400)
                widths = context.measure_text_cumulative(text_str, font)
                
                # 遍历每个字符位置，找到点击位置落在哪个字符内部
                for i in range(len(text_str)):
                    char_start = widths[i]
                    char_end = widths[i + 1]
                    char_mid = (char_start + char_end) / 2
                    
                    if click_offset < char_start:
                        return i
                    
                    if click_offset <= char_end:
                        if click_offset < char_mid:
                            return i
                        else:
                            return i + 1
                
                # 点击位置在所有字符之后
                return len(text_str)
            finally:
                renderer.release_measure_context(hwnd, context)
        
        # ✅ 降级方案：使用固定宽度估算（逻辑像素）
        char_width = 10
        pos = max(0, min(len(text_str), click_offset // char_width))
        return pos
    
    def _handle_mouse_down(self, event):
        """处理鼠标按下 - 开始选择"""
        if not self.selectable or not hasattr(event, 'mouse') or not event.mouse:
            return
        
        # ✅ event.mouse.x/y 已经是相对于 Text 的坐标（由 WindowManager 转换）
        rel_x = event.mouse.x
        rel_y = event.mouse.y
        
        if self.contains_point(rel_x, rel_y):
            # 检查按钮类型
            button = event.mouse.button if hasattr(event.mouse, 'button') else "left"
            
            if button == "right":
                # 右键点击：如果有选择，复制到剪贴板
                if self.has_selection():
                    self._copy_to_clipboard()
            else:
                # 左键点击：开始拖拽选择
                new_pos = self._get_cursor_pos_from_x(rel_x)
                self._is_dragging = True
                self._drag_start_pos = new_pos
                self.selection_start = new_pos
                self.selection_end = new_pos
                self._trigger_repaint()
                
                # ✅ 请求焦点，自动清除其他组件的焦点
                focus_manager.request_focus(self)
                
                # ✅ 停止事件传播，防止触发父容器的滚动
                event.stop_propagation()
    
    def _handle_mouse_move(self, event):
        """处理鼠标移动 - 拖拽选择"""
        if not self._is_dragging or not self.selectable:
            return
        
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ event.mouse.x/y 已经是相对于 Text 的坐标（由 WindowManager 转换）
            rel_x = event.mouse.x
            
            # 计算当前光标位置
            current_pos = self._get_cursor_pos_from_x(rel_x)
            
            # 更新选择范围
            if current_pos != self._drag_start_pos:
                self.selection_start = min(self._drag_start_pos, current_pos)
                self.selection_end = max(self._drag_start_pos, current_pos)
            else:
                # 如果回到起点，清除选择
                self.selection_start = -1
                self.selection_end = -1
            
            self._trigger_repaint()
            
            # ✅ 停止事件传播，防止触发父容器的滚动
            event.stop_propagation()
    
    def _handle_mouse_up(self, event):
        """处理鼠标释放 - 结束选择"""
        was_dragging = self._is_dragging
        self._is_dragging = False
        
        # ✅ 如果之前在拖拽，停止事件传播
        if was_dragging:
            event.stop_propagation()
    
    def on_focus(self):
        """获得焦点时的回调"""
        # Text 获得焦点时不需要特殊处理，保持选择状态
        pass
    
    def on_blur(self):
        """失去焦点时的回调 - 清除选择状态"""
        # 当失去焦点时，清除文本选择
        if self.has_selection():
            self.selection_start = -1
            self.selection_end = -1
            self._trigger_repaint()
    
    def _copy_to_clipboard(self):
        """复制选中文本到剪贴板"""
        if not self.has_selection():
            return
        
        # 获取选中的文本
        text_str = self._get_text()
        start = min(self.selection_start, self.selection_end)
        end = max(self.selection_start, self.selection_end)
        selected_text = text_str[start:end]
        
        if selected_text:
            # 获取窗口管理器
            parent = self.parent
            while parent and not hasattr(parent, 'wm'):
                parent = parent.parent
            
            if parent and hasattr(parent, 'wm'):
                result = parent.wm.set_clipboard_text(selected_text)
                if result:
                    print(f"[TEXT] Copied '{selected_text}' to clipboard")
                else:
                    print(f"[TEXT] Failed to copy to clipboard")
    
    def render(self, context: IGraphicsContext):
        """渲染文本（支持选择高亮）- 绘制参数由渲染层自动缩放"""
        # 获取文本值（支持普通字符串、Signal、Computed）
        if isinstance(self.text, ReactiveValue):
            text_str = str(self.text.value)
        else:
            text_str = str(self.text)
        
        # ✅ 根据 type 参数获取对应的颜色
        # 使用映射字典，将文本类型映射到对应的颜色属性
        color_map = {
            'default': DesignTokens.colors.text_regular,
            'primary': DesignTokens.colors.primary,
            'success': DesignTokens.colors.success,
            'warning': DesignTokens.colors.warning,
            'danger': DesignTokens.colors.danger,
            'info': DesignTokens.colors.info,
        }
        color_hex = color_map.get(self.text_type, DesignTokens.colors.text_regular)
        
        rect = Rect(self.x, self.y, self.width, self.height)
        
        print(f"[RENDER] text='{text_str[:30]}...', rect=({rect.x:.1f}, {rect.y:.1f}, {rect.width:.2f}, {rect.height:.2f})")
        
        # ✅ 直接使用逻辑像素，渲染层自动缩放
        font = Font(size=self.font_size, weight=700 if self.bold else 400)
        color_rgb = DesignTokens.colors.to_rgb(color_hex)
        color_obj = Color.from_tuple(color_rgb)
        
        # 如果有选择，先绘制选中区域的背景
        if self.has_selection() and self.selectable:
            start = min(self.selection_start, self.selection_end)
            end = max(self.selection_start, self.selection_end)
            
            # 计算选中区域的矩形
            sel_start_text = text_str[:start]
            sel_text = text_str[start:end]
            
            if hasattr(context, 'measure_text'):
                sel_start_width, _ = context.measure_text(sel_start_text, font)
                sel_width, _ = context.measure_text(sel_text, font)
            else:
                # 降级：使用固定宽度
                char_width = 10
                sel_start_width = start * char_width
                sel_width = (end - start) * char_width
            
            # ✅ 绘制选中背景 - 不使用固定padding，直接使用测量的文本宽度
            # text从self.x开始绘制（DrawText会自动左对齐）
            sel_rect = Rect(
                self.x + sel_start_width,   # 从测量到的文本位置开始
                self.y,                      # 垂直方向与text相同
                sel_width,                   # 使用测量的文本宽度
                self.height                  # 高度与组件相同
            )
            # 使用主题选区颜色（浅蓝色）
            sel_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.primary))
            # 降低透明度：创建半透明版本
            sel_color = Color(sel_color.r, sel_color.g, sel_color.b, 80)  # RGBA with alpha=80
            context.draw_rectangle(sel_rect, fill_color=sel_color)
        
        # 绘制文本
        context.draw_text(
            text_str,
            rect,
            font,
            color_obj
        )

