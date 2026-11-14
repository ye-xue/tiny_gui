"""布局原语测试（HBox / VBox）与 0.12 公开面边界。"""

import importlib

import pytest

from tiny_gui import Col, Flex, HBox, Row, VBox
from tiny_gui.ui import CrossAxisAlignment, MainAxisAlignment, MainAxisSize
from tiny_gui.ui.layouts.grid import Col as GridCol
from tiny_gui.ui.layouts.grid import Row as GridRow


def test_row_and_col_are_public_grid():
    assert Row is GridRow
    assert Col is GridCol


def test_row_is_not_hbox():
    assert Row is not HBox
    assert Row.__name__ == "Row"


def test_column_removed_from_public_api():
    import tiny_gui
    import tiny_gui.ui

    assert not hasattr(tiny_gui, "Column")
    assert not hasattr(tiny_gui.ui, "Column")
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("tiny_gui.ui.layouts.column")


def test_primitive_defaults_unchanged():
    hbox = HBox()
    assert hbox.main_axis_align == MainAxisAlignment.START
    assert hbox.cross_axis_align == CrossAxisAlignment.CENTER
    assert hbox.main_axis_size == MainAxisSize.MAX
    assert hbox.spacing == 0
    assert hbox.padding == 0

    vbox = VBox()
    assert vbox.cross_axis_align == CrossAxisAlignment.CENTER
    assert vbox.main_axis_size == MainAxisSize.MAX


def test_flex_exported_from_top_level():
    flex = Flex()
    assert flex.gap == 8
