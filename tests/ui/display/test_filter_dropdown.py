"""Table 列筛选下拉面板测试。"""

from tiny_gui.ui import BoxConstraints, Button, Input, Table, Text, Window
from tiny_gui.ui.display.virtual_table import TableColumn
from tiny_gui.ui.display.virtual_table.filter_dropdown import FilterDropdown


def _find_widget(root, predicate):
    if predicate(root):
        return root
    for child in root.all_children:
        found = _find_widget(child, predicate)
        if found is not None:
            return found
    return None


def _click_widget(runner, widget):
    x, y = widget.get_absolute_position()
    runner.click(int(x + widget.width / 2), int(y + widget.height / 2))


def _make_table(options=None):
    columns = [
        TableColumn(
            data_index="name",
            title="名称",
            width=140,
            filterable=True,
            filters=options,
        ),
        TableColumn(data_index="value", title="值", width=100),
    ]
    records = [{"name": "A", "value": 1}, {"name": "B", "value": 2}, {"name": "A", "value": 3}]
    return Table(columns=columns, data_source=records)


def _open_filter(headless_runner, table):
    window = Window(title="T", width=500, height=300, child=table)
    runner = headless_runner(window)
    runner.pump_frame()

    col_widths = table._get_col_widths(table.width - table._v_scrollbar_width)
    cx = table._col_x_start(0, col_widths)
    leaf_y, leaf_h = table._filter_header_row()
    rect = table._filter_icon_rect(table._columns[0], cx, col_widths[0], 0.0, leaf_h)
    assert rect is not None
    ax, ay = table.get_absolute_position()
    runner.click(int(ax + rect[0] + rect[2] / 2), int(ay + leaf_y + rect[1] + rect[3] / 2))
    runner.pump_frame()
    return window, runner


class TestFilterDropdownOptions:
    def test_click_icon_opens_and_option_applies(self, headless_runner):
        table = _make_table(options=["A", "B"])
        _window, _runner = _open_filter(headless_runner, table)

        assert table._filter_panel_open == 0
        dropdown = table._filter_dropdown
        assert isinstance(dropdown, FilterDropdown)
        assert dropdown.visible is True

        dropdown._apply("A")

        assert table.get_filter("name") == "A"
        assert table.get_filtered_count() == 2
        assert table._filter_panel_open is None
        assert dropdown.visible is False

    def test_clear_filter_from_panel(self, headless_runner):
        table = _make_table(options=["A", "B"])
        _window, _runner = _open_filter(headless_runner, table)
        dropdown = table._filter_dropdown

        dropdown._apply("B")
        assert table.get_filtered_count() == 1

        dropdown._clear()

        assert table.get_filter("name") is None
        assert table.get_filtered_count() == 3


class TestFilterDropdownInput:
    def test_input_applies_contains_filter(self, headless_runner):
        table = _make_table(options=None)
        _window, _runner = _open_filter(headless_runner, table)
        dropdown = table._filter_dropdown

        assert dropdown._input is not None
        dropdown._input.value = "B"
        dropdown._submit_input()

        assert table.get_filter("name") == "B"
        assert table.get_filtered_count() == 1
        assert dropdown.visible is False


class TestFilterDropdownUiClicks:
    def test_click_option_row_applies(self, headless_runner):
        table = _make_table(options=["A", "B"])
        _window, runner = _open_filter(headless_runner, table)
        dropdown = table._filter_dropdown

        option = _find_widget(dropdown, lambda c: isinstance(c, Text) and c.text == "A")
        assert option is not None
        _click_widget(runner, option)

        assert table.get_filter("name") == "A"
        assert table.get_filtered_count() == 2
        assert dropdown.visible is False

    def test_apply_button_uses_input_value(self, headless_runner):
        table = _make_table(options=None)
        _window, runner = _open_filter(headless_runner, table)
        dropdown = table._filter_dropdown

        input_box = _find_widget(dropdown, lambda c: isinstance(c, Input))
        apply_button = _find_widget(dropdown, lambda c: isinstance(c, Button) and c.text == "应用")
        assert input_box is not None and apply_button is not None
        input_box.value = "B"
        _click_widget(runner, apply_button)

        assert table.get_filter("name") == "B"
        assert table.get_filtered_count() == 1


class TestFilterDropdownDictOptions:
    def test_label_value_options_use_filter_func(self, headless_runner):
        columns = [
            TableColumn(
                data_index="age",
                title="年龄",
                width=120,
                filterable=True,
                filters=[
                    {"label": "青年", "value": "young"},
                    {"label": "中年", "value": "middle"},
                ],
                on_filter=lambda filter_value, record: (filter_value == "young" and record["age"] < 30) or (filter_value == "middle" and record["age"] >= 30),
            )
        ]
        table = Table(columns=columns, data_source=[{"age": 20}, {"age": 40}, {"age": 25}], row_key=None)
        _window, _runner = _open_filter(headless_runner, table)
        dropdown = table._filter_dropdown

        assert FilterDropdown._option_label({"label": "青年", "value": "young"}) == "青年"
        dropdown._apply("young")

        assert table.get_filter("age") == "young"
        assert table.get_filtered_count() == 2


def test_filter_icon_rect_absent_for_non_filterable_column():
    table = _make_table(options=["A"])
    table.layout(BoxConstraints.tight(400, 300))
    col = table._columns[1]
    rect = table._filter_icon_rect(col, 0, 100, 0, 44)
    assert rect is None
