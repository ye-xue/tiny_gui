"""
Popover 气泡卡片组件
鼠标点击/悬停时弹出气泡式卡片
"""

from typing import Callable, List, Optional, Tuple, Union

from ...core import Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import PopoverPosition, TriggerMode
from ..feedback._overlay_base import _OverlayComponentBase
from ..overlay.placement import (
    OverlayPlacement,
    OverlaySide,
    anchor_edge_point,
)


class _PopoverBubble(_OverlayComponentBase):
    """Popover 锚定气泡（独立浮层条目）。

    尺寸由标题/正文内容测量 + ``OverlayLayer`` 约束决定；位置与翻转/夹取由
    ``OverlayPlacement`` 统一解析。箭头方向取解析后的实际方向。
    """

    # Popover 由宿主显式 push/pop，不使用基类自注册
    _overlay_layer_name = None
    overlay_placement: OverlayPlacement

    def __init__(self, popover: "Popover"):
        super().__init__()
        self._popover = popover
        self._resolved_side = OverlaySide.coerce(popover.position.value)
        self.overlay_placement = popover._make_placement()

    def on_overlay_side_resolved(self, side: OverlaySide):
        if side != self._resolved_side:
            self._resolved_side = side
            self.request_repaint()

    def _on_overlay_outside_press(self, x: float, y: float):
        self._popover._hide_popover()

    # ==================== 尺寸测量 ====================

    def _measure(self, max_width: float) -> Tuple[float, float]:
        popover = self._popover
        if not popover.title and not popover.content:
            # 无标题/正文时不占位（旧实现同样不绘制空气泡）
            return (0.0, 0.0)
        t = theme_manager.current_theme
        width = min(float(popover._popover_width), max_width)
        title_h = (t.font_size_lg + 8 + 4) if popover.title else 0
        lines = _wrap_text(
            popover.content, max(10.0, width - t.popover_padding_h * 2), t.font_size_base
        )
        content_h = len(lines) * (t.font_size_base + 4)
        height = title_h + content_h + t.popover_padding_v * 2
        return (width, height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self._measure(constraints.max_width)
        self.width, self.height = constraints.constrain(pref_w, pref_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._popover._render_bubble(context, self.width, self.height, self._resolved_side)

    def _arrow_tip_local(self) -> Tuple[float, float]:
        rect = self.overlay_placement.anchor_rect()
        if rect is None:
            return (self.width / 2.0, self.height / 2.0)
        bx, by = self.get_absolute_position()
        tip_x, tip_y = anchor_edge_point(rect, self._resolved_side)
        return (tip_x - bx, tip_y - by)

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        tip_x, tip_y = self._arrow_tip_local()
        arrow = float(self._popover.ARROW_SIZE)
        left = min(0.0, tip_x - arrow)
        top = min(0.0, tip_y - arrow)
        right = max(self.width + self._popover.SHADOW_OFFSET_X, tip_x + arrow)
        bottom = max(self.height + self._popover.SHADOW_OFFSET_Y, tip_y + arrow)
        return (left, top, right - left, bottom - top)

    def find_component_at(self, x: float, y: float):
        # 纯展示浮层不参与命中（宿主动作由 Popover 自身处理）
        return None


def _wrap_text(text: str, max_width: float, font_size: float) -> List[str]:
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


class Popover(Component):
    """
    气泡卡片组件

    特性：
    - 支持点击或悬停触发
    - 支持四个方向弹出
    - 支持标题和内容
    - 支持自定义宽度
    - 点击外部关闭
    - 自动翻转/夹取避免溢出（共享锚定浮层放置协议）

    用法：
        Popover(
            title="提示",
            content="这是一段说明文字",
            child=Button(text="点击查看")
        )

    """

    # 气泡与宿主组件边缘的间距
    BUBBLE_GAP = 8
    # 箭头半宽（脏区保守外扩量）
    ARROW_SIZE = 6
    # 视口边距（防止气泡紧贴窗口边缘）
    VIEWPORT_MARGIN = 8
    # 阴影底衬相对气泡的偏移（boxShadow 语义）
    SHADOW_OFFSET_X = 1
    SHADOW_OFFSET_Y = 3

    # ── 声明式属性（reactive_attr）──
    trigger = reactive_attr(default=TriggerMode.CLICK, invalidates=None, enum=TriggerMode)
    # 可见性由 show/hide 驱动，仅作为浮层绘制开关（气泡不在宿主所在的 base 组）
    popover_visible = reactive_attr(default=False, invalidates=None)

    _title: str
    _content: str
    _position: PopoverPosition

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        if self._title == value:
            return
        self._title = value
        self._request_bubble_update(layout=True)

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str):
        if self._content == value:
            return
        self._content = value
        self._request_bubble_update(layout=True)

    @property
    def position(self) -> PopoverPosition:
        return self._position

    @position.setter
    def position(self, value: Union[PopoverPosition, str]):
        position = self.convert_enum(value, PopoverPosition)
        if self._position == position:
            return
        self._position = position
        if self.popover_visible and self._overlay is not None:
            self._push_overlay()
        self._request_bubble_update(layout=True)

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
        self._hovered = False
        self._child = child
        self._on_show = on_show
        self._on_hide = on_hide
        self._overlay: Optional[_PopoverBubble] = None

        # title/content/position 的 setter 有相等守卫（先读字段），super 后、赋值前初始化
        self._title = ""
        self._content = ""
        self._position = PopoverPosition.BOTTOM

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

    # ==================== 放置描述 ====================

    def _make_placement(self) -> OverlayPlacement:
        return OverlayPlacement(
            anchor=self,
            preferred_side=OverlaySide.coerce(self.position.value),
            offset=(0.0, float(self.BUBBLE_GAP)),
            margin=float(self.VIEWPORT_MARGIN),
            cross_axis_align="center",
        )

    def _push_overlay(self):
        root = self.get_root_window()
        if root is None:
            return
        if self._overlay is None:
            self._overlay = _PopoverBubble(self)
        bubble = self._overlay
        bubble.overlay_placement = self._make_placement()
        root.overlay_host.adopt(
            bubble,
            layer="popover",
            owner=self,
            placement=bubble.overlay_placement,
            dismiss_on_outside_click=True,
        )
        bubble.request_layout()

    @property
    def open(self) -> bool:
        """声明式开关：True 显示气泡、False 隐藏（走 adopt/release）。"""
        return self.popover_visible

    @open.setter
    def open(self, value: bool):
        if bool(value):
            self._show_popover()
        else:
            self._hide_popover()

    def _request_bubble_update(self, layout: bool = False):
        """标脏气泡所在视觉组（内容/尺寸变化需重布局，颜色变化只需重绘）。

        气泡由浮层栈的 ``_PopoverBubble`` 绘制（独立浮层视觉组），宿主组件在
        base 层；直接对 self 调用只会标脏 base 组，分层渲染下气泡表面永远干净。
        """
        overlay = self._overlay
        if overlay is not None and getattr(overlay, "_is_mounted", False):
            if layout:
                overlay.request_layout()
            else:
                overlay.request_repaint()
        else:
            self.request_repaint()

    # ==================== 触发与显隐 ====================

    def _handle_mouse_enter(self, event):
        self._hovered = True
        if self.trigger == TriggerMode.HOVER:
            self._show_popover()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        if self.trigger == TriggerMode.HOVER:
            self._hide_popover()

    def _handle_mouse_down(self, event):
        if self.trigger == TriggerMode.CLICK:
            if self.popover_visible:
                self._hide_popover()
            else:
                self._show_popover()

    def _show_popover(self):
        if not self.popover_visible:
            self.popover_visible = True
            self._push_overlay()
            if self._on_show is not None:
                self._on_show()
            self._request_bubble_update(layout=True)

    def _hide_popover(self):
        if self.popover_visible:
            self.popover_visible = False
            root = self.get_root_window()
            if root and self._overlay is not None:
                root.overlay_host.release(self._overlay)
            if self._on_hide is not None:
                self._on_hide()
            self._request_bubble_update()

    def _on_overlay_outside_press(self, x: float, y: float):
        self._hide_popover()

    def on_unmount(self):
        """卸载时销毁浮层（release 后保留的隐藏层也随 owner 级联销毁）。"""
        overlay = self._overlay
        if overlay is not None:
            root = self.get_root_window()
            if root is not None:
                root.overlay_host.dispose(overlay)
            self._overlay = None
        super().on_unmount()

    # ==================== 布局与渲染 ====================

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

    def _render_bubble(
        self, context: IGraphicsContext, pw: float, ph: float, side: OverlaySide
    ):
        bubble = self._overlay
        if bubble is None or pw <= 0 or ph <= 0:
            return

        px = 0.0
        py = 0.0
        tip_x, tip_y = bubble._arrow_tip_local()

        # ✅ antd 语义：Popover 浮层 = colorBgElevated + boxShadow + 圆角 borderRadiusLG
        t = theme_manager.current_theme
        bg_color = t.bg_elevated
        border_color = t.border_secondary
        text_color = t.text
        divider_color = t.border_secondary
        shadow_color = t.shadow_medium_color

        arrow_size = float(self.ARROW_SIZE)
        radius = t.border_radius_lg

        path = context.create_path()

        if side == OverlaySide.TOP:
            path.move_to(tip_x - arrow_size, py + ph)
            path.line_to(tip_x, tip_y)
            path.line_to(tip_x + arrow_size, py + ph)
            path.line_to(px + pw - radius, py + ph)
            path.arc_to(Rect(px + pw - radius * 2, py + ph - radius * 2, radius * 2, radius * 2), 90, -90)
            path.line_to(px + pw, py + radius)
            path.arc_to(Rect(px + pw - radius * 2, py, radius * 2, radius * 2), 0, -90)
            path.line_to(px + radius, py)
            path.arc_to(Rect(px, py, radius * 2, radius * 2), 270, -90)
            path.line_to(px, py + ph)
            path.line_to(tip_x - arrow_size, py + ph)
        elif side == OverlaySide.BOTTOM:
            path.move_to(tip_x - arrow_size, py)
            path.line_to(tip_x, tip_y)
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
        elif side == OverlaySide.LEFT:
            path.move_to(px + pw, tip_y - arrow_size)
            path.line_to(tip_x, tip_y)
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
            path.move_to(px, tip_y - arrow_size)
            path.line_to(tip_x, tip_y)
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
        shadow_rect = Rect(
            px + self.SHADOW_OFFSET_X, py + self.SHADOW_OFFSET_Y, pw, ph
        )
        context.draw_rectangle(shadow_rect, fill_color=shadow_color, radius=radius)

        context.draw_path(
            path, fill_color=bg_color, border_color=border_color, border_width=1.0
        )

        path.dispose()

        padding_h = t.popover_padding_h
        padding_v = t.popover_padding_v
        content_font_size = t.font_size_base
        y_cursor = py + padding_v

        if self.title:
            title_font = Font(size=t.font_size_lg, weight=700)
            title_rect = Rect(px + padding_h, y_cursor, pw - padding_h * 2, t.font_size_lg)
            context.draw_text(self.title, title_rect, title_font, text_color)
            y_cursor += t.font_size_lg + 8

            context.draw_line(
                px + padding_h, y_cursor - 4, px + pw - padding_h, y_cursor - 4, divider_color, 1
            )

        content_font = Font(size=content_font_size, weight=400)
        lines = _wrap_text(self.content, pw - padding_h * 2, content_font_size)
        line_height = content_font_size + 4
        for line in lines:
            line_rect = Rect(px + padding_h, y_cursor, pw - padding_h * 2, line_height)
            context.draw_text(line, line_rect, content_font, text_color)
            y_cursor += line_height

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
