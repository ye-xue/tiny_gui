"""icons 命名空间契约（A9）：图标不再星导出到 ``display`` 包。

- ``tiny_gui.ui.display.icons`` 子模块可直接访问；
- ``display`` 包不再具备图标名属性（避免 394 个工厂污染公共命名空间）；
- ``display.Tag`` 是组件 ``Tag``，不是同名图标。
"""

import tiny_gui.ui.display as display
from tiny_gui.ui.display import Tag, icons
from tiny_gui.ui.display.tag import Tag as TagComponent


def test_icons_submodule_accessible():
    assert icons.Home is not None
    assert icons.Close is not None


def test_icon_names_not_exported_from_display():
    for name in ("Home", "Alert", "Calendar", "Close", "Select"):
        assert not hasattr(display, name), f"display 不应再导出图标 {name}"
        assert name not in display.__all__


def test_display_table_is_component_not_icon():
    from tiny_gui.ui.display.virtual_table.table import Table as TableComponent

    assert display.Table is TableComponent


def test_display_tag_is_component_not_icon():
    assert Tag is TagComponent
    assert Tag.__module__ == "tiny_gui.ui.display.tag"
