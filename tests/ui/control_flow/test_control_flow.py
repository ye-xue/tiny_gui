"""测试控制流组件支持普通值和响应式值"""

from tiny_gui import create_signal, create_computed, Text
from tiny_gui.ui.control_flow import Show, Visible, Match, ForEach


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

    set_show(False)
    assert len(show_comp._current_children) == 0, "show=False 时应该没有子组件"

    set_show(True)
    assert len(show_comp._current_children) == 1, "show=True 时应该有1个子组件"


def test_show_runtime_switch():
    """测试 Show 运行时在静态值与响应式值之间切换"""
    show_comp = Show(when=True, child=Text(text="内容"))
    show_comp.mount()
    assert len(show_comp._current_children) == 1

    # 静态值 → 响应式值
    show_flag, set_show = create_signal(False)
    show_comp.when = show_flag
    assert len(show_comp._current_children) == 0, "切换到响应式信号后应同步初始值"

    set_show(True)
    assert len(show_comp._current_children) == 1, "响应式更新应生效"

    # 响应式值 → 静态值
    show_comp.when = False
    assert len(show_comp._current_children) == 0, "切换回静态值应生效"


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

    set_show(False)
    assert len(visible_comp.children) == 1, "应该有1个子组件（不会被销毁）"
    assert visible_comp.children[0].visible == False, "子组件应该不可见"

    set_show(True)
    assert len(visible_comp.children) == 1, "应该有1个子组件"
    assert visible_comp.children[0].visible == True, "子组件应该可见"


def test_visible_runtime_switch():
    """测试 Visible 运行时在静态值与响应式值之间切换"""
    visible_comp = Visible(when=True, child=Text(text="内容"))
    visible_comp.mount()
    assert visible_comp.children[0].visible == True

    # 静态值 → 响应式值
    show_flag, set_show = create_signal(False)
    visible_comp.when = show_flag
    assert visible_comp.children[0].visible == False, "切换到响应式信号后应同步初始值"

    set_show(True)
    assert visible_comp.children[0].visible == True, "响应式更新应生效"

    # 响应式值 → 静态值
    visible_comp.when = False
    assert visible_comp.children[0].visible == False, "切换回静态值应生效"


def test_mixed_usage():
    """测试混合使用普通值和响应式值"""
    show_static = Show(when=True, child=Text(text="静态显示"))

    dynamic_flag, _ = create_signal(True)
    show_dynamic = Show(when=dynamic_flag, child=Text(text="动态显示"))

    show_static.mount()
    show_dynamic.mount()

    assert len(show_static._current_children) == 1
    assert len(show_dynamic._current_children) == 1


# ============================================================
# Match 测试
# ============================================================


def test_match_with_boolean():
    """测试 Match 组件使用普通布尔值"""
    m = Match(
        cases=[
            (False, [Text(text="条件1")]),
            (True, [Text(text="条件2")]),
        ]
    )
    m.mount()
    assert len(m._current_children) == 1, "应该匹配第二个分支"


def test_match_with_reactive():
    """测试 Match 组件使用响应式信号"""
    status, set_status = create_signal("A")

    is_a = create_computed(lambda: status() == "A")
    is_b = create_computed(lambda: status() == "B")

    m = Match(
        cases=[
            (is_a, [Text(text="分支A")]),
            (is_b, [Text(text="分支B")]),
            (None, [Text(text="默认")]),
        ]
    )
    m.mount()
    assert len(m._current_children) == 1, "初始应匹配分支A"
    assert m._current_children[0].text == "分支A"

    set_status("B")
    assert len(m._current_children) == 1, "切换后应匹配分支B"
    assert m._current_children[0].text == "分支B"

    set_status("C")
    assert len(m._current_children) == 1, "无匹配时应走 else 分支"
    assert m._current_children[0].text == "默认"


def test_match_runtime_switch():
    """测试 Match 运行时在静态值与响应式值之间切换"""
    m = Match(
        cases=[
            (True, [Text(text="静态分支")]),
        ]
    )
    m.mount()
    assert m._current_children[0].text == "静态分支"

    # 静态值 → 响应式值
    status, set_status = create_signal("A")
    is_a = create_computed(lambda: status() == "A")
    is_b = create_computed(lambda: status() == "B")

    m.cases = [
        (is_a, [Text(text="响应式A")]),
        (is_b, [Text(text="响应式B")]),
    ]
    assert m._current_children[0].text == "响应式A", "切换到响应式后应同步初始值"

    set_status("B")
    assert m._current_children[0].text == "响应式B", "响应式更新应生效"

    # 响应式值 → 静态值
    m.cases = [(False, [Text(text="不匹配")]), (None, [Text(text="静态默认")])]
    assert m._current_children[0].text == "静态默认", "切换回静态值应生效"


# ============================================================
# ForEach 测试
# ============================================================


def test_foreach_with_list():
    """测试 ForEach 组件使用普通列表"""
    f = ForEach(
        each=["A", "B", "C"],
        render=lambda item: Text(text=item),
    )
    f.mount()
    assert len(f.children) == 3, "应该有3个子组件"


def test_foreach_with_reactive():
    """测试 ForEach 组件使用响应式信号"""
    items, set_items = create_signal(["A", "B"])

    f = ForEach(
        each=items,
        render=lambda item: Text(text=item),
        key=lambda item: item,
    )
    f.mount()
    assert len(f.children) == 2, "初始应有2个子组件"

    set_items(["A", "B", "C"])
    assert len(f.children) == 3, "添加项后应有3个子组件"

    set_items(["A"])
    assert len(f.children) == 1, "移除项后应有1个子组件"


def test_foreach_runtime_switch():
    """测试 ForEach 运行时在静态列表与响应式列表之间切换"""
    f = ForEach(
        each=["A", "B"],
        render=lambda item: Text(text=item),
        key=lambda item: item,
    )
    f.mount()
    assert len(f.children) == 2

    # 静态列表 → 响应式列表
    items, set_items = create_signal(["X", "Y", "Z"])
    f.each = items
    assert len(f.children) == 3, "切换到响应式后应同步初始值"
    assert f.children[0].text == "X"

    set_items(["X", "Y"])
    assert len(f.children) == 2, "响应式更新应生效"

    # 响应式列表 → 静态列表
    f.each = ["1", "2"]
    assert len(f.children) == 2, "切换回静态列表应生效"
    assert f.children[0].text == "1"
