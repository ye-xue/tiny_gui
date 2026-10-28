"""E2：fetch/resource 演示的 fetcher 只依赖入参，可在后台线程安全执行。

后台线程读取 Signal 会触发 "reactive system is main-thread only"，演示表现为
``[BACKGROUND] Task failed``。这些用例在真实线程中运行 fetcher，并验证故障标志
经 resource 的 source 驱动，而不是在 fetcher 内读取响应式状态。
"""

import threading

import pytest

from examples.core import demo_fetch_app, demo_resource
from tiny_gui.core import create_resource, create_root, create_signal

FLAKY_FETCHERS = [
    pytest.param(demo_fetch_app.fetch_flaky, id="demo_fetch_app"),
    pytest.param(demo_resource.fetch_flaky, id="demo_resource"),
]


@pytest.fixture(autouse=True)
def _skip_backend_sleep(monkeypatch):
    """fetcher 内的 sleep 只用于模拟慢速后端，测试中跳过"""
    monkeypatch.setattr("time.sleep", lambda _seconds: None)


def _run_in_worker(fn, *args):
    box = {}

    def target():
        try:
            box["value"] = fn(*args)
        except BaseException as exc:  # 回传原始异常供断言
            box["exc"] = exc

    worker = threading.Thread(target=target)
    worker.start()
    worker.join()
    return box


@pytest.mark.parametrize("fetcher", FLAKY_FETCHERS)
def test_flaky_fetcher_succeeds_in_worker_thread(fetcher):
    box = _run_in_worker(fetcher, False)
    assert "exc" not in box
    assert box["value"].startswith("数据获取成功")


@pytest.mark.parametrize("fetcher", FLAKY_FETCHERS)
def test_flaky_fetcher_raises_injected_fault_in_worker_thread(fetcher):
    box = _run_in_worker(fetcher, True)
    assert isinstance(box["exc"], RuntimeError)
    assert "注入故障" in str(box["exc"])


class _InlineScheduler:
    """同步调度：立即执行 work，异常交给 on_error（确定性、无线程）"""

    def submit(self, work, on_success, on_error):
        try:
            on_success(work())
        except Exception as exc:
            on_error(exc)


def test_fail_flag_drives_resource_source_and_recovers():
    """故障标志作为 source：切换触发重拉，fetcher 只收到布尔入参"""
    holder = {}

    def setup():
        fail_mode, set_fail_mode = create_signal(False)
        data, controls = create_resource(
            demo_fetch_app.fetch_flaky,
            source=fail_mode,
            initial="",
            scheduler=_InlineScheduler().submit,
        )
        holder.update(data=data, controls=controls, set_fail_mode=set_fail_mode)

    dispose = create_root(setup)
    data = holder["data"]

    assert data() == "数据获取成功"

    holder["set_fail_mode"](True)
    assert isinstance(data.error(), RuntimeError)

    holder["set_fail_mode"](False)
    assert data.error() is None
    assert data() == "数据获取成功"

    dispose()
