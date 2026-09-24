"""函数组件（@component + Props）测试

覆盖：fn 恰好执行一次 / Props 惰性透传（父信号变 → 子 memo 更新，fn 不重跑）/
普通 callable 告警 / children thunk / unmount 清理生命周期 effect /
重挂载重建 / layout 约束透传 / 返回值校验。
"""

import logging

import pytest

from tiny_gui import create_effect, create_memo, create_signal
from tiny_gui.ui import BoxConstraints, Column, Row, Text, component


def test_fn_runs_once_and_internal_signal_updates_memo():
    """fn 只执行一次（setup）；内部信号更新经 memo 传播，不重跑 fn"""
    runs = []
    holder = {}

    @component
    def Counter(props):
        runs.append(1)
        count, set_count = create_signal(props.initial or 0)
        holder["set_count"] = set_count
        return Text(text=create_memo(lambda: f"{props.label}: {count()}"))

    c = Counter(label="计数", initial=3)
    c.mount()

    assert runs == [1], "fn 应恰好执行一次"
    assert c._current_children[0].text == "计数: 3"

    holder["set_count"](4)
    assert c._current_children[0].text == "计数: 4"
    assert runs == [1], "信号更新不应重跑 fn"


def test_props_lazy_passthrough_does_not_rerun_fn():
    """父信号变化经 Props 惰性读取透传到子 memo，父 fn 不重跑"""
    name, set_name = create_signal("A")
    runs = []

    @component
    def Label(props):
        runs.append(1)
        return Text(text=create_memo(lambda: f"name={props.name}"))

    c = Label(name=name)
    c.mount()
    assert c._current_children[0].text == "name=A"

    set_name("B")
    assert c._current_children[0].text == "name=B"
    assert runs == [1], "Props 惰性求值：父 fn 不应重跑"


def test_props_plain_callable_warns(caplog):
    """Props 读取普通 callable 时记录 warning 并原样返回"""
    holder = {}

    @component
    def Probe(props):
        holder["value"] = props.cb
        return Text(text="x")

    cb = lambda: 42  # noqa: E731
    with caplog.at_level(logging.WARNING, logger="tiny_gui"):
        c = Probe(cb=cb)
        c.mount()

    assert holder["value"] is cb, "普通 callable 应原样返回"
    assert any("普通 callable" in r.message for r in caplog.records)


def test_missing_prop_raises():
    """访问不存在的 props 属性给出明确错误"""

    @component
    def Comp(props):
        return Text(text=str(props.missing))  # type: ignore[attr-defined]

    c = Comp()
    with pytest.raises(AttributeError, match="missing"):
        c.mount()


def test_props_get_default_and_contains():
    """Props.get / in 语义"""
    seen = {}

    @component
    def Comp(props):
        seen["has"] = "a" in props
        seen["value"] = props.get("a", "默认")
        seen["missing"] = props.get("x", "默认")
        return Text(text="ok")

    c = Comp(a=1)
    c.mount()
    assert seen == {"has": True, "value": 1, "missing": "默认"}


def test_children_thunk():
    """children 子插槽 thunk：fn 内调用构建"""
    built = []

    @component
    def Panel(props):
        return Column(children=[Text(text=props.title), props.children()])

    c = Panel(title="标题", children=lambda: built.append(1) or Text(text="内容"))
    c.mount()

    column = c._current_children[0]
    assert column._children[0].text == "标题"
    assert column._children[1].text == "内容"
    assert built == [1]


def test_children_accepts_component_instance():
    """children 直接传 Component 时自动包装为 thunk"""

    @component
    def Panel(props):
        return Column(children=[props.children()])

    c = Panel(children=Text(text="直接传组件"))
    c.mount()
    assert c._current_children[0]._children[0].text == "直接传组件"


def test_unmount_cleans_lifecycle_effect():
    """fn 内 create_effect 归属组件生命周期：unmount 清理"""
    counter, set_counter = create_signal(0)
    seen = []

    @component
    def Watcher(props):
        create_effect(lambda: seen.append(counter()))
        return Text(text="w")

    c = Watcher()
    c.mount()
    assert seen == [0]

    set_counter(1)
    assert seen == [0, 1]

    c.unmount()
    set_counter(2)
    assert seen == [0, 1], "unmount 应清理 fn 内创建的生命周期 effect"


def test_remount_rebuilds_subtree():
    """重挂载：保留 fn + Props，再次 mount 重建子树"""
    runs = []

    @component
    def Comp(props):
        runs.append(1)
        return Text(text="ok")

    c = Comp()
    c.mount()
    first = c._current_children[0]

    c.unmount()
    assert c._current_children == []

    c.mount()
    assert runs == [1, 1], "重挂载应重新执行 fn"
    assert c._current_children[0] is not first
    assert c._current_children[0].text == "ok"


def test_layout_passes_constraints_through():
    """layout 直接透传父约束给 fn 返回的组件"""

    @component
    def Comp(props):
        return Text(text="content")

    c = Comp()
    c.mount()
    w, h = c.layout(BoxConstraints(0, 500, 0, 500))
    assert w > 0 and h > 0
    assert c._current_children[0].width == w


def test_fn_must_return_component():
    """fn 返回非 Component 抛 ValueError（防拼写错误静默失败）"""

    @component
    def Bad(props):
        return "not a component"

    c = Bad()
    with pytest.raises(ValueError, match="Component"):
        c.mount()


def test_factory_rejects_positional_args():
    """工厂只接受关键字参数"""

    @component
    def Comp(props):
        return Text(text="x")

    with pytest.raises(TypeError, match="关键字参数"):
        Comp(1)  # type: ignore[misc]


def test_component_decorator_rejects_non_callable():
    """@component 装饰非可调用对象时报错"""
    with pytest.raises(TypeError):
        component("not callable")  # type: ignore[arg-type]


def test_on_cleanup_in_fn_runs_at_unmount():
    """fn 内 on_cleanup 归属组件生命周期"""
    from tiny_gui.core import on_cleanup

    cleanups = []

    @component
    def Comp(props):
        on_cleanup(lambda: cleanups.append("cleanup"))
        return Text(text="x")

    c = Comp()
    c.mount()
    assert cleanups == []
    c.unmount()
    assert cleanups == ["cleanup"]


def test_function_component_composes():
    """函数组件嵌套组合：子组件（工厂结果）可作为父 fn 的返回树一部分"""
    runs = []

    @component
    def Child(props):
        runs.append("child")
        return Text(text=f"child-{props.n}")

    @component
    def Parent(props):
        runs.append("parent")
        return Row(children=[Child(n=1), Child(n=2)])

    parent = Parent()
    parent.mount()
    row = parent._current_children[0]
    assert [fc._current_children[0].text for fc in row._children] == ["child-1", "child-2"]
    assert runs == ["parent", "child", "child"]
