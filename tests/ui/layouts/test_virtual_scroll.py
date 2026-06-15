"""
测试虚拟滚动功能：VirtualListView, VirtualTable, VirtualTree
"""


from tiny_gui.ui import (
    Component, BoxConstraints, Text,
    ScrollDirection, ScrollbarMode,
)
from tiny_gui.ui import VirtualListView, VirtualGridView, VirtualTable, VirtualTree
from tiny_gui.ui.display.table import TableColumn
from tiny_gui.ui.display.tree import TreeNode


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
# VirtualListView
# ============================================================
class TestVirtualListView:

    def test_creates_with_row_count(self):
        lv = VirtualListView(
            row_count=1000,
            row_builder=lambda i: _FixedChild(200, 40, f"item_{i}"),
            row_height=40,
            scrollbar_mode="never",
        )
        assert lv.row_count == 1000

    def test_layout_only_creates_visible_items(self):
        lv = VirtualListView(
            row_count=10000,
            row_builder=lambda i: _FixedChild(200, 40, f"item_{i}"),
            row_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        visible_count = len(lv._visible_items)
        assert visible_count > 0
        assert visible_count < 10000

    def test_layout_calculates_max_scroll(self):
        lv = VirtualListView(
            row_count=1000,
            row_builder=lambda i: _FixedChild(200, 40),
            row_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        expected_total = 1000 * 40
        expected_max_scroll = max(0, expected_total - 400)
        assert lv.max_scroll == expected_max_scroll

    def test_scroll_offset_clamped(self):
        lv = VirtualListView(
            row_count=100,
            row_builder=lambda i: _FixedChild(200, 40),
            row_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        lv.scroll_offset = 99999
        lv.layout(BoxConstraints(0, 400, 0, 400))
        assert lv.scroll_offset <= lv.max_scroll

    def test_scroll_updates_visible_items(self):
        lv = VirtualListView(
            row_count=1000,
            row_builder=lambda i: _FixedChild(200, 40, f"item_{i}"),
            row_height=40,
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

    def test_row_count_setter(self):
        lv = VirtualListView(
            row_count=100,
            row_builder=lambda i: _FixedChild(200, 40),
            row_height=40,
            scrollbar_mode="never",
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))
        assert lv.row_count == 100

        lv.row_count = 500
        assert lv.row_count == 500
        assert len(lv._height_cache) == 0
        assert len(lv._visible_items) == 0

    def test_with_spacing(self):
        lv = VirtualListView(
            row_count=100,
            row_builder=lambda i: _FixedChild(200, 40),
            row_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=10,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        expected_total = 100 * 40 + 99 * 10
        expected_max_scroll = max(0, expected_total - 400)
        assert lv.max_scroll == expected_max_scroll

    def test_with_padding(self):
        lv = VirtualListView(
            row_count=100,
            row_builder=lambda i: _FixedChild(200, 40),
            row_height=40,
            scrollbar_mode="never",
            padding=20,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))

        expected_total = 100 * 40 + 20 * 2
        expected_max_scroll = max(0, expected_total - 400)
        assert lv.max_scroll == expected_max_scroll

    def test_empty_row_count(self):
        lv = VirtualListView(
            row_count=0,
            row_builder=lambda i: _FixedChild(200, 40),
            row_height=40,
            scrollbar_mode="never",
        )
        w, h = lv.layout(BoxConstraints(0, 400, 0, 400))
        assert len(lv._visible_items) == 0
        assert lv.max_scroll == 0

    def test_single_item(self):
        lv = VirtualListView(
            row_count=1,
            row_builder=lambda i: _FixedChild(200, 40),
            row_height=40,
            scrollbar_mode="never",
            padding=0,
            spacing=0,
        )
        lv.layout(BoxConstraints(0, 400, 0, 400))
        assert len(lv._visible_items) == 1
        assert 0 in lv._visible_items


# ============================================================
# VirtualGridView
# ============================================================
class TestVirtualGridView:

    def test_creates_with_row_count(self):
        gv = VirtualGridView(
            row_count=1000,
            columns=3,
            cell_builder=lambda r, c: _FixedChild(100, 40),
            row_height=40,
            scrollbar_mode="never",
        )
        assert gv.row_count == 1000
        assert gv.columns == 3

    def test_layout_creates_visible_cells(self):
        gv = VirtualGridView(
            row_count=1000,
            columns=3,
            cell_builder=lambda r, c: _FixedChild(100, 40),
            row_height=40,
            scrollbar_mode="never",
        )
        gv.layout(BoxConstraints(0, 400, 0, 400))

        assert len(gv._visible_cells) > 0
        assert len(gv._visible_cells) < 1000 * 3

    def test_max_scroll(self):
        gv = VirtualGridView(
            row_count=100,
            columns=3,
            cell_builder=lambda r, c: _FixedChild(100, 40),
            row_height=40,
            scrollbar_mode="never",
            run_spacing=0,
        )
        gv.layout(BoxConstraints(0, 400, 0, 400))

        # 100 items / 3 cols = 34 rows
        total_rows = (100 + 3 - 1) // 3
        expected_total = total_rows * 40
        expected_max = max(0, expected_total - 400)
        assert gv.max_scroll == expected_max


# ============================================================
# VirtualTable
# ============================================================
class TestVirtualTable:

    def test_with_data(self):
        columns = [
            TableColumn(key="name", title="姓名", width=120),
            TableColumn(key="age", title="年龄", width=80),
        ]
        data = [{"name": f"用户{i}", "age": str(20 + i % 30)} for i in range(100)]

        table = VirtualTable(columns=columns, data=data, scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        assert table.max_scroll > 0

    def test_with_row_builder(self):
        columns = [
            TableColumn(key="name", title="姓名", width=120),
            TableColumn(key="age", title="年龄", width=80),
        ]

        table = VirtualTable(
            columns=columns,
            row_count=1000,
            row_builder=lambda i: {"name": f"用户{i}", "age": str(20 + i % 30)},
            scrollbar_mode="never",
        )
        table.layout(BoxConstraints(0, 400, 0, 400))

        assert table.max_scroll > 0

    def test_max_scroll(self):
        columns = [TableColumn(key="name", title="姓名", width=120)]
        data = [{"name": f"用户{i}"} for i in range(100)]

        table = VirtualTable(columns=columns, data=data, scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        expected_total = 100 * table._row_height
        expected_max = max(0, expected_total - (400 - table._header_height))
        assert table.max_scroll == expected_max

    def test_scroll_offset_clamped(self):
        columns = [TableColumn(key="name", title="姓名", width=120)]
        data = [{"name": f"用户{i}"} for i in range(100)]

        table = VirtualTable(columns=columns, data=data, scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        table.scroll_offset = 99999
        table.layout(BoxConstraints(0, 400, 0, 400))
        assert table.scroll_offset <= table.max_scroll

    def test_data_setter_resets_scroll(self):
        columns = [TableColumn(key="name", title="姓名", width=120)]
        data = [{"name": f"用户{i}"} for i in range(100)]

        table = VirtualTable(columns=columns, data=data, scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        table.scroll_offset = 500
        table.data = [{"name": f"新用户{i}"} for i in range(50)]
        assert table.scroll_offset == 0

    def test_empty_data(self):
        columns = [TableColumn(key="name", title="姓名", width=120)]
        table = VirtualTable(columns=columns, data=[], scrollbar_mode="never")
        table.layout(BoxConstraints(0, 400, 0, 400))

        assert table.max_scroll == 0


# ============================================================
# VirtualTree
# ============================================================
class TestVirtualTree:

    def test_flatten_visible_nodes(self):
        nodes = [
            TreeNode("根1", children=[
                TreeNode("子1-1"),
                TreeNode("子1-2", children=[
                    TreeNode("孙1-2-1"),
                ]),
            ]),
            TreeNode("根2"),
        ]
        tree = VirtualTree(nodes=nodes, scrollbar_mode="never")

        visible = tree._flatten_visible_nodes()
        assert len(visible) == 2
        assert visible[0][0].label == "根1"
        assert visible[1][0].label == "根2"

    def test_flatten_with_expanded(self):
        nodes = [
            TreeNode("根1", children=[
                TreeNode("子1-1"),
                TreeNode("子1-2"),
            ]),
            TreeNode("根2"),
        ]
        nodes[0].expanded = True
        tree = VirtualTree(nodes=nodes, scrollbar_mode="never")

        visible = tree._flatten_visible_nodes()
        assert len(visible) == 4
        assert visible[0][0].label == "根1"
        assert visible[1][0].label == "子1-1"
        assert visible[1][1] == 1
        assert visible[2][0].label == "子1-2"
        assert visible[2][1] == 1

    def test_max_scroll(self):
        nodes = [TreeNode(f"节点{i}") for i in range(100)]
        tree = VirtualTree(nodes=nodes, scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        expected_total = 100 * tree._row_height
        expected_max = max(0, expected_total - 200)
        assert tree.max_scroll == expected_max

    def test_scroll_offset_clamped(self):
        nodes = [TreeNode(f"节点{i}") for i in range(100)]
        tree = VirtualTree(nodes=nodes, scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        tree.scroll_offset = 99999
        tree.layout(BoxConstraints(0, 200, 0, 200))
        assert tree.scroll_offset <= tree.max_scroll

    def test_nodes_setter_resets_scroll(self):
        nodes = [TreeNode(f"节点{i}") for i in range(100)]
        tree = VirtualTree(nodes=nodes, scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        tree.scroll_offset = 500
        tree.nodes = [TreeNode(f"新节点{i}") for i in range(50)]
        assert tree.scroll_offset == 0

    def test_empty_nodes(self):
        tree = VirtualTree(nodes=[], scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        assert tree.max_scroll == 0

    def test_expand_changes_total_height(self):
        root = TreeNode("根", children=[
            TreeNode("子1"),
            TreeNode("子2"),
        ])
        tree = VirtualTree(nodes=[root], scrollbar_mode="never")
        tree.layout(BoxConstraints(0, 200, 0, 200))

        height_collapsed = len(tree._flatten_visible_nodes()) * tree._row_height
        assert height_collapsed == tree._row_height

        root.expanded = True
        height_expanded = len(tree._flatten_visible_nodes()) * tree._row_height
        assert height_expanded == tree._row_height * 3
