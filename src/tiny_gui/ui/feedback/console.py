"""
Console 控制台组件
模拟控制台风格的输出组件，支持不停写入不同格式的文字，支持选择复制和滚动查看。

特性：
- 支持不同颜色/粗体/字体大小的文字混排
- 支持文本选择与复制（Ctrl+C）
- 内容溢出时自动显示滚动条
- 默认自动滚动到最新内容
- 用户交互时暂停自动滚动，手动滚到底部时恢复
- 单行过长时自动换行，支持 \\n 手动换行
"""

from typing import Any, List, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from .._metrics import console_metrics
from .._semantic_colors import resolve_type_color
from .._text_context_menu import TextContextMenuActions, show_text_context_menu
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ConsoleType, ScrollbarMode, ScrollDirection


class ConsoleLine:
    """控制台中的一行内容"""


    def __init__(
        self,
        text: str,
        type: Optional[ConsoleType] = None,
        color: Optional[Color] = None,
        bold: bool = False,
        font_size: Optional[int] = None,
    ):
        self.text = text
        self.type = type
        # color 为 Color 实例（None 表示按 type 派生）
        self.color = color
        self.bold = bold
        self.font_size = font_size

    @property
    def display_text(self) -> str:
        return str(self.text) if self.text else ""

    @property
    def effective_color(self) -> Color:
        """最终生效的颜色：用户 color 优先于 type 派生值，回退到 text"""
        if self.color is not None:
            return self.color
        if self.type is not None:
            return self._get_type_color(self.type)
        return theme_manager.current_theme.text

    @staticmethod
    def _get_type_color(t: ConsoleType) -> Color:
        """按类型从当前主题动态解析颜色（主题切换安全；danger → error token）。"""
        return resolve_type_color(t, default_token="text")

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于主题 font_size_sm）。"""
        if self.font_size is not None:
            return self.font_size
        return theme_manager.current_theme.font_size_sm

    @property
    def effective_font(self) -> Font:
        fs = self.effective_font_size
        return Font(size=fs, weight=700 if self.bold else 400)


class _WrappedLine:
    """内部：一行换行后的布局数据"""

    def __init__(
        self,
        line: ConsoleLine,
        line_index: int,
        segment_text: str,
        char_start: int,
        char_end: int,
        x: float,
        y: float,
        height: float,
    ):
        self.line = line
        self.line_index = line_index
        self.segment_text = segment_text
        self.char_start = char_start
        self.char_end = char_end
        self.x = x
        self.y = y
        self.height = height


class Console(Component):
    """控制台组件

    模拟控制台的文字输出区域，支持：
    - 以不同格式（颜色、粗体、字体大小）不断追加文字
    - 文本选择与复制
    - 内容溢出时自动显示滚动条
    - 默认自动滚动到底部；用户交互时暂停自动滚动，手动滚到底部恢复
    - 长行自动换行，支持 \\n 手动换行

    """

    # ── 声明式属性（reactive_attr）──
    max_lines: Optional[int] = reactive_attr(default=None, invalidates=None)
    font_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    selectable = reactive_attr(default=True, invalidates=None)
    bg_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    border_radius = reactive_attr(default=0.0, invalidates="repaint")
    padding_x = reactive_attr(default=6, invalidates="layout")
    padding_y = reactive_attr(default=4, invalidates="layout")
    line_spacing = reactive_attr(default=2, invalidates="layout")

    # scrollbar_mode 保留手写 property：setter 同步内部 scrollbar.mode

    def __init__(
        self,
        max_lines: Optional[int] = None,
        font_size: Optional[int] = None,
        selectable: bool = True,
        scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        bg_color: Optional[Color] = None,
        border_radius: float = 0.0,
        padding_x: Optional[int] = None,
        padding_y: Optional[int] = None,
        line_spacing: Optional[int] = None,
        key=None,
    ):
        """
        Args:
            max_lines: 最大缓存行数（超出后自动丢弃旧行），None 表示不限制
            font_size: 默认字体大小
            selectable: 是否支持文本选择
            scrollbar_mode: 滚动条显示模式
            bg_color: 背景色
            border_radius: 圆角半径
        """
        super().__init__(key=key)
        # scrollbar_mode setter 访问 self.scrollbar，必须先初始化
        self.scrollbar = None

        # 纯内部状态
        self._lines: List[ConsoleLine] = []

        # property 参数走 setter
        self.max_lines = max_lines
        self.font_size = font_size
        self.selectable = selectable
        self.scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)
        self.bg_color = bg_color
        self.border_radius = border_radius

        self.padding_x = padding_x if padding_x is not None else console_metrics()["padding_x"]
        self.padding_y = padding_y if padding_y is not None else console_metrics()["padding_y"]
        self.line_spacing = (
            line_spacing if line_spacing is not None else console_metrics()["line_spacing"]
        )

        self.scroll_offset: float = 0
        self.max_scroll: float = 0
        self._content_height: float = 0

        self._auto_scroll = True
        self._user_scrolled = False

        self.selection_start = -1
        self.selection_end = -1
        self._is_dragging = False

        self._layout_lines: List[_WrappedLine] = []
        self._line_flat_offsets: List[int] = []

        self._renderer_cache: Any = None

        self.scrollbar = None
        if self._scrollbar_mode != ScrollbarMode.NEVER:
            from ..layouts.scrollbar import Scrollbar

            self.scrollbar = Scrollbar(
                orientation=ScrollDirection.VERTICAL,
                mode=self._scrollbar_mode,
                on_scroll=self._on_scrollbar_scroll,
            )
            self.add_child(self.scrollbar)

        self.on(EventType.MOUSE_WHEEL, self._on_mouse_wheel)
        if self.selectable:
            self.on(EventType.MOUSE_DOWN, self._on_mouse_down)
            self.on(EventType.MOUSE_MOVE, self._on_mouse_move)
            self.on(EventType.MOUSE_UP, self._on_mouse_up)
            self.on(EventType.MOUSE_DOUBLE_CLICK, self._on_double_click)
            self.on(EventType.MOUSE_TRIPLE_CLICK, self._on_triple_click)
            self.on(EventType.KEY_DOWN, self._on_key_down)
            self.on(EventType.CONTEXT_MENU, self._on_context_menu)

        window = self.get_root_window()
        if window is not None:
            window.focus_manager.register(self)

    @property
    def lines(self) -> List[ConsoleLine]:
        return self._lines

    @property
    def scrollbar_mode(self) -> ScrollbarMode:
        return self._scrollbar_mode

    @scrollbar_mode.setter
    def scrollbar_mode(self, value: Union[ScrollbarMode, str]):
        self._scrollbar_mode = self.convert_enum(value, ScrollbarMode)
        if self.scrollbar:
            self.scrollbar.mode = self._scrollbar_mode

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于主题 font_size_sm）。"""
        if self.font_size is not None:
            return self.font_size
        return theme_manager.current_theme.font_size_sm

    @property
    def effective_bg_color(self) -> Color:
        """最终生效的背景色（用户值优先于主题 bg_code 终端底色）。"""
        if self.bg_color is not None:
            return self.bg_color
        return theme_manager.current_theme.bg_code

    def write(
        self,
        text: str = "",
        type: Optional[Union[ConsoleType, str]] = None,
        color: Optional[Color] = None,
        bold: bool = False,
        font_size: Optional[int] = None,
    ):
        """写入一行文字

        Args:
            text: 文字内容
            type: 颜色类型（default / primary / success / warning / danger / info，
                与 Button/Tag/Text 的颜色名一致；danger 解析为主题 error 语义色）
            color: 颜色值（Color 对象），优先级高于 type
            bold: 是否粗体
            font_size: 字体大小，None 使用默认值
        """
        if type is not None:
            type = self.convert_enum(type, ConsoleType)
        line = ConsoleLine(
            text=text,
            type=type,
            color=color,
            bold=bold,
            font_size=font_size or self.effective_font_size,
        )
        removed_count = 0
        self._lines.append(line)
        if self.max_lines and len(self._lines) > self.max_lines:
            removed_count = len(self._lines) - self.max_lines
            self._lines = self._lines[removed_count:]
        if removed_count > 0:
            self._selection_clear()
        self.request_layout()

    def default(self, text: str = "", bold: bool = False, font_size: Optional[int] = None):
        """快捷写入 DEFAULT 类型文字"""
        self.write(text=text, type=ConsoleType.DEFAULT, bold=bold, font_size=font_size)

    def primary(self, text: str = "", bold: bool = False, font_size: Optional[int] = None):
        """快捷写入 PRIMARY 类型文字"""
        self.write(text=text, type=ConsoleType.PRIMARY, bold=bold, font_size=font_size)

    def success(self, text: str = "", bold: bool = False, font_size: Optional[int] = None):
        """快捷写入 SUCCESS 类型文字"""
        self.write(text=text, type=ConsoleType.SUCCESS, bold=bold, font_size=font_size)

    def warning(self, text: str = "", bold: bool = False, font_size: Optional[int] = None):
        """快捷写入 WARNING 类型文字"""
        self.write(text=text, type=ConsoleType.WARNING, bold=bold, font_size=font_size)

    def danger(self, text: str = "", bold: bool = False, font_size: Optional[int] = None):
        """快捷写入 DANGER 类型文字（主题 error 语义色）"""
        self.write(text=text, type=ConsoleType.DANGER, bold=bold, font_size=font_size)

    def info(self, text: str = "", bold: bool = False, font_size: Optional[int] = None):
        """快捷写入 INFO 类型文字"""
        self.write(text=text, type=ConsoleType.INFO, bold=bold, font_size=font_size)

    def write_lines(self, lines: List[ConsoleLine]):
        """批量写入多行

        Args:
            lines: ConsoleLine 列表
        """
        removed_count = 0
        self._lines.extend(lines)
        if self.max_lines and len(self._lines) > self.max_lines:
            removed_count = len(self._lines) - self.max_lines
            self._lines = self._lines[removed_count:]
        if removed_count > 0:
            self._selection_clear()
        self.request_layout()

    def clear(self):
        """清空所有内容"""
        self._lines.clear()
        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_height = 0
        self._auto_scroll = True
        self._user_scrolled = False
        self.selection_start = -1
        self.selection_end = -1
        self.request_layout()

    def scroll_to_bottom(self):
        """滚动到底部并恢复自动跟随"""
        self.scroll_offset = self.max_scroll
        self._auto_scroll = True
        self._user_scrolled = False
        self._update_scrollbar()
        self._build_layout_lines()
        self.request_repaint()

    def _get_renderer(self):
        if self._renderer_cache:
            return self._renderer_cache
        window = self.get_root_window()
        renderer = getattr(window, "renderer", None)
        if window is not None and renderer is not None:
            self._renderer_cache = renderer
            return self._renderer_cache
        return None

    def _on_scrollbar_scroll(self, offset: int):
        self.scroll_offset = max(0, min(offset, self.max_scroll))
        if self.scroll_offset < self.max_scroll:
            self._user_scrolled = True
            self._auto_scroll = False
        else:
            self._user_scrolled = False
            self._auto_scroll = True
        self._build_layout_lines()
        self.request_repaint()

    def _on_mouse_wheel(self, event):
        if not self._hit_test_event(event):
            return
        if hasattr(event, "mouse") and event.mouse:
            delta = event.mouse.wheel_delta
            self.scroll_offset = max(0, min(self.scroll_offset - delta, self.max_scroll))
            at_bottom = self.scroll_offset >= self.max_scroll
            self._user_scrolled = not at_bottom
            self._auto_scroll = at_bottom
            self._update_scrollbar()
            self._build_layout_lines()
            self.request_repaint()
            event.stop_propagation()

    def _update_scrollbar(self):
        if self.scrollbar:
            viewport_height = self.height - self.padding_y * 2 if self.height > 0 else 100
            self.scrollbar.update_scroll_state(
                int(self.scroll_offset),
                int(self.max_scroll),
                max(1, int(viewport_height)),
                max(1, int(self._content_height)),
            )

    def _hit_test_event(self, event) -> bool:
        if not hasattr(event, "mouse") or not event.mouse:
            return False
        return self.hit_test(event.mouse.x, event.mouse.y)

    def _get_flat_text(self) -> str:
        return "\n".join(line.display_text for line in self._lines)

    def _get_flat_offset(self, line_index: int, char_in_line: int) -> int:
        return self._line_flat_offsets[line_index] + char_in_line

    def _get_char_index_from_xy(self, x: float, y: float) -> int:
        renderer = self._get_renderer()
        if not renderer or not self._layout_lines:
            return 0

        if y < 0:
            return 0

        for wl in self._layout_lines:
            line_screen_y = wl.y - self.padding_y
            if line_screen_y <= y < line_screen_y + wl.height + self.line_spacing:
                if x <= 0:
                    return self._get_flat_offset(wl.line_index, wl.char_start)

                text = wl.segment_text
                font = wl.line.effective_font
                for i in range(len(text) + 1):
                    prefix = text[:i]
                    prefix_w = renderer.measure_text(prefix, font)[0] if prefix else 0
                    if i < len(text):
                        next_prefix = text[: i + 1]
                        next_w = renderer.measure_text(next_prefix, font)[0]
                    else:
                        next_w = prefix_w + 10
                    mid = (prefix_w + next_w) / 2
                    if x < mid:
                        return self._get_flat_offset(wl.line_index, wl.char_start + i)
                    if x <= next_w:
                        return self._get_flat_offset(wl.line_index, wl.char_start + i + 1)
                return self._get_flat_offset(wl.line_index, wl.char_end)

        return len(self._get_flat_text())

    def _on_mouse_down(self, event):
        if not self.selectable:
            return
        if not self._hit_test_event(event):
            if self.selectable:
                window = self.get_root_window()
                if window and window.focus_manager.get_mouse_capture() is self:
                    window.focus_manager.release_mouse_capture(self)
            return

        lx, ly = event.local_x - self.padding_x, event.local_y - self.padding_y
        button = event.mouse.button if hasattr(event.mouse, "button") else "left"

        self._auto_scroll = False
        self._user_scrolled = True

        if button != "right":
            pos = self._get_char_index_from_xy(lx, ly)
            self._is_dragging = True
            self.selection_start = pos
            self.selection_end = pos
            self.request_repaint()
            self.request_focus()
            window = self.get_root_window()
            if window:
                window.focus_manager.request_mouse_capture(self)
            event.stop_propagation()

    def _on_context_menu(self, event):
        """右键菜单：复制 / 全选（保持当前选区，不抢焦点）。"""
        if not self.selectable or not self._hit_test_event(event):
            return
        show_text_context_menu(
            self,
            event.mouse.x,
            event.mouse.y,
            TextContextMenuActions(
                copy=self._copy_to_clipboard,
                has_selection=self.has_selection,
                select_all=self._select_all,
            ),
        )
        event.stop_propagation()

    def _on_mouse_move(self, event):
        if not self._is_dragging or not self.selectable:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        lx, ly = event.local_x - self.padding_x, event.local_y - self.padding_y
        pos = self._get_char_index_from_xy(lx, ly)
        if pos != self.selection_end:
            self.selection_end = pos
            self.request_repaint()

    def _on_mouse_up(self, event):
        if self._is_dragging:
            self._is_dragging = False
            window = self.get_root_window()
            if window and window.focus_manager.get_mouse_capture() is self:
                window.focus_manager.release_mouse_capture(self)

    def _on_double_click(self, event):
        if not self.selectable or not self._hit_test_event(event):
            return
        self._auto_scroll = False
        self._user_scrolled = True
        lx, ly = event.local_x - self.padding_x, event.local_y - self.padding_y
        pos = self._get_char_index_from_xy(lx, ly)
        flat_text = self._get_flat_text()
        start = pos
        end = pos
        while start > 0 and flat_text[start - 1].isalnum():
            start -= 1
        while end < len(flat_text) and flat_text[end].isalnum():
            end += 1
        self.selection_start = start
        self.selection_end = end
        self.request_repaint()
        event.stop_propagation()

    def _on_triple_click(self, event):
        if not self.selectable or not self._hit_test_event(event):
            return
        self._auto_scroll = False
        self._user_scrolled = True
        lx, ly = event.local_x - self.padding_x, event.local_y - self.padding_y
        pos = self._get_char_index_from_xy(lx, ly)
        flat_text = self._get_flat_text()
        start = pos
        end = pos
        while start > 0 and flat_text[start - 1] != "\n":
            start -= 1
        while end < len(flat_text) and flat_text[end] != "\n":
            end += 1
        self.selection_start = start
        self.selection_end = end
        self.request_repaint()
        event.stop_propagation()

    def _on_key_down(self, event):
        if not self.selectable:
            return
        if not hasattr(event, "key") or not event.key:
            return
        key_data = event.key
        ctrl_pressed = getattr(key_data, "ctrl", False)
        key_name = getattr(key_data, "key_name", "")
        if ctrl_pressed and key_name == "C" and self.has_selection():
            self._copy_to_clipboard()

    def has_selection(self) -> bool:
        if self.selection_start == -1 or self.selection_end == -1:
            return False
        if self.selection_start == self.selection_end:
            return False
        return True

    def _selection_clear(self):
        self.selection_start = -1
        self.selection_end = -1
        self._is_dragging = False

    def _copy_to_clipboard(self):
        if not self.has_selection():
            return
        flat_text = self._get_flat_text()
        start = min(self.selection_start, self.selection_end)
        end = max(self.selection_start, self.selection_end)
        selected_text = flat_text[start:end]
        if selected_text:
            from ...platform import get_system

            get_system().clipboard.set_text(selected_text)

    def _select_all(self):
        """全选控制台文本。"""
        text_len = len(self._get_flat_text())
        if text_len > 0:
            self.selection_start = 0
            self.selection_end = text_len
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (300.0, 200.0)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        width = constraints.max_width if constraints.max_width != float("inf") else 300
        height = constraints.max_height if constraints.max_height != float("inf") else 200

        self.width = width
        self.height = height

        self._content_height = self._calculate_content_height()

        viewport_h = height - self.padding_y * 2
        self.max_scroll = max(0.0, self._content_height - viewport_h)

        if self.max_scroll <= 0:
            self.scroll_offset = 0
            self._auto_scroll = True
            self._user_scrolled = False
        elif self._auto_scroll:
            self.scroll_offset = self.max_scroll
        else:
            self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        self._build_layout_lines()

        if self.scrollbar:
            self.scrollbar.update_scroll_state(
                int(self.scroll_offset),
                int(self.max_scroll),
                max(1, int(viewport_h)),
                max(1, int(self._content_height)),
            )
            sb_x = width - scrollbar_width - 2
            sb_y = self.padding_y
            sb_h = height - self.padding_y * 2
            self.scrollbar.set_bounds_internal(sb_x, sb_y, scrollbar_width, sb_h)

        return (width, height)

    def _get_content_width(self) -> float:
        sb_width = self.scrollbar.fixed_size if self.scrollbar else 0
        return max(1, self.width - sb_width - self.padding_x * 2)

    def _wrap_text(self, renderer, text: str, font: Font, max_width: float) -> List[str]:
        if not text:
            return [""]

        paragraphs = text.split("\n")
        all_lines: List[str] = []

        for paragraph in paragraphs:
            if not paragraph:
                all_lines.append("")
                continue

            if " " in paragraph:
                tokens = paragraph.split(" ")
            elif any("\u4e00" <= c <= "\u9fff" for c in paragraph):
                tokens = list(paragraph)
            else:
                tokens = [paragraph]

            current_line = ""
            for token in tokens:
                separator = " " if current_line and " " in paragraph else ""
                test_line = current_line + separator + token
                tw, _ = renderer.measure_text(test_line, font)

                if tw <= max_width:
                    current_line = test_line
                else:
                    if current_line:
                        all_lines.append(current_line)
                    tw_single, _ = renderer.measure_text(token, font)
                    if tw_single > max_width and len(token) > 1:
                        char_line = ""
                        for ch in token:
                            test_cl = char_line + ch
                            tcw, _ = renderer.measure_text(test_cl, font)
                            if tcw <= max_width:
                                char_line = test_cl
                            else:
                                if char_line:
                                    all_lines.append(char_line)
                                char_line = ch
                        if char_line:
                            all_lines.append(char_line)
                    else:
                        current_line = token

            if current_line:
                all_lines.append(current_line)

        return all_lines if all_lines else [text]

    def _calculate_content_height(self) -> float:
        renderer = self._get_renderer()
        if not renderer or not self._lines:
            return 0.0

        total = 0.0
        max_w = self._get_content_width()
        if max_w <= 0:
            max_w = 200

        for line in self._lines:
            font = line.effective_font
            text = line.display_text if line.display_text else " "
            wrapped = self._wrap_text(renderer, text, font, max_w)
            _, line_h = renderer.measure_text("A", font)
            total += (line_h + self.line_spacing) * len(wrapped)
        return total

    def _build_layout_lines(self):
        renderer = self._get_renderer()
        self._layout_lines.clear()
        self._line_flat_offsets.clear()
        if not renderer:
            return

        max_w = self._get_content_width()
        if max_w <= 0:
            max_w = 200

        y = self.padding_y - self.scroll_offset
        flat_offset = 0

        for line_idx, line in enumerate(self._lines):
            self._line_flat_offsets.append(flat_offset)

            text = line.display_text if line.display_text else " "
            font = line.effective_font
            wrapped = self._wrap_text(renderer, text, font, max_w)
            _, line_h = renderer.measure_text("A", font)

            char_pos = 0
            for seg_text in wrapped:
                seg_len = len(seg_text)
                wl = _WrappedLine(
                    line=line,
                    line_index=line_idx,
                    segment_text=seg_text,
                    char_start=char_pos,
                    char_end=char_pos + seg_len,
                    x=self.padding_x,
                    y=y,
                    height=line_h,
                )
                self._layout_lines.append(wl)
                y += line_h + self.line_spacing

                char_pos += seg_len
                if char_pos < len(text) and text[char_pos] == "\n":
                    char_pos += 1

            flat_offset += len(line.display_text) + 1

    def render(self, context: IGraphicsContext):
        self._renderer_cache = context

        viewport_w = self.width
        viewport_h = self.height
        sb_width = self.scrollbar.fixed_size if self.scrollbar else 0

        content_w = viewport_w - sb_width

        # 绘制背景（覆盖全宽，包括滚动条区域）。圆角为 0 时也必须有背景，
        # 否则默认控制台没有终端底色、只有文字浮在父容器上。
        bg_rect = Rect(0, 0, viewport_w, viewport_h)
        context.draw_rectangle(
            bg_rect,
            fill_color=self.effective_bg_color,
            border_color=None,
            radius=self.border_radius,
        )

        context.save_clip()
        context.clip_rect(0, 0, content_w, viewport_h)

        if not self._layout_lines:
            self._build_layout_lines()

        if self.has_selection() and self.selectable:
            self._render_selection(context)

        for wl in self._layout_lines:
            # 视口外行不绘制：大缓冲时避免逐行 draw_text 造成整帧卡顿
            if wl.y + wl.height < 0 or wl.y > viewport_h:
                continue
            text = wl.segment_text
            if not text:
                continue
            font = wl.line.effective_font
            # effective_color 现在直接返回 Color 实例
            color_obj = wl.line.effective_color
            text_rect = Rect(wl.x, wl.y, content_w - wl.x, wl.height)
            context.draw_text(text, text_rect, font, color_obj)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.paint(context)

    def _render_selection(self, context: IGraphicsContext):
        flat_text = self._get_flat_text()
        start = min(self.selection_start, self.selection_end)
        end = max(self.selection_start, self.selection_end)
        if start >= len(flat_text) or end <= 0:
            return

        sel_color = theme_manager.current_theme.text_selection_bg

        for wl in self._layout_lines:
            if wl.y + wl.height < 0 or wl.y > self.height:
                continue
            text = wl.segment_text
            if not text:
                continue
            font = wl.line.effective_font

            seg_flat_start = self._get_flat_offset(wl.line_index, wl.char_start)
            seg_flat_end = self._get_flat_offset(wl.line_index, wl.char_end)

            if end <= seg_flat_start or start >= seg_flat_end:
                continue

            sel_start_in_seg = max(0, start - seg_flat_start)
            sel_end_in_seg = min(len(text), end - seg_flat_start)

            prefix_start = text[:sel_start_in_seg]
            prefix_end = text[:sel_end_in_seg]
            sel_start_x = context.measure_text(prefix_start, font)[0] if prefix_start else 0
            sel_end_x = context.measure_text(prefix_end, font)[0] if prefix_end else 0
            sel_width = sel_end_x - sel_start_x

            sel_rect = Rect(wl.x + sel_start_x, wl.y, sel_width, wl.height)
            context.draw_rectangle(sel_rect, fill_color=sel_color)
