"""
Text 组件
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from enum import Enum
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens, ComponentSize, ComponentType


class Text(Component):
    """文本组件 - 支持选择复制"""
    
    # ✅ 显式声明响应式属性（Explicit is better than implicit）
    _reactive_props = {
        'text',
        'type', 
        'size',
        'font_size',
        'bold',
        'max_width',
        'wrap',
    }
    
    def __init__(
        self, 
        text: str = "", 
        # ✅ 文本类型（使用设计令牌）
        type: Union[ComponentType, str] = ComponentType.DEFAULT,  # default, primary, success, warning, danger, info
        # ✅ 文本尺寸（使用设计令牌）
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,  # small, default, large
        # ✅ 所有主题参数都可以自定义（优先级高于size）
        font_size: int = None,
        bold: bool = False, 
        max_width: Optional[int] = None,  # 最大宽度，用于控制换行
        wrap: bool = True,  # ✅ 是否启用自动换行
        selectable: bool = True,
        # 基类参数
        renderer=None,
        padding: int = None,     # ✅ 默认为None，使用主题配置
        spacing: int = None      # ✅ 默认为None，使用主题配置
    ):
        # ✅ 使用通用工具方法转换 Enum
        self.type = self.convert_enum(type, ComponentType, ComponentType.DEFAULT)
        self.size = self.convert_enum(size, ComponentSize, ComponentSize.DEFAULT)
        
        # ✅ 根据size参数设置默认值（可被自定义参数覆盖）
        size_config = {
            ComponentSize.SMALL: {
                'font_size': DesignTokens.typography.FONT_SIZE_SM,
            },
            ComponentSize.DEFAULT: {
                'font_size': DesignTokens.typography.FONT_SIZE_BASE,
            },
            ComponentSize.LARGE: {
                'font_size': DesignTokens.typography.FONT_SIZE_MD,
            }
        }
        
        # ✅ 使用通用工具方法获取配置
        config = self.get_size_config(self.size, size_config)
        
        # ✅ 使用设计令牌或自定义参数，自定义参数优先级更高
        actual_font_size = font_size if font_size is not None else config['font_size']
        actual_padding = padding if padding is not None else DesignTokens.spacing.SPACING_2
        actual_spacing = spacing if spacing is not None else DesignTokens.spacing.SPACING_2
        
        super().__init__(renderer=renderer, padding=actual_padding, spacing=actual_spacing)
        
        # ✅ 直接赋值
        self.text = text
        self.font_size = actual_font_size
        self.bold = bold
        self.max_width = max_width
        self.wrap = wrap
        self.selectable = selectable
        
        # ✅ 计算属性（根据 type/size 计算得出，不直接响应式更新）
        self._computed_font_size = actual_font_size
        self._computed_padding = actual_padding
        self._computed_spacing = actual_spacing
        
        # ✅ 标记是否有自定义 font_size
        self._custom_font_size = font_size
        
        # 缓存（初始化时直接设置，不需要通过 set_prop）
        self._measured_size = None  # 缓存测量的文本大小
        self._lines = []  # ✅ 缓存分行后的文本行
        
        # 选择相关
        self.selection_start = -1
        self.selection_end = -1
        self._is_dragging = False
        self._drag_start_pos = 0
        
        # ✅ 双击/三击检测
        self._last_click_time = 0
        self._last_click_pos = -1
        self._click_count = 0
        
        # 注册鼠标事件
        if self.selectable:
            self.on(EventType.MOUSE_DOWN, lambda e: self._handle_mouse_down(e))
            self.on(EventType.MOUSE_MOVE, lambda e: self._handle_mouse_move(e))
            self.on(EventType.MOUSE_UP, lambda e: self._handle_mouse_up(e))
            # ✅ 注册键盘事件，支持 Ctrl+C 复制
            self.on(EventType.KEY_DOWN, lambda e: self._handle_key_down(e))
        
        # 注册到焦点管理器
        window = self.get_root_window()
        if window:
            window.focus_manager.register(self)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """重写布局方法，使用精确测量而不是估算"""
        # 获取文本值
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
        return (self.width, self.height)
    
    def get_preferred_size(self) -> Tuple[float, float]:
        """文本首选大小（优先使用精确测量值）"""
        # 如果已经测量过，始终返回缓存值（保证稳定性）
        if self._measured_size:
            return self._measured_size
        
        text_str = str(self.text)
        
        # ✅ 改进的宽度估算：区分中英文字符，确保不会截断
        # 中文字符宽度约为英文字符的1.5-2倍
        chinese_chars = sum(1 for c in text_str if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text_str) - chinese_chars
        # 使用更保守的估算：中文20px，英文10px，加上充足的padding
        estimated_width = chinese_chars * 20 + other_chars * 10 + 30
        width = max(60, estimated_width)
        height = self.font_size + 16
        return (float(width), float(height))
    
    def _wrap_text(self, text_str: str, context: 'IGraphicsContext', max_width: float) -> list:
        """
        将文本按最大宽度分行（支持手动换行符）
        
        Args:
            text_str: 原始文本
            context: 图形上下文
            max_width: 最大宽度（逻辑像素）
        
        Returns:
            分行后的文本列表
        """
        if not self.wrap or not hasattr(context, 'measure_text'):
            return [text_str]
        
        font = Font(size=self.font_size, weight=700 if self.bold else 400)
        all_lines = []
        
        # ✅ 首先按换行符分割成段落
        paragraphs = text_str.split('\n')
        
        for paragraph in paragraphs:
            # 对每个段落进行自动换行处理
            if not paragraph:
                # 空行（连续的\n）
                all_lines.append("")
                continue
            
            lines = []
            current_line = ""
            
            # 按空格、标点符号等自然断点分割
            # 首先尝试按空格分割（英文），如果没有空格则按字符分割（中文）
            words = paragraph.split(' ') if ' ' in paragraph else list(paragraph)
            
            for word in words:
                # 测试当前行加上这个词的宽度
                test_line = current_line + (' ' if current_line and ' ' in paragraph else '') + word
                test_width, _ = context.measure_text(test_line, font)
                
                if test_width <= max_width:
                    # 可以放入当前行
                    current_line = test_line
                else:
                    # 需要换行
                    if current_line:
                        lines.append(current_line)
                    
                    # 如果单个词就超过最大宽度，强制截断
                    word_width, _ = context.measure_text(word, font)
                    if word_width > max_width and len(word) > 1:
                        # 逐字符分割长词
                        char_line = ""
                        for char in word:
                            test_char_line = char_line + char
                            char_width, _ = context.measure_text(test_char_line, font)
                            if char_width <= max_width:
                                char_line = test_char_line
                            else:
                                if char_line:
                                    lines.append(char_line)
                                char_line = char
                        current_line = char_line
                    else:
                        current_line = word
            
            # 添加段落的最后一行
            if current_line:
                lines.append(current_line)
            
            # 将当前段落的所有行添加到总列表中
            all_lines.extend(lines)
        
        return all_lines if all_lines else [text_str]
    
    def measure_with_context(self, context: 'IGraphicsContext') -> Tuple[float, float]:
        """
        使用图形上下文精确测量文本大小（支持多行）
        
        Args:
            context: 图形上下文
        
        Returns:
            (宽度, 高度) 包含内边距（浮点数）
        """
        if self._measured_size:
            return self._measured_size
        
        if not hasattr(context, 'measure_text'):
            return self.get_preferred_size()
        
        text_str = str(self.text)
        
        # ✅ 字体大小使用逻辑像素，渲染层会自动缩放
        font = Font(size=self.font_size, weight=700 if self.bold else 400)
        
        # ✅ 计算最大可用宽度
        padding_x = 10
        padding_y = 4
        
        if self.max_width is not None:
            max_content_width = self.max_width - padding_x * 2
        elif self.width > 0:
            max_content_width = self.width - padding_x * 2
        else:
            max_content_width = float('inf')
        
        # ✅ 如果需要换行且有宽度限制，进行分行处理
        if self.wrap and max_content_width != float('inf'):
            self._lines = self._wrap_text(text_str, context, max_content_width)
            
            # 测量每一行的宽度，取最大值
            max_line_width = 0
            line_height = 0
            for line in self._lines:
                if line:  # 非空行
                    line_width, h = context.measure_text(line, font)
                    max_line_width = max(max_line_width, line_width)
                    line_height = h
                else:  # 空行，使用默认行高
                    line_height = self.font_size + 8
            
            # 总高度 = 所有行高度之和 + 上下padding
            total_width = max_line_width + padding_x * 2
            total_height = sum(
                (context.measure_text(line, font)[1] if line else self.font_size + 8)
                for line in self._lines
            ) + padding_y * 2
            
            print(f"[MEASURE WRAP] lines={len(self._lines)}, max_width={max_line_width:.2f}, total=({total_width:.2f}, {total_height:.2f})")
        else:
            # 不换行或无宽度限制，单行显示
            self._lines = [text_str]
            measured_width, measured_height = context.measure_text(text_str, font)
            total_width = measured_width + padding_x * 2
            total_height = measured_height + padding_y * 2
            print(f"[MEASURE] text='{text_str[:30]}...', text_only=({measured_width:.2f}, {measured_height:.2f}), with_padding=({total_width:.2f}, {total_height:.2f})")
        
        self._measured_size = (total_width, total_height)
        return self._measured_size
    
    def on_property_update(self, prop_name: str, old_value: Any, new_value: Any):
        """
        Text 组件属性更新时的特殊处理
        
        当 text、type、size 等属性更新时，需要重新计算相关属性。
        """
        # ✅ 处理 type 变化
        if prop_name == 'type':
            # type 变化主要影响颜色，在渲染时动态获取，不需要重新计算
            pass
        
        # ✅ 处理 size 变化
        elif prop_name == 'size':
            # 根据新的 size 重新计算 font_size、padding、spacing
            size_config = {
                ComponentSize.SMALL: {
                    'font_size': DesignTokens.typography.FONT_SIZE_SM,
                    'padding': DesignTokens.spacing.SPACING_2,
                    'spacing': DesignTokens.spacing.SPACING_2,
                },
                ComponentSize.DEFAULT: {
                    'font_size': DesignTokens.typography.FONT_SIZE_BASE,
                    'padding': DesignTokens.spacing.SPACING_2,
                    'spacing': DesignTokens.spacing.SPACING_2,
                },
                ComponentSize.LARGE: {
                    'font_size': DesignTokens.typography.FONT_SIZE_MD,
                    'padding': DesignTokens.spacing.SPACING_2,
                    'spacing': DesignTokens.spacing.SPACING_2,
                }
            }
            
            config = self.get_size_config(new_value, size_config)
            
            # 更新计算属性
            self._computed_font_size = config['font_size']
            self._computed_padding = config['padding']
            self._computed_spacing = config['spacing']
            
            # 如果没有显式设置 font_size，使用计算值
            if not hasattr(self, '_custom_font_size') or self._custom_font_size is None:
                self.font_size = self._computed_font_size
            
            # 更新 padding 和 spacing
            self.padding = self._computed_padding
            self.spacing = self._computed_spacing
        
        # ✅ 处理 font_size 变化（标记为自定义）
        elif prop_name == 'font_size':
            self._custom_font_size = new_value
        
        # 调用父类的默认实现（清除缓存、标记布局脏、触发重绘）
        super().on_property_update(prop_name, old_value, new_value)
    
    def _get_text(self) -> str:
        """获取实际文本字符串"""
        return str(self.text)
    
    def has_selection(self) -> bool:
        """是否有选中文本"""
        return self.selection_start != -1 and self.selection_end != -1
    
    def _get_cursor_pos_from_xy(self, x: float, y: float) -> int:
        """
        根据 x, y 坐标计算光标位置（支持多行）
        
        Args:
            x: X坐标（相对于组件）
            y: Y坐标（相对于组件）
        
        Returns:
            光标位置（字符索引）
        """
        text_str = self._get_text()
        
        # 如果没有文本，返回 0
        if not text_str or not self._lines:
            return 0
        
        padding_x = 10
        padding_y = 4
        
        # ✅ 获取父窗口和渲染器
        parent = self.parent
        while parent and not hasattr(parent, 'hwnd'):
            parent = parent.parent
        
        if not (parent and hasattr(parent, 'hwnd') and hasattr(parent, 'renderer')):
            # 降级方案：使用固定宽度估算
            char_width = 10
            line_height = self.font_size + 8
            line_idx = max(0, min(len(self._lines) - 1, int((y - padding_y) / line_height)))
            click_offset = x - padding_x
            pos_in_line = max(0, min(len(self._lines[line_idx]), click_offset // char_width))
            
            # 计算全局字符索引
            global_pos = sum(len(line) for line in self._lines[:line_idx]) + pos_in_line
            return global_pos
        
        renderer = parent.renderer
        hwnd = parent.hwnd
        
        # 创建测量 context
        context = renderer.create_measure_context(hwnd)
        try:
            font = Font(size=self.font_size, weight=700 if self.bold else 400)
            
            # 确定点击的是哪一行
            line_height = 0
            current_y = padding_y
            clicked_line_idx = 0
            
            for i, line in enumerate(self._lines):
                if line:  # 非空行
                    _, h = context.measure_text(line, font)
                    line_height = h
                else:  # 空行，使用默认行高
                    line_height = self.font_size + 8
                
                if current_y <= y < current_y + line_height:
                    clicked_line_idx = i
                    break
                current_y += line_height
            else:
                # 如果 y 超出所有行，使用最后一行
                clicked_line_idx = len(self._lines) - 1
            
            # 在选中的行中确定字符位置
            clicked_line = self._lines[clicked_line_idx]
            click_offset = x - padding_x
            
            # 如果点击位置在文本开始之前
            if click_offset <= 0:
                # 返回该行的第一个字符的全局索引
                return sum(len(line) for line in self._lines[:clicked_line_idx])
            
            widths = context.measure_text_cumulative(clicked_line, font)
            
            # 遍历每个字符位置，找到点击位置落在哪个字符内部
            for i in range(len(clicked_line)):
                char_start = widths[i]
                char_end = widths[i + 1]
                char_mid = (char_start + char_end) / 2
                
                if click_offset < char_start:
                    # 返回该字符的全局索引
                    return sum(len(line) for line in self._lines[:clicked_line_idx]) + i
                
                if click_offset <= char_end:
                    if click_offset < char_mid:
                        return sum(len(line) for line in self._lines[:clicked_line_idx]) + i
                    else:
                        return sum(len(line) for line in self._lines[:clicked_line_idx]) + i + 1
            
            # 点击位置在该行所有字符之后
            return sum(len(line) for line in self._lines[:clicked_line_idx + 1])
        finally:
            renderer.release_measure_context(hwnd, context)
    
    def _handle_mouse_down(self, event):
        """处理鼠标按下 - 开始选择（支持单击、双击、三击）"""
        if not self.selectable or not hasattr(event, 'mouse') or not event.mouse:
            return
        
        # ✅ 使用 hit_test 进行命中测试（使用窗口坐标）
        if self.hit_test(event.mouse.x, event.mouse.y):
            # 计算相对于 Text 的坐标（用于后续的文本选择）
            rel_x = event.mouse.x - self._absolute_x
            rel_y = event.mouse.y - self._absolute_y
            # 检查按钮类型
            button = event.mouse.button if hasattr(event.mouse, 'button') else "left"
            
            if button == "right":
                # 右键点击：如果有选择，复制到剪贴板
                if self.has_selection():
                    self._copy_to_clipboard()
            else:
                # 左键点击：检测单击/双击/三击
                import time
                current_time = time.time()
                
                # 计算点击位置的字符索引（支持多行）
                new_pos = self._get_cursor_pos_from_xy(rel_x, rel_y)
                
                # ✅ 检测双击/三击（500ms内点击同一位置）
                is_double_click = (current_time - self._last_click_time < 0.5 and 
                                  new_pos == self._last_click_pos)
                
                if is_double_click:
                    self._click_count += 1
                else:
                    self._click_count = 1
                
                if self._click_count >= 3:
                    # 三击：全选
                    self._select_all()
                    focus_manager.request_focus(self)
                    self._click_count = 0  # 重置计数
                elif self._click_count == 2:
                    # 双击：选中单词或行
                    self._select_word_at(new_pos)
                    focus_manager.request_focus(self)
                else:
                    # 单击：开始拖拽选择（支持多行）
                    self._is_dragging = True
                    self._drag_start_pos = new_pos
                    self.selection_start = new_pos
                    self.selection_end = new_pos
                    self._trigger_repaint()
                    
                    # ✅ 请求焦点，自动清除其他组件的焦点
                    window = self.get_root_window()
                    if window:
                        window.focus_manager.request_focus(self)
                    
                    # ✅ 请求鼠标捕获，确保即使鼠标移出Text也能继续选择
                    if window:
                        window.focus_manager.request_mouse_capture(self)
                
                # 更新双击检测状态
                self._last_click_time = current_time
                self._last_click_pos = new_pos
                
                # ✅ 停止事件传播，防止触发父容器的滚动
                event.stop_propagation()
    
    def _handle_mouse_move(self, event):
        """处理鼠标移动 - 拖拽选择（支持多行）"""
        if not self._is_dragging or not self.selectable:
            return
        
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ 检查是否有鼠标捕获，如果有则需要手动转换坐标
            window = self.get_root_window()
            is_mouse_captured = False
            if window:
                is_mouse_captured = window.focus_manager.has_mouse_capture(self)
            
            if is_mouse_captured:
                # 当捕获鼠标时，event.mouse.x/y 是窗口坐标，需要转换为相对于组件的坐标
                abs_x, abs_y = self.get_absolute_position()
                rel_x = event.mouse.x - abs_x
                rel_y = event.mouse.y - abs_y
            else:
                # 正常情况下，WindowManager 已经转换好了坐标
                rel_x = event.mouse.x
                rel_y = event.mouse.y
            
            # 计算当前光标位置（支持多行）
            current_pos = self._get_cursor_pos_from_xy(rel_x, rel_y)
            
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
        
        # ✅ 释放鼠标捕获
        if was_dragging:
            window = self.get_root_window()
            if window:
                window.focus_manager.release_mouse_capture(self)
        
        # ✅ 如果之前在拖拽，停止事件传播
        if was_dragging:
            event.stop_propagation()
    
    def _handle_key_down(self, event):
        """
        处理键盘按下事件 - 支持 Ctrl+C 复制和 Ctrl+A 全选
        
        Args:
            event: 键盘事件 (KeyEventType)
        """
        if not self.selectable:
            return
        
        # ✅ 键盘事件数据在 event.key 中（不是 event.keyboard）
        if not hasattr(event, 'key') or not event.key:
            return
        
        key_data = event.key
        
        # ✅ 检查快捷键
        ctrl_pressed = getattr(key_data, 'ctrl', False)
        
        # 使用按键名称而不是键码，更直观易读
        key_name = getattr(key_data, 'key_name', '')
        
        # Ctrl+A 全选
        if ctrl_pressed and key_name == 'A':
            self._select_all()
            event.stop_propagation()
            return
        
        # Ctrl+C 复制（需要有选择）
        if ctrl_pressed and key_name == 'C':
            if self.has_selection():
                # 执行复制
                self._copy_to_clipboard()
            # ✅ 停止事件传播，防止其他组件处理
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
    
    def _select_all(self):
        """全选文本"""
        text_str = self._get_text()
        text_len = len(text_str)
        if text_len > 0:
            self.selection_start = 0
            self.selection_end = text_len
            self._trigger_repaint()
    
    def _select_word_at(self, pos: int):
        """
        选中光标位置的单词或行
        
        Args:
            pos: 字符位置索引
        """
        text_str = self._get_text()
        if not text_str or pos < 0 or pos > len(text_str):
            return
        
        # ✅ 如果 _lines 还未初始化，先按换行符分割
        if not self._lines:
            self._lines = text_str.split('\n')
        
        # ✅ 多行文本：先确定点击的是哪一行
        # 计算 pos 所在的行
        char_index = 0
        clicked_line_idx = 0
        clicked_line_start = 0
        clicked_line_end = 0
        
        for line_idx, line in enumerate(self._lines):
            line_len = len(line) + 1  # +1 是因为有换行符
            if char_index <= pos < char_index + line_len:
                clicked_line_idx = line_idx
                clicked_line_start = char_index
                clicked_line_end = char_index + len(line)
                break
            char_index += line_len
        else:
            # 如果没有找到，说明pos在最后一行之后
            clicked_line_idx = len(self._lines) - 1
            clicked_line_start = char_index - len(self._lines[-1]) - 1
            clicked_line_end = char_index - 1
        
        # 在该行内查找单词边界
        line_text = self._lines[clicked_line_idx]
        pos_in_line = pos - clicked_line_start
        
        # 如果点击位置超出该行长度，选中整行
        if pos_in_line >= len(line_text):
            self.selection_start = clicked_line_start
            self.selection_end = clicked_line_end
            self._trigger_repaint()
            return
        
        # 向左查找单词边界（以空格、标点为分隔）
        start = pos_in_line
        while start > 0 and not line_text[start - 1].isspace() and line_text[start - 1] not in '.,;:!?()[]{}':
            start -= 1
        
        # 向右查找单词边界
        end = pos_in_line
        while end < len(line_text) and not line_text[end].isspace() and line_text[end] not in '.,;:!?()[]{}':
            end += 1
        
        # 设置选择范围（转换为全局索引）
        self.selection_start = clicked_line_start + start
        self.selection_end = clicked_line_start + end
        self._trigger_repaint()
    
    def render(self, context: IGraphicsContext):
        """渲染文本（支持选择高亮和多行）- 绘制参数由渲染层自动缩放"""
        # 获取文本值
        text_str = str(self.text)
        
        # ✅ 根据 text_type 参数获取对应的颜色
        # 使用 Enum 作为键，直接映射到对应的颜色属性
        color_map = {
            ComponentType.DEFAULT: DesignTokens.colors.text_regular,
            ComponentType.PRIMARY: DesignTokens.colors.primary,
            ComponentType.SUCCESS: DesignTokens.colors.success,
            ComponentType.WARNING: DesignTokens.colors.warning,
            ComponentType.DANGER: DesignTokens.colors.danger,
            ComponentType.INFO: DesignTokens.colors.info,
        }
        color_hex = color_map.get(self.type, DesignTokens.colors.text_regular)
        
        print(f"[RENDER] text='{text_str[:30]}...', rect=({self.x:.1f}, {self.y:.1f}, {self.width:.2f}, {self.height:.2f})")
        
        # ✅ 直接使用逻辑像素，渲染层自动缩放
        font = Font(size=self.font_size, weight=700 if self.bold else 400)
        color_rgb = DesignTokens.colors.to_rgb(color_hex)
        color_obj = Color.from_tuple(color_rgb)
        
        padding_x = 10
        padding_y = 4
        
        # ✅ 如果有选择，先绘制选中区域的背景
        if self.has_selection() and self.selectable:
            start = min(self.selection_start, self.selection_end)
            end = max(self.selection_start, self.selection_end)
            
            # ✅ 多行选择支持：计算每个字符的位置
            char_positions = []  # 存储每个字符的 (x, y, width) 位置
            current_y = self.y + padding_y
            char_index = 0
            
            for line_idx, line in enumerate(self._lines):
                if line:  # 非空行
                    line_width, line_height = context.measure_text(line, font)
                    
                    # 测量当前行中每个字符的位置
                    for i, char in enumerate(line):
                        char_before = line[:i]
                        char_width, _ = context.measure_text(char, font)
                        char_start_x, _ = context.measure_text(char_before, font)
                        
                        char_positions.append({
                            'index': char_index,
                            'x': self.x + padding_x + char_start_x,
                            'y': current_y,
                            'width': char_width,
                            'height': line_height
                        })
                        char_index += 1
                else:  # 空行
                    line_height = self.font_size + 8
                
                current_y += line_height
            
            # 找到选中的字符并绘制背景
            for pos in char_positions:
                if start <= pos['index'] < end:
                    sel_rect = Rect(
                        pos['x'],
                        pos['y'],
                        pos['width'],
                        pos['height']
                    )
                    # 使用主题选区颜色（浅蓝色）
                    sel_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.primary))
                    # 降低透明度：创建半透明版本
                    sel_color = Color(sel_color.r, sel_color.g, sel_color.b, 80)
                    context.draw_rectangle(sel_rect, fill_color=sel_color)
        
        # ✅ 渲染多行文本
        current_y = self.y + padding_y
        for line in self._lines:
            if line:  # 非空行才绘制文本
                line_rect = Rect(self.x + padding_x, current_y, self.width - padding_x * 2, self.height)
                
                context.draw_text(
                    line,
                    line_rect,
                    font,
                    color_obj
                )
                
                # 移动到下一行
                _, line_height = context.measure_text(line, font)
            else:  # 空行，使用默认行高
                line_height = self.font_size + 8
            
            current_y += line_height

