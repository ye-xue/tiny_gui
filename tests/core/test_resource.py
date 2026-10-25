"""create_resource 状态机测试

覆盖：状态流转 / source 变化重拉 / mutate / refetch / 后发先至竞态 /
error 写入 / unwrap 语义 / dispose 防泄漏 / 默认调度器后台线程回主线程。
"""

import logging
import threading

from tiny_gui.core import EventLoop, TaskPriority, create_effect, create_root, create_signal
from tiny_gui.core.resource import ResourceState, create_resource


class FakeScheduler:
    """手动驱动的调度器：捕获任务，由测试显式完成/失败（确定性、无线程）"""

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

    def run(self, index=0):
        work, on_success, on_error = self.jobs.pop(index)
        try:
            on_success(work())
        except Exception as exc:
            on_error(exc)


def test_initial_state_and_complete():
    """创建即进入 PENDING；完成后 COMPLETED 并写入值/清 loading"""
    sched = FakeScheduler()
    data, controls = create_resource(lambda _: "x", scheduler=sched.submit)

    assert data() is None
    assert data.loading() is True
    assert data.error() is None
    assert data.state == ResourceState.PENDING
    assert len(sched) == 1

    sched.complete("hello")

    assert data() == "hello"
    assert data.latest() == "hello"
    assert data.loading() is False
    assert data.state == ResourceState.COMPLETED


def test_initial_value_during_pending():
    """initial 参数在首次 pending 期间作为当前值"""
    sched = FakeScheduler()
    data, _ = create_resource(lambda _: [1], initial=[], scheduler=sched.submit)

    assert data() == []
    sched.complete([1, 2])
    assert data() == [1, 2]


def test_source_triggers_refetch_with_latest_value():
    """source 变化自动重拉，fetcher 收到最新 source 值"""
    sched = FakeScheduler()
    selected, set_selected = create_signal(1)
    seen = []

    def fetcher(value):
        seen.append(value)
        return f"item-{value}"

    data, _ = create_resource(fetcher, source=selected, scheduler=sched.submit)
    assert len(sched) == 1, "创建时立即以当前 source 值首拉"

    sched.run()
    assert seen == [1]
    assert data() == "item-1"

    set_selected(2)
    assert len(sched) == 1, "source 变化应重拉"
    assert data.loading() is True
    sched.run()
    assert seen == [1, 2]
    assert data() == "item-2"


def test_refetch_uses_last_source():
    """refetch 使用最近一次 source 值"""
    sched = FakeScheduler()
    selected, set_selected = create_signal(7)
    seen = []
    data, controls = create_resource(lambda v: seen.append(v) or v, source=selected, scheduler=sched.submit)

    sched.run()
    assert seen == [7]
    assert data() == 7

    controls.refetch()
    sched.run()
    assert seen == [7, 7]
    assert data() == 7


def test_last_request_wins():
    """后发先至竞态：过期请求（先发的）完成后被丢弃"""
    sched = FakeScheduler()
    data, controls = create_resource(lambda _: "x", scheduler=sched.submit)

    controls.refetch()  # 第二次请求（后发）
    assert len(sched) == 2

    sched.complete("stale", index=0)  # 先发的请求后完成 → 丢弃
    assert data() is None
    assert data.loading() is True

    sched.complete("fresh")
    assert data() == "fresh"
    assert data.loading() is False


def test_error_writes_error_node(caplog):
    """fetcher 异常写入 error 节点（不静默吞），旧值保留"""
    sched = FakeScheduler()
    data, controls = create_resource(lambda _: "v", initial="init", scheduler=sched.submit)
    exc = ValueError("boom")

    with caplog.at_level(logging.ERROR, logger="tiny_gui"):
        sched.fail(exc)

    assert data() == "init", "失败时保留旧值"
    assert data.error() is exc
    assert data.loading() is False
    assert data.state == ResourceState.FAILED
    assert any("Fetcher failed" in r.message for r in caplog.records)


def test_mutate_local_write_no_fetch():
    """mutate 本地写值：不触发 fetch，并作废在途请求结果（乐观更新）"""
    sched = FakeScheduler()
    data, controls = create_resource(lambda _: "v", scheduler=sched.submit)

    controls.mutate("local")

    assert data() == "local"
    assert data.loading() is False
    assert len(sched) == 1, "mutate 不应产生新请求"

    sched.complete("remote")
    assert data() == "local", "mutate 后在途旧请求结果应被丢弃"


def test_dispose_prevents_late_write_and_owner_cascade():
    """dispose（含 owner dispose 级联）后后台完成不再写值"""
    sched = FakeScheduler()
    holder = {}

    def setup():
        holder["pair"] = create_resource(lambda _: "v", scheduler=sched.submit)

    dispose = create_root(setup)
    data, _ = holder["pair"]
    assert data.loading() is True

    dispose()  # owner dispose → on_cleanup → resource.dispose()
    assert data.disposed is True

    sched.complete("late")
    assert data() is None, "dispose 后结果不得写入"


def test_loading_and_error_getters_are_reactive():
    """loading/error 是响应式 getter，可在 effect/memo 中订阅"""
    sched = FakeScheduler()
    data, _ = create_resource(lambda _: "v", scheduler=sched.submit)

    states = []
    create_effect(lambda: states.append((data.loading(), data.error())))

    assert states == [(True, None)]
    sched.complete("v")
    assert states == [(True, None), (False, None)]


def test_value_read_is_reactive():
    """resource() 读取可订阅（值变化触发 memo 重算）"""
    from tiny_gui.core import create_memo

    sched = FakeScheduler()
    data, _ = create_resource(lambda _: "v", scheduler=sched.submit)
    label = create_memo(lambda: f"value={data()}")

    assert label() == "value=None"
    sched.complete("done")
    assert label() == "value=done"


def test_default_scheduler_background_thread_returns_to_main_thread():
    """默认调度器：fetcher 在后台线程执行，结果经事件循环回主线程写入"""
    loop = EventLoop()
    main_ident = threading.get_ident()
    thread_ids = {}

    def fetcher(source):
        thread_ids["fetch"] = threading.get_ident()
        return 42

    # 后台完成会向事件循环投递写值回调：用 post_event 包装事件等待投递，
    # 再显式排空事件循环（不轮询 sleep）。包装必须早于 create_resource，
    # 否则快速 fetcher 可能在包装安装前完成投递。
    posted = threading.Event()
    original_post = loop.post_event

    def post_and_signal(callback, priority=TaskPriority.NORMAL):
        original_post(callback, priority)
        posted.set()

    loop.post_event = post_and_signal
    try:
        data, _ = create_resource(fetcher, event_loop=loop)
        assert data.loading() is True
        assert posted.wait(10), "后台任务应完成"
        loop.process_events()
    finally:
        loop.post_event = original_post

    assert data.state == ResourceState.COMPLETED, "后台任务应完成"
    assert data() == 42
    assert data.loading() is False
    assert thread_ids["fetch"] != main_ident, "fetcher 应在后台线程执行"


def test_create_resource_validates_arguments():
    """fetcher / source 类型校验（防拼写错误静默失败）"""
    import pytest

    with pytest.raises(TypeError):
        create_resource("not callable")  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        create_resource(lambda _: 1, source="not getter")  # type: ignore[arg-type]
