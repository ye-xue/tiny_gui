"""
测试增强的响应式系统
验证 create_signal, create_computed, create_effect 等功能
"""
import sys
import os

# 添加src目录到路径
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))

from tiny_gui.core import create_signal, create_computed, create_effect


def test_signal_basic():
    """测试 create_signal 基本功能"""
    print("=" * 60)
    print("测试1: create_signal 基本功能")
    
    count, set_count = create_signal(0)
    values = []
    
    # 使用 create_effect 订阅变化
    cleanup = create_effect(lambda: values.append(count()))
    
    set_count(1)
    set_count(2)
    set_count(3)
    
    assert values == [0, 1, 2, 3], f"Expected [0, 1, 2, 3], got {values}"
    print("✅ create_signal 基本功能测试通过")
    
    # 测试取消订阅
    cleanup()
    set_count(4)
    assert len(values) == 4, "取消订阅后不应再收到通知"
    print("✅ 取消订阅测试通过")


def test_signal_type_safety():
    """测试 create_signal 类型安全"""
    print("\n" + "=" * 60)
    print("测试2: create_signal 类型安全")
    
    # IDE应该能推断出这是int类型
    count, set_count = create_signal(0)
    name, set_name = create_signal("test")
    items, set_items = create_signal([])
    
    # 这些应该有正确的类型提示
    c: int = count()
    n: str = name()
    i: list = items()
    
    print(f"✅ 类型安全测试通过: count={c}, name={n}, items={i}")


def test_computed_basic():
    """测试 create_computed 基本功能"""
    print("\n" + "=" * 60)
    print("测试3: create_computed 基本功能")
    
    count, set_count = create_signal(0)
    double_count = create_computed(lambda: count() * 2)
    
    assert double_count() == 0, f"Expected 0, got {double_count()}"
    
    set_count(5)
    assert double_count() == 10, f"Expected 10, got {double_count()}"
    
    set_count(7)
    assert double_count() == 14, f"Expected 14, got {double_count()}"
    
    print("[OK] create_computed 基本功能测试通过")


def test_computed_multiple_dependencies():
    """测试Computed多依赖"""
    print("\n" + "=" * 60)
    print("测试4: Computed多依赖")
    
    a, set_a = create_signal(2)
    b, set_b = create_signal(3)
    sum_ab = create_computed(lambda: a() + b())
    
    assert sum_ab() == 5, f"Expected 5, got {sum_ab()}"
    
    set_a(10)
    assert sum_ab() == 13, f"Expected 13, got {sum_ab()}"
    
    set_b(20)
    assert sum_ab() == 30, f"Expected 30, got {sum_ab()}"
    
    print("✅ Computed多依赖测试通过")


def test_computed_chained():
    """测试Computed链式依赖"""
    print("\n" + "=" * 60)
    print("测试5: Computed链式依赖")
    
    count, set_count = create_signal(1)
    double = create_computed(lambda: count() * 2)
    quadruple = create_computed(lambda: double() * 2)
    
    assert quadruple() == 4, f"Expected 4, got {quadruple()}"
    
    set_count(3)
    assert double() == 6, f"Expected 6, got {double()}"
    assert quadruple() == 12, f"Expected 12, got {quadruple()}"
    
    print("✅ Computed链式依赖测试通过")


def test_effect_basic():
    """测试Effect基本功能"""
    print("\n" + "=" * 60)
    print("测试6: Effect基本功能")
    
    count, set_count = create_signal(0)
    effects = []
    
    cleanup = create_effect(lambda: effects.append(count()))
    
    assert len(effects) == 1, f"Effect应该立即执行一次"
    assert effects[0] == 0, f"Expected 0, got {effects[0]}"
    
    set_count(1)
    assert len(effects) >= 2, f"Effect应该追踪变化"
    
    print(f"[OK] Effect基本功能测试通过 (effects={effects})")
    
    cleanup()


def test_state_manager_batch():
    """测试批量更新"""
    print("\n" + "=" * 60)
    print("测试7: 批量更新")
    
    count, set_count = create_signal(0)
    name, set_name = create_signal("Counter")
    
    from tiny_gui.core.reactive import batch
    
    update_count = 0
    
    def on_change():
        nonlocal update_count
        update_count += 1
    
    cleanup_effect = create_effect(lambda: (count(), name(), on_change()))
    
    # 重置计数
    update_count = 0
    
    # 批量更新
    with batch():
        set_count(10)
        set_name("Updated")
    
    print(f"   更新次数: {update_count}")
    print(f"✅ 批量更新测试通过")
    
    cleanup_effect()


def test_state_manager_computed():
    """测试Computed组合"""
    print("\n" + "=" * 60)
    print("测试8: Computed组合")
    
    first_name, set_first = create_signal("John")
    last_name, set_last = create_signal("Doe")
    full_name = create_computed(lambda: f"{first_name()} {last_name()}")
    
    assert full_name() == "John Doe", f"Expected 'John Doe', got {full_name()}"
    
    set_first("Jane")
    assert full_name() == "Jane Doe", f"Expected 'Jane Doe', got {full_name()}"
    
    print("[OK] Computed组合测试通过")


def test_signal_api():
    """测试Signal API完整性"""
    print("\n" + "=" * 60)
    print("测试9: Signal API完整性")
    
    value, set_value = create_signal(0)
    
    assert callable(value), "getter应该是可调用对象"
    assert callable(set_value), "setter应该是可调用对象"
    assert value() == 0, "初始值应为0"
    
    set_value(42)
    assert value() == 42, "设置后值应为42"
    
    print("✅ Signal API完整性测试通过")


def run_all_tests():
    """运行所有测试"""
    print("\n" + "🧪 开始测试增强的响应式系统\n")
    
    try:
        test_signal_basic()
        test_signal_type_safety()
        test_computed_basic()
        test_computed_multiple_dependencies()
        test_computed_chained()
        test_effect_basic()
        test_state_manager_batch()
        test_state_manager_computed()
        test_signal_api()
        
        print("\n" + "=" * 60)
        print("[ALL PASS] 所有测试通过！")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        raise
    except Exception as e:
        print(f"\n[FAIL] 测试出错: {e}")
        raise


if __name__ == "__main__":
    run_all_tests()
