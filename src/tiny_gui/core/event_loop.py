"""
事件循环管理器 - 核心架构组件

负责统一管理所有UI事件的调度和执行，确保：
1. 所有事件在主线程按顺序执行
2. 平台无关的事件处理机制
3. 支持事件优先级、批处理等高级功能
"""

import queue
from typing import Callable, Optional
from threading import Lock


class EventLoop:
    """
    统一事件循环管理器
    
    ✅ 核心架构原则：
    - 所有UI事件（平台事件 + 组件事件）都通过这个事件循环处理
    - 保证线程安全和时序一致性
    - 平台无关，可以在不同平台上复用
    """
    
    def __init__(self):
        # UI回调队列
        self._callback_queue = queue.Queue()
        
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
    
    def post_event(self, callback: Callable):
        """
        提交一个事件到事件循环
        
        Args:
            callback: 要在主线程执行的回调函数
        
        这是唯一的事件入口点，所有事件都应该通过这个方法提交
        """
        self._callback_queue.put(callback)
        
        # ✅ 如果有平台唤醒函数，调用它来唤醒阻塞的消息泵
        if self._platform_wake_func:
            try:
                self._platform_wake_func()
            except Exception as e:
                print(f"[EVENT LOOP] Wake function error: {e}")
    
    def process_events(self):
        """
        处理事件队列中的所有事件
        
        应该在主线程的消息循环中定期调用
        
        Returns:
            处理的事件数量
        """
        count = 0
        while not self._callback_queue.empty():
            try:
                callback = self._callback_queue.get_nowait()
                callback()
                count += 1
                self._processed_count += 1
            except queue.Empty:
                break
            except Exception as e:
                print(f"[EVENT LOOP] Error processing event: {e}")
                import traceback
                traceback.print_exc()
        
        return count
    
    def get_stats(self) -> dict:
        """获取事件循环统计信息"""
        return {
            'queue_size': self._callback_queue.qsize(),
            'processed_count': self._processed_count,
            'is_running': self._running
        }
    
    def clear(self):
        """清空事件队列"""
        while not self._callback_queue.empty():
            try:
                self._callback_queue.get_nowait()
            except queue.Empty:
                break
    
    def set_platform_message_pump(self, pump_func: Callable, wake_func: Optional[Callable] = None):
        """
        设置平台层的消息泵函数和唤醒函数
        
        Args:
            pump_func: 平台消息泵函数，签名应为 () -> bool
                      返回 True 表示继续运行，False 表示退出
            wake_func: 可选的唤醒函数，用于唤醒阻塞的消息泵
                      当有新事件提交时会被调用
        
        这个函数由平台层提供，负责：
        1. 等待平台消息（可以阻塞）
        2. 将消息转换为事件并提交到 event_loop
        3. 处理特殊消息（如 WM_PAINT、WM_DESTROY）
        4. 返回是否应该继续运行
        
        wake_func 的作用：
        - 当定时器或其他组件事件提交时，唤醒阻塞的 GetMessageW
        - 这样可以在不修改核心层的情况下实现高效的唤醒机制
        """
        self._platform_message_pump = pump_func
        self._platform_wake_func = wake_func
    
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
            raise RuntimeError(
                "Platform message pump not set. "
                "Call set_platform_message_pump() first."
            )
        
        with self._lock:
            self._running = True
        
        try:
            while self._running:
                # 第1步：调用平台层的消息泵
                # 平台消息会被转换为事件并提交到队列
                should_continue = self._platform_message_pump()
                if not should_continue:
                    break
                
                # 第2步：处理所有待处理的UI回调（定时器、响应式等）
                count = self.process_events()
        finally:
            with self._lock:
                self._running = False


# 全局事件循环实例
event_loop = EventLoop()
