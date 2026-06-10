"""
Visible 可见性控制组件
通过 visible 属性控制子组件的显示/隐藏
"""

from typing import Callable, List, Optional, Union
from ..core import Component, BoxConstraints
from ...core.reactive import create_effect


class Visible(Component):
    """
    可见性控制组件

    通过 visible 属性控制子组件的显示/隐藏（不销毁组件，仅隐藏）。

    支持两种用法：
    1. 普通布尔值：Visible(when=True, children=[Text(...)])
    2. 响应式信号：Visible(when=show_signal, children=[Text(...)])

    与 Show 的区别：
    - Show：条件为 false 时销毁子组件，条件为 true 时重新创建
    - Visible：条件为 false 时仅隐藏子组件，保留组件状态

    """

    @property
    def when(self):
        return self._when

    @when.setter
    def when(self, value):
        self._when = value

    def __init__(self, when: Union[bool, Callable[[], bool]] = None, child: Component = None, children: List[Component] = None, key=None):
        """
        Args:
            when: 可见性条件（布尔值或 Signal/Computed getter）
            child: 单个子组件
            children: 多个子组件列表
            key: 组件标识键
        """
        super().__init__(key=key)
        self._when = when
        self._cleanup_fn = None
        self._is_reactive = False
        self.padding = 0
        self.spacing = 0

        if child:
            self._children.append(child)
        if children:
            self._children.extend(children)

    def _setup_subscription(self):
        if callable(self.when):
            self._is_reactive = True

            def update_visibility():
                should_show = self.when()

                for child in self._children:
                    child.visible = should_show

                self.request_layout()

            self._cleanup_fn = create_effect(update_visibility)
        else:
            self._is_reactive = False

            if callable(self.when):
                should_show = bool(self.when())
            else:
                should_show = bool(self.when)

            for child in self._children:
                child.visible = should_show

    def mount(self):
        for child in self._children:
            child.parent = self
            if hasattr(child, 'mount'):
                child.mount()

        if not self._cleanup_fn:
            self._setup_subscription()

    def unmount(self):
        if self._cleanup_fn:
            self._cleanup_fn()

        for child in self._children:
            if hasattr(child, 'unmount'):
                child.unmount()

        super().unmount()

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
