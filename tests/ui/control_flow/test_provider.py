"""Provider 上下文提供组件测试

覆盖：fn / on_mount / 各类 builder 读取 context、嵌套 Provider 内层优先、
晚到重建（Show/Switch/Dynamic/For/Suspense）、响应式 value、动态 add_child 继承、
Portal 子树继承、无 Provider 回落 default、参数校验。
"""

import pytest

from tiny_gui import create_context, create_memo, create_signal, use_context
from tiny_gui.core import create_resource
from tiny_gui.ui import Column, Text, Window
from tiny_gui.ui.control_flow import (
    Dynamic,
    For,
    Match,
    Portal,
    Provider,
    Show,
    Suspense,
    Switch,
)
from tiny_gui.ui.function_component import component


class FakeScheduler:
    """手动驱动的调度器：捕获任务，由测试显式完成"""

    def __init__(self):
        self.jobs = []

    def submit(self, work, on_success, on_error):
        self.jobs.append((work, on_success, on_error))

    def complete(self, value, index=0):
        _, on_success, _ = self.jobs.pop(index)
        on_success(value)


def test_provider_value_to_function_component():
    """函数组件 fn（setup）内读取 Provider 注入值"""
    Theme = create_context("light")
    seen = {}

    @component
    def Probe(props):
        seen["v"] = use_context(Theme)
        return Text(text="probe")

    Provider(context=Theme, value="dark", child=lambda: Probe()).mount()
    assert seen["v"] == "dark"


def test_use_context_default_without_provider():
    """无 Provider：返回 create_context 的 default"""
    Theme = create_context("light")
    seen = {}

    @component
    def Probe(props):
        seen["v"] = use_context(Theme)
        return Text(text="probe")

    Probe().mount()
    assert seen["v"] == "light"


def test_provider_value_to_class_component_on_mount():
    """类组件 on_mount 内读取 Provider 注入值"""
    Theme = create_context("light")

    class Probe(Text):
        def __init__(self, ctx, **kwargs):
            super().__init__(text="probe", **kwargs)
            self.ctx = ctx
            self.seen = None

        def on_mount(self):
            super().on_mount()
            self.seen = use_context(self.ctx)

    probe = Probe(Theme)
    Provider(context=Theme, value="dark", child=lambda: probe).mount()
    assert probe.seen == "dark"


def test_nested_provider_inner_wins():
    """嵌套 Provider：内层覆盖外层（各自读到最近值）"""
    Theme = create_context("light")
    middle_seen = {}
    leaf_seen = {}

    @component
    def Leaf(props):
        leaf_seen["v"] = use_context(Theme)
        return Text(text="leaf")

    @component
    def Middle(props):
        middle_seen["v"] = use_context(Theme)
        return Provider(context=Theme, value="inner", child=lambda: Leaf())

    Provider(context=Theme, value="outer", child=lambda: Middle()).mount()
    assert middle_seen["v"] == "outer"
    assert leaf_seen["v"] == "inner"


def test_show_late_rebuild_reads_context():
    """Show 晚到重建（mount 后 when 翻转）：builder 仍读到 context"""
    Theme = create_context("light")
    show, set_show = create_signal(False)
    seen = []

    @component
    def Probe(props):
        seen.append(use_context(Theme))
        return Text(text="probe")

    show_comp = Show(when=show, builder=lambda: Probe())
    Provider(context=Theme, value="dark", child=lambda: show_comp).mount()
    assert seen == [], "初始 when=False 不应构建"

    set_show(True)  # 脱离 mount 遍历的晚到重建
    assert seen == ["dark"]


def test_for_builder_reads_context():
    """For 每行 builder 读到 context；晚到数据新增同样正确"""
    Theme = create_context("light")
    items, set_items = create_signal([1, 2, 3])
    seen = []

    @component
    def ItemRow(props):
        seen.append((props.item, use_context(Theme)))
        return Text(text=str(props.item))

    for_comp = For(each=items, builder=lambda item: ItemRow(item=item))
    Provider(context=Theme, value="dark", child=lambda: for_comp).mount()
    assert seen == [(1, "dark"), (2, "dark"), (3, "dark")]

    seen.clear()
    set_items([1, 2, 3, 4])  # 晚到新增第 4 项
    assert seen == [(4, "dark")]


def test_switch_late_branch_reads_context():
    """Switch 分支晚到切换：新分支 builder 仍读到 context"""
    Theme = create_context("light")
    mode, set_mode = create_signal("a")
    seen = []

    @component
    def PageA(props):
        seen.append(("a", use_context(Theme)))
        return Text(text="a")

    @component
    def PageB(props):
        seen.append(("b", use_context(Theme)))
        return Text(text="b")

    switch_comp = Switch(
        cases=[
            Match(when=create_memo(lambda: mode() == "a"), builder=lambda: PageA()),
            Match(when=create_memo(lambda: mode() == "b"), builder=lambda: PageB()),
        ],
    )
    Provider(context=Theme, value="dark", child=lambda: switch_comp).mount()
    assert seen == [("a", "dark")]

    seen.clear()
    set_mode("b")
    assert seen == [("b", "dark")]


def test_dynamic_late_rebuild_reads_context():
    """Dynamic 类型晚到切换：新子树仍读到 context"""
    Theme = create_context("light")
    kind, set_kind = create_signal("a")
    seen = []

    @component
    def PageA(props):
        seen.append(("a", use_context(Theme)))
        return Text(text="a")

    @component
    def PageB(props):
        seen.append(("b", use_context(Theme)))
        return Text(text="b")

    components = {"a": PageA, "b": PageB}
    dynamic = Dynamic(component=create_memo(lambda: components[kind()]))
    Provider(context=Theme, value="dark", child=lambda: dynamic).mount()
    assert seen == [("a", "dark")]

    seen.clear()
    set_kind("b")
    assert seen == [("b", "dark")]


def test_suspense_rebuild_reads_context():
    """Suspense 晚到重建（resource 完成）：子树仍读到 context"""
    Theme = create_context("light")
    sched = FakeScheduler()
    data, _ = create_resource(lambda _: "x", scheduler=sched.submit)
    seen = []

    @component
    def Content(props):
        seen.append(use_context(Theme))
        return Text(text=create_memo(lambda: str(data())))

    suspense = Suspense(fallback=lambda: Text(text="loading"), child=lambda: Content())
    Provider(context=Theme, value="dark", child=lambda: suspense).mount()
    assert seen == ["dark"], "mount 构建时即注册 pending"

    sched.complete("done")  # 完成后重建
    assert seen == ["dark", "dark"]


def test_provider_value_update_visible_to_new_reads():
    """value 赋值更新：节点同步，后续 use_context（晚到重建）读到新值"""
    Theme = create_context("light")
    show, set_show = create_signal(False)
    reads = []

    @component
    def Probe(props):
        reads.append(use_context(Theme))
        return Text(text="probe")

    provider = Provider(
        context=Theme,
        value="dark",
        child=lambda: Show(when=show, builder=lambda: Probe()),
    )
    provider.mount()
    assert reads == []

    set_show(True)
    assert reads == ["dark"]

    provider.value = "light"
    set_show(False)
    set_show(True)
    assert reads[-1] == "light", "value 更新后新读取应看到新值"


def test_provider_reactive_value_via_binding():
    """value 传 Signal getter：绑定更新写回节点（新读取生效）"""
    Theme = create_context("light")
    theme, set_theme = create_signal("dark")
    show, set_show = create_signal(False)
    reads = []

    @component
    def Probe(props):
        reads.append(use_context(Theme))
        return Text(text="probe")

    Provider(
        context=Theme,
        value=theme,  # 响应式 getter：由包装 setter 自动绑定
        child=lambda: Show(when=show, builder=lambda: Probe()),
    ).mount()

    set_show(True)
    assert reads == ["dark"]

    set_theme("light")
    set_show(False)
    set_show(True)
    assert reads[-1] == "light"


def test_add_child_inherits_context():
    """运行期动态 add_child：新子树继承父组件 context"""
    Theme = create_context("light")
    seen = {}

    @component
    def Probe(props):
        seen["v"] = use_context(Theme)
        return Text(text="probe")

    column = Column(children=[])
    Provider(context=Theme, value="dark", child=lambda: column).mount()

    column.add_child(Probe())  # 挂载传播：子组件立即挂载
    assert seen["v"] == "dark"


def test_portal_child_reads_context():
    """Portal 子树（挂载到浮层栈）继承 context"""
    window = Window(title="provider-test", width=200, height=200)
    Theme = create_context("light")
    seen = {}

    @component
    def Probe(props):
        seen["v"] = use_context(Theme)
        return Text(text="probe")

    portal = Portal(child=Probe())
    provider = Provider(context=Theme, value="dark", child=lambda: portal)
    window.add_child(provider)
    provider.mount()

    assert window.overlay_stack.contains(portal.child)
    assert seen["v"] == "dark"


def test_provider_child_none_hides():
    """child=None：Provider 不显示（尺寸 0）"""
    provider = Provider(context=create_context())
    provider.mount()

    assert provider.visible is False
    assert provider.virtual_children == []


def test_provider_invalid_context_raises():
    """context 必须是 create_context 令牌"""
    with pytest.raises(TypeError, match="create_context"):
        Provider(context="not-a-context")  # type: ignore[arg-type]


def test_provider_child_setter_rebuilds_with_context():
    """child setter 切换 builder：新子树仍读到 context"""
    Theme = create_context("light")
    seen = []

    @component
    def ProbeA(props):
        seen.append(("a", use_context(Theme)))
        return Text(text="a")

    @component
    def ProbeB(props):
        seen.append(("b", use_context(Theme)))
        return Text(text="b")

    provider = Provider(context=Theme, value="dark", child=lambda: ProbeA())
    provider.mount()
    assert seen == [("a", "dark")]

    seen.clear()
    provider.child = lambda: ProbeB()
    assert seen == [("b", "dark")]
