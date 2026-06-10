"""
ForEach 列表渲染组件
类似 Vue 的 v-for
"""

from typing import Callable, List, Any, Optional, Union
from ..core import Component, BoxConstraints
from ...core.reactive import create_effect


class ForEach(Component):
    """
    列表渲染组件 - 类似 Vue 的 v-for

    根据响应式列表动态渲染子组件。
    支持 key 函数用于优化（未来可以实现 diff 算法）。

    支持两种用法：
    1. 普通列表：ForEach(each=["A", "B"], render=lambda item: Text(text=item))
    2. 响应式信号：ForEach(each=items_signal, render=lambda item: Text(text=item))

    注意：each 参数只支持真正的响应式值（Signal/Computed getter），不支持普通 lambda

    使用示例：
        # 普通列表
        ForEach(
            each=["Apple", "Banana"],
            render=lambda item: Text(text=item)
        )

        # 响应式列表
        items, set_items = create_signal(["Apple", "Banana"])
        ForEach(
            each=items,  # 直接传入 Signal getter
            render=lambda item: Text(text=item),
            key=lambda item: item  # 可选，用于优化
        )

    """

    @property
    def each(self):
        return self._each

    @each.setter
    def each(self, value):
        self._each = value
        self.request_layout()

    @property
    def render(self):
        return self._render_fn

    @render.setter
    def render(self, value):
        self._render_fn = value
        self.request_layout()

    def __init__(self,
                 each: Union[List[Any], Callable[[], List[Any]]] = None,
                 render: Callable[[Any], Component] = None,
                 key: Callable[[Any], Any] = None,
                 ):
        """
        Args:
            each: 要渲染的列表数据（列表或 Signal/Computed getter）
            render: 列表项渲染函数，接收单个项并返回 Component
            key: key 生成函数，用于优化列表更新
        """
        super().__init__()
        self._each = each
        self._render_fn = render
        self._key_fn = key
        self._item_map = {}
        self._cleanup_fn = None
        self._is_reactive = False
        self.padding = 0
        self.spacing = 0

    def _setup_subscription(self):
        if callable(self.each):
            self._is_reactive = True

            def update_list():
                items = self.each()

                new_item_map = {}
                new_children = []

                for item in items:
                    item_key = self._key_fn(item) if self._key_fn else id(item)

                    if (child := self._item_map.get(item_key)) is None:
                        child = self._render_fn(item)
                        child.parent = self
                        if hasattr(child, 'mount'):
                            child.mount()

                    new_item_map[item_key] = child
                    new_children.append(child)

                old_keys = set(self._item_map.keys())
                new_keys = set(new_item_map.keys())
                removed_keys = old_keys - new_keys

                for key in removed_keys:
                    child = self._item_map[key]
                    if hasattr(child, 'unmount'):
                        child.unmount()
                    if child in self._children:
                        self._children.remove(child)

                self._item_map = new_item_map
                self._children = new_children

                self.request_layout()

            self._cleanup_fn = create_effect(update_list)
            update_list()
        else:
            self._is_reactive = False

            if self.each and self._render_fn:
                items = self.each() if callable(self.each) else self.each

                new_item_map = {}
                new_children = []

                for item in items:
                    item_key = self._key_fn(item) if self._key_fn else id(item)

                    child = self._render_fn(item)
                    child.parent = self
                    if hasattr(child, 'mount'):
                        child.mount()

                    new_item_map[item_key] = child
                    new_children.append(child)

                self._item_map = new_item_map
                self._children = new_children

                self.request_layout()

    def unmount(self):
        if self._cleanup_fn:
            self._cleanup_fn()

        for child in self._item_map.values():
            if hasattr(child, 'unmount'):
                child.unmount()

        self._item_map.clear()
        self._children.clear()
        super().unmount()

    def mount(self):
        super().mount()

        if not self._cleanup_fn:
            self._setup_subscription()

    @property
    def virtual_children(self):
        return self._children

    def layout(self, constraints):
        visible_children = [child for child in self._children if child.visible]

        if not visible_children:
            return constraints.constrain(0, 0)

        child_sizes = []
        total_children_height = 0
        max_child_width = 0

        for child in visible_children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width - 2 * self.padding,
                min_height=0,
                max_height=float('inf')
            )
            child_width, child_height = child.layout(child_constraints)

            if child_width == float('inf'):
                child_width = int(constraints.max_width - 2 * self.padding) if constraints.max_width != float('inf') else 100
            if child_height == float('inf'):
                child_height = 100

            child_sizes.append((child_width, child_height))
            total_children_height += child_height
            max_child_width = max(max_child_width, child_width)

        total_height = total_children_height + self.spacing * (len(visible_children) - 1) + 2 * self.padding

        current_y = self.padding
        for i, child in enumerate(visible_children):
            child_width, child_height = child_sizes[i]
            child_x = self.padding

            child.set_bounds_internal(child_x, current_y, child_width, child_height)
            current_y += child_height + self.spacing

        return constraints.constrain(max_child_width + 2 * self.padding, total_height)

    def render(self, context):
        for child in self._children:
            if child.visible:
                child.render(context)
