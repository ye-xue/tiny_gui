"""
Tree 树形控件组件
用于展示层级结构数据
"""

from typing import Callable, List, Tuple, Union

from ...core import Color, Font, Rect
from ...platform.window import CursorType
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from ..core import BoxConstraints, Component
from ..enums import ScrollbarMode
from .icons import Down, Right


class TreeNode:
    """树节点"""

    def __init__(self, label: str, key: str = None, children: List["TreeNode"] = None, disabled: bool = False):
        self.label = label
        self.key = key or label
        self.children = children
        self.disabled = disabled
        self.expanded = False
        self.selected = False


class Tree(Component):
    """树形控件组件

    特性：
    - 支持展开/折叠
    - 支持节点选中
    - 支持缩进层级
    - 支持禁用节点
    - 支持点击事件
    - 支持滚动条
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
        **kwargs,
    ):
        # scrollbar_mode setter 访问 self.scrollbar，必须前置初始化
        self.scrollbar = None

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_node = None
        self.scroll_offset = 0
        self.max_scroll = 0
        self._content_size = 0
        self._on_select = on_select
        self._on_expand = on_expand
        self._row_height = 28

        # property 参数走 setter
        self.nodes = nodes
        self.indent = indent
        self.scrollbar_mode = scrollbar_mode

        if self._scrollbar_mode != ScrollbarMode.NEVER:
            from ..layouts.scrollbar import Scrollbar

            self.scrollbar = Scrollbar(
                orientation="vertical", mode=self._scrollbar_mode, on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

    def _flatten_visible_nodes(self, nodes: List[TreeNode] = None, depth: int = 0) -> List[Tuple[TreeNode, int]]:
        result = []
        for node in nodes or self._nodes:
            result.append((node, depth))
            if node.expanded and node.children:
                result.extend(self._flatten_visible_nodes(node.children, depth + 1))
        return result

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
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
        if not hasattr(event, "mouse") or not event.mouse:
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
        if hasattr(event, "mouse") and event.mouse:
            delta = event.mouse.wheel_delta if hasattr(event.mouse, "wheel_delta") else 0
            if delta != 0:
                scroll_distance = int(delta / 120 * 40)
                self.scroll_offset -= scroll_distance
                self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

                if self.scrollbar:
                    self.scrollbar.update_scroll_state(
                        self.scroll_offset, self.max_scroll, self.height, self._content_size
                    )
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
        total_height = len(self._flatten_visible_nodes()) * self._row_height
        return (200, total_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()

        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        total_height = len(self._flatten_visible_nodes()) * self._row_height
        self._content_size = total_height
        self.max_scroll = max(0, total_height - self.height)
        self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(self.scroll_offset, self.max_scroll, self.height, total_height)
            self.scrollbar.set_bounds_internal(self.width - scrollbar_width, 0, scrollbar_width, self.height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        # 局部坐标模型：translate 到自身相对父级的位置，所有绘制基于局部 (0,0)
        context.save()
        context.translate(self.offset_x, self.offset_y)

        visible = self._flatten_visible_nodes()
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)

        # ✅ DesignTokens.colors.X 现在直接返回 Color 实例，无需 to_rgb/from_tuple 往返
        primary_color = DesignTokens.colors.primary
        text_color = DesignTokens.colors.text_primary
        text_secondary_color = DesignTokens.colors.text_disabled
        hover_bg_color = DesignTokens.colors.bg_page
        # 选中态：primary + alpha=20
        selected_bg_color = primary_color.with_alpha(20)

        context.save_clip()
        context.clip_rect(0, 0, self.width, self.height)

        for i, (node, depth) in enumerate(visible):
            row_y = i * self._row_height - self.scroll_offset

            # 跳过不可见行
            if row_y + self._row_height < 0:
                continue
            if row_y > self.height:
                break

            if node.selected:
                sel_rect = Rect(0, row_y, self.width, self._row_height)
                context.draw_rectangle(sel_rect, fill_color=selected_bg_color)
            elif node == self._hovered_node:
                hov_rect = Rect(0, row_y, self.width, self._row_height)
                context.draw_rectangle(hov_rect, fill_color=hover_bg_color)

            indent_x = depth * self._indent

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
                icon.update_absolute_position()
                icon.render(context)
                text_x = indent_x + 20
            else:
                text_x = indent_x + 20

            label_color = (
                primary_color if node.selected else (text_secondary_color if node.disabled else text_color)
            )
            _, text_height = context.measure_text(node.label, font)
            text_y = row_y + (self._row_height - text_height) / 2
            label_rect = Rect(text_x, text_y, self.width - text_x, text_height)
            context.draw_text(node.label, label_rect, font, label_color)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.render(context)

        context.restore()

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
        from ...core.events import MouseInputEvent

        if not isinstance(event, MouseInputEvent):
            return

        mouse_data = event.get_data()
        if not mouse_data:
            return

        if self.hit_test(mouse_data.x, mouse_data.y):
            self._handle_mouse_wheel(event)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
