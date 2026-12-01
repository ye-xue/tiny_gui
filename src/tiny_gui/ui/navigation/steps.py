"""
Steps 步骤条组件
引导用户按照流程完成任务的分步导航条
"""

from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple, Union

from ...core import Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import steps_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import StepsOrientation


@dataclass
class StepItem:
    """步骤项"""

    title: str
    content: str = ""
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

    # ── 声明式属性（reactive_attr）──
    orientation = reactive_attr(default=StepsOrientation.HORIZONTAL, invalidates="layout", enum=StepsOrientation)

    # items/current 保留手写 property：setter 含列表归一化 / 值钳制

    @property
    def items(self) -> List["StepItem"]:
        return self._items

    @items.setter
    def items(self, value):
        new_items = value or []
        if getattr(self, "_items", None) is new_items:
            return
        self._items = new_items
        # 列表变短时 current 必须同步钳制，否则索引越界 / 渲染无激活步骤
        current = getattr(self, "_current", 0)
        if new_items:
            self._current = max(0, min(current, len(new_items) - 1))
        else:
            self._current = 0
        self.request_layout()
        self.request_repaint()

    @property
    def on_change(self):
        return self._on_change

    @on_change.setter
    def on_change(self, value):
        self._on_change = value

    @property
    def current(self) -> int:
        return self._current

    @current.setter
    def current(self, value: int):
        if self._items:
            converted = max(0, min(int(value), len(self._items) - 1))
        else:
            converted = max(0, int(value))
        if getattr(self, "_current", None) == converted:
            return
        self._current = converted
        self.request_repaint()

    def __init__(
        self,
        items: Optional[List[StepItem]] = None,
        current: int = 0,
        orientation: Union[StepsOrientation, str] = StepsOrientation.HORIZONTAL,
        on_change: Optional[Callable[[int], None]] = None,
        **kwargs,
    ):
        """
        Args:
            items: 步骤项列表（None 表示空列表）
            current: 当前步骤索引
            orientation: 步骤条方向（horizontal / vertical）
            on_change: 用户/命令切换且实际变化时的回调，接收当前索引
            **kwargs: 基类 Component 参数（如 key, id, on_click 等）
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_step = -1
        self._items = items or []
        self._on_change = on_change

        self.current = current
        self.orientation = self.convert_enum(orientation, StepsOrientation)

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _get_step_status(self, index: int) -> str:
        if index < self._current:
            return "finished"
        elif index == self._current:
            return "active"
        else:
            return "waiting"

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if self.disabled:
            if self._hovered_step != -1:
                self._hovered_step = -1
                self.set_cursor(CursorType.ARROW)
                self.request_repaint()
            return
        local_x, local_y = event.local_x, event.local_y
        step_h = float(steps_metrics()["step_height"])
        step_w = (
            self.width / max(len(self._items), 1)
            if self.orientation == StepsOrientation.HORIZONTAL
            else self.width
        )
        found = -1
        if self.orientation == StepsOrientation.HORIZONTAL:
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
        if not hasattr(event, "mouse") or not event.mouse or self.disabled:
            return
        local_x, local_y = event.local_x, event.local_y
        if self.orientation == StepsOrientation.HORIZONTAL:
            step_w = self.width / max(len(self._items), 1)
            idx = int(local_x / step_w)
        else:
            step_h = float(steps_metrics()["step_height"])
            idx = int(local_y / step_h)
        if 0 <= idx < len(self._items):
            self._set_current(idx)

    def next(self):
        """切换到下一步"""
        n = len(self._items)
        if n == 0:
            return
        self._set_current(min(self._current + 1, n - 1))

    def prev(self):
        """切换到上一步"""
        if self._current > 0:
            idx = self._current - 1
            self._set_current(idx)

    def reset(self):
        """重置到第 0 步"""
        self._set_current(0)

    def _set_current(self, index: int):
        if self._items:
            index = max(0, min(index, len(self._items) - 1))
        else:
            index = max(0, index)
        if index == self._current:
            return
        self.current = index
        if self._on_change:
            self._on_change(index)

    def get_preferred_size(self) -> Tuple[float, float]:
        metrics = steps_metrics()
        if self.orientation == StepsOrientation.HORIZONTAL:
            return (
                float(len(self._items) * metrics["step_width"]),
                float(metrics["preferred_height"]),
            )
        else:
            return (float(metrics["vertical_width"]), float(len(self._items) * metrics["step_height"]))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        # 禁用态用绘制期透明度整体弱化（不覆盖语义色，红线 12）
        if self.disabled:
            context.save()
            context.set_opacity(0.45)
            try:
                if self.orientation == StepsOrientation.HORIZONTAL:
                    self._render_horizontal(context)
                else:
                    self._render_vertical(context)
            finally:
                context.restore()
            return
        if self.orientation == StepsOrientation.HORIZONTAL:
            self._render_horizontal(context)
        else:
            self._render_vertical(context)

    def _render_horizontal(self, context: IGraphicsContext):
        n = len(self._items)
        if n == 0:
            return
        step_w = self.width / n
        metrics = steps_metrics()
        circle_r = float(metrics["circle_radius"])
        circle_gap = float(metrics["circle_gap"])
        title_gap = float(metrics["title_gap"])
        desc_gap = float(metrics["desc_gap"])
        line_gap = float(metrics["line_gap"])
        check_size = float(metrics["check_size"])
        number_size = float(metrics["number_size"])
        font_num = Font(size=theme_manager.current_theme.font_size_sm, weight=600)
        font_title = Font(size=theme_manager.current_theme.font_size_sm, weight=600)
        font_desc = Font(size=theme_manager.current_theme.font_size_xs, weight=400)

        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        primary_color = theme_manager.current_theme.primary
        # antd 语义：wait 数字 colorTextQuaternary，wait 圆 colorFillContent
        wait_color = theme_manager.current_theme.text_quaternary
        white_color = theme_manager.current_theme.white
        border_color = theme_manager.current_theme.fill

        for i, item in enumerate(self._items):
            status = self._get_step_status(i)
            cx = step_w * i + step_w / 2
            cy = circle_r + circle_gap

            if status == "finished":
                circle_color = primary_color
                num_color = white_color
            elif status == "active":
                circle_color = primary_color
                num_color = white_color
            else:
                circle_color = border_color
                num_color = wait_color

            circle_rect = Rect(cx - circle_r, cy - circle_r, circle_r * 2, circle_r * 2)
            context.draw_ellipse(circle_rect, fill_color=circle_color)

            if item.icon:
                icon_rect = Rect(cx - 10, cy - theme_manager.current_theme.font_size_sm / 2, 20, theme_manager.current_theme.font_size_sm)
                context.draw_text(item.icon, icon_rect, font_num, num_color)
            elif status == "finished":
                context.draw_line(cx - check_size, cy, cx - 1, cy + check_size, white_color, 2)
                context.draw_line(cx - 1, cy + check_size, cx + check_size, cy - check_size, white_color, 2)
            else:
                num_text = str(i + 1)
                num_rect = Rect(
                    cx - number_size / 2, cy - theme_manager.current_theme.font_size_sm / 2,
                    number_size, theme_manager.current_theme.font_size_sm,
                )
                context.draw_text(num_text, num_rect, font_num, num_color)

            # antd 语义：标题各状态均为 colorText
            title_color = theme_manager.current_theme.text
            title_w, title_h = context.measure_text(item.title, font_title)
            title_rect = Rect(cx - title_w / 2, cy + circle_r + title_gap, title_w, title_h)
            context.draw_text(item.title, title_rect, font_title, title_color)

            if item.content:
                desc_w, desc_h = context.measure_text(item.content, font_desc)
                desc_rect = Rect(
                    cx - desc_w / 2, cy + circle_r + title_gap + title_h + desc_gap, desc_w, desc_h
                )
                context.draw_text(item.content, desc_rect, font_desc, theme_manager.current_theme.text_secondary)

            if i < n - 1:
                line_y = cy
                line_start = cx + circle_r + line_gap
                line_end = step_w * (i + 1) + step_w / 2 - circle_r - line_gap
                line_color = primary_color if status == "finished" else border_color
                context.draw_line(line_start, line_y, line_end, line_y, line_color, 2)

    def _render_vertical(self, context: IGraphicsContext):
        n = len(self._items)
        if n == 0:
            return
        metrics = steps_metrics()
        step_h = float(metrics["step_height"])
        circle_r = float(metrics["circle_radius"])
        circle_gap = float(metrics["circle_gap"])
        desc_gap = float(metrics["desc_gap"])
        line_gap = float(metrics["line_gap"])
        vertical_text_gap = float(metrics["vertical_text_gap"])
        check_size = float(metrics["check_size"])
        number_size = float(metrics["number_size"])
        font_num = Font(size=theme_manager.current_theme.font_size_sm, weight=600)
        font_title = Font(size=theme_manager.current_theme.font_size_sm, weight=600)
        font_desc = Font(size=theme_manager.current_theme.font_size_xs, weight=400)

        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        primary_color = theme_manager.current_theme.primary
        # antd 语义：wait 数字 colorTextQuaternary，wait 圆 colorFillContent
        wait_color = theme_manager.current_theme.text_quaternary
        white_color = theme_manager.current_theme.white
        border_color = theme_manager.current_theme.fill

        for i, item in enumerate(self._items):
            status = self._get_step_status(i)
            cx = circle_r + circle_gap
            cy = step_h * i + circle_r + circle_gap

            if status == "finished":
                circle_color = primary_color
                num_color = white_color
            elif status == "active":
                circle_color = primary_color
                num_color = white_color
            else:
                circle_color = border_color
                num_color = wait_color

            circle_rect = Rect(cx - circle_r, cy - circle_r, circle_r * 2, circle_r * 2)
            context.draw_ellipse(circle_rect, fill_color=circle_color)

            if item.icon:
                icon_rect = Rect(cx - 10, cy - theme_manager.current_theme.font_size_sm / 2, 20, theme_manager.current_theme.font_size_sm)
                context.draw_text(item.icon, icon_rect, font_num, num_color)
            elif status == "finished":
                context.draw_line(cx - check_size, cy, cx - 1, cy + check_size, white_color, 2)
                context.draw_line(cx - 1, cy + check_size, cx + check_size, cy - check_size, white_color, 2)
            else:
                num_text = str(i + 1)
                num_rect = Rect(
                    cx - number_size / 2, cy - theme_manager.current_theme.font_size_sm / 2,
                    number_size, theme_manager.current_theme.font_size_sm,
                )
                context.draw_text(num_text, num_rect, font_num, num_color)

            # antd 语义：标题各状态均为 colorText
            title_color = theme_manager.current_theme.text
            title_w, title_h = context.measure_text(item.title, font_title)
            title_rect = Rect(cx + circle_r + vertical_text_gap, cy - title_h / 2 - desc_gap, title_w, title_h)
            context.draw_text(item.title, title_rect, font_title, title_color)

            if item.content:
                desc_w, desc_h = context.measure_text(item.content, font_desc)
                desc_rect = Rect(
                    cx + circle_r + vertical_text_gap, cy + title_h / 2 + desc_gap, desc_w, desc_h
                )
                context.draw_text(item.content, desc_rect, font_desc, theme_manager.current_theme.text_secondary)

            if i < n - 1:
                line_x = cx
                line_start = cy + circle_r + line_gap
                line_end = step_h * (i + 1)
                line_color = primary_color if status == "finished" else border_color
                context.draw_line(line_x, line_start, line_x, line_end, line_color, 2)
