"""
Show 条件渲染组件
类似 Vue 的 v-if
"""

import copy
from typing import List

from ...core.logger import logger
from ..core import BoxConstraints, Component


class Show(Component):
    """
    条件渲染组件 - 类似 Vue 的 v-if

    根据条件动态显示/隐藏子组件。
    当条件变化时，会自动添加/移除子组件。

    支持两种用法：
    1. 普通布尔值：Show(when=True, child=Text(...))
    2. 响应式信号：Show(when=count_signal, child=Text(...))  # Signal getter

    when 是 property，传入 Signal getter 时基类自动绑定响应式。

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
        if self._when == value:
            return
        self._when = value
        if self._is_mounted:
            self._sync_visibility(bool(value))

    def __init__(self, when: bool = True, child: Component = None, children: List[Component] = None, key=None):
        """
        Args:
            when: 显示条件（布尔值或 Signal/Computed getter）
            child: 单个子组件模板
            children: 多个子组件模板列表
            key: 组件标识键
        """
        # setter 依赖的前置字段：when setter 有 `if self._when == value` 判断，需前置初始化
        self._when = True

        super().__init__(key=key)

        # 纯内部状态（无 property）
        self.children_template = []
        self._current_children = []
        self.padding = 0
        self.spacing = 0

        if child:
            self.children_template.append(child)
        if children:
            self.children_template.extend(children)

        # property 参数走 setter，触发响应式绑定
        self.when = when

    def _sync_visibility(self, should_show):
        if should_show:
            if not self._current_children:
                self._create_children()
            self.visible = True
        else:
            if self._current_children:
                self._destroy_children()
            self.visible = False

    def _create_children(self):
        for template in self.children_template:
            try:
                child = copy.deepcopy(template)
            except Exception:
                logger.warning("[Show] 组件 deepcopy 失败，回退到共享同一实例（可能导致状态冲突）", exc_info=True)
                child = template

            child.parent = self

            self._rebind_reactive_props(child, template)

            if self._is_mounted and hasattr(child, "mount"):
                child.mount()

            self._current_children.append(child)
            self._children.append(child)

        self.request_layout()

    def _rebind_reactive_props(self, child, template):
        for i, sub_child in enumerate(child._children):
            if i < len(template._children):
                self._rebind_reactive_props(sub_child, template._children[i])

        bindings = getattr(template, "_reactive_bindings", {})
        if not bindings:
            return

        # 清理 child 上的旧绑定
        for binding in child._reactive_bindings.values():
            binding.cleanup()
        child._reactive_bindings.clear()

        for prop_name, binding in bindings.items():
            setattr(child, prop_name, binding.getter)

    def _destroy_children(self):
        for child in self._current_children:
            if hasattr(child, "unmount"):
                child.unmount()
            if child in self._children:
                self._children.remove(child)

        self._current_children.clear()

        self.request_layout()

    def mount(self):
        super().mount()
        # mount 时首次构建（此时 _is_mounted 已为 True）
        self._sync_visibility(bool(self._when))

    def unmount(self):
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
                    max_height=float("inf"),
                )
                child_width, child_height = child.layout(child_constraints)

                if child_width == float("inf"):
                    child_width = (
                        int(constraints.max_width - 2 * self.padding) if constraints.max_width != float("inf") else 100
                    )
                if child_height == float("inf"):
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
