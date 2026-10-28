"""E7：fetch 演示的 resource 归属组件生命周期（无 owner 警告 + 卸载自动 dispose）。"""

import logging

from examples.core import demo_fetch_app
from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Window


def _find_host(root, cls):
    stack = [root]
    while stack:
        node = stack.pop()
        if isinstance(node, cls):
            return node
        stack.extend(getattr(node, "_children", []))
    return None


def test_resources_owned_and_disposed_on_unmount(caplog):
    with caplog.at_level(logging.WARNING, logger="tiny_gui"):
        window = Window(title="fetch app", width=880, height=820)
        window.add_child(demo_fetch_app.app())

        runner = HeadlessRunner(window)
        runner.setup()

        host = _find_host(window, demo_fetch_app.ResourceHost)
        assert host is not None
        assert host.todos.disposed is False
        assert host.detail.disposed is False
        assert not [r for r in caplog.records if "无 owner" in r.getMessage()]

        window.overlay_host.clear()
        window.unmount()
        runner.teardown()

    assert host.todos.disposed is True
    assert host.detail.disposed is True
