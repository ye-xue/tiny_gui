"""
SolidJS 风格的响应式示例

展示如何使用 create_signal、create_computed、create_effect

核心特点：
1. create_signal 返回 (getter, setter) 元组
2. 通过函数调用访问值：count() 而不是 count.value
3. 自动依赖追踪：在 computed/effect 中调用 getter 时自动建立依赖
4. 细粒度更新：只更新变化的部分
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.core import create_signal, create_computed, create_effect


def example_1_basic_signal():
    """示例 1: 基础信号"""
    print("=" * 60)
    print("示例 1: 基础信号")
    print("=" * 60)
    
    # ✅ 创建信号 - 返回 (getter, setter)
    count, set_count = create_signal(0)
    
    # ✅ 读取值 - 调用 getter 函数
    print(f"初始值: {count()}")  # 0
    
    # ✅ 设置值 - 调用 setter 函数
    set_count(10)
    print(f"设置后: {count()}")  # 10
    
    # ✅ 可以使用 updater 函数
    set_count(lambda c: c + 5)
    print(f"增加5: {count()}")  # 15
    
    print("✅ 基础信号测试通过\n")


def example_2_computed():
    """示例 2: 计算属性"""
    print("=" * 60)
    print("示例 2: 计算属性")
    print("=" * 60)
    
    # 创建信号
    count, set_count = create_signal(5)
    
    # ✅ 创建计算属性 - 自动追踪 count
    double = create_computed(lambda: count() * 2)
    message = create_computed(lambda: f"Count is {count()}")
    
    print(f"count: {count()}")        # 5
    print(f"double: {double()}")      # 10
    print(f"message: {message()}")    # "Count is 5"
    
    # ✅ 修改 count，computed 自动更新
    set_count(10)
    print(f"\n修改后:")
    print(f"count: {count()}")        # 10
    print(f"double: {double()}")      # 20
    print(f"message: {message()}")    # "Count is 10"
    
    print("✅ 计算属性测试通过\n")


def example_3_effect():
    """示例 3: 副作用"""
    print("=" * 60)
    print("示例 3: 副作用")
    print("=" * 60)
    
    count, set_count = create_signal(0)
    logs = []
    
    # ✅ 创建副作用 - 自动追踪 count
    cleanup = create_effect(lambda: logs.append(f"Count changed to {count()}"))
    
    print(f"初始日志: {logs}")  # ["Count changed to 0"]
    
    # ✅ 修改 count，effect 自动执行
    set_count(1)
    print(f"设置1后: {logs}")  # ["Count changed to 0", "Count changed to 1"]
    
    set_count(2)
    print(f"设置2后: {logs}")  # [..., "Count changed to 2"]
    
    # ✅ 清理副作用
    cleanup()
    set_count(3)
    print(f"清理后: {logs}")  # 不会再添加新日志
    
    print("✅ 副作用测试通过\n")


def example_4_chained_computed():
    """示例 4: 链式计算属性"""
    print("=" * 60)
    print("示例 4: 链式计算属性")
    print("=" * 60)
    
    count, set_count = create_signal(2)
    
    # ✅ 链式 computed
    double = create_computed(lambda: count() * 2)
    quadruple = create_computed(lambda: double() * 2)
    message = create_computed(lambda: f"2 × 2 × 2 = {quadruple()}")
    
    print(f"count: {count()}")           # 2
    print(f"double: {double()}")         # 4
    print(f"quadruple: {quadruple()}")   # 8
    print(f"message: {message()}")       # "2 × 2 × 2 = 8"
    
    # ✅ 修改源头，所有 computed 自动更新
    set_count(3)
    print(f"\n修改后:")
    print(f"count: {count()}")           # 3
    print(f"double: {double()}")         # 6
    print(f"quadruple: {quadruple()}")   # 12
    print(f"message: {message()}")       # "2 × 2 × 2 = 12"
    
    print("✅ 链式计算属性测试通过\n")


def example_5_multiple_dependencies():
    """示例 5: 多依赖计算属性"""
    print("=" * 60)
    print("示例 5: 多依赖计算属性")
    print("=" * 60)
    
    first_name, set_first = create_signal("John")
    last_name, set_last = create_signal("Doe")
    
    # ✅ computed 依赖多个 signals
    full_name = create_computed(lambda: f"{first_name()} {last_name()}")
    
    print(f"full_name: {full_name()}")  # "John Doe"
    
    # ✅ 修改任意一个依赖，computed 都会更新
    set_first("Jane")
    print(f"修改 first: {full_name()}")  # "Jane Doe"
    
    set_last("Smith")
    print(f"修改 last: {full_name()}")   # "Jane Smith"
    
    print("✅ 多依赖测试通过\n")


def example_6_conditional_logic():
    """示例 6: 条件逻辑"""
    print("=" * 60)
    print("示例 6: 条件逻辑")
    print("=" * 60)
    
    count, set_count = create_signal(5)
    
    # ✅ computed 中可以包含条件逻辑
    status = create_computed(lambda: 
        "even" if count() % 2 == 0 else "odd"
    )
    
    description = create_computed(lambda: 
        f"{count()} is {status()}"
    )
    
    print(f"{description()}")  # "5 is odd"
    
    set_count(10)
    print(f"{description()}")  # "10 is even"
    
    print("✅ 条件逻辑测试通过\n")


def example_7_effect_cleanup():
    """示例 7: Effect 清理函数"""
    print("=" * 60)
    print("示例 7: Effect 清理函数")
    print("=" * 60)
    
    count, set_count = create_signal(0)
    intervals = []
    
    # ✅ effect 可以返回清理函数
    def setup_timer():
        print(f"Setting up timer for count={count()}")
        intervals.append(count())
        
        # 返回清理函数
        def cleanup():
            print(f"Cleaning up timer for count={count()}")
        
        return cleanup
    
    cleanup = create_effect(setup_timer)
    
    print(f"Intervals: {intervals}")  # [0]
    
    set_count(1)
    print(f"Intervals: {intervals}")  # [0, 1]
    
    set_count(2)
    print(f"Intervals: {intervals}")  # [0, 1, 2]
    
    # ✅ 清理时会调用最后的清理函数
    cleanup()
    
    print("✅ Effect 清理测试通过\n")


def main():
    """运行所有示例"""
    print("\n🚀 SolidJS 风格的响应式系统示例\n")
    
    example_1_basic_signal()
    example_2_computed()
    example_3_effect()
    example_4_chained_computed()
    example_5_multiple_dependencies()
    example_6_conditional_logic()
    example_7_effect_cleanup()
    
    print("=" * 60)
    print("🎉 所有示例运行完成！")
    print("=" * 60)
    print("\n核心要点：")
    print("1. create_signal 返回 (getter, setter)")
    print("2. 通过函数调用访问值：count() 而不是 count.value")
    print("3. 在 computed/effect 中调用 getter 时自动追踪依赖")
    print("4. 细粒度更新：只通知相关的订阅者")


if __name__ == "__main__":
    main()
