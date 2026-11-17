"""
定时器管理器 - 跨平台实现

使用Python的threading.Timer实现，不依赖平台API。
符合平台无关性原则，组件可以通过统一的接口使用定时器。

支持主线程调度：通过set_scheduler()设置调度器，确保UI更新在主线程执行。
支持优先级：如果调度器支持优先级参数，可以指定定时器回调的优先级。
"""

import math
import threading
import time
from typing import Callable, Dict, List, Optional

from .logger import logger


class TimerManager:
    """
    定时器管理器

    提供跨平台的定时器功能，基于threading.Timer实现。
    支持定时器的创建、取消和管理。

    使用示例：
        # 通常通过 window.timer_manager 使用（Window 已实例化并配置好调度器）。
        # 独立使用时需自行实例化并 set_scheduler() 将回调投递到主线程事件循环，
        # 否则回调会在 threading.Timer 后台线程直接执行，访问 UI 不安全。
        from tiny_gui.core import TimerManager

        timer_manager = TimerManager()
        timer_manager.set_scheduler(event_loop.post_event)

        timer_id = timer_manager.set_timer(
            callback=my_callback,
            interval_ms=3000
        )

        timer_manager.kill_timer(timer_id)
    """

    def __init__(self):
        self._timers: Dict[int, threading.Timer] = {}
        self._deadlines: Dict[int, float] = {}
        self._interval_holders: Dict[int, list] = {}  # initial_timer_id -> timer_id_holder
        self._timer_id_counter = 0
        self._lock = threading.Lock()
        self._scheduler: Optional[Callable[..., None]] = None  # 主线程调度器
        self._scheduler_accepts_priority = False  # 调度器是否支持 priority 关键字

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

        # 先注册再启动，避免零毫秒定时器到期清理后又被插入。
        with self._lock:
            self._timers[timer_id] = timer
            self._deadlines[timer_id] = time.monotonic() + interval_sec

        timer.start()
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

        self._scheduler_accepts_priority = "priority" in inspect.signature(scheduler).parameters

    def clear_scheduler(self):
        """清除主线程调度器（同时复位优先级能力，避免旧能力残留）"""
        self._scheduler = None
        self._scheduler_accepts_priority = False

    def kill_timer(self, timer_id: int):
        """
        取消定时器

        如果 timer_id 对应的是一个间隔定时器（通过 set_interval 创建），
        则会取消当前正在运行的底层定时器并阻止后续调度。

        Args:
            timer_id: 定时器ID（set_interval 或 set_timer 返回的ID）
        """
        with self._lock:
            # 检查是否为间隔定时器的初始ID
            if timer_id in self._interval_holders:
                holder = self._interval_holders.pop(timer_id)
                current_timer_id = holder[0]
                holder[0] = None  # 阻止 wrapper 调度下一次间隔
                # 取消当前正在运行的底层定时器
                if current_timer_id is not None:
                    self._deadlines.pop(current_timer_id, None)
                    if timer := self._timers.pop(current_timer_id, None):
                        timer.cancel()
            elif timer := self._timers.pop(timer_id, None):
                timer.cancel()
            self._deadlines.pop(timer_id, None)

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
            self._timers.pop(timer_id, None)
            self._deadlines.pop(timer_id, None)

        # 如果设置了调度器，将回调调度到主线程执行
        scheduler = self._scheduler
        if scheduler is not None:
            try:
                if priority is not None and self._scheduler_accepts_priority:
                    scheduler(callback, priority=priority)
                else:
                    scheduler(callback)
            except Exception as e:
                logger.error("Timer scheduler error (timer_id=%s): %s", timer_id, e)
        else:
            # 否则直接执行（可能在后台线程）
            try:
                callback()
            except Exception as e:
                logger.error("Timer callback error (timer_id=%s): %s", timer_id, e)

    def clear_all_timers(self):
        """清除所有定时器（含已排队待执行的 interval wrapper）

        先取消底层线程并清空表，再把每个 interval holder 置空：已在事件循环/
        后台线程中排队的 wrapper 执行时检查 holder[0] 为 None，不再重新
        `set_timer`，避免“清空后定时器复活”。
        """
        with self._lock:
            for timer in self._timers.values():
                timer.cancel()
            self._timers.clear()
            self._deadlines.clear()
            for holder in self._interval_holders.values():
                holder[0] = None
            self._interval_holders.clear()

    def get_remaining_time_ms(self, timer_id: int) -> Optional[int]:
        """查询剩余毫秒（向上取整）；未知或单调时钟已到期返回 None。"""
        with self._lock:
            deadline = self._deadlines.get(timer_id)
            if deadline is None:
                return None
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None
            return math.ceil(remaining * 1000)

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
        timer_id_holder: List[Optional[int]] = [None]

        def wrapper():
            # holder 被 kill_timer / clear_all_timers 置空 ⇒ 整个间隔链已取消；
            # 已排队的 wrapper 直接返回，既不执行回调也不重新排期。
            if timer_id_holder[0] is None:
                return

            try:
                callback()
            except Exception as e:
                logger.error("Interval callback error: %s", e)

            # 重新设置定时器（实现重复执行）；回调期间被取消时不再排期
            if timer_id_holder[0] is not None:
                new_timer_id = self.set_timer(wrapper, interval_ms, priority)
                timer_id_holder[0] = new_timer_id

        # 创建第一个定时器
        timer_id = self.set_timer(wrapper, interval_ms, priority)
        timer_id_holder[0] = timer_id

        # 注册间隔定时器映射：通过初始 timer_id 可以找到 holder 并取消整个间隔链
        with self._lock:
            self._interval_holders[timer_id] = timer_id_holder

        return timer_id


# 注意：不再提供模块级全局单例。
# TimerManager 必须由 Window（或显式使用者）实例化并调用 set_scheduler()
# 将回调投递到主线程事件循环。导出全局单例会导致回调在后台线程直接执行
# （set_scheduler 从未被调用），访问 UI 不安全。
