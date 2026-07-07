"""测试 EventLoop 生命周期 & 非优先级功能"""

import threading

from tiny_gui.core.event_loop import (
    EventLoop,
    PriorityTask,
    TaskPriority,
)
from tiny_gui.core.thread_context import (
    _set_active_event_loop,
    _set_active_window,
    get_active_event_loop,
    get_active_window,
)


class TestEventLoopLifecycle:
    def test_default_state(self):
        loop = EventLoop()
        assert loop._running is False
        assert loop._task_queue == []
        assert loop._platform_message_pump is None
        assert loop._platform_wake_func is None
        assert loop._platform_drain_func is None
        assert loop._processed_count == 0

    def test_start_sets_running(self):
        loop = EventLoop()
        loop.start()
        assert loop.is_running() is True

    def test_stop_sets_not_running(self):
        loop = EventLoop()
        loop.start()
        loop.stop()
        assert loop.is_running() is False

    def test_is_running_initial(self):
        loop = EventLoop()
        assert loop.is_running() is False

    def test_clear_removes_all_tasks(self):
        loop = EventLoop()
        loop.post_event(lambda: None)
        loop.post_event(lambda: None)
        assert len(loop._task_queue) == 2
        loop.clear()
        assert len(loop._task_queue) == 0

    def test_process_events_returns_count(self):
        loop = EventLoop()
        loop.post_event(lambda: None)
        count = loop.process_events()
        assert count == 1
        assert loop._processed_count == 1

    def test_process_events_respects_max_batch(self):
        loop = EventLoop()
        for _ in range(10):
            loop.post_event(lambda: None)
        count = loop.process_events(max_batch=3)
        assert count == 3
        remaining = loop.process_events(max_batch=10)
        assert remaining == 7

    def test_process_events_handles_callback_exception(self):
        loop = EventLoop()
        results = []
        loop.post_event(lambda: (_ for _ in ()).throw(RuntimeError("boom")))
        loop.post_event(lambda: results.append("ok"))
        count = loop.process_events()
        assert count == 1
        assert results == ["ok"]

    def test_process_events_empty_queue(self):
        loop = EventLoop()
        count = loop.process_events()
        assert count == 0

    def test_get_stats(self):
        loop = EventLoop()
        loop.post_event(lambda: None)
        loop.process_events()
        stats = loop.get_stats()
        assert stats["processed_count"] == 1
        assert stats["queue_size"] == 0
        assert "is_running" in stats

    def test_get_stats_with_pending(self):
        loop = EventLoop()
        loop.post_event(lambda: None)
        loop.post_event(lambda: None)
        stats = loop.get_stats()
        assert stats["queue_size"] == 2

    def test_platform_message_pump_set(self):
        loop = EventLoop()

        def pump():
            return None

        def wake():
            return None

        loop.set_platform_message_pump(pump, wake)
        assert loop._platform_message_pump is pump
        assert loop._platform_wake_func is wake

    def test_platform_message_pump_set_no_wake(self):
        loop = EventLoop()

        def pump():
            return None

        loop.set_platform_message_pump(pump)
        assert loop._platform_message_pump is pump
        assert loop._platform_wake_func is None
        assert loop._platform_drain_func is None

    def test_platform_message_pump_set_with_drain(self):
        loop = EventLoop()

        def pump():
            return None

        def drain():
            return False

        loop.set_platform_message_pump(pump, drain_func=drain)
        assert loop._platform_message_pump is pump
        assert loop._platform_drain_func is drain

    def test_run_uses_drain_func_between_batches(self):
        """验证 run() inner loop 在批次间调用 drain_func 而非 wake_func + message_pump"""
        loop = EventLoop()
        call_log = []

        pump_calls = [0]

        def pump():
            pump_calls[0] += 1
            call_log.append("pump")
            # 第 3 次 pump 返回 False 退出循环
            return pump_calls[0] < 3

        def wake():  # inner loop 不应调用
            call_log.append("wake")

        def drain():
            call_log.append("drain")
            return False

        # 提交超过 max_batch 的事件，触发 inner loop 多批次
        # 注意：post_event 在 set_platform_message_pump 之前调用，不会触发 wake
        for _ in range(70):
            loop.post_event(lambda: None)

        loop.set_platform_message_pump(pump, wake, drain)
        loop.run()

        # drain 应被调用至少一次（70 个事件，max_batch=64，剩余 6 个触发第二批）
        assert "drain" in call_log
        # wake 不应被调用（post_event 时 wake_func 还未设置，run inner loop 用 drain）
        assert "wake" not in call_log

    def test_post_event_calls_wake_func(self):
        loop = EventLoop()
        called = []

        def wake():
            called.append(True)

        loop.set_platform_message_pump(lambda: None, wake)
        loop.post_event(lambda: None)
        assert len(called) == 1

    def test_post_event_wake_func_exception_handled(self):
        loop = EventLoop()

        def bad_wake():
            raise RuntimeError("wake error")

        loop.set_platform_message_pump(lambda: None, bad_wake)
        loop.post_event(lambda: None)


class TestActiveEventLoop:
    def test_get_active_event_loop_default_none(self):
        assert get_active_event_loop() is None

    def test_set_and_get_active_event_loop(self):
        loop = EventLoop()
        _set_active_event_loop(loop)
        assert get_active_event_loop() is loop
        _set_active_event_loop(None)
        assert get_active_event_loop() is None

    def test_thread_local_isolation(self):
        """验证 threading.local() 的多线程隔离性"""
        loop1 = EventLoop()
        loop2 = EventLoop()
        results = {}

        def set_in_thread(loop, key):
            _set_active_event_loop(loop)
            results[key] = get_active_event_loop()

        t1 = threading.Thread(target=set_in_thread, args=(loop1, "t1"))
        t2 = threading.Thread(target=set_in_thread, args=(loop2, "t2"))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        # 每个线程应该拿到自己设置的 loop
        assert results["t1"] is loop1
        assert results["t2"] is loop2

        # 主线程不受影响
        assert get_active_event_loop() is None

    def test_active_window_thread_local(self):
        """验证 _active_window 的线程局部存储"""

        class FakeWindow:
            pass

        win1 = FakeWindow()
        win2 = FakeWindow()
        results = {}

        def set_in_thread(win, key):
            _set_active_window(win)
            results[key] = get_active_window()

        t1 = threading.Thread(target=set_in_thread, args=(win1, "t1"))
        t2 = threading.Thread(target=set_in_thread, args=(win2, "t2"))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        assert results["t1"] is win1
        assert results["t2"] is win2
        assert get_active_window() is None


class TestPriorityTask:
    def test_priority_ordering(self):
        a = PriorityTask(TaskPriority.HIGH, lambda: None, 10)
        b = PriorityTask(TaskPriority.LOW, lambda: None, 5)
        assert a < b

    def test_sequence_ordering_same_priority(self):
        a = PriorityTask(TaskPriority.NORMAL, lambda: None, 5)
        b = PriorityTask(TaskPriority.NORMAL, lambda: None, 10)
        assert a < b

    def test_equality(self):
        a = PriorityTask(TaskPriority.NORMAL, lambda: None, 5)
        b = PriorityTask(TaskPriority.NORMAL, lambda: None, 5)
        assert a == b

    def test_inequality(self):
        a = PriorityTask(TaskPriority.HIGH, lambda: None, 5)
        b = PriorityTask(TaskPriority.LOW, lambda: None, 5)
        assert a != b

    def test_run_handles_callback_args(self):
        results = []
        loop = EventLoop()
        loop.post_event(lambda: results.append("done"))
        loop.process_events()
        assert results == ["done"]
