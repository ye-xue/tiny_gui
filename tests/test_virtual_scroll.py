"""
测试虚拟滚动功能：ListView.builder, Table, Tree
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.ui import (
    Component, BoxConstraints, ListView, Text,
    ScrollDirection, ScrollbarMode,
)
from tiny_gui.ui.display.table import Table, TableColumn
from tiny_gui.ui.display.tree import Tree, TreeNode


class _FixedChild(Component):
    def __init__(self, width=50, height=30, name=""):
        super().__init__()
        self._pref_w = width
        self._pref_h = height
        self.name = name

    def get_preferred_size(self):
        return (self._pref_w, self._pref_h)

    def layout(self, constraints):
        w = max(constraints.min_width, min(self._pref_w, constraints.max_width))
        h = max(constraints.min_height, min(self._pref_h, constraints.max_height))
        self.width = w
        self.height = h
        return (w, h)


# ============================================================
# ListView 虚拟滚动
# ============================================================
class TestListViewVirtualScroll:

    def test_builder_creates_virtual_mode(self):
        lv = ListView.builder(
            item_count=1000,
            item_builder=lambda i: _FixedChild(200, 40, f"item_{i}"),
            estimated_item_height=40,
            scrollbar_mode="never",
        )
        assert lv._virtual_mode is True
        assert lv._item_count == 1000

    def test_virtual_mode_with_constructor(self):
        lv = ListView(
            item_count=500,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
        )
        assert lv._virtual_mode is True
        assert lv._item_count == 500

    def test_normal_mode_not_virtual(self):
        lv = ListView(
            children=[_FixedChild(100, 50)],
            scrollbar_mode="never",
        )
        assert lv._virtual_mode is False

    def test_virtual_layout_only_creates_visible_items(self):
        lv = ListView.builder(
            item_count=10000,
            item_builder=lambda i: _FixedChild(200, 40, f"item_{i}"),
            estimated_item_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        visible_count = len(lv._visible_items)
        assert visible_count > 0
        assert visible_count < 10000
        max_expected = 400 // 40 + 2 * lv._buffer_count + 3
        assert visible_count <= max_expected

    def test_virtual_layout_calculates_max_scroll(self):
        lv = ListView.builder(
            item_count=1000,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        expected_total = 1000 * 40
        expected_max_scroll = max(0, expected_total - 400)
        assert lv.max_scroll == expected_max_scroll

    def test_virtual_scroll_offset_clamped(self):
        lv = ListView.builder(
            item_count=100,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        lv.scroll_offset = 99999
        lv.layout(BoxConstraints(0, 400, 0, 400))
        assert lv.scroll_offset <= lv.max_scroll

    def test_virtual_height_cache_updated(self):
        lv = ListView.builder(
            item_count=100,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        for idx in lv._visible_items:
            assert idx in lv._height_cache
            assert lv._height_cache[idx] == 40

    def test_virtual_scroll_updates_visible_items(self):
        lv = ListView.builder(
            item_count=1000,
            item_builder=lambda i: _FixedChild(200, 40, f"item_{i}"),
            estimated_item_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        first_visible = set(lv._visible_items.keys())

        lv.scroll_offset = 2000
        lv.layout(BoxConstraints(0, 400, 0, 400))

        second_visible = set(lv._visible_items.keys())

        assert first_visible != second_visible

    def test_virtual_item_count_setter(self):
        lv = ListView.builder(
            item_count=100,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))
        assert lv._item_count == 100

        lv.item_count = 500
        assert lv._item_count == 500
        assert len(lv._height_cache) == 0
        assert len(lv._visible_items) == 0

    def test_virtual_children_property(self):
        lv = ListView.builder(
            item_count=100,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        vc = lv.virtual_children
        assert len(vc) == len(lv._visible_items)

    def test_virtual_with_spacing(self):
        lv = ListView.builder(
            item_count=100,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=10,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        expected_total = 100 * 40 + 99 * 10
        expected_max_scroll = max(0, expected_total - 400)
        assert lv.max_scroll == expected_max_scroll

    def test_virtual_with_padding(self):
        lv = ListView.builder(
            item_count=100,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
            padding=20,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        expected_total = 100 * 40 + 20 * 2
        expected_max_scroll = max(0, expected_total - 400)
        assert lv.max_scroll == expected_max_scroll

    def test_virtual_empty_item_count(self):
        lv = ListView.builder(
            item_count=0,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
        )
        w, h = lv.layout(BoxConstraints(0, 400, 0, 400))
        assert len(lv._visible_items) == 0
        assert lv.max_scroll == 0

    def test_virtual_single_item(self):
        lv = ListView.builder(
            item_count=1,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))
        assert len(lv._visible_items) == 1
        assert 0 in lv._visible_items


# ============================================================
# Table 虚拟滚动
# ============================================================
class TestTableVirtualScroll:

    def test_table_visible_row_range(self):
        columns = [
            TableColumn(key="name", title="姓名", width=120),
            TableColumn(key="age", title="年龄", width=80),
        ]
        data = [{"name": f"用户{i}", "age": str(20 + i % 30)} for i in range(1000)]

        table = Table(columns=columns, data=data, scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        start, end = table._get_visible_row_range()
        assert start >= 0
        assert end < 1000
        assert end - start + 1 < 1000

    def test_table_max_scroll(self):
        columns = [TableColumn(key="name", title="姓名", width=120)]
        data = [{"name": f"用户{i}"} for i in range(100)]

        table = Table(columns=columns, data=data, scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        expected_total = 100 * table._row_height
        expected_max = max(0, expected_total - (400 - table._header_height))
        assert table.max_scroll == expected_max

    def test_table_scroll_offset_clamped(self):
        columns = [TableColumn(key="name", title="姓名", width=120)]
        data = [{"name": f"用户{i}"} for i in range(100)]

        table = Table(columns=columns, data=data, scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        table.scroll_offset = 99999
        table.layout(BoxConstraints(0, 400, 0, 400))
        assert table.scroll_offset <= table.max_scroll

    def test_table_data_setter_resets_scroll(self):
        columns = [TableColumn(key="name", title="姓名", width=120)]
        data = [{"name": f"用户{i}"} for i in range(100)]

        table = Table(columns=columns, data=data, scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        table.scroll_offset = 500
        table.data = [{"name": f"新用户{i}"} for i in range(50)]
        assert table.scroll_offset == 0

    def test_table_empty_data(self):
        columns = [TableColumn(key="name", title="姓名", width=120)]
        table = Table(columns=columns, data=[], scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        start, end = table._get_visible_row_range()
        assert start == 0
        assert end == 0
        assert table.max_scroll == 0

    def test_table_fixed_row_height(self):
        columns = [TableColumn(key="name", title="姓名", width=120)]
        data = [{"name": f"用户{i}"} for i in range(100)]

        table = Table(columns=columns, data=data, row_height=50, scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        expected_total = 100 * 50
        expected_max = max(0, expected_total - (400 - table._header_height))
        assert table.max_scroll == expected_max


# ============================================================
# Tree 虚拟滚动
# ============================================================
class TestTreeVirtualScroll:

    def test_tree_flatten_visible_nodes(self):
        nodes = [
            TreeNode("根1", children=[
                TreeNode("子1-1"),
                TreeNode("子1-2", children=[
                    TreeNode("孙1-2-1"),
                ]),
            ]),
            TreeNode("根2"),
        ]
        tree = Tree(nodes=nodes, scrollbar_mode="never")

        visible = tree._flatten_visible_nodes()
        assert len(visible) == 2
        assert visible[0][0].label == "根1"
        assert visible[1][0].label == "根2"

    def test_tree_flatten_with_expanded(self):
        nodes = [
            TreeNode("根1", children=[
                TreeNode("子1-1"),
                TreeNode("子1-2"),
            ]),
            TreeNode("根2"),
        ]
        nodes[0].expanded = True
        tree = Tree(nodes=nodes, scrollbar_mode="never")

        visible = tree._flatten_visible_nodes()
        assert len(visible) == 4
        assert visible[0][0].label == "根1"
        assert visible[1][0].label == "子1-1"
        assert visible[1][1] == 1
        assert visible[2][0].label == "子1-2"
        assert visible[2][1] == 1

    def test_tree_visible_node_range(self):
        nodes = [TreeNode(f"节点{i}") for i in range(100)]
        tree = Tree(nodes=nodes, scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        start, end = tree._get_visible_node_range()
        assert start >= 0
        assert end < 100
        assert end - start + 1 < 100

    def test_tree_max_scroll(self):
        nodes = [TreeNode(f"节点{i}") for i in range(100)]
        tree = Tree(nodes=nodes, scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        expected_total = 100 * tree._row_height
        expected_max = max(0, expected_total - 200)
        assert tree.max_scroll == expected_max

    def test_tree_scroll_offset_clamped(self):
        nodes = [TreeNode(f"节点{i}") for i in range(100)]
        tree = Tree(nodes=nodes, scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        tree.scroll_offset = 99999
        tree.layout(BoxConstraints(0, 200, 0, 200))
        assert tree.scroll_offset <= tree.max_scroll

    def test_tree_nodes_setter_resets_scroll(self):
        nodes = [TreeNode(f"节点{i}") for i in range(100)]
        tree = Tree(nodes=nodes, scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        tree.scroll_offset = 500
        tree.nodes = [TreeNode(f"新节点{i}") for i in range(50)]
        assert tree.scroll_offset == 0

    def test_tree_empty_nodes(self):
        tree = Tree(nodes=[], scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        start, end = tree._get_visible_node_range()
        assert start == 0
        assert end == 0
        assert tree.max_scroll == 0

    def test_tree_expand_changes_total_height(self):
        root = TreeNode("根", children=[
            TreeNode("子1"),
            TreeNode("子2"),
        ])
        tree = Tree(nodes=[root], scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        height_collapsed = tree._get_total_height()
        assert height_collapsed == tree._row_height

        root.expanded = True
        height_expanded = tree._get_total_height()
        assert height_expanded == tree._row_height * 3
