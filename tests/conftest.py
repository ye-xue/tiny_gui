import os
import sys

import pytest

_src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
_src_path = os.path.normpath(_src_path)
if _src_path not in sys.path:
    sys.path.insert(0, _src_path)


@pytest.fixture(autouse=True)
def _reset_current_window():
    """每个测试前后清理单窗口全局引用，避免测试间泄漏。"""
    from tiny_gui.ui.core import set_current_window

    set_current_window(None)
    yield
    set_current_window(None)
