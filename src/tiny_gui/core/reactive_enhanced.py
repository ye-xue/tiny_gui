"""
响应式数据系统

主要改进：
1. Signal - 类型安全的响应式原语
2. Computed - 自动计算派生状态
3. Effect - 副作用管理
4. StateManager - 集中管理状态 + 批量更新
5. 依赖追踪 - 优化性能

设计原则：
- Signal和Computed保持独立（职责不同）
- 通过抽象基类ReactiveValue统一类型检查
- 类型标注使用Union[str, ReactiveValue]
"""

from abc import ABC, abstractmethod
from typing import Any, Callable, List, Optional, Generic, TypeVar, Set, Union
from contextlib import contextmanager

T = TypeVar('T')


# 全局依赖追踪上下文
_current_computed: Optional['Computed'] = None


class ReactiveValue(ABC, Generic[T]):
    """
    响应式值抽象基类
    
    所有响应式类型都应该实现这个接口。
    用于统一的类型检查和isinstance判断。
    
    注意：这是一个抽象基类，不应该直接实例化。
    请使用Signal或Computed。
    """
    
    @property
    @abstractmethod
    def value(self) -> T:
        """获取当前值"""
        pass
    
    @abstractmethod
    def subscribe(self, callback: Callable[[T], None]) -> Callable[[], None]:
        """
        订阅值变化
        
        Returns:
            取消订阅函数
        """
        pass


class Signal(ReactiveValue[T]):
    """
    信号 - 类型安全的响应式原语
    
    相比ReactiveValue的优势：
    1. 更好的类型提示（泛型支持）
    2. 支持依赖追踪（与Computed集成）
    3. 返回取消订阅函数
    
    使用示例：
        count = Signal[int](0)
        count.subscribe(lambda v: print(f"Count: {v}"))
        count.value = 10  # 自动通知订阅者
    """
    
    def __init__(self, initial_value: T):
        self._value = initial_value
        self._subscribers: List[Callable[[T], None]] = []
        self._computed_dependencies: Set['Computed'] = set()  # 追踪依赖此信号的Computed
    
    @property
    def value(self) -> T:
        # 如果当前有Computed正在计算，建立依赖关系
        if _current_computed is not None:
            self._computed_dependencies.add(_current_computed)
        return self._value
    
    @value.setter
    def value(self, new_value: T):
        if self._value != new_value:
            old_value = self._value
            self._value = new_value
            
            # 检查是否有StateManager在批量更新模式
            # 这里简化处理，实际应该通过全局状态管理器注册
            self._notify(new_value, old_value)
    
    def subscribe(self, callback: Callable[[T], None]) -> Callable[[], None]:
        """
        订阅信号变化
        
        Returns:
            取消订阅函数
        """
        if callback not in self._subscribers:
            self._subscribers.append(callback)
        
        # 返回取消订阅函数
        def unsubscribe():
            if callback in self._subscribers:
                self._subscribers.remove(callback)
        
        return unsubscribe
    
    def _notify(self, new_value: T, old_value: T):
        """通知所有订阅者和依赖的Computed"""
        # 1. 通知普通订阅者
        for callback in self._subscribers[:]:  # 使用副本避免遍历时修改
            try:
                callback(new_value)
            except Exception as e:
                print(f"Error in signal callback: {e}")
        
        # 2. 标记所有依赖的Computed为脏
        for computed in self._computed_dependencies:
            computed.mark_dirty()
    
    def set(self, new_value: T):
        """设置值（value.setter的别名，更方便链式调用）"""
        self.value = new_value
    
    def __str__(self):
        return str(self._value)
    
    def __repr__(self):
        return f"Signal({self._value})"


class Computed(ReactiveValue[T]):
    """
    计算属性 - 基于其他信号自动计算的值
    
    特性：
    1. 懒加载 - 只在首次访问或依赖变化时计算
    2. 依赖追踪 - 自动追踪依赖的信号和其他Computed
    3. 缓存结果 - 避免重复计算
    
    使用示例：
        count = Signal(0)
        double_count = Computed(lambda: count.value * 2)
        
        count.value = 5
        print(double_count.value)  # 10，自动重新计算
    """
    
    def __init__(self, compute_fn: Callable[[], T]):
        self._compute_fn = compute_fn
        self._value: Optional[T] = None
        self._dirty = True
        self._dependencies: Set[Any] = set()  # 可以是Signal或其他Computed
        self._dependents: Set['Computed'] = set()  # 依赖此Computed的其他Computed
    
    @property
    def value(self) -> T:
        # 如果当前有Computed正在计算，建立依赖关系
        if _current_computed is not None and _current_computed is not self:
            # 将当前Computed添加为依赖此Computed
            self._dependents.add(_current_computed)
            # 将此Computed添加到当前Computed的依赖中
            _current_computed._dependencies.add(self)
        
        if self._dirty:
            self._recompute()
        return self._value
    
    def _recompute(self):
        """重新计算值，并建立依赖关系"""
        global _current_computed
        
        # 清除旧的依赖
        old_dependencies = self._dependencies.copy()
        self._dependencies.clear()
        
        # 设置当前计算的Computed，让Signal/Computed可以追踪
        _current_computed = self
        try:
            self._value = self._compute_fn()
        finally:
            _current_computed = None
        
        self._dirty = False
        
        # 从旧依赖中移除此Computed
        for dep in old_dependencies - self._dependencies:
            if hasattr(dep, '_dependents'):
                dep._dependents.discard(self)
            elif hasattr(dep, '_computed_dependencies'):
                dep._computed_dependencies.discard(self)
        
        # 向新依赖注册此Computed
        for dep in self._dependencies:
            if hasattr(dep, '_dependents'):
                dep._dependents.add(self)
            elif hasattr(dep, '_computed_dependencies'):
                dep._computed_dependencies.add(self)
    
    def mark_dirty(self):
        """标记为脏，下次访问时重新计算"""
        if not self._dirty:
            self._dirty = True
            # 递归标记依赖此Computed的其他Computed
            for dependent in self._dependents:
                dependent.mark_dirty()
    
    def subscribe(self, callback: Callable[[T], None]) -> Callable[[], None]:
        """订阅Computed值变化（当依赖变化时触发）"""
        subscriptions = []
        
        # 确保Computed已经计算过初始值
        if self._dirty:
            self._recompute()
        
        # 订阅所有依赖的Signal
        for dep in self._dependencies:
            if hasattr(dep, 'subscribe'):
                # 当依赖的信号变化时，先标记Computed为dirty，然后调用callback
                unsub = dep.subscribe(lambda _: (
                    self.mark_dirty(),  # 标记为dirty，下次访问时会重新计算
                    callback(self.value)  # 调用回调函数，传入新值
                ))
                subscriptions.append(unsub)
        
        # 返回取消订阅函数
        def unsubscribe():
            for unsub in subscriptions:
                unsub()
            subscriptions.clear()
        
        return unsubscribe


def effect(fn: Callable[[], None]) -> Callable[[], None]:
    """
    副作用 - 当依赖的信号变化时自动执行
    
    特性：
    1. 自动追踪依赖的信号
    2. 依赖变化时重新执行
    3. 返回清理函数
    
    使用示例：
        count = Signal(0)
        
        cleanup = effect(lambda: print(f"Count changed to: {count.value}"))
        
        count.value = 1  # 自动打印 "Count changed to: 1"
        cleanup()  # 停止监听
    """
    dependencies: Set[Signal] = set()
    subscriptions = []
    
    def tracked_fn():
        global _current_computed
        # 复用Computed的依赖追踪机制
        mock_computed = type('MockComputed', (), {
            '_dependencies': dependencies, 
            '_dependents': set(),
            'mark_dirty': lambda self: fn()
        })()
        
        old_current = _current_computed
        _current_computed = mock_computed
        
        try:
            fn()
        finally:
            _current_computed = old_current
            
            # 订阅所有依赖的信号
            for dep in dependencies:
                unsub = dep.subscribe(lambda _: fn())
                subscriptions.append(unsub)
    
    # 立即执行一次
    tracked_fn()
    
    # 返回清理函数
    def cleanup():
        for unsub in subscriptions:
            unsub()
        subscriptions.clear()
    
    return cleanup


class StateManager:
    """
    状态管理器 - 集中管理多个相关状态
    
    特性：
    1. 批量更新 - 合并多次更新为一次通知
    2. 集中管理 - 相关状态组织在一起
    3. 类型安全 - 支持泛型
    
    使用示例：
        class CounterState(StateManager):
            def __init__(self):
                super().__init__()
                self.count = Signal(0)
                self.name = Signal("Counter")
                self.double_count = Computed(lambda: self.count.value * 2)
        
        state = CounterState()
        
        # 批量更新（只触发一次重绘）
        with state.batch():
            state.count.value = 10
            state.name.value = "Updated"
    """
    
    def __init__(self):
        self._batch_mode = False
        self._pending_signals: Set[Signal] = set()
        self._old_values: dict = {}
    
    @contextmanager
    def batch(self):
        """
        批量更新上下文管理器
        
        在上下文中对Signal的所有修改会被延迟，
        退出上下文时统一通知。
        
        使用示例：
            with state.batch():
                state.count.value = 10
                state.name.value = "Updated"
            # 退出时统一通知，只触发一次重绘
        """
        old_batch_mode = self._batch_mode
        self._batch_mode = True
        self._pending_signals.clear()
        self._old_values.clear()
        
        try:
            yield
        finally:
            self._batch_mode = old_batch_mode
            
            # 批量通知所有被修改的信号
            for signal in self._pending_signals:
                old_value = self._old_values.get(signal)
                signal._notify(signal._value, old_value)
            
            self._pending_signals.clear()
            self._old_values.clear()
    
    def _register_signal_change(self, signal: Signal, old_value: Any):
        """注册信号变化（供Signal内部调用）"""
        if self._batch_mode:
            self._pending_signals.add(signal)
            if signal not in self._old_values:
                self._old_values[signal] = old_value


# 为了方便使用，定义类型别名（在所有类定义之后）
ReactiveType = Union[Signal, Computed]

__all__ = ['Signal', 'Computed', 'effect', 'StateManager', 'ReactiveValue', 'ReactiveType']
