"""
测试响应式系统新增功能

验证 batch 批量更新、untrack 取消追踪、循环依赖检测、异常回滚等
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal, create_computed, create_effect, is_reactive
from tiny_gui.core.reactive import batch, untrack


# ============================================================
# 测试 1: batch 批量更新
# ============================================================
def test_batch_multiple_signals():
    """batch 中修改多个 signal，effect 只执行一次"""

    print("=" * 60)
    print("测试1: batch 中修改多个 signal")
    print("=" * 60)

    count, set_count = create_signal(0)
    name, set_name = create_signal("")

    results = []
    create_effect(lambda: results.append((count(), name())))

    with batch():
        set_count(1)
        set_name("hello")

    # effect 初始执行一次，batch 退出后再执行一次（共 2 次）
    assert len(results) == 2, f"effect 应该执行 2 次，实际 {len(results)}"
    assert results[0] == (0, ""), f"初始值错误: {results[0]}"
    assert results[1] == (1, "hello"), f"batch 后值错误: {results[1]}"
    print(f"   effect 执行次数: {len(results)}")
    print(f"   初始值: {results[0]}")
    print(f"   batch 后: {results[1]}")
    print("✅ batch 中修改多个 signal，effect 只执行一次\n")


def test_batch_same_signal_multiple_sets():
    """batch 中多次设置同一个 signal，只拿最终值通知"""

    print("=" * 60)
    print("测试2: batch 中多次设置同一 signal")
    print("=" * 60)

    count, set_count = create_signal(0)

    values = []
    create_effect(lambda: values.append(count()))

    with batch():
        set_count(1)
        set_count(2)
        set_count(3)

    # effect 初始 0，batch 后 3
    assert values == [0, 3], f"预期 [0, 3]，实际 {values}"
    print(f"   values: {values}")
    print("✅ batch 中多次设置同一 signal，只拿最终值\n")


def test_batch_nested():
    """嵌套 batch，最外层退出后才统一通知"""

    print("=" * 60)
    print("测试3: 嵌套 batch")
    print("=" * 60)

    count, set_count = create_signal(0)

    values = []
    create_effect(lambda: values.append(count()))

    with batch():
        set_count(1)
        with batch():
            set_count(2)
        set_count(3)

    # 嵌套 batch 内部 _batch_depth 从 2→1，不 flush；外层退出时 _batch_depth 从 1→0，flush
    # effect 初始 0，batch 后 3
    assert values == [0, 3], f"嵌套 batch 预期 [0, 3]，实际 {values}"
    print(f"   values: {values}")
    print("✅ 嵌套 batch 在最外层退出后才通知\n")


def test_batch_computed():
    """batch 中修改 signal，computed 只在求出最终值时才计算"""

    print("=" * 60)
    print("测试4: batch + computed 配合")
    print("=" * 60)

    a, set_a = create_signal(1)
    b, set_b = create_signal(2)
    c = create_computed(lambda: a() + b())

    results = []
    create_effect(lambda: results.append(c()))

    with batch():
        set_a(10)
        set_b(20)

    # effect 初始值 3，batch 后计算 30
    assert results == [3, 30], f"预期 [3, 30]，实际 {results}"
    print(f"   results: {results}")
    print("[OK] batch + computed 只计算一次最终值\n")


def test_batch_outside_normal():
    """batch 外正常单次修改，依旧每次触发"""

    print("=" * 60)
    print("测试5: batch 外正常单次更新")
    print("=" * 60)

    count, set_count = create_signal(0)

    values = []
    create_effect(lambda: values.append(count()))

    set_count(10)
    set_count(20)

    # effect 初始 0，第一次 10，第二次 20
    assert values == [0, 10, 20], f"预期 [0, 10, 20]，实际 {values}"
    print(f"   values: {values}")
    print("✅ batch 外正常单次修改保持逐次触发\n")


def test_batch_no_changes():
    """空 batch 不产生副作用"""

    print("=" * 60)
    print("测试6: 空 batch")
    print("=" * 60)

    count, set_count = create_signal(42)

    values = []
    create_effect(lambda: values.append(count()))

    with batch():
        pass

    # effect 只执行初始一次
    assert values == [42], f"预期 [42]，实际 {values}"
    print(f"   values: {values}")
    print("✅ 空 batch 不产生副作用\n")


# ============================================================
# 测试 2: untrack 取消依赖追踪
# ============================================================
def test_untrack_basic():
    """untrack 读取时不建立依赖"""

    print("=" * 60)
    print("测试7: untrack 不建立依赖")
    print("=" * 60)

    count, set_count = create_signal(0)

    # effect 只通过 untrack 读取 count
    values = []
    create_effect(lambda: values.append(untrack(count)))

    # 清除初始执行的值
    values.clear()

    # 修改 count，effect 不应重新执行
    set_count(1)
    set_count(2)

    assert len(values) == 0, f"untrack 后不应触发 effect，实际 {values}"
    print("✅ untrack 读取不建立依赖\n")


def test_untrack_mixed():
    """untrack 和普通读取混合使用"""

    print("=" * 60)
    print("测试8: untrack 与普通读取混合")
    print("=" * 60)

    a, set_a = create_signal(0)
    b, set_b = create_signal(0)

    tracked = []
    untracked = []

    create_effect(lambda: (
        tracked.append(a()),
        untracked.append(untrack(b))
    ))

    # 清除初始值
    tracked.clear()
    untracked.clear()

    # 修改 a（被追踪），trigger effect
    set_a(1)
    assert len(tracked) == 1, f"a 变化应触一次，实际 {len(tracked)}"
    assert len(untracked) == 1
    print(f"   a 变化后 tracked={len(tracked)}")

    # 修改 b（untrack），不 trigger
    set_b(2)
    assert len(tracked) == 1, f"b 变化不应触发，实际 tracked={len(tracked)}"
    assert len(untracked) == 1, f"untracked 不应增加，实际 {len(untracked)}"
    print(f"   b 变化后 tracked={len(tracked)}")

    print("✅ untrack 与普通读取混合工作正常\n")


def test_untrack_computed():
    """untrack 读取 computed 时不建立依赖"""

    print("=" * 60)
    print("测试9: untrack 读取 computed")
    print("=" * 60)

    a, set_a = create_signal(0)
    double = create_computed(lambda: a() * 2)

    values = []
    # 这个 effect 依赖 a，同时通过 untrack 读取 double
    create_effect(lambda: values.append((a(), untrack(double))))

    values.clear()

    set_a(5)
    assert len(values) == 1, f"effect 应触发一次，实际 {len(values)}"
    assert values[0] == (5, 10), f"值错误: {values[0]}"
    print(f"   values: {values}")
    print("[OK] untrack 读取 computed 时不建立依赖\n")


def test_untrack_no_effect():
    """untrack 在 effect 外调用不影响全局 context"""

    print("=" * 60)
    print("测试10: untrack 在 effect 外调用")
    print("=" * 60)

    count, set_count = create_signal(42)

    # 在 effect 外调用 untrack 应正常返回值
    result = untrack(count)
    assert result == 42, f"untrack 应返回 42，实际 {result}"
    print(f"   untrack(count()) = {result}")

    # 全局 _current_owner 不受影响
    values = []
    create_effect(lambda: values.append(count()))
    assert values == [42], f"后续 effect 应正常工作，实际 {values}"
    print("✅ untrack 在 effect 外调用不影响全局上下文\n")


# ============================================================
# 测试 3: 循环依赖检测
# ============================================================
def test_cycle_detection_simple():
    """简单的自引用循环依赖"""

    print("=" * 60)
    print("测试11: 自引用循环依赖检测")
    print("=" * 60)

    a, set_a = create_signal(1)

    try:
        # computed 在计算时访问自身
        c = create_computed(lambda: a() + c())
        c()  # 触发计算
        print("[FAIL] 未检测到循环依赖！")
        assert False, "应抛出 RuntimeError"
    except RuntimeError as e:
        print(f"   [OK] 捕获异常: {e}")
        print("[OK] 自引用循环依赖检测成功\n")


def test_cycle_detection_indirect():
    """间接循环依赖 A→B→A"""

    print("=" * 60)
    print("测试12: 间接循环依赖检测")
    print("=" * 60)

    x, set_x = create_signal(1)

    try:
        y = create_computed(lambda: x() + z())
        z = create_computed(lambda: x() + y())
        y()  # 触发 y 计算，内部读取 z，z 又读 y
        print("❌ 未检测到间接循环依赖！")
        assert False, "应抛出 RuntimeError"
    except RuntimeError as e:
        print(f"   ✓ 捕获异常: {e}")
        print("✅ 间接循环依赖检测成功\n")


def test_cycle_no_false_positive():
    """正常的链式依赖不应触发循环检测"""

    print("=" * 60)
    print("测试13: 正常链式依赖无误报")
    print("=" * 60)

    a, set_a = create_signal(2)
    b = create_computed(lambda: a() * 3)
    c = create_computed(lambda: b() + 1)

    assert c() == 7, f"c 应为 7，实际 {c()}"
    print(f"   a=2, b=a*3={b()}, c=b+1={c()}")

    set_a(5)
    assert c() == 16, f"c 应为 16，实际 {c()}"
    print(f"   a=5, b=a*3={b()}, c=b+1={c()}")

    print("✅ 正常链式依赖无循环误报\n")


# ============================================================
# 测试 4: 异常回滚
# ============================================================
def test_computed_exception_rollback():
    """computed 计算抛异常时，旧依赖保持不变"""

    print("=" * 60)
    print("测试14: computed 异常回滚依赖")
    print("=" * 60)

    a, set_a = create_signal(1)
    error_flag, set_error = create_signal(False)

    c = create_computed(lambda: a() // 0 if error_flag() else a() * 2)

    # 先正常计算
    assert c() == 2, f"初始值应为 2，实际 {c()}"
    print(f"   初始 c() = {c()}")

    # 触发异常：修改 error_flag 使 computed 重新计算
    set_error(True)
    try:
        c()
        assert False, "应抛出异常"
    except ZeroDivisionError:
        pass

    # 异常后，旧依赖应保持（c 仍依赖于 a 和 error_flag）
    set_error(False)
    set_a(5)

    # 正常计算应恢复
    assert c() == 10, f"异常回滚后 c 应为 10，实际 {c()}"
    print(f"   异常后 set_a(5) → c() = {c()}")

    # 验证依赖没丢：再次修改 a 应能正确计算
    set_a(3)
    assert c() == 6, f"依赖恢复后 c 应为 6，实际 {c()}"
    print(f"   再次 set_a(3) → c() = {c()}")

    print("[OK] computed 异常后旧依赖保持\n")


def test_effect_exception_rollback():
    """effect 已成功执行后，再次抛异常时应回滚到旧依赖"""

    print("=" * 60)
    print("测试15: effect 异常回滚依赖")
    print("=" * 60)

    a, set_a = create_signal(1)
    b, set_b = create_signal(0)

    fail_next = [False]
    values = []

    def my_effect():
        values.append(a())
        if fail_next[0]:
            raise ValueError("effect error")
        values.append(b())

    # 先成功执行一次，建立对 a 和 b 的依赖
    cleanup = create_effect(my_effect)
    # values = [1, 0]（初始执行，a=1, b=0）

    # 修改 b，验证 effect 被触发（依赖正常）
    values.clear()
    set_b(100)
    assert values == [1, 100], f"正常依赖应触发，实际 {values}"
    print(f"   正常依赖: set_b(100) → {values}")

    # 现在让 effect 失败
    values.clear()
    fail_next[0] = True
    try:
        set_a(2)
    except ValueError:
        pass

    # 回滚后，旧的依赖（a, b）被恢复
    # effect 在异常前的 partial 依赖（只有 a）被清理
    # 旧依赖（a, b）被重新建立
    # 验证：修改 b 应触发 effect
    fail_next[0] = False
    values.clear()
    set_b(200)
    assert values == [2, 200], f"回滚后应能触发 effect，实际 {values}"
    print(f"   回滚后: set_b(200) → {values}")

    # 再验证 a 的依赖也保持
    values.clear()
    set_a(5)
    assert values == [5, 200], f"a 依赖应保持，实际 {values}"
    print(f"   依赖保持: set_a(5) → {values}")

    print("[OK] effect 异常后旧依赖被正确恢复\n")


# ============================================================
# 测试 5: is_reactive 对新增函数的兼容
# ============================================================
def test_is_reactive_compatibility():
    """batch 和 untrack 本身不是响应式值"""

    print("=" * 60)
    print("测试16: batch/untrack 不是响应式值")
    print("=" * 60)

    assert not is_reactive(batch), "batch 不应被识别为响应式"
    assert not is_reactive(untrack), "untrack 不应被识别为响应式"
    print("✅ batch/untrack 不被误识别为响应式\n")


# ============================================================
# 测试 6: computed 多级链式 + batch 组合场景
# ============================================================
def test_complex_scenario():
    """综合场景：多级链式 + batch"""

    print("=" * 60)
    print("测试17: 综合场景 - 多级链式 + batch")
    print("=" * 60)

    price, set_price = create_signal(100)
    quantity, set_quantity = create_signal(2)
    discount, set_discount = create_signal(0.1)

    subtotal = create_computed(lambda: price() * quantity())
    total = create_computed(lambda: subtotal() * (1 - discount()))

    values = []
    create_effect(lambda: values.append(total()))

    with batch():
        set_price(200)
        set_quantity(3)
        set_discount(0.2)

    # 初始 total = 100*2*0.9 = 180，batch 后 total = 200*3*0.8 = 480
    assert values == [180, 480], f"预期 [180, 480]，实际 {values}"
    print(f"   values: {values}")
    print(f"   计算: 200*3*0.8 = {values[-1]}")
    print("[OK] 多级链式 + batch 综合场景通过\n")


# ============================================================
# 主入口
# ============================================================
def main():
    print("\n" + "=" * 60)
    print("响应式系统新增功能测试")
    print("=" * 60 + "\n")

    tests = [
        test_batch_multiple_signals,
        test_batch_same_signal_multiple_sets,
        test_batch_nested,
        test_batch_computed,
        test_batch_outside_normal,
        test_batch_no_changes,
        test_untrack_basic,
        test_untrack_mixed,
        test_untrack_computed,
        test_untrack_no_effect,
        test_cycle_detection_simple,
        test_cycle_detection_indirect,
        test_cycle_no_false_positive,
        test_computed_exception_rollback,
        test_effect_exception_rollback,
        test_is_reactive_compatibility,
        test_complex_scenario,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"❌ {test.__name__} 失败: {e}\n")
            failed += 1
        except Exception as e:
            print(f"❌ {test.__name__} 异常: {e}\n")
            import traceback
            traceback.print_exc()
            failed += 1

    print("=" * 60)
    if failed == 0:
        print(f"[ALL PASS] 全部 {passed} 项测试通过！")
    else:
        print(f"[WARN] 通过 {passed} 项，失败 {failed} 项")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
