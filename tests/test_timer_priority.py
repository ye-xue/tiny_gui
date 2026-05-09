"""
测试定时器管理器的优先级功能
"""

import sys
import os
import time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.core import TimerManager, EventLoop, TaskPriority


def test_timer_with_priority():
    """测试定时器支持优先级参数"""
    print("\n=== 测试定时器优先级 ===")
    
    loop = EventLoop()
    timer_mgr = TimerManager()
    
    # 设置调度器为事件循环的 post_event（支持优先级）
    timer_mgr.set_scheduler(loop.post_event)
    
    execution_order = []
    
    # 创建不同优先级的定时器（使用很短的延迟以便快速测试）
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
    
    # 等待定时器触发
    time.sleep(0.1)
    
    # 处理事件循环中的任务
    count = loop.process_events()
    
    print(f"处理了 {count} 个定时器回调")
    print(f"执行顺序: {execution_order}")
    
    # 验证执行顺序应该是：IMMEDIATE -> HIGH -> NORMAL -> LOW
    expected_order = ["IMMEDIATE", "HIGH", "NORMAL", "LOW"]
    assert execution_order == expected_order, f"期望 {expected_order}, 实际 {execution_order}"
    print("✓ 定时器优先级测试通过")


def test_interval_with_priority():
    """测试重复定时器支持优先级"""
    print("\n=== 测试重复定时器优先级 ===")
    
    loop = EventLoop()
    timer_mgr = TimerManager()
    
    # 设置调度器
    timer_mgr.set_scheduler(loop.post_event)
    
    execution_count = [0]
    
    # 创建一个高优先级的重复定时器
    timer_id = timer_mgr.set_interval(
        lambda: execution_count.__setitem__(0, execution_count[0] + 1),
        interval_ms=20,
        priority=TaskPriority.HIGH
    )
    
    # 多次等待和处理，模拟事件循环的运行
    for i in range(5):
        time.sleep(0.05)
        count = loop.process_events()
        if execution_count[0] >= 3:
            break
    
    print(f"触发了 {execution_count[0]} 次")
    
    # 应该至少触发几次
    assert execution_count[0] >= 3, f"期望至少触发3次，实际触发{execution_count[0]}次"
    
    # 清理定时器
    timer_mgr.kill_timer(timer_id)
    
    print("✓ 重复定时器优先级测试通过")


def test_timer_without_priority():
    """测试定时器不使用优先级时正常工作"""
    print("\n=== 测试定时器无优先级（向后兼容） ===")
    
    loop = EventLoop()
    timer_mgr = TimerManager()
    
    # 设置调度器
    timer_mgr.set_scheduler(loop.post_event)
    
    executed = [False]
    
    # 不指定优先级，应该使用默认行为
    timer_mgr.set_timer(
        lambda: executed.__setitem__(0, True),
        interval_ms=10
    )
    
    # 等待定时器触发
    time.sleep(0.05)
    
    # 处理事件
    count = loop.process_events()
    
    print(f"定时器执行: {executed[0]}")
    print(f"处理了 {count} 个事件")
    
    assert executed[0], "定时器应该被执行"
    print("[OK] 向后兼容性测试通过")


if __name__ == "__main__":
    test_timer_without_priority()
    test_timer_with_priority()
    test_interval_with_priority()
    
    print("\n" + "="*50)
    print("✅ 所有定时器优先级测试通过！")
    print("="*50)
