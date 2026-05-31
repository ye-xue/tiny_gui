"""
测试 Show 组件 deepcopy 后响应式绑定重建

核心问题：
  Show 组件在条件从 false→true 时，通过 copy.deepcopy(template) 重建子组件。
  但 deepcopy 无法正确复制响应式绑定（bind 创建的 effect 闭包），
  导致新子组件丢失响应式更新能力——信号变化时子组件属性不会跟着变。

修复方案：
  1. Component 基类新增 _reactive_getter_map，记录每个属性绑定的原始响应式 getter
  2. Show._create_children 在 deepcopy 后调用 _rebind_reactive_props，
     根据模板的 _reactive_getter_map 重新在新子组件上建立响应式绑定

以下每个测试对应修复中的一个关键环节，确保该环节不会退化。
"""

from tiny_gui import create_signal, create_computed
from tiny_gui.ui.control_flow import Show
from tiny_gui.ui.display.text import Text
from tiny_gui.ui import Column


def test_show_reactive_prop_updates_after_hide_show_cycle():
    """
    【核心回归测试】Show 隐藏再显示后，子组件的响应式属性必须仍能更新

    为什么需要这个测试：
      这是用户报告的原始 bug 的直接复现。Show 组件条件为 false 时会销毁子组件
      （调用 unmount 清理响应式订阅），条件为 true 时通过 deepcopy 重建。
      修复前，deepcopy 出来的新子组件丢失了响应式绑定，导致信号变化时
      子组件的 text 属性不会更新。这个测试直接验证修复是否有效。
    """
    counter, set_counter = create_signal(0)
    counter_text = create_computed(lambda: f"Count: {counter()}")
    show_flag, set_show = create_signal(True)

    show_comp = Show(when=show_flag, child=Text(text=counter_text))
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
    assert new_child.text == "Count: 5", (
        "隐藏再显示后，响应式绑定必须仍然有效——"
        "这是原始 bug：deepcopy 丢失绑定导致此处不会更新"
    )


def test_show_computed_prop_updates_after_hide_show_cycle():
    """
    【核心回归测试】使用 create_computed 作为 Show 子组件属性，隐藏再显示后仍能更新

    为什么需要这个测试：
      demo_visible.py 中的 show_counter_text 就是 create_computed 的返回值。
      Computed getter 和 Signal getter 一样有 _is_reactive_getter 标识，
      但内部实现不同（ComputedNode vs SignalNode）。需要单独验证 Computed
      在 Show 重建后也能正确重新绑定。
    """
    counter, set_counter = create_signal(0)
    label = create_computed(lambda: f"计数: {counter()}")
    flag, set_flag = create_signal(True)

    show_comp = Show(when=flag, child=Text(text=label))
    show_comp.mount()

    set_counter(10)
    assert show_comp._current_children[0].text == "计数: 10"

    set_flag(False)
    set_flag(True)

    set_counter(20)
    assert show_comp._current_children[0].text == "计数: 20", (
        "Computed 绑定在 Show 重建后必须仍然有效"
    )


def test_reactive_getter_map_records_getter_on_bind():
    """
    【基础机制测试】设置响应式属性时，_reactive_getter_map 应记录原始 getter

    为什么需要这个测试：
      _reactive_getter_map 是修复的核心数据结构。Show 重建子组件时，
      需要从模板的 _reactive_getter_map 中读取原始 getter，才能在新子组件上
      重新调用 setattr(child, prop_name, getter) 建立绑定。
      如果 _reactive_getter_map 没有正确记录 getter，_rebind_reactive_props
      就无法工作。
    """
    sig, set_sig = create_signal("hello")
    comp = Text(text=sig)

    assert "text" in comp._reactive_getter_map, "响应式属性应被记录到 getter_map"
    assert comp._reactive_getter_map["text"] is sig, "应记录原始 getter 函数"


def test_reactive_getter_map_cleared_on_static_set():
    """
    【基础机制测试】设置普通值时，_reactive_getter_map 应清除对应条目

    为什么需要这个测试：
      当属性从响应式值切换为普通值时，_reactive_getter_map 必须清除对应条目。
      否则 _rebind_reactive_props 会错误地在新组件上重新绑定一个
      已经不再是响应式的属性，导致不可预期的行为。
    """
    sig, set_sig = create_signal("hello")
    comp = Text(text=sig)

    assert "text" in comp._reactive_getter_map

    comp.text = "static value"

    assert "text" not in comp._reactive_getter_map, (
        "设置为普通值后，getter_map 中不应再保留该属性的 getter"
    )
    assert comp.text == "static value"


def test_reactive_getter_map_multiple_props():
    """
    【基础机制测试】多个响应式属性应全部记录在 _reactive_getter_map

    为什么需要这个测试：
      一个组件可能同时有多个响应式属性（如 text 和 max_width）。
      _rebind_reactive_props 需要遍历 _reactive_getter_map 重新绑定所有属性，
      如果只记录了部分属性，其他属性的响应式绑定就会丢失。
    """
    text_sig, set_text = create_signal("hello")
    width_sig, set_width = create_signal(200)
    comp = Text(text=text_sig, max_width=width_sig)

    assert "text" in comp._reactive_getter_map
    assert "max_width" in comp._reactive_getter_map
    assert comp._reactive_getter_map["text"] is text_sig
    assert comp._reactive_getter_map["max_width"] is width_sig


def test_rebind_reactive_props_after_deepcopy():
    """
    【内部方法测试】_rebind_reactive_props 应在 deepcopy 后重新建立响应式绑定

    为什么需要这个测试：
      _rebind_reactive_props 是修复的关键方法。deepcopy 后的新组件
      _reactive_binding_map 中存的是模板的旧 effect 闭包（指向模板组件），
      信号变化时只会更新模板，不会更新新组件。_rebind_reactive_props 的职责是：
      1. 清除新组件的无效绑定
      2. 根据模板的 _reactive_getter_map 重新 setattr，触发 wrapped_setter
         重新调用 bind() 创建绑定到新组件的 effect
      此测试直接验证这个方法的行为。
    """
    import copy

    sig, set_sig = create_signal("original")
    template = Text(text=sig)

    copied = copy.deepcopy(template)

    assert copied.text == "original", "deepcopy 应复制当前值"

    set_sig("changed")
    assert copied.text == "original", (
        "deepcopy 出来的组件不应响应信号变化（绑定指向模板）"
    )

    show = Show()
    show._rebind_reactive_props(copied, template)

    assert copied.text == "changed", "rebind 后应反映当前信号值"

    set_sig("updated again")
    assert copied.text == "updated again", (
        "rebind 后信号变化应能更新新组件的属性"
    )


def test_show_nested_children_reactive_after_rebuild():
    """
    【递归绑定测试】Show 子组件内部嵌套的组件，响应式绑定在重建后仍应有效

    为什么需要这个测试：
      _rebind_reactive_props 是递归实现的，会遍历子组件树。
      如果 Show 的 child 是一个容器组件（如 Column），其内部子组件
      也可能有响应式属性。递归遍历确保深层嵌套的组件也不会丢失绑定。
      如果递归逻辑有误（比如只处理了顶层组件），深层组件的绑定就会丢失。
    """
    counter, set_counter = create_signal(0)
    text1 = create_computed(lambda: f"First: {counter()}")
    text2 = create_computed(lambda: f"Second: {counter()}")
    flag, set_flag = create_signal(True)

    inner_column = Column(children=[
        Text(text=text1),
        Text(text=text2),
    ])
    show_comp = Show(when=flag, child=inner_column)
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
    """
    【稳定性测试】多次隐藏/显示循环后，响应式绑定仍应正常工作

    为什么需要这个测试：
      每次 Show 条件从 false→true 都会 deepcopy 并 rebind。
      如果 rebind 过程中有资源泄漏（比如旧的 effect 没有正确清理），
      多次循环后可能会出现内存泄漏或 effect 堆积。
      此测试验证多次循环后功能仍然正确，且不会出现 effect 堆积
      （每次重建后新组件的 _reactive_subscriptions 数量应保持稳定）。
    """
    counter, set_counter = create_signal(0)
    counter_text = create_computed(lambda: f"Count: {counter()}")
    flag, set_flag = create_signal(True)

    show_comp = Show(when=flag, child=Text(text=counter_text))
    show_comp.mount()

    for i in range(1, 6):
        set_flag(False)
        set_flag(True)
        set_counter(i * 10)
        child = show_comp._current_children[0]
        assert child.text == f"Count: {i * 10}", (
            f"第 {i} 次隐藏/显示后响应式绑定应正常"
        )

    final_child = show_comp._current_children[0]
    assert len(final_child._reactive_subscriptions) <= 2, (
        "多次重建后不应出现 effect 堆积"
    )


def test_show_static_prop_unaffected_by_rebind():
    """
    【边界测试】非响应式属性在 rebind 后不应被影响

    为什么需要这个测试：
      _rebind_reactive_props 只处理 _reactive_getter_map 中记录的属性。
      如果组件同时有响应式属性和普通属性（如 font_size=16），
      rebind 不应该干扰普通属性的值。如果 rebind 逻辑有误
      （比如错误地重置了所有属性），普通属性就会被破坏。
    """
    counter, set_counter = create_signal(0)
    counter_text = create_computed(lambda: f"Count: {counter()}")
    flag, set_flag = create_signal(True)

    show_comp = Show(when=flag, child=Text(text=counter_text, font_size=20))
    show_comp.mount()

    set_flag(False)
    set_flag(True)

    child = show_comp._current_children[0]
    assert child.font_size == 20, "普通属性在 rebind 后应保持不变"
    assert child.text == "Count: 0"

    set_counter(1)
    assert child.text == "Count: 1", "响应式属性在 rebind 后应正常更新"
