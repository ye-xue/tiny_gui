"""测试定时器管理器的优先级功能"""

import time
from tiny_gui.core import TimerManager, EventLoop, TaskPriority


def test_timer_with_priority():
    """测试定时器支持优先级参数"""
    loop = EventLoop()
    timer_mgr = TimerManager()
    timer_mgr.set_scheduler(loop.post_event)

    execution_order = []

    timer_mgr.set_timer(
        lambda: execution_order.append("LOW"),
        interval_ms=10,
        priority=TaskPriority.LOW
    )
    timer_mgr.set_timer(
        lambda: execution_order.append("IMMEDIATE"),
        interval_ms=10,
        priority=TaskPriority.IMMEDIATE
    )
    timer_mgr.set_timer(
        lambda: execution_order.append("NORMAL"),
        interval_ms=10,
        priority=TaskPriority.NORMAL
    )
    timer_mgr.set_timer(
        lambda: execution_order.append("HIGH"),
        interval_ms=10,
        priority=TaskPriority.HIGH
    )

    time.sleep(0.1)
    count = loop.process_events()

    expected_order = ["IMMEDIATE", "HIGH", "NORMAL", "LOW"]
    assert execution_order == expected_order, f"期望 {expected_order}, 实际 {execution_order}"


def test_interval_with_priority():
    """测试重复定时器支持优先级"""
    loop = EventLoop()
    timer_mgr = TimerManager()
    timer_mgr.set_scheduler(loop.post_event)

    execution_count = [0]

    timer_id = timer_mgr.set_interval(
        lambda: execution_count.__setitem__(0, execution_count[0] + 1),
        interval_ms=20,
        priority=TaskPriority.HIGH
    )

    for i in range(5):
        time.sleep(0.05)
        count = loop.process_events()
        if execution_count[0] >= 3:
            break

    assert execution_count[0] >= 3, f"期望至少触发3次，实际触发{execution_count[0]}次"

    timer_mgr.kill_timer(timer_id)


def test_timer_without_priority():
    """测试定时器不使用优先级时正常工作"""
    loop = EventLoop()
    timer_mgr = TimerManager()
    timer_mgr.set_scheduler(loop.post_event)

    executed = [False]

    timer_mgr.set_timer(
        lambda: executed.__setitem__(0, True),
        interval_ms=10
    )

    time.sleep(0.05)
    count = loop.process_events()

    assert executed[0], "定时器应该被执行"
