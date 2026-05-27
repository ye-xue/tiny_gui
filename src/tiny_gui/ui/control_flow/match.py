"""
Match 多分支条件渲染组件
类似 Vue 的 v-if/v-elif/v-else
"""

from typing import Callable, List, Optional, Union
from ..core import Component, BoxConstraints
from ...core.reactive import create_effect


class Match(Component):
    """
    多分支条件渲染组件 - 类似 Vue 的 v-if/v-elif/v-else

    根据多个条件选择一个分支显示。

    支持两种用法：
    1. 普通布尔值：(True, [Text(...)])
    2. 响应式信号：(status_signal, [Text(...)])  # Signal getter

    注意：不支持普通 lambda，只支持真正的响应式值（Signal/Computed getter）

    使用示例：
        # 普通值
        Match(
            cases=[
                (True, [Text(text="始终显示")]),
            ]
        )

        # 响应式值
        status, set_status = create_signal('loading')
        Match(
            cases=[
                (status, [Text(text="加载中...")]),
                (None, [Text(text="正常内容")]),  # else 分支
            ]
        )
    """

    def __init__(self, cases: List[tuple] = None, key=None):
        """
        Args:
            cases: 列表，每个元素是 (condition, children_list) 元组
                   condition 可以是：
                   - bool: 普通布尔值
                   - callable: Signal/Computed getter（响应式）
                   - None: else 分支
        """
        super().__init__(key=key)
        self.cases = cases or []
        self._current_children = []
        self._cleanup_fn = None
        self._is_reactive = False
        self.padding = 0
        self.spacing = 0

    def _setup_subscription(self):
        has_reactive = False
        for condition, _ in self.cases:
            if callable(condition):
                has_reactive = True
                break

        if has_reactive:
            self._is_reactive = True

            def update_branch():
                matched_children = None
                for condition, children in self.cases:
                    if condition is None:
                        matched_children = children
                        break
                    elif callable(condition):
                        if condition():
                            matched_children = children
                            break
                    else:
                        if condition:
                            matched_children = children
                            break

                if matched_children != self._current_children:
                    self._destroy_children()
                    if matched_children:
                        self._create_children(matched_children)
                    else:
                        self.request_layout()

            self._cleanup_fn = create_effect(update_branch)
            update_branch()
        else:
            self._is_reactive = False

            matched_children = None
            for condition, children in self.cases:
                if condition is None:
                    matched_children = children
                    break
                elif callable(condition):
                    if condition():
                        matched_children = children
                        break
                else:
                    if condition:
                        matched_children = children
                        break

            if matched_children:
                self._create_children(matched_children)

    def _create_children(self, children):
        if isinstance(children, Component):
            children = [children]
        for child in children:
            child.parent = self

            if self._is_mounted and hasattr(child, 'mount'):
                child.mount()

            self._current_children.append(child)
            self._children.append(child)

        self.request_layout()

    def _destroy_children(self):
        for child in self._current_children:
            if hasattr(child, 'unmount'):
                child.unmount()
            if child in self._children:
                self._children.remove(child)

        self._current_children.clear()

    def mount(self):
        super().mount()

        if not self._cleanup_fn:
            self._setup_subscription()

    def unmount(self):
        if self._cleanup_fn:
            self._cleanup_fn()
        self._destroy_children()
        self.request_layout()
        super().unmount()

    @property
    def virtual_children(self):
        return self._current_children

    def layout(self, constraints):
        if not self._current_children:
            return constraints.constrain(0, 0)

        child_sizes = []
        total_children_height = 0
        max_child_width = 0

        for child in self._current_children:
            if child.visible:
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

        total_height = total_children_height + self.spacing * (len(self._current_children) - 1) + 2 * self.padding

        current_y = self.padding
        for i, child in enumerate(self._current_children):
            if child.visible:
                child_width, child_height = child_sizes[i]
                child_x = self.padding
                child.set_bounds_internal(child_x, current_y, child_width, child_height)
                current_y += child_height + self.spacing

        return constraints.constrain(max_child_width + 2 * self.padding, total_height)

    def render(self, context):
        for child in self._current_children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + self.padding + orig_x
                child.y = self.y + self.padding + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y
