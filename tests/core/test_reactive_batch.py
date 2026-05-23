"""测试响应式系统新增功能

验证 batch 批量更新、untrack 取消追踪、循环依赖检测、异常回滚等
"""

from tiny_gui import create_signal, create_computed, create_effect, is_reactive
from tiny_gui.core.reactive import batch, untrack


# ============================================================
# batch 批量更新
# ============================================================

def test_batch_multiple_signals():
    """batch 中修改多个 signal，effect 只执行一次"""
    count, set_count = create_signal(0)
    name, set_name = create_signal("")

    results = []
    create_effect(lambda: results.append((count(), name())))

    with batch():
        set_count(1)
        set_name("hello")

    # effect 初始执行一次，batch 退出后再执行一次（共 2 次）
    assert len(results) == 2
    assert results[0] == (0, "")
    assert results[1] == (1, "hello")


def test_batch_same_signal_multiple_sets():
    """batch 中多次设置同一个 signal，只拿最终值通知"""
    count, set_count = create_signal(0)

    values = []
    create_effect(lambda: values.append(count()))

    with batch():
        set_count(1)
        set_count(2)
        set_count(3)

    assert values == [0, 3], f"预期 [0, 3]，实际 {values}"


def test_batch_nested():
    """嵌套 batch，最外层退出后才统一通知"""
    count, set_count = create_signal(0)

    values = []
    create_effect(lambda: values.append(count()))

    with batch():
        set_count(1)
        with batch():
            set_count(2)
        set_count(3)

    assert values == [0, 3], f"嵌套 batch 预期 [0, 3]，实际 {values}"


def test_batch_computed():
    """batch 中修改 signal，computed 只在求出最终值时才计算"""
    a, set_a = create_signal(1)
    b, set_b = create_signal(2)
    c = create_computed(lambda: a() + b())

    results = []
    create_effect(lambda: results.append(c()))

    with batch():
        set_a(10)
        set_b(20)

    assert results == [3, 30], f"预期 [3, 30]，实际 {results}"


def test_batch_outside_normal():
    """batch 外正常单次修改，依旧每次触发"""
    count, set_count = create_signal(0)

    values = []
    create_effect(lambda: values.append(count()))

    set_count(10)
    set_count(20)

    assert values == [0, 10, 20], f"预期 [0, 10, 20]，实际 {values}"


def test_batch_no_changes():
    """空 batch 不产生副作用"""
    count, set_count = create_signal(42)

    values = []
    create_effect(lambda: values.append(count()))

    with batch():
        pass

    assert values == [42], f"预期 [42]，实际 {values}"


# ============================================================
# untrack 取消依赖追踪
# ============================================================

def test_untrack_basic():
    """untrack 读取时不建立依赖"""
    count, set_count = create_signal(0)

    values = []
    create_effect(lambda: values.append(untrack(count)))

    values.clear()

    set_count(1)
    set_count(2)

    assert len(values) == 0, f"untrack 后不应触发 effect，实际 {values}"


def test_untrack_mixed():
    """untrack 和普通读取混合使用"""
    a, set_a = create_signal(0)
    b, set_b = create_signal(0)

    tracked = []
    untracked = []

    create_effect(lambda: (
        tracked.append(a()),
        untracked.append(untrack(b))
    ))

    tracked.clear()
    untracked.clear()

    # 修改 a（被追踪），trigger effect
    set_a(1)
    assert len(tracked) == 1
    assert len(untracked) == 1

    # 修改 b（untrack），不 trigger
    set_b(2)
    assert len(tracked) == 1, f"b 变化不应触发"
    assert len(untracked) == 1


def test_untrack_computed():
    """untrack 读取 computed 时不建立依赖"""
    a, set_a = create_signal(0)
    double = create_computed(lambda: a() * 2)

    values = []
    create_effect(lambda: values.append((a(), untrack(double))))

    values.clear()

    set_a(5)
    assert len(values) == 1
    assert values[0] == (5, 10)


def test_untrack_no_effect():
    """untrack 在 effect 外调用不影响全局 context"""
    count, set_count = create_signal(42)

    result = untrack(count)
    assert result == 42

    values = []
    create_effect(lambda: values.append(count()))
    assert values == [42]


# ============================================================
# 循环依赖检测
# ============================================================

def test_cycle_detection_simple():
    """简单的自引用循环依赖"""
    a, set_a = create_signal(1)

    try:
        c = create_computed(lambda: a() + c())
        c()
        assert False, "应抛出 RuntimeError"
    except RuntimeError:
        pass


def test_cycle_detection_indirect():
    """间接循环依赖 A→B→A"""
    x, set_x = create_signal(1)

    try:
        y = create_computed(lambda: x() + z())
        z = create_computed(lambda: x() + y())
        y()
        assert False, "应抛出 RuntimeError"
    except RuntimeError:
        pass


def test_cycle_no_false_positive():
    """正常的链式依赖不应触发循环检测"""
    a, set_a = create_signal(2)
    b = create_computed(lambda: a() * 3)
    c = create_computed(lambda: b() + 1)

    assert c() == 7

    set_a(5)
    assert c() == 16


# ============================================================
# 异常回滚
# ============================================================

def test_computed_exception_rollback():
    """computed 计算抛异常时，旧依赖保持不变"""
    a, set_a = create_signal(1)
    error_flag, set_error = create_signal(False)

    c = create_computed(lambda: a() // 0 if error_flag() else a() * 2)

    assert c() == 2

    set_error(True)
    try:
        c()
    except ZeroDivisionError:
        pass

    # 异常后，旧依赖应保持
    set_error(False)
    set_a(5)
    assert c() == 10

    set_a(3)
    assert c() == 6


def test_effect_exception_rollback():
    """effect 已成功执行后，再次抛异常时应回滚到旧依赖"""
    a, set_a = create_signal(1)
    b, set_b = create_signal(0)

    fail_next = [False]
    values = []

    def my_effect():
        values.append(a())
        if fail_next[0]:
            raise ValueError("effect error")
        values.append(b())

    cleanup = create_effect(my_effect)

    # 修改 b，验证 effect 被触发（依赖正常）
    values.clear()
    set_b(100)
    assert values == [1, 100]

    # 让 effect 失败
    values.clear()
    fail_next[0] = True
    try:
        set_a(2)
    except ValueError:
        pass

    # 回滚后，旧的依赖（a, b）被恢复
    fail_next[0] = False
    values.clear()
    set_b(200)
    assert values == [2, 200]

    # 再验证 a 的依赖也保持
    values.clear()
    set_a(5)
    assert values == [5, 200]


# ============================================================
# is_reactive 兼容
# ============================================================

def test_is_reactive_compatibility():
    """batch 和 untrack 本身不是响应式值"""
    assert not is_reactive(batch)
    assert not is_reactive(untrack)


# ============================================================
# 综合场景
# ============================================================

def test_complex_scenario():
    """综合场景：多级链式 + batch"""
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
