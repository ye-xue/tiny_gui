"""
For 列表渲染组件
类似 Vue 的 v-for
"""

import inspect
from typing import Any, Callable, Dict, List, Optional

from ...core.logger import logger
from ...core.reactive import create_effect, untrack
from ...core.store import is_store, unwrap
from ..core import BoxConstraints, Component


class _DuplicateKey:
    """重复 key 的命名空间包装：与任何用户 key 不可能相等/同哈希

    同一轮 rebuild 中出现重复 key 时，第 2 次及之后的项改用此包装键，
    使每个项拥有独立的 map 槽位——避免旧子组件被双重卸载、
    以及后续更新时产生永不卸载的孤儿子组件（内存泄漏）。
    """

    __slots__ = ("original", "index")

    def __init__(self, original, index: int):
        self.original = original
        self.index = index

    def __hash__(self):
        return hash(("__tiny_gui_for_duplicate__", self.original, self.index))

    def __eq__(self, other):
        return (
            isinstance(other, _DuplicateKey)
            and self.original == other.original
            and self.index == other.index
        )


class For(Component):
    """列表渲染组件 - 类似 Vue 的 v-for

    根据列表数据动态渲染子组件。
    支持 key 函数用于复用已存在的子组件（类似 Vue 的 :key）。

    复用策略（SolidJS For 语义）：
    - key 相同、item 引用未变且 index 未变（同一对象、位置不变）→ 复用子组件，保留状态
    - key 相同但 item 是新对象（数据已更新）→ 重新调用 builder 替换子组件
      （注意：该行内部状态不保留。若需保留行内状态，请保持 item 引用稳定，
      把会变化的字段做成 Signal getter 传给子组件属性实现细粒度更新）
    - builder 接收 index 时，列表移动导致 index 变化 → 重建该项，保证序号渲染正确
    - key 新增 → 创建子组件
    - key 移除 → 卸载子组件
    - 重复 key → 第 2 次及之后的项按新增处理并记录 warning（每项独立槽位，
      不复用、不误卸载，移除时正常清理）

    因此 builder 函数可直接读取 item 字段渲染（无需手动 create_memo），
    只要修改 item 时返回新对象即可触发该项重渲染（不可变更新模式）。

    支持四种数据源：
    1. 普通列表：For(each=["A", "B"], builder=lambda item: Text(text=item))
    2. 响应式信号：For(each=items_signal, builder=lambda item: Text(text=item))
    3. 响应式列表：For(each=todos_signal, builder=lambda item: Text(text=item["text"]))
       （create_signal 返回的 getter，setter 更新自动触发 UI 更新）
    4. Store 列表代理：For(each=store_todos, builder=...)
       结构变化（append/insert/remove/整体替换）自动增删子组件；
       行内字段突变**不重建整行**（item 代理身份未变），细粒度更新由
       builder 内的 memo 模式承担：
           builder=lambda item: Text(text=create_memo(lambda: item["text"]))

    each 是 property，传入响应式数据源时基类自动绑定。

    空列表占位：使用 Show 组件控制，条件须用 create_memo 派生
    （普通 lambda 不是响应式值，传给 when 会按静态真值处理、永不更新）：
        is_empty = create_memo(lambda: len(todos()) == 0)
        Show(when=is_empty, builder=lambda: Text("暂无数据"))
    For 自身只负责列表渲染。

    使用示例：
        # 普通列表
        For(
            each=["Apple", "Banana"],
            builder=lambda item: Text(text=item)
        )

        # 响应式列表（推荐：create_signal + setter 更新）
        todos, set_todos = create_signal([{"id": 1, "text": "学习", "done": False}])
        For(
            each=todos,  # 传入 create_signal 的 getter
            builder=lambda item, index: Text(text=f"{index + 1}. {item['text']}"),
            key=lambda item: item["id"],  # 可选，用于复用优化
        )

        # Store 列表
        todos, set_todos = create_store([{"id": 1, "text": "学习", "done": False}])
        For(
            each=todos,
            key=lambda item: item["id"],
            builder=lambda item: Text(text=item["text"]),  # 行内快照
            # 或：Text(text=create_memo(lambda: item["text"]))  # 字段级响应
        )
    """

    # 类级类型声明（property 定义先于 __init__ 赋值，mypy 需显式注解）
    _each: List[Any]
    _accepts_index_cache: Optional[bool]
    _store_cleanup: Optional[Callable[[], None]]

    @property
    def each(self):
        return self._each

    @each.setter
    def each(self, value):
        items = value if value is not None else []
        if callable(items):
            logger.warning(
                "For: each 传入了普通 callable（%s），无响应式标记，将按静态值处理且"
                "永不更新。响应式列表请传 create_signal/create_memo 的 getter"
                "（注意不要误传 setter）",
                getattr(items, "__name__", None) or repr(items),
            )
        # 同一列表对象重复赋值（如绑定 effect 因其他依赖重跑触发）无需重建
        if items is self._each:
            return
        self._each = items
        if self._is_mounted:
            self._refresh_children()

    @property
    def builder(self):
        return self._builder

    @builder.setter
    def builder(self, value):
        self._builder = value
        self._accepts_index_cache = None
        if self._is_mounted:
            # 渲染函数已变化：销毁全部子组件后重建（复用逻辑会误判为"引用未变"）
            self._destroy_all_children()
            self._refresh_children()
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
            each: 要渲染的列表数据（列表、Signal/Memo getter、Store 列表代理）
            builder: 列表项渲染函数，接收单个项（以及可选的 index）并返回 Component
            key: key 生成函数，用于复用已存在的子组件
        """
        super().__init__()

        # 纯内部状态（无 property）
        self._each = []
        self._builder = builder
        self._key_fn = key
        self._accepts_index_cache = None
        self._store_cleanup: Optional[Callable[[], None]] = None
        self._item_map: Dict[Any, Component] = {}
        self._item_source_map: Dict[Any, Any] = {}
        self._item_index_map: Dict[Any, int] = {}
        self.padding = 0
        self.spacing = 0

        # property 参数走 setter，触发响应式绑定
        if each is not None:
            self.each = each

    def _teardown_store_subscription(self) -> None:
        """取消 store 结构订阅（数据源切换/卸载时调用）"""
        if self._store_cleanup is not None:
            self._store_cleanup()
            self._store_cleanup = None

    def _setup_store_subscription(self) -> None:
        """订阅 store 列表结构：长度 + 逐项 key（index 值信号捕捉项替换/移动）

        builder 在 untrack 中执行：行内字段读取不成为结构订阅依赖，
        字段突变不会重建整行（精细更新由 builder 内 memo 承担）。
        """
        items = self._each

        def sync():
            _ = len(items)  # 结构信号：增删项触发
            for item in items:  # 迭代同时订阅各 index 值信号
                self._make_key(item)
            untrack(lambda: self._rebuild_children(items))

        # detached=True：订阅生命周期归组件自身（unmount 统一清理）
        self._store_cleanup = create_effect(sync, detached=True)

    def _refresh_children(self) -> None:
        """按数据源类型刷新子组件（store → 重建结构订阅；其他 → 直接重建）"""
        self._teardown_store_subscription()
        if is_store(self._each):
            self._setup_store_subscription()
        else:
            self._rebuild_children(self._each)

    def _builder_accepts_index(self) -> bool:
        """检测 builder 是否接收第二个参数 index（结果缓存，builder 变化时失效）

        按 ``inspect.signature`` 参数个数探测 arity：≥2 时按 ``(item, index)``
        调用，否则按 ``(item)`` 调用。探测失败时按单参处理并记录 warning。
        """
        cached = self._accepts_index_cache
        if cached is None:
            if not self._builder:
                cached = False
            else:
                try:
                    cached = len(inspect.signature(self._builder).parameters) >= 2
                except (TypeError, ValueError):
                    logger.warning(
                        "For: 无法探测 builder 的签名（%s），将按单参 (item) 调用。"
                        "如需 index，请使用显式签名的函数/lambda",
                        getattr(self._builder, "__name__", None) or repr(self._builder),
                    )
                    cached = False
            self._accepts_index_cache = cached
        return cached

    def _make_key(self, item) -> Any:
        """生成 item 的复用键；key 函数返回不可哈希值时给出明确错误"""
        if self._key_fn is None:
            return id(item)
        key = self._key_fn(item)
        try:
            hash(key)
        except TypeError:
            raise TypeError(
                f"For 的 key 函数返回了不可哈希的值（{type(key).__name__}），"
                f"无法用作复用键。请让 key 返回 str/int 等可哈希值（如 item['id']）"
            ) from None
        return key

    def _rebuild_children(self, items):
        """根据列表数据重建子组件，使用 key + 引用相等性 + index 决定复用或重渲染

        - key 相同、item 引用未变（is）且 index 未变 → 复用子组件，保留状态
        - key 相同但 item 是新对象 → 卸载旧子组件并重新调用 builder
        - builder 使用 index 且 index 变化（列表移动）→ 重建该项，保证序号正确
        - key 新增 → 创建子组件
        - key 移除 → 卸载子组件
        - 同一轮出现重复 key → 第 2 次起改用 _DuplicateKey 命名空间键：
          每项独立槽位，不复用、不误卸载旧子组件，移除时正常清理（记录 warning）

        对 store 列表项，引用相等性按 **底层原始数据**（unwrap）判定：store 就地
        字段突变不改变原始对象身份 → 不重建行；整体替换产生新原始对象 → 重建行；
        key 对齐的移动保持原始对象身份 → 复用行（index 变化时按 index 语义重建）。
        """
        accepts_index = self._builder_accepts_index()

        new_item_map = {}
        new_source_map = {}
        new_index_map = {}
        new_children = []

        for index, item in enumerate(items):
            item_source = unwrap(item)
            item_key = self._make_key(item)

            # 重复 key 检测：本轮已消费同 key → 分配命名空间键，避免
            # 误复用本轮已消费的项、避免对旧子组件双重卸载
            if item_key in new_item_map:
                logger.warning(
                    "For: 检测到重复 key（%r，index=%d），该项将按新增处理。"
                    "请检查 key 函数是否对每个 item 返回唯一值",
                    item_key,
                    index,
                )
                item_key = _DuplicateKey(item_key, index)
                existing_child = None
                existing_source = None
                existing_index = None
            else:
                existing_child = self._item_map.get(item_key)
                existing_source = self._item_source_map.get(item_key)
                existing_index = self._item_index_map.get(item_key)

            if (
                existing_child is not None
                and existing_source is item_source
                and (not accepts_index or existing_index == index)
            ):
                # 引用与位置均未变：复用子组件，保留状态（复用同一 VNODE）
                child = existing_child
            else:
                # 新增或数据更新：卸载旧子组件并重新渲染
                if existing_child is not None and hasattr(existing_child, "unmount"):
                    existing_child.unmount()

                child = (
                    self._run_builder(self._builder, item, index)
                    if accepts_index
                    else self._run_builder(self._builder, item)
                )
                child.parent = self
                self._mount_child(child)

            new_item_map[item_key] = child
            new_source_map[item_key] = item_source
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
        # mount 时首次构建（此时 _is_mounted 已为 True；store 数据源建立结构订阅）
        self._refresh_children()

    def unmount(self):
        self._teardown_store_subscription()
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
