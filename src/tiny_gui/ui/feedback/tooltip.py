"""
Tooltip 文字提示组件
鼠标悬停时显示提示信息
"""

import time
from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ..enums import TooltipPosition


class _TooltipOverlay(Component):
    """Overlay 组件，用于在 z-index 层级渲染 Tooltip 气泡"""
    def __init__(self, tooltip: 'Tooltip'):
        super().__init__()
        self._tooltip = tooltip

    def render(self, context: IGraphicsContext):
        if self._tooltip._visible_tooltip and self._tooltip._content:
            self._tooltip._render_tooltip(context)


class Tooltip(Component):
    """
    文字提示组件

    特性：
    - 鼠标悬停延迟显示
    - 支持四个方向弹出
    - 支持自定义内容
    - 自动调整位置避免溢出
    - 支持自定义延迟时间
    - 支持手动 show/hide 模式（用于 Chart 等场景）
    - 支持指定箭头目标位置
    - 支持自动获取最大 z-index

    用法：
        # 自动模式（鼠标悬停显示）
        Tooltip(
            content="这是一段提示文字",
            child=Text(text="悬停查看")
        )

        # 手动模式
        tooltip = Tooltip(content="提示内容")
        tooltip.show(x=100, y=200, arrow_target_x=150, arrow_target_y=200)

    """

    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_SM
    DEFAULT_PADDING = 8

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
        font_size: int = DEFAULT_FONT_SIZE,
        padding: int = DEFAULT_PADDING,
        auto_max_zindex: bool = False,
        **kwargs
    ):
        """
        Args:
            content: 提示文字内容
            child: 触发提示的子组件（None 则为手动模式）
            position: 提示框位置，可选值 TOP/BOTTOM/LEFT/RIGHT
            delay: 悬停延迟显示时间（秒）
            color: 提示框背景色，None 使用默认值
            text_color: 提示文字颜色，None 使用默认值
            font_size: 字体大小
            padding: 内边距
            auto_max_zindex: 是否自动获取当前最大 z-index + 1 注册（确保在最顶层）
        """
        super().__init__(**kwargs)

        self.content = content
        self.position = position
        self.delay = delay
        self._child = child
        self.bg_color = color
        self.text_color = text_color
        self.font_size = font_size
        self.padding = padding

        self._visible_tooltip = False
        self._hover_start_time = 0
        self._tooltip_width = 0
        self._tooltip_height = 0
        self._tooltip_lines = []
        self._max_width = 300
        self._show_timer_id = None

        self._overlay = None
        self._arrow_target_x = None
        self._arrow_target_y = None
        self._auto_max_zindex = auto_max_zindex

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
    def padding(self):
        return self._tooltip_padding

    @padding.setter
    def padding(self, value):
        self._tooltip_padding = value
        self.request_layout()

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

    def show(self, x: float = None, y: float = None):
        """手动显示 Tooltip（重复调用时更新位置，不重复注册）

        Args:
            x: 箭头指向的目标 X 坐标（窗口绝对坐标）
            y: 箭头指向的目标 Y 坐标（窗口绝对坐标）
        """
        self._arrow_target_x = x
        self._arrow_target_y = y
        self._measure_tooltip()

        if not self._visible_tooltip:
            self._visible_tooltip = True
            root = self.get_root_window()
            if root:
                if self._overlay is None:
                    self._overlay = _TooltipOverlay(self)

                if self._auto_max_zindex:
                    max_z = root.zindex_manager.get_max_zindex()
                    root.zindex_manager.register_component(self._overlay, z_index=max_z + 1)
                else:
                    root.zindex_manager.register_component(self._overlay, layer_name='tooltip')

        self.request_repaint()

    def hide(self):
        """手动隐藏 Tooltip"""
        if not self._visible_tooltip:
            return

        self._visible_tooltip = False
        self._arrow_target_x = None
        self._arrow_target_y = None

        root = self.get_root_window()
        if root and self._overlay is not None:
            root.zindex_manager.unregister_component(self._overlay)

        self.request_repaint()

    def close(self):
        self.hide()

    def unmount(self):
        if self._overlay is not None:
            root = self.get_root_window()
            if root:
                root.zindex_manager.unregister_component(self._overlay)
            self._overlay = None
        super().unmount()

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
        padding = self._tooltip_padding
        font_size = self._font_size
        max_tw = self._max_width
        content_width = max_tw - padding * 2

        raw_segments = self._content.split('\n')
        all_lines = []
        max_line_width = 0.0

        for segment in raw_segments:
            chinese_chars = sum(1 for c in segment if '\u4e00' <= c <= '\u9fff')
            other_chars = len(segment) - chinese_chars
            segment_width = chinese_chars * font_size + other_chars * (font_size * 0.6)

            if segment_width <= content_width:
                all_lines.append(segment)
                max_line_width = max(max_line_width, segment_width)
            else:
                wrapped = self._wrap_text(segment, content_width, font_size)
                all_lines.extend(wrapped)
                for wl in wrapped:
                    wl_chinese = sum(1 for c in wl if '\u4e00' <= c <= '\u9fff')
                    wl_other = len(wl) - wl_chinese
                    wl_width = wl_chinese * font_size + wl_other * (font_size * 0.6)
                    max_line_width = max(max_line_width, wl_width)

        self._tooltip_lines = all_lines if all_lines else ['']
        self._tooltip_width = max_line_width + padding * 2
        line_height = font_size + 4
        self._tooltip_height = len(all_lines) * line_height + padding * 2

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
            self._child.render(context)

        if self._overlay is None and self._visible_tooltip and self._content:
            self._render_tooltip(context)

    def _get_arrow_target(self):
        """获取箭头目标点坐标"""
        if self._arrow_target_x is not None and self._arrow_target_y is not None:
            return (self._arrow_target_x, self._arrow_target_y)

        if self._child:
            abs_x, abs_y = self.get_absolute_position()
            child_cx = abs_x + self.width / 2
            child_cy = abs_y + self.height / 2
            if self._position == TooltipPosition.TOP:
                return (child_cx, abs_y)
            elif self._position == TooltipPosition.BOTTOM:
                return (child_cx, abs_y + self.height)
            elif self._position == TooltipPosition.LEFT:
                return (abs_x, child_cy)
            else:
                return (abs_x + self.width, child_cy)

        return (0, 0)

    def _render_tooltip(self, context: IGraphicsContext):
        tw = self._tooltip_width
        th = self._tooltip_height
        gap = 6

        arrow_tip_x, arrow_tip_y = self._get_arrow_target()

        if self._position == TooltipPosition.TOP:
            tx = arrow_tip_x - tw / 2
            ty = arrow_tip_y - th - gap
        elif self._position == TooltipPosition.BOTTOM:
            tx = arrow_tip_x - tw / 2
            ty = arrow_tip_y + gap
        elif self._position == TooltipPosition.LEFT:
            tx = arrow_tip_x - tw - gap
            ty = arrow_tip_y - th / 2
        else:
            tx = arrow_tip_x + gap
            ty = arrow_tip_y - th / 2

        root = self.get_root_window()
        if root:
            margin = 8
            max_x = root.width - tw - margin
            max_y = root.height - th - margin
            tx = max(margin, min(tx, max_x))
            ty = max(margin, min(ty, max_y))

        bg_rgb = Color.from_hex(self.effective_color).to_rgb()
        text_rgb = Color.from_hex(self.effective_text_color).to_rgb()

        arrow_size = 6
        radius = 4

        path = context.create_path()

        if self._position == TooltipPosition.TOP:
            tip_x = arrow_tip_x
            tip_x = max(tx + arrow_size, min(tip_x, tx + tw - arrow_size))
            path.move_to(tip_x - arrow_size, ty + th)
            path.line_to(tip_x, arrow_tip_y)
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
            tip_x = arrow_tip_x
            tip_x = max(tx + arrow_size, min(tip_x, tx + tw - arrow_size))
            path.move_to(tip_x - arrow_size, ty)
            path.line_to(tip_x, arrow_tip_y)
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
            tip_y = arrow_tip_y
            tip_y = max(ty + arrow_size, min(tip_y, ty + th - arrow_size))
            path.move_to(tx + tw, tip_y - arrow_size)
            path.line_to(arrow_tip_x, tip_y)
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
        else:
            tip_y = arrow_tip_y
            tip_y = max(ty + arrow_size, min(tip_y, ty + th - arrow_size))
            path.move_to(tx, tip_y - arrow_size)
            path.line_to(arrow_tip_x, tip_y)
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

        font = Font(size=self._font_size, weight=400)
        lines = self._tooltip_lines if self._tooltip_lines else [self._content]
        line_height = self._font_size + 4
        for i, line in enumerate(lines):
            text_rect = Rect(
                tx + self._tooltip_padding,
                ty + self._tooltip_padding + i * line_height,
                tw - self._tooltip_padding * 2,
                self._font_size
            )
            context.draw_text(line, text_rect, font, Color.from_tuple(text_rgb))

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
