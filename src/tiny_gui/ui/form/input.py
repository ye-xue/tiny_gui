"""
Input 输入框组件
支持多种类型(text/password/textarea)，支持中文输入法，支持主题参数自定义
"""

from typing import Callable, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.animation import AnimationController
from ...core.events import EventType, ImePurpose
from ...core.logger import logger
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import DesignTokens
from ..core import BoxConstraints, Component
from ..enums import InputType
from ._text_editor_mixin import _TextEditorMixin


class Input(_TextEditorMixin, Component):
    """输入框组件 - 支持多种类型(text/password/textarea)，支持中文输入法，支持主题参数自定义"""

    DEFAULT_HEIGHT = DesignTokens.size.HEIGHT_DEFAULT
    DEFAULT_PADDING_X = DesignTokens.spacing.SPACING_3
    DEFAULT_PADDING_Y = DesignTokens.spacing.SPACING_2
    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_BASE

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value):
        self._text = value
        self._cached_content_height = 0
        self.request_layout()

    @property
    def input_type(self) -> InputType:
        return self._input_type

    @input_type.setter
    def input_type(self, value: Union[InputType, str]):
        self._input_type = self.convert_enum(value, InputType)
        self.password = self._input_type == InputType.PASSWORD
        self.multiline = self._input_type == InputType.TEXTAREA
        self.request_repaint()

    @property
    def effective_height(self) -> int:
        if self._resize_height is not None:
            return self._resize_height
        return self.DEFAULT_HEIGHT

    @property
    def border_radius(self) -> int:
        if self._border_radius is not None:
            return self._border_radius
        return DesignTokens.border_radius.RADIUS_SM

    @border_radius.setter
    def border_radius(self, value: int):
        self._border_radius = value
        self.request_repaint()

    @property
    def padding_x(self) -> Optional[int]:
        return self._padding_x

    @padding_x.setter
    def padding_x(self, value: Optional[int]):
        self._padding_x = value
        self.request_layout()

    @property
    def padding_y(self) -> Optional[int]:
        return self._padding_y

    @padding_y.setter
    def padding_y(self, value: Optional[int]):
        self._padding_y = value
        self.request_layout()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self.request_layout()

    @property
    def ime_allowed(self) -> bool:
        return self._ime_allowed

    @ime_allowed.setter
    def ime_allowed(self, value: bool):
        self._ime_allowed = value
        self._apply_ime_settings()

    @property
    def ime_purpose(self) -> ImePurpose:
        return self._ime_purpose

    @ime_purpose.setter
    def ime_purpose(self, value: ImePurpose):
        self._ime_purpose = value
        self._apply_ime_settings()

    @property
    def show_password(self) -> bool:
        return self._show_password

    @show_password.setter
    def show_password(self, value: bool):
        self._show_password = value
        self.request_repaint()

    @property
    def readonly(self) -> bool:
        return self._readonly

    @readonly.setter
    def readonly(self, value: bool):
        self._readonly = value
        self.request_repaint()

    @property
    def placeholder(self) -> str:
        return self._placeholder

    @placeholder.setter
    def placeholder(self, value: str):
        self._placeholder = value
        self._cached_content_height = 0
        self.request_layout()

    @property
    def max_length(self) -> int:
        return self._max_length

    @max_length.setter
    def max_length(self, value: int):
        self._max_length = value

    @property
    def max_lines(self) -> int:
        return self._max_lines

    @max_lines.setter
    def max_lines(self, value: int):
        self._max_lines = value
        self.request_layout()

    @property
    def min_lines(self) -> int:
        return self._min_lines

    @min_lines.setter
    def min_lines(self, value: int):
        self._min_lines = value
        self.request_layout()

    @property
    def resizable(self) -> bool:
        return self._resizable

    @resizable.setter
    def resizable(self, value: bool):
        self._resizable = value
        self.request_layout()

    @property
    def clearable(self) -> bool:
        return self._clearable

    @clearable.setter
    def clearable(self, value: bool):
        self._clearable = value
        self.request_repaint()

    @property
    def password_toggle(self) -> bool:
        return self._password_toggle

    @password_toggle.setter
    def password_toggle(self, value: bool):
        self._password_toggle = value
        self.request_repaint()

    @property
    def borderless(self) -> bool:
        return self._borderless

    @borderless.setter
    def borderless(self, value: bool):
        self._borderless = value
        self.request_repaint()

    def __init__(
        self,
        text: str = "",
        placeholder: str = "",
        font_size: int = DEFAULT_FONT_SIZE,
        max_length: int = 0,
        max_lines: int = 0,
        min_lines: int = 1,
        resizable: bool = False,
        on_change: Callable = None,
        input_type: Union[InputType, str] = InputType.TEXT,
        padding_x: int = DEFAULT_PADDING_X,
        padding_y: int = DEFAULT_PADDING_Y,
        border_radius: int = None,
        readonly: bool = False,
        enabled: bool = True,
        clearable: bool = False,
        show_password: bool = False,
        password_toggle: bool = False,
        on_submit: Callable = None,
        borderless: bool = False,
        **kwargs,
    ):
        """
        Args:
            text: 输入框文本
            placeholder: 占位提示文本
            font_size: 字体大小
            max_length: 最大字符长度（0 表示不限制）
            max_lines: 最大行数（多行模式，0 表示不限制）
            min_lines: 最小行数（多行模式）
            resizable: 是否允许拖拽调整高度（多行模式）
            on_change: 文本变化回调函数
            input_type: 输入类型，可选 InputType.TEXT / InputType.PASSWORD / InputType.TEXTAREA
            padding_x: 水平内边距
            padding_y: 垂直内边距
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
        self._resize_start_height = 0
        self._resize_start_mouse_y = 0
        self._resize_height = None
        self.on_change = on_change
        self.on_submit = on_submit
        # password/multiline 是 input_type setter 维护的派生标志，先给默认值
        self.password = False
        self.multiline = False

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
        self.input_type = input_type  # setter 会同步设置 password/multiline
        self.padding_x = padding_x
        self.padding_y = padding_y
        self.font_size = font_size
        self.border_radius = border_radius
        self.show_password = show_password

        self.cursor_pos = len(str(self.text))
        self.cursor_visible = True
        self._cursor_anim = AnimationController(duration=0.7)
        self._cursor_anim.repeat(times=0)
        self._cursor_anim.add_listener(self._on_cursor_blink_frame)

        self.selection_start = -1
        self.selection_end = -1

        self._is_dragging = False
        self._drag_start_pos = 0
        self._is_scrollbar_dragging = False
        self._scrollbar_drag_start_offset = 0
        self._scrollbar_drag_start_pos = 0
        self._scrollbar_hovered = False

        self._ime_composing = False
        self._ime_composition_text = ""
        self._ime_end_time = 0
        self._ime_allowed = True
        self._ime_purpose = ImePurpose.NORMAL

        self.scroll_offset_x = 0
        self.scroll_offset_y = 0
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

    @staticmethod
    def _resolve_text_color(name: str) -> Color:
        """按名称解析主题文本色（每次实时查询，支持运行时切换主题）。"""
        mapping = {
            "text_primary": DesignTokens.colors.text_primary,
            "text_regular": DesignTokens.colors.text_regular,
            "text_secondary": DesignTokens.colors.text_secondary,
            "text_disabled": DesignTokens.colors.text_disabled,
        }
        return mapping.get(name, DesignTokens.colors.text_primary)

    def get_preferred_size(self) -> Tuple[int, int]:
        width = self.width if hasattr(self, "width") and self.width > 0 else 200
        if self.multiline:
            line_height = self._calc_line_height()
            display_lines = self._calc_display_lines()
            auto_height = display_lines * line_height + self._padding_y * 2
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

    def _btn_size(self):
        return max(14, self._font_size)

    def _btn_margin(self):
        return self._padding_x // 2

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

    def _handle_mouse_wheel(self, event):
        if not self.multiline:
            return
        if hasattr(event, "mouse") and event.mouse:
            if self.hit_test(event.mouse.x, event.mouse.y):
                delta = event.mouse.wheel_delta if hasattr(event.mouse, "wheel_delta") else 0
                content_height = self._get_content_height()
                visible_height = max(self._font_size, self.height - self._padding_y * 2)
                max_scroll_y = max(0, content_height - visible_height)
                if max_scroll_y > 0:
                    self._auto_scroll_to_cursor = False
                    # 归一化滚轮步进（±120/格 → 2 行字高/格），避免一步滚到顶/底
                    scroll_step = int(delta / 120 * (self._font_size * 2))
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

    def _on_scrollbar_scroll(self, offset: int):
        self.scroll_offset_y = offset
        if self._scrollbar:
            self._scrollbar.notify_scroll_active()
        self.request_repaint()

    def _hit_scrollbar(self, rel_x: float, rel_y: float) -> bool:
        sb_x = self.width - self._scrollbar.fixed_size - 3
        sb_y = self._padding_y
        sb_w = self._scrollbar.fixed_size
        sb_h = self.height - self._padding_y * 2
        return sb_x <= rel_x <= sb_x + sb_w and sb_y <= rel_y <= sb_y + sb_h

    def _handle_scrollbar_click(self, rel_x: float, rel_y: float):
        content_height = self._get_content_height()
        visible_height = max(self._font_size, self.height - self._padding_y * 2)
        max_scroll_y = max(0, content_height - visible_height)
        if max_scroll_y <= 0:
            return

        thumb_height = max(self._scrollbar.min_thumb_size, int(visible_height * visible_height / content_height))
        track_height = visible_height

        sb_y = self._padding_y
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

        rel_y = event.local_y

        content_height = self._get_content_height()
        visible_height = max(self._font_size, self.height - self._padding_y * 2)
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
        min_h = self.min_lines * line_height + self._padding_y * 2
        new_height = max(min_h, self._resize_start_height + delta_y)
        if self.max_lines > 0:
            max_h = self.max_lines * line_height + self._padding_y * 2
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

        visible_width = max(0, self.width - self._padding_x * 2)
        visible_height = max(text_height, self.height - self._padding_y * 2)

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

        text_color = self._resolve_text_color(text_color_name)

        sel_color = None
        sel_start = sel_end = -1
        if self.has_selection() and self.focused:
            sel_start = min(self.selection_start, self.selection_end)
            sel_end = max(self.selection_start, self.selection_end)
            sel_color = DesignTokens.colors.primary

        if not full_text and self.placeholder:
            placeholder_color = (
                DesignTokens.colors.text_placeholder_disabled
                if not self.enabled
                else DesignTokens.colors.text_secondary
            )
            if "\n" in self.placeholder:
                placeholder_wrapped = self._get_wrapped_lines(self.placeholder, visible_width, font, context)
                draw_x = self._padding_x
                for i, pw_line in enumerate(placeholder_wrapped):
                    line_y = self._padding_y + i * line_height - self.scroll_offset_y
                    if line_y + line_height <= 0:
                        continue
                    if line_y >= self.height:
                        continue
                    line_rect = Rect(draw_x, line_y, visible_width, text_height)
                    context.draw_text(pw_line["text"], line_rect, font, placeholder_color)
            else:
                placeholder_rect = Rect(self._padding_x, self._padding_y, visible_width, text_height)
                context.draw_text(self.placeholder, placeholder_rect, font, placeholder_color)
        else:
            draw_x = self._padding_x
            for i, wrapped_line in enumerate(wrapped_lines):
                line_y = self._padding_y + i * line_height - self.scroll_offset_y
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
                            sel_x = self._padding_x + before_width
                            clip_left = self._padding_x
                            clip_right = self.width - self._padding_x
                            visible_sel_x = max(sel_x, clip_left)
                            visible_sel_w = min(sel_x + sel_width, clip_right) - visible_sel_x
                            if visible_sel_w > 0:
                                sel_rect = Rect(visible_sel_x, line_y, visible_sel_w, line_height)
                                context.draw_rectangle(sel_rect, fill_color=sel_color)

                line_rect = Rect(draw_x, line_y, visible_width, text_height)
                context.draw_text(line_text, line_rect, font, text_color)

        if self._scrollbar:
            self._scrollbar.update_scroll_state(self.scroll_offset_y, max_scroll_y, visible_height, content_height)

        if self.focused and self.cursor_visible and not self.readonly and not self.has_selection():
            visual_line_idx = min(cursor_line_index, len(wrapped_lines) - 1) if wrapped_lines else 0
            current_line = wrapped_lines[visual_line_idx]["text"] if visual_line_idx < len(wrapped_lines) else ""
            text_before_cursor = current_line[:cursor_col_index]

            if hasattr(context, "measure_text"):
                cursor_width, _ = context.measure_text(text_before_cursor, font)
            else:
                cursor_width = len(text_before_cursor) * 10

            cursor_x = self._padding_x + cursor_width
            cursor_y = self._padding_y + visual_line_idx * line_height - self.scroll_offset_y

            clip_left = self._padding_x
            clip_right = self.width - self._padding_x
            cursor_x = max(clip_left, min(cursor_x, clip_right - 2))

            cursor_rect = Rect(cursor_x, cursor_y, 2, line_height)
            cursor_color = Color.from_hex(DesignTokens.colors.primary)
            context.draw_rectangle(cursor_rect, fill_color=cursor_color)

    def _render_scrollbar(self, context):
        scrollbar_width = self._scrollbar.fixed_size
        scrollbar_x = self.width - scrollbar_width - 3
        scrollbar_y = self._padding_y
        scrollbar_height = self.height - self._padding_y * 2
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
            # ✅ DesignTokens.colors.X 已是 Color 实例，直接使用
            bg_color = DesignTokens.colors.bg_disabled
            border_color = DesignTokens.colors.border_disabled
            text_color_name = "text_disabled"
        else:
            bg_color = DesignTokens.colors.bg_white
            border_color = DesignTokens.colors.primary if self.focused else DesignTokens.colors.border_base
            text_color_name = "text_primary"

        rect = Rect(0, 0, self.width, self.height)

        context.draw_rectangle(
            rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=0 if self._borderless else 1,
            radius=self.border_radius,
        )

        context.save_clip()
        context.clip_rect(self._padding_x, 0, max(0, self.width - self._padding_x * 2), self.height)

        font = Font(size=self._font_size, weight=400)
        try:
            _, text_height = context.measure_text("A", font)
        except Exception:
            logger.warning("[Input] measure_text 失败，使用 font_size 作为行高", exc_info=True)
            text_height = self._font_size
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
                # ✅ DesignTokens.colors.X 已是 Color 实例，直接使用
                placeholder_color = (
                    DesignTokens.colors.text_placeholder_disabled
                    if not self.enabled
                    else DesignTokens.colors.text_secondary
                )

                visible_width = max(0, self.width - self._padding_x * 2)

                display_placeholder = self.placeholder.split("\n")[0]
                if hasattr(context, "measure_text"):
                    placeholder_width, _ = context.measure_text(display_placeholder, font)
                    if placeholder_width > visible_width:
                        display_placeholder, _ = self._get_visible_text_segment(
                            context, display_placeholder, 0, visible_width, return_start_index=True
                        )

                text_rect = Rect(self._padding_x, vertical_offset, visible_width, text_height)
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
                font = Font(size=self._font_size, weight=400)
                full_text_width, _ = context.measure_text(full_text, font)
            else:
                full_text_width = len(full_text) * 10

            visible_width = max(0, self.width - self._padding_x * 2)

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

                font = Font(size=self._font_size, weight=400)
                if hasattr(context, "measure_text"):
                    sel_start_offset_x, _ = context.measure_text(visible_text_before_sel, font)
                    sel_width, _ = context.measure_text(visible_sel_text, font)
                else:
                    char_width = 10
                    sel_start_offset_x = sel_start_in_visible * char_width
                    sel_width = len(visible_sel_text) * char_width

                sel_x = self._padding_x + sel_start_offset_x
                sel_y = vertical_offset

                clip_left = self._padding_x
                clip_right = self.width - self._padding_x

                visible_sel_x = max(sel_x, clip_left)
                visible_sel_width = min(sel_x + sel_width, clip_right) - visible_sel_x

                if visible_sel_width > 0:
                    sel_rect = Rect(visible_sel_x, sel_y, visible_sel_width, text_height)
                    # ✅ DesignTokens.colors.primary 已是 Color 实例
                    sel_color = DesignTokens.colors.primary
                    context.draw_rectangle(sel_rect, fill_color=sel_color)

            # ✅ 保持每次渲染实时查询主题色（主题可运行时切换）
            text_color = self._resolve_text_color(text_color_name)

            text_rect = Rect(self._padding_x, vertical_offset, visible_width, text_height)

            context.draw_text(visible_text, text_rect, font, text_color)

        if self.focused and self.cursor_visible and not self.readonly and not self.has_selection():
            try:
                cursor_in_visible_text = max(0, self.cursor_pos - visible_start_index)

                visible_text_before_cursor = visible_text[:cursor_in_visible_text]

                font = Font(size=self._font_size, weight=400)
                if hasattr(context, "measure_text"):
                    cursor_offset_x, _ = context.measure_text(visible_text_before_cursor, font)
                else:
                    cursor_offset_x = len(visible_text_before_cursor) * 10

                cursor_x = self._padding_x + cursor_offset_x
                cursor_y = vertical_offset

                clip_left = self._padding_x
                clip_right = self.width - self._padding_x
                cursor_x = max(clip_left, min(cursor_x, clip_right - 2))

                cursor_width = 2
                cursor_rect = Rect(cursor_x, cursor_y, cursor_width, text_height)

                # ✅ DesignTokens.colors.primary 已是 Color 实例
                cursor_color = DesignTokens.colors.primary
                context.draw_rectangle(cursor_rect, fill_color=cursor_color)
            except Exception as e:
                logger.exception("Input 光标渲染失败: %s", e)

        context.restore_clip()

        if self.clearable and self._get_text():
            self._draw_clear_button(context)

        if self.password_toggle and self.password:
            self._draw_toggle_button(context)

        if self.multiline and self.resizable:
            self._draw_resize_handle(context)

    def _draw_clear_button(self, context):
        btn_size = self._btn_size()
        margin = self._btn_margin()
        btn_x = self.width - margin - btn_size
        btn_y = (self.height - btn_size) // 2

        if self._clear_btn_hovered:
            # ✅ DesignTokens.colors.X 已是 Color 实例，用 with_alpha 生成悬停色
            hover_color = DesignTokens.colors.text_secondary.with_alpha(40)
            hover_rect = Rect(btn_x - 2, btn_y - 2, btn_size + 4, btn_size + 4)
            context.draw_rectangle(hover_rect, fill_color=hover_color, radius=btn_size // 2 + 2)

        icon_color = DesignTokens.colors.text_secondary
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
            # ✅ DesignTokens.colors.X 已是 Color 实例，用 with_alpha 生成悬停色
            hover_color = DesignTokens.colors.text_secondary.with_alpha(40)
            hover_rect = Rect(btn_x - 2, btn_y - 2, btn_size + 4, btn_size + 4)
            context.draw_rectangle(hover_rect, fill_color=hover_color, radius=btn_size // 2 + 2)

        icon_color = (
            DesignTokens.colors.primary if self._show_password else DesignTokens.colors.text_secondary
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
        handle_color = Color(60, 60, 60, 220) if self._resize_handle_hovered else Color(100, 100, 100, 180)
        margin = 2
        sz -= margin * 2
        x0 = rx + margin
        y0 = ry + margin

        context.draw_line(x0, y0 + sz, x0 + sz, y0, color=handle_color, width=1.5)

        context.draw_line(x0 + 3, y0 + sz, x0 + sz, y0 + 3, color=handle_color, width=1.5)
