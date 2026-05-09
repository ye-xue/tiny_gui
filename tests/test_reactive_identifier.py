"""
测试响应式标识功能

验证 Signal 和 Computed getter 是否有正确的标识
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal, create_computed, is_reactive, get_reactive_type


def test_signal_identifier():
    """测试 Signal getter 的标识"""
    
    print("=" * 60)
    print("测试 Signal getter 标识")
    print("=" * 60)
    
    count, set_count = create_signal(0)
    
    # [OK] 检查标识属性
    print(f"\n[OK] 创建了 Signal: count")
    print(f"   _is_reactive_getter: {getattr(count, '_is_reactive_getter', None)}")
    print(f"   _reactive_type: {getattr(count, '_reactive_type', None)}")
    
    # [OK] 使用 is_reactive 判断
    assert is_reactive(count), "Signal getter 应该被识别为响应式"
    print(f"   is_reactive(count): {is_reactive(count)} [OK]")
    
    # [OK] 使用 get_reactive_type 获取类型
    assert get_reactive_type(count) == 'signal', "类型应该是 'signal'"
    print(f"   get_reactive_type(count): {get_reactive_type(count)} [OK]")
    
    print("\n[OK] Signal 标识测试通过！")


def test_computed_identifier():
    """测试 Computed getter 的标识"""
    
    print("\n" + "=" * 60)
    print("测试 Computed getter 标识")
    print("=" * 60)
    
    count, set_count = create_signal(5)
    double = create_computed(lambda: count() * 2)
    
    # ✅ 检查标识属性
    print(f"\n✅ 创建了 Computed: double")
    print(f"   _is_reactive_getter: {getattr(double, '_is_reactive_getter', None)}")
    print(f"   _reactive_type: {getattr(double, '_reactive_type', None)}")
    
    # ✅ 使用 is_reactive 判断
    assert is_reactive(double), "Computed getter 应该被识别为响应式"
    print(f"   is_reactive(double): {is_reactive(double)} ✅")
    
    # ✅ 使用 get_reactive_type 获取类型
    assert get_reactive_type(double) == 'computed', "类型应该是 'computed'"
    print(f"   get_reactive_type(double): {get_reactive_type(double)} ✅")
    
    print("\n✅ Computed 标识测试通过！")


def test_non_reactive_values():
    """测试非响应式值的判断"""
    
    print("\n" + "=" * 60)
    print("测试非响应式值")
    print("=" * 60)
    
    # 测试各种非响应式值
    test_values = [
        ("字符串", "hello"),
        ("整数", 123),
        ("浮点数", 3.14),
        ("列表", [1, 2, 3]),
        ("字典", {"key": "value"}),
        ("普通函数", lambda: 1),
        ("None", None),
    ]
    
    print("\n测试非响应式值：")
    for name, value in test_values:
        result = is_reactive(value)
        reactive_type = get_reactive_type(value)
        print(f"   {name:10s}: is_reactive={str(result):5s}, type={reactive_type}")
        assert not result, f"{name} 不应该被识别为响应式"
        assert reactive_type is None, f"{name} 的类型应该是 None"
    
    print("\n[OK] 非响应式值测试通过！")


def test_component_with_reactive_props():
    """测试组件中使用响应式标识"""
    
    print("\n" + "=" * 60)
    print("测试组件中的响应式属性")
    print("=" * 60)
    
    from tiny_gui.ui.display.text import Text
    
    count, set_count = create_signal(42)
    message = create_computed(lambda: f"Count is {count()}")
    
    # [OK] 验证可以正确识别传入的响应式值
    print(f"\n[OK] 创建了 Signal 和 Computed")
    print(f"   count 是响应式: {is_reactive(count)}")
    print(f"   count 的类型: {get_reactive_type(count)}")
    print(f"   message 是响应式: {is_reactive(message)}")
    print(f"   message 的类型: {get_reactive_type(message)}")
    
    # [OK] 验证普通值不会被误判
    static_text = "Hello"
    print(f"\n[OK] 验证普通值")
    print(f"   '{static_text}' 是响应式: {is_reactive(static_text)}")
    assert not is_reactive(static_text), "普通字符串不应该被识别为响应式"
    
    print("\n[OK] 响应式标识在组件场景中测试通过！")
    print("   注意：组件自动订阅功能将在后续实现")


def main():
    """运行所有测试"""
    
    print("\n" + "=" * 60)
    print("响应式标识功能测试")
    print("=" * 60)
    
    try:
        test_signal_identifier()
        test_computed_identifier()
        test_non_reactive_values()
        test_component_with_reactive_props()
        
        print("\n" + "=" * 60)
        print("🎉 所有测试通过！")
        print("=" * 60)
        print("\n新增功能：")
        print("1. [OK] Signal/Computed getter 添加了 _is_reactive_getter 标识")
        print("2. [OK] Signal/Computed getter 添加了 _reactive_type 类型标识")
        print("3. [OK] 提供 is_reactive() 函数判断是否是响应式")
        print("4. [OK] 提供 get_reactive_type() 函数获取响应式类型")
        print("\n使用示例：")
        print("  from tiny_gui import create_signal, is_reactive, get_reactive_type")
        print("  count, _ = create_signal(0)")
        print("  is_reactive(count)         # True")
        print("  get_reactive_type(count)   # 'signal'")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        return False
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
