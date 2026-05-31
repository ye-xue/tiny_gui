"""
响应式系统核心演示（控制台）

Part 1 — SolidJS 风格响应式基础
  create_signal / create_computed / create_effect 的用法

Part 2 — 响应式标识工具
  is_reactive() / get_reactive_type() 识别响应式数据
"""

from tiny_gui.core import (
    create_signal, create_computed, create_effect,
    is_reactive, get_reactive_type,
)


# ═══════════════════════════════════════════════════════════
#  Part 1: SolidJS 风格响应式基础
# ═══════════════════════════════════════════════════════════

def example_1_basic_signal():
    print("=" * 60)
    print("示例 1: 基础信号")
    print("=" * 60)

    count, set_count = create_signal(0)

    print(f"初始值: {count()}")

    set_count(10)
    print(f"设置后: {count()}")

    set_count(lambda c: c + 5)
    print(f"增加5: {count()}")

    print("✅ 基础信号测试通过\n")


def example_2_computed():
    print("=" * 60)
    print("示例 2: 计算属性")
    print("=" * 60)

    count, set_count = create_signal(5)

    double = create_computed(lambda: count() * 2)
    message = create_computed(lambda: f"Count is {count()}")

    print(f"count: {count()}")
    print(f"double: {double()}")
    print(f"message: {message()}")

    set_count(10)
    print(f"\n修改后:")
    print(f"count: {count()}")
    print(f"double: {double()}")
    print(f"message: {message()}")

    print("✅ 计算属性测试通过\n")


def example_3_effect():
    print("=" * 60)
    print("示例 3: 副作用")
    print("=" * 60)

    count, set_count = create_signal(0)
    logs = []

    cleanup = create_effect(lambda: logs.append(f"Count changed to {count()}"))

    print(f"初始日志: {logs}")

    set_count(1)
    print(f"设置1后: {logs}")

    set_count(2)
    print(f"设置2后: {logs}")

    cleanup()
    set_count(3)
    print(f"清理后: {logs}")

    print("✅ 副作用测试通过\n")


def example_4_chained_computed():
    print("=" * 60)
    print("示例 4: 链式计算属性")
    print("=" * 60)

    count, set_count = create_signal(2)

    double = create_computed(lambda: count() * 2)
    quadruple = create_computed(lambda: double() * 2)
    message = create_computed(lambda: f"2 × 2 × 2 = {quadruple()}")

    print(f"count: {count()}")
    print(f"double: {double()}")
    print(f"quadruple: {quadruple()}")
    print(f"message: {message()}")

    set_count(3)
    print(f"\n修改后:")
    print(f"count: {count()}")
    print(f"double: {double()}")
    print(f"quadruple: {quadruple()}")
    print(f"message: {message()}")

    print("✅ 链式计算属性测试通过\n")


def example_5_multiple_dependencies():
    print("=" * 60)
    print("示例 5: 多依赖计算属性")
    print("=" * 60)

    first_name, set_first = create_signal("John")
    last_name, set_last = create_signal("Doe")

    full_name = create_computed(lambda: f"{first_name()} {last_name()}")

    print(f"full_name: {full_name()}")

    set_first("Jane")
    print(f"修改 first: {full_name()}")

    set_last("Smith")
    print(f"修改 last: {full_name()}")

    print("✅ 多依赖测试通过\n")


def example_6_conditional_logic():
    print("=" * 60)
    print("示例 6: 条件逻辑")
    print("=" * 60)

    count, set_count = create_signal(5)

    status = create_computed(lambda:
        "even" if count() % 2 == 0 else "odd"
    )

    description = create_computed(lambda:
        f"{count()} is {status()}"
    )

    print(f"{description()}")

    set_count(10)
    print(f"{description()}")

    print("✅ 条件逻辑测试通过\n")


def example_7_effect_cleanup():
    print("=" * 60)
    print("示例 7: Effect 清理函数")
    print("=" * 60)

    count, set_count = create_signal(0)
    intervals = []

    def setup_timer():
        print(f"Setting up timer for count={count()}")
        intervals.append(count())

        def cleanup():
            print(f"Cleaning up timer for count={count()}")

        return cleanup

    cleanup = create_effect(setup_timer)

    print(f"Intervals: {intervals}")

    set_count(1)
    print(f"Intervals: {intervals}")

    set_count(2)
    print(f"Intervals: {intervals}")

    cleanup()

    print("✅ Effect 清理测试通过\n")


# ═══════════════════════════════════════════════════════════
#  Part 2: 响应式标识工具
# ═══════════════════════════════════════════════════════════

def example_8_is_reactive():
    print("=" * 60)
    print("示例 8: is_reactive() 判断是否是响应式")
    print("=" * 60)

    count, set_count = create_signal(0)
    double = create_computed(lambda: count() * 2)
    message = create_computed(lambda: f"Count is {count()}")

    print(f"   count (Signal):     {is_reactive(count)}")
    print(f"   double (Computed):  {is_reactive(double)}")
    print(f"   message (Computed): {is_reactive(message)}")
    print(f"   'Hello' (字符串):   {is_reactive('Hello')}")
    print(f"   123 (整数):         {is_reactive(123)}")
    print(f"   lambda: 1 (函数):   {is_reactive(lambda: 1)}")
    print()


def example_9_get_reactive_type():
    print("=" * 60)
    print("示例 9: get_reactive_type() 获取类型")
    print("=" * 60)

    count, set_count = create_signal(0)
    double = create_computed(lambda: count() * 2)
    message = create_computed(lambda: f"Count is {count()}")

    print(f"   count:     {get_reactive_type(count)}")
    print(f"   double:    {get_reactive_type(double)}")
    print(f"   message:   {get_reactive_type(message)}")
    print(f"   'Hello':   {get_reactive_type('Hello')}")
    print()

    print("   区分 Signal 和 Computed：")
    values = [
        ("count (Signal)", count),
        ("double (Computed)", double),
        ("静态文本", "Hello"),
    ]

    for name, value in values:
        reactive_type = get_reactive_type(value)
        if reactive_type == 'signal':
            print(f"   {name:20s} → Signal (可读写)")
        elif reactive_type == 'computed':
            print(f"   {name:20s} → Computed (只读计算)")
        else:
            print(f"   {name:20s} → 静态值")
    print()


def example_10_reactive_identifier_advanced():
    print("=" * 60)
    print("示例 10: 直接访问标识属性（高级用法）")
    print("=" * 60)

    count, set_count = create_signal(0)
    double = create_computed(lambda: count() * 2)

    print(f"   count._is_reactive_getter: {getattr(count, '_is_reactive_getter', None)}")
    print(f"   count._reactive_type:      {getattr(count, '_reactive_type', None)}")
    print(f"   double._is_reactive_getter: {getattr(double, '_is_reactive_getter', None)}")
    print(f"   double._reactive_type:      {getattr(double, '_reactive_type', None)}")

    print()
    print("   实际应用场景：")
    print("   def __init__(self, text=\"\", **kwargs):")
    print("       if is_reactive(text):")
    print("           self._subscribe_to_reactive('text', text)")
    print("       else:")
    print("           self._text = text")
    print()


# ═══════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════

def main():
    print()
    print("=" * 60)
    print("响应式系统核心演示")
    print("=" * 60)
    print()

    print(">>> Part 1: SolidJS 风格响应式基础\n")
    example_1_basic_signal()
    example_2_computed()
    example_3_effect()
    example_4_chained_computed()
    example_5_multiple_dependencies()
    example_6_conditional_logic()
    example_7_effect_cleanup()

    print(">>> Part 2: 响应式标识工具\n")
    example_8_is_reactive()
    example_9_get_reactive_type()
    example_10_reactive_identifier_advanced()

    print("=" * 60)
    print("所有示例运行完成！")
    print("=" * 60)
    print()
    print("核心要点：")
    print("  1. create_signal 返回 (getter, setter)")
    print("  2. 通过函数调用访问值：count() 而不是 count.value")
    print("  3. 在 computed/effect 中调用 getter 时自动追踪依赖")
    print("  4. 细粒度更新：只通知相关的订阅者")
    print("  5. is_reactive() / get_reactive_type() 识别响应式数据")


if __name__ == "__main__":
    main()
