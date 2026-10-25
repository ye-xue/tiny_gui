"""示例冒烟（O6.3）：headless 下构造示例窗口，验证导入与 API 无旧引用。"""

import importlib

import pytest

from tiny_gui.ui import Window

DEMO_MODULES = [
    "examples.feedback.demo_dialog",
    "examples.feedback.demo_message",
    "examples.feedback.demo_notification",
    "examples.feedback.demo_overlay_host",
]


@pytest.mark.parametrize("module_name", DEMO_MODULES)
def test_demo_window_constructs(module_name):
    module = importlib.import_module(module_name)
    window = module.create_demo_window()

    assert isinstance(window, Window)
    assert window.overlay_host is not None
    assert window.children is not None

    # 不进入事件循环；显式清空浮层与服务，避免跨用例残留
    window.overlay_host.clear()
    window.unmount()
