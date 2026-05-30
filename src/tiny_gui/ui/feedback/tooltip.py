"""
Tooltip 文字提示组件
鼠标悬停时显示提示信息
"""

import time
from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ..enums import ComponentSize, TooltipPosition


class Tooltip(Component):
    """
    文字提示组件

    特性：
    - 鼠标悬停延迟显示
    - 支持四个方向弹出
    - 支持自定义内容
    - 自动调整位置避免溢出
    - 支持自定义延迟时间

    用法：
        Tooltip(
            content="这是一段提示文字",
            child=Text(text="悬停查看")
        )
    """

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'font_size': DesignTokens.typography.FONT_SIZE_XS,
            'padding': 6,
        },
        ComponentSize.DEFAULT: {
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
            'padding': 8,
        },
        ComponentSize.LARGE: {
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
            'padding': 10,
        }
    }

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str):
        self._content = value
        self.request_repaint()

    @property
    def position(self) -> TooltipPosition:
        return self._position

    @position.setter
    def position(self, value):
        self._position = self.convert_enum(value, TooltipPosition)
        self.request_repaint()

    @property
    def delay(self) -> float:
        return self._delay

    @delay.setter
    def delay(self, value: float):
        self._delay = value

    def __init__(
        self,
        content: str = "",
        child: Component = None,
        position: Union[TooltipPosition, str] = TooltipPosition.TOP,
        delay: float = 0.3,
        color: str = None,
        text_color: str = None,
        font_size: int = None,
        padding: int = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        **kwargs
    ):
        super().__init__(**kwargs)

        self._size = self.convert_enum(size, ComponentSize)
        self.content = content
        self.position = position
        self.delay = delay
        self._child = child
        self.bg_color = color
        self.text_color = text_color
        self.font_size = font_size
        self._tooltip_padding = padding

        self._visible_tooltip = False
        self._hover_start_time = 0
        self._tooltip_width = 0
        self._tooltip_height = 0
        self._tooltip_lines = []
        self._max_width = 300
        self._show_timer_id = None

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)

    @property
    def bg_color(self) -> Optional[str]:
        return self._bg_color

    @bg_color.setter
    def bg_color(self, val: Optional[str]):
        self._bg_color = val
        self.request_repaint()

    @property
    def text_color(self) -> Optional[str]:
        return self._text_color

    @text_color.setter
    def text_color(self, val: Optional[str]):
        self._text_color = val
        self.request_repaint()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, val: Optional[int]):
        self._font_size = val
        self.request_repaint()

    @property
    def effective_color(self) -> str:
        if self._bg_color is not None:
            return self._bg_color
        return '#303133'

    @property
    def effective_text_color(self) -> str:
        if self._text_color is not None:
            return self._text_color
        return '#ffffff'

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    @property
    def effective_padding(self) -> int:
        if self._tooltip_padding is not None:
            return self._tooltip_padding
        return self._SIZE_CONFIG[self._size]['padding']

    def _handle_mouse_enter(self, event):
        self._hover_start_time = time.time()
        self._schedule_show()

    def _schedule_show(self):
        if self._visible_tooltip or not self._content:
            return

        window = self.get_root_window()
        if not window or not hasattr(window, 'timer_manager'):
            return

        delay_ms = int(self._delay * 1000)
        self._show_timer_id = window.timer_manager.set_timer(
            self._on_show_timer, delay_ms
        )

    def _on_show_timer(self):
        if self._hover_start_time == 0:
            return
        elapsed = time.time() - self._hover_start_time
        if elapsed >= self._delay and not self._visible_tooltip:
            self._visible_tooltip = True
            self._measure_tooltip()
            self.request_repaint()
        self._show_timer_id = None

    def _cancel_show_timer(self):
        if self._show_timer_id is not None:
            window = self.get_root_window()
            if window and hasattr(window, 'timer_manager'):
                window.timer_manager.kill_timer(self._show_timer_id)
            self._show_timer_id = None

    def _handle_mouse_leave(self, event):
        self._hover_start_time = 0
        self._cancel_show_timer()
        if self._visible_tooltip:
            self._visible_tooltip = False
            self.request_repaint()

    @staticmethod
    def _wrap_text(text: str, max_width: float, font_size: float):
        lines = []
        current_line = ""
        current_width = 0.0

        for ch in text:
            is_chinese = '\u4e00' <= ch <= '\u9fff'
            char_width = font_size if is_chinese else font_size * 0.6

            if current_width + char_width > max_width and current_line:
                lines.append(current_line)
                current_line = ch
                current_width = char_width
            else:
                current_line += ch
                current_width += char_width

        if current_line:
            lines.append(current_line)
        return lines if lines else [""]

    def _measure_tooltip(self):
        char_count = len(self._content)
        chinese_chars = sum(1 for c in self._content if '\u4e00' <= c <= '\u9fff')
        other_chars = char_count - chinese_chars
        single_line_width = chinese_chars * self.effective_font_size + other_chars * (self.effective_font_size * 0.6) + self.effective_padding * 2

        max_tw = self._max_width

        if single_line_width <= max_tw:
            self._tooltip_width = single_line_width
            self._tooltip_height = self.effective_font_size + self.effective_padding * 2
            self._tooltip_lines = [self._content]
        else:
            content_width = max_tw - self.effective_padding * 2
            self._tooltip_lines = self._wrap_text(self._content, content_width, self.effective_font_size)
            self._tooltip_width = max_tw
            line_height = self.effective_font_size + 4
            self._tooltip_height = len(self._tooltip_lines) * line_height + self.effective_padding * 2

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            child_constraints = BoxConstraints(
                min_width=constraints.min_width,
                max_width=constraints.max_width,
                min_height=constraints.min_height,
                max_height=constraints.max_height,
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
            self.width = child_w
            self.height = child_h
        else:
            self.width = 0
            self.height = 0
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._child and self._child.visible:
            orig_x, orig_y = self._child.x, self._child.y
            self._child.x = self.x + orig_x
            self._child.y = self.y + orig_y
            self._child.render(context)
            self._child.x, self._child.y = orig_x, orig_y

        if self._visible_tooltip and self._content:
            self._render_tooltip(context)

    def _render_tooltip(self, context: IGraphicsContext):
        tw = self._tooltip_width
        th = self._tooltip_height
        gap = 6

        abs_x, abs_y = self.get_absolute_position()

        if self._position == TooltipPosition.TOP:
            tx = abs_x + (self.width - tw) / 2
            ty = abs_y - th - gap
        elif self._position == TooltipPosition.BOTTOM:
            tx = abs_x + (self.width - tw) / 2
            ty = abs_y + self.height + gap
        elif self._position == TooltipPosition.LEFT:
            tx = abs_x - tw - gap
            ty = abs_y + (self.height - th) / 2
        else:
            tx = abs_x + self.width + gap
            ty = abs_y + (self.height - th) / 2

        root = self.get_root_window()
        if root:
            margin = 8
            max_x = root.width - tw - margin
            max_y = root.height - th - margin
            tx = max(margin, min(tx, max_x))
            ty = max(margin, min(ty, max_y))

        bg_rgb = DesignTokens.colors.to_rgb(self.effective_color)
        text_rgb = DesignTokens.colors.to_rgb(self.effective_text_color)

        arrow_size = 6
        child_cx = abs_x + self.width / 2
        child_cy = abs_y + self.height / 2
        radius = 4

        path = context.create_path()

        if self._position == TooltipPosition.TOP:
            tip_x = child_cx
            tip_x = max(tx + arrow_size, min(tip_x, tx + tw - arrow_size))
            path.move_to(tip_x - arrow_size, ty + th)
            path.line_to(tip_x, abs_y)
            path.line_to(tip_x + arrow_size, ty + th)
            path.line_to(tx + tw - radius, ty + th)
            path.arc_to(Rect(tx + tw - radius * 2, ty + th - radius * 2, radius * 2, radius * 2), 90, -90)
            path.line_to(tx + tw, ty + radius)
            path.arc_to(Rect(tx + tw - radius * 2, ty, radius * 2, radius * 2), 0, -90)
            path.line_to(tx + radius, ty)
            path.arc_to(Rect(tx, ty, radius * 2, radius * 2), 270, -90)
            path.line_to(tx, ty + th)
            path.line_to(tip_x - arrow_size, ty + th)
        elif self._position == TooltipPosition.BOTTOM:
            tip_x = child_cx
            tip_x = max(tx + arrow_size, min(tip_x, tx + tw - arrow_size))
            path.move_to(tip_x - arrow_size, ty)
            path.line_to(tip_x, abs_y + self.height)
            path.line_to(tip_x + arrow_size, ty)
            path.line_to(tx + tw - radius, ty)
            path.arc_to(Rect(tx + tw - radius * 2, ty, radius * 2, radius * 2), 270, 90)
            path.line_to(tx + tw, ty + th - radius)
            path.arc_to(Rect(tx + tw - radius * 2, ty + th - radius * 2, radius * 2, radius * 2), 0, 90)
            path.line_to(tx + radius, ty + th)
            path.arc_to(Rect(tx, ty + th - radius * 2, radius * 2, radius * 2), 90, 90)
            path.line_to(tx, ty + radius)
            path.arc_to(Rect(tx, ty, radius * 2, radius * 2), 180, 90)
            path.line_to(tip_x - arrow_size, ty)
        elif self._position == TooltipPosition.LEFT:
            tip_y = child_cy
            tip_y = max(ty + arrow_size, min(tip_y, ty + th - arrow_size))
            path.move_to(tx + tw, tip_y - arrow_size)
            path.line_to(abs_x, tip_y)
            path.line_to(tx + tw, tip_y + arrow_size)
            path.line_to(tx + tw, ty + th - radius)
            path.arc_to(Rect(tx + tw - radius * 2, ty + th - radius * 2, radius * 2, radius * 2), 0, 90)
            path.line_to(tx + radius, ty + th)
            path.arc_to(Rect(tx, ty + th - radius * 2, radius * 2, radius * 2), 90, 90)
            path.line_to(tx, ty + radius)
            path.arc_to(Rect(tx, ty, radius * 2, radius * 2), 180, 90)
            path.line_to(tx + tw - radius, ty)
            path.arc_to(Rect(tx + tw - radius * 2, ty, radius * 2, radius * 2), 270, 90)
            path.line_to(tx + tw, tip_y - arrow_size)
        else:  # RIGHT
            tip_y = child_cy
            tip_y = max(ty + arrow_size, min(tip_y, ty + th - arrow_size))
            path.move_to(tx, tip_y - arrow_size)
            path.line_to(abs_x + self.width, tip_y)
            path.line_to(tx, tip_y + arrow_size)
            path.line_to(tx, ty + th - radius)
            path.arc_to(Rect(tx, ty + th - radius * 2, radius * 2, radius * 2), 180, -90)
            path.line_to(tx + tw - radius, ty + th)
            path.arc_to(Rect(tx + tw - radius * 2, ty + th - radius * 2, radius * 2, radius * 2), 90, -90)
            path.line_to(tx + tw, ty + radius)
            path.arc_to(Rect(tx + tw - radius * 2, ty, radius * 2, radius * 2), 0, -90)
            path.line_to(tx + radius, ty)
            path.arc_to(Rect(tx, ty, radius * 2, radius * 2), 270, -90)
            path.line_to(tx, tip_y - arrow_size)

        path.close()
        context.draw_path(path, fill_color=Color.from_tuple(bg_rgb))
        path.dispose()

        font = Font(size=self.effective_font_size, weight=400)
        lines = self._tooltip_lines if self._tooltip_lines else [self._content]
        line_height = self.effective_font_size + 4
        for i, line in enumerate(lines):
            text_rect = Rect(
                tx + self.effective_padding,
                ty + self.effective_padding + i * line_height,
                tw - self.effective_padding * 2,
                self.effective_font_size
            )
            context.draw_text(line, text_rect, font, Color.from_tuple(text_rgb))

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
