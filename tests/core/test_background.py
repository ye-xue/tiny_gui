"""测试 run_in_background 和 BackgroundTask"""

import time
import threading
from tiny_gui.core import EventLoop, TaskPriority
from tiny_gui.core.background import run_in_background, BackgroundTask


def test_basic_success():
    """基本成功场景：后台执行，结果回主线程"""
    loop = EventLoop()
    results = []

    task = run_in_background(
        fn=lambda: 42,
        on_complete=lambda r: results.append(r),
        event_loop=loop,
    )

    time.sleep(0.1)

    assert task.state == BackgroundTask.COMPLETED
    assert task.result == 42

    loop.process_events()
    assert results == [42]


def test_error_handling():
    """错误处理：后台函数抛异常，on_error 在主线程执行"""
    loop = EventLoop()
    errors = []

    def bad_fn():
        raise ValueError("something went wrong")

    task = run_in_background(
        fn=bad_fn,
        on_error=lambda e: errors.append(str(e)),
        event_loop=loop,
    )

    time.sleep(0.1)

    assert task.state == BackgroundTask.FAILED
    assert isinstance(task.error, ValueError)

    loop.process_events()
    assert errors == ["something went wrong"]


def test_cancel_task():
    """取消任务：cancel 后 on_complete 不被调用"""
    loop = EventLoop()
    results = []

    def slow_fn():
        time.sleep(2)
        return "should not reach"

    task = run_in_background(
        fn=slow_fn,
        on_complete=lambda r: results.append(r),
        event_loop=loop,
    )

    time.sleep(0.05)
    assert task.state == BackgroundTask.RUNNING

    task.cancel()
    time.sleep(2.5)

    assert task.is_cancelled()
    assert task.state == BackgroundTask.CANCELLED

    loop.process_events()
    assert results == []


def test_cooperative_cancel():
    """协作式取消：后台函数检查 is_cancelled() 主动退出"""
    loop = EventLoop()
    results = []

    def cooperative_fn(task):
        for i in range(100):
            if task.is_cancelled():
                return None
            time.sleep(0.05)
        return "done"

    task = run_in_background(
        fn=lambda t: cooperative_fn(t),
        on_complete=lambda r: results.append(r),
        event_loop=loop,
        pass_task=True,
    )

    time.sleep(0.15)
    task.cancel()
    time.sleep(0.2)

    assert task.state == BackgroundTask.CANCELLED

    loop.process_events()
    assert results == []


def test_pass_task():
    """pass_task=True：后台函数接收 BackgroundTask 参数"""
    loop = EventLoop()
    results = []

    def fn_with_task(task):
        assert isinstance(task, BackgroundTask)
        assert not task.is_cancelled()
        return "ok"

    task = run_in_background(
        fn=fn_with_task,
        on_complete=lambda r: results.append(r),
        event_loop=loop,
        pass_task=True,
    )

    time.sleep(0.1)

    assert task.state == BackgroundTask.COMPLETED
    loop.process_events()
    assert results == ["ok"]


def test_no_callbacks():
    """无回调：fn 执行完毕，不报错"""
    task = run_in_background(fn=lambda: "hello")

    time.sleep(0.1)

    assert task.state == BackgroundTask.COMPLETED
    assert task.result == "hello"


def test_no_on_error():
    """无 on_error：异常被记录但不崩溃"""
    def bad_fn():
        raise RuntimeError("boom")

    task = run_in_background(fn=bad_fn)

    time.sleep(0.1)

    assert task.state == BackgroundTask.FAILED
    assert isinstance(task.error, RuntimeError)


def test_result_access_before_complete():
    """未完成时访问 result 应抛异常"""
    task = run_in_background(fn=lambda: time.sleep(5))

    try:
        _ = task.result
        assert False, "Should have raised RuntimeError"
    except RuntimeError as e:
        assert "not COMPLETED" in str(e)

    task.cancel()


def test_is_done():
    """is_done 属性：完成后为 True"""
    task = run_in_background(fn=lambda: 1)
    time.sleep(0.1)
    assert task.is_done is True
    assert task.state == BackgroundTask.COMPLETED

    task2 = run_in_background(fn=lambda: 1 / 0)
    time.sleep(0.1)
    assert task2.is_done is True
    assert task2.state == BackgroundTask.FAILED


def test_priority():
    """优先级：回调通过 event_loop 的优先级投递"""
    loop = EventLoop()
    order = []

    run_in_background(
        fn=lambda: "low",
        on_complete=lambda r: order.append("low"),
        event_loop=loop,
        priority=TaskPriority.LOW,
    )
    run_in_background(
        fn=lambda: "high",
        on_complete=lambda r: order.append("high"),
        event_loop=loop,
        priority=TaskPriority.HIGH,
    )

    time.sleep(0.2)
    loop.process_events()

    assert order == ["high", "low"]


def test_custom_event_loop():
    """自定义事件循环：多窗口场景"""
    loop_a = EventLoop()
    loop_b = EventLoop()
    results_a = []
    results_b = []

    run_in_background(
        fn=lambda: "A",
        on_complete=lambda r: results_a.append(r),
        event_loop=loop_a,
    )
    run_in_background(
        fn=lambda: "B",
        on_complete=lambda r: results_b.append(r),
        event_loop=loop_b,
    )

    time.sleep(0.1)

    loop_a.process_events()
    assert results_a == ["A"]
    assert results_b == []

    loop_b.process_events()
    assert results_b == ["B"]


def test_daemon_thread():
    """守护线程：默认为 daemon=True"""
    task = run_in_background(fn=lambda: time.sleep(10))
    assert task._thread.daemon is True
    task.cancel()

    task2 = run_in_background(fn=lambda: time.sleep(10), daemon=False)
    assert task2._thread.daemon is False
    task2.cancel()
