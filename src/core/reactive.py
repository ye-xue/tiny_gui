"""
响应式数据系统
当值改变时，自动通知所有订阅者进行更新
"""

from typing import Any, Callable, List


class ReactiveValue:
    """响应式值包装器"""
    
    def __init__(self, initial_value: Any = None):
        self._value = initial_value
        self._subscribers: List[Callable] = []
    
    @property
    def value(self) -> Any:
        return self._value
    
    @value.setter
    def value(self, new_value: Any):
        if self._value != new_value:
            self._value = new_value
            self._notify()
    
    def subscribe(self, callback: Callable):
        """订阅值变化"""
        if callback not in self._subscribers:
            self._subscribers.append(callback)
    
    def unsubscribe(self, callback: Callable):
        """取消订阅"""
        if callback in self._subscribers:
            self._subscribers.remove(callback)
    
    def _notify(self):
        """通知所有订阅者"""
        for callback in self._subscribers:
            try:
                callback(self._value)
            except Exception as e:
                print(f"Error in reactive callback: {e}")
    
    def __str__(self):
        return str(self._value)
    
    def __repr__(self):
        return f"ReactiveValue({self._value})"
