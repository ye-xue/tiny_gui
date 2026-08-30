"""
Collapse 折叠面板组件
通过折叠/展开内容区域来节省空间
"""

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

from ...core import Font, Rect
from ...core.animation import AnimationController, CurvedAnimation, EaseOutCurve
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from .icons import Down, Right


@dataclass
class CollapseItem:
    """折叠面板项"""

    title: str
    child: Optional[Component] = None
    disabled: bool = False
    expanded: bool = False
    # 展开动画进度（0~1，由 Collapse 驱动，不属于用户配置）
    _progress: float = field(default=0.0, init=False, repr=False)
    _anim_from: float = field(default=0.0, init=False, repr=False)


class Collapse(Component):
    """
    折叠面板组件

    特性：
    - 支持多个面板项
    - 支持手风琴模式（同时只展开一个）
    - 支持禁用面板
    - 展开/折叠动画

    用法：
        Collapse(
            items=[
                CollapseItem("标题1", child=Text(text="内容1")),
                CollapseItem("标题2", child=Text(text="内容2")),
            ]
        )

        # 手风琴模式
        Collapse(items=[...], accordion=True)
    """

    @property
    def accordion(self) -> bool:
        return self._accordion

    @accordion.setter
    def accordion(self, value: bool):
        self._accordion = value

    def __init__(
        self,
        items: Optional[List[CollapseItem]] = None,
        accordion: bool = False,
        on_change: Optional[Callable[[int, bool], None]] = None,
        **kwargs,
    ):
        """
        Args:
            items: 面板项列表（CollapseItem 列表）
            accordion: 是否为手风琴模式（同时只展开一个）
            on_change: 展开/折叠回调，接收面板索引和展开状态
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_index = -1
        self._on_change = on_change

        # 展开/收起动画（单 controller，进度 0→1 映射到各 item）
        self._anim_ctrl = AnimationController(duration=0.3)
        self._anim_curved = CurvedAnimation(self._anim_ctrl, EaseOutCurve())
        # 初始置为已完成，避免首帧误触发动画
        self._anim_ctrl._elapsed = self._anim_ctrl._duration
        self._anim_ctrl.add_listener(self._on_anim_changed)

        # property 参数走 setter
        self.items = items or []
        self.accordion = accordion

        for item in self._items:
            if item.child:
                item.child.parent = self

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    @property
    def items(self) -> List[CollapseItem]:
        return self._items

    @items.setter
    def items(self, value: List[CollapseItem]):
        self._items = value
        for item in self._items:
            item._progress = 1.0 if item.expanded else 0.0
            item._anim_from = item._progress
        self.request_layout()

    def _start_toggle_anim(self):
        """展开/收起切换动画；无动画环境时直接跳变。"""
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is None:
            for item in self._items:
                item._progress = 1.0 if item.expanded else 0.0
            return
        for item in self._items:
            item._anim_from = item._progress
        self._anim_ctrl.reset()
        self._anim_ctrl.forward()
        am.register(self._anim_ctrl)

    def _on_anim_changed(self):
        v = self._anim_curved.value
        for item in self._items:
            target = 1.0 if item.expanded else 0.0
            item._progress = item._anim_from + (target - item._anim_from) * v
        self.request_layout()

    def on_unmount(self):
        self._anim_ctrl.stop()
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is not None:
            am.unregister(self._anim_ctrl)
        super().on_unmount()

    def _get_header_height(self) -> float:
        return theme_manager.current_theme.height_large

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_y = event.local_y
        header_h = self._get_header_height()
        idx = -1
        y_offset = 0.0
        for i, item in enumerate(self._items):
            if y_offset <= local_y < y_offset + header_h:
                idx = i
                break
            y_offset += header_h
            if item.child:
                y_offset += item.child.get_preferred_size()[1] * item._progress
        if idx != self._hovered_index:
            self._hovered_index = idx
            if idx >= 0 and not self._items[idx].disabled:
                self.set_cursor(CursorType.HAND)
            else:
                self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_index != -1:
            self._hovered_index = -1
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_y = event.local_y
        header_h = self._get_header_height()
        y_offset = 0.0
        for i, item in enumerate(self._items):
            if y_offset <= local_y < y_offset + header_h:
                if not item.disabled:
                    if self._accordion and item.expanded:
                        item.expanded = False
                    elif self._accordion:
                        for other in self._items:
                            other.expanded = False
                        item.expanded = True
                    else:
                        item.expanded = not item.expanded
                    if self._on_change is not None:
                        self._on_change(i, item.expanded)
                    self._start_toggle_anim()
                break
            y_offset += header_h
            if item.child:
                y_offset += item.child.get_preferred_size()[1] * item._progress

    def get_preferred_size(self) -> Tuple[float, float]:
        header_h = self._get_header_height()
        total_h = header_h * len(self._items)
        max_w = 300.0
        for item in self._items:
            if item.child:
                child_w, child_h = item.child.get_preferred_size()
                total_h += child_h * item._progress
                max_w = max(max_w, child_w)
        return (max_w, total_h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        header_h = self._get_header_height()
        total_h = 0.0
        max_child_w = 0.0

        for item in self._items:
            total_h += header_h
            if item.child:
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=constraints.max_width,
                    min_height=0,
                    max_height=float("inf"),
                )
                child_w, child_h = item.child.layout(child_constraints)
                item.child.set_bounds_internal(0, total_h, child_w, child_h)
                total_h += child_h * item._progress
                max_child_w = max(max_child_w, child_w)

        self.width = max(constraints.min_width, min(max(max_child_w, 300), constraints.max_width))
        self.height = max(constraints.min_height, min(total_h, constraints.max_height))

        y_offset = 0.0
        for item in self._items:
            if item.child:
                item.child.set_bounds_internal(0, y_offset + header_h, item.child.width, item.child.height)
                y_offset += header_h + item.child.height * item._progress
            else:
                y_offset += header_h

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        header_h = self._get_header_height()
        y_offset = 0.0

        for i, item in enumerate(self._items):
            self._render_header(context, i, item, y_offset, header_h)
            y_offset += header_h
            if item.child and item._progress > 0 and item.child.visible:
                # 展开动画：内容区按 progress 高度裁剪揭示
                child_h = item.child.height
                context.save_clip()
                context.clip_rect(0, y_offset, self.width, child_h * item._progress)
                item.child.paint(context)
                context.restore_clip()
                y_offset += child_h * item._progress

    def _render_header(
        self, context: IGraphicsContext, index: int, item: CollapseItem, y_offset: float, header_h: float
    ):
        # 局部坐标：原点 (0,0) 已由 render() 的 translate 应用
        header_y = y_offset
        header_rect = Rect(0, header_y, self.width, header_h)

        is_hovered = index == self._hovered_index

        # ✅ theme_manager.current_theme.X 现在直接返回 Color 实例，无需 to_rgb/from_tuple 往返
        if item.disabled:
            bg_color = theme_manager.current_theme.fill_quaternary
            text_color = theme_manager.current_theme.text_disabled
        elif is_hovered:
            # antd 悬停填充语义：colorFillTertiary
            bg_color = theme_manager.current_theme.fill_tertiary
            text_color = theme_manager.current_theme.text
        else:
            bg_color = theme_manager.current_theme.bg_container
            text_color = theme_manager.current_theme.text

        context.draw_rectangle(
            header_rect,
            fill_color=bg_color,
            border_color=None,
        )

        font = Font(size=theme_manager.current_theme.font_size_base, weight=600)
        text_rect = Rect(
            16,
            header_y + (header_h - theme_manager.current_theme.font_size_base) / 2,
            self.width - 40,
            theme_manager.current_theme.font_size_base,
        )
        context.draw_text(item.title, text_rect, font, text_color)

        arrow_s = 12
        arrow_x = self.width - 20
        arrow_y = y_offset + (header_h - arrow_s) / 2
        if item.expanded:
            icon = Down(size=arrow_s, color=theme_manager.current_theme.text_tertiary)
        else:
            icon = Right(size=arrow_s, color=theme_manager.current_theme.text_tertiary)
        icon.parent = self
        icon.layout(BoxConstraints.tight(arrow_s, arrow_s))
        icon.set_bounds_internal(arrow_x, arrow_y, arrow_s, arrow_s)
        icon.update_absolute_position()
        icon.paint(context)

        context.draw_line(
            0,
            header_y + header_h,
            self.width,
            header_y + header_h,
            theme_manager.current_theme.border_secondary,
            1,
        )

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
