"""
Popover 气泡卡片组件
鼠标点击/悬停时弹出气泡式卡片
"""

import time
from typing import Callable, Optional, Tuple, Union

from ...core import Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import PopoverPosition, TriggerMode


class _PopoverOverlay(Component):
    def __init__(self, popover: "Popover"):
        super().__init__()
        self._popover = popover

    def render(self, context: IGraphicsContext):
        if self._popover._popover_visible and self._popover._content:
            self._popover._render_popover(context)


class Popover(Component):
    """
    气泡卡片组件

    特性：
    - 支持点击或悬停触发
    - 支持四个方向弹出
    - 支持标题和内容
    - 支持自定义宽度
    - 点击外部关闭

    用法：
        Popover(
            title="提示",
            content="这是一段说明文字",
            child=Button(text="点击查看")
        )

    """

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value
        self.request_repaint()

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str):
        self._content = value
        self.request_repaint()

    @property
    def position(self) -> PopoverPosition:
        return self._position

    @position.setter
    def position(self, value):
        self._position = self.convert_enum(value, PopoverPosition)
        self.request_repaint()

    @property
    def trigger(self) -> TriggerMode:
        return self._trigger

    @trigger.setter
    def trigger(self, value):
        self._trigger = self.convert_enum(value, TriggerMode)

    @property
    def popover_visible(self) -> bool:
        return self._popover_visible

    @popover_visible.setter
    def popover_visible(self, value: bool):
        if self._popover_visible != value:
            self._popover_visible = value
            self.request_repaint()

    _popover_visible: bool

    def __init__(
        self,
        title: str = "",
        content: str = "",
        child: Optional[Component] = None,
        position: Union[PopoverPosition, str] = PopoverPosition.BOTTOM,
        trigger: Union[TriggerMode, str] = TriggerMode.CLICK,
        width: float = 200,
        on_show: Optional[Callable] = None,
        on_hide: Optional[Callable] = None,
        **kwargs,
    ):
        """
        Args:
            title: 卡片标题
            content: 卡片内容文字
            child: 触发气泡的子组件
            position: 气泡弹出位置，可选值 TOP/BOTTOM/LEFT/RIGHT
            trigger: 触发模式，可选值 CLICK/HOVER
            width: 气泡卡片宽度
            on_show: 显示回调
            on_hide: 隐藏回调
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._popover_visible = False
        self._hovered = False
        self._hover_start_time: float = 0
        self._child = child
        self._on_show = on_show
        self._on_hide = on_hide

        # property 参数走 setter
        self.title = title
        self.content = content
        self.position = self.convert_enum(position, PopoverPosition)
        self.trigger = self.convert_enum(trigger, TriggerMode)
        self._popover_width = width

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _handle_mouse_enter(self, event):
        self._hovered = True
        if self._trigger == TriggerMode.HOVER:
            self._hover_start_time = time.time()
            self._show_popover()
    def _handle_mouse_leave(self, event):
        self._hovered = False
        if self._trigger == TriggerMode.HOVER:
            self._hide_popover()

    def _handle_mouse_down(self, event):
        if self._trigger == TriggerMode.CLICK:
            if self._popover_visible:
                self._hide_popover()
            else:
                self._show_popover()

    def _show_popover(self):
        if not self._popover_visible:
            self._popover_visible = True
            root = self.get_root_window()
            if root:
                if not hasattr(self, "_overlay"):
                    self._overlay = _PopoverOverlay(self)
                root.overlay_stack.push(self._overlay, layer_name="popover")
            if self._on_show is not None:
                self._on_show()
            self.request_repaint()

    def _hide_popover(self):
        if self._popover_visible:
            self._popover_visible = False
            root = self.get_root_window()
            if root and hasattr(self, "_overlay"):
                root.overlay_stack.pop(self._overlay)
            if self._on_hide is not None:
                self._on_hide()
            self.request_repaint()

    def _get_popover_size(self) -> Tuple[float, float]:
        content_font = theme_manager.current_theme.font_size_base
        title_font = theme_manager.current_theme.font_size_lg
        padding_h = theme_manager.current_theme.popover_padding_h
        padding_v = theme_manager.current_theme.popover_padding_v

        title_h = title_font + 8 if self._title else 0
        lines = self._wrap_text(self._content, self._popover_width - padding_h * 2, content_font)
        content_h = len(lines) * (content_font + 4)

        total_h = title_h + content_h + padding_v * 2
        if self._title:
            total_h += 4
        return (self._popover_width, total_h)

    @staticmethod
    def _wrap_text(text: str, max_width: float, font_size: float):
        lines = []
        current_line = ""
        current_width = 0.0

        for ch in text:
            is_chinese = "\u4e00" <= ch <= "\u9fff"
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

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._child:
            child_w, child_h = self._child.get_preferred_size()
            return (float(child_w), float(child_h))
        return (0.0, 0.0)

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
        if self._child:
            self._child.paint(context)

    def _render_popover(self, context: IGraphicsContext):
        pw, ph = self._get_popover_size()
        gap = 8

        abs_x, abs_y = self.get_absolute_position()

        if self._position == PopoverPosition.TOP:
            px = abs_x + (self.width - pw) / 2
            py = abs_y - ph - gap
        elif self._position == PopoverPosition.BOTTOM:
            px = abs_x + (self.width - pw) / 2
            py = abs_y + self.height + gap
        elif self._position == PopoverPosition.LEFT:
            px = abs_x - pw - gap
            py = abs_y + (self.height - ph) / 2
        else:
            px = abs_x + self.width + gap
            py = abs_y + (self.height - ph) / 2

        root = self.get_root_window()
        if root:
            margin = 8
            max_x = root.width - pw - margin
            max_y = root.height - ph - margin
            px = max(margin, min(px, max_x))
            py = max(margin, min(py, max_y))

        # ✅ antd 语义：Popover 浮层 = colorBgElevated + boxShadow + 圆角 borderRadiusLG
        bg_color = theme_manager.current_theme.bg_elevated
        border_color = theme_manager.current_theme.border_secondary
        text_color = theme_manager.current_theme.text
        title_color_tok = theme_manager.current_theme.text
        divider_color = theme_manager.current_theme.border_secondary
        shadow_color = theme_manager.current_theme.shadow_medium_color

        arrow_size = 6
        child_cx = abs_x + self.width / 2
        child_cy = abs_y + self.height / 2
        radius = theme_manager.current_theme.border_radius_lg

        path = context.create_path()

        if self._position == PopoverPosition.TOP:
            tip_x = child_cx
            tip_x = max(px + arrow_size, min(tip_x, px + pw - arrow_size))
            path.move_to(tip_x - arrow_size, py + ph)
            path.line_to(tip_x, abs_y)
            path.line_to(tip_x + arrow_size, py + ph)
            path.line_to(px + pw - radius, py + ph)
            path.arc_to(Rect(px + pw - radius * 2, py + ph - radius * 2, radius * 2, radius * 2), 90, -90)
            path.line_to(px + pw, py + radius)
            path.arc_to(Rect(px + pw - radius * 2, py, radius * 2, radius * 2), 0, -90)
            path.line_to(px + radius, py)
            path.arc_to(Rect(px, py, radius * 2, radius * 2), 270, -90)
            path.line_to(px, py + ph)
            path.line_to(tip_x - arrow_size, py + ph)
        elif self._position == PopoverPosition.BOTTOM:
            tip_x = child_cx
            tip_x = max(px + arrow_size, min(tip_x, px + pw - arrow_size))
            path.move_to(tip_x - arrow_size, py)
            path.line_to(tip_x, abs_y + self.height)
            path.line_to(tip_x + arrow_size, py)
            path.line_to(px + pw - radius, py)
            path.arc_to(Rect(px + pw - radius * 2, py, radius * 2, radius * 2), 270, 90)
            path.line_to(px + pw, py + ph - radius)
            path.arc_to(Rect(px + pw - radius * 2, py + ph - radius * 2, radius * 2, radius * 2), 0, 90)
            path.line_to(px + radius, py + ph)
            path.arc_to(Rect(px, py + ph - radius * 2, radius * 2, radius * 2), 90, 90)
            path.line_to(px, py + radius)
            path.arc_to(Rect(px, py, radius * 2, radius * 2), 180, 90)
            path.line_to(tip_x - arrow_size, py)
        elif self._position == PopoverPosition.LEFT:
            tip_y = child_cy
            tip_y = max(py + arrow_size, min(tip_y, py + ph - arrow_size))
            path.move_to(px + pw, tip_y - arrow_size)
            path.line_to(abs_x, tip_y)
            path.line_to(px + pw, tip_y + arrow_size)
            path.line_to(px + pw, py + ph - radius)
            path.arc_to(Rect(px + pw - radius * 2, py + ph - radius * 2, radius * 2, radius * 2), 0, 90)
            path.line_to(px + radius, py + ph)
            path.arc_to(Rect(px, py + ph - radius * 2, radius * 2, radius * 2), 90, 90)
            path.line_to(px, py + radius)
            path.arc_to(Rect(px, py, radius * 2, radius * 2), 180, 90)
            path.line_to(px + pw - radius, py)
            path.arc_to(Rect(px + pw - radius * 2, py, radius * 2, radius * 2), 270, 90)
            path.line_to(px + pw, tip_y - arrow_size)
        else:  # RIGHT
            tip_y = child_cy
            tip_y = max(py + arrow_size, min(tip_y, py + ph - arrow_size))
            path.move_to(px, tip_y - arrow_size)
            path.line_to(abs_x + self.width, tip_y)
            path.line_to(px, tip_y + arrow_size)
            path.line_to(px, py + ph - radius)
            path.arc_to(Rect(px, py + ph - radius * 2, radius * 2, radius * 2), 180, -90)
            path.line_to(px + pw - radius, py + ph)
            path.arc_to(Rect(px + pw - radius * 2, py + ph - radius * 2, radius * 2, radius * 2), 90, -90)
            path.line_to(px + pw, py + radius)
            path.arc_to(Rect(px + pw - radius * 2, py, radius * 2, radius * 2), 0, -90)
            path.line_to(px + radius, py)
            path.arc_to(Rect(px, py, radius * 2, radius * 2), 270, -90)
            path.line_to(px, tip_y - arrow_size)

        path.close()

        # 阴影底衬（boxShadow 语义）
        shadow_rect = Rect(px + 1, py + 3, pw, ph)
        context.draw_rectangle(shadow_rect, fill_color=shadow_color, radius=radius)

        context.draw_path(
            path, fill_color=bg_color, border_color=border_color, border_width=1.0
        )

        path.dispose()

        padding_h = theme_manager.current_theme.popover_padding_h
        padding_v = theme_manager.current_theme.popover_padding_v
        content_font_size = theme_manager.current_theme.font_size_base
        y_cursor = py + padding_v

        if self._title:
            title_font = Font(size=theme_manager.current_theme.font_size_lg, weight=700)
            title_rect = Rect(
                px + padding_h, y_cursor, pw - padding_h * 2, theme_manager.current_theme.font_size_lg
            )
            context.draw_text(self._title, title_rect, title_font, title_color_tok)
            y_cursor += theme_manager.current_theme.font_size_lg + 8

            context.draw_line(
                px + padding_h, y_cursor - 4, px + pw - padding_h, y_cursor - 4, divider_color, 1
            )

        content_font = Font(size=content_font_size, weight=400)
        lines = self._wrap_text(self._content, pw - padding_h * 2, content_font_size)
        line_height = content_font_size + 4
        for line in lines:
            line_rect = Rect(px + padding_h, y_cursor, pw - padding_h * 2, line_height)
            context.draw_text(line, line_rect, content_font, text_color)
            y_cursor += line_height

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
