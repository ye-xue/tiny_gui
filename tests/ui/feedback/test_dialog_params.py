"""Dialog 构造参数契约（A6）

- ``dialog_width=`` 是唯一宽度参数，``effective_dialog_width`` 优先取它；
- 旧参数 ``width=`` 已移除，必须抛 ``TypeError``（不能被基类 kwargs 吞掉）。
"""

import pytest

from tiny_gui.theme import theme_manager
from tiny_gui.ui import Dialog


def test_dialog_width_used_by_effective_width():
    dialog = Dialog(dialog_width=420)
    assert dialog.dialog_width == 420
    assert dialog.effective_dialog_width == 420


def test_effective_dialog_width_falls_back_to_theme():
    dialog = Dialog()
    assert dialog.dialog_width is None
    assert dialog.effective_dialog_width == theme_manager.current_theme.modal_width


def test_width_keyword_removed_raises_type_error():
    with pytest.raises(TypeError):
        Dialog(width=420)


def test_default_layer_declared_once():
    assert Dialog.__dict__["default_layer"] == "modal"
