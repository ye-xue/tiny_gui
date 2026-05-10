"""
Tree 树形控件组件
用于展示层级结构数据
"""

from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens


class TreeNode:
    """树节点"""

    def __init__(self, label: str, key: str = None, children: List['TreeNode'] = None, disabled: bool = False):
        self.label = label
        self.key = key or label
        self.children = children or []
        self.disabled = disabled
        self.expanded = False
        self.selected = False


class Tree(Component):
    """
    树形控件组件

    特性：
    - 支持展开/折叠
    - 支持节点选中
    - 支持缩进层级
    - 支持禁用节点
    - 支持点击事件

    用法：
        Tree(nodes=[
            TreeNode("根节点1", children=[
                TreeNode("子节点1-1"),
                TreeNode("子节点1-2", children=[
                    TreeNode("子节点1-2-1"),
                ]),
            ]),
            TreeNode("根节点2"),
        ])
    """

    @property
    def nodes(self) -> List[TreeNode]:
        return self._nodes

    def __init__(
        self,
        nodes: List[TreeNode] = None,
        indent: float = 20,
        on_select: Callable[[TreeNode], None] = None,
        on_expand: Callable[[TreeNode], None] = None,
        **kwargs
    ):
        self._hovered_node = None

        super().__init__(**kwargs)

        self._nodes = nodes or []
        self._indent = indent
        self._on_select = on_select
        self._on_expand = on_expand
        self._row_height = 28

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _flatten_visible_nodes(self, nodes: List[TreeNode] = None, depth: int = 0) -> List[Tuple[TreeNode, int]]:
        result = []
        for node in (nodes or self._nodes):
            result.append((node, depth))
            if node.expanded and node.children:
                result.extend(self._flatten_visible_nodes(node.children, depth + 1))
        return result

    def _get_total_height(self) -> float:
        visible = self._flatten_visible_nodes()
        return len(visible) * self._row_height

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y
        visible = self._flatten_visible_nodes()
        idx = int(local_y / self._row_height)
        found = None
        if 0 <= idx < len(visible):
            node, _ = visible[idx]
            if not node.disabled:
                found = node
        if found != self._hovered_node:
            self._hovered_node = found
            self.set_cursor(CursorType.HAND if found else CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_node:
            self._hovered_node = None
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y
        visible = self._flatten_visible_nodes()
        idx = int(local_y / self._row_height)
        if 0 <= idx < len(visible):
            node, depth = visible[idx]
            if node.disabled:
                return

            arrow_x = self.x + depth * self._indent + 4
            if node.children and arrow_x <= local_x < arrow_x + 16:
                node.expanded = not node.expanded
                if self._on_expand:
                    self._on_expand(node)
                self.request_layout()
            else:
                for n, _ in visible:
                    n.selected = False
                node.selected = True
                if self._on_select:
                    self._on_select(node)
                self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (200, self._get_total_height())

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        visible = self._flatten_visible_nodes()
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)
        font_sm = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)

        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        text_secondary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
        hover_bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)

        for i, (node, depth) in enumerate(visible):
            row_y = self.y + i * self._row_height

            if node.selected:
                sel_rect = Rect(self.x, row_y, self.width, self._row_height)
                context.draw_rectangle(sel_rect, fill_color=Color.from_rgba(primary_rgb[0], primary_rgb[1], primary_rgb[2], 20))
            elif node == self._hovered_node:
                hov_rect = Rect(self.x, row_y, self.width, self._row_height)
                context.draw_rectangle(hov_rect, fill_color=Color.from_tuple(hover_bg_rgb))

            indent_x = self.x + depth * self._indent

            if node.children:
                arrow_x = indent_x + 4
                arrow_y = row_y + self._row_height / 2
                arrow_color = Color.from_tuple(text_secondary_rgb)
                s = 3
                if node.expanded:
                    context.draw_line(arrow_x - s, arrow_y - s, arrow_x, arrow_y + s, arrow_color, 1.5)
                    context.draw_line(arrow_x, arrow_y + s, arrow_x + s, arrow_y - s, arrow_color, 1.5)
                else:
                    context.draw_line(arrow_x - s, arrow_y - s, arrow_x + s, arrow_y, arrow_color, 1.5)
                    context.draw_line(arrow_x + s, arrow_y, arrow_x - s, arrow_y + s, arrow_color, 1.5)
                text_x = indent_x + 20
            else:
                text_x = indent_x + 20

            label_color = Color.from_tuple(primary_rgb if node.selected else (text_secondary_rgb if node.disabled else text_rgb))
            label_rect = Rect(text_x, row_y + (self._row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
                              self.width - text_x + self.x, DesignTokens.typography.FONT_SIZE_BASE)
            context.draw_text(node.label, label_rect, font, label_color)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
