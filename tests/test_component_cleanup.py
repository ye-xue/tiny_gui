"""
简单测试 Component.cleanup() 方法
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal
from tiny_gui.ui.core import Component


def test_cleanup_method_exists():
    """测试 cleanup 方法是否存在"""
    
    print("=" * 60)
    print("测试 Component.cleanup() 方法")
    print("=" * 60)
    
    # 创建普通组件
    comp = Component()
    
    print(f"✅ 创建了普通组件")
    print(f"   是否有 cleanup 方法: {hasattr(comp, 'cleanup')}")
    print(f"   是否有 unmount 方法: {hasattr(comp, 'unmount')}")
    print(f"   是否有 mount 方法: {hasattr(comp, 'mount')}")
    
    if hasattr(comp, 'cleanup'):
        print(f"   ✅ cleanup 方法存在")
        
        # 测试调用 cleanup
        print("\n🔄 调用 cleanup 方法...")
        try:
            comp.cleanup()
            print(f"   ✅ cleanup 方法调用成功")
        except Exception as e:
            print(f"   ❌ cleanup 方法调用失败: {e}")
    else:
        print(f"   ❌ cleanup 方法不存在")
    
    print("\n" + "=" * 60)


def test_reactive_subscription_cleanup():
    """测试响应式订阅的清理"""
    
    print("\n" + "=" * 60)
    print("测试响应式订阅清理")
    print("=" * 60)
    
    from tiny_gui.ui.display.text import Text
    
    # 创建响应式信号
    count, set_count = create_signal(0)
    
    # 创建响应式文本组件（直接传入 Signal getter）
    text_comp = Text(text=count)
    
    print(f"✅ 创建了响应式文本组件")
    print(f"   初始文本: {text_comp.text}")
    print(f"   是否有响应式订阅: {hasattr(text_comp, '_reactive_subscriptions')}")
    
    if hasattr(text_comp, '_reactive_subscriptions'):
        initial_count = len(text_comp._reactive_subscriptions)
        print(f"   初始订阅数量: {initial_count}")
        
        # 更新信号值，验证响应式工作
        set_count(1)
        print(f"   更新后文本: {text_comp.text}")
        
        # 调用 cleanup
        print("\n🔄 调用 cleanup 方法...")
        text_comp.cleanup()
        
        final_count = len(text_comp._reactive_subscriptions)
        print(f"   清理后订阅数量: {final_count}")
        
        if final_count == 0:
            print(f"   ✅ 响应式订阅已正确清理")
        else:
            print(f"   ❌ 响应式订阅未完全清理")
        
        # 验证更新不再起作用
        set_count(2)
        print(f"   再次更新后文本: {text_comp.text} (应该还是 1)")
        
        if text_comp.text == 1:
            print(f"   ✅ 响应式订阅已断开，文本未更新")
        else:
            print(f"   ⚠️  响应式订阅可能未完全断开")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    test_cleanup_method_exists()
    test_reactive_subscription_cleanup()