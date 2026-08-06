"""
ForEach 列表渲染组件
类似 Vue 的 v-for
"""

from typing import Any, Callable

from ..core import BoxConstraints, Component


class ForEach(Component):
    """
    列表渲染组件 - 类似 Vue 的 v-for

    根据列表数据动态渲染子组件。
    支持 key 函数用于复用已存在的子组件（类似 Vue 的 :key）。

    复用策略（Vue 风格）：
    - key 相同且 item 引用未变（同一对象）→ 复用子组件，保留状态
    - key 相同但 item 是新对象（数据已更新）→ 重新调用 render 替换子组件
    - key 新增 → 创建子组件
    - key 移除 → 卸载子组件

    因此 render 函数可直接读取 item 字段渲染（无需手动 create_computed），
    只要修改 item 时返回新对象即可触发该项重渲染（不可变更新模式）。

    支持两种用法：
    1. 普通列表：ForEach(each=["A", "B"], render=lambda item: Text(text=item))
    2. 响应式信号：ForEach(each=items_signal, render=lambda item: Text(text=item))

    each 是 property，传入 Signal getter 时基类自动绑定响应式。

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
            key=lambda item: item  # 可选，用于复用优化
        )
    """

    @property
    def each(self):
        return self._each

    @each.setter
    def each(self, value):
        items = value if value is not None else []
        self._each = items
        if self._is_mounted:
            self._rebuild_children(items)

    @property
    def render(self):
        return self._render_fn

    @render.setter
    def render(self, value):
        self._render_fn = value
        self.request_layout()

    def __init__(
        self,
        each=None,
        render: Callable[[Any], Component] = None,
        key: Callable[[Any], Any] = None,
    ):
        """
        Args:
            each: 要渲染的列表数据（列表或 Signal/Computed getter）
            render: 列表项渲染函数，接收单个项并返回 Component
            key: key 生成函数，用于复用已存在的子组件
        """
        super().__init__()

        # 纯内部状态（无 property）
        self._each = []
        # render property 与基类 render(self, context) 方法同名冲突，直接赋私有字段（例外）
        self._render_fn = render
        self._key_fn = key
        self._item_map = {}
        self._item_source_map = {}
        self.padding = 0
        self.spacing = 0

        # property 参数走 setter，触发响应式绑定
        if each is not None:
            self.each = each

    def _rebuild_children(self, items):
        """根据列表数据重建子组件，使用 key + 引用相等性决定复用或重渲染

        - key 相同且 item 引用未变（is）→ 复用子组件，保留状态
        - key 相同但 item 是新对象 → 卸载旧子组件并重新调用 render
        - key 新增 → 创建子组件
        - key 移除 → 卸载子组件
        """
        new_item_map = {}
        new_source_map = {}
        new_children = []

        for item in items:
            item_key = self._key_fn(item) if self._key_fn else id(item)
            existing_child = self._item_map.get(item_key)
            existing_source = self._item_source_map.get(item_key)

            if existing_child is not None and existing_source is item:
                # 引用未变：复用子组件，保留状态（类似 Vue 复用同一 VNODE）
                child = existing_child
            else:
                # 新增或数据更新：卸载旧子组件并重新渲染
                if existing_child is not None:
                    if hasattr(existing_child, "unmount"):
                        existing_child.unmount()

                child = self._render_fn(item)
                child.parent = self
                if self._is_mounted and hasattr(child, "mount"):
                    child.mount()

            new_item_map[item_key] = child
            new_source_map[item_key] = item
            new_children.append(child)

        # 卸载已移除的子组件
        old_keys = set(self._item_map.keys())
        new_keys = set(new_item_map.keys())
        removed_keys = old_keys - new_keys

        for key in removed_keys:
            child = self._item_map[key]
            if hasattr(child, "unmount"):
                child.unmount()

        self._item_map = new_item_map
        self._item_source_map = new_source_map
        self._children = new_children

        self.request_layout()

    def mount(self):
        super().mount()
        # mount 时首次构建（此时 _is_mounted 已为 True）
        self._rebuild_children(self._each)

    def unmount(self):
        for child in self._item_map.values():
            if hasattr(child, "unmount"):
                child.unmount()

        self._item_map.clear()
        self._item_source_map.clear()
        self._children.clear()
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
                min_width=0, max_width=constraints.max_width - 2 * self.padding, min_height=0, max_height=float("inf")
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

        total_height = total_children_height + self.spacing * (len(visible_children) - 1) + 2 * self.padding

        current_y = self.padding
        for i, child in enumerate(visible_children):
            child_width, child_height = child_sizes[i]
            child_x = self.padding

            child.set_bounds_internal(child_x, current_y, child_width, child_height)
            current_y += child_height + self.spacing

        return constraints.constrain(max_child_width + 2 * self.padding, total_height)

    def render(self, context):
        # 局部坐标模型：translate 到自身相对父级的位置，所有绘制基于局部 (0,0)
        context.save()
        context.translate(self.offset_x, self.offset_y)
        for child in self._children:
            if child.visible:
                child.render(context)
        context.restore()
