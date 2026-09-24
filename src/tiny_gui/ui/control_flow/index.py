"""
Index 列表渲染组件（SolidJS Index 语义）

按**索引**复用行（非 keyed For）：
- builder 接收 ``(item, index)``；item 是**每索引一个响应式信号 getter**，
  可直接传给组件属性自动绑定（索引内容变化时行内更新，不重建行）
- 列表移动（reorder）不会重建行——每行的索引语义不变，内容原地更新
- 与 For 的差异：For 按 key/item 身份复用（key 变则重建行），
  Index 按索引复用（内容在索引间移动时行不销毁）

适用于纯位置渲染（如按索引更新的仪表盘格子）；需要 keyed 语义请用 For。
"""

import inspect
from typing import Any, Callable, List, Optional, Tuple, cast

from ...core.logger import logger
from ...core.reactive import create_signal
from ..core import BoxConstraints, Component


class Index(Component):
    """按索引复用的列表渲染组件（SolidJS Index）"""

    _each: List[Any]
    _accepts_index_cache: Optional[bool]

    @property
    def each(self):
        return self._each

    @each.setter
    def each(self, value):
        items = value if value is not None else []
        if callable(items):
            logger.warning(
                "Index: each 传入了普通 callable（%s），无响应式标记，将按静态值处理且"
                "永不更新。响应式列表请传 create_signal/create_memo 的 getter"
                "（注意不要误传 setter）",
                getattr(items, "__name__", None) or repr(items),
            )
        if items is self._each:
            return
        self._each = items
        if self._is_mounted:
            self._rebuild()

    @property
    def builder(self):
        return self._builder

    @builder.setter
    def builder(self, value):
        self._builder = value
        self._accepts_index_cache = None
        if self._is_mounted:
            self._destroy_all_children()
            self._rebuild()

    def __init__(
        self,
        each=None,
        builder: Optional[Callable[..., Component]] = None,
        key=None,
    ):
        """
        Args:
            each: 列表数据源（列表或 Signal/Memo getter）
            builder: 行构造函数，接收 ``(item, index)``；item 为响应式 getter
                     （单参签名 ``(item)`` 亦支持，此时不接收 index）
            key: 组件标识键
        """
        super().__init__(key=key)

        # 纯内部状态（无 property）
        self._each = []
        self._builder = builder
        self._accepts_index_cache = None
        # 每索引一个信号（getter, setter）：行内响应式绑定同一 getter 跨索引更新
        self._item_signals: List[Tuple[Callable[[], Any], Callable[[Any], None]]] = []
        self._current_children: List[Component] = []

        # property 参数走 setter，触发响应式绑定
        if each is not None:
            self.each = each

    def _builder_accepts_index(self) -> bool:
        """检测 builder 是否接收第二个参数 index（结果缓存，builder 变化时失效）"""
        cached = self._accepts_index_cache
        if cached is None:
            if not self._builder:
                cached = False
            else:
                try:
                    cached = len(inspect.signature(self._builder).parameters) >= 2
                except (TypeError, ValueError):
                    logger.warning(
                        "Index: 无法探测 builder 的签名（%s），将按单参 (item) 调用。",
                        getattr(self._builder, "__name__", None) or repr(self._builder),
                    )
                    cached = False
            self._accepts_index_cache = cached
        return cached

    def _item_getter(self, index: int) -> Callable[[], Any]:
        """索引 index 的 item 响应式 getter（可直接绑定组件属性）"""
        while len(self._item_signals) <= index:
            self._item_signals.append(create_signal(cast(Any, None)))
        return self._item_signals[index][0]

    def _sync_item_signals(self, items: List[Any]) -> None:
        """把每个索引的当前值写入对应信号（列表变化时行内容原地更新）"""
        while len(self._item_signals) < len(items):
            self._item_signals.append(create_signal(cast(Any, None)))
        for index, value in enumerate(items):
            self._item_signals[index][1](value)

    def _rebuild(self) -> None:
        items = self._each
        self._sync_item_signals(items)
        accepts_index = self._builder_accepts_index()

        # 行数与列表长度对齐：不足则新增（新索引），超出则销毁
        while len(self._current_children) < len(items):
            index = len(self._current_children)
            if self._builder is None:
                break
            item = self._item_getter(index)
            child = self._builder(item, index) if accepts_index else self._builder(item)
            if not isinstance(child, Component):
                raise TypeError(
                    f"Index 的 builder 必须返回 Component 实例，实际返回: {type(child).__name__}"
                )
            child.parent = self
            if self._is_mounted and hasattr(child, "mount"):
                child.mount()
            self._current_children.append(child)
            self._children.append(child)

        while len(self._current_children) > len(items):
            child = self._current_children.pop()
            if hasattr(child, "unmount"):
                child.unmount()
            if child in self._children:
                self._children.remove(child)

        self.request_layout()

    def _destroy_all_children(self) -> None:
        for child in self._current_children:
            if hasattr(child, "unmount"):
                child.unmount()
            if child in self._children:
                self._children.remove(child)
        self._current_children.clear()

    def mount(self):
        super().mount()
        self._rebuild()

    def unmount(self):
        self._destroy_all_children()
        super().unmount()

    @property
    def virtual_children(self):
        return self._current_children

    def layout(self, constraints):
        # 与 For 一致：垂直堆叠（控制流不承担布局的简化版）
        visible_children = [child for child in self._current_children if child.visible]
        if not visible_children:
            return constraints.constrain(0, 0)

        total_height = 0.0
        max_child_width = 0.0
        child_sizes = []
        for child in visible_children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width,
                min_height=0,
                max_height=float("inf"),
            )
            child_w, child_h = child.layout(child_constraints)
            if child_w == float("inf"):
                child_w = int(constraints.max_width) if constraints.max_width != float("inf") else 100
            if child_h == float("inf"):
                child_h = 100
            child_sizes.append((child_w, child_h))
            total_height += child_h
            max_child_width = max(max_child_width, child_w)

        current_y = 0.0
        for child, (child_w, child_h) in zip(visible_children, child_sizes):
            child.set_bounds_internal(0, current_y, child_w, child_h)
            current_y += child_h

        return constraints.constrain(max_child_width, total_height)

    def render(self, context):
        for child in self._current_children:
            child.paint(context)


__all__ = ["Index"]
