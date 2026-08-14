"""
ForEach 列表渲染组件
类似 Vue 的 v-for
"""

import inspect
from typing import Any, Callable, Dict, Optional

from ..core import BoxConstraints, Component


class ForEach(Component):
    """
    列表渲染组件 - 类似 Vue 的 v-for

    根据列表数据动态渲染子组件。
    支持 key 函数用于复用已存在的子组件（类似 Vue 的 :key）。

    复用策略（Vue 风格）：
    - key 相同、item 引用未变且 index 未变（同一对象、位置不变）→ 复用子组件，保留状态
    - key 相同但 item 是新对象（数据已更新）→ 重新调用 builder 替换子组件
    - builder 接收 index 时，列表移动导致 index 变化 → 重建该项，保证序号渲染正确
    - key 新增 → 创建子组件
    - key 移除 → 卸载子组件

    因此 builder 函数可直接读取 item 字段渲染（无需手动 create_computed），
    只要修改 item 时返回新对象即可触发该项重渲染（不可变更新模式）。

    支持三种数据源：
    1. 普通列表：ForEach(each=["A", "B"], builder=lambda item: Text(text=item))
    2. 响应式信号：ForEach(each=items_signal, builder=lambda item: Text(text=item))
    3. 响应式列表：ForEach(each=todos, builder=lambda item: Text(text=item["text"]))
       （create_reactive_list 返回的命令式列表，增删改自动触发 UI 更新）

    each 是 property，传入响应式数据源时基类自动绑定。

    空列表占位：使用 Show 组件控制（如 Show(when=lambda: len(todos) == 0, ...)），
    ForEach 自身只负责列表渲染。

    使用示例：
        # 普通列表
        ForEach(
            each=["Apple", "Banana"],
            builder=lambda item: Text(text=item)
        )

        # 响应式列表（推荐：命令式增删改）
        todos = create_reactive_list([{"id": 1, "text": "学习", "done": False}])
        ForEach(
            each=todos,  # 直接传入 create_reactive_list 的返回值
            builder=lambda item, index: Text(text=f"{index + 1}. {item['text']}"),
            key=lambda item: item["id"],  # 可选，用于复用优化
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
    def builder(self):
        return self._builder

    @builder.setter
    def builder(self, value):
        self._builder = value
        if self._is_mounted:
            # 渲染函数已变化：销毁全部子组件后重建（复用逻辑会误判为"引用未变"）
            self._destroy_all_children()
            self._rebuild_children(self._each)
        else:
            self.request_layout()

    def __init__(
        self,
        each=None,
        builder: Optional[Callable[[Any, int], Component]] = None,
        key: Optional[Callable[[Any], Any]] = None,
    ):
        """
        Args:
            each: 要渲染的列表数据（列表、Signal/Computed getter 或 create_reactive_list 的返回值）
            builder: 列表项渲染函数，接收单个项（以及可选的 index）并返回 Component
            key: key 生成函数，用于复用已存在的子组件
        """
        super().__init__()

        # 纯内部状态（无 property）
        self._each = []
        self._builder = builder
        self._key_fn = key
        self._item_map: Dict[Any, Component] = {}
        self._item_source_map: Dict[Any, Any] = {}
        self._item_index_map: Dict[Any, int] = {}
        self.padding = 0
        self.spacing = 0

        # property 参数走 setter，触发响应式绑定
        if each is not None:
            self.each = each

    def _builder_accepts_index(self) -> bool:
        """检测 builder 是否接收第二个参数 index"""
        if not self._builder:
            return False
        try:
            return len(inspect.signature(self._builder).parameters) >= 2
        except (TypeError, ValueError):
            return False

    def _rebuild_children(self, items):
        """根据列表数据重建子组件，使用 key + 引用相等性 + index 决定复用或重渲染

        - key 相同、item 引用未变（is）且 index 未变 → 复用子组件，保留状态
        - key 相同但 item 是新对象 → 卸载旧子组件并重新调用 builder
        - builder 使用 index 且 index 变化（列表移动）→ 重建该项，保证序号正确
        - key 新增 → 创建子组件
        - key 移除 → 卸载子组件
        """
        accepts_index = self._builder_accepts_index()

        new_item_map = {}
        new_source_map = {}
        new_index_map = {}
        new_children = []

        for index, item in enumerate(items):
            item_key = self._key_fn(item) if self._key_fn is not None else id(item)
            existing_child = self._item_map.get(item_key)
            existing_source = self._item_source_map.get(item_key)
            existing_index = self._item_index_map.get(item_key)

            if (
                existing_child is not None
                and existing_source is item
                and (not accepts_index or existing_index == index)
            ):
                # 引用与位置均未变：复用子组件，保留状态（类似 Vue 复用同一 VNODE）
                child = existing_child
            else:
                # 新增或数据更新：卸载旧子组件并重新渲染
                if existing_child is not None and hasattr(existing_child, "unmount"):
                    existing_child.unmount()

                child = self._builder(item, index) if accepts_index else self._builder(item)
                child.parent = self
                if self._is_mounted and hasattr(child, "mount"):
                    child.mount()

            new_item_map[item_key] = child
            new_source_map[item_key] = item
            new_index_map[item_key] = index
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
        self._item_index_map = new_index_map
        self._children = new_children

        self.request_layout()

    def _destroy_all_children(self):
        """销毁全部子组件，用于渲染函数变化时的强制重建"""
        for child in self._item_map.values():
            if hasattr(child, "unmount"):
                child.unmount()

        self._item_map.clear()
        self._item_source_map.clear()
        self._item_index_map.clear()
        self._children.clear()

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
        self._item_index_map.clear()
        self._children.clear()
        super().unmount()

    @property
    def virtual_children(self):
        return self._children

    def layout(self, constraints):
        children = self.virtual_children
        visible_children = [child for child in children if child.visible]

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
        for child in self.virtual_children:
            child.paint(context)
