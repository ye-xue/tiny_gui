"""
Tree 树形控件组件
用于展示层级结构数据
"""

from typing import Callable, List, Optional, Tuple, Union

from ...core import Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._glyph_cache import paint_glyph_cached
from .._metrics import tree_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ScrollbarMode
from .icons import Down, Right


class TreeNode:
    """树节点（``key`` 为显式稳定身份；展开/选中状态由 Tree 持有）。"""

    def __init__(self, title: str, key: str, children: Optional[List["TreeNode"]] = None, disabled: bool = False):
        self.title = title
        self.key = key
        self.children = children
        self.disabled = disabled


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

    # 展开/选中状态由 Tree 持有
    _selected_keys: List[str]
    _expanded_keys: List[str]
    scroll_offset: float

    @property
    def tree_data(self) -> List[TreeNode]:
        return self._nodes

    @tree_data.setter
    def tree_data(self, value: List[TreeNode]):
        roots = value or []
        seen = set()

        def validate(nodes: List[TreeNode]):
            for node in nodes:
                if not node.key:
                    raise ValueError("TreeNode 必须提供非空 key")
                if node.key in seen:
                    raise ValueError(f"TreeNode key 重复: {node.key!r}")
                seen.add(node.key)
                if node.children:
                    validate(node.children)

        validate(roots)
        self._nodes = roots
        self._selected_keys = [k for k in self._selected_keys if k in seen][:1]
        self._expanded_keys = [k for k in self._expanded_keys if k in seen]
        self.scroll_offset = 0
        self.request_layout()

    @property
    def selected_keys(self) -> List[str]:
        """选中 key（最多 1 项）。"""
        return list(self._selected_keys)

    @selected_keys.setter
    def selected_keys(self, value: Optional[List[str]]):
        keys = list(dict.fromkeys(value or []))
        if len(keys) > 1:
            raise ValueError("Tree.selected_keys 最多只能包含 1 个 key")
        known = {node.key for node, _ in self._all_nodes()}
        unknown = [k for k in keys if k not in known]
        if unknown:
            raise ValueError(f"Tree.selected_keys 包含未知 key: {unknown}")
        self._selected_keys = keys
        self.request_repaint()

    @property
    def expanded_keys(self) -> List[str]:
        """展开 key 列表（可多项）。"""
        return list(self._expanded_keys)

    @expanded_keys.setter
    def expanded_keys(self, value: Optional[List[str]]):
        keys = list(dict.fromkeys(value or []))
        known = {node.key for node, _ in self._all_nodes()}
        unknown = [k for k in keys if k not in known]
        if unknown:
            raise ValueError(f"Tree.expanded_keys 包含未知 key: {unknown}")
        self._expanded_keys = keys
        self.request_layout()

    def _all_nodes(self, nodes: Optional[List[TreeNode]] = None, depth: int = 0) -> List[Tuple[TreeNode, int]]:
        result = []
        for node in nodes or self._nodes:
            result.append((node, depth))
            if node.children:
                result.extend(self._all_nodes(node.children, depth + 1))
        return result

    @property
    def on_select(self) -> Optional[Callable]:
        """选中变化回调 ``(keys, info)``（仅用户操作触发；可运行时替换/置 None）。"""
        return self._on_select

    @on_select.setter
    def on_select(self, value: Optional[Callable]):
        self._on_select = value

    @property
    def on_expand(self) -> Optional[Callable]:
        """展开变化回调 ``(keys, info)``（仅用户操作触发；可运行时替换/置 None）。"""
        return self._on_expand

    @on_expand.setter
    def on_expand(self, value: Optional[Callable]):
        self._on_expand = value

    # ── 声明式属性（reactive_attr）──
    indent: Optional[float] = reactive_attr(default=None, invalidates="layout")

    @property
    def effective_indent(self) -> float:
        """最终生效的缩进（用户值优先于 metrics 默认值）。"""
        if self.indent is not None:
            return self.indent
        return tree_metrics()["indent"]

    @property
    def effective_row_height(self) -> float:
        """最终生效的行高（render/layout 时动态读取主题 height_small，切主题自动更新）。"""
        return theme_manager.current_theme.height_small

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
        tree_data: Optional[List[TreeNode]] = None,
        selected_keys: Optional[List[str]] = None,
        expanded_keys: Optional[List[str]] = None,
        indent: Optional[float] = None,
        on_select: Optional[Callable] = None,
        on_expand: Optional[Callable] = None,
        scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        empty: Optional[Component] = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        # scrollbar_mode setter 访问 self.scrollbar，setter 调用前初始化
        self.scrollbar = None

        # 纯内部状态（无 property）
        self._selected_keys = []
        self._expanded_keys = []
        self._hovered_node: Optional[TreeNode] = None
        self.scroll_offset = 0
        self.max_scroll: float = 0
        self._content_size: float = 0
        self._on_select = on_select
        self._on_expand = on_expand
        self._empty = empty

        # property 参数走 setter
        self.tree_data = tree_data or []
        self.selected_keys = selected_keys or []
        self.expanded_keys = expanded_keys or []
        self.indent = indent
        self.scrollbar_mode = self.convert_enum(scrollbar_mode, ScrollbarMode)

        if self._scrollbar_mode != ScrollbarMode.NEVER:
            from ..layouts.scrollbar import Scrollbar

            self.scrollbar = Scrollbar(
                orientation="vertical", mode=self._scrollbar_mode, on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        if empty is not None:
            empty.visible = False
            self.add_child(empty)

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_WHEEL, self._handle_mouse_wheel_event)

    def _flatten_visible_nodes(self, nodes: Optional[List[TreeNode]] = None, depth: int = 0) -> List[Tuple[TreeNode, int]]:
        result = []
        for node in nodes or self._nodes:
            result.append((node, depth))
            if node.key in self._expanded_keys and node.children:
                result.extend(self._flatten_visible_nodes(node.children, depth + 1))
        return result

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_y = event.local_y
        visible = self._flatten_visible_nodes()
        idx = int((local_y + self.scroll_offset) / self.effective_row_height)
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
        local_x, local_y = event.local_x, event.local_y
        visible = self._flatten_visible_nodes()
        idx = int((local_y + self.scroll_offset) / self.effective_row_height)
        if 0 <= idx < len(visible):
            node, depth = visible[idx]
            if node.disabled:
                return

            arrow_x = depth * self.effective_indent
            if node.children and arrow_x <= local_x < arrow_x + 20:
                expanded = node.key not in self._expanded_keys
                if expanded:
                    self._expanded_keys = self._expanded_keys + [node.key]
                else:
                    self._expanded_keys = [k for k in self._expanded_keys if k != node.key]
                if self._on_expand is not None:
                    self._on_expand(
                        list(self._expanded_keys),
                        {"node": node, "expanded": expanded, "event": event},
                    )
                self.request_layout()
            else:
                self._selected_keys = [node.key]
                if self._on_select is not None:
                    self._on_select(
                        list(self._selected_keys),
                        {"node": node, "selected": True, "event": event},
                    )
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
                        int(self.scroll_offset), int(self.max_scroll), int(self.height), int(self._content_size)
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
        visible = self._flatten_visible_nodes()
        if not visible and self._empty is not None:
            pref_w, pref_h = self._empty.get_preferred_size()
            return (max(200.0, pref_w), max(120.0, pref_h))
        total_height = len(visible) * self.effective_row_height
        return (200, total_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        visible = self._flatten_visible_nodes()
        if self._empty is not None:
            self._empty.visible = not visible
            if not visible:
                return self._layout_empty(constraints)

        pref_w, pref_h = self.get_preferred_size()

        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        total_height = len(self._flatten_visible_nodes()) * self.effective_row_height
        self._content_size = total_height
        self.max_scroll = max(0.0, total_height - self.height)
        self.scroll_offset = max(0.0, min(self.scroll_offset, self.max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(
                int(self.scroll_offset), int(self.max_scroll), int(self.height), int(total_height)
            )
            self.scrollbar.set_bounds_internal(self.width - scrollbar_width, 0, scrollbar_width, self.height)

        return (self.width, self.height)

    def _layout_empty(self, constraints: BoxConstraints) -> Tuple[float, float]:
        empty = self._empty
        assert empty is not None
        pref_w, pref_h = empty.get_preferred_size()
        width = int(constraints.max_width) if constraints.max_width != float("inf") else int(max(pref_w, 200))
        height = int(constraints.max_height) if constraints.max_height != float("inf") else int(max(pref_h, 120))
        self.width, self.height = constraints.constrain(width, height)

        empty.layout(BoxConstraints.tight(self.width, self.height))
        empty.set_bounds_internal(0, 0, self.width, self.height)
        self._content_size = float(self.height)
        self.max_scroll = 0.0
        self.scroll_offset = 0.0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size
            self.scrollbar.update_scroll_state(0, 0, int(self.height), int(self.height))
            self.scrollbar.set_bounds_internal(
                self.width - scrollbar_width, 0, scrollbar_width, self.height
            )
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._empty is not None and self._empty.visible:
            self._empty.paint(context)
            return
        visible = self._flatten_visible_nodes()
        font = Font(size=theme_manager.current_theme.font_size_base, weight=400)

        # ✅ theme_manager.current_theme.X 现在直接返回 Color 实例，无需 to_rgb/from_tuple 往返
        primary_color = theme_manager.current_theme.primary
        text_color = theme_manager.current_theme.text
        disabled_color = theme_manager.current_theme.text_disabled
        # 行状态：hover 用 fill 系列（colorFillTertiary），选中用 primary_bg
        hover_bg_color = theme_manager.current_theme.fill_tertiary
        selected_bg_color = theme_manager.current_theme.primary_bg

        context.save_clip()
        context.clip_rect(0, 0, self.width, self.height)

        for i, (node, depth) in enumerate(visible):
            row_y = i * self.effective_row_height - self.scroll_offset

            # 跳过不可见行
            if row_y + self.effective_row_height < 0:
                continue
            if row_y > self.height:
                break

            if node.key in self._selected_keys:
                sel_rect = Rect(0, row_y, self.width, self.effective_row_height)
                context.draw_rectangle(sel_rect, fill_color=selected_bg_color)
            elif node == self._hovered_node:
                hov_rect = Rect(0, row_y, self.width, self.effective_row_height)
                context.draw_rectangle(hov_rect, fill_color=hover_bg_color)

            indent_x = depth * self.effective_indent

            if node.children:
                arrow_s = 12
                arrow_x = depth * self.effective_indent + 4
                arrow_y = i * self.effective_row_height - self.scroll_offset + (self.effective_row_height - arrow_s) / 2
                arrow_color = theme_manager.current_theme.text_tertiary
                arrow_factory = Down if node.key in self._expanded_keys else Right
                paint_glyph_cached(
                    context,
                    self,
                    ("arrow", node.key in self._expanded_keys),
                    lambda: arrow_factory(size=arrow_s, color=arrow_color),
                    arrow_x,
                    arrow_y,
                    arrow_s,
                    color=arrow_color,
                )
                text_x = indent_x + 20
            else:
                text_x = indent_x + 20

            label_color = (
                primary_color if node.key in self._selected_keys else (disabled_color if node.disabled else text_color)
            )
            _, text_height = context.measure_text(node.title, font)
            text_y = row_y + (self.effective_row_height - text_height) / 2
            label_rect = Rect(text_x, text_y, self.width - text_x, text_height)
            context.draw_text(node.title, label_rect, font, label_color)

        context.restore_clip()

        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.paint(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self.scrollbar and self.scrollbar.visible:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        if self._empty is not None and self._empty.visible:
            result = self._empty.find_component_at(x, y)
            return result if result is not None else self

        return self

    def _handle_mouse_wheel_event(self, event):
        from ...core.events import MouseInputEvent

        if not isinstance(event, MouseInputEvent):
            return

        if self.hit_test(event.mouse.x, event.mouse.y):
            self._handle_mouse_wheel(event)
