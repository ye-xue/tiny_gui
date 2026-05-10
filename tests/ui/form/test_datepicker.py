from tiny_gui.ui import Component, BoxConstraints, DatePicker


class TestDatePicker:

    def test_default(self):
        d = DatePicker()
        assert d.value == ""

    def test_with_value(self):
        d = DatePicker(value="2024-06-15")
        assert d.value == "2024-06-15"

    def test_placeholder(self):
        d = DatePicker(placeholder="选择日期")
        assert d.placeholder == "选择日期"

    def test_layout(self):
        d = DatePicker()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w > 0
        assert h > 0

    def test_month_days(self):
        d = DatePicker(value="2024-01-01")
        days = d._get_month_days()
        assert len(days) > 0
        assert len(days[0]) == 7
