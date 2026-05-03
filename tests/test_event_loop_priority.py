"""
测试事件循环的优先级功能
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.core.event_loop import EventLoop, TaskPriority


def test_priority_ordering():
    """测试任务按优先级顺序执行"""
    print("\n=== 测试优先级排序 ===")
    
    loop = EventLoop()
    execution_order = []
    
    # 提交不同优先级的任务
    loop.post_event(lambda: execution_order.append("LOW"), TaskPriority.LOW)
    loop.post_event(lambda: execution_order.append("IMMEDIATE"), TaskPriority.IMMEDIATE)
    loop.post_event(lambda: execution_order.append("NORMAL"), TaskPriority.NORMAL)
    loop.post_event(lambda: execution_order.append("HIGH"), TaskPriority.HIGH)
    loop.post_event(lambda: execution_order.append("IDLE"), TaskPriority.IDLE)
    
    # 处理所有事件
    count = loop.process_events()
    
    print(f"处理了 {count} 个事件")
    print(f"执行顺序: {execution_order}")
    
    # 验证执行顺序应该是：IMMEDIATE -> HIGH -> NORMAL -> LOW -> IDLE
    expected_order = ["IMMEDIATE", "HIGH", "NORMAL", "LOW", "IDLE"]
    assert execution_order == expected_order, f"期望 {expected_order}, 实际 {execution_order}"
    print("✓ 优先级排序测试通过")


def test_fifo_within_same_priority():
    """测试同优先级任务按FIFO顺序执行"""
    print("\n=== 测试同优先级FIFO顺序 ===")
    
    loop = EventLoop()
    execution_order = []
    
    # 提交相同优先级的任务
    loop.post_event(lambda: execution_order.append(1), TaskPriority.NORMAL)
    loop.post_event(lambda: execution_order.append(2), TaskPriority.NORMAL)
    loop.post_event(lambda: execution_order.append(3), TaskPriority.NORMAL)
    loop.post_event(lambda: execution_order.append(4), TaskPriority.NORMAL)
    
    # 处理所有事件
    count = loop.process_events()
    
    print(f"处理了 {count} 个事件")
    print(f"执行顺序: {execution_order}")
    
    # 验证执行顺序应该是：1 -> 2 -> 3 -> 4
    expected_order = [1, 2, 3, 4]
    assert execution_order == expected_order, f"期望 {expected_order}, 实际 {execution_order}"
    print("✓ 同优先级FIFO测试通过")


def test_mixed_priority_and_fifo():
    """测试混合优先级和FIFO顺序"""
    print("\n=== 测试混合优先级和FIFO ===")
    
    loop = EventLoop()
    execution_order = []
    
    # 提交混合优先级的任务
    loop.post_event(lambda: execution_order.append("N1"), TaskPriority.NORMAL)
    loop.post_event(lambda: execution_order.append("H1"), TaskPriority.HIGH)
    loop.post_event(lambda: execution_order.append("N2"), TaskPriority.NORMAL)
    loop.post_event(lambda: execution_order.append("H2"), TaskPriority.HIGH)
    loop.post_event(lambda: execution_order.append("I1"), TaskPriority.IMMEDIATE)
    
    # 处理所有事件
    count = loop.process_events()
    
    print(f"处理了 {count} 个事件")
    print(f"执行顺序: {execution_order}")
    
    # 验证执行顺序：IMMEDIATE先执行，然后HIGH（按FIFO），最后NORMAL（按FIFO）
    expected_order = ["I1", "H1", "H2", "N1", "N2"]
    assert execution_order == expected_order, f"期望 {expected_order}, 实际 {execution_order}"
    print("✓ 混合优先级和FIFO测试通过")


def test_default_priority():
    """测试默认优先级为NORMAL"""
    print("\n=== 测试默认优先级 ===")
    
    loop = EventLoop()
    execution_order = []
    
    # 不指定优先级，应该使用默认的NORMAL
    loop.post_event(lambda: execution_order.append("default"))
    loop.post_event(lambda: execution_order.append("high"), TaskPriority.HIGH)
    loop.post_event(lambda: execution_order.append("low"), TaskPriority.LOW)
    
    # 处理所有事件
    count = loop.process_events()
    
    print(f"处理了 {count} 个事件")
    print(f"执行顺序: {execution_order}")
    
    # HIGH应该先执行，然后是default(NORMAL)，最后是LOW
    expected_order = ["high", "default", "low"]
    assert execution_order == expected_order, f"期望 {expected_order}, 实际 {execution_order}"
    print("✓ 默认优先级测试通过")


def test_priority_enum_values():
    """测试优先级枚举值"""
    print("\n=== 测试优先级枚举值 ===")
    
    # 验证优先级值（数值越小，优先级越高）
    assert TaskPriority.IMMEDIATE == 0
    assert TaskPriority.HIGH == 1
    assert TaskPriority.NORMAL == 2
    assert TaskPriority.LOW == 3
    assert TaskPriority.IDLE == 4
    
    # 验证比较关系
    assert TaskPriority.IMMEDIATE < TaskPriority.HIGH
    assert TaskPriority.HIGH < TaskPriority.NORMAL
    assert TaskPriority.NORMAL < TaskPriority.LOW
    assert TaskPriority.LOW < TaskPriority.IDLE
    
    print("✓ 优先级枚举值测试通过")


def test_get_stats_with_priority():
    """测试统计信息包含优先级分布"""
    print("\n=== 测试统计信息 ===")
    
    loop = EventLoop()
    
    # 提交不同优先级的任务
    loop.post_event(lambda: None, TaskPriority.HIGH)
    loop.post_event(lambda: None, TaskPriority.HIGH)
    loop.post_event(lambda: None, TaskPriority.NORMAL)
    loop.post_event(lambda: None, TaskPriority.NORMAL)
    loop.post_event(lambda: None, TaskPriority.NORMAL)
    loop.post_event(lambda: None, TaskPriority.LOW)
    
    stats = loop.get_stats()
    
    print(f"队列大小: {stats['queue_size']}")
    print(f"优先级分布: {stats['priority_distribution']}")
    
    assert stats['queue_size'] == 6
    assert stats['priority_distribution']['HIGH'] == 2
    assert stats['priority_distribution']['NORMAL'] == 3
    assert stats['priority_distribution']['LOW'] == 1
    
    print("✓ 统计信息测试通过")


if __name__ == "__main__":
    test_priority_enum_values()
    test_priority_ordering()
    test_fifo_within_same_priority()
    test_mixed_priority_and_fifo()
    test_default_priority()
    test_get_stats_with_priority()
    
    print("\n" + "="*50)
    print("✅ 所有优先级测试通过！")
    print("="*50)
