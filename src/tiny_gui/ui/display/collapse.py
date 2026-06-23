"""
Collapse 折叠面板组件
通过折叠/展开内容区域来节省空间
"""

from dataclasses import dataclass
from typing import Optional, Callable, List, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from .icons import Right, Down


@dataclass
class CollapseItem:
    """折叠面板项"""

    title: str
    child: Component = None
    disabled: bool = False
    expanded: bool = False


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
        items: List[CollapseItem] = None,
        accordion: bool = False,
        on_change: Callable[[int, bool], None] = None,
        **kwargs,
    ):
        """
        Args:
            items: 面板项列表（CollapseItem 列表）
            accordion: 是否为手风琴模式（同时只展开一个）
            on_change: 展开/折叠回调，接收面板索引和展开状态
        """
        self._hovered_index = -1

        super().__init__(**kwargs)

        self._items = items or []
        self.accordion = accordion
        self._on_change = on_change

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
        self.request_layout()

    def _get_header_height(self) -> float:
        return 40

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y
        header_h = self._get_header_height()
        idx = -1
        y_offset = 0
        for i, item in enumerate(self._items):
            if y_offset <= local_y < y_offset + header_h:
                idx = i
                break
            y_offset += header_h
            if item.expanded and item.child:
                y_offset += item.child.get_preferred_size()[1]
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
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y
        header_h = self._get_header_height()
        y_offset = 0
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
                    if self._on_change:
                        self._on_change(i, item.expanded)
                    self.request_layout()
                break
            y_offset += header_h
            if item.expanded and item.child:
                y_offset += item.child.get_preferred_size()[1]

    def get_preferred_size(self) -> Tuple[float, float]:
        header_h = self._get_header_height()
        total_h = header_h * len(self._items)
        max_w = 300
        for item in self._items:
            if item.expanded and item.child:
                child_w, child_h = item.child.get_preferred_size()
                total_h += child_h
                max_w = max(max_w, child_w)
        return (max_w, total_h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        header_h = self._get_header_height()
        total_h = 0
        max_child_w = 0

        for item in self._items:
            total_h += header_h
            if item.expanded and item.child:
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=constraints.max_width,
                    min_height=0,
                    max_height=float("inf"),
                )
                child_w, child_h = item.child.layout(child_constraints)
                item.child.set_bounds_internal(0, total_h, child_w, child_h)
                total_h += child_h
                max_child_w = max(max_child_w, child_w)

        self.width = max(constraints.min_width, min(max(max_child_w, 300), constraints.max_width))
        self.height = max(constraints.min_height, min(total_h, constraints.max_height))

        y_offset = 0
        for item in self._items:
            if item.expanded and item.child:
                item.child.set_bounds_internal(0, y_offset + header_h, item.child.width, item.child.height)
                y_offset += header_h + item.child.height
            else:
                y_offset += header_h

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        header_h = self._get_header_height()
        y_offset = 0

        for i, item in enumerate(self._items):
            self._render_header(context, i, item, y_offset, header_h)
            y_offset += header_h
            if item.expanded and item.child and item.child.visible:
                item.child.render(context)
                y_offset += item.child.height

    def _render_header(
        self, context: IGraphicsContext, index: int, item: CollapseItem, y_offset: float, header_h: float
    ):
        header_y = self.y + y_offset
        header_rect = Rect(self.x, header_y, self.width, header_h)

        is_hovered = index == self._hovered_index

        if item.disabled:
            bg_rgb = Color.from_hex(DesignTokens.colors.bg_disabled).to_rgb()
            text_rgb = Color.from_hex(DesignTokens.colors.text_disabled).to_rgb()
        elif is_hovered:
            bg_rgb = Color.from_hex(DesignTokens.colors.bg_page).to_rgb()
            text_rgb = Color.from_hex(DesignTokens.colors.text_primary).to_rgb()
        else:
            bg_rgb = Color.from_hex(DesignTokens.colors.bg_white).to_rgb()
            text_rgb = Color.from_hex(DesignTokens.colors.text_primary).to_rgb()

        context.draw_rectangle(
            header_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=None,
        )

        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=600)
        text_color = Color.from_tuple(text_rgb)
        text_rect = Rect(
            self.x + 16,
            header_y + (header_h - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            self.width - 40,
            DesignTokens.typography.FONT_SIZE_BASE,
        )
        context.draw_text(item.title, text_rect, font, text_color)

        arrow_s = 12
        arrow_x = self.width - 20
        arrow_y = y_offset + (header_h - arrow_s) / 2
        if item.expanded:
            icon = Down(size=arrow_s, color=DesignTokens.colors.text_secondary)
        else:
            icon = Right(size=arrow_s, color=DesignTokens.colors.text_secondary)
        icon.parent = self
        icon.layout(BoxConstraints.tight(arrow_s, arrow_s))
        icon.set_bounds_internal(arrow_x, arrow_y, arrow_s, arrow_s)
        icon.update_absolute_position()
        icon.render(context)

        divider_rgb = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()
        context.draw_line(
            self.x,
            header_y + header_h,
            self.x + self.width,
            header_y + header_h,
            Color.from_tuple(divider_rgb),
            1,
        )

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
