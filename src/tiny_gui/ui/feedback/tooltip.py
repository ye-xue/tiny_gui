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
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import TooltipPosition
from ..feedback._overlay_base import _OverlayComponentBase
from ..overlay.placement import (
    AnchorRect,
    OverlayPlacement,
    OverlaySide,
    anchor_edge_point,
)


class _TooltipBubble(_OverlayComponentBase):
    """Tooltip 锚定气泡（独立浮层条目）。

    尺寸由内容测量 + ``OverlayLayer`` 约束决定；位置由 ``OverlayPlacement``
    统一解析（翻转 / 夹取 / resize 跟随）。箭头方向取 ``OverlayLayer`` 布局
    后解析出的实际方向（``on_overlay_side_resolved``），翻转后仍指向锚点。
    """

    # Tooltip 由宿主显式 push/pop，不使用基类自注册
    _overlay_layer_name = None
    overlay_placement: OverlayPlacement

    def __init__(self, tooltip: "Tooltip"):
        super().__init__()
        self._tooltip = tooltip
        self._resolved_side = OverlaySide.coerce(tooltip.position.value)
        self.overlay_placement = tooltip._make_placement()

    def on_overlay_side_resolved(self, side: OverlaySide):
        if side != self._resolved_side:
            self._resolved_side = side
            self.request_repaint()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        tooltip = self._tooltip
        if not tooltip.content:
            self.width = 0.0
            self.height = 0.0
            return (0.0, 0.0)
        tooltip._measure_tooltip()
        self.width, self.height = constraints.constrain(
            tooltip._tooltip_width, tooltip._tooltip_height
        )
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._tooltip.content:
            return
        self._tooltip._render_bubble(context, self.width, self.height, self._resolved_side)

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        tip_x, tip_y = self._tooltip._arrow_tip_local(self, self._resolved_side)
        arrow = float(self._tooltip.ARROW_SIZE)
        left = min(0.0, tip_x - arrow)
        top = min(0.0, tip_y - arrow)
        right = max(self.width, tip_x + arrow)
        bottom = max(self.height, tip_y + arrow)
        return (left, top, right - left, bottom - top)

    def find_component_at(self, x: float, y: float):
        # 纯展示浮层不参与命中（宿主组件仍是 Tooltip 自身）
        return None


class Tooltip(Component):
    """
    文字提示组件

    特性：
    - 鼠标悬停延迟显示
    - 支持四个方向弹出
    - 支持自定义内容
    - 自动翻转/夹取避免溢出（共享锚定浮层放置协议）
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
        tooltip.show(x=100, y=200)

    """

    # 视口边距（防止 tooltip 紧贴窗口边缘）
    VIEWPORT_MARGIN = 8
    # 气泡与箭头目标点的间距
    BUBBLE_GAP = 6
    # 箭头半宽（脏区保守外扩量）
    ARROW_SIZE = 6
    # 最小 tooltip 宽度（antd 语义：min-width 约 32px 内容区 + padding）
    MIN_WIDTH = 10

    _visible_tooltip: bool
    _position: TooltipPosition

    # ── 声明式属性（reactive_attr）──
    content = reactive_attr(default="", invalidates="layout")
    delay = reactive_attr(default=0.3, invalidates=None)
    bg_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    text_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    font_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    padding_h: Optional[int] = reactive_attr(default=None, invalidates="layout")
    padding_v: Optional[int] = reactive_attr(default=None, invalidates="layout")

    # padding 保留手写 property：兼容旧 API，同时联动 padding_h/padding_v 两个字段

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

        # position setter 有相等性守卫（先读字段），super 后、赋值前初始化
        self._position = TooltipPosition.TOP
        # 浮层/测量内部状态（setter 与 render 读取）
        self._overlay: Optional[_TooltipBubble] = None
        self._visible_tooltip = False
        self._hover_start_time: float = 0
        self._tooltip_width: float = 0
        self._tooltip_height: float = 0
        self._tooltip_lines: List[str] = []
        # 最大宽度由视口动态决定（_measure_tooltip 时计算），不再硬编码
        self._max_width = float("inf")
        self._show_timer_id: Optional[int] = None
        self._arrow_target_x: Optional[float] = None
        self._arrow_target_y: Optional[float] = None

        self.content = content
        self.position = self.convert_enum(position, TooltipPosition)
        self.delay = delay
        self._child = child
        self.bg_color = color
        self.text_color = text_color
        self.font_size = font_size
        # padding 兼容：None 时使用主题 tooltip_padding_h / tooltip_padding_v
        self.padding = padding

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

            self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
            self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)

    @property
    def position(self) -> TooltipPosition:
        return self._position

    @position.setter
    def position(self, value: Union[TooltipPosition, str]):
        position = self.convert_enum(value, TooltipPosition)
        if self._position == position:
            return
        self._position = position
        if self._visible_tooltip and self._overlay is not None:
            self._push_overlay()
        self._request_bubble_repaint()

    @property
    def padding(self):
        """水平 padding（兼容旧 API）"""
        return self.padding_h

    @padding.setter
    def padding(self, value):
        # 兼容旧 API：padding 同时设置水平和垂直（若调用方传入单值）
        # 新行为：仅设置水平 padding，垂直 padding 回退主题 tooltip_padding_v
        self.padding_h = value
        self.padding_v = None
        self.request_layout()

    @property
    def effective_color(self) -> Color:
        if self.bg_color is not None:
            return self.bg_color
        # antd 语义：Tooltip 背景 = colorBgSpotlight
        return theme_manager.current_theme.bg_spotlight

    @property
    def effective_text_color(self) -> Color:
        if self.text_color is not None:
            return self.text_color
        return theme_manager.current_theme.white

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于主题 font_size_sm）。"""
        if self.font_size is not None:
            return self.font_size
        return theme_manager.current_theme.font_size_sm

    @property
    def effective_padding_h(self) -> int:
        """最终生效的水平内边距（用户值优先于主题 tooltip_padding_h）。"""
        if self.padding_h is not None:
            return int(self.padding_h)
        return int(theme_manager.current_theme.tooltip_padding_h)

    @property
    def effective_padding_v(self) -> int:
        """最终生效的垂直内边距（用户值优先于主题 tooltip_padding_v）。"""
        if self.padding_v is not None:
            return int(self.padding_v)
        return int(theme_manager.current_theme.tooltip_padding_v)

    # ==================== 放置描述 ====================

    def _make_placement(self) -> OverlayPlacement:
        """按当前模式构造放置描述。

        - 自动模式：锚定 Tooltip 组件自身（其矩形 = 触发子组件区域）；
        - 手动模式（show(x, y)）：锚定窗口坐标点（零尺寸锚点矩形）。
        """
        side = OverlaySide.coerce(self.position.value)
        if self._arrow_target_x is not None and self._arrow_target_y is not None:
            point_x = float(self._arrow_target_x)
            point_y = float(self._arrow_target_y)

            def _point_rect() -> Optional[AnchorRect]:
                return (point_x, point_y, 0.0, 0.0)

            return OverlayPlacement(
                anchor=None,
                anchor_rect_provider=_point_rect,
                preferred_side=side,
                offset=(0.0, float(self.BUBBLE_GAP)),
                margin=float(self.VIEWPORT_MARGIN),
                cross_axis_align="center",
            )
        return OverlayPlacement(
            anchor=self,
            preferred_side=side,
            offset=(0.0, float(self.BUBBLE_GAP)),
            margin=float(self.VIEWPORT_MARGIN),
            cross_axis_align="center",
        )

    def _push_overlay(self):
        """把气泡采用到宿主的 ``"tooltip"`` 层（已存在时刷新放置描述）。"""
        root = self.get_root_window()
        if root is None:
            return
        if self._overlay is None:
            self._overlay = _TooltipBubble(self)
        bubble = self._overlay
        bubble.overlay_placement = self._make_placement()
        root.overlay_host.adopt(
            bubble,
            layer="tooltip",
            owner=self,
            placement=bubble.overlay_placement,
        )
        bubble.request_layout()

    @property
    def open(self) -> bool:
        """声明式开关：True 显示（当前位置）、False 隐藏。"""
        return self._visible_tooltip

    @open.setter
    def open(self, value: bool):
        if bool(value):
            self.show()
        else:
            self.hide()

    # ==================== 显示 / 隐藏 ====================

    def show(self, x: Optional[float] = None, y: Optional[float] = None):
        """手动显示 Tooltip（重复调用时更新位置，不重复注册）

        Args:
            x: 箭头指向的目标 X 坐标（窗口绝对坐标）
            y: 箭头指向的目标 Y 坐标（窗口绝对坐标）
        """
        if x is not None and y is not None:
            self._arrow_target_x = x
            self._arrow_target_y = y
        else:
            self._arrow_target_x = None
            self._arrow_target_y = None
        self._visible_tooltip = True
        self._push_overlay()
        self._request_bubble_repaint()

    def hide(self):
        """手动隐藏 Tooltip"""
        if not self._visible_tooltip:
            return

        self._visible_tooltip = False
        self._arrow_target_x = None
        self._arrow_target_y = None

        root = self.get_root_window()
        if root and self._overlay is not None:
            root.overlay_host.release(self._overlay)

        self._request_bubble_repaint()

    def _request_bubble_repaint(self):
        """标脏 tooltip 气泡实际所在视觉组。

        气泡由浮层栈的 ``_TooltipBubble`` 绘制（独立浮层视觉组），
        而 Tooltip 组件本身在宿主组件树内（如 Select / Chart）——直接对 self
        调用 ``request_repaint()`` 会把脏标记归因到宿主所在组（base 层），
        分层渲染下气泡所在组永远干净、内容冻结（症状：长选项间移动时提示
        不切换；首次上屏由浮层结构变化驱动，故只有更新不生效）。
        未挂载/无浮层（内联渲染）时回退自身。
        """
        overlay = self._overlay
        if overlay is not None and getattr(overlay, "_is_mounted", False):
            overlay.request_repaint()
        else:
            self.request_repaint()

    def close(self):
        self.hide()

    def on_unmount(self):
        if self._overlay is not None:
            root = self.get_root_window()
            if root is not None:
                # 销毁而非仅出栈：浮层是窗口树中的组件，必须从树移除
                root.overlay_host.dispose(self._overlay)
            self._overlay = None
        super().on_unmount()

    # ==================== 悬停触发 ====================

    def _handle_mouse_enter(self, event):
        self._hover_start_time = time.time()
        self._schedule_show()

    def _schedule_show(self):
        if self._visible_tooltip or not self.content:
            return

        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None:
            delay_ms = int(self.delay * 1000)
            self._show_timer_id = timer_manager.set_timer(self._on_show_timer, delay_ms)

    def _on_show_timer(self):
        if self._hover_start_time == 0:
            return
        elapsed = time.time() - self._hover_start_time
        if elapsed >= self.delay and not self._visible_tooltip:
            self.show()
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
                root.overlay_host.release(self._overlay)
            self._request_bubble_repaint()

    # ==================== 内容测量 ====================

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

        raw_segments = self.content.replace("\r\n", "\n").split("\n")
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

    # ==================== 布局与渲染 ====================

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

    def _arrow_tip_local(self, bubble: "_TooltipBubble", side: OverlaySide) -> Tuple[float, float]:
        """箭头尖端在气泡局部坐标中的位置（指向锚点最近边的中心）。"""
        rect = bubble.overlay_placement.anchor_rect()
        if rect is None:
            return (bubble.width / 2.0, bubble.height / 2.0)
        bx, by = bubble.get_absolute_position()
        tip_x, tip_y = anchor_edge_point(rect, side)
        return (tip_x - bx, tip_y - by)

    def _render_bubble(
        self, context: IGraphicsContext, tw: float, th: float, side: OverlaySide
    ):
        bubble = self._overlay
        if bubble is None or tw <= 0 or th <= 0:
            return

        arrow_x, arrow_y = self._arrow_tip_local(bubble, side)
        bg_color = self.effective_color
        text_color = self.effective_text_color
        arrow_size = float(self.ARROW_SIZE)
        radius = theme_manager.current_theme.border_radius_sm
        tx = 0.0
        ty = 0.0

        path = context.create_path()
        if side == OverlaySide.TOP:
            tip_x = max(tx + arrow_size, min(arrow_x, tx + tw - arrow_size))
            path.move_to(tip_x - arrow_size, ty + th)
            path.line_to(tip_x, arrow_y)
            path.line_to(tip_x + arrow_size, ty + th)
            path.line_to(tx + tw - radius, ty + th)
            path.arc_to(Rect(tx + tw - radius * 2, ty + th - radius * 2, radius * 2, radius * 2), 90, -90)
            path.line_to(tx + tw, ty + radius)
            path.arc_to(Rect(tx + tw - radius * 2, ty, radius * 2, radius * 2), 0, -90)
            path.line_to(tx + radius, ty)
            path.arc_to(Rect(tx, ty, radius * 2, radius * 2), 270, -90)
            path.line_to(tx, ty + th)
            path.line_to(tip_x - arrow_size, ty + th)
        elif side == OverlaySide.BOTTOM:
            tip_x = max(tx + arrow_size, min(arrow_x, tx + tw - arrow_size))
            path.move_to(tip_x - arrow_size, ty)
            path.line_to(tip_x, arrow_y)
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
        elif side == OverlaySide.LEFT:
            tip_y = max(ty + arrow_size, min(arrow_y, ty + th - arrow_size))
            path.move_to(tx + tw, tip_y - arrow_size)
            path.line_to(arrow_x, tip_y)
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
            tip_y = max(ty + arrow_size, min(arrow_y, ty + th - arrow_size))
            path.move_to(tx, tip_y - arrow_size)
            path.line_to(arrow_x, tip_y)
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
        lines = self._tooltip_lines if self._tooltip_lines else [self.content]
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
