"""
Input 输入框组件
支持多种类型(text/password/textarea)，支持中文输入法，支持主题参数自定义
"""

from typing import Callable, Any, Optional, Tuple, Union
from ..core import Component
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...core.reactive_enhanced import Signal, ReactiveValue
from ...theme import DesignTokens
from ...theme.tokens import ComponentSize


class Input(Component):
    """输入框组件 - 支持多种类型(text/password/textarea)，支持中文输入法，支持主题参数自定义"""
    
    def __init__(
        self, 
        text: Union[str, ReactiveValue] = "", 
        placeholder: str = "",
        font_size: int = None,
        max_length: int = 0,
        on_change: Callable = None,
        # ✅ 输入类型: 'text' | 'password' | 'textarea'
        input_type: str = 'text',
        # ✅ 组件尺寸（基于ComponentSize枚举）
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        # ✅ 所有主题参数都可以自定义（优先级高于size）
        height: int = None,
        padding_x: int = None,
        padding_y: int = None,
        border_radius: int = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        
        self.text = text
        self.placeholder = placeholder
        self.max_length = max_length  # 0 表示无限制
        self.on_change = on_change
        
        # ✅ 输入类型处理
        self.input_type = input_type  # 'text' | 'password' | 'textarea'
        self.password = (input_type == 'password')  # 兼容旧代码
        self.readonly = False  # 可以通过属性设置
        self.multiline = (input_type == 'textarea')  # 多行模式
        
        # ✅ 根据 ComponentSize 设置默认值
        size_config = self._get_size_config(size)
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        # 优先级：显式参数 > size配置 > 主题默认值
        self.height = height if height is not None else size_config['height']
        self.padding_x = padding_x if padding_x is not None else size_config['padding_x']
        self.padding_y = padding_y if padding_y is not None else size_config['padding_y']
        self.font_size = font_size if font_size is not None else size_config['font_size']
        self.border_radius = border_radius if border_radius is not None else DesignTokens.border_radius.RADIUS_SM
        
        # 光标位置
        initial_text = text.value if isinstance(text, ReactiveValue) else text
        self.cursor_pos = len(str(initial_text))
        self.cursor_visible = True
        self._cursor_blink_timer = None
        
        # 选中区域 (start, end)
        self.selection_start = -1
        self.selection_end = -1
        
        # 鼠标拖拽选择状态
        self._is_dragging = False
        self._drag_start_pos = 0
        
        # IME 相关
        self._ime_composing = False
        self._ime_composition_text = ""
        self._ime_end_time = 0  # IME 结束时间戳，用于阻止后续的 WM_CHAR 重复插入
        
        # ✅ 水平滚动偏移（用于长文本显示）
        self.scroll_offset_x = 0  # 当前水平滚动位置（逻辑像素）
        
        # 焦点状态
        self.focused = False
        
        # 注册到焦点管理器
        window = self.get_root_window()
        if window:
            window.focus_manager.register(self)
        
        # 注册事件
        self.on(EventType.MOUSE_DOWN, lambda e: self._handle_mouse_down(e))
        self.on(EventType.MOUSE_MOVE, lambda e: self._handle_mouse_move(e))
        self.on(EventType.MOUSE_UP, lambda e: self._handle_mouse_up(e))
        self.on(EventType.KEY_DOWN, lambda e: self._handle_key_down(e))
        self.on(EventType.MOUSE_ENTER, lambda e: self._handle_mouse_enter(e))
        self.on(EventType.MOUSE_LEAVE, lambda e: self._handle_mouse_leave(e))
        
        # ✅ 双击事件（用于选词）
        self._last_click_time = 0
        self._last_click_pos = -1
        self._click_count = 0  # ✅ 点击计数（用于三击检测）
        
        # 如果是响应式文本，订阅变化
        if isinstance(text, ReactiveValue):
            def on_text_change(v):
                self.mark_layout_dirty()
                self._trigger_repaint()
            self.subscribe_reactive(text, on_text_change)
    
    def on_focus(self):
        """获得焦点时的回调"""
        self.focused = True
        self._trigger_repaint()
        self._set_ime_window_position()
        self._start_cursor_blink()
    
    def on_blur(self):
        """失去焦点时的回调"""
        self.focused = False
        self._stop_cursor_blink()
        # 清除选择状态
        self.selection_start = -1
        self.selection_end = -1
        self._trigger_repaint()
    
    def _get_visible_text_segment(self, context, text: str, scroll_offset: float, visible_width: float, return_start_index: bool = False):
        """
        计算在可视区域内应该显示的文本片段
        
        Args:
            context: 图形上下文
            text: 完整文本
            scroll_offset: 滚动偏移量（逻辑像素）
            visible_width: 可视区域宽度（逻辑像素）
            return_start_index: 是否返回截取起始索引
            
        Returns:
            如果 return_start_index=False: 返回可见的文本片段
            如果 return_start_index=True: 返回 (visible_text, start_index)
        """
        if not text or scroll_offset <= 0:
            if return_start_index:
                return text, 0
            return text
        
        # 测量文本，获取每个位置的累积宽度
        if hasattr(context, 'measure_text_cumulative'):
            font = Font(size=self.font_size, weight=400)
            cumulative_widths = context.measure_text_cumulative(text, font)
        else:
            # 降级：使用固定宽度
            char_width = 10
            cumulative_widths = [i * char_width for i in range(len(text) + 1)]
        
        # 找到 scroll_offset 对应的字符索引
        start_index = 0
        for i, width in enumerate(cumulative_widths):
            if width >= scroll_offset:
                start_index = i
                break
        
        # 找到可视区域右边界对应的字符索引
        end_index = len(text)
        target_width = scroll_offset + visible_width
        for i in range(start_index, len(cumulative_widths)):
            if cumulative_widths[i] > target_width:
                end_index = i
                break
        
        # 返回可见的文本片段
        visible_text = text[start_index:end_index]
        
        if return_start_index:
            return visible_text, start_index
        return visible_text
    
    def _get_text(self) -> str:
        """获取实际文本字符串"""
        return str(self.text.value) if isinstance(self.text, ReactiveValue) else str(self.text)
    
    def _get_size_config(self, size: Union[ComponentSize, str]) -> dict:
        """
        根据 ComponentSize 获取尺寸配置
        
        Args:
            size: 组件尺寸枚举或字符串
            
        Returns:
            包含 height, padding_x, padding_y, font_size 的字典
        """
        # 处理字符串类型
        if isinstance(size, str):
            size_map = {
                'small': ComponentSize.SMALL,
                'default': ComponentSize.DEFAULT,
                'large': ComponentSize.LARGE,
            }
            size = size_map.get(size.lower(), ComponentSize.DEFAULT)
        
        # 定义不同尺寸的配置
        size_configs = {
            ComponentSize.SMALL: {
                'height': DesignTokens.size.HEIGHT_SMALL,      # 24
                'padding_x': DesignTokens.spacing.SPACING_2,   # 8
                'padding_y': DesignTokens.spacing.SPACING_1,   # 4
                'font_size': DesignTokens.typography.FONT_SIZE_SM,  # 13
            },
            ComponentSize.DEFAULT: {
                'height': DesignTokens.size.HEIGHT_DEFAULT,    # 32
                'padding_x': DesignTokens.spacing.SPACING_3,   # 12
                'padding_y': DesignTokens.spacing.SPACING_2,   # 8
                'font_size': DesignTokens.typography.FONT_SIZE_BASE,  # 14
            },
            ComponentSize.LARGE: {
                'height': DesignTokens.size.HEIGHT_LARGE,      # 40
                'padding_x': DesignTokens.spacing.SPACING_4,   # 16
                'padding_y': DesignTokens.spacing.SPACING_2,   # 8
                'font_size': DesignTokens.typography.FONT_SIZE_MD,  # 16
            },
        }
        
        return size_configs.get(size, size_configs[ComponentSize.DEFAULT])
        
    def _get_display_text(self) -> str:
        """获取显示文本（密码模式下返回掩码）"""
        actual_text = self._get_text()
            
        # ✅ 密码模式：返回相同长度的 • 字符
        if self.password:
            return '•' * len(actual_text)
            
        return actual_text
    
    def _set_text(self, new_text: str):
        """设置文本（支持响应式）"""
        if isinstance(self.text, ReactiveValue):
            self.text.value = new_text
        else:
            self.text = new_text
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """输入框首选大小（逻辑像素）- 宽度固定，不受内容影响"""
        # ✅ 使用固定宽度或用户设置的宽度
        width = self.width if hasattr(self, 'width') and self.width > 0 else 200
        
        return (width, self.height)  # ✅ 使用实例高度
    
    def measure_with_context(self, context: 'IGraphicsContext') -> Tuple[int, int]:
        """精确测量输入框大小 - 返回逻辑像素"""
        text_str = self._get_text()
        
        # ✅ 最小宽度（逻辑像素）
        min_width = 200
        padding_x = self.padding_x
        
        # ✅ 字体大小使用逻辑像素
        font = Font(size=self.font_size, weight=400)
        
        if hasattr(context, 'measure_text') and text_str:
            text_width, _ = context.measure_text(text_str, font)
            width = max(min_width, text_width + padding_x * 2)
        else:
            width = min_width
        
        # ✅ 高度始终使用实例属性（逻辑像素）
        return (width, self.height)
    
    def _handle_mouse_down(self, event):
        """处理鼠标点击 - 设置焦点和光标位置"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ 使用 hit_test 进行命中测试（使用窗口坐标）
            if self.hit_test(event.mouse.x, event.mouse.y):
                # 计算相对于 Input 的坐标（用于后续的光标位置计算）
                rel_x = event.mouse.x - self._absolute_x
                
                # 计算点击位置对应的光标位置
                new_pos = self._get_cursor_pos_from_x(rel_x)
                
                # 检查按钮类型
                button = event.mouse.button if hasattr(event.mouse, 'button') else "left"
                
                # 检查是否按住 Shift 键（扩展选择）
                shift = event.mouse.shift if hasattr(event.mouse, 'shift') else False
                
                if button == "right":
                    # 右键点击: 移动光标，但不开始拖拽，不清除选择
                    window = self.get_root_window()
                    if not self.has_selection():
                        self.cursor_pos = new_pos
                    focus_manager = window.focus_manager if window else None
                    if focus_manager:
                        focus_manager.request_focus(self)
                elif shift and self.focused:
                    # Shift+Click: 扩展选择
                    if not self.has_selection():
                        self.selection_start = self.cursor_pos
                    self.selection_end = new_pos
                    self.cursor_pos = new_pos
                    focus_manager = window.focus_manager if window else None
                    if focus_manager:
                        focus_manager.request_focus(self)
                else:
                    # 左键点击: 开始拖拽选择
                    import time
                    window = self.get_root_window()
                    current_time = time.time()
                    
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
                        focus_manager = window.focus_manager if window else None
                        if focus_manager:
                            focus_manager.request_focus(self)
                        self._click_count = 0  # 重置计数
                    elif self._click_count == 2:
                        # 双击：选中单词
                        self._select_word_at(new_pos)
                        focus_manager = window.focus_manager if window else None
                        if focus_manager:
                            focus_manager.request_focus(self)
                    else:
                        # 单击：开始拖拽选择（只读模式下不允许编辑，但可以选中文本）
                        self._is_dragging = not self.readonly  # ✅ 只读模式不允许拖拽
                        if not self.readonly:
                            # ✅ 请求鼠标捕获，确保即使鼠标移出组件也能继续选择
                            focus_manager = window.focus_manager if window else None
                            if focus_manager:
                                focus_manager.request_mouse_capture(self)
                        self._drag_start_pos = new_pos
                        self.cursor_pos = new_pos
                        self.selection_start = -1
                        self.selection_end = -1
                        # 请求焦点
                        focus_manager = window.focus_manager if window else None
                        if focus_manager:
                            focus_manager.request_focus(self)
                    
                    # 更新双击检测状态
                    self._last_click_time = current_time
                    self._last_click_pos = new_pos
            else:
                # 点击其他地方，失去焦点
                if self.focused:
                    self.focused = False
                    self._stop_cursor_blink()
                    self._trigger_repaint()
    
    def _handle_mouse_move(self, event):
        """处理鼠标移动 - 拖拽选择（支持自动滚动）"""
        if not self._is_dragging:
            return
            
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ event.mouse.x 已经是相对于 Input 的坐标
            rel_x = event.mouse.x
            
            # ✅ 检测是否超出边界，触发自动滚动
            scroll_speed = 5  # 每次滚动的像素数
            auto_scrolled = False
            
            if rel_x < 0:
                # 鼠标在左边外部，向左滚动
                if self.scroll_offset_x > 0:
                    self.scroll_offset_x = max(0, self.scroll_offset_x - scroll_speed)
                    auto_scrolled = True
            elif rel_x > self.width:
                # 鼠标在右边外部，向右滚动
                text_str = self._get_text()
                font = Font(size=self.font_size, weight=400)
                if hasattr(event, '_context'):
                    total_width, _ = event._context.measure_text(text_str, font)
                else:
                    # 估算总宽度
                    total_width = len(text_str) * 10
                max_scroll = max(0, total_width + self.padding_x - (self.width - self.padding_x))
                if self.scroll_offset_x < max_scroll:
                    self.scroll_offset_x = min(max_scroll, self.scroll_offset_x + scroll_speed)
                    auto_scrolled = True
            
            # ✅ 计算光标位置：使用限制后的坐标
            clamped_rel_x = max(0, min(rel_x, self.width))
            current_pos = self._get_cursor_pos_from_x(clamped_rel_x)
            
            # 更新选择范围
            if current_pos != self._drag_start_pos:
                self.selection_start = min(self._drag_start_pos, current_pos)
                self.selection_end = max(self._drag_start_pos, current_pos)
                self.cursor_pos = current_pos
            else:
                # 如果回到起点，清除选择
                self.selection_start = -1
                self.selection_end = -1
            
            # 如果发生了自动滚动或选择变化，触发重绘
            if auto_scrolled or current_pos != self._drag_start_pos:
                self._trigger_repaint()
    
    def _handle_mouse_up(self, event):
        """处理鼠标释放 - 结束拖拽选择"""
        self._is_dragging = False
        
        # ✅ 释放鼠标捕获（通过FocusManager）
        window = self.get_root_window()
        if window:
            window.focus_manager.release_mouse_capture(self)
    
    def _handle_mouse_enter(self, event):
        """处理鼠标移入事件"""
        self.set_cursor(CursorType.IBEAM)  # 文本输入显示 I型光标
    
    def _handle_mouse_leave(self, event):
        """处理鼠标移出事件"""
        self.set_cursor(CursorType.ARROW)  # 恢复默认箭头光标
    
    def _handle_key_down(self, event):
        """处理键盘输入"""
        if not self.focused or not hasattr(event, 'key'):
            return
        
        key_data = event.key
        key_name = getattr(key_data, 'key_name', '')
        shift = getattr(key_data, 'shift', False)
        ctrl = getattr(key_data, 'ctrl', False)
        character = getattr(key_data, 'character', None)
        
        # 处理特殊键
        if key_name == 'Backspace':
            self._handle_backspace()
        elif key_name == 'Delete':
            self._handle_delete()
        elif key_name == 'ArrowLeft':
            self._move_cursor_left(shift)
        elif key_name == 'ArrowRight':
            self._move_cursor_right(shift)
        elif key_name == 'Home':
            self._move_cursor_home(shift)
        elif key_name == 'End':
            self._move_cursor_end(shift)
        elif key_name == 'A' and ctrl:  # Ctrl+A 全选
            self._select_all()
        elif key_name == 'C' and ctrl:  # Ctrl+C 复制
            self._copy_to_clipboard()
        elif key_name == 'V' and ctrl:  # Ctrl+V 粘贴
            self._paste_from_clipboard()
        elif key_name == 'X' and ctrl:  # Ctrl+X 剪切
            self._cut_to_clipboard()
        elif key_name == 'Enter':
            pass  # 可以触发提交事件
        elif character:  # 可打印字符
            self._insert_char(character)
        
        # 更新 IME 窗口位置
        self._set_ime_window_position()
        
        self._trigger_repaint()
    
    def _handle_ime_composition(self, composition_text: str):
        """处理 IME 组合文本（中文输入法）"""
        self._ime_composing = True
        self._ime_composition_text = composition_text
        
        # ✅ 更新 IME 窗口位置
        self._set_ime_window_position()
        
        self._trigger_repaint()
    
    def _handle_ime_composition_end(self, final_text: str):
        """处理 IME 组合完成"""
        import time
        self._ime_composing = False
        if final_text:
            self._insert_text(final_text)
        self._ime_composition_text = ""
        self._ime_end_time = time.time()  # 记录 IME 结束时间
        
        # ✅ 更新 IME 窗口位置
        self._set_ime_window_position()
        
        self._trigger_repaint()
    
    def _insert_text(self, text: str):
        """插入文本（统一方法，用于单个字符和IME）"""
        # ✅ 只读模式下不允许修改
        if self.readonly:
            return
            
        if not text:
            return
            
        current_text = self._get_text()
        
        # 检查长度限制
        if self.max_length > 0 and len(current_text) + len(text) > self.max_length:
            text = text[:self.max_length - len(current_text)]
            if not text:
                return
        
        # 如果有选中文本，先删除
        if self.has_selection():
            self._delete_selection()
            current_text = self._get_text()
        
        # 插入文本
        new_text = current_text[:self.cursor_pos] + text + current_text[self.cursor_pos:]
        self._set_text(new_text)
        self.cursor_pos += len(text)
        
        # 触发回调
        if self.on_change:
            try:
                self.on_change(new_text)
            except Exception as e:
                pass  # 静默处理回调错误
        
        # 标记布局为脏（因为文本长度改变）
        self.mark_layout_dirty()
        
        # 触发重绘
        self._trigger_repaint()
    
    def _insert_char(self, char: str):
        """插入单个字符（委托给_insert_text）"""
        self._insert_text(char)
    
    def handle_char_input(self, char_code: int) -> bool:
        """
        处理字符输入（由 Window 调用）
        
        Args:
            char_code: 字符代码
            
        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        # 如果没有焦点，不处理
        if not self.focused:
            return False
        
        # 如果正在 IME 组合，忽略 WM_CHAR 消息（由 IME 完成事件处理）
        if hasattr(self, '_ime_composing') and self._ime_composing:
            return True  # 已处理，但不执行任何操作
        
        # 如果 IME 刚结束（100ms 内），忽略 WM_CHAR 避免重复
        if hasattr(self, '_ime_end_time') and self._ime_end_time > 0:
            import time
            elapsed = (time.time() - self._ime_end_time) * 1000  # 转换为毫秒
            if elapsed < 100:  # 100ms 内的 WM_CHAR 都忽略
                return True
            # 超过 100ms，重置时间戳
            self._ime_end_time = 0
        
        # 直接插入字符
        try:
            char = chr(char_code)
            self._insert_char(char)
            
            # 设置 IME 窗口位置
            window = self.get_root_window()
            if window and hasattr(window, 'hwnd'):
                self._set_ime_window_position()
            
            self._trigger_repaint()
            return True
        except:
            return False
    
    def _notify_change_and_repaint(self, new_text: str):
        """通知文本变化并触发重绘（统一方法）"""
        # 触发回调
        if self.on_change:
            try:
                self.on_change(new_text)
            except Exception:
                pass  # 静默处理回调错误
        
        # 标记布局为脏（因为文本长度改变）
        self.mark_layout_dirty()
        
        # 触发重绘
        self._trigger_repaint()
    
    def _select_word_at(self, pos: int):
        """选中光标位置的单词"""
        text = self._get_text()
        if not text or pos < 0 or pos > len(text):
            return
        
        # 向左查找单词边界
        start = pos
        while start > 0 and not text[start - 1].isspace():
            start -= 1
        
        # 向右查找单词边界
        end = pos
        while end < len(text) and not text[end].isspace():
            end += 1
        
        # 设置选择范围
        self.selection_start = start
        self.selection_end = end
        self.cursor_pos = end
        
        self._trigger_repaint()
    
    def _handle_backspace(self):
        """处理退格键"""
        # ✅ 只读模式下不允许修改
        if self.readonly:
            return
            
        current_text = self._get_text()
        if self.has_selection():
            self._delete_selection()
        elif self.cursor_pos > 0:
            new_text = current_text[:self.cursor_pos - 1] + current_text[self.cursor_pos:]
            self._set_text(new_text)
            self.cursor_pos -= 1
            self._notify_change_and_repaint(new_text)
    
    def _handle_delete(self):
        """处理删除键"""
        # ✅ 只读模式下不允许修改
        if self.readonly:
            return
            
        current_text = self._get_text()
        if self.has_selection():
            self._delete_selection()
        elif self.cursor_pos < len(current_text):
            new_text = current_text[:self.cursor_pos] + current_text[self.cursor_pos + 1:]
            self._set_text(new_text)
            self._notify_change_and_repaint(new_text)
    
    def _delete_selection(self):
        """删除选中文本"""
        # ✅ 只读模式下不允许修改
        if self.readonly:
            return
            
        if not self.has_selection():
            return
        
        current_text = self._get_text()
        start = min(self.selection_start, self.selection_end)
        end = max(self.selection_start, self.selection_end)
        
        new_text = current_text[:start] + current_text[end:]
        self._set_text(new_text)
        self.cursor_pos = start
        self.selection_start = -1
        self.selection_end = -1
        
        self._notify_change_and_repaint(new_text)
    
    def _move_cursor_left(self, shift: bool = False):
        """光标左移，shift=True时扩展选择"""
        if self.cursor_pos > 0:
            if shift:
                # 扩展选择
                if not self.has_selection():
                    self.selection_start = self.cursor_pos
                self.cursor_pos -= 1
                self.selection_end = self.cursor_pos
            else:
                # 清除选择，移动光标
                if self.has_selection():
                    self.cursor_pos = min(self.selection_start, self.selection_end)
                    self.selection_start = -1
                    self.selection_end = -1
                else:
                    self.cursor_pos -= 1
            self._trigger_repaint()
    
    def _move_cursor_right(self, shift: bool = False):
        """光标右移，shift=True时扩展选择"""
        text_len = len(self._get_text())
        if self.cursor_pos < text_len:
            if shift:
                # 扩展选择
                if not self.has_selection():
                    self.selection_start = self.cursor_pos
                self.cursor_pos += 1
                self.selection_end = self.cursor_pos
            else:
                # 清除选择，移动光标
                if self.has_selection():
                    self.cursor_pos = max(self.selection_start, self.selection_end)
                    self.selection_start = -1
                    self.selection_end = -1
                else:
                    self.cursor_pos += 1
            self._trigger_repaint()
    
    def _move_cursor_home(self, shift: bool = False):
        """移动光标到开头，shift=True时扩展选择"""
        if shift:
            if not self.has_selection():
                self.selection_start = self.cursor_pos
            self.selection_end = 0
        else:
            self.selection_start = -1
            self.selection_end = -1
        self.cursor_pos = 0
        self._trigger_repaint()
    
    def _move_cursor_end(self, shift: bool = False):
        """移动光标到末尾，shift=True时扩展选择"""
        text_len = len(self._get_text())
        if shift:
            if not self.has_selection():
                self.selection_start = self.cursor_pos
            self.selection_end = text_len
        else:
            self.selection_start = -1
            self.selection_end = -1
        self.cursor_pos = text_len
        self._trigger_repaint()
    
    def _select_all(self):
        """全选"""
        text_len = len(self._get_text())
        if text_len > 0:
            self.selection_start = 0
            self.selection_end = text_len
            self.cursor_pos = text_len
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
                parent.wm.set_clipboard_text(selected_text)
    
    def _paste_from_clipboard(self):
        """从剪贴板粘贴文本"""
        # ✅ 只读模式下不允许修改
        if self.readonly:
            return
            
        # 获取窗口管理器
        parent = self.parent
        while parent and not hasattr(parent, 'wm'):
            parent = parent.parent
        
        if not parent or not hasattr(parent, 'wm'):
            return
        
        # 获取剪贴板文本
        text = parent.wm.get_clipboard_text()
        if not text:
            return
        
        # 如果有选中文本，先删除
        if self.has_selection():
            self._delete_selection()
        
        # 插入文本
        current_text = self._get_text()
        if self.max_length > 0 and len(current_text) + len(text) > self.max_length:
            text = text[:self.max_length - len(current_text)]
        
        
        new_text = current_text[:self.cursor_pos] + text + current_text[self.cursor_pos:]
        self._set_text(new_text)
        self.cursor_pos += len(text)
        
        self._notify_change_and_repaint(new_text)
    
    def _cut_to_clipboard(self):
        """剪切选中文本到剪贴板"""
        # ✅ 只读模式下不允许修改（但可以复制）
        if self.readonly:
            # 只读模式下，剪切退化为复制
            self._copy_to_clipboard()
            return
            
        if not self.has_selection():
            return
        
        # 先复制
        self._copy_to_clipboard()
        # 再删除选中内容
        self._delete_selection()
    def has_selection(self) -> bool:
        """是否有选中文本"""
        return self.selection_start != -1 and self.selection_end != -1
    
    def _get_cursor_pos_from_x(self, x: int) -> int:
        """根据 x 坐标计算光标位置（使用精确测量）- x是逻辑像素"""
        text_str = self._get_text()
        
        # 如果没有文本，光标在开头
        if not text_str:
            return 0
        
        # ✅ 计算点击位置相对于文本区域的偏移（考虑 scroll_offset_x）
        # x 是相对于 TextField 的坐标，需要加上 scroll_offset_x 才能得到相对于文本的坐标
        click_offset = x - self.padding_x + self.scroll_offset_x
    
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
                # ✅ 字体大小使用逻辑像素
                font = Font(size=self.font_size, weight=400)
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
    
        # 降级方案：使用固定宽度估算（逻辑像素）
        char_width = 10
        pos = max(0, min(len(text_str), (x - self.padding_x) // char_width))
        return pos
        
    def _get_cursor_x_position(self, context: 'IGraphicsContext' = None) -> int:
        """
        精确计算光标的 x 坐标（逻辑像素）
            
        Args:
            context: 图形上下文（可选，用于精确测量）
                
        Returns:
            光标的 x 坐标（相对于输入框，逻辑像素）
        """
        # ✅ 获取显示文本（密码模式下是圆点）
        display_text = self._get_display_text()
            
        # ✅ 如果光标在开头，直接返回 padding（逻辑像素）
        if self.cursor_pos == 0:
            return self.padding_x
            
        # ✅ 测量光标前的显示文本宽度（密码模式下是圆点）
        display_text_before_cursor = display_text[:self.cursor_pos]
            
        # 如果有 context，使用精确测量
        if context and hasattr(context, 'measure_text'):
            # ✅ 字体大小使用逻辑像素
            font = Font(size=self.font_size, weight=400)
            text_width, _ = context.measure_text(display_text_before_cursor, font)
            return self.padding_x + text_width
            
        # 获取父窗口和渲染器
        parent = self.parent
        while parent and not hasattr(parent, 'hwnd'):
            parent = parent.parent
        
        if not parent or not hasattr(parent, 'renderer'):
            return self.padding_x + len(display_text_before_cursor) * 10
        
        renderer = parent.renderer
        hwnd = parent.hwnd
        
        # 创建测量 context
        measure_context = renderer.create_measure_context(hwnd)
        try:
            font = Font(size=self.font_size, weight=400)
            text_width, _ = measure_context.measure_text(display_text_before_cursor, font)
            return self.padding_x + text_width
        finally:
            renderer.release_measure_context(hwnd, measure_context)
    
    def _ensure_cursor_visible(self, context: 'IGraphicsContext'):
        """
        确保光标在可视区域内，自动调整 scroll_offset_x
        
        Args:
            context: 图形上下文
        """
        # ✅ 计算光标相对于显示文本起始位置的宽度（不包含 padding）
        # 在密码模式下，使用显示的圆点文本
        display_text = self._get_display_text()
        display_text_before_cursor = display_text[:self.cursor_pos]
        
        font = Font(size=self.font_size, weight=400)
        if hasattr(context, 'measure_text'):
            cursor_text_width, _ = context.measure_text(display_text_before_cursor, font)
        else:
            cursor_text_width = len(display_text_before_cursor) * 10
        
        # ✅ 可视区域宽度（不包含 padding）
        visible_width = self.width - self.padding_x * 2
        
        # ✅ 计算光标在可见文本中的位置（相对于 scroll_offset_x）
        cursor_in_scroll = cursor_text_width - self.scroll_offset_x
        
        # ✅ 如果光标在左边不可见（在 scroll_offset_x 左侧）
        if cursor_in_scroll < 0:
            # 需要向左滚动，让光标可见
            self.scroll_offset_x = max(0, cursor_text_width - self.padding_x)
        # ✅ 如果光标在右边不可见（超出 visible_width）
        elif cursor_in_scroll > visible_width:
            # 需要向右滚动，让光标可见
            self.scroll_offset_x = cursor_text_width - visible_width + self.padding_x
        
        # ✅ 限制 scroll_offset_x 范围
        # 最大滚动 = 总显示文字宽度 - 可视宽度
        total_display_width, _ = context.measure_text(display_text, font)
        max_scroll = max(0, total_display_width - visible_width)
        self.scroll_offset_x = max(0, min(self.scroll_offset_x, max_scroll))
    
    def _set_ime_window_position(self):
        """设置 IME 窗口位置到光标处 - 使用逻辑像素"""
        # 获取父窗口
        parent = self.parent
        while parent and not hasattr(parent, 'hwnd'):
            parent = parent.parent
            
        if not parent or not hasattr(parent, 'hwnd') or not hasattr(parent, 'renderer'):
            return
            
        hwnd = parent.hwnd
        renderer = parent.renderer
            
        # 计算光标的绝对位置（逻辑像素）
        abs_x, abs_y = self.get_absolute_position()
            
        # 测量光标前的文本宽度
        text_str = self._get_text()
        text_before_cursor = text_str[:self.cursor_pos]
            
        # 创建测量 context
        context = renderer.create_measure_context(hwnd)
        try:
            # ✅ 使用与render相同的方法计算光标位置
            cursor_relative_x = self._get_cursor_x_position(context)
            
            # ✅ 考虑 scroll_offset_x，计算屏幕上实际的光标位置
            cursor_screen_x = abs_x + cursor_relative_x - self.scroll_offset_x
            
            # ✅ 测量text_height用于Y坐标计算
            font = Font(size=self.font_size, weight=400)
            _, text_height = context.measure_text("A", font)
            
            # ✅ 计算垂直居中偏移
            vertical_offset = max(0, (self.height - text_height) // 2)
                
            # ✅ IME窗口应该在光标顶部位置（与我们绘制的光标位置一致）
            cursor_x = cursor_screen_x
            cursor_y = abs_y + vertical_offset  # 使用文字顶部位置（光标顶部）
                
            # 调用窗口管理器的 IME 位置设置方法
            wm = parent.wm
            if hasattr(wm, 'set_ime_window_position'):
                wm.set_ime_window_position(hwnd, cursor_x, cursor_y)  # ✅ 传递浮点数
        finally:
            renderer.release_measure_context(hwnd, context)
    
    def _start_cursor_blink(self):
        """启动光标闪烁"""
        # 立即显示光标
        self.cursor_visible = True
        
        # 停止之前的定时器
        self._stop_cursor_blink()
        
        # 创建新的定时器（500ms 切换一次）
        parent = self.parent
        while parent and not hasattr(parent, 'hwnd'):
            parent = parent.parent
        
        if parent and hasattr(parent, 'wm') and hasattr(parent, 'hwnd'):
            wm = parent.wm
            # 使用窗口管理器的定时器接口
            # ✅ 使用对象ID的低16位作为定时器ID（避免溢出）
            timer_id = wm.set_timer(parent.hwnd, id(self) & 0xFFFF, 500)
            if timer_id:
                self._cursor_blink_timer = timer_id
    
    def _stop_cursor_blink(self):
        """停止光标闪烁"""
        if self._cursor_blink_timer is not None:
            parent = self.parent
            while parent and not hasattr(parent, 'hwnd'):
                parent = parent.parent
            
            if parent and hasattr(parent, 'wm') and hasattr(parent, 'hwnd'):
                wm = parent.wm
                # 使用窗口管理器的定时器接口
                wm.kill_timer(parent.hwnd, self._cursor_blink_timer)
                self._cursor_blink_timer = None
    
    def on_timer(self, timer_id: int):
        """✅ 组件自己的定时器回调（由Window转发）"""
        if timer_id == self._cursor_blink_timer:
            # 切换光标可见性
            self.cursor_visible = not self.cursor_visible
            # 触发重绘
            self._trigger_repaint()
    
    def render(self, context: IGraphicsContext):
        """渲染输入框 - 全部使用逻辑像素，渲染层自动转换"""
        
        # ✅ 确保光标可见（自动调整 scroll_offset_x）
        if self.focused:
            self._ensure_cursor_visible(context)
        
        # ✅ 绘制背景 - 使用DesignTokens
        # ✅ 只读模式使用不同的背景色和边框色
        if self.readonly:
            bg_color_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)  # 更浅的背景
            border_color_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)  # 更淡的边框
            text_color_name = 'text_secondary'  # 次要文本颜色
        else:
            bg_color_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
            border_color_rgb = DesignTokens.colors.to_rgb(
                DesignTokens.colors.primary if self.focused else DesignTokens.colors.border_base
            )
            text_color_name = 'text_primary'
        
        bg_color = Color.from_rgb(*bg_color_rgb)
        border_color = Color.from_rgb(*border_color_rgb)
        
        rect = Rect(self.x, self.y, self.width, self.height)
        
        context.draw_rectangle(
            rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=1,  # ✅ 逻辑像素
            radius=self.border_radius  # ✅ 使用实例属性
        )
        
        # ✅ 计算垂直居中参数（用于所有文本和光标）
        font = Font(size=self.font_size, weight=400)
        try:
            _, text_height = context.measure_text("A", font)
        except:
            text_height = self.font_size
        vertical_offset = max(0, (self.height - text_height) // 2)
        
        # ✅ 提前初始化变量，供光标绘制使用
        visible_text = ""
        visible_start_index = 0
        
        # ✅ 绘制文本 - 直接使用逻辑像素
        text_str = self._get_text()
        
        # 如果没有文本且没有输入，显示占位符
        if not text_str and not self._ime_composition_text:
            if self.placeholder:
                placeholder_color_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
                placeholder_color = Color.from_rgb(*placeholder_color_rgb)
                
                text_rect = Rect(
                    self.x + self.padding_x,
                    self.y + vertical_offset,
                    self.width - self.padding_x * 2,
                    text_height
                )
                context.draw_text(
                    self.placeholder,
                    text_rect,
                    font,
                    placeholder_color
                )
        else:
            # ✅ 关键方案：计算可见的文本片段，不依赖平台裁剪
            # 1. 测量完整文本的宽度
            # 2. 根据 scroll_offset_x 计算可见的起始位置
            # 3. 截取可见部分的文本
            # 4. 绘制截取后的文本到固定位置
            
            # 获取完整文本
            full_text = self._get_text()
            
            # 如果有 IME 组合文本，构造完整显示文本
            if self._ime_composing and self._ime_composition_text:
                display_before = '•' * len(full_text[:self.cursor_pos]) if self.password else full_text[:self.cursor_pos]
                display_after = '•' * len(full_text[self.cursor_pos:]) if self.password else full_text[self.cursor_pos:]
                full_text = display_before + self._ime_composition_text + display_after
            else:
                # 应用密码掩码
                full_text = self._get_display_text()
            
            # 测量完整文本宽度
            if hasattr(context, 'measure_text'):
                font = Font(size=self.font_size, weight=400)
                full_text_width, _ = context.measure_text(full_text, font)
            else:
                # 降级：使用固定宽度
                full_text_width = len(full_text) * 10
            
            # 计算可视区域宽度
            visible_width = self.width - self.padding_x * 2
            
            # 确保 scroll_offset_x 在合理范围内
            max_scroll = max(0, full_text_width - visible_width)
            actual_scroll = min(self.scroll_offset_x, max_scroll)
            
            # ✅ 计算可见的文本片段
            visible_start_index = 0  # 截取起始字符索引
            if actual_scroll > 0 and full_text_width > visible_width:
                # 需要截取文本
                visible_text, visible_start_index = self._get_visible_text_segment(
                    context, full_text, actual_scroll, visible_width,
                    return_start_index=True
                )
            else:
                # 文本完全可见
                visible_text = full_text
                visible_start_index = 0
            
            # 绘制选中文本背景
            if self.has_selection() and self.focused:
                start = min(self.selection_start, self.selection_end)
                end = max(self.selection_start, self.selection_end)
                
                # ✅ 关键修复：考虑文本截取，计算选区在可见文本中的位置
                # 1. 计算选区相对于截取起始位置的偏移
                sel_start_in_visible = max(0, start - visible_start_index)
                sel_end_in_visible = max(0, end - visible_start_index)
                
                # 2. 截取选区对应的可见文本片段
                visible_sel_text = visible_text[sel_start_in_visible:sel_end_in_visible]
                
                # 3. 测量选区起始位置在可见文本中的宽度
                visible_text_before_sel = visible_text[:sel_start_in_visible]
                
                font = Font(size=self.font_size, weight=400)
                if hasattr(context, 'measure_text'):
                    sel_start_offset_x, _ = context.measure_text(visible_text_before_sel, font)
                    sel_width, _ = context.measure_text(visible_sel_text, font)
                else:
                    # 降级：使用固定宽度
                    char_width = 10
                    sel_start_offset_x = sel_start_in_visible * char_width
                    sel_width = len(visible_sel_text) * char_width
                
                # 4. 计算选区的绝对位置（输入框左边 + padding + 选区在可见文本中的偏移）
                sel_x = self.x + self.padding_x + sel_start_offset_x
                sel_y = self.y + vertical_offset
                
                # ✅ 计算输入框的可视区域（用于裁剪）
                clip_left = self.x + self.padding_x
                clip_right = self.x + self.width - self.padding_x
                
                # ✅ 计算选中区域与可视区域的交集
                visible_sel_x = max(sel_x, clip_left)
                visible_sel_width = min(sel_x + sel_width, clip_right) - visible_sel_x
                
                # 只有当有可见部分时才绘制
                if visible_sel_width > 0:
                    sel_rect = Rect(
                        visible_sel_x,
                        sel_y,
                        visible_sel_width,
                        text_height
                    )
                    sel_color_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
                    sel_color = Color.from_rgb(*sel_color_rgb)
                    context.draw_rectangle(sel_rect, fill_color=sel_color)
            
            # 绘制文本 - 逻辑像素
            # ✅ 使用根据只读状态选择的文本颜色
            text_color_map = {
                'text_primary': DesignTokens.colors.text_primary,
                'text_regular': DesignTokens.colors.text_regular,
                'text_secondary': DesignTokens.colors.text_secondary,
            }
            text_color_rgb = DesignTokens.colors.to_rgb(text_color_map.get(text_color_name, DesignTokens.colors.text_primary))
            text_color = Color.from_rgb(*text_color_rgb)
            
            # ✅ 绘制文本到固定位置（不随 scroll_offset_x 移动）
            text_rect = Rect(
                self.x + self.padding_x,  # 固定左边界
                self.y + vertical_offset,
                visible_width,  # 固定宽度
                text_height
            )
            
            context.draw_text(
                visible_text,
                text_rect,
                font,
                text_color
            )
        
        # ✅ 绘制光标 - 逻辑像素（在所有情况下都绘制，但只读模式和有选区时不显示）
        if self.focused and self.cursor_visible and not self.readonly and not self.has_selection():
            try:
                # ✅ 计算光标在可见文本中的位置
                # 1. 计算光标相对于截取起始位置的偏移
                cursor_in_visible_text = max(0, self.cursor_pos - visible_start_index)
                
                # 2. 测量可见文本中光标前部分的宽度
                visible_text_before_cursor = visible_text[:cursor_in_visible_text]
                
                font = Font(size=self.font_size, weight=400)
                if hasattr(context, 'measure_text'):
                    cursor_offset_x, _ = context.measure_text(visible_text_before_cursor, font)
                else:
                    # 降级：使用固定宽度
                    cursor_offset_x = len(visible_text_before_cursor) * 10
                
                # 3. 计算光标的绝对位置（输入框左边 + padding + 光标在可见文本中的偏移）
                cursor_x = self.x + self.padding_x + cursor_offset_x
                cursor_y = self.y + vertical_offset
                
                # ✅ 确保光标在可视区域内
                clip_left = self.x + self.padding_x
                clip_right = self.x + self.width - self.padding_x
                cursor_x = max(clip_left, min(cursor_x, clip_right - 3))
                
                cursor_width = 3  # ✅ 增加到3像素，更容易看到
                cursor_rect = Rect(
                    cursor_x,
                    cursor_y,
                    cursor_width,
                    text_height
                )
                
                cursor_color_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
                cursor_color = Color.from_rgb(*cursor_color_rgb)
                context.draw_rectangle(cursor_rect, fill_color=cursor_color)
            except Exception as e:
                import traceback
                traceback.print_exc()


# 向后兼容：保留TextField别名
TextField = Input
