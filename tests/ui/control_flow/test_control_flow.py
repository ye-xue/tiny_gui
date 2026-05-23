"""测试控制流组件支持普通值和响应式值"""

from tiny_gui import create_signal, Text
from tiny_gui.ui.control_flow import Show, Visible


def test_show_with_boolean():
    """测试 Show 组件使用普通布尔值"""
    show_true = Show(when=True, child=Text(text="显示的内容"))
    show_true.mount()
    assert len(show_true._current_children) == 1, "when=True 时应该有1个子组件"

    show_false = Show(when=False, child=Text(text="隐藏的内容"))
    show_false.mount()
    assert len(show_false._current_children) == 0, "when=False 时应该没有子组件"


def test_show_with_reactive():
    """测试 Show 组件使用响应式信号"""
    show_flag, set_show = create_signal(True)

    show_comp = Show(when=show_flag, child=Text(text="响应式内容"))
    show_comp.mount()
    assert len(show_comp._current_children) == 1, "初始 show=True 应该有1个子组件"
    assert show_comp._is_reactive == True, "应该是响应式的"

    set_show(False)
    assert len(show_comp._current_children) == 0, "show=False 时应该没有子组件"

    set_show(True)
    assert len(show_comp._current_children) == 1, "show=True 时应该有1个子组件"


def test_visible_with_boolean():
    """测试 Visible 组件使用普通布尔值"""
    visible_true = Visible(when=True, child=Text(text="显示的内容"))
    visible_true.mount()
    assert len(visible_true.children) == 1, "应该有1个子组件"
    assert visible_true.children[0].visible == True, "子组件应该可见"

    visible_false = Visible(when=False, child=Text(text="隐藏的内容"))
    visible_false.mount()
    assert len(visible_false.children) == 1, "应该有1个子组件"
    assert visible_false.children[0].visible == False, "子组件应该不可见"


def test_visible_with_reactive():
    """测试 Visible 组件使用响应式信号"""
    show_flag, set_show = create_signal(True)

    visible_comp = Visible(when=show_flag, child=Text(text="响应式内容"))
    visible_comp.mount()
    assert len(visible_comp.children) == 1, "应该有1个子组件"
    assert visible_comp.children[0].visible == True, "子组件应该可见"
    assert visible_comp._is_reactive == True, "应该是响应式的"

    set_show(False)
    assert len(visible_comp.children) == 1, "应该有1个子组件（不会被销毁）"
    assert visible_comp.children[0].visible == False, "子组件应该不可见"

    set_show(True)
    assert len(visible_comp.children) == 1, "应该有1个子组件"
    assert visible_comp.children[0].visible == True, "子组件应该可见"


def test_mixed_usage():
    """测试混合使用普通值和响应式值"""
    show_static = Show(when=True, child=Text(text="静态显示"))

    dynamic_flag, _ = create_signal(True)
    show_dynamic = Show(when=dynamic_flag, child=Text(text="动态显示"))

    show_static.mount()
    show_dynamic.mount()

    assert len(show_static._current_children) == 1
    assert show_static._is_reactive == False
    assert len(show_dynamic._current_children) == 1
    assert show_dynamic._is_reactive == True
