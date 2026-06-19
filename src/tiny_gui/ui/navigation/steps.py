"""
Steps 步骤条组件
引导用户按照流程完成任务的分步导航条
"""

from dataclasses import dataclass
from typing import Optional, Callable, List, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentType, StepsDirection


@dataclass
class StepItem:
    """步骤项"""
    title: str
    description: str = ""
    icon: str = ""


class Steps(Component):
    """
    步骤条组件

    特性：
    - 支持水平/垂直方向
    - 支持三种状态（等待/进行中/已完成）
    - 支持描述文字
    - 支持点击切换步骤

    用法：
        Steps(
            items=[
                StepItem("步骤1", "描述1"),
                StepItem("步骤2", "描述2"),
                StepItem("步骤3", "描述3"),
            ],
            current=1,
        )

    """

    @property
    def items(self) -> List['StepItem']:
        return self._items

    @items.setter
    def items(self, value):
        self._items = value or []
        self.request_layout()

    @property
    def current(self) -> int:
        return self._current

    @current.setter
    def current(self, value: int):
        if self._items:
            self._current = max(0, min(value, len(self._items) - 1))
        else:
            self._current = max(0, value)
        self.request_repaint()

    @property
    def direction(self) -> StepsDirection:
        return self._direction

    @direction.setter
    def direction(self, value):
        self._direction = self.convert_enum(value, StepsDirection)
        self.request_layout()

    def __init__(
        self,
        items: List[StepItem] = None,
        current: int = 0,
        direction: Union[StepsDirection, str] = StepsDirection.HORIZONTAL,
        on_change: Callable[[int], None] = None,
        **kwargs
    ):
        """
        Args:
            items: 步骤项列表（None 表示空列表）
            current: 当前步骤索引
            direction: 步骤条方向（StepsDirection.HORIZONTAL / VERTICAL）
            on_change: 步骤变化时的回调，接收当前索引
            **kwargs: 基类 Component 参数（如 key, id, on_click 等）
        """
        self._hovered_step = -1
        self._items = items or []
        self._on_change = on_change

        super().__init__(**kwargs)

        self.current = current
        self.direction = direction

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _get_step_status(self, index: int) -> str:
        if index < self._current:
            return 'finished'
        elif index == self._current:
            return 'active'
        else:
            return 'waiting'

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y
        step_w = self.width / max(len(self._items), 1) if self._direction == StepsDirection.HORIZONTAL else self.width
        step_h = 80 if self._direction == StepsDirection.VERTICAL else self.height
        found = -1
        if self._direction == StepsDirection.HORIZONTAL:
            idx = int(local_x / step_w)
            if 0 <= idx < len(self._items):
                found = idx
        else:
            idx = int(local_y / step_h)
            if 0 <= idx < len(self._items):
                found = idx
        if found != self._hovered_step:
            self._hovered_step = found
            self.set_cursor(CursorType.HAND if found >= 0 else CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_step != -1:
            self._hovered_step = -1
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y
        if self._direction == StepsDirection.HORIZONTAL:
            step_w = self.width / max(len(self._items), 1)
            idx = int(local_x / step_w)
        else:
            step_h = 80
            idx = int(local_y / step_h)
        if 0 <= idx < len(self._items):
            self.current = idx
            if self._on_change:
                self._on_change(idx)

    def next(self):
        """切换到下一步"""
        n = len(self._items)
        if n == 0:
            return
        idx = min(self._current + 1, n - 1)
        self.current = idx
        if self._on_change:
            self._on_change(idx)

    def prev(self):
        """切换到上一步"""
        if self._current > 0:
            idx = self._current - 1
            self.current = idx
            if self._on_change:
                self._on_change(idx)

    def reset(self):
        """重置到第 0 步"""
        self.current = 0
        if self._on_change:
            self._on_change(0)

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._direction == StepsDirection.HORIZONTAL:
            return (len(self._items) * 160, 60)
        else:
            return (200, len(self._items) * 80)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._direction == StepsDirection.HORIZONTAL:
            self._render_horizontal(context)
        else:
            self._render_vertical(context)

    def _render_horizontal(self, context: IGraphicsContext):
        n = len(self._items)
        if n == 0:
            return
        step_w = self.width / n
        circle_r = 14
        font_num = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=700)
        font_title = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=600)
        font_desc = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)

        primary_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
        wait_rgb = Color.from_hex(DesignTokens.colors.text_secondary).to_rgb()
        white_rgb = (255, 255, 255)
        border_rgb = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()

        for i, item in enumerate(self._items):
            status = self._get_step_status(i)
            cx = self.x + step_w * i + step_w / 2
            cy = self.y + circle_r + 4

            if status == 'finished':
                circle_color = Color.from_tuple(primary_rgb)
                num_color = Color.from_tuple(white_rgb)
            elif status == 'active':
                circle_color = Color.from_tuple(primary_rgb)
                num_color = Color.from_tuple(white_rgb)
            else:
                circle_color = Color.from_tuple(border_rgb)
                num_color = Color.from_tuple(wait_rgb)

            circle_rect = Rect(cx - circle_r, cy - circle_r, circle_r * 2, circle_r * 2)
            context.draw_ellipse(circle_rect, fill_color=circle_color)

            if status == 'finished':
                check_s = 4
                context.draw_line(cx - check_s, cy, cx - 1, cy + check_s, Color.from_tuple(white_rgb), 2)
                context.draw_line(cx - 1, cy + check_s, cx + check_s, cy - check_s, Color.from_tuple(white_rgb), 2)
            else:
                num_text = str(i + 1)
                num_rect = Rect(cx - 4, cy - DesignTokens.typography.FONT_SIZE_SM / 2, 8, DesignTokens.typography.FONT_SIZE_SM)
                context.draw_text(num_text, num_rect, font_num, num_color)

            title_color = Color.from_tuple(primary_rgb if status != 'waiting' else wait_rgb)
            title_w, title_h = context.measure_text(item.title, font_title)
            title_rect = Rect(cx - title_w / 2, cy + circle_r + 6, title_w, title_h)
            context.draw_text(item.title, title_rect, font_title, title_color)

            if item.description:
                desc_w, desc_h = context.measure_text(item.description, font_desc)
                desc_rect = Rect(cx - desc_w / 2, cy + circle_r + 6 + title_h + 2, desc_w, desc_h)
                context.draw_text(item.description, desc_rect, font_desc, Color.from_tuple(wait_rgb))

            if i < n - 1:
                line_y = cy
                line_start = cx + circle_r + 4
                line_end = self.x + step_w * (i + 1) + step_w / 2 - circle_r - 4
                line_color = Color.from_tuple(primary_rgb if status == 'finished' else border_rgb)
                context.draw_line(line_start, line_y, line_end, line_y, line_color, 2)

    def _render_vertical(self, context: IGraphicsContext):
        n = len(self._items)
        if n == 0:
            return
        step_h = 80
        circle_r = 14
        font_num = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=700)
        font_title = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=600)
        font_desc = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)

        primary_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
        wait_rgb = Color.from_hex(DesignTokens.colors.text_secondary).to_rgb()
        white_rgb = (255, 255, 255)
        border_rgb = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()

        for i, item in enumerate(self._items):
            status = self._get_step_status(i)
            cx = self.x + circle_r + 4
            cy = self.y + step_h * i + circle_r + 4

            if status == 'finished':
                circle_color = Color.from_tuple(primary_rgb)
                num_color = Color.from_tuple(white_rgb)
            elif status == 'active':
                circle_color = Color.from_tuple(primary_rgb)
                num_color = Color.from_tuple(white_rgb)
            else:
                circle_color = Color.from_tuple(border_rgb)
                num_color = Color.from_tuple(wait_rgb)

            circle_rect = Rect(cx - circle_r, cy - circle_r, circle_r * 2, circle_r * 2)
            context.draw_ellipse(circle_rect, fill_color=circle_color)

            if status == 'finished':
                check_s = 4
                context.draw_line(cx - check_s, cy, cx - 1, cy + check_s, Color.from_tuple(white_rgb), 2)
                context.draw_line(cx - 1, cy + check_s, cx + check_s, cy - check_s, Color.from_tuple(white_rgb), 2)
            else:
                num_text = str(i + 1)
                num_rect = Rect(cx - 4, cy - DesignTokens.typography.FONT_SIZE_SM / 2, 8, DesignTokens.typography.FONT_SIZE_SM)
                context.draw_text(num_text, num_rect, font_num, num_color)

            title_color = Color.from_tuple(primary_rgb if status != 'waiting' else wait_rgb)
            title_w, title_h = context.measure_text(item.title, font_title)
            title_rect = Rect(cx + circle_r + 10, cy - title_h / 2 - 2,
                              title_w, title_h)
            context.draw_text(item.title, title_rect, font_title, title_color)

            if item.description:
                desc_w, desc_h = context.measure_text(item.description, font_desc)
                desc_rect = Rect(cx + circle_r + 10, cy + title_h / 2 + 2,
                                 desc_w, desc_h)
                context.draw_text(item.description, desc_rect, font_desc, Color.from_tuple(wait_rgb))

            if i < n - 1:
                line_x = cx
                line_start = cy + circle_r + 4
                line_end = self.y + step_h * (i + 1) + circle_r + 4 - circle_r - 4
                line_color = Color.from_tuple(primary_rgb if status == 'finished' else border_rgb)
                context.draw_line(line_x, line_start, line_x, line_end, line_color, 2)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
