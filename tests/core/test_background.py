"""
测试 run_in_background 和 BackgroundTask
"""

import time
import threading
from tiny_gui.core import EventLoop, TaskPriority
from tiny_gui.core.background import run_in_background, BackgroundTask


def test_basic_success():
    """基本成功场景：后台执行，结果回主线程"""
    print("\n=== 测试1: 基本成功场景 ===")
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
    assert results == [42], f"Expected [42], got {results}"
    print("[PASS] 基本成功场景")


def test_error_handling():
    """错误处理：后台函数抛异常，on_error 在主线程执行"""
    print("\n=== 测试2: 错误处理 ===")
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
    assert errors == ["something went wrong"], f"Expected error message, got {errors}"
    print("[PASS] 错误处理")


def test_cancel_task():
    """取消任务：cancel 后 on_complete 不被调用"""
    print("\n=== 测试3: 取消任务 ===")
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
    assert results == [], f"on_complete should not be called, got {results}"
    print("[PASS] 取消任务")


def test_cooperative_cancel():
    """协作式取消：后台函数检查 is_cancelled() 主动退出"""
    print("\n=== 测试4: 协作式取消 ===")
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
    print("[PASS] 协作式取消")


def test_pass_task():
    """pass_task=True：后台函数接收 BackgroundTask 参数"""
    print("\n=== 测试5: pass_task 参数 ===")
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
    print("[PASS] pass_task 参数")


def test_no_callbacks():
    """无回调：fn 执行完毕，不报错"""
    print("\n=== 测试6: 无回调 ===")

    task = run_in_background(fn=lambda: "hello")

    time.sleep(0.1)

    assert task.state == BackgroundTask.COMPLETED
    assert task.result == "hello"
    print("[PASS] 无回调")


def test_no_on_error():
    """无 on_error：异常被记录但不崩溃"""
    print("\n=== 测试7: 无 on_error 回调 ===")

    def bad_fn():
        raise RuntimeError("boom")

    task = run_in_background(fn=bad_fn)

    time.sleep(0.1)

    assert task.state == BackgroundTask.FAILED
    assert isinstance(task.error, RuntimeError)
    print("[PASS] 无 on_error 回调")


def test_result_access_before_complete():
    """未完成时访问 result 应抛异常"""
    print("\n=== 测试8: 未完成时访问 result ===")

    task = run_in_background(fn=lambda: time.sleep(5))

    try:
        _ = task.result
        assert False, "Should have raised RuntimeError"
    except RuntimeError as e:
        assert "not COMPLETED" in str(e)

    task.cancel()
    print("[PASS] 未完成时访问 result")


def test_is_done():
    """is_done 属性：完成后为 True"""
    print("\n=== 测试9: is_done 属性 ===")

    task = run_in_background(fn=lambda: 1)
    time.sleep(0.1)
    assert task.is_done is True
    assert task.state == BackgroundTask.COMPLETED

    task2 = run_in_background(fn=lambda: 1 / 0)
    time.sleep(0.1)
    assert task2.is_done is True
    assert task2.state == BackgroundTask.FAILED
    print("[PASS] is_done 属性")


def test_priority():
    """优先级：回调通过 event_loop 的优先级投递"""
    print("\n=== 测试10: 优先级 ===")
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

    assert order == ["high", "low"], f"Expected ['high', 'low'], got {order}"
    print("[PASS] 优先级")


def test_custom_event_loop():
    """自定义事件循环：多窗口场景"""
    print("\n=== 测试11: 自定义事件循环 ===")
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
    print("[PASS] 自定义事件循环")


def test_daemon_thread():
    """守护线程：默认为 daemon=True"""
    print("\n=== 测试12: 守护线程 ===")

    task = run_in_background(fn=lambda: time.sleep(10))
    assert task._thread.daemon is True
    task.cancel()

    task2 = run_in_background(fn=lambda: time.sleep(10), daemon=False)
    assert task2._thread.daemon is False
    task2.cancel()
    print("[PASS] 守护线程")


def main():
    print("=" * 60)
    print("run_in_background 测试")
    print("=" * 60)

    tests = [
        test_basic_success,
        test_error_handling,
        test_cancel_task,
        test_cooperative_cancel,
        test_pass_task,
        test_no_callbacks,
        test_no_on_error,
        test_result_access_before_complete,
        test_is_done,
        test_priority,
        test_custom_event_loop,
        test_daemon_thread,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"[FAIL] {test.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"[ERROR] {test.__name__}: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print()
    print("=" * 60)
    if failed == 0:
        print(f"ALL {passed} TESTS PASSED")
    else:
        print(f"PASSED {passed}, FAILED {failed}")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
