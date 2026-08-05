"""测试控制流组件支持普通值和响应式值"""

import pytest

from tiny_gui import create_computed, create_signal
from tiny_gui.ui import Column, Text
from tiny_gui.ui.control_flow import ForEach, Match, Show, Visible


def test_show_with_boolean():
    """测试 Show 组件使用普通布尔值"""
    show_true = Show(when=True, builder=lambda: Text(text="显示的内容"))
    show_true.mount()
    assert len(show_true._current_children) == 1, "when=True 时应该有1个子组件"

    show_false = Show(when=False, builder=lambda: Text(text="隐藏的内容"))
    show_false.mount()
    assert len(show_false._current_children) == 0, "when=False 时应该没有子组件"


def test_show_with_reactive():
    """测试 Show 组件使用响应式信号"""
    show_flag, set_show = create_signal(True)

    show_comp = Show(when=show_flag, builder=lambda: Text(text="响应式内容"))
    show_comp.mount()
    assert len(show_comp._current_children) == 1, "初始 show=True 应该有1个子组件"

    set_show(False)
    assert len(show_comp._current_children) == 0, "show=False 时应该没有子组件"

    set_show(True)
    assert len(show_comp._current_children) == 1, "show=True 时应该有1个子组件"


def test_show_runtime_switch():
    """测试 Show 运行时在静态值与响应式值之间切换"""
    show_comp = Show(when=True, builder=lambda: Text(text="内容"))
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
    assert visible_true.children[0].visible, "子组件应该可见"

    visible_false = Visible(when=False, child=Text(text="隐藏的内容"))
    visible_false.mount()
    assert len(visible_false.children) == 1, "应该有1个子组件"
    assert not visible_false.children[0].visible, "子组件应该不可见"


def test_visible_with_reactive():
    """测试 Visible 组件使用响应式信号"""
    show_flag, set_show = create_signal(True)

    visible_comp = Visible(when=show_flag, child=Text(text="响应式内容"))
    visible_comp.mount()
    assert len(visible_comp.children) == 1, "应该有1个子组件"
    assert visible_comp.children[0].visible, "子组件应该可见"

    set_show(False)
    assert len(visible_comp.children) == 1, "应该有1个子组件（不会被销毁）"
    assert not visible_comp.children[0].visible, "子组件应该不可见"

    set_show(True)
    assert len(visible_comp.children) == 1, "应该有1个子组件"
    assert visible_comp.children[0].visible, "子组件应该可见"


def test_visible_runtime_switch():
    """测试 Visible 运行时在静态值与响应式值之间切换"""
    visible_comp = Visible(when=True, child=Text(text="内容"))
    visible_comp.mount()
    assert visible_comp.children[0].visible

    # 静态值 → 响应式值
    show_flag, set_show = create_signal(False)
    visible_comp.when = show_flag
    assert not visible_comp.children[0].visible, "切换到响应式信号后应同步初始值"

    set_show(True)
    assert visible_comp.children[0].visible, "响应式更新应生效"

    # 响应式值 → 静态值
    visible_comp.when = False
    assert not visible_comp.children[0].visible, "切换回静态值应生效"


def test_mixed_usage():
    """测试混合使用普通值和响应式值"""
    show_static = Show(when=True, builder=lambda: Text(text="静态显示"))

    dynamic_flag, _ = create_signal(True)
    show_dynamic = Show(when=dynamic_flag, builder=lambda: Text(text="动态显示"))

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
            (False, lambda: Text(text="条件1")),
            (True, lambda: Text(text="条件2")),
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
            (is_a, lambda: Text(text="分支A")),
            (is_b, lambda: Text(text="分支B")),
            (None, lambda: Text(text="默认")),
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
            (True, lambda: Text(text="静态分支")),
        ]
    )
    m.mount()
    assert m._current_children[0].text == "静态分支"

    # 静态值 → 响应式值
    status, set_status = create_signal("A")
    is_a = create_computed(lambda: status() == "A")
    is_b = create_computed(lambda: status() == "B")

    m.cases = [
        (is_a, lambda: Text(text="响应式A")),
        (is_b, lambda: Text(text="响应式B")),
    ]
    assert m._current_children[0].text == "响应式A", "切换到响应式后应同步初始值"

    set_status("B")
    assert m._current_children[0].text == "响应式B", "响应式更新应生效"

    # 响应式值 → 静态值
    m.cases = [(False, lambda: Text(text="不匹配")), (None, lambda: Text(text="静态默认"))]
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


# ============================================================
# ForEach 数据更新重渲染测试
# （不可变更新：key 相同但 item 引用变化 → 重渲染该项）
# ============================================================


def test_foreach_rerenders_item_when_replaced():
    """【核心】key 相同但 item 被替换为新对象时，应重新渲染该项

    对应 demo 场景：render 直接读取 item 字段（如 item['done']），
    更新数据时返回新 dict（不可变更新），ForEach 自动重渲染该项。
    """
    todos, set_todos = create_signal(
        [
            {"id": 1, "text": "A", "done": False},
            {"id": 2, "text": "B", "done": False},
        ]
    )

    f = ForEach(
        each=todos,
        key=lambda item: item["id"],
        render=lambda item: Text(text=f"{'✓' if item['done'] else '○'} {item['text']}"),
    )
    f.mount()

    assert f.children[0].text == "○ A"
    assert f.children[1].text == "○ B"

    # 不可变更新：id=1 替换为新 dict，id=2 保持原引用
    set_todos([{**t, "done": True} if t["id"] == 1 else t for t in todos()])

    assert f.children[0].text == "✓ A", "数据更新后该项应重新渲染"
    assert f.children[1].text == "○ B", "引用未变的项应保持原显示"


def test_foreach_rerenders_all_when_all_replaced():
    """所有 item 都被替换为新对象时，应全部重新渲染"""
    items, set_items = create_signal([{"id": 1, "name": "A"}, {"id": 2, "name": "B"}])

    f = ForEach(
        each=items,
        key=lambda item: item["id"],
        render=lambda item: Text(text=item["name"]),
    )
    f.mount()

    set_items([{"id": 1, "name": "A1"}, {"id": 2, "name": "B1"}])

    assert f.children[0].text == "A1"
    assert f.children[1].text == "B1"


def test_foreach_reuses_child_when_reference_unchanged():
    """key 相同且 item 引用未变时，应复用同一子组件实例（保留状态）"""
    items, set_items = create_signal([{"id": 1, "name": "A"}, {"id": 2, "name": "B"}])

    created = []

    def render_item(item):
        c = Text(text=item["name"])
        created.append(c)
        return c

    f = ForEach(each=items, key=lambda item: item["id"], render=render_item)
    f.mount()
    original_children = f.children.copy()
    assert len(created) == 2

    # 仅替换 id=2，id=1 引用未变
    set_items([items()[0], {**items()[1], "name": "B2"}])

    assert f.children[0] is original_children[0], "引用未变的项应复用原实例"
    assert f.children[1] is not original_children[1], "引用变化的项应重建"
    assert len(created) == 3, "应只创建 1 个新实例"
    assert f.children[0].text == "A"
    assert f.children[1].text == "B2"


# ============================================================
# Show builder 模式回归测试
# （原 test_show_reactive_rebind.py 迁移：deepcopy/rebind 机制已移除，
#   builder 模式下每次显示都重新调用 builder，响应式天然生效）
# ============================================================


def test_show_reactive_prop_updates_after_hide_show_cycle():
    """【核心回归】Show 隐藏再显示后，子组件的响应式属性必须仍能更新

    builder 模式下：每次显示都重新调用 builder() 构造新实例，
    builder 闭包捕获的 Signal getter 在 setattr 时重新建立绑定，
    因此响应式天然生效，无需 deepcopy 与重绑。
    """
    counter, set_counter = create_signal(0)
    counter_text = create_computed(lambda: f"Count: {counter()}")
    show_flag, set_show = create_signal(True)

    show_comp = Show(when=show_flag, builder=lambda: Text(text=counter_text))
    show_comp.mount()

    child = show_comp._current_children[0]
    assert child.text == "Count: 0"

    set_counter(1)
    assert child.text == "Count: 1", "显示状态下响应式更新应正常工作"

    set_show(False)
    assert len(show_comp._current_children) == 0

    set_show(True)
    new_child = show_comp._current_children[0]
    assert new_child.text == "Count: 1", "重新显示时应反映当前信号值"

    set_counter(5)
    assert new_child.text == "Count: 5", "隐藏再显示后，响应式绑定必须仍然有效"


def test_show_nested_children_reactive_after_rebuild():
    """【嵌套回归】Show 子组件是容器时，内部子组件的响应式绑定在重建后仍应有效

    builder 模式下：每次显示都重新构造整个 Column 子树，
    内部 Text 的响应式属性在构造时建立绑定，重建后自动生效。
    """
    counter, set_counter = create_signal(0)
    text1 = create_computed(lambda: f"First: {counter()}")
    text2 = create_computed(lambda: f"Second: {counter()}")
    flag, set_flag = create_signal(True)

    def build_column():
        return Column(
            children=[
                Text(text=text1),
                Text(text=text2),
            ]
        )

    show_comp = Show(when=flag, builder=build_column)
    show_comp.mount()

    set_counter(5)
    first_child = show_comp._current_children[0]._children[0]
    second_child = show_comp._current_children[0]._children[1]
    assert first_child.text == "First: 5"
    assert second_child.text == "Second: 5"

    set_flag(False)
    set_flag(True)

    set_counter(10)
    new_first = show_comp._current_children[0]._children[0]
    new_second = show_comp._current_children[0]._children[1]
    assert new_first.text == "First: 10", "嵌套子组件的响应式绑定在重建后应有效"
    assert new_second.text == "Second: 10", "嵌套子组件的响应式绑定在重建后应有效"


def test_show_multiple_hide_show_cycles():
    """【稳定性】多次隐藏/显示循环后，响应式绑定仍应正常工作"""
    counter, set_counter = create_signal(0)
    counter_text = create_computed(lambda: f"Count: {counter()}")
    flag, set_flag = create_signal(True)

    show_comp = Show(when=flag, builder=lambda: Text(text=counter_text))
    show_comp.mount()

    for i in range(1, 6):
        set_flag(False)
        set_flag(True)
        set_counter(i * 10)
        child = show_comp._current_children[0]
        assert child.text == f"Count: {i * 10}", f"第 {i} 次隐藏/显示后响应式绑定应正常"


def test_show_static_prop_unaffected_by_rebuild():
    """【边界】非响应式属性在重建后应保持不变"""
    counter, set_counter = create_signal(0)
    counter_text = create_computed(lambda: f"Count: {counter()}")
    flag, set_flag = create_signal(True)

    show_comp = Show(when=flag, builder=lambda: Text(text=counter_text, font_size=20))
    show_comp.mount()

    set_flag(False)
    set_flag(True)

    child = show_comp._current_children[0]
    assert child.font_size == 20, "普通属性在重建后应保持不变"
    assert child.text == "Count: 0"

    set_counter(1)
    assert child.text == "Count: 1", "响应式属性在重建后应正常更新"


# ============================================================
# builder 返回值类型校验
# ============================================================


def test_show_builder_must_return_component():
    """Show 的 builder 返回非 Component 时应立即抛 TypeError

    注意：仅覆盖 mount 时的静态路径与 create_effect 立即执行路径。
    信号变化触发的 effect 内抛错会被响应式系统 _safe_execute 捕获记日志
    （reactive.py 的设计，防止单 effect 失败中断同批通知），不在此测试范围。
    """
    # 返回字符串
    with pytest.raises(TypeError, match="Component"):
        Show(when=True, builder=lambda: "not a component").mount()

    # 返回列表（常见误用：以前支持，现在应报错）
    with pytest.raises(TypeError, match="Component"):
        Show(when=True, builder=lambda: [Text(text="x")]).mount()

    # 返回 None
    with pytest.raises(TypeError, match="Component"):
        Show(when=True, builder=lambda: None).mount()

    # 返回整数
    with pytest.raises(TypeError, match="Component"):
        Show(when=True, builder=lambda: 42).mount()


def test_match_builder_must_return_component():
    """Match 的 builder 返回非 Component（且非 None）时应立即抛 TypeError"""
    # 返回字符串
    with pytest.raises(TypeError, match="Component"):
        Match(cases=[(True, lambda: "not a component")]).mount()

    # 返回列表（常见误用）
    with pytest.raises(TypeError, match="Component"):
        Match(cases=[(True, lambda: [Text(text="x")])]).mount()

    # 返回整数
    with pytest.raises(TypeError, match="Component"):
        Match(cases=[(True, lambda: 42)]).mount()


def test_match_builder_must_return_component_reactive():
    """Match 响应式模式下 builder 返回非 Component 时应抛 TypeError"""
    status, set_status = create_signal("A")
    is_a = create_computed(lambda: status() == "A")
    m = Match(cases=[(is_a, lambda: "not a component")])
    with pytest.raises(TypeError, match="Component"):
        m.mount()


def test_match_builder_returning_none_means_no_match():
    """Match 的 builder 返回 None 视为'无匹配'，不报错且不创建子组件"""
    m = Match(cases=[(True, lambda: None)])
    m.mount()
    assert len(m._current_children) == 0, "builder 返回 None 时应无子组件"


def test_match_reactive_builder_returning_none_means_no_match():
    """Match 响应式模式下 builder 返回 None 视为'无匹配'，不报错"""
    status, set_status = create_signal("A")
    is_a = create_computed(lambda: status() == "A")
    m = Match(cases=[(is_a, lambda: None)])
    m.mount()
    assert len(m._current_children) == 0, "builder 返回 None 时应无子组件"
