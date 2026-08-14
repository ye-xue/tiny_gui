"""
事件循环管理器 - 核心架构组件

负责统一管理所有UI事件的调度和执行，确保：
1. 所有事件在主线程按顺序执行
2. 平台无关的事件处理机制
3. 支持事件优先级、批处理等高级功能
"""

import heapq
from enum import IntEnum
from threading import Lock
from typing import Callable, Dict, Optional

from .logger import logger


class TaskPriority(IntEnum):
    """
    任务优先级枚举（参考 Flutter SchedulerBinding 的优先级设计）

    优先级从高到低：
    - IMMEDIATE: 立即执行，最高优先级，用于紧急任务
    - HIGH: 高优先级，用于用户交互事件（如触摸、点击）
    - NORMAL: 普通优先级，默认优先级，用于一般UI更新
    - LOW: 低优先级，用于后台任务、数据预加载等
    - IDLE: 空闲优先级，最低优先级，仅在系统空闲时执行

    数值越小，优先级越高
    """

    IMMEDIATE = 0  # 立即执行
    HIGH = 1  # 高优先级（对应用户交互/touch）
    NORMAL = 2  # 普通优先级（对应动画/animation）
    LOW = 3  # 低优先级
    IDLE = 4  # 空闲优先级


class PriorityTask:
    """
    带优先级的任务封装

    Attributes:
        priority: 任务优先级
        callback: 要执行的回调函数
        sequence: 序列号，用于同优先级任务的FIFO排序
    """

    def __init__(self, priority: TaskPriority, callback: Callable, sequence: int):
        self.priority = priority
        self.callback = callback
        self.sequence = sequence

    def __lt__(self, other: "PriorityTask") -> bool:
        """比较运算符，用于优先级队列排序"""
        if self.priority != other.priority:
            return self.priority < other.priority
        return self.sequence < other.sequence

    def __eq__(self, other: object) -> bool:
        """相等运算符"""
        if not isinstance(other, PriorityTask):
            return NotImplemented
        return self.priority == other.priority and self.sequence == other.sequence


class EventLoop:
    """
    统一事件循环管理器

    ✅ 核心架构原则：
    - 所有UI事件（平台事件 + 组件事件）都通过这个事件循环处理
    - 保证线程安全和时序一致性
    - 平台无关，可以在不同平台上复用
    """

    def __init__(self):
        # ✅ 优先级任务队列（使用 heapq 实现最小堆）
        self._task_queue: list = []
        self._sequence_counter = 0  # 用于保证同优先级任务的FIFO顺序

        # 事件循环状态
        self._running = False
        self._lock = Lock()

        # 统计信息（用于调试）
        self._processed_count = 0

        # ✅ 平台层提供的消息泵函数
        # 平台层需要实现这个函数，用于等待和分发消息
        self._platform_message_pump: Optional[Callable] = None

        # ✅ 平台层提供的唤醒函数
        # 当有新事件提交时，调用此函数唤醒阻塞的平台消息泵
        self._platform_wake_func: Optional[Callable] = None

        # ✅ 平台层提供的非阻塞排空函数
        # 使用 PeekMessage 批量获取待处理消息，用于 inner loop 批次间快速排空
        # 避免在已知有事件待处理时仍走 wake_func + GetMessageW 的内核切换路径
        self._platform_drain_func: Optional[Callable] = None

    def start(self):
        """启动事件循环"""
        with self._lock:
            self._running = True

    def stop(self):
        """停止事件循环"""
        with self._lock:
            self._running = False

    def is_running(self) -> bool:
        """检查事件循环是否正在运行"""
        with self._lock:
            return self._running

    def post_event(self, callback: Callable, priority: TaskPriority = TaskPriority.NORMAL):
        """
        提交一个事件到事件循环

        Args:
            callback: 要在主线程执行的回调函数
            priority: 任务优先级，默认为 NORMAL

        这是唯一的事件入口点，所有事件都应该通过这个方法提交

        优先级说明：
        - IMMEDIATE: 紧急任务，立即执行
        - HIGH: 用户交互事件（触摸、点击等）
        - NORMAL: 一般UI更新（默认）
        - LOW: 后台任务、数据预加载
        - IDLE: 空闲时执行的任务
        """
        with self._lock:
            task = PriorityTask(priority, callback, self._sequence_counter)
            self._sequence_counter += 1
            heapq.heappush(self._task_queue, task)

        # ✅ 如果有平台唤醒函数，调用它来唤醒阻塞的消息泵
        if self._platform_wake_func:
            try:
                self._platform_wake_func()
            except Exception as e:
                logger.error("[EVENT LOOP] Wake function error: %s", e)

    def process_events(self, max_batch: int = 64):
        """
        处理事件队列中的事件（按优先级顺序）

        应该在主线程的消息循环中定期调用
        高优先级的任务会先于低优先级的任务执行
        同优先级的任务按照FIFO顺序执行

        Args:
            max_batch: 单次处理的最大事件数量，防止长时间阻塞消息泵。
                       超过此数量后剩余事件将在下一次调用中处理。
                       默认 64，能处理正常负载同时保证 UI 响应性。

        Returns:
            处理的事件数量
        """
        count = 0
        while count < max_batch:
            try:
                with self._lock:
                    if not self._task_queue:
                        break
                    task = heapq.heappop(self._task_queue)

                task.callback()
                count += 1
                self._processed_count += 1
            except Exception as e:
                logger.error("[EVENT LOOP] Error processing event: %s", e)

        return count

    def get_stats(self) -> dict:
        """获取事件循环统计信息"""
        with self._lock:
            queue_size = len(self._task_queue)
            # 统计各优先级的任务数量
            priority_counts: Dict[str, int] = {}
            for task in self._task_queue:
                priority_name = TaskPriority(task.priority).name
                priority_counts[priority_name] = priority_counts.get(priority_name, 0) + 1

            return {
                "queue_size": queue_size,
                "processed_count": self._processed_count,
                "is_running": self._running,
                "priority_distribution": priority_counts,
            }

    def clear(self):
        """清空事件队列"""
        with self._lock:
            self._task_queue.clear()

    def set_platform_message_pump(
        self,
        pump_func: Callable,
        wake_func: Optional[Callable] = None,
        drain_func: Optional[Callable] = None,
    ):
        """
        设置平台层的消息泵函数和唤醒函数

        Args:
            pump_func: 平台消息泵函数，签名应为 () -> bool
                      返回 True 表示继续运行，False 表示退出
            wake_func: 可选的唤醒函数，用于唤醒阻塞的消息泵
                      当有新事件提交时会被调用
            drain_func: 可选的非阻塞排空函数，签名 () -> bool
                       使用 PeekMessage 批量获取待处理消息，返回是否处理了消息
                       用于 run() inner loop 批次间快速排空，避免 wake+GetMessageW 开销

        这个函数由平台层提供，负责：
        1. 等待平台消息（可以阻塞）
        2. 将消息转换为事件并提交到 event_loop
        3. 处理特殊消息（如 WM_PAINT、WM_DESTROY）
        4. 返回是否应该继续运行

        wake_func 的作用：
        - 当定时器或其他组件事件提交时，唤醒阻塞的 GetMessageW
        - 这样可以在不修改核心层的情况下实现高效的唤醒机制

        drain_func 的作用：
        - 在 run() inner loop 处理 UI 回发批次之间，非阻塞排空平台消息
        - 替代旧方案中 wake_func + message_pump 的两次内核切换路径

        消息泵调用时机（状态图）：

            run() 主循环
              │
              ▼
            ┌──────────────────────────────────────────┐
            │ 1. pump_func()  ← 阻塞（GetMessageW 风格） │
            │    返回 False → 退出主循环                  │
            └─────────────────┬────────────────────────┘
                              ▼
            ┌──────────────────────────────────────────┐
            │ 2. process_events() ← 执行 UI 回发队列      │
            └─────────────────┬────────────────────────┘
                              ▼
                     队列仍有 pending？
                    ╱                     ╲
                  是                       否
                  ▼                         ▼
            ┌───────────────┐         回到 1. pump_func()
            │ 3. drain_func │         （阻塞等待下一条消息）
            │   () ← 非阻塞  │
            │   (PeekMessage)│
            └───────┬───────┘
                    ▼
            回到 2. process_events()

            无 drain_func 时，回退路径：wake_func() + pump_func()
            （两次内核切换，效率较低，仅在平台未提供 drain_func 时使用）

        说明：
        - pump_func 在主循环每轮调用一次；inner loop 回退路径会再调一次
        - drain_func 仅在 inner loop 批次间调用，每批至多一次
        - wake_func 仅在无 drain_func 的回退路径调用，用于打断 pump_func 的阻塞
        """
        self._platform_message_pump = pump_func
        self._platform_wake_func = wake_func
        self._platform_drain_func = drain_func

    def run(self):
        """
        运行主事件循环

        ✅ 这是框架的主入口点，会一直运行直到收到退出信号。
        平台层需要提供 message_pump 函数来处理平台消息。

        架构设计：
        - 主循环在核心层，控制整体节奏
        - 平台层的消息泵可以阻塞，不会影响定时器回调
        - 每次平台消息处理后，都会执行 process_events()

        执行顺序：
        1. 调用平台消息泵（处理平台消息 + 提交事件到队列）
        2. 执行 process_events()（处理所有待处理的UI回调）

        这样确保：平台消息优先处理，UI回调在下一轮执行
        """
        if not self._platform_message_pump:
            raise RuntimeError("Platform message pump not set. Call set_platform_message_pump() first.")

        with self._lock:
            self._running = True

        try:
            while self._running:
                # 第1步：调用平台层的消息泵
                # 平台消息会被转换为事件并提交到队列
                should_continue = self._platform_message_pump()
                if not should_continue:
                    break

                # 第2步：分批处理UI回调，防止长时间阻塞消息泵
                while True:
                    self.process_events()
                    # 如果还有待处理事件，排空平台消息后继续下一批
                    # 这样既能快速处理大量事件，又不会因为阻塞 GetMessageW 而卡顿
                    with self._lock:
                        has_pending = bool(self._task_queue)
                    if not has_pending:
                        break
                    # ✅ 优先使用非阻塞 drain_func（PeekMessage）排空平台消息
                    # 避免 wake_func + GetMessageW 的两次内核切换开销
                    if self._platform_drain_func:
                        try:
                            self._platform_drain_func()
                        except Exception as e:
                            logger.error("[EVENT LOOP] Drain function error: %s", e)
                    else:
                        # 回退路径：旧方案 wake_func + message_pump
                        if self._platform_wake_func:
                            self._platform_wake_func()
                        self._platform_message_pump()
        finally:
            with self._lock:
                self._running = False
