"""
Tooltip 文字提示组件
鼠标悬停时显示提示信息
"""

import time
from typing import List, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import TooltipPosition


class _TooltipOverlay(Component):
    """Overlay 组件，用于在 z-index 层级渲染 Tooltip 气泡"""

    def __init__(self, tooltip: "Tooltip"):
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

    # 视口边距（防止 tooltip 紧贴窗口边缘）
    VIEWPORT_MARGIN = 8
    # 最小 tooltip 宽度（antd 语义：min-width 约 32px 内容区 + padding）
    MIN_WIDTH = 10

    _visible_tooltip: bool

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
        child: Optional[Component] = None,
        position: Union[TooltipPosition, str] = TooltipPosition.TOP,
        delay: float = 0.3,
        color: Optional[Color] = None,
        text_color: Optional[Color] = None,
        font_size: Optional[int] = None,
        padding: Optional[int] = None,
        **kwargs,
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
            padding: 内边距（兼容旧 API，设置水平 padding；垂直 padding 固定为 5px）
        """
        super().__init__(**kwargs)

        self.content = content
        self.position = self.convert_enum(position, TooltipPosition)
        self.delay = delay
        self._child = child
        self.bg_color = color
        self.text_color = text_color
        self.font_size = font_size
        # padding 兼容：None 时使用主题 tooltip_padding_h / tooltip_padding_v
        self.padding = padding

        self._visible_tooltip = False
        self._hover_start_time: float = 0
        self._tooltip_width: float = 0
        self._tooltip_height: float = 0
        self._tooltip_lines: List[str] = []
        # 最大宽度由视口动态决定（_measure_tooltip 时计算），不再硬编码
        self._max_width = float("inf")
        self._show_timer_id: Optional[int] = None

        self._overlay: Optional[_TooltipOverlay] = None
        self._arrow_target_x: Optional[float] = None
        self._arrow_target_y: Optional[float] = None

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

            self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
            self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)

    @property
    def bg_color(self) -> Optional[Color]:
        return self._bg_color

    @bg_color.setter
    def bg_color(self, val: Optional[Color]):
        self._bg_color = val
        self.request_repaint()

    @property
    def text_color(self) -> Optional[Color]:
        return self._text_color

    @text_color.setter
    def text_color(self, val: Optional[Color]):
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
        """水平 padding（兼容旧 API）"""
        return self._tooltip_padding_h

    @padding.setter
    def padding(self, value):
        # 兼容旧 API：padding 同时设置水平和垂直（若调用方传入单值）
        # 新行为：仅设置水平 padding，垂直 padding 回退主题 tooltip_padding_v
        self._tooltip_padding_h = value
        self._tooltip_padding_v = None
        self.request_layout()

    @property
    def padding_h(self):
        """水平内边距"""
        return self._tooltip_padding_h

    @padding_h.setter
    def padding_h(self, value):
        self._tooltip_padding_h = value
        self.request_layout()

    @property
    def padding_v(self):
        """垂直内边距"""
        return self._tooltip_padding_v

    @padding_v.setter
    def padding_v(self, value):
        self._tooltip_padding_v = value
        self.request_layout()

    @property
    def effective_color(self) -> Color:
        if self._bg_color is not None:
            return self._bg_color
        # antd 语义：Tooltip 背景 = colorBgSpotlight
        return theme_manager.current_theme.bg_spotlight

    @property
    def effective_text_color(self) -> Color:
        if self._text_color is not None:
            return self._text_color
        return theme_manager.current_theme.white

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于主题 font_size_sm）。"""
        if self._font_size is not None:
            return self._font_size
        return theme_manager.current_theme.font_size_sm

    @property
    def effective_padding_h(self) -> int:
        """最终生效的水平内边距（用户值优先于主题 tooltip_padding_h）。"""
        if self._tooltip_padding_h is not None:
            return int(self._tooltip_padding_h)
        return int(theme_manager.current_theme.tooltip_padding_h)

    @property
    def effective_padding_v(self) -> int:
        """最终生效的垂直内边距（用户值优先于主题 tooltip_padding_v）。"""
        if self._tooltip_padding_v is not None:
            return int(self._tooltip_padding_v)
        return int(theme_manager.current_theme.tooltip_padding_v)

    def show(self, x: Optional[float] = None, y: Optional[float] = None):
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

                root.overlay_stack.push(self._overlay, layer_name="tooltip")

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
            root.overlay_stack.pop(self._overlay)

        self.request_repaint()

    def close(self):
        self.hide()

    def unmount(self):
        if self._overlay is not None:
            root = self.get_root_window()
            if root:
                root.overlay_stack.pop(self._overlay)
            self._overlay = None
        super().unmount()

    def _handle_mouse_enter(self, event):
        self._hover_start_time = time.time()
        self._schedule_show()
    def _schedule_show(self):
        if self._visible_tooltip or not self._content:
            return

        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            delay_ms = int(self._delay * 1000)
            self._show_timer_id = timer_manager.set_timer(self._on_show_timer, delay_ms)

    def _on_show_timer(self):
        if self._hover_start_time == 0:
            return
        elapsed = time.time() - self._hover_start_time
        if elapsed >= self._delay and not self._visible_tooltip:
            self._visible_tooltip = True
            self._measure_tooltip()
            # 局部坐标模型：气泡以窗口绝对坐标绘制，必须经由 overlay
            # （窗口原点渲染），而非内联在已 translate 的树上下文中
            root = self.get_root_window()
            if root:
                if self._overlay is None:
                    self._overlay = _TooltipOverlay(self)
                root.overlay_stack.push(self._overlay, layer_name="tooltip")
            self.request_repaint()
        self._show_timer_id = None

    def _cancel_show_timer(self):
        if self._show_timer_id is not None:
            window = self.get_root_window()
            timer_manager = getattr(window, "timer_manager", None)
            if window is not None and timer_manager is not None:
                timer_manager.kill_timer(self._show_timer_id)
            self._show_timer_id = None

    def _handle_mouse_leave(self, event):
        self._hover_start_time = 0
        self._cancel_show_timer()
        if self._visible_tooltip:
            self._visible_tooltip = False
            root = self.get_root_window()
            if root and self._overlay is not None:
                root.overlay_stack.pop(self._overlay)
            self.request_repaint()

    @staticmethod
    def _measure_text_width(text: str, font_size: float) -> float:
        """估算文本宽度（中文字符 = font_size，其他字符 = font_size * 0.6）"""
        return estimate_text_width(text, font_size)

    @staticmethod
    def _wrap_text(text: str, max_width: float, font_size: float):
        """按最大宽度换行文本（逐字符累加，支持中英文混排）"""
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

    def _get_viewport_max_width(self) -> float:
        """获取视口允许的最大 tooltip 宽度（antd 语义：max-width 视口约束）"""
        root = self.get_root_window()
        if root and root.width > 0:
            # 视口宽度 - 两侧边距
            return max(self.MIN_WIDTH, root.width - self.VIEWPORT_MARGIN * 2)
        # 无窗口上下文时回退到合理上限
        return 400.0

    def _measure_tooltip(self):
        """测量 tooltip 尺寸（antd 语义：内容驱动宽度 + 视口约束换行）

        策略：
        1. 先按内容自然宽度计算（不换行）
        2. 若自然宽度 + padding 超过视口上限，则按视口上限换行
        3. 宽度 = max(最长行宽度 + 水平padding*2, MIN_WIDTH)
        """
        padding_h = self.effective_padding_h
        padding_v = self.effective_padding_v
        font_size = self.effective_font_size
        # 行高：font-size 12px → line-height 20px（≈1.67）
        line_height = max(font_size * 1.5, font_size + 6)

        # 视口允许的最大内容宽度（不含 padding）
        viewport_max = self._get_viewport_max_width()
        max_content_width = viewport_max - padding_h * 2
        if max_content_width < 10:
            max_content_width = 10

        raw_segments = self._content.replace("\r\n", "\n").split("\n")
        all_lines = []
        max_line_width = 0.0

        for segment in raw_segments:
            segment_width = self._measure_text_width(segment, font_size)

            if segment_width <= max_content_width:
                # 内容宽度在视口范围内，保持原样（内容驱动宽度）
                all_lines.append(segment)
                max_line_width = max(max_line_width, segment_width)
            else:
                # 超出视口范围，按视口上限换行
                wrapped = self._wrap_text(segment, max_content_width, font_size)
                all_lines.extend(wrapped)
                for wl in wrapped:
                    wl_width = self._measure_text_width(wl, font_size)
                    max_line_width = max(max_line_width, wl_width)

        self._tooltip_lines = all_lines if all_lines else [""]
        # tooltip 宽度 = 最长行宽度 + 水平 padding
        self._tooltip_width = max(max_line_width + padding_h * 2, self.MIN_WIDTH)
        # tooltip 高度 = 行数 * 行高 + 垂直 padding
        self._tooltip_height = len(all_lines) * line_height + padding_v * 2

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
        if self._child:
            self._child.paint(context)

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

        # ✅ effective_color / effective_text_color 现在直接返回 Color 实例
        bg_color = self.effective_color
        text_color = self.effective_text_color

        arrow_size = 6
        radius = theme_manager.current_theme.border_radius_sm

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
        context.draw_path(path, fill_color=bg_color)
        path.dispose()

        font = Font(size=self.effective_font_size, weight=400)
        lines = self._tooltip_lines if self._tooltip_lines else [self._content]
        # 行高与 _measure_tooltip 保持一致
        font_size = self.effective_font_size
        line_height = max(font_size * 1.5, font_size + 6)
        for i, line in enumerate(lines):
            text_rect = Rect(
                tx + self.effective_padding_h,
                ty + self.effective_padding_v + i * line_height,
                tw - self.effective_padding_h * 2,
                font_size,
            )
            context.draw_text(line, text_rect, font, text_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
