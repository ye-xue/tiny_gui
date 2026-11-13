"""Table 分页 + loading 测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Table, TableColumn, Window


def _rows(count=25):
    return [{"key": str(i), "name": f"row-{i}", "age": i} for i in range(count)]


def _columns():
    return [TableColumn("name", "Name"), TableColumn("age", "Age", sorter=True)]


def _mount(table, width=600, height=420):
    win = Window(title="t", width=width, height=height, children=[table])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestPagination:
    def test_disabled_by_default(self):
        table = Table(columns=_columns(), data_source=_rows())
        assert table.pagination is None
        assert table._get_total_row_count() == 25
        assert table._get_row_data(0)["name"] == "row-0"

    def test_slices_rows(self):
        table = Table(columns=_columns(), data_source=_rows(), pagination={"current": 1, "page_size": 10})
        assert table.pagination == {"current": 1, "page_size": 10, "total": 25, "total_pages": 3}
        assert table._get_total_row_count() == 10
        assert table._get_row_data(0)["name"] == "row-0"
        assert table._get_row_data(9)["name"] == "row-9"
        assert table._get_row_data(10) is None

        table.current_page = 2
        assert table._get_row_data(0)["name"] == "row-10"
        assert table._get_row_data(9)["name"] == "row-19"

        table.current_page = 3
        assert table._get_total_row_count() == 5
        assert table._get_row_data(0)["name"] == "row-20"

    def test_set_page_clamped(self):
        table = Table(columns=_columns(), data_source=_rows(), pagination={"page_size": 10})
        table.set_page(99)
        assert table.current_page == 3
        table.set_page(0)
        assert table.current_page == 1

    def test_pager_change_emits_contract(self):
        changes = []
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            pagination={"page_size": 10},
            on_change=lambda pagination, filters, sorter, extra: changes.append(
                (pagination, filters, sorter, extra)
            ),
        )
        _, runner = _mount(table)
        try:
            table._on_pager_change(2, 10)
            assert table.current_page == 2
            pagination, filters, sorter, extra = changes[-1]
            assert pagination["current"] == 2
            assert filters == {}
            assert sorter is None
            assert extra == {"action": "paginate"}
        finally:
            runner.teardown()

    def test_total_override(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            pagination={"page_size": 5, "total": 100},
        )
        assert table.pagination["total"] == 100
        assert table.pagination["total_pages"] == 20
        table.set_page(4)
        assert table.current_page == 4
        assert table._get_row_data(0)["name"] == "row-15"
        # 数据只有 25 行：第 6 页起没有可显示数据
        table.set_page(6)
        assert table._get_total_row_count() == 0

    def test_page_size_resets_page(self):
        table = Table(columns=_columns(), data_source=_rows(), pagination={"page_size": 10})
        table.set_page(3)
        table.page_size = 5
        assert table.current_page == 1
        assert table._get_total_row_count() == 5

    def test_disable_restores_full_data(self):
        table = Table(columns=_columns(), data_source=_rows(), pagination={"page_size": 10})
        table.pagination = None
        assert table.pagination is None
        assert table._get_total_row_count() == 25


class TestPaginationComposition:
    def test_filter_and_pagination(self):
        table = Table(columns=_columns(), data_source=_rows(), pagination={"page_size": 5})
        table.set_filter("name", "row-1")  # row-1, row-10..row-19 = 11 行
        assert table.pagination["total"] == 11
        assert table._get_row_data(0)["name"] == "row-1"
        table.set_page(3)
        assert table._get_total_row_count() == 1
        assert table._get_row_data(0)["name"] == "row-19"

    def test_sort_and_pagination(self):
        table = Table(columns=_columns(), data_source=_rows(), pagination={"page_size": 5})
        table._toggle_sort("age")  # ascend
        table._toggle_sort("age")  # descend
        assert table._get_row_data(0)["age"] == 24
        table.set_page(5)
        assert table._get_row_data(0)["age"] == 4

    def test_virtual_scroll_within_page(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(100),
            pagination={"page_size": 10},
            row_height=40,
            header_height=44,
        )
        _, runner = _mount(table, height=300)
        try:
            # 当前页 10 行 = 400px，视口约 300-44-44 = 212 → 页内滚动
            assert table._get_total_row_count() == 10
            assert table.max_scroll > 0
            table.scroll_offset = table.max_scroll
            assert table._get_row_data(9)["name"] == "row-9"
        finally:
            runner.teardown()

    def test_data_change_clamps_current_page(self):
        table = Table(columns=_columns(), data_source=_rows(), pagination={"page_size": 10})
        table.set_page(3)
        table.data_source = _rows(5)
        assert table.current_page == 1
        assert table._get_total_row_count() == 5


class TestLoading:
    def test_loading_overlay_mounts_and_spins(self):
        table = Table(columns=_columns(), data_source=_rows(), loading=True)
        _, runner = _mount(table)
        try:
            assert table.loading is True
            assert table._loading_view is not None
            assert table._loading_view.spinning is True
            _, _ = runner.pump_frame(), None
            table.loading = False
            assert table._loading_view.spinning is False
        finally:
            runner.teardown()

    def test_loading_blocks_row_click(self):
        clicks = []
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            loading=True,
            on_row_click=lambda idx, row: clicks.append(idx),
        )
        win, runner = _mount(table)
        try:
            runner.click(30, 64)  # 表头 44 + 行高 40 / 2
            assert clicks == []
            table.loading = False
            runner.pump_frame()
            runner.click(30, 64)
            assert clicks == [0]
        finally:
            runner.teardown()

    def test_loading_keeps_pagination_interactive(self):
        table = Table(
            columns=_columns(),
            data_source=_rows(),
            pagination={"page_size": 10},
            loading=True,
        )
        _, runner = _mount(table)
        try:
            widget = table._pagination_widget
            assert widget is not None
            table._on_pager_change(2, 10)
            assert table.current_page == 2
            assert table._get_row_data(0)["name"] == "row-10"
        finally:
            runner.teardown()
