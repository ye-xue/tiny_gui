"""
测试响应式组件的生命周期管理和清理机制
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal
from tiny_gui.ui import Window, Column, Text, Button


def test_reactive_cleanup():
    """测试响应式组件的清理机制"""
    
    print("=" * 60)
    print("测试响应式组件的生命周期管理")
    print("=" * 60)
    
    # 创建响应式信号
    count, set_count = create_signal(0)
    
    # 创建响应式文本组件（直接传入 Signal getter）
    text_comp = Text(text=count)
    
    print(f"✅ 创建了响应式文本组件")
    print(f"   初始文本: {text_comp.text}")
    print(f"   是否有响应式订阅: {hasattr(text_comp, '_reactive_subscriptions')}")
    
    if hasattr(text_comp, '_reactive_subscriptions'):
        print(f"   订阅数量: {len(text_comp._reactive_subscriptions)}")
    
    # 更新信号值
    set_count(1)
    print(f"   更新后文本: {text_comp.text}")
    
    # 检查是否有清理方法
    print(f"   是否有 cleanup 方法: {hasattr(text_comp, 'cleanup')}")
    print(f"   是否有 unmount 方法: {hasattr(text_comp, 'unmount')}")
    
    # 模拟挂载和卸载
    print("\n🔄 模拟组件挂载...")
    if hasattr(text_comp, 'mount'):
        text_comp.mount()
        print(f"   组件已挂载, _is_mounted: {text_comp._is_mounted}")
    
    print("\n🔄 模拟组件清理...")
    if hasattr(text_comp, 'cleanup'):
        text_comp.cleanup()
        print(f"   组件已清理, _is_mounted: {text_comp._is_mounted}")
        print(f"   清理后订阅数量: {len(text_comp._reactive_subscriptions) if hasattr(text_comp, '_reactive_subscriptions') else 0}")
    
    print("\n" + "=" * 60)


def test_window_with_reactive_components():
    """测试 Window 中使用响应式组件"""
    
    print("\n" + "=" * 60)
    print("测试 Window 中的响应式组件")
    print("=" * 60)
    
    count, set_count = create_signal(0)
    
    # 创建包含响应式组件的窗口
    window = Window(
        title="响应式测试",
        width=400,
        height=300,
        children=[
            Column(
                padding=20,
                children=[
                    Text(text=count),
                    Button( 
                        text="+1",
                        on_click=lambda: set_count(count() + 1)
                    )
                ]
            )
        ]
    )
    
    print(f"✅ 创建了窗口组件")
    print(f"   窗口标题: {window.window_title}")
    print(f"   子组件数量: {len(window.children)}")
    
    # 检查子组件是否是响应式的
    if window.children:
        column = window.children[0]
        print(f"   Column 子组件数量: {len(column.children)}")
        
        if column.children:
            text_comp = column.children[0]
            print(f"   Text 组件是否有响应式订阅: {hasattr(text_comp, '_reactive_subscriptions')}")
            
            if hasattr(text_comp, '_reactive_subscriptions'):
                print(f"   Text 组件订阅数量: {len(text_comp._reactive_subscriptions)}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    test_reactive_cleanup()
    test_window_with_reactive_components()