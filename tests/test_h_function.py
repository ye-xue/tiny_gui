"""
测试 h 函数的响应式属性识别和自动更新
"""

import sys
import os

# 添加src目录到路径
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))

from tiny_gui.core import create_signal, create_computed, h
from tiny_gui.ui import Text, Button


def test_h_with_reactive_text():
    """测试 h 函数处理响应式 text 属性"""
    print("=" * 60)
    print("测试 1: h 函数 + 响应式 text")
    
    # 创建响应式信号
    count, set_count = create_signal(0)
    
    # ✅ 使用 h 函数创建 Text 组件，text 是响应式的
    text_component = h(Text, text=count, font_size=18)
    
    # 检查初始值
    assert text_component.text == 0, f"Expected 0, got {text_component.text}"
    print(f"✅ 初始值正确: {text_component.text}")
    
    # 修改信号值
    set_count(10)
    
    # 检查是否自动更新
    assert text_component.text == 10, f"Expected 10, got {text_component.text}"
    print(f"✅ 自动更新成功: {text_component.text}")
    
    # 再次修改
    set_count(20)
    assert text_component.text == 20, f"Expected 20, got {text_component.text}"
    print(f"✅ 再次更新成功: {text_component.text}")
    
    print("✅ 测试通过\n")


def test_h_with_computed():
    """测试 h 函数处理 Computed"""
    print("=" * 60)
    print("测试 2: h 函数 + Computed")
    
    count, set_count = create_signal(5)
    double = create_computed(lambda: count() * 2)
    
    # ✅ 使用 h 函数创建 Text 组件，text 是 computed
    text_component = h(Text, text=double, font_size=18)
    
    # 检查初始值
    assert text_component.text == 10, f"Expected 10, got {text_component.text}"
    print(f"✅ 初始值正确: {text_component.text}")
    
    # 修改源信号
    set_count(7)
    
    # 检查 computed 是否自动更新
    assert text_component.text == 14, f"Expected 14, got {text_component.text}"
    print(f"✅ Computed 自动更新成功: {text_component.text}")
    
    print("✅ 测试通过\n")


def test_h_with_mixed_props():
    """测试 h 函数混合使用响应式和普通属性"""
    print("=" * 60)
    print("测试 3: h 函数 + 混合属性")
    
    count, set_count = create_signal(0)
    
    # ✅ 混合使用：text 是响应式，font_size 是普通值
    text_component = h(Text, text=count, font_size=24, bold=True)
    
    # 检查响应式属性
    assert text_component.text == 0, f"Expected 0, got {text_component.text}"
    print(f"✅ 响应式属性正确: text={text_component.text}")
    
    # 检查普通属性
    assert text_component.font_size == 24, f"Expected 24, got {text_component.font_size}"
    assert text_component.bold == True, f"Expected True, got {text_component.bold}"
    print(f"✅ 普通属性正确: font_size={text_component.font_size}, bold={text_component.bold}")
    
    # 修改响应式值
    set_count(100)
    assert text_component.text == 100, f"Expected 100, got {text_component.text}"
    print(f"✅ 响应式属性更新成功: {text_component.text}")
    
    # 普通属性不变
    assert text_component.font_size == 24, "font_size should not change"
    print(f"✅ 普通属性保持不变")
    
    print("✅ 测试通过\n")


def test_h_with_event_handler():
    """测试 h 函数正确处理事件处理器（不应被当作响应式）"""
    print("=" * 60)
    print("测试 4: h 函数 + 事件处理器")
    
    click_count = [0]  # 使用列表来在闭包中修改
    
    def on_click():
        click_count[0] += 1
    
    # ✅ on_click 是事件处理器，不应被当作响应式
    button = h(Button, text="Click me", on_click=on_click)
    
    # 检查 on_click 是否正确设置（Button 使用 _click_callback）
    assert hasattr(button, '_click_callback'), "Button should have _click_callback"
    print(f"✅ 事件处理器正确设置")
    
    # 直接调用回调函数测试
    if hasattr(button, '_click_callback'):
        button._click_callback()
        assert click_count[0] == 1, f"Expected 1, got {click_count[0]}"
        print(f"✅ 事件处理器正常工作: click_count={click_count[0]}")
    
    print("✅ 测试通过\n")


def test_h_nested_components():
    """测试 h 函数嵌套组件"""
    print("=" * 60)
    print("测试 5: h 函数 + 嵌套组件")
    
    from tiny_gui.ui import Column, Row, SizedBox
    
    count, set_count = create_signal(0)
    
    # ✅ 嵌套的 h 调用
    column = h(Column,
        padding=20,
        children=[
            h(Text, text=count, font_size=18),
            h(SizedBox, height=10),
            h(Button, text="+1", on_click=lambda: set_count(count() + 1))
        ]
    )
    
    # 检查子组件
    assert len(column.children) == 3, f"Expected 3 children, got {len(column.children)}"
    print(f"✅ 子组件数量正确: {len(column.children)}")
    
    # 检查第一个子组件（Text）的响应式
    text_child = column.children[0]
    assert isinstance(text_child, Text), "First child should be Text"
    assert text_child.text == 0, f"Expected 0, got {text_child.text}"
    print(f"✅ 嵌套组件的响应式属性正确: {text_child.text}")
    
    # 修改信号
    set_count(5)
    assert text_child.text == 5, f"Expected 5, got {text_child.text}"
    print(f"✅ 嵌套组件的响应式属性更新成功: {text_child.text}")
    
    print("✅ 测试通过\n")


def run_all_tests():
    """运行所有测试"""
    print("\n🧪 开始测试 h 函数\n")
    
    try:
        test_h_with_reactive_text()
        test_h_with_computed()
        test_h_with_mixed_props()
        test_h_with_event_handler()
        test_h_nested_components()
        
        print("=" * 60)
        print("🎉 所有测试通过！")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        raise
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    run_all_tests()
