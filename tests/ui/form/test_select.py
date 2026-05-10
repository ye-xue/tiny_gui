from tiny_gui.ui import Component, BoxConstraints, Select
from tiny_gui.ui.form.select import SelectOption
from tiny_gui.ui.enums import ComponentSize


class TestSelectOption:

    def test_default(self):
        opt = SelectOption(label="选项")
        assert opt.label == "选项"
        assert opt.value == "选项"
        assert opt.disabled is False

    def test_with_value(self):
        opt = SelectOption(label="显示文本", value="val")
        assert opt.value == "val"

    def test_disabled(self):
        opt = SelectOption(label="禁用", disabled=True)
        assert opt.disabled is True


class TestSelect:

    def test_default(self):
        s = Select()
        assert s.value is None
        assert s.placeholder == "请选择"
        assert s.size == ComponentSize.DEFAULT
        assert s.enabled is True

    def test_with_options(self):
        options = [
            SelectOption(label="选项1", value="opt1"),
            SelectOption(label="选项2", value="opt2"),
        ]
        s = Select(options=options)
        assert len(s._options) == 2

    def test_with_string_options(self):
        s = Select(options=["选项1", "选项2", "选项3"])
        assert len(s._options) == 3

    def test_with_value(self):
        options = [
            SelectOption(label="选项1", value="opt1"),
            SelectOption(label="选项2", value="opt2"),
        ]
        s = Select(options=options, value="opt1")
        assert s.value == "opt1"

    def test_disabled(self):
        s = Select(enabled=False)
        assert s.enabled is False

    def test_size(self):
        s = Select(size=ComponentSize.SMALL)
        assert s.size == ComponentSize.SMALL

    def test_layout(self):
        options = [
            SelectOption(label="选项1", value="opt1"),
            SelectOption(label="选项2", value="opt2"),
        ]
        s = Select(options=options)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w > 0
        assert h > 0
