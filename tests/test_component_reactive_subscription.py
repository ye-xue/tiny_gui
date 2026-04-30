"""
测试组件自动响应式订阅功能
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from tiny_gui import create_signal, Component
from tiny_gui.ui.display.text import Text


def test_component_auto_subscription():
    """测试组件在初始化时自动订阅响应式属性"""
    
    print("=" * 60)
    print("测试1: 组件自动订阅 Signal")
    print("=" * 60)
    
    # 创建响应式信号
    text_signal, set_text = create_signal("初始文本")
    
    # 创建 Text 组件，传入 Signal getter
    text_comp = Text(text=text_signal)
    
    # 验证初始值
    print(f"✅ 初始值: {text_comp.text}")
    assert text_comp.text == "初始文本", f"期望 '初始文本', 得到 '{text_comp.text}'"
    
    # 更新 Signal
    print("\n🔄 更新 Signal 为 '新文本'...")
    set_text("新文本")
    
    # 验证组件自动更新
    print(f"✅ 更新后: {text_comp.text}")
    assert text_comp.text == "新文本", f"期望 '新文本', 得到 '{text_comp.text}'"
    
    print("\n✅ 测试1通过: 组件成功自动订阅 Signal\n")


def test_component_multiple_reactive_props():
    """测试组件同时订阅多个响应式属性"""
    
    print("=" * 60)
    print("测试2: 组件订阅多个响应式属性")
    print("=" * 60)
    
    # 创建多个响应式信号
    text_signal, set_text = create_signal("Hello")
    size_signal, set_size = create_signal(14)
    
    # 创建 Text 组件，传入多个 Signal
    text_comp = Text(text=text_signal, font_size=size_signal)
    
    # 验证初始值
    print(f"✅ 初始 text: {text_comp.text}")
    print(f"✅ 初始 font_size: {text_comp.font_size}")
    assert text_comp.text == "Hello"
    assert text_comp.font_size == 14
    
    # 更新第一个 Signal
    print("\n🔄 更新 text Signal 为 'World'...")
    set_text("World")
    print(f"✅ 更新后 text: {text_comp.text}")
    assert text_comp.text == "World"
    
    # 更新第二个 Signal
    print("\n🔄 更新 font_size Signal 为 20...")
    set_size(20)
    print(f"✅ 更新后 font_size: {text_comp.font_size}")
    assert text_comp.font_size == 20
    
    print("\n✅ 测试2通过: 组件成功订阅多个响应式属性\n")


def test_component_mixed_reactive_static():
    """测试组件混合使用响应式和静态值"""
    
    print("=" * 60)
    print("测试3: 组件混合使用响应式和静态值")
    print("=" * 60)
    
    # 创建响应式信号
    text_signal, set_text = create_signal("响应式文本")
    
    # 创建 Text 组件，text 是响应式，font_size 是静态
    text_comp = Text(text=text_signal, font_size=16)
    
    # 验证初始值
    print(f"✅ 初始 text (响应式): {text_comp.text}")
    print(f"✅ 初始 font_size (静态): {text_comp.font_size}")
    assert text_comp.text == "响应式文本"
    assert text_comp.font_size == 16
    
    # 更新 Signal
    print("\n🔄 更新 text Signal...")
    set_text("更新后的文本")
    print(f"✅ 更新后 text: {text_comp.text}")
    assert text_comp.text == "更新后的文本"
    
    # font_size 保持不变
    print(f"✅ font_size 保持: {text_comp.font_size}")
    assert text_comp.font_size == 16
    
    print("\n✅ 测试3通过: 组件正确处理混合值\n")


def test_component_cleanup():
    """测试组件销毁时清理订阅"""
    
    print("=" * 60)
    print("测试4: 组件销毁时清理订阅")
    print("=" * 60)
    
    # 创建响应式信号
    text_signal, set_text = create_signal("测试文本")
    
    # 创建组件
    text_comp = Text(text=text_signal)
    print(f"✅ 初始值: {text_comp.text}")
    
    # 记录订阅数量
    subscription_count = len(text_comp._reactive_subscriptions)
    print(f"✅ 订阅数量: {subscription_count}")
    assert subscription_count > 0, "应该有响应式订阅"
    
    # 清理组件
    print("\n🗑️  清理组件...")
    text_comp.unmount()
    
    # 验证订阅已清理
    print(f"✅ 清理后订阅数量: {len(text_comp._reactive_subscriptions)}")
    assert len(text_comp._reactive_subscriptions) == 0, "订阅应该被清理"
    
    # 更新 Signal，组件不应该再响应
    print("\n🔄 更新 Signal（组件已清理，不应再响应）...")
    old_value = text_comp.text
    set_text("新文本")
    print(f"✅ 组件值保持不变: {text_comp.text}")
    assert text_comp.text == old_value, "清理后组件不应再响应 Signal 变化"
    
    print("\n✅ 测试4通过: 组件正确清理订阅\n")


def test_computed_subscription():
    """测试组件订阅 Computed"""
    
    print("=" * 60)
    print("测试5: 组件订阅 Computed")
    print("=" * 60)
    
    from tiny_gui import create_computed
    
    # 创建基础 Signal
    first_name, set_first = create_signal("张")
    last_name, set_last = create_signal("三")
    
    # 创建 Computed
    full_name = create_computed(lambda: f"{first_name()} {last_name()}")
    
    # 创建组件，订阅 Computed
    text_comp = Text(text=full_name)
    
    # 验证初始值
    print(f"✅ 初始值: {text_comp.text}")
    assert text_comp.text == "张 三"
    
    # 更新基础 Signal
    print("\n🔄 更新 first_name 为 '李'...")
    set_first("李")
    print(f"✅ 更新后: {text_comp.text}")
    assert text_comp.text == "李 三"
    
    print("\n🔄 更新 last_name 为 '四'...")
    set_last("四")
    print(f"✅ 更新后: {text_comp.text}")
    assert text_comp.text == "李 四"
    
    print("\n✅ 测试5通过: 组件成功订阅 Computed\n")


if __name__ == "__main__":
    try:
        test_component_auto_subscription()
        test_component_multiple_reactive_props()
        test_component_mixed_reactive_static()
        test_component_cleanup()
        test_computed_subscription()
        
        print("=" * 60)
        print("🎉 所有测试通过！")
        print("=" * 60)
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
