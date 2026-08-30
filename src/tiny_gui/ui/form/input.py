"""
Input 输入框组件
支持多种类型(text/password/textarea)，支持中文输入法，支持主题参数自定义
"""

from typing import Callable, Dict, Optional, Tuple, Union

from ...core import Font, Rect
from ...core.events import EventType, ImePurpose
from ...core.logger import logger
from ...core.text_utils import (
    find_next_cluster_boundary,
    find_prev_cluster_boundary,
    get_cluster_boundaries,
    snap_to_cluster_boundary,
)
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ComponentSize, InputType


class Input(Component):
    """输入框组件 - 支持多种类型(text/password/textarea)，支持中文输入法，支持主题参数自定义"""

    # 光标闪烁周期（毫秒，timer 驱动）
    _BLINK_INTERVAL_MS = 350
    _blink_timer_id: Optional[int]

    # 私有字段类型声明：property 在 __init__ 之前引用这些字段，需类级注解供 mypy 推断
    _text: str
    _input_type: InputType
    _size: ComponentSize
    _padding_x: Optional[int]
    _padding_y: Optional[int]
    _font_size: Optional[int]
    _border_radius: Optional[int]
    _ime_allowed: bool
    _ime_purpose: ImePurpose
    _show_password: bool
    _readonly: bool
    _placeholder: str
    _max_length: int
    _max_lines: int
    _min_lines: int
    _resizable: bool
    _clearable: bool
    _password_toggle: bool
    _borderless: bool

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。"""
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: {
                "height": t.height_small,
                "font_size": t.font_size_sm,
                "padding_x": t.control_padding_horizontal_sm,
            },
            ComponentSize.DEFAULT: {
                "height": t.height_default,
                "font_size": t.font_size_base,
                "padding_x": t.control_padding_horizontal,
            },
            ComponentSize.LARGE: {
                "height": t.height_large,
                "font_size": t.font_size_lg,
                "padding_x": t.control_padding_horizontal_lg,
            },
        }

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        self.request_layout()

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        if self._text == value:
            return
        self._text = value
        self._cached_content_height = 0
        self.request_layout()

    @property
    def input_type(self) -> InputType:
        return self._input_type

    @input_type.setter
    def input_type(self, value: Union[InputType, str]):
        converted = self.convert_enum(value, InputType)
        if self._input_type == converted:
            return
        self._input_type = converted
        self.password = self._input_type == InputType.PASSWORD
        self.multiline = self._input_type == InputType.TEXTAREA
        self.request_repaint()

    @property
    def effective_height(self) -> int:
        """最终高度：拖拽调整结果优先（textarea 运行时覆盖），否则按 size 档位取主题高度。"""
        if self._resize_height is not None:
            return self._resize_height
        return self._SIZE_CONFIG[self._size]["height"]

    @property
    def border_radius(self) -> int:
        if self._border_radius is not None:
            return int(self._border_radius)
        return theme_manager.current_theme.border_radius_sm

    @border_radius.setter
    def border_radius(self, value: Optional[int]):
        if self._border_radius == value:
            return
        self._border_radius = value
        self.request_repaint()

    @property
    def padding_x(self) -> Optional[int]:
        return self.effective_padding_x

    @padding_x.setter
    def padding_x(self, value: Optional[int]):
        if self._padding_x == value:
            return
        self._padding_x = value
        self.request_layout()

    @property
    def padding_y(self) -> Optional[int]:
        return self.effective_padding_y

    @padding_y.setter
    def padding_y(self, value: Optional[int]):
        if self._padding_y == value:
            return
        self._padding_y = value
        self.request_layout()

    @property
    def font_size(self) -> Optional[int]:
        return self.effective_font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        if self._font_size == value:
            return
        self._font_size = value
        self.request_layout()

    @property
    def effective_font_size(self) -> int:
        """最终字号（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return self._SIZE_CONFIG[self._size]["font_size"]

    @property
    def effective_padding_x(self) -> int:
        """最终生效的水平内边距（用户值优先于 size 档位默认值）。"""
        if self._padding_x is not None:
            return int(self._padding_x)
        return self._SIZE_CONFIG[self._size]["padding_x"]

    @property
    def effective_padding_y(self) -> int:
        """最终生效的垂直内边距（用户值优先于主题 control_padding_vertical）。"""
        return self._padding_y if self._padding_y is not None else theme_manager.current_theme.control_padding_vertical

    @property
    def ime_allowed(self) -> bool:
        return self._ime_allowed

    @ime_allowed.setter
    def ime_allowed(self, value: bool):
        if self._ime_allowed == value:
            return
        self._ime_allowed = value
        self._apply_ime_settings()

    @property
    def ime_purpose(self) -> ImePurpose:
        return self._ime_purpose

    @ime_purpose.setter
    def ime_purpose(self, value: ImePurpose):
        if self._ime_purpose == value:
            return
        self._ime_purpose = value
        self._apply_ime_settings()

    @property
    def show_password(self) -> bool:
        return self._show_password

    @show_password.setter
    def show_password(self, value: bool):
        if self._show_password == value:
            return
        self._show_password = value
        self.request_repaint()

    @property
    def readonly(self) -> bool:
        return self._readonly

    @readonly.setter
    def readonly(self, value: bool):
        if self._readonly == value:
            return
        self._readonly = value
        self.request_repaint()

    @property
    def placeholder(self) -> str:
        return self._placeholder

    @placeholder.setter
    def placeholder(self, value: str):
        if self._placeholder == value:
            return
        self._placeholder = value
        self._cached_content_height = 0
        self.request_layout()

    @property
    def max_length(self) -> int:
        return self._max_length

    @max_length.setter
    def max_length(self, value: int):
        if self._max_length == value:
            return
        self._max_length = value
        self.request_repaint()

    @property
    def max_lines(self) -> int:
        return self._max_lines

    @max_lines.setter
    def max_lines(self, value: int):
        if self._max_lines == value:
            return
        self._max_lines = value
        self.request_layout()

    @property
    def min_lines(self) -> int:
        return self._min_lines

    @min_lines.setter
    def min_lines(self, value: int):
        if self._min_lines == value:
            return
        self._min_lines = value
        self.request_layout()

    @property
    def resizable(self) -> bool:
        return self._resizable

    @resizable.setter
    def resizable(self, value: bool):
        if self._resizable == value:
            return
        self._resizable = value
        self.request_layout()

    @property
    def clearable(self) -> bool:
        return self._clearable

    @clearable.setter
    def clearable(self, value: bool):
        if self._clearable == value:
            return
        self._clearable = value
        self.request_repaint()

    @property
    def password_toggle(self) -> bool:
        return self._password_toggle

    @password_toggle.setter
    def password_toggle(self, value: bool):
        if self._password_toggle == value:
            return
        self._password_toggle = value
        self.request_repaint()

    @property
    def borderless(self) -> bool:
        return self._borderless

    @borderless.setter
    def borderless(self, value: bool):
        if self._borderless == value:
            return
        self._borderless = value
        self.request_repaint()

    def __init__(
        self,
        text: str = "",
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        placeholder: str = "",
        font_size: Optional[int] = None,
        max_length: int = 0,
        max_lines: int = 0,
        min_lines: int = 1,
        resizable: bool = False,
        on_change: Optional[Callable] = None,
        input_type: Union[InputType, str] = InputType.TEXT,
        padding_x: Optional[int] = None,
        padding_y: Optional[int] = None,
        border_radius: Optional[int] = None,
        readonly: bool = False,
        enabled: bool = True,
        clearable: bool = False,
        show_password: bool = False,
        password_toggle: bool = False,
        on_submit: Optional[Callable] = None,
        borderless: bool = False,
        **kwargs,
    ):
        """
        Args:
            text: 输入框文本
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），决定高度/字号/水平内边距的默认值
            placeholder: 占位提示文本
            font_size: 字体大小（None 使用 size 档位默认值）
            max_length: 最大字符长度（0 表示不限制）
            max_lines: 最大行数（多行模式，0 表示不限制）
            min_lines: 最小行数（多行模式）
            resizable: 是否允许拖拽调整高度（多行模式）
            on_change: 文本变化回调函数
            input_type: 输入类型，可选 InputType.TEXT / InputType.PASSWORD / InputType.TEXTAREA
            padding_x: 水平内边距（None 时使用 size 档位默认值）
            padding_y: 垂直内边距（None 时使用主题 control_padding_vertical）
            border_radius: 边框圆角（None 使用默认值）
            readonly: 是否只读
            enabled: 是否启用
            clearable: 是否显示清空按钮
            show_password: 是否显示密码明文
            password_toggle: 是否显示密码切换按钮
            on_submit: 回车提交回调函数
            borderless: 是否无边框
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._resize_dragging = False
        self._resize_start_height: float = 0
        self._resize_start_mouse_y: float = 0
        self._resize_height: Optional[int] = None
        self.on_change = on_change
        self.on_submit = on_submit
        # password/multiline 是 input_type setter 维护的派生标志，先给默认值
        self.password = False
        self.multiline = False
        # 以下 setter 均有相等性守卫（守卫会先读字段），需前置初始化
        self._max_length = 0
        self._text = ""
        self._input_type = InputType.TEXT
        self._size = ComponentSize.DEFAULT
        self._border_radius = None
        self._padding_x = None
        self._padding_y = None
        self._font_size = None
        self._ime_allowed = False
        self._ime_purpose = ImePurpose.NORMAL
        self._show_password = False
        self._readonly = False
        self._placeholder = ""
        self._max_lines = 0
        self._min_lines = 1
        self._resizable = False
        self._clearable = False
        self._password_toggle = False
        self._borderless = False

        # property 参数走 setter
        self.enabled = enabled
        self.readonly = readonly
        self.placeholder = placeholder
        self.max_length = max_length
        self.max_lines = max_lines
        self.min_lines = min_lines
        self.resizable = resizable
        self.clearable = clearable
        self.password_toggle = password_toggle
        self.borderless = borderless
        self.text = text
        self.size = self.convert_enum(size, ComponentSize)
        self.input_type = self.convert_enum(input_type, InputType)  # setter 会同步设置 password/multiline
        self.padding_x = padding_x
        self.padding_y = padding_y
        self.font_size = font_size
        # border_radius=None 时走 property 动态回退（主题切换安全）
        self._border_radius = border_radius
        self.show_password = show_password

        self.cursor_pos = len(str(self.text))
        self.cursor_visible = True
        self._blink_timer_id = None

        self.selection_start = -1
        self.selection_end = -1

        self._is_dragging = False
        self._drag_start_pos: float = 0
        self._is_scrollbar_dragging = False
        self._scrollbar_drag_start_offset: float = 0
        self._scrollbar_drag_start_pos: float = 0
        self._scrollbar_hovered = False

        self._ime_composing = False
        self._ime_composition_text = ""
        self._ime_end_time: float = 0
        self._ime_allowed = True
        self._ime_purpose = ImePurpose.NORMAL

        self.scroll_offset_x: float = 0
        self.scroll_offset_y: float = 0
        self._line_height = 0

        self.focused = False

        self._cached_content_height = 0

        self._scrollbar = None
        if self.multiline:
            from ..layouts.scrollbar import Scrollbar

            self._scrollbar = Scrollbar(
                orientation="vertical",
                mode="thumb_only",
                scroll_offset=0,
                max_scroll=0,
                viewport_size=0,
                content_size=0,
                on_scroll=self._on_scrollbar_scroll,
            )
            self.add_child(self._scrollbar)

        if self.password_toggle and self.password and not show_password:
            self._show_password = False
        self._clear_btn_hovered = False
        self._toggle_btn_hovered = False
        self._resize_handle_hovered = False
        self._auto_scroll_to_cursor = True
        self._last_cursor_pos = self.cursor_pos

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
        self.on(EventType.MOUSE_DOUBLE_CLICK, lambda e: self._handle_double_click(e))
        self.on(EventType.MOUSE_TRIPLE_CLICK, lambda e: self._handle_triple_click(e))
        self.on(EventType.MOUSE_WHEEL, lambda e: self._handle_mouse_wheel(e))
        self.on(EventType.FOCUS_IN, lambda e: self._on_focus_internal())
        self.on(EventType.FOCUS_OUT, lambda e: self._on_blur_internal())

        # ✅ 双击/三击由框架合成事件处理，不再需要自行计时

    def _on_focus_internal(self):
        """焦点获得时的内部状态处理 + 用户回调"""
        self.focused = True
        self.request_repaint()
        self._set_ime_window_position()
        self._start_cursor_blink()
        self._apply_ime_settings()
        if self.on_focus:
            self.on_focus()

    def _on_blur_internal(self):
        """焦点失去时的内部状态处理 + 用户回调"""
        self.focused = False
        self._stop_cursor_blink()
        self.selection_start = -1
        self.selection_end = -1
        self.request_repaint()
        if self.on_blur:
            self.on_blur()

    def set_focus(self, focused: bool = True):
        """设置焦点状态

        Args:
            focused: True 请求焦点，False 取消焦点
        """
        if focused:
            root = self.get_root_window()
            if root is not None:
                root.focus_manager.request_focus(self)
            self._on_focus_internal()
        else:
            root = self.get_root_window()
            if root is not None:
                if root.focus_manager.get_focused() is self:
                    root.focus_manager.clear_focus()
            self._on_blur_internal()

    def _apply_ime_settings(self):
        """应用 IME 设置到窗口（UI Window 已提供 set_ime_allowed / set_ime_purpose）"""
        window = self.get_root_window()
        if not window:
            return
        if hasattr(window, "set_ime_allowed"):
            window.set_ime_allowed(self._ime_allowed)
        if hasattr(window, "set_ime_purpose"):
            window.set_ime_purpose(self._ime_purpose)

    def _get_visible_text_segment(
        self, context, text: str, scroll_offset: float, visible_width: float, return_start_index: bool = False
    ):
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
        if hasattr(context, "measure_text_cumulative"):
            font = Font(size=self.effective_font_size, weight=400)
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
        return str(self.text)

    def _get_display_text(self) -> str:
        """获取显示文本（密码模式下返回掩码）"""
        actual_text = self._get_text()

        if self.password and not self._show_password:
            return "•" * len(actual_text)

        return actual_text

    def _set_text(self, new_text: str):
        """设置文本"""
        self.text = new_text

    def _calc_line_height(self) -> int:
        return self._line_height if self._line_height > 0 else self.effective_font_size + 2

    def _calc_display_lines(self) -> int:
        lines = self._get_text().split("\n") if self._get_text() else [""]
        line_count = len(lines)
        if self.max_lines > 0:
            line_count = min(line_count, self.max_lines)
        return max(line_count, self.min_lines)

    def get_preferred_size(self) -> Tuple[float, float]:
        width = self.width if hasattr(self, "width") and self.width > 0 else 200
        if self.multiline:
            line_height = self._calc_line_height()
            display_lines = self._calc_display_lines()
            auto_height = display_lines * line_height + self.effective_padding_y * 2
            if self._resize_height is not None:
                auto_height = max(auto_height, self._resize_height)
            return (width, auto_height)
        return (width, self.effective_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        if self.multiline and self.resizable:
            self.height = max(constraints.min_height, pref_h)
        else:
            self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def _handle_mouse_down(self, event):
        if hasattr(event, "mouse") and event.mouse:
            if not self.enabled:
                return
            if self.hit_test(event.mouse.x, event.mouse.y):
                button = event.mouse.button if hasattr(event.mouse, "button") else "left"
                shift = event.mouse.shift if hasattr(event.mouse, "shift") else False

                rel_x, rel_y = event.local_x, event.local_y

                if button == "left":
                    if self.clearable and self._get_text() and self._hit_clear_button(rel_x, rel_y):
                        self._clear_text()
                        return
                    if self.password_toggle and self.password and self._hit_toggle_button(rel_x, rel_y):
                        self._show_password = not self._show_password
                        self.request_repaint()
                        return
                    if self.multiline and self.resizable and self._hit_resize_handle(rel_x, rel_y):
                        self._resize_dragging = True
                        self._resize_start_height = self.height
                        self._resize_start_mouse_y = event.mouse.y
                        window = self.get_root_window()
                        if window:
                            window.focus_manager.request_mouse_capture(self)
                        return

                if button == "left" and self.multiline and self._scrollbar:
                    if self._hit_scrollbar(rel_x, rel_y):
                        self._handle_scrollbar_click(rel_x, rel_y)
                        event.stop_propagation()
                        return

                if self.multiline:
                    new_pos = self._get_cursor_pos_from_xy(rel_x, rel_y)
                else:
                    new_pos = self._get_cursor_pos_from_x(rel_x)

                if button == "right":
                    window = self.get_root_window()
                    if not self.has_selection():
                        self.cursor_pos = new_pos
                    focus_manager = window.focus_manager if window else None
                    if focus_manager:
                        focus_manager.request_focus(self)
                elif shift and self.focused:
                    if not self.has_selection():
                        self.selection_start = self.cursor_pos
                    self.selection_end = new_pos
                    self.cursor_pos = new_pos
                    window = self.get_root_window()
                    focus_manager = window.focus_manager if window else None
                    if focus_manager:
                        focus_manager.request_focus(self)
                else:
                    window = self.get_root_window()
                    self._is_dragging = not self.readonly
                    if not self.readonly:
                        focus_manager = window.focus_manager if window else None
                        if focus_manager:
                            focus_manager.request_mouse_capture(self)
                    self._drag_start_pos = new_pos
                    self.cursor_pos = new_pos
                    self.selection_start = -1
                    self.selection_end = -1
                    focus_manager = window.focus_manager if window else None
                    if focus_manager:
                        focus_manager.request_focus(self)
            else:
                if self.focused:
                    self.focused = False
                    self._stop_cursor_blink()
                    self.request_repaint()

    def _handle_mouse_move(self, event):
        if hasattr(event, "mouse") and event.mouse:
            rel_x, rel_y = event.local_x, event.local_y

            clear_hovered = self.clearable and self._get_text() and self._hit_clear_button(rel_x, rel_y)
            toggle_hovered = self.password_toggle and self.password and self._hit_toggle_button(rel_x, rel_y)
            resize_hovered = self.multiline and self.resizable and self._hit_resize_handle(rel_x, rel_y)
            sb_hovered = self.multiline and self._scrollbar and self._hit_scrollbar(rel_x, rel_y)
            any_hovered = clear_hovered or toggle_hovered or resize_hovered or sb_hovered
            prev_hovered = (
                self._clear_btn_hovered
                or self._toggle_btn_hovered
                or self._resize_handle_hovered
                or self._scrollbar_hovered
            )
            if any_hovered != prev_hovered:
                self._clear_btn_hovered = bool(clear_hovered)
                self._toggle_btn_hovered = bool(toggle_hovered)
                self._resize_handle_hovered = bool(resize_hovered)
                self._scrollbar_hovered = bool(sb_hovered)
                if resize_hovered:
                    self.set_cursor(CursorType.SIZE_NS)
                elif clear_hovered or toggle_hovered:
                    self.set_cursor(CursorType.HAND)
                elif sb_hovered:
                    self.set_cursor(CursorType.ARROW)
                else:
                    self.set_cursor(CursorType.IBEAM)
                self.request_repaint()

        if self._resize_dragging:
            self._handle_resize_drag(event)
            return

        if self._is_scrollbar_dragging:
            self._handle_scrollbar_drag(event)
            return

        if not self._is_dragging:
            return

        if hasattr(event, "mouse") and event.mouse:
            rel_x, rel_y = event.local_x, event.local_y

            scroll_speed = 5
            auto_scrolled = False

            if self.multiline:
                content_height = self._get_content_height()
                visible_height = max(self.effective_font_size, self.height - self.effective_padding_y * 2)
                max_scroll_y = max(0, content_height - visible_height)
                if rel_y < self.effective_padding_y and self.scroll_offset_y > 0:
                    self._auto_scroll_to_cursor = False
                    self.scroll_offset_y = max(0, self.scroll_offset_y - scroll_speed)
                    auto_scrolled = True
                elif rel_y > self.height - self.effective_padding_y and self.scroll_offset_y < max_scroll_y:
                    self._auto_scroll_to_cursor = False
                    self.scroll_offset_y = min(max_scroll_y, self.scroll_offset_y + scroll_speed)
                    auto_scrolled = True

            if not self.multiline:
                if rel_x < 0:
                    if self.scroll_offset_x > 0:
                        self.scroll_offset_x = max(0, self.scroll_offset_x - scroll_speed)
                        auto_scrolled = True
                elif rel_x > self.width:
                    text_str = self._get_text()
                    font = Font(size=self.effective_font_size, weight=400)
                    if hasattr(event, "_context"):
                        total_width, _ = event._context.measure_text(text_str, font)
                    else:
                        total_width = len(text_str) * 10
                    max_scroll = max(0, total_width + self.effective_padding_x - (self.width - self.effective_padding_x))
                    if self.scroll_offset_x < max_scroll:
                        self.scroll_offset_x = min(max_scroll, self.scroll_offset_x + scroll_speed)
                        auto_scrolled = True

            clamped_rel_x = max(0, min(rel_x, self.width))
            clamped_rel_y = max(0, min(rel_y, self.height)) if rel_y else 0
            if self.multiline:
                current_pos = self._get_cursor_pos_from_xy(clamped_rel_x, clamped_rel_y)
            else:
                current_pos = self._get_cursor_pos_from_x(clamped_rel_x)

            if current_pos != self._drag_start_pos:
                self.selection_start = int(min(self._drag_start_pos, current_pos))
                self.selection_end = int(max(self._drag_start_pos, current_pos))
                self.cursor_pos = int(current_pos)
            else:
                self.selection_start = -1
                self.selection_end = -1

            if auto_scrolled or current_pos != self._drag_start_pos:
                self.request_repaint()

    def _handle_mouse_up(self, event):
        self._is_dragging = False
        self._is_scrollbar_dragging = False
        self._resize_dragging = False

        window = self.get_root_window()
        if window:
            window.focus_manager.release_mouse_capture(self)

    def _get_content_height(self):
        if self._cached_content_height > 0:
            return self._cached_content_height
        lines = self._get_text().split("\n") if self._get_text() else [""]
        return len(lines) * self._calc_line_height()

    def _wrap_logical_line(self, line_text, line_start_pos, visible_width, font, context):
        if not line_text:
            return [{"text": "", "char_start": line_start_pos, "char_end": line_start_pos + 1}]

        result = []
        pos = 0
        text_len = len(line_text)

        while pos < text_len:
            low = pos
            high = text_len
            while low < high:
                mid = (low + high + 1) // 2
                segment = line_text[pos:mid]
                if hasattr(context, "measure_text"):
                    w, _ = context.measure_text(segment, font)
                else:
                    w = len(segment) * 10
                if w <= visible_width:
                    low = mid
                else:
                    high = mid - 1

            if low == pos and pos < text_len:
                low = pos + 1

            segment = line_text[pos:low]
            result.append({"text": segment, "char_start": line_start_pos + pos, "char_end": line_start_pos + low})
            pos = low

        return result

    def _get_wrapped_lines(self, full_text, visible_width, font, context):
        if not full_text:
            return [{"line_index": 0, "logical_idx": 0, "text": "", "char_start": 0, "char_end": 0}]

        logical_lines = full_text.split("\n")
        result = []
        visual_idx = 0
        cumulative = 0

        for logical_idx, logical_line in enumerate(logical_lines):
            line_start = cumulative
            wrapped = self._wrap_logical_line(logical_line, line_start, visible_width, font, context)
            for item in wrapped:
                item["line_index"] = visual_idx
                item["logical_idx"] = logical_idx
                result.append(item)
                visual_idx += 1
            cumulative += len(logical_line) + 1

        return result

    def _btn_size(self) -> int:
        return max(14, self.effective_font_size)

    def _btn_margin(self) -> int:
        return self.effective_padding_x // 2

    def _hit_clear_button(self, rel_x: float, rel_y: float) -> bool:
        btn_size = self._btn_size()
        margin = self._btn_margin()
        btn_x = self.width - margin - btn_size
        btn_y = (self.height - btn_size) // 2
        return btn_x <= rel_x <= btn_x + btn_size and btn_y <= rel_y <= btn_y + btn_size

    def _hit_toggle_button(self, rel_x: float, rel_y: float) -> bool:
        btn_size = self._btn_size()
        margin = self._btn_margin()
        if self.clearable and self._get_text():
            btn_x = self.width - margin * 2 - btn_size * 2
        else:
            btn_x = self.width - margin - btn_size
        btn_y = (self.height - btn_size) // 2
        return btn_x <= rel_x <= btn_x + btn_size and btn_y <= rel_y <= btn_y + btn_size
    def _clear_text(self):
        if self.readonly:
            return
        self.text = ""
        self.cursor_pos = 0
        self.selection_start = -1
        self.selection_end = -1
        self._cached_content_height = 0
        if self.on_change:
            try:
                self.on_change("")
            except Exception:
                logger.warning("[Input] on_change('') 回调异常", exc_info=True)
        self.request_layout()
        self.request_repaint()

    def _handle_double_click(self, event):
        """处理双击 - 选中单词"""
        if not self.hit_test(event.mouse.x, event.mouse.y):
            return
        mouse_data = event.get_data()
        if not mouse_data:
            return
        rel_x, rel_y = event.local_x, event.local_y
        new_pos = self._get_cursor_pos_from_xy(rel_x, rel_y)
        self._select_word_at(new_pos)
        window = self.get_root_window()
        if window:
            window.focus_manager.request_focus(self)

    def _handle_triple_click(self, event):
        """处理三击 - 全选"""
        if not self.hit_test(event.mouse.x, event.mouse.y):
            return
        self._select_all()
        window = self.get_root_window()
        if window:
            window.focus_manager.request_focus(self)

    def _handle_mouse_wheel(self, event):
        if not self.multiline:
            return
        if hasattr(event, "mouse") and event.mouse:
            if self.hit_test(event.mouse.x, event.mouse.y):
                delta = event.mouse.wheel_delta if hasattr(event.mouse, "wheel_delta") else 0
                content_height = self._get_content_height()
                visible_height = max(self.effective_font_size, self.height - self.effective_padding_y * 2)
                max_scroll_y = max(0, content_height - visible_height)
                if max_scroll_y > 0:
                    self._auto_scroll_to_cursor = False
                    # 归一化滚轮步进（±120/格 → 2 行字高/格），避免一步滚到顶/底
                    scroll_step = int(delta / 120 * (self.effective_font_size * 2))
                    self.scroll_offset_y = max(0, min(max_scroll_y, self.scroll_offset_y - scroll_step))
                    if self._scrollbar:
                        self._scrollbar.notify_scroll_active()
                    self.request_repaint()
                    event.stop_propagation()

    def _handle_mouse_enter(self, event):
        """处理鼠标移入事件"""
        if self.enabled:
            self.set_cursor(CursorType.IBEAM)
        else:
            self.set_cursor(CursorType.NO)

    def _handle_mouse_leave(self, event):
        """处理鼠标移出事件"""
        self.set_cursor(CursorType.ARROW)  # 恢复默认箭头光标

    def _handle_key_down(self, event):
        """处理键盘输入"""
        if not self.enabled or not self.focused or not hasattr(event, "key"):
            return

        key_data = event.key
        key_name = key_data.key_name
        shift = key_data.shift
        ctrl = key_data.ctrl

        # 处理特殊键
        if key_name == "Backspace":
            self._handle_backspace()
        elif key_name == "Delete":
            self._handle_delete()
        elif key_name == "ArrowLeft":
            self._move_cursor_left(shift)
        elif key_name == "ArrowRight":
            self._move_cursor_right(shift)
        elif key_name == "ArrowUp" and self.multiline:
            self._move_cursor_up()
        elif key_name == "ArrowDown" and self.multiline:
            self._move_cursor_down()
        elif key_name == "Home":
            self._move_cursor_home(shift)
        elif key_name == "End":
            self._move_cursor_end(shift)
        elif key_name == "A" and ctrl:  # Ctrl+A 全选
            self._select_all()
        elif key_name == "C" and ctrl:  # Ctrl+C 复制
            self._copy_to_clipboard()
        elif key_name == "V" and ctrl:  # Ctrl+V 粘贴
            self._paste_from_clipboard()
        elif key_name == "X" and ctrl:  # Ctrl+X 剪切
            self._cut_to_clipboard()
        elif key_name == "Enter":
            if self.multiline and not self.readonly:
                self._insert_text("\n")
            elif not self.multiline and self.on_submit:
                try:
                    self.on_submit(self._get_text())
                except Exception:
                    logger.warning("[Input] on_submit 回调异常", exc_info=True)

        # 更新 IME 窗口位置
        self._set_ime_window_position()

        self.request_repaint()

    def _handle_ime_composition(self, composition_text: str):
        """处理 IME 组合文本（中文输入法）"""
        if self.readonly or not self.enabled:
            return
        self._ime_composing = True
        self._ime_composition_text = composition_text

        # ✅ 更新 IME 窗口位置
        self._set_ime_window_position()

        self.request_repaint()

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

        self.request_repaint()

    def _handle_ime_end_composition(self):
        """处理 IME 结束组合（无文字提交，如按 Escape 取消）"""
        import time

        self._ime_composing = False
        self._ime_composition_text = ""
        self._ime_end_time = time.time()
        self.request_repaint()

    def _insert_text(self, text: str):
        """插入文本（统一方法，用于单个字符和IME）"""
        if self.readonly or not self.enabled:
            return

        if not text:
            return

        current_text = self._get_text()

        # 检查长度限制
        if self.max_length > 0 and len(current_text) + len(text) > self.max_length:
            text = text[: self.max_length - len(current_text)]
            if not text:
                return

        # 如果有选中文本，先删除
        if self.has_selection():
            self._delete_selection()
            current_text = self._get_text()

        # 插入文本
        new_text = current_text[: self.cursor_pos] + text + current_text[self.cursor_pos :]
        self._set_text(new_text)
        self.cursor_pos += len(text)

        # 触发回调
        if self.on_change:
            try:
                self.on_change(new_text)
            except Exception:
                pass  # 静默处理回调错误

        # 标记布局为脏（因为文本长度改变）
        self.request_layout()

        # 触发重绘
        self.request_repaint()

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

        # ✅ 只读模式下不允许输入
        if self.readonly:
            return False

        # 如果正在 IME 组合，忽略 WM_CHAR 消息（由 IME 完成事件处理）
        if hasattr(self, "_ime_composing") and self._ime_composing:
            return True  # 已处理，但不执行任何操作

        # 如果 IME 刚结束（100ms 内），忽略 WM_CHAR 避免重复
        if hasattr(self, "_ime_end_time") and self._ime_end_time > 0:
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

            # 设置 IME 窗口位置（内部有窗口/句柄守卫）
            self._set_ime_window_position()

            self.request_repaint()
            return True
        except Exception:
            logger.error("[Input] _handle_ime_composition_end 处理 IME 结果失败", exc_info=True)
            return False

    def _notify_change_and_repaint(self, new_text: str):
        """通知文本变化并触发重绘（统一方法）"""
        # 触发回调
        if self.on_change:
            try:
                self.on_change(new_text)
            except Exception:
                logger.warning("[Input] on_change 回调异常", exc_info=True)

        # 标记布局为脏（因为文本长度改变）
        self.request_layout()

        # 触发重绘
        self.request_repaint()

    def _select_word_at(self, pos: int):
        """选中光标位置的单词（对齐到簇边界）"""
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

        # ✅ 对齐到簇边界
        boundaries = get_cluster_boundaries(text)
        self.selection_start = snap_to_cluster_boundary(start, boundaries)
        self.selection_end = snap_to_cluster_boundary(end, boundaries)
        self.cursor_pos = self.selection_end

        self.request_repaint()

    def _handle_backspace(self):
        """处理退格键（按簇删除）"""
        if self.readonly:
            return

        current_text = self._get_text()
        if self.has_selection():
            self._delete_selection()
        elif self.cursor_pos > 0:
            prev_boundary = find_prev_cluster_boundary(current_text, self.cursor_pos)
            new_text = current_text[:prev_boundary] + current_text[self.cursor_pos :]
            self._set_text(new_text)
            self.cursor_pos = prev_boundary
            self._notify_change_and_repaint(new_text)

    def _handle_delete(self):
        """处理删除键（按簇删除）"""
        if self.readonly:
            return

        current_text = self._get_text()
        if self.has_selection():
            self._delete_selection()
        elif self.cursor_pos < len(current_text):
            next_boundary = find_next_cluster_boundary(current_text, self.cursor_pos)
            new_text = current_text[: self.cursor_pos] + current_text[next_boundary:]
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
        """光标左移一个簇，shift=True时扩展选择"""
        if self.cursor_pos > 0:
            new_pos = find_prev_cluster_boundary(self._get_text(), self.cursor_pos)

            if shift:
                if not self.has_selection():
                    self.selection_start = self.cursor_pos
                self.cursor_pos = new_pos
                self.selection_end = self.cursor_pos
            else:
                if self.has_selection():
                    self.cursor_pos = min(self.selection_start, self.selection_end)
                    self.selection_start = -1
                    self.selection_end = -1
                else:
                    self.cursor_pos = new_pos
            self.request_repaint()

    def _move_cursor_right(self, shift: bool = False):
        """光标右移一个簇，shift=True时扩展选择"""
        text_str = self._get_text()
        if self.cursor_pos < len(text_str):
            new_pos = find_next_cluster_boundary(text_str, self.cursor_pos)

            if shift:
                if not self.has_selection():
                    self.selection_start = self.cursor_pos
                self.cursor_pos = new_pos
                self.selection_end = self.cursor_pos
            else:
                if self.has_selection():
                    self.cursor_pos = max(self.selection_start, self.selection_end)
                    self.selection_start = -1
                    self.selection_end = -1
                else:
                    self.cursor_pos = new_pos
            self.request_repaint()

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
        self.request_repaint()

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
        self.request_repaint()

    def _move_cursor_up(self):
        """多行模式：移动光标到上一视觉行（支持自动换行）"""
        full_text = self._get_text()
        if not full_text:
            self.cursor_pos = 0
            self.selection_start = -1
            self.selection_end = -1
            self.request_repaint()
            return

        context_found = False
        with self.measure_context() as context:
            if context is not None:
                context_found = True
                font = Font(size=self.effective_font_size, weight=400)
                visible_width = max(1, self.width - self.effective_padding_x * 2)
                wrapped_lines = self._get_wrapped_lines(full_text, visible_width, font, context)
                visual_line_idx, col_idx = self._get_cursor_visual_line_col(wrapped_lines)
                if visual_line_idx <= 0:
                    self.cursor_pos = 0
                else:
                    prev = wrapped_lines[visual_line_idx - 1]
                    new_col = min(col_idx, len(prev["text"]))
                    self.cursor_pos = prev["char_start"] + new_col

        if not context_found:
            line_idx, col_idx = self._get_cursor_line_and_col()
            if line_idx <= 0:
                self.cursor_pos = 0
            else:
                lines = full_text.split("\n")
                prev_line_len = len(lines[line_idx - 1])
                new_col = min(col_idx, prev_line_len)
                char_positions = [0]
                cumulative = 0
                for line in lines:
                    cumulative += len(line) + 1
                    char_positions.append(cumulative)
                prev_line_start = char_positions[line_idx - 1]
                self.cursor_pos = prev_line_start + new_col
        self.selection_start = -1
        self.selection_end = -1
        self.request_repaint()

    def _move_cursor_down(self):
        """多行模式：移动光标到下一视觉行（支持自动换行）"""
        full_text = self._get_text()
        if not full_text:
            self.cursor_pos = 0
            self.selection_start = -1
            self.selection_end = -1
            self.request_repaint()
            return

        context_found = False
        with self.measure_context() as context:
            if context is not None:
                context_found = True
                font = Font(size=self.effective_font_size, weight=400)
                visible_width = max(1, self.width - self.effective_padding_x * 2)
                wrapped_lines = self._get_wrapped_lines(full_text, visible_width, font, context)
                visual_line_idx, col_idx = self._get_cursor_visual_line_col(wrapped_lines)
                if visual_line_idx >= len(wrapped_lines) - 1:
                    self.cursor_pos = len(full_text)
                else:
                    nxt = wrapped_lines[visual_line_idx + 1]
                    new_col = min(col_idx, len(nxt["text"]))
                    self.cursor_pos = nxt["char_start"] + new_col

        if not context_found:
            line_idx, col_idx = self._get_cursor_line_and_col()
            lines = full_text.split("\n")
            if line_idx >= len(lines) - 1:
                self.cursor_pos = len(full_text)
            else:
                next_line_len = len(lines[line_idx + 1])
                new_col = min(col_idx, next_line_len)
                char_positions = [0]
                cumulative = 0
                for line in lines:
                    cumulative += len(line) + 1
                    char_positions.append(cumulative)
                next_line_start = char_positions[line_idx + 1]
                self.cursor_pos = next_line_start + new_col
        self.selection_start = -1
        self.selection_end = -1
        self.request_repaint()

    def _select_all(self):
        """全选"""
        text_len = len(self._get_text())
        if text_len > 0:
            self.selection_start = 0
            self.selection_end = text_len
            self.cursor_pos = text_len
            self.request_repaint()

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
            from ...platform import get_system

            get_system().clipboard.set_text(selected_text)

    def _paste_from_clipboard(self):
        """从剪贴板粘贴文本"""
        # ✅ 只读模式下不允许修改
        if self.readonly:
            return

        from ...platform import get_system

        # 获取剪贴板文本
        text = get_system().clipboard.get_text()
        if not text:
            return

        # 如果有选中文本，先删除
        if self.has_selection():
            self._delete_selection()

        # 插入文本
        current_text = self._get_text()
        if self.max_length > 0 and len(current_text) + len(text) > self.max_length:
            text = text[: self.max_length - len(current_text)]

        new_text = current_text[: self.cursor_pos] + text + current_text[self.cursor_pos :]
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

    def _get_cursor_pos_from_xy(self, x: int, y: int) -> int:
        """根据 (x, y) 坐标计算光标位置（textarea 多行，支持自动换行，对齐到簇边界）"""
        full_text = self._get_text()
        if not full_text:
            return 0

        line_height = max(1, self._line_height) if self._line_height > 0 else self.effective_font_size + 2
        visible_width = max(1, self.width - self.effective_padding_x * 2)

        content_y = y - self.effective_padding_y + self.scroll_offset_y
        visual_line_index = max(0, int(content_y // line_height))

        with self.measure_context() as context:
            if context is not None:
                font = Font(size=self.effective_font_size, weight=400)
                wrapped_lines = self._get_wrapped_lines(full_text, visible_width, font, context)

                if visual_line_index >= len(wrapped_lines):
                    visual_line_index = len(wrapped_lines) - 1

                wl = wrapped_lines[visual_line_index]
                line_text = wl["text"]

                click_offset = x - self.effective_padding_x + self.scroll_offset_x

                if click_offset <= 0:
                    raw_pos = wl["char_start"]
                else:
                    raw_pos = wl["char_end"]
                    widths = context.measure_text_cumulative(line_text, font)
                    last_width_idx = len(widths) - 1
                    for char_index in range(len(line_text)):
                        char_start = widths[char_index] if char_index < len(widths) else widths[last_width_idx]
                        char_end = widths[char_index + 1] if char_index + 1 < len(widths) else widths[last_width_idx]
                        char_mid = (char_start + char_end) / 2
                        if click_offset < char_mid:
                            raw_pos = wl["char_start"] + char_index
                            break

                # ✅ 对齐到簇边界
                boundaries = get_cluster_boundaries(full_text)
                return snap_to_cluster_boundary(raw_pos, boundaries)

        lines = full_text.split("\n")
        if visual_line_index >= len(lines):
            visual_line_index = len(lines) - 1

        char_positions = [0]
        cumulative = 0
        for line in lines:
            cumulative += len(line) + 1
            char_positions.append(cumulative)

        line_start_pos = char_positions[visual_line_index]
        current_line = lines[visual_line_index]
        click_offset = x - self.effective_padding_x + self.scroll_offset_x

        if click_offset <= 0:
            return line_start_pos

        estimated_col = int(click_offset / 10)
        estimated_col = min(estimated_col, len(current_line))
        return line_start_pos + estimated_col

    def _get_cursor_pos_from_x(self, x: int) -> int:
        """根据 x 坐标计算光标位置（使用精确测量，对齐到簇边界）- x是逻辑像素"""
        text_str = self._get_text()

        # 如果没有文本，光标在开头
        if not text_str:
            return 0

        # ✅ 计算点击位置相对于文本区域的偏移（考虑 scroll_offset_x）
        # x 是相对于 Input 的坐标，需要加上 scroll_offset_x 才能得到相对于文本的坐标
        click_offset = x - self.effective_padding_x + self.scroll_offset_x

        # 如果点击位置在文本开始之前
        if click_offset <= 0:
            return 0

        with self.measure_context() as context:
            if context is not None:
                # ✅ 字体大小使用逻辑像素
                font = Font(size=self.effective_font_size, weight=400)
                widths = context.measure_text_cumulative(text_str, font)

                # 遍历每个字符位置，找到点击位置落在哪个字符内部
                raw_pos = len(text_str)
                last_width_idx = len(widths) - 1
                for i in range(len(text_str)):
                    char_start = widths[i] if i < len(widths) else widths[last_width_idx]
                    char_end = widths[i + 1] if i + 1 < len(widths) else widths[last_width_idx]
                    char_mid = (char_start + char_end) / 2

                    if click_offset < char_start:
                        raw_pos = i
                        break

                    if click_offset <= char_end:
                        if click_offset < char_mid:
                            raw_pos = i
                        else:
                            raw_pos = i + 1
                        break

                # ✅ 对齐到簇边界
                boundaries = get_cluster_boundaries(text_str)
                return snap_to_cluster_boundary(raw_pos, boundaries)

        # 降级方案：使用固定宽度估算（逻辑像素）
        char_width = 10
        pos = max(0, min(len(text_str), (x - self.effective_padding_x) // char_width))
        return pos

    def _get_cursor_line_and_col(self) -> Tuple[int, int]:
        """返回光标所在的行号和列号 (line_index, col_index)，用于 textarea"""
        full_text = self._get_text()
        text_before_cursor = full_text[: self.cursor_pos]
        line_index = text_before_cursor.count("\n")
        last_newline = text_before_cursor.rfind("\n")
        col_index = self.cursor_pos - (last_newline + 1) if last_newline >= 0 else self.cursor_pos
        return line_index, col_index

    def _get_cursor_visual_line_col(self, wrapped_lines) -> Tuple[int, int]:
        """根据 wrapped_lines 返回光标所在的视觉行和列"""
        matched_line = None
        for wl in wrapped_lines:
            if wl["char_start"] <= self.cursor_pos < wl["char_end"]:
                return wl["line_index"], self.cursor_pos - wl["char_start"]
            if self.cursor_pos == wl["char_end"] and self.cursor_pos != wl["char_start"]:
                matched_line = wl
        if matched_line:
            return matched_line["line_index"], len(matched_line["text"])
        if wrapped_lines:
            last = wrapped_lines[-1]
            return last["line_index"], self.cursor_pos - last["char_start"]
        return 0, 0

    def _get_cursor_x_position(self, context: Optional["IGraphicsContext"] = None) -> int:
        # 多行模式：只测量当前视觉行光标前的文本
        if self.multiline:
            full_text = self._get_text()
            if context and hasattr(context, "measure_text"):
                font = Font(size=self.effective_font_size, weight=400)
                visible_width = max(1, self.width - self.effective_padding_x * 2)
                wrapped_lines = self._get_wrapped_lines(full_text, visible_width, font, context)
                visual_idx, col_idx = self._get_cursor_visual_line_col(wrapped_lines)
                if visual_idx < len(wrapped_lines):
                    current_line_text = wrapped_lines[visual_idx]["text"][:col_idx]
                    text_width, _ = context.measure_text(current_line_text, font)
                    return self.effective_padding_x + text_width
                return self.effective_padding_x

            line_idx, col_idx = self._get_cursor_line_and_col()
            lines = full_text.split("\n") if full_text else [""]
            if line_idx < len(lines):
                current_line_text = lines[line_idx][:col_idx]
                if context and hasattr(context, "measure_text"):
                    font = Font(size=self.effective_font_size, weight=400)
                    text_width, _ = context.measure_text(current_line_text, font)
                    return self.effective_padding_x + text_width
                return self.effective_padding_x + len(current_line_text) * 10
            return self.effective_padding_x

        # ✅ 获取显示文本（密码模式下是圆点）
        """
        精确计算光标的 x 坐标（逻辑像素）

        Args:
            context: 图形上下文（可选，用于精确测量）

        Returns:
            光标的 x 坐标（相对于输入框，逻辑像素）
        """
        display_text = self._get_display_text()

        # ✅ 如果光标在开头，直接返回 padding（逻辑像素）
        if self.cursor_pos == 0:
            return self.effective_padding_x

        # ✅ 测量光标前的显示文本宽度（密码模式下是圆点）
        display_text_before_cursor = display_text[: self.cursor_pos]

        # 如果有 context，使用精确测量
        if context and hasattr(context, "measure_text"):
            # ✅ 字体大小使用逻辑像素
            font = Font(size=self.effective_font_size, weight=400)
            text_width, _ = context.measure_text(display_text_before_cursor, font)
            return self.effective_padding_x + text_width

        with self.measure_context() as measure_ctx:
            if measure_ctx is not None:
                font = Font(size=self.effective_font_size, weight=400)
                text_width, _ = measure_ctx.measure_text(display_text_before_cursor, font)
                return self.effective_padding_x + text_width

        return self.effective_padding_x + len(display_text_before_cursor) * 10

    def _ensure_cursor_visible(self, context: "IGraphicsContext"):
        """
        确保光标在可视区域内，自动调整 scroll_offset_x

        Args:
            context: 图形上下文
        """
        if self.multiline:
            return

        # ✅ 计算光标相对于显示文本起始位置的宽度（不包含 padding）
        # 在密码模式下，使用显示的圆点文本
        display_text = self._get_display_text()
        display_text_before_cursor = display_text[: self.cursor_pos]

        font = Font(size=self.effective_font_size, weight=400)
        if hasattr(context, "measure_text"):
            cursor_text_width, _ = context.measure_text(display_text_before_cursor, font)
        else:
            cursor_text_width = len(display_text_before_cursor) * 10

        # ✅ 可视区域宽度（不包含 padding）
        visible_width = self.width - self.effective_padding_x * 2

        # ✅ 计算光标在可见文本中的位置（相对于 scroll_offset_x）
        cursor_in_scroll = cursor_text_width - self.scroll_offset_x

        # ✅ 如果光标在左边不可见（在 scroll_offset_x 左侧）
        if cursor_in_scroll < 0:
            # 需要向左滚动，让光标可见
            self.scroll_offset_x = max(0, cursor_text_width - self.effective_padding_x)
        # ✅ 如果光标在右边不可见（超出 visible_width）
        elif cursor_in_scroll > visible_width:
            # 需要向右滚动，让光标可见
            self.scroll_offset_x = cursor_text_width - visible_width + self.effective_padding_x

        # ✅ 限制 scroll_offset_x 范围
        # 最大滚动 = 总显示文字宽度 - 可视宽度
        total_display_width, _ = context.measure_text(display_text, font)
        max_scroll = max(0, total_display_width - visible_width)
        self.scroll_offset_x = max(0, min(self.scroll_offset_x, max_scroll))

    def _set_ime_window_position(self):
        """设置 IME 光标区域"""
        root = self.get_root_window()
        if not root:
            return

        try:
            abs_x, abs_y = self.get_absolute_position()

            with self.measure_context() as context:
                if not context:
                    return

                cursor_relative_x = self._get_cursor_x_position(context)

                cursor_screen_x = abs_x + cursor_relative_x - self.scroll_offset_x

                font = Font(size=self.effective_font_size, weight=400)
                _, text_height = context.measure_text("A", font)

                if self.multiline:
                    # 使用视觉行号（与文本渲染一致）：换行后内容行号 ≠ 视觉行号
                    visible_width = max(1, self.width - self.effective_padding_x * 2)
                    full_text = self._get_text()
                    wrapped_lines = self._get_wrapped_lines(full_text, visible_width, font, context)
                    visual_idx, _ = self._get_cursor_visual_line_col(wrapped_lines)
                    line_height = text_height + 2
                    area_y = abs_y + self.effective_padding_y + visual_idx * line_height - self.scroll_offset_y
                    area_h = line_height
                else:
                    vertical_offset = max(0, (self.height - text_height) // 2)
                    area_y = abs_y + vertical_offset
                    area_h = text_height

                area_x = cursor_screen_x
                area_w = max(2.0, text_height * 0.6)

                # UI Window 已提供 set_ime_cursor_area（转发到平台层），
                # 传入窗口客户区逻辑坐标
                if hasattr(root, "set_ime_cursor_area"):
                    root.set_ime_cursor_area(area_x, area_y, area_w, area_h)
        except Exception:
            pass

    def _start_cursor_blink(self):
        """启动光标闪烁定时器（timer 驱动，非动画帧循环，空闲零渲染）。"""
        if self._blink_timer_id is not None:
            return
        self.cursor_visible = True
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            self._blink_timer_id = timer_manager.set_interval(self._on_blink_tick, self._BLINK_INTERVAL_MS)
        self.request_repaint()

    def _stop_cursor_blink(self):
        if self._blink_timer_id is None:
            return
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            timer_manager.kill_timer(self._blink_timer_id)
        self._blink_timer_id = None
        self.cursor_visible = False

    def _on_blink_tick(self):
        self.cursor_visible = not self.cursor_visible
        self.request_repaint()

    def _on_scrollbar_scroll(self, offset: int):
        self.scroll_offset_y = offset
        if self._scrollbar:
            self._scrollbar.notify_scroll_active()
        self.request_repaint()

    def _hit_scrollbar(self, rel_x: float, rel_y: float) -> bool:
        if self._scrollbar is None:
            return False
        sb_x = self.width - self._scrollbar.fixed_size - 3
        sb_y = self.effective_padding_y
        sb_w = self._scrollbar.fixed_size
        sb_h = self.height - self.effective_padding_y * 2
        return sb_x <= rel_x <= sb_x + sb_w and sb_y <= rel_y <= sb_y + sb_h

    def _handle_scrollbar_click(self, rel_x: float, rel_y: float):
        if self._scrollbar is None:
            return
        content_height = self._get_content_height()
        visible_height = max(self.effective_font_size, self.height - self.effective_padding_y * 2)
        max_scroll_y = max(0, content_height - visible_height)
        if max_scroll_y <= 0:
            return

        thumb_height = max(self._scrollbar.min_thumb_size, int(visible_height * visible_height / content_height))
        track_height = visible_height

        sb_y = self.effective_padding_y
        sb_rel_y = rel_y - sb_y

        # 滑块实际渲染位置（与 Scrollbar._update_thumb_rect 一致），
        # 滚动后滑块不在轨道顶部，须用真实 thumb_y 判定抓取
        thumb_y = int(self.scroll_offset_y * (track_height - thumb_height) / max_scroll_y) if max_scroll_y > 0 else 0

        if thumb_y <= sb_rel_y < thumb_y + thumb_height:
            self._is_scrollbar_dragging = True
            window = self.get_root_window()
            if window:
                window.focus_manager.request_mouse_capture(self)
            self._scrollbar_drag_start_offset = self.scroll_offset_y
            self._scrollbar_drag_start_pos = rel_y
        else:
            available_track = track_height - thumb_height
            if available_track > 0:
                click_offset = max(0, min(sb_rel_y - thumb_height // 2, available_track))
                ratio = click_offset / available_track
                new_offset = int(ratio * max_scroll_y)
                new_offset = max(0, min(new_offset, max_scroll_y))
                self._auto_scroll_to_cursor = False
                self.scroll_offset_y = new_offset
                if self._scrollbar:
                    self._scrollbar.notify_scroll_active()
                self.request_repaint()

    def _handle_scrollbar_drag(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if self._scrollbar is None:
            return

        rel_y = event.local_y

        content_height = self._get_content_height()
        visible_height = max(self.effective_font_size, self.height - self.effective_padding_y * 2)
        max_scroll_y = max(0, content_height - visible_height)
        if max_scroll_y <= 0:
            return

        thumb_height = max(self._scrollbar.min_thumb_size, int(visible_height * visible_height / content_height))
        track_height = visible_height
        available_track = track_height - thumb_height

        if available_track > 0:
            delta = rel_y - self._scrollbar_drag_start_pos
            scroll_ratio = delta / available_track
            new_offset = self._scrollbar_drag_start_offset + int(scroll_ratio * max_scroll_y)
            new_offset = max(0, min(new_offset, max_scroll_y))
            if new_offset != self.scroll_offset_y:
                self._auto_scroll_to_cursor = False
                self.scroll_offset_y = new_offset
                if self._scrollbar:
                    self._scrollbar.notify_scroll_active()
                self.request_repaint()

    RESIZE_HANDLE_SIZE = 12

    def _hit_resize_handle(self, rel_x: float, rel_y: float) -> bool:
        sz = self.RESIZE_HANDLE_SIZE
        return rel_x >= self.width - sz and rel_y >= self.height - sz

    def _handle_resize_drag(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        delta_y = event.mouse.y - self._resize_start_mouse_y
        line_height = self._calc_line_height()
        min_h = self.min_lines * line_height + self.effective_padding_y * 2
        new_height = max(min_h, self._resize_start_height + delta_y)
        if self.max_lines > 0:
            max_h = self.max_lines * line_height + self.effective_padding_y * 2
            new_height = min(new_height, max_h)
        if new_height != self.height:
            self.height = new_height
            self._resize_height = new_height
            self.request_layout()
            self.request_repaint()

    def _render_textarea(self, context, font, text_height, text_color_name, vertical_offset):
        """渲染多行文本区域"""
        full_text = self._get_text()

        if self._ime_composing and self._ime_composition_text:
            before = full_text[: self.cursor_pos]
            after = full_text[self.cursor_pos :]
            full_text = before + self._ime_composition_text + after

        if self.password and not self._show_password:
            "●" * len(full_text)
        else:
            pass

        line_height = text_height + 2
        self._line_height = line_height

        visible_width = max(0, self.width - self.effective_padding_x * 2)
        visible_height = max(text_height, self.height - self.effective_padding_y * 2)

        wrapped_lines = self._get_wrapped_lines(full_text, visible_width, font, context)
        content_height = len(wrapped_lines) * line_height
        self._cached_content_height = content_height

        cursor_line_index, cursor_col_index = self._get_cursor_visual_line_col(wrapped_lines)

        max_scroll_y = max(0, content_height - visible_height)
        if self.cursor_pos != self._last_cursor_pos:
            self._auto_scroll_to_cursor = True
            self._last_cursor_pos = self.cursor_pos
        if self._auto_scroll_to_cursor and cursor_line_index >= 0:
            cursor_y_top_px = cursor_line_index * line_height - self.scroll_offset_y
            if cursor_y_top_px < 0:
                self.scroll_offset_y = cursor_line_index * line_height
            elif cursor_y_top_px + line_height > visible_height:
                self.scroll_offset_y = (cursor_line_index + 1) * line_height - visible_height
            self._auto_scroll_to_cursor = False
        self.scroll_offset_y = max(0, min(self.scroll_offset_y, max_scroll_y))

        # ✅ theme_manager.current_theme.X 已是 Color 实例；text_color_map 仅用于按名称查找（antd 命名）
        text_color_map = {
            "text": theme_manager.current_theme.text,
            "text_secondary": theme_manager.current_theme.text_secondary,
            "text_tertiary": theme_manager.current_theme.text_tertiary,
            "text_disabled": theme_manager.current_theme.text_disabled,
        }
        text_color = text_color_map.get(text_color_name, theme_manager.current_theme.text)

        sel_color = None
        sel_start = sel_end = -1
        if self.has_selection() and self.focused:
            sel_start = min(self.selection_start, self.selection_end)
            sel_end = max(self.selection_start, self.selection_end)
            # antd 语义：选区背景用 colorPrimaryBg
            sel_color = theme_manager.current_theme.primary_bg

        if not full_text and self.placeholder:
            # antd 语义：placeholder 用 colorTextPlaceholder，禁用时用 colorTextDisabled
            placeholder_color = (
                theme_manager.current_theme.text_disabled
                if not self.enabled
                else theme_manager.current_theme.text_placeholder
            )
            if "\n" in self.placeholder:
                placeholder_wrapped = self._get_wrapped_lines(self.placeholder, visible_width, font, context)
                draw_x = self.effective_padding_x
                for i, pw_line in enumerate(placeholder_wrapped):
                    line_y = self.effective_padding_y + i * line_height - self.scroll_offset_y
                    if line_y + line_height <= 0:
                        continue
                    if line_y >= self.height:
                        continue
                    line_rect = Rect(draw_x, line_y, visible_width, text_height)
                    context.draw_text(pw_line["text"], line_rect, font, placeholder_color)
            else:
                placeholder_rect = Rect(self.effective_padding_x, self.effective_padding_y, visible_width, text_height)
                context.draw_text(self.placeholder, placeholder_rect, font, placeholder_color)
        else:
            draw_x = self.effective_padding_x
            for i, wrapped_line in enumerate(wrapped_lines):
                line_y = self.effective_padding_y + i * line_height - self.scroll_offset_y
                if line_y + line_height <= 0:
                    continue
                if line_y >= self.height:
                    continue

                line_text = wrapped_line["text"]
                char_start = wrapped_line["char_start"]
                char_end = wrapped_line["char_end"]

                if sel_color:
                    if sel_start < char_end and sel_end > char_start:
                        sel_col_start = max(sel_start - char_start, 0)
                        sel_col_end = min(sel_end - char_start, len(line_text))
                        if sel_col_end > sel_col_start:
                            before_sel = line_text[:sel_col_start]
                            sel_text = line_text[sel_col_start:sel_col_end]
                            if hasattr(context, "measure_text"):
                                before_width, _ = context.measure_text(before_sel, font)
                                sel_width, _ = context.measure_text(sel_text, font)
                            else:
                                before_width = len(before_sel) * 10
                                sel_width = len(sel_text) * 10
                            sel_x = self.effective_padding_x + before_width
                            clip_left = self.effective_padding_x
                            clip_right = self.width - self.effective_padding_x
                            visible_sel_x = max(sel_x, clip_left)
                            visible_sel_w = min(sel_x + sel_width, clip_right) - visible_sel_x
                            if visible_sel_w > 0:
                                sel_rect = Rect(visible_sel_x, line_y, visible_sel_w, line_height)
                                context.draw_rectangle(sel_rect, fill_color=sel_color)

                line_rect = Rect(draw_x, line_y, visible_width, text_height)
                context.draw_text(line_text, line_rect, font, text_color)

        if self._scrollbar:
            self._scrollbar.update_scroll_state(
                int(self.scroll_offset_y), int(max_scroll_y), int(visible_height), int(content_height)
            )

        if self.focused and self.cursor_visible and not self.readonly and not self.has_selection():
            visual_line_idx = min(cursor_line_index, len(wrapped_lines) - 1) if wrapped_lines else 0
            current_line = wrapped_lines[visual_line_idx]["text"] if visual_line_idx < len(wrapped_lines) else ""
            text_before_cursor = current_line[:cursor_col_index]

            if hasattr(context, "measure_text"):
                cursor_width, _ = context.measure_text(text_before_cursor, font)
            else:
                cursor_width = len(text_before_cursor) * 10

            cursor_x = self.effective_padding_x + cursor_width
            cursor_y = self.effective_padding_y + visual_line_idx * line_height - self.scroll_offset_y

            clip_left = self.effective_padding_x
            clip_right = self.width - self.effective_padding_x
            cursor_x = max(clip_left, min(cursor_x, clip_right - 2))

            cursor_rect = Rect(cursor_x, cursor_y, 2, line_height)
            cursor_color = theme_manager.current_theme.primary
            context.draw_rectangle(cursor_rect, fill_color=cursor_color)

    def _render_scrollbar(self, context):
        if self._scrollbar is None:
            return
        scrollbar_width = self._scrollbar.fixed_size
        scrollbar_x = self.width - scrollbar_width - 3
        scrollbar_y = self.effective_padding_y
        scrollbar_height = self.height - self.effective_padding_y * 2
        self._scrollbar.set_bounds_internal(scrollbar_x, scrollbar_y, scrollbar_width, scrollbar_height)
        self._scrollbar.paint(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None
        return self

    def render(self, context: IGraphicsContext):
        """渲染输入框 - 全部使用逻辑像素，渲染层自动转换"""
        # IME/光标可见性计算依赖绝对坐标，需在 translate 之前执行
        if self.focused:
            self._ensure_cursor_visible(context)
            self._set_ime_window_position()

        if self.readonly or not self.enabled:
            # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
            bg_color = theme_manager.current_theme.fill_quaternary
            border_color = theme_manager.current_theme.border_disabled
            text_color_name = "text_disabled"
        else:
            bg_color = theme_manager.current_theme.bg_container
            border_color = theme_manager.current_theme.primary if self.focused else theme_manager.current_theme.border
            text_color_name = "text"

        rect = Rect(0, 0, self.width, self.height)

        context.draw_rectangle(
            rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=0 if self._borderless else 1,
            radius=self.border_radius,
        )

        context.save_clip()
        context.clip_rect(self.effective_padding_x, 0, max(0, self.width - self.effective_padding_x * 2), self.height)

        font = Font(size=self.effective_font_size, weight=400)
        try:
            _, text_height = context.measure_text("A", font)
        except Exception:
            logger.warning("[Input] measure_text 失败，使用 font_size 作为行高", exc_info=True)
            text_height = self.effective_font_size
        vertical_offset = max(0, (self.height - text_height) // 2)

        if self.multiline:
            self._render_textarea(context, font, text_height, text_color_name, vertical_offset)
            context.restore_clip()
            if self._scrollbar:
                self._render_scrollbar(context)
            if self.clearable and self._get_text():
                self._draw_clear_button(context)
            if self.password_toggle and self.password:
                self._draw_toggle_button(context)
            if self.resizable:
                self._draw_resize_handle(context)
            return

        visible_text = ""
        visible_start_index = 0

        text_str = self._get_text()

        if not text_str and not self._ime_composition_text:
            if self.placeholder:
                # ✅ antd 语义：placeholder 用 colorTextPlaceholder，禁用时用 colorTextDisabled
                placeholder_color = (
                    theme_manager.current_theme.text_disabled
                    if not self.enabled
                    else theme_manager.current_theme.text_placeholder
                )

                visible_width = max(0, self.width - self.effective_padding_x * 2)

                display_placeholder = self.placeholder.split("\n")[0]
                if hasattr(context, "measure_text"):
                    placeholder_width, _ = context.measure_text(display_placeholder, font)
                    if placeholder_width > visible_width:
                        display_placeholder, _ = self._get_visible_text_segment(
                            context, display_placeholder, 0, visible_width, return_start_index=True
                        )

                text_rect = Rect(self.effective_padding_x, vertical_offset, visible_width, text_height)
                context.draw_text(display_placeholder, text_rect, font, placeholder_color)
        else:
            full_text = self._get_text()

            if self._ime_composing and self._ime_composition_text:
                display_before = (
                    "•" * len(full_text[: self.cursor_pos])
                    if self.password and not self._show_password
                    else full_text[: self.cursor_pos]
                )
                display_after = (
                    "•" * len(full_text[self.cursor_pos :])
                    if self.password and not self._show_password
                    else full_text[self.cursor_pos :]
                )
                full_text = display_before + self._ime_composition_text + display_after
            else:
                full_text = self._get_display_text()

            if hasattr(context, "measure_text"):
                font = Font(size=self.effective_font_size, weight=400)
                full_text_width, _ = context.measure_text(full_text, font)
            else:
                full_text_width = len(full_text) * 10

            visible_width = max(0, self.width - self.effective_padding_x * 2)

            max_scroll = max(0, full_text_width - visible_width)
            actual_scroll = min(self.scroll_offset_x, max_scroll)

            visible_start_index = 0
            if actual_scroll > 0 and full_text_width > visible_width:
                visible_text, visible_start_index = self._get_visible_text_segment(
                    context, full_text, actual_scroll, visible_width, return_start_index=True
                )
            else:
                visible_text = full_text
                visible_start_index = 0

            if self.has_selection() and self.focused:
                start = min(self.selection_start, self.selection_end)
                end = max(self.selection_start, self.selection_end)

                sel_start_in_visible = max(0, start - visible_start_index)
                sel_end_in_visible = max(0, end - visible_start_index)

                visible_sel_text = visible_text[sel_start_in_visible:sel_end_in_visible]

                visible_text_before_sel = visible_text[:sel_start_in_visible]

                font = Font(size=self.effective_font_size, weight=400)
                if hasattr(context, "measure_text"):
                    sel_start_offset_x, _ = context.measure_text(visible_text_before_sel, font)
                    sel_width, _ = context.measure_text(visible_sel_text, font)
                else:
                    char_width = 10
                    sel_start_offset_x = sel_start_in_visible * char_width
                    sel_width = len(visible_sel_text) * char_width

                sel_x = self.effective_padding_x + sel_start_offset_x
                sel_y = vertical_offset

                clip_left = self.effective_padding_x
                clip_right = self.width - self.effective_padding_x

                visible_sel_x = max(sel_x, clip_left)
                visible_sel_width = min(sel_x + sel_width, clip_right) - visible_sel_x

                if visible_sel_width > 0:
                    sel_rect = Rect(visible_sel_x, sel_y, visible_sel_width, text_height)
                    # ✅ antd 语义：选区背景用 colorPrimaryBg
                    sel_color = theme_manager.current_theme.primary_bg
                    context.draw_rectangle(sel_rect, fill_color=sel_color)

            # ✅ text_color_map 仅用于按名称查找（antd 命名）；theme_manager.current_theme.X 已是 Color 实例
            text_color_map = {
                "text": theme_manager.current_theme.text,
                "text_secondary": theme_manager.current_theme.text_secondary,
                "text_tertiary": theme_manager.current_theme.text_tertiary,
                "text_disabled": theme_manager.current_theme.text_disabled,
            }
            text_color = text_color_map.get(text_color_name, theme_manager.current_theme.text)

            text_rect = Rect(self.effective_padding_x, vertical_offset, visible_width, text_height)

            context.draw_text(visible_text, text_rect, font, text_color)

        if self.focused and self.cursor_visible and not self.readonly and not self.has_selection():
            try:
                cursor_in_visible_text = max(0, self.cursor_pos - visible_start_index)

                visible_text_before_cursor = visible_text[:cursor_in_visible_text]

                font = Font(size=self.effective_font_size, weight=400)
                if hasattr(context, "measure_text"):
                    cursor_offset_x, _ = context.measure_text(visible_text_before_cursor, font)
                else:
                    cursor_offset_x = len(visible_text_before_cursor) * 10

                cursor_x = float(self.effective_padding_x + cursor_offset_x)
                cursor_y = float(vertical_offset)

                clip_left = self.effective_padding_x
                clip_right = self.width - self.effective_padding_x
                cursor_x = max(clip_left, min(cursor_x, clip_right - 2))

                cursor_width = 2
                cursor_rect = Rect(cursor_x, cursor_y, cursor_width, text_height)

                # ✅ theme_manager.current_theme.primary 已是 Color 实例
                cursor_color = theme_manager.current_theme.primary
                context.draw_rectangle(cursor_rect, fill_color=cursor_color)
            except Exception as e:
                logger.exception("Input 光标渲染失败: %s", e)

        context.restore_clip()

        if self.clearable and self._get_text():
            self._draw_clear_button(context)

        if self.password_toggle and self.password:
            self._draw_toggle_button(context)

    def _draw_clear_button(self, context):
        btn_size = self._btn_size()
        margin = self._btn_margin()
        btn_x = self.width - margin - btn_size
        btn_y = (self.height - btn_size) // 2

        if self._clear_btn_hovered:
            # ✅ antd 语义：悬停圆用 colorFillTertiary
            hover_color = theme_manager.current_theme.fill_tertiary
            hover_rect = Rect(btn_x - 2, btn_y - 2, btn_size + 4, btn_size + 4)
            context.draw_rectangle(hover_rect, fill_color=hover_color, radius=btn_size // 2 + 2)

        icon_color = theme_manager.current_theme.text_tertiary
        cx = btn_x + btn_size // 2
        cy = btn_y + btn_size // 2
        half = btn_size // 2 - 2
        context.draw_line(cx - half, cy - half, cx + half, cy + half, icon_color, 1.5)
        context.draw_line(cx + half, cy - half, cx - half, cy + half, icon_color, 1.5)

    def _draw_toggle_button(self, context):
        btn_size = self._btn_size()
        margin = self._btn_margin()
        if self.clearable and self._get_text():
            btn_x = self.width - margin * 2 - btn_size * 2
        else:
            btn_x = self.width - margin - btn_size
        btn_y = (self.height - btn_size) // 2

        if self._toggle_btn_hovered:
            # ✅ antd 语义：悬停圆用 colorFillTertiary
            hover_color = theme_manager.current_theme.fill_tertiary
            hover_rect = Rect(btn_x - 2, btn_y - 2, btn_size + 4, btn_size + 4)
            context.draw_rectangle(hover_rect, fill_color=hover_color, radius=btn_size // 2 + 2)

        icon_color = (
            theme_manager.current_theme.primary if self._show_password else theme_manager.current_theme.text_tertiary
        )
        cx = btn_x + btn_size // 2
        cy = btn_y + btn_size // 2
        eye_r = btn_size // 2 - 3

        if self._show_password:
            eye_points = [
                (cx - eye_r, cy),
                (cx - eye_r // 2, cy - eye_r // 2),
                (cx, cy - eye_r // 3),
                (cx + eye_r // 2, cy - eye_r // 2),
                (cx + eye_r, cy),
                (cx + eye_r // 2, cy + eye_r // 2),
                (cx, cy + eye_r // 3),
                (cx - eye_r // 2, cy + eye_r // 2),
            ]
            context.draw_polygon(eye_points, border_color=icon_color, border_width=1.2)
        else:
            eye_line_y = cy + eye_r
            slash_start = (cx - eye_r + 1, eye_line_y)
            slash_end = (cx + eye_r - 1, cy - eye_r + 1)
            context.draw_line(slash_start[0], slash_start[1], slash_end[0], slash_end[1], icon_color, 1.2)
            eye_points = [
                (cx - eye_r, cy),
                (cx - eye_r // 2, cy - eye_r // 2),
                (cx, cy - eye_r // 3),
                (cx + eye_r // 2, cy - eye_r // 2),
                (cx + eye_r, cy),
                (cx + eye_r // 2, cy + eye_r // 2),
                (cx, cy + eye_r // 3),
                (cx - eye_r // 2, cy + eye_r // 2),
            ]
            context.draw_polygon(eye_points, border_color=icon_color, border_width=1.2)

    def _draw_resize_handle(self, context):
        sz = self.RESIZE_HANDLE_SIZE
        rx = self.width - sz
        ry = self.height - sz
        # ✅ 使用主题 fill 系列（antd 语义），替代硬编码 RGBA
        base = theme_manager.current_theme.fill
        handle_color = base.with_alpha(220) if self._resize_handle_hovered else base.with_alpha(180)
        margin = 2
        sz -= margin * 2
        x0 = rx + margin
        y0 = ry + margin

        context.draw_line(x0, y0 + sz, x0 + sz, y0, color=handle_color, width=1.5)

        context.draw_line(x0 + 3, y0 + sz, x0 + sz, y0 + 3, color=handle_color, width=1.5)
