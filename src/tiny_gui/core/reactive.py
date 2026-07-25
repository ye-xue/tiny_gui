"""
SolidJS 风格的响应式数据系统

核心特性：
1. createSignal - 返回 (getter, setter) 元组
2. createComputed - 自动追踪依赖的计算属性
3. createEffect - 副作用管理
4. 细粒度更新 - 每个订阅独立，无需虚拟 DOM
5. 依赖追踪 - 读取时自动建立依赖关系

设计原则：
- 通过函数调用访问值（而非 .value 属性）
- 读取时自动追踪依赖
- 变化时只通知相关订阅者

使用示例：
    # 创建信号
    count, set_count = create_signal(0)

    # 读取值（在 Computed/Effect 中会自动追踪）
    print(count())  # 0

    # 设置值
    set_count(10)
    print(count())  # 10

    # 计算属性（自动追踪 count）
    double = create_computed(lambda: count() * 2)
    print(double())  # 20

    # 副作用（自动追踪依赖）
    cleanup = create_effect(lambda: print(f"Count: {count()}"))
"""

import threading
from contextlib import contextmanager
from typing import Any, Callable, Generic, List, Optional, Set, Tuple, TypeVar, Union

from .logger import logger

T = TypeVar("T")

# 响应式系统依赖模块级全局状态（_current_owner / _batch_depth / _batched_signals），
# 仅限主线程使用——后台线程读取 signal getter 会污染 _current_owner 导致依赖追踪错乱。
# 模块加载时记录主线程，运行时断言把隐性约束变显性。
_main_thread = threading.current_thread()


# 全局依赖追踪上下文
_current_owner: Optional["Owner"] = None

# 批量更新控制
_batch_depth: int = 0
_batched_signals: Set["SignalNode"] = set()


@contextmanager
def batch():
    """
    批量更新上下文管理器

    在 with 块中多次修改 signal，只会在退出时统一通知所有订阅者。
    避免中间状态导致的不必要重复计算和副作用执行。

    使用示例：
        count, set_count = create_signal(0)
        name, set_name = create_signal("")

        with batch():
            set_count(1)
            set_name("hello")
        # 退出时统一通知，effect 只执行一次
    """
    global _batch_depth
    _batch_depth += 1
    try:
        yield
    finally:
        _batch_depth -= 1
        if _batch_depth == 0:
            _flush_batch()


def _collect_effects(owners: Set["Owner"], visited: set = None) -> List["EffectNode"]:
    """递归收集所有受影响的 EffectNode（包括通过 ComputedNode 间接依赖的）"""
    if visited is None:
        visited = set()
    effects = []
    for owner in owners:
        if owner in visited:
            continue
        visited.add(owner)
        if isinstance(owner, EffectNode):
            effects.append(owner)
        elif isinstance(owner, ComputedNode):
            effects.extend(_collect_effects(owner._owned, visited))
    return effects


def _flush_batch():
    """处理所有批量缓存的 signal 变更"""
    global _batched_signals

    if not _batched_signals:
        return

    # 收集所有受影响的 owner（去重）
    all_owners: Set[Owner] = set()
    for signal in _batched_signals:
        all_owners.update(signal._owned)
    _batched_signals.clear()

    # 先标记所有 ComputedNode 为脏（递归传播）
    for owner in all_owners:
        if isinstance(owner, ComputedNode):
            owner.mark_dirty()

    # 递归收集所有受影响的 EffectNode（包括通过 ComputedNode 间接依赖的）
    effects = _collect_effects(all_owners)
    for effect in effects:
        effect.execute()


class Owner:
    """
    所有者上下文 - 用于追踪依赖关系

    SolidJS 风格：每个 Computed/Effect 都是一个 Owner
    当读取 Signal 时，会自动将当前 Owner 添加到 Signal 的订阅者列表

    注意：响应式系统依赖全局状态（_current_owner 等），仅限主线程使用，
    多线程操作可能导致依赖追踪错乱。
    """

    def __init__(self):
        self._sources: Set[Union["SignalNode", "ComputedNode"]] = set()  # 我依赖的 signals/computed
        self._owned: Set["Owner"] = set()  # 依赖我的 owners

    def add_source(self, source: "Union[SignalNode, ComputedNode]"):
        """添加依赖源"""
        self._sources.add(source)
        source._add_owned(self)

    def remove_source(self, source: "Union[SignalNode, ComputedNode]"):
        """移除依赖源"""
        self._sources.discard(source)
        source._remove_owned(self)

    def clear_sources(self):
        """清除所有依赖源"""
        for source in self._sources:
            source._remove_owned(self)
        self._sources.clear()

    def _add_owned(self, owner: "Owner"):
        """添加订阅者"""
        self._owned.add(owner)

    def _remove_owned(self, owner: "Owner"):
        """移除订阅者"""
        self._owned.discard(owner)


class SignalNode:
    """
    信号节点 - SolidJS 风格的信号内部实现

    不直接暴露给用户，用户通过 getter/setter 访问
    """

    def __init__(self, initial_value: T):
        self._value = initial_value
        self._owned: Set[Owner] = set()  # 订阅此信号的 owners

    def get_value(self) -> T:
        """获取值（在 Owner 上下文中调用时会建立依赖）"""
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"
        if _current_owner is not None:
            _current_owner.add_source(self)
        return self._value

    def set_value(self, new_value: T):
        """设置值并通知所有订阅者"""
        if self._value != new_value:
            self._value = new_value
            self._notify()

    def _add_owned(self, owner: Owner):
        """添加订阅者"""
        self._owned.add(owner)

    def _remove_owned(self, owner: Owner):
        """移除订阅者"""
        self._owned.discard(owner)

    def _notify(self):
        """通知所有订阅者"""
        if _batch_depth > 0:
            _batched_signals.add(self)
            return

        self._notify_immediate()

    def _notify_immediate(self):
        """立即通知所有订阅者"""
        all_owners = list(self._owned)

        # 快速路径：如果所有订阅者都是 EffectNode（无 ComputedNode 中间层），
        # 直接执行，跳过 _collect_effects 的递归收集 + set 分配。
        # 这覆盖了动画等高频场景（signal → effect 直接订阅）。
        has_computed = False
        for owner in all_owners:
            if isinstance(owner, ComputedNode):
                has_computed = True
                break

        if not has_computed:
            for effect in all_owners:
                effect.execute()
            return

        # 慢速路径：有 ComputedNode 中间层，需要递归收集
        # 第一阶段：标记所有 ComputedNode 为脏（递归传播）
        for owner in all_owners:
            if isinstance(owner, ComputedNode):
                owner.mark_dirty()

        # 第二阶段：递归收集并执行所有受影响的 EffectNode
        effects = _collect_effects(set(all_owners))
        for effect in effects:
            effect.execute()


def create_signal(initial_value: T) -> Tuple[Callable[[], T], Callable[[Union[T, Callable[[T], T]]], None]]:
    """
    创建信号 - SolidJS 风格

    返回 (getter, setter) 元组：
    - getter: 无参函数，返回值。在 Computed/Effect 中调用时自动追踪依赖
    - setter: 单参函数，设置新值并触发更新。可以传入值或 updater 函数

    使用示例：
        count, set_count = create_signal(0)

        # 读取
        print(count())  # 0

        # 设置
        set_count(10)
        print(count())  # 10

        # 使用 updater 函数
        set_count(lambda c: c + 1)
        print(count())  # 11

        # 在 Computed 中使用（自动追踪）
        double = create_computed(lambda: count() * 2)

    Args:
        initial_value: 初始值

    Returns:
        (getter, setter) 元组
    """
    node = SignalNode(initial_value)

    def getter() -> T:
        return node.get_value()

    # ✅ 添加标识，方便识别这是 Signal getter
    getter._is_reactive_getter = True  # type: ignore
    getter._reactive_type = "signal"  # type: ignore

    def setter(new_value: Union[T, Callable[[T], T]]):
        if callable(new_value):
            # 如果是函数，调用它获取新值
            current = node.get_value()
            node.set_value(new_value(current))
        else:
            node.set_value(new_value)

    return getter, setter


class ComputedNode(Owner, Generic[T]):
    """
    计算属性节点 - SolidJS 风格

    特性：
    1. 懒加载 - 只在首次访问或依赖变化时计算
    2. 自动依赖追踪 - 读取信号时自动建立依赖
    3. 缓存结果 - 避免重复计算
    4. 细粒度更新 - 只通知依赖此 computed 的 effects

    使用示例：
        count, _ = create_signal(0)
        double = create_computed(lambda: count() * 2)

        count_setter(5)
        print(double())  # 10，自动重新计算
    """

    def __init__(self, compute_fn: Callable[[], T]):
        super().__init__()
        self._compute_fn = compute_fn
        self._value: Optional[T] = None
        self._dirty = True
        self._computing = False

    def get_value(self) -> T:
        """获取值（在 Owner 上下文中调用时会建立依赖）"""
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"
        if _current_owner is not None:
            _current_owner.add_source(self)

        if self._dirty:
            self._recompute()
        return self._value

    def _recompute(self):
        """重新计算值，并建立依赖关系"""
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"
        if self._computing:
            raise RuntimeError(
                "检测到循环依赖：Computed 在计算过程中再次访问自身。请检查 computed 之间是否存在循环引用。"
            )

        global _current_owner

        self._computing = True

        # 清除旧的依赖
        old_sources = self._sources.copy()
        self.clear_sources()

        # 设置当前 owner，让 signal 可以追踪
        prev_owner = _current_owner
        _current_owner = self
        try:
            self._value = self._compute_fn()
        except Exception:
            self.clear_sources()
            for source in old_sources:
                source._add_owned(self)
            self._sources = old_sources
            raise
        finally:
            _current_owner = prev_owner
            self._computing = False

        self._dirty = False

        # 从旧依赖中移除此 computed
        for source in old_sources - self._sources:
            source._remove_owned(self)

        # 向新依赖注册此 computed
        for source in self._sources:
            source._add_owned(self)

    def mark_dirty(self):
        """标记为脏，下次访问时重新计算"""
        if not self._dirty:
            self._dirty = True
            # 递归标记所有依赖此 ComputedNode 的 ComputedNode 为脏
            all_owners = list(self._owned)
            for owner in all_owners:
                if isinstance(owner, ComputedNode):
                    owner.mark_dirty()


def create_computed(compute_fn: Callable[[], T]) -> Callable[[], T]:
    """
    创建计算属性 - SolidJS 风格

    返回一个 getter 函数，调用时自动追踪依赖并缓存结果。

    使用示例：
        count, set_count = create_signal(0)
        double = create_computed(lambda: count() * 2)

        print(double())  # 0
        set_count(5)
        print(double())  # 10，自动重新计算

    Args:
        compute_fn: 计算函数，无参数，返回值

    Returns:
        getter 函数，无参数，返回计算结果
    """
    node = ComputedNode(compute_fn)

    def getter() -> T:
        return node.get_value()

    # ✅ 添加标识，方便识别这是 Computed getter
    getter._is_reactive_getter = True  # type: ignore
    getter._reactive_type = "computed"  # type: ignore

    return getter


class EffectNode(Owner):
    """
    副作用节点 - SolidJS 风格

    特性：
    1. 自动追踪依赖的信号
    2. 依赖变化时重新执行
    3. 返回清理函数

    使用示例：
        count, set_count = create_signal(0)

        cleanup = create_effect(lambda: print(f"Count changed to: {count()}"))

        set_count(1)  # 自动打印 "Count changed to: 1"
        cleanup()  # 停止监听
    """

    def __init__(self, fn: Callable[[], None]):
        super().__init__()
        self._fn = fn
        self._cleanup_fn: Optional[Callable[[], None]] = None
        # 立即执行一次
        self.execute()

    def execute(self):
        """执行副作用函数"""
        global _current_owner
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"

        # 备份旧的依赖
        old_sources = self._sources.copy()
        self.clear_sources()

        # 执行清理函数（如果有）
        if self._cleanup_fn:
            try:
                self._cleanup_fn()
            except Exception as e:
                logger.error("Error in effect cleanup: %s", e)
            self._cleanup_fn = None

        # 设置当前 owner，让 signal 可以追踪
        prev_owner = _current_owner
        _current_owner = self
        try:
            result = self._fn()
            if callable(result):
                self._cleanup_fn = result
        except Exception:
            # 副作用执行失败，回滚依赖
            self.clear_sources()
            for source in old_sources:
                source._add_owned(self)
            self._sources = old_sources
            raise
        finally:
            _current_owner = prev_owner

        # 从旧依赖中移除此 effect
        for source in old_sources - self._sources:
            source._remove_owned(self)

        # 向新依赖注册此 effect
        for source in self._sources:
            source._add_owned(self)


def create_effect(fn: Callable[[], None]) -> Callable[[], None]:
    """
    创建副作用 - SolidJS 风格

    立即执行一次，并在依赖变化时重新执行。

    使用示例：
        count, set_count = create_signal(0)

        cleanup = create_effect(lambda: print(f"Count: {count()}"))

        set_count(1)  # 自动打印 "Count: 1"
        cleanup()  # 停止监听

    Args:
        fn: 副作用函数，无参数。可以返回一个清理函数。

    Returns:
        清理函数，调用后停止监听
    """
    node = EffectNode(fn)

    def cleanup():
        # 清除所有依赖
        node.clear_sources()
        # 执行清理函数
        if node._cleanup_fn:
            try:
                node._cleanup_fn()
            except Exception as e:
                logger.error("Error in effect cleanup: %s", e)
            node._cleanup_fn = None

    return cleanup


def untrack(fn: Callable[[], T]) -> T:
    """
    在读取 Signal/Computed 时不建立依赖追踪

    用于在 effect 或 computed 中读取响应式值但不建立依赖关系。

    使用示例：
        count, set_count = create_signal(0)

        create_effect(lambda: (
            logger.debug("count: {count()}")
            logger.debug("count(untracked): {untrack(count)}")
        ))

    Args:
        fn: 要执行的函数

    Returns:
        函数的返回值
    """
    global _current_owner
    saved_owner = _current_owner
    _current_owner = None
    try:
        return fn()
    finally:
        _current_owner = saved_owner


def is_reactive(value: Any) -> bool:
    """
    判断一个值是否是响应式的（Signal 或 Computed getter）

    Args:
        value: 要检查的值

    Returns:
        如果是响应式 getter 返回 True，否则返回 False

    使用示例：
        count, _ = create_signal(0)
        double = create_computed(lambda: count() * 2)

        is_reactive(count)   # True
        is_reactive(double)  # True
        is_reactive("hello") # False
        is_reactive(123)     # False
        is_reactive(lambda: 1) # False (普通 lambda 不是响应式)
    """
    if not callable(value):
        return False

    # ✅ 检查是否有响应式标识
    return getattr(value, "_is_reactive_getter", False)


def get_reactive_type(value: Any) -> Optional[str]:
    """
    获取响应式值的类型

    Args:
        value: 要检查的值

    Returns:
        'signal' 或 'computed'，如果不是响应式则返回 None

    使用示例：
        count, _ = create_signal(0)
        double = create_computed(lambda: count() * 2)

        get_reactive_type(count)   # 'signal'
        get_reactive_type(double)  # 'computed'
        get_reactive_type("hello") # None
    """
    if not is_reactive(value):
        return None

    return getattr(value, "_reactive_type", None)


__all__ = [
    "create_signal",
    "create_computed",
    "create_effect",
    "batch",
    "is_reactive",  # ✅ 新增：判断是否是响应式
    "get_reactive_type",  # ✅ 新增：获取响应式类型
    # 工具函数
    "untrack",
]
