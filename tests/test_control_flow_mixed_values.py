"""
测试控制流组件支持普通值和响应式值
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from tiny_gui import create_signal, Text
from tiny_gui.ui.control_flow import Show, Visible


def test_show_with_boolean():
    """测试 Show 组件使用普通布尔值"""
    print("=" * 70)
    print("测试1: Show 组件 - 普通布尔值")
    print("=" * 70)
    
    # 测试 when=True
    print("\n🔹 测试 when=True")
    show_true = Show(when=True, child=Text(text="显示的内容"))
    show_true.mount()
    print(f"   子组件数量: {len(show_true._current_children)}")
    assert len(show_true._current_children) == 1, "应该有1个子组件"
    print(f"   ✅ when=True 时，子组件被创建")
    
    # 测试 when=False
    print("\n🔹 测试 when=False")
    show_false = Show(when=False, child=Text(text="隐藏的内容"))
    show_false.mount()
    print(f"   子组件数量: {len(show_false._current_children)}")
    assert len(show_false._current_children) == 0, "应该没有子组件"
    print(f"   ✅ when=False 时，子组件未被创建")
    
    print("\n✅ Show 组件普通布尔值测试通过\n")


def test_show_with_reactive():
    """测试 Show 组件使用响应式信号"""
    print("=" * 70)
    print("测试2: Show 组件 - 响应式信号")
    print("=" * 70)
    
    # 创建响应式信号
    show_flag, set_show = create_signal(True)
    
    print("\n🔹 初始状态: show=True")
    show_comp = Show(
        when=show_flag,  # 直接传入 Signal getter
        child=Text(text="响应式内容")
    )
    show_comp.mount()
    print(f"   子组件数量: {len(show_comp._current_children)}")
    assert len(show_comp._current_children) == 1, "应该有1个子组件"
    print(f"   是否响应式: {show_comp._is_reactive}")
    assert show_comp._is_reactive == True, "应该是响应式的"
    
    # 切换为 false
    print("\n🔹 切换为 show=False")
    set_show(False)
    print(f"   子组件数量: {len(show_comp._current_children)}")
    assert len(show_comp._current_children) == 0, "应该没有子组件"
    print(f"   ✅ 响应式更新生效，子组件被销毁")
    
    # 再次切换为 true
    print("\n🔹 再次切换为 show=True")
    set_show(True)
    print(f"   子组件数量: {len(show_comp._current_children)}")
    assert len(show_comp._current_children) == 1, "应该有1个子组件"
    print(f"   ✅ 响应式更新生效，子组件被重新创建")
    
    print("\n✅ Show 组件响应式信号测试通过\n")


def test_visible_with_boolean():
    """测试 Visible 组件使用普通布尔值"""
    print("=" * 70)
    print("测试3: Visible 组件 - 普通布尔值")
    print("=" * 70)
    
    # 测试 when=True
    print("\n🔹 测试 when=True")
    visible_true = Visible(when=True, child=Text(text="显示的内容"))
    visible_true.mount()
    print(f"   子组件数量: {len(visible_true.children)}")
    print(f"   子组件 visible: {visible_true.children[0].visible}")
    assert len(visible_true.children) == 1, "应该有1个子组件"
    assert visible_true.children[0].visible == True, "子组件应该可见"
    print(f"   ✅ when=True 时，子组件 visible=True")
    
    # 测试 when=False
    print("\n🔹 测试 when=False")
    visible_false = Visible(when=False, child=Text(text="隐藏的内容"))
    visible_false.mount()
    print(f"   子组件数量: {len(visible_false.children)}")
    print(f"   子组件 visible: {visible_false.children[0].visible}")
    assert len(visible_false.children) == 1, "应该有1个子组件"
    assert visible_false.children[0].visible == False, "子组件应该不可见"
    print(f"   ✅ when=False 时，子组件 visible=False")
    
    print("\n✅ Visible 组件普通布尔值测试通过\n")


def test_visible_with_reactive():
    """测试 Visible 组件使用响应式信号"""
    print("=" * 70)
    print("测试4: Visible 组件 - 响应式信号")
    print("=" * 70)
    
    # 创建响应式信号
    show_flag, set_show = create_signal(True)
    
    print("\n🔹 初始状态: show=True")
    visible_comp = Visible(
        when=show_flag,  # 直接传入 Signal getter
        child=Text(text="响应式内容")
    )
    visible_comp.mount()
    print(f"   子组件数量: {len(visible_comp.children)}")
    print(f"   子组件 visible: {visible_comp.children[0].visible}")
    assert len(visible_comp.children) == 1, "应该有1个子组件"
    assert visible_comp.children[0].visible == True, "子组件应该可见"
    print(f"   是否响应式: {visible_comp._is_reactive}")
    assert visible_comp._is_reactive == True, "应该是响应式的"
    
    # 切换为 false
    print("\n🔹 切换为 show=False")
    set_show(False)
    print(f"   子组件数量: {len(visible_comp.children)}")
    print(f"   子组件 visible: {visible_comp.children[0].visible}")
    assert len(visible_comp.children) == 1, "应该有1个子组件（不会被销毁）"
    assert visible_comp.children[0].visible == False, "子组件应该不可见"
    print(f"   ✅ 响应式更新生效，子组件 visible=False（但未销毁）")
    
    # 再次切换为 true
    print("\n🔹 再次切换为 show=True")
    set_show(True)
    print(f"   子组件数量: {len(visible_comp.children)}")
    print(f"   子组件 visible: {visible_comp.children[0].visible}")
    assert len(visible_comp.children) == 1, "应该有1个子组件"
    assert visible_comp.children[0].visible == True, "子组件应该可见"
    print(f"   ✅ 响应式更新生效，子组件 visible=True")
    
    print("\n✅ Visible 组件响应式信号测试通过\n")


def test_mixed_usage():
    """测试混合使用普通值和响应式值"""
    print("=" * 70)
    print("测试5: 混合使用普通值和响应式值")
    print("=" * 70)
    
    # 创建多个组件
    show_static = Show(when=True, child=Text(text="静态显示"))
    
    # 创建响应式信号
    dynamic_flag, _ = create_signal(True)
    show_dynamic = Show(
        when=dynamic_flag,  # 直接传入 Signal getter
        child=Text(text="动态显示")
    )
    
    show_static.mount()
    show_dynamic.mount()
    
    print(f"\n🔹 Show 静态组件:")
    print(f"   子组件数量: {len(show_static._current_children)}")
    print(f"   是否响应式: {show_static._is_reactive}")
    
    print(f"\n🔹 Show 动态组件:")
    print(f"   子组件数量: {len(show_dynamic._current_children)}")
    print(f"   是否响应式: {show_dynamic._is_reactive}")
    
    assert len(show_static._current_children) == 1
    assert show_static._is_reactive == False
    assert len(show_dynamic._current_children) == 1
    assert show_dynamic._is_reactive == True
    
    print("\n✅ 混合使用测试通过\n")


if __name__ == "__main__":
    try:
        test_show_with_boolean()
        test_show_with_reactive()
        test_visible_with_boolean()
        test_visible_with_reactive()
        test_mixed_usage()
        
        print("=" * 70)
        print("🎉 所有测试通过！")
        print("=" * 70)
        print("\n总结:")
        print("  ✅ Show 组件支持普通布尔值和响应式信号")
        print("  ✅ Visible 组件支持普通布尔值和响应式信号")
        print("  ✅ 普通值：直接判断，无额外开销")
        print("  ✅ 响应式值：自动订阅，条件变化时更新")
        print("=" * 70)
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
