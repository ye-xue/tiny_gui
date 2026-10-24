"""
Popover 气泡卡片组件
鼠标点击/悬停时弹出气泡式卡片
"""

from typing import Callable, Optional, Tuple, Union

from ...core import Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import PopoverPosition, TriggerMode


class _PopoverOverlay(Component):
    """气泡的浮层绘制代理（布局尺寸恒为 0×0，气泡以窗口坐标绘制）。

    脏区提示覆盖「上一次绘制区域 ∪ 本次绘制区域」：气泡位置/尺寸变化时
    只重绘新区域会在浮层表面留下旧气泡残影（DComp 局部更新）。
    """

    def __init__(self, popover: "Popover"):
        super().__init__()
        self._popover = popover
        self._last_painted_bounds: Optional[Tuple[float, float, float, float]] = None

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = 0.0
        self.height = 0.0
        return (0.0, 0.0)

    def render(self, context: IGraphicsContext):
        if not (self._popover.popover_visible and self._popover.content):
            return
        self._popover._render_popover(context)
        self._last_painted_bounds = self._popover._get_bubble_paint_bounds()

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        current = self._popover._get_bubble_paint_bounds()
        last = self._last_painted_bounds
        if last is None:
            return current
        left = min(last[0], current[0])
        top = min(last[1], current[1])
        right = max(last[0] + last[2], current[0] + current[2])
        bottom = max(last[1] + last[3], current[1] + current[3])
        return (left, top, right - left, bottom - top)

    def find_component_at(self, x: float, y: float):
        # 纯绘制代理：气泡命中由宿主 Popover 负责，浮层本身不可命中
        return None

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return False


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
        self._request_bubble_repaint()

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str):
        if self._content == value:
            return
        self._content = value
        self._request_bubble_repaint()

    @property
    def position(self) -> PopoverPosition:
        return self._position

    @position.setter
    def position(self, value: Union[PopoverPosition, str]):
        position = self.convert_enum(value, PopoverPosition)
        if self._position == position:
            return
        self._position = position
        self._request_bubble_repaint()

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
        self._overlay: Optional[_PopoverOverlay] = None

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
            root = self.get_root_window()
            if root:
                if getattr(self, "_overlay", None) is None:
                    self._overlay = _PopoverOverlay(self)
                root.content_stack.push(self._overlay, layer_name="popover", owner=self)
            if self._on_show is not None:
                self._on_show()
            self._request_bubble_repaint()

    def _hide_popover(self):
        if self.popover_visible:
            self.popover_visible = False
            root = self.get_root_window()
            if root and hasattr(self, "_overlay"):
                root.content_stack.pop(self._overlay)
            if self._on_hide is not None:
                self._on_hide()
            self._request_bubble_repaint()

    def _request_bubble_repaint(self):
        """标脏气泡实际所在视觉组。

        气泡由浮层栈的 ``_PopoverOverlay`` 绘制（独立浮层视觉组），而 Popover
        组件本身在宿主组件树内（base 层）——对 self 调用 ``request_repaint()``
        只会标脏 base 组，分层渲染下气泡表面永远干净、内容冻结。
        未挂载/未显示（无浮层）时回退自身。
        """
        overlay = self._overlay
        if overlay is not None and getattr(overlay, "_is_mounted", False):
            overlay.request_repaint()
        else:
            self.request_repaint()

    def on_unmount(self):
        """卸载时销毁浮层（stack-only 浮层作为隐藏窗口子组件保留，必须显式移除）。"""
        overlay = getattr(self, "_overlay", None)
        if overlay is not None:
            root = self.get_root_window()
            if root is not None:
                root.content_stack.dispose(overlay)
            self._overlay = None
        super().on_unmount()

    def _get_popover_size(self) -> Tuple[float, float]:
        content_font = theme_manager.current_theme.font_size_base
        title_font = theme_manager.current_theme.font_size_lg
        padding_h = theme_manager.current_theme.popover_padding_h
        padding_v = theme_manager.current_theme.popover_padding_v

        title_h = title_font + 8 if self.title else 0
        lines = self._wrap_text(self.content, self._popover_width - padding_h * 2, content_font)
        content_h = len(lines) * (content_font + 4)

        total_h = title_h + content_h + padding_v * 2
        if self.title:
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

    def _compute_bubble_rect(self) -> Optional[Rect]:
        """气泡矩形（窗口绝对坐标）；无内容可绘制时返回 None。"""
        if not self.content:
            return None

        pw, ph = self._get_popover_size()
        abs_x, abs_y = self.get_absolute_position()

        if self.position == PopoverPosition.TOP:
            px = abs_x + (self.width - pw) / 2
            py = abs_y - ph - self.BUBBLE_GAP
        elif self.position == PopoverPosition.BOTTOM:
            px = abs_x + (self.width - pw) / 2
            py = abs_y + self.height + self.BUBBLE_GAP
        elif self.position == PopoverPosition.LEFT:
            px = abs_x - pw - self.BUBBLE_GAP
            py = abs_y + (self.height - ph) / 2
        else:
            px = abs_x + self.width + self.BUBBLE_GAP
            py = abs_y + (self.height - ph) / 2

        root = self.get_root_window()
        if root:
            max_x = root.width - pw - self.VIEWPORT_MARGIN
            max_y = root.height - ph - self.VIEWPORT_MARGIN
            px = max(self.VIEWPORT_MARGIN, min(px, max_x))
            py = max(self.VIEWPORT_MARGIN, min(py, max_y))

        return Rect(px, py, pw, ph)

    def _compute_arrow_tip(self, bubble: Rect) -> Tuple[float, float]:
        """箭头尖端坐标（指向宿主组件边缘，沿气泡边钳制）。"""
        abs_x, abs_y = self.get_absolute_position()
        arrow_size = self.ARROW_SIZE

        if self.position == PopoverPosition.TOP:
            tip_x = max(
                bubble.x + arrow_size,
                min(abs_x + self.width / 2, bubble.x + bubble.width - arrow_size),
            )
            return (tip_x, abs_y)
        elif self.position == PopoverPosition.BOTTOM:
            tip_x = max(
                bubble.x + arrow_size,
                min(abs_x + self.width / 2, bubble.x + bubble.width - arrow_size),
            )
            return (tip_x, abs_y + self.height)
        elif self.position == PopoverPosition.LEFT:
            tip_y = max(
                bubble.y + arrow_size,
                min(abs_y + self.height / 2, bubble.y + bubble.height - arrow_size),
            )
            return (abs_x, tip_y)
        tip_y = max(
            bubble.y + arrow_size,
            min(abs_y + self.height / 2, bubble.y + bubble.height - arrow_size),
        )
        return (abs_x + self.width, tip_y)

    def _get_bubble_paint_bounds(self) -> Tuple[float, float, float, float]:
        """气泡实际绘制范围（窗口坐标，含阴影底衬与箭头），供浮层脏区提示使用。"""
        bubble = self._compute_bubble_rect()
        if bubble is None:
            return (0.0, 0.0, 0.0, 0.0)

        tip_x, tip_y = self._compute_arrow_tip(bubble)
        arrow = self.ARROW_SIZE
        shadow_right = bubble.x + bubble.width + self.SHADOW_OFFSET_X
        shadow_bottom = bubble.y + bubble.height + self.SHADOW_OFFSET_Y

        left = min(bubble.x, tip_x - arrow)
        top = min(bubble.y, tip_y - arrow)
        right = max(bubble.x + bubble.width, shadow_right, tip_x + arrow)
        bottom = max(bubble.y + bubble.height, shadow_bottom, tip_y + arrow)
        return (left, top, right - left, bottom - top)

    def _render_popover(self, context: IGraphicsContext):
        bubble = self._compute_bubble_rect()
        if bubble is None:
            return

        px = bubble.x
        py = bubble.y
        pw = bubble.width
        ph = bubble.height
        tip_x, tip_y = self._compute_arrow_tip(bubble)

        # ✅ antd 语义：Popover 浮层 = colorBgElevated + boxShadow + 圆角 borderRadiusLG
        bg_color = theme_manager.current_theme.bg_elevated
        border_color = theme_manager.current_theme.border_secondary
        text_color = theme_manager.current_theme.text
        title_color_tok = theme_manager.current_theme.text
        divider_color = theme_manager.current_theme.border_secondary
        shadow_color = theme_manager.current_theme.shadow_medium_color

        arrow_size = self.ARROW_SIZE
        radius = theme_manager.current_theme.border_radius_lg

        path = context.create_path()

        if self.position == PopoverPosition.TOP:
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
        elif self.position == PopoverPosition.BOTTOM:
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
        elif self.position == PopoverPosition.LEFT:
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

        padding_h = theme_manager.current_theme.popover_padding_h
        padding_v = theme_manager.current_theme.popover_padding_v
        content_font_size = theme_manager.current_theme.font_size_base
        y_cursor = py + padding_v

        if self.title:
            title_font = Font(size=theme_manager.current_theme.font_size_lg, weight=700)
            title_rect = Rect(
                px + padding_h, y_cursor, pw - padding_h * 2, theme_manager.current_theme.font_size_lg
            )
            context.draw_text(self.title, title_rect, title_font, title_color_tok)
            y_cursor += theme_manager.current_theme.font_size_lg + 8

            context.draw_line(
                px + padding_h, y_cursor - 4, px + pw - padding_h, y_cursor - 4, divider_color, 1
            )

        content_font = Font(size=content_font_size, weight=400)
        lines = self._wrap_text(self.content, pw - padding_h * 2, content_font_size)
        line_height = content_font_size + 4
        for line in lines:
            line_rect = Rect(px + padding_h, y_cursor, pw - padding_h * 2, line_height)
            context.draw_text(line, line_rect, content_font, text_color)
            y_cursor += line_height

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
