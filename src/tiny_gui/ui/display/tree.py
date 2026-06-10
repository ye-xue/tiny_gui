"""
Tree 树形控件组件
用于展示层级结构数据
支持虚拟滚动，仅渲染可见节点，适用于大数据量场景
"""

from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ScrollbarMode
from .icons import Right, Down


class TreeNode:
    """树节点
    """

    def __init__(self, label: str, key: str = None, children: List['TreeNode'] = None, disabled: bool = False):
        """
        Args:
            label: 节点显示文本
            key: 节点唯一标识（None 自动使用 label）
            children: 子节点列表（None 表示无子节点）
            disabled: 是否禁用
        """
        self.label = label
        self.key = key or label
        self.children = children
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
    - 支持虚拟滚动（仅渲染可见节点）
    - 支持滚动条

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

    @nodes.setter
    def nodes(self, value: List[TreeNode]):
        self._nodes = value or []
        self.scroll_offset = 0
        self.request_layout()

    @property
    def indent(self) -> float:
        return self._indent

    @indent.setter
    def indent(self, value: float):
        self._indent = value
        self.request_layout()

    @property
    def scrollbar_mode(self) -> ScrollbarMode:
        return self._scrollbar_mode

    @scrollbar_mode.setter
    def scrollbar_mode(self, value: Union[ScrollbarMode, str]):
        self._scrollbar_mode = self.convert_enum(value, ScrollbarMode)
        if self.scrollbar:
            self.scrollbar.mode = self._scrollbar_mode

    def __init__(
        self,
        nodes: List[TreeNode] = None,
        indent: float = 20,
        on_select: Callable[[TreeNode], None] = None,
        on_expand: Callable[[TreeNode], None] = None,
        scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        **kwargs
    ):
        """
        Args:
            nodes: 根节点列表（TreeNode 列表）
            indent: 每层缩进宽度
            on_select: 节点选中回调，接收选中的 TreeNode
            on_expand: 节点展开/折叠回调，接收操作的 TreeNode
            scrollbar_mode: 滚动条模式，可选值为 ScrollbarMode 枚举或字符串
        """
        self._hovered_node = None
        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_size = 0
        self._on_select = on_select
        self._on_expand = on_expand
        self._row_height = 28
        self.scrollbar = None

        super().__init__(**kwargs)

        self.nodes = nodes
        self.indent = indent
        self.scrollbar_mode = scrollbar_mode

        if self._scrollbar_mode != ScrollbarMode.NEVER:
            from ..layouts.scrollbar import Scrollbar
            self.scrollbar = Scrollbar(
                orientation='vertical',
                mode=self._scrollbar_mode,
                on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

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

    def _get_visible_node_range(self) -> Tuple[int, int]:
        visible = self._flatten_visible_nodes()
        if not visible:
            return (0, 0)

        body_height = self.height
        if body_height <= 0:
            return (0, min(len(visible) - 1, 10))

        start_idx = int(self.scroll_offset / self._row_height)
        start_idx = max(0, start_idx - 2)

        visible_count = int(body_height / self._row_height) + 3
        end_idx = min(len(visible) - 1, start_idx + visible_count)

        return (start_idx, end_idx)

    def _handle_mouse_move(self, event):
        if not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_y = event.mouse.y - abs_y
        visible = self._flatten_visible_nodes()
        idx = int((local_y + self.scroll_offset) / self._row_height)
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
        idx = int((local_y + self.scroll_offset) / self._row_height)
        if 0 <= idx < len(visible):
            node, depth = visible[idx]
            if node.disabled:
                return

            arrow_x = depth * self._indent
            if node.children and arrow_x <= local_x < arrow_x + 20:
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

    def _handle_mouse_wheel(self, event):
        if hasattr(event, 'mouse') and event.mouse:
            delta = event.mouse.wheel_delta if hasattr(event.mouse, 'wheel_delta') else 0
            if delta != 0:
                scroll_distance = int(delta / 120 * 40)
                self.scroll_offset -= scroll_distance
                self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

                if self.scrollbar:
                    self.scrollbar.update_scroll_state(
                        self.scroll_offset, self.max_scroll, self.height, self._content_size)
                    self.scrollbar.notify_scroll_active()

                self.request_layout()
                self.request_repaint()
                event.stop_propagation()
                return True
        return False

    def _on_scrollbar_scroll(self, offset: int):
        self.scroll_offset = offset
        if self.scrollbar:
            self.scrollbar.notify_scroll_active()
        self.request_layout()
        self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (200, self._get_total_height())

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()

        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        total_height = self._get_total_height()
        self._content_size = total_height
        self.max_scroll = max(0, total_height - self.height)
        self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(
                self.scroll_offset, self.max_scroll, self.height, total_height)
            self.scrollbar.set_bounds_internal(
                self.width - scrollbar_width, 0, scrollbar_width, self.height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        visible = self._flatten_visible_nodes()
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)
        font_sm = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)

        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        text_secondary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_disabled)
        hover_bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)

        context.save_clip()
        context.clip_rect(
            self.x,
            self.y,
            self.width,
            self.height
        )

        start_idx, end_idx = self._get_visible_node_range()

        for i in range(start_idx, end_idx + 1):
            if i >= len(visible):
                break
            node, depth = visible[i]
            row_y = self.y + i * self._row_height - self.scroll_offset

            if row_y + self._row_height < self.y or row_y > self.y + self.height:
                continue

            if node.selected:
                sel_rect = Rect(self.x, row_y, self.width, self._row_height)
                context.draw_rectangle(sel_rect, fill_color=Color(primary_rgb[0], primary_rgb[1], primary_rgb[2], 20))
            elif node == self._hovered_node:
                hov_rect = Rect(self.x, row_y, self.width, self._row_height)
                context.draw_rectangle(hov_rect, fill_color=Color.from_tuple(hover_bg_rgb))

            indent_x = self.x + depth * self._indent

            if node.children:
                arrow_s = 12
                arrow_x = depth * self._indent + 4
                arrow_y = i * self._row_height - self.scroll_offset + (self._row_height - arrow_s) / 2
                if node.expanded:
                    icon = Down(size=arrow_s, color=DesignTokens.colors.text_secondary)
                else:
                    icon = Right(size=arrow_s, color=DesignTokens.colors.text_secondary)
                icon.parent = self
                icon.layout(BoxConstraints.tight(arrow_s, arrow_s))
                icon.set_bounds_internal(arrow_x, arrow_y, arrow_s, arrow_s)
                icon.render(context)
                text_x = indent_x + 20
            else:
                text_x = indent_x + 20

            label_color = Color.from_tuple(primary_rgb if node.selected else (text_secondary_rgb if node.disabled else text_rgb))
            _, text_height = context.measure_text(node.label, font)
            text_y = row_y + (self._row_height - text_height) / 2
            label_rect = Rect(text_x, text_y,
                              self.width - text_x + self.x, text_height)
            context.draw_text(node.label, label_rect, font, label_color)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.render(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self.scrollbar and self.scrollbar.visible:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _handle_mouse_wheel_event(self, event):
        from ...platform.events import MouseEventType

        if not isinstance(event, MouseEventType):
            return

        mouse_data = event.get_data()
        if not mouse_data:
            return

        if self.hit_test(mouse_data.x, mouse_data.y):
            self._handle_mouse_wheel(event)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
