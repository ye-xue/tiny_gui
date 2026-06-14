"""
Show 条件渲染组件
类似 Vue 的 v-if
"""

from typing import Callable, List, Optional, Union
import copy
from ..core import Component, BoxConstraints
from ...core.reactive import create_effect


class Show(Component):
    """
    条件渲染组件 - 类似 Vue 的 v-if

    根据条件动态显示/隐藏子组件。
    当条件变化时，会自动添加/移除子组件。

    支持两种用法：
    1. 普通布尔值：Show(when=True, child=Text(...))
    2. 响应式信号：Show(when=count_signal, child=Text(...))  # Signal getter

    注意：不支持普通 lambda，只支持真正的响应式值（Signal/Computed getter）

    使用示例：
        # 普通值
        Show(when=True, child=Text(text="始终显示"))

        # 响应式值
        show_details, set_show = create_signal(False)
        Show(
            when=show_details,  # 直接传入 Signal getter
            children=[
                Text(text="详细信息")
            ]
        )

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
            when: 显示条件（布尔值或 Signal/Computed getter）
            child: 单个子组件模板
            children: 多个子组件模板列表
            key: 组件标识键
        """
        super().__init__(key=key)
        self._when = when
        self.children_template = []
        if child:
            self.children_template.append(child)
        if children:
            self.children_template.extend(children)
        self._current_children = []
        self._cleanup_fn = None
        self._is_reactive = False
        self.padding = 0
        self.spacing = 0

    def _setup_subscription(self):
        if callable(self.when):
            self._is_reactive = True

            def update_visibility():
                should_show = self.when()

                if should_show and not self._current_children:
                    self._create_children()
                elif not should_show and self._current_children:
                    self._destroy_children()

            self._cleanup_fn = create_effect(update_visibility)
        else:
            self._is_reactive = False

            if callable(self.when):
                should_show = bool(self.when())
            else:
                should_show = bool(self.when)

            if should_show:
                self._create_children()

    def _create_children(self):
        for template in self.children_template:
            try:
                child = copy.deepcopy(template)
            except Exception:
                import logging
                logging.getLogger('tiny_gui').warning("[For] 组件 deepcopy 失败，回退到共享同一实例（可能导致状态冲突）", exc_info=True)
                child = template

            child.parent = self

            self._rebind_reactive_props(child, template)

            if self._is_mounted and hasattr(child, 'mount'):
                child.mount()

            self._current_children.append(child)
            self._children.append(child)

        self.request_layout()

    def _rebind_reactive_props(self, child, template):
        for i, sub_child in enumerate(child._children):
            if i < len(template._children):
                self._rebind_reactive_props(sub_child, template._children[i])

        getter_map = getattr(template, '_reactive_getter_map', {})
        if not getter_map:
            return

        child._reactive_subscriptions.clear()
        child._reactive_binding_map.clear()

        for prop_name, getter in getter_map.items():
            setattr(child, prop_name, getter)

    def _destroy_children(self):
        for child in self._current_children:
            if hasattr(child, 'unmount'):
                child.unmount()
            if child in self._children:
                self._children.remove(child)

        self._current_children.clear()

        self.request_layout()

    def mount(self):
        super().mount()

        if not self._cleanup_fn:
            self._setup_subscription()

    def unmount(self):
        if self._cleanup_fn:
            self._cleanup_fn()
        self._destroy_children()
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
                child.render(context)
