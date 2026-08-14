"""
SolidJS 风格的响应式数据系统

核心特性：
1. create_signal - 返回 (getter, setter) 元组，setter 附带 .update(updater) 方法
2. create_computed - 自动追踪依赖的计算属性
3. create_effect - 副作用管理，支持嵌套 owner 树
4. 细粒度更新 - 每个订阅独立，无需虚拟 DOM
5. 依赖追踪 - 读取时自动建立依赖关系
6. 批量更新 - batch 上下文管理器
7. 反馈循环防护 - effect 执行期间的写入延迟到当前通知结束统一处理

设计原则：
- 通过函数调用访问值（而非 .value 属性）
- 读取时自动追踪依赖
- 变化时只通知相关订阅者
- 单个 effect 异常不影响其他 effect（记录日志后继续）
- 主线程独占：写路径与读路径同样校验主线程

使用示例：
    # 创建信号
    count, set_count = create_signal(0)

    # 读取值（在 Computed/Effect 中会自动追踪）
    print(count())  # 0

    # 设置值（直接赋值，可调用值也能正常存入）
    set_count(10)
    print(count())  # 10

    # 使用 updater 函数更新（显式 .update 方法，避免与可调用值歧义）
    set_count.update(lambda c: c + 1)
    print(count())  # 11

    # 计算属性（自动追踪 count）
    double = create_computed(lambda: count() * 2)
    print(double())  # 22

    # 副作用（自动追踪依赖）
    cleanup = create_effect(lambda: print(f"Count: {count()}"))
"""

import threading
from contextlib import contextmanager
from typing import Any, Callable, Dict, Generic, Iterable, List, Optional, Set, Tuple, TypeVar, Union

from .logger import logger

T = TypeVar("T")

# 响应式系统依赖模块级全局状态（_current_owner / _batch_depth / _batched_signals /
# _notifying），仅限主线程使用——后台线程读取 signal getter 会污染 _current_owner
# 导致依赖追踪错乱，写路径同理。模块加载时记录主线程，运行时断言把隐性约束变显性。
_main_thread = threading.current_thread()


# 全局依赖追踪上下文
_current_owner: Optional["Owner"] = None

# 批量更新控制
_batch_depth: int = 0
_batched_signals: Set["SignalNode"] = set()

# 通知状态控制：effect 执行期间触发的 signal 写入延迟到当前通知结束统一处理，
# 避免同步递归通知导致栈溢出或兄弟 effect 重复执行（SolidJS 的 "write during update" 处理）。
_notifying: bool = False

# 反馈循环防护：effect 写入信号→触发通知→effect 再次执行→再写入... 的最大迭代次数。
# 超过此值时抛出 RuntimeError，避免无限循环耗尽资源。
_MAX_UPDATE_ITERATIONS: int = 100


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


def _collect_effects(owners: Iterable["Owner"], visited: Optional[Set["Owner"]] = None) -> List["EffectNode"]:
    """递归收集所有受影响的 EffectNode（包括通过 ComputedNode 间接依赖的）"""
    if visited is None:
        visited = set()
    effects: List["EffectNode"] = []
    for owner in owners:
        if owner in visited:
            continue
        visited.add(owner)
        if isinstance(owner, EffectNode):
            effects.append(owner)
        elif isinstance(owner, ComputedNode):
            effects.extend(_collect_effects(owner._owned.keys(), visited))
    return effects


def _safe_execute(effect: "EffectNode") -> None:
    """执行单个 effect，捕获异常并记录日志，避免单个 effect 失败中断整批通知。

    注意：effect 内部的依赖回滚逻辑（EffectNode.execute 的 except 分支）仍会执行，
    此处的捕获仅用于阻止异常向上传播中断同一批次的其他 effect。
    """
    try:
        effect.execute()
    except Exception as e:
        logger.error("Error executing effect: %s", e)


def _drain_pending() -> None:
    """处理所有待处理的信号变更，循环直到稳定。

    effect 执行期间产生的新的 signal 写入会被延迟（_notifying=True 时写入入队），
    在当前批次处理完成后继续处理。通过迭代计数器防止反馈循环导致无限循环。
    """
    global _notifying

    if not _batched_signals:
        return

    prev_notifying = _notifying
    _notifying = True
    iterations = 0
    try:
        while _batched_signals:
            iterations += 1
            if iterations > _MAX_UPDATE_ITERATIONS:
                raise RuntimeError(
                    f"检测到响应式反馈循环：effect 执行期间持续写入信号，"
                    f"迭代次数超过 {_MAX_UPDATE_ITERATIONS}。请检查 effect 是否在自身"
                    f"或循环依赖的信号上写入。可使用 untrack 包裹读取，或调整写入时机"
                    f"（如延迟到 effect 外部、使用 batch 等）。"
                )

            # 取出当前批次的信号（清空后，执行期间产生的新写入会重新入队，下一轮处理）
            signals_to_process = list(_batched_signals)
            _batched_signals.clear()

            # 收集所有受影响的 owner（去重，保留插入序以保证执行顺序稳定）
            all_owners: Dict[Owner, None] = {}
            for signal in signals_to_process:
                for owner in signal._owned:
                    all_owners[owner] = None

            # 先标记所有 ComputedNode 为脏（递归传播）
            for owner in all_owners:
                if isinstance(owner, ComputedNode):
                    owner.mark_dirty()

            # 递归收集所有受影响的 EffectNode（包括通过 ComputedNode 间接依赖的）
            effects = _collect_effects(set(all_owners.keys()))

            for effect in effects:
                _safe_execute(effect)
    finally:
        _notifying = prev_notifying


def _flush_batch() -> None:
    """处理所有批量缓存的 signal 变更（batch 退出时调用）"""
    _drain_pending()


class Owner:
    """
    所有者上下文 - 用于追踪依赖关系与生命周期

    SolidJS 风格：每个 Computed/Effect 都是一个 Owner
    当读取 Signal 时，会自动将当前 Owner 添加到 Signal 的订阅者列表

    Owner 树：在自身执行上下文中创建的子 Effect/Computed 会注册为 child，
    父级重新执行或 dispose 时级联清理子级，避免僵尸订阅与内存泄漏。

    注意：响应式系统依赖全局状态（_current_owner 等），仅限主线程使用，
    多线程操作可能导致依赖追踪错乱。
    """

    def __init__(self):
        self._sources: Set[Union["SignalNode", "ComputedNode"]] = set()  # 我依赖的 signals/computed
        self._owned: Dict["Owner", None] = {}  # 依赖我的 owners（插入序，保证执行顺序稳定）
        self._children: List["Owner"] = []  # 在自身上下文中创建的子 owners
        self._parent: Optional["Owner"] = None
        self._disposed = False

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
        self._owned[owner] = None

    def _remove_owned(self, owner: "Owner"):
        """移除订阅者"""
        self._owned.pop(owner, None)

    def add_child(self, child: "Owner"):
        """注册子 owner（在自身执行上下文中创建的 Effect/Computed）

        子 owner 的生命周期绑定到父级：父级重新执行前会先 dispose 旧子级，
        父级自身 dispose 时级联清理所有子级。
        """
        self._children.append(child)
        child._parent = self

    def dispose(self):
        """销毁此 owner：级联清理子 owners、执行子类清理钩子、解除依赖。

        幂等：重复调用安全。由 create_effect/create_computed 返回的 cleanup 触发，
        或被父 owner 级联调用。
        """
        if self._disposed:
            return
        self._disposed = True
        # 级联清理子 owners（先于自身依赖解除，确保子级 cleanup 能访问到父级状态）
        self._dispose_children()
        # 子类清理钩子（如 EffectNode 执行 cleanup_fn）
        self._on_dispose()
        # 解除自身依赖
        self.clear_sources()
        self._parent = None

    def _dispose_children(self):
        """级联清理所有子 owners"""
        for child in list(self._children):
            child.dispose()
        self._children.clear()

    def _on_dispose(self):
        """子类覆盖：额外的清理逻辑（如执行 cleanup_fn）"""
        pass


class SignalNode(Generic[T]):
    """
    信号节点 - SolidJS 风格的信号内部实现

    不直接暴露给用户，用户通过 getter/setter 访问
    """

    def __init__(self, initial_value: T):
        self._value = initial_value
        self._owned: Dict[Owner, None] = {}  # 订阅此信号的 owners（插入序）

    def get_value(self) -> T:
        """获取值（在 Owner 上下文中调用时会建立依赖）"""
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"
        if _current_owner is not None:
            _current_owner.add_source(self)
        return self._value

    def set_value(self, new_value: T):
        """设置值并通知所有订阅者"""
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"
        # is 短路：同一对象直接跳过（覆盖 numpy 等重载 __eq__ 的类型，以及避免对
        # 不可哈希/重载 __eq__ 的值触发异常）。注意：对可变容器的就地修改无法感知，
        # 需替换为新对象或显式调用 setter。
        if self._value is new_value:
            return
        try:
            if self._value == new_value:
                return
        except Exception:
            # __eq__ 抛错（如 numpy 数组逐元素比较返回数组、无法取 bool）按"已变更"处理
            pass
        self._value = new_value
        self._notify()

    def _add_owned(self, owner: Owner):
        """添加订阅者"""
        self._owned[owner] = None

    def _remove_owned(self, owner: Owner):
        """移除订阅者"""
        self._owned.pop(owner, None)

    def _notify(self):
        """通知所有订阅者"""
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"
        # 批量中或在 effect 通知期间：延迟到当前批/通知结束统一处理，
        # 避免同步递归通知导致栈溢出或兄弟 effect 重复执行
        if _batch_depth > 0 or _notifying:
            _batched_signals.add(self)
            return

        self._notify_immediate()
        # 处理执行期间累积的新写入（反馈循环由 _drain_pending 内部计数器防护）
        if _batched_signals:
            _drain_pending()

    def _notify_immediate(self):
        """立即通知所有订阅者（单信号快速路径）"""
        global _notifying

        # 插入序拷贝，避免迭代期间被修改
        all_owners = list(self._owned.keys())

        # 快速路径：如果所有订阅者都是 EffectNode（无 ComputedNode 中间层），
        # 直接执行，跳过 _collect_effects 的递归收集 + set 分配。
        # 这覆盖了动画等高频场景（signal → effect 直接订阅）。
        has_computed = False
        for owner in all_owners:
            if isinstance(owner, ComputedNode):
                has_computed = True
                break

        prev_notifying = _notifying
        _notifying = True
        try:
            if not has_computed:
                # 快速路径
                for effect in all_owners:
                    if isinstance(effect, EffectNode):
                        _safe_execute(effect)
            else:
                # 慢速路径：有 ComputedNode 中间层，需要递归收集
                # 第一阶段：标记所有 ComputedNode 为脏（递归传播）
                for owner in all_owners:
                    if isinstance(owner, ComputedNode):
                        owner.mark_dirty()
                # 第二阶段：递归收集并执行所有受影响的 EffectNode
                effects = _collect_effects(set(all_owners))
                for effect in effects:
                    _safe_execute(effect)
        finally:
            _notifying = prev_notifying


def create_signal(initial_value: T) -> Tuple[Callable[[], T], Callable[[T], None]]:
    """
    创建信号 - SolidJS 风格

    返回 (getter, setter) 元组：
    - getter: 无参函数，返回值。在 Computed/Effect 中调用时自动追踪依赖
    - setter: 单参函数，设置新值并触发更新。附带 .update(updater) 方法用于
      基于旧值更新。setter 直接接受任意值（包括可调用值），不再用 callable()
      推断——避免存储回调/函数对象时被误当作 updater 调用。

    使用示例：
        count, set_count = create_signal(0)

        # 读取
        print(count())  # 0

        # 设置（直接赋值，可调用值也能正常存入）
        set_count(10)
        print(count())  # 10

        # 使用 updater 函数更新（显式 .update，避免与可调用值歧义）
        set_count.update(lambda c: c + 1)
        print(count())  # 11

        # 在 Computed 中使用（自动追踪）
        double = create_computed(lambda: count() * 2)

    Args:
        initial_value: 初始值

    Returns:
        (getter, setter) 元组，setter 附带 .update(updater) 方法
    """
    node = SignalNode(initial_value)

    def getter() -> T:
        return node.get_value()

    # ✅ 添加标识，方便识别这是 Signal getter
    getter._is_reactive_getter = True  # type: ignore
    getter._reactive_type = "signal"  # type: ignore

    def setter(new_value: T):
        node.set_value(new_value)

    def update(updater: Callable[[T], T]):
        """使用 updater 函数基于当前值更新

        显式 API，避免 setter 用 callable() 推断时与可调用值（回调、函数对象）混淆。

        使用示例：
            count, set_count = create_signal(0)
            set_count.update(lambda c: c + 1)  # 0 → 1
        """
        node.set_value(updater(node.get_value()))

    # ✅ 附挂 .update 方法到 setter，保持 (getter, setter) 元组接口不变
    setter.update = update  # type: ignore

    return getter, setter


class ComputedNode(Owner, Generic[T]):
    """
    计算属性节点 - SolidJS 风格

    特性：
    1. 懒加载 - 只在首次访问或依赖变化时计算
    2. 自动依赖追踪 - 读取信号时自动建立依赖
    3. 缓存结果 - 避免重复计算
    4. 细粒度更新 - 只通知依赖此 computed 的 effects
    5. Owner 树 - 计算过程中创建的子 Effect/Computed 绑定到本节点生命周期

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
        # 注册到外层 owner（如果在 owner 上下文中创建）
        if _current_owner is not None:
            _current_owner.add_child(self)

    def get_value(self) -> T:
        """获取值（在 Owner 上下文中调用时会建立依赖）"""
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"
        if _current_owner is not None:
            _current_owner.add_source(self)

        if self._dirty:
            self._recompute()
        return self._value  # type: ignore

    def _recompute(self):
        """重新计算值，并建立依赖关系"""
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"
        if self._computing:
            raise RuntimeError(
                "检测到循环依赖：Computed 在计算过程中再次访问自身。请检查 computed 之间是否存在循环引用。"
            )

        global _current_owner

        self._computing = True

        # 重新计算前，清理上一轮创建的子 owners（SolidJS 行为：子级在父重算时销毁重建）
        self._dispose_children()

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
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"
        if not self._dirty:
            self._dirty = True
            # 递归标记所有依赖此 ComputedNode 的 ComputedNode 为脏
            all_owners = list(self._owned.keys())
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
    4. Owner 树 - effect 执行过程中创建的子 Effect/Computed 绑定到本节点生命周期，
       重新执行或 dispose 时级联清理

    使用示例：
        count, set_count = create_signal(0)

        cleanup = create_effect(lambda: print(f"Count changed to: {count()}"))

        set_count(1)  # 自动打印 "Count changed to: 1"
        cleanup()  # 停止监听
    """

    def __init__(self, fn: Callable[[], Optional[Callable[[], None]]]):
        super().__init__()
        self._fn = fn
        self._cleanup_fn: Optional[Callable[[], None]] = None
        # 注册到外层 owner（如果在 owner 上下文中创建）
        if _current_owner is not None:
            _current_owner.add_child(self)
        # 立即执行一次
        self.execute()

    def _on_dispose(self):
        """销毁时执行清理函数"""
        if self._cleanup_fn:
            try:
                self._cleanup_fn()
            except Exception as e:
                logger.error("Error in effect cleanup: %s", e)
            self._cleanup_fn = None

    def execute(self):
        """执行副作用函数"""
        global _current_owner
        assert threading.current_thread() is _main_thread, "reactive system is main-thread only"

        # 重新执行前，清理上一轮创建的子 owners（SolidJS 行为：父 effect 重跑时
        # 子 effect 销毁重建，避免僵尸订阅与内存泄漏）
        self._dispose_children()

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
        清理函数，调用后停止监听（并级联清理在此 effect 内创建的子 Effect/Computed）
    """
    node = EffectNode(fn)

    def cleanup():
        # dispose：级联清理子 owners + 执行 cleanup_fn + 解除依赖
        node.dispose()

    return cleanup


def untrack(fn: Callable[[], T]) -> T:
    """
    在读取 Signal/Computed 时不建立依赖追踪

    用于在 effect 或 computed 中读取响应式值但不建立依赖关系。

    使用示例：
        count, set_count = create_signal(0)

        def log_count():
            # tracked：count 变化会触发此 effect
            tracked_value = count()
            # untracked：读取 count 但不建立依赖
            untracked_value = untrack(count)
            logger.debug(f"tracked={tracked_value}, untracked={untracked_value}")

        create_effect(log_count)

    Args:
        fn: 要执行的函数（通常是无参 getter，如 count）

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
        如果是响应式 getter 返回 True，否则 False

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


class ReactiveList(Generic[T]):
    """
    响应式列表容器 - 命令式 API，接口与 Python list 保持一致

    内部由 SignalNode 持有列表，所有变异方法构造新列表后通知订阅者，
    与框架的不可变更新模型天然兼容（signal 对就地修改不可感知）。

    实例可调用（返回当前列表快照），并带 _is_reactive_getter 标记，
    可直接作为 ForEach 的 each / 组件属性等响应式数据源。

    使用示例：
        todos = create_reactive_list([{"id": 1, "text": "学习", "done": False}])

        # 读取（在 Computed/Effect 中自动追踪依赖）
        len(todos)          # 1
        todos[0]            # {"id": 1, ...}
        todos()             # 当前列表快照

        # 写入（list 原生命令式接口，自动触发 UI 更新）
        todos.append({"id": 2, "text": "编码", "done": False})
        todos.remove(todo)
        todos[0] = {...}    # 单项更新（list 下标赋值语义，支持切片）
        todos.pop()
        todos.insert(0, item)
        todos.clear()

        # ForEach 直接绑定
        ForEach(each=todos, builder=lambda item: Text(text=item["text"]))
    """

    _is_reactive_getter = True
    _reactive_type = "signal"

    def __init__(self, initial: Optional[Iterable[T]] = None):
        self._node: SignalNode[List[T]] = SignalNode(list(initial) if initial is not None else [])
        self._change_listeners: List[Callable[["ReactiveList"], None]] = []

    # ── 响应式读取 ──
    def __call__(self) -> List[T]:
        """返回当前列表快照（响应式读取，效果中调用建立依赖）"""
        return self._node.get_value()

    @property
    def length(self) -> int:
        """当前列表长度（与 len(list) 等价）"""
        return len(self._node.get_value())

    # ── list 兼容读取接口 ──
    def __len__(self) -> int:
        return len(self._node.get_value())

    def __iter__(self):
        return iter(self._node.get_value())

    def __getitem__(self, index):
        return self._node.get_value()[index]

    def __contains__(self, item) -> bool:
        return item in self._node.get_value()

    def index(self, item, start: int = 0, stop: Optional[int] = None) -> int:
        """返回第一个匹配项的索引（list.index 语义，使用 == 比较）；不存在抛 ValueError"""
        items = self._node.get_value()
        if stop is None:
            return items.index(item, start)
        return items.index(item, start, stop)

    def count(self, item) -> int:
        """返回匹配项的数量（list.count 语义）"""
        return self._node.get_value().count(item)

    # ── list 兼容写入接口（构造新列表 → set_value 触发通知）──
    def __setitem__(self, index, item):
        """单项更新：todos[i] = new_item（list 下标赋值语义，支持切片）"""
        items = list(self._node.get_value())
        items[index] = item
        self._node.set_value(items)
        self._emit_change()

    def append(self, item):
        """追加一项（list.append 语义）"""
        items = list(self._node.get_value())
        items.append(item)
        self._node.set_value(items)
        self._emit_change()

    def extend(self, items: Iterable[T]):
        """追加多项（list.extend 语义）"""
        new_items = list(self._node.get_value())
        new_items.extend(items)
        self._node.set_value(new_items)
        self._emit_change()

    def insert(self, index: int, item):
        """在指定索引处插入一项（list.insert 语义）"""
        items = list(self._node.get_value())
        items.insert(index, item)
        self._node.set_value(items)
        self._emit_change()

    def pop(self, index: int = -1):
        """移除并返回指定索引处的项（默认末尾，list.pop 语义）；越界抛 IndexError"""
        items = list(self._node.get_value())
        item = items.pop(index)
        self._node.set_value(items)
        self._emit_change()
        return item

    def remove(self, item):
        """移除第一个匹配项（list.remove 语义）；不存在抛 ValueError"""
        items = list(self._node.get_value())
        items.remove(item)
        self._node.set_value(items)
        self._emit_change()

    def clear(self):
        """清空列表（list.clear 语义）"""
        if self._node.get_value():
            self._node.set_value([])
            self._emit_change()

    def sort(self, *, key=None, reverse: bool = False):
        """就地排序（list.sort 语义，会触发通知）"""
        items = list(self._node.get_value())
        items.sort(key=key, reverse=reverse)
        self._node.set_value(items)
        self._emit_change()

    def reverse(self):
        """就地反转（list.reverse 语义，会触发通知）"""
        items = list(self._node.get_value())
        items.reverse()
        self._node.set_value(items)
        self._emit_change()

    # ── 变更事件订阅（供组件精确同步，如 VirtualTable 增量更新）──
    def on_change(self, callback: Callable[["ReactiveList"], None]) -> Callable[[], None]:
        """注册变更回调（每次变异方法执行后触发），返回注销函数

        与 signal 通知的区别：不经过 == 去重，每次变异都会回调，
        且不依赖 effect/依赖追踪。适合需要精确感知"数据变了"的消费方
        （如 VirtualTable 的增量重绘）。

        使用示例：
            cleanup = todos.on_change(lambda _: print("data changed"))
            todos.append(x)   # 触发回调
            cleanup()         # 注销
        """
        self._change_listeners.append(callback)
        return lambda: self._remove_listener(callback)

    def _remove_listener(self, callback: Callable) -> None:
        if callback in self._change_listeners:
            self._change_listeners.remove(callback)

    def _emit_change(self) -> None:
        for callback in list(self._change_listeners):
            callback(self)


def create_reactive_list(initial: Optional[Iterable[T]] = None) -> ReactiveList[T]:
    """
    创建响应式列表 - 命令式 API，接口与 Python list 保持一致

    返回 ReactiveList 实例：
    - 可调用（list() 返回当前列表快照），可直接作为 ForEach(each=list) 等响应式数据源
    - 写入接口与 list 原生一致：append / remove / pop / insert / clear / extend / sort / reverse
    - 单项更新用下标赋值：list[i] = new_item（list 语义，支持切片）
    - 读取接口（len / list[i] / index / in）在 Computed/Effect 中自动追踪依赖

    使用示例：
        todos = create_reactive_list([{"id": 1, "text": "学习", "done": False}])

        # 增删改查（自动触发 UI 更新）
        todos.append({"id": 2, "text": "编码", "done": False})
        todos.remove(todo)
        todos[todos.index(todo)] = {**todo, "done": True}

        # ForEach 直接绑定
        ForEach(each=todos, builder=lambda item: Text(text=item["text"]))

    Args:
        initial: 初始列表（可迭代），默认为空列表

    Returns:
        ReactiveList 实例
    """
    return ReactiveList(initial)


__all__ = [
    "create_signal",
    "create_computed",
    "create_effect",
    "batch",
    "is_reactive",  # ✅ 新增：判断是否是响应式
    "get_reactive_type",  # ✅ 新增：获取响应式类型
    # 响应式列表
    "ReactiveList",  # 响应式列表容器（list 兼容命令式 API）
    "create_reactive_list",  # 创建响应式列表
    # 工具函数
    "untrack",
]
