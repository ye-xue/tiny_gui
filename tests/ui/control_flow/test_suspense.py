"""Suspense 组件测试

覆盖：pending 进入切 fallback、完成切回、嵌套边界归属（最近优先）、
fallback 期间子组件已卸载（无僵尸订阅）、source 重拉再次进入 fallback、
类组件子树（on_mount 期读取）注册到边界。
"""

from tiny_gui import create_memo, create_signal
from tiny_gui.core import create_resource
from tiny_gui.ui import Column
from tiny_gui.ui.control_flow import Suspense
from tiny_gui.ui.display.text import Text


class FakeScheduler:
    """手动驱动的调度器：捕获任务，由测试显式完成/失败"""

    def __init__(self):
        self.jobs = []

    def submit(self, work, on_success, on_error):
        self.jobs.append((work, on_success, on_error))

    def __len__(self):
        return len(self.jobs)

    def complete(self, value, index=0):
        _, on_success, _ = self.jobs.pop(index)
        on_success(value)

    def fail(self, exc, index=0):
        _, _, on_error = self.jobs.pop(index)
        on_error(exc)


def _child_text(boundary):
    return boundary._current_children[0].text


def test_pending_shows_fallback_then_rebuilds_child():
    """resource pending → fallback；完成后重建 child"""
    sched = FakeScheduler()
    data, _ = create_resource(lambda _: "x", scheduler=sched.submit)

    s = Suspense(
        fallback=lambda: Text(text="loading"),
        child=lambda: Text(text=create_memo(lambda: f"value={data()}")),
    )
    s.mount()

    assert s._showing == "fallback"
    assert _child_text(s) == "loading"

    sched.complete("done")
    assert s._showing == "child"
    assert _child_text(s) == "value=done"


def test_no_resource_shows_child_directly():
    """child 内无 pending resource：直接显示 child，不走 fallback"""
    s = Suspense(fallback=lambda: Text(text="loading"), child=lambda: Text(text="content"))
    s.mount()

    assert s._showing == "child"
    assert _child_text(s) == "content"


def test_fallback_none_hides_while_pending():
    """fallback=None：pending 期间整体隐藏，完成后显示 child"""
    sched = FakeScheduler()
    data, _ = create_resource(lambda _: "x", scheduler=sched.submit)

    s = Suspense(child=lambda: Text(text=create_memo(lambda: str(data()))))
    s.mount()

    assert s.visible is False
    assert s._current_children == []

    sched.complete("v")
    assert s.visible is True
    assert _child_text(s) == "v"


def test_unmounted_child_has_no_zombie_subscription():
    """fallback 期间首次构建的 child 已卸载：不再响应 resource 更新"""
    sched = FakeScheduler()
    data, controls = create_resource(lambda _: "x", scheduler=sched.submit)

    created = []

    def build_child():
        child = Text(text=create_memo(lambda: f"{data()}"))
        created.append(child)
        return child

    s = Suspense(fallback=lambda: Text(text="loading"), child=build_child)
    s.mount()

    assert len(created) == 1, "首次构建已发生（用于注册 pending）"
    first = created[0]

    sched.complete("v1")
    assert len(created) == 2, "完成后重建 child"
    assert _child_text(s) == "v1"

    # 更新 resource 值：已卸载的首次构建物不得再更新
    controls.mutate("v2")
    assert first.text == "None", "已卸载 child 不应响应（无僵尸订阅）"
    assert _child_text(s) == "v2"


def test_nested_boundaries_nearest_first():
    """嵌套 Suspense：内层 pending 只切内层 fallback，外层不受影响"""
    outer_sched = FakeScheduler()
    inner_sched = FakeScheduler()
    outer_data, _ = create_resource(lambda _: "outer", scheduler=outer_sched.submit)
    inner_data, _ = create_resource(lambda _: "inner", scheduler=inner_sched.submit)

    inner = Suspense(
        fallback=lambda: Text(text="inner-loading"),
        child=lambda: Text(text=create_memo(lambda: f"inner={inner_data()}")),
    )
    outer = Suspense(
        fallback=lambda: Text(text="outer-loading"),
        child=lambda: Column(
            children=[
                Text(text=create_memo(lambda: f"outer={outer_data()}")),
                inner,
            ]
        ),
    )
    outer.mount()

    # 外层也 pending：外层优先显示 fallback（内层尚未构建）
    assert outer._showing == "fallback"
    outer_sched.complete("outer")
    assert outer._showing == "child"

    # 外层完成后构建内层：内层 pending → 内层 fallback，外层保持 child
    assert inner._showing == "fallback"
    assert outer._current_children[0]._children[1]._current_children[0].text == "inner-loading"

    inner_sched.complete("inner")
    assert inner._showing == "child"
    assert outer._showing == "child"
    assert inner._current_children[0].text == "inner=inner"


def test_source_refetch_reenters_fallback():
    """source 变化触发重拉：已追踪的边界再次切回 fallback，完成后重建"""
    sched = FakeScheduler()
    selected, set_selected = create_signal(1)
    data, _ = create_resource(lambda v: f"item-{v}", source=selected, scheduler=sched.submit)

    s = Suspense(
        fallback=lambda: Text(text="loading"),
        child=lambda: Text(text=create_memo(lambda: str(data()))),
    )
    s.mount()
    sched.complete("item-1")
    assert _child_text(s) == "item-1"

    set_selected(2)  # 触发重拉 → resource 进入 pending → 边界通知
    assert s._showing == "fallback", "重拉应再次进入 fallback"
    assert _child_text(s) == "loading"

    sched.complete("item-2")
    assert s._showing == "child"
    assert _child_text(s) == "item-2"


def test_unmount_clears_pending_and_children():
    """unmount 清理子组件与 pending 集合"""
    sched = FakeScheduler()
    data, _ = create_resource(lambda _: "x", scheduler=sched.submit)

    s = Suspense(fallback=lambda: Text(text="loading"), child=lambda: Text(text="content"))
    s.mount()
    assert s._current_children != []

    s.unmount()
    assert s._current_children == []
    assert s._pending_resources == set()

    # 完成后台请求不应触发已卸载边界的重建
    sched.complete("late")
    assert s._current_children == []


def test_class_component_subtree_registers_with_boundary():
    """类组件子树：on_mount（mount 期）读取的 resource 也注册到边界（挂载作用域）"""
    sched = FakeScheduler()
    data, _ = create_resource(lambda _: "x", scheduler=sched.submit)

    class Content(Text):
        def __init__(self, **kwargs):
            super().__init__(text="", **kwargs)

        def on_mount(self):
            # on_mount 在子树 mount 期间执行（而非 builder 直接构造期）：
            # memo 绑定立即求值 → 读取 resource
            self.text = create_memo(lambda: f"value={data()}")

    s = Suspense(fallback=lambda: Text(text="loading"), child=lambda: Content())
    s.mount()

    assert s._showing == "fallback", "on_mount 子树 pending 应注册到边界"

    sched.complete("done")
    assert s._showing == "child"
    assert s._current_children[0].text == "value=done"


def test_fallback_subtree_registers_with_boundary():
    """fallback 子树：mount 期读取的 resource 也注册（不重入、状态一致）"""
    child_sched = FakeScheduler()
    fallback_sched = FakeScheduler()
    data, _ = create_resource(lambda _: "x", scheduler=child_sched.submit)
    extra, _ = create_resource(lambda _: "y", scheduler=fallback_sched.submit)

    class Loading(Text):
        def __init__(self, **kwargs):
            super().__init__(text="", **kwargs)

        def on_mount(self):
            self.text = create_memo(lambda: f"pending={extra()}")

    s = Suspense(
        fallback=lambda: Loading(),
        child=lambda: Text(text=create_memo(lambda: f"value={data()}")),
    )
    s.mount()

    assert s._showing == "fallback"
    assert len(s._pending_resources) == 2, "child pending + fallback pending 均注册"

    child_sched.complete("done")
    assert s._showing == "fallback", "fallback 自身读取的资源仍 pending"

    fallback_sched.complete("done2")
    assert s._showing == "child"
    assert _child_text(s) == "value=done"
