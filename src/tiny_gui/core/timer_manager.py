"""
定时器管理器 - 跨平台实现

使用Python的threading.Timer实现，不依赖平台API。
符合平台无关性原则，组件可以通过统一的接口使用定时器。

支持主线程调度：通过set_scheduler()设置调度器，确保UI更新在主线程执行。
支持优先级：如果调度器支持优先级参数，可以指定定时器回调的优先级。
"""

import threading
import time
from typing import Dict, Callable, Optional
from weakref import WeakValueDictionary


class TimerManager:
    """
    定时器管理器
    
    提供跨平台的定时器功能，基于threading.Timer实现。
    支持定时器的创建、取消和管理。
    
    使用示例：
        from tiny_gui.core import timer_manager
        
        # 创建定时器
        timer_id = timer_manager.set_timer(
            callback=my_callback,
            interval_ms=3000
        )
        
        # 取消定时器
        timer_manager.kill_timer(timer_id)
    """
    
    def __init__(self):
        self._timers: Dict[int, threading.Timer] = {}
        self._timer_id_counter = 0
        self._lock = threading.Lock()
        self._scheduler: Optional[Callable[[Callable], None]] = None  # 主线程调度器
        self._scheduler_with_priority: Optional[Callable] = None  # 支持优先级的调度器
    
    def set_timer(self, callback: Callable, interval_ms: int, priority=None) -> int:
        """
        设置定时器
        
        Args:
            callback: 定时器触发时的回调函数
            interval_ms: 间隔时间（毫秒）
            priority: 可选的优先级，如果调度器支持优先级则使用
            
        Returns:
            定时器ID
        """
        with self._lock:
            self._timer_id_counter += 1
            timer_id = self._timer_id_counter
        
        # 转换毫秒到秒
        interval_sec = interval_ms / 1000.0
        
        # 创建定时器线程
        timer = threading.Timer(interval_sec, self._on_timer_expired, args=[timer_id, callback, priority])
        timer.daemon = True  # 设置为守护线程，主程序退出时自动结束
        timer.start()
        
        # 保存定时器引用
        with self._lock:
            self._timers[timer_id] = timer
        
        return timer_id
    
    def set_scheduler(self, scheduler: Callable[[Callable], None]):
        """
        设置主线程调度器
        
        用于将定时器回调调度到主线程执行，避免线程安全问题。
        
        Args:
            scheduler: 调度函数，接收一个callback并在主线程执行它
            
        示例：
            # 使用queue.Queue实现
            import queue
            ui_queue = queue.Queue()
            
            def scheduler(callback):
                ui_queue.put(callback)
            
            timer_manager.set_scheduler(scheduler)
            
            # 在主线程的消息循环中定期处理队列
            while True:
                try:
                    callback = ui_queue.get_nowait()
                    callback()
                except queue.Empty:
                    break
        """
        self._scheduler = scheduler
        # 检查调度器是否支持优先级参数（如 event_loop.post_event）
        import inspect
        sig = inspect.signature(scheduler)
        if 'priority' in sig.parameters:
            self._scheduler_with_priority = scheduler
    
    def clear_scheduler(self):
        """清除主线程调度器"""
        self._scheduler = None
    
    def kill_timer(self, timer_id: int):
        """
        取消定时器
        
        Args:
            timer_id: 定时器ID
        """
        with self._lock:
            if timer_id in self._timers:
                timer = self._timers[timer_id]
                timer.cancel()  # 取消定时器
                del self._timers[timer_id]
    
    def _on_timer_expired(self, timer_id: int, callback: Callable, priority=None):
        """
        定时器到期回调
        
        Args:
            timer_id: 定时器ID
            callback: 用户回调函数
            priority: 可选的优先级
        """
        # 从字典中移除已触发的定时器
        with self._lock:
            if timer_id in self._timers:
                del self._timers[timer_id]
        
        # 如果设置了调度器，将回调调度到主线程执行
        if self._scheduler_with_priority and priority is not None:
            # 使用支持优先级的调度器
            try:
                self._scheduler_with_priority(callback, priority=priority)
            except Exception as e:
                print(f"Timer scheduler error (timer_id={timer_id}): {e}")
                import traceback
                traceback.print_exc()
        elif self._scheduler:
            # 使用普通调度器
            try:
                self._scheduler(callback)
            except Exception as e:
                print(f"Timer scheduler error (timer_id={timer_id}): {e}")
                import traceback
                traceback.print_exc()
        else:
            # 否则直接执行（可能在后台线程）
            try:
                callback()
            except Exception as e:
                print(f"Timer callback error (timer_id={timer_id}): {e}")
                import traceback
                traceback.print_exc()
    
    def clear_all_timers(self):
        """清除所有定时器"""
        with self._lock:
            for timer in self._timers.values():
                timer.cancel()
            self._timers.clear()
    
    def get_active_timer_count(self) -> int:
        """获取活动定时器数量"""
        with self._lock:
            return len(self._timers)
    
    def set_interval(self, callback: Callable, interval_ms: int, priority=None) -> int:
        """
        ✅ 设置重复定时器（每隔一段时间执行一次）
        
        Args:
            callback: 定时器触发时的回调函数
            interval_ms: 间隔时间（毫秒）
            priority: 可选的优先级，如果调度器支持优先级则使用
            
        Returns:
            定时器ID
            
        Example:
            # 每秒执行一次
            timer_id = timer_manager.set_interval(lambda: print("tick"), 1000)
            
            # 停止定时器
            timer_manager.kill_timer(timer_id)
        """
        timer_id_holder = [None]
        
        def wrapper():
            try:
                callback()
            except Exception as e:
                print(f"Interval callback error: {e}")
                import traceback
                traceback.print_exc()
            
            # 重新设置定时器（实现重复执行）
            if timer_id_holder[0] is not None:
                new_timer_id = self.set_timer(wrapper, interval_ms, priority)
                timer_id_holder[0] = new_timer_id
        
        # 创建第一个定时器
        timer_id = self.set_timer(wrapper, interval_ms, priority)
        timer_id_holder[0] = timer_id
        
        return timer_id


# 全局单例
timer_manager = TimerManager()
