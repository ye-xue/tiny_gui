from tiny_gui.ui import Component, BoxConstraints, Table, Text
from tiny_gui.ui.display.table import TableColumn
from tiny_gui.ui.enums import TableColumnAlign


class TestTableColumn:

    def test_default(self):
        col = TableColumn(key="name", title="名称")
        assert col.key == "name"
        assert col.title == "名称"
        assert col.width is None
        assert col.sortable is False

    def test_with_width(self):
        col = TableColumn(key="name", title="名称", width=100)
        assert col.width == 100

    def test_sortable(self):
        col = TableColumn(key="name", title="名称", sortable=True)
        assert col.sortable is True

    def test_align(self):
        col = TableColumn(key="name", title="名称", align="center")
        assert col.align == TableColumnAlign.CENTER


class TestTable:

    def test_default(self):
        t = Table()
        assert t.stripe is True
        assert t.border is True

    def test_with_columns_and_data(self):
        columns = [
            TableColumn(key="name", title="名称"),
            TableColumn(key="age", title="年龄"),
        ]
        data = [
            {"name": "张三", "age": "25"},
            {"name": "李四", "age": "30"},
        ]
        t = Table(columns=columns, data=data)
        assert len(t._columns) == 2

    def test_no_stripe(self):
        t = Table(stripe=False)
        assert t.stripe is False

    def test_no_border(self):
        t = Table(border=False)
        assert t.border is False

    def test_layout(self):
        columns = [
            TableColumn(key="name", title="名称"),
            TableColumn(key="age", title="年龄"),
        ]
        data = [
            {"name": "张三", "age": "25"},
        ]
        t = Table(columns=columns, data=data)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_data_setter(self):
        t = Table()
        t.data = [{"name": "测试"}]
        assert t._data is not None
